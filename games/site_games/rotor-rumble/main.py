"""ROTOR RUMBLE - a top-down helicopter arena shooter.

Fly your helicopter around a big map, shoot the other helicopters (computer players), grab the glowing
energy they drop to LEVEL UP, and spend upgrade points to get stronger. Climb to the top of the leaderboard!

Controls:
    W A S D (or arrows)   fly
    Mouse                 aim
    Left click (hold)     shoot
    Right click / SPACE   fire a homing MISSILE (once you've upgraded MISSILES)
    1 - 7                 spend an upgrade point (when you have one)
    ENTER                 fly again after you're shot down
    ESC                   quit

Run:  ../.venv/bin/python rotor_rumble.py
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
# ---- (end of the website part) ----
import math
import random
import sys

import pygame

pygame.init()
WIDTH, HEIGHT = 1000, 680
WORLD = 3200                       # the arena is WORLD x WORLD pixels
FPS = 60
BOT_COUNT = 11                     # how many computer helicopters fly around
BOT_FIRE_SLOWER = 1.4              # computer players shoot this much slower than you (so it's fair)
BOT_AIM_WOBBLE = 0.14              # ...and their aim wobbles this much (radians)
SPAWN_SHIELD = 180                 # frames you can't be hurt after taking off (3 seconds)
CRATE_COUNT = 26                   # supply crates to shoot open (they're full of energy)

# ---- upgrades: (key, name, what it does each level, max level) ----
UPGRADES = [
    ("damage", "DAMAGE", "+20% bullet damage", 8),
    ("rate", "FIRE RATE", "shoot 12% faster", 8),
    ("speed", "SPEED", "+10% flying speed", 6),
    ("armor", "ARMOUR", "+25 max health", 8),
    ("repair", "REPAIR", "heal faster", 6),
    ("guns", "MORE GUNS", "+1 gun (fan of bullets)", 3),
    ("missile", "MISSILES", "homing missiles (SPACE)", 4),
]
XP_FOR_LEVEL = lambda lv: int(40 * lv ** 1.35)        # energy needed for the next level

NAMES = ["Hornet", "Blade", "Vortex", "Talon", "Skyjack", "Rotorhead", "Nimbus", "Raptor", "Gale", "Cobra", "Whirly",
         "Zephyr", "Falcon", "Thunder", "Kestrel", "Buzz", "Typhoon", "Spinner", "Striker", "Comet"]
COLORS = [(230, 80, 70), (80, 160, 240), (250, 200, 60), (160, 90, 230), (60, 200, 120), (250, 140, 50), (240, 100, 190),
          (120, 220, 230), (200, 200, 210), (150, 200, 70), (230, 150, 150), (100, 120, 230)]
PLAYER_COLOR = (60, 230, 140)

WHITE = (255, 255, 255)
DIM = (170, 180, 200)
GOLD = (255, 214, 90)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Rotor Rumble")
clock = pygame.time.Clock()
font_tiny = pygame.font.SysFont("Arial", 13, bold=True)
font_small = pygame.font.SysFont("Arial", 17, bold=True)
font_med = pygame.font.SysFont("Arial", 26, bold=True)
font_big = pygame.font.SysFont("Arial", 60, bold=True)


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def angle_diff(a, b):
    return (a - b + math.pi) % math.tau - math.pi


# ---------------------------------------------------------------------------
# The map: grass, a river, roads and buildings (helicopters fly over all of it)
# ---------------------------------------------------------------------------
def make_map(seed=4):
    rng = random.Random(seed)
    tile = 160
    patches = []
    for gx in range(0, WORLD, tile):
        for gy in range(0, WORLD, tile):
            g = rng.randint(-10, 10)
            patches.append((gx, gy, (70 + g, 130 + g, 70 + g // 2)))
    river = [(0, 900)]
    x, y = 0, 900
    while x < WORLD:
        x += 200
        y = clamp(y + rng.randint(-160, 160), 500, 2700)
        river.append((x, y))
    buildings = []
    for _ in range(90):
        w, h = rng.randint(60, 150), rng.randint(60, 150)
        buildings.append((rng.randint(0, WORLD - w), rng.randint(0, WORLD - h), w, h, rng.choice([(120, 120, 130), (150, 110, 90), (110, 130, 150)])))
    trees = [(rng.randint(0, WORLD), rng.randint(0, WORLD), rng.randint(12, 22)) for _ in range(260)]
    return {"patches": patches, "tile": tile, "river": river, "buildings": buildings, "trees": trees}


def draw_map(surface, m, cx, cy):
    surface.fill((60, 110, 60))
    t = m["tile"]
    for gx, gy, col in m["patches"]:
        sx, sy = gx - cx, gy - cy
        if -t < sx < WIDTH and -t < sy < HEIGHT:
            pygame.draw.rect(surface, col, (sx, sy, t + 1, t + 1))
    pts = [(x - cx, y - cy) for x, y in m["river"]]
    pygame.draw.lines(surface, (60, 120, 200), False, pts, 70)
    pygame.draw.lines(surface, (90, 150, 220), False, pts, 40)
    for x, y, w, h, col in m["buildings"]:
        sx, sy = x - cx, y - cy
        if -w < sx < WIDTH and -h < sy < HEIGHT:
            pygame.draw.rect(surface, (40, 50, 40), (sx + 8, sy + 8, w, h))          # shadow
            pygame.draw.rect(surface, col, (sx, sy, w, h))
            pygame.draw.rect(surface, tuple(c - 30 for c in col), (sx, sy, w, h), 3)
            pygame.draw.rect(surface, tuple(min(255, c + 25) for c in col), (sx + 10, sy + 10, w - 20, h - 20), 1)
    for x, y, r in m["trees"]:
        sx, sy = x - cx, y - cy
        if -r < sx < WIDTH + r and -r < sy < HEIGHT + r:
            pygame.draw.circle(surface, (40, 90, 45), (int(sx) + 4, int(sy) + 4), r)
            pygame.draw.circle(surface, (50, 120, 55), (int(sx), int(sy)), r)
    # the edge of the arena
    pygame.draw.rect(surface, (230, 60, 60), (-cx, -cy, WORLD, WORLD), 6)


# ---------------------------------------------------------------------------
# Things that fly
# ---------------------------------------------------------------------------
class Copter:
    def __init__(self, name, color, is_player=False):
        self.name, self.color, self.is_player = name, color, is_player
        self.reset()

    def reset(self):
        self.x, self.y = random.uniform(200, WORLD - 200), random.uniform(200, WORLD - 200)
        self.vx = self.vy = 0.0
        self.heading = random.uniform(0, math.tau)     # where the body points (it turns to face where it's flying)
        self.aim = self.heading                        # where the gun points
        self.level, self.xp, self.points = 1, 0, 0
        self.ups = {k: 0 for k, *_ in UPGRADES}
        self.hp = self.max_hp()
        self.alive = True
        self.cooldown = 0
        self.missile_cd = 0
        self.rotor = random.uniform(0, math.tau)
        self.flash = 0
        self.score = 0
        self.kills = 0
        self.regen_wait = 0
        self.last_hit_by = None
        self.shield = SPAWN_SHIELD if self.is_player else 0
        # (computer players)
        self.target = None
        self.wander = (random.uniform(300, WORLD - 300), random.uniform(300, WORLD - 300))
        self.think = 0
        self.skill = random.uniform(0.5, 1.0)

    # ---- stats from upgrades ----
    def max_hp(self):
        return 100 + 25 * self.ups["armor"]

    def speed(self):
        return 4.2 * (1 + 0.10 * self.ups["speed"])

    def damage(self):
        return 10 * (1 + 0.2 * self.ups["damage"])

    def fire_delay(self):
        return max(4, int(14 * (0.88 ** self.ups["rate"]) * (1 if self.is_player else BOT_FIRE_SLOWER)))

    def radius(self):
        return 22

    def gain_xp(self, amount):
        self.xp += amount
        self.score += amount
        while self.xp >= XP_FOR_LEVEL(self.level):
            self.xp -= XP_FOR_LEVEL(self.level)
            self.level += 1
            self.points += 1
            self.hp = min(self.max_hp(), self.hp + 20)
            if not self.is_player:
                self.bot_spend()

    def upgrade(self, i):
        key, name, desc, top = UPGRADES[i]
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

    # ---- flying ----
    def fly(self, ax, ay):
        """Push the helicopter in direction (ax, ay); it has momentum, so it drifts a little."""
        length = math.hypot(ax, ay)
        if length:
            ax, ay = ax / length, ay / length
        self.vx += ax * 0.45
        self.vy += ay * 0.45
        top = self.speed()
        sp = math.hypot(self.vx, self.vy)
        if sp > top:
            self.vx, self.vy = self.vx / sp * top, self.vy / sp * top
        self.vx *= 0.95
        self.vy *= 0.95
        self.x = clamp(self.x + self.vx, 30, WORLD - 30)
        self.y = clamp(self.y + self.vy, 30, WORLD - 30)
        if sp > 0.5:                                          # the body turns (smoothly) to face where it's going
            want = math.atan2(self.vy, self.vx)
            self.heading += clamp(angle_diff(want, self.heading), -0.08, 0.08)
        self.rotor += 0.5

    def update_common(self):
        if self.cooldown > 0:
            self.cooldown -= 1
        if self.missile_cd > 0:
            self.missile_cd -= 1
        if self.flash > 0:
            self.flash -= 1
        if self.shield > 0:
            self.shield -= 1
        if self.regen_wait > 0:
            self.regen_wait -= 1
        else:                                                 # heals slowly when it hasn't been hit for a while
            self.hp = min(self.max_hp(), self.hp + 0.08 * (1 + 0.6 * self.ups["repair"]))

    def shoot(self, game):
        if self.cooldown > 0:
            return
        self.cooldown = self.fire_delay()
        guns = 1 + self.ups["guns"]
        spread = 0.13
        wobble = 0 if self.is_player else random.uniform(-BOT_AIM_WOBBLE, BOT_AIM_WOBBLE) * (1.5 - self.skill)
        for i in range(guns):
            a = self.aim + wobble + (i - (guns - 1) / 2) * spread
            bx, by = self.x + math.cos(self.aim) * 26, self.y + math.sin(self.aim) * 26
            game.bullets.append(Bullet(bx, by, a, self.damage(), self))

    def fire_missile(self, game):
        if self.ups["missile"] <= 0 or self.missile_cd > 0:
            return
        self.missile_cd = int(150 * (0.85 ** (self.ups["missile"] - 1)))
        game.missiles.append(Missile(self.x, self.y, self.aim, 30 + 12 * self.ups["missile"], self))

    def hurt(self, amount, by, game):
        if not self.alive or self.shield > 0:
            return
        self.hp -= amount
        self.flash = 5
        self.regen_wait = 240
        self.last_hit_by = by
        if self.hp <= 0:
            self.alive = False
            game.shot_down(self, by)

    # ---- the computer's brain ----
    def bot_update(self, game):
        self.think -= 1
        if self.think <= 0:
            self.think = random.randint(20, 40)
            best, best_d = None, 650
            for c in game.copters:                           # the closest other helicopter in range
                if c is not self and c.alive:
                    d = math.hypot(c.x - self.x, c.y - self.y)
                    if d < best_d:
                        best, best_d = c, d
            self.target = best
            if self.target is None:                          # nobody near: go for energy or wander
                orbs = [o for o in game.orbs if math.hypot(o.x - self.x, o.y - self.y) < 500]
                if orbs:
                    o = min(orbs, key=lambda o: math.hypot(o.x - self.x, o.y - self.y))
                    self.wander = (o.x, o.y)
                elif math.hypot(self.wander[0] - self.x, self.wander[1] - self.y) < 80:
                    self.wander = (random.uniform(300, WORLD - 300), random.uniform(300, WORLD - 300))
        t = self.target
        if t is not None and t.alive:
            dx, dy = t.x - self.x, t.y - self.y
            d = math.hypot(dx, dy) or 1
            lead = d / 11.0                                   # aim a little ahead of where it's going
            want = math.atan2(t.y + t.vy * lead - self.y, t.x + t.vx * lead - self.x)
            self.aim += clamp(angle_diff(want, self.aim), -0.12 * self.skill, 0.12 * self.skill)
            if self.hp < self.max_hp() * 0.25:               # badly hurt: run away
                self.fly(-dx, -dy)
            elif d > 320:
                self.fly(dx, dy)
            else:                                            # circle around the target
                self.fly(-dy + dx * 0.2, dx + dy * 0.2)
            if d < 560 and abs(angle_diff(want, self.aim)) < 0.25:
                self.shoot(game)
                if self.ups["missile"] and random.random() < 0.02:
                    self.fire_missile(game)
        else:
            self.fly(self.wander[0] - self.x, self.wander[1] - self.y)
            self.aim += clamp(angle_diff(self.heading, self.aim), -0.05, 0.05)

    def draw(self, surface, cx, cy):
        sx, sy = self.x - cx, self.y - cy
        if not (-80 < sx < WIDTH + 80 and -80 < sy < HEIGHT + 80):
            return
        h = self.heading
        fx, fy = math.cos(h), math.sin(h)
        px, py = -fy, fx
        col = WHITE if self.flash else self.color
        dark = tuple(int(c * 0.6) for c in self.color)
        pygame.draw.ellipse(surface, (30, 50, 30), (sx - 20 + 14, sy - 12 + 18, 40, 24))       # shadow on the ground
        tail = (sx - fx * 44, sy - fy * 44)                                                   # tail boom and tail rotor
        pygame.draw.line(surface, dark, (sx, sy), tail, 6)
        pygame.draw.line(surface, (40, 40, 40), (tail[0] + px * 9, tail[1] + py * 9), (tail[0] - px * 9, tail[1] - py * 9), 3)
        body = [(sx + fx * 24, sy + fy * 24), (sx + fx * 8 + px * 14, sy + fy * 8 + py * 14), (sx - fx * 16 + px * 10, sy - fy * 16 + py * 10),
                (sx - fx * 16 - px * 10, sy - fy * 16 - py * 10), (sx + fx * 8 - px * 14, sy + fy * 8 - py * 14)]
        pygame.draw.polygon(surface, col, body)
        pygame.draw.polygon(surface, dark, body, 2)
        pygame.draw.circle(surface, (150, 210, 255), (int(sx + fx * 12), int(sy + fy * 12)), 7)   # cockpit window
        gx, gy = sx + math.cos(self.aim) * 30, sy + math.sin(self.aim) * 30                      # the gun
        pygame.draw.line(surface, (40, 40, 45), (sx, sy), (gx, gy), 5)
        for k in range(2):                                                                     # the main rotor (a spinning blur)
            a = self.rotor + k * math.pi / 2
            ox, oy = math.cos(a) * 36, math.sin(a) * 36
            pygame.draw.line(surface, (30, 30, 30), (sx - ox, sy - oy), (sx + ox, sy + oy), 3)
        pygame.draw.circle(surface, (60, 60, 60), (int(sx), int(sy)), 5)
        if self.shield > 0 and (self.shield > 40 or self.shield % 8 < 4):          # the take-off shield
            pygame.draw.circle(surface, (140, 220, 255), (int(sx), int(sy)), 40, 3)
        # name and health
        name = font_tiny.render(f"{self.name}  Lv {self.level}", True, WHITE)
        surface.blit(name, (sx - name.get_width() // 2, sy - 52))
        frac = clamp(self.hp / self.max_hp(), 0, 1)
        pygame.draw.rect(surface, (40, 20, 20), (sx - 24, sy + 34, 48, 6))
        pygame.draw.rect(surface, (90, 230, 110) if frac > 0.35 else (240, 80, 60), (sx - 24, sy + 34, int(48 * frac), 6))


class Bullet:
    def __init__(self, x, y, angle, damage, owner):
        self.x, self.y = x, y
        self.vx, self.vy = math.cos(angle) * 13, math.sin(angle) * 13
        self.damage, self.owner = damage, owner
        self.life = 55
        self.alive = True

    def update(self, game):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.life <= 0:
            self.alive = False
            return
        for c in game.copters:
            if c.alive and c is not self.owner and math.hypot(c.x - self.x, c.y - self.y) < c.radius():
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
        col = self.owner.color
        pygame.draw.line(surface, col, (sx, sy), (sx - self.vx * 0.8, sy - self.vy * 0.8), 4)
        pygame.draw.circle(surface, WHITE, (int(sx), int(sy)), 2)


class Missile:
    """A homing missile: it turns toward the nearest enemy and explodes."""

    def __init__(self, x, y, angle, damage, owner):
        self.x, self.y, self.angle, self.damage, self.owner = x, y, angle, damage, owner
        self.life = 150
        self.alive = True

    def update(self, game):
        self.life -= 1
        targets = [c for c in game.copters if c.alive and c is not self.owner and math.hypot(c.x - self.x, c.y - self.y) < 500]
        if targets:
            t = min(targets, key=lambda c: math.hypot(c.x - self.x, c.y - self.y))
            self.angle += clamp(angle_diff(math.atan2(t.y - self.y, t.x - self.x), self.angle), -0.07, 0.07)
        self.x += math.cos(self.angle) * 9
        self.y += math.sin(self.angle) * 9
        game.smoke.append([self.x, self.y, 30])
        hit = any(c.alive and c is not self.owner and math.hypot(c.x - self.x, c.y - self.y) < c.radius() + 6 for c in game.copters)
        if hit or self.life <= 0:
            self.alive = False
            game.booms.append([self.x, self.y, 0, 70])
            for c in game.copters:
                if c.alive and c is not self.owner and math.hypot(c.x - self.x, c.y - self.y) < 70:
                    c.hurt(self.damage, self.owner, game)

    def draw(self, surface, cx, cy):
        sx, sy = self.x - cx, self.y - cy
        fx, fy = math.cos(self.angle), math.sin(self.angle)
        pygame.draw.line(surface, (220, 220, 230), (sx - fx * 10, sy - fy * 10), (sx + fx * 8, sy + fy * 8), 5)
        pygame.draw.circle(surface, (255, 80, 60), (int(sx + fx * 8), int(sy + fy * 8)), 3)


class Orb:
    """Glowing energy. Fly over it to collect it (it's pulled toward you when you're close)."""

    def __init__(self, x, y, value):
        self.x, self.y, self.value = x + random.uniform(-30, 30), y + random.uniform(-30, 30), value
        self.alive = True
        self.t = random.uniform(0, 6)

    def update(self, game):
        self.t += 0.1
        for c in game.copters:
            if c.alive:
                d = math.hypot(c.x - self.x, c.y - self.y)
                if d < 110:
                    self.x += (c.x - self.x) / max(d, 1) * 6
                    self.y += (c.y - self.y) / max(d, 1) * 6
                if d < 26:
                    c.gain_xp(self.value)
                    self.alive = False
                    return

    def draw(self, surface, cx, cy):
        sx, sy = int(self.x - cx), int(self.y - cy)
        r = 5 + min(6, self.value // 8) + int(math.sin(self.t) * 1.5)
        pygame.draw.circle(surface, (120, 255, 220), (sx, sy), r + 3, 2)
        pygame.draw.circle(surface, (210, 255, 240), (sx, sy), r)


class Crate:
    """A supply crate: shoot it open for energy."""

    def __init__(self):
        self.x, self.y = random.uniform(150, WORLD - 150), random.uniform(150, WORLD - 150)
        self.hp = 40
        self.alive = True

    def hurt(self, amount, by, game):
        self.hp -= amount
        if self.hp <= 0 and self.alive:
            self.alive = False
            for _ in range(4):
                game.orbs.append(Orb(self.x, self.y, 8))

    def draw(self, surface, cx, cy):
        sx, sy = int(self.x - cx), int(self.y - cy)
        pygame.draw.rect(surface, (150, 105, 50), (sx - 16, sy - 16, 32, 32))
        pygame.draw.rect(surface, (90, 60, 25), (sx - 16, sy - 16, 32, 32), 3)
        pygame.draw.line(surface, (90, 60, 25), (sx - 16, sy - 16), (sx + 16, sy + 16), 3)
        pygame.draw.line(surface, (90, 60, 25), (sx + 16, sy - 16), (sx - 16, sy + 16), 3)


# ---------------------------------------------------------------------------
# The game
# ---------------------------------------------------------------------------
class Game:
    def __init__(self):
        self.map = make_map()
        self.player = Copter("YOU", PLAYER_COLOR, is_player=True)
        names = random.sample(NAMES, BOT_COUNT)
        self.copters = [self.player] + [Copter(n, COLORS[i % len(COLORS)]) for i, n in enumerate(names)]
        self.bullets, self.missiles, self.orbs, self.booms, self.smoke = [], [], [], [], []
        self.crates = [Crate() for _ in range(CRATE_COUNT)]
        self.feed = []                       # "X shot down Y" messages: [text, frames left]
        self.dead_timer = 0
        self.shot_by = None
        self.cam = (0, 0)
        for c in self.copters[1:]:           # the computer players start at slightly different levels
            c.gain_xp(random.randint(0, 120))

    def shot_down(self, victim, by):
        self.booms.append([victim.x, victim.y, 0, 90])
        drop = 20 + int(victim.score * 0.4)               # it drops energy (more if it was big)
        for _ in range(min(10, 3 + drop // 25)):
            self.orbs.append(Orb(victim.x, victim.y, max(6, drop // 8)))
        if by is not None:
            by.kills += 1
            by.score += 50
        self.feed.append([f"{by.name if by else 'Something'} shot down {victim.name}", 240])
        if victim.is_player:
            self.dead_timer = 1
            self.shot_by = by.name if by else "something"
        else:
            victim.respawn_in = random.randint(120, 300)

    def update(self, inp):
        p = self.player
        # ---- you ----
        if p.alive:
            p.fly(*inp["move"])
            mx, my = inp["aim"]
            p.aim = math.atan2(my + self.cam[1] - p.y, mx + self.cam[0] - p.x)
            if inp["shoot"]:
                p.shoot(self)
            if inp["missile"]:
                p.fire_missile(self)
            for i in inp["upgrades"]:
                p.upgrade(i)
        elif self.dead_timer:
            self.dead_timer += 1
        # ---- everyone ----
        for c in self.copters:
            if c.alive:
                c.update_common()
                if not c.is_player:
                    c.bot_update(self)
            elif not c.is_player:
                c.respawn_in -= 1
                if c.respawn_in <= 0:                      # computer players come back (starting over)
                    c.reset()
                    c.gain_xp(random.randint(0, 400))
        for group in (self.bullets, self.missiles, self.orbs):
            for o in group:
                o.update(self)
        self.bullets = [b for b in self.bullets if b.alive]
        self.missiles = [m for m in self.missiles if m.alive]
        self.orbs = [o for o in self.orbs if o.alive]
        self.crates = [c for c in self.crates if c.alive]
        while len(self.crates) < CRATE_COUNT:
            self.crates.append(Crate())
        if len(self.orbs) < 60 and random.random() < 0.05:             # a little loose energy appears now and then
            self.orbs.append(Orb(random.uniform(100, WORLD - 100), random.uniform(100, WORLD - 100), 5))
        for b in self.booms:
            b[2] += 1
        self.booms = [b for b in self.booms if b[2] < 30]
        for s in self.smoke:
            s[2] -= 1
        self.smoke = [s for s in self.smoke if s[2] > 0]
        for f in self.feed:
            f[1] -= 1
        self.feed = [f for f in self.feed if f[1] > 0][-5:]
        # the camera follows you
        self.cam = (clamp(p.x - WIDTH / 2, -100, WORLD - WIDTH + 100), clamp(p.y - HEIGHT / 2, -100, WORLD - HEIGHT + 100))

    def respawn_player(self):
        self.player.reset()
        self.dead_timer = 0

    # ---- drawing ----
    def draw(self, surface):
        cx, cy = self.cam
        draw_map(surface, self.map, cx, cy)
        for cr in self.crates:
            if -40 < cr.x - cx < WIDTH + 40 and -40 < cr.y - cy < HEIGHT + 40:
                cr.draw(surface, cx, cy)
        for o in self.orbs:
            if -20 < o.x - cx < WIDTH + 20 and -20 < o.y - cy < HEIGHT + 20:
                o.draw(surface, cx, cy)
        for s in self.smoke:
            pygame.draw.circle(surface, (200, 200, 200), (int(s[0] - cx), int(s[1] - cy)), max(1, s[2] // 6))
        for b in self.bullets:
            b.draw(surface, cx, cy)
        for m in self.missiles:
            m.draw(surface, cx, cy)
        for c in self.copters:
            if c.alive:
                c.draw(surface, cx, cy)
        for x, y, t, r in self.booms:
            rr = int(r * (0.3 + t / 30))
            pygame.draw.circle(surface, (255, 160, 60), (int(x - cx), int(y - cy)), rr)
            pygame.draw.circle(surface, (255, 240, 170), (int(x - cx), int(y - cy)), max(2, rr // 2))
        self.draw_hud(surface)

    def draw_hud(self, surface):
        p = self.player
        # level and energy bar (bottom middle)
        need = XP_FOR_LEVEL(p.level)
        bw = 420
        bx = WIDTH // 2 - bw // 2
        pygame.draw.rect(surface, (20, 24, 30), (bx, HEIGHT - 34, bw, 18), border_radius=9)
        pygame.draw.rect(surface, (120, 255, 220), (bx + 2, HEIGHT - 32, int((bw - 4) * p.xp / need), 14), border_radius=7)
        lab = font_small.render(f"LEVEL {p.level}     SCORE {p.score}     KILLS {p.kills}", True, WHITE)
        surface.blit(lab, (WIDTH // 2 - lab.get_width() // 2, HEIGHT - 58))
        # upgrades (bottom left)
        y0 = HEIGHT - 20 - 24 * len(UPGRADES)
        if p.points:
            t = font_small.render(f"UPGRADE POINTS: {p.points}  (press 1-7)", True, GOLD)
            surface.blit(t, (14, y0 - 26))
        for i, (key, name, desc, top) in enumerate(UPGRADES):
            y = y0 + i * 24
            lv = p.ups[key]
            can = p.points > 0 and lv < top
            pygame.draw.rect(surface, (30, 60, 40) if can else (24, 26, 34), (10, y, 250, 21), border_radius=5)
            surface.blit(font_tiny.render(f"{i + 1} {name}", True, GOLD if can else DIM), (16, y + 3))
            for k in range(top):
                pygame.draw.rect(surface, (120, 255, 220) if k < lv else (60, 64, 80), (130 + k * 15, y + 6, 12, 9))
        # leaderboard (top right)
        board = sorted(self.copters, key=lambda c: -c.score)[:8]
        pygame.draw.rect(surface, (14, 18, 24), (WIDTH - 220, 10, 210, 30 + 22 * len(board)), border_radius=8)
        surface.blit(font_small.render("LEADERBOARD", True, GOLD), (WIDTH - 208, 16))
        for i, c in enumerate(board):
            col = PLAYER_COLOR if c.is_player else (WHITE if c.alive else (120, 120, 130))
            surface.blit(font_tiny.render(f"{i + 1}. {c.name}", True, col), (WIDTH - 208, 42 + i * 22))
            sc = font_tiny.render(str(c.score), True, col)
            surface.blit(sc, (WIDTH - 20 - sc.get_width(), 42 + i * 22))
        # who shot down who (top left)
        for i, (text, left) in enumerate(self.feed):
            surface.blit(font_tiny.render(text, True, (255, 200, 170)), (14, 14 + i * 18))
        # minimap (bottom right)
        mm = 150
        mx0, my0 = WIDTH - mm - 12, HEIGHT - mm - 12
        pygame.draw.rect(surface, (20, 40, 24), (mx0, my0, mm, mm))
        pygame.draw.rect(surface, (200, 200, 200), (mx0, my0, mm, mm), 2)
        for c in self.copters:
            if c.alive:
                pygame.draw.circle(surface, PLAYER_COLOR if c.is_player else (230, 80, 70), (int(mx0 + c.x / WORLD * mm), int(my0 + c.y / WORLD * mm)), 4 if c.is_player else 2)
        if p.ups["missile"]:
            ready = p.missile_cd <= 0
            surface.blit(font_small.render("MISSILE READY (SPACE)" if ready else "missile reloading...", True, GOLD if ready else DIM), (WIDTH // 2 - 100, HEIGHT - 84))
        if not p.alive:
            shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            shade.fill((0, 0, 0, 140))
            surface.blit(shade, (0, 0))
            for text, font, col, y in (("SHOT DOWN!", font_big, (255, 90, 70), 220), (f"by {self.shot_by}", font_med, WHITE, 300),
                                       (f"Score {p.score}   -   Level {p.level}   -   Kills {p.kills}", font_med, GOLD, 345),
                                       ("Press ENTER to fly again", font_small, DIM, 410)):
                img = font.render(text, True, col)
                surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))


def draw_title(surface, t):
    surface.fill((30, 60, 40))
    for i in range(12):
        a = t * 0.08 + i * math.pi / 6
        pygame.draw.line(surface, (40, 80, 50), (WIDTH // 2, 260), (WIDTH // 2 + math.cos(a) * 700, 260 + math.sin(a) * 700), 30)
    lines = [("ROTOR RUMBLE", font_big, WHITE, 150), ("Shoot the other helicopters. Grab their energy. Level up. Top the leaderboard!", font_small, DIM, 240),
             ("WASD fly    Mouse aim    Click shoot    SPACE missile    1-7 upgrades", font_small, WHITE, 300),
             ("Press ENTER to take off", font_med, GOLD, 400)]
    for text, font, col, y in lines:
        img = font.render(text, True, col)
        surface.blit(img, (WIDTH // 2 - img.get_width() // 2, y))


async def main():
    game = None
    t = 0
    upgrade_keys = [pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7]
    running = True
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        clock.tick(FPS)
        t += 1
        ups, missile = [], False
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif event.key == pygame.K_RETURN:
                    if game is None:
                        game = Game()
                    elif not game.player.alive:
                        game.respawn_player()
                elif event.key in upgrade_keys:
                    ups.append(upgrade_keys.index(event.key))
                elif event.key == pygame.K_SPACE:
                    missile = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3:
                missile = True
        if game is None:
            draw_title(screen, t)
        else:
            keys = pygame.key.get_pressed()
            move = ((keys[pygame.K_d] or keys[pygame.K_RIGHT]) - (keys[pygame.K_a] or keys[pygame.K_LEFT]),
                    (keys[pygame.K_s] or keys[pygame.K_DOWN]) - (keys[pygame.K_w] or keys[pygame.K_UP]))
            inp = {"move": move, "aim": pygame.mouse.get_pos(), "shoot": pygame.mouse.get_pressed()[0], "missile": missile, "upgrades": ups}
            game.update(inp)
            game.draw(screen)
        pygame.display.flip()
    pygame.quit()
    sys.exit()


asyncio.run(main())
