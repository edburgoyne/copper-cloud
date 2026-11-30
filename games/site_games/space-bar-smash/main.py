"""
Space Bar Smash - a simple, silly game with exactly one objective: press
the space bar as many times as you can before the timer runs out.

Controls:
    LEFT / RIGHT (on the menu)  - change the time limit
    TAB (on the menu)           - switch between 1 PLAYER and 2 PLAYERS
    SPACE                       - start the countdown, then mash away
    ENTER                       - (2 PLAYERS) player 2 mashes this one
    R, then R again (on menu)   - reset your best scores
    ESC                         - quit

COMBOS: the faster you mash, the crazier it gets - WARMING UP, ON FIRE!,
UNSTOPPABLE! and LEGENDARY!! each add more sparks, shaking, flames,
lightning and rainbow colours.

Your best score for each time limit (1 player) is saved to spacebar_best.json
next to this script, and loads automatically next time you play.

Install pygame first if you don't have it:
    pip install pygame

Then run:
    python spacebar_smash.py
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
            return "copper-cloud:space-bar-smash:" + _web_os.path.basename(str(p))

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

import pygame
import random
import math
import json
import os
import sys
import time

pygame.init()

SCREEN_W = 700
SCREEN_H = 500
FPS = 60
CENTER = (SCREEN_W // 2, SCREEN_H // 2 - 20)

WHITE = (255, 255, 255)
DARK = (25, 22, 35)
GRAY = (150, 150, 165)
GOLD = (255, 205, 70)
GREEN = (90, 210, 130)
RED = (230, 80, 70)
BLUE = (90, 140, 230)

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Space Bar Smash")
clock = pygame.time.Clock()

# On macOS, windows launched from a terminal often open behind it. This
# forces the window to the front as soon as it's created.
if sys.platform == "darwin" and os.environ.get("SDL_VIDEODRIVER") != "dummy":
    try:
        import subprocess
        subprocess.call([
            "/usr/bin/osascript", "-e",
            'tell application "System Events" to set frontmost of the first process '
            'whose unix id is {} to true'.format(os.getpid())
        ])
    except Exception:
        pass

font_small = pygame.font.SysFont("Arial", 18)
font_med = pygame.font.SysFont("Arial", 26, bold=True)
font_big = pygame.font.SysFont("Arial", 54, bold=True)
font_huge = pygame.font.SysFont("Arial", 110, bold=True)
font_countdown = pygame.font.SysFont("Arial", 140, bold=True)

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "spacebar_best.json")
DURATIONS = [5, 10, 15, 20, 30]

# COMBOS: (presses in the last second needed, name, colour). Each level adds more effects.
COMBOS = [
    (0, "", WHITE),
    (4, "WARMING UP", GOLD),
    (7, "ON FIRE!", (255, 130, 40)),
    (10, "UNSTOPPABLE!", (120, 200, 255)),
    (13, "LEGENDARY!!", (255, 80, 220)),
]
PLAYER_COLORS = [(90, 170, 255), (255, 120, 90)]      # (2 PLAYERS: player 1 is blue, player 2 is red)


def load_best():
    if not os.path.exists(SAVE_PATH):
        return {}
    try:
        with open(SAVE_PATH) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def save_best(best):
    try:
        with open(SAVE_PATH, "w") as f:
            json.dump(best, f)
    except OSError:
        pass


best_scores = load_best()


class Particle:
    def __init__(self, x, y, color, speed_mult=1.0):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(3, 9) * speed_mult
        self.x = x
        self.y = y
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.life = random.randint(20, 34)
        self.max_life = self.life
        self.size = random.randint(3, 6)
        self.color = color

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.94
        self.vy *= 0.94
        self.life -= 1

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = int(255 * (self.life / self.max_life))
        s = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, alpha), (self.size, self.size), self.size)
        surface.blit(s, (self.x - self.size, self.y - self.size))


class Flame:
    """ON FIRE and up: flames rise from the bottom of the screen."""

    def __init__(self, x_min, x_max):
        self.x = random.uniform(x_min, x_max)
        self.y = SCREEN_H + 10
        self.vy = -random.uniform(2, 5)
        self.size = random.uniform(8, 18)
        self.life = random.randint(30, 60)

    def update(self):
        self.y += self.vy
        self.x += random.uniform(-1, 1)
        self.size *= 0.97
        self.life -= 1

    def draw(self, surface):
        if self.life <= 0 or self.size < 1:
            return
        for col, k in (((255, 80, 20), 1.0), ((255, 180, 40), 0.65), ((255, 240, 160), 0.3)):
            pygame.draw.circle(surface, col, (int(self.x), int(self.y)), max(1, int(self.size * k)))


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def format_rate(count, seconds):
    if seconds <= 0:
        return "0.0"
    return f"{count / seconds:.1f}"


def rainbow(t):
    return tuple(int(127 + 127 * math.sin(t + k)) for k in (0, 2.1, 4.2))


# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------
state = "menu"  # menu, countdown, playing, results
duration_index = 1
players = 1                   # 1 or 2 (TAB on the menu)

press_counts = [0, 0]         # each player's presses
press_times = [[], []]        # when each press happened (for the presses-per-second and the combo)
start_time = 0.0
countdown_start = 0.0

particles = []
flames = []
bolts = []                    # UNSTOPPABLE and up: lightning [points, frames left]
shake_frames = 0
heat = 0.0
new_best = False

reset_confirm_timer = 0

screen_flash = 0  # brief white flash on each press


def centre_of(p):
    """Where player p's counter sits (in 2 PLAYERS the screen is split in half)."""
    if players == 1:
        return CENTER
    return (SCREEN_W // 4 if p == 0 else 3 * SCREEN_W // 4, CENTER[1])


def combo_level(p, now=None):
    """0-4: how fast player p is mashing right now (see COMBOS)."""
    now = time.time() if now is None else now
    recent = sum(1 for t in press_times[p] if now - t < 1.0)
    level = 0
    for i, (need, _, _) in enumerate(COMBOS):
        if recent >= need:
            level = i
    return level


def start_countdown():
    global state, countdown_start
    state = "countdown"
    countdown_start = time.time()


def start_playing():
    global state, press_counts, press_times, start_time, particles, heat, shake_frames, flames, bolts
    state = "playing"
    press_counts = [0, 0]
    press_times = [[], []]
    particles = []
    flames = []
    bolts = []
    heat = 0.0
    shake_frames = 0
    start_time = time.time()


def end_game():
    global state, new_best
    state = "results"
    duration = DURATIONS[duration_index]
    key = str(duration)
    new_best = False
    if players == 1:                                  # (best scores are for 1 PLAYER games)
        previous = best_scores.get(key, 0)
        new_best = press_counts[0] > previous
        if new_best:
            best_scores[key] = press_counts[0]
            save_best(best_scores)


def register_press(p=0):
    global heat, shake_frames, screen_flash
    press_counts[p] += 1
    press_times[p].append(time.time())
    heat = clamp(heat + 0.14, 0, 1.0)
    level = combo_level(p)
    shake_frames = 5 + level * 2                      # bigger combos shake harder...
    screen_flash = 6
    cx, cy = centre_of(p)
    color = random.choice([GOLD, GREEN, BLUE, RED, WHITE]) if level < 4 else rainbow(time.time() * 6)
    for _ in range(10 + level * 6):                   # ...and throw more sparks, faster
        particles.append(Particle(cx, cy, color, 1.0 + 0.2 * level))
    if level >= 3 and random.random() < 0.35:         # UNSTOPPABLE: lightning
        x = cx + random.uniform(-120, 120)
        pts = [(x, 0)]
        y = 0
        while y < SCREEN_H:
            y += random.randint(30, 60)
            x += random.uniform(-30, 30)
            pts.append((x, y))
        bolts.append([pts, 8])


def reset_all_scores():
    global best_scores
    best_scores = {}
    save_best(best_scores)


# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
def draw_background(surface):
    heat_tint = int(30 * heat) if state == "playing" else 0
    top = (DARK[0] + heat_tint, DARK[1] + heat_tint // 2, DARK[2])
    if state == "playing" and max(combo_level(p) for p in range(players)) >= 4:      # LEGENDARY: the sky cycles colours
        r, g, b = rainbow(time.time() * 3)
        top = (r // 5, g // 5, b // 5)
    for y in range(0, SCREEN_H, 4):
        t = y / SCREEN_H
        color = tuple(int(top[i] * (1 - t * 0.4)) for i in range(3))
        pygame.draw.line(surface, color, (0, y), (SCREEN_W, y), 4)


def draw_menu(surface):
    title = font_big.render("SPACE BAR SMASH", True, WHITE)
    surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 50))
    sub = font_small.render("How many times can you press SPACE before time runs out?", True, GRAY)
    surface.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 100))

    mode = font_med.render("1 PLAYER" if players == 1 else "2 PLAYERS:  P1 = SPACE    P2 = ENTER", True,
                           WHITE if players == 1 else PLAYER_COLORS[1])
    surface.blit(mode, (SCREEN_W // 2 - mode.get_width() // 2, 150))
    tab = font_small.render("TAB to switch 1 / 2 players", True, GRAY)
    surface.blit(tab, (SCREEN_W // 2 - tab.get_width() // 2, 182))

    duration = DURATIONS[duration_index]
    dur_label = font_med.render(f"< {duration} seconds >", True, GOLD)
    surface.blit(dur_label, (SCREEN_W // 2 - dur_label.get_width() // 2, 230))
    hint = font_small.render("LEFT / RIGHT to change", True, GRAY)
    surface.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 264))

    best = best_scores.get(str(duration), 0)
    best_label = font_med.render(f"Best: {best}", True, GREEN if best else GRAY)
    surface.blit(best_label, (SCREEN_W // 2 - best_label.get_width() // 2, 300))

    go = font_med.render("Press SPACE to start", True, WHITE)
    pulse = 0.85 + 0.15 * math.sin(time.time() * 4)
    go2 = pygame.transform.rotozoom(go, 0, pulse)
    surface.blit(go2, (SCREEN_W // 2 - go2.get_width() // 2, 360))

    if reset_confirm_timer > 0:
        warn = font_small.render("Press R again to reset ALL best scores!", True, RED)
        surface.blit(warn, (SCREEN_W // 2 - warn.get_width() // 2, 430))
    else:
        rhint = font_small.render("R: reset best scores    ESC: quit", True, GRAY)
        surface.blit(rhint, (SCREEN_W // 2 - rhint.get_width() // 2, 450))


def draw_countdown(surface):
    elapsed = time.time() - countdown_start
    if elapsed < 1:
        label, color = "3", WHITE
    elif elapsed < 2:
        label, color = "2", WHITE
    elif elapsed < 3:
        label, color = "1", WHITE
    else:
        label, color = "GO!", GREEN

    scale = 1.0 + 0.3 * (1 - (elapsed % 1))
    img = font_countdown.render(label, True, color)
    img = pygame.transform.rotozoom(img, 0, min(scale, 1.4))
    surface.blit(img, (SCREEN_W // 2 - img.get_width() // 2, SCREEN_H // 2 - img.get_height() // 2))

    if elapsed >= 3.6:
        start_playing()


def draw_player(surface, p, offset):
    """One player's big counter, presses per second and combo name."""
    ox, oy = offset
    cx, cy = centre_of(p)
    level = combo_level(p)
    count_scale = (1.0 + 0.12 * min(1.0, shake_frames / 5)) * (0.75 if players == 2 else 1.0)
    col = rainbow(time.time() * 8) if level >= 4 else (WHITE if players == 1 else PLAYER_COLORS[p])
    count_img = font_huge.render(str(press_counts[p]), True, col)
    count_img = pygame.transform.rotozoom(count_img, 0, count_scale)
    surface.blit(count_img, (cx - count_img.get_width() // 2 + ox, cy - count_img.get_height() // 2 + oy))

    now = time.time()
    recent = [t for t in press_times[p] if now - t < 1.0]
    rate_img = font_small.render(f"{len(recent)} presses/sec", True, GRAY)
    surface.blit(rate_img, (cx - rate_img.get_width() // 2 + ox, cy + 60 + oy))
    if level:
        name, ccol = COMBOS[level][1], COMBOS[level][2]
        wob = 1.0 + 0.08 * math.sin(now * 12)
        cimg = pygame.transform.rotozoom(font_med.render(name, True, ccol if level < 4 else rainbow(now * 5)), math.sin(now * 7) * 4 * level / 4, wob)
        surface.blit(cimg, (cx - cimg.get_width() // 2 + ox, cy - 100 + oy))
    if players == 2:
        key = font_small.render("SPACE" if p == 0 else "ENTER", True, PLAYER_COLORS[p])
        surface.blit(key, (cx - key.get_width() // 2, SCREEN_H - 70))


def draw_playing(surface, offset):
    duration = DURATIONS[duration_index]
    time_left = max(0.0, duration - (time.time() - start_time))

    for f in flames:
        f.draw(surface)
    for pts, left in bolts:
        pygame.draw.lines(surface, (200, 230, 255), False, pts, 3)
        pygame.draw.lines(surface, WHITE, False, pts, 1)
    if players == 2:
        pygame.draw.line(surface, (70, 65, 85), (SCREEN_W // 2, 80), (SCREEN_W // 2, SCREEN_H - 60), 2)
    for p in range(players):
        draw_player(surface, p, offset)

    # timer bar
    bar_w = 460
    bar_x = SCREEN_W // 2 - bar_w // 2
    bar_y = 40
    frac = clamp(time_left / duration, 0, 1)
    pygame.draw.rect(surface, (60, 55, 70), (bar_x, bar_y, bar_w, 20), border_radius=10)
    bar_color = GREEN if frac > 0.5 else (GOLD if frac > 0.2 else RED)
    pygame.draw.rect(surface, bar_color, (bar_x, bar_y, int(bar_w * frac), 20), border_radius=10)
    pygame.draw.rect(surface, WHITE, (bar_x, bar_y, bar_w, 20), 2, border_radius=10)
    time_label = font_small.render(f"{time_left:.1f}s", True, WHITE)
    surface.blit(time_label, (SCREEN_W // 2 - time_label.get_width() // 2, bar_y + 26))

    # heat meter
    heat_w = int(200 * heat)
    heat_x = SCREEN_W // 2 - 100
    pygame.draw.rect(surface, (60, 55, 70), (heat_x, SCREEN_H - 40, 200, 12), border_radius=6)
    pygame.draw.rect(surface, RED, (heat_x, SCREEN_H - 40, heat_w, 12), border_radius=6)
    heat_label = font_small.render("heat", True, GRAY)
    surface.blit(heat_label, (heat_x - heat_label.get_width() - 8, SCREEN_H - 42))

    for p in particles:
        p.draw(surface)

    if time_left <= 0:
        end_game()


def draw_results(surface):
    duration = DURATIONS[duration_index]
    if players == 2:
        a, b = press_counts
        title_text, col = ("IT'S A TIE!", GOLD) if a == b else (("PLAYER 1 WINS!", PLAYER_COLORS[0]) if a > b else ("PLAYER 2 WINS!", PLAYER_COLORS[1]))
        title = font_big.render(title_text, True, col)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 60))
        for p in range(2):
            cx = SCREEN_W // 4 if p == 0 else 3 * SCREEN_W // 4
            img = font_huge.render(str(press_counts[p]), True, PLAYER_COLORS[p])
            surface.blit(img, (cx - img.get_width() // 2, 140))
            lab = font_small.render(f"PLAYER {p + 1}:  {format_rate(press_counts[p], duration)} / sec", True, GRAY)
            surface.blit(lab, (cx - lab.get_width() // 2, 270))
    else:
        title = font_big.render("TIME'S UP!", True, GOLD if new_best else WHITE)
        surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 60))

        count_img = font_huge.render(str(press_counts[0]), True, WHITE)
        surface.blit(count_img, (SCREEN_W // 2 - count_img.get_width() // 2, 130))

        rate = format_rate(press_counts[0], duration)
        rate_img = font_med.render(f"{rate} presses/sec average", True, GRAY)
        surface.blit(rate_img, (SCREEN_W // 2 - rate_img.get_width() // 2, 260))

        if new_best:
            nb = font_med.render("NEW BEST SCORE!", True, GREEN)
            pulse = 0.9 + 0.1 * math.sin(time.time() * 6)
            nb2 = pygame.transform.rotozoom(nb, 0, pulse)
            surface.blit(nb2, (SCREEN_W // 2 - nb2.get_width() // 2, 300))
        else:
            best = best_scores.get(str(duration), 0)
            best_img = font_small.render(f"Best for {duration}s: {best}", True, GRAY)
            surface.blit(best_img, (SCREEN_W // 2 - best_img.get_width() // 2, 305))

    hint = font_small.render("SPACE: play again    M: menu    ESC: quit", True, GRAY)
    surface.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, 400))

    for p in particles:
        p.draw(surface)


def update_effects():
    """Once a frame: sparks, flames and lightning."""
    global flames, bolts
    for p in particles[:]:
        p.update()
        if p.life <= 0:
            particles.remove(p)
    if state == "playing":
        for p in range(players):
            if combo_level(p) >= 2:                   # ON FIRE: flames rise under that player
                lo, hi = (0, SCREEN_W) if players == 1 else ((0, SCREEN_W // 2) if p == 0 else (SCREEN_W // 2, SCREEN_W))
                for _ in range(2):
                    flames.append(Flame(lo, hi))
    for f in flames:
        f.update()
    flames = [f for f in flames if f.life > 0 and f.size >= 1]
    for b in bolts:
        b[1] -= 1
    bolts = [b for b in bolts if b[1] > 0]


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
async def main():
    global running, state, duration_index, players, reset_confirm_timer, screen_flash, shake_frames, heat
    running = True
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        clock.tick(FPS)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)

                elif state == "menu":
                    if event.key == pygame.K_LEFT:
                        duration_index = (duration_index - 1) % len(DURATIONS)
                    elif event.key == pygame.K_RIGHT:
                        duration_index = (duration_index + 1) % len(DURATIONS)
                    elif event.key == pygame.K_TAB:
                        players = 2 if players == 1 else 1
                    elif event.key == pygame.K_SPACE:
                        start_countdown()
                    elif event.key == pygame.K_r:
                        if reset_confirm_timer > 0:
                            reset_all_scores()
                            reset_confirm_timer = 0
                        else:
                            reset_confirm_timer = FPS * 3

                elif state == "playing":
                    if event.key == pygame.K_SPACE:
                        register_press(0)
                    elif players == 2 and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                        register_press(1)

                elif state == "results":
                    if event.key == pygame.K_SPACE:
                        start_countdown()
                    elif event.key == pygame.K_m:
                        state = "menu"

        if reset_confirm_timer > 0:
            reset_confirm_timer -= 1
        if screen_flash > 0:
            screen_flash -= 1
        if shake_frames > 0:
            shake_frames -= 1
        heat = clamp(heat - 0.01, 0, 1.0)
        update_effects()

        offset = (0, 0)
        if shake_frames > 0:
            k = min(12, 4 + shake_frames // 2)
            offset = (random.randint(-k, k), random.randint(-k, k))

        draw_background(screen)

        if state == "menu":
            draw_menu(screen)
        elif state == "countdown":
            draw_countdown(screen)
        elif state == "playing":
            draw_playing(screen, offset)
        elif state == "results":
            draw_results(screen)

        if screen_flash > 0:
            flash_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
            flash_surf.fill((255, 255, 255, int(60 * (screen_flash / 6))))
            screen.blit(flash_surf, (0, 0))

        pygame.display.flip()

    pygame.quit()
    sys.exit()


asyncio.run(main())
