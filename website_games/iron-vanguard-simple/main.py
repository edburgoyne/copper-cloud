"""IRON VANGUARD - SIMPLE
A tiny version of Iron Vanguard: one soldier, one long level, robots to shoot, and a boss at the end.

Controls:  A / D (or the arrow keys) = move     W / SPACE / UP = jump     J (or hold it) = shoot
           R = play again after you win or lose     ESC = quit
"""
# ---- (website version) keep .json save files in the browser, so progress is still there next visit ----
import asyncio
import sys as _web_sys
if _web_sys.platform == "emscripten":
    import builtins as _web_b, io as _web_io, os as _web_os
    try:
        import platform as _web_pf
        _web_ls = _web_pf.window.localStorage
    except Exception:
        _web_ls = None
    if _web_ls is not None:
        _web_open, _web_exists = _web_b.open, _web_os.path.exists

        def _web_key(p):
            return "copper-cloud:iron-vanguard-simple:" + _web_os.path.basename(str(p))

        class _WebSaveFile(_web_io.StringIO):
            def __init__(self, path):
                super().__init__()
                self._web_path = path

            def close(self):
                if not self.closed:
                    _web_ls.setItem(_web_key(self._web_path), self.getvalue())
                super().close()

        def _web_open_file(path, mode="r", *a, **k):
            if isinstance(path, str) and path.endswith(".json") and "b" not in mode:
                if "w" in mode or "a" in mode:
                    return _WebSaveFile(path)
                v = _web_ls.getItem(_web_key(path))
                if v is None:
                    raise FileNotFoundError(path)
                return _web_io.StringIO(str(v))
            return _web_open(path, mode, *a, **k)

        def _web_path_exists(p):
            if isinstance(p, str) and p.endswith(".json"):
                return _web_ls.getItem(_web_key(p)) is not None
            return _web_exists(p)
        _web_b.open = _web_open_file
        _web_os.path.exists = _web_path_exists
# ---- (end of the website part) ----
import random
import pygame

pygame.init()
WIDTH, HEIGHT = 900, 600
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Iron Vanguard - Simple")
clock = pygame.time.Clock()
font = pygame.font.SysFont(None, 32)
big_font = pygame.font.SysFont(None, 80)

# ----- numbers you can change to tune the game -----
GROUND_Y = 520          # where the ground is (y grows DOWNWARD on the screen)
GRAVITY = 0.6
JUMP_SPEED = -12        # negative = up
RUN_SPEED = 5
BULLET_SPEED = 12
SHOOT_DELAY = 12        # frames between shots (the RAPID pickup makes this 5)
LEVEL_LENGTH = 5000     # how far you walk before the boss arena
ENEMY_EVERY = 90        # a new robot every this many frames
START_LIVES = 3
BOSS_HP = 60

SKY = (40, 44, 70)
GROUND = (70, 60, 50)
PLAYER_COLOR = (80, 170, 255)
ENEMY_COLOR = (220, 70, 60)
BOSS_COLOR = (160, 60, 200)
BULLET_COLOR = (255, 230, 90)
ENEMY_BULLET_COLOR = (255, 120, 80)


def new_game():
    """Everything that changes while you play lives in this one dictionary."""
    return {
        "x": 100.0, "y": float(GROUND_Y), "vy": 0.0, "on_ground": True, "facing": 1,
        "lives": START_LIVES, "hurt_timer": 0, "shoot_timer": 0, "rapid": False,
        "camera": 0.0, "score": 0,
        "bullets": [], "enemy_bullets": [], "enemies": [], "pickups": [],
        "spawn_timer": 0, "boss": None, "state": "playing",
    }


game = new_game()


def player_rect():
    return pygame.Rect(game["x"] - 15, game["y"] - 50, 30, 50)


def hurt_player():
    if game["hurt_timer"] > 0:
        return                                   # you just got hit: you blink and can't be hit for a moment
    game["lives"] -= 1
    game["hurt_timer"] = 90
    if game["lives"] <= 0:
        game["state"] = "lose"


