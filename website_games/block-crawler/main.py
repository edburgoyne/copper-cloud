"""
Block Crawler - a simple top-down dungeon crawler (version 2).

Fight through room after room of monsters. Clear every enemy to open the
exit, grab gems and potions on the way, and see how deep you can get.
Every 5th room has a BOSS. Every 2nd room you visit the SHOP to spend gems.
Pick a hero at the start: WARRIOR (sword), ARCHER (bow) or MAGE (fireballs).
Chests and bosses can drop MAGIC ITEMS with special powers.

Controls:
    1 / 2 / 3             (title screen) pick Warrior / Archer / Mage
    W A S D (or arrows)   Move
    Mouse                 Aim
    Left click (or J)     Attack (hold to keep attacking)
    1 - 5                 (in the shop) buy something;  ENTER = next room
    SPACE (or right click) Dodge roll - you can't be hurt while rolling!
    E                     Open a chest
    F11                   Toggle fullscreen
    ESC                   Quit

Install pygame first if you don't have it:
    pip install pygame

Then run:
    python block_crawler.py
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
            return "copper-cloud:block-crawler:" + _web_os.path.basename(str(p))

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

pygame.init()

# ---------------------------------------------------------------------------
# Settings you can tweak
# ---------------------------------------------------------------------------
TILE = 40                      # size of one square of the dungeon floor, in pixels
COLS, ROWS = 22, 15            # the room is 22 tiles wide and 15 tiles tall
WIDTH, HEIGHT = COLS * TILE, ROWS * TILE
FPS = 60

PLAYER_MAX_HP = 100
PLAYER_SPEED = 3.0
SWORD_DAMAGE = 14
SWORD_RANGE = 58               # how far the sword reaches
SWORD_ARC = math.radians(130)  # how wide the swing is
ATTACK_COOLDOWN = 24           # frames between swings
ROLL_FRAMES = 12               # how long a roll lasts
ROLL_SPEED = 8.5
ROLL_COOLDOWN = 50
POTION_HEAL = 30

ZOMBIE_DAMAGE = 9
ARROW_DAMAGE = 8
BOMB_DAMAGE = 28
BOMB_RADIUS = 95

# HEROES: pick one on the title screen
CLASSES = {
    "warrior": {"name": "WARRIOR", "hp": 120, "speed": 3.0, "cooldown": ATTACK_COOLDOWN, "desc": "Big sword, lots of health",
                "body": (60, 120, 220)},
    "archer": {"name": "ARCHER", "hp": 85, "speed": 3.4, "cooldown": 18, "desc": "Shoots arrows from afar", "body": (60, 160, 80)},
    "mage": {"name": "MAGE", "hp": 75, "speed": 3.0, "cooldown": 34, "desc": "Exploding fireballs", "body": (150, 70, 200)},
}
CLASS_ORDER = ["warrior", "archer", "mage"]
ARROW_SHOT_DAMAGE = 11
ARROW_SHOT_SPEED = 8.0
FIREBALL_DAMAGE = 16
FIREBALL_SPEED = 5.5
FIREBALL_RADIUS = 55

# MAGIC ITEMS: chests (sometimes), bosses (always) and the shop's Mystery Item give you one
ITEMS = {
    "double": ("DOUBLE SHOT", "Every attack happens twice", (255, 210, 80)),
    "fire": ("FIRE TRAIL", "You leave burning flames behind you", (255, 120, 40)),
    "vamp": ("VAMPIRE FANG", "Heal 3 HP for every monster you defeat", (220, 40, 70)),
    "thorns": ("THORNS", "Monsters that hit you take 12 damage", (120, 200, 90)),
    "boots": ("SWIFT BOOTS", "Move 25% faster", (90, 190, 255)),
    "giant": ("GIANT POWER", "Bigger sword swings and bigger blasts", (200, 120, 255)),
}
ITEM_CHEST_CHANCE = 0.4

# BOSSES: every 5th room. They take turns: GOLEM KING, BONE LORD, BOMB QUEEN (and come back tougher)
BOSS_EVERY = 5
BOSS_NAMES = {"golem": "THE GOLEM KING", "bonelord": "THE BONE LORD", "bombqueen": "THE BOMB QUEEN"}
BOSS_HP = 260
# SHOP: after every 2nd room (and after every boss)
SHOP_EVERY = 2
SHOP_ITEMS = [   # (id, name, what it does, first price)
    ("heal", "Health Potion", "Heal 40 HP", 8),
    ("maxhp", "Heart Crystal", "+20 max health (and heal 20)", 20),
    ("power", "Whetstone", "+4 damage on every attack", 22),
    ("speed", "Quick Hands", "Attack 12% faster", 18),
    ("item", "Mystery Item", "A random MAGIC ITEM", 35),
]

ENEMY_STATS = {
    "zombie": {"hp": 30, "speed": 1.25, "radius": 13},
    "skeleton": {"hp": 20, "speed": 1.0, "radius": 12},
    "bomber": {"hp": 22, "speed": 1.7, "radius": 13},
}

# Colors
FLOOR_A = (86, 84, 92)
FLOOR_B = (80, 78, 86)
WALL_TOP = (124, 121, 134)
WALL_FRONT = (72, 70, 82)
WALL_LINE = (96, 94, 108)
BLACK = (20, 20, 24)
WHITE = (255, 255, 255)
RED = (210, 60, 60)
GREEN = (70, 190, 90)
YELLOW = (240, 210, 70)
GRAY = (150, 150, 160)
GEM_GREEN = (60, 230, 130)

font_small = pygame.font.SysFont("Arial", 16)
font_med = pygame.font.SysFont("Arial", 24, bold=True)
font_big = pygame.font.SysFont("Arial", 56, bold=True)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def angle_diff(a, b):
    return (a - b + math.pi) % (2 * math.pi) - math.pi


def tile_center(r, c):
    return (c + 0.5) * TILE, (r + 0.5) * TILE


def move_entity(e, dx, dy, solids):
    """Move e by (dx, dy) but never into a solid rectangle.
    X and Y are handled separately so you slide along walls instead of sticking."""
    r = e.radius
    e.x += dx
    rect = pygame.Rect(int(e.x - r), int(e.y - r), 2 * r, 2 * r)
    for w in solids:
        if rect.colliderect(w):
            if dx > 0:
                e.x = w.left - r
            elif dx < 0:
                e.x = w.right + r
            rect.x = int(e.x - r)
    e.y += dy
    rect = pygame.Rect(int(e.x - r), int(e.y - r), 2 * r, 2 * r)
    for w in solids:
        if rect.colliderect(w):
            if dy > 0:
                e.y = w.top - r
            elif dy < 0:
                e.y = w.bottom + r
            rect.y = int(e.y - r)


def flood_fill(grid, start):
    """Every floor tile you can walk to from `start` (used so nothing spawns
    in a sealed-off pocket)."""
    seen = {start}
    stack = [start]
    while stack:
        r, c = stack.pop()
        for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nr, nc = r + dr, c + dc
            if 0 <= nr < ROWS and 0 <= nc < COLS and grid[nr][nc] == 0 and (nr, nc) not in seen:
                seen.add((nr, nc))
                stack.append((nr, nc))
    return seen


def tint(color, flash):
    if not flash:
        return color
    return tuple(min(255, (c + 255) // 2 + 20) for c in color)


# ---------------------------------------------------------------------------
# Building a room
# ---------------------------------------------------------------------------
SPAWN_TILE = (ROWS - 3, COLS // 2)      # where the player starts (row, col)
EXIT_COLS = (COLS // 2 - 1, COLS // 2)  # the doorway in the top wall


def build_room():
    """Returns (grid, reachable_tiles). grid: 0 = floor, 1 = wall, 2 = doorway."""
    while True:
        grid = [[0] * COLS for _ in range(ROWS)]
        for c in range(COLS):
            grid[0][c] = grid[ROWS - 1][c] = 1
        for r in range(ROWS):
            grid[r][0] = grid[r][COLS - 1] = 1
        for c in EXIT_COLS:
            grid[0][c] = 2

        for _ in range(random.randint(9, 15)):
            r = random.randint(2, ROWS - 3)
            c = random.randint(2, COLS - 3)
            near_spawn = abs(r - SPAWN_TILE[0]) <= 2 and abs(c - SPAWN_TILE[1]) <= 3
            near_exit = r <= 3 and abs(c - COLS // 2) <= 3
            if near_spawn or near_exit:
                continue
            grid[r][c] = 1
            if random.random() < 0.5:                       # sometimes make a 2-block pillar
                dr, dc = random.choice(((0, 1), (1, 0)))
                nr, nc = r + dr, c + dc
                if 2 <= nr <= ROWS - 3 and 2 <= nc <= COLS - 3:
                    near_spawn = abs(nr - SPAWN_TILE[0]) <= 2 and abs(nc - SPAWN_TILE[1]) <= 3
                    near_exit = nr <= 3 and abs(nc - COLS // 2) <= 3
                    if not near_spawn and not near_exit:
                        grid[nr][nc] = 1

        reach = flood_fill(grid, SPAWN_TILE)
        if (1, COLS // 2) in reach and (1, COLS // 2 - 1) in reach:
            return grid, reach


# ---------------------------------------------------------------------------
# Drawing characters (everything is made from simple blocks)
# ---------------------------------------------------------------------------
def draw_humanoid(surface, x, y, colors, face_dx, walk, flash):
    x, y = int(x), int(y)
    pygame.draw.ellipse(surface, (58, 56, 64), (x - 13, y + 8, 26, 10))   # shadow
    sw = int(math.sin(walk) * 3)
    pygame.draw.rect(surface, tint(colors["legs"], flash), (x - 7, y + 4 + sw, 6, 10))
    pygame.draw.rect(surface, tint(colors["legs"], flash), (x + 1, y + 4 - sw, 6, 10))
    pygame.draw.rect(surface, tint(colors["arms"], flash), (x - 12, y - 9 - sw, 4, 12))
    pygame.draw.rect(surface, tint(colors["arms"], flash), (x + 8, y - 9 + sw, 4, 12))
    pygame.draw.rect(surface, tint(colors["body"], flash), (x - 8, y - 10, 16, 16))
    pygame.draw.rect(surface, tint(colors["head"], flash), (x - 7, y - 24, 14, 14))
    shift = 1 if face_dx >= 0 else -1
    pygame.draw.rect(surface, colors["eyes"], (x - 5 + shift, y - 19, 3, 3))
    pygame.draw.rect(surface, colors["eyes"], (x + 2 + shift, y - 19, 3, 3))


PLAYER_COLORS = {"body": (60, 120, 220), "head": (235, 200, 170), "legs": (50, 60, 120),
                 "arms": (235, 200, 170), "eyes": (30, 30, 40)}
ZOMBIE_COLORS = {"body": (50, 90, 160), "head": (90, 160, 90), "legs": (60, 50, 110),
                 "arms": (90, 160, 90), "eyes": (20, 40, 20)}
SKELETON_COLORS = {"body": (200, 200, 205), "head": (228, 228, 233), "legs": (170, 170, 178),
                   "arms": (200, 200, 205), "eyes": (30, 30, 35)}


# ---------------------------------------------------------------------------
# Game objects
# ---------------------------------------------------------------------------
class FloatText:
    """Little numbers and messages that float up and fade."""

    def __init__(self, x, y, text, color):
        self.x, self.y, self.text, self.color = x, y, text, color
        self.life = 45

    def update(self):
        self.y -= 0.7
        self.life -= 1

    def draw(self, surface):
        label = font_small.render(self.text, True, self.color)
        surface.blit(label, (int(self.x - label.get_width() / 2), int(self.y)))


class Explosion:
    def __init__(self, x, y, radius):
        self.x, self.y, self.radius = x, y, radius
        self.timer = 20

    def update(self):
        self.timer -= 1

    def draw(self, surface):
        progress = 1 - self.timer / 20
        r = int(self.radius * (0.3 + 0.7 * progress))
        s = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 150, 40, max(0, 210 - int(progress * 210))), (r, r), r)
        pygame.draw.circle(s, (255, 230, 150, max(0, 230 - int(progress * 230))), (r, r), max(2, r // 2))
        surface.blit(s, (int(self.x - r), int(self.y - r)))


class Arrow:
    def __init__(self, x, y, angle):
        self.x, self.y = x, y
        self.vx = math.cos(angle) * 5.2
        self.vy = math.sin(angle) * 5.2
        self.angle = angle
        self.alive = True
        self.radius = 4

    def update(self, game):
        self.x += self.vx
        self.y += self.vy
        if not (0 <= self.x <= WIDTH and 0 <= self.y <= HEIGHT):
            self.alive = False
            return
        if game.solid_at(self.x, self.y):
            self.alive = False
            return
        p = game.player
        if math.hypot(p.x - self.x, p.y - self.y) < p.radius + 3:
            if p.hurt(ARROW_DAMAGE, game):
                self.alive = False

    def draw(self, surface):
        tip = (self.x + math.cos(self.angle) * 9, self.y + math.sin(self.angle) * 9)
        tail = (self.x - math.cos(self.angle) * 9, self.y - math.sin(self.angle) * 9)
        pygame.draw.line(surface, (150, 110, 70), tail, tip, 3)
        pygame.draw.circle(surface, (220, 220, 230), (int(tip[0]), int(tip[1])), 3)


class PlayerShot:
    """An ARCHER's arrow or a MAGE's fireball."""

    def __init__(self, x, y, angle, kind, damage, blast=FIREBALL_RADIUS):
        self.x, self.y, self.angle, self.kind, self.damage, self.blast = x, y, angle, kind, damage, blast
        speed = ARROW_SHOT_SPEED if kind == "arrow" else FIREBALL_SPEED
        self.vx, self.vy = math.cos(angle) * speed, math.sin(angle) * speed
        self.alive = True

    def update(self, game):
        self.x += self.vx
        self.y += self.vy
        if game.solid_at(self.x, self.y):
            self.hit(game, None)
            return
        for e in game.enemies:
            if e.alive and math.hypot(e.x - self.x, e.y - self.y) < e.radius + 5:
                self.hit(game, e)
                return

    def hit(self, game, enemy):
        self.alive = False
        if self.kind == "fire":                                     # fireballs explode and hurt everything nearby
            game.explosions.append(Explosion(self.x, self.y, self.blast))
            for e in game.enemies:
                if e.alive and math.hypot(e.x - self.x, e.y - self.y) < self.blast + e.radius:
                    e.take_damage(self.damage, game, (self.x, self.y))
        elif enemy is not None:
            enemy.take_damage(self.damage, game, (self.x - self.vx, self.y - self.vy))

    def draw(self, surface):
        if self.kind == "arrow":
            tip = (self.x + math.cos(self.angle) * 10, self.y + math.sin(self.angle) * 10)
            tail = (self.x - math.cos(self.angle) * 10, self.y - math.sin(self.angle) * 10)
            pygame.draw.line(surface, (200, 170, 110), tail, tip, 3)
            pygame.draw.circle(surface, (240, 240, 250), (int(tip[0]), int(tip[1])), 3)
        else:
            pygame.draw.circle(surface, (255, 120, 30), (int(self.x), int(self.y)), 8)
            pygame.draw.circle(surface, (255, 230, 120), (int(self.x), int(self.y)), 4)


class Flame:
    """FIRE TRAIL: a little fire you leave behind. It burns monsters that walk through it."""

    def __init__(self, x, y):
        self.x, self.y, self.life = x, y, 100

    def update(self, game):
        self.life -= 1
        if self.life % 15 == 0:
            for e in game.enemies:
                if e.alive and math.hypot(e.x - self.x, e.y - self.y) < e.radius + 12:
                    e.take_damage(5, game, (self.x, self.y))

    def draw(self, surface):
        r = 4 + (self.life // 10) % 3
        pygame.draw.circle(surface, (255, 110, 30), (int(self.x), int(self.y)), r + 2)
        pygame.draw.circle(surface, (255, 220, 100), (int(self.x), int(self.y) - 2), r - 1)


class TimedBlast:
    """A warning circle on the floor, then BOOM (the bosses' slams and thrown bombs)."""

    def __init__(self, x, y, radius, damage, timer):
        self.x, self.y, self.radius, self.damage, self.timer, self.start = x, y, radius, damage, timer, timer
        self.alive = True

    def update(self, game):
        self.timer -= 1
        if self.timer <= 0:
            self.alive = False
            game.explosions.append(Explosion(self.x, self.y, self.radius))
            p = game.player
            if math.hypot(p.x - self.x, p.y - self.y) < self.radius:
                p.hurt(self.damage, game)

    def draw(self, surface):
        k = 1 - self.timer / self.start
        s = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (255, 60, 40, 50 + int(70 * k)), (self.radius, self.radius), self.radius)
        pygame.draw.circle(s, (255, 90, 60, 220), (self.radius, self.radius), max(2, int(self.radius * k)), 2)
        surface.blit(s, (int(self.x - self.radius), int(self.y - self.radius)))


