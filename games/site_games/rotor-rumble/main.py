"""ROTOR RUMBLE - Top-down helicopter arena shooter (FFA, Team Battle, CTF, Solo & Multiplayer).

Controls:
    W A S D (or arrows)   fly
    Mouse                 aim (helicopter nose tracks your cursor)
    Left click (hold)     shoot
    Right click / SPACE   fire a homing MISSILE (once upgraded)
    SHIFT                 deploy decoy FLARES (base ability, breaks missile locks)
    1 - 7                 spend an upgrade point
    O                     play online with friends (from the title screen)
    ENTER                 start / respawn (keeps 50% XP as unspent points)
    ESC                   back to menu (or quit on desktop)

Run locally:  python main.py
To play online locally, put games/shared/copper_net.py next to this file and run: pip install websockets
"""
# ---- (website version) keep .json save files in the browser ----
import asyncio
import math
import random
import sys

if sys.platform == "emscripten":
    import builtins as _web_b, io as _web_io, os as _web_os
    try:
        import platform as _web_pf
        _web_ls = _web_pf.window.localStorage
    except Exception:
        _web_ls = None
    if _web_ls is not None:
        _web_open, _web_exists = _web_b.open, _web_os.path.exists

        def _web_key(p):
            return "copper-cloud:rotor-rumble:" + _web_os.path.basename(str(p))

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
# ---- (end website save shim) ----

import pygame

try:
    import copper_net        # online play; the website adds this file
except ImportError:
    copper_net = None

pygame.init()
WIDTH, HEIGHT = 1000, 680
WORLD = 5000                        # expanded arena
FPS = 60
BOT_COUNT = 11                      # total bots in solo mode (even split in team modes)
BOT_FIRE_SLOWER = 1.4
BOT_AIM_WOBBLE = 0.14
SPAWN_SHIELD = 180                  # 3s invulnerability on spawn
CRATE_COUNT = 42
FLARE_COOLDOWN = 420                # 7 seconds
RESPAWN_XP_KEEP = 0.50              # keep 50% of total XP as unspent upgrade points
TEAM_KILL_GOAL = 30
CTF_CAPTURE_GOAL = 3
STANDOFF_FRAMES = 1800              # 30s with both flags taken: carriers start to overheat
MIN_SPAWN_ENEMY_DIST = 950          # bots & players spawn far from live enemies

VERSION = "2.1.0"                   # friends need the same version to play together
MEGA_FIRST, MEGA_EVERY = 1500, (2700, 4200)   # frames until mega crates arrive (60 = 1 second)

MODES = [
    ("ffa", "FREE-FOR-ALL", "Climb to the top of the leaderboard"),
    ("team", "TEAM BATTLE", f"Red vs Blue — first team to {TEAM_KILL_GOAL} kills wins"),
    ("ctf", "CAPTURE THE FLAG", f"Steal the enemy flag — first to {CTF_CAPTURE_GOAL} captures wins"),
]

MODE_IDS = [m[0] for m in MODES]
TEAMS = [None, "red", "blue"]
FLAG_STATES = ["home", "carried", "dropped"]
EVENTS = ["shot_down", "flag_dropped", "captured", "flag_back", "returned", "took_flag", "mega_coming", "mega_broken", "left", "standoff"]

UPGRADES = [
    ("damage", "DAMAGE", "+20% bullet damage", 8),
    ("rate", "FIRE RATE", "shoot 12% faster", 8),
    ("speed", "SPEED", "+10% flying speed", 6),
    ("armor", "ARMOUR", "+25 max health", 8),
    ("repair", "REPAIR", "heal faster", 6),
    ("guns", "MORE GUNS", "+1 nose gun", 3),
    ("missile", "MISSILES", "homing missiles (SPACE)", 4),
]

# Flatter XP curve with a soft ceiling so late-game upgrades stay reachable
XP_FOR_LEVEL = lambda lv: min(260, 35 + 22 * lv)

NAMES = [
    "Hornet", "Blade", "Vortex", "Talon", "Skyjack", "Rotorhead", "Nimbus",
    "Raptor", "Gale", "Cobra", "Whirly", "Zephyr", "Falcon", "Thunder",
    "Kestrel", "Buzz", "Typhoon", "Spinner", "Striker", "Comet",
]
COLORS = [
    (230, 80, 70), (80, 160, 240), (250, 200, 60), (160, 90, 230),
    (60, 200, 120), (250, 140, 50), (240, 100, 190), (120, 220, 230),
    (200, 200, 210), (150, 200, 70), (230, 150, 150), (100, 120, 230),
]
PLAYER_COLOR = (60, 230, 140)
TEAM_COLORS = {"red": (235, 78, 72), "blue": (72, 155, 245)}
TEAM_LIGHT = {"red": (255, 145, 140), "blue": (145, 205, 255)}

# What bots like to buy first, by job
BOT_TASTE = {
    "attacker": {"speed": 4, "armor": 3, "guns": 3, "damage": 2, "rate": 2},
    "defender": {"damage": 4, "rate": 4, "guns": 3, "missile": 3, "armor": 2},
    "roamer": {"damage": 3, "rate": 3, "armor": 3, "guns": 3, "missile": 2, "speed": 2},
}

WHITE = (255, 255, 255)
DIM = (170, 180, 200)
GOLD = (255, 214, 90)
CYAN = (120, 255, 220)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Rotor Rumble")
clock = pygame.time.Clock()
font_tiny = pygame.font.SysFont("Arial", 13, bold=True)
font_small = pygame.font.SysFont("Arial", 17, bold=True)
font_med = pygame.font.SysFont("Arial", 26, bold=True)
font_big = pygame.font.SysFont("Arial", 56, bold=True)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def angle_diff(a, b):
    return (a - b + math.pi) % math.tau - math.pi


def level_from_xp(total_xp):
    """Convert total retained XP into (level, remaining_xp, unspent_points)."""
    lv = 1
    rem = int(total_xp)
    while rem >= XP_FOR_LEVEL(lv):
        rem -= XP_FOR_LEVEL(lv)
        lv += 1
    return lv, rem, lv - 1


def circle_rect_push(x, y, r, rect):
    """Resolve circle-vs-rect collision. Returns (nx, ny, hit_x, hit_y)."""
    cx = clamp(x, rect.left, rect.right)
    cy = clamp(y, rect.top, rect.bottom)
    dx, dy = x - cx, y - cy
    d2 = dx * dx + dy * dy
    if d2 >= r * r:
        return x, y, False, False
    if d2 == 0:
        # Center inside rect: push out through nearest face
        dl = abs(x - rect.left)
        dr = abs(rect.right - x)
        dt = abs(y - rect.top)
        db = abs(rect.bottom - y)
        m = min(dl, dr, dt, db)
        if m == dl:
            return rect.left - r, y, True, False
        if m == dr:
            return rect.right + r, y, True, False
        if m == dt:
            return x, rect.top - r, False, True
        return x, rect.bottom + r, False, True
    d = math.sqrt(d2)
    push = r - d
    nx = x + (dx / d) * push
    ny = y + (dy / d) * push
    return nx, ny, abs(dx) > abs(dy), abs(dy) >= abs(dx)


