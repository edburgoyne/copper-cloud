"""DVD BOUNCE: the old DVD-player screensaver. The logo drifts around the screen, bounces off the edges,
and changes colour every time it hits one. Hitting a CORNER exactly is rare - when it happens, the screen celebrates!

Keys:  SPACE = faster/slower    C = new colour    T = type your own logo text (Enter = done)    F11 = fullscreen    Esc = quit
Your logo text is remembered in dvd_settings.json next to this file.
Run:   ../.venv/bin/python dvd_bounce.py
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
            return "copper-cloud:dvd-bounce:" + _web_os.path.basename(str(p))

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
import json
import os
import random
import pygame

WIDTH, HEIGHT = 900, 600
FPS = 60
SPEEDS = [2, 4, 7]                     # pixels per frame (SPACE cycles through them)
COLORS = [(255, 70, 70), (255, 160, 40), (255, 235, 60), (80, 230, 100), (60, 200, 255),
          (90, 110, 255), (190, 90, 255), (255, 90, 200), (255, 255, 255)]
CORNER_SLACK = 3                       # how close (in pixels) both walls have to be hit to count as a corner
SETTINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dvd_settings.json")
MAX_TEXT = 12                          # the longest logo text you can type


def load_logo_text():
    """Your own logo text from last time (or DVD)."""
    try:
        with open(SETTINGS_PATH) as f:
            text = json.load(f).get("text")
        if isinstance(text, str) and text.strip():
            return text.strip()[:MAX_TEXT]
    except (OSError, ValueError, AttributeError):
        pass
    return "DVD"


def save_logo_text(text):
    try:
        with open(SETTINGS_PATH, "w") as f:
            json.dump({"text": text}, f)
    except OSError:
        pass

pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("DVD Bounce")
clock = pygame.time.Clock()
big_font = pygame.font.SysFont("arialblack,arial", 64, bold=True, italic=True)
small_font = pygame.font.SysFont("arial", 22, bold=True)
hud_font = pygame.font.SysFont("arial", 18)
party_font = pygame.font.SysFont("arialblack,arial", 72, bold=True)


def make_logo(color):
    """Draw the logo onto its own see-through picture: big slanted letters (DVD, or your own text) with a flat disc under them."""
    letters = big_font.render(logo_text, True, color)
    w = letters.get_width() + 20
    logo = pygame.Surface((w, letters.get_height() + 36), pygame.SRCALPHA)
    logo.blit(letters, ((w - letters.get_width()) // 2, 0))
    disc = pygame.Rect(0, 0, w - 20, 30)
    disc.midtop = (w // 2, letters.get_height() - 2)
    pygame.draw.ellipse(logo, color, disc)
    word = small_font.render("VIDEO", True, (0, 0, 0))     # the word VIDEO in black on the disc (so it looks cut out)
    logo.blit(word, word.get_rect(center=disc.center))
    return logo


def new_color(old):
    return random.choice([c for c in COLORS if c != old])


logo_text = load_logo_text()
typing = None                          # while you're typing new logo text: what you've typed so far
color = random.choice(COLORS)
logo = make_logo(color)
x = random.randint(0, WIDTH - logo.get_width())
y = random.randint(0, HEIGHT - logo.get_height())
speed_i = 1
dx, dy = random.choice((-1, 1)), random.choice((-1, 1))
bounces = corners = 0
party = 0                              # frames of corner celebration left
confetti = []
fullscreen = False

running = True
async def _web_main():
    global _, bounces, box, c, color, corners, cx, cy, dx, dy, event, fullscreen, hit_x, hit_y, hud, lh, logo, logo_text, lw, near_x, near_y, party, running, sh, speed, speed_i, sw, text, typing, x, y
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        clock.tick(FPS)
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and typing is not None:      # TYPING the logo text
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    if typing.strip():
                        logo_text = typing.strip()
                        save_logo_text(logo_text)
                        logo = make_logo(color)
                        x = max(0, min(x, screen.get_width() - logo.get_width()))       # (a longer logo still fits on screen)
                        y = max(0, min(y, screen.get_height() - logo.get_height()))
                    typing = None
                elif event.key == pygame.K_ESCAPE:
                    typing = None
                elif event.key == pygame.K_BACKSPACE:
                    typing = typing[:-1]
                elif event.unicode and event.unicode.isprintable() and len(typing) < MAX_TEXT:
                    typing += event.unicode.upper()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pass                                        # (website: Esc doesn't quit)
                elif event.key == pygame.K_t:
                    typing = ""
                elif event.key == pygame.K_SPACE:
                    speed_i = (speed_i + 1) % len(SPEEDS)
                elif event.key == pygame.K_c:
                    color = new_color(color)
                    logo = make_logo(color)
                elif event.key == pygame.K_F11:
                    fullscreen = not fullscreen
                    fullscreen = False                          # (website: no fullscreen switching inside the page)
                    x = min(x, screen.get_width() - logo.get_width())
                    y = min(y, screen.get_height() - logo.get_height())

        sw, sh = screen.get_size()
        lw, lh = logo.get_size()
        speed = SPEEDS[speed_i]
        x += dx * speed
        y += dy * speed

        hit_x = hit_y = False
        if x <= 0 or x >= sw - lw:                             # left or right wall
            x = max(0, min(x, sw - lw))
            dx = -dx
            hit_x = True
        if y <= 0 or y >= sh - lh:                             # top or bottom wall
            y = max(0, min(y, sh - lh))
            dy = -dy
            hit_y = True
        # a corner = both walls at once (or the other wall only a few pixels away)
        near_x = x <= CORNER_SLACK or x >= sw - lw - CORNER_SLACK
        near_y = y <= CORNER_SLACK or y >= sh - lh - CORNER_SLACK
        if hit_x or hit_y:
            bounces += 1
            color = new_color(color)
            logo = make_logo(color)
            if near_x and near_y and party == 0:
                corners += 1
                party = 180
                cx, cy = x + (lw if x > sw / 2 else 0), y + (lh if y > sh / 2 else 0)
                for _ in range(150):
                    confetti.append([cx, cy, random.uniform(-7, 7), random.uniform(-9, 3), random.choice(COLORS), random.randint(60, 140)])

        screen.fill((0, 0, 0))
        if party > 0:                                          # CORNER! flashing text and confetti
            party -= 1
            if (party // 10) % 2 == 0:
                text = party_font.render("CORNER!", True, random.choice(COLORS))
                screen.blit(text, text.get_rect(center=(sw // 2, sh // 2)))
        for c in confetti[:]:
            c[0] += c[2]; c[1] += c[3]; c[3] += 0.25; c[5] -= 1
            if c[5] <= 0 or c[1] > sh:
                confetti.remove(c)
            else:
                pygame.draw.rect(screen, c[4], (int(c[0]), int(c[1]), 6, 6))
        screen.blit(logo, (int(x), int(y)))
        if typing is not None:                                 # the typing box
            box = pygame.Rect(0, 0, 520, 90)
            box.center = (sw // 2, sh // 2)
            pygame.draw.rect(screen, (30, 30, 40), box, border_radius=10)
            pygame.draw.rect(screen, (200, 200, 220), box, 2, border_radius=10)
            screen.blit(hud_font.render("Type your logo text, then press Enter (Esc = cancel):", True, (200, 200, 210)), (box.x + 16, box.y + 12))
            screen.blit(small_font.render(typing + ("_" if (pygame.time.get_ticks() // 400) % 2 else " "), True, (255, 255, 255)), (box.x + 16, box.y + 46))
        hud = hud_font.render(f"bounces {bounces}    corners {corners}    speed {speed_i + 1}/3    (SPACE speed, C colour, T text, F11 fullscreen, Esc quit)", True, (110, 110, 120))
        screen.blit(hud, (10, sh - 26))
        pygame.display.flip()

    pygame.quit()



asyncio.run(_web_main())
