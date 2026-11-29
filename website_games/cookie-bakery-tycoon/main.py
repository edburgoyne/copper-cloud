"""
Cookie Bakery Tycoon - an original incremental "clicker" game inspired by
the idle-game genre. Click the cookie to bake, spend cookies on bakeries
and upgrades that bake for you automatically, and watch your bakery empire
grow into the millions, billions, and beyond.

Controls:
    Left Click on the cookie      - bake a cookie (and earn click power)
    Left Click on a shop item     - buy that bakery or upgrade
    Mouse wheel over the shop     - scroll the shop list
    Left Click on a golden cookie - trigger a random bonus effect
    A                             - see all your achievements
    P                             - PRESTIGE: start over for Heavenly Sprinkles
    S                             - manually save your progress
    R, then R again within 3s     - reset all progress
    ESC                           - quit (auto-saves first)

Progress is saved to cookie_save.json next to this script, and is loaded
automatically whenever you start the game again.

Install pygame first if you don't have it:
    pip install pygame

Then run:
    python cookie_bakery.py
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
            return "copper-cloud:cookie-bakery-tycoon:" + _web_os.path.basename(str(p))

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

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
pygame.init()

SCREEN_W = 1000
SCREEN_H = 700
FPS = 60

CREAM = (250, 238, 214)
CREAM_DARK = (232, 214, 180)
BROWN = (90, 60, 35)
BROWN_LIGHT = (150, 105, 65)
DARK = (40, 28, 20)
GOLD = (225, 175, 60)
GOLD_LIGHT = (255, 220, 130)
GREEN = (80, 160, 90)
RED = (200, 70, 60)
WHITE = (255, 255, 255)
GRAY = (140, 130, 120)
PANEL_BG = (241, 224, 195)

screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Cookie Bakery Tycoon")
clock = pygame.time.Clock()

# On macOS, windows launched from a terminal (including VS Code's built-in
# one) often open behind the terminal instead of coming to the front. This
# forces the Python process to the front right after the window is created.
if sys.platform == "darwin":
    try:
        import subprocess
        subprocess.call([
            "/usr/bin/osascript", "-e",
            'tell application "System Events" to set frontmost of the first process '
            'whose unix id is {} to true'.format(os.getpid())
        ])
    except Exception:
        pass  # harmless if this fails - just means you may need to click the Dock icon

font_tiny = pygame.font.SysFont("Georgia", 13)
font_small = pygame.font.SysFont("Georgia", 16)
font_med = pygame.font.SysFont("Georgia", 22, bold=True)
font_big = pygame.font.SysFont("Georgia", 40, bold=True)
font_huge = pygame.font.SysFont("Georgia", 52, bold=True)

SAVE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cookie_save.json")

COOKIE_X, COOKIE_Y, COOKIE_RADIUS = 300, 430, 150
PANEL_X, PANEL_Y, PANEL_W, PANEL_H = 610, 90, 370, 560
PANEL_RECT = pygame.Rect(PANEL_X, PANEL_Y, PANEL_W, PANEL_H)

COST_MULT = 1.15

# ---------------------------------------------------------------------------
# Chocolate-chip layouts, generated once with their own private RNG so they
# never disturb the game's real randomness (golden cookie spawns, etc).
# ---------------------------------------------------------------------------
_chip_rng = random.Random(7)
CHIP_OFFSETS = []
while len(CHIP_OFFSETS) < 22:
    dx = _chip_rng.randint(-115, 115)
    dy = _chip_rng.randint(-115, 115)
    if dx * dx + dy * dy < 115 * 115:
        CHIP_OFFSETS.append((dx, dy, _chip_rng.randint(4, 8)))

_chip_rng2 = random.Random(11)
CHIP_OFFSETS_SMALL = []
while len(CHIP_OFFSETS_SMALL) < 7:
    dx = _chip_rng2.randint(-18, 18)
    dy = _chip_rng2.randint(-18, 18)
    if dx * dx + dy * dy < 18 * 18:
        CHIP_OFFSETS_SMALL.append((dx, dy))

# ---------------------------------------------------------------------------
# Game data - original bakery names & flavor text, not copied from any
# existing clicker game.
# ---------------------------------------------------------------------------
BUILDINGS = [
    {"name": "Robo-Finger", "flavor": "Taps the cookie for you, tirelessly.",
     "base_cost": 15, "cps": 0.1, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Granny Baker", "flavor": "Bakes with love and suspicious speed.",
     "base_cost": 100, "cps": 1, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Cookie Garden", "flavor": "Grows cookies right off the vine.",
     "base_cost": 1100, "cps": 8, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Flour Mill", "flavor": "Grinds an ungodly amount of flour.",
     "base_cost": 12000, "cps": 47, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Baking Factory", "flavor": "Mass-produces cookies on an assembly line.",
     "base_cost": 130000, "cps": 260, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Cookie Vault", "flavor": "Cookies so secure they generate interest.",
     "base_cost": 1400000, "cps": 1400, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Sacred Oven", "flavor": "Blessed by a minor baking deity.",
     "base_cost": 20000000, "cps": 7800, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Arcane Bakery", "flavor": "Summons cookies from another dimension.",
     "base_cost": 330000000, "cps": 44000, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Cargo Rocket", "flavor": "Imports cookies from lunar bakeries.",
     "base_cost": 5100000000, "cps": 260000, "owned": 0, "upgraded": False, "cps_mult": 1},
    {"name": "Quantum Whisk", "flavor": "Bakes in parallel across timelines.",
     "base_cost": 75000000000, "cps": 1600000, "owned": 0, "upgraded": False, "cps_mult": 1},
]

CLICK_UPGRADES = [
    {"name": "Stronger Wrist", "flavor": "A firmer grip nets more crumbs per tap.",
     "cost": 50, "add": 1, "bought": False},
    {"name": "Copper Thimble", "flavor": "Protects your finger, somehow adds power.",
     "cost": 500, "add": 4, "bought": False},
    {"name": "Golden Spatula", "flavor": "Flips extra cookies into existence.",
     "cost": 10000, "add": 20, "bought": False},
    {"name": "Diamond Tapper", "flavor": "Doubles the force behind every click.",
     "cost": 100000, "mult": 2, "bought": False},
]

ACHIEVEMENTS = [   # (cookies baked this run, name) - the original seven
    (1, "First Crumb"),
    (100, "Cookie Enthusiast"),
    (10000, "Baker's Dozen Thousand"),
    (1000000, "Cookie Millionaire"),
    (100000000, "Industrial Baking"),
    (10000000000, "Cookie Overlord"),
    (1000000000000, "Beyond Cookies"),
]
# MORE ACHIEVEMENTS: (name, how to get it, test). Every achievement you own adds +1% to your production.
EXTRA_ACHIEVEMENTS = [
    ("Tapper", "Click the cookie 100 times", lambda: total_clicks >= 100),
    ("Clicker", "Click the cookie 1,000 times", lambda: total_clicks >= 1000),
    ("Finger of Steel", "Click the cookie 10,000 times", lambda: total_clicks >= 10000),
    ("Small Business", "Own 10 bakeries", lambda: buildings_owned() >= 10),
    ("Growing Empire", "Own 50 bakeries", lambda: buildings_owned() >= 50),
    ("Bakery Tycoon", "Own 100 bakeries", lambda: buildings_owned() >= 100),
    ("Cookie Conglomerate", "Own 250 bakeries", lambda: buildings_owned() >= 250),
    ("Lucky Find", "Click a golden cookie", lambda: golden_clicked >= 1),
    ("Gold Rush", "Click 10 golden cookies", lambda: golden_clicked >= 10),
    ("Golden Touch", "Click 50 golden cookies", lambda: golden_clicked >= 50),
    ("Steady Oven", "Bake 10 cookies per second", lambda: compute_cps() >= 10),
    ("Cookie Stream", "Bake 1,000 cookies per second", lambda: compute_cps() >= 1000),
    ("Cookie River", "Bake 1M cookies per second", lambda: compute_cps() >= 1e6),
    ("Fully Upgraded", "Buy every click upgrade", lambda: all(u["bought"] for u in CLICK_UPGRADES)),
    ("Double Trouble", "Upgrade 3 bakeries to x2", lambda: sum(b["upgraded"] for b in BUILDINGS) >= 3),
    ("Quantum Baker", "Own a Quantum Whisk", lambda: BUILDINGS[-1]["owned"] >= 1),
    ("Storm Chaser", "Catch 20 storm cookies", lambda: storm_caught >= 20),
    ("Reborn Baker", "PRESTIGE for the first time", lambda: prestige_count >= 1),
    ("Sprinkle Hoarder", "Own 10 Heavenly Sprinkles", lambda: sprinkles >= 10),
]
ACHIEVEMENT_BONUS = 0.01          # +1% production for every achievement
# PRESTIGE: start over from scratch, and get HEAVENLY SPRINKLES. Each one adds +5% to production forever.
# You've earned sprinkles = cube root of (all the cookies you've EVER baked / 1 million) - so 1 million = 1, 8 million = 2, 1 billion = 10...
SPRINKLE_BONUS = 0.05
SPRINKLE_UNIT = 1e6
# OFFLINE BAKING: while the game is closed your bakeries keep going at half speed (for up to 8 hours).
OFFLINE_RATE = 0.5
OFFLINE_MAX_HOURS = 8

SUFFIXES = ["", "K", "M", "B", "T", "Qa", "Qi", "Sx", "Sp", "Oc", "No", "Dc"]


def format_num(n):
    n = float(n)
    if abs(n) < 1000:
        if abs(n - round(n)) < 0.05:
            return f"{n:.0f}"
        return f"{n:.1f}"
    magnitude = 0
    while abs(n) >= 1000 and magnitude < len(SUFFIXES) - 1:
        n /= 1000.0
        magnitude += 1
    return f"{n:.2f}{SUFFIXES[magnitude]}"


def clamp(value, low, high):
    return max(low, min(high, value))


def building_cost(b):
    return b["base_cost"] * (COST_MULT ** b["owned"])


def building_upgrade_cost(b):
    return b["base_cost"] * 15


def compute_cps():
    total = 0.0
    for b in BUILDINGS:
        total += b["cps"] * b["owned"] * b["cps_mult"] * (boost_mult if boost_building is b["name"] and time.time() < boost_end else 1)
    return total * (1 + SPRINKLE_BONUS * sprinkles) * (1 + ACHIEVEMENT_BONUS * len(unlocked_achievements))


def buildings_owned():
    return sum(b["owned"] for b in BUILDINGS)


def sprinkles_available():
    """How many sprinkles all your baking (ever) is worth, minus the ones you already have."""
    return max(0, int(((lifetime_baked + total_baked) / SPRINKLE_UNIT) ** (1 / 3) + 1e-9) - sprinkles)


# ---------------------------------------------------------------------------
# Small visual-effect classes
# ---------------------------------------------------------------------------
class FloatingText:
    def __init__(self, x, y, text, color):
        self.x = x
        self.y = y
        self.text = text
        self.color = color
        self.life = 45
        self.vy = -1.3

    def update(self):
        self.y += self.vy
        self.vy *= 0.98
        self.life -= 1

    def draw(self, surface):
        if self.life <= 0:
            return
        alpha = int(255 * (self.life / 45))
        img = font_small.render(self.text, True, self.color)
        img.set_alpha(alpha)
        surface.blit(img, (self.x - img.get_width() // 2, self.y))


class Crumb:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 4.5)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed - 3
        self.life = 28
        self.size = random.randint(2, 4)

    def update(self):
        self.vy += 0.28
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self, surface):
        if self.life > 0:
            pygame.draw.circle(surface, (120, 80, 40), (int(self.x), int(self.y)), self.size)


class Toast:
    def __init__(self, text, color=DARK):
        self.text = text
        self.color = color
        self.life = 200

    def update(self):
        self.life -= 1

    def draw(self, surface, index):
        y = 18 + index * 32
        if self.life > 40:
            alpha = 255
        else:
            alpha = int(255 * self.life / 40)
        box = pygame.Surface((300, 26), pygame.SRCALPHA)
        pygame.draw.rect(box, (255, 255, 255, min(220, alpha)), box.get_rect(), border_radius=6)
        pygame.draw.rect(box, (*self.color, alpha), box.get_rect(), 2, border_radius=6)
        text_img = font_tiny.render(self.text, True, self.color)
        text_img.set_alpha(alpha)
        box.blit(text_img, (8, 6))
        surface.blit(box, (SCREEN_W - 315, y))


class GoldenCookie:
    def __init__(self):
        self.x = random.randint(140, 560)
        self.y = random.randint(60, 240)
        self.radius = 26
        self.life = 13 * FPS
        self.bob = random.uniform(0, math.tau)

    def update(self):
        self.life -= 1
        self.bob += 0.08

    def get_rect(self):
        wobble = math.sin(self.bob) * 4
        return pygame.Rect(self.x - self.radius, self.y + wobble - self.radius,
                            self.radius * 2, self.radius * 2)

    def draw(self, surface):
        wobble = math.sin(self.bob) * 4
        sy = self.y + wobble
        glow = pygame.Surface((self.radius * 4, self.radius * 4), pygame.SRCALPHA)
        pulse = 60 + int(25 * math.sin(self.bob * 2))
        pygame.draw.circle(glow, (255, 225, 120, pulse), (glow.get_width() // 2, glow.get_height() // 2),
                            self.radius + 16)
        surface.blit(glow, (self.x - glow.get_width() // 2, sy - glow.get_height() // 2))
        pygame.draw.circle(surface, (255, 215, 80), (self.x, int(sy)), self.radius)
        pygame.draw.circle(surface, (200, 150, 30), (self.x, int(sy)), self.radius, 3)
        for cx, cy in CHIP_OFFSETS_SMALL:
            pygame.draw.circle(surface, (130, 80, 25), (self.x + cx, int(sy) + cy), 2)


# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------
cookies = 0.0
total_baked = 0.0
click_power = 1.0

cps_buff_end = 0.0
cps_buff_mult = 1.0
click_buff_end = 0.0
click_buff_mult = 1.0

cookie_scale = 1.0
floating_texts = []
crumbs = []
toasts = []
unlocked_achievements = set()

golden = None
golden_spawn_timer = random.uniform(20, 35)

total_clicks = 0              # every click on the big cookie (ever)
golden_clicked = 0            # golden cookies clicked (ever)
storm_caught = 0              # cookies caught in COOKIE STORMS (ever)
sprinkles = 0                 # HEAVENLY SPRINKLES from prestige (+5% production each)
prestige_count = 0
lifetime_baked = 0.0          # cookies baked in earlier runs (before each prestige)
storm_end = 0.0               # COOKIE STORM: little cookies rain down - click them!
storm_drops = []              # [x, y, speed]
boost_building = None         # BAKERY BOOST: one kind of bakery bakes x10 for a while
boost_end = 0.0
boost_mult = 10
screen_mode = "game"          # "game", "achievements" (A) or "prestige" (P)

shop_scroll = 0
reset_confirm_timer = 0
autosave_timer = FPS * 30
save_flash_timer = 0


def save_game():
    data = {
        "cookies": cookies,
        "total_baked": total_baked,
        "click_power": click_power,
        "buildings": [{"owned": b["owned"], "upgraded": b["upgraded"]} for b in BUILDINGS],
        "click_upgrades": [u["bought"] for u in CLICK_UPGRADES],
        "achievements": list(unlocked_achievements),
        "total_clicks": total_clicks, "golden_clicked": golden_clicked, "storm_caught": storm_caught,
        "sprinkles": sprinkles, "prestige_count": prestige_count, "lifetime_baked": lifetime_baked,
        "saved_at": time.time(),
    }
    try:
        with open(SAVE_PATH, "w") as f:
            json.dump(data, f)
    except OSError:
        pass


def load_game():
    global cookies, total_baked, click_power, unlocked_achievements
    if not os.path.exists(SAVE_PATH):
        return
    try:
        with open(SAVE_PATH) as f:
            data = json.load(f)
    except (OSError, ValueError):
        return
    cookies = data.get("cookies", 0.0)
    total_baked = data.get("total_baked", cookies)
    click_power = data.get("click_power", 1.0)
    for b, saved in zip(BUILDINGS, data.get("buildings", [])):
        b["owned"] = saved.get("owned", 0)
        b["upgraded"] = saved.get("upgraded", False)
        b["cps_mult"] = 2 if b["upgraded"] else 1
    for u, bought in zip(CLICK_UPGRADES, data.get("click_upgrades", [])):
        u["bought"] = bought
    unlocked_achievements = set(data.get("achievements", []))
    global total_clicks, golden_clicked, storm_caught, sprinkles, prestige_count, lifetime_baked

    def num(key, default=0):
        v = data.get(key, default)
        return v if isinstance(v, (int, float)) and not isinstance(v, bool) and v >= 0 else default
    total_clicks, golden_clicked, storm_caught = int(num("total_clicks")), int(num("golden_clicked")), int(num("storm_caught"))
    sprinkles, prestige_count, lifetime_baked = int(num("sprinkles")), int(num("prestige_count")), float(num("lifetime_baked", 0.0))
    saved_at = num("saved_at", 0)
    away = time.time() - saved_at if saved_at else 0
    if away > 60:                                     # OFFLINE BAKING: your bakeries kept going while you were away
        away = min(away, OFFLINE_MAX_HOURS * 3600)
        earned = compute_cps() * OFFLINE_RATE * away
        if earned >= 1:
            cookies += earned
            total_baked += earned
            hours, mins = int(away // 3600), int(away % 3600 // 60)
            toasts.append(Toast(f"While you were away ({hours}h {mins}m): +{format_num(earned)} cookies!", GREEN))


def reset_all():
    global cookies, total_baked, click_power, unlocked_achievements
    cookies = 0.0
    total_baked = 0.0
    click_power = 1.0
    for b in BUILDINGS:
        b["owned"] = 0
        b["upgraded"] = False
        b["cps_mult"] = 1
    for u in CLICK_UPGRADES:
        u["bought"] = False
    unlocked_achievements = set()
    global total_clicks, golden_clicked, storm_caught, sprinkles, prestige_count, lifetime_baked
    total_clicks = golden_clicked = storm_caught = sprinkles = prestige_count = 0
    lifetime_baked = 0.0
    toasts.append(Toast("Progress reset.", RED))
    save_game()


def do_prestige():
    """Start over: your cookies, bakeries and upgrades go, but you keep your achievements and gain HEAVENLY SPRINKLES."""
    global cookies, total_baked, click_power, sprinkles, prestige_count, lifetime_baked
    gain = sprinkles_available()
    if gain <= 0:
        return False
    lifetime_baked += total_baked
    sprinkles += gain
    prestige_count += 1
    cookies, total_baked, click_power = 0.0, 0.0, 1.0
    for b in BUILDINGS:
        b["owned"], b["upgraded"], b["cps_mult"] = 0, False, 1
    for u in CLICK_UPGRADES:
        u["bought"] = False
    toasts.append(Toast(f"PRESTIGE! +{gain} Heavenly Sprinkles (+{int(SPRINKLE_BONUS * 100 * sprinkles)}% forever)", GOLD))
    save_game()
    return True


def check_achievements():
    for threshold, name in ACHIEVEMENTS:
        if total_baked >= threshold and name not in unlocked_achievements:
            unlocked_achievements.add(name)
            toasts.append(Toast(f"Achievement unlocked: {name}", GOLD))
    for name, _desc, test in EXTRA_ACHIEVEMENTS:
        if name not in unlocked_achievements and test():
            unlocked_achievements.add(name)
            toasts.append(Toast(f"Achievement unlocked: {name}  (+1% production)", GOLD))


def all_achievements():
    """Every achievement as (name, how to get it)."""
    return [(name, f"Bake {format_num(t)} cookie" + ("s" if t != 1 else "")) for t, name in ACHIEVEMENTS] + [(n, d) for n, d, _ in EXTRA_ACHIEVEMENTS]


def buy_click_upgrade(u):
    global cookies, click_power
    if u["bought"] or cookies < u["cost"]:
        return
    cookies -= u["cost"]
    u["bought"] = True
    if "mult" in u:
        click_power *= u["mult"]
    else:
        click_power += u["add"]
    toasts.append(Toast(f"Bought {u['name']}!", GREEN))


def buy_building(b):
    global cookies
    cost = building_cost(b)
    if cookies < cost:
        return
    cookies -= cost
    b["owned"] += 1


def buy_building_upgrade(b):
    global cookies
    cost = building_upgrade_cost(b)
    if b["upgraded"] or cookies < cost:
        return
    cookies -= cost
    b["upgraded"] = True
    b["cps_mult"] = 2
    toasts.append(Toast(f"{b['name']} upgraded - CPS doubled!", GREEN))


def trigger_golden_effect():
    global cps_buff_mult, cps_buff_end, click_buff_mult, click_buff_end, cookies, total_baked, golden_clicked
    global storm_end, boost_building, boost_end
    golden_clicked += 1
    now = time.time()
    roll = random.random()
    if roll < 0.15:                                   # COOKIE STORM: little cookies rain down for 8 seconds - click them!
        storm_end = now + 8
        toasts.append(Toast("COOKIE STORM! Click the falling cookies!", GOLD))
        return
    owned = [b for b in BUILDINGS if b["owned"] > 0]
    if roll < 0.3 and owned:                          # BAKERY BOOST: one kind of bakery bakes x10 for 20 seconds
        boost_building, boost_end = random.choice(owned)["name"], now + 20
        toasts.append(Toast(f"BAKERY BOOST! {boost_building} x{boost_mult} for 20s", GOLD))
        return
    roll = random.random()
    if roll < 0.4:
        cps_buff_mult = 7
        cps_buff_end = now + 13
        toasts.append(Toast("Frenzy! Production x7 for 13s", GOLD))
    elif roll < 0.7:
        click_buff_mult = 7
        click_buff_end = now + 13
        toasts.append(Toast("Click Frenzy! Taps x7 for 13s", GOLD))
    else:
        bonus = max(60.0, compute_cps() * 60 * 0.4 + cookies * 0.1)
        cookies += bonus
        total_baked += bonus
        toasts.append(Toast(f"Lucky cookie! +{format_num(bonus)} cookies", GOLD))


def update_storm(dt):
    """COOKIE STORM: drop little cookies while it lasts; they fall off the bottom if you miss them."""
    if time.time() < storm_end and random.random() < 0.12:
        storm_drops.append([random.randint(40, 560), -20, random.uniform(2.5, 4.5)])
    for d in storm_drops:
        d[1] += d[2]
    storm_drops[:] = [d for d in storm_drops if d[1] < SCREEN_H + 20]


def catch_storm_cookie(mx, my):
    """Clicked a falling storm cookie? Each one is worth 5 seconds of baking (at least 10 cookies)."""
    global cookies, total_baked, storm_caught
    for d in storm_drops:
        if (mx - d[0]) ** 2 + (my - d[1]) ** 2 < 22 * 22:
            storm_drops.remove(d)
            amount = max(10.0, compute_cps() * 5)
            cookies += amount
            total_baked += amount
            storm_caught += 1
            floating_texts.append(FloatingText(mx, my - 10, f"+{format_num(amount)}", (200, 130, 0)))
            return True
    return False


def draw_storm(surface):
    for x, y, _ in storm_drops:
        pygame.draw.circle(surface, (255, 215, 80), (int(x), int(y)), 15)
        pygame.draw.circle(surface, (200, 150, 30), (int(x), int(y)), 15, 2)
        for cx, cy in CHIP_OFFSETS_SMALL[:4]:
            pygame.draw.circle(surface, (130, 80, 25), (int(x) + cx // 2, int(y) + cy // 2), 2)


def draw_achievements_screen(surface):
    surface.fill(CREAM)
    title = font_big.render("Achievements", True, BROWN)
    surface.blit(title, (SCREEN_W // 2 - title.get_width() // 2, 16))
    items = all_achievements()
    got = sum(1 for n, _ in items if n in unlocked_achievements)
    sub = font_small.render(f"{got} / {len(items)} unlocked   -   each one gives +1% production (now +{got}%)", True, GRAY)
    surface.blit(sub, (SCREEN_W // 2 - sub.get_width() // 2, 66))
    half = (len(items) + 1) // 2
    for i, (name, desc) in enumerate(items):
        col, row = i // half, i % half
        x, y = 30 + col * 480, 100 + row * 36
        have = name in unlocked_achievements
        pygame.draw.rect(surface, GOLD_LIGHT if have else CREAM_DARK, (x, y, 460, 32), border_radius=6)
        pygame.draw.rect(surface, GOLD if have else GRAY, (x, y, 460, 32), 2, border_radius=6)
        if have:                                          # (a little gold medal)
            pygame.draw.circle(surface, GOLD, (x + 16, y + 16), 9)
            pygame.draw.circle(surface, BROWN, (x + 16, y + 16), 9, 2)
        surface.blit(font_small.render(name, True, DARK if have else GRAY), (x + 32, y + 4))
        surface.blit(font_tiny.render(desc, True, BROWN if have else GRAY), (x + 250, y + 9))
    hint = font_small.render("Press A or ESC to go back", True, GRAY)
    surface.blit(hint, (SCREEN_W // 2 - hint.get_width() // 2, SCREEN_H - 30))


def draw_prestige_screen(surface):
    surface.fill((40, 30, 60))
    lines = [("PRESTIGE", font_huge, GOLD_LIGHT), ("", font_small, WHITE),
             (f"You have {sprinkles} Heavenly Sprinkles  (+{int(SPRINKLE_BONUS * 100 * sprinkles)}% production)", font_med, WHITE),
             ("", font_small, WHITE),
             ("Prestige starts you over from zero cookies, with no bakeries and no upgrades.", font_small, (220, 210, 240)),
             ("You KEEP your achievements, and you get HEAVENLY SPRINKLES: +5% production each, forever.", font_small, (220, 210, 240)),
             ("", font_small, WHITE)]
    gain = sprinkles_available()
    if gain > 0:
        lines += [(f"Prestige now for +{gain} sprinkles!", font_big, GOLD_LIGHT), ("Press ENTER to prestige, or ESC to go back", font_med, WHITE)]
    else:
        need = ((sprinkles + 1) ** 3) * SPRINKLE_UNIT - lifetime_baked - total_baked
        lines += [("Not enough yet for a sprinkle.", font_big, (200, 180, 220)),
                  (f"Bake {format_num(max(0, need))} more cookies for your next one.", font_med, WHITE), ("Press ESC to go back", font_small, GRAY)]
    y = 110
    for text, font, col in lines:
        if text:
            img = font.render(text, True, col)
            surface.blit(img, (SCREEN_W // 2 - img.get_width() // 2, y))
        y += font.get_height() + 10


def do_cookie_click(mx, my):
    global cookies, total_baked, cookie_scale, total_clicks
    total_clicks += 1
    now = time.time()
    mult = click_buff_mult if now < click_buff_end else 1.0
    amount = click_power * mult
    cookies += amount
    total_baked += amount
    cookie_scale = 0.88
    floating_texts.append(FloatingText(mx + random.randint(-10, 10), my - 10,
                                        f"+{format_num(amount)}", BROWN))
    for _ in range(6):
        crumbs.append(Crumb(mx, my))


# ---------------------------------------------------------------------------
# Shop layout
# ---------------------------------------------------------------------------
def build_shop_rows():
    rows = []
    y = 0
    rows.append({"type": "header", "label": "Upgrades", "y": y})
    y += 26
    for i in range(len(CLICK_UPGRADES)):
        rows.append({"type": "click_upgrade", "index": i, "y": y, "h": 52})
        y += 58
    y += 8
    rows.append({"type": "header", "label": "Bakeries", "y": y})
    y += 26
    for i, b in enumerate(BUILDINGS):
        rows.append({"type": "building", "index": i, "y": y, "h": 62})
        y += 66
        if b["owned"] >= 10 and not b["upgraded"]:
            rows.append({"type": "building_upgrade", "index": i, "y": y, "h": 26})
            y += 30
    return rows, y


def draw_shop(surface, shop_rows):
    surface.set_clip(PANEL_RECT)
    pygame.draw.rect(surface, PANEL_BG, PANEL_RECT)

    for row in shop_rows:
        row_top = row["y"]
        if row["type"] == "header":
            if not (PANEL_Y - 30 < row_top < PANEL_Y + PANEL_H):
                continue
            label = font_med.render(row["label"], True, BROWN)
            surface.blit(label, (PANEL_X + 12, row_top))
            pygame.draw.line(surface, BROWN_LIGHT, (PANEL_X + 10, row_top + 26),
                              (PANEL_X + PANEL_W - 10, row_top + 26), 1)
            continue

        h = row["h"]
        if row_top + h < PANEL_Y or row_top > PANEL_Y + PANEL_H:
            continue
        rect = pygame.Rect(PANEL_X + 8, row_top, PANEL_W - 16, h)

        if row["type"] == "click_upgrade":
            u = CLICK_UPGRADES[row["index"]]
            affordable = cookies >= u["cost"] and not u["bought"]
            if u["bought"]:
                bg, border = CREAM_DARK, GRAY
            elif affordable:
                bg, border = (255, 250, 235), GOLD
            else:
                bg, border = CREAM, GRAY
            pygame.draw.rect(surface, bg, rect, border_radius=6)
            pygame.draw.rect(surface, border, rect, 2, border_radius=6)
            name = font_small.render(u["name"], True, DARK)
            surface.blit(name, (rect.x + 8, rect.y + 5))
            flavor = font_tiny.render(u["flavor"], True, GRAY)
            surface.blit(flavor, (rect.x + 8, rect.y + 24))
            cost_text = "OWNED" if u["bought"] else format_num(u["cost"])
            cost_color = GREEN if u["bought"] else (BROWN if affordable else GRAY)
            cost_img = font_small.render(cost_text, True, cost_color)
            surface.blit(cost_img, (rect.right - cost_img.get_width() - 8, rect.y + 16))

        elif row["type"] == "building":
            b = BUILDINGS[row["index"]]
            cost = building_cost(b)
            affordable = cookies >= cost
            bg = (255, 250, 235) if affordable else CREAM
            pygame.draw.rect(surface, bg, rect, border_radius=6)
            pygame.draw.rect(surface, GOLD if affordable else GRAY, rect, 2, border_radius=6)

            name_color = DARK
            name = font_small.render(b["name"], True, name_color)
            surface.blit(name, (rect.x + 8, rect.y + 5))
            if b["upgraded"]:
                star = font_tiny.render("UPGRADED x2", True, GREEN)
                surface.blit(star, (rect.x + 8 + name.get_width() + 8, rect.y + 8))
            flavor = font_tiny.render(b["flavor"], True, GRAY)
            surface.blit(flavor, (rect.x + 8, rect.y + 24))

            owned_text = font_tiny.render(f"owned: {b['owned']}", True, BROWN)
            surface.blit(owned_text, (rect.x + 8, rect.y + 42))
            each_cps = b["cps"] * b["cps_mult"]
            cps_text = font_tiny.render(f"{format_num(each_cps)} cps each", True, BROWN)
            surface.blit(cps_text, (rect.x + 110, rect.y + 42))

            cost_color = BROWN if affordable else GRAY
            cost_img = font_small.render(format_num(cost), True, cost_color)
            surface.blit(cost_img, (rect.right - cost_img.get_width() - 8, rect.y + 40))

        elif row["type"] == "building_upgrade":
            b = BUILDINGS[row["index"]]
            cost = building_upgrade_cost(b)
            affordable = cookies >= cost
            bg = GOLD_LIGHT if affordable else CREAM_DARK
            pygame.draw.rect(surface, bg, rect, border_radius=5)
            pygame.draw.rect(surface, GOLD, rect, 1, border_radius=5)
            label = font_tiny.render(f"UPGRADE: double CPS  -  {format_num(cost)}", True, DARK)
            surface.blit(label, (rect.x + 8, rect.y + 6))

    surface.set_clip(None)

    # scrollbar
    _, content_h = build_shop_rows()
    if content_h > PANEL_H:
        track = pygame.Rect(PANEL_X + PANEL_W - 6, PANEL_Y, 5, PANEL_H)
        pygame.draw.rect(surface, CREAM_DARK, track, border_radius=3)
        thumb_h = max(20, int(PANEL_H * PANEL_H / content_h))
        max_scroll = content_h - PANEL_H
        thumb_y = PANEL_Y + int((PANEL_H - thumb_h) * (shop_scroll / max_scroll)) if max_scroll > 0 else PANEL_Y
        pygame.draw.rect(surface, BROWN_LIGHT, (PANEL_X + PANEL_W - 6, thumb_y, 5, thumb_h), border_radius=3)

    pygame.draw.rect(surface, BROWN, PANEL_RECT, 3, border_radius=8)


def handle_shop_click(mx, my, shop_rows):
    if not PANEL_RECT.collidepoint(mx, my):
        return
    for row in shop_rows:
        if row["type"] == "header":
            continue
        rect = pygame.Rect(PANEL_X + 8, row["y"], PANEL_W - 16, row["h"])
        if not PANEL_RECT.colliderect(rect):
            continue
        if rect.collidepoint(mx, my):
            if row["type"] == "click_upgrade":
                buy_click_upgrade(CLICK_UPGRADES[row["index"]])
            elif row["type"] == "building":
                buy_building(BUILDINGS[row["index"]])
            elif row["type"] == "building_upgrade":
                buy_building_upgrade(BUILDINGS[row["index"]])
            return


# ---------------------------------------------------------------------------
# Main drawing helpers
# ---------------------------------------------------------------------------
def draw_background(surface):
    surface.fill(CREAM)
    for i in range(0, SCREEN_H, 4):
        shade = 4 if (i // 4) % 2 == 0 else 0
        pygame.draw.line(surface, (CREAM[0] - shade, CREAM[1] - shade, CREAM[2] - shade), (0, i), (SCREEN_W, i))


def draw_cookie(surface):
    scale = cookie_scale
    r = int(COOKIE_RADIUS * scale)
    pygame.draw.circle(surface, (196, 140, 80), (COOKIE_X, COOKIE_Y), r)
    pygame.draw.circle(surface, (150, 100, 55), (COOKIE_X, COOKIE_Y), r, 6)
    for dx, dy, cr in CHIP_OFFSETS:
        cx = COOKIE_X + int(dx * scale)
        cy = COOKIE_Y + int(dy * scale)
        if (cx - COOKIE_X) ** 2 + (cy - COOKIE_Y) ** 2 < r * r:
            pygame.draw.circle(surface, (90, 55, 25), (cx, cy), max(2, int(cr * scale)))


def draw_hud(surface):
    count_img = font_huge.render(format_num(cookies), True, BROWN)
    surface.blit(count_img, (SCREEN_W // 2 - count_img.get_width() // 2 - 155, 12))
    label_img = font_small.render("cookies", True, GRAY)
    surface.blit(label_img, (SCREEN_W // 2 - label_img.get_width() // 2 - 155, 62))

    cps = compute_cps()
    cps_img = font_med.render(f"{format_num(cps)} per second", True, BROWN_LIGHT)
    surface.blit(cps_img, (30, 92))

    click_img = font_tiny.render(f"click power: {format_num(click_power)}", True, GRAY)
    surface.blit(click_img, (30, 118))

    if sprinkles:
        spr = font_tiny.render(f"heavenly sprinkles: {sprinkles} (+{int(SPRINKLE_BONUS * 100 * sprinkles)}%)", True, (150, 90, 200))
        surface.blit(spr, (200, 118))
    now = time.time()
    if now < boost_end and boost_building:
        boost = font_small.render(f"BAKERY BOOST: {boost_building} x{boost_mult}  ({int(boost_end - now) + 1}s)", True, (200, 130, 0))
        surface.blit(boost, (30, 162))
    if now < storm_end:
        storm = font_small.render(f"COOKIE STORM!  ({int(storm_end - now) + 1}s)", True, (200, 130, 0))
        surface.blit(storm, (300, 140))
    if now < cps_buff_end:
        remain = int(cps_buff_end - now) + 1
        banner = font_small.render(f"FRENZY x7  ({remain}s)", True, (200, 130, 0))
        surface.blit(banner, (30, 140))
    elif now < click_buff_end:
        remain = int(click_buff_end - now) + 1
        banner = font_small.render(f"CLICK FRENZY x7  ({remain}s)", True, (200, 130, 0))
        surface.blit(banner, (30, 140))

    hint = font_tiny.render("A: achievements    P: prestige    S: save    R,R: reset    ESC: quit", True, GRAY)
    surface.blit(hint, (30, SCREEN_H - 26))

    if reset_confirm_timer > 0:
        warn = font_small.render("Press R again to confirm reset!", True, RED)
        surface.blit(warn, (30, SCREEN_H - 52))

    if save_flash_timer > 0:
        saved_img = font_tiny.render("Saved.", True, GREEN)
        surface.blit(saved_img, (30, SCREEN_H - 26 - 20))


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
load_game()

running = True
async def _web_main():
    global autosave_timer, c, content_h, cookie_scale, cookies, cps_mult_active, dt, event, ft, gain, golden, golden_spawn_timer, i, max_scroll, mx, my, now, r, reset_confirm_timer, running, save_flash_timer, screen_mode, shop_rows, shop_scroll, t, total_baked
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        dt = clock.tick(FPS) / 1000.0

        shop_rows, content_h = build_shop_rows()
        max_scroll = max(0, content_h - PANEL_H)
        shop_scroll = clamp(shop_scroll, 0, max_scroll)
        shop_rows = [dict(r, y=PANEL_Y + r["y"] - shop_scroll) for r in shop_rows]

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                save_game()
                running = False
            elif event.type == pygame.KEYDOWN and screen_mode != "game":
                if screen_mode == "prestige" and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                    do_prestige()
                    screen_mode = "game"
                elif event.key in (pygame.K_ESCAPE, pygame.K_a, pygame.K_p):
                    screen_mode = "game"
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_a:
                    screen_mode = "achievements"
                elif event.key == pygame.K_p:
                    screen_mode = "prestige"
                elif event.key == pygame.K_ESCAPE:
                    save_game()                                 # (website: Esc just saves)
                elif event.key == pygame.K_s:
                    save_game()
                    save_flash_timer = FPS * 2
                elif event.key == pygame.K_r:
                    if reset_confirm_timer > 0:
                        reset_all()
                        reset_confirm_timer = 0
                    else:
                        reset_confirm_timer = FPS * 3
            elif event.type == pygame.MOUSEWHEEL:
                if PANEL_RECT.collidepoint(pygame.mouse.get_pos()):
                    shop_scroll -= event.y * 30
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and screen_mode != "game":
                screen_mode = "game"
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                if storm_drops and catch_storm_cookie(mx, my):
                    pass
                elif PANEL_RECT.collidepoint(mx, my):
                    handle_shop_click(mx, my, shop_rows)
                elif golden is not None and golden.get_rect().collidepoint(mx, my):
                    trigger_golden_effect()
                    golden = None
                    golden_spawn_timer = random.uniform(25, 45)
                elif (mx - COOKIE_X) ** 2 + (my - COOKIE_Y) ** 2 < COOKIE_RADIUS * COOKIE_RADIUS:
                    do_cookie_click(mx, my)

        # ---- Update ----
        cookie_scale += (1.0 - cookie_scale) * 0.25

        now = time.time()
        cps_mult_active = cps_buff_mult if now < cps_buff_end else 1.0
        gain = compute_cps() * cps_mult_active * dt
        cookies += gain
        total_baked += gain

        check_achievements()
        update_storm(dt)

        if golden is None:
            golden_spawn_timer -= dt
            if golden_spawn_timer <= 0:
                golden = GoldenCookie()
        else:
            golden.update()
            if golden.life <= 0:
                golden = None
                golden_spawn_timer = random.uniform(25, 45)

        for ft in floating_texts[:]:
            ft.update()
            if ft.life <= 0:
                floating_texts.remove(ft)
        for c in crumbs[:]:
            c.update()
            if c.life <= 0:
                crumbs.remove(c)
        for t in toasts[:]:
            t.update()
            if t.life <= 0:
                toasts.remove(t)

        if reset_confirm_timer > 0:
            reset_confirm_timer -= 1
        if save_flash_timer > 0:
            save_flash_timer -= 1

        autosave_timer -= 1
        if autosave_timer <= 0:
            save_game()
            autosave_timer = FPS * 30

        # ---- Draw ----
        if screen_mode == "achievements":
            draw_achievements_screen(screen)
            pygame.display.flip()
            continue
        if screen_mode == "prestige":
            draw_prestige_screen(screen)
            pygame.display.flip()
            continue
        draw_background(screen)
        draw_cookie(screen)
        for c in crumbs:
            c.draw(screen)
        for ft in floating_texts:
            ft.draw(screen)
        if golden is not None:
            golden.draw(screen)
        draw_storm(screen)

        draw_shop(screen, shop_rows)
        draw_hud(screen)

        for i, t in enumerate(toasts):
            t.draw(screen, i)

        pygame.display.flip()

    save_game()
    pygame.quit()
    sys.exit()


asyncio.run(_web_main())