class Pickup:
    """A gem, a health potion or a MAGIC ITEM lying on the floor."""

    def __init__(self, x, y, kind, item=None):
        self.x, self.y, self.kind = x, y, kind
        self.item = item
        self.bob = random.uniform(0, math.tau)
        self.alive = True

    def update(self, game):
        self.bob += 0.1
        p = game.player
        d = math.hypot(p.x - self.x, p.y - self.y)
        if d < 90:                                  # gets pulled toward you
            self.x += (p.x - self.x) / max(d, 1) * 4
            self.y += (p.y - self.y) / max(d, 1) * 4
        if d < 20:
            self.alive = False
            if self.kind == "gem":
                p.gems += 1
                game.texts.append(FloatText(p.x, p.y - 30, "+1 gem", GEM_GREEN))
            elif self.kind == "item":
                game.give_item(self.item)
            else:
                healed = min(POTION_HEAL, p.max_hp - p.hp)
                p.hp += healed
                game.texts.append(FloatText(p.x, p.y - 30, f"+{healed} HP", (255, 120, 140)))

    def draw(self, surface):
        x, y = int(self.x), int(self.y + math.sin(self.bob) * 3)
        pygame.draw.ellipse(surface, (58, 56, 64), (x - 7, y + 8, 14, 5))
        if self.kind == "item":                                   # a glowing orb in the item's colour
            col = ITEMS[self.item][2]
            glow = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.circle(glow, col + (70,), (20, 20), 18)
            surface.blit(glow, (x - 20, y - 20))
            pygame.draw.circle(surface, col, (x, y), 9)
            pygame.draw.circle(surface, WHITE, (x - 3, y - 3), 3)
        elif self.kind == "gem":
            pygame.draw.polygon(surface, GEM_GREEN, [(x, y - 8), (x + 7, y), (x, y + 8), (x - 7, y)])
            pygame.draw.polygon(surface, (200, 255, 225), [(x, y - 8), (x + 3, y - 2), (x - 3, y - 2)])
            pygame.draw.polygon(surface, (30, 120, 70), [(x, y - 8), (x + 7, y), (x, y + 8), (x - 7, y)], 1)
        else:
            pygame.draw.rect(surface, (230, 230, 240), (x - 3, y - 9, 6, 5))
            pygame.draw.rect(surface, (220, 50, 80), (x - 6, y - 5, 12, 13), border_radius=3)
            pygame.draw.rect(surface, (255, 150, 170), (x - 4, y - 3, 3, 6))


