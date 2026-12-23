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
            return "copper-cloud:pong:" + _web_os.path.basename(str(p))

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
import copper_net            # (online play: the website adds this file, see games/shared/copper_net.py)

pygame.init()
WIDTH, HEIGHT = 800, 500
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Pong")
clock = pygame.time.Clock()

# ---- numbers you can change ----
PADDLE_W, PADDLE_H = 15, 100
PADDLE_SPEED = 7
BALL_SIZE = 18
BALL_START_SPEED = 6
BALL_SPEED_UP = 0.4          # the ball gets this much faster every time a paddle hits it
BALL_MAX_SPEED = 14
WIN_SCORE = 7                # first to this many points wins
VERSION = "1.1.0"            # friends need the same version to play online
COMPUTER_SPEED = 5.2         # how fast the computer's paddle can move (lower = easier)

WHITE = (255, 255, 255)
GRAY = (90, 90, 100)
font_big = pygame.font.SysFont("Arial", 72, bold=True)
font_med = pygame.font.SysFont("Arial", 32, bold=True)
font_small = pygame.font.SysFont("Arial", 20)

# ---- the things in the game ----
left_paddle = pygame.Rect(30, HEIGHT // 2 - PADDLE_H // 2, PADDLE_W, PADDLE_H)
right_paddle = pygame.Rect(WIDTH - 30 - PADDLE_W, HEIGHT // 2 - PADDLE_H // 2, PADDLE_W, PADDLE_H)
ball = pygame.Rect(WIDTH // 2 - BALL_SIZE // 2, HEIGHT // 2 - BALL_SIZE // 2, BALL_SIZE, BALL_SIZE)
ball_x, ball_y = float(ball.x), float(ball.y)     # the ball's exact position (a Rect only holds whole numbers)
ball_dx, ball_dy = 0.0, 0.0                       # how far the ball moves each frame
left_score, right_score = 0, 0
state = "menu"               # "menu", "playing", "serve" (a short pause before the ball goes) or "won"
vs_computer = True           # 1 on the menu = play the computer, 2 = two players
serve_timer = 0
winner = ""
lobby = None                 # the online create / join screen while it is open
room = None                  # the online room during an online match (the host plays on the left)
shown_match = None           # the last match we got from the host (guest only)
menu_message = ""            # why an online match ended


def reset_ball(direction):
    """Put the ball back in the middle and wait a moment before it goes (direction: 1 = to the right, -1 = to the left)."""
    global ball_x, ball_y, ball_dx, ball_dy, state, serve_timer
    ball_x, ball_y = WIDTH / 2 - BALL_SIZE / 2, HEIGHT / 2 - BALL_SIZE / 2
    ball_dx = BALL_START_SPEED * direction
    ball_dy = random.uniform(-3, 3)
    state = "serve"
    serve_timer = 60          # 60 frames = 1 second


def new_game():
    global left_score, right_score
    left_score, right_score = 0, 0
    left_paddle.centery = right_paddle.centery = HEIGHT // 2
    reset_ball(random.choice((-1, 1)))


def bounce_off(paddle, direction):
    """The ball hit a paddle: send it back. Where it hits changes the angle (the edges send it off steeply)."""
    global ball_dx, ball_dy
    hit = (ball.centery - paddle.centery) / (PADDLE_H / 2)       # -1 = top edge, 0 = middle, 1 = bottom edge
    speed = min(BALL_MAX_SPEED, abs(ball_dx) + BALL_SPEED_UP)
    ball_dx = speed * direction
    ball_dy = hit * 7 + random.uniform(-0.8, 0.8)                # (a little random spin...)
    if abs(ball_dy) < 1:                                          # (...and never perfectly flat, or a rally could go on forever)
        ball_dy = 1 if ball_dy >= 0 else -1


def draw_center_line():
    for y in range(0, HEIGHT, 30):
        pygame.draw.rect(screen, GRAY, (WIDTH // 2 - 2, y, 4, 15))


def draw_text(text, font, y, color=WHITE):
    img = font.render(text, True, color)
    screen.blit(img, (WIDTH // 2 - img.get_width() // 2, y))


def move_ball_and_score():
    """The rules: move the ball, bounce it, and count points."""
    global ball_x, ball_y, ball_dy, left_score, right_score, state, serve_timer, winner
    if state == "serve":
        serve_timer -= 1
        if serve_timer <= 0:
            state = "playing"

    if state == "playing":
        ball_x += ball_dx
        ball_y += ball_dy
        ball.x, ball.y = int(ball_x), int(ball_y)

        if ball.top <= 0 or ball.bottom >= HEIGHT:     # bounce off the top and bottom walls
            ball_dy = -ball_dy
            ball_y = max(0, min(ball_y, HEIGHT - BALL_SIZE))

        if ball.colliderect(left_paddle) and ball_dx < 0:
            bounce_off(left_paddle, 1)
        if ball.colliderect(right_paddle) and ball_dx > 0:
            bounce_off(right_paddle, -1)

        if ball.right < 0:                             # it got past the left paddle: a point for the right side
            right_score += 1
            reset_ball(-1)
        elif ball.left > WIDTH:                        # past the right paddle: a point for the left side
            left_score += 1
            reset_ball(1)

        if left_score >= WIN_SCORE or right_score >= WIN_SCORE:
            state = "won"
            left_won = left_score > right_score
            if room is not None:
                winner = "YOU WIN!" if left_won == room.is_host else f"{room.name(2 if room.is_host else 1).upper()} WINS!"
            elif left_won:
                winner = "YOU WIN!" if vs_computer else "LEFT PLAYER WINS!"
            else:
                winner = "THE COMPUTER WINS!" if vs_computer else "RIGHT PLAYER WINS!"
    ball.x, ball.y = int(ball_x), int(ball_y)


# ---- online play: the host's game runs the match, and the guest sends where their paddle is ----
def my_move(keys):
    """Online, each player has one paddle, so either pair of keys works."""
    up = keys[pygame.K_w] or keys[pygame.K_UP]
    down = keys[pygame.K_s] or keys[pygame.K_DOWN]
    return (down - up) * PADDLE_SPEED


def host_frame(keys):
    left_paddle.y += my_move(keys)
    wanted = copper_net.number(room.inputs().get(2, {}).get("y"), 0, HEIGHT - PADDLE_H, right_paddle.y)
    # the guest's paddle may only move a bit faster than normal (to catch up), so nobody can teleport it
    right_paddle.y += max(-PADDLE_SPEED * 1.5, min(PADDLE_SPEED * 1.5, wanted - right_paddle.y))
    left_paddle.clamp_ip(screen.get_rect())
    right_paddle.clamp_ip(screen.get_rect())
    move_ball_and_score()
    room.send({"y": left_paddle.y, "ball": [round(ball_x, 1), round(ball_y, 1), round(ball_dx, 2), round(ball_dy, 2)],
               "score": [left_score, right_score], "state": state})


def guest_frame(keys):
    global ball_x, ball_y, ball_dx, ball_dy, left_score, right_score, state, winner, shown_match
    right_paddle.y += my_move(keys)
    right_paddle.clamp_ip(screen.get_rect())
    room.send({"y": right_paddle.y})
    match = room.state()
    if match is None:
        return
    if match is not shown_match:                       # something new arrived from the host
        shown_match = match
        numbers = match.get("ball")
        if isinstance(numbers, list) and len(numbers) == 4:
            ball_x = copper_net.number(numbers[0], -100, WIDTH + 100, ball_x)
            ball_y = copper_net.number(numbers[1], 0, HEIGHT, ball_y)
            ball_dx = copper_net.number(numbers[2], -BALL_MAX_SPEED, BALL_MAX_SPEED)
            ball_dy = copper_net.number(numbers[3], -BALL_MAX_SPEED, BALL_MAX_SPEED)
        scores = match.get("score")
        if isinstance(scores, list) and len(scores) == 2:
            left_score, right_score = (int(copper_net.number(n, 0, WIN_SCORE)) for n in scores)
        if match.get("state") in ("serve", "playing", "won"):
            state = match["state"]
        if state == "won":
            winner = "YOU WIN!" if right_score > left_score else f"{room.name(1).upper()} WINS!"
    elif state == "playing" and room.quiet_seconds < 0.5:     # nothing new yet: keep the ball rolling so it looks smooth
        ball_x += ball_dx
        ball_y = max(0, min(ball_y + ball_dy, HEIGHT - BALL_SIZE))
    there = copper_net.number(match.get("y"), 0, HEIGHT - PADDLE_H, left_paddle.y)
    left_paddle.y += round((there - left_paddle.y) * 0.4)
    ball.x, ball.y = int(ball_x), int(ball_y)


def stop_online(message=""):
    """Leave the online room and go back to the menu."""
    global room, lobby, state, shown_match, menu_message
    if room is not None:
        room.leave()
    room = lobby = shown_match = None
    state, menu_message = "menu", message


def draw_match():
    draw_center_line()
    pygame.draw.rect(screen, WHITE, left_paddle)
    pygame.draw.rect(screen, WHITE, right_paddle)
    pygame.draw.ellipse(screen, WHITE, ball)
    left_img = font_big.render(str(left_score), True, WHITE)
    right_img = font_big.render(str(right_score), True, WHITE)
    screen.blit(left_img, (WIDTH // 4 - left_img.get_width() // 2, 20))
    screen.blit(right_img, (3 * WIDTH // 4 - right_img.get_width() // 2, 20))
    if room is not None:
        for player, x in ((1, WIDTH // 4), (2, 3 * WIDTH // 4)):
            img = font_small.render(room.name(player) + (" (you)" if player == room.my_id else ""), True, GRAY)
            screen.blit(img, (x - img.get_width() // 2, HEIGHT - 34))
        if room.quiet_seconds > 2:
            draw_text(f"Waiting for {room.name(2 if room.is_host else 1)}...", font_small, HEIGHT // 2 - 80, GRAY)
    if state == "won":
        draw_text(winner, font_med, HEIGHT // 2 - 40)
        again = "SPACE: play again" if room is None or room.is_host else f"{room.name(1)} can start another match"
        draw_text(f"{again}     ESC: menu", font_small, HEIGHT // 2 + 10, GRAY)


running = True
async def _web_main():
    global lobby, menu_message, room, running, state, vs_computer
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        #Job 1: check input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif state == "lobby":
                lobby.handle(event)
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if state != "menu":                         # (website: Esc on the menu doesn't quit)
                        stop_online()
                elif state == "menu" and event.key in (pygame.K_1, pygame.K_2):
                    vs_computer = event.key == pygame.K_1
                    menu_message = ""
                    new_game()
                elif state == "menu" and event.key == pygame.K_3:
                    lobby = copper_net.Lobby("pong", VERSION, max_players=2, title="PONG ONLINE", auto_start=True)
                    state, menu_message = "lobby", ""
                elif state == "won" and event.key == pygame.K_SPACE and (room is None or room.is_host):
                    new_game()

        #Job 1.5: move everything
        if state == "lobby":
            if lobby.finished:
                stop_online()
            elif lobby.ready:
                room, lobby = lobby.room, None
                new_game()
        elif room is not None:
            if room.closed:
                stop_online(room.message)
            elif len(room.players) < 2:
                stop_online("Your opponent left the match.")
            elif room.is_host:
                host_frame(pygame.key.get_pressed())
            else:
                guest_frame(pygame.key.get_pressed())
        elif state in ("playing", "serve"):
            keys = pygame.key.get_pressed()
            if keys[pygame.K_w]:
                left_paddle.y -= PADDLE_SPEED
            if keys[pygame.K_s]:
                left_paddle.y += PADDLE_SPEED
            if vs_computer:
                # the computer follows the ball (but only so fast, so you can beat it)
                if right_paddle.centery < ball.centery - 10:
                    right_paddle.y += COMPUTER_SPEED
                elif right_paddle.centery > ball.centery + 10:
                    right_paddle.y -= COMPUTER_SPEED
            else:
                if keys[pygame.K_UP]:
                    right_paddle.y -= PADDLE_SPEED
                if keys[pygame.K_DOWN]:
                    right_paddle.y += PADDLE_SPEED
            left_paddle.clamp_ip(screen.get_rect())       # (keeps the paddles on the screen)
            right_paddle.clamp_ip(screen.get_rect())
            move_ball_and_score()

        #Job 2: draw
        screen.fill((0, 0, 0))
        if state == "lobby":
            lobby.draw(screen)
        elif state == "menu":
            draw_text("PONG", font_big, 90)
            draw_text("1 = play the computer", font_med, 210)
            draw_text("2 = two players, one keyboard", font_med, 255)
            draw_text("3 = play a friend online", font_med, 300)
            draw_text(menu_message, font_small, 360, (255, 190, 120))
            draw_text("Left: W / S      Right: UP / DOWN      ESC: menu / quit", font_small, 420, GRAY)
        else:
            draw_match()
        pygame.display.flip()

        #Job 3: wait
        clock.tick(60)

    pygame.quit()



asyncio.run(_web_main())
