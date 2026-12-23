"""FLATLINGS - Paint & Hide 3D

Flatlings are little paper people. They can paint themselves ANY colour, pixel by pixel,
then press flat against a wall so they disappear into the pattern.

MODES
    1  HIDE      - paint yourself, stick to a wall, and stay hidden from SNOOP the seeker robot
    2  SEEK      - YOU are the seeker: find 3 computer Flatlings hiding in the room
    3  2 PLAYERS - one keyboard: one player hides, the other seeks, then swap

CONTROLS (hiding)
    W A S D / mouse   walk and turn the camera          E      stick to a wall / step off it
    A / D on a wall   slide along the wall              TAB    open the PAINT screen
    ENTER             "I'm ready!" (end the hiding time early - not in 2 PLAYERS, there the timer decides)
    V                 (while Snoop is seeking) look through Snoop's eyes

PAINT SCREEN
    Left click   paint a pixel                Right click   grab the WALL colour behind that pixel
    B brush   F fill   I pick colour   1 2 3 brush size   X paint your whole body
    + / -  lighter / darker      Z undo      G peek at the wall through you      TAB  back to 3D

CONTROLS (seeking)
    W A S D + mouse   walk and look      Left click / SPACE   tag a hider      SHIFT run      H hint (costs 10 s)

Run:  ../.venv/bin/python paint_hide.py      (made with pygame + PyOpenGL)
"""
import colorsys
import math
import os
import random
import sys
import asyncio

import pygame

HEADLESS = os.environ.get("FLAT_HEADLESS") == "1"     # robot tests run the game without any 3D window
if not HEADLESS:
    from OpenGL.GL import *
    from OpenGL.GLU import *

W, H = 1280, 720
FPS = 60
FOV = 70

# ---- the paper people ----
S = 0.08                  # one pixel on a Flatling (and one pixel of wallpaper) = 8 cm
TEX = 16                  # wallpaper patterns repeat every 16 pixels
CW, CH = 12, 20           # the paint grid: 12 x 20 pixels
HI = 8                    # ...but the OUTLINE is drawn 8 times sharper, so Flatlings look round and smooth
HW, HH = CW * HI, CH * HI


def _seg_dist(x, y, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy or 1)))
    return math.hypot(x - ax - dx * t, y - ay - dy * t)


def _rrect_depth(x, y, x0, y0, x1, y1, r):
    """How far inside a rounded rectangle (x, y) is (negative = outside)."""
    cx = min(max(x, x0 + r), x1 - r)
    cy = min(max(y, y0 + r), y1 - r)
    return r - math.hypot(x - cx, y - cy)


# The Flatling body shape: (part, how-deep-inside function).  Coordinates are in the sharp 96 x 160 grid, y goes DOWN.
BODY_PARTS = [
    ("head", lambda x, y: 23 - math.hypot(x - 48, y - 27)),
    ("arm", lambda x, y: 9.5 - _seg_dist(x, y, 21, 60, 10, 104)),
    ("arm", lambda x, y: 9.5 - _seg_dist(x, y, 75, 60, 86, 104)),
    ("leg", lambda x, y: 10.5 - _seg_dist(x, y, 36, 114, 35, 149)),
    ("leg", lambda x, y: 10.5 - _seg_dist(x, y, 60, 114, 61, 149)),
    ("body", lambda x, y: _rrect_depth(x, y, 21, 49, 75, 121, 16)),
    ("body", lambda x, y: 6 - _seg_dist(x, y, 48, 44, 48, 52)),          # neck
]


def _shape_at(x, y):
    best, part = -1.0, None
    for name, fn in BODY_PARTS:
        d = fn(x, y)
        if d > best:
            best, part = d, name
    return (part, best) if best > 0 else (None, best)


HI_SHAPE = [[_shape_at(x + 0.5, y + 0.5) for x in range(HW)] for y in range(HH)]
CELL_PART = {}
MASK = [[False] * CW for _ in range(CH)]
for _py in range(CH):
    for _px in range(CW):
        _count = {}
        for _y in range(_py * HI, _py * HI + HI):
            for _x in range(_px * HI, _px * HI + HI):
                _p = HI_SHAPE[_y][_x][0]
                if _p:
                    _count[_p] = _count.get(_p, 0) + 1
        if sum(_count.values()) >= 14:          # paintable if enough of this pixel is inside the body
            MASK[_py][_px] = True
            CELL_PART[(_px, _py)] = max(_count, key=_count.get)
MASK_CELLS = [(px, py) for py in range(CH) for px in range(CW) if MASK[py][px]]


def _puff(x, y, depth):
    """Puffy 'round' shading for a walking Flatling: darker near the edges, a shiny spot on the head."""
    if depth < 1.6:
        return 0.42                               # dark outline
    k = min(1.0, depth / 10.0)
    sh = 0.66 + 0.34 * (k * k * (3 - 2 * k))
    if math.hypot(x - 39, y - 17) < 6:
        sh += 0.28
    return sh


