"""DOMINION: a top-down war for a continent, in one file.

Controls:
    Helicopter   WASD fly, mouse aim, click guns, SPACE or right click rockets
    Planes       the mouse steers, W / S speed, click guns or bombs, SPACE missile (fighter)
    Land troops  WASD drive, mouse aim, click to fire
    1 - 5        pick your next troop
    TAB          look at your other troops (SHIFT+TAB goes back), SPACE takes over
    P            pause or retreat (online: leave)

The sections, in order: maps, troops, battle rules and computer players, the
campaign, online battles, drawing, screens. To change the balance, start with
TYPES and GUNS (troops) and the numbers at the top of the battle section.

Run it on your computer from the project folder:
    .venv/bin/python games/site_games/dominion/main.py
"""
import asyncio
import math
import random
import sys
from collections import deque
from dataclasses import dataclass, field, replace

import pygame

WEB = sys.platform == "emscripten"
if not WEB:                       # the website puts these helpers next to the game; at home they are in games/shared
    from pathlib import Path
    sys.path.append(str(Path(__file__).resolve().parents[2] / "shared"))
try:
    import copper_net             # online play
except ImportError:
    copper_net = None
try:
    import copper_save            # saved campaigns
except ImportError:
    copper_save = None

VERSION = "1.0.0"                 # players online need the same version


# ---------------------------------------------------------------------------
# Maps: the continent, and the battlefield for each territory
# ---------------------------------------------------------------------------
CELL = 160          # battle areas are made of squares this big
TILE = 80           # mountains and lakes are made of squares this big

THEMES = {
    # name: (ground, ground 2, rock, rock top, water, share of water)
    "Plains": ((86, 128, 72), (80, 120, 68), (112, 108, 98), (142, 138, 126), (62, 112, 168), 0.35),
    "Forest": ((58, 100, 62), (52, 92, 57), (78, 92, 72), (102, 120, 92), (48, 96, 136), 0.35),
    "Desert": ((190, 164, 110), (182, 156, 102), (150, 112, 76), (184, 142, 98), (70, 140, 160), 0.1),
    "Volcanic": ((78, 68, 70), (71, 61, 64), (48, 42, 46), (84, 72, 76), (206, 86, 36), 0.4),
    "Coast": ((146, 160, 108), (138, 152, 101), (118, 114, 104), (150, 146, 134), (56, 128, 184), 0.75),
    "City": ((104, 108, 114), (98, 102, 108), (72, 78, 90), (112, 120, 136), (70, 104, 136), 0.12),
}


AREA_NAMES = ["Alpha", "Bravo", "Charlie", "Delta", "Echo", "Foxtrot", "Golf", "Hotel", "India", "Juliett", "Kilo", "Lima", "Mike",
              "November", "Oscar", "Papa", "Quebec", "Romeo", "Sierra", "Tango", "Uniform", "Victor", "Whiskey", "X-ray", "Yankee", "Zulu"]


def neighbours(cell):
    x, y = cell
    return ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1))


def biggest_piece(cells):
    """The largest connected group of cells."""
    left, best = set(cells), set()
    while left:
        start = left.pop()
        piece, todo = {start}, [start]
        while todo:
            for n in neighbours(todo.pop()):
                if n in left:
                    left.discard(n)
                    piece.add(n)
                    todo.append(n)
        best = max(best, piece, key=len)
    return best


def grow_regions(cells, count, rng):
    """Split connected cells into blocky regions of similar size. Returns {cell: region number}."""
    pool = sorted(cells)
    seeds = [rng.choice(pool)]
    while len(seeds) < count:                                  # spread the starting points out
        tries = [c for c in rng.sample(pool, min(24, len(pool))) if c not in seeds]
        seeds.append(max(tries, key=lambda c: min(abs(c[0] - s[0]) + abs(c[1] - s[1]) for s in seeds)))
    region = {s: i for i, s in enumerate(seeds)}
    size, growing = [1] * count, set(range(count))
    while growing:
        i = min(growing, key=lambda r: (size[r] + rng.random() * 3, r))
        edge = [n for c, r in region.items() if r == i for n in neighbours(c) if n in cells and n not in region]
        if not edge:
            growing.discard(i)
            continue
        edge = sorted(set(edge))                               # prefer cells that touch us more: chunky shapes
        cell = max(edge, key=lambda c: sum(region.get(n) == i for n in neighbours(c)) + rng.random() * 1.6)
        region[cell] = i
        size[i] += 1
    return region


def middle_cell(cells):
    x, y = sum(c[0] for c in cells) / len(cells), sum(c[1] for c in cells) / len(cells)
    return min(sorted(cells), key=lambda c: (c[0] - x) ** 2 + (c[1] - y) ** 2)