class Chest:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.opened = False

    def draw(self, surface):
        x, y = int(self.x), int(self.y)
        pygame.draw.ellipse(surface, (58, 56, 64), (x - 16, y + 6, 32, 10))
        base = (120, 80, 40)
        if self.opened:
            pygame.draw.rect(surface, base, (x - 14, y - 4, 28, 16))
            pygame.draw.rect(surface, (40, 28, 16), (x - 11, y - 2, 22, 6))          # empty inside
            pygame.draw.rect(surface, (150, 100, 52), (x - 14, y - 16, 28, 9))       # lid, tipped open
        else:
            pygame.draw.rect(surface, base, (x - 14, y - 8, 28, 20))
            pygame.draw.rect(surface, (150, 100, 52), (x - 14, y - 8, 28, 8))
            pygame.draw.rect(surface, (70, 45, 20), (x - 14, y - 8, 28, 20), 2)
            pygame.draw.rect(surface, YELLOW, (x - 3, y - 3, 6, 7))


class Player:
    radius = 13

    def __init__(self, x, y, cls="warrior"):
        self.x, self.y = x, y
        self.cls = cls
        self.max_hp = CLASSES[cls]["hp"]
        self.items = []               # MAGIC ITEMS you've found
        self.power = 0                # extra damage from the shop
        self.rate = 1.0               # attack cooldown multiplier (the shop's Quick Hands)
        self.bought = {}              # how many of each shop thing you've bought (prices go up)
        self.trail_timer = 0
        self.hp = self.max_hp
        self.aim_angle = -math.pi / 2
        self.attack_cd = 0
        self.slash_timer = 0
        self.slash_angle = 0.0
        self.roll_timer = 0
        self.roll_cd = 0
        self.roll_dx = self.roll_dy = 0.0
        self.invuln = 0
        self.gems = 0
        self.moving = False
        self.walk = 0.0

    def hurt(self, amount, game, attacker=None):
        """Returns True if the hit landed (False if you were rolling or just hit)."""
        if self.invuln > 0 or self.roll_timer > 0:
            return False
        self.hp -= amount
        self.invuln = 30
        if attacker is not None and "thorns" in self.items and attacker.alive:      # THORNS: it hurts to hit you
            attacker.take_damage(12, game, (self.x, self.y))
        game.texts.append(FloatText(self.x, self.y - 34, f"-{int(amount)}", (255, 90, 90)))
        return True

    def update(self, game, inp):
        ax, ay = inp["aim"]
        self.aim_angle = math.atan2(ay - self.y, ax - self.x)
        mx, my = inp["move"]
        length = math.hypot(mx, my)
        if length:
            mx, my = mx / length, my / length
        self.moving = length > 0

        for name in ("attack_cd", "slash_timer", "roll_cd", "invuln"):
            if getattr(self, name) > 0:
                setattr(self, name, getattr(self, name) - 1)

        solids = game.solids()
        if self.roll_timer > 0:
            self.roll_timer -= 1
            move_entity(self, self.roll_dx * ROLL_SPEED, self.roll_dy * ROLL_SPEED, solids)
            return

        if inp["roll"] and self.roll_cd <= 0:
            if length:
                self.roll_dx, self.roll_dy = mx, my
            else:
                self.roll_dx, self.roll_dy = math.cos(self.aim_angle), math.sin(self.aim_angle)
            self.roll_timer = ROLL_FRAMES
            self.roll_cd = ROLL_COOLDOWN
            return

        speed = CLASSES[self.cls]["speed"] * (1.25 if "boots" in self.items else 1.0)
        move_entity(self, mx * speed, my * speed, solids)
        if self.moving:
            self.walk += 0.3
            if "fire" in self.items:                               # FIRE TRAIL
                self.trail_timer += 1
                if self.trail_timer % 8 == 0:
                    game.flames.append(Flame(self.x, self.y + 8))
        if inp["attack"] and self.attack_cd <= 0:
            self.attack(game)

    def attack(self, game):
        """Your hero's attack (twice with DOUBLE SHOT)."""
        self.attack_cd = max(4, int(CLASSES[self.cls]["cooldown"] * self.rate))
        twice = "double" in self.items
        if self.cls == "warrior":
            self.swing(game)
            if twice:
                self.swing(game)
            return
        spread = (-0.12, 0.12) if twice else (0.0,)
        for off in spread:
            a = self.aim_angle + off
            sx, sy = self.x + math.cos(a) * 16, self.y - 4 + math.sin(a) * 16
            if self.cls == "archer":
                game.shots.append(PlayerShot(sx, sy, a, "arrow", ARROW_SHOT_DAMAGE + self.power))
            else:
                game.shots.append(PlayerShot(sx, sy, a, "fire", FIREBALL_DAMAGE + self.power,
                                             int(FIREBALL_RADIUS * (1.4 if "giant" in self.items else 1.0))))

    def sword_range(self):
        return SWORD_RANGE * (1.4 if "giant" in self.items else 1.0)

    def swing(self, game):
        self.attack_cd = max(4, int(CLASSES[self.cls]["cooldown"] * self.rate))
        self.slash_timer = 8
        self.slash_angle = self.aim_angle
        reach = self.sword_range()
        for e in game.enemies:
            if not e.alive:
                continue
            dx, dy = e.x - self.x, e.y - self.y
            d = math.hypot(dx, dy)
            if d - e.radius > reach:
                continue
            if d > e.radius and abs(angle_diff(math.atan2(dy, dx), self.aim_angle)) > SWORD_ARC / 2:
                continue
            e.take_damage(SWORD_DAMAGE + self.power, game, (self.x, self.y))

    def draw(self, surface):
        if self.invuln > 0 and self.invuln % 6 < 3:
            return                                   # blink after being hit
        x, y = self.x, self.y
        if self.roll_timer > 0:                      # curled-up roll
            spin = self.roll_timer * 0.9
            s = pygame.Surface((40, 40), pygame.SRCALPHA)
            pygame.draw.rect(s, (60, 120, 220), (8, 8, 24, 24))
            pygame.draw.rect(s, (235, 200, 170), (12, 12, 8, 8))
            surface.blit(pygame.transform.rotate(s, math.degrees(spin) % 360), (int(x - 20), int(y - 14)))
            return
        draw_humanoid(surface, x, y, dict(PLAYER_COLORS, body=CLASSES[self.cls]["body"]), math.cos(self.aim_angle), self.walk, False)
        hx, hy = x + math.cos(self.aim_angle) * 10, y - 4 + math.sin(self.aim_angle) * 10
        ex, ey = hx + math.cos(self.aim_angle) * 20, hy + math.sin(self.aim_angle) * 20
        if self.cls == "warrior":
            pygame.draw.rect(surface, (150, 155, 170), (int(x) - 8, int(y) - 28, 16, 6))        # helmet
            pygame.draw.line(surface, (210, 215, 230), (hx, hy), (ex, ey), 4)                   # sword, pointing where you aim
            pygame.draw.line(surface, (110, 80, 50), (hx, hy), (hx - math.cos(self.aim_angle) * 5, hy - math.sin(self.aim_angle) * 5), 4)
        elif self.cls == "archer":
            pygame.draw.rect(surface, (50, 110, 60), (int(x) - 8, int(y) - 28, 16, 6))          # hood
            px, py = -math.sin(self.aim_angle), math.cos(self.aim_angle)
            bx, by = x + math.cos(self.aim_angle) * 14, y - 4 + math.sin(self.aim_angle) * 14
            pygame.draw.line(surface, (140, 100, 60), (bx + px * 12, by + py * 12), (bx - px * 12, by - py * 12), 3)   # bow
        else:
            pygame.draw.polygon(surface, (110, 50, 160), [(int(x) - 9, int(y) - 22), (int(x) + 9, int(y) - 22), (int(x), int(y) - 40)])  # wizard hat
            pygame.draw.line(surface, (120, 80, 50), (hx, hy), (ex, ey), 3)                      # staff
            pygame.draw.circle(surface, (255, 150, 60), (int(ex), int(ey)), 4)

    def draw_slash(self, surface):
        if self.slash_timer <= 0:
            return
        s = pygame.Surface((170, 170), pygame.SRCALPHA)
        a0 = self.slash_angle - SWORD_ARC / 2
        steps = 10
        reach = min(84, self.sword_range())
        outer, inner = [], []
        for i in range(steps + 1):
            a = a0 + SWORD_ARC * i / steps
            outer.append((85 + math.cos(a) * reach, 85 + math.sin(a) * reach))
            inner.append((85 + math.cos(a) * (reach - 16), 85 + math.sin(a) * (reach - 16)))
        pygame.draw.polygon(s, (255, 255, 255, 40 + self.slash_timer * 20), outer + inner[::-1])
        surface.blit(s, (int(self.x - 85), int(self.y - 85)))