# for the 3D picture: every sharp pixel -> (which paint pixel it shows, puffy shade), bottom row first (OpenGL likes that)
HI_LIST = []
for _y in range(HH - 1, -1, -1):
    for _x in range(HW):
        _p, _d = HI_SHAPE[_y][_x]
        _cell = (_x // HI, _y // HI)
        if _p and MASK[_cell[1]][_cell[0]]:
            HI_LIST.append((_cell, _puff(_x + 0.5, _y + 0.5, _d)))
        else:
            HI_LIST.append((None, 0))
PW, PH = CW * S, CH * S   # 0.96 m wide, 1.6 m tall

# ---- the room ----
RX, RZ = 18.0, 14.0       # room size in metres
WALL_H = 3.2
RADIUS = 0.35

DIFFS = [  # name, Snoop's sharp eyes, Snoop speed, hide seconds, computer hiders: wrong pixels, colour wobble, paint over eyes?
    dict(name="EASY", eyes=0.6, speed=1.8, hide=120, wrong=0.16, tint=34, eyes_painted=False, seek_time=120),
    dict(name="NORMAL", eyes=1.0, speed=2.2, hide=90, wrong=0.05, tint=18, eyes_painted=False, seek_time=90),
    dict(name="HARD", eyes=1.5, speed=2.7, hide=70, wrong=0.0, tint=9, eyes_painted=True, seek_time=75),
    # IMPOSSIBLE: Snoop has super eyes (sees wider + further) and runs fast; computer hiders paint almost perfectly
    dict(name="IMPOSSIBLE", eyes=3.0, speed=3.4, hide=60, wrong=0.0, tint=3, eyes_painted=True, seek_time=60, fov=140, range=20),
]
SEEK_TIME_SOLO_HIDE = 60
SEEK_TIME_2P = 60
NAMES = ["PIP", "DOODLE", "SMUDGE", "CRINKLE", "BLOT", "SQUIGGLE"]

BASIC_COLOURS = [(255, 255, 255), (200, 200, 200), (128, 128, 128), (60, 60, 60), (0, 0, 0), (255, 60, 60),
                 (255, 150, 40), (255, 230, 50), (120, 220, 60), (30, 140, 60), (60, 200, 230), (40, 90, 230),
                 (150, 70, 220), (255, 120, 200), (140, 90, 50), (240, 200, 150), (255, 200, 210), (180, 255, 200)]


def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def shade_col(c, f):
    return (clamp(int(c[0] * f), 0, 255), clamp(int(c[1] * f), 0, 255), clamp(int(c[2] * f), 0, 255))


def col_diff(a, b):
    return math.sqrt((a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 + (a[2] - b[2]) ** 2) / 441.7


# ---------------------------------------------------------------------------------------------
# Wallpaper patterns (made by code, so every room is our own)
# grid[row][col], row 0 = the BOTTOM row
# ---------------------------------------------------------------------------------------------
def make_pattern(kind, cols, seed):
    rng = random.Random(seed)
    g = [[cols[0]] * TEX for _ in range(TEX)]
    for r in range(TEX):
        for c in range(TEX):
            col = cols[0]
            if kind == "stripes_v":
                col = cols[(c // 2) % len(cols)]
            elif kind == "stripes_h":
                col = cols[(r // 2) % len(cols)]
            elif kind == "wide_stripes":
                col = cols[(c // 4) % len(cols)]
            elif kind == "checker":
                col = cols[((c // 4) + (r // 4)) % 2]
            elif kind == "dots":
                if (r % 8 in (2, 3) and c % 8 in (2, 3)) or (r % 8 in (6, 7) and c % 8 in (6, 7)):
                    col = cols[1]
            elif kind == "bricks":
                row = r // 4
                off = 4 if row % 2 else 0
                if r % 4 == 3 or (c + off) % 8 == 7:
                    col = cols[1]
                else:
                    brick = (row * 7 + (c + off) // 8 * 3) % 3
                    col = cols[2] if brick == 0 and len(cols) > 2 else cols[0]
            elif kind == "planks":
                plank = c // 4
                col = cols[plank % (len(cols) - 1)]
                if c % 4 == 3:
                    col = cols[-1]
            elif kind == "zigzag":
                col = cols[((r + abs((c % 8) - 4)) // 2) % len(cols)]
            elif kind == "diamonds":
                if abs(c % 8 - 3.5) + abs(r % 8 - 3.5) < 3:
                    col = cols[1]
            elif kind == "plaid":
                a = (c % 8) < 3
                b = (r % 8) < 3
                col = cols[2] if a and b else cols[1] if a or b else cols[0]
            elif kind == "speckle":
                x = rng.random()
                col = cols[1] if x < 0.12 else cols[2] if x < 0.2 and len(cols) > 2 else cols[0]
            g[r][c] = col
    if kind == "leaves":       # blobs of leaves that wrap around the edges
        for i in range(14):
            cx, cy = rng.randrange(TEX), rng.randrange(TEX)
            leaf = cols[1 + i % (len(cols) - 1)]
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    if dx * dx + dy * dy <= 4 + rng.randint(0, 1):
                        g[(cy + dy) % TEX][(cx + dx) % TEX] = leaf
    return g


ROOMS = [
    dict(name="THE ART CLASS", sky=(150, 200, 255), floor=("checker", [(235, 230, 215), (90, 90, 105)]),
         walls=[("stripes_v", [(255, 90, 90), (255, 240, 205)]),
                ("dots", [(80, 160, 255), (255, 255, 255)]),
                ("bricks", [(200, 90, 60), (230, 220, 210), (170, 70, 50)]),
                ("zigzag", [(255, 200, 40), (50, 50, 70), (255, 120, 40)]),
                ("diamonds", [(120, 220, 120), (30, 110, 60)]),
                ("wide_stripes", [(160, 90, 220), (255, 170, 220), (90, 200, 230)])],
         boxes=[(4.0, 3.0, 6.5, 5.0, 2.2), (11.0, 3.0, 14.0, 4.6, 2.4), (7.6, 8.4, 10.6, 10.2, 2.0),
                (2.4, 9.4, 4.4, 12.0, 2.5), (13.4, 9.0, 15.6, 11.4, 2.2)]),
    dict(name="THE JUNGLE GREENHOUSE", sky=(170, 230, 200), floor=("planks", [(150, 105, 60), (130, 90, 50), (95, 65, 35)]),
         walls=[("leaves", [(40, 120, 50), (90, 180, 60), (30, 90, 40), (160, 210, 70)]),
                ("planks", [(170, 120, 70), (140, 95, 55), (100, 70, 40)]),
                ("speckle", [(110, 160, 90), (70, 110, 60), (200, 220, 120)]),
                ("stripes_h", [(60, 140, 70), (200, 230, 150)]),
                ("leaves", [(200, 230, 170), (230, 80, 120), (250, 200, 60), (60, 150, 60)]),
                ("diamonds", [(90, 70, 50), (210, 170, 90)])],
         boxes=[(3.0, 2.5, 5.0, 4.5, 2.3), (8.0, 2.4, 10.4, 4.0, 2.1), (13.0, 2.6, 15.4, 5.0, 2.5),
                (5.6, 9.0, 8.4, 11.0, 2.2), (11.6, 8.4, 13.6, 11.6, 2.4)]),
    dict(name="THE CANDY SHOP", sky=(255, 215, 235), floor=("checker", [(255, 190, 215), (255, 245, 250)]),
         walls=[("stripes_v", [(255, 255, 255), (255, 80, 120)]),
                ("plaid", [(255, 220, 235), (160, 220, 255), (120, 160, 230)]),
                ("dots", [(255, 160, 200), (120, 70, 40)]),
                ("zigzag", [(120, 230, 210), (255, 255, 255), (255, 140, 190)]),
                ("checker", [(110, 70, 45), (240, 200, 150)]),
                ("wide_stripes", [(255, 240, 120), (180, 240, 130), (255, 180, 120)])],
         boxes=[(2.6, 2.6, 5.4, 4.2, 2.0), (12.4, 2.4, 14.4, 5.0, 2.3), (7.4, 5.0 + 4.0, 10.6, 10.6, 2.4),
                (3.0, 9.6, 5.0, 12.0, 2.2), (14.0, 9.4, 16.0, 12.0, 2.1)]),
]


class Surface:
    """A flat, wallpapered piece of wall that a Flatling can stick to."""

    def __init__(self, cx, cz, nx, nz, length, height, pattern):
        self.n = (nx, nz)
        self.dir = (nz, -nx)             # "to the right" when you look at this wall
        self.length = length
        self.height = height
        self.ox = cx - self.dir[0] * length / 2
        self.oz = cz - self.dir[1] * length / 2
        self.pattern = pattern           # index into room.patterns
        self.grid = None
        self.shade = {(0, 1): 1.0, (0, -1): 0.8, (1, 0): 0.9, (-1, 0): 0.86}.get((int(round(nx)), int(round(nz))), 0.9)

    def texel(self, col, row):
        return self.grid[row % TEX][col % TEX]

    def point(self, u, out=0.0):
        return (self.ox + self.dir[0] * u + self.n[0] * out, self.oz + self.dir[1] * u + self.n[1] * out)


class Room:
    def __init__(self, index, seed):
        info = ROOMS[index]
        self.index = index
        self.name = info["name"]
        self.sky = info["sky"]
        rng = random.Random(seed)
        self.patterns = [make_pattern(k, cols, seed * 31 + i) for i, (k, cols) in enumerate(info["walls"])]
        fk, fcols = info["floor"]
        self.floor = make_pattern(fk, fcols, seed + 999)
        self.boxes = list(info["boxes"])
        self.surfaces = []
        order = list(range(len(self.patterns)))
        bag = []

        def next_pattern():
            if not bag:
                bag.extend(order)
                rng.shuffle(bag)
            return bag.pop()

        for (cx0, cz0, nx, nz, length, panels) in [(0, 0, 0, 1, RX, 4), (RX, RZ, 0, -1, RX, 4),
                                                   (0, RZ, 1, 0, RZ, 3), (RX, 0, -1, 0, RZ, 3)]:
            seg = length / panels
            for i in range(panels):
                # walk along the wall: north wall goes +x, south -x, west -z, east +z
                dx, dz = nz, -nx
                cx = cx0 + dx * (seg * (i + 0.5))
                cz = cz0 + dz * (seg * (i + 0.5))
                self.surfaces.append(Surface(cx, cz, nx, nz, seg, WALL_H, next_pattern()))
        for (x0, z0, x1, z1, h) in self.boxes:
            p = next_pattern()
            self.surfaces.append(Surface((x0 + x1) / 2, z0, 0, -1, x1 - x0, h, p))
            self.surfaces.append(Surface((x0 + x1) / 2, z1, 0, 1, x1 - x0, h, p))
            q = next_pattern()
            self.surfaces.append(Surface(x0, (z0 + z1) / 2, -1, 0, z1 - z0, h, q))
            self.surfaces.append(Surface(x1, (z0 + z1) / 2, 1, 0, z1 - z0, h, q))
        for s in self.surfaces:
            s.grid = self.patterns[s.pattern]
        self.colours = []
        for pat in self.patterns:
            for row in pat:
                for c in row:
                    if c not in self.colours:
                        self.colours.append(c)

    def blocked(self, x, z, r=RADIUS):
        if x < r or x > RX - r or z < r or z > RZ - r:
            return True
        for (x0, z0, x1, z1, h) in self.boxes:
            nx = clamp(x, x0, x1)
            nz = clamp(z, z0, z1)
            if (x - nx) ** 2 + (z - nz) ** 2 < r * r:
                return True
        return False

    def move(self, x, z, dx, dz, r=RADIUS):
        if not self.blocked(x + dx, z, r):
            x += dx
        if not self.blocked(x, z + dz, r):
            z += dz
        return x, z

    def line_clear(self, ax, az, bx, bz):
        """Can you see from A to B? (only the boxes can block - the room walls are all around you)"""
        for (x0, z0, x1, z1, h) in self.boxes:
            if seg_hits_box(ax, az, bx, bz, x0 + 0.01, z0 + 0.01, x1 - 0.01, z1 - 0.01):
                return False
        return True

    def free_spot(self, rng, margin=0.8):
        for _ in range(200):
            x = rng.uniform(margin, RX - margin)
            z = rng.uniform(margin, RZ - margin)
            if not self.blocked(x, z, margin):
                return x, z
        return RX / 2, RZ / 2


def seg_hits_box(ax, az, bx, bz, x0, z0, x1, z1):
    t0, t1 = 0.0, 1.0
    for a, b, lo, hi in ((ax, bx, x0, x1), (az, bz, z0, z1)):
        d = b - a
        if abs(d) < 1e-9:
            if a < lo or a > hi:
                return False
        else:
            ta, tb = (lo - a) / d, (hi - a) / d
            if ta > tb:
                ta, tb = tb, ta
            t0, t1 = max(t0, ta), min(t1, tb)
            if t0 > t1:
                return False
    return True


# ---------------------------------------------------------------------------------------------
# Flatlings
# ---------------------------------------------------------------------------------------------
def default_skin(body, shirt, legs=(60, 60, 95)):
    skin = [[(0, 0, 0)] * CW for _ in range(CH)]
    for (px, py) in MASK_CELLS:
        part = CELL_PART[(px, py)]
        skin[py][px] = shirt if part == "body" and py >= 6 else legs if part == "leg" else body
    for (px, py) in ((4, 3), (7, 3)):
        skin[py][px] = (20, 20, 30)
    skin[2][4] = skin[2][7] = (255, 255, 255)
    skin[4][5] = skin[4][6] = (200, 40, 60)
    return skin


class Flatling:
    made = 0

    def __init__(self, name, body, shirt, x, z):
        self.name = name
        self.skin = default_skin(body, shirt)
        self.x, self.z = x, z
        self.yaw = 0.0
        self.surf = None
        self.left = 0.0            # (float) where your left edge is along the wall
        self.found = False
        self.version = 0           # goes up each time the paint changes (so the 3D picture updates)
        self.moving = False
        self.walk_t = 0.0
        self.hint_t = 0.0
        self.is_ai = False
        self.base = (body, shirt)   # your starting colours (for the RESET button)
        Flatling.made += 1
        self.uid = Flatling.made     # a number that's NEVER reused (so the 3D picture can't get mixed up)

    # -- where am I facing? --
    def front(self):
        if self.surf:
            return self.surf.n
        return (math.sin(self.yaw), -math.cos(self.yaw))

    def left_idx(self):
        return int(round(self.left / S))

    def behind(self, px, py):
        """The wallpaper colour exactly behind pixel (px, py) of me (px/py can go past my edges too)."""
        if not self.surf:
            return None
        return self.surf.texel(self.left_idx() + px, CH - 1 - py)

    def match(self):
        if not self.surf:
            return 0.0
        total = 0.0
        for (px, py) in MASK_CELLS:
            total += max(0.0, 1.0 - col_diff(self.skin[py][px], self.behind(px, py)) * 3.0)
        return total / len(MASK_CELLS)

    def stick(self, surf, u_center):
        self.surf = surf
        idx_max = int((surf.length - PW) / S)
        idx = clamp(int(round((u_center - PW / 2) / S)), 0, idx_max)
        self.left = idx * S
        self.place()

    def place(self):
        idx_max = int((self.surf.length - PW) / S)
        self.left = clamp(self.left, 0.0, idx_max * S)
        self.x, self.z = self.surf.point(self.left_idx() * S + PW / 2, 0.02)

    def unstick(self, room):
        n = self.surf.n
        self.yaw = math.atan2(n[0], -n[1])
        x, z = self.x + n[0] * 0.45, self.z + n[1] * 0.45
        if not room.blocked(x, z):
            self.x, self.z = x, z
        self.surf = None

    def corners(self):
        nx, nz = self.front()
        dx, dz = nz, -nx
        return (self.x - dx * PW / 2, self.z - dz * PW / 2), (dx, dz), (nx, nz)

    def paint(self, px, py, col):
        if 0 <= px < CW and 0 <= py < CH and MASK[py][px] and self.skin[py][px] != col:
            self.skin[py][px] = col
            self.version += 1


def ai_paint(f, diff, rng):
    """A computer Flatling copies the wall behind it... but not perfectly."""
    off = [rng.randint(-diff["tint"], diff["tint"]) for _ in range(3)]
    eyes = {(4, 2), (7, 2), (4, 3), (7, 3)}
    for (px, py) in MASK_CELLS:
        if (px, py) in eyes and not diff["eyes_painted"]:
            continue
        if rng.random() < diff["wrong"]:
            continue
        c = f.behind(px, py)
        f.skin[py][px] = (clamp(c[0] + off[0], 0, 255), clamp(c[1] + off[1], 0, 255), clamp(c[2] + off[2], 0, 255))
    f.version += 1


GIVEAWAY_START = 0.85     # paint better than this and you get forced dots...
GIVEAWAY_MAX = 8          # ...up to this many when you're 100% perfect (hiding from Snoop)
GIVEAWAY_MAX_2P = 6       # 2 players get 2 fewer dots
SNEAKY_SHIFT = 45         # how much lighter/darker a sneaky dot is than the wall (smaller = harder to see)
DOT_COLOURS = [(255, 40, 40), (255, 230, 0), (0, 230, 255), (255, 0, 220), (40, 255, 60), (0, 0, 0), (255, 255, 255)]


def add_giveaway_dots(f, rng, sneaky=False, most=GIVEAWAY_MAX):
    """Too perfect? Some paint drips off: dots appear so the seeker CAN find you.
    sneaky=True (2 players + SEEK mode): the dots are only a little lighter or darker than the wall - hard to spot!"""
    if not f.surf:
        return 0
    m = f.match()
    if m <= GIVEAWAY_START:
        return 0
    n = max(1, int(round((m - GIVEAWAY_START) / (1 - GIVEAWAY_START) * most)))
    for (px, py) in rng.sample(MASK_CELLS, n):
        wall = f.behind(px, py)
        if sneaky:
            shift = -SNEAKY_SHIFT if sum(wall) > 380 else SNEAKY_SHIFT      # bright wall -> darker dot, dark wall -> lighter
            f.skin[py][px] = tuple(clamp(v + shift, 0, 255) for v in wall)
        else:
            f.skin[py][px] = max(DOT_COLOURS, key=lambda c: col_diff(c, wall))   # the colour that stands out most
    f.version += 1
    return n


def find_wall(room, x, z, reach=1.0):
    best = None
    for s in room.surfaces:
        d = (x - s.ox) * s.n[0] + (z - s.oz) * s.n[1]
        u = (x - s.ox) * s.dir[0] + (z - s.oz) * s.dir[1]
        if -0.05 < d < reach and 0 <= u <= s.length and s.length >= PW:
            if best is None or d < best[0]:
                best = (d, s, u)
    return best


# ---------------------------------------------------------------------------------------------
# SNOOP - the seeker robot
# ---------------------------------------------------------------------------------------------
class Snoop:
    FOV = math.radians(100)
    RANGE = 14.0

    def __init__(self, room, diff, rng):
        self.room = room
        self.diff = diff
        self.FOV = math.radians(diff.get("fov", 100))
        self.RANGE = diff.get("range", 14.0)
        self.rng = rng
        self.x, self.z = RX / 2, 6.6
        if room.blocked(self.x, self.z, 0.5):
            self.x, self.z = room.free_spot(rng)
        self.yaw = rng.uniform(0, math.tau)
        self.state = "look"
        self.timer = 1.5
        self.tx, self.tz = self.x, self.z
        self.sus = 0.0
        self.seen = False
        self.walk_t = 0.0
        self.caught = False

    def forward(self):
        return math.sin(self.yaw), -math.cos(self.yaw)

    def can_see(self, f):
        dx, dz = f.x - self.x, f.z - self.z
        dist = math.hypot(dx, dz)
        if dist > self.RANGE or dist < 0.01:
            return False, dist, 0
        fx, fz = self.forward()
        cosang = (dx * fx + dz * fz) / dist
        if cosang < math.cos(self.FOV / 2):
            return False, dist, 0
        if f.surf and (self.x - f.x) * f.surf.n[0] + (self.z - f.z) * f.surf.n[1] < 0.1:
            return False, dist, 0          # it's behind the wall you're stuck to
        if not self.room.line_clear(self.x, self.z, f.x, f.z):
            return False, dist, 0
        return True, dist, cosang

    def turn_to(self, yaw, dt, speed=4.0):
        d = (yaw - self.yaw + math.pi) % math.tau - math.pi
        step = speed * dt
        self.yaw += clamp(d, -step, step)
        return abs(d) < 0.05

    def walk_to(self, tx, tz, dt, speed):
        dx, dz = tx - self.x, tz - self.z
        dist = math.hypot(dx, dz)
        if dist < 0.25:
            return True
        self.turn_to(math.atan2(dx, -dz), dt, 5.0)
        step = min(dist, speed * dt)
        nx, nz = self.room.move(self.x, self.z, dx / dist * step, dz / dist * step, 0.45)
        if abs(nx - self.x) + abs(nz - self.z) < step * 0.2:      # stuck on a box: pick somewhere else
            self.timer -= dt * 3
        self.x, self.z = nx, nz
        self.walk_t += dt
        return False

    def update(self, dt, f):
        seen, dist, cosang = self.can_see(f)
        self.seen = seen
        if seen:
            m = f.match()
            distf = clamp(2.0 - dist / 6.0, 0.3, 2.0)
            centre = 0.5 + 0.5 * clamp((cosang - math.cos(self.FOV / 2)) / (1 - math.cos(self.FOV / 2)), 0, 1)
            rate = (1.5 + 150 * (1 - m) ** 1.5) * distf * centre
            if f.moving:
                rate += 70
            if not f.surf:
                rate += 60
            self.sus += rate * self.diff["eyes"] * dt
        else:
            self.sus -= 6 * dt
        self.sus = clamp(self.sus, 0, 100)

        speed = self.diff["speed"]
        if self.sus >= 100:
            self.state = "chase"
        if self.state == "chase":
            self.walk_to(f.x, f.z, dt, speed * 2.0)
            if math.hypot(f.x - self.x, f.z - self.z) < 1.0:
                self.caught = True
            return
        if self.sus >= 35 and self.state != "investigate" and self.state != "stare":
            self.state = "investigate"
            n = f.front()
            self.tx, self.tz = f.x + n[0] * 2.2, f.z + n[1] * 2.2
            if self.room.blocked(self.tx, self.tz, 0.45):
                self.tx, self.tz = f.x + n[0] * 1.2, f.z + n[1] * 1.2
            self.timer = 6.0
        if self.state == "investigate":
            self.timer -= dt
            if self.walk_to(self.tx, self.tz, dt, speed * 1.2) or self.timer <= 0:
                self.state = "stare"
                self.timer = 2.5
        elif self.state == "stare":
            self.turn_to(math.atan2(f.x - self.x, -(f.z - self.z)), dt, 3.0)
            self.timer -= dt
            if self.timer <= 0:
                self.state = "look"
                self.timer = 1.0
        elif self.state == "wander":
            self.timer -= dt
            if self.walk_to(self.tx, self.tz, dt, speed) or self.timer <= 0:
                self.state = "look"
                self.timer = self.rng.uniform(1.2, 2.8)
                self.spin = self.rng.choice((-1.6, 1.6))
        elif self.state == "look":
            self.yaw += getattr(self, "spin", 1.6) * dt
            self.timer -= dt
            if self.timer <= 0:
                self.state = "wander"
                self.tx, self.tz = self.room.free_spot(self.rng, 0.7)
                self.timer = 9.0


# ---------------------------------------------------------------------------------------------
# The game
# ---------------------------------------------------------------------------------------------
P_COLOURS = [((255, 170, 60), (255, 70, 70)), ((90, 180, 255), (60, 220, 120))]


class Game:
    def __init__(self, seed=None):
        pygame.font.init()
        name = "arialroundedmtbold,arial"
        self.font_big = pygame.font.SysFont(name, 64)
        self.font_mid = pygame.font.SysFont(name, 34)
        self.font = pygame.font.SysFont(name, 22)
        self.font_small = pygame.font.SysFont(name, 17)
        self.rng = random.Random(seed)
        self.mode = 0
        self.diff_i = 1
        self.room_pick = -1               # -1 = random
        self.state = "menu"
        self.t = 0.0
        self.room = Room(self.rng.randrange(len(ROOMS)), self.rng.randrange(10000))
        self.hiders = []
        self.player = None
        self.snoop = None
        self.painting = False
        self.cam_yaw = 0.0
        self.orbit = 0.0
        self.fp_yaw, self.fp_pitch = 0.0, 0.0
        self.sx, self.sz = RX / 2, 6.6     # human seeker position
        self.snoop_cam = False
        self.msg, self.msg_t = "", 0.0
        self.timer = 0.0
        self.result = None
        self.round = 0
        self.scores = [None, None]
        self.tool, self.brush, self.colour = "brush", 1, (255, 255, 255)
        self.undo = []
        self.peek = True              # starts ON: you can see the wall behind you (G turns it off)
        self.mouse_held = 0
        self.buttons = []
        self.hover = None
        self.tag_cool = 0.0
        self.misses = 0
        self.seek_used = 0.0
        self.running = True

    @property
    def diff(self):
        return DIFFS[self.diff_i]

    # -- starting things --
    def new_room(self):
        idx = self.room_pick if self.room_pick >= 0 else self.rng.randrange(len(ROOMS))
        self.room = Room(idx, self.rng.randrange(10000))

    def start(self, mode):
        self.mode = mode
        self.round = 0
        self.scores = [None, None]
        self.new_room()
        if mode == 2:
            self.state = "cover_hide"
            self.make_player(0)
        elif mode == 1:
            self.start_solo_seek()
        else:
            self.make_player(0)
            self.begin_hide()

    def make_player(self, who):
        body, shirt = P_COLOURS[who]
        self.player = Flatling("PLAYER %d" % (who + 1) if self.mode == 2 else "YOU", body, shirt, RX / 2, 6.6)
        if self.room.blocked(self.player.x, self.player.z):
            self.player.x, self.player.z = self.room.free_spot(self.rng)
        self.player.yaw = 0.0
        self.cam_yaw = 0.0
        self.hiders = [self.player]
        self.colour = body
        self.undo = []

    def begin_hide(self):
        self.state = "hide"
        self.timer = self.diff["hide"] if self.mode == 0 else 90
        self.painting = False
        self.snoop = None
        self.say("Paint yourself and find a wall to hide on!")

    def start_solo_seek(self):
        self.hiders = []
        used = []
        surfs = [s for s in self.room.surfaces if s.length >= 1.2]
        tries = 0
        while len(self.hiders) < 3 and tries < 500:
            tries += 1
            s = self.rng.choice(surfs)
            u = self.rng.uniform(PW / 2 + 0.05, s.length - PW / 2 - 0.05)
            x, z = s.point(u)
            if any(math.hypot(x - a, z - b) < 3.0 for a, b in used) or math.hypot(x - RX / 2, z - 6.6) < 3.5:
                continue
            body = (self.rng.randint(150, 255), self.rng.randint(60, 255), self.rng.randint(60, 255))
            f = Flatling(NAMES[len(self.hiders) + self.rng.randrange(3)], body, shirt_for(body), x, z)
            f.is_ai = True
            f.stick(s, u)
            ai_paint(f, self.diff, self.rng)
            add_giveaway_dots(f, self.rng, sneaky=True)
            used.append((x, z))
            self.hiders.append(f)
        self.player = None
        self.begin_seek_play(self.diff["seek_time"])

    def begin_seek_play(self, seconds):
        self.state = "seek"
        self.timer = seconds
        self.seek_total = seconds
        self.sx, self.sz = RX / 2, 6.6
        if self.room.blocked(self.sx, self.sz):
            self.sx, self.sz = self.room.free_spot(self.rng)
        self.fp_yaw, self.fp_pitch = math.pi, -0.05
        self.painting = False
        self.misses = 0
        self.say("Find them! Click (or SPACE) on a hider to tag them.")

    def begin_snoop(self):
        if self.player.surf is None:
            hit = find_wall(self.room, self.player.x, self.player.z, 1.2)
            if hit:
                self.player.stick(hit[1], hit[2])
        self.painting = False
        self.state = "snoop"
        self.timer = SEEK_TIME_SOLO_HIDE
        self.snoop = Snoop(self.room, self.diff, self.rng)
        self.snoop_cam = False
        pushed = self.push_if_perfect(self.player)
        dots = add_giveaway_dots(self.player, self.rng)
        extra = ""
        if pushed:
            extra += "  100%%?! You got pushed %d pixel%s %s!" % (abs(pushed), "s" if abs(pushed) > 1 else "", "right" if pushed > 0 else "left")
        if dots:
            extra += "  (%d dots showed up on you.)" % dots
        self.say("Ready or not... SNOOP IS COMING!" + extra, 5.0)

    def push_if_perfect(self, f):
        """HIDE mode: painted 100%? You get bumped 1 or 2 pixels sideways, so your paint doesn't line up perfectly."""
        if not f.surf or f.match() < 0.995:
            return 0
        n = self.rng.choice((1, 2))
        for step in self.rng.sample((n, -n), 2):          # try one way, and if that's the end of the wall, the other way
            old = f.left_idx()
            f.left = (old + step) * S
            f.place()
            if f.left_idx() != old:
                return f.left_idx() - old
        return 0

    def end_hide(self):
        if self.mode == 0:
            self.begin_snoop()
        else:
            if self.player.surf is None:
                hit = find_wall(self.room, self.player.x, self.player.z, 1.2)
                if hit:
                    self.player.stick(hit[1], hit[2])
            self.painting = False
            self.begin_seek_play(SEEK_TIME_2P)      # time's up: straight to the seeker's screen
            dots = add_giveaway_dots(self.player, self.rng, sneaky=True, most=GIVEAWAY_MAX_2P)
            self.say("TIME'S UP!  Seeker, go find them!" + ("  (Look closely for %d sneaky dots...)" % dots if dots else ""), 4.0)

    def say(self, words, t=3.0):
        self.msg, self.msg_t = words, t

    def finish(self, win, text, sub=""):
        self.state = "result"
        self.painting = False
        self.result = (win, text, sub)

    # -- what the main loop asks --
    def want_mouse_grab(self):
        return (self.state == "hide" and not self.painting) or self.state in ("snoop", "seek")

    def ui_opaque(self):
        return self.painting or self.state in ("cover_hide", "cover_seek")

    # -- input --
    def handle_event(self, e):
        if e.type == pygame.KEYDOWN:
            self.key(e.key)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if self.painting:
                self.paint_click(e.button, e.pos)
            elif self.state == "seek" and e.button == 1:
                self.try_tag()
            elif self.state == "menu" and e.button == 1:
                for rect, action in self.buttons:
                    if rect.collidepoint(e.pos):
                        action()
        elif e.type == pygame.MOUSEBUTTONUP:
            self.mouse_held = 0
        elif e.type == pygame.MOUSEMOTION:
            if self.painting:
                self.hover = e.pos
                if self.mouse_held == 1:
                    self.paint_at(e.pos, drag=True)
                elif self.mouse_held == 2:
                    self.wheel_at(e.pos)
                elif self.mouse_held == 3:
                    self.slider_at(e.pos)
                elif self.mouse_held == 4:
                    self.brush_at(e.pos)
            else:
                self.look(e.rel[0], e.rel[1])

    def look(self, dx, dy):
        if self.state == "seek":
            self.fp_yaw += dx * 0.0028
            self.fp_pitch = clamp(self.fp_pitch - dy * 0.0028, -1.2, 1.2)
        elif self.state in ("hide", "snoop"):
            if self.player and self.player.surf:
                self.orbit = clamp(self.orbit + dx * 0.004, -1.2, 1.2)
            else:
                self.cam_yaw += dx * 0.004

    def key(self, k):
        st = self.state
        if st == "menu":
            if k in (pygame.K_1, pygame.K_2, pygame.K_3):
                self.start([pygame.K_1, pygame.K_2, pygame.K_3].index(k))
            elif k in (pygame.K_LEFT, pygame.K_a):
                self.diff_i = (self.diff_i - 1) % len(DIFFS)
            elif k in (pygame.K_RIGHT, pygame.K_d):
                self.diff_i = (self.diff_i + 1) % len(DIFFS)
            elif k == pygame.K_r:
                self.room_pick = (self.room_pick + 2) % (len(ROOMS) + 1) - 1
                self.new_room()
            elif k == pygame.K_ESCAPE:
                self.running = False
            return
        if k == pygame.K_ESCAPE:
            if self.painting:
                self.painting = False
            else:
                self.state = "menu"
                self.snoop = None
            return
        if st == "cover_hide" and k == pygame.K_SPACE:
            self.begin_hide()
        elif st == "cover_seek" and k == pygame.K_SPACE:
            self.begin_seek_play(SEEK_TIME_2P)
        elif st == "hide":
            if self.painting:
                self.paint_key(k)
            elif k == pygame.K_TAB:
                self.painting = True
                self.mouse_held = 0
            elif k == pygame.K_e:
                self.toggle_stick()
            elif k == pygame.K_RETURN and self.mode != 2:     # (2 players: no ending early - it would give you away!)
                self.end_hide()
        elif st == "snoop":
            if k == pygame.K_e:
                self.toggle_stick()
            elif k == pygame.K_v:
                self.snoop_cam = not self.snoop_cam
        elif st == "seek":
            if k == pygame.K_SPACE:
                self.try_tag()
            elif k == pygame.K_h:
                self.hint()
        elif st == "result" and k in (pygame.K_RETURN, pygame.K_SPACE):
            self.after_result()

    def after_result(self):
        if self.mode == 2 and self.round == 0:
            self.round = 1
            self.new_room()
            self.make_player(1)
            self.state = "cover_hide"
        elif self.mode == 2 and self.round == 1:
            self.round = 2
            self.state = "final"
        else:
            self.state = "menu"
            self.snoop = None

    def toggle_stick(self):
        p = self.player
        if p.surf:
            p.unstick(self.room)
            self.say("You stepped off the wall.", 1.5)
        else:
            hit = find_wall(self.room, p.x, p.z, 1.0)
            if hit:
                p.stick(hit[1], hit[2])
                self.orbit = 0.0
                self.say("Stuck to the wall! Press TAB to paint yourself to match it.", 2.5)
            else:
                self.say("Walk right up to a wall first, then press E.", 2.0)

    # -- seeking --
    def seek_ray(self):
        cp = math.cos(self.fp_pitch)
        return (self.sx, 1.5, self.sz), (math.sin(self.fp_yaw) * cp, math.sin(self.fp_pitch), -math.cos(self.fp_yaw) * cp)

    def ray_hit(self, eye, d):
        """What does a ray from the seeker's eye hit first?  -> (distance, flatling or None)"""
        best = (99.0, None)
        if d[1] < -1e-6:
            best = (-eye[1] / d[1], None)
        for s in self.room.surfaces:
            t = quad_t(eye, d, s.ox, s.oz, s.n, s.dir, s.length, s.height)
            if t is not None and t < best[0]:
                best = (t, None)
        for f in self.hiders:
            if f.found:
                continue
            (lx, lz), dirv, n = f.corners()
            t = quad_t(eye, d, lx, lz, n, dirv, PW, PH)
            if t is not None and t < best[0]:
                px_ = eye[0] + d[0] * t - lx
                pz_ = eye[2] + d[2] * t - lz
                u = px_ * dirv[0] + pz_ * dirv[1]
                y = eye[1] + d[1] * t
                hx, hy = int(u / S * HI), HH - 1 - int(y / S * HI)      # check the SMOOTH outline, not just the pixel
                if 0 <= hx < HW and 0 <= hy < HH and HI_SHAPE[hy][hx][0] and MASK[hy // HI][hx // HI]:
                    best = (t, f)
        return best

    def try_tag(self):
        if self.tag_cool > 0:
            return
        self.tag_cool = 0.35
        eye, d = self.seek_ray()
        t, f = self.ray_hit(eye, d)
        if f is not None and t < 7.0:
            f.found = True
            left = [h for h in self.hiders if not h.found]
            if self.mode == 2:
                used = self.seek_total - self.timer
                self.scores[self.round] = used
                self.finish(False, "FOUND YOU, %s!" % f.name, "Found in %.1f seconds." % used)
            elif not left:
                self.finish(True, "YOU FOUND EVERYONE!", "With %d seconds to spare. Wrong guesses: %d" % (int(self.timer), self.misses))
            else:
                self.say("You found %s! %d left." % (f.name, len(left)))
        elif f is not None:
            self.say("Get closer to tag them!", 1.5)
        else:
            self.misses += 1
            self.timer -= 3
            self.say("Nope, that's just wall!  (-3 seconds)", 1.5)

    def hint(self):
        left = [h for h in self.hiders if not h.found]
        if not left or self.mode == 2:
            return
        h = min(left, key=lambda f: math.hypot(f.x - self.sx, f.z - self.sz))
        h.hint_t = 1.5
        self.timer -= 10
        self.say("Hint! Look for the flash...  (-10 seconds)", 2.0)

    # -- every frame --
    def update(self, dt, inp):
        self.t += dt
        self.msg_t -= dt
        self.tag_cool -= dt
        for f in self.hiders:
            f.hint_t -= dt
        st = self.state
        if st in ("hide", "snoop") and not self.painting:
            self.move_player(dt, inp)
        elif self.player:
            self.player.moving = False
        if st == "hide":
            self.timer -= dt
            if self.timer <= 0:
                self.end_hide()
        elif st == "snoop":
            self.timer -= dt
            self.snoop.update(dt, self.player)
            if self.snoop.caught:
                self.finish(False, "SNOOP FOUND YOU!", "Your paint matched %d%%. Try copying the wall even more closely!" % round(self.player.match() * 100))
            elif self.timer <= 0:
                m = self.player.match()
                stars = 3 if m >= 0.95 else 2 if m >= 0.85 else 1
                self.finish(True, "YOU STAYED HIDDEN!", "Paint match %d%%   " % round(m * 100) + "*" * stars + "  (Snoop's biggest suspicion: %d%%)" % round(self.snoop_peak))
            self.snoop_peak = max(getattr(self, "snoop_peak", 0), self.snoop.sus) if self.state == "snoop" else getattr(self, "snoop_peak", 0)
        elif st == "seek":
            self.timer -= dt
            yaw = self.fp_yaw
            fwd = inp.get("forward", 0)
            rgt = inp.get("right", 0)
            speed = (6.5 if inp.get("run") else 4.2) * dt
            dx = (math.sin(yaw) * fwd + math.cos(yaw) * rgt) * speed
            dz = (-math.cos(yaw) * fwd + math.sin(yaw) * rgt) * speed
            self.sx, self.sz = self.room.move(self.sx, self.sz, dx, dz)
            if self.timer <= 0:
                if self.mode == 2:
                    self.scores[self.round] = self.seek_total
                    self.finish(True, "%s STAYED HIDDEN!" % self.player.name, "Nobody found them in %d seconds!" % self.seek_total)
                else:
                    n = sum(1 for h in self.hiders if h.found)
                    self.finish(False, "TIME'S UP!", "You found %d of %d Flatlings." % (n, len(self.hiders)))
        if st != "snoop":
            self.snoop_peak = 0

    def move_player(self, dt, inp):
        p = self.player
        fwd = inp.get("forward", 0)
        rgt = inp.get("right", 0)
        p.moving = False
        if p.surf:
            if fwd:
                p.unstick(self.room)
                self.cam_yaw = p.yaw + (math.pi if fwd < 0 else 0)
            elif rgt:
                p.left += rgt * 1.6 * dt
                old = (p.x, p.z)
                p.place()
                p.moving = (p.x, p.z) != old
                return
            else:
                return
        if fwd or rgt:
            yaw = self.cam_yaw
            speed = (6.5 if inp.get("run") else 4.0) * dt
            ln = math.hypot(fwd, rgt)
            dx = (math.sin(yaw) * fwd + math.cos(yaw) * rgt) / ln * speed
            dz = (-math.cos(yaw) * fwd + math.sin(yaw) * rgt) / ln * speed
            p.x, p.z = self.room.move(p.x, p.z, dx, dz)
            want = math.atan2(dx, -dz)
            d = (want - p.yaw + math.pi) % math.tau - math.pi
            p.yaw += clamp(d, -10 * dt, 10 * dt)
            p.moving = True
            p.walk_t += dt

    # -- the camera --
    def camera(self):
        if self.state == "menu" or self.state == "final":
            a = self.t * 0.15
            return (RX / 2 + math.sin(a) * 12, 9.0, RZ / 2 + math.cos(a) * 10), (RX / 2, 0.5, RZ / 2)
        if self.state == "seek":
            eye, d = self.seek_ray()
            return eye, (eye[0] + d[0], eye[1] + d[1], eye[2] + d[2])
        if self.state == "result" and self.mode != 0:
            eye, d = self.seek_ray()
            return eye, (eye[0] + d[0], eye[1] + d[1], eye[2] + d[2])
        if self.state == "snoop" and self.snoop_cam and self.snoop:
            fx, fz = self.snoop.forward()
            return (self.snoop.x, 2.0, self.snoop.z), (self.snoop.x + fx * 4, 1.0, self.snoop.z + fz * 4)
        p = self.player
        if p is None:
            return (RX / 2, 9, RZ + 4), (RX / 2, 0, RZ / 2)
        if p.surf:
            n = p.surf.n
            c, s = math.cos(self.orbit), math.sin(self.orbit)
            vx, vz = n[0] * c - n[1] * s, n[0] * s + n[1] * c
            far = 5.5 if self.state == "snoop" else 3.0         # pull back while Snoop seeks, so you can watch him
            ex, ez = p.x + vx * far, p.z + vz * far
            return (clamp(ex, 0.3, RX - 0.3), 2.6 if far > 3 else 1.5, clamp(ez, 0.3, RZ - 0.3)), (p.x, 0.85, p.z)
        fx, fz = math.sin(self.cam_yaw), -math.cos(self.cam_yaw)
        ex, ez = p.x - fx * 3.6, p.z - fz * 3.6
        return (clamp(ex, 0.3, RX - 0.3), 2.4, clamp(ez, 0.3, RZ - 0.3)), (p.x, 1.0, p.z)

    def project(self, x, y, z):
        eye, tgt = self.camera()
        f = norm3((tgt[0] - eye[0], tgt[1] - eye[1], tgt[2] - eye[2]))
        r = norm3(cross(f, (0, 1, 0)))
        u = cross(r, f)
        v = (x - eye[0], y - eye[1], z - eye[2])
        zz = dot3(v, f)
        if zz < 0.2:
            return None
        k = (H / 2) / math.tan(math.radians(FOV) / 2)
        return W / 2 + dot3(v, r) / zz * k, H / 2 - dot3(v, u) / zz * k

    # =========================================================================================
    # PAINT SCREEN
    # =========================================================================================
    CELL = 25
    GRID_X, GRID_Y = 40, 110
    MX, MT = 3, 2

    def cell_at(self, pos):
        gx = (pos[0] - self.GRID_X) // self.CELL
        gy = (pos[1] - self.GRID_Y) // self.CELL
        if 0 <= gx < CW + 2 * self.MX and 0 <= gy < CH + self.MT:
            return gx - self.MX, gy - self.MT
        return None

    def push_undo(self):
        self.undo.append([row[:] for row in self.player.skin])
        if len(self.undo) > 40:
            self.undo.pop(0)

    # -- the colour wheel, brightness slider and brush-size slider --
    WHEEL_C, WHEEL_R = (650, 190), 108
    SLIDER = pygame.Rect(782, 82, 26, 216)
    BRUSH_X0, BRUSH_X1, BRUSH_Y = 700, 1090, 423
    BRUSH_MAX = 5

    def cur_hsv(self):
        if getattr(self, "_hsv_col", None) != self.colour:      # the colour came from somewhere else (palette, wall...)
            self._hsv = colorsys.rgb_to_hsv(*[v / 255 for v in self.colour])
            self._hsv_col = self.colour
        return self._hsv

    def set_hsv(self, h, s, v):
        self._hsv = (h, s, v)
        self.colour = tuple(int(round(c * 255)) for c in colorsys.hsv_to_rgb(h, s, v))
        self._hsv_col = self.colour

    def wheel_at(self, pos):
        dx, dy = pos[0] - self.WHEEL_C[0], pos[1] - self.WHEEL_C[1]
        h = (math.atan2(-dy, dx) / math.tau) % 1.0
        sat = min(1.0, math.hypot(dx, dy) / self.WHEEL_R)
        v = self.cur_hsv()[2]
        self.set_hsv(h, sat, v if v > 0.12 else 1.0)

    def slider_at(self, pos):
        h, sat, _ = self.cur_hsv()
        self.set_hsv(h, sat, 1.0 - clamp((pos[1] - self.SLIDER.y) / self.SLIDER.h, 0.0, 1.0))

    def brush_at(self, pos):
        k = clamp((pos[0] - self.BRUSH_X0) / (self.BRUSH_X1 - self.BRUSH_X0), 0.0, 1.0)
        self.brush = 1 + int(round(k * (self.BRUSH_MAX - 1)))
        if self.tool == "pick":
            self.tool = "brush"

    def reset_skin(self):
        self.push_undo()
        self.player.skin = default_skin(*self.player.base)
        self.player.version += 1

    def paint_click(self, button, pos):
        if button == 1:
            if math.hypot(pos[0] - self.WHEEL_C[0], pos[1] - self.WHEEL_C[1]) <= self.WHEEL_R + 6:
                self.mouse_held = 2
                self.wheel_at(pos)
                return
            if self.SLIDER.inflate(16, 16).collidepoint(pos):
                self.mouse_held = 3
                self.slider_at(pos)
                return
            if self.BRUSH_X0 - 14 <= pos[0] <= self.BRUSH_X1 + 14 and abs(pos[1] - self.BRUSH_Y) <= 16:
                self.mouse_held = 4
                self.brush_at(pos)
                return
        for rect, action in self.buttons:
            if rect.collidepoint(pos):
                action()
                return
        cell = self.cell_at(pos)
        if cell is None:
            return
        px, py = cell
        p = self.player
        if button == 3:
            c = p.behind(px, py)
            if c is None and 0 <= px < CW and 0 <= py < CH and MASK[py][px]:
                c = p.skin[py][px]
            if c is not None:
                self.colour = c
            return
        if button != 1:
            return
        self.mouse_held = 1
        self.push_undo()
        self.paint_at(pos)

    def paint_at(self, pos, drag=False):
        cell = self.cell_at(pos)
        if cell is None:
            return
        px, py = cell
        p = self.player
        if self.tool == "pick":
            if not drag:
                if 0 <= px < CW and 0 <= py < CH and MASK[py][px]:
                    self.colour = p.skin[py][px]
                elif p.surf:
                    self.colour = p.behind(px, py)
                self.tool = "brush"
            return
        if self.tool == "fill":
            if not drag:
                self.flood(px, py, self.colour)
            return
        b = self.brush
        lo = -(b // 2)
        for oy in range(lo, lo + b):
            for ox in range(lo, lo + b):
                p.paint(px + ox, py + oy, self.colour)

    def flood(self, px, py, col):
        p = self.player
        if not (0 <= px < CW and 0 <= py < CH and MASK[py][px]):
            return
        old = p.skin[py][px]
        if old == col:
            return
        todo = [(px, py)]
        while todo:
            x, y = todo.pop()
            if 0 <= x < CW and 0 <= y < CH and MASK[y][x] and p.skin[y][x] == old:
                p.skin[y][x] = col
                todo += [(x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)]
        p.version += 1

    def whole_body(self):
        self.push_undo()
        for (px, py) in MASK_CELLS:
            self.player.skin[py][px] = self.colour
        self.player.version += 1

    def do_undo(self):
        if self.undo:
            self.player.skin = self.undo.pop()
            self.player.version += 1

    def set_tool(self, t):
        self.tool = t

    def set_brush(self, b):
        self.brush = b
        if self.tool == "pick":
            self.tool = "brush"

    def toggle_peek(self):
        self.peek = not self.peek

    def lighter(self, amount):
        self.colour = tuple(clamp(v + amount, 0, 255) for v in self.colour)

    def paint_key(self, k):
        if k in (pygame.K_TAB, pygame.K_ESCAPE):
            self.painting = False
            self.mouse_held = 0
        elif k == pygame.K_RETURN and self.mode != 2:
            self.end_hide()
        elif k == pygame.K_b:
            self.tool = "brush"
        elif k == pygame.K_f:
            self.tool = "fill"
        elif k == pygame.K_i:
            self.tool = "pick"
        elif k in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5):
            self.set_brush([pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5].index(k) + 1)
        elif k == pygame.K_z:
            self.do_undo()
        elif k == pygame.K_g:
            self.peek = not self.peek
        elif k == pygame.K_x:
            self.whole_body()
        elif k in (pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
            self.lighter(16)
        elif k in (pygame.K_MINUS, pygame.K_KP_MINUS):
            self.lighter(-16)

    # =========================================================================================
    # Drawing the 2D parts (menus, HUD, paint screen) onto a see-through picture
    # =========================================================================================
    def text(self, surf, words, x, y, colour=(255, 255, 255), font=None, center=False, shadow=True):
        font = font or self.font
        img = font.render(words, True, colour)
        r = img.get_rect()
        if center:
            r.midtop = (x, y)
        else:
            r.topleft = (x, y)
        if shadow:
            sh = font.render(words, True, (20, 20, 30))
            surf.blit(sh, (r.x + 2, r.y + 2))
        surf.blit(img, r)
        return r

    def panel(self, surf, rect, alpha=170):
        box = pygame.Surface((rect[2], rect[3]), pygame.SRCALPHA)
        pygame.draw.rect(box, (25, 25, 45, alpha), box.get_rect(), border_radius=14)
        pygame.draw.rect(box, (255, 255, 255, 90), box.get_rect(), 2, border_radius=14)
        surf.blit(box, rect[:2])

    def big_button(self, surf, rect, title, sub, col, action, on=False):
        r = pygame.Rect(rect)
        dark = shade_col(col, 0.6)
        pygame.draw.rect(surf, dark, r.move(0, 4), border_radius=12)                 # the chunky bottom edge
        pygame.draw.rect(surf, shade_col(col, 1.15) if on else col, r, border_radius=12)
        pygame.draw.rect(surf, shade_col(col, 1.3), (r.x + 6, r.y + 4, r.w - 12, r.h // 2 - 4), border_radius=8)
        pygame.draw.rect(surf, col, (r.x + 6, r.y + r.h // 2 - 6, r.w - 12, 8))
        if on:
            pygame.draw.rect(surf, (255, 255, 255), r.inflate(6, 6), 4, border_radius=14)
        self.text(surf, title, r.centerx, r.y + 6, (255, 255, 255), self.font, center=True)
        self.text(surf, sub, r.centerx, r.y + 33, (255, 255, 240), self.font_small, center=True)
        self.buttons.append((r, action))

    def wheel_picture(self):
        if not hasattr(Game, "_wheel"):
            R = self.WHEEL_R
            img = pygame.Surface((R * 2 + 1, R * 2 + 1), pygame.SRCALPHA)
            for y in range(R * 2 + 1):
                for x in range(R * 2 + 1):
                    dx, dy = x - R, y - R
                    d = math.hypot(dx, dy)
                    if d <= R:
                        h = (math.atan2(-dy, dx) / math.tau) % 1.0
                        c = colorsys.hsv_to_rgb(h, min(1.0, d / R), 1.0)
                        img.set_at((x, y), (int(c[0] * 255), int(c[1] * 255), int(c[2] * 255), 255 if d < R - 0.5 else 128))
            Game._wheel = img
        return Game._wheel

    def button(self, surf, rect, label, action, on=False, key=None):
        r = pygame.Rect(rect)
        pygame.draw.rect(surf, (255, 210, 80) if on else (70, 70, 110), r, border_radius=8)
        pygame.draw.rect(surf, (255, 255, 255), r, 2, border_radius=8)
        self.text(surf, label, r.centerx, r.y + (r.h - self.font_small.get_height()) // 2,
                  (30, 30, 40) if on else (255, 255, 255), self.font_small, center=True, shadow=False)
        self.buttons.append((r, action))

    def draw_ui(self, surf):
        self.buttons = []
        st = self.state
        if self.painting:
            self.draw_paint(surf)
        elif st == "menu":
            self.draw_menu(surf)
        elif st == "cover_hide":
            surf.fill((40, 30, 70, 255))
            hider, seeker = (1, 2) if self.round == 0 else (2, 1)
            self.text(surf, "PLAYER %d: LOOK AWAY!" % seeker, W // 2, 220, (255, 220, 90), self.font_big, center=True)
            self.text(surf, "Player %d is going to paint and hide in %s." % (hider, self.room.name), W // 2, 320, font=self.font_mid, center=True)
            self.text(surf, "Player %d: press SPACE when Player %d isn't peeking." % (hider, seeker), W // 2, 400, (180, 230, 255), center=True)
        elif st == "cover_seek":
            surf.fill((30, 50, 70, 255))
            hider, seeker = (1, 2) if self.round == 0 else (2, 1)
            self.text(surf, "PLAYER %d IS HIDDEN!" % hider, W // 2, 220, (120, 255, 160), self.font_big, center=True)
            self.text(surf, "Player %d: hand over the keyboard and mouse." % hider, W // 2, 320, font=self.font_mid, center=True)
            self.text(surf, "Player %d: press SPACE to start seeking (%d seconds)." % (seeker, SEEK_TIME_2P), W // 2, 400, (255, 220, 120), center=True)
        elif st == "hide":
            self.draw_hide_hud(surf)
        elif st == "snoop":
            self.draw_snoop_hud(surf)
        elif st == "seek":
            self.draw_seek_hud(surf)
        elif st == "result":
            self.draw_result(surf)
        elif st == "final":
            self.draw_final(surf)
        if self.msg_t > 0 and not self.ui_opaque() and st not in ("menu", "result", "final"):
            self.text(surf, self.msg, W // 2, H - 110, (255, 255, 200), self.font, center=True)

    def draw_menu(self, surf):
        self.panel(surf, (W // 2 - 360, 60, 720, 600), 190)
        self.text(surf, "FLATLINGS", W // 2, 85, (255, 200, 80), self.font_big, center=True)
        self.text(surf, "PAINT  &  HIDE", W // 2, 155, (140, 230, 255), self.font_mid, center=True)
        y = 230
        for i, (label, sub) in enumerate([("1   HIDE", "Paint yourself, stick to a wall, hide from SNOOP"),
                                          ("2   SEEK", "Find 3 computer Flatlings hiding in the room"),
                                          ("3   2 PLAYERS", "Hide from your friend, then swap")]):
            r = pygame.Rect(W // 2 - 300, y, 600, 80)
            pygame.draw.rect(surf, (70, 60, 120), r, border_radius=12)
            pygame.draw.rect(surf, (255, 255, 255), r, 2, border_radius=12)
            self.text(surf, label, r.x + 24, r.y + 10, (255, 230, 120), self.font_mid)
            self.text(surf, sub, r.x + 26, r.y + 50, (220, 220, 240), self.font_small)
            self.buttons.append((r, (lambda m=i: self.start(m))))
            y += 95
        self.text(surf, "<  DIFFICULTY: %s  >   (left / right)" % self.diff["name"], W // 2, 530, center=True)
        rname = self.room.name if self.room_pick >= 0 else "RANDOM (now: %s)" % self.room.name
        self.text(surf, "ROOM: %s   (R to change)" % rname, W // 2, 565, (200, 230, 255), self.font_small, center=True)
        self.text(surf, "ESC quits", W // 2, 615, (170, 170, 190), self.font_small, center=True)

    def timer_text(self, surf, label):
        t = max(0, int(math.ceil(self.timer)))
        col = (255, 90, 90) if t <= 10 and int(self.t * 3) % 2 else (255, 255, 255)
        self.panel(surf, (W // 2 - 150, 12, 300, 62))
        self.text(surf, "%s  %d:%02d" % (label, t // 60, t % 60), W // 2, 24, col, self.font_mid, center=True)

    def match_bar(self, surf, x, y, w):
        m = self.player.match()
        pygame.draw.rect(surf, (30, 30, 40), (x, y, w, 26), border_radius=8)
        col = (255, 80, 80) if m < 0.6 else (255, 200, 60) if m < 0.85 else (90, 230, 110)
        pygame.draw.rect(surf, col, (x, y, int(w * m), 26), border_radius=8)
        pygame.draw.rect(surf, (255, 255, 255), (x, y, w, 26), 2, border_radius=8)
        word = ("Bright as a banana!" if m < 0.4 else "Kinda sneaky" if m < 0.7 else "Sneaky!" if m < 0.85
                else "Super sneaky!" if m < 0.95 else "INVISIBLE!")
        if not self.player.surf:
            word = "Stick to a wall to hide!"
        self.text(surf, "MATCH %d%%  -  %s" % (round(m * 100), word), x + w // 2, y + 2, (255, 255, 255), self.font_small, center=True)

    def draw_hide_hud(self, surf):
        who = "" if self.mode == 0 else self.player.name + ": "
        self.timer_text(surf, who + "HIDE")
        self.panel(surf, (20, 90, 300, 70))
        self.match_bar(surf, 35, 110, 270)
        self.panel(surf, (20, H - 92, W - 40, 72), 150)
        ready = "     ENTER I'm ready!" if self.mode != 2 else "     (seeker comes when time's up)"
        if self.player.surf:
            tip = "TAB paint yourself     A/D slide along the wall     E step off" + ready
        else:
            tip = "WASD walk   mouse turn   E stick to a wall   TAB paint yourself" + ready
        self.text(surf, tip, W // 2, H - 68, (230, 230, 255), self.font, center=True)

    def draw_snoop_hud(self, surf):
        self.timer_text(surf, "SURVIVE")
        self.panel(surf, (20, 90, 300, 110))
        self.match_bar(surf, 35, 110, 270)
        s = self.snoop
        self.text(surf, "SNOOP'S SUSPICION", 35, 146, (255, 220, 160), self.font_small)
        pygame.draw.rect(surf, (30, 30, 40), (35, 168, 270, 18), border_radius=6)
        pygame.draw.rect(surf, (255, int(220 - s.sus * 2), 60), (35, 168, int(270 * s.sus / 100), 18), border_radius=6)
        if s.seen:
            self.text(surf, "SNOOP CAN SEE YOU!", 330, 100, (255, 120, 120), self.font)
        icon = "!" if s.state == "chase" else "?" if s.state in ("investigate", "stare") or s.sus > 25 else ""
        if icon and not self.snoop_cam:
            pos = self.project(s.x, 2.9, s.z)
            if pos:
                self.text(surf, icon, int(pos[0]), int(pos[1]) - 30, (255, 80, 80) if icon == "!" else (255, 230, 90), self.font_big, center=True)
        self.panel(surf, (20, H - 70, W - 40, 50), 150)
        self.text(surf, "Stay still!  Moving makes Snoop notice you.     V  look through Snoop's eyes%s" %
                  ("  (on)" if self.snoop_cam else ""), W // 2, H - 58, (230, 230, 255), self.font, center=True)

    def draw_seek_hud(self, surf):
        self.timer_text(surf, "SEEK")
        pygame.draw.circle(surf, (255, 255, 255), (W // 2, H // 2), 4)
        pygame.draw.circle(surf, (0, 0, 0), (W // 2, H // 2), 6, 2)
        if self.mode == 1:
            self.panel(surf, (20, 90, 250, 50 + 30 * len(self.hiders)))
            self.text(surf, "FLATLINGS", 35, 100, (255, 220, 120), self.font_small)
            for i, f in enumerate(self.hiders):
                self.text(surf, ("FOUND  " if f.found else "hiding...  ") + (f.name if f.found else "?"), 35, 128 + 30 * i,
                          (120, 255, 150) if f.found else (200, 200, 220), self.font_small)
        self.panel(surf, (20, H - 70, W - 40, 50), 150)
        self.text(surf, "WASD + mouse look   CLICK / SPACE tag   SHIFT run" + ("   H hint (-10 s)" if self.mode == 1 else ""),
                  W // 2, H - 58, (230, 230, 255), self.font, center=True)

    def draw_result(self, surf):
        win, text, sub = self.result
        self.panel(surf, (W // 2 - 420, 200, 840, 300), 210)
        self.text(surf, text, W // 2, 240, (120, 255, 150) if win else (255, 140, 120), self.font_big, center=True)
        self.text(surf, sub, W // 2, 340, font=self.font, center=True)
        nxt = "next round" if self.mode == 2 and self.round == 0 else "see who won" if self.mode == 2 else "menu"
        self.text(surf, "Press ENTER for the %s" % nxt, W // 2, 430, (200, 220, 255), self.font, center=True)

    def draw_final(self, surf):
        a, b = self.scores
        self.panel(surf, (W // 2 - 420, 170, 840, 360), 210)
        self.text(surf, "AND THE WINNER IS...", W // 2, 200, (255, 220, 120), self.font_mid, center=True)
        if a is None or b is None or abs(a - b) < 0.05:
            big = "IT'S A TIE!"
        else:
            big = "PLAYER %d!" % (1 if a > b else 2)
        self.text(surf, big, W // 2, 270, (120, 255, 160), self.font_big, center=True)
        self.text(surf, "Player 1 stayed hidden %.1f s      Player 2 stayed hidden %.1f s" % (a or 0, b or 0), W // 2, 380, center=True)
        self.text(surf, "Press ESC for the menu", W // 2, 450, (200, 220, 255), center=True)

    def draw_paint(self, surf):
        surf.fill((48, 42, 66, 255))
        p = self.player
        self.text(surf, "PAINT YOURSELF!", 40, 22, (255, 210, 90), self.font_mid)
        t = max(0, int(math.ceil(self.timer)))
        self.text(surf, "Time left %d:%02d" % (t // 60, t % 60), 40, 66, (255, 120, 120) if t <= 10 else (230, 230, 255), self.font)
        # -- the big canvas: you + the wall around you --
        c = self.CELL
        for gy in range(CH + self.MT):
            for gx in range(CW + 2 * self.MX):
                px, py = gx - self.MX, gy - self.MT
                x, y = self.GRID_X + gx * c, self.GRID_Y + gy * c
                inside = 0 <= px < CW and 0 <= py < CH and MASK[py][px]
                wall = p.behind(px, py)
                if wall is None:
                    wall = (90, 90, 100) if (gx + gy) % 2 else (110, 110, 120)
                if inside and self.peek and p.surf:
                    # PEEK: the whole square shows the WALL behind you, the small middle square is YOUR paint.
                    # If they match, the square looks all one colour.
                    pygame.draw.rect(surf, wall, (x, y, c, c))
                    pygame.draw.rect(surf, p.skin[py][px], (x + 7, y + 7, c - 14, c - 14))
                else:
                    pygame.draw.rect(surf, p.skin[py][px] if inside else wall, (x, y, c, c))
                if inside:
                    pygame.draw.rect(surf, (0, 0, 0), (x, y, c, c), 1)
        # silhouette outline so you can see where YOU are
        for (px, py) in MASK_CELLS:
            x, y = self.GRID_X + (px + self.MX) * c, self.GRID_Y + (py + self.MT) * c
            for (dx, dy, a, b) in ((0, -1, (x, y), (x + c, y)), (0, 1, (x, y + c), (x + c, y + c)),
                                   (-1, 0, (x, y), (x, y + c)), (1, 0, (x + c, y), (x + c, y + c))):
                nx, ny = px + dx, py + dy
                if not (0 <= nx < CW and 0 <= ny < CH and MASK[ny][nx]):
                    pygame.draw.line(surf, (0, 0, 0), a, b, 5)
                    pygame.draw.line(surf, (255, 230, 60), a, b, 2)
        if self.hover:
            cell = self.cell_at(self.hover)
            if cell:
                hx, hy = self.GRID_X + (cell[0] + self.MX) * c, self.GRID_Y + (cell[1] + self.MT) * c
                b = self.brush if self.tool == "brush" else 1
                lo = -(b // 2)
                pygame.draw.rect(surf, (255, 230, 60), (hx + lo * c, hy + lo * c, c * b, c * b), 3)
        if not p.surf:
            self.text(surf, "You're not on a wall! Press TAB, walk to a wall and press E", self.GRID_X, self.GRID_Y - 30, (255, 150, 150), self.font_small)
            self.text(surf, "so you can see what's behind you.", self.GRID_X, self.GRID_Y + (CH + self.MT) * c + 6, (255, 150, 150), self.font_small)
        else:
            self.text(surf, "Right-click: grab wall colour.  Peek: edge = wall, middle = you", self.GRID_X, self.GRID_Y + (CH + self.MT) * c + 6, (200, 230, 255), self.font_small)
        # -- right side --
        rx = 530
        self.match_bar(surf, rx, 18, 720)
        box = pygame.Surface((720, 262), pygame.SRCALPHA)
        pygame.draw.rect(box, (24, 22, 40, 255), box.get_rect(), border_radius=18)
        surf.blit(box, (rx, 58))
        # colour wheel (+ how bright)
        h, sat, v = self.cur_hsv()
        cx, cy = self.WHEEL_C
        R = self.WHEEL_R
        pygame.draw.circle(surf, (12, 10, 22), (cx, cy), R + 8)
        surf.blit(self.wheel_picture(), (cx - R, cy - R))
        if v < 1.0:
            dim = pygame.Surface((R * 2 + 2, R * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(dim, (0, 0, 0, int((1 - v) * 255)), (R + 1, R + 1), R + 1)
            surf.blit(dim, (cx - R - 1, cy - R - 1))
        mx = cx + math.cos(h * math.tau) * sat * R
        my = cy - math.sin(h * math.tau) * sat * R
        pygame.draw.circle(surf, (0, 0, 0), (int(mx), int(my)), 11)
        pygame.draw.circle(surf, (255, 255, 255), (int(mx), int(my)), 9)
        pygame.draw.circle(surf, self.colour, (int(mx), int(my)), 5)
        # brightness slider
        sl = self.SLIDER
        top = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, sat, 1.0))
        for i in range(sl.h):
            k = 1 - i / sl.h
            pygame.draw.line(surf, (int(top[0] * k), int(top[1] * k), int(top[2] * k)), (sl.x, sl.y + i), (sl.right - 1, sl.y + i))
        pygame.draw.rect(surf, (12, 10, 22), sl.inflate(8, 8), 4, border_radius=12)
        ky = sl.y + int((1 - v) * sl.h)
        pygame.draw.rect(surf, (0, 0, 0), (sl.x - 9, ky - 8, sl.w + 18, 16), border_radius=8)
        pygame.draw.rect(surf, (255, 255, 255), (sl.x - 7, ky - 6, sl.w + 14, 12), border_radius=6)
        # big colour preview + colour code
        sw = pygame.Rect(830, 82, 146, 170)
        pygame.draw.rect(surf, shade_col(self.colour, 0.75), sw.move(0, 5), border_radius=14)
        pygame.draw.rect(surf, self.colour, sw, border_radius=14)
        pill = pygame.Rect(830, 264, 146, 34)
        pygame.draw.rect(surf, (12, 10, 22), pill, border_radius=17)
        pygame.draw.rect(surf, self.colour, (pill.x + 8, pill.y + 7, 20, 20), border_radius=5)
        self.text(surf, "#%02X%02X%02X" % self.colour, pill.x + 82, pill.y + 7, (255, 215, 90), self.font_small, center=True, shadow=False)
        # how you look from far away
        self.text(surf, "FROM FAR AWAY", 996, 66, (255, 220, 150), self.font_small)
        fx0, fy0, k = 996, 90, 5
        cols_n, rows_n = 48, 30
        start = -18
        for r in range(rows_n):
            row_from_bottom = rows_n - 1 - r
            for cc in range(cols_n):
                px = start + cc
                py = CH - 1 - row_from_bottom
                if 0 <= px < CW and 0 <= py < CH and MASK[py][px]:
                    col = p.skin[py][px]
                elif p.surf:
                    col = p.surf.texel(p.left_idx() + px, row_from_bottom)
                else:
                    col = (100, 100, 110)
                if p.surf:
                    col = shade_col(col, p.surf.shade)
                surf.fill(col, (fx0 + cc * k, fy0 + r * k, k, k))
        pygame.draw.rect(surf, (255, 255, 255), (fx0 - 2, fy0 - 2, cols_n * k + 4, rows_n * k + 4), 2)
        self.button(surf, (996, 256, 116, 40), "PEEK [G]", self.toggle_peek, self.peek)
        self.button(surf, (1120, 256, 116, 40), "UNDO [Z]", self.do_undo)
        # big tool buttons
        tools = [("Brush", "[B] paint pixels", (90, 110, 200), lambda: self.set_tool("brush"), self.tool == "brush"),
                 ("Pick", "[I] grab a colour", (60, 140, 230), lambda: self.set_tool("pick"), self.tool == "pick"),
                 ("Fill", "[F] fill an area", (80, 185, 80), lambda: self.set_tool("fill"), self.tool == "fill"),
                 ("Whole body", "[X] paint it all", (230, 150, 50), self.whole_body, False),
                 ("Reset", "back to start", (220, 70, 70), self.reset_skin, False)]
        for i, (title, sub, col, action, on) in enumerate(tools):
            self.big_button(surf, (rx + i * 146, 332, 136, 56), title, sub, col, action, on)
        # brush size slider
        bar = pygame.Surface((720, 48), pygame.SRCALPHA)
        pygame.draw.rect(bar, (24, 22, 40, 255), bar.get_rect(), border_radius=16)
        surf.blit(bar, (rx, 399))
        self.text(surf, "BRUSH SIZE", rx + 18, self.BRUSH_Y - 10, (255, 220, 150), self.font_small)
        x0, x1, by = self.BRUSH_X0, self.BRUSH_X1, self.BRUSH_Y
        kx = x0 + (x1 - x0) * (self.brush - 1) / (self.BRUSH_MAX - 1)
        pygame.draw.rect(surf, (12, 10, 22), (x0 - 4, by - 9, x1 - x0 + 8, 18), border_radius=9)
        pygame.draw.rect(surf, (230, 90, 90), (x0 - 4, by - 9, kx - x0 + 8, 18), border_radius=9)
        for i in range(self.BRUSH_MAX):
            tx = x0 + (x1 - x0) * i / (self.BRUSH_MAX - 1)
            pygame.draw.circle(surf, (255, 255, 255, 120), (int(tx), by), 2)
        pygame.draw.circle(surf, (0, 0, 0), (int(kx), by), 15)
        pygame.draw.circle(surf, (255, 255, 255), (int(kx), by), 13)
        self.text(surf, str(self.brush), int(kx), by - 9, (40, 40, 60), self.font_small, center=True, shadow=False)
        pygame.draw.circle(surf, (12, 10, 22), (1200, by), 20)
        pygame.draw.rect(surf, self.colour, (1200 - 3 * self.brush, by - 3 * self.brush, 6 * self.brush, 6 * self.brush))
        # palettes
        y = 482
        here = []
        if p.surf:
            for row in p.surf.grid:
                for col in row:
                    if col not in here:
                        here.append(col)
        room_cols = here + [col for col in self.room.colours if col not in here]
        self.text(surf, "WALL COLOURS (this wall first)", rx, y - 24, (255, 220, 150), self.font_small)
        per = 21
        for i, col in enumerate(room_cols[:per * 2]):
            r = pygame.Rect(rx + (i % per) * 34, y + (i // per) * 34, 30, 30)
            pygame.draw.rect(surf, col, r, border_radius=5)
            pygame.draw.rect(surf, (255, 255, 255) if col == self.colour else (20, 20, 30), r, 3 if col == self.colour else 1, border_radius=5)
            self.buttons.append((r, (lambda cc=col: setattr(self, "colour", cc))))
        y += 34 * ((min(len(room_cols), per * 2) + per - 1) // per) + 30
        self.text(surf, "PAINT BOX", rx, y - 24, (255, 220, 150), self.font_small)
        for i, col in enumerate(BASIC_COLOURS):
            r = pygame.Rect(rx + (i % per) * 34, y + (i // per) * 34, 30, 30)
            pygame.draw.rect(surf, col, r, border_radius=5)
            pygame.draw.rect(surf, (255, 255, 255) if col == self.colour else (20, 20, 30), r, 3 if col == self.colour else 1, border_radius=5)
            self.buttons.append((r, (lambda cc=col: setattr(self, "colour", cc))))
        self.text(surf, "TAB back to 3D" + ("      ENTER I'm ready!" if self.mode != 2 else "      Seeker comes when time's up!"), rx, H - 40, (230, 230, 255), self.font)


AO_H = 0.5          # the soft dark band at the bottom of walls is this tall


def wall_ao(y):
    return 0.72 + 0.28 * min(1.0, y / AO_H)


def shirt_for(body):
    return (255 - body[0] // 2, 255 - body[1] // 2, body[2] // 2 + 60)


def quad_t(eye, d, ox, oz, n, dirv, length, height):
    denom = d[0] * n[0] + d[2] * n[1]
    if denom > -1e-6:          # only hit the FRONT of a wall
        return None
    t = ((ox - eye[0]) * n[0] + (oz - eye[2]) * n[1]) / denom
    if t <= 0:
        return None
    hx, hy, hz = eye[0] + d[0] * t, eye[1] + d[1] * t, eye[2] + d[2] * t
    u = (hx - ox) * dirv[0] + (hz - oz) * dirv[1]
    if 0 <= u <= length and 0 <= hy <= height:
        return t
    return None


def norm3(v):
    ln = math.sqrt(v[0] ** 2 + v[1] ** 2 + v[2] ** 2) or 1
    return (v[0] / ln, v[1] / ln, v[2] / ln)


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def dot3(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


# =============================================================================================
# 3D drawing (PyOpenGL)
# =============================================================================================
class Renderer:
    def __init__(self):
        glEnable(GL_DEPTH_TEST)
        glDisable(GL_CULL_FACE)
        glAlphaFunc(GL_GREATER, 0.5)
        self.room = None
        self.room_list = None
        self.pattern_tex = []
        self.floor_tex = None
        self.flat_tex = {}
        self.quad = gluNewQuadric()
        gluQuadricNormals(self.quad, GLU_SMOOTH)
        self.overlay = pygame.Surface((W, H), pygame.SRCALPHA)
        self.overlay_tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, self.overlay_tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_LINEAR)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_LINEAR)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, W, H, 0, GL_RGBA, GL_UNSIGNED_BYTE, None)

    def grid_tex(self, grid, w, h, alpha=None, tex=None):
        data = bytearray()
        for r in range(h):          # row 0 of our grids is the BOTTOM - that's what OpenGL wants first
            for c in range(w):
                col = grid[r][c]
                data += bytes((col[0], col[1], col[2], 255 if alpha is None or alpha[r][c] else 0))
        if tex is None:
            tex = glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_REPEAT)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_REPEAT)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, w, h, 0, GL_RGBA, GL_UNSIGNED_BYTE, bytes(data))
        return tex

    def build_room(self, room):
        if self.pattern_tex:
            glDeleteTextures(self.pattern_tex + [self.floor_tex])
        if self.room_list:
            glDeleteLists(self.room_list, 1)
        self.room = room
        self.pattern_tex = [self.grid_tex(p, TEX, TEX) for p in room.patterns]
        self.floor_tex = self.grid_tex(room.floor, TEX, TEX)
        self.room_list = glGenLists(1)
        glNewList(self.room_list, GL_COMPILE)
        glDisable(GL_TEXTURE_2D)
        glColor3f(0.42, 0.45, 0.5)            # ground outside
        glBegin(GL_QUADS)
        for (x, z) in ((-60, -60), (80, -60), (80, 80), (-60, 80)):
            glVertex3f(x, -0.02, z)
        glEnd()
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.floor_tex)
        glColor3f(1, 1, 1)
        rep = TEX * 0.25
        glBegin(GL_QUADS)
        for (x, z) in ((0, 0), (RX, 0), (RX, RZ), (0, RZ)):
            glTexCoord2f(x / rep, z / rep)
            glVertex3f(x, 0, z)
        glEnd()
        for s in room.surfaces:
            glBindTexture(GL_TEXTURE_2D, self.pattern_tex[s.pattern])
            glColor3f(s.shade, s.shade, s.shade)
            ex, ez = s.point(s.length)
            su = s.length / (TEX * S)
            sv = s.height / (TEX * S)
            glBegin(GL_QUADS)
            for (y0, y1) in ((0, AO_H), (AO_H, s.height)):
                c0, c1 = s.shade * wall_ao(y0), s.shade * wall_ao(y1)
                glColor3f(c0, c0, c0)
                glTexCoord2f(0, y0 / (TEX * S)); glVertex3f(s.ox, y0, s.oz)
                glTexCoord2f(su, y0 / (TEX * S)); glVertex3f(ex, y0, ez)
                glColor3f(c1, c1, c1)
                glTexCoord2f(su, y1 / (TEX * S)); glVertex3f(ex, y1, ez)
                glTexCoord2f(0, y1 / (TEX * S)); glVertex3f(s.ox, y1, s.oz)
            glEnd()
        glDisable(GL_TEXTURE_2D)
        # soft shadows on the floor along every wall and box
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glBegin(GL_QUADS)
        for s in room.surfaces:
            ex, ez = s.point(s.length)
            w = 0.7
            glColor4f(0, 0, 0.05, 0.28)
            glVertex3f(s.ox, 0.006, s.oz); glVertex3f(ex, 0.006, ez)
            glColor4f(0, 0, 0.05, 0.0)
            glVertex3f(ex + s.n[0] * w, 0.006, ez + s.n[1] * w); glVertex3f(s.ox + s.n[0] * w, 0.006, s.oz + s.n[1] * w)
        glEnd()
        glDisable(GL_BLEND)
        _ = sv
        # box tops + a trim along the top of the room walls
        for i, (x0, z0, x1, z1, h) in enumerate(room.boxes):
            c = room.patterns[room.surfaces[14 + i * 4].pattern][0][0]
            glColor3f(c[0] / 255 * 0.75, c[1] / 255 * 0.75, c[2] / 255 * 0.75)
            glBegin(GL_QUADS)
            glVertex3f(x0, h, z0); glVertex3f(x1, h, z0); glVertex3f(x1, h, z1); glVertex3f(x0, h, z1)
            glEnd()
        glColor3f(0.25, 0.22, 0.3)
        glBegin(GL_QUADS)
        for (x0, z0, x1, z1) in ((-0.3, -0.3, RX + 0.3, 0), (-0.3, RZ, RX + 0.3, RZ + 0.3), (-0.3, 0, 0, RZ), (RX, 0, RX + 0.3, RZ)):
            glVertex3f(x0, WALL_H, z0); glVertex3f(x1, WALL_H, z0); glVertex3f(x1, WALL_H, z1); glVertex3f(x0, WALL_H, z1)
        glEnd()
        glEndList()

    def flatling_tex(self, f, puffy):
        """The Flatling's 3D picture: sharp round outline, your paint pixels inside.
        puffy=True (walking around) adds round shading + an outline; squished flat on a wall = plain paint."""
        key = (f.version, puffy)
        have = self.flat_tex.get(f.uid)
        if have and have[1] == key:
            return have[0]
        out = bytearray(HW * HH * 4)
        skin = f.skin
        i = 0
        for cell, sh in HI_LIST:
            if cell is not None:
                c = skin[cell[1]][cell[0]]
                if puffy:
                    out[i] = min(255, int(c[0] * sh)); out[i + 1] = min(255, int(c[1] * sh)); out[i + 2] = min(255, int(c[2] * sh))
                else:
                    out[i], out[i + 1], out[i + 2] = c
                out[i + 3] = 255
            i += 4
        tex = have[0] if have else glGenTextures(1)
        glBindTexture(GL_TEXTURE_2D, tex)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MIN_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_MAG_FILTER, GL_NEAREST)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_S, GL_CLAMP_TO_EDGE)
        glTexParameteri(GL_TEXTURE_2D, GL_TEXTURE_WRAP_T, GL_CLAMP_TO_EDGE)
        glTexImage2D(GL_TEXTURE_2D, 0, GL_RGBA, HW, HH, 0, GL_RGBA, GL_UNSIGNED_BYTE, bytes(out))
        self.flat_tex[f.uid] = (tex, key)
        return tex

    def draw_flatling(self, f, t):
        tex = self.flatling_tex(f, f.surf is None)
        (lx, lz), (dx, dz), (nx, nz) = f.corners()
        rx, rz = lx + dx * PW, lz + dz * PW
        lift = 0.0
        if not f.surf and f.moving:
            lift = abs(math.sin(f.walk_t * 12)) * 0.08
        sh = f.surf.shade if f.surf else 1.0
        glEnable(GL_TEXTURE_2D)
        glEnable(GL_ALPHA_TEST)
        glEnable(GL_POLYGON_OFFSET_FILL)
        glPolygonOffset(-2, -4)
        glBindTexture(GL_TEXTURE_2D, tex)
        glBegin(GL_QUADS)
        bands = ((0, AO_H), (AO_H, PH)) if f.surf else ((0, PH),)
        for (y0, y1) in bands:
            c0 = sh * (wall_ao(y0) if f.surf else 1.0)
            c1 = sh * (wall_ao(y1) if f.surf else 1.0)
            glColor3f(c0, c0, c0)
            glTexCoord2f(0, y0 / PH); glVertex3f(lx, lift + y0, lz)
            glTexCoord2f(1, y0 / PH); glVertex3f(rx, lift + y0, rz)
            glColor3f(c1, c1, c1)
            glTexCoord2f(1, y1 / PH); glVertex3f(rx, lift + y1, rz)
            glTexCoord2f(0, y1 / PH); glVertex3f(lx, lift + y1, lz)
        glEnd()
        glDisable(GL_POLYGON_OFFSET_FILL)
        glDisable(GL_ALPHA_TEST)
        glDisable(GL_TEXTURE_2D)
        if f.hint_t > 0 and int(t * 8) % 2:
            glColor3f(1, 1, 0.2)
            glLineWidth(4)
            glBegin(GL_LINE_LOOP)
            glVertex3f(lx + nx * 0.05, 0.02, lz + nz * 0.05); glVertex3f(rx + nx * 0.05, 0.02, rz + nz * 0.05)
            glVertex3f(rx + nx * 0.05, PH, rz + nz * 0.05); glVertex3f(lx + nx * 0.05, PH, lz + nz * 0.05)
            glEnd()
        if not f.surf:          # a soft shadow on the floor
            glEnable(GL_BLEND)
            glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
            glColor4f(0, 0, 0, 0.3)
            glBegin(GL_TRIANGLE_FAN)
            glVertex3f(f.x, 0.01, f.z)
            for i in range(17):
                a = i / 16 * math.tau
                glVertex3f(f.x + math.cos(a) * 0.55, 0.01, f.z + math.sin(a) * 0.3)
            glEnd()
            glDisable(GL_BLEND)

    def box(self, cx, y0, cz, w, h, d, yaw, col):
        glPushMatrix()
        glTranslatef(cx, y0, cz)
        glRotatef(-math.degrees(yaw), 0, 1, 0)
        x0, x1, z0, z1 = -w / 2, w / 2, -d / 2, d / 2
        faces = [((x0, 0, z0), (x1, 0, z0), (x1, h, z0), (x0, h, z0), 0.9),
                 ((x0, 0, z1), (x1, 0, z1), (x1, h, z1), (x0, h, z1), 0.75),
                 ((x0, 0, z0), (x0, 0, z1), (x0, h, z1), (x0, h, z0), 0.82),
                 ((x1, 0, z0), (x1, 0, z1), (x1, h, z1), (x1, h, z0), 0.82),
                 ((x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1), 1.0)]
        glBegin(GL_QUADS)
        for a, b, c, dd, sh in faces:
            glColor3f(col[0] * sh, col[1] * sh, col[2] * sh)
            glVertex3f(*a); glVertex3f(*b); glVertex3f(*c); glVertex3f(*dd)
        glEnd()
        glPopMatrix()

    def blob(self, x, y, z, sx, sy, sz, col):
        """A squashed ball (lit, so it looks round)."""
        glColor3f(*col)
        glPushMatrix()
        glTranslatef(x, y, z)
        glScalef(sx, sy, sz)
        gluSphere(self.quad, 1.0, 20, 14)
        glPopMatrix()

    def draw_snoop(self, s, game):
        bob = abs(math.sin(s.walk_t * 8)) * 0.06
        red = s.state == "chase"
        body = (0.55, 0.36, 0.88) if not red else (0.92, 0.3, 0.36)
        step = math.sin(s.walk_t * 8) * 0.14
        glEnable(GL_LIGHTING)
        glEnable(GL_LIGHT0)
        glEnable(GL_COLOR_MATERIAL)
        glEnable(GL_NORMALIZE)
        glColorMaterial(GL_FRONT_AND_BACK, GL_AMBIENT_AND_DIFFUSE)
        glLightfv(GL_LIGHT0, GL_POSITION, (0.4, 1.0, 0.6, 0.0))
        glLightfv(GL_LIGHT0, GL_DIFFUSE, (0.75, 0.75, 0.72, 1))
        glLightfv(GL_LIGHT0, GL_AMBIENT, (0.45, 0.45, 0.5, 1))
        glLightModelfv(GL_LIGHT_MODEL_AMBIENT, (0.1, 0.1, 0.1, 1))
        glMaterialfv(GL_FRONT_AND_BACK, GL_SPECULAR, (0.5, 0.5, 0.5, 1))
        glMaterialf(GL_FRONT_AND_BACK, GL_SHININESS, 30)
        glLightfv(GL_LIGHT0, GL_SPECULAR, (0.6, 0.6, 0.6, 1))
        glPushMatrix()
        glTranslatef(s.x, 0, s.z)
        glRotatef(-math.degrees(s.yaw), 0, 1, 0)        # now -z is the way Snoop is looking
        for side in (-1, 1):
            self.blob(0.2 * side, 0.12, step * side, 0.15, 0.1, 0.22, (0.28, 0.26, 0.38))       # feet
            self.blob(0.2 * side, 0.42, step * side * 0.5, 0.12, 0.32, 0.12, (0.36, 0.33, 0.48))  # legs
            self.blob(0.5 * side, 1.15 + bob, 0, 0.11, 0.36, 0.11, body)                          # arms
            self.blob(0.52 * side, 0.8 + bob, 0, 0.13, 0.13, 0.13, (0.95, 0.85, 0.6))             # hands
        self.blob(0, 1.15 + bob, 0, 0.45, 0.52, 0.36, body)                                        # tummy
        self.blob(0, 1.2 + bob, -0.28, 0.28, 0.3, 0.12, (0.78, 0.66, 0.95) if not red else (1, 0.6, 0.6))
        self.blob(0, 2.0 + bob, 0, 0.4, 0.38, 0.38, body)                                          # head
        self.blob(0, 2.05 + bob, -0.27, 0.24, 0.24, 0.16, (1, 1, 1))                               # the BIG eye
        self.blob(0, 2.05 + bob, -0.4, 0.1, 0.1, 0.06, (0.05, 0.05, 0.12) if not red else (0.9, 0, 0))
        self.blob(0.06, 2.1 + bob, -0.45, 0.03, 0.03, 0.02, (1, 1, 1))                            # shine
        self.blob(0, 2.55 + bob, 0, 0.03, 0.22, 0.03, (0.8, 0.8, 0.85))                            # antenna
        self.blob(0, 2.8 + bob, 0, 0.09, 0.09, 0.09, (1.0, 0.85, 0.2) if not s.seen else (1, 0.2, 0.2))
        glPopMatrix()
        glDisable(GL_LIGHTING)
        glDisable(GL_COLOR_MATERIAL)
        # Snoop's shadow + the looking cone on the floor
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glDepthMask(GL_FALSE)
        glColor4f(0, 0, 0, 0.3)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(s.x, 0.02, s.z)
        for i in range(17):
            a = i / 16 * math.tau
            glVertex3f(s.x + math.cos(a) * 0.6, 0.02, s.z + math.sin(a) * 0.6)
        glEnd()
        k = s.sus / 100
        glColor4f(1, 1 - 0.7 * k, 0.4 - 0.3 * k, 0.22)
        glBegin(GL_TRIANGLE_FAN)
        glVertex3f(s.x, 0.03, s.z)
        n = 24
        for i in range(n + 1):
            a = s.yaw - s.FOV / 2 + s.FOV * i / n
            glVertex3f(s.x + math.sin(a) * 6.0, 0.03, s.z - math.cos(a) * 6.0)
        glEnd()
        glDepthMask(GL_TRUE)
        glDisable(GL_BLEND)

    def draw(self, game):
        if self.room is not game.room:
            self.build_room(game.room)
            keep = {f.uid for f in game.hiders}
            old = [v[0] for k, v in self.flat_tex.items() if k not in keep]
            if old:
                glDeleteTextures(old)
            self.flat_tex = {k: v for k, v in self.flat_tex.items() if k in keep}
        sky = game.room.sky
        glClearColor(sky[0] / 255, sky[1] / 255, sky[2] / 255, 1)
        glClear(GL_COLOR_BUFFER_BIT | GL_DEPTH_BUFFER_BIT)
        if not game.ui_opaque():
            # sky: lighter at the top, a soft gradient
            glMatrixMode(GL_PROJECTION)
            glLoadIdentity()
            glOrtho(0, 1, 1, 0, -1, 1)
            glMatrixMode(GL_MODELVIEW)
            glLoadIdentity()
            glDisable(GL_DEPTH_TEST)
            top = [min(1.0, c / 255 * 0.75 + 0.3) for c in sky]
            low = [c / 255 * 0.92 for c in sky]
            glBegin(GL_QUADS)
            glColor3f(*top); glVertex2f(0, 0); glVertex2f(1, 0)
            glColor3f(*low); glVertex2f(1, 1); glVertex2f(0, 1)
            glEnd()
            glEnable(GL_DEPTH_TEST)
            glMatrixMode(GL_PROJECTION)
            glLoadIdentity()
            gluPerspective(FOV, W / H, 0.05, 200)
            glMatrixMode(GL_MODELVIEW)
            glLoadIdentity()
            eye, tgt = game.camera()
            gluLookAt(eye[0], eye[1], eye[2], tgt[0], tgt[1], tgt[2], 0, 1, 0)
            glEnable(GL_DEPTH_TEST)
            glCallList(self.room_list)
            for f in game.hiders:
                if game.state == "seek" and f.found:
                    continue
                if game.state == "menu":
                    continue
                self.draw_flatling(f, game.t)
            if game.snoop and game.state in ("snoop", "result") and not (game.state == "snoop" and game.snoop_cam):
                self.draw_snoop(game.snoop, game)
        # the 2D picture on top
        self.overlay.fill((0, 0, 0, 0))
        game.draw_ui(self.overlay)
        data = pygame.image.tostring(self.overlay, "RGBA", False)
        glMatrixMode(GL_PROJECTION)
        glLoadIdentity()
        glOrtho(0, W, H, 0, -1, 1)
        glMatrixMode(GL_MODELVIEW)
        glLoadIdentity()
        glDisable(GL_DEPTH_TEST)
        glEnable(GL_BLEND)
        glBlendFunc(GL_SRC_ALPHA, GL_ONE_MINUS_SRC_ALPHA)
        glEnable(GL_TEXTURE_2D)
        glBindTexture(GL_TEXTURE_2D, self.overlay_tex)
        glTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, W, H, GL_RGBA, GL_UNSIGNED_BYTE, data)
        glColor4f(1, 1, 1, 1)
        glBegin(GL_QUADS)
        glTexCoord2f(0, 0); glVertex2f(0, 0)
        glTexCoord2f(1, 0); glVertex2f(W, 0)
        glTexCoord2f(1, 1); glVertex2f(W, H)
        glTexCoord2f(0, 1); glVertex2f(0, H)
        glEnd()
        glDisable(GL_TEXTURE_2D)
        glDisable(GL_BLEND)
        glEnable(GL_DEPTH_TEST)


def read_inputs():
    keys = pygame.key.get_pressed()
    return {
        "forward": (1 if keys[pygame.K_w] or keys[pygame.K_UP] else 0) - (1 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0),
        "right": (1 if keys[pygame.K_d] or keys[pygame.K_RIGHT] else 0) - (1 if keys[pygame.K_a] or keys[pygame.K_LEFT] else 0),
        "run": bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT]),
    }


def open_window(hidden=False):
    flags = pygame.DOUBLEBUF | pygame.OPENGL | (pygame.HIDDEN if hidden else 0)
    try:                                           # smooth edges (4x multisampling), if this computer can do it
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 1)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 4)
        pygame.display.set_mode((W, H), flags)
    except pygame.error:
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLEBUFFERS, 0)
        pygame.display.gl_set_attribute(pygame.GL_MULTISAMPLESAMPLES, 0)
        pygame.display.set_mode((W, H), flags)


async def main():
    pygame.init()
    open_window()
    pygame.display.set_caption("Flatlings - Paint & Hide")
    clock = pygame.time.Clock()
    game = Game()
    ren = Renderer()
    grabbed = None
    while game.running:
        dt = min(clock.tick(FPS) / 1000.0, 0.05)
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                game.running = False
            elif e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE and game.state == "final":
                game.state = "menu"
            else:
                game.handle_event(e)
        want = game.want_mouse_grab()
        if want != grabbed:
            grabbed = want
            pygame.event.set_grab(want)
            pygame.mouse.set_visible(not want)
            pygame.mouse.get_rel()
        game.update(dt, read_inputs())
        ren.draw(game)
        pygame.display.flip()
        await asyncio.sleep(0)            # lets the browser pass on the mouse and keyboard
    pygame.quit()
    sys.exit()


asyncio.run(main())