class BattleMap:
    """Areas 0 and 1 are the two headquarters. The rest can be captured."""

    def __init__(self, seed, cols, rows, count, theme):
        rng = random.Random(seed)
        self.cols, self.rows, self.theme = cols, rows, theme
        self.width, self.height = cols * CELL, rows * CELL
        top = rows // 2 - 1
        hq = [{(x, y) for x in (0, 1) for y in range(top, top + 3)}, {(cols - 1 - x, y) for x in (0, 1) for y in range(top, top + 3)}]
        free = {(x, y) for x in range(cols) for y in range(rows)} - hq[0] - hq[1]
        region = grow_regions(biggest_piece(free), count, rng)
        self.areas = hq + [{c for c, r in region.items() if r == i} for i in range(count)]
        self.area_of = {c: i for i, cells in enumerate(self.areas) for c in cells}
        self.centers = [((c[0] + 0.5) * CELL, (c[1] + 0.5) * CELL) for c in map(middle_cell, self.areas)]
        # edges between areas, for drawing: (area, other area, start, end)
        self.edges = []
        for (x, y), i in self.area_of.items():
            for (nx, ny), a, b in (((x + 1, y), (x + 1, y), (x + 1, y + 1)), ((x, y + 1), (x, y + 1), (x + 1, y + 1))):
                other = self.area_of.get((nx, ny))
                if other is not None and other != i:
                    self.edges.append((i, other, (a[0] * CELL, a[1] * CELL), (b[0] * CELL, b[1] * CELL)))
        self.rate_areas()
        self.blocks = {}                                       # tile: "rock" or "water"
        self.flows = {}
        self.place_blocks(rng, THEMES[theme][5])

    def rate_areas(self):
        """Name the areas from west to east, and give the central, well-connected ones a higher value (1 to 3)."""
        count = len(self.areas) - 2
        order = sorted(range(2, count + 2), key=lambda i: self.centers[i])
        self.names = ["HQ", "Enemy HQ"] + [""] * count
        for name, i in zip(AREA_NAMES, order):
            self.names[i] = name
        touching = [set() for _ in self.areas]
        for i, j, _, _ in self.edges:
            touching[i].add(j)
            touching[j].add(i)

        def importance(i):
            x, y = self.centers[i]
            return len(touching[i]) - 5 * abs(x / self.width - 0.5) - 2 * abs(y / self.height - 0.5)
        best = sorted(range(2, count + 2), key=importance, reverse=True)
        self.values = [0, 0] + [1] * count
        for place, i in enumerate(best):
            self.values[i] = 3 if place < round(count * 0.2) else 2 if place < round(count * 0.5) else 1

    def place_blocks(self, rng, water):
        w, h = self.cols * 2, self.rows * 2
        keep = {(int(x // TILE) + dx, int(y // TILE) + dy) for x, y in self.centers for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        for i in (0, 1):
            keep |= {(x * 2 + dx, y * 2 + dy) for x, y in self.areas[i] for dx in range(-1, 3) for dy in range(-1, 3)}
        for _ in range(int(w * h / 34)):
            kind = "water" if rng.random() < water else "rock"
            blob = {(rng.randrange(w), rng.randrange(h))}
            for _ in range(rng.randint(2, 9 if kind == "water" else 5)):
                blob.add(rng.choice(neighbours(rng.choice(sorted(blob)))))
            blob = {t for t in blob if t not in keep and 0 <= t[0] < w and 0 <= t[1] < h and t not in self.blocks}
            self.blocks.update(dict.fromkeys(blob, kind))
            self.flows = {}
            if any(tuple(int(v // TILE) for v in c) not in self.flow(0) for c in self.centers):
                for t in blob:                                 # this would wall an area off: take it away again
                    del self.blocks[t]
        self.flows = {}

    def flow(self, area):
        """How many tiles ground troops must drive from anywhere to an area's middle: {tile: steps}."""
        if area not in self.flows:
            start = tuple(int(v // TILE) for v in self.centers[area])
            steps, todo = {start: 0}, deque([start])
            while todo:
                t = todo.popleft()
                for n in neighbours(t):
                    if n not in steps and n not in self.blocks and 0 <= n[0] < self.cols * 2 and 0 <= n[1] < self.rows * 2:
                        steps[n] = steps[t] + 1
                        todo.append(n)
            self.flows[area] = steps
        return self.flows[area]

    def area_at(self, x, y):
        return self.area_of.get((int(x // CELL), int(y // CELL)))

    def block_at(self, x, y):
        return self.blocks.get((int(x // TILE), int(y // TILE)))

# ---------------------------------------------------------------------------
# Troops and guns. Change numbers here to rebalance the game.
# ---------------------------------------------------------------------------
@dataclass(frozen=True)
class UnitType:
    key: str
    name: str
    kind: str                # "air" (planes), "low" (helicopters) or "ground"
    plane: bool              # planes always fly forward and steer; the others can stop
    hp: int
    speed: float
    turn: float              # how fast it turns (the turret, for a tank), in radians per frame
    damage: float
    delay: int               # frames between shots
    shot_speed: float
    reach: int               # how far it shoots
    cost: int                # recruit points
    capture: float           # how fast it takes an area
    size: int
    good: str                # shown to the player
    controls: str
    versus: dict = field(default_factory=dict)      # damage multiplier against a troop ("tank") or a kind ("ground")
    splash: int = 0
    special: str = ""        # what right click / SPACE does
    special_delay: int = 0


TYPES = {t.key: t for t in (
    UnitType("heli", "Helicopter", "low", False, 280, 4.2, 0.16, 9, 10, 14, 540, 2, 1.0, 22,
             "All-rounder that can hover to capture", "WASD fly, mouse aim, click guns, SPACE rockets",
             {"air": 0.8, "low": 1.0, "ground": 0.9}, 0, "rockets", 210),
    UnitType("fighter", "Fighter", "air", True, 210, 7.4, 0.07, 9, 7, 19, 600, 2, 0.75, 20,
             "Fast, deadly to aircraft, weak against ground", "Mouse steers, W / S speed, click guns, SPACE missile",
             {"air": 1.2, "low": 1.0, "ground": 0.35}, 0, "missile", 240),
    UnitType("bomber", "Bomber", "air", True, 520, 4.9, 0.026, 85, 24, 0, 300, 5, 0.75, 32,
             "Flattens ground troops, but needs an escort", "Mouse steers, W / S speed, click bombs",
             {"air": 0.0, "low": 0.45, "ground": 1.4, "flak": 1.85}, 105),
    # On Easy, a direct hit with your shell takes 75% of a fighter's health: 100 x 1.85 x DAMAGE x 1.7 = 157 of 210
    # Two of them destroy a helicopter: 100 x 1.7 x DAMAGE x 1.7 = 144 of 280
    UnitType("tank", "Tank", "ground", False, 760, 2.7, 0.028, 100, 135, 14, 560, 4, 0.8, 24,
             "Very tough, with one big slow shell", "WASD drive, mouse aim, click cannon",
             {"fighter": 1.85, "flak": 1.95, "bomber": 0.3, "low": 1.7, "tank": 0.95}, 55),
    UnitType("flak", "Flak Truck", "ground", False, 330, 2.9, 0.07, 7, 5, 17, 600, 2, 0.8, 21,
             "Shreds planes and helicopters", "WASD drive, mouse aim, click flak",
             {"air": 1.4, "low": 1.1, "ground": 0.3}),
)}
ORDER = list(TYPES)


@dataclass(frozen=True)
class Gun:
    name: str
    note: str                # shown to the player
    price: int               # recruit points to unlock it
    changes: dict            # which numbers of the troop type it replaces


GUNS = {
    "heli": (
        Gun("Standard gun", "Good at everything", 0, {}),
        Gun("Rapid gun", "Fast and strong, short range", 10, {"damage": 5.8, "delay": 5, "reach": 360}),
        Gun("Heavy gun", "Slow, better against land", 14, {"damage": 27, "delay": 30, "versus": {"air": 0.6, "low": 0.8, "ground": 1.3}}),
    ),
    "fighter": (
        Gun("Twin guns", "Steady stream of bullets", 0, {}),
        Gun("Cannon", "Slow, but every hit hurts", 10, {"damage": 31, "delay": 23, "shot_speed": 18}),
        Gun("Long-range gun", "Shoots further, a bit weaker", 14, {"damage": 7.6, "reach": 800, "shot_speed": 23}),
    ),
    "bomber": (
        Gun("Standard bombs", "Good against all land troops", 0, {}),
        Gun("Cluster bombs", "Wide blast, weaker", 12, {"damage": 58, "splash": 165}),
        Gun("Heavy bomb", "Slow to reload, made for tanks", 16, {"damage": 150, "delay": 50, "versus": {"air": 0.0, "low": 0.45, "ground": 1.1, "tank": 2.0}}),
    ),
    "tank": (
        Gun("Cannon", "One big shell", 0, {}),
        Gun("Long barrel", "Faster shell, further, slower reload", 12, {"reach": 740, "shot_speed": 19, "delay": 165}),
        Gun("Quick loader", "Weaker shells, twice as often", 16, {"damage": 53, "delay": 67}),
    ),
    "flak": (
        Gun("Flak gun", "Fast stream of shells", 0, {}),
        Gun("Burst shells", "Shells explode with a small blast", 10, {"damage": 13, "delay": 11, "splash": 50}),
        Gun("Long-range gun", "Reaches much further, fires slower", 14, {"damage": 9, "delay": 8, "reach": 800, "shot_speed": 21}),
    ),
}


def armed(kind, gun=0, health=0.0):
    """The troop type with one of its guns fitted, and a share of extra health."""
    t = TYPES[kind]
    return replace(t, **GUNS[kind][gun].changes, hp=round(t.hp * (1 + health)))


RANKS = (0, 2, 4, 7)              # battles a troop must survive for each rank
RANK_BONUS = (0.0, 0.03, 0.06, 0.10)    # extra health and damage at each rank
CALLSIGNS = """Abel Ada Amber Anvil Archer Ash Atlas Badger Basil Bear Birdie Bishop Blaze Bolt Bram Briar Buck Cass Cedar Cinder Clover Cobalt Comet
Copper Cricket Crow Dagger Dash Delia Dixie Dune Duke Echo Eddy Ember Falcon Fern Finch Flint Fox Frost Gale Ghost Ginger Goose Grit Hatch Hawk Hazel
Heron Hollis Hopper Hunter Iris Ivy Jade Jasper Jinx Juno Kestrel King Kit Lark Ledger Lennox Lotus Lucky Lynx Maple Marlow Merlin Mint Moose Moss
Nettle Nova Oak Olive Onyx Opal Otter Pepper Phoenix Piper Pixel Quill Radar Raven Reed Ridge Ripley River Robin Rook Rusty Sable Sage Scout Shadow
Slate Smokey Sparrow Spike Sprocket Storm Swift Tango Teddy Thistle Thorn Tully Turbo Viper Walnut Willow Wolf Wren Yarrow Ziggy Zephyr""".split()


class Soldier:
    """One troop with a name. It gets better by surviving battles, and is gone for good when destroyed."""

    def __init__(self, name, battles=0, kills=0):
        self.name, self.battles, self.kills = name, battles, kills

    @property
    def rank(self):
        return sum(self.battles >= n for n in RANKS) - 1

    def train(self, t):
        """The troop type with what this soldier has learned."""
        more = 1 + RANK_BONUS[self.rank]
        return t if more == 1 else replace(t, hp=round(t.hp * more), damage=t.damage * more)


def against(versus, target):
    """Damage multiplier against a troop type."""
    return versus.get(target.key, versus.get(target.kind, 1))


def total(troops):
    return sum(troops.values())

# ---------------------------------------------------------------------------
# One battle: rules, troops and computer players. No drawing here, so it can be tested without a window.
# ---------------------------------------------------------------------------
BLUE, RED = 0, 1                  # in the campaign you are always blue
DAMAGE = 0.5                      # makes all fights longer or shorter
YOUR_DAMAGE = 1.4                 # you hit harder than the computer players (the difficulty changes this, see campaign.py)
GOAL = 1200                       # domination points that win a battle
POINTS = 14.0                     # points a second for holding everything at full strength
CAPTURE_TIME = 170                # frames for one normal troop to empty or fill an area
HOLD_TIMES = (0, 20 * 60, 50 * 60)     # how long an area must be held for strength 1, 2 and 3
REPAIR = (0, 0.2, 0.3, 0.4)       # health a frame in a supply point, by the value of the area
REPAIR_PAUSE = 180                # frames without repairs in a supply point after being hit
TURRET = (0, 6, 9, 12)            # turret damage, by the value of the area
HQ_REPAIR, HQ_TURRET, HQ_REACH = 0.35, 12, 540
RESPAWN = 420
SWEEP_TIME = 600                  # hold every area this many frames and you win
LAST_RUN = 0.22                   # a bomber that is nearly there finishes its run above this share of its health
FEAR = 350                        # and to stay away from each enemy near a repair area
HQ_PULL = 150                     # how much further a hurt troop travels to reach the headquarters and its turrets
ESCORT_WAIT = 540                 # frames a bomber waits for company before it attacks alone
BOMBER_HOLD = 1200                # frames at the start of a battle in which computer bombers stay near their headquarters
ESCORTS = 2                       # fighters for every bomber, when there are enough
WING = (80, 170)                  # where an escort flies: ahead of the bomber, and out to its side
ACE_HEALTH, ACE_DAMAGE = 1.3, 1.15
BONUSES = [                       # (share of the map held, name)
    (0.35, "Morale: +15% damage"),
    (0.50, "Supply lines: slow repairs"),
    (0.65, "Momentum: +12% speed"),
    (0.80, "Air bridge: faster respawns"),
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def turn_to(a, want, most):
    return a + clamp((want - a + math.pi) % math.tau - math.pi, -most, most)


class Seat:
    """A person's place in a battle. unit is the troop they fly now, wait the frames until they may pick another."""

    def __init__(self, side):
        self.side, self.unit, self.wait = side, None, 0
        self.away = False                       # the computer flies their troop, for example while they look at another one


class Area:
    def __init__(self, number, center, owner=None, name="", value=1):
        self.number, self.center, self.owner = number, center, owner
        self.name, self.value = name, value       # value: 1 to 3, how much the area is worth
        self.control = 0.0 if owner is None else (1.0 if owner == BLUE else -1.0)     # 1 = blue, -1 = red
        self.held = 0             # frames held in a row
        self.contested = False
        self.cooldown = 0

    @property
    def strength(self):
        return 0 if self.owner is None else sum(self.held >= t for t in HOLD_TIMES)


class Unit:
    def __init__(self, type_, side, x, y, player=0, skill=1.0):
        self.type, self.side, self.x, self.y, self.player, self.skill = type_, side, x, y, player, skill
        self.hp = self.type.hp
        self.heading = self.aim = 0.0 if side == BLUE else math.pi
        self.vx = self.vy = 0.0           # player: the number of the person flying it, 0 for the computer
        self.uid = 0
        self.speed = self.type.speed * 0.8 if self.type.plane else 0.0
        self.cooldown = self.special = self.tail = self.flash = 0
        self.shield = 150
        self.alive = True
        self.kills = 0
        # computer player
        self.job = None
        self.target = None
        self.spot = (x, y)
        self.think = random.randint(0, 20)
        self.side_step = random.choice((-1, 1))
        self.resting = False      # flying or driving off for repairs
        self.nerve = random.uniform(0.2, 0.36) + (0.06 if type_.kind == "ground" else 0)     # retreats below this share of its health
        self.home = None          # where it goes for repairs
        self.hide = (x, y)        # where it keeps out of trouble there
        self.guard = None         # the bomber this fighter escorts
        self.wing = 1             # on which side of it: -1 left, 1 right
        self.cover = None         # (hurt friend, enemy): it stands between them
        self.claim = None         # an empty area a plane takes while there is nobody to fight
        self.claim_spot = (x, y)
        self.hit = 0              # frames until repairs work again
        self.soldier = None       # who this is, for your own troops and enemy aces
        self.patience = ESCORT_WAIT

    def far(self, x, y):
        return math.hypot(x - self.x, y - self.y)


class Shot:
    def __init__(self, owner, x, y, angle, damage, speed, reach, splash=0, versus=None, homing=None):
        self.owner, self.x, self.y, self.angle, self.damage, self.speed = owner, x, y, angle, damage, speed
        self.left, self.splash, self.versus, self.homing = reach / speed, splash, versus or {}, homing
        self.alive = True


class Bomb:
    def __init__(self, owner, x, y, vx, vy):
        self.owner, self.x, self.y, self.vx, self.vy, self.fall = owner, x, y, vx, vy, 32


class Battle:
    def __init__(self, map_, blue, red, skill=0.8, field=6, human=True, seats=None, seed=None, types=None, extra=0, respawn=RESPAWN, defending=False,
                 foe_types=None, your_damage=YOUR_DAMAGE, crews=None, ace=None, forts=0):
        """seats: who plays, {player number: side}; without it, you are player 1 on the blue side, unless human is False.
        types: your troops with their guns fitted. extra: more of your troops at once. defending: you start with the nearest areas.
        crews: your soldiers by type. ace: (type, soldier), a special enemy. forts: how many areas start as enemy turrets."""
        if seed is not None:
            random.seed(seed)
        self.map, self.skill, self.field = map_, skill, field
        self.seats = {pid: Seat(side) for pid, side in (seats if seats is not None else {1: BLUE} if human else {}).items()}
        self.mine, self.last_uid = 1, 0         # which seat is yours
        self.reserves = [dict.fromkeys(ORDER, 0) | blue, dict.fromkeys(ORDER, 0) | red]
        self.lost = [dict.fromkeys(ORDER, 0), dict.fromkeys(ORDER, 0)]
        self.areas = [Area(i, c, {0: BLUE, 1: RED}.get(i), map_.names[i], map_.values[i]) for i, c in enumerate(map_.centers)]
        self.points = [0.0, 0.0]
        self.units, self.shots, self.bombs = [], [], []
        self.booms, self.feed = [], []          # [x, y, age, size], [text, side, frames left, event]
        self.types = [types or TYPES, foe_types or TYPES]
        self.your_damage = your_damage
        self.crews = {k: list(v) for k, v in (crews or {}).items()}      # who is still in reserve
        self.fought, self.fallen = [], []       # your soldiers who took part, and who were destroyed: (type, soldier, by whom)
        self.ace, self.ace_down = ace, False
        self.respawn_time = [respawn, RESPAWN]
        self.sweep = 0                          # frames one side has held every area
        self.waiting = [[], []]                 # respawn timers of the computer's troops
        self.tick, self.winner, self.why = 0, None, ""
        for side in (BLUE, RED):
            for _ in range(field + (extra if side == BLUE else 0) - sum(seat.side == side for seat in self.seats.values())):
                self.waiting[side].append(random.randint(0, 60))
        if defending:
            for a in sorted(self.capturable(), key=lambda a: math.dist(a.center, map_.centers[BLUE]))[:max(2, len(self.capturable()) // 3)]:
                a.owner, a.control = BLUE, 1.0
        elif forts:
            for a in sorted(self.capturable(), key=lambda a: math.dist(a.center, map_.centers[RED]) - 150 * a.value)[:forts]:
                a.owner, a.control, a.held = RED, -1.0, HOLD_TIMES[2]

    @property
    def me(self):
        """The troop you are flying, or None."""
        seat = self.seats.get(self.mine)
        return seat.unit if seat else None

    @property
    def my_side(self):
        seat = self.seats.get(self.mine)
        return seat.side if seat else BLUE

    @property
    def me_wait(self):
        seat = self.seats.get(self.mine)
        return seat.wait if seat else 0

    # ---- troops ----
    def capturable(self):
        return self.areas[2:]

    def share(self, side):
        """How much of the map's strategic value a side holds, from 0 to 1."""
        return sum(a.value for a in self.capturable() if a.owner == side) / sum(a.value for a in self.capturable())

    def bonuses(self, side):
        share = self.share(side)
        return [share >= need for need, _ in BONUSES]

    def troops_left(self, side):
        return total(self.reserves[side]) + sum(u.side == side for u in self.units)

    def say(self, text, side=None, event=None):
        """event: the same news in numbers, for online play."""
        self.feed = self.feed[-4:] + [[text, side, 300, event]]

    def spawn(self, side, kind, player=0):
        if self.reserves[side][kind] <= 0:
            return None
        self.reserves[side][kind] -= 1
        x, y = self.areas[side].center
        soldier, t, skill = None, self.types[side][kind], self.skill if side == RED else 0.85
        if side == BLUE and self.crews.get(kind):
            soldier = self.crews[kind].pop(0)
            t = soldier.train(t)
            self.fought.append(soldier)
        elif side == RED and self.ace and self.ace[0] == kind and random.random() < 2 / (self.reserves[RED][kind] + 1):
            soldier, self.ace, skill = self.ace[1], None, 1.0
            t = replace(t, hp=round(t.hp * ACE_HEALTH), damage=t.damage * ACE_DAMAGE)
            self.say(f"Enemy ace {soldier.name} is here, in a {t.name}!", RED)
        u = Unit(t, side, x + random.uniform(-110, 110), y + random.uniform(-170, 170), player, 1.0 if player else skill)
        u.soldier = soldier
        self.last_uid = u.uid = self.last_uid % 9999 + 1
        self.units.append(u)
        return u

    def pick(self, kind, pid=None):
        """A player chooses their next troop."""
        pid = pid or self.mine
        seat = self.seats.get(pid)
        if seat and seat.unit is None and seat.wait <= 0:
            seat.unit = self.spawn(seat.side, kind, pid)

    def take_over(self, u, pid=None):
        """A player steps into a troop that is already fighting. The computer gets their old one."""
        pid = pid or self.mine
        seat = self.seats[pid]
        if u.player or not u.alive or u.side != seat.side:
            return
        if seat.unit is not None:
            self.release(seat.unit)
        else:                                                  # their own place on the field is free now
            self.waiting[seat.side].append(self.respawn_time[seat.side])
        u.player, u.skill, u.guard, u.resting = pid, 1.0, None, False
        seat.unit, seat.wait = u, 0

    def release(self, u):
        """The computer flies this troop from now on."""
        u.player, u.skill = 0, self.skill if u.side == RED else 0.85

    def leave(self, pid):
        """A player is gone for good."""
        seat = self.seats.pop(pid, None)
        if seat is None:
            return
        if seat.unit is not None:
            self.release(seat.unit)
        else:
            self.waiting[seat.side].append(self.respawn_time[seat.side])
        self.say("A player left. The computer takes over.", seat.side, (2, pid, 0, 0, 0))

    def choose_troop(self, side):
        """The computer sends what helps against the enemies on the field."""
        foes = [u.type for u in self.units if u.side != side]
        out = [u.type.key for u in self.units if u.side == side]

        def value(k):
            t = self.types[side][k]
            answer = sum(against(t.versus, f) for f in foes) / (len(foes) or 1)
            return answer + 0.35 * t.capture - 0.45 * out.count(k) + 0.12 * self.reserves[side][k] + random.random() * 0.6
        have = [k for k in ORDER if self.reserves[side][k] > 0]
        return max(have, key=value) if have else None

    @staticmethod
    def title(u):
        return f"{u.type.name} {u.soldier.name}" if getattr(u, "soldier", None) else u.type.name

    def respawn(self):
        for side in (BLUE, RED):
            pace = 1.6 if self.bonuses(side)[3] else 1
            keep = sum(seat.side == side and seat.unit is None for seat in self.seats.values())      # leave troops for people
            for i, t in enumerate(self.waiting[side]):
                self.waiting[side][i] = t - pace
            if self.waiting[side] and min(self.waiting[side]) <= 0 and total(self.reserves[side]) > keep:
                self.waiting[side].remove(min(self.waiting[side]))
                self.spawn(side, self.choose_troop(side))
        for seat in self.seats.values():
            if seat.unit is None and seat.wait > 0:
                seat.wait -= 1.6 if self.bonuses(seat.side)[3] else 1

    def hurt(self, u, amount, by):
        if not u.alive or u.shield > 0 or amount <= 0:
            return
        if getattr(by, "player", 0):
            amount *= self.your_damage
        if by is not None and self.bonuses(by.side)[0]:
            amount *= 1.15
        u.hp -= amount * DAMAGE
        u.flash, u.hit = 4, REPAIR_PAUSE
        if u.hp > 0:
            return
        u.alive = False
        self.lost[u.side][u.type.key] += 1
        self.booms.append([u.x, u.y, 0, 60 + u.type.size])
        who = "You" if by is self.me and by is not None else self.title(by) if by else "A turret"
        if by is not None:
            by.kills += 1
            if getattr(by, "soldier", None):
                by.soldier.kills += 1
        self.say(f"{who} destroyed {('you, ' if u is self.me else '') + self.title(u)}", 1 - u.side,
                 (0, getattr(by, "player", 0), ORDER.index(by.type.key) if by is not None and by.type.key in TYPES else 9, u.player, ORDER.index(u.type.key)))
        if u.soldier is not None and u.side == BLUE:
            self.fallen.append((u.type.key, u.soldier, who))
        elif u.soldier is not None:
            self.ace_down = True
        if u.player in self.seats:
            seat = self.seats[u.player]
            seat.unit, seat.wait = None, 150
        else:
            self.waiting[u.side].append(self.respawn_time[u.side])

    def blast(self, x, y, size, damage, versus, by, side, skip=None):
        self.booms.append([x, y, 0, size])
        for u in self.units:
            if u is not skip and u.side != side and u.alive and u.far(x, y) < size + u.type.size * 0.5:
                self.hurt(u, damage * against(versus, u.type) * (1 - 0.5 * u.far(x, y) / (size + 20)), by)

    # ---- moving and shooting ----
    def move(self, u, mx, my, throttle=0.0):
        """mx, my: where to go. Planes steer that way and use throttle (-1 to 1) for speed."""
        t = u.type
        top = t.speed * (1.12 if self.bonuses(u.side)[2] else 1)
        if t.plane:
            if mx or my:
                u.heading = turn_to(u.heading, math.atan2(my, mx), t.turn)
            u.speed += clamp(top * (0.8 + 0.25 * throttle) - u.speed, -0.08, 0.08)
            u.vx, u.vy = math.cos(u.heading) * u.speed, math.sin(u.heading) * u.speed
        else:
            length = math.hypot(mx, my)
            if length:
                mx, my = mx / length, my / length
            ease = 0.09 if t.kind == "low" else 0.16
            u.vx += (mx * top - u.vx) * ease
            u.vy += (my * top - u.vy) * ease
            if t.kind == "low":
                u.heading = turn_to(u.heading, u.aim, t.turn)
            elif length:
                u.heading = turn_to(u.heading, math.atan2(u.vy, u.vx), 0.1)
        if t.kind == "ground":                                 # rock and water stop ground troops, one direction at a time
            r = t.size * 0.8
            if not any(self.map.block_at(u.x + u.vx + math.copysign(r, u.vx), u.y + o) for o in (-r * 0.7, r * 0.7)):
                u.x += u.vx
            if not any(self.map.block_at(u.x + o, u.y + u.vy + math.copysign(r, u.vy)) for o in (-r * 0.7, r * 0.7)):
                u.y += u.vy
        else:
            u.x += u.vx
            u.y += u.vy
        edge = t.size
        if t.plane and not (edge < u.x < self.map.width - edge and edge < u.y < self.map.height - edge):
            u.heading = turn_to(u.heading, math.atan2(self.map.height / 2 - u.y, self.map.width / 2 - u.x), 0.14)
        u.x, u.y = clamp(u.x, edge, self.map.width - edge), clamp(u.y, edge, self.map.height - edge)

    def fire(self, u):
        if u.cooldown > 0:
            return
        t = u.type
        u.cooldown = t.delay * (1 if u.player else 1.75 - 0.6 * u.skill)
        if t.key == "bomber":
            self.bombs.append(Bomb(u, u.x, u.y, u.vx * 0.5, u.vy * 0.5))
            return
        aim = u.heading if t.plane else u.aim
        if not u.player:
            aim += random.uniform(-0.13, 0.13) * (1.4 - u.skill)
            if t.key == "tank" and u.target is not None and u.target.type.plane:
                aim += random.uniform(-0.12, 0.12)             # planes are hard to hit with one big shell
        guns = (-9, 9) if t.key == "fighter" else (0,)
        if t.key == "flak":
            aim += random.uniform(-0.05, 0.05)
        for off in guns:
            x = u.x + math.cos(aim) * t.size - math.sin(aim) * off
            y = u.y + math.sin(aim) * t.size + math.cos(aim) * off
            self.shots.append(Shot(u, x, y, aim, t.damage / len(guns) * (1.35 if len(guns) > 1 else 1), t.shot_speed, t.reach, t.splash, t.versus))

    def fire_special(self, u):
        t = u.type
        if not t.special or u.special > 0:
            return
        aim = u.heading if t.plane else u.aim
        foes = [f for f in self.units if f.side != u.side and u.far(f.x, f.y) < 760]
        if t.special == "missile":
            foes = [f for f in foes if f.type.kind != "ground" and abs((math.atan2(f.y - u.y, f.x - u.x) - aim + math.pi) % math.tau - math.pi) < 0.8]
            if not foes:
                return
            mark = min(foes, key=lambda f: u.far(f.x, f.y))
            self.shots.append(Shot(u, u.x, u.y, aim, 55, 10, 1100, 0, {}, mark))
        else:
            for off in (-0.07, 0.07):
                self.shots.append(Shot(u, u.x, u.y, aim + off, 34, 11, 620, 60, {"air": 0.3, "low": 0.7, "ground": 1.5}))
        u.special = t.special_delay * (1 if u.player else 1.5)

    def update_shots(self):
        for s in self.shots:
            if s.homing is not None and s.homing.alive:
                s.angle = turn_to(s.angle, math.atan2(s.homing.y - s.y, s.homing.x - s.x), 0.06)
            s.x += math.cos(s.angle) * s.speed
            s.y += math.sin(s.angle) * s.speed
            s.left -= 1
            hit = None
            for u in self.units:
                if u.side != s.owner.side and u.alive and abs(u.x - s.x) < u.type.size and abs(u.y - s.y) < u.type.size and against(s.versus, u.type) > 0:
                    hit = u
                    break
            wall = s.owner.type.kind == "ground" and self.map.block_at(s.x, s.y) == "rock"
            if hit or wall or s.left <= 0:
                s.alive = False
                if hit:
                    self.hurt(hit, s.damage * against(s.versus, hit.type), s.owner)
                if s.splash:                                   # near misses do half as much as a direct hit
                    self.blast(s.x, s.y, s.splash, s.damage * 0.5, s.versus, s.owner, s.owner.side, hit)
        self.shots = [s for s in self.shots if s.alive]
        for b in self.bombs:
            b.x += b.vx
            b.y += b.vy
            b.fall -= 1
            if b.fall <= 0:
                t = b.owner.type
                self.blast(b.x, b.y, t.splash, t.damage, t.versus, b.owner, b.owner.side)
        self.bombs = [b for b in self.bombs if b.fall > 0]

    # ---- areas ----
    def update_areas(self):
        inside = {}
        for hq in self.areas[:2]:                              # headquarters repair their own troops, and have two turrets
            for u in self.units:
                if u.side == hq.owner and self.map.area_at(u.x, u.y) == hq.number:
                    u.hp = min(u.type.hp, u.hp + HQ_REPAIR)    # even under fire
            self.turrets(hq, self.hq_turrets(hq.owner), HQ_REACH, HQ_TURRET)
        for u in self.units:
            n = self.map.area_at(u.x, u.y)
            if n is not None and u.alive:
                inside.setdefault(n, ([], []))[u.side].append(u)
        for a in self.capturable():
            blue, red = inside.get(a.number, ((), ()))
            a.contested = bool(blue and red)
            if a.owner is not None and not (red if a.owner == BLUE else blue):
                a.held += 1
            if bool(blue) != bool(red):                        # only one side is here: they take it
                side, crew = (BLUE, blue) if blue else (RED, red)
                speed = min(3.0, sum(u.type.capture for u in crew)) / CAPTURE_TIME
                a.control = clamp(a.control + (speed if side == BLUE else -speed), -1, 1)
                if a.owner is not None and a.owner != side and (a.control >= 0) == (side == BLUE):
                    a.owner, a.held = None, 0
                if a.owner != side and abs(a.control) >= 1:
                    a.owner, a.held = side, 0
                    self.say(f"{'We' if side == BLUE else 'The enemy'} captured {a.name}", side, (1, side, a.number, 0, 0))
            strength = a.strength
            if strength >= 2:                                  # supply point: repairs friends
                for u in (blue, red)[a.owner]:
                    self.repair(u, REPAIR[a.value])
            if strength >= 3:
                self.turrets(a, [a.center], 360, TURRET[a.value])
        for side in (BLUE, RED):
            held = sum(a.strength * a.value for a in self.capturable() if a.owner == side)
            self.points[side] += POINTS * held / (3 * sum(a.value for a in self.capturable())) / 60

    def repair(self, u, amount):
        if u.hit <= 0:
            u.hp = min(u.type.hp, u.hp + amount)

    def hq_turrets(self, side):
        x, y = self.map.centers[side]
        x += 90 if x < self.map.width / 2 else -90
        return [(x, y - 160), (x, y + 160)]

    def turrets(self, a, places, reach, damage):
        """The turrets of an area shoot at the nearest enemy."""
        a.cooldown -= 1
        if a.cooldown > 0:
            return
        for x, y in places:
            f = min((u for u in self.units if u.side != a.owner and u.alive), key=lambda u: u.far(x, y), default=None)
            if f is not None and f.far(x, y) < reach:
                a.cooldown = 26
                lead = f.far(x, y) / 15
                aim = math.atan2(f.y + f.vy * lead - y, f.x + f.vx * lead - x)
                self.shots.append(Shot(TurretGun(a.owner), x, y, aim, damage, 15, reach + 40))

    # ---- computer players ----
    def command(self, side):
        """Spread the troops over the areas that matter most."""
        crew = [u for u in self.units if u.side == side and (not u.player or self.seats[u.player].away)]
        here = {}
        for u in self.units:
            here.setdefault(self.map.area_at(u.x, u.y), []).append(u)
        for u in crew:
            u.guard = u.cover = None
        self.cover_retreats(side, crew)
        fighters = [u for u in crew if u.type.key == "fighter" and not u.resting and u.cover is None]
        bombers = [b for b in self.units if b.side == side and b.type.key == "bomber" and (b.player or self.tick > BOMBER_HOLD - 240)]
        for n in range(ESCORTS):                               # one fighter for every bomber, yours too, then a second one
            for b in bombers:
                if fighters:
                    f = min(fighters, key=lambda u: u.far(b.x, b.y))
                    fighters.remove(f)
                    f.guard = b
                    first = next((o for o in crew if o.guard is b and o is not f), None)
                    right = (f.y - b.y) * math.cos(b.heading) - (f.x - b.x) * math.sin(b.heading) > 0
                    f.wing = -first.wing if first else 1 if right else -1
        sent = {}
        for seat in self.seats.values():                       # work around where people are
            if seat.side == side and seat.unit is not None and not seat.away:
                n = self.map.area_at(seat.unit.x, seat.unit.y)
                sent[n] = sent.get(n, 0) + 1
        for u in sorted(crew, key=lambda u: -u.type.capture):
            t = u.type

            def value(a):
                foes = [f for f in here.get(a.number, []) if f.side != side]
                v = {side: 8, None: 105}.get(a.owner, 95)
                if a.owner == side and (foes or abs(a.control) < 0.95):
                    v = 118
                if a.owner != side or v > 100:                 # worth more, fought over harder
                    v += 14 * (a.value - 1)
                v -= u.far(*a.center) * (0.05 if t.plane else 0.075)
                v -= 42 * sent.get(a.number, 0)
                if len(foes) > sent.get(a.number, 0) + 1:
                    v -= 18
                if t.key == "bomber":
                    v += 45 * sum(f.type.kind == "ground" for f in foes)
                if t.key in ("fighter", "flak"):
                    v += 30 * sum(f.type.kind != "ground" for f in foes)
                return v + (16 if u.job is a else 0) + (10 * a.strength if a.owner not in (side, None) else 0)
            job = max(self.capturable(), key=value)
            if u.guard is None and u.cover is None:
                sent[job.number] = sent.get(job.number, 0) + 1
            if job is not u.job:
                u.job = job
                self.new_spot(u)

    def cover_retreats(self, side, crew):
        """A healthy troop steps between a badly hurt friend and whoever is after it. At most two at a time."""
        hurt = [h for h in self.units if h.side == side and (h.resting or h.player and h.hp < h.type.hp * 0.3)]
        helping = 0
        for h in sorted(hurt, key=lambda h: -h.type.cost):
            foes = [f for f in self.units if f.side != side and not f.resting and f.far(h.x, h.y) < 650 and against(f.type.versus, h.type) > 0.25]
            if not foes or helping >= 2:
                continue
            foe = min(foes, key=lambda f: f.far(h.x, h.y))
            helpers = [u for u in crew if u is not h and not u.resting and u.cover is None and u.type.key != "bomber" and u.hp > u.type.hp * 0.6
                       and u.far(h.x, h.y) < (500 if u.type.kind == "ground" else 900) and against(u.type.versus, foe.type) > 0.5]
            if helpers:
                min(helpers, key=lambda u: u.far(h.x, h.y)).cover = (h, foe)
                helping += 1

    def new_spot(self, u):
        u.spot = self.spot_in(u, u.job)

    def spot_in(self, u, area):
        """A random place in an area where this troop can go."""
        cells = sorted(self.map.areas[area.number])
        for _ in range(8):
            cx, cy = random.choice(cells)
            x, y = (cx + random.uniform(0.25, 0.75)) * CELL, (cy + random.uniform(0.25, 0.75)) * CELL
            if u.type.kind != "ground" or not self.map.block_at(x, y):
                return x, y
        return area.center

    def clear_shot(self, u, x, y):
        if u.type.kind != "ground":
            return True
        n = int(u.far(x, y) // 40)
        return not any(self.map.block_at(u.x + (x - u.x) * i / n, u.y + (y - u.y) * i / n) == "rock" for i in range(1, n))

    def drive(self, u, x, y):
        """Which way a ground troop should drive to reach its job, around rock and water."""
        if u.job is None or self.map.area_at(u.x, u.y) == u.job.number and self.clear_path(u, x, y):
            return x - u.x, y - u.y
        steps, tile = self.map.flow(u.job.number), (int(u.x // TILE), int(u.y // TILE))
        best = min(((tile[0] + dx, tile[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1)
                    if (tile[0] + dx, tile[1]) in steps and (tile[0], tile[1] + dy) in steps), key=lambda t: steps.get(t, 9999), default=tile)
        return (best[0] + 0.5) * TILE - u.x, (best[1] + 0.5) * TILE - u.y

    def clear_path(self, u, x, y):
        n = max(1, int(u.far(x, y) // 30))
        return not any(self.map.block_at(u.x + (x - u.x) * i / n, u.y + (y - u.y) * i / n) for i in range(1, n + 1))

    def repair_place(self, u):
        """The best area for repairs: close, without enemies, and rather the headquarters with its turrets."""
        foes = [f for f in self.units if f.side != u.side]

        def cost(a):
            return u.far(*a.center) + FEAR * sum(f.far(*a.center) < 550 for f in foes) - (HQ_PULL if a.number < 2 else 0) - (200 if a is u.home else 0)
        return min((a for a in self.areas if a.owner == u.side and (a.number < 2 or a.strength >= 2)), key=cost)

    def keep_safe(self, u):
        """Where a hurt troop goes inside its repair area: behind rock, or on the move while something shoots at it."""
        foes = [f for f in self.units if f.side != u.side and u.far(f.x, f.y) < 800 and against(f.type.versus, u.type) > 0.25]
        if not foes and u.hit <= 0:
            return u.x, u.y
        near = min(foes, key=lambda f: u.far(f.x, f.y), default=None)
        if u.type.kind == "ground" and near is not None and near.type.kind == "ground":
            tiles = [(x * 2 + i, y * 2 + j) for x, y in self.map.areas[u.home.number] for i in (0, 1) for j in (0, 1)]
            spots = [((x + 0.5) * TILE, (y + 0.5) * TILE) for x, y in tiles
                     if (x, y) not in self.map.blocks and any(self.map.blocks.get(n) == "rock" for n in neighbours((x, y)))]
            spots = [s for s in spots if not self.clear_shot(near, *s) and self.clear_path(u, *s)]
            if spots:
                return min(spots, key=lambda s: u.far(*s))
        return self.spot_in(u, u.home) if u.far(*u.hide) < 60 or self.map.area_at(*u.hide) != u.home.number else u.hide

    def evade(self, u, mx, my):
        """Weave while enemies are close, so that a fleeing aircraft is hard to hit."""
        if any(f.side != u.side and u.far(f.x, f.y) < 650 and against(f.type.versus, u.type) > 0.25 for f in self.units):
            swing = math.sin(self.tick * (0.035 if u.type.key == "bomber" else 0.08) + u.nerve * 60) * (0.6 if u.type.key == "bomber" else 0.9)
            c, s = math.cos(swing), math.sin(swing)
            return mx * c - my * s, mx * s + my * c
        return mx, my

    def empty_area(self, u):
        """An area nearby that a plane can take while there is nobody to fight."""
        if u.resting or u.cover is not None or any(f.side != u.side and u.far(f.x, f.y) < 800 for f in self.units):
            return None
        busy = {self.map.area_at(o.x, o.y) for o in self.units if o.side != u.side or not o.type.plane}
        reach = 650 if u.type.key == "bomber" else 900
        early = u.type.key == "bomber" and self.tick < BOMBER_HOLD
        free = [a for a in self.capturable() if a.owner != u.side and a.number not in busy and u.far(*a.center) < reach
                and not (early and math.dist(a.center, self.map.centers[u.side]) > 900)
                and (u.guard is None or u.guard.far(*a.center) < 800)]
        return min(free, key=lambda a: u.far(*a.center) - 150 * a.value - (300 if a is u.claim else 0), default=None)

    def fly_bomber(self, u, gx, gy):
        """Bombers look for ground troops, wait for company before flying into flak, and keep away from other flak."""
        enemy = [f for f in self.units if f.side != u.side]
        flak = [f for f in enemy if f.type.key == "flak"]
        early, home = self.tick < BOMBER_HOLD, self.map.centers[u.side]
        if u.claim is not None:
            u.target = None
        elif not u.resting:
            marks = [f for f in enemy if f.type.kind == "ground" and f.shield < 60 and not (early and f.far(*home) > 900)]
            if early:                                          # let the others go first, and the enemy spread out
                gx, gy = home

            def value(f):
                guns = sum(g is not f and g.far(f.x, f.y) < 480 for g in flak)
                planes = sum(g.type.key == "fighter" and g.far(f.x, f.y) < 480 for g in enemy)       # troops on their own first
                return u.far(f.x, f.y) + 420 * guns + 140 * planes - (260 if f.type.key == "flak" else 0) - (200 if f is u.target else 0) - 150 * (1 - f.hp / f.type.hp)
            u.target = min(marks, key=value, default=None)
            if u.target is not None:
                mark = u.target
                gx, gy = mark.x + mark.vx * 20, mark.y + mark.vy * 20
                friends = [f for f in self.units if f.side == u.side and f is not u and f.type.key in ("fighter", "heli") and not f.resting]
                company = any(f.far(u.x, u.y) < 460 or f.far(mark.x, mark.y) < 460 for f in friends)
                if any(g.far(mark.x, mark.y) < 560 for g in flak) and friends and not company and u.patience > 0:
                    u.patience -= 1                            # wait over friendly ground
                    gx, gy = min((a.center for a in self.areas if a.owner == u.side), key=lambda c: u.far(*c) + 900 * sum(g.far(*c) < 640 for g in flak))
                elif company:
                    u.patience = min(ESCORT_WAIT, u.patience + 2)
        d = u.far(gx, gy) or 1
        mx, my = (gx - u.x) / d, (gy - u.y) / d
        for g in flak:                                         # bend the path away from flak that is not the target
            away = u.far(g.x, g.y) or 1
            if away < 680 and (g is not u.target or u.resting):
                push = 1.5 * (1 - away / 680)
                mx, my = mx + (u.x - g.x) / away * push, my + (u.y - g.y) / away * push
        if u.resting:
            mx, my = self.evade(u, mx, my)
        self.move(u, mx, my, 1 if u.resting or u.target is not None else 0.2)
        under = (u.x + u.vx * 16, u.y + u.vy * 16)
        if any(f.type.kind != "air" and f.far(*under) < u.type.splash * 0.8 for f in enemy):
            self.fire(u)

    def bot(self, u):
        t = u.type
        u.think -= 1
        if u.think <= 0:
            u.think = random.randint(14, 24)
            if random.random() < 0.25:
                u.side_step = -u.side_step
            foes = [f for f in self.units if f.side != u.side and f.shield < 40 and u.far(f.x, f.y) < t.reach * 1.35 and against(t.versus, f.type) > 0]
            near = u.guard if u.guard is not None and u.guard.alive else u       # an escort goes for whoever threatens its bomber
            u.target = min(foes, key=lambda f: near.far(f.x, f.y) / (0.35 + against(t.versus, f.type)) * (0.5 if t.key == "fighter" and f.type.key == "bomber" else 1), default=None)
            if u.job is not None and u.far(*u.spot) < 70:
                self.new_spot(u)
            if t.plane:
                was, u.claim = u.claim, self.empty_area(u)
                if u.claim is not None and (u.claim is not was or u.far(*u.claim_spot) < 100):
                    u.claim_spot = self.spot_in(u, u.claim)
            if u.resting:
                u.home = self.repair_place(u)
                u.hide = self.keep_safe(u)
        f = u.target if u.target is not None and u.target.alive else None
        gx, gy = u.spot
        was = u.resting
        u.resting = hurt = u.hp < t.hp * (0.7 if was else u.nerve)
        if hurt and not was:
            if t.key == "bomber" and f is not None and u.far(f.x, f.y) < 520 and u.hp > t.hp * LAST_RUN:
                u.resting = hurt = False                       # nearly there: drop the bombs first
            else:
                u.home = self.repair_place(u)
        there = hurt and self.map.area_at(u.x, u.y) == u.home.number
        cover = u.cover if not hurt and u.cover is not None and u.cover[0].alive and u.cover[1].alive else None
        if hurt:                                               # off to a supply point or home for repairs
            u.claim = None
            gx, gy = u.hide if there and not t.plane and self.map.area_at(*u.hide) == u.home.number else u.home.center
        elif u.claim is not None:
            gx, gy = u.claim_spot
        elif cover is not None:                                # stand between a hurt friend and its attacker
            friend, foe = cover
            gx, gy = (foe.x, foe.y) if t.plane else (friend.x + (foe.x - friend.x) * 0.45, friend.y + (foe.y - friend.y) * 0.45)
            if u.far(foe.x, foe.y) < t.reach * 1.2:
                f = u.target = foe
        if t.key == "bomber":
            self.fly_bomber(u, gx, gy)
            return
        d, want = 9999, 0.0
        if f is not None:
            d = u.far(f.x, f.y)
            lead = d / (t.shot_speed or 9)
            want = math.atan2(f.y + f.vy * lead - u.y, f.x + f.vx * lead - u.x)
        if t.plane:
            mx, my, throttle = gx - u.x, gy - u.y, 0.2
            b = u.guard if u.guard is not None and u.guard.alive and not hurt and u.claim is None else None
            if b is not None:                                  # fly beside the bomber, clear of what is aimed at it
                c, s = math.cos(b.heading), math.sin(b.heading)
                mx = b.x + c * WING[0] - s * WING[1] * u.wing - u.x
                my = b.y + s * WING[0] + c * WING[1] * u.wing - u.y
                throttle = clamp((mx * c + my * s) / 120 + (b.speed / t.speed - 0.8) * 4, -1, 1)
                mx, my = mx + b.vx * 40, my + b.vy * 40
            if hurt:
                throttle = 1
                mx, my = self.evade(u, mx, my)
            elif f is not None and d > 120 and (b is None or b.far(f.x, f.y) < 560 and f.type.kind != "ground"):
                mx, my, throttle = math.cos(want), math.sin(want), 0.6 if d > 300 else -0.5
            self.move(u, mx, my, throttle)
            if f is not None and d < t.reach and abs((want - u.heading + math.pi) % math.tau - math.pi) < 0.16:
                self.fire(u)
                if random.random() < 0.02 * u.skill:
                    self.fire_special(u)
            return
        busy = cover is not None or u.job is not None and self.map.area_at(u.x, u.y) == u.job.number
        if f is not None and d < t.reach and not hurt and busy and t.kind == "low":
            push = 0.4 if d > 330 else -0.3                    # strafe around the enemy
            mx, my = -(f.y - u.y) * u.side_step + (f.x - u.x) * push, (f.x - u.x) * u.side_step + (f.y - u.y) * push
            if cover is None and self.map.area_at(u.x + mx / d * 90, u.y + my / d * 90) != u.job.number:
                mx, my = gx - u.x, gy - u.y
        elif t.kind == "ground":
            if f is not None and d < t.reach * 0.8 and busy and not hurt and self.clear_shot(u, f.x, f.y):
                mx = my = 0
            elif hurt:
                keep, u.job = u.job, u.home
                mx, my = self.drive(u, gx, gy)
                u.job = keep
            elif cover is not None:
                mx, my = (gx - u.x, gy - u.y) if self.clear_path(u, gx, gy) else self.drive(u, *u.spot)
            else:
                mx, my = self.drive(u, gx, gy)
        else:
            mx, my = gx - u.x, gy - u.y
            if hurt and not there:
                mx, my = self.evade(u, mx, my)
            elif hurt:                                         # repairs at home: dodge sideways, and change direction often
                foe = min((o for o in self.units if o.side != u.side and against(o.type.versus, t) > 0.25), key=lambda o: u.far(o.x, o.y), default=None)
                if foe is not None and u.far(foe.x, foe.y) < 800:
                    if random.random() < 0.05:
                        u.side_step = -u.side_step
                    away = u.far(foe.x, foe.y) or 1
                    mx, my = -(foe.y - u.y) / away * u.side_step * 90, (foe.x - u.x) / away * u.side_step * 90
                    if self.map.area_at(u.x + mx, u.y + my) != u.home.number:
                        u.side_step = -u.side_step
                        mx, my = u.home.center[0] - u.x, u.home.center[1] - u.y
        if math.hypot(mx, my) < 24:
            mx = my = 0
        u.aim = turn_to(u.aim, want if f is not None else math.atan2(my, mx) if mx or my else u.aim, t.turn * (0.6 + 0.6 * u.skill))
        self.move(u, mx, my)
        if f is not None and d < t.reach and abs((want - u.aim + math.pi) % math.tau - math.pi) < 0.2 and self.clear_shot(u, f.x, f.y):
            self.fire(u)
            if t.special and random.random() < 0.015 * u.skill and f.type.kind != "air":
                self.fire_special(u)

    # ---- one frame ----
    def steer(self, u, inp):
        """Move a troop the way its player wants."""
        want = math.atan2(inp["aim"][1] - u.y, inp["aim"][0] - u.x)
        u.aim = turn_to(u.aim, want, u.type.turn) if u.type.key == "tank" else want
        mx, my = inp["move"]
        if u.type.plane:
            self.move(u, math.cos(u.aim), math.sin(u.aim), -my)
        else:
            self.move(u, mx, my)

    def update(self, inputs=None):
        """inputs: what everyone is doing, {player number: {move (x, y), aim (a point on the map), fire, special}}.
        The computer flies for players who are not in it."""
        inputs = inputs or {}
        if self.winner is not None:
            self.booms = [[x, y, age + 1, size] for x, y, age, size in self.booms if age < 28]
            return
        self.tick += 1
        for pid, seat in self.seats.items():
            if seat.away != (pid not in inputs):
                seat.away = pid not in inputs
                self.command(seat.side)
        self.respawn()
        for side in (BLUE, RED):
            if (self.tick + side * 20) % 40 == 0:
                self.command(side)
        repairs = [self.bonuses(BLUE)[1], self.bonuses(RED)[1]]
        for u in list(self.units):
            if not u.alive:
                continue
            u.cooldown, u.special = max(0, u.cooldown - 1), max(0, u.special - 1)
            u.shield, u.flash, u.tail = max(0, u.shield - 1), max(0, u.flash - 1), max(0, u.tail - 1)
            u.hit = max(0, u.hit - 1)
            if repairs[u.side]:
                u.hp = min(u.type.hp, u.hp + 0.08)
            inp = inputs.get(u.player)
            if inp is not None:
                self.steer(u, inp)
                if inp["fire"]:
                    self.fire(u)
                if inp["special"]:
                    self.fire_special(u)
            else:
                self.bot(u)
            if u.type.key == "bomber" and u.tail <= 0:         # the tail gun works by itself
                foes = [f for f in self.units if f.side != u.side and f.type.kind != "ground" and u.far(f.x, f.y) < 380]
                if foes:
                    f = min(foes, key=lambda f: u.far(f.x, f.y))
                    u.tail = 13
                    self.shots.append(Shot(u, u.x, u.y, math.atan2(f.y - u.y, f.x - u.x) + random.uniform(-0.08, 0.08), 6, 15, 400))
            if u.type.kind == "ground":                        # ground troops do not park on top of each other
                for o in self.units:
                    if o is not u and o.type.kind == "ground" and u.far(o.x, o.y) < 44:
                        gap = u.far(o.x, o.y) or 1
                        x, y = u.x + (u.x - o.x) / gap * 0.8, u.y + (u.y - o.y) / gap * 0.8
                        if not self.map.block_at(x, y):
                            u.x, u.y = x, y
        self.update_shots()
        self.units = [u for u in self.units if u.alive]
        self.update_areas()
        self.booms = [[x, y, age + 1, size] for x, y, age, size in self.booms if age < 28]
        self.feed = [[text, side, left - 1, event] for text, side, left, event in self.feed if left > 1]
        self.check_winner()

    def check_winner(self):
        owners = {a.owner for a in self.capturable()}
        self.sweep = self.sweep + 1 if len(owners) == 1 and None not in owners else 0
        if self.sweep >= SWEEP_TIME:
            self.finish(owners.pop(), "every area captured")
        for side in (BLUE, RED):
            if self.points[side] >= GOAL and self.points[side] >= self.points[1 - side]:
                self.finish(side, "domination")
            elif self.troops_left(1 - side) == 0:
                self.finish(side, "no troops left")

    def finish(self, side, why):
        if self.winner is None:
            self.winner, self.why = side, why

    def survivors(self):
        """Your troops that go home after the battle."""
        left = dict(self.reserves[BLUE])
        for u in self.units:
            if u.side == BLUE:
                left[u.type.key] += 1
        return left


class TurretGun:
    """Stands in for the troop that fired, so turrets can use normal shots."""
    type = type("TurretType", (), {"key": "turret", "kind": "turret", "name": "Turret"})

    def __init__(self, side):
        self.side, self.kills = side, 0

# ---------------------------------------------------------------------------
# The campaign: the continent, your army, and what every battle costs and earns
# ---------------------------------------------------------------------------
WIDE, HIGH = 30, 18               # the continent, in map squares
NAMES = ["Port Haven", "Greenmarch", "Old Mill", "Red Dunes", "Frostgate", "Ironwood", "Cape Storm", "Ashfall", "Silver Lakes",
         "Highmoor", "Glasswater", "Stonebridge", "Dry Canyon", "Whitepeak", "Crown City"]
START = {"heli": 7, "fighter": 5, "tank": 4, "bomber": 2, "flak": 3}
FIRST_POINTS = 6
COUNTERATTACK_SIZE = 0.9          # smallest counterattack, as a share of the troops you can bring
VOLUNTEERS, SMALL_ARMY = 6, 14     # up to 6 free recruits after a battle, while you have fewer than 14 troops
ACE_REWARD = 6                    # recruit points for destroying an enemy ace


@dataclass(frozen=True)
class Difficulty:
    """Pairs are (at the border, at the capital): most things get harder the deeper you go."""
    name: str
    note: str
    damage: float                 # how much harder you hit than the computer players
    shift: float                  # makes every territory as strong as one this much deeper (1.0 = the whole way to the capital)
    map: tuple                    # share of the area values you can see before a battle
    troops: tuple                 # share of the enemy troops you can see before a battle
    counterattack: tuple          # chance after each of your attacks
    income: float


DIFFICULTIES = {
    "easy": Difficulty("Easy", "You hit much harder, and scouts see almost everything.", 1.7, -0.1, (1.0, 0.8), (1.0, 0.8), (0.1, 0.2), 1.15),
    "normal": Difficulty("Normal", "A fair fight. Scouts miss some of the enemy.", 1.4, 0.0, (0.6, 0.4), (0.7, 0.5), (0.2, 0.3), 1.0),
    "hard": Difficulty("Hard", "Starts where Normal is halfway. Expect surprises.", 1.15, 0.3, (0.3, 0.15), (0.35, 0.2), (0.3, 0.45), 1.0),
}
ZONES = [                         # (from this strength, name, guns better than standard, extra health, areas that start with a turret)
    (0.0, "Border", 0, 0.0, 0),
    (0.35, "Midlands", 2, 0.0, 0),
    (0.65, "Heartland", 4, 0.06, 2),
    (1.0, "Capital", 5, 0.12, 4),
]
ACES = ["Viktor", "Morana", "Kazimir", "Zora", "Drago", "Yelena", "Boris", "Nadia", "Igor", "Vesna", "Roman", "Katya", "Milos", "Irina", "The Baron"]
ARMY_UPGRADES = {                 # name, what one level does, price of each level
    "transport": ("Transport planes", "Bring 1 more troop to every battle", (10, 14, 18, 22, 26)),
    "field": ("Radio command", "One more of your troops fights at once", (24, 36)),
    "respawn": ("Supply roads", "Replacements arrive 15% faster", (12, 18, 24)),
    "map": ("Map scouts", "See 8% more of the area values before a battle", (16, 24, 32)),
    "spies": ("Spies", "See 8% more of the enemy troops before a battle", (16, 24, 32)),
    "health": ("Better armour", "A little more health for every troop", (14, 20, 26)),
}
HEALTH = (0.0, 0.03, 0.06, 0.10)  # extra health at each level of better armour
MOST_TROOPS = 100                 # of one type, a sanity limit for save files


class Territory:
    def __init__(self, number, name, cells, theme):
        self.number, self.name, self.cells, self.theme = number, name, cells, theme
        self.center = middle_cell(cells)
        self.next_to = set()
        self.owner = 1
        self.garrison = dict.fromkeys(ORDER, 0)      # who defends it now
        self.full = dict.fromkeys(ORDER, 0)          # who defends it at full strength
        self.level = 0.0                             # 0 = easy, 1 = the capital
        self.ace = None                              # (type, name) of a special enemy, until you destroy it


class Campaign:
    def __init__(self, seed=None, difficulty="normal"):
        self.difficulty = difficulty
        self.seed = random.randrange(1, 10 ** 6) if seed is None else seed
        rng = random.Random(self.seed)
        # A continent: an uneven oval, cut into blocky territories
        bumps = [rng.uniform(0.82, 1.12) for _ in range(12)]
        land = set()
        for x in range(WIDE):
            for y in range(HIGH):
                dx, dy = (x + 0.5 - WIDE / 2) / (WIDE / 2 - 0.5), (y + 0.5 - HIGH / 2) / (HIGH / 2 - 0.3)
                a = math.atan2(dy, dx) / math.tau * 12
                edge = bumps[int(a) % 12] * (1 - a % 1) + bumps[(int(a) + 1) % 12] * (a % 1)
                if dx * dx + dy * dy < edge * edge * 0.94:
                    land.add((x, y))
        region = grow_regions(biggest_piece(land), len(NAMES), rng)
        groups = [{c for c, r in region.items() if r == i} for i in range(len(NAMES))]
        groups.sort(key=lambda g: middle_cell(g)[0])           # you start in the west
        themes = ["Plains", "Forest", "Desert", None, "Volcanic", "Coast"]      # None: there was a snow theme once. Its place keeps old saves the same
        middle = NAMES[1:-1]
        rng.shuffle(middle)
        self.territories = [Territory(i, n, g, rng.choice(themes) or ("Plains", "Forest", "Coast")[i % 3]) for i, (n, g) in enumerate(zip([NAMES[0], *middle, NAMES[-1]], groups))]
        where = {c: t.number for t in self.territories for c in t.cells}
        for c, n in where.items():
            for other in neighbours(c):
                if where.get(other, n) != n:
                    self.territories[n].next_to.add(where[other])
        steps, todo = {0: 0}, deque([0])
        while todo:
            n = todo.popleft()
            for o in sorted(self.territories[n].next_to):
                if o not in steps:
                    steps[o] = steps[n] + 1
                    todo.append(o)
        capital = max(self.territories, key=lambda t: (steps[t.number], t.center[0]))
        last = self.territories[-1]
        capital.name, last.name = last.name, capital.name
        capital.theme = "City"
        self.capital = capital.number
        for t in self.territories:
            t.level = 1.0 if t is capital else 0.85 * steps[t.number] / max(steps.values())
            size = 9 + int(17 * t.level) + (4 if t is capital else 0) + rng.randint(-1, 1)
            likes = {k: rng.uniform(0.5, 1.5) for k in ORDER}
            for _ in range(size):
                k = rng.choices(ORDER, [likes[k] * {"heli": 1.5, "bomber": 0.3 + 0.6 * t.level}.get(k, 1) for k in ORDER])[0]
                t.full[k] += 1
            self.strengthen(t)
        self.territories[0].owner = 0
        self.roster = {k: [] for k in ORDER}      # your soldiers, by troop type
        self.fallen, self.mourned = 0, []         # how many died, and the latest names, which are not given out again soon
        self.army = START
        self.vets_first = True    # who goes into battle first
        self.points = FIRST_POINTS
        self.turn = 1
        self.guns = {k: {"owned": [0], "use": 0} for k in ORDER}
        self.upgrades = dict.fromkeys(ARMY_UPGRADES, 0)
        self.attack = None        # a counterattack you must answer: {"from": number, "to": number, "troops": {...}}

    def strengthen(self, t):
        """Adds what the difficulty and the place change. Uses its own random numbers, so the continent stays the same."""
        rng = random.Random(self.seed * 1000 + t.number)
        for _ in range(max(0, round(17 * self.rules.shift))):
            t.full[rng.choice(ORDER)] += 1
        for k in ORDER:                                        # some of everything, so an attack is never easy to counter
            if not t.full[k]:
                t.full[k] = 1
                t.full[max(ORDER, key=t.full.get)] -= 1
        t.garrison = dict(t.full)
        better = rng.sample(ORDER, self.zone(t)[2])
        t.guns = {k: rng.choice((1, 2)) if k in better else 0 for k in ORDER}
        t.ace = (rng.choice(ORDER), ACES[t.number % len(ACES)]) if self.zone(t)[2] else None

    # ---- the army ----
    @property
    def army(self):
        """How many troops of each type you have."""
        return {k: len(crew) for k, crew in self.roster.items()}

    @army.setter
    def army(self, counts):
        self.roster = {k: [] for k in ORDER}
        for k in ORDER:
            self.enlist(k, counts.get(k, 0))

    def enlist(self, kind, n=1):
        used = {s.name for crew in self.roster.values() for s in crew} | set(self.mourned)
        for _ in range(n):
            free = [name for name in CALLSIGNS if name not in used]
            name = random.choice(free) if free else f"{random.choice(CALLSIGNS)} {random.randint(2, 999)}"
            used.add(name)
            self.roster[kind].append(Soldier(name))

    def crews(self, brought):
        """Who goes into battle."""
        return {k: sorted(self.roster[k], key=lambda s: -s.battles if self.vets_first else s.battles)[:n] for k, n in brought.items()}

    # ---- rules ----
    @property
    def rules(self):
        return DIFFICULTIES[self.difficulty]

    def strength(self, t):
        """How strong the enemy is there, from 0 to 1. It depends on the place, not on how far you are."""
        return 1.0 if t.number == self.capital else max(0.0, min(0.95, t.level + self.rules.shift))

    def zone(self, t):
        return [z for z in ZONES if self.strength(t) >= z[0]][-1]

    def between(self, pair, t):
        """A difficulty number for a territory: pairs go from the border to the capital."""
        return pair[0] + (pair[1] - pair[0]) * t.level

    def headless(self):
        """Without their capital, the other garrisons get no new troops."""
        return self.territories[self.capital].owner == 0

    def connected(self):
        """Your territories that can be reached from Port Haven through your own land."""
        found, todo = {0}, [0]
        while todo:
            for n in self.territories[todo.pop()].next_to:
                if n not in found and self.territories[n].owner == 0:
                    found.add(n)
                    todo.append(n)
        return found

    def seen_troops(self, t):
        """The enemy troops your scouts found. The same ones every time, and more with better spies."""
        if self.attack is not None and self.attack["to"] == t.number:
            t, troops = self.territories[self.attack["from"]], self.attack["troops"]
        else:
            troops = t.garrison
        share = min(1.0, self.between(self.rules.troops, t) + 0.08 * self.upgrades["spies"])
        everyone = [(random.Random(f"{self.seed}-{t.number}-{k}-{i}").random(), k) for k in ORDER for i in range(troops[k])]
        found = [k for _, k in sorted(everyone)[:round(len(everyone) * share)]]
        return {k: found.count(k) for k in ORDER}

    def seen_areas(self, t, m):
        """The numbers of the areas whose value your scouts know."""
        if self.attack is not None and self.attack["to"] == t.number:
            return set(range(len(m.centers)))                  # your own land
        share = min(1.0, self.between(self.rules.map, t) + 0.08 * self.upgrades["map"])
        areas = list(range(2, len(m.centers)))
        random.Random(self.seed * 77 + t.number).shuffle(areas)
        return set(areas[:round(len(areas) * share)])

    def owned(self):
        return [t for t in self.territories if t.owner == 0]

    def can_attack(self, t):
        return t.owner == 1 and any(self.territories[n].owner == 0 for n in t.next_to)

    def limit(self):
        """How many troops the transports can carry into one battle."""
        return 14 + len(self.connected()) - 1 + self.upgrades["transport"]

    def won(self):
        return all(t.owner == 0 for t in self.territories)

    def recruit(self, kind, n=1):
        """Buy troops with recruit points."""
        cost = TYPES[kind].cost * n
        if cost <= self.points and self.army[kind] + n <= MOST_TROOPS:
            self.points -= cost
            self.enlist(kind, n)
            return True
        return False

    def choose_gun(self, kind, i):
        """Fit a gun, and unlock it first if needed."""
        mine, price = self.guns[kind], GUNS[kind][i].price
        if i not in mine["owned"]:
            if price > self.points:
                return False
            self.points -= price
            mine["owned"] = sorted(mine["owned"] + [i])
        mine["use"] = i
        return True

    def next_gun(self, kind):
        mine = self.guns[kind]
        mine["use"] = mine["owned"][(mine["owned"].index(mine["use"]) + 1) % len(mine["owned"])]

    def upgrade_price(self, key):
        """What the next level costs, or None at the top level."""
        prices, level = ARMY_UPGRADES[key][2], self.upgrades[key]
        return prices[level] if level < len(prices) else None

    def upgrade(self, key):
        price = self.upgrade_price(key)
        if price is None or price > self.points:
            return False
        self.points -= price
        self.upgrades[key] += 1
        return True

    def types(self):
        """Your troop types with their guns and upgrades."""
        return {k: armed(k, self.guns[k]["use"], HEALTH[self.upgrades["health"]]) for k in ORDER}

    def suggest(self, enemy):
        """A sensible force for a battle: a mix, leaning toward what beats the enemy troops."""
        types = self.types()
        left, picked = dict(self.army), dict.fromkeys(ORDER, 0)
        size = max(1, total(enemy))

        def value(k):
            answer = sum(n * against(types[k].versus, TYPES[g]) for g, n in enemy.items()) / size
            return answer + 0.3 * TYPES[k].capture - 0.28 * picked[k]
        for _ in range(min(self.limit(), total(left))):
            k = max((k for k in ORDER if left[k]), key=value)
            left[k] -= 1
            picked[k] += 1
        return picked

    def battlefield(self, t):
        big = 1 if t.number == self.capital else 0
        cols, rows = 20 + int(5 * t.level) + 2 * big, 13 + int(4 * t.level) + big
        return BattleMap(self.seed * 100 + t.number, cols, rows, 10 + int(6 * t.level) + 2 * big, t.theme)

    def skill(self, t):
        return 0.55 + 0.45 * self.strength(t)

    def field(self, t):
        """How many troops each side has flying at once."""
        return 6 + round(3 * self.strength(t))

    def battle(self, t, brought, field=None, **more):
        """Set up the battle for a territory: your attack, or your defence if it is under attack."""
        defending = self.attack is not None and self.attack["to"] == t.number
        source = self.territories[self.attack["from"]] if defending else t
        ace = None if defending or not t.ace or not t.garrison[t.ace[0]] else (t.ace[0], Soldier(t.ace[1]))
        more = {"foe_types": self.enemy_types(source), "your_damage": self.rules.damage, "crews": self.crews(brought), "ace": ace,
                "forts": 0 if defending else self.zone(t)[4]} | more
        return Battle(field or self.battlefield(t), brought, self.attack["troops"] if defending else t.garrison, self.skill(source), self.field(source),
                      types=self.types(), extra=self.upgrades["field"], respawn=RESPAWN * (1 - 0.15 * self.upgrades["respawn"]), defending=defending, **more)

    def enemy_types(self, t):
        """The troop types of a garrison, with its guns."""
        return {k: armed(k, t.guns[k], self.zone(t)[3]) for k in ORDER}

    def exposed(self, t):
        """How inviting one of your territories looks: surrounded, or the link that keeps others connected."""
        foes = sum(self.territories[n].owner == 1 for n in t.next_to)
        t.owner = 1                                            # what would you lose with it?
        cut = len(self.owned()) - len(self.connected())
        t.owner = 0
        return foes / len(t.next_to) + 0.6 * cut

    def maybe_counterattack(self, spare=None):
        """After your attacks, a neighbour sometimes tries to take one of your territories. Never your first one."""
        plans = [(t, self.territories[n]) for t in self.territories if t.owner == 1 and total(t.garrison) >= 6
                 for n in sorted(t.next_to) if n and n != spare and self.territories[n].owner == 0]
        deepest = max(self.owned(), key=lambda t: t.level)
        if not plans or random.random() >= self.between(self.rules.counterattack, deepest):
            return
        source, target = random.choices(plans, [self.exposed(target) ** 2 for _, target in plans])[0]
        troops = dict.fromkeys(ORDER, 0)
        for k in random.sample([k for k, n in source.garrison.items() for _ in range(n)], round(total(source.garrison) * 0.65)):
            troops[k] += 1
            source.garrison[k] -= 1
        while not self.headless() and total(troops) < self.limit() * COUNTERATTACK_SIZE:       # the capital sends the rest
            troops[random.choice(ORDER)] += 1
        self.attack = {"from": source.number, "to": target.number, "troops": troops}

    def reinforce(self, spare):
        """Up to 3 troops a turn return to every other garrison, as long as the enemy has its capital."""
        if self.headless():
            return
        for t in self.territories:
            most = total(t.full)
            if t.owner == 1 and t.number != spare:
                for _ in range(min(3, most - total(t.garrison))):
                    t.garrison[random.choices(ORDER, [t.full[k] + 0.5 for k in ORDER])[0]] += 1

    def settle(self, held, attackers):
        """A counterattack is over. attackers: the enemy troops that are left."""
        source, target = self.territories[self.attack["from"]], self.territories[self.attack["to"]]
        self.attack = None
        if held:
            for k in ORDER:
                source.garrison[k] += attackers[k]
        else:
            target.owner = 1
            target.garrison = attackers if total(attackers) >= 4 else {k: math.ceil(n / 3) for k, n in target.full.items()}

    def give_up(self):
        self.settle(False, dict(self.attack["troops"]))

    def finish_battle(self, t, brought, battle):
        """Bring the survivors home and hand out recruit points. Returns what happened, for the report."""
        home, won = battle.survivors(), battle.winner == 0
        defending = self.attack is not None and self.attack["to"] == t.number
        dead = {id(s) for _, s, _ in battle.fallen}
        promoted = []
        for s in battle.fought:
            if id(s) not in dead:
                was = s.rank
                s.battles += 1
                promoted += [s] * (s.rank > was)
        for k in ORDER:
            self.roster[k] = [s for s in self.roster[k] if id(s) not in dead]
        self.fallen += len(dead)
        self.mourned = (self.mourned + [s.name for _, s, _ in battle.fallen])[-40:]
        lost, bonus = dict(battle.lost[0]), 0
        volunteers = max(0, min(VOLUNTEERS, SMALL_ARMY - total(self.army)))      # so that a bad defeat never ends the campaign
        for _ in range(volunteers):
            self.enlist(min(ORDER, key=lambda k: len(self.roster[k]) / START[k]))
        if battle.ace_down:
            t.ace, bonus = None, ACE_REWARD
        mine = len(self.connected())
        if defending:
            earned = (8 if won else 4) + mine
            self.settle(won, {k: max(0, self.attack["troops"][k] - battle.lost[1][k]) for k in ORDER})
        elif won:
            t.owner = 0
            t.garrison = dict.fromkeys(ORDER, 0)
            earned = 11 + int(14 * t.level) + mine
        else:                                                  # the garrison replaces only half of its losses
            earned = 7 + mine
            for k in ORDER:
                gone = min(t.garrison[k], battle.lost[1][k])
                t.garrison[k] -= gone if self.headless() else gone // 2
            if not total(t.garrison) or not self.headless() and total(t.garrison) < total(t.full) // 2:
                t.garrison = {k: math.ceil(n / 2) for k, n in t.full.items()}
        earned = round(earned * self.rules.income) + bonus
        self.points += earned
        self.turn += 1
        self.reinforce(t.number)
        if not defending and not self.won():
            self.maybe_counterattack(t.number)
        return {"won": won, "defending": defending, "why": battle.why, "lost": lost, "killed": dict(battle.lost[1]), "home": home, "earned": earned, "name": t.name,
                "fallen": battle.fallen, "promoted": promoted, "ace": bonus, "volunteers": volunteers}

    # ---- saving ----
    def pack(self):
        """Everything needed to continue later, as data that json can store."""
        return {
            "version": 2, "difficulty": self.difficulty, "seed": self.seed, "turn": self.turn, "points": self.points, "army": self.army,
            "roster": {k: [[s.name, s.battles, s.kills] for s in crew] for k, crew in self.roster.items()},
            "vets_first": self.vets_first, "fallen": self.fallen, "mourned": self.mourned, "aces": [t.number for t in self.territories if t.ace],
            "owned": [t.number for t in self.owned()], "garrisons": {str(t.number): t.garrison for t in self.territories},
            "guns": self.guns, "upgrades": self.upgrades, "attack": self.attack,
        }

    @classmethod
    def unpack(cls, data):
        """The campaign from pack(), or None if there is none or it is damaged."""
        def troops(d):
            return {k: max(0, min(MOST_TROOPS, int(d.get(k, 0)))) for k in ORDER}
        try:
            level = data.get("difficulty")
            c = cls(int(data["seed"]), level if level in DIFFICULTIES else "normal")       # saves from before the difficulties become Normal
            c.turn, c.points, c.army = max(1, int(data["turn"])), max(0, int(data["points"])), troops(data["army"])
            for t in c.territories:
                t.owner = 0 if t.number in data["owned"] else 1
                t.garrison = troops(data["garrisons"][str(t.number)])
            c.territories[0].owner = 0
            if "roster" in data:
                c.roster = {k: [Soldier(str(name)[:24], max(0, int(battles)), max(0, int(kills))) for name, battles, kills in data["roster"][k][:MOST_TROOPS]] for k in ORDER}
                c.vets_first, c.fallen = bool(data.get("vets_first", True)), max(0, int(data.get("fallen", 0)))
                c.mourned = [str(name)[:24] for name in data.get("mourned", [])][-40:]
                for t in c.territories:
                    t.ace = t.ace if t.number in data.get("aces", []) else None
            for k in ORDER:                                    # older saves have no guns, upgrades or counterattacks
                mine = data.get("guns", {}).get(k, {})
                owned = sorted({0} | {i for i in mine.get("owned", []) if i in range(len(GUNS[k]))})
                c.guns[k] = {"owned": owned, "use": mine.get("use") if mine.get("use") in owned else 0}
            for key, (_, _, prices) in ARMY_UPGRADES.items():
                c.upgrades[key] = max(0, min(len(prices), int(data.get("upgrades", {}).get(key, 0))))
            a = data.get("attack")
            if a and c.territories[int(a["to"])].owner == 0 and c.territories[int(a["from"])].owner == 1 and int(a["to"]) > 0 <= int(a["from"]):
                c.attack = {"from": int(a["from"]), "to": int(a["to"]), "troops": troops(a["troops"])}
            return c
        except (ValueError, KeyError, IndexError, TypeError, AttributeError, OverflowError):
            return None

# ---------------------------------------------------------------------------
# Drawing
# ---------------------------------------------------------------------------
WIDTH, HEIGHT = 1280, 760
INK, PANEL, LINE = (14, 18, 26), (26, 32, 44), (70, 82, 104)
WHITE, DIM, GOLD, GREEN, ORANGE = (240, 244, 250), (150, 162, 184), (255, 212, 92), (110, 224, 140), (255, 160, 100)
SIDES = [(72, 148, 245), (236, 82, 74)]
LIGHT = [(150, 200, 255), (255, 156, 148)]
NEUTRAL = (176, 180, 188)

pygame.init()
pygame.display.set_caption("Dominion")
screen = pygame.display.set_mode((WIDTH, HEIGHT), 0 if WEB else pygame.SCALED | pygame.RESIZABLE)
clock = pygame.time.Clock()
_fonts = {}


def write(surface, text, size, x, y, color=WHITE, at="left"):
    """Draw text. at: which part of the text x, y means (left, center or right)."""
    font = _fonts.get(size) or _fonts.setdefault(size, pygame.font.SysFont("Arial", size, bold=True))
    img = font.render(str(text), True, color)
    return surface.blit(img, (x - {"left": 0, "center": img.get_width() // 2, "right": img.get_width()}[at], y))


def tag(surface, text, size, x, y, color=WHITE, at="left"):
    """Text on a dark strip, readable on any battlefield."""
    font = _fonts.get(size) or _fonts.setdefault(size, pygame.font.SysFont("Arial", size, bold=True))
    w, h = font.size(str(text))
    strip = pygame.Surface((w + 12, h + 2), pygame.SRCALPHA)
    strip.fill((*INK, 175))
    surface.blit(strip, (x - {"left": 0, "center": w // 2, "right": w}[at] - 6, y - 1))
    write(surface, text, size, x, y, color, at)


def shade(color, amount):
    return tuple(max(0, min(255, int(c + amount))) for c in color)


def stars(surface, n, x, y, size=6):
    """The rank of a veteran."""
    for i in range(n):
        points = [(x + i * size * 2.3 + math.cos(k * math.pi / 5 - math.pi / 2) * (size if k % 2 == 0 else size * 0.45),
                   y + math.sin(k * math.pi / 5 - math.pi / 2) * (size if k % 2 == 0 else size * 0.45)) for k in range(10)]
        pygame.draw.polygon(surface, GOLD, points)


class Buttons:
    """The buttons on the screen right now. Screens draw them every frame."""

    def __init__(self):
        self.all = []

    def add(self, surface, rect, text, action, on=True, size=20, color=(44, 66, 104)):
        rect = pygame.Rect(rect)
        hover = on and rect.collidepoint(pygame.mouse.get_pos())
        pygame.draw.rect(surface, shade(color, 22 if hover else 0) if on else (32, 36, 46), rect, border_radius=8)
        pygame.draw.rect(surface, WHITE if hover else LINE, rect, 2, border_radius=8)
        write(surface, text, size, rect.centerx, rect.centery - size * 0.58, WHITE if on else (92, 98, 112), "center")
        if on:
            self.all.append((rect, action))

    def click(self, pos):
        for rect, action in reversed(self.all):
            if rect.collidepoint(pos):
                action()
                return True
        return False


# ---------------------------------------------------------------------------
# Drawing troops
# ---------------------------------------------------------------------------
def draw_unit(surface, kind, x, y, heading, aim, color, tick, flash=False, scale=1.0):
    """Every troop is drawn from simple shapes that point along its heading."""
    dark, main = shade(color, -80), WHITE if flash else color

    def at(forward, side, a=heading):
        c, s = math.cos(a), math.sin(a)
        return x + (c * forward - s * side) * scale, y + (s * forward + c * side) * scale

    def shape(points, fill, a=heading, outline=True):
        points = [at(f, s, a) for f, s in points]
        pygame.draw.polygon(surface, fill, points)
        if outline:
            pygame.draw.polygon(surface, dark, points, 2)

    if kind == "heli":
        pygame.draw.line(surface, dark, at(0, 0), at(-34, 0), max(2, int(5 * scale)))
        pygame.draw.line(surface, dark, at(-34, -7), at(-34, 7), 3)
        shape([(21, 0), (8, 11), (-13, 9), (-13, -9), (8, -11)], main)
        for k in (0, math.pi / 2):
            pygame.draw.line(surface, (30, 32, 36), at(30, 0, tick * 0.5 + k), at(-30, 0, tick * 0.5 + k), 2)
    elif kind == "fighter":
        shape([(4, 0), (-10, 21), (-15, 21), (-8, 0), (-15, -21), (-10, -21)], main)
        shape([(-14, 0), (-22, 9), (-24, 9), (-22, 0), (-24, -9), (-22, -9)], main)
        shape([(25, 0), (8, 4), (-20, 4), (-20, -4), (8, -4)], main)
    elif kind == "bomber":
        shape([(10, 0), (-2, 40), (-12, 40), (-10, 0), (-12, -40), (-2, -40)], main)
        shape([(-26, 0), (-34, 15), (-39, 15), (-35, 0), (-39, -15), (-34, -15)], main)
        shape([(32, 0), (22, 7), (-34, 5), (-34, -5), (22, -7)], main)
        for side in (-22, 22):
            pygame.draw.circle(surface, dark, at(6, side), max(2, int(4 * scale)))
    elif kind == "tank":
        for side in (-13, 13):
            shape([(21, side - 4), (21, side + 4), (-21, side + 4), (-21, side - 4)], (44, 46, 52), outline=False)
        shape([(18, 11), (-19, 11), (-19, -11), (18, -11)], main)
        pygame.draw.line(surface, dark, at(0, 0, aim), at(31, 0, aim), max(3, int(6 * scale)))
        pygame.draw.circle(surface, shade(color, -30), at(0, 0), int(9 * scale))
        pygame.draw.circle(surface, dark, at(0, 0), int(9 * scale), 2)
    else:                                                      # flak truck
        for f in (-13, 11):
            for side in (-10, 10):
                pygame.draw.circle(surface, (40, 42, 46), at(f, side), max(2, int(5 * scale)))
        shape([(20, 8), (-20, 8), (-20, -8), (20, -8)], main)
        shape([(20, 7), (10, 7), (10, -7), (20, -7)], shade(color, -40))
        for side in (-4, 4):
            pygame.draw.line(surface, dark, at(-6, side, aim), at(22, side, aim), max(2, int(3 * scale)))


# ---------------------------------------------------------------------------
# The battle screen
# ---------------------------------------------------------------------------
class BattleView:
    def __init__(self, battle, name, players=None):
        """players: online, a function that gives the name of a player."""
        self.b, self.name, self.players = battle, name, players
        self.cam = [0.0 if battle.my_side == BLUE else battle.map.width - WIDTH, battle.map.height / 2 - HEIGHT / 2]
        self.paused = False
        self.looking = None          # the troop you are thinking of taking over
        self.ground = self.paint_ground()
        self.tints = {}
        for side, color in ((BLUE, SIDES[0]), (RED, SIDES[1]), (None, (0, 0, 0))):
            tile = pygame.Surface((CELL, CELL), pygame.SRCALPHA)
            tile.fill((*color, 46 if side is not None else 0))
            self.tints[side] = tile

    def paint_ground(self):
        """Paint the whole battlefield once, so that each frame only copies the part in view."""
        m = self.b.map
        a, b, rock, rock_top, water, _ = THEMES[m.theme]
        g = pygame.Surface((m.width, m.height)).convert()
        g.fill(a)
        for x in range(m.cols * 2):
            for y in range(m.rows * 2):
                if (x * 7 + y * 13 + x * y) % 5 < 2:
                    g.fill(b, (x * TILE, y * TILE, TILE, TILE))
                if (x * 31 + y * 17 + x * y * 3) % 11 == 0 and (x, y) not in m.blocks:
                    spot = (x * TILE + (x * 37 + y * 11) % 60 + 10, y * TILE + (y * 29 + x * 7) % 60 + 10)
                    pygame.draw.circle(g, shade(a, -16), spot, 7 + (x + y) % 6)
        for (x, y), kind in m.blocks.items():
            box = pygame.Rect(x * TILE, y * TILE, TILE, TILE)
            if kind == "water":
                pygame.draw.rect(g, water, box)
                pygame.draw.line(g, shade(water, 26), (box.x + 14, box.y + 28), (box.x + 44, box.y + 28), 3)
                pygame.draw.line(g, shade(water, 26), (box.x + 34, box.y + 54), (box.x + 64, box.y + 54), 3)
            else:
                pygame.draw.rect(g, shade(a, -34), box.move(10, 10))
        for (x, y), kind in m.blocks.items():
            if kind == "rock":
                pygame.draw.rect(g, rock, (x * TILE, y * TILE, TILE, TILE))
                pygame.draw.rect(g, rock_top, (x * TILE + 9, y * TILE + 9, TILE - 18, TILE - 18), border_radius=8)
        for side in (BLUE, RED):                               # headquarters
            x, y = m.centers[side]
            pygame.draw.rect(g, shade(SIDES[side], -110), (x - 130, y - 200, 260, 400), border_radius=16)
            pygame.draw.rect(g, SIDES[side], (x - 130, y - 200, 260, 400), 4, border_radius=16)
            write(g, "HQ", 40, x, y - 24, LIGHT[side], "center")
        return g

    def to_world(self, pos):
        return pos[0] + self.cam[0], pos[1] + self.cam[1]

    def controls(self, special):
        keys, mouse = pygame.key.get_pressed(), pygame.mouse.get_pressed()
        return {
            "move": (int(keys[pygame.K_d] or keys[pygame.K_RIGHT]) - int(keys[pygame.K_a] or keys[pygame.K_LEFT]),
                     int(keys[pygame.K_s] or keys[pygame.K_DOWN]) - int(keys[pygame.K_w] or keys[pygame.K_UP])),
            "aim": self.to_world(pygame.mouse.get_pos()), "fire": bool(mouse[0]), "special": special or bool(mouse[2]),
        }

    def cycle(self, step):
        """Look at the next of your troops. The computer flies yours meanwhile."""
        crew = [u for u in self.b.units if u.side == self.b.my_side and (not u.player or u.player == self.b.mine)]
        now = self.looking or self.b.me
        if crew:
            self.looking = crew[(crew.index(now) + step) % len(crew)] if now in crew else crew[0]

    def take_over(self):
        if self.looking is not None:
            self.b.take_over(self.looking)
            self.looking = None

    def update(self, special):
        b, m = self.b, self.b.map
        b.update({b.mine: self.controls(special)} if b.me and self.looking is None and not self.paused else None)
        if self.looking is not None and self.looking.player not in (0, b.mine):
            self.looking = None                                # a friend was faster
        if self.looking is not None and not self.looking.alive:
            self.looking = None
            self.cycle(1)
        u = self.looking or b.me
        if u:
            look = 150 if u.type.plane else 60                 # look ahead, further in fast planes
            tx, ty = u.x + math.cos(u.aim) * look, u.y + math.sin(u.aim) * look
        else:                                                  # while waiting: look around with WASD
            keys = self.controls(False)["move"]
            tx, ty = self.cam[0] + WIDTH / 2 + keys[0] * 180, self.cam[1] + HEIGHT / 2 + keys[1] * 180
        for i, (t, size, view) in enumerate(((tx, m.width, WIDTH), (ty, m.height, HEIGHT))):
            want = max(-60, min(size - view + 60, t - view / 2))
            self.cam[i] += (want - self.cam[i]) * 0.1

    def draw(self, s):
        b, m, (cx, cy) = self.b, self.b.map, (int(self.cam[0]), int(self.cam[1]))
        s.fill(INK)
        s.blit(self.ground, (-cx, -cy))
        for cell, n in m.area_of.items():
            x, y = cell[0] * CELL - cx, cell[1] * CELL - cy
            if n > 1 and b.areas[n].owner is not None and -CELL < x < WIDTH and -CELL < y < HEIGHT:
                s.blit(self.tints[b.areas[n].owner], (x, y))
        for i, j, p, q in m.edges:
            if -CELL < p[0] - cx < WIDTH + CELL and -CELL < p[1] - cy < HEIGHT + CELL:
                a, c = b.areas[i].owner, b.areas[j].owner
                color = SIDES[a] if a == c and a is not None else (238, 238, 232)
                pygame.draw.line(s, color, (p[0] - cx, p[1] - cy), (q[0] - cx, q[1] - cy), 3)
        for a in b.capturable():
            self.draw_flag(s, a, a.center[0] - cx, a.center[1] - cy)
        for side in (BLUE, RED):                               # the turrets of the headquarters
            for x, y in b.hq_turrets(side):
                near = min((u for u in b.units if u.side != side), key=lambda u: u.far(x, y), default=None)
                aim = math.atan2(near.y - y, near.x - x) if near else math.pi * side
                pygame.draw.circle(s, INK, (x - cx, y - cy), 20)
                pygame.draw.circle(s, SIDES[side], (x - cx, y - cy), 20, 3)
                pygame.draw.line(s, LIGHT[side], (x - cx, y - cy), (x - cx + math.cos(aim) * 28, y - cy + math.sin(aim) * 28), 7)
        for u in sorted(b.units, key=lambda u: u.type.kind != "ground"):
            self.draw_troop(s, u, u.x - cx, u.y - cy)
        for shot in b.shots:
            x, y = shot.x - cx, shot.y - cy
            if -20 < x < WIDTH + 20 and -20 < y < HEIGHT + 20:
                tail = 26 if shot.homing else 12
                pygame.draw.line(s, LIGHT[shot.owner.side], (x, y), (x - math.cos(shot.angle) * tail, y - math.sin(shot.angle) * tail), 5 if shot.splash or shot.homing else 3)
        for bomb in b.bombs:
            pygame.draw.circle(s, (24, 26, 30), (bomb.x - cx, bomb.y - cy), 4 + bomb.fall // 5)
        for x, y, age, size in b.booms:
            r = int(size * (0.35 + age / 40))
            pygame.draw.circle(s, (255, 168, 70), (x - cx, y - cy), r, max(1, 14 - age // 2))
            pygame.draw.circle(s, (255, 236, 170), (x - cx, y - cy), max(1, int(r * (1 - age / 28) * 0.6)))
        self.draw_hud(s)

    def draw_flag(self, s, a, x, y):
        if not (-80 < x < WIDTH + 80 and -80 < y < HEIGHT + 80):
            return
        color = NEUTRAL if a.owner is None else SIDES[a.owner]
        pygame.draw.circle(s, INK, (x, y), 30)
        pygame.draw.circle(s, color, (x, y), 30, 3)
        if abs(a.control) > 0.02:
            side = BLUE if a.control > 0 else RED
            pygame.draw.arc(s, LIGHT[side], (x - 38, y - 38, 76, 76), math.pi / 2, math.pi / 2 + math.tau * abs(a.control), 6)
        write(s, a.value, 22, x, y - 16, WHITE, "center")      # what the area is worth
        tag(s, a.name, 14, x, y + 42, WHITE if a.owner is None else LIGHT[a.owner], "center")
        for i in range(a.strength):                            # pips show how strong a held area is
            pygame.draw.circle(s, GOLD, (x - 12 + i * 12, y + 17), 4)
        if a.contested and self.b.tick // 15 % 2:
            tag(s, "CONTESTED", 15, x, y - 62, ORANGE, "center")

    def draw_troop(self, s, u, x, y):
        if not (-60 < x < WIDTH + 60 and -60 < y < HEIGHT + 60):
            return
        if u.type.kind != "ground":                            # shadow: planes fly higher
            high = 26 if u.type.plane else 14
            pygame.draw.ellipse(s, shade(THEMES[self.b.map.theme][0], -40), (x - 18 + high, y - 9 + high, 36, 18))
        draw_unit(s, u.type.key, x, y, u.heading, u.aim, SIDES[u.side], self.b.tick, u.flash > 0)
        if u.shield > 0:
            pygame.draw.circle(s, (190, 226, 255), (x, y), u.type.size + 14, 2)
        if u is self.b.me:
            pygame.draw.circle(s, GOLD, (x, y), u.type.size + 9, 2)
        if self.players and u.player:
            tag(s, self.players(u.player), 13, x, y - u.type.size - 32, GOLD if u is self.b.me else WHITE, "center")
        if u is self.looking:
            pygame.draw.circle(s, WHITE, (x, y), u.type.size + 16 + 3 * math.sin(self.b.tick * 0.15), 3)
        if u.soldier is not None and u.side == RED:
            tag(s, "ACE " + u.soldier.name, 13, x, y - u.type.size - 32, ORANGE, "center")
        elif u.soldier is not None and u.soldier.rank:
            stars(s, u.soldier.rank, x - (u.soldier.rank - 1) * 6, y - u.type.size - 18, 5)
        width = u.type.size * 2
        pygame.draw.rect(s, (40, 20, 20), (x - width / 2, y + u.type.size + 12, width, 5))
        frac = max(0, u.hp / u.type.hp)
        pygame.draw.rect(s, GREEN if frac > 0.35 else ORANGE, (x - width / 2, y + u.type.size + 12, width * frac, 5))

    def news(self, text, side, event):
        """Online, everyone reads the news from their own side."""
        if event is None or not self.players:
            return text
        kind, a, b, c, d = event
        if kind == 1:
            return f"{'We' if side == self.b.my_side else 'The enemy'} captured {self.b.map.names[b]}"
        if kind == 2:
            return text

        def who(player, troop):
            name = TYPES[ORDER[troop]].name if troop < len(ORDER) else "turret"
            return ("you" if player == self.b.mine else f"{self.players(player)}'s {name}") if player else "a " + name
        text = f"{who(a, b)} destroyed {who(c, d)}"
        return text[0].upper() + text[1:]

    def draw_hud(self, s):
        b = self.b
        us = b.my_side
        # Domination bars
        pygame.draw.rect(s, PANEL, (WIDTH // 2 - 310, 8, 620, 62), border_radius=10)
        for side in (BLUE, RED):
            frac = min(1, b.points[side] / GOAL)
            left = WIDTH // 2 - 298 if side == BLUE else WIDTH // 2 + 38
            pygame.draw.rect(s, INK, (left, 18, 260, 18), border_radius=5)
            w = int(260 * frac)
            pygame.draw.rect(s, SIDES[side], (left if side == BLUE else left + 260 - w, 18, w, 18), border_radius=5)
            write(s, f"{int(b.points[side])}", 14, left + 130, 19, WHITE, "center")
            write(s, f"{'Your' if side == us else 'Enemy'} troops: {b.troops_left(side)}", 15, left + 130, 43, LIGHT[side], "center")
        write(s, GOAL, 16, WIDTH // 2, 18, GOLD, "center")
        write(s, "TO WIN", 11, WIDTH // 2, 38, DIM, "center")
        if b.sweep:
            side = b.capturable()[0].owner
            tag(s, f"{'You hold' if side == us else 'The enemy holds'} every area! {'Victory' if side == us else 'Defeat'} in {(SWEEP_TIME - b.sweep) / 60:.0f}s",
                24, WIDTH // 2, 84, GOLD if side == us else ORANGE, "center")
        # Bonuses
        active = b.bonuses(us)
        for i, (need, name) in enumerate(BONUSES):
            tag(s, f"{int(need * 100)}%  {name}", 14, 14, 12 + i * 19, GREEN if active[i] else DIM)
        tag(s, f"You hold {int(b.share(us) * 100)}% of the map's value", 14, 14, 12 + len(BONUSES) * 19, WHITE)
        foes = [name.split(":")[0] for on, (_, name) in zip(b.bonuses(1 - us), BONUSES) if on]
        if foes:
            tag(s, "Enemy has: " + ", ".join(foes), 14, 14, 31 + len(BONUSES) * 19, LIGHT[1 - us])
        for i, (text, side, _, event) in enumerate(b.feed):
            tag(s, self.news(text, side, event), 15, WIDTH - 14, 14 + i * 20, LIGHT[side] if side is not None else WHITE, "right")
        # Minimap
        scale = 200 / max(b.map.width, b.map.height)
        mw, mh = b.map.width * scale, b.map.height * scale
        mx, my = WIDTH - mw - 14, HEIGHT - mh - 14
        pygame.draw.rect(s, INK, (mx - 4, my - 4, mw + 8, mh + 8))
        for (x, y), n in b.map.area_of.items():
            color = shade(NEUTRAL, -90) if b.areas[n].owner is None else shade(SIDES[b.areas[n].owner], -60)
            pygame.draw.rect(s, color, (mx + x * CELL * scale, my + y * CELL * scale, CELL * scale + 1, CELL * scale + 1))
        for _, _, p, q in b.map.edges:
            pygame.draw.line(s, INK, (mx + p[0] * scale, my + p[1] * scale), (mx + q[0] * scale, my + q[1] * scale))
        for a in b.capturable():
            write(s, a.value, 12, mx + a.center[0] * scale, my + a.center[1] * scale - 7, GOLD if a.value == 3 else WHITE, "center")
        for u in b.units:
            pygame.draw.circle(s, WHITE if u is b.me else LIGHT[u.side], (mx + u.x * scale, my + u.y * scale), 4 if u is b.me else 3)
        pygame.draw.rect(s, LINE, (mx + self.cam[0] * scale, my + self.cam[1] * scale, WIDTH * scale, HEIGHT * scale), 1)
        # You
        if self.looking is not None and b.winner is None:
            t, u = self.looking.type, self.looking
            pygame.draw.rect(s, PANEL, (WIDTH // 2 - 270, HEIGHT - 104, 540, 90), border_radius=10)
            pygame.draw.rect(s, WHITE, (WIDTH // 2 - 270, HEIGHT - 104, 540, 90), 2, border_radius=10)
            write(s, f"{b.title(u)}   {int(u.hp)} / {t.hp}{'   (yours)' if u is b.me else ''}", 22, WIDTH // 2, HEIGHT - 96, WHITE, "center")
            pygame.draw.rect(s, INK, (WIDTH // 2 - 150, HEIGHT - 66, 300, 10))
            pygame.draw.rect(s, GREEN, (WIDTH // 2 - 150, HEIGHT - 66, 300 * max(0, u.hp / t.hp), 10))
            write(s, "TAB: next troop     SPACE: take over     ESC: cancel", 16, WIDTH // 2, HEIGHT - 46, GOLD, "center")
        elif b.me:
            t, u = b.me.type, b.me
            pygame.draw.rect(s, PANEL, (14, HEIGHT - 84, 560, 70), border_radius=10)
            write(s, f"{b.title(u)}   {int(u.hp)} / {t.hp}", 20, 28, HEIGHT - 78)
            if u.soldier is not None:
                stars(s, u.soldier.rank, 520, HEIGHT - 66)
            pygame.draw.rect(s, INK, (28, HEIGHT - 52, 300, 10))
            pygame.draw.rect(s, GREEN, (28, HEIGHT - 52, 300 * max(0, u.hp / t.hp), 10))
            if t.special:
                write(s, f"{t.special.upper()} {'READY' if u.special <= 0 else str(int(u.special // 60) + 1) + 's'}", 15, 342, HEIGHT - 56, GOLD if u.special <= 0 else DIM)
            write(s, t.controls + ", TAB switch troop, P " + ("menu" if self.players else "pause"), 13, 28, HEIGHT - 36, DIM)
        elif b.winner is None:
            self.draw_picker(s)

    def card(self, i):
        return pygame.Rect(WIDTH // 2 - 600 + i * 198, HEIGHT - 250, 188, 170)

    def draw_picker(self, s):
        """Choose your next troop."""
        b, us = self.b, self.b.my_side
        have = total(b.reserves[us])
        text = "Click a card or press 1-5, or TAB to take over a troop in the field" if b.me_wait <= 0 else f"Next troop in {b.me_wait / 60:.0f}s"
        if not have:
            text = "No troops left in reserve. Press TAB to take over one in the field"
        tag(s, text, 24, WIDTH // 2 - 110, HEIGHT - 290, GOLD, "center")
        for i, k in enumerate(ORDER):
            t, r, on = b.types[us][k], self.card(i), b.reserves[us][k] > 0 and b.me_wait <= 0
            pygame.draw.rect(s, PANEL, r, border_radius=10)
            pygame.draw.rect(s, GOLD if on and r.collidepoint(pygame.mouse.get_pos()) else LINE, r, 2, border_radius=10)
            draw_unit(s, k, r.centerx, r.y + 48, -math.pi / 2, -math.pi / 2, SIDES[us] if on else (80, 86, 100), b.tick)
            write(s, f"{i + 1}. {t.name}", 17, r.centerx, r.y + 92, WHITE if on else DIM, "center")
            write(s, f"{b.reserves[us][k]} left", 16, r.centerx, r.y + 114, GOLD if on else DIM, "center")
            if us == BLUE and b.crews.get(k):                                 # who you would get
                who = b.crews[k][0]
                box = write(s, "Next: " + who.name, 12, r.centerx, r.y + 6, WHITE if on else DIM, "center")
                stars(s, who.rank, box.right + 9, r.y + 13, 4)
            for j, line in enumerate(wrap(t.good, 27)[:2]):
                write(s, line, 12, r.centerx, r.y + 136 + j * 14, DIM, "center")


def wrap(text, width):
    lines = [""]
    for word in text.split():
        if len(lines[-1]) + len(word) > width:
            lines.append("")
        lines[-1] = (lines[-1] + " " + word).strip()
    return lines


# ---------------------------------------------------------------------------
# Versus battles online. The host's game runs the battle. Guests send their controls and draw what comes back.
# copper_net carries the messages (see docs/MULTIPLAYER.md). Only numbers are sent, never text.
# ---------------------------------------------------------------------------
BATTLEFIELDS = [                  # name, look, map number: maps on which both sides won about equally often in tests
    ("Green Valley", "Plains", 10), ("Deep Woods", "Forest", 28), ("Dust Bowl", "Desert", 4),
    ("Fire Ridge", "Volcanic", 18), ("Long Beach", "Coast", 37), ("Steel City", "City", 14),
]
VERSUS_ARMY = {"heli": 6, "fighter": 6, "bomber": 3, "tank": 4, "flak": 5}     # for each side
VERSUS_FIELD = 6                  # troops of each side at once, players included
WHYS = ["", "domination", "no troops left", "every area captured"]
REASONS = {"domination": "Won by domination points", "no troops left": "One side ran out of troops", "every area captured": "Every area was captured"}
MOST_SHOTS = 160                  # in one message


def versus_map(field):
    _, theme, seed = BATTLEFIELDS[field]
    return BattleMap(seed, 22, 14, 12, theme)


def share_out(ids, number=1):
    """Players take turns: the host is blue, the second red, the third blue, the fourth red. Every rematch swaps the sides."""
    return {pid: (i + number + 1) % 2 for i, pid in enumerate(sorted(ids))}


def make_snapshot(b, number, field):
    """Everything a guest needs to draw this moment."""
    turn = lambda a: int(a * 100) % 628
    return {
        "g": number, "f": field, "t": b.tick, "w": 0 if b.winner is None else b.winner + 1, "y": WHYS.index(b.why) if b.why in WHYS else 0, "z": b.sweep,
        "p": [int(v) for v in b.points], "r": [[b.reserves[side][k] for k in ORDER] for side in (BLUE, RED)],
        "s": [[pid, seat.side, max(0, math.ceil(seat.wait)), seat.unit.uid if seat.unit else 0] for pid, seat in b.seats.items()],
        "u": [[u.uid, ORDER.index(u.type.key), u.side, int(u.x), int(u.y), int(u.vx * 10), int(u.vy * 10), turn(u.heading), turn(u.aim),
               math.ceil(u.hp), u.player, u.shield, u.flash, int(u.special)] for u in b.units],
        "a": [[0 if a.owner is None else a.owner + 1, int(a.control * 100), min(a.held, HOLD_TIMES[2]), int(a.contested)] for a in b.capturable()],
        "h": [[int(h.x), int(h.y), turn(h.angle), h.owner.side, 2 if h.homing is not None else 1 if h.splash else 0, int(h.speed)] for h in b.shots[-MOST_SHOTS:]],
        "b": [[int(o.x), int(o.y), int(o.vx * 10), int(o.vy * 10), o.fall] for o in b.bombs[-40:]],
        "x": [[int(v) for v in boom] for boom in b.booms[-30:]],
        "e": [[2 if side is None else side, left, *event] for _, side, left, event in b.feed if event is not None],
    }


def read_snapshot(data, my_id):
    """Check a message from the host completely before using any of it. Returns None if anything is wrong."""
    def rows(value, limits, most):
        if not isinstance(value, list) or len(value) > most:
            raise ValueError
        out = []
        for row in value:
            if not isinstance(row, list) or len(row) != len(limits):
                raise ValueError
            out.append([int(copper_net.number(v, lo, hi)) for v, (lo, hi) in zip(row, limits)])
        return out
    place, turn, side, speed, kind = (0, 10000), (0, 628), (0, 1), (-300, 300), (0, len(ORDER) - 1)
    try:
        got = {key: int(copper_net.number(data[key], 0, most)) for key, most in
               (("g", 10 ** 6), ("f", len(BATTLEFIELDS) - 1), ("t", 10 ** 9), ("w", 2), ("y", len(WHYS) - 1), ("z", SWEEP_TIME))}
        got["p"] = rows([data["p"]], [(0, 9999)] * 2, 1)[0]
        got["r"] = rows(data["r"], [(0, 99)] * len(ORDER), 2)
        got["s"] = rows(data["s"], [(1, 4), side, (0, 999), (0, 9999)], 4)
        got["u"] = rows(data["u"], [(1, 9999), kind, side, place, place, speed, speed, turn, turn, (0, 5000), (0, 4), (0, 999), (0, 9), (0, 999)], 40)
        got["a"] = rows(data["a"], [(0, 2), (-100, 100), (0, HOLD_TIMES[2]), (0, 1)], 26)
        got["h"] = rows(data["h"], [place, place, turn, side, (0, 2), (0, 40)], MOST_SHOTS)
        got["b"] = rows(data["b"], [place, place, speed, speed, (0, 60)], 40)
        got["x"] = rows(data["x"], [place, place, (0, 28), (0, 400)], 30)
        got["e"] = rows(data["e"], [(0, 2), (0, 300), (0, 2), (0, 4), (0, 25), (0, 4), (0, 9)], 5)
    except (KeyError, TypeError, ValueError, OverflowError):
        return None
    good = len(got["r"]) == 2 and any(seat[0] == my_id for seat in got["s"]) and len({u[0] for u in got["u"]}) == len(got["u"])
    return got if good and all(kind != 0 or d < len(ORDER) for _, _, kind, _, _, _, d in got["e"]) else None


class RemoteBattle(Battle):
    """A guest's copy of the battle. It is drawn like any other, but the host decides what happens."""

    def __init__(self, room, snapshot):
        super().__init__(versus_map(snapshot["f"]), VERSUS_ARMY, VERSUS_ARMY, 0.85, VERSUS_FIELD, seats={})
        self.room, self.mine, self.number, self.field_number = room, room.my_id, snapshot["g"], snapshot["f"]
        self.newer = None                       # the first message of a rematch
        self.last = None
        self.frame = self.specials = self.picks = self.pick_kind = self.takes = self.take_uid = 0
        self.apply(snapshot)

    def pick(self, kind, pid=None):
        if self.me is None and self.me_wait <= 0 and self.reserves[self.my_side][kind] > 0:
            self.picks, self.pick_kind = self.picks + 1, ORDER.index(kind)

    def take_over(self, u, pid=None):
        self.takes, self.take_uid = self.takes + 1, u.uid

    def message(self, inp):
        """What this player is doing. Single presses are sent as counts, so none gets lost."""
        self.frame = (self.frame + 1) % 100000
        if inp is not None and inp["special"]:
            self.specials += 1
        now = inp or {"move": (0, 0), "aim": (0, 0), "fire": False}
        return {"n": self.frame, "l": int(inp is None), "m": list(now["move"]), "a": [int(v) for v in now["aim"]], "f": int(now["fire"]),
                "p": [self.specials, self.picks, self.pick_kind, self.takes, self.take_uid]}

    def apply(self, got):
        self.tick, self.points, self.sweep = got["t"], got["p"], got["z"]
        if self.winner is None and got["w"]:
            self.winner, self.why = got["w"] - 1, WHYS[got["y"]]
        self.reserves = [dict(zip(ORDER, row)) for row in got["r"]]
        old, self.units = {u.uid: u for u in self.units}, []
        for uid, kind, side, x, y, vx, vy, heading, aim, hp, player, shield, flash, special in got["u"]:
            u = old.get(uid)
            if u is None or u.type is not TYPES[ORDER[kind]] or u.side != side or u.far(x, y) > 260:
                u = Unit(TYPES[ORDER[kind]], side, x, y)
                u.uid, u.heading, u.aim = uid, heading / 100, aim / 100
            u.hp, u.player, u.shield, u.flash, u.special = hp, player, shield, flash, special
            u.host = [x, y, heading / 100, aim / 100]
            if player == self.mine:                            # we fly a little ahead of the host: drift back gently
                u.x += (x - u.x) * 0.12
                u.y += (y - u.y) * 0.12
                u.heading += ((heading / 100 - u.heading + math.pi) % math.tau - math.pi) * 0.1
            else:
                u.vx, u.vy = vx / 10, vy / 10
                u.speed = math.hypot(u.vx, u.vy)
            self.units.append(u)
        for u in old.values():
            u.alive = u in self.units
        by_uid = {u.uid: u for u in self.units}
        self.seats = {}
        for pid, side, wait, uid in got["s"]:
            seat = self.seats[pid] = Seat(side)
            seat.unit, seat.wait = by_uid.get(uid), wait
        for a, (owner, control, held, contested) in zip(self.capturable(), got["a"]):
            a.owner, a.control, a.held, a.contested = owner - 1 if owner else None, control / 100, held, bool(contested)
        self.shots = [Shot(TurretGun(side), x, y, angle / 100, 0, speed, 600, style == 1, None, True if style == 2 else None) for x, y, angle, side, style, speed in got["h"]]
        self.bombs = [Bomb(None, x, y, vx / 10, vy / 10) for x, y, vx, vy, _ in got["b"]]
        for bomb, row in zip(self.bombs, got["b"]):
            bomb.fall = row[4]
        self.booms = got["x"]
        self.feed = [["A player left. The computer takes over.", None if side == 2 else side, left, tuple(event)] for side, left, *event in got["e"]
                     if event[0] != 1 or event[2] < len(self.areas)]

    def update(self, inputs=None):
        """Called every frame: use a new message if there is one, otherwise keep everything moving."""
        inp = (inputs or {}).get(self.mine)
        self.room.send(self.message(inp))
        data = self.room.state()
        if data is not None and data is not self.last:
            self.last = data
            got = read_snapshot(data, self.mine)
            if got and got["g"] != self.number:
                self.newer = got
            elif got:
                self.apply(got)
        elif self.room.quiet_seconds < 0.5 and self.winner is None:
            for h in self.shots:
                h.x += math.cos(h.angle) * h.speed
                h.y += math.sin(h.angle) * h.speed
            for o in self.bombs:
                o.x, o.y, o.fall = o.x + o.vx, o.y + o.vy, max(0, o.fall - 1)
            self.booms = [[x, y, age + 1, size] for x, y, age, size in self.booms if age < 28]
        if self.room.quiet_seconds > 1 or self.winner is not None:
            return
        self.tick += 1
        for u in self.units:
            if u.player == self.mine and inp is not None:
                self.steer(u, inp)
                continue
            u.x, u.y = u.x + u.vx, u.y + u.vy
            u.host[0] += u.vx
            u.host[1] += u.vy
            u.x += (u.host[0] - u.x) * 0.15                     # glide to where the host says it is
            u.y += (u.host[1] - u.y) * 0.15
            u.heading += ((u.host[2] - u.heading + math.pi) % math.tau - math.pi) * 0.3
            u.aim += ((u.host[3] - u.aim + math.pi) % math.tau - math.pi) * 0.3


class GuestInput:
    """Host side: turns one guest's messages into game input, trusting nothing."""

    def __init__(self):
        self.seen, self.frame, self.quiet = [0, 0, 0], None, 0

    def read(self, data):
        """Returns their controls (None: the computer flies), the troop they picked, and the number of the troop they take over."""
        num = copper_net.number
        frame = num(data.get("n"), 0, 100000, 0)
        self.quiet = self.quiet + 1 if frame == self.frame else 0
        self.frame = frame
        inp = kind = uid = None
        p, m, a = data.get("p"), data.get("m"), data.get("a")
        if not (isinstance(p, list) and len(p) == 5 and isinstance(m, list) and len(m) == 2 and isinstance(a, list) and len(a) == 2):
            return None, None, None
        p = [int(num(v, 0, 10 ** 6)) for v in p]
        special, picked, took = (new != old for new, old in zip((p[0], p[1], p[3]), self.seen))
        self.seen = [p[0], p[1], p[3]]
        if picked and p[2] < len(ORDER):
            kind = ORDER[p[2]]
        if took:
            uid = p[4]
        if data.get("l") != 1 and self.quiet < 60:             # a guest who went silent is flown by the computer
            inp = {"move": tuple(num(v, -1, 1) for v in m), "aim": tuple(num(v, -2000, 12000) for v in a), "fire": data.get("f") == 1, "special": special}
        return inp, kind, uid


class HostedBattle(Battle):
    """The host's side: runs the battle for everyone and sends it out."""

    def __init__(self, room, field, number, guests):
        super().__init__(versus_map(field), VERSUS_ARMY, VERSUS_ARMY, 0.85, VERSUS_FIELD, seats=share_out([1, *guests], number))
        self.room, self.guests, self.number, self.field_number, self.frame = room, guests, number, field, 0

    def update(self, inputs=None):
        here = {p["id"] for p in self.room.players}
        for pid in [pid for pid in self.guests if pid not in here]:
            del self.guests[pid]
            self.leave(pid)
        inputs, sent = dict(inputs or {}), self.room.inputs()
        for pid, guest in self.guests.items():
            if pid not in sent:
                continue
            inp, kind, uid = guest.read(sent[pid])
            if kind is not None:
                self.pick(kind, pid)
            if uid is not None:
                u = next((u for u in self.units if u.uid == uid), None)
                if u is not None:
                    self.take_over(u, pid)
            if inp is not None:
                inputs[pid] = inp
        super().update(inputs)
        self.frame += 1
        if self.frame % 3 == 0:
            self.room.send(make_snapshot(self, self.number, self.field_number))


class Online:
    """The screens around versus battles: the lobby, rematches, and what to do when somebody leaves."""

    def __init__(self, game):
        self.game, self.lobby, self.room, self.field = game, None, None, 0
        self.arrows = []                     # where to click to change the battlefield: [(rect, step)]

    def open(self):
        self.game.message = ""
        self.lobby = copper_net.Lobby("dominion", VERSION, max_players=4, title="DOMINION VERSUS")
        self.game.go("lobby")

    def handle(self, event):
        hosting = self.lobby.page == "choose" or self.lobby.room is not None and self.lobby.room.is_host
        step = 0
        if hosting and event.type == pygame.KEYDOWN:
            step = (event.key in (pygame.K_RIGHT, pygame.K_d)) - (event.key in (pygame.K_LEFT, pygame.K_a))
        elif hosting and event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            step = next((way for rect, way in self.arrows if rect.collidepoint(event.pos)), 0)
        if step:
            self.field = (self.field + step) % len(BATTLEFIELDS)
        else:
            self.lobby.handle(event)

    def draw_lobby(self, s):
        """Also starts the battle when the host presses start."""
        lobby = self.lobby
        if lobby is None and self.room is not None:            # a guest waits for the first message
            if self.room.closed:
                return self.leave(self.room.message)
            s.fill(INK)
            write(s, "The battle is starting...", 30, WIDTH // 2, 350, WHITE, "center")
            data = self.room.state()
            got = read_snapshot(data, self.room.my_id) if data is not None else None
            return self.join(got) if got else None
        if lobby.finished:
            self.lobby = None
            self.game.go("title")
            return self.game.draw_title(s)
        if lobby.ready:
            self.room, self.lobby = lobby.room, None
            if self.room.is_host:
                self.guests = {p["id"]: GuestInput() for p in self.room.players if p["id"] != 1}
                self.number = 0
                self.fight()
            return
        lobby.draw(s)
        room = lobby.room
        self.arrows = []
        if lobby.page == "choose" or room is not None and room.is_host:
            y = 530 if lobby.page == "choose" else 598         # clear of the lobby's own messages
            write(s, f"Battlefield:  {BATTLEFIELDS[self.field][0]}", 19, WIDTH // 2, y, GOLD, "center")
            for x, way in ((WIDTH // 2 - 170, -1), (WIDTH // 2 + 170, 1)):
                rect = pygame.Rect(x - 20, y - 6, 40, 34)
                pygame.draw.rect(s, (38, 44, 58), rect, border_radius=6)
                pygame.draw.polygon(s, GOLD, [(x + 7 * way, y + 11), (x - 5 * way, y + 3), (x - 5 * way, y + 19)])
                self.arrows.append((rect, way))
        if room is not None and room.players:
            sides = share_out(p["id"] for p in room.players)
            for side, x in ((BLUE, WIDTH // 2 - 200), (RED, WIDTH // 2 + 200)):
                names = [p["name"] for p in room.players if sides[p["id"]] == side]
                write(s, f"{'BLUE' if side == BLUE else 'RED'}: {', '.join(names) or 'computer'}", 17, x, 634, LIGHT[side], "center")

    def show(self, battle):
        self.game.view = BattleView(battle, BATTLEFIELDS[battle.field_number][0], self.room.name)
        self.game.end_wait = 0
        self.game.go("battle")

    def fight(self, step=0):
        """Host: begin a battle, or a rematch."""
        self.number += 1
        self.field = (self.field + step) % len(BATTLEFIELDS)
        self.show(HostedBattle(self.room, self.field, self.number, self.guests))

    def join(self, snapshot):
        self.show(RemoteBattle(self.room, snapshot))

    def keep_up(self):
        """Every frame of a battle. Returns False if the battle is over because the connection is gone."""
        if self.room.closed:
            self.leave(self.room.message)
            return False
        newer = getattr(self.game.view.b, "newer", None)
        if newer:
            self.join(newer)
        return True

    def leave(self, message=""):
        if self.room is not None:
            self.room.leave()
        self.room = self.game.view = None
        self.game.go("title")
        self.game.message = message

    def draw_end(self, s):
        add = self.game.buttons.add
        if self.room.is_host and self.game.end_wait > 40:
            add(s, (WIDTH // 2 - 330, 420, 320, 58), "Rematch", self.fight, size=24)
            add(s, (WIDTH // 2 + 10, 420, 320, 58), "Next battlefield", lambda: self.fight(1), size=24)
        elif not self.room.is_host:
            write(s, "The host can start a rematch, with swapped sides", 20, WIDTH // 2, 430, DIM, "center")
        add(s, (WIDTH // 2 - 150, 494, 300, 50), "Leave", self.leave, size=20, color=(120, 52, 48))

    def draw_wait(self, s):
        if not self.room.is_host and self.room.quiet_seconds > 2:
            tag(s, "Waiting for the host. Is their game still open and in front?", 22, WIDTH // 2, 130, ORANGE, "center")


# ---------------------------------------------------------------------------
# The game: which screen is showing, and what clicks do
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        self.screen = "title"        # "title", "map", "deploy", "battle", "report", "won"
        self.campaign = None
        self.buttons = Buttons()
        self.picked = None           # the territory being looked at
        self.bring = {}
        self.view = self.field = self.report = None
        self.sure = False            # asked "start over?" once already
        self.saves = copper_save.Saves("dominion") if copper_save else None
        self.loaded = self.saves is None      # looked for a saved campaign already
        self.saved = None
        self.online = Online(self)
        self.message = ""            # why the last online battle ended
        self.tick = 0
        self.running = True
        self.end_wait = 0

    # ---- actions ----
    def go(self, name):
        self.screen, self.sure = name, False

    def save(self):
        if self.saves is not None:
            self.saves.save("campaign", self.campaign.pack())

    def new_campaign(self):
        if self.saved is not None and not self.sure:
            self.sure = True
            return
        self.go("difficulty")

    def begin(self, difficulty):
        self.campaign, self.picked = Campaign(difficulty=difficulty), None
        self.saved = self.campaign
        self.save()
        self.go("map")

    def resume(self):
        self.campaign, self.picked = self.saved, None
        self.go("won" if self.campaign.won() else "map")

    def recruit(self, kind):
        if self.campaign.recruit(kind):
            self.save()

    def plan(self):
        self.bring = self.campaign.suggest(self.seen())
        self.field = self.campaign.battlefield(self.picked)
        self.go("deploy")

    def change(self, kind, n):
        c = self.campaign
        new = self.bring[kind] + n
        if 0 <= new <= c.army[kind] and total(self.bring) + n <= c.limit():
            self.bring[kind] = new

    def defending(self):
        a = self.campaign.attack
        return a is not None and self.picked is not None and self.picked.number == a["to"]

    def enemy(self):
        """The enemy troops in the battle being planned."""
        return self.campaign.attack["troops"] if self.defending() else self.picked.garrison

    def seen(self):
        """What the scouts know about them."""
        return self.campaign.seen_troops(self.picked)

    def first(self):
        self.campaign.vets_first = not self.campaign.vets_first
        self.save()

    def defend(self):
        self.picked = self.campaign.territories[self.campaign.attack["to"]]
        self.plan()

    def give_up(self):
        if not self.sure:
            self.sure = True
            return
        self.sure = False
        self.campaign.give_up()
        self.save()

    def buy(self, action, *what):
        if action(*what):
            self.save()

    def next_gun(self, kind):
        self.campaign.next_gun(kind)
        self.save()

    def start_battle(self):
        self.view = BattleView(self.campaign.battle(self.picked, self.bring, self.field), self.picked.name)
        self.end_wait = 0
        self.go("battle")

    def end_battle(self):
        self.report = self.campaign.finish_battle(self.picked, self.bring, self.view.b)
        self.save()
        self.view = self.picked = None
        self.go("report")

    def retreat(self):
        self.view.paused = False
        self.view.b.finish(RED, "you retreated")

    def after_report(self):
        self.go("won" if self.campaign.won() else "map")

    # ---- input ----
    def handle(self, event):
        special = False
        if self.screen == "lobby" and event.type != pygame.QUIT:
            self.online.handle(event)
            return False
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if not self.buttons.click(event.pos):
                if self.screen == "map":
                    self.click_map(event.pos)
                elif self.screen == "battle" and not self.view.paused and self.view.b.me is None and self.view.looking is None:
                    for i, k in enumerate(ORDER):
                        if self.view.card(i).collidepoint(event.pos):
                            self.view.b.pick(k)
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_F11 and not WEB:
                pygame.display.toggle_fullscreen()
            elif event.key == pygame.K_p and self.screen == "battle":
                self.view.looking = None
                self.view.paused = not self.view.paused and self.view.b.winner is None
            elif event.key == pygame.K_ESCAPE:
                if self.screen == "battle" and self.view.looking is not None:
                    self.view.looking = None
                elif self.screen == "battle":
                    self.view.paused = not self.view.paused and self.view.b.winner is None
                elif self.screen == "title":
                    self.running = WEB               # a web page has nowhere to quit to
                else:
                    self.go({"difficulty": "title", "deploy": "map", "upgrades": "map", "report": "won" if self.campaign.won() else "map"}.get(self.screen, "title"))
            elif self.screen == "battle" and event.key == pygame.K_SPACE:
                if self.view.looking is None:
                    special = True
                elif not self.view.paused:
                    self.view.take_over()
            elif self.screen == "battle" and event.key == pygame.K_TAB and not event.mod & (pygame.KMOD_META | pygame.KMOD_ALT):
                if not self.view.paused and self.view.b.winner is None:
                    self.view.cycle(-1 if event.mod & pygame.KMOD_SHIFT else 1)
            elif self.screen == "battle" and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER) and not self.view.paused:
                self.view.take_over()
            elif self.screen == "battle" and pygame.K_1 <= event.key <= pygame.K_5 and not self.view.paused:
                self.view.b.pick(ORDER[event.key - pygame.K_1])
        return special

    def map_cell(self, x, y):
        return 40 + x * 27, 118 + y * 31

    def click_map(self, pos):
        x, y = (pos[0] - 40) // 27, (pos[1] - 118) // 31
        self.picked = next((t for t in self.campaign.territories if (x, y) in t.cells), None)

    # ---- one frame ----
    def frame(self, special):
        self.tick += 1
        if not self.loaded and self.saves.ready:
            self.loaded, self.saved = True, Campaign.unpack(self.saves.load("campaign"))
        self.buttons.all = []
        getattr(self, "draw_" + self.screen)(screen, special) if self.screen == "battle" else getattr(self, "draw_" + self.screen)(screen)

    def draw_lobby(self, s):
        self.online.draw_lobby(s)

    def draw_title(self, s):
        s.fill(INK)
        for i, k in enumerate(ORDER * 3):
            x = (i * 173 + self.tick * (1.5 + i % 3 * 0.5)) % (WIDTH + 160) - 80
            draw_unit(s, k, x, 60 + i * 46, 0, 0, shade(SIDES[i % 2], -120), self.tick)
        write(s, "DOMINION", 96, WIDTH // 2, 130, WHITE, "center")
        write(s, "Conquer the continent, one territory at a time", 24, WIDTH // 2, 240, DIM, "center")
        if self.saved is not None:
            c = self.saved
            self.buttons.add(s, (WIDTH // 2 - 190, 330, 380, 64), "Continue campaign", self.resume, size=26)
            write(s, f"{c.rules.name}, turn {c.turn}, {len(c.owned())} of {len(c.territories)} territories", 16, WIDTH // 2, 400, DIM, "center")
        text = "New campaign" if not self.sure else "Erase the saved campaign and start over?"
        self.buttons.add(s, (WIDTH // 2 - 250 if self.sure else WIDTH // 2 - 190, 440, 500 if self.sure else 380, 64), text, self.new_campaign, self.loaded,
                         size=22 if self.sure else 26, color=(120, 52, 48) if self.sure else (44, 66, 104))
        if copper_net is not None:
            self.buttons.add(s, (WIDTH // 2 - 190, 530, 380, 64), "Versus battle online", self.online.open, size=26)
            write(s, "2 to 4 players. The computer fills both armies. Your campaign is not affected.", 16, WIDTH // 2, 602, DIM, "center")
        write(s, self.message, 18, WIDTH // 2, 640, ORANGE, "center")
        write(s, self.saves.message if self.saves else "", 14, WIDTH // 2, 690, DIM, "center")
        if not WEB:
            write(s, "F11: full screen     ESC: quit", 14, WIDTH // 2, 714, DIM, "center")

    def draw_difficulty(self, s):
        s.fill(INK)
        write(s, "HOW HARD SHOULD IT BE?", 44, WIDTH // 2, 90, WHITE, "center")
        for i, (key, d) in enumerate(DIFFICULTIES.items()):
            x = 80 + i * 380
            pygame.draw.rect(s, PANEL, (x, 190, 360, 380), border_radius=12)
            write(s, d.name, 34, x + 180, 212, GOLD, "center")
            for j, line in enumerate(wrap(d.note, 38)):
                write(s, line, 16, x + 180, 266 + j * 21, WHITE, "center")
            for j, (name, pair) in enumerate((("Enemy troops you can see", d.troops), ("Area values you can see", d.map), ("Counterattacks", d.counterattack))):
                write(s, name, 15, x + 22, 334 + j * 44, DIM)
                write(s, f"{pair[0]:.0%} at the border, {pair[1]:.0%} at the capital", 15, x + 22, 352 + j * 44)
            self.buttons.add(s, (x + 60, 496, 240, 52), "Start", lambda key=key: self.begin(key), size=22)
        write(s, "You cannot change this during a campaign.", 16, WIDTH // 2, 600, DIM, "center")
        self.buttons.add(s, (WIDTH // 2 - 90, 650, 180, 50), "Back", lambda: self.go("title"))

    def scouted(self, s, t, x, y):
        """What the scouts found out about the enemy: troops, their guns, and how many they missed."""
        c = self.campaign
        seen, all_of_them = c.seen_troops(t), c.attack["troops"] if c.attack and c.attack["to"] == t.number else t.garrison
        guns = c.territories[c.attack["from"]].guns if c.attack and c.attack["to"] == t.number else t.guns
        for i, k in enumerate(ORDER):
            write(s, f"{seen[k]}  {TYPES[k].name}", 15, x, y + i * 19, LIGHT[1] if seen[k] else DIM)
            write(s, GUNS[k][guns[k]].name if seen[k] else "", 13, x + 140, y + 1 + i * 19, ORANGE if guns[k] else DIM)
        missed = total(all_of_them) - total(seen)
        write(s, f"and {missed} that your scouts could not identify" if missed else "Your scouts saw everyone.", 14, x, y + 97, GOLD if missed else DIM)

    def draw_map(self, s):
        c = self.campaign
        s.fill((22, 44, 66))
        write(s, "THE CONTINENT", 34, 40, 20)
        near = c.connected()
        write(s, f"{c.rules.name}     Turn {c.turn}     {len(c.owned())} of {len(c.territories)} territories     Click a red territory next to yours to attack", 17, 40, 66, DIM)
        owner = {cell: t for t in c.territories for cell in t.cells}
        for (x, y), t in owner.items():
            px, py = self.map_cell(x, y)
            color = tuple((a * 2 + b) // 3 for a, b in zip(SIDES[t.owner], THEMES[t.theme][0]))
            if t.owner == 1 and not c.can_attack(t):
                color = shade(color, -55)
            if c.attack and t.number == c.attack["to"]:
                color = shade(color, 40 * math.sin(self.tick * 0.12))
            elif t is self.picked:
                color = shade(color, 12 + 14 * math.sin(self.tick * 0.12))
            pygame.draw.rect(s, color, (px, py, 27, 31))
        for (x, y), t in owner.items():
            px, py = self.map_cell(x, y)
            for (nx, ny), a, b in (((x + 1, y), (27, 0), (27, 31)), ((x - 1, y), (0, 0), (0, 31)), ((x, y + 1), (0, 31), (27, 31)), ((x, y - 1), (0, 0), (27, 0))):
                if owner.get((nx, ny)) is not t:
                    pygame.draw.line(s, INK, (px + a[0], py + a[1]), (px + b[0], py + b[1]), 3)
        for t in c.territories:
            px, py = self.map_cell(*t.center)
            write(s, t.name, 13, px + 13, py - 2, WHITE, "center")
            if t.owner:
                write(s, f"{total(t.garrison)} troops", 12, px + 13, py + 14, GOLD if t.number == c.capital else LIGHT[1], "center")
            elif t.number not in near:
                write(s, "cut off", 12, px + 13, py + 14, ORANGE, "center")
        # Your army and recruiting
        pygame.draw.rect(s, PANEL, (872, 20, 388, 348), border_radius=12)
        write(s, f"YOUR ARMY: {total(c.army)}", 22, 890, 32)
        write(s, f"{c.points} recruit points", 18, 1242, 35, GOLD, "right")
        for i, k in enumerate(ORDER):
            y, t = 74 + i * 57, TYPES[k]
            draw_unit(s, k, 916, y + 22, -math.pi / 2, -math.pi / 2, SIDES[0], self.tick, scale=0.7)
            write(s, f"{c.army[k]}  {t.name}", 18, 952, y + 4)
            write(s, t.good, 11, 952, y + 28, DIM)
            self.buttons.add(s, (1168, y - 2, 76, 28), f"+1  ({t.cost})", lambda k=k: self.recruit(k), c.points >= t.cost, 14)
        # The chosen territory
        pygame.draw.rect(s, PANEL, (872, 382, 388, 300), border_radius=12)
        t = self.picked
        if c.attack:
            t, source = c.territories[c.attack["to"]], c.territories[c.attack["from"]]
            write(s, f"{t.name} is under attack!", 24, 890, 394, ORANGE)
            write(s, f"{total(c.attack['troops'])} troops are coming from {source.name}", 16, 890, 430)
            self.scouted(s, t, 890, 454)
            self.buttons.add(s, (890, 574, 352, 44), "Choose defenders", self.defend, total(c.army) > 0, 21)
            self.buttons.add(s, (890, 626, 352, 44), "Really give up this territory?" if self.sure else "Give it up", self.give_up, size=17, color=(120, 52, 48))
        elif t is None:
            for i, line in enumerate(("Pick a territory to see who defends it.", "", f"You can bring {c.limit()} troops to a battle.", "Every territory connected to Port Haven adds", "one more, and recruit points after each battle.",
                                      "", "The enemy is stronger near its capital.", "Take the capital, and other garrisons", "stop replacing their losses.")):
                write(s, line, 16, 890, 400 + i * 24, DIM)
        else:
            write(s, t.name, 24, 890, 394, LIGHT[t.owner])
            write(s, t.theme + (", the enemy capital" if t.number == c.capital else ""), 15, 1242, 401, DIM, "right")
            if t.owner == 0:
                write(s, "This territory is yours.", 17, 890, 436, GREEN)
            else:
                write(s, f"Defended by {total(t.garrison)} troops", 17, 890, 430)
                self.scouted(s, t, 890, 456)
                zone, power = c.zone(t), c.strength(t)
                write(s, f"{zone[1]}: {'easy' if power < 0.3 else 'medium' if power < 0.6 else 'hard' if power < 1 else 'very hard'}{', starts with turrets' if zone[4] else ''}", 15, 890, 576, WHITE)
                if t.ace:
                    write(s, f"Ace: {t.ace[1]}", 15, 1242, 576, ORANGE, "right")
                if not c.can_attack(t):
                    write(s, "Too far away: conquer a neighbour first.", 16, 890, 616, ORANGE)
                elif not total(c.army):
                    write(s, "You need troops: recruit some first.", 16, 890, 616, ORANGE)
                else:
                    self.buttons.add(s, (890, 612, 352, 54), "Plan the attack", self.plan, size=22, color=(130, 54, 50))
        self.buttons.add(s, (1100, 696, 160, 44), "Main menu", lambda: self.go("title"), size=16)
        self.buttons.add(s, (872, 696, 216, 44), "Guns and upgrades", lambda: self.go("upgrades"), size=17)
        write(s, self.saves.message if self.saves else "This copy of the game can't save", 14, 40, 716, DIM)

    def draw_deploy(self, s):
        c, t, m = self.campaign, self.picked, self.field
        s.fill(INK)
        types, enemy, defending = c.types(), self.enemy(), self.defending()
        write(s, f"{'DEFEND' if defending else 'ATTACK ON'} {t.name.upper()}", 36, 40, 24)
        count, limit = total(self.bring), c.limit()
        write(s, f"Choose the troops to bring: {count} of {limit}", 22, 40, 78, GOLD if count == min(limit, total(c.army)) else WHITE)
        for i, k in enumerate(ORDER):
            y, u, mine = 122 + i * 92, types[k], c.guns[k]
            pygame.draw.rect(s, PANEL, (40, y, 720, 82), border_radius=10)
            draw_unit(s, k, 92, y + 41, -math.pi / 2, -math.pi / 2, SIDES[0], self.tick)
            write(s, u.name, 21, 146, y + 10)
            write(s, u.good, 14, 146, y + 36, DIM)
            write(s, u.controls, 12, 146, y + 57, DIM)
            self.buttons.add(s, (330, y + 5, 210, 28), GUNS[k][mine["use"]].name, lambda k=k: self.next_gun(k), len(mine["owned"]) > 1, 14)
            self.buttons.add(s, (560, y + 21, 44, 40), "-", lambda k=k: self.change(k, -1), self.bring[k] > 0, 26)
            write(s, self.bring[k], 28, 637, y + 14, WHITE, "center")
            write(s, f"of {c.army[k]}", 13, 637, y + 50, DIM, "center")
            self.buttons.add(s, (670, y + 21, 44, 40), "+", lambda k=k: self.change(k, 1), self.bring[k] < c.army[k] and count < limit, 26)
        # Battlefield preview
        scale, known = 440 / m.width, c.seen_areas(t, m)
        px, py = 800, 122
        for (x, y), n in m.area_of.items():
            color = shade(SIDES[n], -30) if n < 2 else shade(THEMES[m.theme][0], (n * 37 % 5 - 2) * 9)
            pygame.draw.rect(s, color, (px + x * CELL * scale, py + y * CELL * scale, CELL * scale + 1, CELL * scale + 1))
        for (x, y), kind in m.blocks.items():
            pygame.draw.rect(s, THEMES[m.theme][4 if kind == "water" else 2], (px + x * TILE * scale, py + y * TILE * scale, TILE * scale + 1, TILE * scale + 1))
        for _, _, a, b in m.edges:
            pygame.draw.line(s, WHITE, (px + a[0] * scale, py + a[1] * scale), (px + b[0] * scale, py + b[1] * scale), 2)
        for n, (x, y) in enumerate(m.centers):
            if n > 1:
                write(s, m.values[n] if n in known else "?", 18, px + x * scale, py + y * scale - 18, DIM if n not in known else GOLD if m.values[n] == 3 else WHITE, "center")
                write(s, m.names[n], 10, px + x * scale, py + y * scale + 2, WHITE, "center")
        y = py + int(m.height * scale) + 14
        field = c.field(c.territories[c.attack["from"]] if defending else t)
        write(s, f"{len(m.areas) - 2} areas, {field + c.upgrades['field']} of your troops against {field} at once", 16, px, y, DIM)
        write(s, f"{'Attackers' if defending else 'Defenders'}: {total(enemy)}", 18, px, y + 24, LIGHT[1])
        if not defending and t.ace:
            write(s, f"Ace: {t.ace[1]} (+{ACE_REWARD} points)", 15, 1240, y + 27, ORANGE, "right")
        self.scouted(s, t, px, y + 48)
        write(s, f"Scouts know {len(known - {0, 1})} of {len(m.areas) - 2} area values. You will see them all in the battle.", 13, px, y + 168, DIM)
        self.buttons.add(s, (560, 74, 200, 34), "Veterans go first" if c.vets_first else "Rookies go first", self.first, size=15)
        self.buttons.add(s, (40, 612, 180, 52), "Back", lambda: self.go("map"))
        self.buttons.add(s, (236, 612, 200, 52), "Suggest troops", lambda: self.bring.update(c.suggest(self.seen())), size=18)
        self.buttons.add(s, (452, 612, 308, 52), "Start the battle", self.start_battle, count > 0, 24, (130, 54, 50))
        write(s, "Troops that are destroyed are gone. Survivors come home, even if you lose. Press P in a battle to pause or retreat.", 15, 40, 684, DIM)

    def draw_upgrades(self, s):
        """Unlock and choose guns, and improve the whole army."""
        c = self.campaign
        s.fill(INK)
        write(s, "GUNS AND UPGRADES", 34, 40, 20)
        write(s, f"{c.points} recruit points", 22, 1240, 28, GOLD, "right")
        write(s, "One gun per troop type. Unlocked guns can be swapped for free before any battle.", 16, 40, 66, DIM)
        mouse = pygame.mouse.get_pos()
        for i, k in enumerate(ORDER):
            y, mine = 100 + i * 116, c.guns[k]
            draw_unit(s, k, 92, y + 40, -math.pi / 2, -math.pi / 2, SIDES[0], self.tick)
            write(s, TYPES[k].name, 16, 92, y + 80, WHITE, "center")
            for j, gun in enumerate(GUNS[k]):
                r, owned, used = pygame.Rect(168 + j * 228, y, 218, 104), j in mine["owned"], j == mine["use"]
                on = owned or c.points >= gun.price
                pygame.draw.rect(s, shade(PANEL, 14 if on and r.collidepoint(mouse) else 0), r, border_radius=10)
                pygame.draw.rect(s, GOLD if used else LINE, r, 3 if used else 1, border_radius=10)
                write(s, gun.name, 18, r.x + 12, r.y + 10, WHITE if on else DIM)
                for n, line in enumerate(wrap(gun.note, 30)[:2]):
                    write(s, line, 13, r.x + 12, r.y + 36 + n * 16, DIM)
                write(s, "In use" if used else "Click to use" if owned else f"Unlock for {gun.price}", 15, r.x + 12, r.y + 78, GOLD if used else GREEN if on else (120, 96, 96))
                if on and not used:
                    self.buttons.all.append((r, lambda k=k, j=j: self.buy(c.choose_gun, k, j)))
        for i, (key, (name, note, prices)) in enumerate(ARMY_UPGRADES.items()):
            y, price, level = 100 + i * 96, c.upgrade_price(key), c.upgrades[key]
            pygame.draw.rect(s, PANEL, (872, y, 368, 88), border_radius=10)
            write(s, name, 18, 890, y + 8)
            write(s, note, 13, 890, y + 32, DIM)
            for n in range(len(prices)):
                pygame.draw.rect(s, GOLD if n < level else (60, 68, 84), (890 + n * 30, y + 60, 24, 14), border_radius=4)
            self.buttons.add(s, (1084, y + 50, 144, 32), "Complete" if price is None else f"Upgrade ({price})", lambda key=key: self.buy(c.upgrade, key), price is not None and c.points >= price, 16)
        self.buttons.add(s, (1070, 690, 170, 50), "Back", lambda: self.go("map"))

    def draw_battle(self, s, special):
        v, online = self.view, self.view.players is not None
        if online and not self.online.keep_up():
            return
        v = self.view                                          # a rematch brings a new one
        if online or not v.paused:
            v.update(special)
        v.draw(s)
        if v.b.winner is not None:
            self.end_wait += 1
            veil(s)
            won = v.b.winner == v.b.my_side
            write(s, "VICTORY!" if won else "DEFEAT", 90, WIDTH // 2, 240, LIGHT[v.b.my_side] if won else ORANGE, "center")
            write(s, REASONS.get(v.b.why, "You retreated"), 24, WIDTH // 2, 350, WHITE, "center")
            if online:
                self.online.draw_end(s)
            elif self.end_wait > 40:
                self.buttons.add(s, (WIDTH // 2 - 150, 420, 300, 58), "Continue", self.end_battle, size=24)
        elif v.paused:
            veil(s)
            write(s, "MENU" if online else "PAUSED", 60, WIDTH // 2, 210, WHITE, "center")
            self.buttons.add(s, (WIDTH // 2 - 170, 320, 340, 58), "Keep fighting", lambda: setattr(v, "paused", False), size=24)
            self.buttons.add(s, (WIDTH // 2 - 170, 394, 340, 58), "Leave the battle" if online else "Retreat", self.online.leave if online else self.retreat, size=24, color=(120, 52, 48))
            write(s, "The battle goes on. The computer flies your troop while this menu is open." if online else
                  "Retreating loses the battle, but troops that are still alive come home.", 16, WIDTH // 2, 470, DIM, "center")
        elif online:
            self.online.draw_wait(s)

    def draw_report(self, s):
        r = self.report
        s.fill(INK)
        write(s, f"{r['name'].upper()} {('DEFENDED' if r['won'] else 'WAS LOST') if r['defending'] else 'CONQUERED' if r['won'] else 'HELD OUT'}", 48, WIDTH // 2, 70, LIGHT[0] if r["won"] else LIGHT[1], "center")
        pygame.draw.rect(s, PANEL, (60, 160, 700, 330), border_radius=12)
        for x, title in ((370, "Came home"), (520, "Lost"), (670, "Destroyed")):
            write(s, title, 18, x, 180, DIM, "center")
        for i, k in enumerate(ORDER):
            y = 216 + i * 44
            draw_unit(s, k, 100, y + 12, 0, 0, SIDES[0], self.tick, scale=0.6)
            write(s, TYPES[k].name, 19, 142, y)
            for x, key, color in ((370, "home", GREEN), (520, "lost", ORANGE), (670, "killed", GOLD)):
                write(s, r[key][k], 21, x, y, color if r[key][k] else DIM, "center")
        write(s, "Total", 19, 142, 446)
        for x, key in ((370, "home"), (520, "lost"), (670, "killed")):
            write(s, total(r[key]), 21, x, 446, WHITE, "center")
        pygame.draw.rect(s, PANEL, (780, 160, 440, 330), border_radius=12)
        fallen = sorted(r["fallen"], key=lambda f: (-f[1].battles, -f[1].kills))
        write(s, "They did not come home" if fallen else "Everyone came home!", 20, 800, 174, ORANGE if fallen else GREEN)
        for i, (k, who, by) in enumerate(fallen[:9]):
            y = 208 + i * 24
            box = write(s, f"{TYPES[k].name} {who.name}", 15, 800, y)
            stars(s, who.rank, box.right + 12, y + 9, 5)
            write(s, f"{who.battles + 1} battle{'s' if who.battles else ''}, {who.kills} kill{'' if who.kills == 1 else 's'}", 13, 1204, y + 1, DIM, "right")
        if len(fallen) > 9:
            write(s, f"and {len(fallen) - 9} more", 14, 800, 426, DIM)
        if r["promoted"]:
            names = [who.name for who in sorted(r["promoted"], key=lambda who: -who.rank)]
            write(s, "Promoted: " + ", ".join(names[:4]) + (f" and {len(names) - 4} more" if len(names) > 4 else ""), 14, 800, 458, GOLD)
        extra = (f"  (with {r['ace']} for the ace)" if r["ace"] else "") + (f"     {r['volunteers']} volunteers joined" if r["volunteers"] else "")
        write(s, f"+{r['earned']} recruit points{extra}", 26, WIDTH // 2, 520, GOLD, "center")
        if self.campaign.attack:
            write(s, f"The enemy is attacking {self.campaign.territories[self.campaign.attack['to']].name}!", 24, WIDTH // 2, 562, ORANGE, "center")
        elif not r["won"] and not r["defending"]:
            write(s, "The enemy replaces only part of what it lost, so the next attack is easier.", 17, WIDTH // 2, 562, DIM, "center")
        self.buttons.add(s, (WIDTH // 2 - 160, 620, 320, 60), "Continue", self.after_report, size=24)

    def draw_won(self, s):
        s.fill(INK)
        write(s, "THE CONTINENT IS YOURS!", 64, WIDTH // 2, 200, GOLD, "center")
        write(s, f"You conquered every territory in {self.campaign.turn - 1} battles on {self.campaign.rules.name}. {self.campaign.fallen} of your troops did not come home.", 24, WIDTH // 2, 310, WHITE, "center")
        write(s, "A new campaign has a different continent and different battlefields.", 18, WIDTH // 2, 356, DIM, "center")
        self.buttons.add(s, (WIDTH // 2 - 160, 440, 320, 60), "Main menu", lambda: self.go("title"), size=24)


def veil(s):
    dark = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
    dark.fill((0, 0, 0, 150))
    s.blit(dark, (0, 0))


async def main():
    game = Game()
    while game.running:
        special = False
        for event in pygame.event.get():
            special = game.handle(event) or special
        game.frame(special)
        pygame.display.flip()
        clock.tick(60)
        await asyncio.sleep(0)
    if game.online.room is not None:
        game.online.room.leave()
    pygame.quit()


if __name__ == "__main__":
    asyncio.run(main())