class Enemy:
    def __init__(self, kind, x, y, level):
        self.kind = kind
        self.x, self.y = x, y
        stats = ENEMY_STATS[kind]
        self.radius = stats["radius"]
        self.max_hp = int(stats["hp"] * (1 + 0.12 * (level - 1)))
        self.hp = self.max_hp
        self.speed = stats["speed"]
        self.alive = True
        self.attack_cd = random.randint(20, 60)
        self.shoot_cd = random.randint(40, 120)
        self.fuse = 0
        self.flash = 0
        self.kx = self.ky = 0.0
        self.walk = random.uniform(0, 6)
        self.face_dx = 1
        self.stuck = 0
        self.nudge = 0
        self.nudge_sign = 1
        self.level = level

    def take_damage(self, amount, game, source):
        self.hp -= amount
        self.flash = 6
        dx, dy = self.x - source[0], self.y - source[1]
        d = math.hypot(dx, dy) or 1
        self.kx, self.ky = dx / d * 6, dy / d * 6
        game.texts.append(FloatText(self.x, self.y - 34, str(int(amount)), WHITE))
        if self.hp <= 0 and self.alive:
            self.alive = False
            game.on_enemy_killed(self, drop=True)

    def steer(self, game, tx, ty, speed):
        """Walk toward (tx, ty). If stuck behind a wall, wander sideways for a bit."""
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d < 1:
            return
        dx, dy = dx / d, dy / d
        if self.nudge > 0:
            self.nudge -= 1
            ang = math.atan2(dy, dx) + self.nudge_sign * math.radians(75)
            dx, dy = math.cos(ang), math.sin(ang)
        bx, by = self.x, self.y
        move_entity(self, dx * speed, dy * speed, game.solids())
        moved = math.hypot(self.x - bx, self.y - by)
        self.walk += 0.25
        if abs(dx) > 0.2:
            self.face_dx = dx
        if moved < speed * 0.4:
            self.stuck += 1
            if self.stuck > 8:
                self.stuck = 0
                self.nudge = 40
                self.nudge_sign = random.choice((-1, 1))
        else:
            self.stuck = 0

    def update(self, game):
        p = game.player
        if self.flash > 0:
            self.flash -= 1
        if self.attack_cd > 0:
            self.attack_cd -= 1
        if abs(self.kx) + abs(self.ky) > 0.3:       # knockback from sword hits
            move_entity(self, self.kx, self.ky, game.solids())
            self.kx *= 0.78
            self.ky *= 0.78
        d = math.hypot(p.x - self.x, p.y - self.y)

        if self.kind == "zombie":
            self.steer(game, p.x, p.y, self.speed)
            if d < self.radius + p.radius + 5 and self.attack_cd <= 0:
                if p.hurt(ZOMBIE_DAMAGE, game, self):
                    self.attack_cd = 50

        elif self.kind == "skeleton":
            can_see = game.line_clear(self.x, self.y, p.x, p.y)
            if d < 170 and can_see:
                self.steer(game, 2 * self.x - p.x, 2 * self.y - p.y, self.speed)     # back away
            elif d > 290 or not can_see:
                self.steer(game, p.x, p.y, self.speed)                                # find a clear shot
            self.face_dx = p.x - self.x
            self.shoot_cd -= 1
            if self.shoot_cd <= 0 and d < 470 and can_see:
                game.arrows.append(Arrow(self.x, self.y - 6, math.atan2(p.y - self.y, p.x - self.x)))
                self.shoot_cd = random.randint(90, 130)

        elif self.kind == "bomber":
            if self.fuse > 0:
                self.fuse -= 1
                self.steer(game, p.x, p.y, self.speed * 0.4)
                if self.fuse == 0:
                    self.explode(game)
            else:
                self.steer(game, p.x, p.y, self.speed)
                if d < 66:
                    self.fuse = 40

    def explode(self, game):
        self.alive = False
        game.explosions.append(Explosion(self.x, self.y, BOMB_RADIUS))
        if math.hypot(game.player.x - self.x, game.player.y - self.y) < BOMB_RADIUS:
            game.player.hurt(BOMB_DAMAGE, game)
        for e in game.enemies:                       # explosions hurt other monsters too
            if e.alive and e is not self and math.hypot(e.x - self.x, e.y - self.y) < BOMB_RADIUS:
                e.take_damage(20, game, (self.x, self.y))
        game.on_enemy_killed(self, drop=False)

    def draw(self, surface):
        flash = self.flash > 0
        x, y = int(self.x), int(self.y)
        if self.kind == "zombie":
            draw_humanoid(surface, x, y, ZOMBIE_COLORS, self.face_dx, self.walk, flash)
        elif self.kind == "skeleton":
            draw_humanoid(surface, x, y, SKELETON_COLORS, self.face_dx, self.walk, flash)
            side = 1 if self.face_dx >= 0 else -1
            pygame.draw.line(surface, (140, 100, 60), (x + side * 12, y - 16), (x + side * 12, y + 4), 3)   # bow
        else:  # bomber: a walking green block that swells and flashes before it blows
            pygame.draw.ellipse(surface, (58, 56, 64), (x - 14, y + 8, 28, 10))
            swell = 2 if self.fuse > 0 else 0
            color = (90, 190, 90)
            if self.fuse > 0 and self.fuse % 8 < 4:
                color = (255, 255, 255)
            color = tint(color, flash)
            sw = int(math.sin(self.walk) * 2)
            pygame.draw.rect(surface, (50, 120, 55), (x - 9, y + 4 + sw, 7, 10))
            pygame.draw.rect(surface, (50, 120, 55), (x + 2, y + 4 - sw, 7, 10))
            pygame.draw.rect(surface, color, (x - 10 - swell, y - 22 - swell, 20 + swell * 2, 28 + swell * 2))
            pygame.draw.rect(surface, (20, 60, 25), (x - 7, y - 17, 5, 5))
            pygame.draw.rect(surface, (20, 60, 25), (x + 2, y - 17, 5, 5))
            pygame.draw.rect(surface, (20, 60, 25), (x - 3, y - 10, 6, 8))
        if self.hp < self.max_hp:
            w = 26
            pygame.draw.rect(surface, (50, 20, 20), (x - w // 2, y - 36, w, 4))
            pygame.draw.rect(surface, RED, (x - w // 2, y - 36, int(w * self.hp / self.max_hp), 4))


BOSS_COLORS = {
    "golem": {"body": (120, 110, 100), "head": (150, 140, 128), "legs": (90, 82, 74), "arms": (150, 140, 128), "eyes": (255, 120, 40)},
    "bonelord": {"body": (220, 220, 228), "head": (240, 240, 245), "legs": (180, 180, 190), "arms": (220, 220, 228), "eyes": (120, 40, 200)},
    "bombqueen": {"body": (70, 170, 80), "head": (110, 200, 110), "legs": (40, 110, 50), "arms": (110, 200, 110), "eyes": (255, 60, 60)},
}


class Boss(Enemy):
    """A BOSS (every 5th room): big, tough, and each kind has its own tricks."""

    def __init__(self, variant, x, y, level):
        Enemy.__init__(self, "zombie", x, y, level)
        self.kind = "boss"
        self.variant = variant
        self.radius = 30
        tier = level // BOSS_EVERY
        self.max_hp = int(BOSS_HP * (1 + 0.35 * (tier - 1)))
        self.hp = self.max_hp
        self.speed = {"golem": 1.0, "bonelord": 0.9, "bombqueen": 0.8}[variant]
        self.timer = 0
        self.name = BOSS_NAMES[variant]

    def take_damage(self, amount, game, source):
        Enemy.take_damage(self, amount, game, source)
        self.kx *= 0.2                               # (bosses barely get knocked back)
        self.ky *= 0.2

    def update(self, game):
        p = game.player
        self.timer += 1
        if self.flash > 0:
            self.flash -= 1
        if self.attack_cd > 0:
            self.attack_cd -= 1
        if abs(self.kx) + abs(self.ky) > 0.3:
            move_entity(self, self.kx, self.ky, game.solids())
            self.kx *= 0.78
            self.ky *= 0.78
        d = math.hypot(p.x - self.x, p.y - self.y)
        angry = self.hp < self.max_hp / 2                 # under half health it gets faster
        if self.variant == "golem":                       # walks at you, and SLAMS the ground
            self.steer(game, p.x, p.y, self.speed * (1.3 if angry else 1.0))
            if self.timer % (110 if angry else 150) == 0:
                game.blasts.append(TimedBlast(self.x, self.y, 120, 22, 45))
            if d < self.radius + p.radius + 4 and self.attack_cd <= 0 and p.hurt(16, game, self):
                self.attack_cd = 50
        elif self.variant == "bonelord":                  # keeps its distance, fires fans of arrows, calls skeletons
            if d < 200:
                self.steer(game, 2 * self.x - p.x, 2 * self.y - p.y, self.speed)
            elif d > 320:
                self.steer(game, p.x, p.y, self.speed)
            self.face_dx = p.x - self.x
            if self.timer % (55 if angry else 75) == 0:
                base = math.atan2(p.y - self.y, p.x - self.x)
                for k in range(-2, 3):
                    game.arrows.append(Arrow(self.x, self.y - 10, base + k * 0.18))
            if self.timer % 300 == 0 and len(game.enemies) < 8:
                game.summon("skeleton", 2, self)
        else:                                             # BOMB QUEEN: throws bombs where you stand, calls bombers
            self.steer(game, p.x, p.y, self.speed)
            if self.timer % (65 if angry else 90) == 0:
                game.blasts.append(TimedBlast(p.x, p.y, 75, 18, 55))
            if self.timer % 220 == 0 and len(game.enemies) < 8:
                game.summon("bomber", 2, self)
            if d < self.radius + p.radius + 4 and self.attack_cd <= 0 and p.hurt(12, game, self):
                self.attack_cd = 50

    def draw(self, surface):
        s = pygame.Surface((40, 50), pygame.SRCALPHA)
        draw_humanoid(s, 20, 30, BOSS_COLORS[self.variant], self.face_dx, self.walk, self.flash > 0)
        big = pygame.transform.scale(s, (100, 125))
        surface.blit(big, (int(self.x - 50), int(self.y - 80)))
        cx, top = int(self.x), int(self.y) - 66                      # a crown
        pygame.draw.polygon(surface, YELLOW, [(cx - 16, top), (cx - 16, top - 12), (cx - 8, top - 5), (cx, top - 14), (cx + 8, top - 5),
                                              (cx + 16, top - 12), (cx + 16, top)])


# ---------------------------------------------------------------------------
# The game
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        self.state = "title"          # "title", "playing", "shop", "dead"
        self.cls = "warrior"          # the hero you picked
        self.shop_msg = ""
        self.level = 0
        self.player = None
        self.tick = 0
        self.banner = 0
        self.best_level = 0

    # -- setting up ---------------------------------------------------------
    def start(self, cls=None):
        """Begin a brand new run."""
        if cls is not None:
            self.cls = cls
        sx, sy = tile_center(*SPAWN_TILE)
        self.player = Player(sx, sy, self.cls)
        self.load_level(1)
        self.state = "playing"

    def load_level(self, number):
        self.level = number
        self.best_level = max(self.best_level, number)
        self.grid, self.reach = build_room()
        self.wall_rects = []
        for r in range(ROWS):
            for c in range(COLS):
                if self.grid[r][c] == 1:
                    self.wall_rects.append(pygame.Rect(c * TILE, r * TILE, TILE, TILE))
        self.exit_rect = pygame.Rect(EXIT_COLS[0] * TILE, 0, 2 * TILE, TILE)
        self.exit_open = False
        self.rebuild_solids()

        p = self.player
        p.x, p.y = tile_center(*SPAWN_TILE)
        p.invuln = 60
        p.roll_timer = 0
        if number > 1:
            p.hp = min(p.max_hp, p.hp + 25)           # a little breather between rooms

        self.enemies, self.arrows, self.pickups = [], [], []
        self.explosions, self.texts = [], []
        self.shots, self.flames, self.blasts = [], [], []
        self.boss = None
        self.spawn_enemies()
        self.spawn_chest()
        self.render_static()
        self.banner = 120

    def rebuild_solids(self):
        self._solids = self.wall_rects + ([] if self.exit_open else [self.exit_rect])

    def solids(self):
        return self._solids

    def free_tiles(self, min_dist_from_spawn):
        sx, sy = tile_center(*SPAWN_TILE)
        tiles = []
        for (r, c) in self.reach:
            x, y = tile_center(r, c)
            if r >= 2 and math.hypot(x - sx, y - sy) >= min_dist_from_spawn:
                tiles.append((r, c))
        random.shuffle(tiles)
        return tiles

    def is_boss_room(self, number=None):
        return (self.level if number is None else number) % BOSS_EVERY == 0

    def spawn_enemies(self):
        if self.is_boss_room():                           # BOSS ROOM: the boss, and two helpers
            variant = ("golem", "bonelord", "bombqueen")[(self.level // BOSS_EVERY - 1) % 3]
            x, y = tile_center(3, COLS // 2)
            self.boss = Boss(variant, x, y + 30, self.level)
            self.enemies.append(self.boss)
            self.summon("zombie", 2, self.boss)
            return
        count = min(3 + self.level * 2, 22)
        kinds = ["zombie"] * 6
        if self.level >= 2:
            kinds += ["skeleton"] * 3
        if self.level >= 3:
            kinds += ["bomber"] * 2
        if self.level == 1:
            kinds = ["zombie"] * 5 + ["skeleton"]
        placed = []
        for (r, c) in self.free_tiles(260):
            if len(placed) >= count:
                break
            x, y = tile_center(r, c)
            if any(math.hypot(x - ox, y - oy) < 60 for ox, oy in placed):
                continue
            placed.append((x, y))
            self.enemies.append(Enemy(random.choice(kinds), x, y, self.level))

    def summon(self, kind, n, near):
        """Put n new monsters on free floor near something (a boss calling for help)."""
        spots = [t for t in self.free_tiles(150) if math.hypot(tile_center(*t)[0] - near.x, tile_center(*t)[1] - near.y) < 260]
        for (r, c) in spots[:n]:
            x, y = tile_center(r, c)
            self.enemies.append(Enemy(kind, x, y, self.level))

    def give_item(self, item):
        p = self.player
        name, desc, col = ITEMS[item]
        if item in p.items:                               # (already have it: it turns into gems)
            p.gems += 10
            self.texts.append(FloatText(p.x, p.y - 40, f"{name} again: +10 gems", GEM_GREEN))
        else:
            p.items.append(item)
            self.texts.append(FloatText(p.x, p.y - 40, f"{name}! {desc}", col))

    def random_item(self):
        p = self.player
        fresh = [k for k in ITEMS if k not in p.items]
        return random.choice(fresh or list(ITEMS))

    # -- the SHOP ------------------------------------------------------------
    def shop_price(self, i):
        key, _, _, price = SHOP_ITEMS[i]
        return int(price * 1.4 ** self.player.bought.get(key, 0))

    def shop_buy(self, i):
        p = self.player
        if not 0 <= i < len(SHOP_ITEMS):
            return False
        key, name = SHOP_ITEMS[i][0], SHOP_ITEMS[i][1]
        price = self.shop_price(i)
        if p.gems < price:
            self.shop_msg = f"Not enough gems for the {name}"
            return False
        if key == "heal" and p.hp >= p.max_hp:
            self.shop_msg = "You're already at full health"
            return False
        p.gems -= price
        p.bought[key] = p.bought.get(key, 0) + 1
        if key == "heal":
            p.hp = min(p.max_hp, p.hp + 40)
        elif key == "maxhp":
            p.max_hp += 20
            p.hp = min(p.max_hp, p.hp + 20)
        elif key == "power":
            p.power += 4
        elif key == "speed":
            p.rate *= 0.88
        elif key == "item":
            item = self.random_item()
            self.give_item(item)
            self.shop_msg = f"You got: {ITEMS[item][0]} - {ITEMS[item][1]}"
            return True
        self.shop_msg = f"Bought the {name}!"
        return True

    def leave_shop(self):
        self.state = "playing"
        self.load_level(self.level + 1)

    def spawn_chest(self):
        tiles = self.free_tiles(160)
        taken = {(int(e.x // TILE), int(e.y // TILE)) for e in self.enemies}
        for (r, c) in tiles:
            if r >= 3 and (r, c) not in taken:
                x, y = tile_center(r, c)
                self.chest = Chest(x, y)
                return
        self.chest = None

    def render_static(self):
        """Draw the floor and walls once per room (they never change)."""
        s = pygame.Surface((WIDTH, HEIGHT))
        rng = random.Random(self.level * 7919 + 13)
        for r in range(ROWS):
            for c in range(COLS):
                x, y = c * TILE, r * TILE
                if self.grid[r][c] != 1:
                    base = FLOOR_A if (r + c) % 2 == 0 else FLOOR_B
                    shade = rng.randint(-4, 4)
                    pygame.draw.rect(s, tuple(clamp(v + shade, 0, 255) for v in base), (x, y, TILE, TILE))
                    pygame.draw.rect(s, (70, 68, 76), (x, y, TILE, TILE), 1)
                    roll = rng.random()
                    if roll < 0.06:                                                  # a crack
                        pygame.draw.line(s, (66, 64, 72), (x + 8, y + 10), (x + 20, y + 22), 2)
                    elif roll < 0.10:                                                # a bit of moss
                        pygame.draw.rect(s, (70, 110, 70), (x + rng.randint(4, 24), y + rng.randint(4, 24), 8, 5))
                else:
                    below_is_wall = r + 1 < ROWS and self.grid[r + 1][c] == 1
                    top_h = TILE if below_is_wall else TILE - 10
                    pygame.draw.rect(s, WALL_TOP, (x, y, TILE, top_h))
                    pygame.draw.rect(s, WALL_LINE, (x, y, TILE, top_h), 2)
                    if not below_is_wall:
                        pygame.draw.rect(s, WALL_FRONT, (x, y + top_h, TILE, TILE - top_h))
        self.static = s

    # -- things that happen -------------------------------------------------
    def on_enemy_killed(self, enemy, drop):
        if "vamp" in self.player.items:                   # VAMPIRE FANG
            self.player.hp = min(self.player.max_hp, self.player.hp + 3)
        if enemy is self.boss:                            # a BOSS: a pile of gems, potions and a magic item
            for _ in range(15):
                self.pickups.append(Pickup(enemy.x + random.randint(-40, 40), enemy.y + random.randint(-30, 30), "gem"))
            for k in (-30, 30):
                self.pickups.append(Pickup(enemy.x + k, enemy.y + 30, "potion"))
            self.pickups.append(Pickup(enemy.x, enemy.y, "item", self.random_item()))
            self.texts.append(FloatText(enemy.x, enemy.y - 60, f"{enemy.name} IS DEFEATED!", YELLOW))
            return
        if not drop:
            return
        for _ in range(random.randint(1, 2)):
            self.pickups.append(Pickup(enemy.x + random.randint(-12, 12), enemy.y + random.randint(-8, 8), "gem"))
        if random.random() < 0.12:
            self.pickups.append(Pickup(enemy.x, enemy.y, "potion"))

    def solid_at(self, px, py):
        """Is this exact point inside a wall (or the closed exit)?"""
        c, r = int(px // TILE), int(py // TILE)
        if not (0 <= r < ROWS and 0 <= c < COLS):
            return True
        tile = self.grid[r][c]
        return tile == 1 or (tile == 2 and not self.exit_open)

    def line_clear(self, x1, y1, x2, y2):
        """True if no wall is between the two points."""
        d = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(d // 14))
        for i in range(1, steps):
            if self.solid_at(x1 + (x2 - x1) * i / steps, y1 + (y2 - y1) * i / steps):
                return False
        return True

    def open_chest(self):
        ch = self.chest
        ch.opened = True
        for _ in range(random.randint(4, 7)):
            self.pickups.append(Pickup(ch.x + random.randint(-24, 24), ch.y + random.randint(-6, 22), "gem"))
        if random.random() < 0.6:
            self.pickups.append(Pickup(ch.x, ch.y + 20, "potion"))
        if random.random() < ITEM_CHEST_CHANCE:           # sometimes a MAGIC ITEM
            self.pickups.append(Pickup(ch.x + 26, ch.y + 4, "item", self.random_item()))
        self.texts.append(FloatText(ch.x, ch.y - 30, "Chest opened!", YELLOW))

    # -- one frame ----------------------------------------------------------
    def update(self, inp):
        if self.state != "playing":
            return
        self.tick += 1
        p = self.player
        if self.banner > 0:
            self.banner -= 1

        p.update(self, inp)
        for e in self.enemies:
            if e.alive:
                e.update(self)
        for a in self.arrows:
            a.update(self)
        for sh in self.shots:
            sh.update(self)
        for f in self.flames:
            f.update(self)
        for b in self.blasts:
            b.update(self)
        for pk in self.pickups:
            pk.update(self)
        for ex in self.explosions:
            ex.update()
        for t in self.texts:
            t.update()

        if inp["interact"] and self.chest and not self.chest.opened:
            if math.hypot(p.x - self.chest.x, p.y - self.chest.y) < 62:
                self.open_chest()

        self.enemies = [e for e in self.enemies if e.alive]
        self.arrows = [a for a in self.arrows if a.alive]
        self.shots = [sh for sh in self.shots if sh.alive]
        self.flames = [f for f in self.flames if f.life > 0]
        self.blasts = [b for b in self.blasts if b.alive]
        self.pickups = [pk for pk in self.pickups if pk.alive]
        self.explosions = [ex for ex in self.explosions if ex.timer > 0]
        self.texts = [t for t in self.texts if t.life > 0]

        if not self.exit_open and not self.enemies:
            self.exit_open = True
            self.rebuild_solids()
            self.texts.append(FloatText(WIDTH // 2, 80, "The exit is open!", GREEN))

        if self.exit_open:
            prect = pygame.Rect(int(p.x - p.radius), int(p.y - p.radius), 2 * p.radius, 2 * p.radius)
            if prect.colliderect(self.exit_rect):
                if self.level % SHOP_EVERY == 0 or self.is_boss_room():      # the SHOP, before the next room
                    self.state = "shop"
                    self.shop_msg = ""
                else:
                    self.load_level(self.level + 1)
                return

        if p.hp <= 0:
            p.hp = 0
            self.state = "dead"

    # -- drawing ------------------------------------------------------------
    def draw(self, surface):
        if self.state == "title":
            self.draw_title(surface)
            return
        if self.state == "shop":
            self.draw_shop(surface)
            return
        surface.blit(self.static, (0, 0))
        self.draw_exit(surface)
        for f in self.flames:
            f.draw(surface)
        for b in self.blasts:
            b.draw(surface)

        things = [self.player] + self.enemies + ([self.chest] if self.chest else [])
        for pk in self.pickups:
            pk.draw(surface)
        for t in sorted(things, key=lambda o: o.y):       # things lower on screen are drawn in front
            t.draw(surface)
        self.player.draw_slash(surface)
        for a in self.arrows:
            a.draw(surface)
        for sh in self.shots:
            sh.draw(surface)
        for ex in self.explosions:
            ex.draw(surface)
        for t in self.texts:
            t.draw(surface)
        self.draw_hud(surface)
        if self.state == "dead":
            self.draw_death(surface)

    def draw_exit(self, surface):
        r = self.exit_rect
        if self.exit_open:
            glow = 140 + int(60 * math.sin(self.tick * 0.1))
            pygame.draw.rect(surface, (30, glow, 80), r)
            for i in range(4):
                pygame.draw.rect(surface, (200, 255, 220), (r.x + 6, r.y + 6 + i * 8, r.width - 12, 3))
        else:
            pygame.draw.rect(surface, (50, 20, 24), r)
            for i in range(0, r.width, 10):
                pygame.draw.rect(surface, (150, 50, 55), (r.x + i + 2, r.y, 5, r.height))

    def draw_hud(self, surface):
        p = self.player
        pygame.draw.rect(surface, (40, 20, 24), (14, 14, 204, 20), border_radius=4)
        frac = clamp(p.hp / p.max_hp, 0, 1)
        pygame.draw.rect(surface, GREEN if frac > 0.35 else RED, (16, 16, int(200 * frac), 16), border_radius=3)
        label = font_small.render(f"HP {int(p.hp)}/{p.max_hp}", True, WHITE)
        surface.blit(label, (20, 15))
        pygame.draw.polygon(surface, GEM_GREEN, [(24, 44), (31, 52), (24, 60), (17, 52)])
        surface.blit(font_med.render(str(p.gems), True, WHITE), (40, 40))
        surface.blit(font_small.render(CLASSES[p.cls]["name"], True, CLASSES[p.cls]["body"]), (16, 70))
        for i, item in enumerate(p.items):                # your magic items
            name, _, col = ITEMS[item]
            surface.blit(font_small.render(name, True, col), (16, 92 + i * 18))
        if self.boss is not None and self.boss.alive:     # the boss's health bar
            bw = 400
            bx = WIDTH // 2 - bw // 2
            pygame.draw.rect(surface, (40, 10, 14), (bx, 44, bw, 16), border_radius=4)
            pygame.draw.rect(surface, (220, 50, 60), (bx + 2, 46, int((bw - 4) * self.boss.hp / self.boss.max_hp), 12), border_radius=3)
            nm = font_small.render(self.boss.name, True, YELLOW)
            surface.blit(nm, (WIDTH // 2 - nm.get_width() // 2, 62))

        lvl = font_med.render(f"Room {self.level}", True, WHITE)
        surface.blit(lvl, (WIDTH // 2 - lvl.get_width() // 2, 12))
        left = font_small.render(f"Monsters left: {len(self.enemies)}", True, GRAY)
        surface.blit(left, (WIDTH - left.get_width() - 14, 16))

        ready = 1 - p.roll_cd / ROLL_COOLDOWN
        pygame.draw.rect(surface, (30, 30, 36), (14, HEIGHT - 28, 104, 14), border_radius=3)
        pygame.draw.rect(surface, (90, 170, 230) if ready >= 1 else (70, 90, 110),
                         (16, HEIGHT - 26, int(100 * ready), 10), border_radius=2)
        surface.blit(font_small.render("ROLL", True, WHITE), (124, HEIGHT - 31))

        if self.chest and not self.chest.opened and \
                math.hypot(p.x - self.chest.x, p.y - self.chest.y) < 62:
            hint = font_small.render("Press E to open", True, YELLOW)
            surface.blit(hint, (int(self.chest.x - hint.get_width() / 2), int(self.chest.y - 42)))
        if self.banner > 0:
            text = ("Defeat the boss!" if self.is_boss_room() else "Clear the room!") if not self.exit_open else ""
            if text:
                b = font_big.render(f"BOSS ROOM {self.level}" if self.is_boss_room() else f"ROOM {self.level}", True, RED if self.is_boss_room() else WHITE)
                surface.blit(b, (WIDTH // 2 - b.get_width() // 2, HEIGHT // 2 - 80))
                s = font_med.render(text, True, YELLOW)
                surface.blit(s, (WIDTH // 2 - s.get_width() // 2, HEIGHT // 2 - 20))

    def draw_title(self, surface):
        surface.fill((24, 22, 30))
        for i in range(40):
            pygame.draw.rect(surface, (40, 38, 50), ((i * 97) % WIDTH, (i * 61) % HEIGHT, 30, 30))
        title = font_big.render("BLOCK CRAWLER", True, WHITE)
        surface.blit(title, (WIDTH // 2 - title.get_width() // 2, 110))
        lines = [
            "WASD - move        Mouse - aim        Left click - attack",
            "SPACE - dodge roll (you can't be hurt while rolling)",
            "E - open chests       Clear every monster to open the exit",
            "A BOSS every 5 rooms  -  a SHOP every 2 rooms  -  find MAGIC ITEMS",
        ]
        for i, line in enumerate(lines):
            t = font_small.render(line, True, GRAY)
            surface.blit(t, (WIDTH // 2 - t.get_width() // 2, 190 + i * 26))
        for i, key in enumerate(CLASS_ORDER):             # pick your hero
            c = CLASSES[key]
            x = WIDTH // 2 - 330 + i * 230
            sel = key == self.cls
            pygame.draw.rect(surface, (50, 48, 64) if sel else (34, 32, 44), (x, 310, 200, 120), border_radius=8)
            pygame.draw.rect(surface, YELLOW if sel else c["body"], (x, 310, 200, 120), 3 if sel else 2, border_radius=8)
            draw_humanoid(surface, x + 30, 380, dict(PLAYER_COLORS, body=c["body"]), 1, 0, False)
            surface.blit(font_med.render(f"{i + 1}. {c['name']}", True, WHITE), (x + 52, 320))
            surface.blit(font_small.render(f"{c['hp']} health", True, GRAY), (x + 52, 352))
            desc = font_small.render(c["desc"], True, GRAY)
            surface.blit(desc, (x + 100 - desc.get_width() // 2, 400))
        go = font_med.render("Press 1, 2 or 3 to pick a hero (or ENTER)", True, YELLOW if (pygame.time.get_ticks() // 500) % 2 else WHITE)
        surface.blit(go, (WIDTH // 2 - go.get_width() // 2, 470))

    def draw_shop(self, surface):
        surface.fill((28, 24, 34))
        p = self.player
        t = font_big.render("THE SHOP", True, YELLOW)
        surface.blit(t, (WIDTH // 2 - t.get_width() // 2, 30))
        g = font_med.render(f"You have {p.gems} gems     HP {int(p.hp)}/{p.max_hp}", True, GEM_GREEN)
        surface.blit(g, (WIDTH // 2 - g.get_width() // 2, 100))
        for i, (key, name, desc, _) in enumerate(SHOP_ITEMS):
            y = 150 + i * 64
            price = self.shop_price(i)
            ok = p.gems >= price
            pygame.draw.rect(surface, (50, 60, 50) if ok else (40, 38, 48), (WIDTH // 2 - 300, y, 600, 54), border_radius=8)
            surface.blit(font_med.render(f"{i + 1}. {name}", True, WHITE if ok else GRAY), (WIDTH // 2 - 286, y + 6))
            surface.blit(font_small.render(desc, True, GRAY), (WIDTH // 2 - 286, y + 32))
            pr = font_med.render(f"{price} gems", True, GEM_GREEN if ok else GRAY)
            surface.blit(pr, (WIDTH // 2 + 286 - pr.get_width(), y + 14))
        if self.shop_msg:
            m = font_small.render(self.shop_msg, True, YELLOW)
            surface.blit(m, (WIDTH // 2 - m.get_width() // 2, 480))
        nxt = font_med.render(f"Press ENTER for room {self.level + 1}" + ("  -  a BOSS!" if self.is_boss_room(self.level + 1) else ""), True, WHITE)
        surface.blit(nxt, (WIDTH // 2 - nxt.get_width() // 2, 520))

    def draw_death(self, surface):
        shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        shade.fill((60, 0, 0, 150))
        surface.blit(shade, (0, 0))
        t = font_big.render("YOU DIED", True, RED)
        surface.blit(t, (WIDTH // 2 - t.get_width() // 2, HEIGHT // 2 - 90))
        info = font_med.render(f"You reached room {self.level} with {self.player.gems} gems", True, WHITE)
        surface.blit(info, (WIDTH // 2 - info.get_width() // 2, HEIGHT // 2 - 10))
        again = font_small.render("Press R to try again", True, GRAY)
        surface.blit(again, (WIDTH // 2 - again.get_width() // 2, HEIGHT // 2 + 40))


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
async def main():
    screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.SCALED)
    pygame.display.set_caption("Block Crawler")
    clock = pygame.time.Clock()
    game = Game()

    running = True
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        clock.tick(FPS)

        interact = False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif game.state == "shop":
                    nums = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5]
                    if event.key in nums:
                        game.shop_buy(nums.index(event.key))
                    elif event.key in (pygame.K_RETURN, pygame.K_SPACE):
                        game.leave_shop()
                elif game.state == "title" and event.key in (pygame.K_1, pygame.K_2, pygame.K_3):
                    game.start(CLASS_ORDER[[pygame.K_1, pygame.K_2, pygame.K_3].index(event.key)])
                elif event.key == pygame.K_e:
                    interact = True
                elif event.key == pygame.K_RETURN and game.state == "title":
                    game.start()
                elif event.key == pygame.K_r and game.state == "dead":
                    game.start()

        keys = pygame.key.get_pressed()
        buttons = pygame.mouse.get_pressed()
        move_x = (1 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0) - (1 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0)
        move_y = (1 if (keys[pygame.K_s] or keys[pygame.K_DOWN]) else 0) - (1 if (keys[pygame.K_w] or keys[pygame.K_UP]) else 0)
        inp = {
            "move": (move_x, move_y),
            "aim": pygame.mouse.get_pos(),
            "attack": bool(buttons[0] or keys[pygame.K_j]),
            "roll": bool(buttons[2] or keys[pygame.K_SPACE]),
            "interact": interact,
        }

        game.update(inp)
        game.draw(screen)
        pygame.display.flip()

    pygame.quit()
    sys.exit()


asyncio.run(main())