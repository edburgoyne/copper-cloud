"""IRON VANGUARD - HOLIDAY EDITION (a smaller Iron Vanguard, between the full game and Iron Vanguard Simple).

THE SAME CODE makes two games: change THEME below to "halloween" or "christmas".
(contra_halloween.py and contra_christmas.py are this file with THEME set to each one.)

3 levels with a boss at the end of each, 4 kinds of enemies, weapon pickups (including the super-rare ANNIHILATOR),
collectibles, 1 or 2 players.

Controls:
    Player 1:  A / D move, W or SPACE jump (twice for a double jump), mouse aim, hold click (or J) to shoot
    Player 2:  LEFT / RIGHT move, UP jump, RIGHT CTRL shoot (aims by itself)
    Menu:      1 = one player, 2 = two players      P = pause      R = play again      ESC = quit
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
            return "copper-cloud:iron-vanguard-christmas:" + _web_os.path.basename(str(p))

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
import math
import random
import sys

import pygame

THEME = "christmas"            # "halloween" or "christmas"

pygame.init()
WIDTH, HEIGHT = 960, 600
GROUND_Y = 520                 # (y grows DOWNWARD: the ground is near the bottom)
FPS = 60
GRAVITY = 0.6
JUMP_SPEED = -12.5
RUN_SPEED = 4.6
LEVEL_WIDTH = 5200             # how long each level is, before the boss arena
ARENA_WIDTH = 900
START_LIVES = 3
MAX_HP = 100
INVULN_FRAMES = 90             # after getting hit (or respawning) you blink and can't be hurt

# ---- weapons: damage, frames between shots, bullet speed, how many bullets ----
WEAPONS = {
    "pistol": {"damage": 8, "cooldown": 18, "speed": 10, "shots": 1},
    "spread": {"damage": 7, "cooldown": 20, "speed": 10, "shots": 3},
    "rapid": {"damage": 5, "cooldown": 6, "speed": 13, "shots": 1},
    "laser": {"damage": 18, "cooldown": 24, "speed": 20, "shots": 1},
    "annihilator": {"damage": 99999, "cooldown": 10, "speed": 22, "shots": 1},   # ONE shot kills any enemy (3 hits for a boss)
}
WEAPON_DROPS = {"spread": 5, "rapid": 4, "laser": 4, "annihilator": 0.4}         # (how likely each one is: the ANNIHILATOR is the rarest)
ANNIHILATOR_BOSS_SHARE = 0.34

# ---------------------------------------------------------------------------
# THE TWO THEMES. Everything that makes the games different is in here.
# ---------------------------------------------------------------------------
THEMES = {
    "halloween": {
        "title": "IRON VANGUARD", "subtitle": "HALLOWEEN NIGHT", "title_color": (255, 140, 40), "accent": (170, 80, 220),
        "story": "The pumpkins have come alive and the dead are walking. Fight your way to the haunted mansion!",
        "collect": "CANDY", "collect_plural": "CANDY", "health": "POTION", "ambient": "leaves",
        "weapon_names": {"pistol": "PISTOL", "spread": "CANDY CORN SPREAD", "rapid": "BAT RAPID", "laser": "GHOST LASER", "annihilator": "ANNIHILATOR"},
        "enemy_names": {"walker": "ZOMBIE", "flyer": "BAT", "shooter": "SKELETON", "jumper": "PUMPKIN HEAD"},
        "levels": [
            {"name": "THE PUMPKIN PATCH", "sky": ((18, 10, 38), (110, 50, 60)), "ground": (52, 38, 28), "ground_top": (90, 60, 34), "decor": "pumpkins",
             "boss": "jack", "boss_name": "KING JACK-O'-LANTERN", "moon": True},
            {"name": "THE HAUNTED WOODS", "sky": ((8, 18, 26), (40, 70, 66)), "ground": (30, 36, 32), "ground_top": (54, 70, 52), "decor": "deadtrees",
             "boss": "witch", "boss_name": "THE SWAMP WITCH", "moon": True},
            {"name": "THE SPOOKY MANSION", "sky": ((22, 4, 26), (80, 24, 70)), "ground": (40, 30, 40), "ground_top": (78, 54, 72), "decor": "mansion",
             "boss": "vampire", "boss_name": "COUNT NIGHTFANG", "moon": True},
        ],
        "win": ["The last bat flies away...", "The pumpkins go back to being pumpkins.", "HAPPY HALLOWEEN, VANGUARD!"],
    },
    "christmas": {
        "title": "IRON VANGUARD", "subtitle": "CHRISTMAS EVE", "title_color": (240, 60, 60), "accent": (60, 200, 110),
        "story": "Evil snowmen and rogue toys have taken over the North. Save the presents before Christmas morning!",
        "collect": "PRESENT", "collect_plural": "PRESENTS", "health": "COCOA", "ambient": "snow",
        "weapon_names": {"pistol": "PISTOL", "spread": "SNOWBALL SPREAD", "rapid": "CANDY CANE RAPID", "laser": "NORTHERN LIGHTS LASER", "annihilator": "ANNIHILATOR"},
        "enemy_names": {"walker": "EVIL SNOWMAN", "flyer": "EVIL ORNAMENT", "shooter": "TOY SOLDIER", "jumper": "ROBO ELF"},
        "levels": [
            {"name": "THE SNOWY VILLAGE", "sky": ((14, 20, 50), (70, 90, 140)), "ground": (200, 210, 225), "ground_top": (245, 248, 255), "decor": "houses",
             "boss": "golem", "boss_name": "THE SNOW GOLEM", "moon": True},
            {"name": "THE ICE CAVERNS", "sky": ((10, 30, 50), (60, 120, 150)), "ground": (120, 160, 190), "ground_top": (190, 225, 245), "decor": "icicles",
             "boss": "dragon", "boss_name": "THE FROST DRAGON", "moon": False},
            {"name": "THE TOY FACTORY", "sky": ((40, 14, 18), (110, 40, 40)), "ground": (70, 50, 40), "ground_top": (120, 90, 60), "decor": "factory",
             "boss": "toyking", "boss_name": "THE TOY TYRANT", "moon": False},
        ],
        "win": ["The last evil snowman melts away...", "Every present is safe under the tree.", "MERRY CHRISTMAS, VANGUARD!"],
    },
}
T = THEMES[THEME]
BOSS_STYLE = ["brute", "flyer", "trickster"]      # how each level's boss fights: walks & stomps / flies & bombs / teleports & rings

WHITE = (255, 255, 255)
DIM = (180, 186, 205)
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption(f"{T['title']}: {T['subtitle']}")
clock = pygame.time.Clock()
font_tiny = pygame.font.SysFont("Arial", 14, bold=True)
font_small = pygame.font.SysFont("Arial", 18, bold=True)
font_med = pygame.font.SysFont("Arial", 30, bold=True)
font_big = pygame.font.SysFont("Arial", 64, bold=True)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ---------------------------------------------------------------------------
# Players
# ---------------------------------------------------------------------------
P1_KEYS = {"left": [pygame.K_a], "right": [pygame.K_d], "jump": [pygame.K_w, pygame.K_SPACE], "shoot": [pygame.K_j]}
P2_KEYS = {"left": [pygame.K_LEFT], "right": [pygame.K_RIGHT], "jump": [pygame.K_UP], "shoot": [pygame.K_RCTRL]}
PLAYER_COLORS = [(70, 140, 255), (255, 110, 90)]


class Player:
    def __init__(self, num, x):
        self.num = num
        self.keys = P1_KEYS if num == 0 else P2_KEYS
        self.color = PLAYER_COLORS[num]
        self.x, self.y = x, GROUND_Y
        self.vx = self.vy = 0.0
        self.on_ground = True
        self.jumps = 0
        self.facing = 1
        self.aim = 0.0
        self.hp = MAX_HP
        self.lives = START_LIVES
        self.weapon = "pistol"
        self.cooldown = 0
        self.invuln = INVULN_FRAMES
        self.alive = True             # False = out of lives
        self.walk = 0.0
        self.jump_was_held = False

    def rect(self):
        return pygame.Rect(self.x - 13, self.y - 48, 26, 48)

    def update(self, keys, game, mouse_aim, mouse_down):
        if not self.alive:
            return
        held = lambda name: any(keys[k] for k in self.keys[name])
        move = held("right") - held("left")
        self.vx = move * RUN_SPEED
        if move:
            self.facing = move
            self.walk += 0.3
        jump = held("jump")
        if jump and not self.jump_was_held and self.jumps < 2:          # (a second press in the air = double jump)
            self.vy = JUMP_SPEED * (1 if self.jumps == 0 else 0.85)
            self.jumps += 1
            self.on_ground = False
        self.jump_was_held = jump
        self.vy += GRAVITY
        self.x += self.vx
        prev_y = self.y
        self.y += self.vy
        self.on_ground = False
        if self.y >= GROUND_Y:
            self.y, self.vy, self.on_ground = GROUND_Y, 0, True
        elif self.vy > 0:
            for p in game.platforms:                                  # land on platforms (you can jump up through them)
                if prev_y <= p.top <= self.y and p.left - 10 < self.x < p.right + 10:
                    self.y, self.vy, self.on_ground = p.top, 0, True
                    break
        if self.on_ground:
            self.jumps = 0
        left = game.cam_x + 16
        right = (game.level_end + ARENA_WIDTH - 16) if game.boss_active else game.cam_x + WIDTH - 16
        if game.boss_active:
            left = max(left, game.level_end + 16)
        self.x = clamp(self.x, left, right)
        # aiming: player 1 with the mouse, player 2 at the nearest enemy
        if self.num == 0:
            self.aim = math.atan2(mouse_aim[1] - (self.y - 30), mouse_aim[0] + game.cam_x - self.x)
            shooting = mouse_down or held("shoot")
        else:
            target = game.nearest_enemy(self.x, self.y)
            self.aim = math.atan2(target[1] - (self.y - 30), target[0] - self.x) if target else (0 if self.facing > 0 else math.pi)
            shooting = held("shoot")
        if math.cos(self.aim) != 0:
            self.facing = 1 if math.cos(self.aim) > 0 else -1
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.invuln > 0:
            self.invuln -= 1
        if shooting and self.cooldown <= 0:
            self.shoot(game)

    def shoot(self, game):
        w = WEAPONS[self.weapon]
        self.cooldown = w["cooldown"]
        n = w["shots"]
        for i in range(n):
            a = self.aim + (i - (n - 1) / 2) * 0.22
            bx, by = self.x + math.cos(self.aim) * 24, self.y - 30 + math.sin(self.aim) * 24
            game.bullets.append(Bullet(bx, by, a, w["speed"], w["damage"], "player", self.weapon))

    def hurt(self, amount, game):
        if self.invuln > 0 or not self.alive:
            return
        self.hp -= amount
        self.invuln = 40
        game.shake = max(game.shake, 5)
        if self.hp <= 0:
            game.burst(self.x, self.y - 24, self.color, 30)
            self.lives -= 1
            self.weapon = "pistol"
            if self.lives <= 0:
                self.alive = False
            else:                                                     # back in, a little behind the action
                self.hp = MAX_HP
                self.invuln = INVULN_FRAMES
                self.x = game.cam_x + 120
                self.y, self.vy = GROUND_Y - 200, 0

    def draw(self, surf, cam):
        if not self.alive or (self.invuln > 0 and self.invuln % 8 < 4):
            return
        x, y = int(self.x - cam), int(self.y)
        sw = int(math.sin(self.walk) * 4) if self.on_ground and self.vx else 0
        pygame.draw.ellipse(surf, (0, 0, 0), (x - 14, GROUND_Y - 4, 28, 8)) if self.y > GROUND_Y - 4 else None
        pygame.draw.rect(surf, (40, 40, 60), (x - 9, y - 18 + sw, 7, 18))            # legs
        pygame.draw.rect(surf, (40, 40, 60), (x + 2, y - 18 - sw, 7, 18))
        pygame.draw.rect(surf, self.color, (x - 11, y - 40, 22, 24), border_radius=5)  # body
        pygame.draw.circle(surf, (235, 200, 170), (x, y - 47), 9)                       # head
        pygame.draw.rect(surf, (40, 40, 60), (x + 2 * self.facing - 5, y - 50, 10, 4))  # visor
        if THEME == "halloween":                                                        # a witch hat...
            pygame.draw.polygon(surf, (40, 20, 60), [(x - 13, y - 53), (x + 13, y - 53), (x - 3 * self.facing, y - 76)])
            pygame.draw.rect(surf, (255, 140, 40), (x - 9, y - 57, 18, 4))
        else:                                                                           # ...or a Santa hat
            pygame.draw.polygon(surf, (220, 40, 40), [(x - 11, y - 53), (x + 11, y - 53), (x - 14 * self.facing, y - 66)])
            pygame.draw.rect(surf, WHITE, (x - 11, y - 56, 22, 5), border_radius=2)
            pygame.draw.circle(surf, WHITE, (x - 14 * self.facing, y - 66), 4)
        gx, gy = x + math.cos(self.aim) * 24, y - 30 + math.sin(self.aim) * 24          # the gun
        col = (255, 70, 230) if self.weapon == "annihilator" else (50, 50, 55)
        pygame.draw.line(surf, col, (x, y - 30), (gx, gy), 6)


# ---------------------------------------------------------------------------
# Bullets, pickups, enemies
# ---------------------------------------------------------------------------
BULLET_COLORS = {"pistol": (255, 230, 120), "spread": (255, 160, 60), "rapid": (255, 255, 160), "laser": (140, 230, 255), "annihilator": (255, 70, 230),
                 "enemy": (255, 80, 80), "boss": (255, 120, 40)}


class Bullet:
    def __init__(self, x, y, angle, speed, damage, owner, kind):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.damage, self.owner, self.kind = damage, owner, kind
        self.alive = True
        self.life = 120
        self.gravity = 0.0

    def update(self):
        self.vy += self.gravity
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.life <= 0 or self.y > GROUND_Y + 10 or self.y < -60:
            self.alive = False

    def draw(self, surf, cam):
        x, y = int(self.x - cam), int(self.y)
        col = BULLET_COLORS.get(self.kind, WHITE)
        if self.kind in ("laser", "annihilator"):
            pygame.draw.line(surf, col, (x, y), (x - self.vx * 1.4, y - self.vy * 1.4), 6 if self.kind == "annihilator" else 4)
            pygame.draw.circle(surf, WHITE, (x, y), 3)
        elif self.owner == "player":
            pygame.draw.circle(surf, col, (x, y), 4)
        elif THEME == "christmas":                                    # enemy shots: snowballs...
            pygame.draw.circle(surf, (235, 245, 255), (x, y), 6)
            pygame.draw.circle(surf, (170, 200, 230), (x, y), 6, 2)
        else:                                                         # ...or little cursed flames
            pygame.draw.circle(surf, (120, 255, 120) if self.kind == "enemy" else col, (x, y), 6)
            pygame.draw.circle(surf, (230, 255, 200), (x, y), 3)


class Pickup:
    """A weapon crate, a health drink, or a collectible (candy / presents)."""

    def __init__(self, x, y, kind):
        self.x, self.y, self.kind = x, y, kind
        self.vy = -4
        self.t = random.uniform(0, 6)
        self.alive = True

    def update(self, game):
        self.t += 0.1
        self.vy = min(8, self.vy + 0.4)
        self.y = min(GROUND_Y - 12, self.y + self.vy)
        for p in game.platforms:
            if p.left < self.x < p.right and abs(self.y - (p.top - 12)) < 9 and self.vy >= 0:
                self.y, self.vy = p.top - 12, 0

    def draw(self, surf, cam):
        x, y = int(self.x - cam), int(self.y + math.sin(self.t) * 3)
        if self.kind == "collect":
            if THEME == "halloween":                                  # a wrapped candy
                pygame.draw.circle(surf, (255, 140, 40), (x, y), 7)
                pygame.draw.polygon(surf, (255, 200, 80), [(x - 7, y), (x - 14, y - 6), (x - 14, y + 6)])
                pygame.draw.polygon(surf, (255, 200, 80), [(x + 7, y), (x + 14, y - 6), (x + 14, y + 6)])
            else:                                                     # a present
                pygame.draw.rect(surf, (220, 40, 40), (x - 9, y - 9, 18, 18))
                pygame.draw.rect(surf, (255, 220, 80), (x - 2, y - 9, 4, 18))
                pygame.draw.rect(surf, (255, 220, 80), (x - 9, y - 2, 18, 4))
        elif self.kind == "health":
            col = (120, 60, 200) if THEME == "halloween" else (130, 80, 50)
            pygame.draw.rect(surf, col, (x - 8, y - 8, 16, 18), border_radius=4)
            pygame.draw.rect(surf, WHITE, (x - 4, y - 12, 8, 5))
            pygame.draw.line(surf, (255, 90, 110), (x - 4, y + 1), (x + 4, y + 1), 3)
            pygame.draw.line(surf, (255, 90, 110), (x, y - 3), (x, y + 5), 3)
        else:                                                         # a weapon crate (the ANNIHILATOR glows pink)
            col = BULLET_COLORS[self.kind]
            glow = pygame.Surface((44, 44), pygame.SRCALPHA)
            pygame.draw.circle(glow, col + (70,), (22, 22), 20)
            surf.blit(glow, (x - 22, y - 22))
            pygame.draw.rect(surf, (60, 60, 70), (x - 11, y - 11, 22, 22), border_radius=4)
            pygame.draw.rect(surf, col, (x - 11, y - 11, 22, 22), 3, border_radius=4)
            letter = font_tiny.render(self.kind[0].upper(), True, col)
            surf.blit(letter, (x - letter.get_width() // 2, y - 8))


ENEMY_STATS = {"walker": (30, 1.1), "flyer": (16, 2.0), "shooter": (24, 0.0), "jumper": (22, 2.4)}       # (health, speed)


class Enemy:
    def __init__(self, kind, x, y=GROUND_Y, level=0):
        self.kind = kind
        self.x, self.y = x, y
        hp, self.speed = ENEMY_STATS[kind]
        self.hp = self.max_hp = hp * (1 + 0.35 * level)
        self.alive = True
        self.awake = False
        self.timer = random.randint(0, 90)
        self.vy = 0.0
        self.flash = 0
        self.home_y = y
        self.facing = -1

    def rect(self):
        if self.kind == "flyer":
            return pygame.Rect(self.x - 16, self.y - 12, 32, 24)
        return pygame.Rect(self.x - 15, self.y - 40, 30, 40)

    def update(self, game):
        if not self.awake:
            if abs(self.x - game.cam_x - WIDTH / 2) < WIDTH / 2 + 60:
                self.awake = True
            return
        self.timer += 1
        if self.flash:
            self.flash -= 1
        target = game.nearest_player(self.x)
        if target is None:
            return
        dx = target.x - self.x
        self.facing = 1 if dx > 0 else -1
        if self.kind == "walker":
            self.x += self.speed * self.facing
        elif self.kind == "flyer":                                    # swoops toward you in a wave
            self.x += self.speed * self.facing * 0.8
            self.y = self.home_y + math.sin(self.timer * 0.05) * 60 + (target.y - 60 - self.home_y) * 0.3
        elif self.kind == "shooter":                                  # stands still and shoots at you
            if self.timer % 110 == 0 and abs(dx) < 650:
                a = math.atan2(target.y - 30 - (self.y - 30), dx)
                game.bullets.append(Bullet(self.x, self.y - 30, a, 5.5, 10, "enemy", "enemy"))
        elif self.kind == "jumper":                                   # hops toward you
            self.vy += GRAVITY
            self.y += self.vy
            if self.y >= GROUND_Y:
                self.y, self.vy = GROUND_Y, 0
                if self.timer % 50 == 0:
                    self.vy = -11
            if self.y < GROUND_Y:
                self.x += self.speed * self.facing
        for p in game.players:                                        # touching an enemy hurts
            if p.alive and p.rect().colliderect(self.rect()):
                p.hurt(15, game)

    def hurt(self, amount, game):
        self.hp -= amount
        self.flash = 5
        if self.hp <= 0 and self.alive:
            self.alive = False
            game.score += 100
            game.burst(self.x, self.y - 20, (255, 180, 80), 14)
            r = random.random()                                       # sometimes they drop something
            if r < 0.10:
                game.pickups.append(Pickup(self.x, self.y - 30, random.choices(list(WEAPON_DROPS), weights=list(WEAPON_DROPS.values()))[0]))
            elif r < 0.17:
                game.pickups.append(Pickup(self.x, self.y - 30, "health"))
            elif r < 0.45:
                game.pickups.append(Pickup(self.x, self.y - 30, "collect"))

    def draw(self, surf, cam):
        x, y = int(self.x - cam), int(self.y)
        f = self.facing
        hot = self.flash > 0
        if THEME == "halloween":
            if self.kind == "walker":                                 # ZOMBIE
                c = WHITE if hot else (110, 170, 100)
                pygame.draw.rect(surf, (70, 60, 90), (x - 9, y - 16, 18, 16))
                pygame.draw.rect(surf, (90, 70, 60) if not hot else WHITE, (x - 11, y - 36, 22, 22))
                pygame.draw.circle(surf, c, (x, y - 44), 10)
                pygame.draw.line(surf, c, (x, y - 30), (x + 22 * f, y - 32), 5)
                pygame.draw.circle(surf, (255, 40, 40), (x + 4 * f, y - 46), 2)
            elif self.kind == "flyer":                                # BAT
                c = WHITE if hot else (40, 30, 50)
                flap = math.sin(self.timer * 0.4) * 10
                pygame.draw.polygon(surf, c, [(x, y), (x - 22, y - 8 - flap), (x - 12, y + 2), (x - 26, y + 4)])
                pygame.draw.polygon(surf, c, [(x, y), (x + 22, y - 8 - flap), (x + 12, y + 2), (x + 26, y + 4)])
                pygame.draw.circle(surf, c, (x, y), 8)
                pygame.draw.circle(surf, (255, 60, 60), (x - 3, y - 2), 2)
                pygame.draw.circle(surf, (255, 60, 60), (x + 3, y - 2), 2)
            elif self.kind == "shooter":                              # SKELETON (with a bow)
                c = WHITE if hot else (225, 225, 215)
                pygame.draw.line(surf, c, (x - 5, y), (x - 3, y - 16), 3)
                pygame.draw.line(surf, c, (x + 5, y), (x + 3, y - 16), 3)
                pygame.draw.rect(surf, c, (x - 8, y - 34, 16, 18), 3)
                pygame.draw.circle(surf, c, (x, y - 42), 9)
                pygame.draw.circle(surf, (30, 30, 30), (x - 3, y - 43), 2)
                pygame.draw.circle(surf, (30, 30, 30), (x + 3, y - 43), 2)
                pygame.draw.arc(surf, (140, 100, 60), (x + 4 * f - 10, y - 44, 20, 30), -1.4 if f > 0 else 1.7, 1.4 if f > 0 else 4.6, 3)
            else:                                                     # PUMPKIN HEAD
                c = WHITE if hot else (255, 140, 40)
                pygame.draw.rect(surf, (50, 90, 40), (x - 6, y - 14, 12, 14))
                pygame.draw.ellipse(surf, c, (x - 16, y - 40, 32, 28))
                pygame.draw.rect(surf, (70, 110, 40), (x - 2, y - 46, 4, 8))
                pygame.draw.polygon(surf, (60, 20, 0), [(x - 8, y - 30), (x - 3, y - 30), (x - 5, y - 35)])
                pygame.draw.polygon(surf, (60, 20, 0), [(x + 3, y - 30), (x + 8, y - 30), (x + 5, y - 35)])
                pygame.draw.line(surf, (60, 20, 0), (x - 8, y - 22), (x + 8, y - 22), 3)
        else:
            if self.kind == "walker":                                 # EVIL SNOWMAN
                c = WHITE if not hot else (255, 200, 200)
                pygame.draw.circle(surf, c, (x, y - 14), 15)
                pygame.draw.circle(surf, c, (x, y - 38), 11)
                pygame.draw.polygon(surf, (255, 140, 40), [(x, y - 38), (x + 14 * f, y - 36), (x, y - 34)])
                pygame.draw.line(surf, (200, 40, 40), (x - 6, y - 44), (x - 2, y - 42), 3)
                pygame.draw.line(surf, (200, 40, 40), (x + 6, y - 44), (x + 2, y - 42), 3)
                pygame.draw.rect(surf, (30, 30, 30), (x - 10, y - 54, 20, 6))
            elif self.kind == "flyer":                                # EVIL ORNAMENT
                c = WHITE if hot else (200, 40, 60)
                pygame.draw.circle(surf, c, (x, y), 13)
                pygame.draw.rect(surf, (220, 190, 80), (x - 4, y - 18, 8, 6))
                pygame.draw.line(surf, (255, 220, 120), (x - 12, y + 1), (x + 12, y + 1), 2)
                pygame.draw.circle(surf, (255, 255, 120), (x - 4, y - 3), 2)
                pygame.draw.circle(surf, (255, 255, 120), (x + 4, y - 3), 2)
            elif self.kind == "shooter":                              # TOY SOLDIER
                c = WHITE if hot else (200, 40, 50)
                pygame.draw.rect(surf, (30, 40, 90), (x - 8, y - 16, 16, 16))
                pygame.draw.rect(surf, c, (x - 10, y - 36, 20, 20))
                pygame.draw.circle(surf, (240, 210, 180), (x, y - 42), 8)
                pygame.draw.rect(surf, (30, 30, 30), (x - 8, y - 60, 16, 14))
                pygame.draw.line(surf, (90, 70, 50), (x, y - 30), (x + 22 * f, y - 32), 4)
            else:                                                     # ROBO ELF
                c = WHITE if hot else (60, 170, 80)
                pygame.draw.rect(surf, (150, 150, 165), (x - 9, y - 30, 18, 26), border_radius=4)
                pygame.draw.rect(surf, c, (x - 10, y - 22, 20, 8))
                pygame.draw.polygon(surf, c, [(x - 10, y - 30), (x + 10, y - 30), (x + 14 * f, y - 46)])
                pygame.draw.circle(surf, (255, 60, 60), (x + 4 * f, y - 25), 3)
                pygame.draw.rect(surf, (90, 90, 100), (x - 8, y - 4, 6, 4))
                pygame.draw.rect(surf, (90, 90, 100), (x + 2, y - 4, 6, 4))
        if self.hp < self.max_hp:
            pygame.draw.rect(surf, (40, 0, 0), (x - 16, y - 66 if self.kind != "flyer" else y - 24, 32, 4))
            pygame.draw.rect(surf, (255, 60, 60), (x - 16, y - 66 if self.kind != "flyer" else y - 24, int(32 * self.hp / self.max_hp), 4))


class Boss:
    """The boss at the end of a level. Each level's boss fights its own way (see BOSS_STYLE) and looks like its theme."""

    def __init__(self, level, x):
        info = T["levels"][level]
        self.look, self.name, self.style = info["boss"], info["boss_name"], BOSS_STYLE[level]
        self.x, self.y = x, GROUND_Y
        self.hp = self.max_hp = 700 + 400 * level
        self.alive = True
        self.timer = 0
        self.flash = 0
        self.vy = 0.0
        self.facing = -1
        self.home = x
        self.w, self.h = 90, 110

    def rect(self):
        return pygame.Rect(self.x - self.w / 2, self.y - self.h, self.w, self.h)

    def update(self, game):
        self.timer += 1
        if self.flash:
            self.flash -= 1
        target = game.nearest_player(self.x)
        if target is None:
            return
        dx = target.x - self.x
        self.facing = 1 if dx > 0 else -1
        angry = self.hp < self.max_hp / 2
        t = self.timer
        if self.style == "brute":                                     # walks at you, jumps, and fires fans of shots
            if self.y >= GROUND_Y:
                self.x += clamp(dx, -1.6, 1.6) * (1.4 if angry else 1)
                if t % 150 == 0:
                    self.vy = -14
            self.vy += GRAVITY
            self.y = min(GROUND_Y, self.y + self.vy)
            if self.y >= GROUND_Y and self.vy > 10:
                game.shake = 10
            if t % (60 if angry else 90) == 0:
                base = math.atan2(target.y - 30 - (self.y - 60), dx)
                for k in (-2, -1, 0, 1, 2):
                    game.bullets.append(Bullet(self.x, self.y - 60, base + k * 0.18, 5.5, 12, "boss", "boss"))
        elif self.style == "flyer":                                   # flies above you, drops bombs, swoops
            self.y = GROUND_Y - 260 + math.sin(t * 0.03) * 40
            want = target.x + math.sin(t * 0.02) * 220
            self.x += clamp(want - self.x, -3, 3)
            if t % (40 if angry else 60) == 0:
                b = Bullet(self.x, self.y + 10, math.pi / 2, 2, 14, "boss", "boss")
                b.gravity = 0.25
                game.bullets.append(b)
            if t % 120 == 0:
                a = math.atan2(target.y - 30 - self.y, dx)
                for k in (-1, 0, 1):
                    game.bullets.append(Bullet(self.x, self.y, a + k * 0.12, 6.5, 12, "boss", "boss"))
        else:                                                         # trickster: teleports, fires rings, calls helpers
            if t % (100 if angry else 140) == 0:
                game.burst(self.x, self.y - 50, (200, 120, 255), 20)
                self.x = clamp(target.x + random.choice((-1, 1)) * random.randint(200, 320), game.level_end + 80, game.level_end + ARENA_WIDTH - 80)
                game.burst(self.x, self.y - 50, (200, 120, 255), 20)
            if t % (70 if angry else 100) == 30:
                for k in range(12 if angry else 9):
                    a = k * math.tau / (12 if angry else 9) + t * 0.01
                    game.bullets.append(Bullet(self.x, self.y - 60, a, 4, 10, "boss", "boss"))
            if t % 300 == 150 and len(game.enemies) < 6:
                for side in (-1, 1):
                    game.enemies.append(Enemy("flyer", self.x + side * 120, GROUND_Y - 200, 2))
        for p in game.players:
            if p.alive and p.rect().colliderect(self.rect()):
                p.hurt(20, game)

    def hurt(self, amount, game):
        self.hp -= amount
        self.flash = 4
        if self.hp <= 0 and self.alive:
            self.alive = False
            game.score += 5000
            for _ in range(5):
                game.burst(self.x + random.uniform(-50, 50), self.y - random.uniform(20, 100), (255, 200, 100), 25)
            game.shake = 20

    def draw(self, surf, cam):
        x, y = int(self.x - cam), int(self.y)
        hot = self.flash > 0
        t = self.timer
        L = self.look
        if L == "jack":                                               # KING JACK-O'-LANTERN: a giant crowned pumpkin on a vine body
            pygame.draw.rect(surf, (40, 90, 40), (x - 14, y - 50, 28, 50))
            c = WHITE if hot else (255, 130, 30)
            pygame.draw.ellipse(surf, c, (x - 55, y - 120, 110, 80))
            for k in (-30, 0, 30):
                pygame.draw.arc(surf, (200, 90, 10), (x + k - 18, y - 120, 36, 80), 1.2, 5.1, 3)
            glow = (255, 230, 90) if t % 20 < 10 else (255, 180, 40)
            pygame.draw.polygon(surf, glow, [(x - 30, y - 90), (x - 12, y - 90), (x - 21, y - 104)])
            pygame.draw.polygon(surf, glow, [(x + 12, y - 90), (x + 30, y - 90), (x + 21, y - 104)])
            pygame.draw.polygon(surf, glow, [(x - 32, y - 68), (x + 32, y - 68), (x + 20, y - 58), (x + 8, y - 66), (x - 8, y - 58), (x - 20, y - 66)])
            pygame.draw.polygon(surf, (255, 215, 60), [(x - 24, y - 118), (x - 24, y - 136), (x - 12, y - 126), (x, y - 140), (x + 12, y - 126), (x + 24, y - 136), (x + 24, y - 118)])
        elif L == "witch":                                            # THE SWAMP WITCH on her broom
            pygame.draw.line(surf, (120, 80, 40), (x - 60, y + 10), (x + 60, y - 4), 6)
            pygame.draw.polygon(surf, (200, 160, 60), [(x - 60, y + 10), (x - 84, y - 6), (x - 84, y + 26)])
            c = WHITE if hot else (60, 30, 80)
            pygame.draw.polygon(surf, c, [(x - 22, y + 4), (x + 22, y + 2), (x + 6, y - 50), (x - 8, y - 50)])
            pygame.draw.circle(surf, (120, 200, 90), (x, y - 58), 14)
            pygame.draw.polygon(surf, (30, 15, 40), [(x - 26, y - 66), (x + 26, y - 66), (x - 8, y - 112)])
            pygame.draw.circle(surf, (255, 240, 60), (x - 4 * self.facing, y - 60), 3)
            pygame.draw.polygon(surf, (90, 160, 70), [(x + 10 * self.facing, y - 58), (x + 22 * self.facing, y - 54), (x + 10 * self.facing, y - 52)])
        elif L == "vampire":                                          # COUNT NIGHTFANG with his big cape
            c = WHITE if hot else (30, 10, 30)
            spread = 30 + int(abs(math.sin(t * 0.05)) * 25)
            pygame.draw.polygon(surf, c, [(x, y - 110), (x - 30 - spread, y), (x + 30 + spread, y)])
            pygame.draw.polygon(surf, (150, 20, 30), [(x, y - 100), (x - 20 - spread // 2, y), (x + 20 + spread // 2, y)])
            pygame.draw.rect(surf, (40, 40, 50), (x - 16, y - 90, 32, 70))
            pygame.draw.circle(surf, (220, 220, 230), (x, y - 104), 16)
            pygame.draw.polygon(surf, (20, 10, 20), [(x - 16, y - 108), (x, y - 98), (x + 16, y - 108), (x, y - 124)])
            pygame.draw.circle(surf, (255, 30, 30), (x - 6, y - 104), 3)
            pygame.draw.circle(surf, (255, 30, 30), (x + 6, y - 104), 3)
            pygame.draw.polygon(surf, WHITE, [(x - 5, y - 94), (x - 2, y - 94), (x - 3, y - 88)])
            pygame.draw.polygon(surf, WHITE, [(x + 2, y - 94), (x + 5, y - 94), (x + 3, y - 88)])
        elif L == "golem":                                            # THE SNOW GOLEM: three huge snowballs, ice spikes and a top hat
            c = (255, 210, 210) if hot else (240, 246, 255)
            pygame.draw.circle(surf, c, (x, y - 34), 40)
            pygame.draw.circle(surf, c, (x, y - 92), 30)
            pygame.draw.circle(surf, c, (x, y - 138), 22)
            for k in (-1, 1):
                pygame.draw.polygon(surf, (160, 210, 240), [(x + k * 30, y - 100), (x + k * 70, y - 120), (x + k * 34, y - 86)])
            pygame.draw.polygon(surf, (255, 140, 40), [(x, y - 138), (x + 28 * self.facing, y - 134), (x, y - 130)])
            pygame.draw.circle(surf, (200, 30, 30), (x - 8, y - 144), 4)
            pygame.draw.circle(surf, (200, 30, 30), (x + 8, y - 144), 4)
            pygame.draw.rect(surf, (25, 25, 30), (x - 20, y - 178, 40, 24))
            pygame.draw.rect(surf, (25, 25, 30), (x - 28, y - 158, 56, 6))
            pygame.draw.rect(surf, (200, 30, 30), (x - 20, y - 162, 40, 5))
        elif L == "dragon":                                           # THE FROST DRAGON: icy wings flapping
            flap = math.sin(t * 0.15) * 30
            c = WHITE if hot else (120, 190, 230)
            pygame.draw.polygon(surf, (180, 225, 250), [(x - 10, y - 10), (x - 90, y - 50 - flap), (x - 40, y + 10)])
            pygame.draw.polygon(surf, (180, 225, 250), [(x + 10, y - 10), (x + 90, y - 50 - flap), (x + 40, y + 10)])
            pygame.draw.ellipse(surf, c, (x - 40, y - 24, 80, 44))
            hx = x + 50 * self.facing
            pygame.draw.circle(surf, c, (hx, y - 18), 18)
            pygame.draw.polygon(surf, c, [(hx, y - 26), (hx + 30 * self.facing, y - 14), (hx, y - 6)])
            pygame.draw.circle(surf, (40, 80, 255), (hx + 4 * self.facing, y - 22), 4)
            pygame.draw.polygon(surf, WHITE, [(hx - 6, y - 34), (hx - 12, y - 50), (hx, y - 36)])
            pygame.draw.line(surf, c, (x - 40 * self.facing, y), (x - 80 * self.facing, y + 20), 8)
        else:                                                         # THE TOY TYRANT: a giant wind-up nutcracker-style robot
            c = WHITE if hot else (200, 30, 40)
            pygame.draw.rect(surf, (30, 30, 80), (x - 26, y - 40, 20, 40))
            pygame.draw.rect(surf, (30, 30, 80), (x + 6, y - 40, 20, 40))
            pygame.draw.rect(surf, c, (x - 34, y - 100, 68, 62), border_radius=8)
            for k in range(3):
                pygame.draw.circle(surf, (255, 215, 60), (x, y - 88 + k * 18), 4)
            pygame.draw.rect(surf, (240, 210, 180), (x - 22, y - 140, 44, 40))
            pygame.draw.rect(surf, (20, 20, 20), (x - 26, y - 176, 52, 38))
            pygame.draw.rect(surf, (255, 215, 60), (x - 26, y - 146, 52, 6))
            pygame.draw.circle(surf, (40, 120, 255), (x - 9, y - 124), 5)
            pygame.draw.circle(surf, (40, 120, 255), (x + 9, y - 124), 5)
            pygame.draw.rect(surf, WHITE, (x - 14, y - 112, 28, 8))
            key = t * 0.1                                             # the wind-up key in its back turns
            pygame.draw.line(surf, (200, 200, 210), (x - 34 * self.facing, y - 70), (x - 34 * self.facing - math.cos(key) * 20, y - 70 - math.sin(key) * 20), 5)


# ---------------------------------------------------------------------------
# The game
# ---------------------------------------------------------------------------
class Game:
    def __init__(self, num_players):
        self.num_players = num_players
        self.score = 0
        self.collected = 0
        self.level = 0
        self.state = "level_intro"          # level_intro, playing, level_clear, won, over, paused
        self.state_timer = 0
        self.players = [Player(i, 120 + i * 50) for i in range(num_players)]
        self.ambient = [[random.uniform(0, WIDTH), random.uniform(0, HEIGHT), random.uniform(0.5, 2)] for _ in range(70)]
        self.start_level(0)

    def start_level(self, n):
        self.level = n
        info = T["levels"][n]
        rng = random.Random(n * 99 + (0 if THEME == "halloween" else 7))
        self.level_end = LEVEL_WIDTH
        self.platforms = []
        x = 500
        while x < LEVEL_WIDTH - 400:
            w = rng.randint(120, 220)
            self.platforms.append(pygame.Rect(x, rng.choice((380, 330, 280)), w, 16))
            x += w + rng.randint(160, 360)
        self.enemies = []
        x = 700
        while x < LEVEL_WIDTH - 200:
            kind = rng.choices(["walker", "flyer", "shooter", "jumper"], weights=[4, 3, 2, 2 + n])[0]
            y = GROUND_Y - rng.randint(150, 250) if kind == "flyer" else GROUND_Y
            self.enemies.append(Enemy(kind, x, y, n))
            x += rng.randint(170, 320) - n * 20
        self.pickups = [Pickup(p.centerx, p.top - 40, "collect") for p in self.platforms[::2]]
        self.pickups.append(Pickup(rng.randint(1500, 3500), GROUND_Y - 100, rng.choice(["spread", "rapid", "laser"])))
        self.decor = [(rng.randint(0, LEVEL_WIDTH + ARENA_WIDTH), rng.random()) for _ in range(40)]
        self.bullets, self.particles = [], []
        self.boss = None
        self.boss_active = False
        self.cam_x = 0.0
        self.shake = 0
        for i, p in enumerate(self.players):
            p.x, p.y, p.vy = 120 + i * 50, GROUND_Y, 0
            p.invuln = INVULN_FRAMES
            if p.alive:
                p.hp = MAX_HP
        self.state, self.state_timer = "level_intro", 0

    def nearest_player(self, x):
        alive = [p for p in self.players if p.alive]
        return min(alive, key=lambda p: abs(p.x - x)) if alive else None

    def nearest_enemy(self, x, y):
        best, bd = None, 650
        for e in self.enemies + ([self.boss] if self.boss and self.boss.alive else []):
            if e.alive and (e is self.boss or e.awake):
                d = math.hypot(e.x - x, (e.y - 30) - y)
                if d < bd:
                    best, bd = (e.x, e.y - (60 if e is self.boss else 20)), d
        return best

    def burst(self, x, y, color, n):
        for _ in range(n):
            a = random.uniform(0, math.tau)
            s = random.uniform(1, 6)
            self.particles.append([x, y, math.cos(a) * s, math.sin(a) * s, random.randint(18, 36), color])

    def update(self, keys, mouse_aim, mouse_down):
        self.state_timer += 1
        if self.state == "level_intro":
            if self.state_timer > 120:
                self.state = "playing"
            return
        if self.state in ("level_clear", "won", "over", "paused"):
            if self.state == "level_clear" and self.state_timer > 180:
                self.start_level(self.level + 1)
            return
        for p in self.players:
            p.update(keys, self, mouse_aim, mouse_down)
        alive = [p for p in self.players if p.alive]
        if not alive:
            self.state, self.state_timer = "over", 0
            return
        # camera: follows the players, never scrolls back; locks on the arena for the boss
        if self.boss_active:
            self.cam_x += (self.level_end - self.cam_x) * 0.15     # (glide over to the boss arena)
        else:
            want = sum(p.x for p in alive) / len(alive) - WIDTH * 0.4
            self.cam_x = clamp(max(self.cam_x, want), 0, self.level_end - WIDTH + ARENA_WIDTH)
        if not self.boss_active and any(p.x > self.level_end - 100 for p in alive):
            self.boss_active = True
            self.boss = Boss(self.level, self.level_end + ARENA_WIDTH - 200)
        for e in self.enemies:
            if e.alive:
                e.update(self)
        self.enemies = [e for e in self.enemies if e.alive and e.x > self.cam_x - 400]
        if self.boss and self.boss.alive:
            self.boss.update(self)
        for b in self.bullets:
            b.update()
            if not b.alive:
                continue
            if b.owner == "player":
                for e in self.enemies:
                    if e.alive and e.rect().collidepoint(b.x, b.y):
                        e.hurt(b.damage, self)
                        b.alive = b.kind == "laser"                   # (lasers go through)
                        if b.kind == "laser":
                            b.damage *= 0.7
                        break
                if b.alive and self.boss and self.boss.alive and self.boss.rect().collidepoint(b.x, b.y):
                    self.boss.hurt(self.boss.max_hp * ANNIHILATOR_BOSS_SHARE if b.kind == "annihilator" else b.damage, self)
                    b.alive = False
            else:
                for p in self.players:
                    if p.alive and p.rect().collidepoint(b.x, b.y):
                        p.hurt(b.damage, self)
                        b.alive = False
                        break
        self.bullets = [b for b in self.bullets if b.alive and -200 < b.x - self.cam_x < WIDTH + 200]
        for pk in self.pickups:
            pk.update(self)
            for p in self.players:
                if pk.alive and p.alive and p.rect().colliderect(pygame.Rect(pk.x - 12, pk.y - 12, 24, 24)):
                    pk.alive = False
                    if pk.kind == "collect":
                        self.collected += 1
                        self.score += 250
                        if self.collected % 25 == 0:                  # every 25 collected = an extra life
                            p.lives += 1
                    elif pk.kind == "health":
                        p.hp = min(MAX_HP, p.hp + 40)
                    else:
                        p.weapon = pk.kind
                    self.burst(pk.x, pk.y, (255, 240, 160), 8)
        self.pickups = [pk for pk in self.pickups if pk.alive]
        for pt in self.particles:
            pt[0] += pt[2]
            pt[1] += pt[3]
            pt[3] += 0.15
            pt[4] -= 1
        self.particles = [pt for pt in self.particles if pt[4] > 0]
        if self.shake > 0:
            self.shake *= 0.85
            if self.shake < 0.5:
                self.shake = 0
        if self.boss and not self.boss.alive and self.state == "playing":
            self.state, self.state_timer = ("won" if self.level == len(T["levels"]) - 1 else "level_clear"), 0
            if self.state == "level_clear":
                for p in self.players:                                # a bonus life for beating a boss (and you come back if you were out)
                    p.lives += 1
                    if not p.alive:
                        p.alive, p.hp = True, MAX_HP

    # ---- drawing ----
    def draw(self, surf):
        info = T["levels"][self.level]
        top, bottom = info["sky"]
        for i in range(0, HEIGHT, 6):                                 # the sky
            k = i / HEIGHT
            pygame.draw.rect(surf, tuple(int(top[c] + (bottom[c] - top[c]) * k) for c in range(3)), (0, i, WIDTH, 6))
        if info["moon"]:
            pygame.draw.circle(surf, (250, 245, 220), (760, 110), 46)
            if THEME == "halloween":
                pygame.draw.circle(surf, top, (780, 100), 40)        # a spooky crescent
        cam = self.cam_x + (random.uniform(-self.shake, self.shake) if self.shake else 0)
        self.draw_decor(surf, cam, info)
        pygame.draw.rect(surf, info["ground"], (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
        pygame.draw.rect(surf, info["ground_top"], (0, GROUND_Y, WIDTH, 8))
        if self.boss_active:                                          # the arena gate
            gx = int(self.level_end - cam)
            pygame.draw.rect(surf, (90, 80, 100), (gx - 8, GROUND_Y - 220, 16, 220))
        for p in self.platforms:
            if -300 < p.x - cam < WIDTH:
                r = p.move(-cam, 0)
                pygame.draw.rect(surf, info["ground"], r, border_radius=4)
                pygame.draw.rect(surf, info["ground_top"], (r.x, r.y, r.w, 5), border_radius=3)
                if THEME == "christmas":
                    for k in range(r.x + 8, r.right - 4, 14):        # icicles under the platform
                        pygame.draw.polygon(surf, (200, 235, 255), [(k, r.bottom), (k + 6, r.bottom), (k + 3, r.bottom + 9)])
        for pk in self.pickups:
            pk.draw(surf, cam)
        for e in self.enemies:
            if -60 < e.x - cam < WIDTH + 60:
                e.draw(surf, cam)
        if self.boss and self.boss.alive:
            self.boss.draw(surf, cam)
        for p in self.players:
            p.draw(surf, cam)
        for b in self.bullets:
            b.draw(surf, cam)
        for x, y, vx, vy, life, col in self.particles:
            pygame.draw.circle(surf, col, (int(x - cam), int(y)), max(1, life // 8))
        self.draw_ambient(surf)
        self.draw_hud(surf)

    def draw_decor(self, surf, cam, info):
        d = info["decor"]
        for wx, r in self.decor:
            x = int(wx - cam * 0.6)                                   # (a little slower than the ground: it looks far away)
            if not -120 < x < WIDTH + 120:
                continue
            if d == "pumpkins":
                pygame.draw.rect(surf, (60, 60, 70), (x - 10, GROUND_Y - 50, 20, 50))           # gravestones
                pygame.draw.circle(surf, (60, 60, 70), (x, GROUND_Y - 50), 10)
                pygame.draw.ellipse(surf, (230, 120, 30), (x + 18, GROUND_Y - 22, 26, 22))      # and pumpkins
            elif d == "deadtrees":
                pygame.draw.line(surf, (20, 24, 22), (x, GROUND_Y), (x, GROUND_Y - 180), 10)
                for k in (-1, 1):
                    pygame.draw.line(surf, (20, 24, 22), (x, GROUND_Y - 120 + k * 20), (x + k * 50, GROUND_Y - 170 + k * 10), 5)
            elif d == "mansion":
                pygame.draw.rect(surf, (36, 18, 40), (x - 60, GROUND_Y - 220, 120, 220))
                pygame.draw.polygon(surf, (36, 18, 40), [(x - 70, GROUND_Y - 220), (x + 70, GROUND_Y - 220), (x, GROUND_Y - 290)])
                for wy in (GROUND_Y - 190, GROUND_Y - 130):
                    pygame.draw.rect(surf, (255, 220, 100) if r > 0.4 else (60, 40, 60), (x - 30, wy, 18, 24))
                    pygame.draw.rect(surf, (255, 220, 100) if r < 0.7 else (60, 40, 60), (x + 12, wy, 18, 24))
            elif d == "houses":
                pygame.draw.rect(surf, (90, 50, 40), (x - 40, GROUND_Y - 80, 80, 80))
                pygame.draw.polygon(surf, WHITE, [(x - 50, GROUND_Y - 80), (x + 50, GROUND_Y - 80), (x, GROUND_Y - 130)])
                pygame.draw.rect(surf, (255, 220, 120), (x - 12, GROUND_Y - 60, 24, 24))
                for k in range(-40, 41, 10):                         # Christmas lights
                    pygame.draw.circle(surf, [(255, 60, 60), (60, 220, 90), (255, 220, 60), (80, 160, 255)][(k // 10) % 4], (x + k, GROUND_Y - 82), 3)
            elif d == "icicles":
                pygame.draw.polygon(surf, (150, 200, 230), [(x - 30, 0), (x + 30, 0), (x, 60 + int(r * 80))])
                pygame.draw.polygon(surf, (110, 170, 210), [(x - 40, GROUND_Y), (x + 40, GROUND_Y), (x, GROUND_Y - 60 - int(r * 60))])
            else:                                                     # factory
                pygame.draw.rect(surf, (60, 30, 30), (x - 50, GROUND_Y - 160, 100, 160))
                pygame.draw.rect(surf, (60, 30, 30), (x + 20, GROUND_Y - 220, 20, 60))
                pygame.draw.circle(surf, (120, 120, 130), (x - 10, GROUND_Y - 100), 22, 6)  # a gear
                pygame.draw.rect(surf, (255, 200, 90), (x - 40, GROUND_Y - 40, 80, 8))

    def draw_ambient(self, surf):
        for a in self.ambient:                                        # falling leaves or snow
            a[1] += a[2]
            a[0] += math.sin(a[1] * 0.02) * 0.6 - (0.6 if self.state == "playing" else 0)
            if a[1] > HEIGHT:
                a[0], a[1] = random.uniform(0, WIDTH + 100), -10
            if a[0] < -10:
                a[0] = WIDTH + 10
            if T["ambient"] == "snow":
                pygame.draw.circle(surf, WHITE, (int(a[0]), int(a[1])), int(a[2] + 1))
            else:
                pygame.draw.ellipse(surf, (200, 100, 30) if a[2] > 1.2 else (150, 60, 30), (int(a[0]), int(a[1]), 7, 4))

    def draw_hud(self, surf):
        for i, p in enumerate(self.players):
            x0 = 14 if i == 0 else WIDTH - 254
            pygame.draw.rect(surf, (10, 10, 20), (x0, 12, 240, 62), border_radius=8)
            surf.blit(font_tiny.render(f"PLAYER {i + 1}   LIVES {p.lives}", True, p.color), (x0 + 10, 16))
            pygame.draw.rect(surf, (60, 20, 20), (x0 + 10, 36, 220, 12), border_radius=4)
            pygame.draw.rect(surf, (90, 230, 110), (x0 + 10, 36, int(220 * max(0, p.hp) / MAX_HP), 12), border_radius=4)
            wn = T["weapon_names"][p.weapon] if p.alive else "OUT"
            surf.blit(font_tiny.render(wn, True, BULLET_COLORS.get(p.weapon, WHITE) if p.alive else DIM), (x0 + 10, 52))
        mid = font_small.render(f"{T['levels'][self.level]['name']}     SCORE {self.score}     {T['collect_plural']} {self.collected}", True, WHITE)
        surf.blit(mid, (WIDTH // 2 - mid.get_width() // 2, 16))
        if self.boss and self.boss.alive and self.boss_active:
            bw = 420
            pygame.draw.rect(surf, (30, 0, 0), (WIDTH // 2 - bw // 2, 48, bw, 16), border_radius=6)
            pygame.draw.rect(surf, (230, 50, 60), (WIDTH // 2 - bw // 2, 48, int(bw * self.boss.hp / self.boss.max_hp), 16), border_radius=6)
            name = font_tiny.render(self.boss.name, True, WHITE)
            surf.blit(name, (WIDTH // 2 - name.get_width() // 2, 66))
        msg = None
        if self.state == "level_intro":
            msg = (f"LEVEL {self.level + 1}", T["levels"][self.level]["name"])
        elif self.state == "level_clear":
            msg = ("BOSS DEFEATED!", "Get ready for the next level... (+1 life)")
        elif self.state == "paused":
            msg = ("PAUSED", "Press P to keep playing")
        elif self.state == "over":
            msg = ("GAME OVER", f"Score {self.score}  -  press R to play again")
        elif self.state == "won":
            msg = (T["win"][2], f"Score {self.score}  -  {self.collected} {T['collect_plural'].lower()}  -  press R to play again")
        if msg:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 120))
            surf.blit(shade, (0, 0))
            a = font_big.render(msg[0], True, T["title_color"])
            b = font_small.render(msg[1], True, WHITE)
            surf.blit(a, (WIDTH // 2 - a.get_width() // 2, 220))
            surf.blit(b, (WIDTH // 2 - b.get_width() // 2, 300))
            if self.state == "won":
                for i, line in enumerate(T["win"][:2]):
                    l = font_small.render(line, True, DIM)
                    surf.blit(l, (WIDTH // 2 - l.get_width() // 2, 150 + i * 28))


def draw_title(surf, t):
    lv = T["levels"][0]
    top, bottom = lv["sky"]
    for i in range(0, HEIGHT, 6):
        k = i / HEIGHT
        pygame.draw.rect(surf, tuple(int(top[c] + (bottom[c] - top[c]) * k) for c in range(3)), (0, i, WIDTH, 6))
    pygame.draw.circle(surf, (250, 245, 220), (850, 70), 44)
    pygame.draw.rect(surf, lv["ground"], (0, GROUND_Y, WIDTH, HEIGHT - GROUND_Y))
    title = font_big.render(T["title"], True, WHITE)
    sub = font_med.render(T["subtitle"], True, T["title_color"])
    surf.blit(title, (WIDTH // 2 - title.get_width() // 2, 110))
    surf.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 185))
    lines = [T["story"], "", "1 = ONE PLAYER          2 = TWO PLAYERS",
             "P1: A/D move, W or SPACE jump (twice = double jump), mouse aim, click or J shoot",
             "P2: LEFT/RIGHT move, UP jump, RIGHT CTRL shoot (aims by itself)",
             f"Find the super-rare pink ANNIHILATOR: one shot kills anything!"]
    for i, line in enumerate(lines):
        col = WHITE if i == 2 and (t // 30) % 2 else DIM
        img = font_small.render(line, True, col)
        surf.blit(img, (WIDTH // 2 - img.get_width() // 2, 260 + i * 30))


async def main():
    game = None
    t = 0
    running = True
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        clock.tick(FPS)
        t += 1
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif game is None and event.key in (pygame.K_1, pygame.K_2):
                    game = Game(1 if event.key == pygame.K_1 else 2)
                elif game is not None and event.key == pygame.K_r and game.state in ("over", "won"):
                    game = None
                elif game is not None and event.key == pygame.K_p and game.state in ("playing", "paused"):
                    game.state = "paused" if game.state == "playing" else "playing"
        if game is None:
            draw_title(screen, t)
        else:
            game.update(pygame.key.get_pressed(), pygame.mouse.get_pos(), pygame.mouse.get_pressed()[0])
            game.draw(screen)
        pygame.display.flip()
    pygame.quit()
    sys.exit()


asyncio.run(main())