def update_player(keys):
    if keys[pygame.K_a] or keys[pygame.K_LEFT]:
        game["x"] -= RUN_SPEED
        game["facing"] = -1
    if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
        game["x"] += RUN_SPEED
        game["facing"] = 1
    left_wall = game["camera"] + 15              # the screen never scrolls back, so you can't walk off its left side
    game["x"] = max(left_wall, min(game["x"], LEVEL_LENGTH + WIDTH - 15))

    if (keys[pygame.K_w] or keys[pygame.K_SPACE] or keys[pygame.K_UP]) and game["on_ground"]:
        game["vy"] = JUMP_SPEED
        game["on_ground"] = False
    game["vy"] += GRAVITY
    game["y"] += game["vy"]
    if game["y"] >= GROUND_Y:
        game["y"], game["vy"], game["on_ground"] = GROUND_Y, 0.0, True

    if game["shoot_timer"] > 0:
        game["shoot_timer"] -= 1
    if keys[pygame.K_j] and game["shoot_timer"] == 0:
        game["bullets"].append([game["x"] + game["facing"] * 20, game["y"] - 32, game["facing"] * BULLET_SPEED])
        game["shoot_timer"] = 5 if game["rapid"] else SHOOT_DELAY
    if game["hurt_timer"] > 0:
        game["hurt_timer"] -= 1


def update_camera():
    goal = game["x"] - WIDTH // 3
    goal = max(game["camera"], min(goal, LEVEL_LENGTH))      # only ever forward, and it stops at the boss arena
    game["camera"] = goal


def update_enemies():
    # new robots walk in from the right side of the screen (until you reach the boss)
    if game["boss"] is None:
        game["spawn_timer"] += 1
        if game["spawn_timer"] >= ENEMY_EVERY:
            game["spawn_timer"] = 0
            game["enemies"].append({"x": game["camera"] + WIDTH + 30, "hp": 3, "shoot": random.randint(40, 120)})
    for e in game["enemies"]:
        e["x"] -= 1.6
        e["shoot"] -= 1
        if e["shoot"] <= 0:                       # every so often a robot fires at you
            e["shoot"] = random.randint(90, 160)
            direction = -1 if game["x"] < e["x"] else 1
            game["enemy_bullets"].append([e["x"], GROUND_Y - 30, direction * 6, 0.0])
        if pygame.Rect(e["x"] - 18, GROUND_Y - 44, 36, 44).colliderect(player_rect()):
            hurt_player()
    game["enemies"] = [e for e in game["enemies"] if e["hp"] > 0 and e["x"] > game["camera"] - 100]

    # the boss appears when the camera reaches the end of the level
    if game["boss"] is None and game["camera"] >= LEVEL_LENGTH:
        game["boss"] = {"x": LEVEL_LENGTH + WIDTH - 140, "y": GROUND_Y, "hp": BOSS_HP, "timer": 0, "dir": -1}
    b = game["boss"]
    if b is not None and b["hp"] > 0:
        b["timer"] += 1
        b["x"] += b["dir"] * 1.5                  # it paces back and forth across the right half of the arena
        if b["x"] < LEVEL_LENGTH + WIDTH // 2 or b["x"] > LEVEL_LENGTH + WIDTH - 80:
            b["dir"] *= -1
        if b["timer"] % 50 == 0:                  # a fan of three shots
            for vy in (-2.0, 0.0, 2.0):
                game["enemy_bullets"].append([b["x"] - 50, GROUND_Y - 70, -7, vy])
        if b["timer"] % 150 == 0:                 # and every so often it jumps!
            b["y"] = GROUND_Y - 1
            b["vy"] = -13
        if "vy" in b:
            b["vy"] += GRAVITY
            b["y"] += b["vy"]
            if b["y"] >= GROUND_Y:
                b["y"] = GROUND_Y
                del b["vy"]
        if pygame.Rect(b["x"] - 50, b["y"] - 120, 100, 120).colliderect(player_rect()):
            hurt_player()


def update_bullets():
    for bl in game["bullets"]:
        bl[0] += bl[2]
        hit = False
        for e in game["enemies"]:
            if pygame.Rect(e["x"] - 18, GROUND_Y - 44, 36, 44).collidepoint(bl[0], bl[1]):
                e["hp"] -= 1
                hit = True
                if e["hp"] <= 0:
                    game["score"] += 100
                    if random.random() < 0.15:        # sometimes a robot drops a RAPID FIRE pickup (R) or an extra life (+)
                        game["pickups"].append({"x": e["x"], "kind": random.choice(["rapid", "life"])})
                break
        b = game["boss"]
        if not hit and b is not None and b["hp"] > 0 and pygame.Rect(b["x"] - 50, b["y"] - 120, 100, 120).collidepoint(bl[0], bl[1]):
            b["hp"] -= 1
            hit = True
            if b["hp"] <= 0:
                game["score"] += 5000
                game["state"] = "win"
        if hit:
            bl[0] = -99999                            # (marks it to be removed below)
    game["bullets"] = [bl for bl in game["bullets"] if game["camera"] - 50 < bl[0] < game["camera"] + WIDTH + 50]

    for eb in game["enemy_bullets"]:
        eb[0] += eb[2]
        eb[1] += eb[3]
        if player_rect().collidepoint(eb[0], eb[1]):
            hurt_player()
            eb[0] = -99999
    game["enemy_bullets"] = [eb for eb in game["enemy_bullets"] if game["camera"] - 50 < eb[0] < game["camera"] + WIDTH + 50 and 0 < eb[1] < HEIGHT]

    for pk in game["pickups"]:
        if pygame.Rect(pk["x"] - 12, GROUND_Y - 40, 24, 24).colliderect(player_rect()):
            if pk["kind"] == "rapid":
                game["rapid"] = True
            else:
                game["lives"] += 1
            pk["x"] = -99999
    game["pickups"] = [pk for pk in game["pickups"] if pk["x"] > game["camera"] - 50]


