"""ROTOR RUMBLE - Top-down helicopter arena shooter (FFA, Team Battle, CTF, Solo & Multiplayer).

Controls:
    W A S D (or arrows)   fly
    Mouse                 aim (helicopter nose tracks your cursor)
    Left click (hold)     shoot
    Right click / SPACE   fire a homing MISSILE (once upgraded)
    SHIFT                 deploy decoy FLARES (base ability, breaks missile locks)
    1 - 7                 spend an upgrade point
    ENTER                 start / respawn (keeps 50% XP as unspent points)
    ESC                   back to menu (or quit on desktop)

Run locally:  python main.py
"""
# ---- (website version) keep .json save files in the browser ----
import asyncio
import json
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
MIN_SPAWN_ENEMY_DIST = 950          # bots & players spawn far from live enemies

# Point this at your deployed relay server (e.g., "wss://rotor-rumble.onrender.com")
# Leave empty to hide the multiplayer menu (solo-only build). A website build needs wss://
SERVER_URL = ""

MODES = [
    ("ffa", "FREE-FOR-ALL", "Climb to the top of the leaderboard"),
    ("team", "TEAM BATTLE", f"Red vs Blue — first team to {TEAM_KILL_GOAL} kills wins"),
    ("ctf", "CAPTURE THE FLAG", f"Steal the enemy flag — first to {CTF_CAPTURE_GOAL} captures wins"),
]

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
    def __init__(self, name, color, is_player=False, team=None, role="roamer"):
        self.name = name
        self.color = color
        self.is_player = is_player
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
        # Bot brain state
        self.target = None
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
            self.upgrade(random.choice(options))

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
        else:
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

    # ---- bot AI (with obstacle steering, flares & CTF roles) ----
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

    def bot_update(self, game):
        solid_rects = game.map["solid_rects"]
        # Pop flares if an enemy missile is closing in
        if self.flare_cd <= 0:
            for m in game.missiles:
                if m.owner is not self and self.is_enemy(m.owner) and math.hypot(m.x - self.x, m.y - self.y) < 190:
                    self.deploy_flares(game)
                    break

        self.think -= 1
        if self.think <= 0:
            self.think = random.randint(18, 36)
            best, best_d = None, 720
            for c in game.copters:
                if c.alive and self.is_enemy(c):
                    d = math.hypot(c.x - self.x, c.y - self.y)
                    if d < best_d:
                        best, best_d = c, d
            self.target = best

            # Mode-aware waypoint selection
            if game.mode == "ctf" and self.team is not None:
                enemy_team = "blue" if self.team == "red" else "red"
                my_flag = game.flags[self.team]
                en_flag = game.flags[enemy_team]
                if en_flag.carrier is self:
                    self.wander = game.map["bases"][self.team]
                elif my_flag.state != "home" and (self.role == "defender" or math.hypot(my_flag.x - self.x, my_flag.y - self.y) < 900):
                    self.wander = (my_flag.x, my_flag.y)
                elif self.role == "attacker":
                    self.wander = (en_flag.x, en_flag.y)
                elif self.role == "defender":
                    bx, by = game.map["bases"][self.team]
                    self.wander = (bx + random.uniform(-240, 240), by + random.uniform(-240, 240))
                else:
                    self.wander = (en_flag.x + random.uniform(-250, 250), en_flag.y + random.uniform(-250, 250))
            elif self.target is None:
                orbs = [o for o in game.orbs if math.hypot(o.x - self.x, o.y - self.y) < 550]
                if orbs:
                    o = min(orbs, key=lambda o: math.hypot(o.x - self.x, o.y - self.y))
                    self.wander = (o.x, o.y)
                elif math.hypot(self.wander[0] - self.x, self.wander[1] - self.y) < 95:
                    self.wander = (random.uniform(350, WORLD - 350), random.uniform(350, WORLD - 350))

        # Carrying the enemy flag? Prioritize flying straight home while still shooting back
        carrying_flag = game.mode == "ctf" and any(f.carrier is self for f in game.flags.values())
        # CTF attackers/roamers (and defenders whose flag is missing) keep heading for the objective too,
        # otherwise every bot gets stuck in dogfights and nobody reaches a flag
        on_objective = carrying_flag or (game.mode == "ctf" and self.team is not None and (
            self.role != "defender" or game.flags[self.team].state != "home"))
        t = self.target
        if t is not None and t.alive:
            dx, dy = t.x - self.x, t.y - self.y
            d = math.hypot(dx, dy) or 1
            lead = d / 12.0
            want = math.atan2(t.y + t.vy * lead - self.y, t.x + t.vx * lead - self.x)
            self.aim += clamp(angle_diff(want, self.aim), -0.13 * self.skill, 0.13 * self.skill)
            if on_objective:
                mx, my = self.steer_around_obstacles(self.wander[0] - self.x, self.wander[1] - self.y, solid_rects)
            elif self.hp < self.max_hp() * 0.25:
                mx, my = self.steer_around_obstacles(-dx, -dy, solid_rects)
            elif d > 330:
                mx, my = self.steer_around_obstacles(dx, dy, solid_rects)
            else:
                mx, my = self.steer_around_obstacles(-dy + dx * 0.2, dx + dy * 0.2, solid_rects)
            self.fly(mx, my, solid_rects)
            if d < 580 and abs(angle_diff(want, self.aim)) < 0.26:
                self.shoot(game)
                if self.ups["missile"] and random.random() < 0.02:
                    self.fire_missile(game)
        else:
            wx, wy = self.wander[0] - self.x, self.wander[1] - self.y
            mx, my = self.steer_around_obstacles(wx, wy, solid_rects)
            self.fly(mx, my, solid_rects)
            if math.hypot(wx, wy) > 10:
                self.aim += clamp(angle_diff(math.atan2(my, mx), self.aim), -0.09, 0.09)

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

        # Highlight ring on the local player in team modes
        if self.is_player:
            pygame.draw.circle(surface, (255, 255, 255), (int(sx), int(sy)), 28, 1)

        # Main spinning rotor
        for k in range(2):
            a = self.rotor + k * math.pi / 2
            ox, oy = math.cos(a) * 36, math.sin(a) * 36
            pygame.draw.line(surface, (28, 28, 30), (sx - ox, sy - oy), (sx + ox, sy + oy), 3)
        pygame.draw.circle(surface, (60, 60, 65), (int(sx), int(sy)), 5)

        if self.shield > 0 and (self.shield > 40 or self.shield % 8 < 4):
            pygame.draw.circle(surface, (140, 220, 255), (int(sx), int(sy)), 40, 3)

        name_col = GOLD if self.is_player else (TEAM_LIGHT[self.team] if self.team else WHITE)
        name = font_tiny.render(f"{self.name}  Lv {self.level}", True, name_col)
        surface.blit(name, (sx - name.get_width() // 2, sy - 52))
        frac = clamp(self.hp / self.max_hp(), 0, 1)
        pygame.draw.rect(surface, (40, 20, 20), (sx - 24, sy + 34, 48, 6))
        pygame.draw.rect(surface, (90, 230, 110) if frac > 0.35 else (240, 80, 60), (sx - 24, sy + 34, int(48 * frac), 6))


class Bullet:
    def __init__(self, x, y, angle, damage, owner):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * 14, math.sin(angle) * 14
        self.damage, self.owner = damage, owner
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

        if hit_copter or hit_wall or self.life <= 0:
            self.alive = False
            game.booms.append([self.x, self.y, 0, 72])
            for c in game.copters:
                if c.alive and self.owner.is_enemy(c) and math.hypot(c.x - self.x, c.y - self.y) < 72:
                    c.hurt(self.damage, self.owner, game)

    def draw(self, surface, cx, cy):
        sx, sy = self.x - cx, self.y - cy
        if -30 < sx < WIDTH + 30 and -30 < sy < HEIGHT + 30:
            fx, fy = math.cos(self.angle), math.sin(self.angle)
            pygame.draw.line(surface, (220, 220, 230), (sx - fx * 10, sy - fy * 10), (sx + fx * 8, sy + fy * 8), 5)
            pygame.draw.circle(surface, (255, 80, 60), (int(sx + fx * 8), int(sy + fy * 8)), 3)


class Orb:
    def __init__(self, x, y, value):
        self.x = clamp(x + random.uniform(-30, 30), 60, WORLD - 60)
        self.y = clamp(y + random.uniform(-30, 30), 60, WORLD - 60)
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
    def __init__(self, solid_rects):
        for _ in range(40):
            x, y = random.uniform(220, WORLD - 220), random.uniform(220, WORLD - 220)
            if not any(r.inflate(50, 50).collidepoint(x, y) for r in solid_rects):
                self.x, self.y = x, y
                break
        else:
            self.x, self.y = random.uniform(220, WORLD - 220), random.uniform(220, WORLD - 220)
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


# ---------------------------------------------------------------------------
# Solo Game Simulation (FFA, Team Battle, CTF)
# ---------------------------------------------------------------------------
class Game:
    def __init__(self, mode="ffa"):
        self.mode = mode
        self.map = make_map()
        self.tick = 0
        self.team_score = {"red": 0, "blue": 0}
        self.winner = None
        self.flags = {}
        if mode == "ctf":
            for team, (bx, by) in self.map["bases"].items():
                self.flags[team] = Flag(team, bx, by)

        player_team = "blue" if mode in ("team", "ctf") else None
        self.player = Copter("YOU", PLAYER_COLOR, is_player=True, team=player_team)
        self.copters = [self.player]

        names = random.sample(NAMES, BOT_COUNT)
        roles = ["attacker", "defender", "roamer"]
        for i, n in enumerate(names):
            if mode in ("team", "ctf"):
                team = "red" if i < (BOT_COUNT + 1) // 2 else "blue"
                col = TEAM_COLORS[team]
                role = roles[i % len(roles)]
            else:
                team = None
                col = COLORS[i % len(COLORS)]
                role = "roamer"
            c = Copter(n, col, is_player=False, team=team, role=role)
            self.copters.append(c)

        # Place everyone at safe, distant spawns
        for c in self.copters:
            c.reset(pos=self.find_safe_spawn(c.team), keep_xp=0)
        for c in self.copters[1:]:
            c.gain_xp(random.randint(0, 140))

        self.bullets, self.missiles, self.flares = [], [], []
        self.orbs, self.booms, self.smoke = [], [], []
        self.crates = [Crate(self.map["solid_rects"]) for _ in range(CRATE_COUNT)]
        self.feed = []
        self.dead_timer = 0
        self.shot_by = None
        self.cam = (0, 0)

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
        if self.mode == "ctf":
            for f in self.flags.values():
                if f.carrier is victim:
                    f.drop(victim.x, victim.y)
                    self.feed.append([f"{f.team.upper()} flag dropped!", 240])

        if by is not None:
            by.kills += 1
            by.score += 50
            if self.mode == "team" and by.team is not None and self.winner is None:
                self.team_score[by.team] += 1
                if self.team_score[by.team] >= TEAM_KILL_GOAL:
                    self.winner = by.team

        self.feed.append([f"{by.name if by else 'Hazard'} shot down {victim.name}", 240])
        if victim.is_player:
            self.dead_timer = 1
            self.shot_by = by.name if by else "hazard"
        else:
            victim.respawn_in = random.randint(120, 240)

    def update_ctf(self):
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
                        self.feed.append([f"{f.carrier.name} CAPTURED the {team.upper()} flag!", 300])
                        f.return_home()
                        if self.team_score[c_team] >= CTF_CAPTURE_GOAL and self.winner is None:
                            self.winner = c_team
            else:
                if f.state == "dropped":
                    f.drop_timer -= 1
                    if f.drop_timer <= 0:
                        f.return_home()
                        self.feed.append([f"{team.upper()} flag returned to base", 220])
                        continue
                for c in self.copters:
                    if not c.alive or c.team is None:
                        continue
                    if math.hypot(c.x - f.x, c.y - f.y) < 38:
                        if c.team == team and f.state == "dropped":
                            f.return_home()
                            c.gain_xp(45)
                            self.feed.append([f"{c.name} returned the {team.upper()} flag!", 220])
                            break
                        elif c.team != team:
                            f.state = "carried"
                            f.carrier = c
                            self.feed.append([f"{c.name} took the {team.upper()} flag!", 240])
                            break

    def update(self, inp):
        self.tick += 1
        p = self.player
        solid_rects = self.map["solid_rects"]

        if self.winner is not None:
            # Let explosions finish during victory overlay
            for b in self.booms:
                b[2] += 1
            self.booms = [b for b in self.booms if b[2] < 30]
            return

        if p.alive:
            mx, my = inp["aim"]
            p.aim = math.atan2(my + self.cam[1] - p.y, mx + self.cam[0] - p.x)
            p.fly(*inp["move"], solid_rects)
            if inp["shoot"]:
                p.shoot(self)
            if inp["missile"]:
                p.fire_missile(self)
            if inp["flare"]:
                p.deploy_flares(self)
            for i in inp["upgrades"]:
                p.upgrade(i)
        elif self.dead_timer:
            self.dead_timer += 1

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
            self.crates.append(Crate(solid_rects))
        if len(self.orbs) < 80 and random.random() < 0.06:
            self.orbs.append(Orb(random.uniform(160, WORLD - 160), random.uniform(160, WORLD - 160), 6))

        for b in self.booms:
            b[2] += 1
        self.booms = [b for b in self.booms if b[2] < 30]
        for s in self.smoke:
            s[2] -= 1
        self.smoke = [s for s in self.smoke if s[2] > 0]
        for f in self.feed:
            f[1] -= 1
        self.feed = [f for f in self.feed if f[1] > 0][-5:]

        self.cam = (
            clamp(p.x - WIDTH / 2, -100, WORLD - WIDTH + 100),
            clamp(p.y - HEIGHT / 2, -100, WORLD - HEIGHT + 100),
        )

    def respawn_player(self):
        kept = int(self.player.total_xp * RESPAWN_XP_KEEP)
        self.player.reset(pos=self.find_safe_spawn(self.player.team), keep_xp=kept)
        self.dead_timer = 0

    def draw(self, surface):
        cx, cy = self.cam
        draw_map_ground(surface, self.map, cx, cy, self.mode)
        for cr in self.crates:
            if -40 < cr.x - cx < WIDTH + 40 and -40 < cr.y - cy < HEIGHT + 40:
                cr.draw(surface, cx, cy)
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
        for x, y, t, r in self.booms:
            rr = int(r * (0.3 + t / 30))
            pygame.draw.circle(surface, (255, 160, 60), (int(x - cx), int(y - cy)), rr)
            pygame.draw.circle(surface, (255, 240, 170), (int(x - cx), int(y - cy)), max(2, rr // 2))
        self.draw_hud(surface)

    def draw_hud(self, surface):
        p = self.player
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
            if c.is_player:
                col = GOLD
            elif c.team:
                col = TEAM_LIGHT[c.team] if c.alive else (110, 110, 120)
            else:
                col = WHITE if c.alive else (120, 120, 130)
            surface.blit(font_tiny.render(f"{i + 1}. {c.name}", True, col), (WIDTH - 208, 42 + i * 22))
            sc = font_tiny.render(str(c.score), True, col)
            surface.blit(sc, (WIDTH - 20 - sc.get_width(), 42 + i * 22))

        # Kill/objective feed (top left)
        for i, (text, _) in enumerate(self.feed):
            surface.blit(font_tiny.render(text, True, (255, 210, 175)), (14, 14 + i * 18))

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
                if c.is_player:
                    col, rad = WHITE, 4
                elif c.team:
                    col, rad = TEAM_COLORS[c.team], 3
                else:
                    col, rad = (230, 80, 70), 2
                pygame.draw.circle(surface, col, (int(mx0 + c.x / WORLD * mm), int(my0 + c.y / WORLD * mm)), rad)
        if self.mode == "ctf":
            for team, f in self.flags.items():
                fx, fy = int(mx0 + f.x / WORLD * mm), int(my0 + f.y / WORLD * mm)
                pygame.draw.circle(surface, GOLD if (self.tick // 12) % 2 == 0 else TEAM_COLORS[team], (fx, fy), 5, 2)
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
                ("Press ENTER for rematch   |   ESC for main menu", font_small, DIM, 415),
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
                (f"by {self.shot_by}", font_med, WHITE, 275),
                (f"Score {p.score}   -   Level {p.level}   -   Kills {p.kills}", font_med, GOLD, 325),
                (f"Press ENTER to respawn at Lv {next_lv} ({next_pts} upgrade pts kept)", font_small, CYAN, 390),
                ("Press ESC for main menu", font_tiny, DIM, 430),
            ):
                img = font.render(text, True, col)
                surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))


# ---------------------------------------------------------------------------
# WebSocket Multiplayer Client (Browser window.WebSocket + Desktop websockets)
# ---------------------------------------------------------------------------
# Pygbag can't construct a JS WebSocket or take its callbacks from Python, so a few lines of JS own the
# socket and queue its events; NetClient.poll() drains that queue once per frame.
WEB_SOCKET_JS = """
window.rotorNet = window.rotorNet || {
    ws: null, inbox: [],
    open(url) {
        this.close();
        const ws = new WebSocket(url), put = (k, v) => { if (this.ws === ws) this.inbox.push(k + v); };
        this.ws = ws;
        ws.onopen = () => put("O", "");
        ws.onmessage = (e) => put("M", e.data);
        ws.onclose = () => put("C", "");
    },
    send(text) { if (this.ws && this.ws.readyState === 1) this.ws.send(text); },
    next() { return this.inbox.length ? this.inbox.shift() : ""; },
    close() { const ws = this.ws; this.ws = null; this.inbox = []; if (ws) ws.close(); }
};
"""


class NetClient:
    """Thin async WebSocket client matching the Rotor Rumble relay server protocol."""

    def __init__(self, url=SERVER_URL):
        self.url = url
        self.connected = False
        self.status = ""
        self.lobby_code = ""
        self.is_host = False
        self.player_id = None
        self.lobby_players = []
        self.lobby_mode = "ffa"
        self.in_match = False
        self.state = None          # latest authoritative snapshot from server
        self._ws = None
        self._send_q = []
        self._task = None

    def connect(self, action, mode="ffa", code="", name="Pilot"):
        self.close()
        self.lobby_code, self.lobby_players, self.is_host, self.player_id = "", [], False, None
        self.lobby_mode = mode
        self.status = "Connecting to server..."
        self._pending_hello = {"type": action, "mode": mode, "code": code.upper(), "name": name}
        if sys.platform == "emscripten":
            try:
                import platform as _pf
                _pf.window.eval(WEB_SOCKET_JS)
                self._ws = _pf.window.rotorNet
                self._ws.open(self.url)
            except Exception as exc:
                self._ws = None
                self.status = f"WebSocket unavailable: {exc}"
        else:
            self._task = asyncio.create_task(self._desktop_loop())

    def poll(self):
        """Website only: handle everything the socket received since the last frame."""
        if sys.platform != "emscripten":
            return
        while self._ws is not None:
            event = str(self._ws.next() or "")
            if not event:
                return
            if event[0] == "O":
                self.connected = True
                self.status = "Connected!"
                self.send(self._pending_hello)
            elif event[0] == "M":
                self._handle_msg(event[1:])
            else:
                self.status = "Disconnected from server" if self.connected else "Could not reach the server"
                self.connected = self.in_match = False
                self._ws = None

    async def _desktop_loop(self):
        try:
            import websockets
        except ImportError:
            self.status = "Install 'websockets' (pip install websockets) for desktop multiplayer"
            return
        try:
            async with websockets.connect(self.url) as ws:
                self._ws = ws
                self.connected = True
                self.status = "Connected!"
                await ws.send(json.dumps(self._pending_hello))

                async def _sender():
                    while self.connected:
                        while self._send_q:
                            await ws.send(self._send_q.pop(0))
                        await asyncio.sleep(0.016)

                sender_task = asyncio.create_task(_sender())
                try:
                    async for raw in ws:
                        self._handle_msg(raw)
                finally:
                    sender_task.cancel()
                if self._ws is ws:
                    self.status = "Disconnected from server"
                    self.connected = self.in_match = False
        except Exception as exc:
            self.status = f"Server unreachable: {exc}"
            self.connected = self.in_match = False

    def send(self, payload):
        if not self.connected or self._ws is None:
            return
        raw = json.dumps(payload)
        if sys.platform == "emscripten":
            try:
                self._ws.send(raw)
            except Exception:
                pass
        else:
            self._send_q.append(raw)

    def _handle_msg(self, raw):
        try:
            msg = json.loads(raw)
        except Exception:
            return
        t = msg.get("type")
        if t == "lobby":
            self.lobby_code = msg.get("code", "")
            self.is_host = bool(msg.get("is_host", False))
            self.player_id = msg.get("player_id", self.player_id)
            self.lobby_players = msg.get("players", [])
            self.lobby_mode = msg.get("mode", self.lobby_mode)
            self.status = f"Lobby {self.lobby_code} ready"
        elif t == "start":
            self.in_match = True
            self.lobby_mode = msg.get("mode", self.lobby_mode)
        elif t == "state":
            self.state = msg
        elif t == "error":
            self.status = msg.get("message", "Server error")

    def close(self):
        self.connected = False
        self.in_match = False
        self.state = None
        self.status = ""
        self._send_q.clear()
        if self._task is not None:
            self._task.cancel()
            self._task = None
        ws, self._ws = self._ws, None
        if ws is not None and sys.platform == "emscripten":
            try:
                ws.close()
            except Exception:
                pass


def draw_multiplayer_state(surface, mp_map, net, tick):
    """Render an authoritative state snapshot sent by the relay server."""
    st = net.state
    if not st:
        surface.fill((22, 34, 28))
        img = font_med.render("Syncing match state...", True, GOLD)
        surface.blit(img, (WIDTH // 2 - img.get_width() // 2, HEIGHT // 2))
        return (0, 0)

    copters = st.get("copters", [])
    me = next((c for c in copters if c["id"] == net.player_id), copters[0] if copters else None)
    px, py = (me["x"], me["y"]) if me else (WORLD // 2, WORLD // 2)
    cam = (clamp(px - WIDTH / 2, -100, WORLD - WIDTH + 100), clamp(py - HEIGHT / 2, -100, WORLD - HEIGHT + 100))
    cx, cy = cam

    draw_map_ground(surface, mp_map, cx, cy, net.lobby_mode)
    for o in st.get("orbs", []):
        sx, sy = int(o[0] - cx), int(o[1] - cy)
        if -15 < sx < WIDTH + 15 and -15 < sy < HEIGHT + 15:
            pygame.draw.circle(surface, CYAN, (sx, sy), 7)
    for f in st.get("flares", []):
        pygame.draw.circle(surface, (255, 230, 140), (int(f[0] - cx), int(f[1] - cy)), 5)
    for b in st.get("bullets", []):
        pygame.draw.circle(surface, WHITE, (int(b[0] - cx), int(b[1] - cy)), 3)
    for m in st.get("missiles", []):
        pygame.draw.circle(surface, (255, 90, 65), (int(m[0] - cx), int(m[1] - cy)), 5)
    for c in copters:
        if not c.get("alive", True):
            continue
        sx, sy = c["x"] - cx, c["y"] - cy
        if -80 < sx < WIDTH + 80 and -80 < sy < HEIGHT + 80:
            col = TEAM_COLORS[c["team"]] if c.get("team") else tuple(c.get("color", PLAYER_COLOR))
            h = c["aim"]
            fx, fy = math.cos(h), math.sin(h)
            pxv, pyv = -fy, fx
            body = [
                (sx + fx * 24, sy + fy * 24),
                (sx + fx * 8 + pxv * 14, sy + fy * 8 + pyv * 14),
                (sx - fx * 16 + pxv * 10, sy - fy * 16 + pyv * 10),
                (sx - fx * 16 - pxv * 10, sy - fy * 16 - pyv * 10),
                (sx + fx * 8 - pxv * 14, sy + fy * 8 - pyv * 14),
            ]
            pygame.draw.polygon(surface, col, body)
            lbl = font_tiny.render(f"{c['name']} Lv {c.get('lv', 1)}", True, WHITE)
            surface.blit(lbl, (sx - lbl.get_width() // 2, sy - 42))
    draw_map_canopy(surface, mp_map, cx, cy)
    tag = font_small.render(f"LOBBY {net.lobby_code}  |  ESC to leave", True, GOLD)
    surface.blit(tag, (14, 14))
    return cam


# ---------------------------------------------------------------------------
# Menus (Title, Join Code Entry, Lobby Waiting Room)
# ---------------------------------------------------------------------------
def draw_title(surface, t, mode_idx, ui_state, code_input, net_status):
    surface.fill((26, 52, 36))
    for i in range(12):
        a = t * 0.05 + i * math.pi / 6
        pygame.draw.line(surface, (34, 68, 46), (WIDTH // 2, 230),
                         (WIDTH // 2 + math.cos(a) * 750, 230 + math.sin(a) * 750), 28)

    title = font_big.render("ROTOR RUMBLE", True, WHITE)
    surface.blit(title, (WIDTH // 2 - title.get_width() // 2, 58))

    # Mode selector pills
    for i, (_, mname, _) in enumerate(MODES):
        rx = WIDTH // 2 - 330 + i * 225
        rect = pygame.Rect(rx, 155, 210, 44)
        sel = i == mode_idx
        pygame.draw.rect(surface, (46, 108, 72) if sel else (22, 34, 28), rect, border_radius=8)
        pygame.draw.rect(surface, GOLD if sel else (80, 100, 90), rect, 2, border_radius=8)
        img = font_small.render(f"{i + 1}. {mname}", True, GOLD if sel else DIM)
        surface.blit(img, (rect.centerx - img.get_width() // 2, rect.centery - img.get_height() // 2))

    desc = font_small.render(MODES[mode_idx][2], True, CYAN)
    surface.blit(desc, (WIDTH // 2 - desc.get_width() // 2, 215))

    if ui_state == "title":
        lines = [
            ("Press ENTER  —  Play Solo vs Bots", font_med, GOLD, 290),
            ("WASD fly   |   Mouse aim   |   Click shoot   |   SHIFT flares   |   SPACE missile   |   1-7 upgrades", font_tiny, DIM, 520),
            ("Switch mode: 1 / 2 / 3 or Left / Right arrows", font_tiny, DIM, 550),
        ]
        if SERVER_URL:
            lines += [
                ("Press C  —  Create Multiplayer Lobby", font_small, WHITE, 355),
                ("Press J  —  Join Lobby with 4-Letter Code", font_small, WHITE, 390),
            ]
    elif ui_state == "join":
        lines = [
            ("ENTER 4-LETTER LOBBY CODE:", font_med, GOLD, 285),
            (code_input.ljust(4, "_"), font_big, WHITE, 335),
            ("Press ENTER to join   |   ESC to cancel", font_small, DIM, 425),
        ]
    else:
        lines = []

    for text, font, col, y in lines:
        img = font.render(text, True, col)
        surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))

    if net_status:
        st = font_small.render(net_status, True, (255, 190, 120))
        surface.blit(st, (WIDTH // 2 - st.get_width() // 2, 600))


def draw_lobby(surface, net):
    surface.fill((22, 36, 30))
    lines = [
        (f"LOBBY CODE:  {net.lobby_code or '----'}", font_big, GOLD, 110),
        (f"Mode: {net.lobby_mode.upper()}   |   Players connected: {len(net.lobby_players)}", font_med, CYAN, 195),
    ]
    for text, font, col, y in lines:
        img = font.render(text, True, col)
        surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))

    for i, pl in enumerate(net.lobby_players[:10]):
        txt = f"{pl.get('name', 'Pilot')}  ({pl.get('team', 'FFA')})"
        img = font_small.render(txt, True, WHITE)
        surface.blit(img, (WIDTH // 2 - img.get_width() // 2, 260 + i * 26))

    hint = "Press ENTER to launch match (Host)" if net.is_host else "Waiting for host to start..."
    h_img = font_med.render(hint, True, GOLD if net.is_host else DIM)
    surface.blit(h_img, (WIDTH // 2 - h_img.get_width() // 2, 535))
    esc = font_tiny.render("Press ESC to leave lobby", True, DIM)
    surface.blit(esc, (WIDTH // 2 - esc.get_width() // 2, 585))
    if net.status:
        st = font_small.render(net.status, True, (255, 190, 120))
        surface.blit(st, (WIDTH // 2 - st.get_width() // 2, 620))


# ---------------------------------------------------------------------------
# Main async loop (Copper Cloud / Pygbag compatible)
# ---------------------------------------------------------------------------
async def main():
    ui_state = "title"        # "title", "join", "lobby", "solo", "multiplayer"
    mode_idx = 0
    code_input = ""
    game = None
    net = NetClient(SERVER_URL)
    mp_map = make_map()
    mp_cam = (0, 0)
    t = 0
    upgrade_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7]

    running = True
    while running:
        await asyncio.sleep(0)
        clock.tick(FPS)
        t += 1
        ups, missile, flare = [], False, False
        net.poll()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if ui_state == "title":
                    if event.key == pygame.K_LEFT:
                        mode_idx = (mode_idx - 1) % len(MODES)
                    elif event.key == pygame.K_RIGHT:
                        mode_idx = (mode_idx + 1) % len(MODES)
                    elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                        mode_idx = event.key - pygame.K_1
                    elif event.key == pygame.K_RETURN:
                        game = Game(mode=MODES[mode_idx][0])
                        ui_state = "solo"
                    elif event.key == pygame.K_c and SERVER_URL:
                        net.connect("create", mode=MODES[mode_idx][0])
                        ui_state = "lobby"
                    elif event.key == pygame.K_j and SERVER_URL:
                        code_input = ""
                        ui_state = "join"
                    elif event.key == pygame.K_ESCAPE and sys.platform != "emscripten":
                        running = False

                elif ui_state == "join":
                    if event.key == pygame.K_ESCAPE:
                        ui_state = "title"
                    elif event.key == pygame.K_BACKSPACE:
                        code_input = code_input[:-1]
                    elif event.key == pygame.K_RETURN and len(code_input) == 4:
                        net.connect("join", code=code_input)
                        ui_state = "lobby"
                    elif event.unicode.isascii() and event.unicode.isalpha() and len(code_input) < 4:
                        code_input += event.unicode.upper()

                elif ui_state == "lobby":
                    if event.key == pygame.K_ESCAPE:
                        net.close()
                        ui_state = "title"
                    elif event.key == pygame.K_RETURN and net.is_host:
                        net.send({"type": "start"})

                elif ui_state == "solo":
                    if event.key == pygame.K_ESCAPE:
                        game = None
                        ui_state = "title"
                    elif event.key == pygame.K_RETURN:
                        if game.winner is not None:
                            game = Game(mode=game.mode)
                        elif not game.player.alive:
                            game.respawn_player()
                    elif event.key in upgrade_keys:
                        ups.append(upgrade_keys.index(event.key))
                    elif event.key == pygame.K_SPACE:
                        missile = True
                    elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        flare = True

                elif ui_state == "multiplayer":
                    if event.key == pygame.K_ESCAPE:
                        net.close()
                        ui_state = "title"
                    elif event.key in upgrade_keys:
                        ups.append(upgrade_keys.index(event.key))
                    elif event.key == pygame.K_SPACE:
                        missile = True
                    elif event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                        flare = True

            elif event.type == pygame.MOUSEBUTTONDOWN:
                if ui_state == "title" and event.button == 1:
                    mx, my = event.pos
                    for i in range(len(MODES)):
                        rect = pygame.Rect(WIDTH // 2 - 330 + i * 225, 155, 210, 44)
                        if rect.collidepoint(mx, my):
                            mode_idx = i
                elif ui_state in ("solo", "multiplayer") and event.button == 3:
                    missile = True

        # Transition from lobby into match when server broadcasts "start"
        if ui_state == "lobby" and net.in_match:
            ui_state = "multiplayer"
        elif ui_state == "multiplayer" and not net.in_match:
            ui_state = "title"        # connection dropped; the title screen shows net.status

        # Update & Render
        if ui_state in ("title", "join"):
            draw_title(screen, t, mode_idx, ui_state, code_input, net.status)
        elif ui_state == "lobby":
            draw_lobby(screen, net)
        elif ui_state == "solo" and game is not None:
            keys = pygame.key.get_pressed()
            move = (
                (keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT]),
                (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP]),
            )
            inp = {
                "move": move,
                "aim": pygame.mouse.get_pos(),
                "shoot": pygame.mouse.get_pressed()[0],
                "missile": missile,
                "flare": flare,
                "upgrades": ups,
            }
            game.update(inp)
            game.draw(screen)
        elif ui_state == "multiplayer":
            keys = pygame.key.get_pressed()
            move = [
                int((keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT])),
                int((keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP])),
            ]
            mx, my = pygame.mouse.get_pos()
            if t % 2 == 0 or missile or flare or ups:   # ~30 Hz input stream
                net.send({
                    "type": "input",
                    "move": move,
                    "aim_world": [mx + mp_cam[0], my + mp_cam[1]],
                    "shoot": bool(pygame.mouse.get_pressed()[0]),
                    "missile": missile,
                    "flare": flare,
                    "upgrades": ups,
                })
            mp_cam = draw_multiplayer_state(screen, mp_map, net, t)

        pygame.display.flip()

    net.close()
    pygame.quit()
    sys.exit()


asyncio.run(main())