# ---------------------------------------------------------------------------
# Map: terrain, irregular blocky solid obstacles, and fly-through landmarks
# ---------------------------------------------------------------------------
def make_map(seed=7):
    rng = random.Random(seed)
    tile = 200
    patches = []
    for gx in range(0, WORLD, tile):
        for gy in range(0, WORLD, tile):
            g = rng.randint(-10, 10)
            patches.append((gx, gy, (66 + g, 124 + g, 66 + g // 2)))

    # Winding river running roughly north-south through the middle third
    river = [(WORLD // 2 + rng.randint(-260, 260), 0)]
    rx, ry = river[0]
    while ry < WORLD:
        ry += 250
        rx = clamp(rx + rng.randint(-180, 180), WORLD // 2 - 480, WORLD // 2 + 480)
        river.append((rx, ry))

    # Team bases (used in Team Battle & CTF)
    bases = {
        "red": (520, WORLD // 2),
        "blue": (WORLD - 520, WORLD // 2),
    }

    # Fly-through landmarks: open-ended corridors with solid side walls and an overhead roof
    # Each landmark: {"name", "floor": Rect, "roof": Rect, "walls": [Rect, Rect], "orient": "h"|"v"}
    landmarks = []

    def add_hangar(cx, cy, orient="h", length=340, lane=150, wall_t=36, label="HANGAR"):
        if orient == "h":
            floor = pygame.Rect(cx - length // 2, cy - lane // 2, length, lane)
            w1 = pygame.Rect(cx - length // 2, cy - lane // 2 - wall_t, length, wall_t)
            w2 = pygame.Rect(cx - length // 2, cy + lane // 2, length, wall_t)
            roof = pygame.Rect(cx - length // 2 + 10, cy - lane // 2 - wall_t, length - 20, lane + wall_t * 2)
        else:
            floor = pygame.Rect(cx - lane // 2, cy - length // 2, lane, length)
            w1 = pygame.Rect(cx - lane // 2 - wall_t, cy - length // 2, wall_t, length)
            w2 = pygame.Rect(cx + lane // 2, cy - length // 2, wall_t, length)
            roof = pygame.Rect(cx - lane // 2 - wall_t, cy - length // 2 + 10, lane + wall_t * 2, length - 20)
        landmarks.append({"name": label, "floor": floor, "roof": roof, "walls": [w1, w2], "orient": orient})

    # Central Sky-Bridge over the river + two flanking aircraft hangars
    mid_rx = river[len(river) // 2][0]
    add_hangar(int(mid_rx), WORLD // 2, orient="h", length=400, lane=165, wall_t=38, label="RIVER OVERPASS")
    add_hangar(WORLD // 2 - 900, WORLD // 2 - 950, orient="v", length=330, lane=150, wall_t=34, label="NORTH HANGAR")
    add_hangar(WORLD // 2 + 900, WORLD // 2 + 950, orient="v", length=330, lane=150, wall_t=34, label="SOUTH HANGAR")

    # Compact, irregular blocky solid obstacles (L-shapes, T-shapes, stepped ridges)
    solid_groups = []
    solid_rects = []
    for lm in landmarks:
        solid_rects.extend(lm["walls"])

    def area_clear(rects):
        for r in rects:
            inflated = r.inflate(150, 150)
            # Keep clear of arena edges and team base zones
            if r.left < 240 or r.right > WORLD - 240 or r.top < 240 or r.bottom > WORLD - 240:
                return False
            for bx, by in bases.values():
                if math.hypot(r.centerx - bx, r.centery - by) < 520:
                    return False
            for lm in landmarks:
                if inflated.colliderect(lm["roof"].inflate(140, 140)):
                    return False
            for other in solid_rects:
                if inflated.colliderect(other):
                    return False
        return True

    palettes = [
        ((105, 112, 126), (72, 78, 90), (145, 152, 168)),   # slate tower
        ((134, 102, 84), (92, 68, 54), (170, 134, 112)),    # terracotta bastion
        ((96, 114, 110), (64, 78, 74), (132, 154, 148)),    # industrial bunker
    ]

    attempts = 0
    while len(solid_groups) < 34 and attempts < 600:
        attempts += 1
        ox = rng.randint(360, WORLD - 360)
        oy = rng.randint(360, WORLD - 360)
        shape = rng.choice(["L", "T", "step", "notch"])
        u = rng.randint(52, 76)
        parts = []
        if shape == "L":
            parts = [
                pygame.Rect(ox, oy, u * 2, u),
                pygame.Rect(ox, oy, u, int(u * 2.1)),
            ]
        elif shape == "T":
            parts = [
                pygame.Rect(ox - u, oy, int(u * 2.6), u),
                pygame.Rect(ox, oy, u, int(u * 2.0)),
            ]
        elif shape == "step":
            parts = [
                pygame.Rect(ox, oy, int(u * 1.6), u),
                pygame.Rect(ox + int(u * 0.7), oy + int(u * 0.7), int(u * 1.5), u),
            ]
        else:  # notch / jagged ridge
            parts = [
                pygame.Rect(ox, oy, int(u * 1.8), int(u * 1.2)),
                pygame.Rect(ox + int(u * 1.2), oy - int(u * 0.5), int(u * 1.0), int(u * 1.3)),
                pygame.Rect(ox - int(u * 0.4), oy + int(u * 0.8), int(u * 0.9), int(u * 0.9)),
            ]
        if area_clear(parts):
            solid_groups.append({"rects": parts, "palette": rng.choice(palettes)})
            solid_rects.extend(parts)

    # Low decorative buildings (helicopters fly freely over these)
    low_buildings = []
    for _ in range(110):
        w, h = rng.randint(55, 130), rng.randint(55, 130)
        r = pygame.Rect(rng.randint(80, WORLD - w - 80), rng.randint(80, WORLD - h - 80), w, h)
        if not any(r.colliderect(sr) for sr in solid_rects):
            low_buildings.append((r, rng.choice([(112, 115, 122), (138, 108, 92), (105, 122, 136)])))

    trees = []
    for _ in range(420):
        tx, ty, tr = rng.randint(40, WORLD - 40), rng.randint(40, WORLD - 40), rng.randint(12, 22)
        if not any(sr.collidepoint(tx, ty) for sr in solid_rects):
            trees.append((tx, ty, tr))

    return {
        "patches": patches,
        "tile": tile,
        "river": river,
        "bases": bases,
        "landmarks": landmarks,
        "solid_groups": solid_groups,
        "solid_rects": solid_rects,
        "low_buildings": low_buildings,
        "trees": trees,
    }


def draw_map_ground(surface, m, cx, cy, mode):
    surface.fill((58, 106, 58))
    t = m["tile"]
    for gx, gy, col in m["patches"]:
        sx, sy = gx - cx, gy - cy
        if -t < sx < WIDTH and -t < sy < HEIGHT:
            pygame.draw.rect(surface, col, (sx, sy, t + 1, t + 1))

    # River
    pts = [(x - cx, y - cy) for x, y in m["river"]]
    pygame.draw.lines(surface, (52, 114, 192), False, pts, 86)
    pygame.draw.lines(surface, (82, 146, 218), False, pts, 50)

    # Low fly-over buildings
    for r, col in m["low_buildings"]:
        sx, sy = r.x - cx, r.y - cy
        if -r.w < sx < WIDTH and -r.h < sy < HEIGHT:
            pygame.draw.rect(surface, (42, 62, 42), (sx + 6, sy + 6, r.w, r.h))
            pygame.draw.rect(surface, col, (sx, sy, r.w, r.h))
            pygame.draw.rect(surface, tuple(max(0, c - 24) for c in col), (sx, sy, r.w, r.h), 2)

    # Trees
    for x, y, r in m["trees"]:
        sx, sy = x - cx, y - cy
        if -r < sx < WIDTH + r and -r < sy < HEIGHT + r:
            pygame.draw.circle(surface, (38, 86, 44), (int(sx) + 4, int(sy) + 4), r)
            pygame.draw.circle(surface, (48, 116, 54), (int(sx), int(sy)), r)

    # Team base pads
    if mode in ("team", "ctf"):
        for team, (bx, by) in m["bases"].items():
            sx, sy = int(bx - cx), int(by - cy)
            if -240 < sx < WIDTH + 240 and -240 < sy < HEIGHT + 240:
                col = TEAM_COLORS[team]
                pygame.draw.circle(surface, (36, 42, 48), (sx, sy), 135)
                pygame.draw.circle(surface, col, (sx, sy), 135, 5)
                pygame.draw.circle(surface, TEAM_LIGHT[team], (sx, sy), 52, 2)
                lbl = font_small.render(f"{team.upper()} BASE", True, TEAM_LIGHT[team])
                surface.blit(lbl, (sx - lbl.get_width() // 2, sy - 115))

    # Fly-through landmark floors (drawn under helicopters)
    for lm in m["landmarks"]:
        f = lm["floor"]
        sx, sy = f.x - cx, f.y - cy
        if -f.w < sx < WIDTH and -f.h < sy < HEIGHT:
            pygame.draw.rect(surface, (52, 56, 64), (sx, sy, f.w, f.h))
            # Runway guide dashes
            if lm["orient"] == "h":
                for dx in range(20, f.w - 20, 42):
                    pygame.draw.rect(surface, (220, 195, 95), (sx + dx, sy + f.h // 2 - 3, 22, 6))
            else:
                for dy in range(20, f.h - 20, 42):
                    pygame.draw.rect(surface, (220, 195, 95), (sx + f.w // 2 - 3, sy + dy, 6, 22))

    # Irregular blocky solid obstacles (tall, with heavy drop shadows & crisp roof bevels)
    for grp in m["solid_groups"]:
        main_col, dark_col, hi_col = grp["palette"]
        # Shadow pass
        for r in grp["rects"]:
            sx, sy = r.x - cx, r.y - cy
            if -r.w - 25 < sx < WIDTH + 25 and -r.h - 25 < sy < HEIGHT + 25:
                pygame.draw.rect(surface, (26, 38, 28), (sx + 18, sy + 18, r.w, r.h))
        # Body pass
        for r in grp["rects"]:
            sx, sy = r.x - cx, r.y - cy
            if -r.w < sx < WIDTH and -r.h < sy < HEIGHT:
                pygame.draw.rect(surface, main_col, (sx, sy, r.w, r.h))
                pygame.draw.rect(surface, dark_col, (sx, sy, r.w, r.h), 4)
                if r.w > 26 and r.h > 26:
                    pygame.draw.rect(surface, hi_col, (sx + 8, sy + 8, r.w - 16, r.h - 16), 2)

    # Landmark solid side walls
    for lm in m["landmarks"]:
        for w in lm["walls"]:
            sx, sy = w.x - cx, w.y - cy
            if -w.w < sx < WIDTH and -w.h < sy < HEIGHT:
                pygame.draw.rect(surface, (28, 36, 28), (sx + 14, sy + 14, w.w, w.h))
                pygame.draw.rect(surface, (95, 104, 118), (sx, sy, w.w, w.h))
                pygame.draw.rect(surface, (55, 62, 74), (sx, sy, w.w, w.h), 3)

    # Arena border
    pygame.draw.rect(surface, (230, 60, 60), (-cx, -cy, WORLD, WORLD), 8)


def draw_map_canopy(surface, m, cx, cy):
    """Draw semi-transparent landmark roofs OVER helicopters so you visually fly through them."""
    for lm in m["landmarks"]:
        r = lm["roof"]
        sx, sy = r.x - cx, r.y - cy
        if -r.w < sx < WIDTH and -r.h < sy < HEIGHT:
            roof_surf = pygame.Surface((r.w, r.h), pygame.SRCALPHA)
            roof_surf.fill((72, 82, 96, 125))
            pygame.draw.rect(roof_surf, (215, 185, 90, 175), (0, 0, r.w, r.h), 3)
            # Ribbing lines
            if lm["orient"] == "h":
                for x in range(36, r.w, 48):
                    pygame.draw.line(roof_surf, (130, 145, 165, 130), (x, 4), (x, r.h - 4), 2)
            else:
                for y in range(36, r.h, 48):
                    pygame.draw.line(roof_surf, (130, 145, 165, 130), (4, y), (r.w - 4, y), 2)
            surface.blit(roof_surf, (sx, sy))
            lbl = font_tiny.render(lm["name"], True, (235, 240, 248))
            surface.blit(lbl, (sx + r.w // 2 - lbl.get_width() // 2, sy + r.h // 2 - lbl.get_height() // 2))


# ---------------------------------------------------------------------------
# Entities
# ---------------------------------------------------------------------------
class Flare:
    """Decoy flare deployed with SHIFT: attracts nearby homing missiles."""

    def __init__(self, x, y, vx, vy, owner):
        self.x, self.y = x, y
        self.vx, self.vy = vx, vy
        self.owner = owner
        self.life = 150
        self.alive = True

    def update(self, game):
        self.x += self.vx
        self.y += self.vy
        self.vx *= 0.96
        self.vy *= 0.96
        self.life -= 1
        if self.life % 3 == 0:
            game.smoke.append([self.x, self.y, 20])
        if self.life <= 0:
            self.alive = False

    def draw(self, surface, cx, cy):
        sx, sy = int(self.x - cx), int(self.y - cy)
        if -20 < sx < WIDTH + 20 and -20 < sy < HEIGHT + 20:
            r = 5 + (self.life % 4 == 0)
            pygame.draw.circle(surface, (255, 180, 60), (sx, sy), r + 4, 2)
            pygame.draw.circle(surface, (255, 250, 210), (sx, sy), r)


class Flag:
    """Capture-the-Flag objective object."""

    def __init__(self, team, x, y):
        self.team = team
        self.home = (x, y)
        self.x, self.y = x, y
        self.state = "home"          # "home", "carried", "dropped"
        self.carrier = None
        self.drop_timer = 0

    def return_home(self):
        self.x, self.y = self.home
        self.state = "home"
        self.carrier = None
        self.drop_timer = 0

    def drop(self, x, y):
        self.x, self.y = x, y
        self.state = "dropped"
        self.carrier = None
        self.drop_timer = 1200       # auto-returns after 20s if untouched

    def draw(self, surface, cx, cy, tick):
        sx, sy = int(self.x - cx), int(self.y - cy)
        if not (-60 < sx < WIDTH + 60 and -60 < sy < HEIGHT + 60):
            return
        col = TEAM_COLORS[self.team]
        wave = math.sin(tick * 0.16) * 4
        pygame.draw.line(surface, WHITE, (sx, sy + 14), (sx, sy - 22), 3)
        poly = [(sx, sy - 22), (sx + 24, sy - 15 + wave), (sx, sy - 7)]
        pygame.draw.polygon(surface, col, poly)
        pygame.draw.polygon(surface, WHITE, poly, 1)
        if self.state != "carried":
            pulse = 18 + int(math.sin(tick * 0.12) * 4)
            pygame.draw.circle(surface, TEAM_LIGHT[self.team], (sx, sy), pulse, 2)


class Copter:
    def __init__(self, name, color, is_player=False, team=None, role="roamer", pid=0, name_id=0):
        self.name = name
        self.color = color
        self.is_player = is_player    # flown by a person, here or online
        self.is_me = False            # flown by the person at this screen
        self.pid = pid                # online player number, 0 for bots
        self.name_id = name_id        # bots: place in NAMES
        self.team = team
        self.role = role
        self.total_xp = 0
        self.reset(keep_xp=0)

    def reset(self, pos=None, keep_xp=0):
        if pos is None:
            self.x = random.uniform(300, WORLD - 300)
            self.y = random.uniform(300, WORLD - 300)
        else:
            self.x, self.y = pos
        self.vx = self.vy = 0.0
        self.aim = random.uniform(0, math.tau)
        self.heading = self.aim       # helicopter body points where you aim/fire
        self.ups = {k: 0 for k, *_ in UPGRADES}
        self.total_xp = int(keep_xp)
        self.level, self.xp, self.points = level_from_xp(self.total_xp)
        self.hp = self.max_hp()
        self.alive = True
        self.cooldown = 0
        self.missile_cd = 0
        self.flare_cd = 0
        self.rotor = random.uniform(0, math.tau)
        self.flash = 0
        self.score = int(keep_xp)
        self.kills = 0
        self.regen_wait = 0
        self.last_hit_by = None
        self.shield = SPAWN_SHIELD if self.is_player else 60
        self.respawn_in = 0
        self.carrying = False
        # Bot brain state
        self.target = None
        self.goal = None              # where it is flying to
        self.order = None             # (job, point) from the team's brain
        self.prey = None              # who the team wants shot down
        self.retreating = False
        self.strafe = random.choice((-1, 1))
        self.last_spot = (0, 0)
        self.detour, self.detour_to = 0, (0, 0)
        self.wander = (random.uniform(350, WORLD - 350), random.uniform(350, WORLD - 350))
        self.think = 0
        self.skill = random.uniform(0.55, 1.0)
        if not self.is_player and self.points > 0:
            self.bot_spend()

    def is_enemy(self, other):
        if other is self:
            return False
        if self.team is not None and other.team is not None:
            return self.team != other.team
        return True

    # ---- stats ----
    def max_hp(self):
        return 100 + 25 * self.ups["armor"]

    def speed(self):
        return 4.35 * (1 + 0.10 * self.ups["speed"])

    def damage(self):
        return 10 * (1 + 0.20 * self.ups["damage"])

    def fire_delay(self):
        return max(4, int(14 * (0.88 ** self.ups["rate"]) * (1 if self.is_player else BOT_FIRE_SLOWER)))

    def radius(self):
        return 22

    def gain_xp(self, amount):
        self.xp += amount
        self.total_xp += amount
        self.score += amount
        while self.xp >= XP_FOR_LEVEL(self.level):
            self.xp -= XP_FOR_LEVEL(self.level)
            self.level += 1
            self.points += 1
            self.hp = min(self.max_hp(), self.hp + 20)
            if not self.is_player:
                self.bot_spend()

    def upgrade(self, i):
        if not (0 <= i < len(UPGRADES)):
            return False
        key, _, _, top = UPGRADES[i]
        if self.points <= 0 or self.ups[key] >= top:
            return False
        self.points -= 1
        self.ups[key] += 1
        if key == "armor":
            self.hp += 25
        return True

    def bot_spend(self):
        while self.points > 0:
            options = [i for i, u in enumerate(UPGRADES) if self.ups[u[0]] < u[3]]
            if not options:
                break
            taste = BOT_TASTE.get(self.role, {})
            self.upgrade(random.choices(options, [taste.get(UPGRADES[i][0], 1) for i in options])[0])

    # ---- movement + solid obstacle sliding ----
    def fly(self, ax, ay, solid_rects):
        length = math.hypot(ax, ay)
        if length:
            ax, ay = ax / length, ay / length
        self.vx += ax * 0.48
        self.vy += ay * 0.48
        top = self.speed()
        sp = math.hypot(self.vx, self.vy)
        if sp > top:
            self.vx, self.vy = self.vx / sp * top, self.vy / sp * top
        self.vx *= 0.94
        self.vy *= 0.94
        self.x = clamp(self.x + self.vx, 32, WORLD - 32)
        self.y = clamp(self.y + self.vy, 32, WORLD - 32)

        r = self.radius()
        for rect in solid_rects:
            if rect.left - r < self.x < rect.right + r and rect.top - r < self.y < rect.bottom + r:
                nx, ny, hx, hy = circle_rect_push(self.x, self.y, r, rect)
                if hx:
                    self.vx *= -0.15
                if hy:
                    self.vy *= -0.15
                self.x, self.y = nx, ny

        # Helicopter nose smoothly tracks where you aim/fire
        turn = 0.38 if self.is_player else 0.16
        self.heading += clamp(angle_diff(self.aim, self.heading), -turn, turn)
        self.rotor += 0.55

    def update_common(self):
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.missile_cd > 0:
            self.missile_cd -= 1
        if self.flare_cd > 0:
            self.flare_cd -= 1
        if self.flash > 0:
            self.flash -= 1
        if self.shield > 0:
            self.shield -= 1
        if self.regen_wait > 0:
            self.regen_wait -= 1
        elif not self.carrying:       # no repairs while carrying a flag, so nobody can sit on it forever
            self.hp = min(self.max_hp(), self.hp + 0.085 * (1 + 0.6 * self.ups["repair"]))

    def shoot(self, game):
        if self.cooldown > 0:
            return
        self.cooldown = self.fire_delay()
        guns = 1 + self.ups["guns"]
        spread = 0.11
        wobble = 0 if self.is_player else random.uniform(-BOT_AIM_WOBBLE, BOT_AIM_WOBBLE) * (1.5 - self.skill)
        fx, fy = math.cos(self.heading), math.sin(self.heading)
        px, py = -fy, fx
        for i in range(guns):
            off = i - (guns - 1) / 2
            a = self.aim + wobble + off * spread
            bx = self.x + fx * 26 + px * (off * 7)
            by = self.y + fy * 26 + py * (off * 7)
            game.bullets.append(Bullet(bx, by, a, self.damage(), self))

    def fire_missile(self, game):
        if self.ups["missile"] <= 0 or self.missile_cd > 0:
            return
        self.missile_cd = int(150 * (0.85 ** (self.ups["missile"] - 1)))
        game.missiles.append(Missile(self.x, self.y, self.aim, 30 + 12 * self.ups["missile"], self))

    def deploy_flares(self, game):
        if self.flare_cd > 0:
            return
        self.flare_cd = FLARE_COOLDOWN
        back = self.heading + math.pi
        for off in (-0.55, -0.2, 0.2, 0.55):
            a = back + off + random.uniform(-0.1, 0.1)
            spd = random.uniform(3.2, 4.6)
            game.flares.append(Flare(self.x, self.y, math.cos(a) * spd, math.sin(a) * spd, self))

    def hurt(self, amount, by, game):
        if not self.alive or self.shield > 0:
            return
        if by is not None and not self.is_enemy(by):
            return
        self.hp -= amount
        self.flash = 5
        self.regen_wait = 240
        self.last_hit_by = by
        if self.hp <= 0:
            self.alive = False
            game.shot_down(self, by)

    # ---- bot AI ----
    def steer_around_obstacles(self, dx, dy, solid_rects):
        d = math.hypot(dx, dy)
        if d < 1:
            return 0.0, 0.0
        nx, ny = dx / d, dy / d
        fx, fy = self.x + nx * 72, self.y + ny * 72
        for rect in solid_rects:
            if rect.inflate(42, 42).collidepoint(fx, fy):
                # Steer sideways around the obstacle
                px, py = -ny, nx
                if rect.inflate(42, 42).collidepoint(self.x + px * 60, self.y + py * 60):
                    px, py = ny, -nx
                return px, py
        return nx, ny

    def can_see(self, x, y, solid_rects):
        """True if no wall is between this helicopter and the point."""
        me = (self.x, self.y)
        return not any(rect.clipline(me, (x, y)) for rect in solid_rects)

    def near(self, x, y):
        return math.hypot(x - self.x, y - self.y)

    def bot_think(self, game):
        """Slow decisions, made two or three times a second: who to fight and where to go."""
        self.think = random.randint(16, 28)
        solid_rects = game.map["solid_rects"]
        if random.random() < 0.3:
            self.strafe = -self.strafe

        # Who to fight: close, wounded and visible enemies first. The team's prey counts as much closer.
        best, best_score = None, 760
        friends, foes = 0, 0
        for c in game.copters:
            if not c.alive or c is self:
                continue
            d = self.near(c.x, c.y)
            if not self.is_enemy(c):
                friends += d < 620
                continue
            foes += d < 620
            if d > 900 or c.shield > 45:
                continue
            score = d * (0.55 + 0.45 * c.hp / c.max_hp())
            if c is self.prey or any(f.carrier is c for f in game.flags.values()):
                score *= 0.4
            if score < best_score and (d < 260 or self.can_see(c.x, c.y, solid_rects)):
                best, best_score = c, score
        self.target = best

        # Back off when badly hurt, or alone against several, until repaired
        health = self.hp / self.max_hp()
        if health < 0.3 or (foes >= friends + 3 and health < 0.7):
            self.retreating = True
        elif health > 0.65 or not foes and health > 0.5:
            self.retreating = False

        # Where to go: the team's order first, then the mega crate, orbs, and exploring
        self.goal = None
        if self.order is not None:
            self.goal = self.order[1]
        elif self.retreating and best is not None:
            home = game.map["bases"][self.team] if self.team else (2 * self.x - best.x, 2 * self.y - best.y)
            self.goal = (clamp(home[0], 200, WORLD - 200), clamp(home[1], 200, WORLD - 200))
        elif game.mega is not None and self.near(game.mega.x, game.mega.y) < 1900 * self.skill and health > 0.5:
            a = math.atan2(self.y - game.mega.y, self.x - game.mega.x) + 0.25 * self.strafe    # circle around it
            self.goal = (game.mega.x + math.cos(a) * 190, game.mega.y + math.sin(a) * 190)
        elif best is None:
            orbs = [o for o in game.orbs if self.near(o.x, o.y) < 550]
            if orbs:
                o = min(orbs, key=lambda o: self.near(o.x, o.y) - 8 * o.value)
                self.goal = (o.x, o.y)
            else:
                if self.near(*self.wander) < 120:
                    self.wander = (random.uniform(350, WORLD - 350), random.uniform(350, WORLD - 350))
                self.goal = self.wander

        # Stuck behind something? Fly somewhere nearby for a moment
        if self.goal is not None and self.near(*self.goal) > 150 and self.near(*self.last_spot) < 12 and self.detour <= 0:
            a = random.uniform(0, math.tau)
            self.detour, self.detour_to = 40, (self.x + math.cos(a) * 260, self.y + math.sin(a) * 260)
        self.last_spot = (self.x, self.y)

    def bot_update(self, game):
        solid_rects = game.map["solid_rects"]
        # Pop flares if an enemy missile is closing in
        if self.flare_cd <= 0:
            for m in game.missiles:
                if self.is_enemy(m.owner) and self.near(m.x, m.y) < 190:
                    self.deploy_flares(game)
                    break
        self.think -= 1
        if self.think <= 0:
            self.bot_think(game)

        job = self.order[0] if self.order else ""
        t = self.target if self.target is not None and self.target.alive else None
        gx, gy = self.goal if self.goal is not None else (self.x, self.y)
        far = self.near(gx, gy)
        weave = 0.0
        if t is not None:
            dx, dy = t.x - self.x, t.y - self.y
            d = math.hypot(dx, dy) or 1
            lead = d / 14.0
            want = math.atan2(t.y + t.vy * lead - self.y, t.x + t.vx * lead - self.x)
            weave = (0.25 if job == "carry" else 0.55) * self.strafe
            if job in ("carry", "grab", "attack") or (job and far > 380) or self.retreating:
                mx, my = gx - self.x, gy - self.y                          # the job matters more than the fight
            elif d > 340:
                mx, my = dx, dy
            else:                                                          # circle the enemy, not too close
                push = 0.35 if d > 230 else -0.5
                mx, my = -dy * self.strafe + dx * push, dx * self.strafe + dy * push
                weave = 0.0
        else:
            mx, my = gx - self.x, gy - self.y
            want, d = math.atan2(my, mx) if far > 10 else self.aim, 9999
            if game.mega is not None and game.mega.landed and self.near(game.mega.x, game.mega.y) < 480 and job != "carry":
                want = math.atan2(game.mega.y - self.y, game.mega.x - self.x)
                d = self.near(game.mega.x, game.mega.y)

        if self.detour > 0:
            self.detour -= 1
            mx, my = self.detour_to[0] - self.x, self.detour_to[1] - self.y
        length = math.hypot(mx, my)
        if length > (30 if job in ("grab", "carry", "attack") else 70) or t is not None:
            length = length or 1
            mx, my = mx / length, my / length
            sway = weave * math.sin(game.tick * 0.07 + self.skill * 40)    # weave so shots are harder to land
            mx, my = mx - my * sway, my + mx * sway
            crew = [] if job in ("carry", "attack", "grab", "hunt") else game.copters
            for c in crew:                                                 # keep some space between teammates
                if c is not self and c.alive and not self.is_enemy(c) and abs(c.x - self.x) < 70 and abs(c.y - self.y) < 70:
                    gap = self.near(c.x, c.y) or 1
                    mx += (self.x - c.x) / gap * 0.6
                    my += (self.y - c.y) / gap * 0.6
            mx, my = self.steer_around_obstacles(mx, my, solid_rects)
        else:
            mx = my = 0
        self.fly(mx, my, solid_rects)
        turn = 0.13 * self.skill if d < 9000 else 0.09
        self.aim += clamp(angle_diff(want, self.aim), -turn, turn)
        if d < 600 and abs(angle_diff(want, self.aim)) < 0.24:
            if self.cooldown <= 0 and (t is None or self.can_see(t.x, t.y, solid_rects)):
                self.shoot(game)
            if t is not None and self.ups["missile"] and random.random() < 0.02:
                self.fire_missile(game)

    def draw(self, surface, cx, cy):
        sx, sy = self.x - cx, self.y - cy
        if not (-90 < sx < WIDTH + 90 and -90 < sy < HEIGHT + 90):
            return
        h = self.heading
        fx, fy = math.cos(h), math.sin(h)
        px, py = -fy, fx
        base_col = TEAM_COLORS[self.team] if self.team else self.color
        col = WHITE if self.flash else base_col
        dark = tuple(int(c * 0.58) for c in base_col)

        # Ground shadow
        pygame.draw.ellipse(surface, (28, 46, 28), (sx - 20 + 14, sy - 12 + 18, 40, 24))
        # Tail boom & tail rotor
        tail = (sx - fx * 44, sy - fy * 44)
        pygame.draw.line(surface, dark, (sx, sy), tail, 6)
        pygame.draw.line(surface, (40, 40, 40), (tail[0] + px * 9, tail[1] + py * 9), (tail[0] - px * 9, tail[1] - py * 9), 3)

        # Nose-mounted gun barrels (scale visually with MORE GUNS upgrade)
        guns = 1 + self.ups["guns"]
        for i in range(guns):
            off = (i - (guns - 1) / 2) * 7
            gx0, gy0 = sx + fx * 14 + px * off, sy + fy * 14 + py * off
            gx1, gy1 = sx + fx * 31 + px * off, sy + fy * 31 + py * off
            pygame.draw.line(surface, (38, 40, 46), (gx0, gy0), (gx1, gy1), 4)

        # Fuselage pointing along heading/aim
        body = [
            (sx + fx * 25, sy + fy * 25),
            (sx + fx * 8 + px * 14, sy + fy * 8 + py * 14),
            (sx - fx * 16 + px * 10, sy - fy * 16 + py * 10),
            (sx - fx * 16 - px * 10, sy - fy * 16 - py * 10),
            (sx + fx * 8 - px * 14, sy + fy * 8 - py * 14),
        ]
        pygame.draw.polygon(surface, col, body)
        pygame.draw.polygon(surface, dark, body, 2)
        pygame.draw.circle(surface, (150, 215, 255), (int(sx + fx * 12), int(sy + fy * 12)), 7)

        # Highlight ring on people: white for you, cyan for friends online
        if self.is_player:
            pygame.draw.circle(surface, WHITE if self.is_me else CYAN, (int(sx), int(sy)), 28, 1)

        # Main spinning rotor
        for k in range(2):
            a = self.rotor + k * math.pi / 2
            ox, oy = math.cos(a) * 36, math.sin(a) * 36
            pygame.draw.line(surface, (28, 28, 30), (sx - ox, sy - oy), (sx + ox, sy + oy), 3)
        pygame.draw.circle(surface, (60, 60, 65), (int(sx), int(sy)), 5)

        if self.shield > 0 and (self.shield > 40 or self.shield % 8 < 4):
            pygame.draw.circle(surface, (140, 220, 255), (int(sx), int(sy)), 40, 3)

        name_col = GOLD if self.is_me else CYAN if self.is_player else (TEAM_LIGHT[self.team] if self.team else WHITE)
        name = font_tiny.render(f"{self.name}  Lv {self.level}", True, name_col)
        surface.blit(name, (sx - name.get_width() // 2, sy - 52))
        frac = clamp(self.hp / self.max_hp(), 0, 1)
        pygame.draw.rect(surface, (40, 20, 20), (sx - 24, sy + 34, 48, 6))
        pygame.draw.rect(surface, (90, 230, 110) if frac > 0.35 else (240, 80, 60), (sx - 24, sy + 34, int(48 * frac), 6))


class Bullet:
    def __init__(self, x, y, angle, damage, owner):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * 14, math.sin(angle) * 14
        self.angle, self.damage, self.owner = angle, damage, owner
        self.life = 55
        self.alive = True

    def update(self, game):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.life <= 0 or not (0 < self.x < WORLD and 0 < self.y < WORLD):
            self.alive = False
            return
        for rect in game.map["solid_rects"]:
            if rect.collidepoint(self.x, self.y):
                game.smoke.append([self.x, self.y, 14])
                self.alive = False
                return
        for c in game.copters:
            if c.alive and self.owner.is_enemy(c) and math.hypot(c.x - self.x, c.y - self.y) < c.radius():
                c.hurt(self.damage, self.owner, game)
                self.alive = False
                return
        for cr in game.crates:
            if cr.alive and abs(cr.x - self.x) < 18 and abs(cr.y - self.y) < 18:
                cr.hurt(self.damage, self.owner, game)
                self.alive = False
                return
        mega = game.mega
        if mega is not None and mega.landed and abs(mega.x - self.x) < 40 and abs(mega.y - self.y) < 40:
            mega.hurt(self.damage, self.owner, game)
            self.alive = False

    def draw(self, surface, cx, cy):
        sx, sy = self.x - cx, self.y - cy
        if -30 < sx < WIDTH + 30 and -30 < sy < HEIGHT + 30:
            col = TEAM_LIGHT[self.owner.team] if self.owner.team else self.owner.color
            pygame.draw.line(surface, col, (sx, sy), (sx - self.vx * 0.8, sy - self.vy * 0.8), 4)
            pygame.draw.circle(surface, WHITE, (int(sx), int(sy)), 2)


class Missile:
    """Homing missile: locks onto enemy helicopters, but gets spoofed by nearby decoy flares."""

    def __init__(self, x, y, angle, damage, owner):
        self.x, self.y, self.angle, self.damage, self.owner = x, y, angle, damage, owner
        self.life = 165
        self.alive = True

    def update(self, game):
        self.life -= 1
        # Decoy flares take priority over helicopter locks!
        flares = [f for f in game.flares if f.alive and self.owner.is_enemy(f.owner) and math.hypot(f.x - self.x, f.y - self.y) < 420]
        if flares:
            t = min(flares, key=lambda f: math.hypot(f.x - self.x, f.y - self.y))
            self.angle += clamp(angle_diff(math.atan2(t.y - self.y, t.x - self.x), self.angle), -0.11, 0.11)
        else:
            targets = [c for c in game.copters if c.alive and self.owner.is_enemy(c) and math.hypot(c.x - self.x, c.y - self.y) < 560]
            if targets:
                t = min(targets, key=lambda c: math.hypot(c.x - self.x, c.y - self.y))
                self.angle += clamp(angle_diff(math.atan2(t.y - self.y, t.x - self.x), self.angle), -0.075, 0.075)

        self.x += math.cos(self.angle) * 9.2
        self.y += math.sin(self.angle) * 9.2
        game.smoke.append([self.x, self.y, 28])

        hit_wall = any(rect.collidepoint(self.x, self.y) for rect in game.map["solid_rects"])
        hit_flare = next((f for f in flares if math.hypot(f.x - self.x, f.y - self.y) < 20), None)
        hit_copter = any(c.alive and self.owner.is_enemy(c) and math.hypot(c.x - self.x, c.y - self.y) < c.radius() + 6 for c in game.copters)

        if hit_flare is not None:
            hit_flare.alive = False
            self.alive = False
            game.booms.append([self.x, self.y, 0, 50])
            return

        hit_mega = game.mega is not None and game.mega.landed and math.hypot(game.mega.x - self.x, game.mega.y - self.y) < 45
        if hit_copter or hit_wall or hit_mega or self.life <= 0:
            self.alive = False
            game.booms.append([self.x, self.y, 0, 72])
            for c in game.copters:
                if c.alive and self.owner.is_enemy(c) and math.hypot(c.x - self.x, c.y - self.y) < 72:
                    c.hurt(self.damage, self.owner, game)
            if game.mega is not None and math.hypot(game.mega.x - self.x, game.mega.y - self.y) < 90:
                game.mega.hurt(self.damage, self.owner, game)

    def draw(self, surface, cx, cy):
        sx, sy = self.x - cx, self.y - cy
        if -30 < sx < WIDTH + 30 and -30 < sy < HEIGHT + 30:
            fx, fy = math.cos(self.angle), math.sin(self.angle)
            pygame.draw.line(surface, (220, 220, 230), (sx - fx * 10, sy - fy * 10), (sx + fx * 8, sy + fy * 8), 5)
            pygame.draw.circle(surface, (255, 80, 60), (int(sx + fx * 8), int(sy + fy * 8)), 3)


class Orb:
    def __init__(self, x, y, value, scatter=30):
        self.x = clamp(x + random.uniform(-scatter, scatter), 60, WORLD - 60)
        self.y = clamp(y + random.uniform(-scatter, scatter), 60, WORLD - 60)
        self.value = value
        self.alive = True
        self.t = random.uniform(0, 6)

    def update(self, game):
        self.t += 0.1
        for c in game.copters:
            if c.alive:
                d = math.hypot(c.x - self.x, c.y - self.y)
                if d < 115:
                    self.x += (c.x - self.x) / max(d, 1) * 6.5
                    self.y += (c.y - self.y) / max(d, 1) * 6.5
                if d < 26:
                    c.gain_xp(self.value)
                    self.alive = False
                    return

    def draw(self, surface, cx, cy):
        sx, sy = int(self.x - cx), int(self.y - cy)
        r = 5 + min(6, self.value // 8) + int(math.sin(self.t) * 1.5)
        pygame.draw.circle(surface, CYAN, (sx, sy), r + 3, 2)
        pygame.draw.circle(surface, (210, 255, 240), (sx, sy), r)


class Crate:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.hp = 40
        self.alive = True

    def hurt(self, amount, by, game):
        self.hp -= amount
        if self.hp <= 0 and self.alive:
            self.alive = False
            for _ in range(4):
                game.orbs.append(Orb(self.x, self.y, 9))

    def draw(self, surface, cx, cy):
        sx, sy = int(self.x - cx), int(self.y - cy)
        pygame.draw.rect(surface, (150, 105, 50), (sx - 16, sy - 16, 32, 32))
        pygame.draw.rect(surface, (90, 60, 25), (sx - 16, sy - 16, 32, 32), 3)
        pygame.draw.line(surface, (90, 60, 25), (sx - 16, sy - 16), (sx + 16, sy + 16), 3)
        pygame.draw.line(surface, (90, 60, 25), (sx + 16, sy - 16), (sx - 16, sy + 16), 3)


class MegaCrate:
    """A huge supply crate that parachutes in now and then. Everyone sees where it is."""

    HP = 700
    FALL = 240

    def __init__(self, x, y):
        self.x, self.y = x, y
        self.hp = self.HP
        self.fall = self.FALL        # frames until it lands; it cannot be shot before that
        self.alive = True

    @property
    def landed(self):
        return self.fall <= 0

    def update(self):
        if self.fall > 0:
            self.fall -= 1

    def hurt(self, amount, by, game):
        if not self.landed or not self.alive:
            return
        before = int(self.hp // 100)
        self.hp -= amount
        if self.hp // 100 < before:                 # every 100 damage knocks something loose
            game.orbs.append(Orb(self.x + random.uniform(-50, 50), self.y + random.uniform(-50, 50), 12))
        if self.hp <= 0:
            self.alive = False
            for _ in range(14):
                game.orbs.append(Orb(self.x + random.uniform(-70, 70), self.y + random.uniform(-70, 70), 24))
            by.hp = by.max_hp()                     # whoever breaks it: full repair and an upgrade point
            by.points += 1
            if not by.is_player:
                by.bot_spend()
            game.booms.append([self.x, self.y, 0, 130])
            game.say("mega_broken", by)

    def draw(self, surface, cx, cy, tick):
        sx, sy = int(self.x - cx), int(self.y - cy)
        if not (-120 < sx < WIDTH + 120 and -420 < sy < HEIGHT + 120):
            return
        up = self.fall
        pygame.draw.ellipse(surface, (28, 46, 28), (sx - 40, sy - 26, 92, 66))
        sy -= up
        if up > 0:
            pygame.draw.circle(surface, (235, 235, 240), (sx, sy - 78), 46)
            pygame.draw.circle(surface, (225, 80, 70), (sx, sy - 78), 46, 8)
            for ox in (-42, 42):
                pygame.draw.line(surface, (230, 230, 230), (sx + ox, sy - 66), (sx + ox // 2, sy - 34), 2)
        box = pygame.Rect(sx - 36, sy - 36, 72, 72)
        pygame.draw.rect(surface, (196, 142, 46), box, border_radius=6)
        pygame.draw.rect(surface, (110, 74, 20), box, 5, border_radius=6)
        pygame.draw.line(surface, (110, 74, 20), box.topleft, box.bottomright, 5)
        pygame.draw.line(surface, (110, 74, 20), box.topright, box.bottomleft, 5)
        pygame.draw.circle(surface, GOLD, (sx, sy), 15)
        pygame.draw.circle(surface, (110, 74, 20), (sx, sy), 15, 3)
        if up <= 0:
            pygame.draw.circle(surface, GOLD, (sx, sy), 56 + int(math.sin(tick * 0.1) * 6), 2)
            pygame.draw.rect(surface, (40, 20, 20), (sx - 40, sy + 48, 80, 8))
            pygame.draw.rect(surface, GOLD, (sx - 40, sy + 48, int(80 * clamp(self.hp / self.HP, 0, 1)), 8))


# ---------------------------------------------------------------------------
# Team tactics: gives every bot in a team a job, twice a second
# ---------------------------------------------------------------------------
class TeamBrain:
    LANES = (-1500, 0, 1500)         # north, middle and south routes across the map

    def __init__(self, team):
        self.team = team
        self.enemy = "blue" if team == "red" else "red"
        self.lane = random.choice(self.LANES)
        self.stage = 0               # attack wave: 0 cross the map, 1 gather, 2 go for the flag
        self.waited = 0
        self.wave = []
        self.carry_side = 0

    def crowd(self, foes, x, y, reach=700):
        """How many enemies are around a point."""
        return sum(math.hypot(c.x - x, c.y - y) < reach for c in foes)

    def think(self, game):
        bots = [c for c in game.copters if c.team == self.team and c.alive and not c.is_player]
        foes = [c for c in game.copters if c.team == self.enemy and c.alive]
        for c in bots:
            c.order, c.prey = None, None
        if game.mode == "ctf":
            self.capture_the_flag(game, bots, foes)
        else:
            self.team_battle(game, bots, foes)

    def team_battle(self, game, bots, foes):
        """Hunt in two packs instead of one at a time."""
        bots.sort(key=lambda c: c.y)
        half = (len(bots) + 1) // 2
        for pack in (bots[:half], bots[half:]):
            pack = [c for c in pack if not c.retreating]
            if not pack or not foes:
                continue
            x, y = sum(c.x for c in pack) / len(pack), sum(c.y for c in pack) / len(pack)
            prey = min(foes, key=lambda c: math.hypot(c.x - x, c.y - y) + 260 * self.crowd(foes, c.x, c.y, 500))
            for c in pack:
                c.prey = prey
                if c.near(x, y) > 520:
                    c.order = ("regroup", (x, y))
                elif game.mega is None and c.near(prey.x, prey.y) > 420:
                    c.order = ("hunt", (prey.x, prey.y))

    def capture_the_flag(self, game, bots, foes):
        home, away = game.map["bases"][self.team], game.map["bases"][self.enemy]
        inward = 1 if home[0] < away[0] else -1           # which way the enemy is
        ours, theirs = game.flags[self.team], game.flags[self.enemy]
        carrier = theirs.carrier if theirs.state == "carried" else None
        thief = ours.carrier if ours.state == "carried" else None
        free = list(bots)

        def send(count, job, point, prey=None, spread=0):
            """Give a job to the closest free bots."""
            free.sort(key=lambda c: c.near(*point))
            for i, c in enumerate(free[:max(0, count)]):
                a = i * 2.4 + c.skill * 6
                c.order = (job, (clamp(point[0] + math.cos(a) * spread, 120, WORLD - 120),
                                 clamp(point[1] + math.sin(a) * spread, 120, WORLD - 120)))
                c.prey = prey
            del free[:max(0, count)]

        # 1. The flag carrier flies home around the enemies, or waits safely until our own flag is back
        if carrier in free:
            free.remove(carrier)
            if ours.state != "home":
                spot = (home[0] - inward * 300, home[1] + (330 if carrier.y > home[1] else -330))
            elif abs(carrier.x - home[0]) < 900:
                spot = home
            else:
                x = carrier.x - inward * 700
                spots = [(x, clamp(carrier.y + side * 330, 250, WORLD - 250), side) for side in (-1, 0, 1)]
                best = min(spots, key=lambda s: 420 * self.crowd(foes, s[0], s[1]) + 0.35 * abs(s[1] - home[1])
                           - (150 if s[2] == self.carry_side else 0))
                self.carry_side, spot = best[2], best[:2]
            carrier.order = ("carry", spot)

        # 2. Win our own flag back: cut the thief off on their way home, or pick the dropped flag up
        dug_in = thief is not None and math.hypot(thief.x - away[0], thief.y - away[1]) < 750
        if dug_in:                                         # the thief is home already: only a wave can get them (5.)
            pass
        elif thief is not None:
            # everyone heads for the first point of the way home that they can reach before the thief
            hunters = len(free) if carrier is None else max(2, len(free) // 2)
            free.sort(key=lambda c: c.near(*self.cut_off(c, thief, away)) + 0.5 * c.near(thief.x, thief.y))
            for c in free[:hunters]:
                c.order, c.prey = ("hunt", self.cut_off(c, thief, away)), thief
            del free[:hunters]
        elif ours.state == "dropped":
            send(1, "grab", (ours.x, ours.y))
            send(1, "guard", (ours.x, ours.y), spread=160)

        # 3. Escort our carrier: one in front, one behind
        if carrier is not None:
            danger = min(foes, key=lambda c: math.hypot(c.x - carrier.x, c.y - carrier.y), default=None)
            send(1, "escort", (carrier.x - inward * 190, carrier.y), danger)
            send(1, "escort", (carrier.x + inward * 170, carrier.y), danger)

        # 4. Guards stay near the flag, on the side the danger comes from
        if ours.state == "home":
            raiders = [c for c in foes if math.hypot(c.x - home[0], c.y - home[1]) < 1500]
            count = min(1 + (len(raiders) > 1), max(1, len(bots) // 2))
            raider = min(raiders, key=lambda c: math.hypot(c.x - home[0], c.y - home[1]), default=None)
            if raider is not None:
                a = math.atan2(raider.y - home[1], raider.x - home[0])
                send(count, "guard", (home[0] + math.cos(a) * 230, home[1] + math.sin(a) * 230), raider, 70)
            else:
                send(count, "guard", (home[0] + inward * 260, home[1]), spread=220)

        # 5. Everyone else attacks together
        if theirs.state == "dropped":
            send(2, "grab", (theirs.x, theirs.y))
        if dug_in:
            self.attack_in_waves(free, foes, away, inward, thief, thief)
        elif carrier is not None:
            self.stage, self.wave = 0, []
            for c in free:
                c.order = ("escort", (carrier.x - inward * 420, carrier.y + 260 * c.strafe))
        else:
            self.attack_in_waves(free, foes, away, inward, theirs, None)

    def cut_off(self, c, thief, away):
        """Where this bot can meet a thief who is flying home."""
        way = math.hypot(away[0] - thief.x, away[1] - thief.y) or 1
        dx, dy = (away[0] - thief.x) / way, (away[1] - thief.y) / way
        for ahead in range(0, int(way), 150):
            x, y = thief.x + dx * ahead, thief.y + dy * ahead
            if c.near(x, y) <= ahead + 120:
                return x, y
        return (thief.x, thief.y) if c.near(thief.x, thief.y) < c.near(*away) else away

    def attack_in_waves(self, bots, foes, away, inward, target, prey):
        """Cross the map along one side, gather near the enemy base, then all go in at once.
        Bots that come back later wait at the gathering point and form the next wave."""
        bots = [c for c in bots if not (c.retreating and c.near(*away) > 900)]
        self.wave = [c for c in self.wave if c in bots]
        if self.stage == 2 and not self.wave:              # that wave is over: come from the quietest side next
            self.stage = 0
        if self.stage == 0:
            crowds = [(self.crowd(foes, away[0] - inward * 900, away[1] + lane * 0.55, 800) + random.random() * 2, lane)
                      for lane in self.LANES]
            self.lane = self.lane if self.waited else min(crowds)[1]
            self.waited = 1
        half_way = (WORLD / 2, clamp(away[1] + self.lane, 300, WORLD - 300))
        gather = (away[0] - inward * 1000, clamp(away[1] + self.lane * 0.55, 300, WORLD - 300))
        ready = [c for c in bots if c.near(*gather) < 420]
        if self.stage == 0 and ready:
            self.stage = 1
        if self.stage == 1:
            self.waited += 1
            if len(ready) >= 3 or len(ready) == len(bots) > 0 or (ready and self.waited > 7):   # about 3 seconds
                self.stage, self.wave, self.waited = 2, ready, 0
        for i, c in enumerate(bots):
            close = c.near(target.x, target.y) < 600
            if c in self.wave or close:
                # some clear the guards while the others go for the flag
                job = "raid" if prey is not None or (i % 3 == 2 and self.crowd(foes, target.x, target.y, 600)) else "attack"
                c.order, c.prey = (job, (target.x, target.y)), prey
            else:
                past = (c.x - half_way[0]) * inward > -200
                x, y = gather if past else half_way
                c.order = ("advance", (x + math.cos(i * 2.1) * 130, y + math.sin(i * 2.1) * 130))


# ---------------------------------------------------------------------------
# The match (FFA, Team Battle, CTF), used for solo play and by the host online
# ---------------------------------------------------------------------------
class Game:
    def __init__(self, mode="ffa", people=(1,), name_of=None):
        """people: the player numbers of everyone who is not a bot. Number 1 plays on this screen."""
        self.mode = mode
        self.map = make_map()
        self.tick = 0
        self.team_score = {"red": 0, "blue": 0}
        self.winner = None
        self.flags = {}
        self.brains = []
        self.standoff = 0            # frames that both flags have been carried at once
        teams = mode in ("team", "ctf")
        if mode == "ctf":
            for team, (bx, by) in self.map["bases"].items():
                self.flags[team] = Flag(team, bx, by)
        if teams:
            self.brains = [TeamBrain("red"), TeamBrain("blue")]

        # People join blue and red in turn, then bots fill both teams up equally
        self.copters = []
        for i, pid in enumerate(people):
            c = Copter(name_of(pid) if name_of else "YOU", PLAYER_COLOR if pid == 1 else COLORS[i % len(COLORS)],
                       is_player=True, team=("blue", "red")[i % 2] if teams else None, pid=pid)
            c.is_me = pid == 1
            self.copters.append(c)
        self.player = self.copters[0]
        taken = {c.name for c in self.copters}
        names = random.sample([n for n in NAMES if n not in taken], BOT_COUNT + 1 - len(self.copters))
        roles = ["attacker", "defender", "roamer"]
        for n in names:
            i = len(self.copters)
            count = {t: sum(c.team == t for c in self.copters) for t in ("red", "blue")}
            team = min(("red", "blue"), key=count.get) if teams else None
            self.copters.append(Copter(n, TEAM_COLORS[team] if teams else COLORS[i % len(COLORS)], team=team,
                                       role=roles[count[team] % 3] if teams else "roamer", name_id=NAMES.index(n)))

        # Place everyone at safe, distant spawns
        for c in self.copters:
            c.reset(pos=self.find_safe_spawn(c.team), keep_xp=0)
        for c in self.copters:
            if not c.is_player:
                c.gain_xp(random.randint(0, 140))

        self.bullets, self.missiles, self.flares = [], [], []
        self.orbs, self.booms, self.smoke = [], [], []
        self.crates = [Crate(*self.clear_spot()) for _ in range(CRATE_COUNT)]
        self.mega, self.mega_in = None, MEGA_FIRST
        self.feed = []               # [event, who, whom, team, frames left]
        self.cam = (0, 0)
        self.follow_player()

    def clear_spot(self, edge=220, room=50):
        """A random place that is not inside a wall."""
        for _ in range(40):
            x, y = random.uniform(edge, WORLD - edge), random.uniform(edge, WORLD - edge)
            if not any(r.inflate(room, room).collidepoint(x, y) for r in self.map["solid_rects"]):
                break
        return x, y

    def say(self, event, who=None, whom=None, team=None):
        self.feed.append([event, who, whom, team, 240])

    def feed_text(self, event, who, whom, team):
        a, b, t = who.name if who else "Someone", whom.name if whom else "someone", (team or "").upper()
        return {
            "shot_down": f"{a} shot down {b}" if who else f"{b} overheated", "flag_dropped": f"{t} flag dropped!", "captured": f"{a} CAPTURED the {t} flag!",
            "flag_back": f"{t} flag returned to base", "returned": f"{a} returned the {t} flag!", "took_flag": f"{a} took the {t} flag!",
            "mega_coming": "A MEGA CRATE is dropping in!", "mega_broken": f"{a} broke the MEGA CRATE!",
            "left": f"A player left, {a} takes over", "standoff": "STANDOFF! Both flag carriers are overheating",
        }[event]

    def hand_to_bot(self, pid):
        """An online player left: a bot flies their helicopter from here on."""
        for c in self.copters:
            if c.pid == pid:
                used = {o.name for o in self.copters}
                c.name = random.choice([n for n in NAMES if n not in used])
                c.name_id = NAMES.index(c.name)
                c.pid, c.is_player = 0, False
                c.respawn_in = 120
                c.bot_spend()
                self.say("left", c)

    def find_safe_spawn(self, team=None):
        solid_rects = self.map["solid_rects"]
        enemies = [c for c in self.copters if c.alive and (team is None or c.team != team)]
        best_pt, best_dist = (WORLD // 2, WORLD // 2), -1
        for _ in range(35):
            if team is not None:
                bx, by = self.map["bases"][team]
                x = clamp(bx + random.uniform(-340, 340), 180, WORLD - 180)
                y = clamp(by + random.uniform(-420, 420), 180, WORLD - 180)
            else:
                x = random.uniform(240, WORLD - 240)
                y = random.uniform(240, WORLD - 240)
            if any(r.inflate(70, 70).collidepoint(x, y) for r in solid_rects):
                continue
            d = min((math.hypot(e.x - x, e.y - y) for e in enemies), default=9999)
            if d >= MIN_SPAWN_ENEMY_DIST:
                return (x, y)
            if d > best_dist:
                best_dist, best_pt = d, (x, y)
        return best_pt

    def shot_down(self, victim, by):
        self.booms.append([victim.x, victim.y, 0, 95])
        drop = 22 + int(victim.score * 0.35)
        for _ in range(min(10, 3 + drop // 25)):
            self.orbs.append(Orb(victim.x, victim.y, max(7, drop // 8)))

        # Drop flag if victim was carrying one
        for f in self.flags.values():
            if f.carrier is victim:
                f.drop(victim.x, victim.y)
                self.say("flag_dropped", team=f.team)

        if by is not None:
            by.kills += 1
            by.score += 50
            if self.mode == "team" and by.team is not None and self.winner is None:
                self.team_score[by.team] += 1
                if self.team_score[by.team] >= TEAM_KILL_GOAL:
                    self.winner = by.team

        self.say("shot_down", by, victim)
        victim.respawn_in = random.randint(120, 240)

    def update_ctf(self):
        # Both teams hiding with a flag would last forever, so after a while the carriers overheat
        self.standoff = self.standoff + 1 if all(f.state == "carried" for f in self.flags.values()) else 0
        if self.standoff == STANDOFF_FRAMES:
            self.say("standoff")
        if self.standoff >= STANDOFF_FRAMES and self.standoff % 30 == 0:
            for f in self.flags.values():
                if f.carrier is not None:
                    f.carrier.hurt(4, None, self)

        for team, f in self.flags.items():
            if f.state == "carried":
                if f.carrier is None or not f.carrier.alive:
                    f.drop(f.x, f.y)
                else:
                    f.x, f.y = f.carrier.x, f.carrier.y
                    # Check capture at carrier's home base
                    c_team = f.carrier.team
                    bx, by = self.map["bases"][c_team]
                    if math.hypot(f.x - bx, f.y - by) < 75 and self.flags[c_team].state == "home":
                        self.team_score[c_team] += 1
                        f.carrier.gain_xp(120)
                        self.say("captured", f.carrier, team=team)
                        f.return_home()
                        if self.team_score[c_team] >= CTF_CAPTURE_GOAL and self.winner is None:
                            self.winner = c_team
            else:
                if f.state == "dropped":
                    f.drop_timer -= 1
                    if f.drop_timer <= 0:
                        f.return_home()
                        self.say("flag_back", team=team)
                        continue
                for c in self.copters:
                    if not c.alive or c.team is None:
                        continue
                    if math.hypot(c.x - f.x, c.y - f.y) < 38:
                        if c.team == team and f.state == "dropped":
                            f.return_home()
                            c.gain_xp(45)
                            self.say("returned", c, team=team)
                            break
                        elif c.team != team:
                            f.state = "carried"
                            f.carrier = c
                            self.say("took_flag", c, team=team)
                            break

    def update_mega(self):
        if self.mega is None:
            self.mega_in -= 1
            if self.mega_in <= 0:
                self.mega = MegaCrate(*self.clear_spot(edge=900, room=130))
                self.say("mega_coming")
        else:
            self.mega.update()
            if not self.mega.alive:
                self.mega, self.mega_in = None, random.randint(*MEGA_EVERY)

    def update(self, inputs):
        """Move the match on by one frame. inputs: {player number: what they are doing}"""
        self.tick += 1
        solid_rects = self.map["solid_rects"]

        if self.winner is not None:
            # Let explosions finish during victory overlay
            for b in self.booms:
                b[2] += 1
            self.booms = [b for b in self.booms if b[2] < 30]
            return

        idle = {"move": (0, 0), "aim": None, "shoot": False, "missile": False, "flare": False, "respawn": False, "upgrades": []}
        for p in self.copters:
            if not p.is_player:
                continue
            inp = inputs.get(p.pid, idle)
            if p.alive:
                if inp["aim"] is not None:
                    p.aim = inp["aim"]
                p.fly(*inp["move"], solid_rects)
                if inp["shoot"]:
                    p.shoot(self)
                if inp["missile"]:
                    p.fire_missile(self)
                if inp["flare"]:
                    p.deploy_flares(self)
                for i in inp["upgrades"]:
                    p.upgrade(i)
            elif inp["respawn"]:
                p.reset(pos=self.find_safe_spawn(p.team), keep_xp=int(p.total_xp * RESPAWN_XP_KEEP))

        self.update_mega()
        for c in self.copters:
            c.carrying = any(f.carrier is c for f in self.flags.values())
        for i, brain in enumerate(self.brains):
            if (self.tick + i * 15) % 30 == 0:
                brain.think(self)
        for c in self.copters:
            if c.alive:
                c.update_common()
                if not c.is_player:
                    c.bot_update(self)
            elif not c.is_player:
                c.respawn_in -= 1
                if c.respawn_in <= 0:
                    kept = int(c.total_xp * 0.35)
                    c.reset(pos=self.find_safe_spawn(c.team), keep_xp=kept)

        for group in (self.bullets, self.missiles, self.flares, self.orbs):
            for o in group:
                o.update(self)

        if self.mode == "ctf":
            self.update_ctf()

        self.bullets = [b for b in self.bullets if b.alive]
        self.missiles = [m for m in self.missiles if m.alive]
        self.flares = [f for f in self.flares if f.alive]
        self.orbs = [o for o in self.orbs if o.alive]
        self.crates = [c for c in self.crates if c.alive]
        while len(self.crates) < CRATE_COUNT:
            self.crates.append(Crate(*self.clear_spot()))
        if len(self.orbs) < 80 and random.random() < 0.06:
            self.orbs.append(Orb(random.uniform(160, WORLD - 160), random.uniform(160, WORLD - 160), 6))

        for b in self.booms:
            b[2] += 1
        self.booms = [b for b in self.booms if b[2] < 30]
        for s in self.smoke:
            s[2] -= 1
        self.smoke = [s for s in self.smoke if s[2] > 0]
        for f in self.feed:
            f[4] -= 1
        self.feed = [f for f in self.feed if f[4] > 0][-5:]
        self.follow_player()

    def follow_player(self):
        p = self.player
        self.cam = (
            clamp(p.x - WIDTH / 2, -100, WORLD - WIDTH + 100),
            clamp(p.y - HEIGHT / 2, -100, WORLD - HEIGHT + 100),
        )

    def draw(self, surface):
        if self.player is None:          # online, before the first message from the host
            surface.fill((22, 34, 28))
            img = font_med.render("Joining the match...", True, GOLD)
            surface.blit(img, (WIDTH // 2 - img.get_width() // 2, HEIGHT // 2))
            return
        cx, cy = self.cam
        draw_map_ground(surface, self.map, cx, cy, self.mode)
        for cr in self.crates:
            if -40 < cr.x - cx < WIDTH + 40 and -40 < cr.y - cy < HEIGHT + 40:
                cr.draw(surface, cx, cy)
        if self.mega is not None and self.mega.landed:
            self.mega.draw(surface, cx, cy, self.tick)
        for o in self.orbs:
            if -20 < o.x - cx < WIDTH + 20 and -20 < o.y - cy < HEIGHT + 20:
                o.draw(surface, cx, cy)
        for s in self.smoke:
            pygame.draw.circle(surface, (205, 205, 210), (int(s[0] - cx), int(s[1] - cy)), max(1, s[2] // 6))
        for f in self.flares:
            f.draw(surface, cx, cy)
        for b in self.bullets:
            b.draw(surface, cx, cy)
        for m in self.missiles:
            m.draw(surface, cx, cy)
        for c in self.copters:
            if c.alive:
                c.draw(surface, cx, cy)
        if self.mode == "ctf":
            for f in self.flags.values():
                f.draw(surface, cx, cy, self.tick)
        # Draw fly-through roofs ABOVE helicopters
        draw_map_canopy(surface, self.map, cx, cy)
        if self.mega is not None and not self.mega.landed:
            self.mega.draw(surface, cx, cy, self.tick)
        for x, y, t, r in self.booms:
            rr = int(r * (0.3 + t / 30))
            pygame.draw.circle(surface, (255, 160, 60), (int(x - cx), int(y - cy)), rr)
            pygame.draw.circle(surface, (255, 240, 170), (int(x - cx), int(y - cy)), max(2, rr // 2))
        self.draw_hud(surface)

    def draw_mega_pointer(self, surface):
        """An arrow at the edge of the screen that points to the mega crate."""
        sx, sy = self.mega.x - self.cam[0], self.mega.y - self.cam[1]
        if 40 < sx < WIDTH - 40 and 40 < sy < HEIGHT - 40:
            return
        a = math.atan2(sy - HEIGHT / 2, sx - WIDTH / 2)
        reach = min((WIDTH / 2 - 60) / max(abs(math.cos(a)), 0.001), (HEIGHT / 2 - 110) / max(abs(math.sin(a)), 0.001))
        x, y = WIDTH / 2 + math.cos(a) * reach, HEIGHT / 2 + math.sin(a) * reach
        tip = [(x + math.cos(a + o) * r, y + math.sin(a + o) * r) for o, r in ((0, 20), (2.5, 15), (-2.5, 15))]
        pygame.draw.polygon(surface, GOLD if self.tick // 15 % 2 else (255, 240, 180), tip)
        far = int(math.hypot(self.mega.x - self.player.x, self.mega.y - self.player.y) / 10)
        img = font_tiny.render(f"MEGA CRATE {far}m", True, GOLD)
        surface.blit(img, (clamp(x - img.get_width() / 2, 6, WIDTH - img.get_width() - 6), y + (-38 if sy > HEIGHT / 2 else 22)))

    def draw_hud(self, surface):
        p = self.player
        if self.mega is not None:
            self.draw_mega_pointer(surface)
            if self.mega.fall > 60:
                img = font_med.render("MEGA CRATE INCOMING!", True, GOLD)
                surface.blit(img, (WIDTH // 2 - img.get_width() // 2, 70))
        need = XP_FOR_LEVEL(p.level)
        bw = 420
        bx = WIDTH // 2 - bw // 2
        pygame.draw.rect(surface, (20, 24, 30), (bx, HEIGHT - 34, bw, 18), border_radius=9)
        pygame.draw.rect(surface, CYAN, (bx + 2, HEIGHT - 32, int((bw - 4) * clamp(p.xp / need, 0, 1)), 14), border_radius=7)
        lab = font_small.render(f"LEVEL {p.level}     SCORE {p.score}     KILLS {p.kills}", True, WHITE)
        surface.blit(lab, (WIDTH // 2 - lab.get_width() // 2, HEIGHT - 58))

        # Ability indicators (Flares + Missiles)
        flare_ready = p.flare_cd <= 0
        ftxt = "FLARES READY (SHIFT)" if flare_ready else f"flares {p.flare_cd // 60 + 1}s"
        f_img = font_small.render(ftxt, True, (255, 210, 110) if flare_ready else DIM)
        if p.ups["missile"]:
            m_ready = p.missile_cd <= 0
            mtxt = "MISSILE READY (SPACE)" if m_ready else f"missile {p.missile_cd // 60 + 1}s"
            m_img = font_small.render(mtxt, True, GOLD if m_ready else DIM)
            surface.blit(f_img, (WIDTH // 2 - f_img.get_width() - 18, HEIGHT - 84))
            surface.blit(m_img, (WIDTH // 2 + 18, HEIGHT - 84))
        else:
            surface.blit(f_img, (WIDTH // 2 - f_img.get_width() // 2, HEIGHT - 84))

        # Team / CTF objective banner (top center)
        if self.mode in ("team", "ctf"):
            goal = TEAM_KILL_GOAL if self.mode == "team" else CTF_CAPTURE_GOAL
            banner = pygame.Rect(WIDTH // 2 - 175, 10, 350, 42)
            pygame.draw.rect(surface, (16, 20, 28), banner, border_radius=10)
            pygame.draw.rect(surface, (70, 80, 96), banner, 2, border_radius=10)
            r_img = font_med.render(f"RED {self.team_score['red']}", True, TEAM_LIGHT["red"])
            b_img = font_med.render(f"{self.team_score['blue']} BLUE", True, TEAM_LIGHT["blue"])
            g_img = font_tiny.render(f"GOAL {goal}", True, GOLD)
            surface.blit(r_img, (banner.left + 16, 16))
            surface.blit(g_img, (WIDTH // 2 - g_img.get_width() // 2, 23))
            surface.blit(b_img, (banner.right - b_img.get_width() - 16, 16))

        # Upgrades (bottom left)
        y0 = HEIGHT - 20 - 24 * len(UPGRADES)
        if p.points:
            t = font_small.render(f"UPGRADE POINTS: {p.points}  (press 1-7)", True, GOLD)
            surface.blit(t, (14, y0 - 26))
        for i, (key, name, _, top) in enumerate(UPGRADES):
            y = y0 + i * 24
            lv = p.ups[key]
            can = p.points > 0 and lv < top
            pygame.draw.rect(surface, (30, 60, 40) if can else (24, 26, 34), (10, y, 250, 21), border_radius=5)
            surface.blit(font_tiny.render(f"{i + 1} {name}", True, GOLD if can else DIM), (16, y + 3))
            for k in range(top):
                pygame.draw.rect(surface, CYAN if k < lv else (60, 64, 80), (130 + k * 15, y + 6, 12, 9))

        # Leaderboard (top right)
        board = sorted(self.copters, key=lambda c: -c.score)[:7]
        pygame.draw.rect(surface, (14, 18, 24), (WIDTH - 220, 10, 210, 30 + 22 * len(board)), border_radius=8)
        surface.blit(font_small.render("LEADERBOARD", True, GOLD), (WIDTH - 208, 16))
        for i, c in enumerate(board):
            if c.is_me:
                col = GOLD
            elif c.is_player:
                col = CYAN
            elif c.team:
                col = TEAM_LIGHT[c.team] if c.alive else (110, 110, 120)
            else:
                col = WHITE if c.alive else (120, 120, 130)
            surface.blit(font_tiny.render(f"{i + 1}. {c.name}", True, col), (WIDTH - 208, 42 + i * 22))
            sc = font_tiny.render(str(c.score), True, col)
            surface.blit(sc, (WIDTH - 20 - sc.get_width(), 42 + i * 22))

        # Kill/objective feed (top left)
        for i, (*event, _) in enumerate(self.feed):
            surface.blit(font_tiny.render(self.feed_text(*event), True, (255, 210, 175)), (14, 14 + i * 18))

        # Minimap (bottom right)
        mm = 156
        mx0, my0 = WIDTH - mm - 12, HEIGHT - mm - 12
        pygame.draw.rect(surface, (20, 40, 24), (mx0, my0, mm, mm))
        # Draw solid obstacles on minimap
        for r in self.map["solid_rects"]:
            rx = mx0 + int(r.x / WORLD * mm)
            ry = my0 + int(r.y / WORLD * mm)
            rw = max(2, int(r.w / WORLD * mm))
            rh = max(2, int(r.h / WORLD * mm))
            pygame.draw.rect(surface, (85, 95, 105), (rx, ry, rw, rh))
        for c in self.copters:
            if c.alive:
                if c.is_me:
                    col, rad = WHITE, 4
                elif c.is_player and not c.team:
                    col, rad = CYAN, 4
                elif c.team:
                    col, rad = TEAM_COLORS[c.team], 3
                else:
                    col, rad = (230, 80, 70), 2
                pygame.draw.circle(surface, col, (int(mx0 + c.x / WORLD * mm), int(my0 + c.y / WORLD * mm)), rad)
        if self.mode == "ctf":
            for team, f in self.flags.items():
                fx, fy = int(mx0 + f.x / WORLD * mm), int(my0 + f.y / WORLD * mm)
                pygame.draw.circle(surface, GOLD if (self.tick // 12) % 2 == 0 else TEAM_COLORS[team], (fx, fy), 5, 2)
        if self.mega is not None:
            spot = (int(mx0 + self.mega.x / WORLD * mm), int(my0 + self.mega.y / WORLD * mm))
            pygame.draw.rect(surface, GOLD, (spot[0] - 4, spot[1] - 4, 8, 8))
            pygame.draw.circle(surface, GOLD, spot, 7 + self.tick // 10 % 5, 1)
        pygame.draw.rect(surface, (200, 200, 200), (mx0, my0, mm, mm), 2)

        # Victory overlay
        if self.winner is not None:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 155))
            surface.blit(shade, (0, 0))
            mvp = max(self.copters, key=lambda c: c.score)
            wcol = TEAM_LIGHT[self.winner]
            for text, font, col, y in (
                (f"{self.winner.upper()} TEAM WINS!", font_big, wcol, 195),
                (f"Final Score:  RED {self.team_score['red']}  -  {self.team_score['blue']} BLUE", font_med, WHITE, 285),
                (f"MVP: {mvp.name}  ({mvp.score} pts, {mvp.kills} kills)", font_med, GOLD, 335),
                ("Press ENTER for rematch   |   ESC for main menu" if p.pid == 1 else "The host can start a rematch   |   ESC to leave", font_small, DIM, 415),
            ):
                img = font.render(text, True, col)
                surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))
        elif not p.alive:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 145))
            surface.blit(shade, (0, 0))
            next_lv, _, next_pts = level_from_xp(int(p.total_xp * RESPAWN_XP_KEEP))
            for text, font, col, y in (
                ("SHOT DOWN!", font_big, (255, 90, 70), 200),
                (f"by {p.last_hit_by.name if p.last_hit_by else 'someone'}", font_med, WHITE, 275),
                (f"Score {p.score}   -   Level {p.level}   -   Kills {p.kills}", font_med, GOLD, 325),
                (f"Press ENTER to respawn at Lv {next_lv} ({next_pts} upgrade pts kept)", font_small, CYAN, 390),
                ("Press ESC for main menu", font_tiny, DIM, 430),
            ):
                img = font.render(text, True, col)
                surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))


# ---------------------------------------------------------------------------
# Online play: the host's game runs the match, guests send their controls and draw what comes back.
# copper_net carries the messages (see docs/MULTIPLAYER.md). Only numbers are sent, never text.
# ---------------------------------------------------------------------------
class Controls:
    """What a guest is doing. Single presses are sent as counts, so none gets lost."""

    def __init__(self):
        self.missiles = self.flares = self.respawns = self.frame = 0
        self.upgrades = [0] * len(UPGRADES)

    def message(self, move, aim, shoot):
        self.frame = (self.frame + 1) % 100000
        return {"m": move, "a": round(aim, 2), "s": int(shoot), "n": self.frame,
                "p": [self.missiles, self.flares, self.respawns, *self.upgrades]}


class GuestInput:
    """Host side: turns one guest's messages into game input, trusting nothing."""

    def __init__(self):
        self.seen = [0] * (3 + len(UPGRADES))
        self.frame, self.quiet = None, 0

    def read(self, data):
        num = copper_net.number
        inp = {"move": (0, 0), "aim": None, "shoot": False, "missile": False, "flare": False, "respawn": False, "upgrades": []}
        frame = num(data.get("n"), 0, 100000, 0)
        self.quiet = self.quiet + 1 if frame == self.frame else 0
        self.frame = frame
        presses = data.get("p")
        if isinstance(presses, list) and len(presses) == len(self.seen):
            presses = [int(num(p, 0, 1000000, old)) for p, old in zip(presses, self.seen)]
            fresh = [max(0, p - old) for p, old in zip(presses, self.seen)]
            self.seen = presses
            inp["missile"], inp["flare"], inp["respawn"] = (n > 0 for n in fresh[:3])
            for i, n in enumerate(fresh[3:]):
                inp["upgrades"] += [i] * min(n, 8)
        if self.quiet < 60:                            # a guest who went silent just hovers
            move = data.get("m")
            if isinstance(move, list) and len(move) == 2:
                inp["move"] = tuple(num(v, -1, 1) for v in move)
            inp["aim"] = num(data.get("a"), -10, 10)
            inp["shoot"] = data.get("s") == 1
        return inp


def make_snapshot(game, match_number, guests):
    """Everything the guests need to draw this moment. Small things far from every guest are left out."""
    index = {id(c): i for i, c in enumerate(game.copters)}
    who = lambda c: index.get(id(c), -1)
    eyes = [(c.x, c.y) for c in game.copters if c.pid in guests]

    def seen(things, most):
        found = [o for o in things if any(abs(o.x - x) < 720 and abs(o.y - y) < 560 for x, y in eyes)]
        return found[-most:]

    copters = [[c.pid, c.name_id, TEAMS.index(c.team), int(c.x), int(c.y), int(c.vx * 10), int(c.vy * 10), int(c.heading * 100) % 628,
                math.ceil(c.hp), c.level, int(c.xp), c.points, int(c.score), c.kills, int(c.alive), c.shield, c.flash,
                int("".join(str(c.ups[u[0]]) for u in UPGRADES)), c.flare_cd, c.missile_cd, int(c.total_xp), who(c.last_hit_by)]
               for c in game.copters]
    return {
        "g": match_number, "m": MODE_IDS.index(game.mode), "t": game.tick, "c": copters,
        "b": [[int(b.x), int(b.y), int(b.angle * 100) % 628, who(b.owner)] for b in seen(game.bullets, 150)],
        "i": [[int(m.x), int(m.y), int(m.angle * 100) % 628] for m in seen(game.missiles, 30)],
        "f": [[int(f.x), int(f.y)] for f in seen(game.flares, 40)],
        "o": [[int(o.x), int(o.y), o.value] for o in seen(game.orbs, 120)],
        "k": [[int(k.x), int(k.y)] for k in seen(game.crates, 42)],
        "x": [[int(v) for v in b] for b in game.booms[-20:]],
        "s": [game.team_score["red"], game.team_score["blue"]], "w": TEAMS.index(game.winner),
        "l": [[FLAG_STATES.index(f.state), int(f.x), int(f.y), who(f.carrier)] for f in game.flags.values()],
        "e": [[EVENTS.index(kind), who(a), who(b), TEAMS.index(team), timer] for kind, a, b, team, timer in game.feed],
        "M": [int(game.mega.x), int(game.mega.y), max(0, int(game.mega.hp)), game.mega.fall] if game.mega else 0,
    }


class RemoteGame(Game):
    """A guest's copy of the match. It is drawn like any other game, but the host decides what happens."""

    def __init__(self, room):
        self.room = room
        self.match_number = None
        self.last = None
        self.map = make_map()
        self.name_of = room.name
        self.clear()

    def clear(self):
        self.mode, self.tick, self.cam = "ffa", 0, (0, 0)
        self.team_score, self.winner, self.flags = {"red": 0, "blue": 0}, None, {}
        self.copters, self.player, self.mega = [], None, None
        self.bullets, self.missiles, self.flares = [], [], []
        self.orbs, self.booms, self.smoke, self.crates, self.feed = [], [], [], [], []

    def read(self, data):
        """Check a snapshot completely before using any of it. Returns False if it is broken."""
        def ints(rows, limits, most):
            if not isinstance(rows, list) or len(rows) > most:
                raise ValueError
            out = []
            for row in rows:
                if not isinstance(row, list) or len(row) != len(limits):
                    raise ValueError
                out.append([int(copper_net.number(v, lo, hi)) for v, (lo, hi) in zip(row, limits)])
            return out
        big, place, turn, cd = (0, 10 ** 7), (0, WORLD), (0, 628), (0, 1000)
        try:
            rows = ints(data["c"], [(0, 9), (0, len(NAMES) - 1), (0, 2), place, place, (-200, 200), (-200, 200), turn, (0, 1000), (1, 999),
                                    big, (0, 999), big, big, (0, 1), cd, (0, 10), big, cd, cd, big, (-1, 20)], 20)
            one = (-1, len(rows) - 1)
            got = {
                "bullets": ints(data["b"], [place, place, turn, (0, len(rows) - 1)], 150),
                "missiles": ints(data["i"], [place, place, turn], 30), "flares": ints(data["f"], [place, place], 40),
                "orbs": ints(data["o"], [place, place, (1, 99)], 120), "crates": ints(data["k"], [place, place], 42),
                "booms": ints(data["x"], [place, place, (0, 30), (0, 200)], 20),
                "flags": ints(data["l"], [(0, 2), place, place, one], 2),
                "feed": ints(data["e"], [(0, len(EVENTS) - 1), one, one, (0, 2), (0, 600)], 6),
                "mega": ints([data["M"]], [place, place, (0, MegaCrate.HP), (0, MegaCrate.FALL)], 1) if data["M"] else [],
                "score": ints([data["s"]], [(0, 999), (0, 999)], 1)[0],
            }
            mode = MODE_IDS[int(copper_net.number(data["m"], 0, len(MODES) - 1))]
            winner = TEAMS[int(copper_net.number(data["w"], 0, 2))]
            number, tick = int(copper_net.number(data["g"], 0, 10 ** 6)), int(copper_net.number(data["t"], 0, 10 ** 9))
            if not any(row[0] == self.room.my_id for row in rows) or (mode == "ctf") != (len(got["flags"]) == 2):
                return False
        except (KeyError, TypeError, ValueError):
            return False

        if number != self.match_number or len(rows) != len(self.copters):      # a new match
            self.clear()
            self.match_number = number
            self.copters = [Copter("", COLORS[i % len(COLORS)]) for i in range(len(rows))]
            for c in self.copters:
                c.fresh = True
        self.mode, self.tick, self.winner = mode, tick, winner
        self.team_score = {"red": got["score"][0], "blue": got["score"][1]}
        for i, (c, row) in enumerate(zip(self.copters, rows)):
            (c.pid, c.name_id, team, x, y, vx, vy, heading, c.hp, c.level, c.xp, c.points, c.score, c.kills, alive, c.shield, c.flash,
             ups, c.flare_cd, c.missile_cd, c.total_xp, by) = row
            c.is_player, c.is_me, c.team = c.pid > 0, c.pid == self.room.my_id, TEAMS[team]
            c.color = PLAYER_COLOR if c.is_me else COLORS[i % len(COLORS)]
            c.name = self.name_of(c.pid) if c.pid else NAMES[c.name_id]
            c.ups = {u[0]: min(u[3], int(n)) for u, n in zip(UPGRADES, str(ups).zfill(len(UPGRADES))[-len(UPGRADES):])}
            came_back = alive and not c.alive
            c.alive = bool(alive)
            c.last_hit_by = self.copters[by] if 0 <= by < len(self.copters) else None
            if c.fresh or came_back or math.hypot(x - c.x, y - c.y) > 260:
                c.x, c.y, c.vx, c.vy = x, y, vx / 10, vy / 10
                c.heading = c.aim = heading / 100
                c.fresh = False
            c.host_x, c.host_y, c.host_heading = x, y, heading / 100
            if c.is_me:
                self.player = c
                c.x += (x - c.x) * 0.12                    # we fly ahead of the host a little: drift back gently
                c.y += (y - c.y) * 0.12
            else:
                c.vx, c.vy = vx / 10, vy / 10
        self.bullets = [Bullet(x, y, a / 100, 0, self.copters[o]) for x, y, a, o in got["bullets"]]
        self.missiles = [Missile(x, y, a / 100, 0, None) for x, y, a in got["missiles"]]
        self.flares = [Flare(x, y, 0, 0, None) for x, y in got["flares"]]
        self.orbs = [Orb(x, y, v, scatter=0) for x, y, v in got["orbs"]]
        for o in self.orbs:
            o.t = tick * 0.1 + o.x
        self.crates = [Crate(x, y) for x, y in got["crates"]]
        self.booms = got["booms"]
        self.feed = [[EVENTS[kind], self.at(a), self.at(b), TEAMS[team], timer] for kind, a, b, team, timer in got["feed"]]
        self.flags = {}
        for team, (state, x, y, carrier) in zip(("red", "blue"), got["flags"]):
            f = self.flags[team] = Flag(team, x, y)
            f.state, f.carrier = FLAG_STATES[state], self.at(carrier)
        self.mega = None
        if got["mega"]:
            x, y, hp, fall = got["mega"][0]
            self.mega = MegaCrate(x, y)
            self.mega.hp, self.mega.fall = hp, fall
        return True

    def at(self, i):
        return self.copters[i] if 0 <= i < len(self.copters) else None

    def update(self, inp):
        """Called every frame: use a new snapshot if there is one, otherwise keep everything moving."""
        data = self.room.state()
        if data is not None and data is not self.last:
            self.last = data
            self.read(data)
        elif self.room.quiet_seconds < 0.5 and self.winner is None:
            for b in self.bullets:
                b.x += b.vx
                b.y += b.vy
            for m in self.missiles:
                m.x += math.cos(m.angle) * 9.2
                m.y += math.sin(m.angle) * 9.2
            for b in self.booms:
                b[2] += 1
            self.booms = [b for b in self.booms if b[2] < 30]
            if self.mega:
                self.mega.update()
        me = self.player
        if me is None:
            return
        self.tick += 1
        for c in self.copters:
            if not c.is_me:
                c.x += c.vx
                c.y += c.vy
                c.host_x += c.vx
                c.host_y += c.vy
                c.x += (c.host_x - c.x) * 0.15             # glide to where the host says it is
                c.y += (c.host_y - c.y) * 0.15
                c.heading += angle_diff(c.host_heading, c.heading) * 0.3
                c.rotor += 0.55
        if me.alive and self.winner is None:
            me.aim = inp["aim"]
            me.fly(*inp["move"], self.map["solid_rects"])
        self.smoke += [[m.x, m.y, 28] for m in self.missiles]
        for s in self.smoke:
            s[2] -= 1
        self.smoke = [s for s in self.smoke if s[2] > 0]
        for f in self.flags.values():
            if f.carrier is not None:
                f.x, f.y = f.carrier.x, f.carrier.y
        self.follow_player()


class HostedMatch:
    """The host's side of an online room: runs the matches and sends them out."""

    def __init__(self, room, mode):
        self.room = room
        self.guests = {p["id"]: GuestInput() for p in room.players if p["id"] != 1}
        self.number = 0
        self.mode = mode
        self.rematch()

    def rematch(self):
        self.number += 1
        self.game = Game(self.mode, [1, *self.guests], self.room.name)

    def update(self, inp):
        here = {p["id"] for p in self.room.players}
        for pid in [p for p in self.guests if p not in here]:
            del self.guests[pid]
            self.game.hand_to_bot(pid)
        sent = self.room.inputs()
        inputs = {pid: guest.read(sent[pid]) for pid, guest in self.guests.items() if pid in sent}
        inputs[1] = inp
        self.game.update(inputs)
        if self.game.tick % 3 == 0 or self.game.winner:
            self.room.send(make_snapshot(self.game, self.number, self.guests))


# ---------------------------------------------------------------------------
# Title screen and main loop (Copper Cloud / Pygbag compatible)
# ---------------------------------------------------------------------------
def mode_pill(i):
    return pygame.Rect(WIDTH // 2 - 330 + i * 225, 155, 210, 44)


def draw_title(surface, t, mode_idx, message):
    surface.fill((26, 52, 36))
    for i in range(12):
        a = t * 0.05 + i * math.pi / 6
        pygame.draw.line(surface, (34, 68, 46), (WIDTH // 2, 230),
                         (WIDTH // 2 + math.cos(a) * 750, 230 + math.sin(a) * 750), 28)
    title = font_big.render("ROTOR RUMBLE", True, WHITE)
    surface.blit(title, (WIDTH // 2 - title.get_width() // 2, 58))
    for i, (_, mname, _) in enumerate(MODES):
        rect, sel = mode_pill(i), i == mode_idx
        pygame.draw.rect(surface, (46, 108, 72) if sel else (22, 34, 28), rect, border_radius=8)
        pygame.draw.rect(surface, GOLD if sel else (80, 100, 90), rect, 2, border_radius=8)
        img = font_small.render(f"{i + 1}. {mname}", True, GOLD if sel else DIM)
        surface.blit(img, (rect.centerx - img.get_width() // 2, rect.centery - img.get_height() // 2))
    lines = [
        (MODES[mode_idx][2], font_small, CYAN, 215),
        ("Press ENTER  -  Play solo against bots", font_med, GOLD, 290),
        ("WASD fly   |   Mouse aim   |   Click shoot   |   SHIFT flares   |   SPACE missile   |   1-7 upgrades", font_tiny, DIM, 520),
        ("Switch mode: 1 / 2 / 3 or Left / Right arrows", font_tiny, DIM, 550),
        (message, font_small, (255, 190, 120), 600),
    ]
    if copper_net is not None:
        lines += [("Press O  -  Play online with up to 3 friends", font_med, WHITE, 345),
                  ("Friends share a 4-letter code, and bots fill the empty places. The host picks the mode.", font_tiny, DIM, 392)]
    for text, font, col, y in lines:
        img = font.render(text, True, col)
        surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))


async def main():
    ui_state = "title"        # "title", "lobby", "solo", "host" or "guest"
    mode_idx = 0
    message = ""              # why the last online match ended
    game = lobby = room = match = controls = None
    t = 0
    upgrade_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7]

    running = True
    while running:
        await asyncio.sleep(0)
        clock.tick(FPS)
        t += 1
        ups, missile, flare, enter, leave = [], False, False, False, False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif ui_state == "lobby":
                lobby.handle(event)
            elif event.type == pygame.KEYDOWN and ui_state == "title":
                if event.key == pygame.K_LEFT:
                    mode_idx = (mode_idx - 1) % len(MODES)
                elif event.key == pygame.K_RIGHT:
                    mode_idx = (mode_idx + 1) % len(MODES)
                elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    mode_idx = event.key - pygame.K_1
                elif event.key == pygame.K_RETURN:
                    game, message, ui_state = Game(MODE_IDS[mode_idx]), "", "solo"
                elif event.key == pygame.K_o and copper_net is not None:
                    lobby = copper_net.Lobby("rotor-rumble", VERSION, max_players=4, title="ROTOR RUMBLE ONLINE")
                    message, ui_state = "", "lobby"
                elif event.key == pygame.K_ESCAPE and sys.platform != "emscripten":
                    running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    leave = True
                elif event.key == pygame.K_RETURN:
                    enter = True
                elif event.key in upgrade_keys:
                    ups.append(upgrade_keys.index(event.key))
                elif event.key == pygame.K_SPACE:
                    missile = True
                elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    flare = True
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if ui_state == "title" and event.button == 1:
                    mode_idx = next((i for i in range(len(MODES)) if mode_pill(i).collidepoint(event.pos)), mode_idx)
                elif event.button == 3:
                    missile = True

        # Moving between screens
        if ui_state == "lobby" and lobby.finished:
            lobby, ui_state = None, "title"
        elif ui_state == "lobby" and lobby.ready:
            room, lobby = lobby.room, None
            if room.is_host:
                match, ui_state = HostedMatch(room, MODE_IDS[mode_idx]), "host"
                game = match.game
            else:
                game, controls, ui_state = RemoteGame(room), Controls(), "guest"
        elif ui_state in ("host", "guest") and room.closed:
            message, leave = room.message, True
        if leave:
            if room is not None:
                room.leave()
            game = room = match = controls = None
            ui_state = "title"

        if ui_state == "title":
            draw_title(screen, t, mode_idx, message)
        elif ui_state == "lobby":
            lobby.draw(screen)
            if lobby.page == "choose" or (lobby.room and lobby.room.is_host):
                img = font_small.render(("Mode: " if lobby.room else "Your room's mode: ") + MODES[mode_idx][1], True, CYAN)
                screen.blit(img, (WIDTH // 2 - img.get_width() // 2, 143))
        else:
            keys = pygame.key.get_pressed()
            me, (mx, my) = game.player, pygame.mouse.get_pos()
            inp = {
                "move": (int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
                         int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])),
                "aim": math.atan2(my + game.cam[1] - me.y, mx + game.cam[0] - me.x) if me else 0.0,
                "shoot": bool(pygame.mouse.get_pressed()[0]),
                "missile": missile, "flare": flare, "respawn": enter, "upgrades": ups,
            }
            if ui_state == "guest":
                controls.missiles += missile
                controls.flares += flare
                controls.respawns += enter
                for i in ups:
                    controls.upgrades[i] += 1
                room.send(controls.message(inp["move"], inp["aim"], inp["shoot"]))
                game.update(inp)
            elif ui_state == "host":
                if enter and game.winner is not None:
                    match.rematch()
                match.update(inp)
                game = match.game
            elif enter and game.winner is not None:
                game = Game(game.mode)
            else:
                game.update({1: inp})
            game.draw(screen)
        pygame.display.flip()

    if room is not None:
        room.leave()
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    asyncio.run(main())