def draw():
    cam = game["camera"]
    screen.fill(SKY)
    for i in range(12):                          # far-away buildings that scroll slower than you (it looks deeper)
        bx = (i * 160 - cam * 0.3) % (WIDTH + 160) - 160
        pygame.draw.rect(screen, (55, 60, 90), (bx, 300 - (i * 37) % 120, 110, 300))
    pygame.draw.rect(screen, GROUND, (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))

    for pk in game["pickups"]:
        color = (255, 230, 90) if pk["kind"] == "rapid" else (90, 230, 120)
        pygame.draw.circle(screen, color, (int(pk["x"] - cam), GROUND_Y - 28), 12)
        label = font.render("R" if pk["kind"] == "rapid" else "+", True, (0, 0, 0))
        screen.blit(label, label.get_rect(center=(int(pk["x"] - cam), GROUND_Y - 28)))

    for e in game["enemies"]:
        x = int(e["x"] - cam)
        pygame.draw.rect(screen, ENEMY_COLOR, (x - 18, GROUND_Y - 44, 36, 44))
        pygame.draw.rect(screen, (255, 230, 90), (x - 12, GROUND_Y - 36, 8, 6))      # its eye

    b = game["boss"]
    if b is not None and b["hp"] > 0:
        x = int(b["x"] - cam)
        pygame.draw.rect(screen, BOSS_COLOR, (x - 50, int(b["y"]) - 120, 100, 120))
        pygame.draw.rect(screen, (255, 60, 60), (x - 40, int(b["y"]) - 100, 26, 12))
        pygame.draw.rect(screen, (40, 40, 40), (WIDTH // 2 - 200, 20, 400, 18))     # the boss's health bar
        pygame.draw.rect(screen, BOSS_COLOR, (WIDTH // 2 - 200, 20, int(400 * b["hp"] / BOSS_HP), 18))
        title = font.render("THE IRON BOSS", True, (255, 255, 255))
        screen.blit(title, title.get_rect(center=(WIDTH // 2, 52)))

    if game["hurt_timer"] % 10 < 5:              # blink while you can't be hit
        r = player_rect().move(-cam, 0)
        pygame.draw.rect(screen, PLAYER_COLOR, r)
        gun_x = r.centerx + game["facing"] * 14
        pygame.draw.rect(screen, (50, 50, 50), (min(gun_x, gun_x + game["facing"] * 18), r.y + 16, 18, 6))

    for bl in game["bullets"]:
        pygame.draw.circle(screen, BULLET_COLOR, (int(bl[0] - cam), int(bl[1])), 4)
    for eb in game["enemy_bullets"]:
        pygame.draw.circle(screen, ENEMY_BULLET_COLOR, (int(eb[0] - cam), int(eb[1])), 5)

    hud = font.render(f"LIVES: {game['lives']}    SCORE: {game['score']}" + ("    RAPID FIRE!" if game["rapid"] else ""), True, (255, 255, 255))
    screen.blit(hud, (16, 16))
    if game["state"] != "playing":
        text = "YOU WIN!" if game["state"] == "win" else "GAME OVER"
        big = big_font.render(text, True, (255, 230, 90) if game["state"] == "win" else (255, 80, 80))
        screen.blit(big, big.get_rect(center=(WIDTH // 2, HEIGHT // 2 - 30)))
        small = font.render("Press R to play again", True, (255, 255, 255))
        screen.blit(small, small.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 30)))
    pygame.display.flip()


running = True
async def _web_main():
    global event, game, keys, running
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pass                                        # (website: Esc doesn't quit)
                elif event.key == pygame.K_r and game["state"] != "playing":
                    game = new_game()
        if game["state"] == "playing":
            keys = pygame.key.get_pressed()
            update_player(keys)
            update_camera()
            update_enemies()
            update_bullets()
        draw()
        clock.tick(60)

    pygame.quit()



asyncio.run(_web_main())
