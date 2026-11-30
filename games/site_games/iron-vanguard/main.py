"""
Ashes of the Iron Machines - an original run-and-gun side-scrolling shooter inspired by
classic 2D military action games. This is an original game with its own
story, characters, enemies, and level design, not a copy of any existing
commercial title.

Play solo or in local 2-player co-op. Fight through  increasingly long and
difficult warzones, each guarded by a different boss, using an arsenal of
six distinctly-styled weapons that stick with you until you die.

Controls (Player 1):
    A / D                    - Move
    SPACE / W                - Jump (tap again in mid-air for a double jump)
    Mouse                    - Aim
    Left Click or J          - Shoot / hold for flamethrower
    (hold jump)               - Fly, if you've picked up a jetpack
    Every mode asks two questions before it starts:
      1) MANUAL AIM or AUTO-AIM? (auto-aim aims at the nearest enemy for you; the mouse
         takes over when none are near. In 2 PLAYER this is Player 1's choice.)
      2) CRAZY mode: yes or no? Crazy = random SURPRISES every few seconds (low gravity,
         enemies that explode, supply drops, ambushes, star power...), enemies drop
         things 35% of the time, and jetpacks have a bigger, faster-refilling tank.
         (The normal game has ONE surprise per level.) A surprise STICKS AROUND until the next
         one replaces it - even into the next level. (Supply drops and ambushes happen once,
         and Star Power wears off after 5 seconds.)

New enemies (normal and crazy, phased in from level 2): DRONE (flies, drops bombs), WASP
(circles then dives), GUNSHIP (tough flyer), SPLITTER (splits in two when killed), BLINKER
(teleports behind you), SAPPER (its shots switch your jetpack off), SHIELD DRONE (protects
nearby enemies - shoot it first).

Controllers: plug one in (Xbox / PlayStation / Switch style) and it just works. Left stick or D-pad moves, A jumps
(hold it with a jetpack to fly), RT / X / RB shoots, the right stick aims, Start pauses. Controller 1 plays Player 1
and controller 2 plays Player 2. The menus work with the D-pad and A too (and with arrow keys + Enter).
Sound: every sound effect is made by the game itself while it starts (no sound files). Press M to mute / unmute, or use
the SOUND row of the pause menu (Left / Right change the volume). Your sound choice is saved. If there is no sound device
the game just runs silently. The SOUND TEST screen (pause menu, or T on the main menu) plays any sound by name.
The sounds have a modern, layered feel (a crack, a punchy body, deep sub-bass and a room tail, in stereo). To use real recorded
sounds, press O on the SOUND TEST screen to make a 'sounds' folder next to the game, and put files like shoot_pistol.wav in it.

Controller settings (pause menu, or C on the main menu): choose which button jumps / shoots / pauses, swap the sticks,
change the dead zone, turn rumble off or up, and watch a live view of your controller. They're saved too.
Pause: P, Esc or Start. Difficulty (EASY / NORMAL / HARD) is on the main menu (or Q / E). Your difficulty and graphics
choice are saved in a small file next to the game (iron_vanguard_save.json).

Prize room: beat a boss (all but the final one) and you walk into a vault. Stand next to a prize and press your shoot key to take it
(1 pick in 1 PLAYER / Mirror modes, 1 pick each in 2 PLAYER). Prizes: a weapon, a jetpack, or a perk that lasts the
whole run - SPARE LIFE (start each level with +1 life), HEAVY ROUNDS (damage), QUICK TRIGGER (fire rate),
ARMOR PLATING, SCAVENGER (loot).

Keeping it smooth: enemies SLEEP until you get close (a whole fight wakes up together), only so many
can chase you at once, dead and far-left-behind enemies are removed, and off-screen things aren't drawn. Press TAB to see
the game's speed (FPS), and G (or F4) to switch the graphics between HIGH and LOW. (TAB / G always work;
on a Mac the F-keys need the fn key held.) If the game runs slowly it switches to LOW by itself.

Controls (Player 2 - co-op):
    LEFT / RIGHT arrows      - Move
    RIGHT SHIFT               - Jump (tap again in mid-air for a double jump)
    (aiming)                 - Automatic! Player 2 aims at the nearest enemy.
                               (If none are close, UP arrow aims up / diagonal up.)
    RIGHT CTRL                - Shoot / hold for flamethrower
    (hold jump)               - Fly, if you've picked up a jetpack

    R                        - Return to menu after Victory / Game Over
    P or ESC                 - Pause (ESC quits when you're on the menus)

Install pygame first if you don't have it:
    pip install pygame

Then run:
    python contra.py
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
            return "copper-cloud:iron-vanguard:" + _web_os.path.basename(str(p))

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
import sys
import os
import json
import hashlib
from array import array
from time import perf_counter

# ---------------------------------------------------------------------------
# Setup
# ---------------------------------------------------------------------------
pygame.init()

SCREEN_WIDTH = 900
SCREEN_HEIGHT = 600
GROUND_Y = 520
FPS = 60

SKY_TOP = (45, 35, 40)
SKY_BOTTOM = (150, 70, 40)
GROUND_COLOR = (55, 42, 35)
GROUND_TOP_COLOR = (75, 40, 28)
FIRE_COLORS = [(220, 60, 20), (255, 150, 30), (255, 210, 90)]
BLACK = (20, 20, 20)
WHITE = (255, 255, 255)
GRAY = (110, 110, 110)
DARK_GRAY = (60, 60, 60)
RED = (210, 60, 60)
GREEN = (70, 180, 90)
YELLOW = (230, 200, 50)
BLUE = (70, 120, 220)
CYAN_P2 = (60, 190, 190)
PURPLE = (160, 70, 190)
ORANGE = (230, 140, 40)
FLAME_COLORS = [(255, 120, 30), (255, 170, 40), (255, 210, 90)]
JETPACK_FLAME_COLORS = [(120, 200, 255), (180, 230, 255), (255, 255, 255)]

screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))          # (website: the page shows it in its own box)
pygame.display.set_caption("Ashes of the Iron Machines")
clock = pygame.time.Clock()
world_surface = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))   # the world is drawn here first, then shown (shaken) on the screen
try:
    world_surface = world_surface.convert()
except Exception:
    pass
screen_shake = 0.0     # how hard the screen is shaking right now (decays by itself)
hurt_flash = 0         # frames of red damage flash left
bomb_flash = 0         # frames of white SUPER BOMB flash left

font_small = pygame.font.SysFont("Arial", 16)
font_med = pygame.font.SysFont("Arial", 24, bold=True)
font_big = pygame.font.SysFont("Arial", 48, bold=True)
font_title = pygame.font.SysFont("Arial", 72, bold=True)
font_title_two = pygame.font.SysFont("Arial", 56, bold=True)       # the big second line of the two-line title
font_hud = pygame.font.SysFont("Arial", 18, bold=True)
font_tiny = pygame.font.SysFont("Arial", 13)
font_micro = pygame.font.SysFont("Arial", 11)       # for text that has to squeeze into a small space (the class cards)

GRAVITY = 0.85
JUMP_STRENGTH = -16.5
DOUBLE_JUMP_STRENGTH = -14.0
PLAYER_SPEED = 5
STARTING_LIVES = 3
PLAYER_MAX_HP = 100
INVULN_FRAMES = 90
HIT_INVULN_FRAMES = 30
CONTACT_DAMAGE = 20
BOSS_CONTACT_DAMAGE = 30
LASER_BEAM_DAMAGE = 22         # an enemy laser turret's beam (one hit per beam, because you're briefly invulnerable after being hit)
LASER_BEAM_LENGTH = 640
# HEAT-SEEKING MISSILES (every boss): they curve after you for 5 seconds. Your bullets can shoot them down.
BOSS_SEEKER_FIRST = 240       # the first ones come 4 seconds into the fight...
BOSS_SEEKER_EVERY = (360, 270, 200)   # ...then every 6 s (4.5 s when ENRAGED, 3.3 s in its FINAL STAND) - 1, 2, then 3 at a time
BOSS_SEEKER_DAMAGE = 14
BOSS_SEEKER_SPEED = 4.6
BOSS_SEEKER_TURN = 0.045      # how sharply they can turn each frame (radians): dodge at the last moment!
# BOSS WEAK SPOTS: a glowing core drifts around every boss's body. Shots that hit it do DOUBLE damage.
WEAK_SPOT_RADIUS = 20
WEAK_SPOT_MULT = 2.0
BOSS_HP_SCALE = 1.6            # every boss has 60% more health than before...
BOSS_ATTACK_SCALE = 0.7        # ...and attacks about 30% more often. At half health it ENRAGES; at a quarter it makes a FINAL STAND.
BOMBER_EXPLOSION_DAMAGE = 35
LEVEL_COUNT = 10
SKY_LEVEL = 6                 # level 7 of 10: SKY FORTRESS (high platforms, flying machines, a free jetpack, and the MECH DRAGON)
SPACE_LEVEL = 7               # level 8 of 10: DEEP SPACE (a moon base under the stars: LOW GRAVITY, meteor showers, a free jetpack)
FORTRESS_LEVEL = 8            # level 9 of 10: FORTRESS CORE
OMEGA_STAGE = 10              # LEVEL 11 of the CAMPAIGN: the OMEGA ZONE (after the TITAN). O on the menu replays it once you've won.
CAMPAIGN_LEVELS = 11          # (the campaign has 11 levels; BOSS RUSH still has the 10 bosses of levels 1-10)
MECH_LEVEL = 9                # level 10 of 10: MECH WAR (everyone starts in a MECH; the boss is the TITAN, a giant enemy mech)
# RANDOM LEVEL ORDER (CAMPAIGN): every new campaign shuffles the first 8 worlds. FORTRESS CORE is always level 9 and MECH WAR
# (the TITAN) always level 10, and DEEP SPACE (the MOTHERSHIP) always comes right after SKY FORTRESS (the MECH DRAGON).
# The numbers above (SKY_LEVEL...) are the WORLDS ("stages"); LEVEL_ORDER says which world is at each place in the run.
# How hard a level is still goes by its PLACE: level 1 is always the easiest.
LEVEL_ORDER = list(range(10))
SHUFFLE_LEVELS = os.environ.get("IV_FIXED_LEVELS") is None       # (the automatic tests keep the old fixed order)


def stage_of(place):
    """Which world is at this place in the run (see LEVEL_ORDER)."""
    return LEVEL_ORDER[place] if 0 <= place < len(LEVEL_ORDER) else place


def shuffled_level_order():
    """The first 8 worlds in a random order, with SKY FORTRESS and DEEP SPACE kept together (in that order); then FORTRESS, MECH WAR."""
    pieces = [[w] for w in range(8) if w not in (SKY_LEVEL, SPACE_LEVEL)] + [[SKY_LEVEL, SPACE_LEVEL]]
    random.shuffle(pieces)
    return [w for piece in pieces for w in piece] + [FORTRESS_LEVEL, MECH_LEVEL]


def pick_level_order(game_mode):
    """A new run: shuffle the worlds for a CAMPAIGN; every other mode keeps them in order."""
    global LEVEL_ORDER
    LEVEL_ORDER = shuffled_level_order() if (game_mode == "campaign" and SHUFFLE_LEVELS) else list(range(LEVEL_COUNT))
SPACE_GRAVITY = 0.45          # DEEP SPACE: things fall this much more gently (you jump more than twice as high)

JETPACK_MAX_FUEL = 150
JETPACK_THRUST = 0.95
JETPACK_MAX_RISE_SPEED = -8.5
JETPACK_REGEN_RATE = 1.4
JETPACK_REGEN_DELAY = 30
FLIGHT_HOVER_DRAIN = 0.12     # FLIGHT PACK: fuel used every frame you HOVER in the air (flying up uses 1; going down uses none and refills)
FLIGHT_SINK_SPEED = 2.2       # ...and with an empty tank you sink this fast

WEAPON_STATS = {
    "pistol": {"damage": 8, "cooldown": 22, "speed": 7, "color": YELLOW},
    "rapid": {"damage": 4, "cooldown": 5, "speed": 15, "color": (255, 230, 120)},
    "spread": {"damage": 10, "cooldown": 20, "speed": 12, "color": ORANGE},
    "laser": {"damage": 20, "cooldown": 26, "speed": 22, "color": (130, 230, 255)},
    "missile": {"damage": 30, "cooldown": 46, "speed": 8, "color": (255, 90, 40)},
    "railgun": {"damage": 45, "cooldown": 55, "speed": 34, "color": (210, 230, 255)},
    "grenade": {"damage": 26, "cooldown": 50, "speed": 11, "color": (120, 150, 60)},
    "flamethrower": {"color": (255, 120, 30)},
    "annihilator": {"damage": 99999, "cooldown": 10, "speed": 24, "color": (255, 70, 230)},      # ONE SHOT kills any enemy
}
# AMMO: in the regular style a weapon you pick up only lasts so many shots, then you're back to the pistol.
# (The FLAMETHROWER counts frames of fire instead: 480 = 8 seconds.)  CRAZY style: weapons never run out.
WEAPON_AMMO = {"rapid": 300, "spread": 70, "laser": 60, "missile": 30, "railgun": 25, "grenade": 30, "flamethrower": 480}      # (the ANNIHILATOR never runs out)
# WEAPON UPGRADES: in the INVENTORY press U (Y on a controller) to upgrade the highlighted gun with coins (CAMPAIGN).
# Each level: +25% damage, shoots 12% faster, +50% ammo. Up to level 3. Upgrades last the whole run (even if you die).
WEAPON_UP_COSTS = (80, 160, 260)
WEAPON_UP_DAMAGE = 0.25
WEAPON_UP_RATE = 0.12
WEAPON_UP_AMMO = 0.5
ANNIHILATOR_BOSS_SHARE = 0.34   # (bosses are too big to one-shot: 3 ANNIHILATOR hits kill any boss)
# CHARGE SHOT: keep holding SHOOT (you still fire normally) and a charge builds up; let go when it's full and a big orb flies out and explodes.
CHARGE_FRAMES = 72            # how long you hold to fill the charge (1.2 seconds)
CHARGE_DAMAGE = 9999999999999999            # the orb's direct hit (your damage perks count too)
CHARGE_SPLASH = 500            # its explosion's reach...
CHARGE_SPLASH_DAMAGE = 9999999999     # ...and damage
CHARGE_SPEED = 24
SPLASH_STYLES = ("missile", "grenade", "charge")       # bullets that explode when they hit something
# How far each weapon's bullets travel before despawning on their own
BULLET_MAX_RANGE = {
    "drone": 560,
    "pistol": 420,
    "rapid": 1000,
    "spread": 300,
    "laser": 700,
    "missile": 520,
    "railgun": 900,
    "annihilator": 1000,
}
FLAME_RANGE = 260
FLAME_CONE_DEG = 42
FLAME_TICK_DAMAGE = 1.6

# Weapons are rare drops now; rapid is the strongest, so it's the rarest,
# alongside the even more powerful (and even rarer) railgun. The jetpack is
# an equipment slot rather than a weapon, so it never replaces your gun.
PICKUP_DROP_CHANCE = 0.20
PICKUP_KINDS = ["rapid", "spread", "laser", "missile", "railgun", "grenade", "flamethrower", "jetpack", "health", "grapple", "superbomb", "annihilator"]
# GRAPPLING HOOK: an item you keep (like the jetpack). Press DOWN (S / Down arrow / B / number pad 2 / stick down) to fire it
# at the nearest platform above you and ZIP up onto it. (In FLOAT mode with a jetpack, DOWN flies down instead.)
GRAPPLE_REACH_UP = 330        # how far above you it can reach
GRAPPLE_REACH_SIDE = 280      # ...and how far to the side
GRAPPLE_SPEED = 14            # how fast it pulls you
GRAPPLE_MAX_FRAMES = 60       # it lets go if it takes longer than this (something got in the way)
PICKUP_WEIGHTS = {
    "rapid": 0.75, "spread": 5, "laser": 5, "missile": 5,
    "railgun": 2, "grenade": 5, "flamethrower": 5, "jetpack": 2, "health": 6, "grapple": 1.5, "superbomb": 1,
    "annihilator": 0.1,          # the RAREST drop of all (rapid is 0.75)
}
# ---------------------------------------------------------------------------
# CRAZY mode (a yes/no question on the second choice screen). Weapon drops use the
# SAME odds as the normal game - Crazy changes these things instead:
#   * enemies drop things more often
#   * jetpacks have a bigger tank that refills faster and sooner
#   * random SURPRISES happen every few seconds
# ---------------------------------------------------------------------------
CRAZY_MODE = False
CRAZY_DROP_CHANCE = 0.35        # instead of PICKUP_DROP_CHANCE (0.20)
CRAZY_JETPACK_FUEL_MULT = 2.0   # twice as much fuel
CRAZY_JETPACK_REGEN_MULT = 2.5  # refills 2.5x as fast...
CRAZY_JETPACK_DELAY_DIV = 3     # ...and starts refilling 3x sooner


# Run-long PERKS won in prize rooms. They last until the game is over (each can be taken up to PERK_MAX times).
PERK_MAX = 3
PERK_CAPS = {"lives": 2}                      # (Spare Life is limited to +2)
perks = {"lives": 0, "damage": 0, "rate": 0, "armor": 0, "scavenger": 0}


# ---------------------------------------------------------------------------
# COINS and the SHOP (CAMPAIGN): every machine you destroy drops coins into the team's wallet. After each level (once you leave
# the prize room) the SHOP opens: spend coins on upgrades that last the whole run. Press 1-5 (or click a card) to buy, SPACE to go on.
# ---------------------------------------------------------------------------
coins = 0                                              # the team's wallet this run
special_run = None                                     # None = a normal game; "training" = the TRAINING level; "custom" = a level from the LEVEL BUILDER
shop_levels = {"hp": 0, "jet": 0, "mech": 0, "life": 0, "key": 0}       # how many of each upgrade you've bought
SHOP_ITEMS = [   # (id, name, what it does, first price, how many times you can buy it)
    ("hp", "ARMOUR PLATES", ["+20 max health", "for everyone"], 60, 3),
    ("jet", "BIG FUEL TANK", ["+30% jetpack", "fuel"], 50, 3),
    ("mech", "BIG BATTERY", ["+80 battery on", "every vehicle"], 70, 3),
    ("life", "EXTRA LIFE", ["+1 life at the", "start of each level"], 90, 2),
    ("key", "MECH KEY", ["Start the NEXT", "level in a MECH"], 450, 1),
]
SHOP_COLORS = {"hp": (255, 110, 110), "jet": (255, 170, 60), "mech": (150, 170, 200), "life": (120, 230, 140), "key": (255, 215, 90)}
SHOP_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5)
shop_buttons = []                                      # (the cards' rectangles + the CONTINUE button, for clicks)
shop_flash = [None, 0]                                 # [the card that just did something, frames left of its flash]


def coins_on():
    """Coins are a CAMPAIGN thing (not the daily challenge, training or your own built levels)."""
    return GAME_MODE == "campaign" and not DAILY_RUN and special_run is None


def add_coins(n, x=None, y=None):
    global coins
    if not coins_on() or n <= 0:
        return
    coins += int(n)


def shop_price(i):
    key, _, _, price, cap = SHOP_ITEMS[i]
    return None if shop_levels[key] >= cap else int(price * (1 + 0.5 * shop_levels[key]))       # (each one costs half as much again as the last)


def shop_buy(i):
    """Buy upgrade number i (0-4) if you can afford it."""
    global coins
    if not 0 <= i < len(SHOP_ITEMS):
        return False
    price = shop_price(i)
    if price is None or coins < price:
        play_sound("ui_back")
        shop_flash[:] = [(i, False), 18]
        return False
    coins -= price
    shop_levels[SHOP_ITEMS[i][0]] += 1
    play_sound("prize_take")
    shop_flash[:] = [(i, True), 24]
    return True


def open_shop():
    """After the level-complete screen (CAMPAIGN): the shop. With nothing to spend it just goes straight on."""
    global game_state
    if not coins_on() or level_index + 1 >= CAMPAIGN_LEVELS:
        start_level(level_index + 1)
        show_level_story()
        return
    game_state = "shop"


def leave_shop():
    save_checkpoint()                                  # (so CONTINUE remembers what you bought)
    start_level(level_index + 1)
    show_level_story()


def shop_click(pos):
    for i, r in enumerate(shop_buttons):
        if r.collidepoint(pos):
            if i < len(SHOP_ITEMS):
                shop_buy(i)
            else:
                leave_shop()
            return


def draw_shop(surface):
    global shop_buttons
    draw_title_scene(surface, (level_index + 1) % len(THEMES), 110)
    draw_text(surface, "SHOP", font_big, (255, 215, 90), (SCREEN_WIDTH // 2, 26), center=True, outline=True)
    pygame.draw.circle(surface, (255, 215, 90), (SCREEN_WIDTH // 2 - 70, 104), 11)
    pygame.draw.circle(surface, (160, 110, 20), (SCREEN_WIDTH // 2 - 70, 104), 11, 2)
    draw_text(surface, f"{coins:,} COINS", font_med, (255, 236, 160), (SCREEN_WIDTH // 2 - 50, 90), outline=True)
    cw, ch, gap = 160, 230, 12
    x0 = (SCREEN_WIDTH - (len(SHOP_ITEMS) * cw + (len(SHOP_ITEMS) - 1) * gap)) // 2
    rects = []
    if shop_flash[1] > 0:
        shop_flash[1] -= 1
    for i, (key, name, lines, _, cap) in enumerate(SHOP_ITEMS):
        r = pygame.Rect(x0 + i * (cw + gap), 150, cw, ch)
        rects.append(r)
        price, col = shop_price(i), SHOP_COLORS[key]
        can = price is not None and coins >= price
        flash = shop_flash[1] > 0 and shop_flash[0] is not None and shop_flash[0][0] == i
        border = ((130, 255, 160, 255) if shop_flash[0][1] else (255, 90, 80, 255)) if flash else (col + (255,) if can else (90, 96, 110, 255))
        draw_panel(surface, r, fill=(12, 14, 26, 215), border=border, radius=12)
        draw_text(surface, str(i + 1), font_med, col if can else (120, 126, 140), (r.x + 12, r.y + 6))
        pygame.draw.circle(surface, col if price is not None else (70, 76, 90), (r.centerx, r.y + 62), 24)
        pygame.draw.circle(surface, (255, 255, 255), (r.centerx, r.y + 62), 24, 2)
        draw_text(surface, {"hp": "+", "jet": "^", "mech": "M", "life": "1UP", "key": "KEY"}[key], font_hud, (20, 22, 30), (r.centerx, r.y + 53), center=True, shadow=False)
        draw_text(surface, name, font_tiny, WHITE, (r.centerx, r.y + 98), center=True, outline=True)
        for j, line in enumerate(lines):
            draw_text(surface, line, font_tiny, (200, 208, 224), (r.centerx, r.y + 120 + j * 15), center=True)
        for j in range(cap):                                             # one pip per time you can buy it
            px = r.centerx - (cap - 1) * 9 + j * 18
            pygame.draw.circle(surface, col if j < shop_levels[key] else (50, 54, 66), (px, r.y + 168), 6)
            pygame.draw.circle(surface, (200, 206, 220), (px, r.y + 168), 6, 1)
        if price is None:
            draw_text(surface, "SOLD OUT", font_hud, (150, 156, 170), (r.centerx, r.y + 192), center=True)
        else:
            draw_text(surface, f"{price} coins", font_hud, (255, 226, 130) if can else (190, 110, 100), (r.centerx, r.y + 192), center=True)
    go = pygame.Rect(SCREEN_WIDTH // 2 - 150, 410, 300, 46)
    rects.append(go)
    draw_panel(surface, go, fill=(10, 40, 22, 220), border=(110, 230, 150, 255), radius=12)
    draw_text(surface, "CONTINUE  (SPACE)", font_med, (150, 255, 180), (go.centerx, go.y + 8), center=True)
    draw_text(surface, "Press 1-5 or click a card to buy. Upgrades last for the whole run.", font_small, (226, 232, 246), (SCREEN_WIDTH // 2, 470), center=True)
    shop_buttons = rects
    if ui_focus_visible and 0 <= ui_focus < len(rects):
        pygame.draw.rect(surface, (255, 255, 255), rects[ui_focus].inflate(8, 8), 3, border_radius=14)


def max_hp():
    return PLAYER_MAX_HP + 20 * shop_levels["hp"]


def mech_max_hp():
    return MECH_HP + 80 * shop_levels["mech"]


def perk_cap(kind):
    return PERK_CAPS.get(kind, PERK_MAX)


def start_lives():
    return max(1, STARTING_LIVES + perks["lives"] + dcfg()["lives"] + shop_levels["life"])       # the game tops your lives up to this at the start of every level


def damage_mult():
    return 1.0 + 0.20 * perks["damage"]          # Heavy Rounds: +20% damage each


def rate_mult():
    return 0.85 ** perks["rate"]                 # Quick Trigger: 15% shorter wait between shots each


def armor_mult():
    return 1.0 - 0.12 * perks["armor"]           # Armor Plating: 12% less damage taken each


def perk_summary():
    bits = []
    if perks["lives"]:
        bits.append(f"LIVES +{perks['lives']}")
    if perks["damage"]:
        bits.append(f"DAMAGE +{20 * perks['damage']}%")
    if perks["rate"]:
        bits.append(f"FIRE RATE +{round((1 - rate_mult()) * 100)}%")
    if perks["armor"]:
        bits.append(f"ARMOR {12 * perks['armor']}%")
    if perks["scavenger"]:
        bits.append(f"LOOT +{6 * perks['scavenger']}%")
    return bits


def drop_chance():
    base = CRAZY_DROP_CHANCE if CRAZY_MODE else PICKUP_DROP_CHANCE
    return clamp(base + 0.06 * perks["scavenger"] + dcfg()["drops"], 0.05, 0.85)


def jetpack_max_fuel():
    return JETPACK_MAX_FUEL * (CRAZY_JETPACK_FUEL_MULT if CRAZY_MODE else 1) * (1 + 0.3 * shop_levels["jet"])


def jetpack_regen_rate():
    return JETPACK_REGEN_RATE * (CRAZY_JETPACK_REGEN_MULT if CRAZY_MODE else 1)


def jetpack_regen_delay():
    return JETPACK_REGEN_DELAY // (CRAZY_JETPACK_DELAY_DIV if CRAZY_MODE else 1)


def random_pickup_kind():
    return random.choices(PICKUP_KINDS, weights=[PICKUP_WEIGHTS[k] for k in PICKUP_KINDS])[0]


# --- SURPRISES ---
# CRAZY: a new surprise every 10-18 seconds.  NORMAL: one surprise per level.
# A surprise STICKS AROUND until the NEXT surprise happens (it even carries over into the next level).
# Exceptions: the two INSTANT ones happen once and are over, and Star Power is TIMED (it wears off after
# 5 seconds). Delete "invincible" from SURPRISE_TIMED if you want even Star Power to stick around.
SURPRISE_INSTANT = ("supply_drop", "ambush")
SURPRISE_TIMED = ("invincible",)
SURPRISE_INFO = {
    # id:            (big title,        small description,                          frames it lasts - only used by the TIMED one)
    "gravity":       ("LOW GRAVITY!",   "Jump higher and float longer",             0),
    "death_blasts":  ("DEATH BLASTS!",  "Enemies explode when they die",            0),
    "big_blasts":    ("BIG BLASTS!",    "Missiles and grenades hit twice as wide",  0),
    "speed":         ("SUPER SPEED!",   "You all run 50% faster",                   0),
    "bullet_storm":  ("BULLET STORM!",  "Every shot fires extra bullets",           0),
    "invincible":    ("STAR POWER!",    "Nothing can hurt you for 5 seconds",       300),
    "supply_drop":   ("SUPPLY DROP!",   "Free pickups landed near you",             0),
    "ambush":        ("AMBUSH!",        "Extra enemies are rushing in",             0),
}
surprise = {"name": None, "timer": 0, "next_in": 600, "banner": 0, "total": 1, "title": "", "text": "",
            "done": False, "sticky": False}


def reset_surprises(keep_active=False):
    """Called at the start of every level. CRAZY: the first new surprise comes within ~10 seconds and they keep
    coming. NORMAL: exactly ONE new surprise per level, at a random moment 15 to 40 seconds in.
    keep_active=True (moving on to the next level, or retrying a boss): a surprise that is STICKING AROUND
    carries over until the next one happens. A brand new game starts with a clean slate."""
    gap = random.randint(420, 720) if CRAZY_MODE else random.randint(900, 2400)
    if keep_active and surprise["name"] is not None and surprise["sticky"]:
        surprise.update(next_in=gap, banner=0, done=False)
    else:
        surprise.update(name=None, timer=0, next_in=gap, banner=0, total=1, title="", text="", done=False, sticky=False)


def surprise_is(name):
    return surprise["name"] == name


# FLOAT mode: gravity pulls you gently UPWARD, jumping does nothing, and a double jump pushes you DOWN (positive = downward in this game).
# You drift up until you reach the ceiling; double jump (it recharges) to dive back down.
FLOAT_MODE = False
FLOAT_GRAVITY = -0.0001
FLOAT_JUMP_STRENGTH = 0
FLOAT_DOUBLE_JUMP_STRENGTH = 3
FLOAT_CEILING = 90            # the highest (smallest y) your feet can get
SKY_LIMIT = 40                # outside FLOAT mode: the highest your feet can get with an ordinary jetpack or a big jump
FLOAT_AIR_JUMP_RECHARGE = 90  # frames until your double jump is ready again
# FLOAT mode + JETPACK = real FLIGHT: hold JUMP to fly up, hold DOWN (S / Down arrow / B / num pad 2 / stick down) to fly down,
# let go of both and you HOVER in place (no drifting). Flying up burns fuel; hovering and flying down don't.
FLOAT_FLY_UP_SPEED = -5.5     # top speed going up
FLOAT_FLY_DOWN_SPEED = 6.0    # top speed going down
FLOAT_FLY_ACCEL = 0.6         # how quickly you speed up
FLOAT_HOVER_BRAKE = 0.82      # how quickly you stop when you let go (smaller = stops faster)


def in_space():
    """Is this the DEEP SPACE level (campaign or boss rush)? It has low gravity."""
    return (GAME_MODE in ("campaign", "rush") and special_run is None and game_state != "prize_room"
            and isinstance(current_level, dict) and current_level.get("stage", current_level.get("index")) == SPACE_LEVEL)


def gravity_now():
    if FLOAT_MODE:
        return FLOAT_GRAVITY
    g = GRAVITY * 0.5 if surprise_is("gravity") else GRAVITY
    return g * SPACE_GRAVITY if in_space() else g


def jump_strength_now():
    return FLOAT_JUMP_STRENGTH if FLOAT_MODE else JUMP_STRENGTH


def double_jump_strength_now():
    return FLOAT_DOUBLE_JUMP_STRENGTH if FLOAT_MODE else DOUBLE_JUMP_STRENGTH


def player_speed_now():
    return PLAYER_SPEED * 1.5 if surprise_is("speed") else PLAYER_SPEED


def blast_mult(b=None):
    """BIG BLASTS doubles explosions (everyone's, a MECH's too)."""
    return 2.0 if surprise_is("big_blasts") else 1.0


def start_surprise(kind):
    title, text, duration = SURPRISE_INFO[kind]
    play_sound("starpower" if kind == "invincible" else "surprise")
    surprise["done"] = not CRAZY_MODE          # in the normal game that was this level's one surprise
    surprise["next_in"] = random.randint(600, 1100)      # 10 to 18 seconds until the next one (Crazy)
    surprise["name"] = None                    # whatever was sticking around ENDS now - this one replaces it
    surprise["sticky"] = False
    surprise.update(title=title, text=text, banner=170, total=max(duration, 1))
    if kind == "supply_drop":
        for p in players:
            if p.state == "normal":
                for _ in range(3):
                    pickups.append(Pickup(p.x + random.randint(-140, 140), GROUND_Y - random.randint(25, 120), random_pickup_kind()))
        surprise["name"] = None
    elif kind == "ambush":
        room = chase_cap() + 10 - awake_mobile_count()             # never pile more on than the chase cap allows
        count = min(4 + level_index // 2, room)
        left_edge = current_level["arena_left"] + 60 if boss_active else cam_x - 80
        right_edge = current_level["width"] - 60 if boss_active else cam_x + SCREEN_WIDTH + 80
        for i in range(max(0, count)):
            x = clamp(random.choice([left_edge, right_edge]) + random.randint(-40, 40), 40, current_level["width"] - 40)
            kind = random.choice(["walker", "jumper", "bomber", "shielded", "wasp", "blinker", "splitter"])
            e = Enemy(kind, x, spawn_height(kind), current_level["difficulty_mult"])
            e.patrol_range = None
            enemies.append(e)
        surprise["name"] = None
    else:
        surprise["name"] = kind
        surprise["timer"] = duration
        surprise["sticky"] = kind not in SURPRISE_TIMED
        if kind == "invincible":
            for p in players:
                p.invuln_timer = max(p.invuln_timer, duration)


def update_surprises():
    """Called every frame: runs the countdown to the next surprise, and starts it (which replaces the old one)."""
    if surprise["banner"] > 0:
        surprise["banner"] -= 1
    if surprise["name"] is not None and not surprise["sticky"]:      # a TIMED one (Star Power) wears off by itself
        surprise["timer"] -= 1
        if surprise["name"] == "invincible":
            for p in players:
                if p.state == "normal":
                    p.invuln_timer = max(p.invuln_timer, 2)
        if surprise["timer"] <= 0:
            surprise["name"] = None
    if surprise["done"]:
        return
    surprise["next_in"] -= 1
    if surprise["next_in"] <= 0 and any(p.state == "normal" for p in players):
        # never "start" the same lingering surprise that is already going
        choices = [k for k in SURPRISE_INFO if k != surprise["name"]]
        start_surprise(random.choice(choices))


def handle_death_blasts():
    """Mark every enemy that has died; during DEATH BLASTS each one explodes (chain reactions!)."""
    for e in enemies:
        if not e.alive and not getattr(e, "blast_done", False):
            e.blast_done = True
            if surprise_is("death_blasts"):
                cy = e.y - e.height // 2
                explosions.append(Explosion(e.x, cy, scale=1.5))
                apply_splash(e.x, cy, 90, 25, enemies, boss, exclude_id=id(e))


BOMBER_TRIGGER_RANGE = 75
BOMBER_FUSE_FRAMES = 40
BOMBER_EXPLOSION_RADIUS = 75
# SAPPER EMP: what one EMP orb does to you when it hits
EMP_LOCK_FRAMES = 360         # your jetpack stays OFF for 6 seconds (and its fuel is drained to empty)
EMP_JAM_FRAMES = 120          # your gun is JAMMED for 2 seconds (it can't shoot)
EMP_SLOW_FRAMES = 180         # you're SLOWED for 3 seconds...
EMP_SLOW_MULT = 0.5           # ...to half speed
EMP_ORB_SPEED = 7.0           # how fast the orbs fly (it used to be 4.5)
# SUPER BOMBER: a big red-and-gold bomb guy (from level 3 on). It spots you from far away - even up in the air - stops,
# and starts a long countdown. Kill it before it hits zero, or it blows up THE WHOLE SCREEN: you, the other enemies, everything.
SUPER_BOMBER_CHANCE = 0.3     # how many bombers (from level 3 on) are SUPER bombers
SUPER_BOMBER_FROM_LEVEL = 2   # (level index: 2 = level 3)
SUPER_BOMB_TRIGGER_X = 320    # how close (side to side only - height doesn't matter) you have to be to set it off
SUPER_BOMB_FUSE = 180         # 3 seconds to kill it
SUPER_BOMB_PLAYER_DAMAGE = 45
SUPER_BOMB_ENEMY_DAMAGE = 150
SUPER_BOMB_BOSS_DAMAGE = 150
SUPER_BOMB_DROP = 0.5         # kill a super bomber in time and it drops a SUPER BOMB for you half the time
# YOUR SUPER BOMB (a pickup): press the BOMB key (I / , / O / num pad 7, controller LT) and every enemy on the screen blows up.
SUPER_BOMB_MAX = 3            # how many you can carry

MINE_TRIGGER_RADIUS = 32
MINE_FUSE_FRAMES = 24
MINE_EXPLOSION_RADIUS = 85
MINE_PLAYER_DAMAGE = 35
MINE_ENEMY_DAMAGE = 60

# Secret cheat sequence (never shown on-screen)
LIVES_CODE = [
    pygame.K_UP, pygame.K_UP, pygame.K_DOWN, pygame.K_DOWN,
    pygame.K_LEFT, pygame.K_RIGHT, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_j,
]

MIRROR_MODE = False    # true when playing the shared-controls, shared-lives mode
shared_lives = 3       # the pool both players draw from while MIRROR_MODE is on

CONTROLS_P1 = {
    "left": pygame.K_a, "right": pygame.K_d,
    "jump": [pygame.K_SPACE, pygame.K_w],
    "down": [pygame.K_s],                           # (FLOAT mode with a jetpack: fly down)
    "shoot": [pygame.K_j],
    "ability": [pygame.K_LSHIFT, pygame.K_k],       # your class's special move (dash / shield / pulse)
    "drone": [pygame.K_q],                          # swap guns with your drone
    "bomb": [pygame.K_i],                           # set off a SUPER BOMB (if you have one)
    "inventory": [pygame.K_c],                      # open your INVENTORY (the game pauses) to switch weapons
    "mech": [pygame.K_x],                           # jump out of your MECH
    "aim_up": None,
    "use_mouse_aim": True,
}
CONTROLS_P2 = {
    "left": pygame.K_LEFT, "right": pygame.K_RIGHT,
    "jump": [pygame.K_RSHIFT],
    "down": [pygame.K_DOWN],
    "shoot": [pygame.K_RCTRL],
    "ability": [pygame.K_RETURN, pygame.K_SLASH],
    "drone": [pygame.K_PERIOD],
    "bomb": [pygame.K_COMMA],
    "inventory": [pygame.K_SEMICOLON],
    "mech": [pygame.K_QUOTE],
    "aim_up": pygame.K_UP,
    "use_mouse_aim": False,
    "auto_aim": True,      # Player 2 automatically aims at the nearest enemy
}
# Players 3 and 4 (the 3 PLAYER and 4 PLAYER modes). Everybody shares one keyboard, so these are tucked out of the way of the others:
# Player 3 uses the F / H / T / E / Y / U cluster, Player 4 the number pad. A controller works for any of the four players as well.
CONTROLS_P3 = {
    "left": pygame.K_f, "right": pygame.K_h,
    "jump": [pygame.K_t],
    "down": [pygame.K_b],                           # (not G: G switches graphics)
    "shoot": [pygame.K_e],
    "ability": [pygame.K_y],
    "drone": [pygame.K_u],
    "bomb": [pygame.K_o],
    "inventory": [pygame.K_6],
    "mech": [pygame.K_7],
    "aim_up": pygame.K_v,
    "use_mouse_aim": False,
    "auto_aim": True,
}
CONTROLS_P4 = {
    "left": pygame.K_KP4, "right": pygame.K_KP6,
    "jump": [pygame.K_KP8],
    "down": [pygame.K_KP2],
    "shoot": [pygame.K_KP5],
    "ability": [pygame.K_KP0],
    "drone": [pygame.K_KP_PERIOD],
    "bomb": [pygame.K_KP7],
    "inventory": [pygame.K_KP_PLUS],
    "mech": [pygame.K_KP_MINUS],
    "aim_up": pygame.K_KP9,
    "use_mouse_aim": False,
    "auto_aim": True,
}
PLAYER_CONTROLS = [CONTROLS_P1, CONTROLS_P2, CONTROLS_P3, CONTROLS_P4]
# Player 1's keys with auto-aim switched on (chosen on the "Manual or Auto-aim?" screen).
# When no enemy is close, the mouse takes over like normal.
CONTROLS_P1_AUTO = dict(CONTROLS_P1, auto_aim=True)

# ---------------------------------------------------------------------------
# CLASSES: you pick one before each run. Each has a special move (press the ABILITY key / button), plus its own strengths and weaknesses.
#   speed = how fast you run, taken = how much damage you take, rate = how long you wait between shots (below 1 = faster),
#   drone = a combat drone you start with, charges = how many times you can use the ability before it has to recharge.
# ---------------------------------------------------------------------------
CLASS_ORDER = ["vanguard", "guardian", "scout", "engineer", "medic"]
CLASSES = {
    "vanguard": {"name": "VANGUARD", "role": "ALL-ROUNDER", "color": (90, 150, 255), "ability": "dash", "charges": 1,
                 "speed": 1.0, "taken": 1.0, "rate": 0.92, "drone": 0,
                 "lines": ["DASH: a quick burst forward.", "You can't be hit while dashing.", "Recharges in 1.5 seconds.", "Fires 8% faster."]},
    "guardian": {"name": "GUARDIAN", "role": "TANK", "color": (110, 210, 150), "ability": "shield", "charges": 1,
                 "speed": 0.92, "taken": 0.85, "rate": 1.0, "drone": 0,
                 "lines": ["SHIELD: blocks ALL damage", "for 2.5 seconds.", "Recharges in 10 seconds.", "Takes 15% less damage, but", "moves 8% slower."]},
    "scout": {"name": "SCOUT", "role": "FAST", "color": (255, 190, 80), "ability": "dash", "charges": 2,
              "speed": 1.12, "taken": 1.08, "rate": 1.0, "drone": 0,
              "lines": ["DOUBLE DASH: two dashes", "before it has to recharge.", "Runs 12% faster, but", "takes 8% more damage."]},
    "engineer": {"name": "ENGINEER", "role": "SUPPORT", "color": (200, 120, 255), "ability": "pulse", "charges": 1,
                 "speed": 1.0, "taken": 1.0, "rate": 1.0, "drone": 1,
                 "lines": ["PULSE: a shockwave that hurts", "nearby enemies and wipes out", "their bullets. Recharges in 8 s.", "Starts with a combat DRONE.", "Press Q to give it your gun."]},
    "medic": {"name": "MEDIC", "role": "HEALER", "color": (255, 105, 130), "ability": "heal", "charges": 1,
              "speed": 1.0, "taken": 1.0, "rate": 1.05, "drone": 0,
              "lines": ["HEAL ZONE: a glowing circle", "that heals everyone inside", "for 4 seconds (up to 60 HP).", "Recharges in 12 seconds.", "Fires 5% slower."]},
}
ABILITY_INFO = {
    "dash": {"label": "DASH", "cooldown": 90, "frames": 10, "speed": 17.0, "color": (120, 190, 255)},
    "shield": {"label": "SHIELD", "cooldown": 600, "frames": 150, "color": (110, 220, 255)},
    "pulse": {"label": "PULSE", "cooldown": 480, "radius": 150, "damage": 45, "color": (210, 140, 255)},
    "heal": {"label": "HEAL ZONE", "cooldown": 720, "frames": 240, "radius": 110, "per_frame": 0.25, "color": (120, 255, 160)},
}
# ---------------------------------------------------------------------------
# CHARACTER CUSTOMIZATION: every player (1-4) picks the armor colour, accent colour, visor colour, helmet and chest emblem of their fighter.
# The first choice of ARMOR / ACCENT / VISOR is the original look (accent = your player colour, visor = a brighter accent), so nothing
# changes until you customize. The picks are saved with your settings.
# ---------------------------------------------------------------------------
ARMOR_COLORS = [("STEEL", (72, 75, 80)), ("CHARCOAL", (46, 48, 54)), ("SNOW", (200, 206, 214)), ("SAND", (150, 130, 92)), ("OLIVE", (74, 88, 60)),
                ("NAVY", (40, 56, 96)), ("CRIMSON", (120, 36, 44)), ("FOREST", (36, 84, 58)), ("PLUM", (84, 50, 104)), ("GOLD", (160, 128, 40)),
                ("CHROME", (176, 184, 198)), ("OBSIDIAN", (22, 18, 30))]
ACCENT_COLORS = [("PLAYER COLOR", None), ("RED", (235, 70, 70)), ("ORANGE", (245, 150, 50)), ("YELLOW", (245, 220, 70)), ("LIME", (150, 230, 70)),
                 ("GREEN", (60, 200, 110)), ("CYAN", (60, 210, 230)), ("BLUE", (70, 120, 245)), ("PURPLE", (160, 100, 240)), ("PINK", (245, 110, 190)),
                 ("WHITE", (235, 238, 245)), ("BLACK", (30, 30, 36)), ("NEON", (60, 255, 200))]
VISOR_COLORS = [("AUTO", None), ("ICE", (110, 230, 255)), ("RED", (255, 90, 80)), ("GREEN", (110, 255, 140)), ("YELLOW", (255, 240, 110)),
                ("PURPLE", (200, 140, 255)), ("PINK", (255, 140, 210)), ("WHITE", (245, 248, 255)), ("ORANGE", (255, 170, 80)),
                ("GOLD", (255, 205, 70)), ("PLASMA", (255, 60, 220))]
HELMET_STYLES = [("STANDARD", 0), ("CREST", 1), ("ANTENNA", 2), ("HORNS", 3), ("VISOR BAND", 4), ("CROWN", 5)]
EMBLEM_STYLES = [("NONE", 0), ("STAR", 1), ("BOLT", 2), ("RING", 3), ("CHEVRON", 4), ("SKULL", 5), ("GEM", 6)]
LOOK_PARTS = [("armor", "ARMOR", ARMOR_COLORS), ("accent", "ACCENT", ACCENT_COLORS), ("visor", "VISOR", VISOR_COLORS),
              ("helmet", "HELMET", HELMET_STYLES), ("emblem", "EMBLEM", EMBLEM_STYLES)]
DEFAULT_LOOK = {key: 0 for key, label, table in LOOK_PARTS}
appearance = [dict(DEFAULT_LOOK) for _ in range(4)]       # the look of players 1 to 4

# ---------------------------------------------------------------------------
# TROPHIES (achievements): earned once, saved forever. Some unlock new looks in CUSTOMIZE. Y on the main menu shows them all.
# ---------------------------------------------------------------------------
TROPHIES = [   # (id, name, how to earn it)
    ("first_boss", "BOSS BREAKER", "Beat a boss."),
    ("untouchable", "UNTOUCHABLE", "Beat a boss without getting hit."),
    ("combo_2", "ON A ROLL", "Reach a x2.0 combo."),
    ("combo_max", "UNSTOPPABLE", "Reach the top x4.0 combo."),
    ("secret", "TREASURE HUNTER", "Break open a secret wall."),
    ("secrets_all", "MASTER EXPLORER", f"Find all {LEVEL_COUNT} secrets in one campaign."),
    ("campaign", "WAR HERO", "Beat the campaign."),
    ("campaign_hard", "IRON WILL", "Beat the campaign on HARD or harder."),
    ("rush", "BOSS HUNTER", "Beat BOSS RUSH."),
    ("remix", "TAG TEAM CHAMP", "Beat BOSS RUSH with REMIX on."),
    ("daily", "DAILY GRINDER", "Beat a DAILY CHALLENGE."),
    ("wave10", "HOLD THE LINE", "Reach wave 10 in ENDLESS."),
    ("vs_win", "LAST ONE STANDING", "Win a VS match."),
    ("mod_combo", "MAD SCIENTIST", "Make a weapon MOD COMBO."),
    ("charge", "FULLY CHARGED", "Fire a charge shot."),
    ("medic", "FIELD MEDIC", "Heal 200 HP with heal zones in one run."),
    ("impossible_boss", "NOTHING IS IMPOSSIBLE", "Beat a boss on IMPOSSIBLE."),
]
TROPHY_NAMES = {tid: name for tid, name, how in TROPHIES}
LOOK_LOCKS = {   # (look part, item number) -> the trophy that unlocks it
    ("armor", 10): "rush", ("armor", 11): "campaign_hard", ("accent", 12): "combo_max",
    ("visor", 9): "untouchable", ("visor", 10): "impossible_boss",
    ("helmet", 5): "campaign", ("emblem", 5): "remix", ("emblem", 6): "secrets_all",
}
trophies = set()              # the ids you've earned (loaded from the save file)
trophy_toasts = []            # trophies waiting to pop up in the corner: [id, frames left]
TOAST_FRAMES = 200
boss_fight_hurt = False       # did anyone get hit during this boss fight? (for UNTOUCHABLE)
medic_healed = 0.0            # HP healed by heal zones this run (for FIELD MEDIC)
secret_levels = set()         # the levels whose secret wall you already broke this run


def look_locked(key, idx):
    t = LOOK_LOCKS.get((key, idx))
    return t is not None and t not in trophies


def unlocked_by(key, idx):
    t = LOOK_LOCKS.get((key, idx))
    return TROPHY_NAMES.get(t, "") if t else ""


def earn(tid):
    """You earned a trophy! (Only the first time counts. It's saved straight away and pops up in the corner.)"""
    if tid in trophies or tid not in TROPHY_NAMES or special_run is not None:
        return False
    trophies.add(tid)
    trophy_toasts.append([tid, TOAST_FRAMES])
    write_save(trophies=sorted(trophies))
    play_sound("highscore")
    return True


def draw_trophy_toasts(surface):
    """The newest trophy slides in at the bottom right, one at a time."""
    if not trophy_toasts:
        return
    tid, left = trophy_toasts[0]
    trophy_toasts[0][1] -= 1
    if trophy_toasts[0][1] <= 0:
        trophy_toasts.pop(0)
    slide = min(1.0, (TOAST_FRAMES - left) / 15, left / 15)
    w, h = 300, 54
    x = SCREEN_WIDTH - int((w + 12) * slide)
    y = SCREEN_HEIGHT - h - 14
    draw_panel(surface, (x, y, w, h), fill=(30, 24, 8, 240), border=(255, 214, 90, 255), radius=10)
    draw_trophy_icon(surface, x + 28, y + 27, True)
    draw_text(surface, "TROPHY EARNED!", font_tiny, (255, 214, 120), (x + 54, y + 8))
    draw_text(surface, TROPHY_NAMES[tid], font_hud, WHITE, (x + 54, y + 24))
    lock = [k for k, t in LOOK_LOCKS.items() if t == tid]
    if lock:
        draw_text(surface, "NEW LOOK!", font_tiny, (140, 255, 200), (x + w - 70, y + 8))


def draw_trophy_icon(surface, cx, cy, earned):
    """A little gold cup (or a grey padlock if you haven't earned it yet)."""
    if earned:
        gold, dark = (255, 205, 70), (150, 105, 20)
        pygame.draw.polygon(surface, gold, [(cx - 11, cy - 12), (cx + 11, cy - 12), (cx + 7, cy + 2), (cx - 7, cy + 2)])
        pygame.draw.circle(surface, gold, (cx - 12, cy - 6), 5, 2)
        pygame.draw.circle(surface, gold, (cx + 12, cy - 6), 5, 2)
        pygame.draw.rect(surface, gold, (cx - 2, cy + 2, 4, 6))
        pygame.draw.rect(surface, dark, (cx - 8, cy + 8, 16, 4), border_radius=2)
        pygame.draw.line(surface, (255, 245, 190), (cx - 6, cy - 9), (cx - 4, cy - 1), 2)
    else:
        grey = (110, 114, 130)
        pygame.draw.circle(surface, grey, (cx, cy - 5), 7, 3)
        pygame.draw.rect(surface, grey, (cx - 10, cy - 3, 20, 15), border_radius=3)
        pygame.draw.circle(surface, (40, 42, 54), (cx, cy + 4), 2)


def clean_look(raw):
    """A look from a save file (or anywhere): every pick must be a whole number inside its list, otherwise that part is the original."""
    look = dict(DEFAULT_LOOK)
    if isinstance(raw, dict):
        for key, label, table in LOOK_PARTS:
            v = raw.get(key)
            if isinstance(v, int) and not isinstance(v, bool) and 0 <= v < len(table) and not look_locked(key, v):
                look[key] = v
    return look


ability_rings = []            # the expanding rings that show a PULSE: [x, y, frame it started, radius, colour]
heal_zones = []               # MEDIC heal zones on the ground: [x, feet y, frames left, the medic who dropped it]

# ---------------------------------------------------------------------------
# COMBAT DRONE: a little flying helper that follows you and shoots the nearest enemy. The Engineer starts with one (level 1);
# the prize room can give any player one, and again to upgrade it (the Engineer can reach level 3).
# ---------------------------------------------------------------------------
DRONE_STATS = {1: {"damage": 5, "cooldown": 40, "range": 460}, 2: {"damage": 6, "cooldown": 28, "range": 500}, 3: {"damage": 8, "cooldown": 20, "range": 540}}
DRONE_CAP = 2                 # how many prize-room drone upgrades one player can take
# The drone can carry a real gun (press the DRONE key to swap guns with it). It fires that gun at a fraction of your damage and
# slower than you would, and both get better as the drone levels up. It can't use the flamethrower.
DRONE_WEAPONS = ("rapid", "spread", "laser", "missile", "railgun", "grenade")
DRONE_WEAPON_DAMAGE = {1: 0.5, 2: 0.65, 3: 0.8}      # share of the gun's normal damage, by drone level
DRONE_WEAPON_COOLDOWN = {1: 2.0, 2: 1.6, 3: 1.3}     # how many times longer than you it waits between shots
DRONE_MIN_COOLDOWN = 8                                # (so a drone with Rapid Fire doesn't fire every single frame)
DRONE_COLOR = (120, 255, 230)

# ---------------------------------------------------------------------------
# WEAPON MODS: attachments from the prize room that change how your bullets behave. Each player has 2 slots (a third one pushes the oldest out).
# They work with every gun except the flamethrower.
# ---------------------------------------------------------------------------
MOD_ORDER = ["pierce", "blast", "homing", "leech"]
MOD_SLOTS = 2                 # (your companion drone shoots with the same mods you have equipped)
TIP_BLAST_RADIUS = 55         # how far an Explosive Tips burst reaches (the same as a missile's)
LEECH_HEAL = 5                # HP you get back for each kill with Life Leech
MOD_INFO = {
    "pierce": {"name": "PIERCING ROUNDS", "chip": "PR", "color": (140, 220, 255), "desc": "Bullets pass through 2 more enemies"},
    "blast": {"name": "EXPLOSIVE TIPS", "chip": "EX", "color": (255, 150, 70), "desc": "Bullets burst on impact, hurting enemies nearby"},
    "homing": {"name": "HOMING ROUNDS", "chip": "HM", "color": (190, 255, 140), "desc": "Bullets curve toward the nearest enemy"},
    "leech": {"name": "LIFE LEECH", "chip": "LL", "color": (255, 110, 150), "desc": "Every kill heals you for 5 HP"},
}
# MOD COMBOS: two mods that go together unlock a bonus on top of what each one does.
MOD_COMBOS = {
    frozenset(("pierce", "blast")): {"name": "DEMOLISHER", "desc": "Explosive tips burst 50% bigger and hit harder"},
    frozenset(("pierce", "homing")): {"name": "SEEKER LANCE", "desc": "Bullets pass through 2 MORE enemies"},
    frozenset(("blast", "homing")): {"name": "CLUSTER ROUNDS", "desc": "Each burst throws 3 homing bomblets"},
    frozenset(("pierce", "leech")): {"name": "BLOOD LANCE", "desc": "Kills heal 10 HP instead of 5"},
    frozenset(("blast", "leech")): {"name": "VAMPIRE BLAST", "desc": "Kills heal 8 HP and bursts are 25% bigger"},
    frozenset(("homing", "leech")): {"name": "HUNTER", "desc": "Kills heal 8 HP and bullets fly 25% faster"},
}
COMBO_COLOR = (255, 215, 90)
CLUSTER_BOMBLETS = 3


def mod_combo(owner):
    """The combo name your two mods make together ("DEMOLISHER" ...), or None."""
    mods = getattr(owner, "mods", None)
    if not mods or len(mods) < 2:
        return None
    c = MOD_COMBOS.get(frozenset(mods[-2:]))
    return c["name"] if c else None


def drone_level(pl):
    """0 = no drone. The Engineer's class drone counts as level 1, and every prize-room upgrade adds one (up to 3)."""
    return min(3, pl.drone_bonus + CLASSES[pl.cls]["drone"])

# Every world has its OWN boss now (no more random ones). Worlds 1-6 get these six (made 2026-11-25), in world order:
#   EMBER RUINS: INFERNO        DUSK HIGHWAY: ROAD HOG      TOXIC MARSH: HIVE QUEEN
#   FROZEN WASTES: CRYO KING    CRIMSON FOUNDRY: FORGEMASTER    NEON NIGHT: GLITCH
# ...then SKY FORTRESS: MECH DRAGON, DEEP SPACE: MOTHERSHIP, FORTRESS CORE: FORTRESS, MECH WAR: TITAN.
STAGE_BOSSES = ["inferno", "roadhog", "hive", "cryo", "forge", "glitch"]
CLASSIC_BOSSES = ["brute", "sniper", "swarm", "juggernaut", "specter"]      # the OLD bosses: only in the LEVEL BUILDER now
BOSS_CYCLE = list(STAGE_BOSSES)
BOSS_ORDER = list(BOSS_CYCLE)  # (not used to pick bosses any more; kept for old saves)
BOSS_LABELS = {"inferno": "INFERNO", "roadhog": "ROAD HOG", "hive": "HIVE QUEEN", "cryo": "CRYO KING", "forge": "FORGEMASTER", "glitch": "GLITCH",
               "dragon": "MECH DRAGON", "omega": "OMEGA"}


def boss_label(kind):
    """The name a boss shows (ROAD HOG, not ROADHOG)."""
    return BOSS_LABELS.get(kind, str(kind).upper())
BOSS_COLORS = {
    "brute": (110, 30, 30),
    "sniper": (30, 50, 90),
    "swarm": (30, 90, 40),
    "juggernaut": (95, 75, 40),
    "specter": (45, 25, 65),
    "fortress": (70, 60, 90),
    "dragon": (70, 74, 84),
    "mothership": (96, 104, 128),
    "titan": (86, 66, 58),
    "inferno": (104, 52, 34),
    "roadhog": (92, 96, 84),
    "hive": (112, 104, 46),
    "cryo": (70, 96, 124),
    "forge": (96, 70, 58),
    "glitch": (60, 40, 96),
}
WORLD_BOSS_MOVES = {           # the six world bosses' attacks: (frames before it happens / how long it lasts, the name it shouts)
    "flamewave": (30, "FLAME WAVE!"), "fireballs": (56, "FIREBALLS!"), "eruption": (40, "ERUPTION!"),
    "ram": (44, "RAM!"), "tirebombs": (48, "TIRE BOMBS!"), "missiles": (72, "MISSILE RAIN!"),
    "hatch": (0, "HATCH!"), "acid": (34, "ACID SPIT!"), "stings": (48, "STING VOLLEY!"),
    "shards": (0, "ICE SHARDS!"), "freezebeam": (110, "FREEZE BEAM!"), "icicles": (40, "ICICLES!"),
    "hammer": (40, "HAMMER DROP!"), "molten": (60, "MOLTEN POUR!"), "build": (0, "ASSEMBLY LINE!"),
    "lasergrid": (10, "LASER GRID!"), "holo": (0, "HOLO CLONES!"), "neon": (70, "NEON STORM!"),
}
# --- tuning for the six world bosses ---
ERUPTION_WARN = 50            # INFERNO: frames a fire pillar's spot glows before it erupts...
ERUPTION_BURN = 24            # ...and how long the pillar burns
ERUPTION_DAMAGE = 18
ERUPTION_HALF_WIDTH = 30
FREEZE_BEAM_DAMAGE = 4        # CRYO KING: the freeze beam hurts a little (every 10 frames) and SLOWS you
HAMMER_WARN = 50              # FORGEMASTER: a red shadow shows where the hammer will drop...
HAMMER_HALF_WIDTH = 62
HAMMER_DAMAGE = 26
GRID_WARN = 55                # GLITCH: the laser grid flickers as a warning...
GRID_FIRE = 30                # ...then fires
GRID_DAMAGE = 18
GRID_SPACING = 74
HOLO_FRAMES = 330             # GLITCH: how long its holo clones last
# THE TITAN (the last boss, MECH WAR): a giant enemy mech. GATLING (a stream of shots from its arm cannons), ROCKET SWARM (homing rockets
# from its shoulder pods) and TITAN LEAP (it jumps right across the arena and lands on you with a shockwave).
TITAN_LEAP_FRAMES = 46        # how long a leap is in the air
TITAN_LEAP_HEIGHT = 230
# THE MECH DRAGON: a flying boss (the others all stand on the ground). It hovers high over the arena and attacks with
# DRAGON FIRE (a sweeping stream of flame), DIVE BOMB (it swoops down onto you) and METEOR RAIN (fireballs from the sky).
# THE MOTHERSHIP (DEEP SPACE): a flying saucer that hovers over the arena. TRACTOR BEAM (a beam under it that drags you up into the ship),
# PLASMA BURST (fans of plasma aimed at you), METEOR RAIN, and when it's enraged it WARPS across the arena and launches wasps.
MOTHERSHIP_HOVER_Y = GROUND_Y - 235
TRACTOR_HALF_WIDTH = 46       # how wide the tractor beam is (each side of the middle)
TRACTOR_WARN = 45             # frames of warning before it switches on
TRACTOR_DAMAGE = 5            # per zap while you're in it...
TRACTOR_SLAM = 16             # ...and if it drags you all the way up into the ship
DRAGON_HOVER_Y = GROUND_Y - 190       # how high it flies (its "feet" are the bottom of its body)
DRAGON_FIRE_DAMAGE = 7

INTRO_LINES = [
    "YEAR 2147.",
    "The machine legions have overrun the outer colonies.",
    "You are the IRON VANGUARD - humanity's last line of defense.",
    f"Fight through {CAMPAIGN_LEVELS} warzones. Trust no shield. Burn what stands in your way.",
]

VICTORY_LINES = [
    "OMEGA crashes down, and every machine it ever built goes dark.",
    "One by one, the iron machines fall silent across the colonies - and burn to ashes.",
    "For the first time in years, the sky is quiet.",
    "The IRON VANGUARD's mission is complete.",
]


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def clamp(value, low, high):
    return max(low, min(high, value))


def distance(x1, y1, x2, y2):
    return math.hypot(x2 - x1, y2 - y1)


def angle_diff(a, b):
    d = (a - b + math.pi) % (2 * math.pi) - math.pi
    return d


def point_segment_distance(px, py, x0, y0, x1, y1):
    """How far the point (px, py) is from the line segment (x0, y0)-(x1, y1)."""
    vx, vy = x1 - x0, y1 - y0
    length2 = vx * vx + vy * vy
    t = 0.0 if length2 == 0 else clamp(((px - x0) * vx + (py - y0) * vy) / length2, 0.0, 1.0)
    return math.hypot(px - (x0 + vx * t), py - (y0 + vy * t))


def turn_toward(angle, want, step):
    """Turn `angle` toward `want` by at most `step` radians (the short way round)."""
    return angle + clamp(math.atan2(math.sin(want - angle), math.cos(want - angle)), -step, step)


def nearest_target(x, y, players):
    candidates = [p for p in players if p.state == "normal"]
    if not candidates:
        candidates = [p for p in players if p.state != "dead"]
    if not candidates:
        candidates = players
    return min(candidates, key=lambda p: distance(x, y, p.x, p.y))


# ---------------------------------------------------------------------------
# Level generation - procedurally builds platforms & enemy spawns, scaling
# in size and difficulty with the level index
# ---------------------------------------------------------------------------
FLYING_KINDS = ("drone", "wasp", "gunship", "shield_drone")

# ---------------------------------------------------------------------------
# ELITES: now and then an ordinary enemy is born tougher: double health, a glowing aura, a letter tag and better loot, plus ONE modifier.
# MINI-BOSSES: from level 2 on, every level has one big named enemy waiting between two of the fights (with two guards).
# It has its own health bar, hits hard, and drops a guaranteed heart and weapon when it falls.
# ---------------------------------------------------------------------------
ELITE_INFO = {
    "armored": {"tag": "ARMORED", "color": (255, 210, 90), "desc": "takes half damage"},
    "swift": {"tag": "SWIFT", "color": (90, 230, 255), "desc": "moves and fires faster"},
    "volatile": {"tag": "VOLATILE", "color": (255, 110, 60), "desc": "explodes when it dies"},
    "regen": {"tag": "REGEN", "color": (120, 255, 140), "desc": "heals if you stop hitting it"},
}
ELITE_AFFIXES = list(ELITE_INFO)
ELITE_SKIP = ("splitlet", "shield_drone", "miniboss")      # these never become elites
ELITE_BLAST_RADIUS, ELITE_BLAST_DAMAGE = 85, 24
ELITE_LOOT_CHANCE = 0.5                                    # on top of the normal drop chance
MINIBOSS_VARIANTS = ["ravager", "artillery", "warship"]
MINIBOSS_NAMES = {"ravager": "RAVAGER", "artillery": "SIEGE WALKER", "warship": "WARSHIP"}
MINIBOSS_LOOT = ["spread", "rapid", "laser", "grenade", "missile", "railgun"]       # deeper levels can drop the better ones
MINIBOSS_CONTACT = 30


# ---------------------------------------------------------------------------
# SCORING: every kill is worth points (tougher enemies more, elites double). Kills in quick succession build a COMBO that multiplies
# the points. Clearing a level pays a time bonus, plus a bonus for taking no damage (or at least losing no lives). The difficulty and
# CRAZY mode multiply every point you earn. The team has one score; each player also keeps their own tally (who got the kill).
# ---------------------------------------------------------------------------
SCORE_VALUES = {"laserturret": 250, "walker": 100, "turret": 150, "bomber": 120, "shielded": 200, "jumper": 130, "sniper": 180, "medic": 160, "drone": 140, "wasp": 150,
                "gunship": 400, "splitter": 130, "splitlet": 40, "blinker": 200, "sapper": 220, "shield_drone": 180, "miniboss": 800}
COMBO_WINDOW = 150            # frames you have to get the next kill to keep a combo going (2.5 seconds)
COMBO_MAX = 4.0               # the biggest multiplier a combo can reach
BOSS_BASE_SCORE = 3000
score = 0                     # the team's score this run
combo_count = 0
combo_timer = 0
score_popups = []             # the "+150" numbers that float up from a kill: [x, y, text, colour, frames left]
damage_popups = []            # HIT NUMBERS: the damage each hit does, popping off the machine: [x, y, amount, target id, frames left, sideways drift]
show_damage_numbers = True    # N key turns hit numbers on / off (saved)
auto_switch = True            # AUTO-SWITCH (A on the menu or pause screen, saved): ON = a gun you pick up goes straight into your hands;
                              # OFF = it goes into your INVENTORY and you keep the gun you're holding
DAMAGE_POPUP_LIFE = 45        # frames a hit number stays on screen
DAMAGE_MERGE_FRAMES = 8       # hits on the same target this close together add up into one number (so the flamethrower doesn't make a mess)
score_credit = None           # (player, frame): who the damage being dealt right now is from (so the kill is credited to them)
level_frames = 0              # frames spent playing this level
run_frames = 0                # frames spent playing this whole run
level_hurt = False            # did anyone take damage this level?
level_lost_life = False       # did anyone lose a life this level?
last_bonus = []               # the bonus lines of the level you just cleared: [(label, points), ...]
GAME_MODE = "campaign"
GAME_MODES = ["campaign", "rush", "endless", "daily"]  # the modes that have a high-score board
ALL_MODES = ["campaign", "rush", "endless", "vs", "daily"]   # the cards on the mode screen (VS has no score board, a winner instead)
REMIX_PICK = False            # BOSS RUSH REMIX switched on (X on the mode screen, or click the switch under the BOSS RUSH card)
REMIX_RUN = False             # is this run a BOSS RUSH REMIX? (every boss has a TAG-TEAM partner who jumps in when it falls)
REMIX_HP = 0.75               # in a REMIX, both bosses of a pair have 75% of the usual health
remix_partner = None          # the boss type still waiting to tag in on this level (None = no partner left)
remix_button = None           # (where the REMIX switch was drawn, for mouse clicks)
DAILY_RUN = False             # is this run the DAILY CHALLENGE? (it plays like BOSS RUSH, with today's rules, on its own board)
MODE_INFO = {
    "campaign": {"name": "CAMPAIGN", "color": (90, 190, 120),
                 "lines": [f"Fight through all {CAMPAIGN_LEVELS}", "warzones, with a boss at", "the end of each. Beat", "OMEGA to win."]},
    "rush": {"name": "BOSS RUSH", "color": (225, 90, 70),
             "lines": [f"No levels: just the {LEVEL_COUNT}", "bosses, one after the", "other. Win fast and", "untouched for huge", "bonuses. Out of lives", "and it's over."]},
    "vs": {"name": "VS", "color": (235, 170, 60),
           "lines": ["BATTLE EACH OTHER! 2 to 4", "players, every fighter for", "themselves. First to 10", "kills wins. Weapons and", "health spawn all around", "the arena."]},
    "daily": {"name": "DAILY", "color": (80, 200, 220), "lines": []},          # (its lines are today's rules: see daily_lines)
    "endless": {"name": "ENDLESS", "color": (170, 110, 230),
                "lines": ["BASE DEFENSE. Machines", "march at your base and", "never stop. Kills earn", "scrap: stand on a pad to", "build LASER TURRETS. If", "the base falls, it's over."]},
}
highscores = {m: [] for m in GAME_MODES}          # the high-score boards (filled in from your save file; see the RANKINGS section)
pending_gamemode = "campaign"


DAILY_WEAPONS = ["rapid", "spread", "laser", "missile", "railgun", "grenade", "flamethrower"]


def today_number():
    """Today's date as one number (the same all day long, different every day)."""
    import datetime
    return datetime.date.today().toordinal()


def daily_rules(day=None):
    """Today's DAILY CHALLENGE: everyone plays the same class with the same gun and mod, always CRAZY, sometimes FLOAT."""
    rng = random.Random((day if day is not None else today_number()) * 7919 + 13)
    return {"cls": rng.choice(CLASS_ORDER), "weapon": rng.choice(DAILY_WEAPONS), "mod": rng.choice(MOD_ORDER), "float": rng.random() < 0.3}


def daily_lines(r=None):
    r = r or daily_rules()
    return [f"Class: {CLASSES[r['cls']]['name']}", f"Gun: {r['weapon'].upper()}", f"Mod: {MOD_INFO[r['mod']]['name']}",
            ("CRAZY + FLOAT" if r["float"] else "CRAZY") + f", all {LEVEL_COUNT} bosses.", "New rules every day!"]


def board_key():
    """Which high-score board this run goes on."""
    return "daily" if DAILY_RUN else GAME_MODE


def refresh_daily_board():
    """The DAILY board only keeps today's scores (a new day starts a fresh board)."""
    highscores["daily"] = [e for e in highscores.get("daily", []) if e.get("day") == today_number()]


def apply_daily_loadout(p):
    """Give a fighter today's gun (at the start, and every time they respawn) and today's mod."""
    r = daily_rules()
    p.weapon = r["weapon"]
    if r["mod"] not in p.mods:
        p.mods.append(r["mod"])


def best_score(mode_key):
    if mode_key == "daily":
        refresh_daily_board()
    board = highscores.get(mode_key) or []
    return board[0]["score"] if board else 0


def is_final_level():
    """Is the boss you just beat the last one? (ENDLESS never ends: after the Fortress comes a tougher lap.)"""
    if GAME_MODE == "campaign":
        return level_index >= CAMPAIGN_LEVELS - 1          # (OMEGA, level 11, is the campaign's last boss)
    return GAME_MODE != "endless" and level_index >= LEVEL_COUNT - 1


def fmt_time(frames):
    secs = int(frames / 60)
    return f"{secs // 60}:{secs % 60:02d}"


def score_mult():
    return {"easy": 0.75, "normal": 1.0, "hard": 1.4, "impossible": 2.2}[difficulty] * (1.25 if CRAZY_MODE else 1.0) * (1.15 if FLOAT_MODE else 1.0)


def add_score(points, who=None, x=None, y=None, combo=False, color=(255, 236, 160)):
    """Give points to the team (and to `who`, the player who earned them). With combo=True the kill builds / uses the combo."""
    global score, combo_count, combo_timer
    mult = 1.0
    if combo:
        combo_count = combo_count + 1 if combo_timer > 0 else 1
        combo_timer = COMBO_WINDOW
        mult = min(COMBO_MAX, 1.0 + 0.1 * (combo_count - 1))
        if mult >= 2.0 - 1e-9:
            earn("combo_2")
        if mult >= COMBO_MAX - 1e-9:
            earn("combo_max")
    pts = max(0, int(points * mult * score_mult() / 10.0 + 0.5) * 10)          # (rounded to the nearest 10, halves going up)
    score += pts
    if who is not None:
        who.score += pts
    if x is not None and pts > 0:
        score_popups.append([x, y, f"+{pts:,}" + (f"  x{mult:.1f}" if combo and mult > 1.05 else ""), color, 55])
    return pts


def add_damage_popup(target, amount, x, y):
    """A machine just took `amount` damage: show a number popping off it."""
    if not show_damage_numbers or amount <= 0:
        return
    tid = id(target)
    for dp in reversed(damage_popups[-12:]):                       # a hit on the same target a moment ago? add to that number
        if dp[3] == tid and dp[4] > DAMAGE_POPUP_LIFE - DAMAGE_MERGE_FRAMES:
            dp[2] += amount
            dp[4] = DAMAGE_POPUP_LIFE
            return
    damage_popups.append([x + random.uniform(-8, 8), y, amount, tid, DAMAGE_POPUP_LIFE, random.uniform(-0.5, 0.5)])
    if len(damage_popups) > 60:                                     # never let them pile up
        del damage_popups[0]


def damage_popup_color(amount):
    """Small hits are white, bigger ones yellow, huge ones orange-red."""
    if amount >= 60:
        return (255, 110, 70)
    if amount >= 25:
        return (255, 210, 90)
    return (240, 240, 240)


def toggle_auto_switch():
    """A key: AUTO-SWITCH on / off."""
    global auto_switch
    auto_switch = not auto_switch
    write_save(auto_switch=auto_switch)
    play_sound("ui_select")
    show_notice("AUTO-SWITCH: " + ("ON - new guns go straight into your hands" if auto_switch else
                                   "OFF - new guns go into your INVENTORY (C), you keep your gun") + "   (A to change)", 260)


def toggle_damage_numbers():
    """N key: hit numbers on / off."""
    global show_damage_numbers
    show_damage_numbers = not show_damage_numbers
    if not show_damage_numbers:
        damage_popups.clear()
    write_save(damage_numbers=show_damage_numbers)
    show_notice("HIT NUMBERS: " + ("ON" if show_damage_numbers else "OFF") + "   (N to change)", 150)


# ---------------------------------------------------------------------------
# DAILY MISSIONS: 3 new goals every day (everyone gets the same ones). Finishing one puts COINS in your MISSION BANK,
# and the bank is paid into your wallet when you start your next CAMPAIGN. J on the menu shows them (so does the pause screen).
# ---------------------------------------------------------------------------
MISSION_POOL = [   # (id, what to do, what counts, how many, coins)
    ("kills", "Destroy 80 machines", "kill", 80, 120),
    ("flame", "25 kills: FLAMETHROWER", "kill_flamethrower", 25, 150),
    ("rapid", "40 kills: RAPID FIRE", "kill_rapid", 40, 150),
    ("missile", "20 kills: MISSILES", "kill_missile", 20, 150),
    ("vehicle", "20 kills from a vehicle", "kill_vehicle", 20, 180),
    ("boss", "Defeat 2 bosses", "boss", 2, 200),
    ("weak", "Hit 30 boss WEAK SPOTS", "weak", 30, 160),
    ("seekers", "Shoot down 8 HEAT SEEKERS", "seeker", 8, 160),
    ("pickups", "Pick up 6 weapons", "pickup", 6, 100),
    ("levels", "Clear 2 levels", "level", 2, 150),
    ("secret", "Break a SECRET WALL", "secret", 1, 150),
    ("bomb", "Set off a SUPER BOMB", "superbomb", 1, 120),
]
MISSION_BY_ID = {m[0]: m for m in MISSION_POOL}
MISSIONS_PER_DAY = 3
missions = {"date": "", "list": [], "bank": 0}
mission_toasts = []           # [text, coins, frames left] for the "MISSION COMPLETE!" pop-up


def today_str():
    import datetime
    return datetime.date.today().isoformat()


def roll_missions(date):
    rng = random.Random("missions-" + date)                       # (the same 3 for everybody on the same day)
    return [{"id": m[0], "progress": 0, "done": False} for m in rng.sample(MISSION_POOL, MISSIONS_PER_DAY)]


def refresh_missions():
    """A new day: new missions (the bank is kept)."""
    today = today_str()
    if missions["date"] != today:
        missions["date"], missions["list"] = today, roll_missions(today)
        save_missions()


def save_missions():
    write_save(missions=missions)


def load_missions(data):
    m = data.get("missions") if isinstance(data, dict) else None
    if isinstance(m, dict):
        if isinstance(m.get("bank"), int) and not isinstance(m.get("bank"), bool):
            missions["bank"] = max(0, min(m["bank"], 10 ** 6))
        lst = m.get("list")
        if isinstance(m.get("date"), str) and isinstance(lst, list) and all(
                isinstance(x, dict) and isinstance(x.get("id"), str) and x["id"] in MISSION_BY_ID and isinstance(x.get("progress"), int)
                and not isinstance(x.get("progress"), bool) and isinstance(x.get("done"), bool) for x in lst) and len(lst) == MISSIONS_PER_DAY:
            missions["date"] = m["date"]
            missions["list"] = [{"id": x["id"], "progress": max(0, min(x["progress"], MISSION_BY_ID[x["id"]][3])), "done": x["done"]} for x in lst]
    refresh_missions()


def mission_event(stat, n=1):
    """Something that missions count just happened."""
    if special_run is not None or GAME_MODE == "vs":
        return
    refresh_missions()
    for m in missions["list"]:
        info = MISSION_BY_ID[m["id"]]
        if m["done"] or info[2] != stat:
            continue
        m["progress"] = min(info[3], m["progress"] + n)
        if m["progress"] >= info[3]:
            m["done"] = True
            missions["bank"] += info[4]
            mission_toasts.append([info[1], info[4], 260])
            play_sound("highscore")
            save_missions()


def draw_mission_toasts(surface):
    if not mission_toasts:
        return
    text, pay, left = mission_toasts[0]
    mission_toasts[0][2] -= 1
    if mission_toasts[0][2] <= 0:
        mission_toasts.pop(0)
    slide = min(1.0, (260 - left) / 15, left / 15)
    w, h = 330, 54
    x = -w + int((w + 12) * slide)
    y = SCREEN_HEIGHT - h - 14
    draw_panel(surface, (x, y, w, h), fill=(8, 26, 18, 240), border=(120, 255, 170, 255), radius=10)
    draw_text(surface, "MISSION COMPLETE!", font_tiny, (140, 255, 190), (x + 14, y + 8))
    draw_text(surface, f"{text}   +{pay} coins", font_small, WHITE, (x + 14, y + 26))


def draw_missions_panel(surface, x, y, w):
    """The three missions with progress bars (the pause screen and the missions screen use this)."""
    refresh_missions()
    h = 46 + 50 * len(missions["list"]) + 26
    draw_panel(surface, (x, y, w, h), fill=(8, 10, 22, 230), radius=12)
    draw_text(surface, "DAILY MISSIONS", font_hud, (140, 255, 190), (x + w // 2, y + 10), center=True)
    for i, m in enumerate(missions["list"]):
        info = MISSION_BY_ID[m["id"]]
        my = y + 42 + i * 50
        draw_text(surface, ("DONE!  " if m["done"] else "") + info[1], font_tiny, (140, 255, 190) if m["done"] else WHITE, (x + 12, my))
        frac = m["progress"] / info[3]
        pygame.draw.rect(surface, (30, 34, 50), (x + 12, my + 18, w - 24, 9), border_radius=4)
        pygame.draw.rect(surface, (110, 230, 150) if m["done"] else (90, 170, 255), (x + 12, my + 18, int((w - 24) * frac), 9), border_radius=4)
        draw_text(surface, f"{m['progress']}/{info[3]}   +{info[4]} coins", font_tiny, (180, 188, 210), (x + 12, my + 29))
    draw_text(surface, f"MISSION BANK: {missions['bank']} coins", font_tiny, (255, 214, 90), (x + 12, y + h - 22))
    return h


def draw_missions_screen(surface):
    draw_title_scene(surface, 5, 140)
    draw_text(surface, "DAILY MISSIONS", font_big, WHITE, (SCREEN_WIDTH // 2, 40), center=True, outline=True)
    draw_missions_panel(surface, SCREEN_WIDTH // 2 - 220, 110, 440)
    lines = ["Three new missions every day - the same for everyone.",
             "Finish one and its coins go into your MISSION BANK.",
             "The bank is paid into your wallet when you start a CAMPAIGN.",
             "Press any key to go back"]
    for i, line in enumerate(lines):
        draw_text(surface, line, font_small, (200, 208, 228), (SCREEN_WIDTH // 2, 360 + i * 30), center=True)


def award_kill(e):
    """An enemy just died."""
    base = SCORE_VALUES["miniboss"] if e.miniboss else SCORE_VALUES.get(e.kind, 100)
    if e.elite:
        base *= 2
    who = score_credit[0] if score_credit is not None and score_credit[1] == frame_counter else None
    if who is not None:
        who.kills += 1
    if horde is not None:                                                        # ENDLESS: every kill pays scrap too (to build laser turrets with)
        horde["scrap"] += max(2, base // 20)
    add_score(base, who, e.x, e.y - e.height - 12, combo=True, color=(255, 214, 110) if (e.elite or e.miniboss) else (255, 240, 190))
    add_coins(max(1, base // 25), e.x, e.y - e.height - 12)
    mission_event("kill")
    for pl in players:                                     # (BATTERY: every kill charges your vehicle a little)
        if pl.mech is not None and (who is None or who is pl):
            pl.mech["hp"] = min(vehicle_max_hp(vkind(pl)), pl.mech["hp"] + vehicle_max_hp(vkind(pl)) * BATTERY_PER_KILL)
    if who is not None:
        mission_event("kill_vehicle" if who.mech is not None else "kill_" + who.weapon)


# SECRET WALLS: every CAMPAIGN level hides one cracked wall at the end of a platform. Shoot it open for a prize.
SECRET_HP = 90                # how much shooting it takes to break
SECRET_SCORE = 1500
secret_wall = None            # this level's wall: {"x", "y" (its feet), "hp", "broken", "shake"} (None = this level has none)
secrets_found = 0             # how many secret walls you've broken this run


# MECH SUIT: from level 2 on, every CAMPAIGN level has a big walking robot parked somewhere in the middle. Walk into it to climb in:
# it soaks up all the damage (it has its own armour), fires twin heavy cannons instead of your gun, and STOMPS when it lands.
# When its armour runs out it blows up and throws you clear. Your DRONE key (Q for Player 1) jumps out early.
MECH_HP = 320
MECH_HIT_GRACE = 12           # frames after a hit before the mech can be hit again
MECH_TILT_PER_SPEED = 4.5      # flying in a mech: degrees of lean for each pixel-per-frame of sideways speed...
MECH_TILT_MAX = 20             # ...up to this many degrees
MECH_KICK_FRAMES = 7           # how long a barrel takes to slide back out after a shot (its recoil)
MECH_GUN_BOOST = 1.2          # the mech's two turrets each fire YOUR gun, 20% harder
MECH_STOMP_RADIUS = 110
MECH_STOMP_DAMAGE = 40
mech_parked = None            # this level's empty mech: {"x", "taken"} (None = none on this level)


MECH_SUIT_CHANCE = 0.10       # the chance that a level (2 and up) has a parked mech in it (MECH WAR, level 10, always has one)
# VEHICLES: besides the MECH, some levels have a HOVERBIKE (fast, light armour, rapid guns - most often on DUSK HIGHWAY)
# or a TANK (slow, heavy armour, a big exploding cannon). Walk into one to climb in; X jumps out.
BIKE_CHANCE_HIGHWAY = 0.6
BIKE_CHANCE = 0.08
TANK_CHANCE = 0.12
VEHICLES = {
    "mech": {"name": "MECH SUIT", "hud": "MECH CANNONS", "speed": 0.8, "jump": 0.8, "hp": 1.0, "gun_y": 54, "gun_x": 20},
    "bike": {"name": "HOVERBIKE", "hud": "BIKE GUNS", "speed": 1.7, "jump": 0.9, "hp": 0.5, "gun_y": 26, "gun_x": 26},
    "tank": {"name": "TANK", "hud": "TANK CANNON", "speed": 0.6, "jump": 0.6, "hp": 1.7, "gun_y": 46, "gun_x": 0},
}
# BATTERY: vehicles run on a battery instead of health. It drains slowly while you drive (a full one lasts VEHICLE_BATTERY_SECONDS),
# hits drain it faster, and every machine you destroy charges it back up a little. Empty = the vehicle powers down and you hop out.
VEHICLE_BATTERY_SECONDS = 100
BATTERY_PER_KILL = 0.04       # (4% of a full battery for each kill)
TANK_SHELL_DAMAGE = 42
TANK_SHELL_COOLDOWN = 48


def draw_battery(surface, cx, y, frac):
    """A little battery over a vehicle: 5 bars, green -> yellow -> red, blinking when it's nearly empty."""
    frac = clamp(frac, 0.0, 1.0)
    w, h = 46, 16
    x = cx - w // 2
    if frac < 0.2 and frame_counter % 30 < 12:
        return                                                     # (blink!)
    pygame.draw.rect(surface, (20, 22, 28), (x - 2, y - 2, w + 4, h + 4), border_radius=4)
    pygame.draw.rect(surface, (220, 224, 234), (x, y, w, h), 2, border_radius=3)
    pygame.draw.rect(surface, (220, 224, 234), (x + w, y + 4, 4, h - 8))             # the nub
    col = (90, 230, 110) if frac > 0.5 else (255, 210, 70) if frac > 0.2 else (255, 70, 60)
    bars = int(math.ceil(frac * 5 - 1e-9))
    for i in range(bars):
        pygame.draw.rect(surface, col, (x + 3 + i * 8, y + 3, 7, h - 6))


def vkind(p):
    """Which vehicle player p is in ("mech", "bike", "tank") - or None."""
    return None if p.mech is None else p.mech.get("kind", "mech")


def vehicle_max_hp(kind):
    return mech_max_hp() * VEHICLES.get(kind, VEHICLES["mech"])["hp"]


def place_mech_suit():
    global mech_parked
    mech_parked = None
    if GAME_MODE == "campaign" and special_run is None and level_index >= 1 and level_index != MECH_LEVEL:
        highway = theme_for(current_level)["name"] == "DUSK HIGHWAY"
        r = random.random()
        kind = "mech" if r < MECH_SUIT_CHANCE else "bike" if r < MECH_SUIT_CHANCE + (BIKE_CHANCE_HIGHWAY if highway else BIKE_CHANCE) else \
            "tank" if r < MECH_SUIT_CHANCE + (BIKE_CHANCE_HIGHWAY if highway else BIKE_CHANCE) + TANK_CHANCE else None
        if kind is not None:
            mech_parked = {"x": int(current_level["arena_left"] * random.uniform(0.35, 0.55)), "taken": False, "kind": kind}
        return
    if GAME_MODE == "campaign" and special_run is None and level_index >= 1 and (level_index == MECH_LEVEL or random.random() < MECH_SUIT_CHANCE):
        spot = current_level["arena_left"] - 220 if level_index == MECH_LEVEL else int(current_level["arena_left"] * random.uniform(0.35, 0.55))
        mech_parked = {"x": spot, "taken": False}                 # (MECH WAR: a spare one waits just before the TITAN's arena)


def update_mech_parked():
    """Walk into the parked mech to climb in."""
    m = mech_parked
    if m is None or m["taken"]:
        return
    for p in players:
        if p.state == "normal" and p.mech is None and abs(p.x - m["x"]) < 34 and (p.on_ground or p.y > GROUND_Y - 40):     # (hovering just above the ground counts too)
            m["taken"] = True
            kind = m.get("kind", "mech")
            p.mech = {"hp": vehicle_max_hp(kind), "flash": 0, "kind": kind}
            p.grapple = None
            play_sound("door_open", p.x)
            add_shake(3)
            show_notice({"mech": "MECH SUIT!  Two turrets fire your gun, STOMP when you land, armour takes the hits.  X jumps out.",
                         "bike": "HOVERBIKE!  Super fast, and its guns fire your weapon quicker - but its armour is thin.  X jumps out.",
                         "tank": "TANK!  Slow but tough, and its cannon fires big exploding shells.  X jumps out."}[kind], 320)
            return


# ---------------------------------------------------------------------------
# REALISTIC METAL: the bosses and the mechs are first painted flat on a see-through canvas, then LIT like real metal:
#   1. shading  - bright where the light hits (top, a little left of the middle), dark underneath and at the sides
#   2. edges    - a thin bright rim along the top-left outline and a dark one along the bottom-right
#   3. shine    - a soft glint across the upper part, and a faint brushed-steel grain
# Graphics LOW (G) skips all of this and draws them flat, like before.
# ---------------------------------------------------------------------------
LIT_ART = hasattr(pygame, "mask") and hasattr(pygame, "BLEND_RGBA_MULT")       # (the test stand-in for pygame can't do it: it draws flat)


def _lit_map(w, h, kind):
    """A (w x h) lighting picture, stretched from a small one: 'shade' is multiplied in, 'shine' is added on top."""
    def build():
        small = pygame.Surface((32, 32), pygame.SRCALPHA)
        for y in range(32):
            for x in range(32):
                fy, fx = y / 31, x / 31
                side = 0.80 + 0.20 * math.cos((fx - 0.38) * 2.4)                # brightest a little left of the middle
                if kind == "shade":
                    v = int(255 * clamp((1.0 - 0.50 * fy ** 1.3) * side, 0.0, 1.0))
                else:
                    v = int(62 * (1 - fy) ** 2.2 * side + 26 * math.exp(-((fx - 0.3) ** 2 + (fy - 0.22) ** 2) / 0.02))
                small.set_at((x, y), (v, v, v, 255))
        return pygame.transform.smoothscale(small, (w, h))
    return cached(("litmap", kind, w, h), build)


def _lit_grain():
    """Faint streaks, like brushed steel (multiplied in)."""
    def build():
        rng = random.Random(7)
        g = pygame.Surface((256, 256), pygame.SRCALPHA)
        g.fill((255, 255, 255, 255))
        for _ in range(700):
            x, y, v = rng.randrange(256), rng.randrange(256), rng.randint(232, 250)
            pygame.draw.line(g, (v, v, v, 255), (x, y), (x + rng.randint(3, 12), y), 1)
        for _ in range(26):                                                  # a few scuffs and scratches
            x, y, v = rng.randrange(256), rng.randrange(256), rng.randint(196, 220)
            pygame.draw.line(g, (v, v, v, 255), (x, y), (x + rng.randint(-5, 5), y + rng.randint(2, 6)), 1)
        return g
    return cached(("litgrain",), build)


def light_canvas(canvas, anchor=(0, 0)):
    """Light everything painted on `canvas` (see REALISTIC METAL). Returns the part of the canvas that has paint on it."""
    box = canvas.get_bounding_rect()
    if box.width < 4 or box.height < 4:
        return box
    part = canvas.subsurface(box)
    solid = pygame.mask.from_surface(part, 200)                              # (the solid metal: soft glows don't count)
    w, h = (box.width + 15) // 16 * 16, (box.height + 15) // 16 * 16         # (rounded up, so only a few sizes are ever made)
    part.blit(_lit_map(w, h, "shade"), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    grain = _lit_grain()
    gx, gy = (box.x - anchor[0]) % 256, (box.y - anchor[1]) % 256           # (the grain is fixed to the machine, not to the screen)
    for ty in range(-gy, box.height, 256):
        for tx in range(-gx, box.width, 256):
            part.blit(grain, (tx, ty), special_flags=pygame.BLEND_RGB_MULT)
    part.blit(_lit_map(w, h, "shine"), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    rim = solid.copy()
    rim.erase(solid, (2, 2))                                                 # the outline's top-left edge...
    part.blit(rim.to_surface(setcolor=(255, 255, 255, 105), unsetcolor=(0, 0, 0, 0)), (0, 0))
    under = solid.copy()
    under.erase(solid, (-2, -3))                                             # ...and its bottom-right edge
    part.blit(under.to_surface(setcolor=(0, 0, 0, 120), unsetcolor=(0, 0, 0, 0)), (0, 0))
    return box


def mech_glow_spots(sx, feet_y, facing, aim_dx, aim_dy, kick, boost):
    """The soft lights around an upright mech: under each burning booster and at a barrel that just fired. (x, y, size, colour, strength)"""
    spots = []
    if boost:
        spots += [(sx + off + facing * 4, feet_y + 13, 26, (255, 150, 50), 0.55) for off in MECH_BOOSTERS]
    a = math.atan2(aim_dy, aim_dx)
    rock = -int(round(aim_dx * max(kick) * 0.45))
    for i, k in enumerate((-5, 5)):
        if kick[i] >= MECH_KICK_FRAMES - 2:
            spots.append((sx + rock + facing * 21 - math.sin(a) * k + math.cos(a) * 30, feet_y - 55 + math.cos(a) * k + math.sin(a) * 30, 18, (255, 220, 120), 0.9))
    return spots


MECH_BOOSTERS = (-12, 12)     # its rocket boosters are in its FEET: where they are (sideways from the middle) while it flies
MECH_FLAME_DAMAGE = 3.6       # the booster flames BURN: enemies (and bosses) under your feet take this much...
MECH_FLAME_EVERY = 3          # ...every this many frames (about 72 damage a second)
MECH_FLAME_LENGTH = 55        # how far down the flames reach
MECH_FLAME_WIDTH = 30         # how far to each side of the middle


def draw_lit_sprite(surface, sx, sy, paint, half=110, up=170, down=50):
    """paint(canvas, x, y) draws something standing at (x, y). It is painted on a see-through canvas, LIT like real metal
    (see REALISTIC METAL) and put on `surface` at (sx, sy). Its glows are added afterwards. Graphics LOW: painted flat."""
    global glow_hold
    if not LIT_ART or QUALITY == "low" or glow_hold is not None:
        paint(surface, sx, sy)
        return
    canvas = cached(("lit_canvas", half, up, down), lambda: pygame.Surface((half * 2, up + down), pygame.SRCALPHA))
    canvas.fill((0, 0, 0, 0))
    glow_hold = [canvas, []]
    try:
        paint(canvas, half, up)
    finally:
        glows, glow_hold = glow_hold[1], None
    box = light_canvas(canvas, (half, up))
    if box.width:
        surface.blit(canvas, (sx - half + box.x, sy - up + box.y), box)
    for gx, gy, gr, gcol, gs in glows:
        draw_glow(surface, gx - half + sx, gy - up + sy, gr, gcol, gs)


LIT_ENEMIES = ("walker", "turret", "bomber", "shielded", "jumper", "medic", "drone", "wasp", "gunship", "splitter", "splitlet", "sapper", "sniper")


def draw_mech_body(surface, sx, feet_y, facing, aim_dx, aim_dy, empty=False, flash=0, walk=0.0, pilot=None, kick=None, boost=False, tilt=0.0, glows=True):
    """The mech, painted and then lit like real metal (flat on graphics LOW).
    kick = how far into its recoil each of the two barrels is; boost = its rocket boosters are burning (it's flying);
    tilt = degrees it leans (to the right if positive) - a flying mech leans the way it's going, flames and all."""
    if abs(tilt) > 0.75:                                       # LEANING: draw it upright on its own canvas, then turn the whole picture about its middle
        tc = cached(("mech_tilt_canvas",), lambda: pygame.Surface((320, 320), pygame.SRCALPHA))
        tc.fill((0, 0, 0, 0))
        draw_mech_body(tc, 160, 200, facing, aim_dx, aim_dy, empty, flash, walk, pilot, kick, boost, glows=False)
        turned = pygame.transform.rotate(tc, -tilt)
        surface.blit(turned, (sx - turned.get_width() // 2, feet_y - 40 - turned.get_height() // 2))
        ct, st = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        for gx, gy, gr, gcol, gs in mech_glow_spots(sx, feet_y, facing, aim_dx, aim_dy, kick or (0, 0), boost):      # the soft glows go straight on the screen, turned the same way
            dx, dy = gx - sx, gy - (feet_y - 40)
            draw_glow(surface, int(sx + dx * ct - dy * st), int(feet_y - 40 + dx * st + dy * ct), gr, gcol, gs)
        return
    kick = kick or (0, 0)
    if glows:
        for gx, gy, gr, gcol, gs in mech_glow_spots(sx, feet_y, facing, aim_dx, aim_dy, kick, boost):
            draw_glow(surface, int(gx), int(gy), gr, gcol, gs)
    rock = -int(round(aim_dx * max(kick) * 0.45))              # RECOIL: the whole machine rocks back a little with each shot
    sx += rock
    if boost:                                                  # ROCKET BOOSTERS: a jet of flame out of the sole of each foot (not shaded like metal)
        for i, off in enumerate(MECH_BOOSTERS):
            bx, by = sx + off + facing * 4, feet_y - 1
            length = 50 + 10 * math.sin(frame_counter * 0.9 + i * 2) + random.uniform(-4, 4)
            for wid, frac, col in ((11, 1.0, (255, 110, 30)), (7, 0.72, (255, 190, 60)), (4, 0.45, (255, 246, 200))):
                pygame.draw.polygon(surface, col, [(bx - wid, by), (bx + wid, by), (bx + random.uniform(-2, 2), by + length * frac)])
    if not LIT_ART or QUALITY == "low":
        paint_mech_body(surface, sx, feet_y, facing, aim_dx, aim_dy, empty, flash, walk, pilot, kick, boost)
    else:
        canvas = cached(("mech_canvas",), lambda: pygame.Surface((260, 220), pygame.SRCALPHA))
        canvas.fill((0, 0, 0, 0))
        paint_mech_body(canvas, 130, 190, facing, aim_dx, aim_dy, empty, flash, walk, pilot, kick, boost)
        box = light_canvas(canvas, (130, 190))
        surface.blit(canvas, (sx - 130 + box.x, feet_y - 190 + box.y), box)
    a = math.atan2(aim_dy, aim_dx)                             # a muzzle flash on the barrel that just fired
    for i, k in enumerate((-5, 5)):
        if kick[i] >= MECH_KICK_FRAMES - 2:
            mx = sx + facing * 21 - math.sin(a) * k + math.cos(a) * 30
            my = feet_y - 55 + math.cos(a) * k + math.sin(a) * 30
            pygame.draw.circle(surface, (255, 246, 200), (int(mx), int(my)), 5)
            for spoke in (-0.5, 0, 0.5):
                pygame.draw.line(surface, (255, 210, 110), (mx, my), (mx + math.cos(a + spoke) * 13, my + math.sin(a + spoke) * 13), 2)
    if empty and (frame_counter // 30) % 2 == 0:
        draw_text(surface, "MECH", font_tiny, (255, 220, 120), (sx, feet_y - 112), center=True, outline=True)


def paint_mech_body(surface, sx, feet_y, facing, aim_dx, aim_dy, empty=False, flash=0, walk=0.0, pilot=None, kick=(0, 0), boost=False):
    """The mech: two jointed legs with pistons, an armoured body with shoulder plates and vents, a cockpit, and twin cannons."""
    steel, dark, trim = (134, 140, 152), (60, 64, 74), (255, 180, 60)
    plate, bolt = (166, 172, 184), (214, 218, 226)
    if flash:
        steel, plate = (255, 210, 200), (255, 232, 224)
    swing = math.sin(walk) * 8 if not boost else 3                       # (flying: the legs hang still)
    for side, sw in ((-1, swing), (1, -swing)):                          # legs: hip, thigh, knee, shin with a piston, clawed foot
        hx, kx = sx + side * 12, int(sx + side * 15 + sw)
        fx = kx + facing * 3
        pygame.draw.line(surface, (30, 32, 40), (hx, feet_y - 36), (kx, feet_y - 17), 13)
        pygame.draw.line(surface, dark, (hx, feet_y - 36), (kx, feet_y - 17), 10)
        pygame.draw.line(surface, (30, 32, 40), (kx, feet_y - 17), (fx, feet_y - 5), 11)
        pygame.draw.line(surface, steel, (kx, feet_y - 17), (fx, feet_y - 5), 8)
        pygame.draw.line(surface, bolt, (hx - facing * 4, feet_y - 30), (fx - facing * 5, feet_y - 9), 2)          # the piston rod
        pygame.draw.circle(surface, (30, 32, 40), (kx, feet_y - 17), 7)
        pygame.draw.circle(surface, plate, (kx, feet_y - 17), 5)
        pygame.draw.circle(surface, dark, (kx, feet_y - 17), 2)
        foot = [(fx - 12, feet_y), (fx - 10, feet_y - 7), (fx + 8, feet_y - 8), (fx + 14 + facing * 3, feet_y)]
        pygame.draw.polygon(surface, steel, foot)
        pygame.draw.polygon(surface, (30, 32, 40), foot, 2)
        pygame.draw.line(surface, dark, (fx - 3, feet_y - 7), (fx - 3, feet_y - 1), 1)
        if boost:                                                         # the booster in the sole of the foot glows hot
            pygame.draw.line(surface, (255, 200, 90), (fx - 9, feet_y - 1), (fx + 11, feet_y - 1), 3)
    pygame.draw.rect(surface, dark, (sx - 17, feet_y - 40, 34, 10), border_radius=4)       # the hips
    body = pygame.Rect(sx - 25, feet_y - 72, 50, 38)
    pygame.draw.rect(surface, (30, 32, 40), body.inflate(5, 5), border_radius=9)
    pygame.draw.rect(surface, steel, body, border_radius=7)
    pygame.draw.rect(surface, plate, (body.x + 4, body.y + 4, body.width - 8, 13), border_radius=4)          # the chest plate
    pygame.draw.line(surface, dark, (body.x + 4, body.y + 20), (body.right - 5, body.y + 20), 1)             # panel seams
    pygame.draw.line(surface, dark, (sx, body.y + 20), (sx, body.bottom - 11), 1)
    for i in range(3):                                                    # cooling vents on the back half
        vx = sx - facing * (8 + i * 5)
        pygame.draw.line(surface, (26, 28, 36), (vx, body.y + 24), (vx, body.bottom - 13), 2)
    for bx, by in ((body.x + 4, body.y + 4), (body.right - 5, body.y + 4), (body.x + 4, body.bottom - 14), (body.right - 5, body.bottom - 14)):
        pygame.draw.circle(surface, bolt, (bx, by), 1)                   # rivets
    stripe = pygame.Rect(body.x + 5, body.bottom - 10, body.width - 10, 6)                  # black-and-yellow hazard stripe
    pygame.draw.rect(surface, trim, stripe, border_radius=2)
    for i in range(stripe.x + 3, stripe.right - 4, 9):
        pygame.draw.polygon(surface, (34, 30, 24), [(i, stripe.bottom - 1), (i + 4, stripe.y), (i + 8, stripe.y), (i + 4, stripe.bottom - 1)])
    for side in (-1, 1):                                                  # shoulder plates
        sh = [(sx + side * 19, feet_y - 77), (sx + side * 33, feet_y - 72), (sx + side * 32, feet_y - 58), (sx + side * 21, feet_y - 60)]
        pygame.draw.polygon(surface, plate, sh)
        pygame.draw.polygon(surface, (30, 32, 40), sh, 2)
    pygame.draw.line(surface, (30, 32, 40), (sx - facing * 20, feet_y - 74), (sx - facing * 24, feet_y - 96), 2)      # antenna
    pygame.draw.circle(surface, (255, 80, 60) if (frame_counter // 20) % 2 else (120, 40, 34), (sx - facing * 24, feet_y - 97), 2)
    if empty:                                                             # the open cockpit, waiting for a pilot
        pygame.draw.rect(surface, (30, 32, 40), (sx - 14, feet_y - 86, 28, 18), border_radius=5)
        pygame.draw.rect(surface, (18, 22, 30), (sx - 11, feet_y - 83, 22, 13), border_radius=4)
        pygame.draw.line(surface, (90, 200, 255), (sx - 7, feet_y - 78), (sx + 7, feet_y - 78), 1)          # the dark screens inside
    else:                                                                  # the cockpit dome, with the pilot's helmet inside
        hx, hy = sx, feet_y - 80
        pygame.draw.circle(surface, (30, 32, 40), (hx, hy), 18)
        pygame.draw.circle(surface, dark, (hx, hy), 16)
        pygame.draw.circle(surface, (22, 38, 56), (hx, hy), 13)
        if pilot is not None:
            helmet, visor = pilot
            pygame.draw.circle(surface, helmet, (hx, hy + 2), 9)
            pygame.draw.rect(surface, visor, (hx + (2 if facing > 0 else -10), hy - 1, 8, 4), border_radius=2)
        glass = cached(("mech_glass",), lambda: pygame.Surface((28, 28), pygame.SRCALPHA))
        glass.fill((0, 0, 0, 0))
        pygame.draw.circle(glass, (150, 220, 255, 70), (14, 14), 13)
        pygame.draw.arc(glass, (235, 250, 255, 220), (4, 4, 20, 20), 1.9, 2.9, 2)
        pygame.draw.circle(glass, (255, 255, 255, 200), (9, 9), 2)
        surface.blit(glass, (hx - 14, hy - 14))
    a = math.atan2(aim_dy, aim_dx)                                         # the twin cannons: breech, barrel, muzzle ring
    ox, oy = sx + facing * 21, feet_y - 55
    ca, sa = math.cos(a), math.sin(a)
    for i, k in enumerate((-5, 5)):
        back = 9.0 * kick[i] / MECH_KICK_FRAMES                           # RECOIL: a barrel that just fired is pulled back into its housing
        bx0, by0 = ox - sa * k - ca * back, oy + ca * k - sa * back
        pygame.draw.line(surface, (30, 32, 40), (bx0, by0), (bx0 + ca * 33, by0 + sa * 33), 7)
        pygame.draw.line(surface, dark, (bx0, by0), (bx0 + ca * 14, by0 + sa * 14), 7)
        pygame.draw.line(surface, steel, (bx0 + ca * 8, by0 + sa * 8), (bx0 + ca * 31, by0 + sa * 31), 4)
        pygame.draw.line(surface, bolt, (bx0 + ca * 27, by0 + sa * 27), (bx0 + ca * 31, by0 + sa * 31), 6)       # muzzle ring
    pygame.draw.circle(surface, (30, 32, 40), (ox, oy), 11)
    pygame.draw.circle(surface, plate, (ox, oy), 9)
    pygame.draw.circle(surface, dark, (ox, oy), 4)


def draw_mech_parked(surface, cam_x):
    m = mech_parked
    if m is None or m["taken"]:
        return
    sx = int(m["x"] - cam_x)
    if -80 < sx < SCREEN_WIDTH + 80:
        if m.get("kind", "mech") == "mech":
            draw_mech_body(surface, sx, GROUND_Y, -1, -1, 0.25, empty=True)
        else:
            draw_vehicle(surface, m["kind"], sx, GROUND_Y, -1, -1, 0.0)


def draw_vehicle(surface, kind, sx, feet_y, facing, aim_dx, aim_dy, flash=0, pilot=None, moving=False):
    """The HOVERBIKE and the TANK (the MECH has its own, fancier drawing)."""
    hot = flash > 0
    if kind == "bike":
        hover = int(3 * math.sin(frame_counter * 0.15))
        y = feet_y - 14 + hover
        draw_glow(surface, sx, feet_y - 4, 34, (90, 200, 255), 0.6)                     # the hover glow underneath
        pygame.draw.ellipse(surface, (120, 220, 255), (sx - 30, feet_y - 8, 60, 8))
        body = (240, 240, 250) if hot else (200, 60, 70)
        pts = [(sx - 34 * facing, y), (sx - 26 * facing, y - 14), (sx + 10 * facing, y - 18), (sx + 34 * facing, y - 6), (sx + 30 * facing, y + 4), (sx - 30 * facing, y + 4)]
        pygame.draw.polygon(surface, body, pts)
        pygame.draw.polygon(surface, (60, 20, 26), pts, 2)
        pygame.draw.line(surface, (255, 220, 120), (sx - 28 * facing, y - 6), (sx + 24 * facing, y - 6), 2)
        if moving:                                                                        # exhaust flame at the back
            fl = 10 + (frame_counter % 4) * 3
            pygame.draw.line(surface, (255, 170, 60), (sx - 34 * facing, y - 4), (sx - (34 + fl) * facing, y - 4), 5)
        gx, gy = sx + VEHICLES["bike"]["gun_x"] * facing, feet_y - VEHICLES["bike"]["gun_y"]
        pygame.draw.line(surface, (50, 50, 60), (gx, gy), (gx + aim_dx * 18, gy + aim_dy * 18), 5)
        if pilot is not None:                                                             # the rider, leaning forward
            pygame.draw.circle(surface, pilot[0], (sx - 4 * facing, y - 30), 10)
            pygame.draw.rect(surface, pilot[1], (sx - 4 * facing + (2 if facing > 0 else -10), y - 33, 8, 5))
            pygame.draw.line(surface, pilot[0], (sx - 6 * facing, y - 22), (sx + 2 * facing, y - 14), 8)
    else:
        y = feet_y
        body = (240, 240, 250) if hot else (86, 104, 70)
        dark = (40, 48, 34)
        pygame.draw.rect(surface, dark, (sx - 40, y - 16, 80, 16), border_radius=8)       # the treads
        for i in range(7):
            wx = sx - 34 + i * 11 + ((frame_counter // 3) % 2 if moving else 0) * 3
            pygame.draw.circle(surface, (90, 96, 80), (wx, y - 8), 5)
        pygame.draw.rect(surface, body, (sx - 36, y - 32, 72, 18), border_radius=4)       # the hull
        pygame.draw.rect(surface, dark, (sx - 36, y - 32, 72, 18), 2, border_radius=4)
        tx, ty = sx, y - VEHICLES["tank"]["gun_y"]
        pygame.draw.circle(surface, body, (tx, ty + 6), 16)                                # the turret
        pygame.draw.circle(surface, dark, (tx, ty + 6), 16, 2)
        pygame.draw.line(surface, (60, 66, 54), (tx, ty), (tx + aim_dx * 38, ty + aim_dy * 38), 8)   # the long cannon
        pygame.draw.line(surface, dark, (tx, ty), (tx + aim_dx * 38, ty + aim_dy * 38), 2)
        if pilot is not None:                                                              # your helmet in the hatch
            pygame.draw.circle(surface, pilot[0], (tx - 4 * facing, ty - 12), 8)
            pygame.draw.rect(surface, pilot[1], (tx - 4 * facing + (1 if facing > 0 else -8), ty - 15, 7, 4))


# ---------------------------------------------------------------------------
# TRAINING (Z on the menu): a quiet practice level that teaches every move, one step at a time. You can't lose here.
# ---------------------------------------------------------------------------
TRAIN_STEPS = [
    ("MOVE", "Walk RIGHT with D (or the left stick) to the yellow flag."),
    ("JUMP", "Jump with SPACE (or W). Press it AGAIN in the air for a DOUBLE JUMP."),
    ("SHOOT", "Destroy the 3 practice machines. Aim with the mouse and hold CLICK (or J) to fire."),
    ("CHARGE SHOT", "Keep holding SHOOT until you glow, then LET GO to fire a big orb."),
    ("SPECIAL MOVE", "Press SHIFT (or K) to use your class's special move."),
    ("GRAPPLING HOOK", "Pick up the HOOK, stand under the platform and tap S to zip up onto it."),
    ("JETPACK", "Pick up the JETPACK, jump, and hold SPACE in the air to boost upward."),
    ("FLIGHT PACK", "A SECOND jetpack makes a FLIGHT PACK: hold SPACE to fly up, S to fly down, let go to hover. Fly up high!"),
    ("MECH SUIT", "Purple JET EATERS shrink your flight pack to a jetpack, then eat the jetpack. Walk into the MECH, jump and land to STOMP, then press X to jump out."),
]
TRAIN_FLAG_X = 620
TRAIN_EATER_SPEED = 1.3       # JET EATERS (the MECH step): purple squares that drift slowly toward you...
TRAIN_EATER_SIZE = 28         # ...a touch turns a FLIGHT PACK back into a plain jetpack, and takes a plain jetpack away
TRAIN_EATER_EVERY = 120       # a new one comes every 2 seconds while you still have a jetpack...
TRAIN_EATER_MAX = 6           # ...up to this many at once
training = None               # while training: {"step", "entered", "done" (frames since the last step finished), ...}
train_button = None
builder_button = None


def start_training():
    """Z on the menu: the practice level."""
    global special_run, training, mech_parked, secret_wall
    special_run = "training"
    start_mode(("solo",), False)
    lv = current_level
    lv.update(platforms=[], spawns=[], mine_spots=[], hazard_spots=[], hazard=None, miniboss=None, arena_left=10 ** 7)
    enemies[:], mines[:], hazards[:], pickups[:] = [], [], [], []
    movers.clear()
    mech_parked = secret_wall = None
    surprise.update(next_in=10 ** 9, done=True, name=None)             # (no surprises while you're learning)
    training = {"step": 0, "entered": -1, "done": 0, "targets": [], "charges": players[0].ability_charges, "hooked": False, "piloted": False}
    show_notice("TRAINING: follow the steps at the top. You can't lose here. Esc pauses (and lets you leave).", 360)


def update_training():
    """Once a frame in TRAINING: keep you alive, set up each step when it begins, and tick it off when you've done it."""
    global mech_parked
    t = training
    if t is None or not players:
        return
    p = players[0]
    p.hp, p.lives = max_hp(), max(p.lives, 3)
    if p.state != "normal":
        return
    step = t["step"]
    if step >= len(TRAIN_STEPS):                                         # all done: a little party, then back to the menu
        t["done"] += 1
        if t["done"] % 12 == 1:
            spawn_sparks(p.x + random.uniform(-200, 200), random.uniform(120, 320), random.choice([(255, 220, 90), (120, 255, 160), (120, 190, 255)]), 20, 6, 40, 2, 0.08)
        if t["done"] > 300:
            end_special(True)
        return
    if t["entered"] != step:                                            # this step just began: put out what it needs
        t["entered"] = step
        if step == 2:
            t["targets"] = []
            for i in range(3):
                e = Enemy("walker", p.x + 320 + i * 120, GROUND_Y, 0.6)
                e.patrol_range = (e.x, 40)
                e.awake = True
                enemies.append(e)
                t["targets"].append(e)
        elif step == 5:
            current_level["platforms"].append(pygame.Rect(int(p.x) + 240, 380, 220, 20))
            pickups.append(Pickup(p.x + 130, GROUND_Y - 40, "grapple"))
        elif step in (6, 7):
            past = max([pl.right for pl in current_level["platforms"]] + [0]) + 70          # (on the ground just past the platform, not hidden under it)
            pickups.append(Pickup(max(p.x + 130, past + (60 if step == 7 else 0)), GROUND_Y - 40, "jetpack"))
        elif step == 8:
            mech_parked = {"x": int(p.x) + 220, "taken": False}
            t["eaters"] = [[max(60, p.x + dx), y] for dx, y in ((420, 180), (-380, 140), (650, 330))] if p.has_jetpack else []
    update_jet_eaters(p)
    done = False
    if step == 0:
        done = p.x >= TRAIN_FLAG_X
    elif step == 1:
        done = p.air_jumps_used >= 1 and not p.on_ground
    elif step == 2:
        done = all(not e.alive for e in t["targets"])
    elif step == 3:
        done = any(b.style == "charge" for b in bullets)
    elif step == 4:
        done = p.ability_charges < t["charges"]
    elif step == 5:
        t["hooked"] = t["hooked"] or p.grapple is not None
        done = t["hooked"] and p.on_ground and p.y < GROUND_Y - 60
    elif step == 6:
        done = p.has_jetpack and p.is_flying and not p.on_ground
    elif step == 7:
        done = p.jet_flight and p.y < 270
    elif step == 8:
        t["piloted"] = t["piloted"] or p.mech is not None
        done = t["piloted"] and p.mech is None
    t["charges"] = p.ability_charges
    if done:
        t["step"] += 1
        play_sound("prize_take")
        spawn_sparks(p.x, p.y - 40, (120, 255, 160), 26, 6, 40, 2, 0.08)
        if t["step"] >= len(TRAIN_STEPS):
            play_sound("victory")


def update_jet_eaters(p):
    """TRAINING, MECH step: JET EATER squares drift toward you, and a new one comes every 2 seconds while you have a jetpack.
    One touch: a FLIGHT PACK goes back to a plain jetpack. Another touch: the jetpack is gone (and they stop coming)."""
    t = training
    if t.get("eaters") is None:
        return
    eaters = t["eaters"]
    if not p.has_jetpack:                                               # (nothing left to eat: they go away)
        eaters.clear()
        return
    t["eater_clock"] = t.get("eater_clock", 0) + 1
    if t["eater_clock"] % TRAIN_EATER_EVERY == 0 and len(eaters) < TRAIN_EATER_MAX:
        side = random.choice((-1, 1))                                  # a new one floats in from the edge of the screen
        eaters.append([max(60, cam_x + (SCREEN_WIDTH + 40 if side > 0 else -40)), random.uniform(120, 380)])
    tx, ty = p.x, p.y - p.height // 2
    half = TRAIN_EATER_SIZE // 2
    for e in list(eaters):
        d = math.hypot(tx - e[0], ty - e[1]) or 1.0
        e[0] += (tx - e[0]) / d * TRAIN_EATER_SPEED
        e[1] += (ty - e[1]) / d * TRAIN_EATER_SPEED
        if p.get_rect().colliderect(pygame.Rect(e[0] - half, e[1] - half, TRAIN_EATER_SIZE, TRAIN_EATER_SIZE)):
            eaters.remove(e)
            play_sound("emp", p.x)
            spawn_sparks(e[0], e[1], (200, 120, 255), 24, 5, 30, 2, 0.1)
            if p.jet_flight:                                            # FLIGHT PACK -> plain jetpack
                p.jet_flight = False
                show_notice("FLIGHT PACK SHRUNK to a plain jetpack!  One more bite and it's gone.", 200)
            else:                                                       # plain jetpack -> gone
                p.has_jetpack = p.is_flying = False
                p.jetpack_fuel = 0
                eaters.clear()
                show_notice("JETPACK EATEN!  Now walk into the MECH.", 200)
            return


def draw_training(surface):
    """The step you're on, in a panel under the score (and the flag for the first step)."""
    t = training
    if t is None:
        return
    step = t["step"]
    for ex, ey in t.get("eaters") or []:                                  # the JET EATERS: purple squares with a crossed-out jetpack
        sx, sy, half = int(ex - cam_x), int(ey), TRAIN_EATER_SIZE // 2
        wob = int(2 * math.sin(frame_counter / 6 + ex))
        draw_glow(surface, sx, sy, 26, (190, 90, 255), 0.5)
        box = pygame.Rect(sx - half, sy - half + wob, TRAIN_EATER_SIZE, TRAIN_EATER_SIZE)
        pygame.draw.rect(surface, (120, 50, 190), box, border_radius=4)
        pygame.draw.rect(surface, (220, 170, 255), box, 2, border_radius=4)
        pygame.draw.rect(surface, (230, 230, 240), (sx - 6, sy - 8 + wob, 5, 12), border_radius=2)
        pygame.draw.rect(surface, (230, 230, 240), (sx + 1, sy - 8 + wob, 5, 12), border_radius=2)
        pygame.draw.line(surface, (255, 70, 70), (sx - 10, sy - 10 + wob), (sx + 10, sy + 10 + wob), 3)
    if step == 0:                                                         # the flag to walk to
        fx = int(TRAIN_FLAG_X - cam_x)
        pygame.draw.line(surface, (230, 230, 240), (fx, GROUND_Y), (fx, GROUND_Y - 90), 3)
        pygame.draw.polygon(surface, (255, 220, 90), [(fx, GROUND_Y - 90), (fx + 34, GROUND_Y - 78), (fx, GROUND_Y - 66)])
    if step >= len(TRAIN_STEPS):
        draw_text(surface, "TRAINING COMPLETE!", font_big, (130, 255, 160), (SCREEN_WIDTH // 2, 170), center=True, outline=True)
        draw_text(surface, "You're ready, Vanguard. Heading back to the menu...", font_small, WHITE, (SCREEN_WIDTH // 2, 232), center=True, outline=True)
        return
    name, text = TRAIN_STEPS[step]
    lines = wrap_text(text, 62)
    r = pygame.Rect(SCREEN_WIDTH // 2 - 300, 122, 600, 44 + 20 * len(lines))
    draw_panel(surface, r, fill=(8, 22, 14, 215), border=(110, 230, 150, 255), radius=10)
    draw_text(surface, f"TRAINING  {step + 1} / {len(TRAIN_STEPS)}:  {name}", font_hud, (150, 255, 180), (r.centerx, r.y + 8), center=True)
    for i, line in enumerate(lines):
        draw_text(surface, line, font_small, WHITE, (r.centerx, r.y + 32 + i * 20), center=True)


def end_special(won=False):
    """A TRAINING run or one of your own levels is over (won, lost, or you left)."""
    global special_run, game_state, training
    kind, special_run, training = special_run, None, None
    if kind == "secret" and won:
        show_notice("OMEGA IS DESTROYED - again!  Nice work.", 400)
    if kind == "custom":
        open_builder("LEVEL BEATEN!  Nice work." if won else "You were knocked out. Change the level or try again!")
    else:
        game_state = "menu"


CREDITS_LINES = [
    ("IRON VANGUARD", "big"), ("", ""), ("GAME DESIGN", "head"), ("Levi", ""), ("", ""),
    ("CODE, ART AND SOUND", "head"), ("Levi and Claude (an AI helper)", ""), ("Every picture and sound is made by the code itself", ""), ("", ""),
    ("PLAY TESTING", "head"), ("Levi", ""), ("", ""),
    ("MADE WITH", "head"), ("Python and pygame", ""), ("", ""),
    ("SPECIAL THANKS", "head"), ("Dad", ""), ("Everyone who plays it!", ""), ("", ""), ("", ""),
    ("THANKS FOR PLAYING", "big"),
]
credits_timer = 0


def draw_credits(surface):
    global credits_timer
    credits_timer += 1
    draw_title_scene(surface, 5, 140)
    surface.blit(cached(("dim", 150), lambda: _flat_surface((0, 0, 10), 150)), (0, 0))
    y = SCREEN_HEIGHT + 20 - credits_timer * 0.8
    total = len(CREDITS_LINES) * 40 + SCREEN_HEIGHT
    if y < SCREEN_HEIGHT + 20 - total:
        credits_timer = 0                                         # (round again)
    for text, style in CREDITS_LINES:
        font, col = {"big": (font_big, (255, 214, 110)), "head": (font_hud, (140, 200, 255))}.get(style, (font_small, WHITE))
        if -40 < y < SCREEN_HEIGHT + 40 and text:
            draw_text(surface, text, font, col, (SCREEN_WIDTH // 2, int(y)), center=True, outline=style == "big")
        y += 50 if style == "big" else 34
    draw_text(surface, "Press any key to go back", font_tiny, (190, 198, 220), (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 22), center=True)


def secret_unlocked():
    return "campaign" in trophies or "campaign_hard" in trophies      # (beat the campaign once, and O on the menu replays OMEGA)


def start_secret():
    """O on the menu: SECRET LEVEL 11, the OMEGA ZONE (unlocked by beating the CAMPAIGN on HARD or IMPOSSIBLE)."""
    global special_run, current_level, enemies, mines, hazards, pickups, mech_parked, secret_wall, level_index
    if not secret_unlocked():
        show_notice("Beat the CAMPAIGN first - then O lets you replay OMEGA any time.", 240)
        play_sound("ui_back")
        return False
    special_run = "secret"
    start_mode(("solo",), False, classes=run_classes if run_classes else None)
    level_index = OMEGA_STAGE
    current_level = generate_level(OMEGA_STAGE)
    enemies = build_enemies_for_level(current_level)
    mines = [Mine(mx) for mx in current_level["mine_spots"]]
    hazards = [Hazard(sp) for sp in current_level["hazard_spots"]]
    pickups = []
    mech_parked = {"x": int(current_level["arena_left"] - 300), "taken": False, "kind": "tank"}       # (a TANK waits before the arena)
    secret_wall = None
    movers.clear()
    show_notice("LEVEL 11: THE OMEGA ZONE.  OMEGA is waiting at the end...", 320)
    return True


def place_secret_wall():
    """A CAMPAIGN level gets one secret wall, on a platform somewhere in the middle of the level."""
    global secret_wall
    secret_wall = None
    if GAME_MODE != "campaign" or special_run is not None or level_index in secret_levels:     # (a wall you already broke stays broken, even after a boss-fight restart)
        return
    plats = [p for p in current_level["platforms"] if 0.2 * current_level["arena_left"] < p.right < 0.85 * current_level["arena_left"] and p.width >= 80]
    if not plats:
        return
    p = random.choice(plats)
    secret_wall = {"x": p.right - 22, "y": p.top, "hp": SECRET_HP, "broken": False, "shake": 0}


def secret_rect():
    return pygame.Rect(int(secret_wall["x"]) - 18, int(secret_wall["y"]) - 58, 36, 58)


def update_secret_wall():
    """Once a frame: players' bullets chip the wall; when it breaks, the prize pops out."""
    global secrets_found
    w = secret_wall
    if w is None or w["broken"]:
        return
    if w["shake"] > 0:
        w["shake"] -= 1
    r = secret_rect()
    for b in bullets[:]:
        if b.owner != "player" or not b.alive or not r.colliderect(b.get_rect()):
            continue
        spawn_sparks(b.x, b.y, (200, 190, 170), 4, 3, 14)
        if b in bullets:
            bullets.remove(b)
        if damage_secret_wall(b.damage, b.shooter):
            return


def damage_secret_wall(amount, who):
    """Chip the wall (bullets, flames...). Returns True if that broke it."""
    w = secret_wall
    if w is None or w["broken"]:
        return False
    w["hp"] -= amount
    w["shake"] = 6
    if w["hp"] <= 0:
        break_secret_wall(who)
        return True
    return False


def break_secret_wall(finder):
    """The wall breaks: a treasure cache! Points, an extra life or a weapon mod, and some pickups spill out."""
    global secrets_found, shared_lives
    w = secret_wall
    w["broken"] = True
    secrets_found += 1
    mission_event("secret")
    secret_levels.add(level_index)
    add_coins(30, w["x"], w["y"] - 60)
    earn("secret")
    if len(secret_levels) >= LEVEL_COUNT:
        earn("secrets_all")
    x, y = w["x"], w["y"] - 30
    explosions.append(Explosion(x, y, scale=1.3))
    spawn_sparks(x, y, (255, 220, 120), 30, 6, 40, 3, 0.08)
    play_sound("prize_take", x)
    add_shake(5)
    who = finder if finder in players else (players[0] if players else None)
    add_score(SECRET_SCORE, who, x, y - 40, color=(255, 220, 120))
    missing = [m for m in MOD_ORDER if who is not None and m not in who.mods]
    if who is not None and missing and random.random() < 0.5:
        m = random.choice(missing)
        who.add_mod(m)
        prize = MOD_INFO[m]["name"]
    else:
        if MIRROR_MODE:
            shared_lives += 1
        elif who is not None:
            who.lives += 1
        prize = "AN EXTRA LIFE"
    for kind in ("health", random.choice(["railgun", "laser", "missile"])):
        pickups.append(Pickup(x + random.uniform(-30, 30), y - 20, kind))
    show_notice(f"SECRET FOUND!  +{SECRET_SCORE:,} and {prize}!", 300)


def draw_secret_wall(surface, cam_x):
    w = secret_wall
    if w is None or w["broken"]:
        return
    r = secret_rect().move(-int(cam_x) + (random.randint(-2, 2) if w["shake"] else 0), 0)
    if r.right < -10 or r.left > SCREEN_WIDTH + 10:
        return
    th = theme_for(current_level)
    stone = mix_color(th["ruin"], (120, 116, 110), 0.55)
    pygame.draw.rect(surface, darken(stone, 0.35), r, border_radius=3)
    for row in range(4):                                            # bricks
        yy = r.y + 2 + row * 14
        off = 9 if row % 2 else 0
        for col in range(3):
            bx = r.x + 2 + off + col * 18 - 9
            br = pygame.Rect(max(r.x + 2, bx), yy, min(16, r.right - 2 - max(r.x + 2, bx)), 12)
            if br.width > 3:
                pygame.draw.rect(surface, stone, br, border_radius=2)
    dmg = 1 - w["hp"] / SECRET_HP                                     # cracks: always a hint, more as you shoot it
    glow = (255, 210, 120) if (frame_counter // 30) % 3 == 0 else darken(stone, 0.6)
    pts = [(r.centerx - 4, r.y + 6), (r.centerx + 3, r.y + 20), (r.centerx - 5, r.y + 32), (r.centerx + 4, r.y + 48)]
    pygame.draw.lines(surface, glow, False, pts, 2)
    if dmg > 0.35:
        pygame.draw.lines(surface, glow, False, [(r.x + 6, r.y + 16), (r.centerx - 2, r.y + 26), (r.right - 6, r.y + 22)], 2)
    if dmg > 0.7:
        pygame.draw.lines(surface, glow, False, [(r.x + 8, r.bottom - 10), (r.centerx + 2, r.y + 38), (r.right - 4, r.bottom - 14)], 2)
    if frame_counter % 90 < 6:                                       # a little glint now and then
        draw_glow(surface, r.centerx, r.y + 24, 18, (255, 220, 140), 0.5)


def earn_run_won():
    """You beat the last boss: the trophies for winning this kind of run."""
    if DAILY_RUN:
        earn("daily")
    elif GAME_MODE == "rush":
        earn("rush")
        if REMIX_RUN:
            earn("remix")
    elif GAME_MODE == "campaign":
        earn("campaign")
        if difficulty in ("hard", "impossible"):
            earn("campaign_hard")


def remix_tag_in():
    """BOSS RUSH REMIX: the first boss of the pair just blew up - its partner jumps straight in. Returns True if one did."""
    global boss, boss_death_timer, remix_partner
    if not remix_partner:
        return False
    kind, remix_partner = remix_partner, None
    boss = Boss(current_level["arena_left"] + current_level["arena_width"] // 2 + random.choice((-160, 160)), GROUND_Y,
                int(current_level["boss_hp"] * dcfg()["boss_hp"] * squad_boss_mult() * REMIX_HP), current_level["boss_attack_base"], kind)
    boss_death_timer = 0
    play_sound("boss_roar")
    add_shake(8)
    show_notice(f"TAG TEAM!  The {kind.upper()} jumps in!", 200)
    return True


def award_boss_kill():
    """A boss just died."""
    earn("first_boss")
    if not boss_fight_hurt:
        earn("untouchable")
    if difficulty == "impossible":
        earn("impossible_boss")
    who = score_credit[0] if score_credit is not None and score_credit[1] == frame_counter else None
    if who is not None:
        who.kills += 1
    points = (BOSS_BASE_SCORE + 1000 * (level_index % LEVEL_COUNT)) * (1.5 if GAME_MODE == "rush" else 1.0)
    add_score(points, who, boss.x, boss.y - boss.height - 20, color=(255, 120, 90))
    add_coins(60 + 10 * level_index, boss.x, boss.y - boss.height - 20)
    mission_event("boss")
    save_missions()


def award_level_clear():
    """The level (or the boss, in BOSS RUSH) is cleared: a time bonus, and a bonus for no damage / no lives lost."""
    global last_bonus
    secs = level_frames / 60.0
    rate = 25.0 if GAME_MODE == "rush" else 12.0                  # (a boss fight is much shorter than a whole level)
    lines = [("TIME BONUS", max(0, int(3000 - secs * rate)))]
    if not level_hurt:
        lines.append(("NO DAMAGE", 3000))
    elif not level_lost_life:
        lines.append(("NO LIVES LOST", 1500))
    last_bonus = [(label, add_score(pts)) for label, pts in lines]
    mission_event("level")
    save_missions()


def award_run_bonus():
    """You beat the last boss: a completion bonus, plus a bonus for every life you have left."""
    global last_bonus
    lives_left = sum(pl.lives for pl in players) if not MIRROR_MODE else shared_lives
    last_bonus = last_bonus + [("COMPLETION", add_score(10000)), (f"{lives_left} LIVES LEFT", add_score(1500 * lives_left))]
    if GAME_MODE == "rush":
        last_bonus.append(("RUSH TIME " + fmt_time(run_frames), add_score(max(0, int(20000 - run_frames / 60.0 * 25)))))


def note_hurt():
    global level_hurt, boss_fight_hurt
    level_hurt = True
    if boss_active:
        boss_fight_hurt = True


def note_life_lost():
    global level_lost_life
    level_lost_life = True


def update_score_fx():
    """Once a frame while playing: run the combo timer, float the score numbers upward, count the time."""
    global combo_timer, combo_count, level_frames, run_frames
    level_frames += 1
    run_frames += 1
    if combo_timer > 0:
        combo_timer -= 1
        if combo_timer == 0:
            combo_count = 0
    for pp in score_popups:
        pp[1] -= 0.7
        pp[4] -= 1
    score_popups[:] = [pp for pp in score_popups if pp[4] > 0]
    for dp in damage_popups:
        dp[0] += dp[5]
        dp[1] -= 1.1 * (dp[4] / DAMAGE_POPUP_LIFE) + 0.2           # shoot up fast, then slow down
        dp[4] -= 1
    damage_popups[:] = [dp for dp in damage_popups if dp[4] > 0]


def draw_score_popups(surface, cam_x):
    for x, y, amount, tid, life, drift in damage_popups:
        if -60 < x - cam_x < SCREEN_WIDTH + 60:
            fade = min(1.0, life / 15)
            color = damage_popup_color(amount)
            font = font_hud if amount >= 25 else font_small
            draw_text(surface, str(max(1, int(round(amount)))), font, tuple(int(c * (0.4 + 0.6 * fade)) for c in color),
                      (int(x - cam_x), int(y)), center=True, outline=True)
    for x, y, text, color, life in score_popups:
        if -80 < x - cam_x < SCREEN_WIDTH + 80:
            fade = min(1.0, life / 18)
            draw_text(surface, text, font_tiny, tuple(int(c * (0.45 + 0.55 * fade)) for c in color), (int(x - cam_x), int(y)), center=True, outline=True)


def elite_chance(index):
    """The chance each enemy is an elite: 5% on level 1, 3% more each level (CRAZY mode: +8%)."""
    return clamp(0.05 + 0.03 * index + (0.08 if CRAZY_MODE else 0.0) + dcfg().get("elite", 0.0), 0.0, 0.35 + dcfg().get("elite", 0.0))
SHIELD_DRONE_RADIUS = 175     # enemies this close to a shield drone take 75% less damage
spawn_queue = []      # enemies that join the fight next frame (e.g. the two halves of a dead splitter)


# How close (in pixels) a player has to get before a sleeping enemy of this kind wakes up and starts to act.
WAKE_RANGE = {"laserturret": 640, "walker": 560, "turret": 700, "bomber": 500, "shielded": 560, "jumper": 500, "sniper": 700, "medic": 620,
              "drone": 640, "wasp": 600, "gunship": 680, "splitter": 560, "splitlet": 560, "blinker": 540, "sapper": 640,
              "shield_drone": 620}
STATIC_KINDS = ("turret", "sniper", "laserturret")                # these never chase you, so they don't count toward the chase cap
SUPPORT_KINDS = ("medic", "shield_drone")


def squad_boss_mult():
    """A 3 or 4 PLAYER squad has a lot more firepower, so the bosses get 25% (3 players) or 50% (4 players) more health. 1-2 players and MIRROR are unchanged."""
    return 1.0 if MIRROR_MODE or len(players) <= 2 else 1.0 + 0.25 * (len(players) - 2)


def chase_cap():
    """The most enemies allowed to be chasing you at once. It grows a little with the squad size and the level."""
    return max(6, 10 + 3 * len(players) + min(level_index, 12) // 2 + dcfg()["cap"])


def awake_mobile_count():
    return sum(1 for e in enemies if e.alive and e.awake and e.kind not in STATIC_KINDS)


def update_wakeups():
    """Sleeping enemies wake when a player gets close, and a whole fight wakes up together.
    If too many are already chasing you the rest wait - unless you walk right up to them (within 260 px)."""
    living = [p for p in players if p.state == "normal"]
    if not living:
        return
    awake_groups = {e.group for e in enemies if e.alive and e.awake and e.group is not None}
    awake_now, sleepers = 0, []
    for e in enemies:
        if not e.alive:
            continue
        if e.awake:
            if e.kind not in STATIC_KINDS:
                awake_now += 1
        else:
            sleepers.append(e)
    wanting = []
    for e in sleepers:
        if e.group is not None and e.group in awake_groups:          # its fight has already started
            e.awake = True
            if e.kind not in STATIC_KINDS:
                awake_now += 1
            continue
        d = min(abs(p.x - e.x) for p in living)
        if d < e.wake_range:
            wanting.append((d, e))
    wanting.sort(key=lambda t: t[0])
    cap = chase_cap()
    for d, e in wanting:
        if e.awake:
            continue
        members = [m for m in sleepers if not m.awake and m.group == e.group] if e.group is not None else [e]
        mobile = sum(1 for m in members if m.kind not in STATIC_KINDS)
        if d >= 260 and awake_now > 0 and awake_now + mobile > cap:
            continue                                                  # too many already chasing: this fight waits
        for m in members:
            m.awake = True
        awake_now += mobile


def spawn_height(kind):
    """Where (feet y) a new enemy of this kind starts: on the ground, or hovering for the flyers."""
    if kind == "drone":
        return GROUND_Y - random.randint(250, 330)
    if kind == "wasp":
        return GROUND_Y - random.randint(230, 310)
    if kind == "gunship":
        return GROUND_Y - random.randint(300, 340)
    if kind == "shield_drone":
        return GROUND_Y - random.randint(120, 160)      # low enough to cover the enemies on the ground beneath it
    return GROUND_Y


def generate_level(index, platform_tier="normal"):
    full_index = index
    stage = stage_of(index)                                 # WHICH world this is (its look, hazards, boss); `index` is its PLACE (how hard it is)
    difficulty_mult = 1 + index * 0.28
    arena_width = 550 + index * 200
    if stage == MECH_LEVEL:
        index = 4                                           # MECH WAR is a shorter level with fewer machines (but they're as tough as ever)
    width = 5200 + index * 1700
    arena_left = width - arena_width

    # "big" = 3-player mirror, "huge" = 4-player mirror (wide enough for the
    # whole squad to land on together, with extra room between platforms so
    # the bigger platforms don't end up crowding the level).
    if platform_tier == "huge":
        plat_w, plat_h = 320, 32
        gap_min, gap_max = 420, 600
    elif platform_tier == "big":
        plat_w, plat_h = 280, 30
        gap_min, gap_max = 340, 460          # (start-to-start, so the open gaps stay the same as with the old 240-wide ones)
    else:
        plat_w, plat_h = 160, 20
        gap_min, gap_max = 300, 420

    platforms = []
    x = 380
    while x < arena_left - 250:
        y = random.choice([300, 340, 360, 400, 420])
        platforms.append(pygame.Rect(x, y, plat_w, plat_h))
        x += random.randint(gap_min, gap_max)
    if stage == SKY_LEVEL:                                  # SKY FORTRESS: a second, higher row of platforms up in the clouds
        x = 520
        while x < arena_left - 300:
            platforms.append(pygame.Rect(x, random.choice([170, 200, 230]), plat_w, plat_h))
            x += random.randint(gap_min + 80, gap_max + 120)

    spawns = []
    counts = {
        "walker": 6 + index * 3,
        "turret": 3 + index * 2,
        "bomber": 4 + index * 2,
        "shielded": 2 + index * 2,
        "jumper": 3 + index * 2,
        "sniper": 2 + index * 2,
        "medic": 1 + index,
    }
    # The newer enemy types are phased in as you go deeper (level 1 is unchanged).
    new_counts = {
        "drone": 2 + index if index >= 1 else 0,
        "wasp": 1 + index if index >= 1 else 0,
        "splitter": 2 + index if index >= 1 else 0,
        "blinker": 1 + index if index >= 2 else 0,
        "sapper": index if index >= 2 else 0,
        "gunship": index - 1 if index >= 3 else 0,
        "shield_drone": index - 1 if index >= 3 else 0,
        "laserturret": index - 1 if index >= 2 else 0,                 # levels 3 to 7: 1, 2, 3, 4, 5 of them
    }
    if stage in (SKY_LEVEL, SPACE_LEVEL):                   # SKY FORTRESS and DEEP SPACE: the sky is full of flying machines
        for kind in ("drone", "wasp", "gunship"):
            new_counts[kind] = int(new_counts[kind] * 1.6) + 1
    # They TAKE some of the older enemies' share, so a level has about as many enemies as before.
    to_remove = sum(new_counts.values())
    while to_remove > 0:
        removed_any = False
        for kind in ("walker", "jumper", "bomber", "turret", "sniper", "shielded"):
            if to_remove > 0 and counts[kind] > (3 if kind == "walker" else 1):
                counts[kind] -= 1
                to_remove -= 1
                removed_any = True
        if not removed_any:
            break
    counts.update(new_counts)
    # Lay the enemies out as FIGHTS spread evenly along the level (not scattered at random): small ones first,
    # bigger ones as you get closer to the boss. Every fight is a group that wakes up together.
    pool = []
    for kind, count in counts.items():
        pool.extend([kind] * count)
    random.shuffle(pool)
    total = len(pool)
    n_groups = max(3, int(round(total / clamp(3.5 + index * 0.7, 3.5, 8.0))))
    first_x, last_x = 950, arena_left - 320
    step = (last_x - first_x) / max(1, n_groups - 1)
    jitter = int(step * 0.15)
    centres = [int(clamp(first_x + step * g + random.randint(-jitter, jitter), 520, arena_left - 260)) for g in range(n_groups)]
    weights = [0.8 + 0.5 * g / max(1, n_groups - 1) for g in range(n_groups)]      # fights grow from small to ~1.6x bigger
    sizes = [max(2, int(round(total * w / sum(weights)))) for w in weights]
    while sum(sizes) > total:
        g = max(range(n_groups), key=lambda i: sizes[i])
        sizes[g] -= 1
    while sum(sizes) < total:
        sizes[-1] += 1
    groups = [[] for _ in range(n_groups)]
    big_first = sorted(range(n_groups), key=lambda g: -sizes[g])

    def place(kind, preferred):
        for g in preferred:                                           # first choice: obey the "nice mix" rules
            if len(groups[g]) < sizes[g] and not (kind in SUPPORT_KINDS and any(k in SUPPORT_KINDS for k in groups[g])) \
                    and not (kind == "gunship" and "gunship" in groups[g]):
                groups[g].append(kind)
                return
        for g in range(n_groups):                                     # otherwise anywhere with room
            if len(groups[g]) < sizes[g]:
                groups[g].append(kind)
                return

    for kind in [k for k in pool if k in SUPPORT_KINDS]:              # healers / shield drones go in the bigger fights
        place(kind, [g for g in big_first if sizes[g] >= 4] or big_first)
    for kind in [k for k in pool if k == "gunship"]:                  # gunships: at most one per fight, later in the level
        place(kind, list(reversed(range(n_groups))))
    for kind in [k for k in pool if k not in SUPPORT_KINDS and k != "gunship"]:
        place(kind, random.sample(range(n_groups), n_groups))
    for g, members in enumerate(groups):
        zone = 110 + 40 * len(members)
        for kind in members:
            sx = int(clamp(centres[g] + random.uniform(-zone / 2, zone / 2), 320, arena_left - 150))
            entry = {"type": kind, "x": sx, "group": g}
            if kind in ("walker", "shielded"):
                entry["range"] = random.randint(80, 140)
            if kind in FLYING_KINDS:
                entry["y"] = spawn_height(kind)
            spawns.append(entry)

    miniboss_variant = None
    if index >= 1:                                         # a mini-boss and two guards, between two of the fights
        miniboss_variant = MINIBOSS_VARIANTS[(index - 1) % len(MINIBOSS_VARIANTS)]
        k = int(0.5 * (n_groups - 1))
        target_x = int(clamp(centres[k] + step / 2, 700, arena_left - 420))
        others = [sp["x"] for sp in spawns]
        candidates = list(range(700, max(701, arena_left - 420), 20)) or [target_x]
        clear = [cx for cx in candidates if min(abs(cx - o) for o in others) >= 130]          # a spot that's well clear of every other fight,
        mx = min(clear, key=lambda cx: abs(cx - target_x)) if clear else max(candidates, key=lambda cx: min(abs(cx - o) for o in others))   # nearest the middle of the level
        spawns.append({"type": "miniboss", "variant": miniboss_variant, "x": mx, "group": n_groups,
                       **({"y": 150} if miniboss_variant == "warship" else {})})
        for off in (-90, 90):
            spawns.append({"type": "walker", "x": int(clamp(mx + off, 320, arena_left - 150)), "group": n_groups, "range": random.randint(80, 140)})

    index = full_index
    boss_hp = 150 + index * 95
    boss_attack_base = max(32, 85 - index * 13)

    if stage == FORTRESS_LEVEL:
        boss_type = "fortress"
    elif stage == MECH_LEVEL:
        boss_type = "titan"
    elif stage == OMEGA_STAGE:
        boss_type = "omega"
    elif stage == SKY_LEVEL:
        boss_type = "dragon"
    elif stage == SPACE_LEVEL:
        boss_type = "mothership"
    else:
        boss_type = STAGE_BOSSES[stage % len(STAGE_BOSSES)]          # (each world has its own boss)

    fire_spots = []
    x = 200
    while x < arena_left - 100 and stage != SPACE_LEVEL:    # (nothing burns in space: there's no air)
        fire_spots.append(x)
        x += random.randint(260, 420)

    mine_spots = []
    x = 320
    mine_chance = clamp(0.22 + index * 0.05, 0, 0.55)
    while x < arena_left - 180:
        if random.random() < mine_chance:
            mine_spots.append(x)
        x += random.randint(150, 260)

    ruins = []
    x = 100
    while x < width - 60:
        ruins.append({
            "x": x,
            "w": random.randint(50, 110),
            "h": random.randint(60, 180),
        })
        x += random.randint(180, 320)

    hazard_spots = []                                    # this level's THEME HAZARD (see Hazard): one kind per level, a mix in the last one
    level_hazard = HAZARD_BY_LEVEL[stage % len(HAZARD_BY_LEVEL)]
    x = random.randint(700, 900)
    while x < arena_left - 320 and len(hazard_spots) < 3 + index:
        kind = random.choice(HAZARD_KINDS) if level_hazard == "mixed" else level_hazard
        w = {"toxic": random.randint(130, 190), "ice": random.randint(240, 340), "belt": random.randint(260, 360),
             "lava": random.randint(110, 170), "wind": random.randint(460, 600)}.get(kind, HAZARD_SPAN.get(kind, 60))
        hazard_spots.append({"kind": kind, "x": x + (w // 2 if kind in ("debris", "vent", "laser") else 0), "w": w, "dir": random.choice([-1, 1])})
        x += w + random.randint(380, 620)

    return {
        "index": index,
        "stage": stage,
        "hazard_spots": hazard_spots,
        "hazard": level_hazard,
        "miniboss": miniboss_variant,
        "width": width,
        "platforms": platforms,
        "spawns": spawns,
        "arena_left": arena_left,
        "arena_width": arena_width,
        "boss_hp": boss_hp,
        "boss_attack_base": boss_attack_base,
        "fire_spots": fire_spots,
        "mine_spots": mine_spots,
        "ruins": ruins,
        "boss_type": boss_type,
        "difficulty_mult": difficulty_mult,
    }


# ---------------------------------------------------------------------------
# Bullets
# ---------------------------------------------------------------------------
BULLET_SOUND = {"fire": "flame", "meteor": "bomb_drop", "dropbomb": "bomb_drop", "emp": "emp", "homing": "spore", "groundwave": "boss_slam", "grenade": "shoot_grenade", "seeker": "shoot_missile"}
BULLET_GLOW = {"fire": 14, "meteor": 20, "charge": 30, "drone": 9, "normal": 11, "rapid": 10, "spread": 12, "laser": 18, "missile": 22, "railgun": 22, "grenade": 10, "homing": 15, "emp": 15, "annihilator": 28, "seeker": 16}


class Bullet:
    def __init__(self, x, y, dx, dy, damage, speed, color, owner, style="normal"):
        self.x = x
        self.y = y
        self.start_x = x
        self.start_y = y
        self.dx = dx
        self.dy = dy
        self.damage = damage
        self.speed = speed
        self.color = color
        self.owner = owner  # "player" or "enemy"
        self.style = style
        self.radius = 5
        self.alive = True
        self.hit_ids = set()
        self.pierce_left = 4 if style == "laser" else 1
        self.splash_radius = 55 if style in ("missile", "grenade") else 0
        self.splash_damage = damage * 0.6 if style in ("missile", "grenade") else 0
        self.max_range = BULLET_MAX_RANGE.get(style)
        self.vx = dx * speed
        self.vy = dy * speed
        self.life = 240 if style == "homing" else 300 if style == "seeker" else None      # homing spores fizzle out after 4 seconds
        self.trail = []
        self.tip_blast = False      # Explosive Tips: bursts when it hits something
        self.assist = False         # Homing Rounds: curves toward the nearest enemy
        self.shooter = None         # the player who fired it (for Life Leech)
        if owner == "enemy":                                  # enemy shots make their own noise (each kind sounds different)
            play_sound(BULLET_SOUND.get(style, "enemy_shoot"), x)

    def update(self, level_width):
        self.trail.append((self.x, self.y))
        if len(self.trail) > 3:
            self.trail.pop(0)
        if self.assist and self.owner == "player":                # Homing Rounds: a gentle curve toward the nearest awake enemy
            t = nearest_awake_target(self.x, self.y, 420, self.hit_ids)
            if t is not None:
                want = math.atan2((t.y - t.height // 2) - self.y, t.x - self.x)
                have = math.atan2(self.dy, self.dx)
                have += clamp(angle_diff(want, have), -0.07, 0.07)
                self.dx, self.dy = math.cos(have), math.sin(have)
        if self.style in ("homing", "seeker"):
            # steer a little toward the nearest player every frame
            self.life -= 1
            if self.life <= 0:
                self.alive = False
                if self.style == "seeker":
                    explosions.append(Explosion(self.x, self.y, scale=0.5))
            target = nearest_target(self.x, self.y, players)
            want = math.atan2((target.y - 25) - self.y, target.x - self.x)
            have = math.atan2(self.dy, self.dx)
            turn = BOSS_SEEKER_TURN if self.style == "seeker" else 0.05
            have += clamp(angle_diff(want, have), -turn, turn)
            self.dx, self.dy = math.cos(have), math.sin(have)
        if self.style in ("dropbomb", "meteor"):
            # a bomb dropped by a drone (or the dragon's METEOR): falls, and blows up when it reaches the ground
            self.vy += 0.22
            self.x += self.vx
            self.y += self.vy
            if self.y >= GROUND_Y - 6:
                self.alive = False
                explosions.append(Explosion(self.x, GROUND_Y - 10, scale=0.8))
                for p in players:
                    if p.state == "normal" and distance(self.x, GROUND_Y - 10, p.x, p.y - p.height // 2) < 62:
                        p.take_hit(18)
        elif self.style == "grenade":
            self.vy += 0.35
            self.x += self.vx
            self.y += self.vy
            if self.y >= GROUND_Y:
                self.alive = False
        else:
            self.x += self.dx * self.speed
            self.y += self.dy * self.speed

        if not (-50 <= self.x <= level_width + 50 and -50 <= self.y <= SCREEN_HEIGHT + 50):
            self.alive = False
        elif self.max_range is not None and distance(self.start_x, self.start_y, self.x, self.y) >= self.max_range:
            self.alive = False

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def draw(self, surface, cam_x):
        sx, sy = int(self.x - cam_x), int(self.y)
        glow_r = BULLET_GLOW.get(self.style, 0)
        if glow_r:
            if self.style in ("normal", "spread", "missile", "homing", "emp"):
                for i, (tx, ty) in enumerate(self.trail):
                    draw_glow(surface, tx - cam_x, ty, 6 + i, self.color, 0.35 + 0.15 * i)
            draw_glow(surface, sx, sy, glow_r, self.color, 0.85)
        if self.style == "groundwave":
            # a low wave of fire sliding along the floor - JUMP over it!
            for i in range(-2, 3):
                h = 22 + int(8 * math.sin(self.x * 0.15 + i))
                px = sx + i * 7
                pygame.draw.polygon(surface, (255, 170, 60), [(px - 6, GROUND_Y), (px + 6, GROUND_Y), (px, GROUND_Y - h)])
                pygame.draw.polygon(surface, (255, 230, 150), [(px - 3, GROUND_Y), (px + 3, GROUND_Y), (px, GROUND_Y - h + 8)])
        elif self.style == "charge":
            r = self.radius + int(2 * math.sin(frame_counter * 0.5))
            pygame.draw.circle(surface, self.color, (sx, sy), r)
            pygame.draw.circle(surface, lighten(self.color, 0.6), (sx, sy), max(2, r - 4))
            pygame.draw.circle(surface, WHITE, (sx, sy), max(2, r // 3))
        elif self.style == "seeker":                                  # a little red missile with a flame out the back
            bx, by = sx - self.dx * 16, sy - self.dy * 16
            pygame.draw.line(surface, (200, 200, 210), (int(bx), int(by)), (sx, sy), 6)
            pygame.draw.circle(surface, self.color, (sx, sy), 4)
            fl = 6 + (frame_counter % 4) * 2
            pygame.draw.line(surface, (255, 200, 80), (int(bx), int(by)), (int(bx - self.dx * fl), int(by - self.dy * fl)), 4)
        elif self.style == "homing":
            pygame.draw.circle(surface, self.color, (sx, sy), 8)
            pygame.draw.circle(surface, (215, 255, 190), (sx, sy), 3)
            pygame.draw.circle(surface, (90, 150, 50), (sx, sy), 8, 2)
        elif self.style in ("fire", "meteor"):                       # the mech dragon's flame and meteors: a ball of fire
            r = 6 if self.style == "fire" else 9
            pygame.draw.circle(surface, self.color, (sx, sy), r)
            pygame.draw.circle(surface, (255, 235, 160), (sx, sy), max(2, r // 2))
        elif self.style == "dropbomb":
            pygame.draw.circle(surface, (40, 40, 46), (sx, sy), 7)
            pygame.draw.circle(surface, (255, 140, 40), (sx, sy - 7), 2)
            pygame.draw.circle(surface, (90, 90, 100), (sx - 2, sy - 2), 2)
        elif self.style == "emp":
            pygame.draw.circle(surface, (60, 150, 190), (sx, sy), 9)
            pygame.draw.circle(surface, (150, 245, 255), (sx, sy), 5)
            pygame.draw.circle(surface, WHITE, (sx, sy), 2)
            pygame.draw.circle(surface, (150, 245, 255), (sx, sy), 12, 1)
        elif self.style == "rapid":
            for i in range(5):
                a = (math.tau / 5) * i
                dot_x = sx + math.cos(a) * 6
                dot_y = sy + math.sin(a) * 6
                pygame.draw.circle(surface, self.color, (int(dot_x), int(dot_y)), 2)
            pygame.draw.circle(surface, self.color, (sx, sy), 2)
        elif self.style == "spread":
            perp_x, perp_y = -self.dy, self.dx
            pygame.draw.circle(surface, self.color, (sx, sy), 5)
            pygame.draw.circle(surface, self.color, (int(sx + perp_x * 6), int(sy + perp_y * 6)), 3)
            pygame.draw.circle(surface, self.color, (int(sx - perp_x * 6), int(sy - perp_y * 6)), 3)
        elif self.style == "laser":
            end_x = sx - self.dx * 18
            end_y = sy - self.dy * 18
            pygame.draw.line(surface, self.color, (sx, sy), (end_x, end_y), 4)
            pygame.draw.circle(surface, WHITE, (sx, sy), 3)
        elif self.style == "missile":
            pygame.draw.circle(surface, self.color, (sx, sy), 7)
            trail_x = sx - self.dx * 12
            trail_y = sy - self.dy * 12
            pygame.draw.circle(surface, (255, 180, 90), (int(trail_x), int(trail_y)), 4)
        elif self.style == "railgun":
            end_x = sx - self.dx * 26
            end_y = sy - self.dy * 26
            pygame.draw.line(surface, self.color, (sx, sy), (end_x, end_y), 6)
            perp_x, perp_y = -self.dy, self.dx
            mid_x, mid_y = (sx + end_x) / 2, (sy + end_y) / 2
            pygame.draw.line(surface, WHITE, (mid_x - perp_x * 5, mid_y - perp_y * 5), (mid_x + perp_x * 5, mid_y + perp_y * 5), 2)
            pygame.draw.circle(surface, WHITE, (sx, sy), 4)
        elif self.style == "grenade":
            pygame.draw.circle(surface, self.color, (sx, sy), 6)
            pygame.draw.circle(surface, (60, 40, 20), (sx, sy - 5), 2)
        elif self.style == "annihilator":
            end_x, end_y = sx - self.dx * 40, sy - self.dy * 40
            pygame.draw.line(surface, self.color, (sx, sy), (end_x, end_y), 9)
            pygame.draw.line(surface, WHITE, (sx, sy), (end_x, end_y), 3)
            pygame.draw.circle(surface, WHITE, (sx, sy), 6)
            pygame.draw.circle(surface, self.color, (sx, sy), 9, 2)
        else:
            pygame.draw.circle(surface, self.color, (sx, sy), self.radius)


# ---------------------------------------------------------------------------
# Flame particles (purely visual)
# ---------------------------------------------------------------------------
class SmokeParticle:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = random.uniform(-0.2, 0.2)
        self.vy = random.uniform(-0.7, -0.35)
        self.radius = random.randint(9, 18)
        self.max_life = random.randint(100, 160)
        self.life = self.max_life

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.life -= 1

    def draw(self, surface, cam_x):
        if self.life <= 0:
            return
        alpha = int(85 * (self.life / self.max_life))
        s = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, (60, 58, 60, alpha), (self.radius, self.radius), self.radius)
        surface.blit(s, (int(self.x - cam_x - self.radius), int(self.y - self.radius)))


class FlameParticle:
    def __init__(self, x, y, dx, dy):
        self.x = x
        self.y = y
        self.dx = dx
        self.dy = dy
        self.life = 22
        self.color = random.choice(FLAME_COLORS)

    def update(self):
        self.x += self.dx * 6
        self.y += self.dy * 6
        self.life -= 1

    def draw(self, surface, cam_x):
        if self.life > 0:
            radius = max(2, int(self.life * 0.5))
            draw_glow(surface, self.x - cam_x, self.y, radius * 2 + 6, self.color, 0.55)
            pygame.draw.circle(surface, self.color, (int(self.x - cam_x), int(self.y)), radius)


# ---------------------------------------------------------------------------
# Explosion effects (purely visual)
# ---------------------------------------------------------------------------
class Explosion:
    def __init__(self, x, y, scale=1.0):
        self.x = x
        self.y = y
        self.scale = scale
        self.timer = 22
        fx_explosion(x, y, scale)

    def update(self):
        self.timer -= 1

    def draw(self, surface, cam_x):
        if self.timer <= 0:
            return
        progress = 1 - (self.timer / 22)
        sx, sy = self.x - cam_x, self.y
        r = int((18 + progress * 64) * self.scale)
        fade = max(0.0, 1.0 - progress * 0.95)
        draw_glow(surface, sx, sy, int(r * 1.9), (255, 140, 40), 1.0 * fade)       # the fireball
        draw_glow(surface, sx, sy, int(r * 1.0), (255, 235, 170), 1.0 * fade)      # its white-hot middle
        ring_r = int(r * 1.15)                                                      # the shockwave
        ring = pygame.Surface((ring_r * 2 + 6, ring_r * 2 + 6))
        c = int(210 * fade)
        pygame.draw.circle(ring, (c, int(c * 0.82), int(c * 0.55)), (ring_r + 3, ring_r + 3), ring_r, max(1, int(5 * (1 - progress))))
        surface.blit(ring, (int(sx - ring_r - 3), int(sy - ring_r - 3)), special_flags=pygame.BLEND_RGBA_ADD)


def apply_weapon_mods(b, owner):
    """Fit a bullet with its owner's weapon mods. Both the player's own shots and their DRONE's shots go through here,
    so the drone fires with whatever mods you have equipped (Life Leech heals you when the drone makes a kill)."""
    b.shooter = owner
    if b.style in SPLASH_STYLES:
        return
    if "pierce" in owner.mods:
        b.pierce_left += 2
    if "blast" in owner.mods:
        b.tip_blast = True
    if "homing" in owner.mods and b.style not in ("laser", "railgun"):
        b.assist = True
    combo = mod_combo(owner)
    if combo == "SEEKER LANCE":
        b.pierce_left += 2
    elif combo == "HUNTER":
        b.vx *= 1.25
        b.vy *= 1.25
        b.speed *= 1.25


class Drone:
    """A small flying helper. It hovers up behind its owner and shoots the nearest awake enemy that is close enough."""

    def __init__(self, owner):
        self.owner = owner
        self.x = owner.x - 30
        self.y = owner.y - 90
        self.cooldown = 30
        self.phase = random.uniform(0, math.tau)
        self.aim = (1.0, 0.0)

    def find_target(self, reach):
        best, best_d = None, reach
        if GAME_MODE == "vs":                                       # VS: a drone shoots the nearest other fighter
            for q in players:
                if q is not self.owner and q.state == "normal":
                    d = distance(self.x, self.y, q.x, q.y - q.height // 2)
                    if d < best_d:
                        best, best_d = q, d
            return best
        for e in enemies:
            if e.alive and e.awake and -20 < e.x - cam_x < SCREEN_WIDTH + 20:
                d = distance(self.x, self.y, e.x, e.y - e.height // 2)
                if d < best_d:
                    best, best_d = e, d
        if boss is not None and boss.alive and distance(self.x, self.y, boss.x, boss.y - boss.height // 2) < best_d:
            best = boss
        return best

    def update(self):
        o = self.owner
        tx = o.x - o.facing * 34
        ty = o.y - o.height - 22 + math.sin(frame_counter / 18 + self.phase) * 6
        self.x += (tx - self.x) * 0.12
        self.y += (ty - self.y) * 0.12
        if self.cooldown > 0:
            self.cooldown -= 1
        level = drone_level(o)
        if o.state != "normal" or level <= 0:
            return
        st = DRONE_STATS[level]
        target = self.find_target(st["range"]) if self.cooldown <= 0 else None
        if target is not None:
            dx, dy = target.x - self.x, (target.y - target.height // 2) - self.y
            d = math.hypot(dx, dy) or 1.0
            self.aim = (dx / d, dy / d)
            weapon = o.drone_weapon if o.drone_weapon in DRONE_WEAPONS else None
            if weapon is None:                                           # its own basic shot
                shots = [Bullet(self.x, self.y, dx / d, dy / d, st["damage"] * damage_mult(), 14, DRONE_COLOR, "player", style="drone")]
                play_sound("drone_shot", self.x)
                self.cooldown = st["cooldown"]
            else:                                                        # a real gun, at a fraction of the damage and a slower rate
                ws = WEAPON_STATS[weapon]
                ux, uy = dx / d, dy / d
                if weapon == "grenade":                                  # grenades are lobbed: aim a little high
                    uy -= 0.35
                    n = math.hypot(ux, uy) or 1.0
                    ux, uy = ux / n, uy / n
                angle = math.atan2(uy, ux)
                dmg = ws["damage"] * DRONE_WEAPON_DAMAGE[level] * damage_mult()
                shots = [Bullet(self.x, self.y, math.cos(angle + off), math.sin(angle + off), dmg, ws["speed"], ws["color"], "player", style=weapon)
                         for off in ((-0.28, 0, 0.28) if weapon == "spread" else (0,))]
                play_sound("shoot_" + weapon, self.x, 0.5)
                self.cooldown = max(DRONE_MIN_COOLDOWN, round(ws["cooldown"] * DRONE_WEAPON_COOLDOWN[level]))
            for shot in shots:
                apply_weapon_mods(shot, o)                               # it shoots with your mods
                bullets.append(shot)

    def draw(self, surface, cam_x):
        sx, sy = int(self.x - cam_x), int(self.y)
        level = drone_level(self.owner)
        draw_glow(surface, sx, sy, 20 + 4 * level, DRONE_COLOR, 0.45)
        flick = (frame_counter // 2) % 2
        for side in (-1, 1):                                              # the little spinning rotors
            rx = sx + side * 11
            pygame.draw.line(surface, (200, 230, 240), (rx - 5 + flick * 2, sy - 7), (rx + 5 - flick * 2, sy - 7), 2)
            pygame.draw.line(surface, (90, 100, 120), (sx + side * 4, sy - 2), (rx, sy - 6), 2)
        gun = self.owner.drone_weapon
        tint = WEAPON_STATS[gun]["color"] if gun in DRONE_WEAPONS else DRONE_COLOR
        pygame.draw.circle(surface, (40, 54, 66), (sx, sy), 9)
        pygame.draw.circle(surface, tint, (sx, sy), 7)
        if gun in DRONE_WEAPONS:                                           # a ring in the gun's colour when it's armed
            pygame.draw.circle(surface, tint, (sx, sy), 12, 2)
        pygame.draw.circle(surface, (230, 255, 250), (sx + int(self.aim[0] * 3), sy + int(self.aim[1] * 3)), 3)
        for i, m in enumerate(self.owner.mods):                           # a coloured dot for each mod it carries
            pygame.draw.circle(surface, MOD_INFO[m]["color"], (sx - (len(self.owner.mods) - 1) * 4 + i * 8, sy - 16), 3)
        for i in range(level):                                            # one pip per level
            pygame.draw.circle(surface, WHITE, (sx - (level - 1) * 3 + i * 6, sy + 13), 2)


def update_drones():
    """Once a frame: make a drone for everyone who has one, and move / fire them."""
    for pl in players:
        if drone_level(pl) > 0 and pl.state != "dead":
            if pl.drone is None:
                pl.drone = Drone(pl)
            pl.drone.update()
        else:
            pl.drone = None


def heal_zone_targets(zone):
    """Who a heal zone heals: every living player (in VS: only the medic who dropped it, everyone else is an enemy)."""
    if GAME_MODE == "vs":
        return [zone[3]] if zone[3] in players else []
    return players


def update_heal_zones():
    """Once a frame: heal the players standing in a MEDIC's heal zone, and run its timer down."""
    global medic_healed
    info = ABILITY_INFO["heal"]
    for zone in heal_zones:
        zone[2] -= 1
        for pl in heal_zone_targets(zone):
            if pl.state == "normal" and pl.hp < max_hp() and abs(pl.x - zone[0]) < info["radius"] and abs(pl.y - zone[1]) < info["radius"]:
                before = pl.hp
                pl.hp = min(max_hp(), pl.hp + info["per_frame"])
                medic_healed += pl.hp - before
                if medic_healed >= 200:
                    earn("medic")
                if frame_counter % 12 == 0:
                    spawn_sparks(pl.x, pl.y - pl.height // 2, info["color"], 2, 1.5, 20, 2, -0.05)
    heal_zones[:] = [z for z in heal_zones if z[2] > 0]


def draw_heal_zones(surface, cam_x):
    info = ABILITY_INFO["heal"]
    col = info["color"]
    for x, y, left, owner in heal_zones:
        sx = int(x - cam_x)
        if not -150 < sx < SCREEN_WIDTH + 150:
            continue
        fade = min(1.0, left / 30)
        pulse = 0.85 + 0.15 * math.sin(frame_counter * 0.15)
        r = int(info["radius"] * pulse)
        draw_glow(surface, sx, int(y) - 20, r, col, 0.22 * fade)
        sf = pygame.Surface((r * 2 + 8, r // 2 + 8), pygame.SRCALPHA)               # a flat glowing ring on the ground
        pygame.draw.ellipse(sf, col + (int(70 * fade),), (4, 4, r * 2, r // 2))
        pygame.draw.ellipse(sf, col + (int(220 * fade),), (4, 4, r * 2, r // 2), 3)
        surface.blit(sf, (sx - r - 4, int(y) - r // 4 - 4))
        cy = int(y) - 96 - int(6 * math.sin(frame_counter * 0.1))                  # a floating cross above it (above a fighter's head)
        pygame.draw.rect(surface, col, (sx - 4, cy - 12, 8, 24), border_radius=2)
        pygame.draw.rect(surface, col, (sx - 12, cy - 4, 24, 8), border_radius=2)


def draw_ability_rings(surface, cam_x):
    """The expanding ring of a PULSE (and the MEDIC's heal zones)."""
    draw_heal_zones(surface, cam_x)
    draw_secret_wall(surface, cam_x)
    draw_mech_parked(surface, cam_x)
    for ring in ability_rings[:]:
        age = frame_counter - ring[2]
        if age >= 20 or age < 0:
            ability_rings.remove(ring)
            continue
        progress = age / 20
        r = max(4, int(ring[3] * (0.15 + 0.85 * progress)))
        fade = 1.0 - progress
        draw_glow(surface, int(ring[0] - cam_x), int(ring[1]), int(r * 1.15), ring[4], 0.5 * fade)
        sf = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
        pygame.draw.circle(sf, tuple(ring[4]) + (int(230 * fade),), (r + 4, r + 4), r, max(2, int(7 * fade)))
        surface.blit(sf, (int(ring[0] - cam_x) - r - 4, int(ring[1]) - r - 4))


def apply_splash(x, y, radius, damage, enemies, boss, exclude_id):
    for enemy in enemies:
        if enemy.alive and id(enemy) != exclude_id and distance(x, y, enemy.x, enemy.y) < radius:
            enemy.take_damage(damage)
    if boss is not None and boss.alive and id(boss) != exclude_id and distance(x, y, boss.x, boss.y) < radius:
        boss.take_damage(damage)
    if GAME_MODE == "vs":
        vs_splash(x, y, radius, damage)


# ---------------------------------------------------------------------------
# Land mines - buried ground hazards that can be triggered by footsteps
# (players or enemies alike) or shot from a distance to clear a safe path.
# ---------------------------------------------------------------------------
# ---------------------------------------------------------------------------
# THEME HAZARDS: every level has its own danger built into the ground, and the last level mixes them all.
#   EMBER RUINS: fire vents (they glow, then erupt)        DUSK HIGHWAY: falling wreckage (a shadow shows where it lands)
#   TOXIC MARSH: toxic pools (slow you down and hurt)      FROZEN WASTES: ice (you slide, it's hard to stop)
#   CRIMSON FOUNDRY: conveyor belts (they carry you)       NEON NIGHT: laser gates (they flicker, then fire)
#   FORTRESS CORE: all of them, mixed together
# ---------------------------------------------------------------------------
HAZARD_KINDS = ("vent", "debris", "toxic", "ice", "belt", "laser", "lava", "wind")
HAZARD_BY_LEVEL = ["vent", "debris", "toxic", "ice", "belt", "laser", "wind", "debris", "mixed", "lava"]      # (SKY FORTRESS: wind; DEEP SPACE: meteors; the last level: lava)
HAZARD_NAMES = {"vent": "FIRE VENTS", "debris": "FALLING WRECKAGE", "toxic": "TOXIC POOLS", "ice": "SLIPPERY ICE", "belt": "CONVEYOR BELTS", "laser": "LASER GATES",
                "lava": "LAVA PITS", "wind": "WIND GUSTS", "mixed": "EVERYTHING AT ONCE"}
HAZARD_SPAN = {"vent": 80, "debris": 520, "laser": 40}        # how much room one takes up (pools, ice, belts, lava and wind use their own width)
HAZARD_DAMAGE = {"vent": 14, "debris": 18, "toxic": 4, "laser": 20, "lava": 12}
GROUND_HAZARDS = ("toxic", "ice", "belt", "lava", "wind")       # these stretch from their x to x + w (the others are centred on x)
LAVA_BOUNCE = -9.5            # touching lava burns you and throws you back up
WIND_CYCLE, WIND_WARN_AT, WIND_ON_AT = 320, 150, 195          # calm until 150, a breeze until 195, a full gust until 320
WIND_PUSH_AIR, WIND_PUSH_GROUND = 6.5, 4.4                    # how hard a gust shoves you (in the air / on the ground). You run at 5:
                                                              # on the ground you can only just crawl against a gust, and in the air it blows you backwards.
WIND_PUSH_MECH = 0.4                                          # a mech is heavy: it only feels this much of the push
WIND_BREEZE = 0.35                                            # the warning breeze before the gust is this much of the full push
# MOVING PLATFORMS: from level 3 on, a few of a CAMPAIGN level's platforms slide side to side or ride up and down (they carry you along).
movers = []                   # this level's moving platforms: {"rect", "axis" ("x" or "y"), "base", "range", "speed", "t"}


FROZEN_PUSH = 0.06            # FROZEN WASTES: how quickly the keys change your speed (smaller = more slippery)


def frozen_level():
    """Is this the ice level (FROZEN WASTES in the CAMPAIGN)? There, the whole level is frictionless: ground, platforms and air."""
    return (GAME_MODE == "campaign" and special_run is None and game_state == "playing"          # (not in the prize room)
            and isinstance(current_level, dict) and current_level.get("hazard") == "ice")


def place_movers():
    """Pick a few of this level's platforms to move (never the one with the secret wall, and not SKY FORTRESS's high row)."""
    movers.clear()
    if GAME_MODE != "campaign" or special_run is not None or level_index < 2 or MIRROR_MODE:
        return
    wall_x = secret_wall["x"] if secret_wall else None
    plats = [p for p in current_level["platforms"] if p.y >= 290 and 600 < p.x < current_level["arena_left"] - 500
             and not (wall_x is not None and p.left <= wall_x <= p.right)]
    random.shuffle(plats)
    for p in plats[:2 + level_index // 2]:
        axis = random.choice(["x", "y"])
        if axis == "y":
            p.y = min(p.y, 385)                              # (so it never sinks too close to the ground)
        movers.append({"rect": p, "axis": axis, "base": p.x if axis == "x" else p.y, "range": 55 if axis == "x" else 45,
                       "speed": random.uniform(0.018, 0.03), "t": random.uniform(0, 6.28)})


def update_movers():
    for m in movers:
        r = m["rect"]
        m["t"] += m["speed"]
        new = int(round(m["base"] + math.sin(m["t"]) * m["range"]))
        dx, dy = (new - r.x, 0) if m["axis"] == "x" else (0, new - r.y)
        if not dx and not dy:
            continue
        for pl in players:                                   # anyone standing on it rides along
            if pl.state in ("normal", "downed") and pl.on_ground and abs(pl.y - r.top) < 1.5 and r.left - pl.width // 2 < pl.x < r.right + pl.width // 2:
                pl.x += dx
                pl.y += dy
        if secret_wall is not None and not secret_wall["broken"] and r.left <= secret_wall["x"] <= r.right and abs(secret_wall["y"] - r.top) < 2:
            secret_wall["x"] += dx
            secret_wall["y"] += dy
        r.x += dx
        r.y += dy


def draw_movers(surface, cam_x):
    for m in movers:
        r = m["rect"]
        sx = r.x - int(cam_x)
        if -200 < sx < SCREEN_WIDTH + 40:                     # yellow lights on its underside show that this one moves
            for i in range(3):
                on = (frame_counter // 12 + i) % 3 == 0
                pygame.draw.circle(surface, (255, 220, 90) if on else (120, 96, 30), (sx + r.width // 2 + (i - 1) * 22, r.bottom + 4), 3)
VENT_CYCLE, VENT_WARN_AT, VENT_BURST_AT = 330, 240, 285       # idle until frame 240 of the cycle, glow until 285, erupt until 330
LASER_CYCLE, LASER_WARN_AT, LASER_ON_AT = 260, 110, 150       # off until 110, flickers until 150, fires until 260
BELT_PUSH = 2.2
hazards = []


class Hazard:
    def __init__(self, spec):
        self.kind = spec["kind"]
        self.x = spec["x"]
        self.w = spec["w"]
        self.dir = spec.get("dir", 1)
        self.t = random.randint(0, 200)
        self.hit = set()                       # who this eruption / beam has already hurt
        self.shadows = []                      # wreckage on its way down: [where it lands, frames until it lands]
        self.next_drop = random.randint(30, 90)
        if self.kind in GROUND_HAZARDS:
            self.left, self.right = self.x, self.x + self.w
        else:
            self.left, self.right = self.x - self.w // 2, self.x + self.w // 2

    def phase(self):
        """'idle', 'warn' or 'on' for the vents, laser gates and wind."""
        if self.kind == "wind":
            c = self.t % WIND_CYCLE
            return "on" if c >= WIND_ON_AT else "warn" if c >= WIND_WARN_AT else "idle"
        if self.kind == "vent":
            c = self.t % VENT_CYCLE
            return "on" if c >= VENT_BURST_AT else "warn" if c >= VENT_WARN_AT else "idle"
        c = self.t % LASER_CYCLE
        return "on" if c >= LASER_ON_AT else "warn" if c >= LASER_WARN_AT else "idle"

    def danger_rect(self):
        if self.kind == "vent" and self.phase() == "on":
            return pygame.Rect(self.x - 22, GROUND_Y - 150, 44, 150)
        if self.kind == "laser" and self.phase() == "on":
            return pygame.Rect(self.x - 9, 0, 18, GROUND_Y)
        return None

    def update(self, players):
        if not any(pl.state != "dead" and abs(pl.x - (self.left + self.right) / 2) < 900 for pl in players):
            return                                                       # (far away: asleep, nothing to calculate)
        self.t += 1
        k = self.kind
        if k in ("vent", "laser"):
            cycle, warn_at, on_at = (VENT_CYCLE, VENT_WARN_AT, VENT_BURST_AT) if k == "vent" else (LASER_CYCLE, LASER_WARN_AT, LASER_ON_AT)
            c = self.t % cycle
            if c == warn_at:
                play_sound("hazard_warn", self.x)
            if c == on_at:
                play_sound("hazard_burst" if k == "vent" else "hazard_zap", self.x)
                add_shake(2)
                self.hit.clear()
            if k == "vent":
                if warn_at <= c < on_at and c % 5 == 0:
                    spawn_sparks(self.x, GROUND_Y - 4, (255, 170, 80), 1, 2, 14, 2, -0.05)
                if c >= on_at and c % 3 == 0:
                    spawn_sparks(self.x + random.uniform(-14, 14), GROUND_Y - random.uniform(10, 130), (255, 150, 40), 2, 2.5, 14, 2, -0.05)
            rect = self.danger_rect()
            if rect is not None:
                for pl in players:
                    if pl.state == "normal" and id(pl) not in self.hit and pl.get_rect().colliderect(rect):
                        self.hit.add(id(pl))
                        pl.take_hit(HAZARD_DAMAGE[k])
        elif k == "debris":
            self.next_drop -= 1
            if self.next_drop <= 0 and len(self.shadows) < 2:
                targets = [pl for pl in players if pl.state == "normal" and self.left <= pl.x <= self.right]
                if targets:
                    tp = random.choice(targets)
                    self.shadows.append([clamp(tp.x + random.uniform(-110, 110), self.left, self.right), 55])
                    self.next_drop = random.randint(80, 140)
                    play_sound("hazard_warn", tp.x)
            for sh in self.shadows[:]:
                sh[1] -= 1
                if sh[1] <= 0:
                    self.shadows.remove(sh)
                    self.land(sh[0], players)
        elif k == "toxic":
            for pl in players:
                if pl.state == "normal" and self.left <= pl.x <= self.right and pl.y >= GROUND_Y - 8:
                    pl.slow_timer = 4
                    if self.t % 24 == 0:
                        pl.take_hit(HAZARD_DAMAGE["toxic"], quiet=True)
            if self.t % 20 == 0:
                spawn_sparks(random.uniform(self.left, self.right), GROUND_Y - 4, (120, 255, 120), 1, 1.5, 22, 2, -0.04)
        elif k == "lava":
            for pl in players:
                if pl.state == "normal" and self.left <= pl.x <= self.right and pl.y >= GROUND_Y - 6:
                    pl.take_hit(HAZARD_DAMAGE["lava"])
                    pl.y, pl.vy, pl.on_ground = GROUND_Y - 8, LAVA_BOUNCE, False          # it throws you back up
                    spawn_sparks(pl.x, GROUND_Y - 6, (255, 150, 40), 8, 4, 18, 2, 0.1)
                    play_sound("hazard_burst", pl.x)
            if self.t % 14 == 0:
                spawn_sparks(random.uniform(self.left, self.right), GROUND_Y - 4, (255, 170, 60), 1, 2.0, 22, 2, -0.05)
        elif k == "wind":
            c = self.t % WIND_CYCLE
            if c == WIND_WARN_AT:
                play_sound("hazard_warn", (self.left + self.right) / 2)
            if c >= WIND_WARN_AT:
                power = 1.0 if c >= WIND_ON_AT else WIND_BREEZE
                for pl in players:
                    if pl.state == "normal" and self.left <= pl.x <= self.right:
                        heavy = WIND_PUSH_MECH if pl.mech is not None else 1.0                              # (a mech is heavy, but not too heavy)
                        pl.x += self.dir * power * heavy * (WIND_PUSH_GROUND if pl.on_ground else WIND_PUSH_AIR)
        elif k == "ice":
            for pl in players:
                if pl.state == "normal" and self.left <= pl.x <= self.right and pl.y >= GROUND_Y - 8:
                    pl.on_ice = True
        elif k == "belt":
            for pl in players:
                if pl.state == "normal" and self.left <= pl.x <= self.right and pl.y >= GROUND_Y - 8:
                    pl.x += BELT_PUSH * self.dir

    def land(self, tx, players):
        play_sound("hazard_crash", tx)
        add_shake(4)
        explosions.append(Explosion(tx, GROUND_Y - 12, scale=0.55))
        spawn_sparks(tx, GROUND_Y - 10, (160, 150, 140), 14, 5, 26, 3, 0.2)
        for pl in players:
            if pl.state == "normal" and abs(pl.x - tx) < 42 and pl.y > GROUND_Y - 110:
                pl.take_hit(HAZARD_DAMAGE["debris"])

    def draw(self, surface, cam_x, th):
        k = self.kind
        sx0, sx1 = int(self.left - cam_x), int(self.right - cam_x)
        gy = GROUND_Y
        if k == "vent":
            sx, ph = int(self.x - cam_x), self.phase()
            pygame.draw.rect(surface, (30, 24, 24), (sx - 26, gy - 5, 52, 9), border_radius=3)
            pygame.draw.rect(surface, (255, 120, 50) if ph != "idle" else (90, 50, 40), (sx - 18, gy - 4, 36, 4))
            if ph == "warn":
                draw_glow(surface, sx, gy - 6, 30 + 6 * math.sin(self.t / 3), (255, 100, 40), 0.65)
            elif ph == "on":
                flick = 0.6 + 0.4 * math.sin(self.t * 0.9)
                for i, col in enumerate(th["fire"]):
                    h, w = int((150 - i * 36) * flick), 44 - i * 14
                    pygame.draw.ellipse(surface, col, (sx - w // 2, gy - h, w, h))
                draw_glow(surface, sx, gy - 70, 70, (255, 140, 50), 0.6)
        elif k == "debris":
            for tx, left in self.shadows:
                sx = int(tx - cam_x)
                r = int(8 + 30 * (1 - left / 55))
                pygame.draw.ellipse(surface, (10, 8, 12), (sx - r, gy - 4, r * 2, 9))
                pygame.draw.ellipse(surface, (255, 80, 60), (sx - r, gy - 4, r * 2, 9), 1)
                if left < 20:                                            # the wreckage itself, falling fast at the end
                    fy = int(gy - 520 * (left / 20) ** 2)
                    pygame.draw.polygon(surface, (96, 88, 84), [(sx - 16, fy - 14), (sx + 18, fy - 8), (sx + 12, fy + 12), (sx - 14, fy + 10)])
                    pygame.draw.polygon(surface, (160, 150, 140), [(sx - 16, fy - 14), (sx + 18, fy - 8), (sx + 12, fy + 12), (sx - 14, fy + 10)], 2)
        elif k == "toxic":
            w = sx1 - sx0
            pygame.draw.rect(surface, (30, 70, 40), (sx0, gy - 10, w, 17), border_radius=7)
            pygame.draw.rect(surface, (90, 230, 100), (sx0 + 3, gy - 9, w - 6, 10), border_radius=5)
            for i in range(4):                                           # bubbles
                bx = sx0 + int((i * 0.27 + (self.t % 120) / 480) % 1 * w)
                pygame.draw.circle(surface, (170, 255, 170), (bx, gy - 6 - int(3 * math.sin(self.t / 9 + i))), 3)
            draw_glow(surface, (sx0 + sx1) // 2, gy - 4, w // 2 + 10, (90, 255, 110), 0.28)
        elif k == "lava":
            w = sx1 - sx0
            pygame.draw.rect(surface, (70, 20, 10), (sx0, gy - 10, w, 17), border_radius=7)
            pygame.draw.rect(surface, (255, 110, 30), (sx0 + 3, gy - 9, w - 6, 11), border_radius=5)
            for i in range(5):                                           # bright ripples
                bx = sx0 + 6 + int((i * 0.21 + (self.t % 200) / 800) % 1 * (w - 12))
                pygame.draw.ellipse(surface, (255, 230, 120), (bx - 6, gy - 7 - int(2 * math.sin(self.t / 7 + i * 2)), 12, 4))
            draw_glow(surface, (sx0 + sx1) // 2, gy - 6, w // 2 + 16, (255, 120, 40), 0.4)
        elif k == "wind":
            ph = self.phase()
            for post in (sx0, sx1):                                      # a pole with a flag at each end of the windy stretch
                pygame.draw.line(surface, (150, 156, 170), (post, gy), (post, gy - 46), 2)
                lean = 0 if ph == "idle" else (14 if ph == "on" else 6)
                pygame.draw.polygon(surface, (255, 120, 90) if ph == "on" else (200, 200, 210),
                                    [(post, gy - 46), (post + self.dir * (6 + lean), gy - 42 + (14 - lean) // 2), (post, gy - 34)])
            if ph != "idle":
                n, speed = (14, 9) if ph == "on" else (5, 4)
                w = max(1, sx1 - sx0)
                for i in range(n):                                       # streaks of air rushing past
                    off = (i * 97 + self.t * speed * self.dir) % w
                    y = 90 + (i * 53) % (gy - 130)
                    x = sx0 + int(off)
                    pygame.draw.line(surface, (220, 235, 255) if ph == "on" else (150, 165, 190), (x, y), (x - self.dir * (26 if ph == "on" else 12), y), 2 if ph == "on" else 1)
        elif k == "ice":
            w = sx1 - sx0
            pygame.draw.rect(surface, (120, 180, 225), (sx0, gy - 8, w, 14), border_radius=5)
            pygame.draw.rect(surface, (215, 242, 255), (sx0 + 4, gy - 7, w - 8, 4), border_radius=2)
            for i in range(0, w, 46):
                pygame.draw.line(surface, (255, 255, 255), (sx0 + i + 6, gy - 3), (sx0 + i + 18, gy), 1)
        elif k == "belt":
            w = sx1 - sx0
            pygame.draw.rect(surface, (40, 42, 50), (sx0, gy - 9, w, 14), border_radius=3)
            off = int(self.t * 1.5 * self.dir) % 26
            for i in range(-1, w // 26 + 2):
                cx = sx0 + i * 26 + off
                if sx0 <= cx <= sx1 - 8:
                    pygame.draw.polygon(surface, (255, 190, 60), [(cx, gy - 8), (cx + 9 * self.dir, gy - 2), (cx, gy + 3)])
            pygame.draw.rect(surface, (255, 190, 60), (sx0, gy - 11, 6, 16))
            pygame.draw.rect(surface, (255, 190, 60), (sx1 - 6, gy - 11, 6, 16))
        elif k == "laser":
            sx, ph = int(self.x - cam_x), self.phase()
            pygame.draw.rect(surface, (50, 44, 70), (sx - 12, 0, 24, 18), border_radius=4)
            pygame.draw.rect(surface, (50, 44, 70), (sx - 12, gy - 8, 24, 12), border_radius=4)
            if ph == "warn" and (self.t // 3) % 2 == 0:
                pygame.draw.line(surface, (255, 120, 220), (sx, 18), (sx, gy - 8), 1)
            elif ph == "on":
                draw_glow(surface, sx, gy // 2, 90, (255, 60, 200), 0.35)
                pygame.draw.rect(surface, (255, 80, 210), (sx - 8, 18, 16, gy - 26))
                pygame.draw.rect(surface, (255, 240, 255), (sx - 3, 18, 6, gy - 26))


def update_hazards():
    for hz in hazards:
        hz.update(players)


def draw_hazards(surface, cam_x):
    draw_movers(surface, cam_x)
    th = theme_for(current_level)
    for hz in hazards:
        if hz.right > cam_x - 80 and hz.left < cam_x + SCREEN_WIDTH + 80:
            hz.draw(surface, cam_x, th)


class Mine:
    def __init__(self, x):
        self.x = x
        self.y = GROUND_Y
        self.state = "armed"  # "armed", "priming", "spent"
        self.fuse_timer = 0
        self.blink = random.uniform(0, math.tau)
        self.alive = True

    def get_rect(self):
        return pygame.Rect(self.x - 14, self.y - 12, 28, 14)

    def trigger(self):
        if self.state == "armed":
            self.state = "priming"
            self.fuse_timer = MINE_FUSE_FRAMES
            play_sound("mine_arm", self.x)

    def update(self, players, enemies, boss, explosions):
        self.blink += 0.15
        if self.state == "priming":
            self.fuse_timer -= 1
            if self.fuse_timer <= 0:
                self.explode(players, enemies, boss, explosions)

    def explode(self, players, enemies, boss, explosions):
        self.state = "spent"
        self.alive = False
        explosions.append(Explosion(self.x, self.y - 10))
        for p in players:
            if p.state == "normal" and distance(self.x, self.y - 10, p.x, p.y) < MINE_EXPLOSION_RADIUS:
                p.take_hit(MINE_PLAYER_DAMAGE)
        apply_splash(self.x, self.y - 10, MINE_EXPLOSION_RADIUS, MINE_ENEMY_DAMAGE, enemies, boss, exclude_id=None)

    def draw(self, surface, cam_x):
        if not self.alive:
            return
        sx = int(self.x - cam_x)
        sy = self.y
        if -30 < sx < SCREEN_WIDTH + 30:
            pygame.draw.ellipse(surface, (48, 44, 40), (sx - 15, sy - 7, 30, 11))
            pygame.draw.ellipse(surface, (75, 68, 58), (sx - 15, sy - 7, 30, 11), 2)
            if self.state == "armed":
                blink_on = math.sin(self.blink) > 0.3
                light_color = (255, 40, 40) if blink_on else (110, 25, 25)
                pygame.draw.circle(surface, light_color, (sx, sy - 8), 3)
                if blink_on:
                    draw_glow(surface, sx, sy - 8, 16, (255, 40, 40), 0.8)
            elif self.state == "priming":
                flicker = self.fuse_timer % 6 < 3
                color = WHITE if flicker else (255, 70, 30)
                pygame.draw.circle(surface, color, (sx, sy - 8), 5)
                draw_glow(surface, sx, sy - 8, 24, (255, 90, 40), 0.9)


# ---------------------------------------------------------------------------
# Power-up pickups
# ---------------------------------------------------------------------------
PICKUP_COLORS = {
    "rapid": (255, 230, 120),
    "spread": ORANGE,
    "laser": (130, 230, 255),
    "missile": (200, 60, 30),
    "railgun": (210, 230, 255),
    "grenade": (120, 150, 60),
    "flamethrower": (255, 140, 0),
    "jetpack": (120, 200, 255),
    "superbomb": (255, 120, 40),
    "health": GREEN,
    "grapple": (230, 200, 120),
    "annihilator": (255, 70, 230),
}


class Pickup:
    def __init__(self, x, y, kind):
        self.x = x
        self.y = y
        self.kind = kind
        self.radius = 10
        self.bob = random.uniform(0, math.tau)

    def get_rect(self):
        return pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

    def update(self):
        self.bob += 0.1

    def draw(self, surface, cam_x, glow=True):
        sx = int(self.x - cam_x)
        sy = int(self.y + math.sin(self.bob) * 3)
        color = PICKUP_COLORS[self.kind]
        if glow:
            draw_glow(surface, sx, sy, 26, color, 0.45 + 0.2 * math.sin(self.bob * 2))        # a soft light so you can't miss it

        if self.kind == "rapid":
            for i in range(6):
                a = (math.tau / 6) * i + self.bob
                dot_x = sx + math.cos(a) * 9
                dot_y = sy + math.sin(a) * 9
                pygame.draw.circle(surface, color, (int(dot_x), int(dot_y)), 3)
            pygame.draw.circle(surface, color, (sx, sy), 3)
            return

        elif self.kind == "spread":
            pygame.draw.circle(surface, color, (sx, sy), 7)
            pygame.draw.circle(surface, color, (sx - 10, sy + 6), 5)
            pygame.draw.circle(surface, color, (sx + 10, sy + 6), 5)
            return

        elif self.kind == "laser":
            pygame.draw.line(surface, color, (sx - 14, sy), (sx + 14, sy), 5)
            pygame.draw.circle(surface, WHITE, (sx, sy), 4)
            pygame.draw.circle(surface, color, (sx - 14, sy), 4)
            pygame.draw.circle(surface, color, (sx + 14, sy), 4)
            return

        elif self.kind == "missile":
            body = pygame.Rect(sx - 6, sy - 12, 12, 20)
            pygame.draw.rect(surface, color, body, border_radius=4)
            pygame.draw.polygon(surface, color, [(sx - 6, sy - 12), (sx + 6, sy - 12), (sx, sy - 20)])
            pygame.draw.polygon(surface, (255, 180, 90), [(sx - 5, sy + 8), (sx + 5, sy + 8), (sx, sy + 16)])
            return

        elif self.kind == "grenade":
            outline = (40, 45, 25)
            body_rect = pygame.Rect(sx - 8, sy - 6, 16, 17)
            pygame.draw.ellipse(surface, color, body_rect)
            pygame.draw.ellipse(surface, outline, body_rect, 2)
            # segmented cross-hatch texture like a classic frag grenade
            for gy in range(sy - 3, sy + 9, 4):
                pygame.draw.line(surface, outline, (sx - 7, gy), (sx + 7, gy), 1)
            pygame.draw.line(surface, outline, (sx, sy - 5), (sx, sy + 10), 1)
            # top fuse housing
            cap_rect = pygame.Rect(sx - 3, sy - 12, 7, 6)
            pygame.draw.rect(surface, (75, 75, 78), cap_rect, border_radius=1)
            pygame.draw.rect(surface, outline, cap_rect, 1, border_radius=1)
            # safety lever + pull-pin ring
            pygame.draw.line(surface, (95, 95, 98), (sx + 4, sy - 10), (sx + 11, sy - 15), 2)
            pygame.draw.circle(surface, (205, 205, 210), (sx - 6, sy - 14), 3, 1)
            return

        elif self.kind == "annihilator":                          # a spinning pink skull-star
            for i in range(4):
                a = self.bob * 2 + i * math.pi / 2
                pygame.draw.line(surface, color, (sx, sy), (int(sx + math.cos(a) * 13), int(sy + math.sin(a) * 13)), 3)
            pygame.draw.circle(surface, WHITE, (sx, sy), 6)
            pygame.draw.circle(surface, color, (sx, sy), 6, 2)
            pygame.draw.circle(surface, (40, 0, 40), (sx - 2, sy - 1), 1)
            pygame.draw.circle(surface, (40, 0, 40), (sx + 2, sy - 1), 1)
            return

        elif self.kind == "railgun":
            rail_color = (90, 100, 120)
            # twin parallel accelerator rails
            pygame.draw.line(surface, rail_color, (sx - 13, sy - 6), (sx + 13, sy - 6), 3)
            pygame.draw.line(surface, rail_color, (sx - 13, sy + 6), (sx + 13, sy + 6), 3)
            pygame.draw.circle(surface, rail_color, (sx - 13, sy - 6), 2)
            pygame.draw.circle(surface, rail_color, (sx - 13, sy + 6), 2)
            # charged energy core arcing between the rails, pulsing with the bob
            flicker = 3 + int(abs(math.sin(self.bob * 4)) * 3)
            pygame.draw.line(surface, color, (sx - 10, sy), (sx + 10, sy), flicker)
            pygame.draw.circle(surface, WHITE, (sx - 10, sy), 3)
            pygame.draw.circle(surface, WHITE, (sx + 10, sy), 3)
            # small stray sparks jumping off the coil
            spark_seed = int(self.bob * 10)
            for i in range(3):
                a = (spark_seed + i * 137) % 360 * math.pi / 180
                spx = sx + math.cos(a) * 9
                spy = sy + math.sin(a) * 4
                pygame.draw.circle(surface, WHITE, (int(spx), int(spy)), 1)
            return

        elif self.kind == "flamethrower":
            flame_colors = [(255, 210, 90), (255, 150, 30), (220, 60, 20)]
            for i, fc in enumerate(flame_colors):
                r = 9 - i * 2
                offset = math.sin(self.bob * 2 + i) * 2
                pygame.draw.circle(surface, fc, (sx + int(offset), sy - i * 3 + 4), r)
            return

        elif self.kind == "grapple":                                  # a coil of rope with a three-pronged hook
            pygame.draw.circle(surface, (150, 110, 60), (sx - 3, sy + 3), 8, 3)
            pygame.draw.line(surface, (200, 205, 215), (sx + 2, sy - 2), (sx + 8, sy - 12), 3)
            for a in (-0.9, 0, 0.9):
                tip = (sx + 8 + int(7 * math.sin(a)), sy - 12 - int(7 * math.cos(a)))
                pygame.draw.line(surface, (220, 225, 235), (sx + 8, sy - 12), tip, 2)
            return

        elif self.kind == "jetpack":
            body = pygame.Rect(sx - 8, sy - 12, 16, 20)
            pygame.draw.rect(surface, (70, 75, 85), body, border_radius=4)
            pygame.draw.rect(surface, (40, 42, 48), body, 2, border_radius=4)
            pygame.draw.rect(surface, color, (sx - 6, sy - 9, 5, 14), border_radius=2)
            pygame.draw.rect(surface, color, (sx + 1, sy - 9, 5, 14), border_radius=2)
            flicker = 6 + int(math.sin(self.bob * 3) * 3)
            pygame.draw.polygon(surface, (255, 230, 150), [
                (sx - 5, sy + 9), (sx - 2, sy + 9 + flicker), (sx + 1, sy + 9)
            ])
            pygame.draw.polygon(surface, (255, 230, 150), [
                (sx + 2, sy + 9), (sx + 5, sy + 9 + flicker), (sx + 8, sy + 9)
            ])
            return

        elif self.kind == "superbomb":                    # a round black bomb with a gold band and a lit fuse
            pygame.draw.circle(surface, (30, 28, 34), (sx, sy + 2), 10)
            pygame.draw.circle(surface, (255, 200, 60), (sx, sy + 2), 10, 2)
            pygame.draw.rect(surface, (90, 90, 100), (sx - 3, sy - 11, 6, 5))
            pygame.draw.line(surface, (200, 170, 120), (sx, sy - 11), (sx + 5, sy - 16), 2)
            spark = (255, 255, 180) if int(self.bob * 4) % 2 else (255, 140, 40)
            pygame.draw.circle(surface, spark, (sx + 6, sy - 17), 3)
            if glow:
                draw_glow(surface, sx + 6, sy - 17, 10, (255, 160, 60), 0.8)
            draw_text(surface, "S", font_tiny, (255, 210, 80), (sx, sy + 2), center=True)
            return

        elif self.kind == "health":
            pygame.draw.circle(surface, WHITE, (sx, sy), self.radius)
            pygame.draw.rect(surface, color, (sx - 2, sy - 6, 4, 12))
            pygame.draw.rect(surface, color, (sx - 6, sy - 2, 12, 4))
            return

        else:
            pygame.draw.circle(surface, color, (sx, sy), self.radius)


# ---------------------------------------------------------------------------
# Player
# ---------------------------------------------------------------------------
AUTO_AIM_RANGE = 700   # how far (in pixels) an auto-aiming player can "see" an enemy


def nearest_awake_target(px, py, reach, skip_ids=()):
    """The nearest awake enemy (or the boss) within `reach` pixels of a point, ignoring any whose id is in skip_ids."""
    best, best_d = None, reach
    for e in enemies:
        if e.alive and e.awake and id(e) not in skip_ids:
            d = distance(px, py, e.x, e.y - e.height // 2)
            if d < best_d:
                best, best_d = e, d
    if boss is not None and boss.alive and id(boss) not in skip_ids:
        d = distance(px, py, boss.x, boss.y - boss.height // 2)
        if d < best_d:
            best, best_d = boss, d
    return best


def bullet_tip_blast(b, exclude_id):
    """Explosive Tips: a small burst where the bullet hit (bigger with the DEMOLISHER / VAMPIRE BLAST combos)."""
    combo = mod_combo(b.shooter)
    size, power = {"DEMOLISHER": (1.5, 0.6), "VAMPIRE BLAST": (1.25, 0.4)}.get(combo, (1.0, 0.4))
    explosions.append(Explosion(b.x, b.y, scale=0.6 * size))
    apply_splash(b.x, b.y, TIP_BLAST_RADIUS * size, b.damage * power, enemies, boss, exclude_id)
    if combo == "CLUSTER ROUNDS" and not getattr(b, "bomblet", False):        # (bomblets don't make more bomblets)
        for i in range(CLUSTER_BOMBLETS):
            a = random.uniform(0, math.tau)
            m = Bullet(b.x, b.y, math.cos(a), math.sin(a), b.damage * 0.35, 8, COMBO_COLOR, "player", style="normal")
            m.shooter, m.assist, m.bomblet = b.shooter, True, True
            m.hit_ids = set(b.hit_ids)
            m.max_range = 260
            bullets.append(m)


def bullet_kill_bonus(b):
    """Life Leech: a kill with this bullet heals the player who fired it."""
    sh = b.shooter
    if sh is not None and "leech" in sh.mods and sh.state == "normal" and sh.hp < max_hp():
        heal = {"BLOOD LANCE": 10, "VAMPIRE BLAST": 8, "HUNTER": 8}.get(mod_combo(sh), LEECH_HEAL)
        sh.hp = min(max_hp(), sh.hp + heal)
        spawn_sparks(sh.x, sh.y - 30, MOD_INFO["leech"]["color"], 6, 3, 18, 2, -0.05)


# REVIVE (co-op with 2-4 separate players, not MIRROR or VS): at 0 HP you're knocked DOWN instead of losing a life.
# A teammate standing next to you for REVIVE_FRAMES brings you back with REVIVE_HP. Nobody comes in time = you lose the life as usual.
DOWN_FRAMES = 600             # 10 seconds to be rescued
REVIVE_FRAMES = 120           # a teammate has to stay next to you for 2 seconds
REVIVE_RANGE = 70             # how close "next to you" is
REVIVE_HP = 40

KILLCAM_FRAMES = 70          # how long the slow-motion KILL CAM lasts when a boss dies
KILLCAM_SLOWEST = 20         # its slowest speed (frames per second; normal is 60)


def killcam_active():
    return game_state == "playing" and boss is not None and not boss.alive and 0 < boss_death_timer < KILLCAM_FRAMES


# LAG ALARM: if the game runs slowly (few frames per second) for a moment while you're playing, it plays a warning noise,
# and again every few seconds for as long as it stays slow. (The boss KILL CAM is slow on purpose, so that doesn't count.)
# It plays even when the sound is muted with M. To silence it, set LAG_SOUND to False.
LAG_SOUND = True              # False = never play the noise
LAG_FPS = 40                  # "too slow" means fewer frames per second than this (normal is 60)
LAG_FRAMES = 45               # it has to stay slow for this many frames in a row first (so one little hiccup doesn't beep)
LAG_REPEAT = 180              # then it beeps again every this many frames while it's still slow
lag_count = 0                 # how many frames in a row have been slow
lag_wait = 0                  # frames until it's allowed to beep again


def lag_alarm(fps_now):
    """Call once a frame with the measured frames per second. Returns True on the frames where the noise plays."""
    global lag_count, lag_wait
    if lag_wait > 0:
        lag_wait -= 1
    if not LAG_SOUND or game_state != "playing" or killcam_active() or not (0 < fps_now < LAG_FPS):
        lag_count = 0
        return False
    lag_count += 1
    if lag_count >= LAG_FRAMES and lag_wait == 0:
        lag_wait = LAG_REPEAT
        play_sound("lag_warn", force=True)                         # (force = it plays even when the sound is muted)
        return True
    return False


def frame_rate_now():
    """Normally 60 frames a second. During the boss KILL CAM the game runs slower (slow motion), speeding back up to normal."""
    if not killcam_active():
        return FPS
    t = boss_death_timer / KILLCAM_FRAMES
    return int(KILLCAM_SLOWEST + (FPS - KILLCAM_SLOWEST) * t * t)


def draw_killcam(surface):
    """Black cinema bars slide in, with a white flash the moment the boss falls."""
    if not killcam_active():
        return
    t = boss_death_timer
    bar = int(42 * min(1.0, t / 10, (KILLCAM_FRAMES - t) / 10))
    if bar > 0:
        pygame.draw.rect(surface, BLACK, (0, 0, SCREEN_WIDTH, bar))
        pygame.draw.rect(surface, BLACK, (0, SCREEN_HEIGHT - bar, SCREEN_WIDTH, bar))
    if t < 8:
        flash = cached(("whiteflash",), lambda: _solid((255, 255, 255)))
        flash.set_alpha(int(200 * (1 - t / 8)))
        surface.blit(flash, (0, 0))


# AUTO-FIRE: players 2-4 (and Player 1 in VS with auto-aim) fire by themselves. F on the main menu turns it off for everyone.
auto_fire_on = True


def toggle_auto_fire():
    global auto_fire_on
    auto_fire_on = not auto_fire_on
    write_save(auto_fire=auto_fire_on)
    play_sound("ui_select")
    show_notice("AUTO-FIRE: " + ("ON - players 2-4 shoot by themselves" if auto_fire_on else "OFF - everyone shoots by hand") + "   (F to change)", 260)


def auto_fire_wanted(p):
    """Players 2-4 fire BY THEMSELVES at whatever their auto-aim has locked onto (something they could see) - unless a controller is
    plugged in for that player (controller N plays Player N), in which case they shoot by hand. Player 1 and MIRROR squads always shoot by
    hand (except Player 1 in VS when they chose AUTO-AIM, so VS stays fair)."""
    if not auto_fire_on or MIRROR_MODE or not players or p.pad is not None or p.state != "normal":
        return False
    if p is players[0] and not (GAME_MODE == "vs" and p.controls.get("auto_aim")):        # (in VS, Player 1 joins in if they picked AUTO-AIM, so nobody has the edge)
        return False
    t = getattr(p, "auto_target", None)
    if t is None or not t.alive or not getattr(t, "awake", True):
        return False
    return -20 < t.x - cam_x < SCREEN_WIDTH + 20


def find_auto_target(px, py, me=None):
    """The nearest living enemy (or boss) within AUTO_AIM_RANGE of the point (px, py), or None. (In VS: the nearest other fighter.)"""
    best, best_d = None, AUTO_AIM_RANGE
    if GAME_MODE == "vs":
        for q in players:
            if q is not me and q.state == "normal":
                d = distance(px, py, q.x, q.y - q.height // 2)
                if d < best_d:
                    best, best_d = q, d
        return best
    for e in enemies:
        if e.alive:
            d = distance(px, py, e.x, e.y - e.height // 2)
            if d < best_d:
                best, best_d = e, d
    if boss is not None and boss.alive:
        d = distance(px, py, boss.x, boss.y - boss.height // 2)
        if d < best_d:
            best, best_d = boss, d
    return best


class Player:
    def __init__(self, x, color, controls):
        self.x = x
        self.y = GROUND_Y
        self.width = 26
        self.height = 50
        self.vx = 0
        self.vy = 0
        self.on_ground = True
        self.facing = 1
        self.color = color
        self.controls = controls
        self.lives = STARTING_LIVES
        self.hp = max_hp()
        self.invuln_timer = INVULN_FRAMES
        self.fire_cooldown = 0
        self.charge = 0             # CHARGE SHOT: frames you've held SHOOT (full at CHARGE_FRAMES)
        self.weapon = "pistol"
        self.ammo = 0               # shots left in the weapon you're holding (see WEAPON_AMMO)
        self.ammo_for = None        # ...which weapon that count is for (a new weapon starts full)
        self.weapon_levels = {}     # WEAPON UPGRADES bought with coins: weapon -> level 1-3 (kept for the whole run)
        self.inventory = {"pistol": None}   # INVENTORY: every weapon you've collected -> shots left (None = full). Lost when you die.
        self.state = "normal"  # "normal", "respawning", "dead"
        self.respawn_rotation = 0
        self.can_double_jump = True
        self.air_jumps_used = 0
        self.air_jump_cd = 0      # FLOAT mode: frames until your double jump recharges
        self.is_airflipping = False
        self.air_rotation = 0
        self.last_aim_dx = 1.0
        self.last_aim_dy = 0.0
        self.has_jetpack = False
        self.has_grapple = False    # GRAPPLING HOOK picked up?
        self.jet_flight = False     # FLIGHT PACK: picked up a second jetpack (regular / CRAZY style) - fly like in FLOAT mode
        self.mech = None            # MECH SUIT: {"hp", "flash"} while you're piloting one
        self.aim_point = None       # the exact spot you're aiming at this frame (mouse / auto-aim target), or None
        self.grapple = None         # while zipping: {"x", "y" (where the hook bit), "t" (frames so far)}
        self.down_was_held = False
        self.jetpack_fuel = 0.0
        self.is_flying = False
        self.jetpack_regen_wait = 0
        self.auto_target = None   # the enemy this player is auto-aiming at (if any)
        self.pad = None           # the game controller this player uses (if any)
        self.jetpack_lock = 0     # frames left that an EMP has your jetpack switched off
        self.gun_jam = 0          # frames left that an EMP has your gun jammed
        self.emp_slow = 0         # frames left that an EMP has you slowed down
        self.super_bombs = 0      # SUPER BOMBS you're carrying (press the BOMB key)
        self.look = dict(DEFAULT_LOOK)    # your customized appearance (see LOOK_PARTS)
        self.deaths = 0           # VS: how many times you've been knocked out
        self.last_attacker = None # VS: (who, frame) of the last player to hurt you, for credit
        self.walk_phase = 0.0     # where the legs are in their walking cycle (radians)
        self.muzzle_flash = 0     # frames left of the flash at the end of the gun after a shot
        self.score = 0            # points you earned (your own kills)
        self.kills = 0
        self.on_ice = False       # standing on ice this frame (set by a Hazard): you slide
        self.ice_vx = 0.0
        self.slow_timer = 0       # frames left of being slowed (toxic pool)
        self.cls = "vanguard"     # your class (see CLASSES)
        self.ability_charges = 1  # how many times you can use your ability right now
        self.ability_cd = 0       # frames until the next charge comes back
        self.dash_timer = 0       # frames left in a dash
        self.dash_dir = 1
        self.shield_timer = 0     # frames left on a shield
        self.ghosts = []          # the fading afterimages of a dash: [x, y, frames left]
        self.mods = []            # your weapon mods (see MOD_INFO)
        self.drone_bonus = 0      # drone upgrades from prize rooms
        self.drone = None         # your drone (made when you have one)
        self.drone_weapon = None  # the gun your drone carries (None = its own basic shot)

    def hand_to_drone(self):
        """The DRONE key: swap guns with your drone. You give it the gun you're holding and get back the one it had (or a pistol).
        With your pistol in hand it gives its gun back and returns to its basic shot."""
        if self.state != "normal":
            return False
        if drone_level(self) <= 0 or self.drone is None:
            show_notice("You don't have a drone yet", 150)
            return False
        mine, theirs = self.weapon, self.drone_weapon
        if mine == "flamethrower" or (mine not in DRONE_WEAPONS and mine != "pistol"):
            show_notice("Your drone can't use the flamethrower" if mine == "flamethrower" else "Your drone can't use that gun", 170)
            return False
        if mine == "pistol":
            if theirs is None:
                show_notice("Your drone already has its basic gun", 150)
                return False
            self.drone_weapon, self.weapon = None, theirs                      # take its gun back
            show_notice("Took the gun back from your drone", 150)
        else:
            self.drone_weapon, self.weapon = mine, theirs or "pistol"
            self.inventory.pop(mine, None)                           # (your drone has that gun now)
            self.ammo_for = None
            self.inv_sync()
            show_notice("DRONE: " + mine.upper(), 150)
        play_sound("pickup_weapon", self.x)
        return True

    def armor_color(self):
        return ARMOR_COLORS[self.look["armor"]][1]

    def accent_color(self):
        c = ACCENT_COLORS[self.look["accent"]][1]
        return c if c is not None else self.color

    def visor_color(self):
        c = VISOR_COLORS[self.look["visor"]][1]
        return c if c is not None else tuple(min(255, v + 60) for v in self.accent_color())

    def add_mod(self, mod):
        """Fit a weapon mod. Two slots: a third pushes the oldest one out. Returns False if you already have it."""
        if mod not in MOD_INFO or mod in self.mods:
            return False
        if len(self.mods) >= MOD_SLOTS:
            self.mods.pop(0)
        self.mods.append(mod)
        combo = mod_combo(self)
        if combo:
            earn("mod_combo")
            desc = next(c["desc"] for c in MOD_COMBOS.values() if c["name"] == combo)
            show_notice(f"MOD COMBO: {combo}!  {desc}", 300)
        return True

    def set_class(self, cls):
        self.cls = cls if cls in CLASSES else "vanguard"
        self.reset_ability()

    def reset_ability(self):
        self.ability_charges = CLASSES[self.cls]["charges"]
        self.ability_cd = 0
        self.dash_timer = 0
        self.shield_timer = 0
        self.ghosts = []

    def tick_ability(self):
        """Once a frame: run down the shield, fade the afterimages, and bring a used-up ability back after its recharge time."""
        if self.shield_timer > 0:
            self.shield_timer -= 1
        if self.ghosts:
            self.ghosts = [[gx, gy, age - 1] for gx, gy, age in self.ghosts if age > 1]
        top = CLASSES[self.cls]["charges"]
        if self.ability_charges < top and self.ability_cd > 0:
            self.ability_cd -= 1
            if self.ability_cd <= 0:
                self.ability_charges += 1
                play_sound("ability_ready", self.x)
                if self.ability_charges < top:
                    self.ability_cd = ABILITY_INFO[CLASSES[self.cls]["ability"]]["cooldown"]

    def use_ability(self):
        """The ABILITY key / button: dash, shield or pulse, depending on your class. Returns True if it worked."""
        if self.state != "normal" or self.ability_charges <= 0:
            return False
        global score_credit
        kind = CLASSES[self.cls]["ability"]
        info = ABILITY_INFO[kind]
        self.ability_charges -= 1
        if self.ability_cd <= 0:
            self.ability_cd = info["cooldown"]
        if kind == "dash":
            self.dash_dir = 1 if self.vx > 0 else -1 if self.vx < 0 else self.facing
            self.dash_timer = info["frames"]
            self.invuln_timer = max(self.invuln_timer, info["frames"] + 6)
            self.vy = min(self.vy, 0)
            play_sound("dash", self.x)
            fx_dust(self.x, self.y, 8, 4)
        elif kind == "shield":
            self.shield_timer = info["frames"]
            play_sound("shield_on", self.x)
            add_shake(1.5)
        elif kind == "heal":                                      # MEDIC: drop a heal zone where you stand
            heal_zones.append([self.x, self.y, info["frames"], self])
            spawn_sparks(self.x, self.y - 10, info["color"], 18, 4, 26, 2, 0.05)
            play_sound("pickup_health", self.x)
        else:                                                     # pulse
            cx, cy = self.x, self.y - self.height // 2
            score_credit = (self, frame_counter)
            apply_splash(cx, cy, info["radius"], info["damage"] * damage_mult(), enemies, boss, None)
            bullets[:] = [b for b in bullets if not ((b.owner == "enemy" or (GAME_MODE == "vs" and b.shooter is not self)) and distance(b.x, b.y, cx, cy) < info["radius"] + 25)]
            ability_rings.append([cx, cy, frame_counter, info["radius"], info["color"]])
            spawn_sparks(cx, cy, info["color"], 26, 7, 30, 2, 0.05)
            play_sound("pulse", self.x)
            add_shake(4)
        return True

    @property
    def alive(self):
        """(VS: other fighters can be aimed at like machines can, and the reticle asks whether its target is alive.)"""
        return self.state in ("normal", "respawning")

    def get_rect(self):
        return pygame.Rect(self.x - self.width // 2, self.y - self.height, self.width, self.height)

    def aim_direction(self, cam_x, keys):
        # Auto-aim (if this player has it): lock onto the nearest enemy. If nothing is
        # in range, fall through to the normal aiming below (mouse for P1, keys for P2).
        self.aim_point = None                                        # the exact spot being aimed at (the mouse / the auto-aim target), if there is one
        if self.controls.get("auto_aim"):
            my_x, my_y = self.x, self.y - self.height // 2
            self.auto_target = find_auto_target(my_x, my_y, self)
            if self.auto_target is not None:
                t = self.auto_target
                dx = t.x - my_x
                dy = (t.y - t.height // 2) - my_y
                dist = math.hypot(dx, dy)
                if dist >= 4:
                    self.facing = 1 if dx >= 0 else -1
                    self.aim_point = (t.x, t.y - t.height // 2)
                    return self.mech_aim(dx / dist, dy / dist)

        pad = self.pad
        if pad is not None and input_mode == "pad":                  # aiming with a controller
            m = math.hypot(pad.ax, pad.ay)
            if m > 0.3:                                              # the aim stick: aim exactly where it points
                self.facing = 1 if pad.ax >= 0 else -1
                return (pad.ax / m, pad.ay / m)
            hx = 1 if (pad.mx > 0.35 or "right" in pad.down) else -1 if (pad.mx < -0.35 or "left" in pad.down) else 0
            up = pad.my < -0.6 or "up" in pad.down
            if up and hx:                                            # stick idle: aim the way you're moving (up if you push up)
                self.facing = hx
                return (hx * 0.7071, -0.7071)
            if up:
                return (0, -1)
            if hx:
                self.facing = hx
                return (hx, 0)
            return (self.facing, 0)

        if self.controls["use_mouse_aim"]:
            mouse_x, mouse_y = pygame.mouse.get_pos()
            world_mouse_x = mouse_x + cam_x
            dx = world_mouse_x - self.x
            dy = mouse_y - (self.y - self.height // 2)
            dist = math.hypot(dx, dy)
            if dist < 4:
                return (self.facing, 0)
            dx /= dist
            dy /= dist
            self.facing = 1 if dx >= 0 else -1
            self.aim_point = (world_mouse_x, mouse_y)
            return self.mech_aim(dx, dy)
        else:
            up = self.controls["aim_up"] is not None and keys[self.controls["aim_up"]]
            left = keys[self.controls["left"]]
            right = keys[self.controls["right"]]
            if up and left:
                self.facing = -1
                return (-0.7071, -0.7071)
            if up and right:
                self.facing = 1
                return (0.7071, -0.7071)
            if up:
                return (0, -1)
            if left:
                self.facing = -1
                return (-1, 0)
            if right:
                self.facing = 1
                return (1, 0)
            return (self.facing, 0)

    def draw_reticle(self, surface, cam_x):
        """A small target marker around the enemy this player is auto-aiming at (or an aim dot for controller players)."""
        t = self.auto_target
        if self.pad is not None and input_mode == "pad" and self.state == "normal" and (t is None or not t.alive):
            ax = int(self.x + self.last_aim_dx * 80 - cam_x)
            ay = int(self.y - self.height // 2 + self.last_aim_dy * 80)
            draw_glow(surface, ax, ay, 18, self.color, 0.6)
            pygame.draw.circle(surface, self.color, (ax, ay), 5, 2)
            pygame.draw.circle(surface, WHITE, (ax, ay), 2)
        if t is None or not t.alive or self.state != "normal":
            return
        sx = int(t.x - cam_x)
        sy = int(t.y - t.height // 2)
        r = max(t.width, t.height) // 2 + 8
        pygame.draw.circle(surface, self.color, (sx, sy), r, 2)
        for ox, oy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            pygame.draw.line(surface, self.color, (sx + ox * (r - 4), sy + oy * (r - 4)),
                             (sx + ox * (r + 6), sy + oy * (r + 6)), 2)

    def mech_aim(self, dx, dy):
        """In a MECH the guns sit on its shoulder, not in your hands: aim from THERE at the spot you're pointing at
        (otherwise the shots fly side by side with the line to the mouse and miss it)."""
        if self.mech is None or self.aim_point is None:
            return (dx, dy)
        vk = VEHICLES[vkind(self)]
        ox, oy = self.x + self.facing * vk["gun_x"], self.y - vk["gun_y"]
        ax, ay = self.aim_point[0] - ox, self.aim_point[1] - oy
        dist = math.hypot(ax, ay)
        if dist < 45:                                              # (pointing right at the guns themselves: keep the old direction)
            return (dx, dy)
        return (ax / dist, ay / dist)

    def mech_turret_tips(self, dx, dy):
        """Where the mech's two turrets end (their shots and flames come out here)."""
        a = math.atan2(dy, dx)
        vk = VEHICLES[vkind(self) or "mech"]
        ox, oy = self.x + self.facing * vk["gun_x"], self.y - vk["gun_y"]
        return [(ox + math.cos(a) * 32 - math.sin(a) * k, oy + math.sin(a) * 32 + math.cos(a) * k) for k in (-5, 5)]

    def leave_mech(self, destroyed=False):
        """Jump out of the mech (or get thrown clear when it blows up)."""
        if self.mech is None:
            return
        self.mech = None
        self.invuln_timer = max(self.invuln_timer, INVULN_FRAMES)
        self.vy = JUMP_STRENGTH * 0.8
        if destroyed:
            explosions.append(Explosion(self.x, self.y - 30, scale=1.8))
            play_sound("explosion_big", self.x)
            add_shake(8)
            show_notice("The MECH is destroyed!", 160)
        else:
            play_sound("door_open", self.x)

    def mech_stomp(self):
        """Landing in a mech: a shockwave that hurts machines nearby."""
        global score_credit
        score_credit = (self, frame_counter)
        explosions.append(Explosion(self.x, self.y - 6, scale=1.0))
        apply_splash(self.x, self.y - 10, MECH_STOMP_RADIUS, MECH_STOMP_DAMAGE * damage_mult(), enemies, boss, None)
        add_shake(5)
        play_sound("boss_slam", self.x)

    def try_grapple(self, platforms):
        """Fire the hook at the best platform above you (nearer, and in front of you, is better). Returns True if it caught."""
        if not self.has_grapple or self.grapple is not None or self.state != "normal":
            return False
        best = None
        for plat in platforms:
            up = self.y - plat.top
            if not 40 < up < GRAPPLE_REACH_UP:
                continue
            ax = clamp(self.x + self.facing * 50, plat.left + 12, plat.right - 12)
            side = abs(ax - self.x)
            if side > GRAPPLE_REACH_SIDE:
                continue
            behind = (ax - self.x) * self.facing < -20
            score = up + side * 1.2 + (150 if behind else 0)
            if best is None or score < best[0]:
                best = (score, ax, plat.top)
        if best is None:
            play_sound("ui_back", self.x)
            return False
        self.grapple = {"x": best[1], "y": best[2], "t": 0}
        self.vy = 0
        play_sound("mine_arm", self.x)
        return True

    def update_grapple(self):
        """Zip toward the hook. Arriving puts you just above the platform, so you land on it."""
        g = self.grapple
        g["t"] += 1
        tx, ty = g["x"], g["y"] - 2
        dx, dy = tx - self.x, ty - self.y
        d = math.hypot(dx, dy)
        if d <= GRAPPLE_SPEED or g["t"] > GRAPPLE_MAX_FRAMES or self.state != "normal":
            if d <= GRAPPLE_SPEED:
                self.x, self.y = tx, ty
            self.vy = 0
            self.grapple = None
            return
        self.x += dx / d * GRAPPLE_SPEED
        self.y += dy / d * GRAPPLE_SPEED
        self.vy = -GRAVITY                                         # (cancels this frame's gravity, so the pull is smooth)
        self.on_ground = False

    def update(self, keys, platforms, level_width):
        self.inv_sync()
        down_held = any(keys[k] for k in self.controls.get("down", []))
        if down_held and not self.down_was_held and not (self.can_fly() and self.jetpack_lock <= 0):     # (an EMP'd flight pack can grapple again)
            self.try_grapple(platforms)
        if self.mech is not None and self.mech["flash"] > 0:
            self.mech["flash"] -= 1
        if self.mech is not None and self.state == "normal" and GAME_MODE != "vs":      # the BATTERY drains while you drive
            self.mech["hp"] -= vehicle_max_hp(vkind(self)) / (VEHICLE_BATTERY_SECONDS * 60)
            if self.mech["hp"] <= 0:
                kind = VEHICLES[vkind(self)]["name"]
                self.leave_mech()
                show_notice(f"The {kind}'s BATTERY is empty - it powers down and you hop out.", 220)
        if self.mech is not None:                                  # flying in a mech: it LEANS the way you're going (smoothly), and straightens up when you stop or land
            want = clamp(self.vx * MECH_TILT_PER_SPEED, -MECH_TILT_MAX, MECH_TILT_MAX) if (self.is_flying and not self.on_ground) else 0.0
            self.mech["tilt"] = self.mech.get("tilt", 0.0) + (want - self.mech.get("tilt", 0.0)) * 0.18
        if self.mech is not None and "kick" in self.mech:
            self.mech["kick"][:] = [max(0, k - 1) for k in self.mech["kick"]]
        self.down_was_held = down_held
        if self.grapple is not None:
            self.update_grapple()
        left = keys[self.controls["left"]]
        right = keys[self.controls["right"]]

        speed = player_speed_now() * CLASSES[self.cls]["speed"] * (0.55 if self.slow_timer > 0 else 1.0) * (VEHICLES[vkind(self)]["speed"] if self.mech else 1.0)
        if self.emp_slow > 0:                                      # an EMP: half speed for a while
            speed *= EMP_SLOW_MULT
            self.emp_slow -= 1
        if self.gun_jam > 0:
            self.gun_jam -= 1
        if self.slow_timer > 0:
            self.slow_timer -= 1
        ice = self.on_ice
        self.on_ice = False
        self.vx = 0
        if left:
            self.vx = -speed
        if right:
            self.vx = speed
        if self.dash_timer > 0:                                       # DASH: a quick burst that ignores the keys
            self.dash_timer -= 1
            self.vx = self.dash_dir * ABILITY_INFO["dash"]["speed"]
            self.ghosts.append([self.x, self.y, 12])
        elif frozen_level():                                          # FROZEN WASTES: NO friction anywhere, not even in the air.
            if left or right:                                         # The keys push you (slowly)...
                self.ice_vx += (self.vx - self.ice_vx) * FROZEN_PUSH
            self.vx = self.ice_vx                                     # ...and when you let go you just keep gliding, until you push the other way
        elif ice:                                                     # ICE: you only speed up and slow down gradually
            self.ice_vx += (self.vx - self.ice_vx) * 0.05
            self.vx = self.ice_vx
        else:
            self.ice_vx = self.vx

        self.x += self.vx
        if not 20 <= self.x <= level_width - 20:
            self.ice_vx = 0.0                                         # (bumping into the end of the level stops a slide)
        self.x = clamp(self.x, 20, level_width - 20)

        prev_bottom = self.y
        self.vy += gravity_now()

        jump_held = any(keys[k] for k in self.controls["jump"])
        if self.jetpack_lock > 0:
            self.jetpack_lock -= 1
        if self.can_fly() and self.state == "normal" and self.jetpack_lock <= 0:
            self.float_fly(keys, jump_held)
        elif self.has_jetpack and jump_held and self.state == "normal" and self.jetpack_fuel > 0 and self.jetpack_lock <= 0:
            self.vy -= JETPACK_THRUST
            self.vy = max(self.vy, JETPACK_MAX_RISE_SPEED)
            add_particle(self.x - self.facing * 15 + random.uniform(-4, 4), self.y - 18, random.uniform(-0.6, 0.6), random.uniform(2.0, 4.0),
                         14, random.choice(JETPACK_FLAME_COLORS), 2, 0.1, "spark", 0.96)
            play_sound("jet", self.x)
            self.jetpack_fuel = max(0, self.jetpack_fuel - 1)
            self.jetpack_regen_wait = jetpack_regen_delay()
            self.is_flying = True
            self.air_jumps_used = 0
            self.is_airflipping = False
        else:
            self.is_flying = False
            if self.has_jetpack and self.jetpack_lock <= 0:          # (an EMP'd jetpack doesn't refill until it comes back on)
                if self.jetpack_regen_wait > 0:
                    self.jetpack_regen_wait -= 1
                else:
                    self.jetpack_fuel = min(jetpack_max_fuel(), self.jetpack_fuel + jetpack_regen_rate())

        self.y += self.vy
        if FLOAT_MODE:
            if self.air_jumps_used >= 1 and not self.on_ground:             # (you hardly ever touch the ground, so the double jump recharges by itself)
                self.air_jump_cd -= 1
                if self.air_jump_cd <= 0:
                    self.air_jumps_used = 0
        if (FLOAT_MODE or self.jet_flight) and self.y < FLOAT_CEILING:      # the sky has a ceiling (FLOAT mode, and a FLIGHT PACK in any style)
            self.y, self.vy = FLOAT_CEILING, max(self.vy, 0.0)
        elif self.y < SKY_LIMIT:                                            # ...and nobody can jetpack right off the top of the screen
            self.y, self.vy = SKY_LIMIT, max(self.vy, 0.0)

        impact = self.vy
        was_on_ground = self.on_ground
        self.on_ground = False
        if self.y >= GROUND_Y:
            self.y = GROUND_Y
            self.vy = 0
            self.on_ground = True
        else:
            player_rect_x = self.x - self.width // 2
            for plat in platforms:
                if self.vy >= 0 and prev_bottom <= plat.top and self.y >= plat.top:
                    if player_rect_x + self.width > plat.left and player_rect_x < plat.right:
                        self.y = plat.top
                        self.vy = 0
                        self.on_ground = True
                        break

        if self.on_ground and not was_on_ground:
            self.air_jumps_used = 0
            self.is_airflipping = False
            self.air_rotation = 0
            if impact > 7:
                fx_dust(self.x, self.y, 6, 4)                       # a puff of dust when you land
                play_sound("land", self.x)
                if self.mech is not None and vkind(self) != "bike":
                    self.mech_stomp()
        if self.on_ground and self.vx != 0 and random.random() < 0.16:
            fx_dust(self.x - self.vx * 2, self.y, 1, 3)             # and when you run
        if self.on_ground and abs(self.vx) > 0.15:                   # the walk cycle: legs swing faster the faster you run...
            self.walk_phase = (self.walk_phase + min(0.45, abs(self.vx) * 0.05)) % math.tau
        else:                                                        # ...and settle back to standing when you stop
            rest = round(self.walk_phase / math.pi) * math.pi
            self.walk_phase = (self.walk_phase + (rest - self.walk_phase) * 0.35) % math.tau
        if self.muzzle_flash > 0:
            self.muzzle_flash -= 1
        if self.on_ground:
            self.air_jumps_used = 0
            if self.has_jetpack and self.jetpack_regen_wait <= 0:
                self.jetpack_fuel = min(jetpack_max_fuel(), self.jetpack_fuel + jetpack_regen_rate())

        if self.is_airflipping:
            self.air_rotation = (self.air_rotation - 24) % 360

        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1
        if self.invuln_timer > 0:
            self.invuln_timer -= 1
        self.mech_flame_burn()
        self.tick_ability()

    def mech_flame_burn(self):
        """Flying in a MECH: the rocket flames out of its feet BURN whatever is under you."""
        global score_credit
        if self.mech is None or not self.is_flying or self.on_ground or self.state != "normal" or frame_counter % MECH_FLAME_EVERY:
            return
        flame = pygame.Rect(self.x - MECH_FLAME_WIDTH, self.y - 4, MECH_FLAME_WIDTH * 2, MECH_FLAME_LENGTH)
        score_credit = (self, frame_counter)
        burned = False
        for e in list(enemies):
            if e.alive and e.get_rect().colliderect(flame):
                e.take_damage(MECH_FLAME_DAMAGE * damage_mult())
                burned = True
        if boss is not None and boss.alive and boss.get_rect().colliderect(flame):
            boss.take_damage(MECH_FLAME_DAMAGE * damage_mult())
            burned = True
        if burned:
            spawn_sparks(self.x, self.y + MECH_FLAME_LENGTH // 2, (255, 160, 60), 3, 3.0, 10)

    def float_fly(self, keys, up_held):
        """FLOAT mode with a jetpack: real flying. Up with JUMP (uses fuel), down with DOWN, hover when you let go."""
        if not FLOAT_MODE:
            self.vy -= gravity_now()                                  # (a FLIGHT PACK holds you up: undo this frame's gravity)
        down_held = any(keys[k] for k in self.controls.get("down", []))
        going_up = up_held and not down_held and self.jetpack_fuel > 0
        if going_up:
            self.vy = max(FLOAT_FLY_UP_SPEED, self.vy - FLOAT_FLY_ACCEL)
            self.jetpack_fuel = max(0, self.jetpack_fuel - 1)
            self.jetpack_regen_wait = jetpack_regen_delay()
            add_particle(self.x - self.facing * 15 + random.uniform(-4, 4), self.y - 18, random.uniform(-0.6, 0.6), random.uniform(2.0, 4.0),
                         14, random.choice(JETPACK_FLAME_COLORS), 2, 0.1, "spark", 0.96)
            play_sound("jet", self.x)
        elif down_held:
            self.vy = min(FLOAT_FLY_DOWN_SPEED, self.vy + FLOAT_FLY_ACCEL)
        elif self.jet_flight and not FLOAT_MODE and not self.on_ground and self.jetpack_fuel <= 0:
            self.vy = min(FLIGHT_SINK_SPEED, self.vy + 0.15)               # out of fuel: you can't hover any more, you sink
        else:
            self.vy *= FLOAT_HOVER_BRAKE                                  # hover: slow to a stop and stay put
            if abs(self.vy) < 0.05:
                self.vy = 0.0
        hovering = self.jet_flight and not FLOAT_MODE and not going_up and not down_held and not self.on_ground
        if hovering and self.jetpack_fuel > 0:                            # FLIGHT PACK: staying up in the air slowly uses fuel (going DOWN doesn't)
            self.jetpack_fuel = max(0, self.jetpack_fuel - FLIGHT_HOVER_DRAIN)
            self.jetpack_regen_wait = jetpack_regen_delay()
        if not FLOAT_MODE and not going_up and GROUND_Y - 8 < self.y < GROUND_Y:
            self.vy = max(self.vy, 1.0)                                   # (a FLIGHT PACK hovering a hair above the ground settles onto it)
        if not going_up and not hovering:
            if self.jetpack_regen_wait > 0:
                self.jetpack_regen_wait -= 1
            else:
                self.jetpack_fuel = min(jetpack_max_fuel(), self.jetpack_fuel + jetpack_regen_rate())
        self.is_flying = going_up or not self.on_ground                # the flame shows the whole time you're in the air: up, down or hovering
        self.air_jumps_used = 0
        self.is_airflipping = False

    def jump(self):
        if self.state != "normal":
            return
        if self.can_fly() and self.jetpack_lock <= 0:                 # flying (FLOAT + jetpack, or a FLIGHT PACK): JUMP is "fly up" (see float_fly)
            return                                                    # (but while an EMP has the pack off, JUMP is a normal jump again)
        if self.on_ground:
            self.vy = jump_strength_now() * (VEHICLES[vkind(self)]["jump"] if self.mech else 1.0)
            self.on_ground = False
            self.air_jumps_used = 0
            play_sound("jump", self.x)
        elif self.can_double_jump and self.air_jumps_used < 1:
            play_sound("jump2", self.x)
            self.vy = double_jump_strength_now()
            self.air_jumps_used = 1
            self.air_jump_cd = FLOAT_AIR_JUMP_RECHARGE
            self.is_airflipping = True
            self.air_rotation = 0

    def emp_hit(self):
        """A SAPPER's EMP orb got you: jetpack off (and drained), gun jammed, and you're slowed down."""
        self.jetpack_lock = EMP_LOCK_FRAMES
        self.gun_jam = EMP_JAM_FRAMES
        self.emp_slow = EMP_SLOW_FRAMES
        self.jetpack_fuel = 0
        self.jetpack_regen_wait = jetpack_regen_delay()
        self.is_flying = False

    def use_super_bomb(self):
        """The BOMB key: if you have a SUPER BOMB, every enemy on the screen blows up."""
        if self.super_bombs <= 0 or self.state != "normal":
            return False
        self.super_bombs -= 1
        mission_event("superbomb")
        super_bomb_blast(self.x, self.y - 30, by=self)
        return True

    def equip_jetpack(self):
        if self.has_jetpack and not FLOAT_MODE and not self.jet_flight:     # a SECOND jetpack: it becomes a FLIGHT PACK
            self.jet_flight = True
            show_notice("FLIGHT PACK!  Hold JUMP to fly up, DOWN to fly down, let go to HOVER.  (Controller: fly with the left stick.)", 340)
        self.has_jetpack = True
        self.jetpack_fuel = jetpack_max_fuel()
        self.jetpack_regen_wait = 0

    def can_fly(self):
        """Real flying (up / down / hover): a jetpack in FLOAT mode, or a FLIGHT PACK (two jetpacks) in any style."""
        return self.has_jetpack and (FLOAT_MODE or self.jet_flight)

    def tick_charge(self, fire_held, dx, dy):
        """Called every frame: holding SHOOT fills the charge; letting go when it's full fires a CHARGE SHOT."""
        if self.mech is not None or self.gun_jam > 0:             # (no charge shot in a MECH, or while an EMP has your gun jammed)
            self.charge = 0
            return
        if fire_held and self.state == "normal":
            before = self.charge
            self.charge = min(CHARGE_FRAMES, self.charge + 1)
            if before < CHARGE_FRAMES <= self.charge:
                play_sound("ability_ready", self.x)                # ding: it's full
            return
        if self.charge >= CHARGE_FRAMES and self.state == "normal":
            self.fire_charge_shot(dx, dy)
        self.charge = 0

    def fire_charge_shot(self, dx, dy):
        global score_credit
        col = WEAPON_STATS.get(self.weapon, {}).get("color", (255, 200, 120))
        mx, my = self.x + dx * 24, self.y - self.height // 2 + dy * 12
        angles = (-0.3, -0.15, 0, 0.15, 0.3) if self.weapon == "spread" else (0,)       # the spread gun throws a fan of 5 smaller orbs
        base = math.atan2(dy, dx)
        for off in angles:
            dmg = CHARGE_DAMAGE * damage_mult() * (0.45 if len(angles) > 1 else 1.0)
            b = Bullet(mx, my, math.cos(base + off), math.sin(base + off), dmg, CHARGE_SPEED, col, "player", style="charge")
            b.radius = 8 if len(angles) > 1 else 12
            b.splash_radius = CHARGE_SPLASH * (0.6 if len(angles) > 1 else 1.0)
            b.splash_damage = CHARGE_SPLASH_DAMAGE * damage_mult() * (0.5 if len(angles) > 1 else 1.0)
            b.max_range = 750
            apply_weapon_mods(b, self)
            bullets.append(b)
        self.muzzle_flash = 6
        fx_muzzle(mx, my, dx, dy, col)
        play_sound("shoot_railgun", self.x)
        add_shake(4)
        earn("charge")

    def draw_charge(self, surface, cam_x):
        """A ball of light growing at the gun while the charge fills; it flashes when it's full."""
        if self.charge < 12 or self.state != "normal":
            return
        frac = self.charge / CHARGE_FRAMES
        col = WEAPON_STATS.get(self.weapon, {}).get("color", (255, 200, 120))
        dx, dy = getattr(self, "last_aim_dx", self.facing), getattr(self, "last_aim_dy", 0)
        sx, sy = int(self.x - cam_x + dx * 24), int(self.y - self.height // 2 + dy * 12)
        full = self.charge >= CHARGE_FRAMES
        r = int(3 + 9 * frac) + (int(2 * math.sin(frame_counter * 0.6)) if full else 0)
        draw_glow(surface, sx, sy, r * 2 + 6, WHITE if full and (frame_counter // 4) % 2 else col, 0.6 if full else 0.35)
        pygame.draw.circle(surface, lighten(col, 0.5), (sx, sy), r)

    def ammo_on(self):
        return not CRAZY_MODE and not DAILY_RUN and self.weapon in WEAPON_AMMO and self.mech is None   # (a MECH's cannons never run dry; DAILY's gun is the day's rule)

    def use_ammo(self):
        """Called for every shot: a new weapon starts full; an empty one is dropped for the pistol."""
        if not self.ammo_on():
            return
        if self.ammo_for != self.weapon:
            self.ammo_for, self.ammo = self.weapon, self.max_ammo(self.weapon)
        if self.ammo <= 0:
            if self.state == "normal":
                show_notice(PRIZE_WEAPON_INFO.get(self.weapon, (self.weapon.upper(),))[0] + " is out of ammo - back to the pistol", 150)
                play_sound("ui_back")
            self.inventory.pop(self.weapon, None)                # (an empty gun is thrown away)
            self.weapon, self.ammo_for = "pistol", None
            return
        self.ammo -= 1

    def weapon_level(self, w=None):
        return self.weapon_levels.get(self.weapon if w is None else w, 0)

    def weapon_power(self, w=None):
        return 1.0 + WEAPON_UP_DAMAGE * self.weapon_level(w)

    def max_ammo(self, w):
        return int(WEAPON_AMMO[w] * (1.0 + WEAPON_UP_AMMO * self.weapon_level(w)))

    def upgrade_cost(self, w):
        lv = self.weapon_level(w)
        return None if lv >= len(WEAPON_UP_COSTS) else WEAPON_UP_COSTS[lv]

    def upgrade_weapon(self, w):
        """Spend coins on gun w. Returns True if it worked."""
        global coins
        cost = self.upgrade_cost(w)
        if not coins_on():
            show_notice("Upgrades cost coins - you can only buy them in the CAMPAIGN", 160)
            return False
        if cost is None:
            show_notice("That gun is fully upgraded!", 140)
            return False
        if coins < cost:
            show_notice(f"Not enough coins: you need {cost}", 140)
            play_sound("ui_back")
            return False
        coins -= cost
        old_max = self.max_ammo(w) if w in WEAPON_AMMO else 0
        self.weapon_levels[w] = self.weapon_level(w) + 1
        if w in WEAPON_AMMO:                                     # (the bigger magazine is filled up straight away)
            extra = self.max_ammo(w) - old_max
            if w == self.weapon and self.ammo_for == w:
                self.ammo += extra
            elif self.inventory.get(w) is not None:
                self.inventory[w] += extra
        play_sound("ui_select")
        return True

    def inv_sync(self):
        """Whatever gun is in your hands is always in your inventory (and so is the pistol)."""
        self.inventory.setdefault("pistol", None)
        self.inventory.setdefault(self.weapon, None)

    def stash_ammo(self):
        if self.ammo_for == self.weapon and self.weapon in self.inventory:
            self.inventory[self.weapon] = self.ammo              # (put the gun away with the shots it has left)

    def pick_up_weapon(self, w, equip=True):
        """A weapon pickup (or prize): into the inventory, full, and into your hands (unless equip is False: AUTO-SWITCH OFF)."""
        self.stash_ammo()
        first_extra = len(self.inventory) == 1 and w != "pistol" and not getattr(self, "inv_hint_shown", False)
        self.inventory[w] = None
        if not equip and w != self.weapon:
            name = PRIZE_WEAPON_INFO.get(w, (w.upper(),))[0]
            show_notice(f"{name} is in your INVENTORY  (press C to switch to it)", 180)
            return
        self.weapon, self.ammo_for = w, None
        if first_extra:
            self.inv_hint_shown = True
            key = {pygame.K_c: "C", pygame.K_SEMICOLON: ";", pygame.K_6: "6", pygame.K_KP_PLUS: "NUM +"}.get((self.controls.get("inventory") or [pygame.K_c])[0], "C")
            show_notice(f"Weapons you pick up go in your INVENTORY.  Press {key} (Back on a controller) to switch guns.", 300)

    def equip(self, w):
        """Take weapon w out of the inventory."""
        if w not in self.inventory or w == self.weapon:
            return False
        self.stash_ammo()
        self.weapon = w
        left = self.inventory[w]
        if left is None:
            self.ammo_for = None                                 # (full: use_ammo fills it on the first shot)
        else:
            self.ammo_for, self.ammo = w, left
        self.charge = 0
        play_sound("pickup_weapon", self.x)
        return True

    def inv_ammo_left(self, w):
        """Shots left for weapon w in the inventory (None = it never runs out)."""
        if CRAZY_MODE or DAILY_RUN or w not in WEAPON_AMMO:
            return None
        if w == self.weapon and self.ammo_for == w:
            return self.ammo
        left = self.inventory.get(w)
        return self.max_ammo(w) if left is None else left

    def reset_inventory(self):
        """You died: the inventory is lost (you keep only the pistol). (Emptied in place: in MIRROR mode the squad shares it.)"""
        self.inventory.clear()
        self.inventory["pistol"] = None
        self.ammo_for = None

    def weapon_label(self):
        if self.ammo_on() and self.ammo_for == self.weapon:
            return f"{self.weapon.upper()} {int(self.ammo) if self.weapon != 'flamethrower' else int(self.ammo / 6)}"
        return self.weapon.upper()

    def shoot(self, bullets, dx, dy):
        """Fire, then make the shots stronger (and the gun faster) if you've UPGRADED it."""
        n0, cd0 = len(bullets), self.fire_cooldown
        self._shoot(bullets, dx, dy)
        lv = self.weapon_level()
        if lv and vkind(self) != "tank":
            for b in bullets[n0:]:
                b.damage *= self.weapon_power()
                if getattr(b, "splash_damage", 0):
                    b.splash_damage *= self.weapon_power()
            if self.fire_cooldown > cd0:
                self.fire_cooldown = max(1, round(self.fire_cooldown * (1.0 - WEAPON_UP_RATE * lv)))

    def _shoot(self, bullets, dx, dy):
        if self.fire_cooldown > 0 or self.gun_jam > 0:             # (an EMP jams your gun)
            return
        self.use_ammo()
        if vkind(self) == "tank":                                   # TANK: its cannon fires a big exploding shell, whatever gun you hold
            self.fire_cooldown = max(1, round(TANK_SHELL_COOLDOWN * rate_mult()))
            a = math.atan2(dy, dx)
            mx, my = self.x + math.cos(a) * 38, self.y - VEHICLES["tank"]["gun_y"] + math.sin(a) * 38
            b = Bullet(mx, my, dx, dy, TANK_SHELL_DAMAGE * damage_mult(), 11, (255, 150, 60), "player", style="missile")
            b.splash_radius, b.splash_damage = 80, TANK_SHELL_DAMAGE * 0.7 * damage_mult()
            bullets.append(b)
            apply_weapon_mods(b, self)
            self.muzzle_flash = 4
            fx_muzzle(mx, my, dx, dy, (255, 170, 80))
            play_sound("shoot_missile", self.x)
            add_shake(3.5)
            return
        if vkind(self) == "bike" and self.weapon in WEAPON_STATS and "damage" in WEAPON_STATS[self.weapon]:
            stats = WEAPON_STATS[self.weapon]                       # HOVERBIKE: its nose gun fires your weapon 35% faster
            self.fire_cooldown = max(1, round(stats["cooldown"] * rate_mult() * CLASSES[self.cls]["rate"] * 0.65))
            mx, my = self.x + self.facing * VEHICLES["bike"]["gun_x"] + dx * 18, self.y - VEHICLES["bike"]["gun_y"] + dy * 18
            n0 = len(bullets)
            offs = (-0.28, 0, 0.28) if self.weapon == "spread" else (0,)
            if surprise_is("bullet_storm"):                        # CRAZY: BULLET STORM adds extra shots to the bike's gun too
                offs = offs + ((-0.5, 0.5) if self.weapon == "spread" else (-0.22, 0.22))
            for off in offs:
                a = math.atan2(dy, dx) + off
                bullets.append(Bullet(mx, my, math.cos(a), math.sin(a), stats["damage"] * damage_mult(), stats["speed"], stats["color"], "player", style=self.weapon))
            for b in bullets[n0:]:
                apply_weapon_mods(b, self)
            self.muzzle_flash = 3
            play_sound("shoot_" + ("railgun" if self.weapon == "annihilator" else self.weapon), self.x)
            return
        if self.mech is not None and self.weapon in WEAPON_STATS and "damage" in WEAPON_STATS[self.weapon]:
            # MECH: the two turrets take turns firing the gun you're holding (spread = 3 shots), a bit harder and twice as often
            stats = WEAPON_STATS[self.weapon]
            self.fire_cooldown = max(1, round(stats["cooldown"] * rate_mult() * CLASSES[self.cls]["rate"] / 2))
            first_new = len(bullets)
            a = math.atan2(dy, dx)
            barrel = self.mech.get("barrel", 0)
            self.mech["barrel"] = 1 - barrel                       # the other turret fires next time
            kick = self.mech.setdefault("kick", [0, 0])
            kick[barrel] = MECH_KICK_FRAMES                        # RECOIL: this barrel jumps back, then slides forward again
            for mx, my in self.mech_turret_tips(dx, dy)[barrel:barrel + 1]:
                spot = getattr(self, "aim_point", None)
                if spot is not None and math.hypot(spot[0] - mx, spot[1] - my) > 30:
                    a = math.atan2(spot[1] - my, spot[0] - mx)     # (this barrel is a little to one side: point it exactly at the mouse / target)
                offs = (-0.28, 0, 0.28) if self.weapon == "spread" else (0,)
                if surprise_is("bullet_storm"):                    # CRAZY: BULLET STORM adds extra shots to each turret too
                    offs = offs + ((-0.5, 0.5) if self.weapon == "spread" else (-0.22, 0.22))
                for off in offs:
                    bullets.append(Bullet(mx, my, math.cos(a + off), math.sin(a + off), stats["damage"] * MECH_GUN_BOOST, stats["speed"], stats["color"],
                                          "player", style=self.weapon))
            for b in bullets[first_new:]:
                apply_weapon_mods(b, self)
            self.muzzle_flash = 3
            play_sound("shoot_" + ("railgun" if self.weapon == "annihilator" else self.weapon), self.x)
            if self.weapon in ("railgun", "missile"):
                add_shake(2.5)
            return
        stats = WEAPON_STATS[self.weapon]
        self.fire_cooldown = max(1, round(stats["cooldown"] * rate_mult() * CLASSES[self.cls]["rate"]))
        first_new = len(bullets)
        self.muzzle_flash = 3
        play_sound("shoot_" + ("railgun" if self.weapon == "annihilator" else self.weapon), self.x)
        muzzle_x = self.x + dx * 20
        muzzle_y = self.y - self.height // 2 + dy * 10
        if stats["cooldown"] > 3 or random.random() < 0.3:
            fx_muzzle(muzzle_x, muzzle_y, dx, dy, stats["color"])
        if self.weapon in ("railgun", "missile", "annihilator"):
            add_shake(4.0 if self.weapon == "annihilator" else 2.5)

        if self.weapon == "spread":
            angle = math.atan2(dy, dx)
            for offset in (-0.28, 0, 0.28):
                a = angle + offset
                bullets.append(Bullet(muzzle_x, muzzle_y, math.cos(a), math.sin(a), stats["damage"], stats["speed"], stats["color"], "player", style="spread"))
        else:
            bullets.append(Bullet(muzzle_x, muzzle_y, dx, dy, stats["damage"], stats["speed"], stats["color"], "player", style=self.weapon))

        if surprise_is("bullet_storm"):                      # CRAZY surprise: extra bullets on every shot
            angle = math.atan2(dy, dx)
            for offset in ((-0.5, 0.5) if self.weapon == "spread" else (-0.22, 0.22)):
                a = angle + offset
                bullets.append(Bullet(muzzle_x, muzzle_y, math.cos(a), math.sin(a), stats["damage"], stats["speed"], stats["color"], "player", style=self.weapon))
        for b in bullets[first_new:]:                        # weapon mods
            apply_weapon_mods(b, self)
        dm = damage_mult()
        if dm != 1.0:                                        # the Heavy Rounds perk
            for b in bullets[first_new:]:
                b.damage *= dm
                if hasattr(b, "splash_damage"):
                    b.splash_damage *= dm

    def take_hit(self, amount=CONTACT_DAMAGE, quiet=False, attacker=None):
        global shared_lives
        if self.invuln_timer > 0 or self.state != "normal":
            return
        if self.mech is not None and GAME_MODE != "vs":            # a MECH SUIT takes the hit on its armour
            self.mech["hp"] -= amount * (1.0 if GAME_MODE == "vs" else dcfg()["enemy_dmg"])
            self.mech["flash"] = 4
            spawn_sparks(self.x, self.y - 40, (255, 200, 120), 5, 4, 14)
            play_sound("shield_hit", self.x)
            if self.mech["hp"] <= 0:
                self.leave_mech(destroyed=True)
            elif not quiet:
                self.invuln_timer = MECH_HIT_GRACE                 # a short moment before the next hit counts (or touching an enemy drains it in a blink)
            return
        if self.shield_timer > 0:                                  # a SHIELD soaks up the whole hit
            spawn_sparks(self.x, self.y - 25, (130, 220, 255), 6, 4, 14)
            play_sound("shield_hit", self.x)
            add_shake(1)
            return
        amount = amount * armor_mult() * (1.0 if GAME_MODE == "vs" else dcfg()["enemy_dmg"]) * CLASSES[self.cls]["taken"]      # the Armor Plating perk, the difficulty and your class
        pad = getattr(self, "pad", None)
        if pad is not None and not quiet:
            pad.rumble(min(1.0, 0.35 + amount / 60), 220)       # the controller shakes when you're hit
        self.hp -= amount
        if attacker is not None and attacker is not self:
            self.last_attacker = (attacker, frame_counter)
        note_hurt()
        if not quiet or self.hp <= 0:                           # (quiet = damage over time, like a toxic pool: no shake, no flash, no hit-stun)
            add_shake(5)
            add_hurt_flash(12)
            spawn_sparks(self.x, self.y - 25, (255, 90, 60), 8, 4.5, 16)
            play_sound("player_die" if self.hp <= 0 else "hurt", self.x)
        else:
            spawn_sparks(self.x, self.y - 20, (255, 150, 60) if GAME_MODE == "vs" else (110, 230, 90), 3, 2.5, 12)
        if self.hp <= 0:
            self.hp = 0
            if GAME_MODE == "vs":                                  # VS: no lives. You're knocked out, someone scores, and you drop back in elsewhere
                vs_on_death(self)
                self.start_respawn()
                return
            if MIRROR_MODE:
                shared_lives -= 1
                note_life_lost()
                for p in players:
                    p.lives = shared_lives  # keep both HUD numbers in sync
                if shared_lives <= 0:
                    for p in players:
                        p.state = "dead"
                else:
                    self.start_respawn()
            elif self.can_go_down():
                self.go_down()
            else:
                self.lose_life()
        elif not quiet:
            self.invuln_timer = HIT_INVULN_FRAMES if GAME_MODE != "vs" else 3         # (in VS a rapid-fire gun has to be able to hit you again straight away)

    def lose_life(self):
        self.lives -= 1
        note_life_lost()
        if self.lives <= 0:
            self.lives = 0
            self.state = "dead"
            self.reset_inventory()
        else:
            self.start_respawn()

    def can_go_down(self):
        """Co-op only (2-4 separate players), and only if a teammate is still up to come and help."""
        return GAME_MODE != "vs" and not MIRROR_MODE and len(players) > 1 and any(p is not self and p.state == "normal" for p in players)

    def go_down(self):
        self.state = "downed"
        self.down_timer = DOWN_FRAMES
        self.revive_progress = 0.0
        self.vx = self.vy = 0
        self.dash_timer = 0
        self.is_flying = False
        show_notice(f"PLAYER {players.index(self) + 1} IS DOWN!  Stand next to them to REVIVE!", 200)

    def update_downed(self):
        """Once a frame while you're down: a teammate next to you fills the revive meter; run out of time and the life is lost."""
        self.down_timer -= 1
        helpers = [p for p in players if p is not self and p.state == "normal" and distance(p.x, p.y, self.x, self.y) < REVIVE_RANGE]
        if helpers:
            self.revive_progress += 1
            if frame_counter % 8 == 0:
                spawn_sparks(self.x, self.y - 20, (120, 255, 160), 2, 2, 16, 2, -0.05)
        else:
            self.revive_progress = max(0.0, self.revive_progress - 0.5)
        if self.revive_progress >= REVIVE_FRAMES:
            self.state = "normal"
            self.hp = REVIVE_HP
            self.invuln_timer = INVULN_FRAMES
            play_sound("respawn", self.x)
            spawn_sparks(self.x, self.y - 25, (120, 255, 160), 24, 5, 30, 3, -0.05)
            show_notice(f"PLAYER {players.index(self) + 1} REVIVED!", 150)
            return
        nobody_left = not any(p is not self and p.state in ("normal", "respawning") for p in players)
        if self.down_timer <= 0 or nobody_left:
            self.state = "normal"                                    # (so lose_life works the usual way)
            self.lose_life()

    def draw_downed(self, surface, cam_x):
        """A pulsing red 'DOWN' tag, the time left, and the green revive ring."""
        sx, sy = int(self.x - cam_x), int(self.y) - 78
        col = (255, 80, 70) if (frame_counter // 15) % 2 else (255, 160, 120)
        draw_text(surface, "DOWN!", font_hud, col, (sx, sy - 12), center=True, outline=True)
        pygame.draw.rect(surface, (40, 20, 20), (sx - 24, sy + 10, 48, 5))
        pygame.draw.rect(surface, (255, 90, 70), (sx - 24, sy + 10, int(48 * max(0, self.down_timer) / DOWN_FRAMES), 5))
        if self.revive_progress > 0:
            frac = self.revive_progress / REVIVE_FRAMES
            rect = pygame.Rect(sx - 22, int(self.y) - 50, 44, 44)
            pygame.draw.arc(surface, (120, 255, 160), rect, math.pi / 2, math.pi / 2 + math.tau * frac, 4)

    def start_respawn(self):
        self.mech = None
        self.reset_inventory()                                       # (dying empties your INVENTORY)
        self.weapon = daily_rules()["weapon"] if DAILY_RUN else "pistol"
        self.hp = max_hp()
        self.state = "respawning"
        if GAME_MODE == "vs":
            self.x = vs_pick_spawn(self)
        self.y = -80
        self.vy = 0
        self.respawn_rotation = 0

    def update_respawn(self):
        self.vy += GRAVITY * 0.7
        self.y += self.vy
        self.respawn_rotation = (self.respawn_rotation + 22) % 360
        if self.y >= GROUND_Y:
            self.y = GROUND_Y
            self.vy = 0
            self.state = "normal"
            self.invuln_timer = INVULN_FRAMES
            self.respawn_rotation = 0
            play_sound("respawn", self.x)

    def draw(self, surface, cam_x):
        if self.grapple is not None:                                   # the GRAPPLING HOOK's rope, and the hook biting the platform
            hx, hy = int(self.grapple["x"] - cam_x), int(self.grapple["y"])
            px, py = int(self.x - cam_x), int(self.y) - 34
            pygame.draw.line(surface, (90, 70, 40), (px, py), (hx, hy), 4)
            pygame.draw.line(surface, (190, 150, 90), (px, py), (hx, hy), 2)
            for a in (-0.8, 0.8):
                pygame.draw.line(surface, (225, 230, 240), (hx, hy), (hx + int(8 * math.sin(a)), hy + 7), 2)
        for gx, gy, age in self.ghosts:                                # the dash afterimages
            ghost = cached(("ghost", self.accent_color(), age), lambda: self._ghost_surface(age))
            surface.blit(ghost, (int(gx - cam_x) - 13, int(gy) - 50))
        if self.mech is None or self.state != "normal":                # (in a MECH you only see your helmet, in its cockpit dome)
            self._draw_body(surface, cam_x)
        elif vkind(self) != "mech":                                    # HOVERBIKE / TANK
            draw_vehicle(surface, vkind(self), int(self.x - cam_x), int(self.y), self.facing, getattr(self, "last_aim_dx", self.facing),
                         getattr(self, "last_aim_dy", 0), flash=self.mech["flash"], pilot=(self.armor_color(), self.visor_color()), moving=abs(self.vx) > 0.5)
            draw_battery(surface, int(self.x - cam_x), int(self.y) - 82, self.mech["hp"] / vehicle_max_hp(vkind(self)))
        else:
            draw_mech_body(surface, int(self.x - cam_x), int(self.y), self.facing, getattr(self, "last_aim_dx", self.facing),
                           getattr(self, "last_aim_dy", 0), flash=self.mech["flash"], walk=self.walk_phase, pilot=(self.armor_color(), self.visor_color()),
                           kick=self.mech.get("kick"), boost=self.is_flying and not self.on_ground, tilt=self.mech.get("tilt", 0.0))
            draw_battery(surface, int(self.x - cam_x), int(self.y) - 112, self.mech["hp"] / vehicle_max_hp("mech"))
        if self.shield_timer > 0 and self.state == "normal" and not (self.shield_timer < 40 and self.shield_timer % 8 < 4):
            sx, sy = int(self.x - cam_x), int(self.y) - 26
            pulse = 0.75 + 0.25 * math.sin(frame_counter / 4)
            draw_glow(surface, sx, sy, 56, ABILITY_INFO["shield"]["color"], 0.55 * pulse)
            pygame.draw.circle(surface, (170, 235, 255), (sx, sy), 38, 2)
            pygame.draw.circle(surface, (110, 200, 255), (sx, sy), 35, 1)

    def _ghost_surface(self, age):
        ghost = pygame.Surface((26, 50), pygame.SRCALPHA)
        pygame.draw.rect(ghost, tuple(self.accent_color()) + (int(120 * age / 12),), (0, 0, 26, 50), border_radius=8)
        return ghost

    def _draw_body(self, surface, cam_x):
        sx = int(self.x - cam_x)
        sy = int(self.y)

        if self.state == "respawning":
            self._draw_rotated(surface, sx, sy, self.respawn_rotation)
            return

        if self.invuln_timer > 0 and self.invuln_timer % 10 < 5 and self.dash_timer <= 0:
            return  # flicker while invulnerable

        draw_shadow(surface, sx, 38, GROUND_Y - self.y)
        if self.is_airflipping:
            self._draw_rotated(surface, sx, sy, self.air_rotation)
            return

        if self.has_jetpack:
            self._draw_jetpack(surface, sx, sy)

        draw_lit_sprite(surface, sx, sy, lambda c, x, y: self._render_body(c, x, y, self.facing, self.last_aim_dx, self.last_aim_dy), 90, 110, 30)
        visor_glow = self.visor_color()
        draw_glow(surface, sx + self.facing * 2, sy - 57, 13, visor_glow, 0.6)           # glowing visor
        draw_glow(surface, sx, sy - 30, 9, visor_glow, 0.45)                              # chest light
        if self.jetpack_lock > 0:                    # crackling sparks while an EMP has you
            for _ in range(3):
                pygame.draw.line(surface, (140, 245, 255),
                                 (sx + random.randint(-14, 14), sy - random.randint(5, 45)),
                                 (sx + random.randint(-14, 14), sy - random.randint(5, 45)), 1)

    def _draw_helmet_extras(self, surface, cx, head_y, facing, visor_x, accent, armor_dark, visor_glow):
        """The helmet style: a crest, an antenna, horns or a wide visor band (STANDARD adds nothing)."""
        style = HELMET_STYLES[self.look["helmet"]][1]
        if style == 1:                                                   # crest: a fin sweeping back over the top
            pts = [(cx + facing * 3, head_y - 10), (cx - facing * 9, head_y - 20), (cx - facing * 11, head_y - 12), (cx - facing * 4, head_y - 8)]
            pygame.draw.polygon(surface, accent, pts)
            pygame.draw.polygon(surface, armor_dark, pts, 1)
        elif style == 2:                                                 # antenna with a glowing tip
            pygame.draw.line(surface, armor_dark, (cx - facing * 4, head_y - 10), (cx - facing * 7, head_y - 24), 2)
            pygame.draw.circle(surface, accent, (cx - facing * 7, head_y - 25), 3)
        elif style == 3:                                                 # horns
            for side in (-1, 1):
                pts = [(cx + side * 9, head_y - 5), (cx + side * 14, head_y - 9), (cx + side * 13, head_y - 19), (cx + side * 7, head_y - 9)]
                pygame.draw.polygon(surface, (232, 226, 206), pts)
                pygame.draw.polygon(surface, armor_dark, pts, 1)
        elif style == 4:                                                 # a brow plate and a wide visor
            pygame.draw.rect(surface, accent, (cx - 11, head_y - 7, 22, 3), border_radius=1)
            pygame.draw.rect(surface, visor_glow, (visor_x - 9, head_y - 2, 18, 4), border_radius=2)
        elif style == 5:                                                 # a gold crown (unlocked by beating the campaign)
            gold, dark = (255, 205, 70), (160, 110, 20)
            base_y = head_y - 10
            pts = [(cx - 9, base_y), (cx - 9, base_y - 8), (cx - 5, base_y - 4), (cx, base_y - 11), (cx + 5, base_y - 4), (cx + 9, base_y - 8), (cx + 9, base_y)]
            pygame.draw.polygon(surface, gold, pts)
            pygame.draw.polygon(surface, dark, pts, 1)
            pygame.draw.circle(surface, (255, 70, 90), (cx, base_y - 3), 2)

    def _draw_emblem(self, surface, x, y, dark, accent):
        """A little badge on the chest (NONE leaves the normal indicator light)."""
        style = EMBLEM_STYLES[self.look["emblem"]][1]
        if style == 0:
            return
        pygame.draw.circle(surface, dark, (x, y), 7)
        if style == 1:                                                   # star
            pts = []
            for i in range(10):
                r = 5.2 if i % 2 == 0 else 2.2
                a = -math.pi / 2 + i * math.pi / 5
                pts.append((x + math.cos(a) * r, y + math.sin(a) * r))
            pygame.draw.polygon(surface, accent, pts)
        elif style == 2:                                                 # lightning bolt
            pygame.draw.polygon(surface, accent, [(x + 1, y - 6), (x - 4, y + 1), (x, y + 1), (x - 1, y + 6), (x + 4, y - 1), (x, y - 1)])
        elif style == 3:                                                 # ring
            pygame.draw.circle(surface, accent, (x, y), 5, 2)
        elif style == 5:                                                 # skull
            pygame.draw.circle(surface, (235, 235, 225), (x, y - 1), 5)
            pygame.draw.rect(surface, (235, 235, 225), (x - 3, y + 2, 6, 4))
            pygame.draw.circle(surface, dark, (x - 2, y - 1), 1)
            pygame.draw.circle(surface, dark, (x + 2, y - 1), 1)
        elif style == 6:                                                 # gem
            pygame.draw.polygon(surface, (120, 255, 230), [(x, y - 6), (x + 5, y - 1), (x, y + 6), (x - 5, y - 1)])
            pygame.draw.polygon(surface, WHITE, [(x, y - 6), (x + 2, y - 1), (x, y + 1), (x - 2, y - 1)])
        else:                                                            # chevrons
            pygame.draw.lines(surface, accent, False, [(x - 4, y - 4), (x, y), (x + 4, y - 4)], 2)
            pygame.draw.lines(surface, accent, False, [(x - 4, y + 1), (x, y + 5), (x + 4, y + 1)], 2)

    def _draw_jetpack(self, surface, sx, sy):
        hip_y = sy - 18
        torso_top = hip_y - 28
        pack_x = sx - self.facing * 15
        pack_rect = pygame.Rect(pack_x - 6, torso_top - 2, 12, 28)
        pygame.draw.rect(surface, (75, 78, 85), pack_rect, border_radius=4)
        pygame.draw.rect(surface, (35, 37, 42), pack_rect, 2, border_radius=4)
        pygame.draw.circle(surface, (120, 200, 255), (pack_x, torso_top + 4), 3)

        if self.is_flying:
            for nozzle_x in (pack_x - 3, pack_x + 3):
                flame_len = random.randint(10, 22)
                colors = JETPACK_FLAME_COLORS
                for i, fc in enumerate(colors):
                    l = flame_len - i * 6
                    if l <= 0:
                        continue
                    pygame.draw.line(surface, fc, (nozzle_x, torso_top + 26), (nozzle_x, torso_top + 26 + l), 3 - i if i < 2 else 1)

    def _leg_pose(self, i):
        """One leg's joint angles (thigh swing, knee bend) for the walk cycle / jump / fall. i = 0 is the near leg, 1 the far leg."""
        if not self.on_ground:
            if self.vy < 0 or self.is_flying:                      # rising: one knee up, the other trailing
                return (0.8, 1.15) if i == 0 else (-0.35, 0.75)
            return (0.3, 0.12) if i == 0 else (-0.3, 0.12)         # falling: legs reaching for the ground
        if abs(self.vx) > 0.15 or abs(math.sin(self.walk_phase)) > 0.02:
            ph = self.walk_phase + i * math.pi
            return 0.62 * math.sin(ph), 0.95 * max(0.0, math.cos(ph))
        return 0.0, 0.0

    def _draw_leg(self, surface, hx, hip_y, facing, i, armor, armor_dark, boot_color, thick):
        """A two-part leg with a knee guard and a boot. Returns how far below the hip the foot ended up."""
        a, k = self._leg_pose(i)
        t1, t2 = 9.0, 9.5
        kx, ky = hx + math.sin(a) * facing * t1, hip_y + math.cos(a) * t1
        sa = a - k
        fx, fy = kx + math.sin(sa) * facing * t2, ky + math.cos(sa) * t2
        shade = armor if i == 0 else darken(armor, 0.22)
        edge = armor_dark
        for (x0, y0), (x1, y1) in (((hx, hip_y), (kx, ky)), ((kx, ky), (fx, fy))):
            pygame.draw.line(surface, edge, (x0, y0), (x1, y1), thick + 2)
        for (x0, y0), (x1, y1) in (((hx, hip_y), (kx, ky)), ((kx, ky), (fx, fy))):
            pygame.draw.line(surface, shade, (x0, y0), (x1, y1), thick)
        pygame.draw.circle(surface, edge, (int(kx), int(ky)), 4)                         # the knee guard
        pygame.draw.circle(surface, shade, (int(kx), int(ky)), 2)
        pygame.draw.rect(surface, boot_color, (int(fx) - 5 + facing * 2, int(fy) - 5, 11, 7), border_radius=3)
        pygame.draw.line(surface, (70, 72, 80), (int(fx) - 3 + facing * 2, int(fy) - 4), (int(fx) + 3 + facing * 2, int(fy) - 4), 1)
        return fy - hip_y

    def _draw_gear_back(self, surface, cx, torso_top, hip_y, head_y, facing, accent, armor, armor_dark):
        """Class gear that sits behind the body: backpacks and scarves."""
        back_x = cx - facing * 15
        if self.cls == "engineer":                                 # a backpack with a drone dock and an antenna
            pygame.draw.rect(surface, armor_dark, (back_x - 7, torso_top - 2, 14, 30), border_radius=4)
            pygame.draw.rect(surface, armor, (back_x - 5, torso_top, 10, 12), border_radius=3)
            pygame.draw.circle(surface, accent, (back_x, torso_top + 19), 4)
            pygame.draw.line(surface, armor_dark, (back_x, torso_top - 2), (back_x - facing * 3, torso_top - 15), 2)
            pygame.draw.circle(surface, (255, 120, 90) if (frame_counter // 20) % 2 == 0 else (110, 40, 30), (back_x - facing * 3, torso_top - 16), 2)
        elif self.cls == "medic":                                   # a med pack with a cross on it
            pygame.draw.rect(surface, (235, 235, 240), (back_x - 7, torso_top, 14, 22), border_radius=4)
            pygame.draw.rect(surface, (220, 50, 60), (back_x - 1, torso_top + 4, 3, 13))
            pygame.draw.rect(surface, (220, 50, 60), (back_x - 5, torso_top + 9, 11, 3))
        elif self.cls == "vanguard":                                # an ammo pack
            pygame.draw.rect(surface, armor_dark, (back_x - 5, torso_top + 2, 10, 20), border_radius=3)
            pygame.draw.rect(surface, accent, (back_x - 5, torso_top + 9, 10, 3))
        elif self.cls == "scout":                                   # a scarf that streams out behind: longer and wavier the faster you go
            run = min(1.0, abs(self.vx) / 5.0) if self.on_ground else 0.5
            pts = []
            for n in range(7):
                t = n / 6.0
                pts.append((cx - facing * (6 + t * (10 + 22 * run)), head_y + 8 + math.sin(frame_counter * 0.35 + t * 5) * (2 + 4 * t) + t * 6))
            pygame.draw.lines(surface, darken(accent, 0.35), False, [(x, y + 2) for x, y in pts], 6)
            pygame.draw.lines(surface, accent, False, pts, 4)
        # (the Guardian carries no pack: it's all front armour)

    def _draw_gear_front(self, surface, cx, torso_top, hip_y, head_y, facing, accent, armor, armor_dark, edge_light):
        """Class gear on the front of the body."""
        if self.cls == "vanguard":                                  # a sash across the chest and a shoulder stripe
            pygame.draw.line(surface, accent, (cx - facing * 11, torso_top + 3), (cx + facing * 11, hip_y - 6), 3)
            pygame.draw.line(surface, armor_dark, (cx - facing * 11, torso_top + 6), (cx + facing * 11, hip_y - 3), 1)
        elif self.cls == "guardian":                                # an extra plate on the shoulder and a belt guard
            pygame.draw.rect(surface, armor, (cx + facing * 6 - 7, torso_top - 5, 14, 9), border_radius=4)
            pygame.draw.rect(surface, accent, (cx + facing * 6 - 7, torso_top - 5, 14, 9), 2, border_radius=4)
            pygame.draw.rect(surface, armor_dark, (cx - 9, hip_y - 9, 18, 8), border_radius=3)
            pygame.draw.rect(surface, accent, (cx - 9, hip_y - 9, 18, 8), 1, border_radius=3)
        elif self.cls == "scout":                                   # straps and a little pouch
            pygame.draw.line(surface, armor_dark, (cx - 12, torso_top + 12), (cx + 12, torso_top + 12), 2)
            pygame.draw.rect(surface, armor_dark, (cx + facing * 6 - 4, hip_y - 10, 8, 7), border_radius=2)
        elif self.cls == "medic":                                   # an armband with a cross
            pygame.draw.rect(surface, (240, 240, 245), (cx - 5, torso_top + 6, 10, 10), border_radius=2)
            pygame.draw.rect(surface, (220, 50, 60), (cx - 1, torso_top + 7, 3, 8))
            pygame.draw.rect(surface, (220, 50, 60), (cx - 4, torso_top + 10, 9, 3))
        elif self.cls == "engineer":                                # a tool belt with pouches
            for off in (-8, 2):
                pygame.draw.rect(surface, armor_dark, (cx + off, hip_y - 10, 7, 8), border_radius=2)
                pygame.draw.line(surface, accent, (cx + off + 1, hip_y - 7), (cx + off + 5, hip_y - 7), 1)

    def _render_body(self, surface, cx, feet_y, facing, dx, dy):
        armor = self.armor_color()
        armor_dark = darken(armor, 0.45)
        accent = self.accent_color()
        boot_color = (25, 25, 28)
        visor_glow = self.visor_color()
        edge_light = lighten(armor, 0.3)
        edge_dark = darken(armor, 0.6)
        helm_light = edge_light
        if self.look["armor"] == 0:                       # STEEL keeps its own hand-picked shading
            armor_dark, edge_light, edge_dark, helm_light = (40, 42, 46), (118, 122, 130), (30, 32, 36), (120, 124, 132)
        thick = 8 if self.cls == "guardian" else 6 if self.cls == "scout" else 7
        pad_r = {"vanguard": 8, "guardian": 10, "scout": 6, "engineer": 8}.get(self.cls, 8)

        # ---- the legs (the planted foot decides how high the hips are, so the feet stay on the ground)
        hip_dx = 6
        if self.on_ground:
            reach = []
            for i in (1, 0):
                a, k = self._leg_pose(i)
                sa = a - k
                reach.append(9.0 * math.cos(a) + 9.5 * math.cos(sa))
            hip_y = feet_y - max(reach)
        else:
            hip_y = feet_y - 17
        idle_bob = 1 if (abs(self.vx) < 0.15 and self.on_ground and (frame_counter // 32) % 2) else 0          # a slow 'breathing' bob when standing
        moving = self.on_ground and abs(self.vx) > 0.15
        self._draw_leg(surface, cx + hip_dx - facing * 1, hip_y, facing, 1, armor, armor_dark, boot_color, thick)
        self._draw_leg(surface, cx - hip_dx - facing * 1, hip_y, facing, 0, armor, armor_dark, boot_color, thick)
        hip_y -= 0
        torso_top = hip_y - 28 + idle_bob
        head_y = torso_top - 11
        self._draw_gear_back(surface, cx, torso_top, hip_y, head_y, facing, accent, armor, armor_dark)

        # ---- the off-hand arm swings against the legs while walking
        sway = -0.6 * math.sin(self.walk_phase) if moving else 0.0
        ang = -0.5 + sway
        sh_x, sh_y = cx, torso_top + 6
        hand_bx, hand_by = sh_x + facing * math.sin(ang) * 13, sh_y + math.cos(ang) * 13
        pygame.draw.line(surface, edge_dark, (sh_x, sh_y), (hand_bx, hand_by), 8)
        pygame.draw.line(surface, armor_dark, (sh_x, sh_y), (hand_bx, hand_by), 6)
        pygame.draw.circle(surface, (30, 32, 36), (int(hand_bx), int(hand_by)), 3)
        if self.cls == "guardian":                                  # the shield plate strapped to that arm
            pygame.draw.rect(surface, armor_dark, (int(hand_bx) - 5, int(hand_by) - 9, 10, 20), border_radius=4)
            pygame.draw.rect(surface, accent, (int(hand_bx) - 5, int(hand_by) - 9, 10, 20), 2, border_radius=4)

        # ---- the torso: a lighter chest, a darker belly, light on the left edge and shade on the right
        torso_rect = pygame.Rect(cx - 13, torso_top, 26, 28)
        pygame.draw.rect(surface, darken(armor, 0.12), torso_rect, border_radius=5)
        pygame.draw.rect(surface, lighten(armor, 0.10), (cx - 13, torso_top, 26, 15), border_radius=5)
        pygame.draw.rect(surface, lighten(armor, 0.10), (cx - 12, torso_top + 8, 24, 7))
        pygame.draw.rect(surface, armor_dark, torso_rect, 2, border_radius=5)
        pygame.draw.rect(surface, accent, (cx - 10, torso_top + 4, 20, 4), border_radius=2)
        pygame.draw.circle(surface, visor_glow, (cx, torso_top + 16), 4)
        pygame.draw.circle(surface, armor_dark, (cx, torso_top + 16), 4, 1)
        pygame.draw.rect(surface, armor_dark, (cx - 13, hip_y - 5, 26, 6), border_radius=2)           # the belt
        pygame.draw.rect(surface, accent, (cx - 3, hip_y - 4, 6, 4), border_radius=1)                  # ...and its buckle
        pygame.draw.line(surface, edge_light, (cx - 11, torso_top + 4), (cx - 11, torso_top + 22), 2)
        pygame.draw.line(surface, edge_dark, (cx + 10, torso_top + 4), (cx + 10, torso_top + 24), 2)
        for vx_ in (-6, -3):                                                                            # two vents on the belly
            pygame.draw.line(surface, armor_dark, (cx + vx_ - 4, torso_top + 22), (cx + vx_ - 4, torso_top + 25), 1)
        for side in (-1, 1):                                                                            # the shoulder pads (a different size for each class)
            pygame.draw.circle(surface, armor, (cx + side * 14, torso_top + 3), pad_r)
            pygame.draw.circle(surface, accent, (cx + side * 14, torso_top + 3), pad_r, 2)
            pygame.draw.circle(surface, edge_light, (cx + side * 14 - 2, torso_top + 1), 2)
        self._draw_gear_front(surface, cx, torso_top, hip_y, head_y, facing, accent, armor, armor_dark, edge_light)

        # ---- the helmet
        helmet_rect = pygame.Rect(cx - 10, head_y - 10, 20, 20)
        pygame.draw.rect(surface, armor, helmet_rect, border_radius=9)
        pygame.draw.rect(surface, armor_dark, helmet_rect, 2, border_radius=9)
        pygame.draw.line(surface, helm_light, (cx - 7, head_y - 8), (cx + 1, head_y - 8), 2)   # highlight on the helmet
        pygame.draw.rect(surface, armor_dark, (cx - 6, head_y + 5, 12, 4), border_radius=2)      # the chin guard
        for vy_ in (-4, 0):                                                                      # cheek vents on the back of the helmet
            pygame.draw.line(surface, armor_dark, (cx - facing * 8, head_y + vy_), (cx - facing * 5, head_y + vy_), 1)
        visor_x = cx + facing * 2
        pygame.draw.rect(surface, visor_glow, (visor_x - 6, head_y - 2, 12, 4), border_radius=2)
        if self.cls == "engineer":                                                               # goggle lens
            pygame.draw.circle(surface, armor_dark, (visor_x + facing * 6, head_y - 1), 5)
            pygame.draw.circle(surface, visor_glow, (visor_x + facing * 6, head_y - 1), 3)
        elif self.cls == "scout":                                                                # a head band
            pygame.draw.line(surface, accent, (cx - 10, head_y - 5), (cx + 10, head_y - 5), 2)
        self._draw_helmet_extras(surface, cx, head_y, facing, visor_x, accent, armor_dark, visor_glow)
        self._draw_emblem(surface, cx, torso_top + 16, armor_dark, accent)

        # ---- the gun arm, extended toward the aim direction (it kicks back a little when you fire)
        recoil = 3 if self.muzzle_flash > 1 else 0
        shoulder_x, shoulder_y = cx, torso_top + 6
        hand_x = shoulder_x + dx * (16 - recoil)
        hand_y = shoulder_y + dy * (16 - recoil)
        pygame.draw.line(surface, edge_dark, (shoulder_x, shoulder_y), (hand_x, hand_y), 9)
        pygame.draw.line(surface, armor_dark, (shoulder_x, shoulder_y), (hand_x, hand_y), 7)
        pygame.draw.circle(surface, (30, 32, 36), (int(hand_x), int(hand_y)), 4)
        self._draw_gun(surface, hand_x, hand_y, dx, dy)

    def _draw_gun(self, surface, hx, hy, dx, dy):
        end_x = hx + dx * 26
        end_y = hy + dy * 26
        perp_x, perp_y = -dy, dx

        if self.weapon == "pistol":
            small_end_x = hx + dx * 14
            small_end_y = hy + dy * 14
            pygame.draw.line(surface, (55, 55, 55), (hx, hy), (small_end_x, small_end_y), 4)
            pygame.draw.circle(surface, YELLOW, (int(small_end_x), int(small_end_y)), 2)

        elif self.weapon == "rapid":
            pygame.draw.line(surface, (65, 65, 65), (hx, hy), (end_x, end_y), 7)
            for off in (-3, 0, 3):
                pygame.draw.circle(surface, (255, 230, 120), (int(end_x + perp_x * off), int(end_y + perp_y * off)), 2)

        elif self.weapon == "spread":
            pygame.draw.line(surface, (75, 55, 35), (hx, hy), (end_x, end_y), 8)
            for off in (-5, 0, 5):
                pygame.draw.circle(surface, ORANGE, (int(end_x + perp_x * off), int(end_y + perp_y * off)), 3)

        elif self.weapon == "laser":
            pygame.draw.line(surface, (35, 35, 45), (hx, hy), (end_x, end_y), 5)
            pygame.draw.circle(surface, (130, 230, 255), (int(end_x), int(end_y)), 5)
            pygame.draw.circle(surface, WHITE, (int(end_x), int(end_y)), 2)

        elif self.weapon == "missile":
            mid_x, mid_y = hx + dx * 14, hy + dy * 14
            pygame.draw.line(surface, (55, 55, 55), (hx, hy), (mid_x, mid_y), 9)
            pygame.draw.circle(surface, (60, 60, 60), (int(mid_x), int(mid_y)), 8)
            pygame.draw.circle(surface, (255, 90, 40), (int(end_x), int(end_y)), 5)

        elif self.weapon == "railgun":
            pygame.draw.line(surface, (50, 50, 60), (hx, hy), (end_x, end_y), 6)
            pygame.draw.circle(surface, (210, 230, 255), (int(end_x), int(end_y)), 4)
            pygame.draw.circle(surface, WHITE, (int(end_x), int(end_y)), 2)

        elif self.weapon == "grenade":
            mid_x, mid_y = hx + dx * 10, hy + dy * 10
            pygame.draw.line(surface, (60, 55, 45), (hx, hy), (mid_x, mid_y), 10)
            pygame.draw.circle(surface, (120, 150, 60), (int(mid_x), int(mid_y)), 7)

        elif self.weapon == "annihilator":
            long_x, long_y = hx + dx * 32, hy + dy * 32
            pygame.draw.line(surface, (40, 20, 45), (hx, hy), (long_x, long_y), 9)
            pygame.draw.line(surface, (255, 70, 230), (hx + dx * 6, hy + dy * 6), (long_x, long_y), 3)
            pygame.draw.circle(surface, WHITE, (int(long_x), int(long_y)), 4)

        elif self.weapon == "flamethrower":
            pygame.draw.line(surface, (55, 50, 50), (hx, hy), (end_x, end_y), 7)
            for i, fc in enumerate([(255, 210, 90), (255, 150, 30), (220, 60, 20)]):
                fx, fy = end_x + dx * i * 5, end_y + dy * i * 5
                pygame.draw.circle(surface, fc, (int(fx), int(fy)), max(2, 6 - i * 2))

        if self.muzzle_flash > 0 and self.weapon != "flamethrower":          # a burst of light at the muzzle for a few frames after each shot
            ml = {"pistol": 14, "grenade": 16}.get(self.weapon, 28)
            mx, my = hx + dx * ml, hy + dy * ml
            size = 3 + 3 * self.muzzle_flash
            col = WEAPON_STATS[self.weapon]["color"]
            star = [(mx + dx * size * 1.7, my + dy * size * 1.7), (mx + perp_x * size * 0.55 + dx * size * 0.3, my + perp_y * size * 0.55 + dy * size * 0.3),
                    (mx - dx * size * 0.4, my - dy * size * 0.4), (mx - perp_x * size * 0.55 + dx * size * 0.3, my - perp_y * size * 0.55 + dy * size * 0.3)]
            pygame.draw.polygon(surface, col, star)
            inner = [(mx + dx * size, my + dy * size), (mx + perp_x * size * 0.25, my + perp_y * size * 0.25), (mx, my), (mx - perp_x * size * 0.25, my - perp_y * size * 0.25)]
            pygame.draw.polygon(surface, WHITE, inner)

    def _draw_rotated(self, surface, sx, sy, angle):
        temp = pygame.Surface((80, 100), pygame.SRCALPHA)
        if self.has_jetpack:
            self._draw_jetpack(temp, 40, 88)
        self._render_body(temp, 40, 88, self.facing, self.last_aim_dx, self.last_aim_dy)
        rotated = pygame.transform.rotate(temp, angle)
        rect = rotated.get_rect(center=(sx, sy - self.height // 2))
        surface.blit(rotated, rect)


# ---------------------------------------------------------------------------
# Enemies
# ---------------------------------------------------------------------------
class Enemy:
    def __init__(self, kind, x, y, difficulty_mult=1.0):
        self.kind = kind
        self.x = x
        self.y = y
        self.alive = True
        self.fire_cooldown = random.randint(30, 90)
        self.state = "chasing"  # bomber only
        self.super_bomb = False # a SUPER BOMBER (see make_super_bomber)
        self.fuse_timer = 0
        self.hop_phase = random.uniform(0, math.tau)
        self.barrel_angle = math.pi  # turrets default to aiming left; corrected on first update
        self.mult = difficulty_mult
        self.hit_flash = 0
        self.awake = True                      # enemies placed by a level start ASLEEP (see build_enemies_for_level)
        self.group = None                      # which "fight" it belongs to: the whole group wakes together
        self.wake_range = WAKE_RANGE.get(kind, 560)
        self.flying = kind in FLYING_KINDS
        self.hover_y = y             # flyers: the height they cruise at
        self.protect_timer = 0       # > 0 while a shield drone is protecting this enemy
        self.anim = random.uniform(0, math.tau)
        self.elite = None            # an elite's modifier (see ELITE_INFO)
        self.since_hit = 0           # frames since it was last hurt (for REGEN)
        self.miniboss = False
        self.variant = None
        self.name = ""
        self.mode = "idle"           # used by the newer enemy types' little state machines
        self.mode_timer = 0
        self.dive_vx = self.dive_vy = 0.0

        if kind == "walker":
            self.width, self.height = 28, 44
            self.hp = self.max_hp = int(30 * difficulty_mult)
            self.speed = 1.4 * difficulty_mult
            self.dir = random.choice([-1, 1])
        elif kind == "turret":
            self.width, self.height = 30, 34
            self.hp = self.max_hp = int(45 * difficulty_mult)
            self.speed = 0
        elif kind == "bomber":
            self.width, self.height = 26, 30
            self.hp = self.max_hp = int(15 * difficulty_mult)
            self.speed = 1.8 * difficulty_mult
        elif kind == "shielded":
            self.width, self.height = 30, 46
            self.hp = self.max_hp = int(40 * difficulty_mult)
            self.speed = 1.1 * difficulty_mult
            self.dir = random.choice([-1, 1])
        elif kind == "jumper":
            self.width, self.height = 26, 38
            self.hp = self.max_hp = int(22 * difficulty_mult)
            self.speed = 2.0 * difficulty_mult
        elif kind == "sniper":
            self.width, self.height = 26, 42
            self.hp = self.max_hp = int(26 * difficulty_mult)
            self.speed = 1.3 * difficulty_mult
            self.dir = random.choice([-1, 1])
        elif kind == "medic":
            self.width, self.height = 26, 40
            self.hp = self.max_hp = int(24 * difficulty_mult)
            self.speed = 1.5 * difficulty_mult
            self.heal_pulse = 0
        elif kind == "drone":          # flies high above you and drops bombs
            self.width, self.height = 34, 22
            self.hp = self.max_hp = int(24 * difficulty_mult)
            self.speed = 1.7 * difficulty_mult
        elif kind == "wasp":           # circles, then dives at you
            self.width, self.height = 26, 18
            self.hp = self.max_hp = int(14 * difficulty_mult)
            self.speed = min(2.4 * difficulty_mult, 5.0)
            self.mode = "circle"
        elif kind == "gunship":        # a tough flyer that fires spreads downward
            self.width, self.height = 66, 30
            self.hp = self.max_hp = int(70 * difficulty_mult)
            self.speed = 1.0 * difficulty_mult
        elif kind == "splitter":       # when it dies it splits into two small fast ones
            self.width, self.height = 34, 40
            self.hp = self.max_hp = int(40 * difficulty_mult)
            self.speed = 1.2 * difficulty_mult
        elif kind == "splitlet":       # one half of a dead splitter (does not split again)
            self.width, self.height = 20, 24
            self.hp = self.max_hp = int(12 * difficulty_mult)
            self.speed = 2.6 * difficulty_mult
        elif kind == "blinker":        # vanishes and reappears behind you
            self.width, self.height = 26, 44
            self.hp = self.max_hp = int(30 * difficulty_mult)
            self.speed = 1.5 * difficulty_mult
            self.dir = random.choice([-1, 1])
        elif kind == "miniboss":       # (setup_miniboss fills in the details for its variant)
            self.width, self.height = 58, 80
            self.hp = self.max_hp = int(270 * difficulty_mult)
            self.speed = 1.5
            self.dir = 1
        elif kind == "sapper":         # its shots switch your jetpack off
            self.width, self.height = 28, 44
            self.hp = self.max_hp = int(26 * difficulty_mult)
            self.speed = 1.2 * difficulty_mult
            self.dir = random.choice([-1, 1])
        elif kind == "laserturret":    # swings round to face you, locks on, and fires a beam: step out of the red line!
            self.width, self.height = 34, 40
            self.hp = self.max_hp = int(60 * difficulty_mult)
            self.speed = 0
            self.beam_state = "idle"
            self.beam_timer = 0
            self.beam_cd = random.randint(40, 110)
            self.beam_angle = random.choice((0.0, math.pi))
        elif kind == "shield_drone":   # makes nearby enemies take 75% less damage - shoot it first!
            self.width, self.height = 30, 30
            self.hp = self.max_hp = int(30 * difficulty_mult)
            self.speed = 1.5 * difficulty_mult
        self.hp = self.max_hp = max(1, int(self.max_hp * dcfg()["enemy_hp"]))       # EASY / NORMAL / HARD / IMPOSSIBLE
        self.speed *= dcfg().get("enemy_speed", 1.0)

    def get_rect(self):
        return pygame.Rect(self.x - self.width // 2, self.y - self.height, self.width, self.height)

    def make_super_bomber(self):
        """Turn a bomber into a SUPER BOMBER: bigger, tougher, slower, and its bomb blows up the whole screen."""
        self.super_bomb = True
        self.width, self.height = 34, 38
        self.hp = self.max_hp = int(self.max_hp * 2.6)
        self.speed *= 0.75

    def make_elite(self, affix):
        """Turn this enemy into an elite: double health, a bit bigger, plus a modifier."""
        self.elite = affix
        self.hp = self.max_hp = int(self.max_hp * 2)
        self.width, self.height = int(self.width * 1.1), int(self.height * 1.1)
        if affix == "swift":
            self.speed *= 1.45

    def setup_miniboss(self, variant):
        self.miniboss, self.variant, self.name = True, variant, MINIBOSS_NAMES[variant]
        m = self.mult
        if variant == "ravager":
            self.width, self.height = 58, 80
            hp, self.speed = 30 * m * 9, min(1.5 * m, 3.2)
        elif variant == "artillery":
            self.width, self.height = 72, 70
            hp, self.speed = 30 * m * 10, min(0.8 * m, 1.6)
        else:
            self.width, self.height = 112, 46
            hp, self.speed = 30 * m * 8, min(1.3 * m, 2.4)
            self.flying, self.hover_y, self.y = True, 150, 150
        self.hp = self.max_hp = int(hp)
        self.wake_range = 720
        self.dir = 1

    def update(self, players, bullets, explosions, enemies=None, patrol_range=None):
        if not self.alive:
            return
        target = nearest_target(self.x, self.y, players)
        if self.protect_timer > 0:
            self.protect_timer -= 1
        if self.hit_flash > 0:
            self.hit_flash -= 1
        if self.elite == "regen":                                    # heals if you stop hitting it for 1.5 seconds
            self.since_hit += 1
            if self.since_hit > 90 and self.hp < self.max_hp and frame_counter % 8 == 0:
                self.hp = min(self.max_hp, self.hp + 1)
        elif self.elite == "swift" and self.fire_cooldown > 0 and frame_counter % 2 == 0:
            self.fire_cooldown -= 1                                  # fires about 1.5x as often
        handler = getattr(self, "_update_" + self.kind, None)
        if handler is not None:              # the newer enemy types each have their own _update_<kind> method
            handler(target, players, bullets, explosions, enemies if enemies is not None else [])
            if self.fire_cooldown > 0:
                self.fire_cooldown -= 1
            return

        if self.kind == "walker":
            self.x += self.speed * self.dir
            if patrol_range and abs(self.x - patrol_range[0]) > patrol_range[1]:
                self.dir *= -1
            if self.fire_cooldown <= 0 and abs(target.x - self.x) < 380 and abs(target.y - self.y) < 60:
                direction = 1 if target.x > self.x else -1
                bullets.append(Bullet(self.x, self.y - self.height // 2, direction, 0, 8, 8, RED, "enemy"))
                self.fire_cooldown = 80

        elif self.kind == "turret":
            self.barrel_angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
            if self.fire_cooldown <= 0 and distance(self.x, self.y, target.x, target.y) < 420:
                angle = self.barrel_angle
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 10, 7, PURPLE, "enemy"))
                self.fire_cooldown = 100

        elif self.kind == "bomber" and self.super_bomb:
            self._update_super_bomber(target, players)
            return

        elif self.kind == "bomber":
            d = distance(self.x, self.y, target.x, target.y)
            if self.state == "chasing":
                if d < BOMBER_TRIGGER_RANGE:
                    self.state = "priming"
                    self.fuse_timer = BOMBER_FUSE_FRAMES
                else:
                    direction = 1 if target.x > self.x else -1
                    self.x += self.speed * direction
            elif self.state == "priming":
                if d > BOMBER_TRIGGER_RANGE * 1.4:
                    self.state = "chasing"
                else:
                    self.fuse_timer -= 1
                    if self.fuse_timer % 12 == 0:
                        play_sound("beep", self.x)
                    if self.fuse_timer <= 0:
                        explosions.append(Explosion(self.x, self.y - self.height // 2))
                        self.alive = False
                        for p in players:
                            if p.state == "normal" and distance(self.x, self.y, p.x, p.y) < BOMBER_EXPLOSION_RADIUS:
                                p.take_hit(BOMBER_EXPLOSION_DAMAGE)
                        return

        elif self.kind == "shielded":
            self.x += self.speed * self.dir
            if patrol_range and abs(self.x - patrol_range[0]) > patrol_range[1]:
                self.dir *= -1
            if self.fire_cooldown <= 0 and abs(target.x - self.x) < 340 and abs(target.y - self.y) < 60:
                direction = 1 if target.x > self.x else -1
                bullets.append(Bullet(self.x, self.y - self.height // 2, direction, 0, 9, 7, PURPLE, "enemy"))
                self.fire_cooldown = 95

        elif self.kind == "jumper":
            direction = 1 if target.x > self.x else -1
            self.x += self.speed * direction
            self.hop_phase += 0.15

        elif self.kind == "sniper":
            d = distance(self.x, self.y, target.x, target.y)
            self.dir = 1 if target.x > self.x else -1
            if d < 220:
                self.x -= self.speed * self.dir  # retreat to keep range
            elif d > 400:
                self.x += self.speed * self.dir  # close in if too far
            if self.fire_cooldown <= 0 and 150 < d < 520:
                angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 18, 11, (200, 220, 255), "enemy"))
                self.fire_cooldown = 130

        elif self.kind == "medic":
            self.heal_pulse += 0.2
            ally = None
            if enemies:
                best_d = None
                for other in enemies:
                    if other is self or not other.alive or other.kind == "medic":
                        continue
                    if other.hp < other.max_hp:
                        d = distance(self.x, self.y, other.x, other.y)
                        if d < 260 and (best_d is None or d < best_d):
                            ally = other
                            best_d = d
            if ally is not None:
                d = distance(self.x, self.y, ally.x, ally.y)
                if d > 40:
                    direction = 1 if ally.x > self.x else -1
                    self.x += self.speed * direction
                else:
                    ally.hp = min(ally.max_hp, ally.hp + 0.4)
            else:
                direction = 1 if target.x > self.x else -1
                self.x -= self.speed * 0.5 * direction  # drift away from the fight when no one needs healing

        if self.fire_cooldown > 0:
            self.fire_cooldown -= 1

    def take_damage(self, amount, from_dx=None):
        if self.kind == "blinker" and self.mode == "fade_out":
            return                                   # faded out: nothing can touch it
        if self.kind == "shielded" and from_dx is not None:
            frontal = (from_dx > 0 and self.dir < 0) or (from_dx < 0 and self.dir > 0)
            if frontal:
                amount *= 0.2
        if self.protect_timer > 0:
            amount *= 0.25                           # a shield drone is protecting it
        if self.elite == "armored":
            amount *= 0.5
        add_damage_popup(self, min(amount, max(0, self.hp)), self.x, self.y - self.height - 4)
        self.since_hit = 0
        self.awake = True                            # being shot wakes it up
        self.hp -= amount
        self.hit_flash = 5
        spawn_sparks(self.x, self.y - self.height // 2, (255, 230, 160), 4, 3.5, 12)
        play_sound("hit", self.x)
        if self.hp <= 0:
            self.hp = 0
            was_alive = self.alive
            self.alive = False
            if was_alive and self.super_bomb and random.random() < SUPER_BOMB_DROP:   # stopped in time: it might leave its bomb for you
                pickups.append(Pickup(self.x, self.y - self.height // 2, "superbomb"))
            fx_enemy_death(self)
            if was_alive:
                award_kill(self)
            if was_alive and self.miniboss:
                miniboss_death(self)
            if was_alive and self.elite:
                elite_death(self)
            if was_alive and self.kind == "splitter":
                play_sound("split", self.x)
                for side in (-1, 1):                 # split into two small, fast halves
                    half = Enemy("splitlet", self.x + side * 12, self.y, self.mult)
                    half.dir = side
                    spawn_queue.append(half)

    def draw(self, surface, cam_x):
        if not self.alive:
            return
        sx = int(self.x - cam_x)
        y_offset = -abs(math.sin(self.hop_phase)) * 16 if self.kind == "jumper" else 0
        sy = int(self.y + y_offset)
        draw_shadow(surface, sx, self.width + 10, GROUND_Y - self.y)

        painter = getattr(self, "_draw_" + self.kind)                  # every kind of machine has its own painter
        if self.kind in LIT_ENEMIES and not self.miniboss:
            draw_lit_sprite(surface, sx, sy, painter)                 # (painted, then lit like real metal)
        else:
            painter(surface, sx, sy)

        self._draw_glows(surface, sx, sy)
        if self.hit_flash > 0:                       # flashes white when hit
            fw, fh = self.width + 8, self.height + 8
            fl = cached(("eflash", fw, fh, self.hit_flash), lambda: _flash_surface(fw, fh, 26 * self.hit_flash))
            surface.blit(fl, (sx - fw // 2, sy - self.height - 4), special_flags=pygame.BLEND_RGBA_ADD)

        if self.protect_timer > 0:                   # a blue bubble while a shield drone protects it
            r = max(self.width, self.height) // 2 + 6
            bubble = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(bubble, (120, 190, 255, 60), (r, r), r)
            pygame.draw.circle(bubble, (170, 225, 255, 190), (r, r), r, 2)
            surface.blit(bubble, (sx - r, sy - self.height // 2 - r))

        bar_w = max(self.width, 70) if self.miniboss else self.width
        bar_col = ELITE_INFO[self.elite]["color"] if self.elite else RED
        pygame.draw.rect(surface, DARK_GRAY, (sx - bar_w // 2, sy - self.height - 10, bar_w, 4))
        fill = int(bar_w * (self.hp / self.max_hp))
        pygame.draw.rect(surface, bar_col, (sx - bar_w // 2, sy - self.height - 10, fill, 4))
        if self.elite:
            if self.elite == "armored":
                pygame.draw.rect(surface, bar_col, (sx - self.width // 2 - 2, sy - self.height - 2, self.width + 4, self.height + 4), 2, border_radius=6)
            draw_text(surface, ELITE_INFO[self.elite]["tag"], font_tiny, bar_col, (sx, sy - self.height - 28), center=True, outline=True)
        elif self.miniboss:
            draw_text(surface, self.name, font_tiny, (255, 210, 120), (sx, sy - self.height - 28), center=True, outline=True)

    def _draw_glows(self, surface, sx, sy):
        """Little lights on each enemy: eyes, cores and lenses glow, so they stand out in the dark."""
        k = self.kind
        if self.elite:                                               # an elite's pulsing aura
            draw_glow(surface, sx, sy - self.height // 2, max(self.width, self.height) // 2 + 16, ELITE_INFO[self.elite]["color"], 0.40 + 0.12 * math.sin(frame_counter / 7 + self.anim))
        if k == "miniboss":
            draw_glow(surface, sx, sy - self.height // 2, max(self.width, self.height) // 2 + 14, (255, 70, 50), 0.22)
        if k == "walker":
            draw_glow(surface, sx + (3 if self.dir > 0 else -3), sy - self.height - 2, 11, (255, 60, 40), 0.7)
        elif k == "turret":
            draw_glow(surface, sx, sy - 20, 13, (255, 90, 210), 0.65)
        elif k == "bomber" and self.super_bomb:
            draw_glow(surface, sx, sy - self.height // 2, 22, (255, 255, 255) if (self.state == "priming" and self.fuse_timer % 8 < 4) else (255, 80, 40), 0.8)
            if self.state == "priming":                                  # the countdown, big, over its head
                draw_text(surface, str(max(1, (self.fuse_timer + 59) // 60)), font_big, (255, 220, 80), (sx, sy - self.height - 58), center=True, outline=True)
            else:
                draw_text(surface, "SUPER", font_tiny, (255, 200, 70), (sx, sy - self.height - 28), center=True, outline=True)
        elif k == "bomber":
            draw_glow(surface, sx, sy - self.height // 2, 15, (255, 255, 255) if (self.state == "priming" and self.fuse_timer % 8 < 4) else (90, 255, 130), 0.7)
        elif k == "shielded":
            draw_glow(surface, sx, sy - self.height + 10, 11, (120, 180, 255), 0.6)
        elif k == "jumper":
            draw_glow(surface, sx, sy - self.height // 2 - 2, 11, (255, 255, 120), 0.6)
        elif k == "sniper":
            draw_glow(surface, sx, sy - self.height - 4, 11, (150, 200, 255), 0.6)
        elif k == "medic":
            draw_glow(surface, sx, sy - self.height - 4, 15, (140, 255, 160), 0.6)
        elif k == "drone":
            draw_glow(surface, sx, sy - 11, 11, (255, 60, 50), 0.7)
        elif k == "wasp":
            draw_glow(surface, sx + 9, sy - 11, 9, (255, 60, 40), 0.7)
        elif k == "gunship":
            draw_glow(surface, sx, sy - 22, 17, (255, 170, 60), 0.55)
        elif k == "shield_drone":
            draw_glow(surface, sx, sy - 15, 24, (90, 160, 255), 0.7)
        elif k == "sapper":
            draw_glow(surface, sx, sy - 54, 14, (90, 230, 255), 0.7)
        elif k in ("splitter", "splitlet"):
            draw_glow(surface, sx, sy - self.height // 2, 20, (70, 220, 170), 0.3)
        elif k == "blinker" and self.mode in ("idle", "fade_in"):
            draw_glow(surface, sx, sy - 38, 14, (255, 240, 120), 0.5)

    # ------------------------------------------------------------------
    # The newer enemy types: one _update_<kind> and one _draw_<kind> each
    # ------------------------------------------------------------------
    def _update_drone(self, target, players, bullets, explosions, enemies):
        """Hovers above you, swaying side to side, and drops a bomb when it is overhead."""
        self.anim += 0.3
        want_x = target.x + math.sin(self.anim * 0.18 + self.hop_phase) * 160
        self.x += clamp(want_x - self.x, -self.speed, self.speed)
        self.y = self.hover_y + math.sin(self.anim * 0.12) * 14
        if self.fire_cooldown <= 0 and abs(target.x - self.x) < 70 and target.y > self.y:
            bomb = Bullet(self.x, self.y, 0, 1, 18, 3, (255, 140, 40), "enemy", style="dropbomb")
            bomb.radius = 7
            bullets.append(bomb)
            self.fire_cooldown = 120

    def _update_wasp(self, target, players, bullets, explosions, enemies):
        """Circles above you, shakes to warn you, dives straight at you, then flies back up."""
        self.anim += 0.5
        if self.mode in ("idle", "circle"):
            self.mode = "circle"
            ang = self.anim * 0.07 + self.hop_phase
            tx = target.x + math.cos(ang) * 230
            ty = self.hover_y + math.sin(ang * 1.7) * 40
            self.x += clamp(tx - self.x, -self.speed * 1.5, self.speed * 1.5)
            self.y += clamp(ty - self.y, -self.speed, self.speed)
            self.mode_timer += 1
            if self.mode_timer > 140 + int(self.hop_phase * 10) and abs(target.x - self.x) < 520:
                self.mode, self.mode_timer = "telegraph", 22
                play_sound("wasp_warn", self.x)
        elif self.mode == "telegraph":                # shaking in place: a warning
            self.mode_timer -= 1
            self.x += random.uniform(-1.5, 1.5)
            if self.mode_timer <= 0:
                dx, dy = target.x - self.x, (target.y - 22) - self.y
                d = math.hypot(dx, dy) or 1
                self.dive_vx, self.dive_vy = dx / d * 6.5, dy / d * 6.5
                self.mode, self.mode_timer = "dive", 0
                play_sound("dive", self.x)
        elif self.mode == "dive":
            self.x += self.dive_vx
            self.y += self.dive_vy
            self.mode_timer += 1
            if self.y >= GROUND_Y - 4 or self.mode_timer > 70:
                self.y = min(self.y, GROUND_Y)
                self.mode, self.mode_timer = "retreat", 0
        elif self.mode == "retreat":
            self.y += clamp(self.hover_y - self.y, -4, 4)
            self.x += clamp(target.x - self.x, -1.5, 1.5)
            if abs(self.y - self.hover_y) < 6:
                self.mode, self.mode_timer = "circle", 0

    def _update_gunship(self, target, players, bullets, explosions, enemies):
        """Cruises back and forth above you and fires a 3-shot spread down at you."""
        self.anim += 0.2
        want_x = target.x + math.sin(self.anim * 0.05 + self.hop_phase) * 240
        self.x += clamp(want_x - self.x, -self.speed, self.speed)
        self.y = self.hover_y + math.sin(self.anim * 0.1) * 8
        if self.fire_cooldown <= 0 and abs(target.x - self.x) < 520:
            base = math.atan2((target.y - 25) - (self.y - 8), target.x - self.x)
            for off in (-0.28, 0, 0.28):
                bullets.append(Bullet(self.x, self.y - 8, math.cos(base + off), math.sin(base + off), 9, 6.5, (255, 150, 60), "enemy"))
            self.fire_cooldown = 130

    def _update_miniboss(self, target, players, bullets, explosions, enemies):
        v = self.variant or "ravager"
        self.anim += 0.15
        aim = math.atan2((target.y - 25) - (self.y - self.height // 2), target.x - self.x)
        if v == "ravager":              # walks at you, winds up (flashes), then CHARGES straight through
            if self.mode == "idle":
                self.dir = 1 if target.x > self.x else -1
                self.x += self.dir * self.speed
                self.mode_timer += 1
                if self.mode_timer > 140 and abs(target.x - self.x) < 460:
                    self.mode, self.mode_timer = "windup", 28
                    play_sound("boss_warn", self.x)
            elif self.mode == "windup":
                self.mode_timer -= 1
                if self.mode_timer <= 0:
                    self.mode, self.mode_timer = "charge", 45
                    self.dive_vx = self.dir * min(self.speed * 3.0, 9.0)
            else:
                self.x += self.dive_vx
                self.mode_timer -= 1
                if self.mode_timer % 4 == 0:
                    spawn_smoke(self.x, self.y - 6, 1, 6, 0.5)
                if self.mode_timer <= 0:
                    self.mode, self.mode_timer = "idle", 0
        elif v == "artillery":          # lumbers toward you, then fires volleys of 5 shells
            self.dir = 1 if target.x > self.x else -1
            if abs(target.x - self.x) > 380:
                self.x += self.dir * self.speed
            if self.fire_cooldown <= 0 and abs(target.x - self.x) < 640:
                for off in (-0.4, -0.2, 0, 0.2, 0.4):
                    bullets.append(Bullet(self.x + self.dir * 30, self.y - 52, math.cos(aim + off), math.sin(aim + off), 10, 6.5, (255, 140, 60), "enemy"))
                play_sound("enemy_shoot", self.x, 1.3)
                self.fire_cooldown = 100
        else:                           # the warship sweeps over you, dropping bombs and firing a fan of shots downward
            want_x = target.x + math.sin(self.anim * 0.04 + self.hop_phase) * 280
            self.x += clamp(want_x - self.x, -self.speed, self.speed)
            self.y = self.hover_y + math.sin(self.anim * 0.1) * 10
            self.mode_timer += 1
            if self.mode_timer % 80 == 0 and abs(target.x - self.x) < 200:
                for off in (-30, 0, 30):
                    bomb = Bullet(self.x + off, self.y, 0, 1, 16, 3, (255, 140, 40), "enemy", style="dropbomb")
                    bomb.radius = 7
                    bullets.append(bomb)
            if self.fire_cooldown <= 0 and abs(target.x - self.x) < 560:
                base = math.atan2((target.y - 25) - (self.y - 8), target.x - self.x)
                for off in (-0.45, -0.22, 0, 0.22, 0.45):
                    bullets.append(Bullet(self.x, self.y - 8, math.cos(base + off), math.sin(base + off), 9, 6.5, (255, 150, 60), "enemy"))
                self.fire_cooldown = 150

    def _draw_miniboss(self, surface, sx, sy):
        v, w, h = self.variant or "ravager", self.width, self.height
        flash = self.mode == "windup" and (self.mode_timer // 3) % 2 == 0
        body = (255, 235, 220) if flash else (112, 46, 52)
        trim = (255, 200, 150) if flash else (176, 84, 70)
        if v == "ravager":
            lean = 6 if self.mode == "charge" else 0
            pygame.draw.rect(surface, body, (sx - w // 2, sy - h + 22, w, h - 22), border_radius=8)
            pygame.draw.rect(surface, trim, (sx - w // 2, sy - h + 22, w, h - 22), 3, border_radius=8)
            pygame.draw.rect(surface, body, (sx - 20 + self.dir * lean, sy - h, 40, 30), border_radius=8)
            pygame.draw.rect(surface, trim, (sx - 20 + self.dir * lean, sy - h, 40, 30), 3, border_radius=8)
            for side in (-1, 1):
                pygame.draw.polygon(surface, trim, [(sx + side * 16, sy - h + 2), (sx + side * 30, sy - h - 16), (sx + side * 24, sy - h + 12)])
                pygame.draw.rect(surface, (60, 30, 34), (sx + side * 16 - 7, sy - 20, 14, 20))
            pygame.draw.rect(surface, (255, 70, 50), (sx - 12 + self.dir * (4 + lean), sy - h + 10, 24, 7))
        elif v == "artillery":
            pygame.draw.rect(surface, (50, 40, 44), (sx - w // 2, sy - 20, w, 20), border_radius=6)
            for i in range(5):
                pygame.draw.circle(surface, (90, 80, 84), (sx - w // 2 + 10 + i * 13, sy - 10), 7)
            pygame.draw.rect(surface, body, (sx - w // 2 + 6, sy - 46, w - 12, 30), border_radius=7)
            pygame.draw.rect(surface, trim, (sx - w // 2 + 6, sy - 46, w - 12, 30), 3, border_radius=7)
            pygame.draw.rect(surface, body, (sx - 18, sy - 66, 36, 24), border_radius=8)
            pygame.draw.rect(surface, (70, 60, 64), (sx + (4 if self.dir > 0 else -46), sy - 58, 42, 9), border_radius=3)
            pygame.draw.circle(surface, (255, 80, 60), (sx, sy - 54), 5)
        else:
            pygame.draw.ellipse(surface, body, (sx - w // 2, sy - h, w, h - 8))
            pygame.draw.ellipse(surface, trim, (sx - w // 2, sy - h, w, h - 8), 3)
            pygame.draw.rect(surface, (60, 54, 66), (sx - 22, sy - 12, 44, 12), border_radius=4)
            for side in (-1, 1):
                pygame.draw.rect(surface, (70, 64, 78), (sx + side * 40 - 9, sy - h + 12, 18, 14), border_radius=4)
                draw_glow(surface, sx + side * 40, sy - h + 28, 12, (255, 150, 60), 0.6)
            pygame.draw.circle(surface, (255, 70, 50), (sx, sy - h // 2 - 4), 6)

    def _update_splitter(self, target, players, bullets, explosions, enemies):
        """A wobbly blob that just walks at you. Kill it and you get two more, smaller and faster."""
        self.hop_phase += 0.12
        self.x += self.speed * (1 if target.x > self.x else -1)

    _update_splitlet = _update_splitter

    def _update_blinker(self, target, players, bullets, explosions, enemies):
        """Walks up to you, flickers out (can't be hurt), and reappears on the OTHER side of you with a shot."""
        self.anim += 0.2
        if self.mode == "idle":
            direction = 1 if target.x > self.x else -1
            self.dir = direction
            if abs(target.x - self.x) > 160:
                self.x += self.speed * direction
            self.mode_timer += 1
            if self.mode_timer > 140:
                self.mode, self.mode_timer = "fade_out", 22
        elif self.mode == "fade_out":
            self.mode_timer -= 1
            if self.mode_timer <= 0:
                side = -1 if self.x > target.x else 1
                low = cam_x + 30
                if boss_active:
                    low = max(low, current_level["arena_left"] + 30)
                self.x = clamp(target.x + side * random.randint(110, 170), low, current_level["width"] - 30)
                self.mode, self.mode_timer = "fade_in", 26
                play_sound("blink", self.x)
        elif self.mode == "fade_in":
            self.mode_timer -= 1
            self.dir = 1 if target.x > self.x else -1
            if self.mode_timer == 10:
                angle = math.atan2((target.y - 25) - (self.y - self.height // 2), target.x - self.x)
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 11, 7, (190, 120, 255), "enemy"))
            if self.mode_timer <= 0:
                self.mode, self.mode_timer = "idle", 0

    def _update_super_bomber(self, target, players):
        """Walks toward you. When you're within SUPER_BOMB_TRIGGER_X side to side (it sees you even up in the air!), it stops and
        counts down. If it reaches zero: SUPER_BOMB_BLAST - the whole screen. Once it starts, it doesn't stop: kill it!"""
        if self.state == "chasing":
            if abs(target.x - self.x) < SUPER_BOMB_TRIGGER_X:
                self.state, self.fuse_timer = "priming", SUPER_BOMB_FUSE
                show_notice("SUPER BOMB!  Kill it before the countdown ends - it will blow up the WHOLE SCREEN!", 200)
                play_sound("boss_warn", self.x)
            else:
                self.x += self.speed * (1 if target.x > self.x else -1)
        elif self.state == "priming":
            self.fuse_timer -= 1
            every = 30 if self.fuse_timer > 90 else 15 if self.fuse_timer > 40 else 6      # beeps faster and faster
            if self.fuse_timer % every == 0:
                play_sound("beep", self.x)
            if self.fuse_timer <= 0:
                self.alive = False
                self.state = "exploded"
                super_bomb_blast(self.x, self.y - self.height // 2, by=None)

    def _update_sapper(self, target, players, bullets, explosions, enemies):
        """Keeps its distance and fires EMP orbs. An EMP hit switches your jetpack off (and drains it), jams your gun and slows you down."""
        d = distance(self.x, self.y, target.x, target.y)
        self.dir = 1 if target.x > self.x else -1
        if d < 200:
            self.x -= self.speed * self.dir
        elif d > 380:
            self.x += self.speed * self.dir
        if self.fire_cooldown <= 0 and 150 < d < 520:
            angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
            orb = Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 4, EMP_ORB_SPEED, (90, 230, 255), "enemy", style="emp")
            orb.radius = 8
            bullets.append(orb)
            self.fire_cooldown = 150

    def beam_origin(self):
        return self.x, self.y - self.height * 0.62

    def beam_end(self):
        ox, oy = self.beam_origin()
        return ox + math.cos(self.beam_angle) * LASER_BEAM_LENGTH, oy + math.sin(self.beam_angle) * LASER_BEAM_LENGTH

    def _update_laserturret(self, target, players, bullets, explosions, enemies):
        """LASER TURRET: it swings toward you, then CHARGES (a thin red warning line follows you, then freezes), then FIRES a beam for about half a second."""
        ox, oy = self.beam_origin()
        want = math.atan2(target.y - 25 - oy, target.x - ox)
        d = distance(self.x, self.y, target.x, target.y)
        if self.beam_state == "idle":
            self.beam_angle = turn_toward(self.beam_angle, want, 0.05)
            self.beam_cd -= 1
            if self.beam_cd <= 0 and d < 560:
                self.beam_state, self.beam_timer = "charging", 58
                play_sound("wasp_warn", self.x)
        elif self.beam_state == "charging":
            self.beam_timer -= 1
            if self.beam_timer > 24:                          # it keeps tracking you at first...
                self.beam_angle = turn_toward(self.beam_angle, want, 0.04)
            if self.beam_timer <= 0:                          # ...then the aim LOCKS: that's your cue to move
                self.beam_state, self.beam_timer = "firing", 26
                play_sound("shoot_laser", self.x)
        elif self.beam_state == "firing":
            self.beam_timer -= 1
            ex, ey = self.beam_end()
            for p in players:
                if p.state == "normal" and point_segment_distance(p.x, p.y - 25, ox, oy, ex, ey) < 15:
                    p.take_hit(LASER_BEAM_DAMAGE)
            if self.beam_timer <= 0:
                self.beam_state, self.beam_cd = "idle", random.randint(110, 170)

    def _update_shield_drone(self, target, players, bullets, explosions, enemies):
        """Floats over the nearest enemy and makes everything within SHIELD_DRONE_RADIUS take 75% less damage."""
        self.anim += 0.15
        ally, best = None, 520
        for other in enemies:
            if other is self or not other.alive or other.kind == "shield_drone":
                continue
            d = distance(self.x, self.y, other.x, other.y)
            if d < best:
                ally, best = other, d
        if ally is not None:
            self.x += clamp(ally.x - self.x, -self.speed, self.speed)
        self.y = self.hover_y + math.sin(self.anim) * 10
        for other in enemies:
            if other is not self and other.alive and other.kind != "shield_drone":
                if distance(self.x, self.y, other.x, other.y - other.height // 2) < SHIELD_DRONE_RADIUS:
                    other.protect_timer = 4

    def _draw_drone(self, surface, sx, sy):
        cy = sy - 11
        pygame.draw.ellipse(surface, (45, 50, 66), (sx - 17, cy - 8, 34, 16))
        pygame.draw.ellipse(surface, (95, 105, 135), (sx - 12, cy - 12, 24, 14))
        pygame.draw.circle(surface, (255, 60, 50), (sx, cy), 4)
        span = 12 if int(self.anim) % 2 else 8
        for side in (-1, 1):
            tip = (sx + side * 20, cy - 8)
            pygame.draw.line(surface, (30, 32, 40), (sx + side * 8, cy - 4), tip, 3)
            pygame.draw.line(surface, (190, 200, 220), (tip[0] - span, tip[1] - 3), (tip[0] + span, tip[1] - 3), 2)
        pygame.draw.line(surface, (255, 150, 40), (sx, cy + 8), (sx, cy + 12), 3)

    def _draw_wasp(self, surface, sx, sy):
        cy = sy - 9
        warn = self.mode == "telegraph" and (self.mode_timer // 3) % 2 == 0
        body = (255, 255, 255) if warn else (235, 190, 40)
        flap = 6 if int(self.anim) % 2 else 3
        wing = pygame.Surface((22, 16), pygame.SRCALPHA)
        pygame.draw.ellipse(wing, (200, 230, 255, 150), (0, 0, 22, flap * 2))
        surface.blit(wing, (sx - 22, cy - 14))
        surface.blit(wing, (sx, cy - 14))
        pygame.draw.ellipse(surface, body, (sx - 13, cy - 7, 26, 14))
        for off in (-6, 0, 6):
            pygame.draw.line(surface, (30, 25, 10), (sx + off, cy - 6), (sx + off, cy + 5), 3)
        pygame.draw.polygon(surface, (60, 50, 20), [(sx - 13, cy - 2), (sx - 21, cy), (sx - 13, cy + 3)])
        pygame.draw.circle(surface, (255, 60, 40), (sx + 9, cy - 2), 3)

    def _draw_gunship(self, surface, sx, sy):
        cy = sy - 15
        pygame.draw.ellipse(surface, (70, 76, 90), (sx - 32, cy - 10, 64, 26))
        pygame.draw.ellipse(surface, (45, 50, 62), (sx - 32, cy - 10, 64, 26), 2)
        pygame.draw.ellipse(surface, (255, 170, 60), (sx - 10, cy - 14, 20, 14))
        span = 38 if int(self.anim) % 2 else 30
        pygame.draw.line(surface, (200, 205, 215), (sx - span, cy - 18), (sx + span, cy - 18), 3)
        pygame.draw.line(surface, (40, 42, 50), (sx, cy - 14), (sx, cy - 18), 3)
        for side in (-1, 1):
            pygame.draw.line(surface, (30, 30, 34), (sx + side * 22, cy + 10), (sx + side * 22, cy + 22), 4)
        blink = (255, 70, 50) if self.fire_cooldown < 25 and (self.fire_cooldown // 4) % 2 == 0 else (120, 40, 40)
        pygame.draw.circle(surface, blink, (sx, cy + 8), 3)

    def _draw_splitter(self, surface, sx, sy):
        wob = int(math.sin(self.hop_phase * 2) * 3)
        w, h = self.width, self.height
        body = pygame.Rect(sx - w // 2 - wob, sy - h + abs(wob), w + 2 * wob, h - abs(wob))
        pygame.draw.ellipse(surface, (70, 200, 160), body)
        pygame.draw.ellipse(surface, (30, 110, 90), body, 3)
        if self.kind == "splitter":
            pygame.draw.line(surface, (30, 110, 90), (sx, sy - h + 6), (sx, sy - 4), 2)     # the 'seam' where it will split
        eye_y = sy - h // 2 - 2
        for ex in (-w // 5, w // 5):
            pygame.draw.circle(surface, WHITE, (sx + ex, eye_y), max(3, w // 8))
            pygame.draw.circle(surface, BLACK, (sx + ex, eye_y), max(1, w // 16))

    _draw_splitlet = _draw_splitter

    def _draw_blinker(self, surface, sx, sy):
        alpha = 255
        if self.mode == "fade_out":
            alpha = int(255 * self.mode_timer / 22)
            if (self.mode_timer // 2) % 2 == 0:
                alpha //= 2                           # flickers as it fades
        elif self.mode == "fade_in":
            alpha = int(255 * (1 - self.mode_timer / 26))
        tmp = pygame.Surface((50, 70), pygame.SRCALPHA)
        tx, ty = 25, 62
        pygame.draw.polygon(tmp, (120, 70, 190), [(tx - 14, ty), (tx - 8, ty - 8), (tx - 2, ty), (tx + 4, ty - 8),
                                                  (tx + 10, ty), (tx + 14, ty - 6), (tx + 12, ty - 30), (tx - 12, ty - 30)])
        pygame.draw.circle(tmp, (170, 130, 235), (tx, ty - 36), 10)
        pygame.draw.rect(tmp, (255, 240, 120), (tx - 7, ty - 39, 5, 5))
        pygame.draw.rect(tmp, (255, 240, 120), (tx + 2, ty - 39, 5, 5))
        tmp.set_alpha(clamp(alpha, 0, 255))
        surface.blit(tmp, (sx - tx, sy - ty))

    def _draw_laserturret(self, surface, sx, sy):
        pygame.draw.polygon(surface, (46, 48, 58), [(sx - 18, sy), (sx + 18, sy), (sx + 11, sy - 17), (sx - 11, sy - 17)])
        pygame.draw.polygon(surface, (96, 100, 116), [(sx - 18, sy), (sx + 18, sy), (sx + 11, sy - 17), (sx - 11, sy - 17)], 2)
        cx, cy = sx, int(sy - self.height * 0.62)
        ex, ey = cx + math.cos(self.beam_angle) * 26, cy + math.sin(self.beam_angle) * 26
        charge = 0.0
        if self.beam_state == "charging":
            charge = 1.0 - self.beam_timer / 58.0
        elif self.beam_state == "firing":
            charge = 1.0
        lens = (int(120 + 135 * charge), int(30 + 190 * max(0.0, charge - 0.6) * 2.5), int(30 + 200 * max(0.0, charge - 0.8) * 5)) if charge < 1.0 else (255, 255, 255)
        lens = tuple(min(255, max(0, c)) for c in lens)
        pygame.draw.line(surface, (30, 32, 40), (cx, cy), (ex, ey), 11)
        pygame.draw.line(surface, (120, 126, 146), (cx, cy), (ex, ey), 6)
        pygame.draw.circle(surface, (36, 38, 48), (cx, cy), 15)
        pygame.draw.circle(surface, (200, 60, 60), (cx, cy), 15, 2)
        pygame.draw.circle(surface, lens, (int(ex), int(ey)), 4 + int(3 * charge))
        if self.beam_state == "charging":                                  # the warning line: thin and flickering while it still tracks you, solid once it has locked on
            lx, ly = cx + math.cos(self.beam_angle) * LASER_BEAM_LENGTH, cy + math.sin(self.beam_angle) * LASER_BEAM_LENGTH
            locked = self.beam_timer <= 24
            if locked or (self.beam_timer // 3) % 2 == 0:
                pygame.draw.line(surface, (255, 60, 50) if locked else (170, 50, 50), (ex, ey), (lx, ly), 3 if locked else 1)
            draw_glow(surface, int(ex), int(ey), 12 + int(10 * charge), (255, 70, 60), 0.5 * charge)
        elif self.beam_state == "firing":                                  # the beam itself
            lx, ly = cx + math.cos(self.beam_angle) * LASER_BEAM_LENGTH, cy + math.sin(self.beam_angle) * LASER_BEAM_LENGTH
            fade = min(1.0, self.beam_timer / 8.0)
            w = int(16 * (0.55 + 0.45 * fade))
            pygame.draw.line(surface, (150, 24, 24), (ex, ey), (lx, ly), w + 8)
            pygame.draw.line(surface, (255, 70, 50), (ex, ey), (lx, ly), w)
            pygame.draw.line(surface, (255, 200, 170), (ex, ey), (lx, ly), max(2, w // 2))
            pygame.draw.line(surface, WHITE, (ex, ey), (lx, ly), 2)
            draw_glow(surface, int(ex), int(ey), 26, (255, 120, 90), 0.8)

    def _draw_sapper(self, surface, sx, sy):
        pygame.draw.rect(surface, (30, 30, 34), (sx - 9, sy - 14, 6, 14))
        pygame.draw.rect(surface, (30, 30, 34), (sx + 3, sy - 14, 6, 14))
        body = pygame.Rect(sx - 14, sy - 42, 28, 28)
        pygame.draw.rect(surface, (55, 70, 80), body, border_radius=4)
        pygame.draw.rect(surface, (90, 230, 255), body, 2, border_radius=4)
        pygame.draw.line(surface, (40, 45, 50), (sx, sy - 42), (sx, sy - 52), 3)
        pygame.draw.circle(surface, (90, 230, 255), (sx, sy - 54), 5)
        pygame.draw.circle(surface, WHITE, (sx, sy - 54), 2)
        if self.fire_cooldown < 25:                   # charging up its next EMP
            pygame.draw.circle(surface, (160, 245, 255), (sx + self.dir * 16, sy - 28), 4 + (25 - self.fire_cooldown) // 6)

    def _draw_shield_drone(self, surface, sx, sy):
        cy = sy - 15
        cam = self.x - sx
        for other in enemies:                         # glowing beams to the enemies it protects
            if other is not self and other.alive and other.kind != "shield_drone":
                if distance(self.x, self.y, other.x, other.y - other.height // 2) < SHIELD_DRONE_RADIUS:
                    pygame.draw.line(surface, (120, 200, 255), (sx, cy), (int(other.x - cam), int(other.y - other.height // 2)), 1)
        pygame.draw.circle(surface, (60, 110, 200), (sx, cy), 12)
        pygame.draw.circle(surface, (170, 220, 255), (sx, cy), 5)
        for i in range(6):
            a = self.anim + i * math.tau / 6
            pygame.draw.circle(surface, (150, 210, 255), (int(sx + math.cos(a) * 18), int(cy + math.sin(a) * 18)), 2)

    def _draw_walker(self, surface, sx, sy):
        chassis = (68, 55, 55)
        accent = (185, 75, 60)
        pygame.draw.rect(surface, (32, 32, 32), (sx - 10, sy - 16, 6, 16), border_radius=1)
        pygame.draw.rect(surface, (32, 32, 32), (sx + 4, sy - 16, 6, 16), border_radius=1)
        body_rect = pygame.Rect(sx - self.width // 2, sy - self.height, self.width, self.height - 16)
        pygame.draw.rect(surface, chassis, body_rect, border_radius=4)
        pygame.draw.rect(surface, accent, body_rect, 2, border_radius=4)
        pygame.draw.rect(surface, (44, 44, 44), (sx - 6, sy - self.height - 6, 12, 8), border_radius=2)
        eye_x = sx + (3 if self.dir > 0 else -3)
        pygame.draw.circle(surface, (255, 60, 40), (eye_x, sy - self.height - 2), 3)

    def _draw_turret(self, surface, sx, sy):
        pygame.draw.rect(surface, (48, 48, 52), (sx - 16, sy - 14, 32, 14), border_radius=3)
        dome_y = sy - 20
        pygame.draw.circle(surface, (95, 85, 125), (sx, dome_y), 13)
        pygame.draw.circle(surface, (35, 32, 40), (sx, dome_y), 13, 2)
        bx = sx + math.cos(self.barrel_angle) * 22
        by = dome_y + math.sin(self.barrel_angle) * 22
        pygame.draw.line(surface, (30, 30, 30), (sx, dome_y), (bx, by), 5)
        pygame.draw.circle(surface, (255, 90, 210), (sx, dome_y), 3)

    def _draw_bomber(self, surface, sx, sy):
        core_color = (200, 40, 30) if self.super_bomb else (60, 160, 90)
        if self.state == "priming" and self.fuse_timer % (8 if self.fuse_timer > 60 else 4) < (4 if self.fuse_timer > 60 else 2):
            core_color = (255, 255, 255)
        radius = self.width // 2
        cy = sy - self.height // 2
        spikes = 10 if self.super_bomb else 6
        for i in range(spikes):
            a = (math.tau / spikes) * i
            base_x, base_y = sx + math.cos(a) * radius, cy + math.sin(a) * radius
            tip_x, tip_y = sx + math.cos(a) * (radius + 7), cy + math.sin(a) * (radius + 7)
            pygame.draw.line(surface, (230, 180, 40) if self.super_bomb else (28, 28, 28), (base_x, base_y), (tip_x, tip_y), 3)
        pygame.draw.circle(surface, (60, 20, 16) if self.super_bomb else (30, 40, 30), (sx, cy), radius + 2)
        pygame.draw.circle(surface, core_color, (sx, cy), radius)
        if self.super_bomb:
            pygame.draw.circle(surface, (255, 210, 60), (sx, cy), radius - 5, 2)        # a gold ring...
            pygame.draw.circle(surface, (255, 210, 60), (sx, cy), 5)                  # ...and a gold core
        pygame.draw.circle(surface, WHITE, (sx, cy), 3)

    def _draw_shielded(self, surface, sx, sy):
        chassis = (58, 63, 88)
        pygame.draw.rect(surface, (28, 28, 30), (sx - 8, sy - 6, 6, 6))
        pygame.draw.rect(surface, (28, 28, 30), (sx + 2, sy - 6, 6, 6))
        body_rect = pygame.Rect(sx - self.width // 2, sy - self.height, self.width, self.height)
        pygame.draw.rect(surface, chassis, body_rect, border_radius=5)
        pygame.draw.rect(surface, (26, 26, 40), body_rect, 2, border_radius=5)
        pygame.draw.circle(surface, (120, 180, 255), (sx, sy - self.height + 10), 4)

        shield_x = sx + (self.width // 2 + 4) * self.dir
        shield_surf = pygame.Surface((10, self.height), pygame.SRCALPHA)
        pygame.draw.rect(shield_surf, (150, 200, 255, 130), (0, 0, 10, self.height), border_radius=3)
        surface.blit(shield_surf, (shield_x - 5, sy - self.height))
        pygame.draw.rect(surface, (205, 225, 255), (shield_x - 5, sy - self.height, 10, self.height), 2, border_radius=3)

    def _draw_jumper(self, surface, sx, sy):
        body_color = (150, 70, 120)
        radius = self.width // 2
        cy = sy - self.height // 2
        for side in (-1, 1):
            hip = (sx + side * radius * 0.6, cy + radius * 0.4)
            knee = (sx + side * (radius + 8), cy + radius + 2)
            foot = (sx + side * (radius + 4), sy)
            pygame.draw.line(surface, (40, 20, 35), hip, knee, 3)
            pygame.draw.line(surface, (40, 20, 35), knee, foot, 3)
        pygame.draw.circle(surface, body_color, (sx, cy), radius)
        pygame.draw.circle(surface, (40, 20, 35), (sx, cy), radius, 2)
        pygame.draw.circle(surface, (255, 255, 120), (sx, cy - 2), 3)

    def _draw_sniper(self, surface, sx, sy):
        chassis = (55, 60, 55)
        pygame.draw.rect(surface, (30, 30, 30), (sx - 8, sy - 14, 6, 14))
        pygame.draw.rect(surface, (30, 30, 30), (sx + 2, sy - 14, 6, 14))
        body_rect = pygame.Rect(sx - self.width // 2, sy - self.height, self.width, self.height - 14)
        pygame.draw.rect(surface, chassis, body_rect, border_radius=4)
        pygame.draw.rect(surface, (150, 200, 255), body_rect, 2, border_radius=4)
        barrel_len = 22
        bx = sx + barrel_len * self.dir
        by = sy - self.height + 10
        pygame.draw.line(surface, (25, 25, 25), (sx, by), (bx, by), 4)
        pygame.draw.circle(surface, (150, 200, 255), (sx, sy - self.height - 4), 3)

    def _draw_medic(self, surface, sx, sy):
        chassis = (210, 215, 220)
        body_rect = pygame.Rect(sx - self.width // 2, sy - self.height, self.width, self.height - 12)
        pygame.draw.rect(surface, chassis, body_rect, border_radius=6)
        pygame.draw.rect(surface, (150, 155, 160), body_rect, 2, border_radius=6)
        pygame.draw.rect(surface, GREEN, (sx - 2, sy - self.height + 8, 4, 12))
        pygame.draw.rect(surface, GREEN, (sx - 7, sy - self.height + 13, 14, 4))
        pygame.draw.rect(surface, (30, 30, 30), (sx - 8, sy - 12, 6, 12))
        pygame.draw.rect(surface, (30, 30, 30), (sx + 2, sy - 12, 6, 12))
        glow = 3 + int(math.sin(self.heal_pulse) * 2)
        pygame.draw.circle(surface, (140, 255, 160), (sx, sy - self.height - 4), glow)


# ---------------------------------------------------------------------------
# Boss
# ---------------------------------------------------------------------------
class Boss:
    def __init__(self, x, y, hp, attack_base, boss_type):
        self.x = x
        self.y = y
        self.boss_type = boss_type
        if boss_type == "fortress":
            self.width, self.height = 110, 130
            hp = int(hp * 1.4)
        elif boss_type == "sniper":
            self.width, self.height = 70, 100
            hp = int(hp * 0.85)
        elif boss_type == "swarm":
            self.width, self.height = 85, 105
        elif boss_type == "juggernaut":
            self.width, self.height = 130, 100
            hp = int(hp * 1.2)
        elif boss_type == "specter":
            self.width, self.height = 60, 90
            hp = int(hp * 0.7)
        elif boss_type == "dragon":
            self.width, self.height = 150, 70
            hp = int(hp * 1.15)
            self.y = DRAGON_HOVER_Y
        elif boss_type == "mothership":
            self.width, self.height = 180, 72
            hp = int(hp * 1.2)
            self.y = MOTHERSHIP_HOVER_Y
        elif boss_type == "titan":
            self.width, self.height = 140, 170
            hp = int(hp * 1.5)
        elif boss_type == "omega":                          # SECRET LEVEL 11: a titan-sized machine with EVERY world boss's tricks
            self.width, self.height = 150, 176
            hp = int(hp * 1.8)
        elif boss_type == "inferno":
            self.width, self.height = 100, 120
        elif boss_type == "roadhog":
            self.width, self.height = 170, 84
            hp = int(hp * 1.1)
        elif boss_type == "hive":
            self.width, self.height = 110, 124
        elif boss_type == "cryo":
            self.width, self.height = 100, 132
            hp = int(hp * 1.1)
        elif boss_type == "forge":
            self.width, self.height = 124, 140
            hp = int(hp * 1.15)
        elif boss_type == "glitch":
            self.width, self.height = 70, 104
            hp = int(hp * 0.9)
        else:
            self.width, self.height = 90, 110
        hp = int(hp * BOSS_HP_SCALE)
        self.hp = self.max_hp = hp
        self.attack_base = max(24, int(attack_base * BOSS_ATTACK_SCALE * dcfg().get("boss_rate", 1.0)))
        self.alive = True
        self.phase = 1
        self.nova_timer = 230         # phases 2 and 3: a ring of slow bullets every so often, whatever else the boss is doing
        self.summon_timer = 420       # phase 3: it calls in flying machines
        self.seeker_timer = BOSS_SEEKER_FIRST     # every boss fires HEAT-SEEKING MISSILES now and then, on top of its own attacks
        self.attack_timer = attack_base
        self.state = "idle"
        self.state_timer = 0
        self.charge_dir = 1
        self.home_x = x
        self.reposition_target_x = x
        self.face_dir = 1
        self.telegraph_angle = 0.0
        self.anim_phase = random.uniform(0, math.tau)
        self.hit_flash = 0
        self.summon_flash = 0
        # --- special abilities (each boss has its own) ---
        self.shield_timer = 0        # juggernaut: while > 0 it takes only 20% damage
        self.spiral_angle = 0.0      # fortress: the spinning bullet storm
        self.charge_time = 0         # brute: how long the current charge has lasted
        self.ability_text = ""       # the name of the ability it just used (shown above it)
        self.ability_timer = 0
        self.fly_target_x = x        # dragon: where it's flying to
        self.dive_target = (x, GROUND_Y)
        self.fire_angle = 0.0
        self.wing = 0.0
        self.hover_y = self.y        # dragon / mothership: the height it flies at
        self.gun_angle = math.pi     # titan: where its arm cannons point
        self.leap_from = x           # titan: where the current leap started / is going
        self.leap_to = x
        self.pillars = []            # inferno: fire pillars [x, frames] (warning while frames > 0, burning below 0)
        self.icicles = []            # cryo king: icicles about to fall [x, frames of warning left]
        self.beam_angle = 0.0        # cryo king: where the freeze beam points
        self.press = []              # forgemaster: hammer drops [x, frames] (warning > 0, the hammer is down below 0)
        self.grid = None             # glitch: the laser grid {"xs": [...], "t": frames, "hit": set()}
        self.decoys = []             # glitch: holo clones [x, y, frames left, fire timer]
        self.ram_to = x              # road hog: where the RAM is driving to

    def get_rect(self):
        return pygame.Rect(self.x - self.width // 2, self.y - self.height, self.width, self.height)

    def _draw_omega(self, surface, sx, sy):
        """OMEGA: a huge floating war-core. A ring of armour plates spins round a glowing red eye that follows you,
        cables hang underneath, and a beam of energy holds it up off the ground."""
        t = self.anim_phase
        cy = int(sy - 104 + 6 * math.sin(t * 1.4))                 # (it bobs up and down)
        hot = self.hit_flash > 0
        dark, plate, rim = (24, 20, 28), ((250, 250, 255) if hot else (58, 54, 66)), (150, 30, 44)
        beam = [(sx - 18, cy + 40), (sx + 18, cy + 40), (sx + 46, sy), (sx - 46, sy)]      # the lifting beam
        pygame.draw.polygon(surface, (120, 20, 40), beam)
        pygame.draw.polygon(surface, (255, 80, 100), beam, 2)
        for k in range(5):                                         # dangling cables
            ang = -0.9 + k * 0.45
            x0 = sx + math.sin(ang) * 40
            pts = [(x0 + math.sin(t * 2 + k + j * 0.6) * 6 * j, cy + 36 + j * 12) for j in range(5)]
            pygame.draw.lines(surface, (40, 36, 46), False, [(int(a), int(b)) for a, b in pts], 4)
            pygame.draw.circle(surface, (255, 60, 80), (int(pts[-1][0]), int(pts[-1][1])), 3)
        pygame.draw.circle(surface, dark, (sx, cy), 52)                                       # the core's body
        pygame.draw.circle(surface, rim, (sx, cy), 52, 4)
        spin = t * (0.8 + 0.5 * self.phase)                       # the armour ring (spins faster when angry)
        for i in range(8):
            a = spin + i * math.tau / 8
            cx, cyy = sx + math.cos(a) * 66, cy + math.sin(a) * 66 * 0.55
            w = 26 if math.sin(a) > 0 else 20                     # (plates at the front look bigger)
            pts = [(cx + math.cos(a + d) * w * 0.6, cyy + math.sin(a + d) * w * 0.4) for d in (0.9, 2.2, 4.0, 5.4)]
            pygame.draw.polygon(surface, plate, [(int(x), int(y)) for x, y in pts])
            pygame.draw.polygon(surface, rim, [(int(x), int(y)) for x, y in pts], 2)
        look = self.gun_angle                                       # the EYE: it looks at you
        ex, ey = sx + int(math.cos(look) * 14), cy + int(math.sin(look) * 10)
        pygame.draw.circle(surface, (60, 0, 10), (sx, cy), 30)
        pygame.draw.circle(surface, (255, 30, 50), (ex, ey), 20)
        pygame.draw.circle(surface, (255, 160, 160), (ex, ey), 9)
        pygame.draw.circle(surface, (255, 255, 255), (ex - 4, ey - 4), 3)
        for k in (-1, 1):                                           # two gun pods (the gatling fires from these)
            gx, gy = sx + k * 62, cy - 8
            pygame.draw.circle(surface, plate, (gx, gy), 13)
            pygame.draw.circle(surface, rim, (gx, gy), 13, 2)
            pygame.draw.line(surface, (30, 28, 34), (gx, gy), (gx + int(math.cos(look) * 22), gy + int(math.sin(look) * 22)), 6)
        if self.phase >= 2:                                         # ENRAGED: red lightning crackles round it
            for _ in range(2):
                a = random.uniform(0, math.tau)
                p1 = (sx + math.cos(a) * 54, cy + math.sin(a) * 40)
                p2 = (p1[0] + random.uniform(-26, 26), p1[1] + random.uniform(-26, 26))
                pygame.draw.line(surface, (255, 90, 120), p1, p2, 2)

    def weak_spot(self):
        """Where the glowing WEAK SPOT is right now (it drifts around the boss's body; its path changes with each phase)."""
        t = frame_counter * (0.018 + 0.006 * self.phase) + self.phase * 2.1
        return (self.x + math.cos(t) * self.width * 0.3, self.y - self.height * (0.55 + 0.22 * math.sin(t * 1.7)))

    def weak_spot_hit(self, x, y, r=0):
        if self.state == "teleport":
            return False
        wx, wy = self.weak_spot()
        return math.hypot(x - wx, y - wy) <= WEAK_SPOT_RADIUS + r

    def draw_weak_spot(self, surface, cam_x):
        if not self.alive or self.state == "teleport":
            return
        wx, wy = self.weak_spot()
        sx, sy = int(wx - cam_x), int(wy)
        pulse = 0.5 + 0.5 * math.sin(frame_counter * 0.25)
        draw_glow(surface, sx, sy, 30, (255, 200, 60), 0.5 + 0.3 * pulse)
        pygame.draw.circle(surface, (255, 230, 120), (sx, sy), 9)
        pygame.draw.circle(surface, (255, 120, 40), (sx, sy), 9, 2)
        r = int(WEAK_SPOT_RADIUS + 4 * pulse)
        pygame.draw.circle(surface, (255, 220, 90), (sx, sy), r, 2)
        for a in (0, 1, 2, 3):                                   # little crosshair ticks
            ang = a * math.pi / 2 + frame_counter * 0.03
            pygame.draw.line(surface, (255, 220, 90), (sx + math.cos(ang) * (r + 2), sy + math.sin(ang) * (r + 2)),
                             (sx + math.cos(ang) * (r + 8), sy + math.sin(ang) * (r + 8)), 2)

    def tick_seekers(self, target, bullets):
        """HEAT SEEKERS: missiles that curve after you. More of them, more often, the angrier the boss gets. Shoot them down!"""
        self.seeker_timer -= 1
        if self.seeker_timer > 0 or self.state != "idle" and self.seeker_timer > -60:
            return                                    # (it waits for a gap between its other attacks, if it can)
        n = {1: 1, 2: 2}.get(self.phase, 3)
        self.seeker_timer = BOSS_SEEKER_EVERY[min(self.phase, 3) - 1]
        top = self.y - self.height
        for i in range(n):
            a = -math.pi / 2 + (i - (n - 1) / 2) * 0.7          # they shoot UP out of the boss, then turn toward you
            bullets.append(Bullet(self.x + (i - (n - 1) / 2) * 24, top + 10, math.cos(a), math.sin(a), BOSS_SEEKER_DAMAGE, BOSS_SEEKER_SPEED,
                                  (255, 90, 60), "enemy", style="seeker"))
        if self.phase == 1 or random.random() < 0.5:
            self.announce("HEAT SEEKERS!")

    def announce(self, text):
        self.ability_text = text
        self.ability_timer = 100
        play_sound("boss_warn")

    def _attack_pool(self):
        # Special abilities: brute = SLAM, sniper = MINES, swarm = SPORES, juggernaut = SHIELD,
        # specter = PHASE SHIFT (inside "teleport"), fortress = SPIRAL storm.
        if self.boss_type == "brute":
            return ["spread", "charge", "slam"] if self.phase == 1 else ["spread", "charge", "aimed", "slam"]
        if self.boss_type == "sniper":
            return ["snipe", "reposition", "mines"] if self.phase == 1 else ["snipe", "barrage", "reposition", "mines"]
        if self.boss_type == "swarm":
            return ["spread", "summon", "spores"] if self.phase == 1 else ["spread", "summon", "aimed", "spores"]
        if self.boss_type == "juggernaut":
            return ["spread", "mortar", "shield"] if self.phase == 1 else ["spread", "mortar", "heavy_spread", "shield"]
        if self.boss_type == "specter":
            return ["aimed", "teleport"] if self.phase == 1 else ["aimed", "teleport", "barrage"]
        if self.boss_type == "omega":
            return ["gatling", "eruption", "freezebeam", "hammer"] if self.phase == 1 else \
                ["gatling", "eruption", "freezebeam", "hammer", "lasergrid", "rockets", "neon", "icicles", "stings"]
        if self.boss_type == "titan":
            return ["gatling", "leap", "rockets"] if self.phase == 1 else ["gatling", "leap", "rockets", "charge", "mortar", "leap"]
        if self.boss_type == "mothership":
            return ["tractor", "plasma", "meteors"] if self.phase == 1 else ["tractor", "plasma", "meteors", "warp", "deploy", "plasma"]
        if self.boss_type == "dragon":
            return ["firebreath", "divebomb", "meteors"] if self.phase == 1 else ["firebreath", "divebomb", "meteors", "firebreath", "spread"]
        if self.boss_type == "inferno":
            return ["flamewave", "fireballs", "eruption"] if self.phase == 1 else ["flamewave", "fireballs", "eruption", "eruption", "spread"]
        if self.boss_type == "roadhog":
            return ["ram", "tirebombs", "missiles"] if self.phase == 1 else ["ram", "tirebombs", "missiles", "ram", "aimed"]
        if self.boss_type == "hive":
            return ["hatch", "acid", "stings"] if self.phase == 1 else ["hatch", "acid", "stings", "spores", "acid"]
        if self.boss_type == "cryo":
            return ["shards", "freezebeam", "icicles"] if self.phase == 1 else ["shards", "freezebeam", "icicles", "icicles", "shards"]
        if self.boss_type == "forge":
            return ["hammer", "molten", "build"] if self.phase == 1 else ["hammer", "molten", "build", "hammer", "spread"]
        if self.boss_type == "glitch":
            return ["lasergrid", "holo", "neon"] if self.phase == 1 else ["lasergrid", "holo", "neon", "teleport", "lasergrid"]
        return ["spread", "aimed", "spiral"] if self.phase == 1 else ["spread", "aimed", "heavy_spread", "spiral"]

    def update(self, players, bullets, enemies, arena_left, level_width):
        if not self.alive:
            return
        target = nearest_target(self.x, self.y, players)
        self.face_dir = 1 if target.x >= self.x else -1
        self.anim_phase += 0.06
        if self.hit_flash > 0:
            self.hit_flash -= 1
        if self.summon_flash > 0:
            self.summon_flash -= 1
        if self.shield_timer > 0:
            self.shield_timer -= 1
        if self.ability_timer > 0:
            self.ability_timer -= 1

        self.tick_seekers(target, bullets)
        if self.hp <= self.max_hp * 0.5 and self.phase == 1:
            self.phase = 2
            self.announce("ENRAGED!")
            add_shake(7)
            self.summon_flash = 30
            self.nova_timer = 60
        if self.hp <= self.max_hp * 0.25 and self.phase == 2:
            self.phase = 3
            self.announce("FINAL STAND!")
            add_shake(9)
            self.summon_flash = 40
            self.nova_timer = 40
            self.summon_timer = 120

        if self.state == "idle":
            self.attack_timer -= 1
            if self.attack_timer <= 0:
                self.state = random.choice(self._attack_pool())
                if self.state == "charge":
                    self.state_timer = 40
                    self.charge_time = 0
                elif self.state == "snipe":
                    self.state_timer = 35
                    self.telegraph_angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
                elif self.state == "reposition":
                    self.reposition_target_x = random.randint(arena_left + 60, level_width - 60)
                    self.state_timer = 45
                elif self.state == "teleport":
                    self.state_timer = 40
                elif self.state == "slam":
                    self.state_timer = 28              # a short warning before the waves
                elif self.state == "spiral":
                    self.state_timer = 170
                elif self.state == "firebreath":
                    self.state_timer = 110
                    self.announce("DRAGON FIRE!")
                    self.fire_angle = math.atan2(target.y - 30 - self.y, target.x - self.x) - 0.5 * self.face_dir
                elif self.state == "divebomb":
                    self.state_timer = 34                    # a warning first: it rears up and screeches
                    self.announce("DIVE BOMB!")
                    self.dive_target = (clamp(target.x, arena_left + 60, level_width - 60), GROUND_Y)
                elif self.state == "meteors":
                    self.state_timer = 70
                    self.announce("METEOR RAIN!")
                elif self.state == "tractor":
                    self.state_timer = TRACTOR_WARN + (130, 160, 190)[self.phase - 1]
                    self.announce("TRACTOR BEAM!")
                elif self.state == "plasma":
                    self.state_timer = 62
                    self.announce("PLASMA BURST!")
                elif self.state == "warp":
                    self.state_timer = 34
                    self.announce("WARP!")
                elif self.state == "gatling":
                    self.state_timer = 84
                    self.announce("GATLING!")
                elif self.state == "rockets":
                    self.state_timer = 30
                    self.announce("ROCKET SWARM!")
                elif self.state == "leap":
                    self.state_timer = 36                    # a warning first: it crouches, and a ring shows where it will land
                    self.announce("TITAN LEAP!")
                    self.leap_from = self.x
                    self.leap_to = clamp(target.x, arena_left + 80, level_width - 80)
                elif self.state in WORLD_BOSS_MOVES:
                    self.begin_world_move(target, arena_left, level_width)
                else:
                    self.state_timer = 0

        if self.boss_type in ("dragon", "mothership"):
            self.wing += 0.22 if self.state != "divebomb" else 0.05
            if self.state in ("idle", "meteors", "firebreath", "plasma", "deploy"):      # glide about high up, staying on the far side from you
                if abs(self.x - self.fly_target_x) < 20 or random.random() < 0.004:
                    side = -1 if target.x > (arena_left + level_width) / 2 else 1
                    mid = (arena_left + level_width) / 2
                    self.fly_target_x = clamp(mid + side * random.uniform(80, 260), arena_left + 170, level_width - 170)      # (its wings and tail are wide: keep it on screen)
                speed = (2.2, 2.8, 3.4)[self.phase - 1] * (0.5 if self.state == "firebreath" else 1.0)
                self.x += clamp(self.fly_target_x - self.x, -speed, speed)
                want_y = self.hover_y + 18 * math.sin(self.anim_phase * 1.3)
                self.y += (want_y - self.y) * 0.08

        if self.boss_type in ("titan", "omega"):
            want = math.atan2(target.y - 30 - (self.y - 112), target.x - self.x)
            self.gun_angle = turn_toward(self.gun_angle, want, 0.06)          # its arm cannons track you (not instantly: keep moving!)

        self.tick_world_boss(target, players, bullets, enemies, arena_left, level_width)
        if self.state in WORLD_BOSS_MOVES:
            self.update_world_move(target, players, bullets, enemies, arena_left, level_width)

        elif self.state == "tractor":
            self.state_timer -= 1
            self.y += (self.hover_y - self.y) * 0.08
            total = TRACTOR_WARN + (130, 160, 190)[self.phase - 1]
            if self.state_timer == total - TRACTOR_WARN:
                play_sound("hazard_zap", self.x)
                add_shake(3)
            if self.state_timer < total - TRACTOR_WARN:                       # the beam is ON: the ship creeps after you, dragging the beam along the ground
                speed = (1.5, 1.9, 2.3)[self.phase - 1]
                self.x = clamp(self.x + clamp(target.x - self.x, -speed, speed), arena_left + 100, level_width - 100)
                for pl in players:
                    if pl.state == "normal" and abs(pl.x - self.x) < TRACTOR_HALF_WIDTH and pl.y > self.y - 10:
                        pl.vy = min(pl.vy, -2.6)                              # it lifts you off your feet...
                        pl.y -= 1.5
                        pl.on_ground = False
                        if self.state_timer % 15 == 0:
                            pl.take_hit(TRACTOR_DAMAGE, quiet=True)
                        if pl.y < self.y + 44:                                # ...and if it gets you all the way up: a big jolt, and it throws you back down
                            pl.take_hit(TRACTOR_SLAM)
                            pl.vy = 9
                            pl.y = self.y + 60
                if self.state_timer % 4 == 0:
                    spawn_sparks(self.x + random.uniform(-TRACTOR_HALF_WIDTH, TRACTOR_HALF_WIDTH), GROUND_Y - 4, (150, 255, 220), 1, 2.0, 22, 2, -0.12)
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 25

        elif self.state == "plasma":
            self.state_timer -= 1
            if self.state_timer in (50, 30, 10):
                n = (5, 5, 7)[self.phase - 1]
                aim = math.atan2(target.y - 26 - self.y, target.x - self.x)
                for i in range(n):
                    a = aim + (i - (n - 1) / 2) * 0.2
                    orb = Bullet(self.x, self.y - 6, math.cos(a), math.sin(a), 11, 6.0, (140, 255, 200), "enemy")
                    orb.radius = 6
                    bullets.append(orb)
                play_sound("emp", self.x)
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 10

        elif self.state == "warp":
            self.state_timer -= 1
            if self.state_timer == 16:                                        # it blinks out and reappears on the other side of you
                side = -1 if target.x > (arena_left + level_width) / 2 else 1
                self.x = clamp((arena_left + level_width) / 2 + side * random.uniform(150, 300), arena_left + 110, level_width - 110)
                self.fly_target_x = self.x
                self.summon_flash = 22
                spawn_sparks(self.x, self.y - 28, (170, 255, 230), 30, 7, 36, 3, 0.02)
                play_sound("dash", self.x)
            if self.state_timer <= 0:
                self.state = "plasma"                                         # ...and fires straight away
                self.state_timer = 62

        elif self.state == "deploy":
            if sum(1 for e in enemies if e.alive and e.x >= arena_left - 100) < 6:
                self.announce("LAUNCH!")
                for side in (-1, 1):
                    wasp = Enemy("wasp", clamp(self.x + side * 70, arena_left + 40, level_width - 40), self.y + 20, 1.0)
                    wasp.awake = True
                    wasp.hover_y = wasp.y
                    enemies.append(wasp)
                self.summon_flash = 25
            self.state = "idle"
            self.attack_timer = self.attack_base + 30

        elif self.state == "gatling":
            self.state_timer -= 1
            if self.state_timer < 66 and self.state_timer % (5, 4, 3)[self.phase - 1] == 0:
                k = 1 if (self.state_timer // 3) % 2 else -1
                a = self.gun_angle + random.uniform(-0.05, 0.05)
                bullets.append(Bullet(self.x + k * 62 + math.cos(a) * 46, self.y - 112 + math.sin(a) * 46, math.cos(a), math.sin(a), 8, 9.5, (255, 200, 90), "enemy"))
                play_sound("shoot_rapid", self.x)
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 20

        elif self.state == "rockets":
            self.state_timer -= 1
            if self.state_timer % 10 == 0 and self.state_timer >= 0:
                for k in ((-1, 1) if self.phase < 3 else (-1, 1, 0)):
                    a = -math.pi / 2 + k * random.uniform(0.25, 0.7)
                    r = Bullet(self.x + k * 66, self.y - self.height + 6, math.cos(a), math.sin(a), 12, 3.6, (255, 120, 60), "enemy", style="homing")
                    bullets.append(r)
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 35

        elif self.state == "leap":
            self.state_timer -= 1
            if self.state_timer <= 0:
                t = min(1.0, -self.state_timer / TITAN_LEAP_FRAMES)
                self.x = self.leap_from + (self.leap_to - self.leap_from) * t
                self.y = GROUND_Y - 4 * TITAN_LEAP_HEIGHT * t * (1 - t)
                if t >= 1.0:                                                  # CRASH: a shockwave each way
                    self.y = GROUND_Y
                    self.home_x = self.x
                    add_shake(10)
                    play_sound("boss_slam", self.x)
                    explosions.append(Explosion(self.x, GROUND_Y - 10, scale=1.8))
                    for direction in (-1, 1):
                        wave = Bullet(self.x + direction * 60, GROUND_Y - 16, direction, 0, 16, 5.5, (255, 170, 60), "enemy", style="groundwave")
                        wave.radius = 16
                        bullets.append(wave)
                    self.state = "idle"
                    self.attack_timer = self.attack_base + 15

        elif self.state == "firebreath":
            self.state_timer -= 1
            sweep = (0.010, 0.013, 0.016)[self.phase - 1] * self.face_dir
            self.fire_angle += sweep                                          # the flame sweeps across the ground
            if self.state_timer % 3 == 0:
                mx = self.x + self.face_dir * self.width * 0.55
                my = self.y - self.height * 0.55
                a = self.fire_angle + random.uniform(-0.06, 0.06)
                f = Bullet(mx, my, math.cos(a), math.sin(a), DRAGON_FIRE_DAMAGE, 7.5, (255, random.randint(120, 200), 40), "enemy", style="fire")
                f.max_range = 520
                bullets.append(f)
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 30

        elif self.state == "divebomb":
            self.state_timer -= 1
            tx, ty = self.dive_target
            if self.state_timer > 0:                                          # rearing up
                self.y -= 1.2
            elif self.state_timer > -60:                                      # SWOOP down at where you were
                self.x += clamp(tx - self.x, -11, 11)
                self.y += clamp(ty - self.y, -12, 12)
                if abs(self.y - ty) < 4:
                    add_shake(8)
                    play_sound("boss_slam", self.x)
                    explosions.append(Explosion(self.x, GROUND_Y - 10, scale=1.6))
                    for direction in (-1, 1):                                 # it hits the ground: a fire wave each way
                        wave = Bullet(self.x + direction * 50, GROUND_Y - 16, direction, 0, 14, 5.0, (255, 150, 50), "enemy", style="groundwave")
                        wave.radius = 16
                        bullets.append(wave)
                    self.state_timer = -60
            else:                                                             # climb back up
                self.y += (DRAGON_HOVER_Y - self.y) * 0.07
                if abs(self.y - DRAGON_HOVER_Y) < 6 or self.state_timer < -150:
                    self.state = "idle"
                    self.attack_timer = self.attack_base + 10

        elif self.state == "meteors":
            self.state_timer -= 1
            if self.state_timer % (14 if self.phase == 1 else 9) == 0:
                mx = clamp(target.x + random.uniform(-220, 220), arena_left + 30, level_width - 30)
                m = Bullet(mx, -30, random.uniform(-0.6, 0.6), 1, 16, 3, (255, 110, 40), "enemy", style="meteor")
                m.radius = 9
                bullets.append(m)
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 20

        elif self.state == "spread":
            count = (6, 8, 12)[self.phase - 1]
            for i in range(count):
                angle = (math.tau / count) * i
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 12, 6, RED, "enemy"))
            self.state = "idle"
            self.attack_timer = self.attack_base

        elif self.state == "heavy_spread":
            count = 14
            for i in range(count):
                angle = (math.tau / count) * i
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 14, 6, RED, "enemy"))
            self.state = "idle"
            self.attack_timer = self.attack_base + 30

        elif self.state == "aimed":
            angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
            for offset in ((-0.15, 0, 0.15) if self.phase < 3 else (-0.3, -0.15, 0, 0.15, 0.3)):
                a = angle + offset
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(a), math.sin(a), 14, 9, PURPLE, "enemy"))
            self.state = "idle"
            self.attack_timer = max(30, self.attack_base - 15)

        elif self.state == "snipe":
            self.state_timer -= 1
            self.telegraph_angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
            if self.state_timer <= 0:
                angle = math.atan2(target.y - (self.y - self.height // 2), target.x - self.x)
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 24, 15, (200, 220, 255), "enemy"))
                self.state = "idle"
                self.attack_timer = self.attack_base

        elif self.state == "barrage":
            for _ in range(6):
                bx = random.uniform(arena_left + 40, level_width - 40)
                bullets.append(Bullet(bx, -20, 0, 1, 12, 9, PURPLE, "enemy"))
            self.state = "idle"
            self.attack_timer = self.attack_base + 20

        elif self.state == "reposition":
            self.state_timer -= 1
            direction = 1 if self.reposition_target_x > self.x else -1
            self.x += direction * (5, 6.5, 8)[self.phase - 1]
            self.x = clamp(self.x, arena_left + 50, level_width - 50)
            if self.state_timer <= 0 or abs(self.x - self.reposition_target_x) < 6:
                self.state = "idle"
                self.attack_timer = self.attack_base

        elif self.state == "summon":
            # Count only LIVING enemies near the boss arena. (Counting every enemy
            # in the whole level, dead ones included, meant this was never under 10,
            # so the boss never actually summoned anything.)
            nearby = sum(1 for e in enemies if e.alive and e.x >= arena_left - 100)
            if nearby < 10:
                for _ in range(2):
                    minion = Enemy("walker", self.x + random.randint(-40, 40), GROUND_Y, 1.0)
                    minion.patrol_range = (minion.x, 90)
                    enemies.append(minion)
            self.summon_flash = 20
            self.state = "idle"
            self.attack_timer = self.attack_base + 40

        elif self.state == "charge":
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.charge_dir = 1 if target.x > self.x else -1
                self.x += self.charge_dir * (7, 10, 13)[self.phase - 1]
                self.x = clamp(self.x, arena_left + 40, level_width - 60)
                self.charge_time += 1
                # A charge ends once it has gone far enough OR after ~1 second. (Before, a player
                # standing near the boss's home spot made it charge back and forth FOREVER.)
                if abs(self.x - self.home_x) > 220 or self.charge_time > 55:
                    self.state = "return"

        elif self.state == "return":
            direction = 1 if self.home_x > self.x else -1
            self.x += direction * 6
            if abs(self.x - self.home_x) < 8:
                self.x = self.home_x
                self.state = "idle"
                self.attack_timer = self.attack_base

        elif self.state == "mortar":
            for _ in range((3, 4, 6)[self.phase - 1]):
                dx_dir = 1 if target.x >= self.x else -1
                spread = random.uniform(0.5, 1.0)
                bullets.append(Bullet(self.x, self.y - self.height + 14, dx_dir * spread, -0.85, 22, 9,
                                       (230, 170, 60), "enemy", style="grenade"))
            self.state = "idle"
            self.attack_timer = self.attack_base + 25

        elif self.state == "teleport":
            self.state_timer -= 1
            if self.state_timer == 20:
                # PHASE SHIFT (specter): it was untouchable while faded - now it reappears and bursts
                self.x = clamp(target.x + random.choice([-1, 1]) * random.randint(110, 190),
                                arena_left + 50, level_width - 50)
                self.announce("PHASE SHIFT!")
                for i in range(8):
                    angle = (math.tau / 8) * i
                    bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(angle), math.sin(angle), 10, 6, (120, 230, 230), "enemy"))
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = max(20, self.attack_base - 20)

        elif self.state == "slam":
            # GROUND SLAM (brute): two waves of fire race along the floor - jump them!
            self.state_timer -= 1
            if self.state_timer <= 0:
                self.announce("GROUND SLAM!")
                for direction in (-1, 1):
                    wave = Bullet(self.x + direction * 40, GROUND_Y - 16, direction, 0, 16, 5.5, (255, 170, 60), "enemy", style="groundwave")
                    wave.radius = 16
                    bullets.append(wave)
                self.state = "idle"
                self.attack_timer = self.attack_base + 20

        elif self.state == "mines":
            # MINE LAYER (sniper): plants armed land mines around the player
            self.announce("MINE LAYER!")
            for _ in range(3):
                mx = clamp(target.x + random.choice([-1, 1]) * random.randint(60, 240), arena_left + 40, level_width - 40)
                mines.append(Mine(mx))
            self.state = "idle"
            self.attack_timer = self.attack_base + 30

        elif self.state == "spores":
            # HOMING SPORES (swarm): slow green orbs that curve toward you
            self.announce("HOMING SPORES!")
            for i in range(3):
                a = -math.pi / 2 + (i - 1) * 0.6
                bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(a), math.sin(a), 11, 3.2,
                                      (150, 230, 90), "enemy", style="homing"))
            self.state = "idle"
            self.attack_timer = self.attack_base + 35

        elif self.state == "shield":
            # ARMOR UP (juggernaut): for 3 seconds it takes only 20% damage
            self.announce("ARMOR UP!")
            self.shield_timer = 180
            self.state = "idle"
            self.attack_timer = self.attack_base // 2

        elif self.state == "spiral":
            # SPIRAL STORM (fortress): a spinning pinwheel of bullets
            self.state_timer -= 1
            if self.state_timer == 169:
                self.announce("SPIRAL STORM!")
            if self.state_timer % 6 == 0:
                arms = (2, 3, 4)[self.phase - 1]
                for k in range(arms):
                    a = self.spiral_angle + k * (math.tau / arms)
                    bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(a), math.sin(a), 10, 5, (255, 220, 120), "enemy"))
                self.spiral_angle += 0.42
            if self.state_timer <= 0:
                self.state = "idle"
                self.attack_timer = self.attack_base + 40

        if self.phase >= 2 and not (self.boss_type == "specter" and self.state == "teleport"):
            self.nova_timer -= 1
            if self.nova_timer <= 0:                      # NOVA: a ring of slow bullets in every direction (gaps to slip through, if you keep moving)
                count = 10 if self.phase == 2 else 14
                offset = random.uniform(0, math.tau)
                for i in range(count):
                    a = offset + i * math.tau / count
                    bullets.append(Bullet(self.x, self.y - self.height // 2, math.cos(a), math.sin(a), 7, 4.2, (255, 140, 80), "enemy"))
                self.nova_timer = 240 if self.phase == 2 else 150
        if self.phase == 3:
            self.summon_timer -= 1
            if self.summon_timer <= 0:                    # REINFORCEMENTS: two wasps swoop in (only if the arena isn't already crowded)
                if sum(1 for e in enemies if e.alive and e.x >= arena_left - 100) < 6:
                    for side in (-1, 1):
                        wasp = Enemy("wasp", clamp(self.x + side * 120, arena_left + 40, level_width - 40), GROUND_Y - random.randint(160, 240), 1.0)
                        wasp.awake = True
                        wasp.hover_y = wasp.y
                        enemies.append(wasp)
                    self.summon_flash = 25
                self.summon_timer = 480

    def take_damage(self, amount):
        if self.state == "teleport" and self.state_timer > 20:
            return                                  # specter: untouchable while phased out
        if self.shield_timer > 0:
            amount *= 0.2                           # juggernaut: armor up
        if self.alive:
            add_damage_popup(self, min(amount, max(0, self.hp)), self.x + random.uniform(-self.width / 4, self.width / 4), self.y - self.height - 6)
        self.hp -= amount
        self.hit_flash = 6
        spawn_sparks(self.x + random.uniform(-self.width / 3, self.width / 3), self.y - self.height * random.uniform(0.3, 0.8), (255, 220, 140), 4, 4, 14)
        play_sound("boss_hit", self.x)
        if self.hp <= 0:
            self.hp = 0
            self.alive = False

    def _shade(self, color, delta):
        return tuple(clamp(c + delta, 0, 255) for c in color)

    def _draw_cracks(self, surface, sx, sy, seed):
        # Phase-2 damage cracks, glowing hotter the lower the boss's health is.
        if self.phase < 2:
            return
        glow = 140 + int(80 * (1 - self.hp / max(1, self.max_hp)) * math.sin(self.anim_phase * 3 + seed))
        crack_color = (255, clamp(60 + glow // 3, 0, 255), 40)
        rng = random.Random(seed)
        for _ in range(4):
            ox = rng.randint(-self.width // 2 + 8, self.width // 2 - 8)
            oy = rng.randint(-self.height + 14, -8)
            length = rng.randint(10, 20)
            angle = rng.uniform(0, math.tau)
            ex = ox + math.cos(angle) * length
            ey = oy + math.sin(angle) * length
            pygame.draw.line(surface, crack_color, (sx + ox, sy + oy), (sx + ex, sy + ey), 2)

    def draw(self, surface, cam_x):
        if not self.alive and not (0 < boss_death_timer < 80):      # (a defeated boss keeps flashing while it blows up)
            return
        sx = int(self.x - cam_x)
        sy = int(self.y)
        draw_shadow(surface, sx, self.width + 50, GROUND_Y - self.y)
        screen_surface = surface
        lit = LIT_ART and QUALITY != "low" and surface.get_size() == (SCREEN_WIDTH, SCREEN_HEIGHT)
        if self.boss_type == "mothership" and self.state == "tractor":       # the tractor beam shines down behind the ship (it isn't metal: no shading)
            self._draw_tractor_beam(surface, sx, sy)
        global glow_hold
        lit = lit and glow_hold is None
        if lit:                                               # paint it on a see-through canvas first, so it can be lit like real metal
            surface = cached(("boss_canvas",), lambda: pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
            surface.fill((0, 0, 0, 0))
            glow_hold = [surface, []]

        if self.boss_type == "brute":
            self._draw_brute(surface, sx, sy)
        elif self.boss_type == "sniper":
            self._draw_sniper_boss(surface, sx, sy)
        elif self.boss_type == "swarm":
            self._draw_swarm_boss(surface, sx, sy)
        elif self.boss_type == "juggernaut":
            self._draw_juggernaut(surface, sx, sy)
        elif self.boss_type == "specter":
            self._draw_specter(surface, sx, sy)
        elif self.boss_type == "dragon":
            self._draw_dragon(surface, sx, sy)
        elif self.boss_type == "mothership":
            self._draw_mothership(surface, sx, sy)
        elif self.boss_type == "titan":
            self._draw_titan(surface, sx, sy)
        elif self.boss_type == "omega":
            self._draw_omega(surface, sx, sy)
        elif self.boss_type in STAGE_BOSSES:
            getattr(self, "_draw_" + self.boss_type)(surface, sx, sy)
        else:
            self._draw_fortress(surface, sx, sy)
        self._draw_limbs(surface, sx, sy)
        self._draw_details(surface, sx, sy)
        if lit:
            glows, glow_hold = glow_hold[1], None
            box = light_canvas(surface, (sx, sy))
            screen_surface.blit(surface, box.topleft, box)
            for g in glows:
                draw_glow(screen_surface, *g)
        surface = screen_surface
        self.draw_world_fx(surface, sx, sy, cam_x)

        if self.hit_flash > 0:
            fw, fh = self.width + 20, self.height + 20
            level = int(120 * self.hit_flash / 6)
            flash = cached(("bflash", fw, fh, level), lambda: _flash_surface(fw, fh, level))      # (added to the picture, so it lights it up)
            surface.blit(flash, (sx - self.width // 2 - 10, sy - self.height - 10), special_flags=pygame.BLEND_RGBA_ADD)

        if self.shield_timer > 0:                    # blue bubble while the armor is up
            r = max(self.width, self.height) // 2 + 14
            bubble = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(bubble, (120, 190, 255, 70), (r, r), r)
            pygame.draw.circle(bubble, (190, 225, 255, 200), (r, r), r, 3)
            surface.blit(bubble, (sx - r, sy - self.height // 2 - r))
        if self.state == "slam":                      # warning ring before the ground waves
            pygame.draw.circle(surface, (255, 200, 80), (sx, sy - 6), 20 + (28 - self.state_timer) * 3, 3)

        label_color = (255, 210, 140) if self.phase >= 2 else WHITE
        label = font_small.render(f"{boss_label(self.boss_type)}{'  [FINAL STAND]' if self.phase == 3 else '  [ENRAGED]' if self.phase == 2 else ''}", True, label_color)
        surface.blit(label, (sx - label.get_width() // 2, sy - self.height - 20))
        if self.ability_timer > 0:                    # name of the ability it just used
            ability = font_med.render(self.ability_text, True, YELLOW)
            surface.blit(ability, (sx - ability.get_width() // 2, sy - self.height - 48))


    # =====================================================================================================
    # THE SIX WORLD BOSSES (2026-11-25): INFERNO, ROAD HOG, HIVE QUEEN, CRYO KING, FORGEMASTER, GLITCH
    # begin_world_move: an attack was just picked. update_world_move: once a frame while it runs.
    # tick_world_boss: things that carry on by themselves (fire pillars, icicles, hammers, holo clones).
    # =====================================================================================================
    def begin_world_move(self, target, arena_left, level_width):
        st = self.state
        timer, name = WORLD_BOSS_MOVES[st]
        self.state_timer = timer
        if name:
            self.announce(name)
        if st == "eruption":                                     # INFERNO: fire pillars under you (and around you)
            n = (3, 4, 5)[self.phase - 1]
            xs = [target.x] + [target.x + random.choice((-1, 1)) * random.randint(90, 300) for _ in range(n - 1)]
            for i, x in enumerate(xs):
                self.pillars.append([clamp(x, arena_left + 30, level_width - 30), ERUPTION_WARN + i * 8])
        elif st == "ram":                                        # ROAD HOG: revs up, then drives right across the arena
            mid = (arena_left + level_width) / 2
            self.ram_to = arena_left + 110 if self.x > mid else level_width - 110
            self.face_dir = 1 if self.ram_to > self.x else -1
        elif st == "freezebeam":                                 # CRYO KING: the beam starts pointing a little to one side of you
            self.beam_angle = math.atan2(target.y - 30 - (self.y - 96), target.x - self.x) - 0.35 * self.face_dir
        elif st == "icicles":
            for i in range((5, 6, 8)[self.phase - 1]):
                x = clamp(target.x + random.uniform(-260, 260), arena_left + 20, level_width - 20)
                self.icicles.append([x, 45 + i * 9])
        elif st == "hammer":                                     # FORGEMASTER: a hammer comes down where you're standing
            self.press.append([clamp(target.x, arena_left + 60, level_width - 60), HAMMER_WARN])
            if self.phase >= 2:
                self.press.append([clamp(target.x + random.choice((-1, 1)) * 170, arena_left + 60, level_width - 60), HAMMER_WARN + 20])
        elif st == "lasergrid":                                  # GLITCH: lines of laser across the arena, with a few gaps to stand in
            xs = list(range(int(arena_left) + 40, int(level_width) - 30, GRID_SPACING))
            gap = random.randrange(0, max(1, len(xs) - 2))
            keep = [x for i, x in enumerate(xs) if not gap <= i < gap + (2 if self.phase < 3 else 1)]
            self.grid = {"xs": keep, "t": GRID_WARN + GRID_FIRE, "hit": set()}
        elif st == "holo":
            self.decoys = []
            for k in (-1, 1) if self.phase < 3 else (-1, 1, 1):
                dx = k * random.randint(150, 280)
                self.decoys.append([clamp(self.x + dx, arena_left + 50, level_width - 50), self.y, HOLO_FRAMES, random.randint(30, 70)])
            self.summon_flash = 20
            play_sound("blink", self.x)

    def update_world_move(self, target, players, bullets, enemies, arena_left, level_width):
        st = self.state
        self.state_timer -= 1
        t = self.state_timer
        cy = self.y - self.height // 2
        done_wait = 30
        if st == "flamewave":                                    # INFERNO: waves of fire roll out along the floor - jump them!
            if t in (0, -26) or (t == -52 and self.phase >= 2):
                for d in (-1, 1):
                    w = Bullet(self.x + d * 50, GROUND_Y - 16, d, 0, 14, 5.0 + (0.6 if t < 0 else 0), (255, 140, 40), "enemy", style="groundwave")
                    w.radius = 16
                    bullets.append(w)
                add_shake(4)
            if t > -60:
                return
        elif st == "fireballs":                                  # INFERNO: lobs fireballs that arc down onto you
            if t % 14 == 0 and t >= 0:
                d = 1 if target.x >= self.x else -1
                reach = clamp(abs(target.x - self.x) / 300.0, 0.35, 1.25)
                fb = Bullet(self.x + d * 30, self.y - self.height + 20, d * reach * random.uniform(0.85, 1.1), -1.0, 16, 8, (255, 110, 30), "enemy", style="grenade")
                fb.radius = 9
                bullets.append(fb)
            if t > 0:
                return
        elif st == "eruption":
            if t > 0:
                return
        elif st == "ram":                                        # ROAD HOG: engine revving... then it drives at full speed
            if t > 0:
                if t % 6 == 0:
                    spawn_smoke(self.x - self.face_dir * 80, self.y - 20, 2, 7, 1.2)
                return
            speed = (11, 13, 15)[self.phase - 1]
            self.face_dir = 1 if self.ram_to > self.x else -1     # (it keeps facing the way it's driving, even past you)
            self.x += clamp(self.ram_to - self.x, -speed, speed)
            if t % 4 == 0:
                spawn_sparks(self.x - self.face_dir * 60, GROUND_Y - 4, (255, 200, 120), 2, 3, 12)
            if abs(self.x - self.ram_to) > 2 and t > -150:
                return
            add_shake(6)
            play_sound("boss_slam", self.x)
            self.home_x = self.x
            done_wait = 20
        elif st == "tirebombs":                                  # ROAD HOG: rolls spiky tires along the ground at you
            if t % 16 == 0 and t >= 0:
                d = 1 if target.x >= self.x else -1
                tire = Bullet(self.x + d * 80, GROUND_Y - 13, d, 0, 14, (4.2, 4.8, 5.4)[self.phase - 1], (52, 50, 56), "enemy")
                tire.radius = 13
                bullets.append(tire)
            if t > 0:
                return
        elif st == "missiles":                                   # ROAD HOG: a rack on its roof fires missiles that rain down
            if t % (12 if self.phase == 1 else 8) == 0 and t >= 0:
                mx = clamp(target.x + random.uniform(-200, 200), arena_left + 30, level_width - 30)
                m = Bullet(mx, -30, 0, 1, 14, 3.5, (255, 150, 60), "enemy", style="meteor")
                m.radius = 8
                bullets.append(m)
            if t > 0:
                return
        elif st == "hatch":                                      # HIVE QUEEN: wasps hatch out of the hive
            if sum(1 for e in enemies if e.alive and e.x >= arena_left - 100) < 7:
                for k in range((2, 3, 3)[self.phase - 1]):
                    wasp = Enemy("wasp", clamp(self.x + random.choice((-1, 1)) * random.randint(30, 90), arena_left + 40, level_width - 40), self.y - 100, 1.0)
                    wasp.awake = True
                    wasp.hover_y = self.y - random.randint(150, 230)
                    enemies.append(wasp)
                self.summon_flash = 25
        elif st == "acid":                                       # HIVE QUEEN: spits globs of acid in an arc
            if t in (30, 20, 10) or (self.phase >= 2 and t == 0):
                d = 1 if target.x >= self.x else -1
                reach = clamp(abs(target.x - self.x) / 300.0, 0.4, 1.3)
                for k in range(2):
                    g = Bullet(self.x + d * 20, self.y - self.height + 30, d * reach * random.uniform(0.8, 1.15), -0.95, 13, 8, (150, 230, 70), "enemy", style="grenade")
                    g.radius = 8
                    bullets.append(g)
            if t > 0:
                return
        elif st == "stings":                                     # HIVE QUEEN: volleys of fast stingers aimed at you
            if t in (40, 25, 10):
                n = (5, 5, 7)[self.phase - 1]
                aim = math.atan2(target.y - 26 - cy, target.x - self.x)
                for i in range(n):
                    a = aim + (i - (n - 1) / 2) * 0.13
                    sting = Bullet(self.x, cy, math.cos(a), math.sin(a), 9, 9.0, (255, 220, 70), "enemy")
                    sting.radius = 4
                    bullets.append(sting)
            if t > 0:
                return
        elif st == "shards":                                     # CRYO KING: a fan of ice shards
            n = (7, 9, 11)[self.phase - 1]
            aim = math.atan2(target.y - 26 - cy, target.x - self.x)
            for i in range(n):
                a = aim + (i - (n - 1) / 2) * 0.16
                sh = Bullet(self.x, cy - 20, math.cos(a), math.sin(a), 11, 7.0, (190, 235, 255), "enemy")
                sh.radius = 5
                bullets.append(sh)
            play_sound("shoot_laser", self.x)
        elif st == "freezebeam":                                 # CRYO KING: a beam of cold that sweeps after you - it hurts and SLOWS you
            if t < 70:
                ox, oy = self.x + self.face_dir * 40, self.y - 96
                want = math.atan2(target.y - 30 - oy, target.x - ox)
                self.beam_angle = turn_toward(self.beam_angle, want, (0.018, 0.024, 0.03)[self.phase - 1])
                ex, ey = ox + math.cos(self.beam_angle) * 900, oy + math.sin(self.beam_angle) * 900
                for pl in players:
                    if pl.state == "normal" and point_segment_distance(pl.x, pl.y - 25, ox, oy, ex, ey) < 18:
                        pl.slow_timer = max(pl.slow_timer, 90)
                        if t % 10 == 0:
                            pl.take_hit(FREEZE_BEAM_DAMAGE, quiet=True)
                if t % 12 == 0:
                    play_sound("hazard_zap", self.x)
            if t > 0:
                return
        elif st == "icicles":
            if t > 0:
                return
        elif st == "hammer":
            if t > 0:
                return
        elif st == "molten":                                     # FORGEMASTER: pours out blobs of molten metal
            if t % 12 == 0 and t >= 0:
                d = 1 if target.x >= self.x else -1
                reach = clamp(abs(target.x - self.x) / 300.0, 0.35, 1.25)
                blob = Bullet(self.x + d * 50, self.y - self.height + 40, d * reach * random.uniform(0.8, 1.15), -0.9, 15, 8, (255, 150, 40), "enemy", style="grenade")
                blob.radius = 9
                bullets.append(blob)
            if t > 0:
                return
        elif st == "build":                                      # FORGEMASTER: brand-new robots roll off its assembly line
            if sum(1 for e in enemies if e.alive and e.x >= arena_left - 100) < 8:
                for k in range((2, 2, 3)[self.phase - 1]):
                    bot = Enemy(random.choice(("walker", "walker", "jumper")), clamp(self.x + self.face_dir * (70 + 40 * k), arena_left + 40, level_width - 40), GROUND_Y, 1.0)
                    bot.patrol_range = (bot.x, 90)
                    bot.awake = True
                    enemies.append(bot)
                self.summon_flash = 22
                play_sound("door_open", self.x)
        elif st == "lasergrid":
            if self.grid is not None and self.grid["t"] > 0:
                return
        elif st == "holo":
            pass
        elif st == "neon":                                       # GLITCH: a spinning storm of neon bolts, pink and blue
            if t % 5 == 0 and t >= 0:
                arms = (3, 4, 5)[self.phase - 1]
                for k in range(arms):
                    a = self.spiral_angle + k * math.tau / arms
                    bolt = Bullet(self.x, cy, math.cos(a), math.sin(a), 9, 5.2, (255, 80, 220) if k % 2 else (80, 230, 255), "enemy")
                    bullets.append(bolt)
                self.spiral_angle += 0.33 * (1 if self.phase != 2 else -1)
            if t > 0:
                return
        self.state = "idle"
        self.attack_timer = self.attack_base + done_wait

    def tick_world_boss(self, target, players, bullets, enemies, arena_left, level_width):
        """INFERNO's fire pillars, CRYO KING's icicles, FORGEMASTER's hammers and GLITCH's grid and clones run by themselves."""
        if self.boss_type in ("dragon", "mothership", "titan"):
            return
        for pil in list(self.pillars):                           # fire pillars: glow, then ERUPT
            pil[1] -= 1
            if pil[1] == 0:
                play_sound("hazard_burst", pil[0])
                add_shake(3)
            if pil[1] <= 0:
                for pl in players:
                    if pl.state == "normal" and abs(pl.x - pil[0]) < ERUPTION_HALF_WIDTH and pl.y > GROUND_Y - 300 and pil[1] % 12 == 0:
                        pl.take_hit(ERUPTION_DAMAGE)
                if pil[1] % 3 == 0:
                    add_particle(pil[0] + random.uniform(-14, 14), GROUND_Y - random.uniform(0, 200), random.uniform(-0.6, 0.6), -random.uniform(1, 3),
                                 26, random.choice(FLAME_COLORS), 4, -0.02, "spark", 0.95)
            if pil[1] < -ERUPTION_BURN:
                self.pillars.remove(pil)
        for ic in list(self.icicles):                            # icicles: a shadow first, then they drop
            ic[1] -= 1
            if ic[1] <= 0:
                drop = Bullet(ic[0], -20, 0, 1, 14, 9, (200, 240, 255), "enemy")
                drop.radius = 7
                bullets.append(drop)
                self.icicles.remove(ic)
        for pr in list(self.press):                              # hammers: a red shadow, then SLAM
            pr[1] -= 1
            if pr[1] == 0:
                add_shake(9)
                play_sound("boss_slam", pr[0])
                explosions.append(Explosion(pr[0], GROUND_Y - 10, scale=1.3))
                for pl in players:
                    if pl.state == "normal" and abs(pl.x - pr[0]) < HAMMER_HALF_WIDTH and pl.y > GROUND_Y - 160:
                        pl.take_hit(HAMMER_DAMAGE)
                spawn_sparks(pr[0], GROUND_Y - 6, (255, 200, 120), 22, 7, 26)
            if pr[1] < -24:
                self.press.remove(pr)
        g = self.grid                                            # the laser grid: flickers, then fires
        if g is not None:
            g["t"] -= 1
            if g["t"] == GRID_FIRE:
                play_sound("hazard_zap", self.x)
            if 0 < g["t"] <= GRID_FIRE:
                for pl in players:
                    if pl.state == "normal" and id(pl) not in g["hit"] and any(abs(pl.x - x) < 12 for x in g["xs"]):
                        g["hit"].add(id(pl))
                        pl.take_hit(GRID_DAMAGE)
            if g["t"] <= 0:
                self.grid = None
        for dc in list(self.decoys):                             # holo clones: they shoot at you too (but they're only light)
            dc[2] -= 1
            dc[3] -= 1
            if dc[3] <= 0:
                a = math.atan2(target.y - 26 - (dc[1] - self.height // 2), target.x - dc[0])
                bullets.append(Bullet(dc[0], dc[1] - self.height // 2, math.cos(a), math.sin(a), 8, 7, (255, 120, 230), "enemy"))
                dc[3] = random.randint(55, 85)
            if dc[2] <= 0 or not self.alive:
                spawn_sparks(dc[0], dc[1] - 50, (255, 120, 230), 14, 5, 20)
                self.decoys.remove(dc)

    def draw_world_fx(self, surface, sx, sy, cam_x):
        """The world bosses' warnings and effects (not shaded like metal): pillars, icicle shadows, hammers, the beam, the grid, the clones."""
        for x, f in self.pillars:
            px = int(x - cam_x)
            if f > 0:                                            # a glowing crack where it will erupt
                k = 1 - f / (ERUPTION_WARN + 40)
                draw_glow(surface, px, GROUND_Y - 4, 26 + int(14 * k), (255, 110, 30), 0.5 + 0.4 * k)
                pygame.draw.line(surface, (255, 170, 60), (px - 18, GROUND_Y - 2), (px + 18, GROUND_Y - 2), 3)
            else:                                                # a column of fire
                h = int(260 * min(1.0, -f / 6.0))
                col = pygame.Surface((ERUPTION_HALF_WIDTH * 2, max(1, h)), pygame.SRCALPHA)
                col.fill((255, 120, 30, 170))
                pygame.draw.rect(col, (255, 230, 150, 200), (ERUPTION_HALF_WIDTH - 9, 0, 18, max(1, h)))
                surface.blit(col, (px - ERUPTION_HALF_WIDTH, GROUND_Y - h))
                draw_glow(surface, px, GROUND_Y - h // 2, 60, (255, 140, 40), 0.7)
        for x, f in self.icicles:                                # a shadow where an icicle will land
            px = int(x - cam_x)
            w = 10 + int(20 * (1 - f / 120))
            pygame.draw.ellipse(surface, (150, 210, 255), (px - w, GROUND_Y - 4, w * 2, 8), 2)
        for x, f in self.press:
            px = int(x - cam_x)
            if f > 0:                                            # the red shadow of the hammer
                a = 90 + int(80 * math.sin(f * 0.5))
                shade = pygame.Surface((HAMMER_HALF_WIDTH * 2, 14), pygame.SRCALPHA)
                shade.fill((255, 40, 30, a))
                surface.blit(shade, (px - HAMMER_HALF_WIDTH, GROUND_Y - 10))
                top = int(-60 + 60 * (1 - f / HAMMER_WARN))      # the hammer, waiting at the top of the screen
            else:
                top = GROUND_Y - 110
            hy = top if f > 0 else GROUND_Y - 110
            pygame.draw.rect(surface, (40, 36, 40), (px - 8, -10, 16, hy + 10))                    # its piston
            pygame.draw.rect(surface, (20, 18, 22), (px - HAMMER_HALF_WIDTH - 2, hy - 2, HAMMER_HALF_WIDTH * 2 + 4, 104), border_radius=6)
            pygame.draw.rect(surface, (120, 100, 90), (px - HAMMER_HALF_WIDTH, hy, HAMMER_HALF_WIDTH * 2, 100), border_radius=5)
            pygame.draw.rect(surface, (255, 190, 50), (px - HAMMER_HALF_WIDTH, hy + 84, HAMMER_HALF_WIDTH * 2, 10))
        if self.state == "freezebeam":                            # the freeze beam (a thin warning line first)
            ox, oy = sx + self.face_dir * 40, sy - 96
            ex, ey = ox + math.cos(self.beam_angle) * 900, oy + math.sin(self.beam_angle) * 900
            if self.state_timer >= 70:
                if (self.state_timer // 4) % 2 == 0:
                    pygame.draw.line(surface, (170, 230, 255), (ox, oy), (int(ex), int(ey)), 1)
            else:
                pygame.draw.line(surface, (120, 210, 255), (ox, oy), (int(ex), int(ey)), 14)
                pygame.draw.line(surface, (235, 250, 255), (ox, oy), (int(ex), int(ey)), 5)
                draw_glow(surface, ox, oy, 30, (150, 220, 255), 0.8)
        g = self.grid
        if g is not None:
            firing = g["t"] <= GRID_FIRE
            for x in g["xs"]:
                px = int(x - cam_x)
                if firing:
                    pygame.draw.line(surface, (255, 60, 200), (px, 0), (px, GROUND_Y), 9)
                    pygame.draw.line(surface, (255, 220, 250), (px, 0), (px, GROUND_Y), 3)
                elif (g["t"] // 5) % 2 == 0:
                    pygame.draw.line(surface, (255, 90, 220), (px, 0), (px, GROUND_Y), 1)
        for dx, dy, left, _ in self.decoys:                      # the holo clones: see-through copies that flicker
            if left % 7 == 0:
                continue
            canvas = cached(("holo_canvas",), lambda: pygame.Surface((160, 180), pygame.SRCALPHA))
            canvas.fill((0, 0, 0, 0))
            self._draw_glitch(canvas, 80, 170)
            canvas.set_alpha(120)
            surface.blit(canvas, (int(dx - cam_x) - 80, int(dy) - 170))
            canvas.set_alpha(255)

    # -- INFERNO: a walking furnace, with a roaring fire behind its grate and two smoking chimneys --
    def _draw_inferno(self, surface, sx, sy):
        f = self.face_dir
        base = BOSS_COLORS["inferno"]
        plate, dark, ink = self._shade(base, 36), self._shade(base, -46), (20, 14, 12)
        hot = (255, 80, 30) if self.phase >= 2 else (255, 150, 40)
        flick = 0.75 + 0.25 * math.sin(self.anim_phase * 9)
        step = math.sin(self.anim_phase * 3) * 3
        for side in (-1, 1):                                     # stubby legs
            pygame.draw.rect(surface, ink, (sx + side * 28 - 14, sy - 38, 28, 30), border_radius=6)
            pygame.draw.rect(surface, dark, (sx + side * 28 - 12, sy - 36 + side * step, 24, 26), border_radius=5)
            pygame.draw.rect(surface, plate, (sx + side * 28 - 18, sy - 12, 36, 12), border_radius=4)
        for side in (-1, 1):                                     # chimneys
            cx = sx + side * 26
            pygame.draw.rect(surface, ink, (cx - 11, sy - 140, 22, 34), border_radius=3)
            pygame.draw.rect(surface, dark, (cx - 9, sy - 138, 18, 32), border_radius=3)
            pygame.draw.rect(surface, plate, (cx - 12, sy - 142, 24, 7), border_radius=2)
            draw_glow(surface, cx, sy - 146, 16, hot, 0.5 * flick)
        body = pygame.Rect(sx - 50, sy - 116, 100, 84)
        pygame.draw.rect(surface, ink, body.inflate(6, 6), border_radius=20)
        pygame.draw.rect(surface, base, body, border_radius=18)
        pygame.draw.rect(surface, plate, (body.x + 10, body.y + 6, body.width - 20, 14), border_radius=6)
        for i in range(3):                                       # iron bands
            pygame.draw.line(surface, dark, (body.x + 4, body.y + 30 + i * 18), (body.right - 4, body.y + 30 + i * 18), 2)
        mouth = pygame.Rect(sx - 30 + f * 4, sy - 84, 60, 36)    # the furnace mouth, with its grate
        pygame.draw.rect(surface, ink, mouth.inflate(6, 6), border_radius=10)
        inner = tuple(int(c * flick) for c in hot)
        pygame.draw.rect(surface, inner, mouth, border_radius=8)
        pygame.draw.rect(surface, (255, 230, 150), mouth.inflate(-26, -18), border_radius=6)
        for i in range(5):
            gx = mouth.x + 6 + i * 12
            pygame.draw.line(surface, ink, (gx, mouth.y + 2), (gx, mouth.bottom - 2), 3)
        draw_glow(surface, mouth.centerx, mouth.centery, 44, hot, 0.65 * flick)
        for side in (-1, 1):                                     # eyes: two hot slits
            pygame.draw.rect(surface, hot, (sx + side * 16 - 7 + f * 4, sy - 104, 14, 5), border_radius=2)
            draw_glow(surface, sx + side * 16 + f * 4, sy - 102, 10, hot, 0.8)
        raise_arm = -18 if self.state in ("fireballs", "flamewave", "eruption") else 0
        for side in (-1, 1):                                     # arms, with flame jets for hands
            sxh, syh = sx + side * 50, sy - 92
            hx, hy = sx + side * 74, sy - 56 + raise_arm
            pygame.draw.line(surface, ink, (sxh, syh), (hx, hy), 20)
            pygame.draw.line(surface, dark, (sxh, syh), (hx, hy), 15)
            pygame.draw.circle(surface, ink, (hx, hy), 12)
            pygame.draw.circle(surface, plate, (hx, hy), 10)
            pygame.draw.circle(surface, hot, (hx, hy), 5)
        self._draw_cracks(surface, sx, sy, 41)

    # -- ROAD HOG: a giant armoured truck with a spiked plough, three huge wheels and a missile rack --
    def _draw_roadhog(self, surface, sx, sy):
        f = self.face_dir
        base = BOSS_COLORS["roadhog"]
        plate, dark, ink = self._shade(base, 40), self._shade(base, -46), (16, 16, 18)
        revving = self.state == "ram" and self.state_timer > 0
        shake = random.randint(-1, 1) if revving else 0
        sy += shake
        back, front = sx - f * 85, sx + f * 85
        cargo = pygame.Rect(min(back, sx + f * 18), sy - 84, 103, 56)
        cab = pygame.Rect(min(sx + f * 18, sx + f * 76), sy - 72, 58, 46)
        for r, c in ((cargo, base), (cab, plate)):
            pygame.draw.rect(surface, ink, r.inflate(6, 6), border_radius=8)
            pygame.draw.rect(surface, c, r, border_radius=7)
        for i in range(0, cargo.width - 10, 13):                 # hazard stripes on the side
            x = cargo.x + 6 + i
            pygame.draw.polygon(surface, (240, 190, 50), [(x, cargo.bottom - 4), (x + 6, cargo.bottom - 4), (x + 12, cargo.bottom - 14), (x + 6, cargo.bottom - 14)])
        pygame.draw.rect(surface, dark, (cargo.x + 4, cargo.y + 6, cargo.width - 8, 10), border_radius=3)
        win = pygame.Rect(cab.x + 8, cab.y + 6, cab.width - 16, 16)       # the windscreen, with a red glow behind it
        pygame.draw.rect(surface, (40, 20, 24), win, border_radius=4)
        pygame.draw.rect(surface, (255, 70, 50) if self.phase >= 2 else (255, 150, 60), win.inflate(-20, -10), border_radius=3)
        rack = pygame.Rect(cargo.centerx - 26, cargo.y - 18, 52, 16)       # the missile rack on the roof
        pygame.draw.rect(surface, ink, rack.inflate(4, 4), border_radius=4)
        pygame.draw.rect(surface, dark, rack, border_radius=3)
        for i in range(4):
            lit = self.state == "missiles" and (self.state_timer // 3 + i) % 2 == 0
            pygame.draw.circle(surface, (255, 200, 90) if lit else (40, 36, 34), (rack.x + 8 + i * 12, rack.centery), 4)
        stack = sx + f * 12                                      # exhaust stack
        pygame.draw.rect(surface, ink, (stack - 6, sy - 112, 12, 30), border_radius=3)
        pygame.draw.rect(surface, plate, (stack - 4, sy - 110, 8, 28), border_radius=2)
        if revving:
            draw_glow(surface, stack, sy - 116, 16, (255, 140, 60), 0.8)
        plough = [(front - f * 8, sy - 64), (front + f * 12, sy - 46), (front + f * 12, sy - 16), (front - f * 8, sy - 12)]
        pygame.draw.polygon(surface, dark, plough)
        pygame.draw.polygon(surface, ink, plough, 3)
        for i in range(3):                                       # its spikes
            y = sy - 54 + i * 15
            pygame.draw.polygon(surface, (210, 214, 222), [(front + f * 12, y), (front + f * 26, y + 5), (front + f * 12, y + 10)])
        light = (255, 250, 200) if not revving or (self.state_timer // 4) % 2 == 0 else (255, 120, 60)
        pygame.draw.circle(surface, light, (front - f * 4, sy - 52), 6)
        draw_glow(surface, front + f * 6, sy - 52, 24, light, 0.8)
        spin = self.x * 0.09
        for wx in (back + f * 24, sx - f * 18, front - f * 30):  # three big wheels
            wx = int(wx)
            pygame.draw.circle(surface, ink, (wx, sy - 17), 19)
            pygame.draw.circle(surface, (34, 34, 38), (wx, sy - 17), 17)
            pygame.draw.circle(surface, plate, (wx, sy - 17), 8)
            for k in range(3):
                a = spin + k * math.tau / 3
                pygame.draw.line(surface, ink, (wx, sy - 17), (wx + int(math.cos(a) * 15), sy - 17 + int(math.sin(a) * 15)), 3)
        self._draw_cracks(surface, sx, sy, 53)

    # -- HIVE QUEEN: a swamp hive of stacked honeycomb, with the queen's head on top and buzzing wings --
    def _draw_hive(self, surface, sx, sy):
        base = BOSS_COLORS["hive"]
        plate, dark, ink = self._shade(base, 40), self._shade(base, -44), (22, 20, 10)
        bob = int(3 * math.sin(self.anim_phase * 2))
        eye = (255, 70, 40) if self.phase >= 2 else (150, 255, 90)
        tiers = ((108, 36, sy - 36), (94, 34, sy - 68), (74, 30, sy - 96))
        for i, (w, h, y) in enumerate(tiers):
            r = pygame.Rect(sx - w // 2, y + (bob if i == 2 else 0), w, h)
            pygame.draw.ellipse(surface, ink, r.inflate(6, 6))
            pygame.draw.ellipse(surface, base if i % 2 == 0 else plate, r)
            for k in range(-2, 3):                               # honeycomb holes
                hx = r.centerx + k * (w // 6)
                pygame.draw.circle(surface, dark, (hx, r.centery + 2), 5)
                if (k + i + int(self.anim_phase * 2)) % 4 == 0:
                    pygame.draw.circle(surface, eye, (hx, r.centery + 2), 2)
        hy = sy - 112 + bob
        wingk = abs(math.sin(self.anim_phase * 14))              # buzzing wings
        for side in (-1, 1):
            wr = pygame.Rect(0, 0, 54, int(14 + 14 * wingk))
            wr.center = (sx + side * 40, hy - 6)
            pygame.draw.ellipse(surface, (200, 230, 210), wr)
            pygame.draw.ellipse(surface, ink, wr, 2)
        pygame.draw.circle(surface, ink, (sx, hy), 21)
        pygame.draw.circle(surface, plate, (sx, hy), 19)
        for side in (-1, 1):
            pygame.draw.line(surface, ink, (sx + side * 6, hy - 16), (sx + side * 18, hy - 36), 3)          # antennae
            pygame.draw.circle(surface, eye, (sx + side * 18, hy - 36), 4)
            pygame.draw.circle(surface, eye, (sx + side * 8, hy - 2), 5)                                     # eyes
            draw_glow(surface, sx + side * 8, hy - 2, 10, eye, 0.8)
        pygame.draw.polygon(surface, ink, [(sx - 5, hy + 12), (sx + 5, hy + 12), (sx, hy + 24)])               # its stinger-jaw
        self._draw_cracks(surface, sx, sy, 67)

    # -- CRYO KING: a frost giant in blue armour, with a crown and shoulders of ice and a freeze cannon for a hand --
    def _draw_cryo(self, surface, sx, sy):
        f = self.face_dir
        base = BOSS_COLORS["cryo"]
        plate, dark, ink = self._shade(base, 42), self._shade(base, -40), (14, 18, 26)
        ice, core = (200, 240, 255), ((255, 90, 120) if self.phase >= 2 else (120, 220, 255))
        for side in (-1, 1):                                     # legs
            pygame.draw.line(surface, ink, (sx + side * 22, sy - 62), (sx + side * 26, sy - 8), 22)
            pygame.draw.line(surface, dark, (sx + side * 22, sy - 62), (sx + side * 26, sy - 8), 17)
            pygame.draw.rect(surface, plate, (sx + side * 26 - 18, sy - 12, 36, 12), border_radius=4)
        body = pygame.Rect(sx - 44, sy - 116, 88, 60)
        pygame.draw.rect(surface, ink, body.inflate(6, 6), border_radius=14)
        pygame.draw.rect(surface, base, body, border_radius=12)
        pygame.draw.rect(surface, plate, (body.x + 8, body.y + 6, body.width - 16, 14), border_radius=5)
        draw_glow(surface, sx, sy - 82, 26, core, 0.6)           # its cold core
        pygame.draw.polygon(surface, core, [(sx, sy - 96), (sx + 10, sy - 82), (sx, sy - 68), (sx - 10, sy - 82)])
        for side in (-1, 1):                                     # shoulders of ice
            shx = sx + side * 46
            pygame.draw.circle(surface, ink, (shx, sy - 108), 16)
            pygame.draw.circle(surface, plate, (shx, sy - 108), 14)
            for k in (-1, 0, 1):
                pygame.draw.polygon(surface, ice, [(shx + k * 8 - 5, sy - 116), (shx + k * 8 + 5, sy - 116), (shx + k * 11 + side * 3, sy - 138 + abs(k) * 6)])
        pygame.draw.circle(surface, ink, (sx, sy - 128), 17)     # the head and its ice crown
        pygame.draw.circle(surface, plate, (sx, sy - 128), 15)
        for k in range(-2, 3):
            pygame.draw.polygon(surface, ice, [(sx + k * 7 - 4, sy - 140), (sx + k * 7 + 4, sy - 140), (sx + k * 7, sy - 156 + abs(k) * 4)])
        pygame.draw.rect(surface, core, (sx - 9 + f * 4, sy - 131, 18, 5), border_radius=2)
        draw_glow(surface, sx + f * 4, sy - 129, 12, core, 0.8)
        back_hand = (sx - f * 62, sy - 64)                        # one arm hangs, the other is a freeze cannon
        pygame.draw.line(surface, ink, (sx - f * 44, sy - 106), back_hand, 18)
        pygame.draw.line(surface, dark, (sx - f * 44, sy - 106), back_hand, 13)
        pygame.draw.circle(surface, plate, back_hand, 11)
        gun = (sx + f * 40, sy - 96)
        a = self.beam_angle if self.state == "freezebeam" else (0 if f > 0 else math.pi)
        tip = (gun[0] + math.cos(a) * 34, gun[1] + math.sin(a) * 34)
        pygame.draw.line(surface, ink, gun, tip, 18)
        pygame.draw.line(surface, plate, gun, tip, 12)
        pygame.draw.circle(surface, ice, (int(tip[0]), int(tip[1])), 6)
        self._draw_cracks(surface, sx, sy, 79)

    # -- FORGEMASTER: a factory on legs - a furnace belly, a crane arm, gears, and an assembly hatch --
    def _draw_forge(self, surface, sx, sy):
        f = self.face_dir
        base = BOSS_COLORS["forge"]
        plate, dark, ink = self._shade(base, 40), self._shade(base, -44), (18, 14, 14)
        hot = (255, 90, 40) if self.phase >= 2 else (255, 170, 60)
        for side in (-1, 1):                                     # thick legs on treads
            pygame.draw.rect(surface, ink, (sx + side * 36 - 16, sy - 52, 32, 44), border_radius=6)
            pygame.draw.rect(surface, dark, (sx + side * 36 - 14, sy - 50, 28, 40), border_radius=5)
            pygame.draw.rect(surface, (40, 38, 40), (sx + side * 36 - 24, sy - 14, 48, 14), border_radius=7)
            for k in range(4):
                pygame.draw.circle(surface, plate, (sx + side * 36 - 16 + k * 11, sy - 7), 3)
        body = pygame.Rect(sx - 60, sy - 124, 120, 76)
        pygame.draw.rect(surface, ink, body.inflate(6, 6), border_radius=10)
        pygame.draw.rect(surface, base, body, border_radius=9)
        pygame.draw.rect(surface, plate, (body.x + 8, body.y + 6, body.width - 16, 12), border_radius=4)
        belly = pygame.Rect(sx - 26, sy - 100, 52, 30)           # the furnace window
        pygame.draw.rect(surface, ink, belly.inflate(4, 4), border_radius=6)
        pygame.draw.rect(surface, hot, belly, border_radius=5)
        draw_glow(surface, belly.centerx, belly.centery, 36, hot, 0.6)
        hatch = pygame.Rect(sx + f * 40 - 14, sy - 76, 28, 26)    # the assembly hatch robots come out of
        pygame.draw.rect(surface, dark, hatch, border_radius=3)
        open_k = 1 if self.summon_flash > 0 else 0
        pygame.draw.rect(surface, (255, 200, 80) if open_k else ink, hatch.inflate(-8, -8), border_radius=2)
        for side in (-1, 1):                                     # gears on its shoulders
            gx, gy = sx + side * 46, sy - 128
            rot = self.anim_phase * (2 if side > 0 else -2)
            for k in range(8):
                a = rot + k * math.tau / 8
                pygame.draw.circle(surface, plate, (int(gx + math.cos(a) * 16), int(gy + math.sin(a) * 16)), 5)
            pygame.draw.circle(surface, ink, (gx, gy), 15)
            pygame.draw.circle(surface, plate, (gx, gy), 13)
            pygame.draw.circle(surface, dark, (gx, gy), 5)
        pygame.draw.rect(surface, ink, (sx - 14, sy - 150, 28, 26), border_radius=5)       # a small head with a visor
        pygame.draw.rect(surface, plate, (sx - 12, sy - 148, 24, 22), border_radius=4)
        pygame.draw.rect(surface, hot, (sx - 9 + f * 2, sy - 142, 18, 6), border_radius=2)
        arm_up = -30 if self.state in ("hammer", "molten") else 0
        elbow = (sx + f * 80, sy - 136 + arm_up)                 # the crane arm, with a ladle of molten metal
        pygame.draw.line(surface, ink, (sx + f * 50, sy - 112), elbow, 16)
        pygame.draw.line(surface, (240, 190, 50), (sx + f * 50, sy - 112), elbow, 10)
        pygame.draw.line(surface, ink, elbow, (elbow[0] + f * 10, elbow[1] + 40), 6)
        ladle = pygame.Rect(0, 0, 30, 18)
        ladle.center = (elbow[0] + f * 10, elbow[1] + 48)
        pygame.draw.ellipse(surface, ink, ladle.inflate(4, 4))
        pygame.draw.ellipse(surface, dark, ladle)
        pygame.draw.ellipse(surface, hot, ladle.inflate(-8, -10))
        self._draw_cracks(surface, sx, sy, 97)

    # -- GLITCH: a hologram machine that never quite holds still - a screen for a face, and slices that jump sideways --
    def _draw_glitch(self, surface, sx, sy):
        base = BOSS_COLORS["glitch"]
        plate, dark, ink = self._shade(base, 50), self._shade(base, -30), (14, 10, 24)
        pink, blue = (255, 80, 220), (80, 230, 255)
        hover = int(6 * math.sin(self.anim_phase * 2))
        y0 = sy - 14 + hover
        body = [(sx - 30, y0 - 80), (sx + 30, y0 - 80), (sx + 18, y0 - 18), (sx, y0), (sx - 18, y0 - 18)]
        pygame.draw.polygon(surface, ink, body)
        pygame.draw.polygon(surface, base, [(x * 0.92 + sx * 0.08, y * 0.98 + (y0 - 40) * 0.02) for x, y in body])
        for i in range(4):                                       # bright circuit lines
            pygame.draw.line(surface, pink if i % 2 else blue, (sx - 22 + i * 4, y0 - 72 + i * 12), (sx + 22 - i * 4, y0 - 72 + i * 12), 2)
        head = pygame.Rect(sx - 24, y0 - 120, 48, 36)            # its head is a screen...
        pygame.draw.rect(surface, ink, head.inflate(6, 6), border_radius=8)
        pygame.draw.rect(surface, plate, head, border_radius=7)
        scr = head.inflate(-10, -10)
        pygame.draw.rect(surface, (20, 10, 40), scr, border_radius=4)
        mood = pink if self.phase >= 2 else blue                 # ...with a face on it
        for side in (-1, 1):
            pygame.draw.rect(surface, mood, (scr.centerx + side * 8 - 3, scr.y + 6, 6, 6))
        pygame.draw.line(surface, mood, (scr.centerx - 8, scr.bottom - 7), (scr.centerx + 8, scr.bottom - (4 if self.phase >= 2 else 9)), 2)
        for side in (-1, 1):                                     # floating hands
            hx, hy = sx + side * 46, y0 - 62 + int(5 * math.sin(self.anim_phase * 3 + side))
            pygame.draw.circle(surface, ink, (hx, hy), 11)
            pygame.draw.circle(surface, plate, (hx, hy), 9)
            pygame.draw.circle(surface, pink if side > 0 else blue, (hx, hy), 4)
        pygame.draw.circle(surface, blue, (sx, y0 + 6), 5)       # the light it floats on
        draw_glow(surface, sx, y0 + 8, 22, blue, 0.6)
        if random.random() < 0.35:                               # a GLITCH: a slice of it jumps sideways for a moment
            band = random.randint(int(y0 - 120), int(y0 - 20))
            pygame.draw.rect(surface, random.choice((pink, blue)), (sx - 34 + random.randint(-10, 10), band, 68, 3))
        self._draw_cracks(surface, sx, sy, 89)

    # -- The Mothership: a wide flying saucer with a glass dome, a ring of running lights and a beam emitter underneath --
    def _draw_tractor_beam(self, surface, sx, sy):
        total = TRACTOR_WARN + (130, 160, 190)[self.phase - 1]
        on = self.state_timer < total - TRACTOR_WARN
        top, bottom = sy + 4, GROUND_Y
        if not on:                                                            # warning: the edges of where the beam will be, flickering
            if (self.state_timer // 4) % 2 == 0:
                for side in (-1, 1):
                    pygame.draw.line(surface, (150, 255, 220), (sx + side * 14, top), (sx + side * TRACTOR_HALF_WIDTH, bottom), 1)
                pygame.draw.ellipse(surface, (150, 255, 220), (sx - TRACTOR_HALF_WIDTH, bottom - 6, TRACTOR_HALF_WIDTH * 2, 12), 1)
            return
        h = max(8, bottom - top)
        beam = pygame.Surface((TRACTOR_HALF_WIDTH * 2 + 8, h), pygame.SRCALPHA)
        c = TRACTOR_HALF_WIDTH + 4
        flick = 0.8 + 0.2 * math.sin(self.anim_phase * 9)
        pygame.draw.polygon(beam, (110, 255, 210, int(70 * flick)), [(c - 16, 0), (c + 16, 0), (c + TRACTOR_HALF_WIDTH, h), (c - TRACTOR_HALF_WIDTH, h)])
        pygame.draw.polygon(beam, (200, 255, 240, int(80 * flick)), [(c - 7, 0), (c + 7, 0), (c + TRACTOR_HALF_WIDTH // 2, h), (c - TRACTOR_HALF_WIDTH // 2, h)])
        for i in range(5):                                                    # rings of light sliding up the beam
            f = ((self.anim_phase * 0.9 + i / 5) % 1.0)
            y = int(h * (1 - f))
            half = int(16 + (TRACTOR_HALF_WIDTH - 16) * (y / h))
            pygame.draw.ellipse(beam, (230, 255, 245, 150), (c - half, y - 4, half * 2, 8), 2)
        surface.blit(beam, (sx - c, top))
        draw_glow(surface, sx, bottom - 6, 60, (110, 255, 210), 0.55)

    def _draw_mothership(self, surface, sx, sy):
        base = BOSS_COLORS["mothership"]
        light, mid, dark, ink, bolt = self._shade(base, 50), self._shade(base, 14), self._shade(base, -48), (16, 16, 22), (224, 228, 238)
        hot = (255, 90, 70) if self.phase >= 2 else (110, 255, 210)
        w, cy = self.width, sy - 24                                           # cy = the middle of the hull's rim
        bob = int(2 * math.sin(self.anim_phase * 2.2))
        for side in (-1, 1):                                                  # two engine pods under the rim
            px = sx + side * 58
            pygame.draw.rect(surface, ink, (px - 13, cy + 6, 26, 18), border_radius=6)
            pygame.draw.rect(surface, dark, (px - 11, cy + 8, 22, 14), border_radius=5)
            pygame.draw.ellipse(surface, (255, 200, 120), (px - 8, cy + 19, 16, 6))
            draw_glow(surface, px, cy + 26, 14, (255, 170, 80), 0.6)
        emit = pygame.Rect(sx - 24, cy + 8, 48, 18)                           # the beam emitter in the middle of its belly
        pygame.draw.ellipse(surface, ink, emit.inflate(6, 6))
        pygame.draw.ellipse(surface, dark, emit)
        charging = self.state == "tractor"
        pygame.draw.ellipse(surface, hot if charging else self._shade(hot, -90), emit.inflate(-14, -8))
        if charging:
            draw_glow(surface, sx, cy + 18, 30, hot, 0.8)
        hull = pygame.Rect(sx - w // 2, cy - 14, w, 34)                       # the saucer itself: a wide rim with a raised deck on top
        pygame.draw.ellipse(surface, ink, hull.inflate(6, 6))
        pygame.draw.ellipse(surface, mid, hull)
        pygame.draw.ellipse(surface, light, (hull.x + 10, hull.y + 2, w - 20, 14))
        pygame.draw.arc(surface, dark, hull, math.pi, math.tau, 3)            # the shaded underside of the rim
        deck = pygame.Rect(sx - 50, cy - 26, 100, 24)
        pygame.draw.ellipse(surface, ink, deck.inflate(4, 4))
        pygame.draw.ellipse(surface, self._shade(base, 30), deck)
        for i in range(-3, 4):                                                # panel seams fanning across the hull
            pygame.draw.line(surface, dark, (sx + i * 15, cy - 12), (sx + i * 26, cy + 14), 1)
        n_lights = 11
        for i in range(n_lights):                                             # a ring of running lights round the rim
            lx = sx - w // 2 + 12 + i * (w - 24) // (n_lights - 1)
            ly = cy + 7 + int(6 * math.sin(math.pi * i / (n_lights - 1)))
            lit_now = (int(self.anim_phase * 5) + i) % 4 == 0
            pygame.draw.circle(surface, ink, (lx, ly), 4)
            pygame.draw.circle(surface, hot if lit_now else self._shade(hot, -110), (lx, ly), 3)
            if lit_now:
                draw_glow(surface, lx, ly, 9, hot, 0.7)
        dome = pygame.Rect(sx - 30, cy - 48 + bob // 2, 60, 44)               # the glass dome, with something red watching from inside
        pygame.draw.ellipse(surface, ink, dome.inflate(4, 4))
        pygame.draw.ellipse(surface, (40, 70, 96), dome)
        pygame.draw.rect(surface, self._shade(base, 30), (sx - 34, cy - 24, 68, 8), border_radius=4)
        eye = (255, 60, 40) if self.phase >= 2 else (255, 200, 80)
        ex = sx + self.face_dir * 7
        pygame.draw.ellipse(surface, ink, (ex - 11, dome.y + 12, 22, 14))
        pygame.draw.ellipse(surface, eye, (ex - 8, dome.y + 14, 16, 10))
        pygame.draw.ellipse(surface, (20, 10, 10), (ex - 2 + self.face_dir * 2, dome.y + 15, 5, 8))
        draw_glow(surface, ex, dome.y + 19, 14, eye, 0.6)
        pygame.draw.arc(surface, (220, 245, 255), dome.inflate(-10, -10), 1.8, 2.8, 2)       # a glint on the glass
        for side in (-1, 1):                                                  # antennae, and rivets along the rim
            ax = sx + side * 40
            pygame.draw.line(surface, ink, (ax, cy - 24), (ax + side * 8, cy - 44), 2)
            pygame.draw.circle(surface, hot, (ax + side * 8, cy - 45), 3)
        for i in range(8):
            rx = sx - w // 2 + 22 + i * (w - 44) // 7
            pygame.draw.circle(surface, bolt, (rx, cy - 5 - int(5 * math.sin(math.pi * i / 7))), 1)
        if self.state == "warp" and self.state_timer > 16:                    # warping out: it crackles
            for _ in range(5):
                x0, y0 = sx + random.randint(-w // 2, w // 2), cy + random.randint(-30, 20)
                pygame.draw.line(surface, (190, 255, 240), (x0, y0), (x0 + random.randint(-18, 18), y0 + random.randint(-12, 12)), 2)
        self._draw_cracks(surface, sx, sy, 41)

    # -- LIMBS and WEAPONS: jointed legs, arms and fists, tank tracks, proper gun barrels (painted over the simple shapes underneath) --
    def _draw_limbs(self, surface, sx, sy):
        t, f, w, h = self.boss_type, self.face_dir, self.width, self.height
        base = BOSS_COLORS.get(t, (90, 90, 100))
        mid, light, dark, ink, bolt = self._shade(base, 12), self._shade(base, 45), self._shade(base, -50), (16, 16, 20), (220, 222, 230)

        def limb(a, b, width, color):
            """One piece of an arm or leg: a thick dark-edged bar from a to b."""
            pygame.draw.line(surface, ink, a, b, width + 4)
            pygame.draw.line(surface, color, a, b, width)

        def joint(p, r):
            pygame.draw.circle(surface, ink, (int(p[0]), int(p[1])), r + 2)
            pygame.draw.circle(surface, light, (int(p[0]), int(p[1])), r)
            pygame.draw.circle(surface, dark, (int(p[0]), int(p[1])), max(1, r // 2))

        def plate(points, color):
            pygame.draw.polygon(surface, color, points)
            pygame.draw.polygon(surface, ink, points, 2)

        if t == "brute":
            lean = f * (6 if self.state == "charge" else 0)
            for lx in (-28, 28):                                                  # armoured shins with knee caps
                x = sx + lx
                plate([(x - 12, sy - 22), (x + 12, sy - 22), (x + 14, sy - 5), (x - 14, sy - 5)], mid)
                pygame.draw.line(surface, dark, (x, sy - 20), (x, sy - 7), 1)
                joint((x, sy - 24), 6)
            head_y = sy - h + 6                                                   # a jaw grille under the eye
            for k in (-8, -4, 0, 4, 8):
                pygame.draw.line(surface, bolt, (sx + lean + k, head_y + 6), (sx + lean + k, head_y + 10), 1)
        elif t == "sniper":
            for side in (-1, 1):                                                  # jointed stabiliser legs with foot pads
                hip, knee, foot = (sx + side * 5, sy - 21), (sx + side * 15, sy - 11), (sx + side * 17, sy - 1)
                limb(hip, knee, 5, mid)
                limb(knee, foot, 3, (150, 156, 170))
                joint(knee, 3)
                pygame.draw.rect(surface, ink, (foot[0] - 8, sy - 4, 16, 5), border_radius=2)
                pygame.draw.rect(surface, light, (foot[0] - 7, sy - 4, 14, 3), border_radius=1)
            eye_y = sy - h + 26
            angle = self.telegraph_angle if self.state == "snipe" else (0 if f > 0 else math.pi)
            ca, sa = math.cos(angle), math.sin(angle)
            def along(d, off):                                                     # a point d along the rifle, `off` above it
                return (sx + ca * d + sa * off, eye_y + sa * d - ca * off)
            limb(along(-16, 0), along(-4, 0), 6, (70, 52, 40))                    # the stock
            limb(along(18, 7), along(32, 7), 3, (40, 44, 54))                     # a scope on top of the barrel
            pygame.draw.circle(surface, (150, 220, 255), [int(v) for v in along(33, 7)], 2)
            limb(along(46, 0), along(52, 0), 5, (70, 74, 86))                     # the muzzle brake
            collar = [(sx - 15, sy - h + 40), (sx + 15, sy - h + 40), (sx + 10, sy - h + 48), (sx - 10, sy - h + 48)]
            plate(collar, dark)
        elif t == "swarm":
            cy = sy - h // 2
            for lx in (-30, -16, 16, 30):                                         # thicker, spiny legs
                hip, knee = (sx + lx // 2, sy - h + 44), (sx + lx, sy - 22)
                foot = (sx + lx + (6 if lx < 0 else -6), sy - 2)
                limb(knee, foot, 3, dark)
                side = -1 if lx < 0 else 1
                for k in (0.35, 0.7):
                    px, py = knee[0] + (foot[0] - knee[0]) * k, knee[1] + (foot[1] - knee[1]) * k
                    pygame.draw.line(surface, ink, (px, py), (px + side * 6, py - 3), 2)
            r = w // 2
            for i in range(7):                                                    # a row of spines along the top of its shell
                a = math.radians(-150 + i * 20)
                bx, by = sx + math.cos(a) * (r - 2), cy - 18 + math.sin(a) * (r - 2)
                tip = (sx + math.cos(a) * (r + 10), cy - 18 + math.sin(a) * (r + 10))
                plate([(bx - math.sin(a) * 4, by + math.cos(a) * 4), (bx + math.sin(a) * 4, by - math.cos(a) * 4), tip], dark)
            for podx in (-r + 4, r - 4):                                          # a bright ring round every launch pod
                for pody in (cy - 26, cy - 2, cy + 20):
                    pygame.draw.circle(surface, light, (sx + podx, pody), 7, 1)
        elif t == "juggernaut":
            track = pygame.Rect(sx - 56, sy - 21, 112, 21)                        # real tank tracks round its wheels
            pygame.draw.rect(surface, (34, 34, 40), track, border_radius=10)
            pygame.draw.rect(surface, ink, track, 2, border_radius=10)
            roll = int(self.x * 0.5) % 8
            for x in range(track.x + 6 - roll, track.right - 4, 8):
                if track.x + 5 < x < track.right - 5:
                    pygame.draw.line(surface, (90, 90, 100), (x, track.y + 1), (x, track.y + 4), 2)
                    pygame.draw.line(surface, (90, 90, 100), (x, track.bottom - 5), (x, track.bottom - 2), 2)
            for lx in (-42, -18, 18, 42):
                pygame.draw.circle(surface, ink, (sx + lx, sy - 10), 7)
                pygame.draw.circle(surface, mid, (sx + lx, sy - 10), 5)
            tube_base = (sx - f * (w // 2 - 14), sy - h + 26)                     # the mortar: a mount, and rings round the tube
            tube_tip = (tube_base[0] - f * 10, tube_base[1] - 26)
            joint(tube_base, 7)
            for k in (0.4, 0.75):
                px, py = tube_base[0] + (tube_tip[0] - tube_base[0]) * k, tube_base[1] + (tube_tip[1] - tube_base[1]) * k
                pygame.draw.line(surface, bolt, (px - 6, py - 2 * f), (px + 6, py + 2 * f), 2)
            shield_x = sx + f * (w // 2 - 4)                                       # a chevron and bolts on its shield
            top = sy - h + 20
            pygame.draw.lines(surface, (255, 200, 80), False, [(shield_x - 3, top + 22), (shield_x + 1, top + 28), (shield_x + 5, top + 22)], 2)
            for by in (top + 6, top + h - 54):
                pygame.draw.circle(surface, bolt, (shield_x + 1, by), 2)
            gun = pygame.Rect(min(sx + f * 20, sx + f * 20 + f * 58), sy - h + 56, 58, 9)       # a heavy cannon out of the front of the hull
            pygame.draw.rect(surface, ink, gun.inflate(2, 4))
            pygame.draw.rect(surface, (70, 72, 82), gun)
            pygame.draw.rect(surface, bolt, (gun.right - 7 if f > 0 else gun.x, gun.y - 2, 7, 13))
        elif t == "specter":
            if self.state != "teleport":
                for side in (-1, 1):                                              # each arm ends in a curved scythe blade
                    sh = (sx + side * (w // 3), sy - h + 30)
                    tip = (sh[0] + side * 20, sh[1] + 16)
                    blade = [tip, (tip[0] + side * 12, tip[1] - 10), (tip[0] + side * 9, tip[1] + 8), (tip[0] - side * 2, tip[1] + 20)]
                    pygame.draw.polygon(surface, (150, 240, 240), blade)
                    pygame.draw.polygon(surface, (240, 255, 255), blade, 1)
                hem = [(sx - w // 3, sy - 14), (sx + w // 3, sy - 14)]
                pygame.draw.line(surface, (120, 240, 240), hem[0], hem[1], 2)     # a glowing hem on its cloak
                for side in (-1, 1):                                              # two horns on its hood
                    plate([(sx + side * 6, sy - h + 6), (sx + side * 13, sy - h - 8), (sx + side * 10, sy - h + 9)], dark)
        elif t == "fortress":
            hull_top = sy - h + 24
            gun = pygame.Rect(sx + f * 44 if f > 0 else sx - 44 - 40, sy - 62, 40, 12)          # its main gun
            pygame.draw.rect(surface, ink, gun.inflate(2, 4))
            pygame.draw.rect(surface, (64, 62, 78), gun)
            pygame.draw.rect(surface, bolt, (gun.right - 8 if f > 0 else gun.x, gun.y - 3, 8, 18))
            pygame.draw.rect(surface, light, (gun.x + 4, gun.y + 2, gun.width - 12, 2))
            for side in (-1, 1):                                                  # twin barrels on each side turret
                tx, ty = sx + side * (w // 2 - 8), sy - h + 46
                for k in (-4, 4):
                    pygame.draw.line(surface, ink, (tx, ty + k), (tx + f * 20, ty + k), 5)
                    pygame.draw.line(surface, (90, 90, 104), (tx, ty + k), (tx + f * 19, ty + k), 2)
                joint((tx, ty), 6)
            for k in (0, 12):                                                     # smoke stacks at the back
                x = sx - f * (w // 2 - 26 - k)
                pygame.draw.rect(surface, ink, (x - 4, hull_top - 22, 9, 24))
                pygame.draw.rect(surface, (58, 54, 70), (x - 3, hull_top - 21, 7, 22))
                pygame.draw.rect(surface, light, (x - 5, hull_top - 24, 11, 4))
            eye_y = sy - h + 18
            for i in range(8):                                                    # bolts round the core's housing
                a = i * math.tau / 8 + 0.4
                pygame.draw.circle(surface, bolt, (int(sx + math.cos(a) * 21), int(eye_y + math.sin(a) * 21)), 2)
            for i in range(5):                                                    # a ladder up its side
                pygame.draw.line(surface, (150, 150, 165), (sx - f * 40 - 5, sy - 34 - i * 9), (sx - f * 40 + 5, sy - 34 - i * 9), 2)
            for i in range(6):                                                    # wheel hubs in the treads
                pygame.draw.circle(surface, (90, 90, 104), (sx - w // 2 + 8 + i * (w - 16) // 5, sy - 11), 2)
        elif t == "dragon":
            cy = sy - h // 2
            flap = math.sin(self.wing)
            for k in (-1, 1):                                                     # jet engines under its belly
                ex = sx - f * 20 + k * 16
                plate([(ex - 5, cy + 17), (ex + 5, cy + 17), (ex + 7, cy + 27), (ex - 7, cy + 27)], light)
                draw_glow(surface, ex, cy + 32, 12, (255, 150, 60), 0.6)
                pygame.draw.ellipse(surface, (255, 200, 110), (ex - 5, cy + 27, 10, 6 + int(3 * math.sin(self.anim_phase * 9 + k))))
            pygame.draw.circle(surface, light, (sx, cy + 2), 15, 2)               # a steel ring round its furnace heart
            for i in range(6):
                a = i * math.tau / 6
                pygame.draw.circle(surface, bolt, (int(sx + math.cos(a) * 15), int(cy + 2 + math.sin(a) * 15)), 1)
            wy = cy - 8                                                           # a claw on the tip of the near wing
            tip_y = wy - int(70 * (0.35 + 0.65 * flap))
            plate([(sx - f * 40, tip_y), (sx - f * 46, tip_y - 12), (sx - f * 35, tip_y - 3)], (220, 220, 228))
            hx, hy = sx + f * 88, cy - 30 + int(4 * math.sin(self.anim_phase * 2))
            plate([(hx - f * 2, hy - 12), (hx - f * 12, hy - 24), (hx + f * 4, hy - 12)], light)       # a second horn
            tail_y = cy + 6 + int(10 * math.sin(self.wing * 0.7 + 1))
            for k in (-1, 1):                                                     # blades on the end of its tail
                plate([(sx - f * 120, tail_y), (sx - f * 134, tail_y + k * 12), (sx - f * 128, tail_y)], (220, 220, 228))
        elif t == "titan":
            crouch = 12 if (self.state == "leap" and self.state_timer > 0) else 0
            top = sy - 152 + crouch
            for k in (-1, 0, 1):                                                  # armour skirts under its body
                x = sx + k * 30
                plate([(x - 13, top + 80), (x + 13, top + 80), (x + 10, top + 98), (x - 10, top + 98)], light if k == 0 else mid)
            for side in (-1, 1):
                kx, ky = sx + side * 40, sy - 40 + crouch // 2
                plate([(kx - 9, ky - 6), (kx + 9, ky - 6), (kx + side * 4, ky - 22)], light)      # knee spikes
                a0 = (sx + side * 50, top + 30)                                   # power cables from its body to each arm
                a1 = (sx + side * 62, sy - 112 + crouch)
                pygame.draw.lines(surface, ink, False, [a0, (a0[0] + side * 12, a0[1] + 14), a1], 4)
                pygame.draw.lines(surface, (190, 60, 50), False, [a0, (a0[0] + side * 12, a0[1] + 14), a1], 2)
            pygame.draw.line(surface, ink, (sx - f * 12, top - 22), (sx - f * 16, top - 44), 2)                  # an antenna on its head
            pygame.draw.circle(surface, (255, 80, 60), (sx - f * 16, top - 45), 2)
            emblem = [(sx - 12, top + 12), (sx, top + 26), (sx + 12, top + 12), (sx + 7, top + 12), (sx, top + 20), (sx - 7, top + 12)]
            pygame.draw.polygon(surface, (255, 190, 50), emblem)                  # a gold chevron on its chest plate
            pygame.draw.polygon(surface, ink, emblem, 1)

    # -- DETAILS: rivets, panel seams, vents, pistons, hazard stripes... the small things that make a machine look built --
    def _draw_details(self, surface, sx, sy):
        t, f, w, h = self.boss_type, self.face_dir, self.width, self.height
        base = BOSS_COLORS.get(t, (90, 90, 100))
        light, dark, ink, bolt = self._shade(base, 45), self._shade(base, -50), (16, 16, 20), (220, 222, 230)

        def rivets(points):
            for px, py in points:
                pygame.draw.circle(surface, ink, (int(px), int(py)), 2)
                pygame.draw.circle(surface, bolt, (int(px), int(py)), 1)

        def stripe(x, y, sw, sh):
            pygame.draw.rect(surface, (255, 190, 50), (x, y, sw, sh))
            for i in range(int(x) + 2, int(x + sw) - 5, 9):
                pygame.draw.polygon(surface, (30, 26, 20), [(i, y + sh - 1), (i + 4, y), (i + 8, y), (i + 4, y + sh - 1)])
            pygame.draw.rect(surface, ink, (x, y, sw, sh), 1)

        def vents(x, y, vw, n, gap=5):
            for i in range(n):
                pygame.draw.line(surface, ink, (x, y + i * gap), (x + vw, y + i * gap), 2)
                pygame.draw.line(surface, light, (x, y + i * gap + 2), (x + vw, y + i * gap + 2), 1)

        if t == "brute":
            lean = f * (6 if self.state == "charge" else 0)
            tx, ty = sx - w // 2 + lean, sy - h                                   # the torso's top-left corner
            chest = pygame.Rect(tx + 16, ty + 30, w - 32, 26)
            pygame.draw.rect(surface, light, chest, border_radius=5)
            pygame.draw.rect(surface, ink, chest, 2, border_radius=5)
            pygame.draw.line(surface, dark, (chest.centerx, chest.y + 3), (chest.centerx, chest.bottom - 4), 1)
            vents(tx + 28, ty + 61, w - 56, 2)
            stripe(tx + 8, ty + h - 26 - 13, w - 16, 7)
            rivets([(tx + 7, ty + 32 + i * 12) for i in range(4)] + [(tx + w - 8, ty + 32 + i * 12) for i in range(4)])
            for lx in (-28, 28):                                                  # hip pistons and toe plates
                pygame.draw.line(surface, bolt, (sx + lx - 6, sy - 32), (sx + lx - 6, sy - 20), 3)
                pygame.draw.line(surface, bolt, (sx + lx + 6, sy - 32), (sx + lx + 6, sy - 20), 3)
                pygame.draw.rect(surface, light, (sx + lx - 14, sy - 6, 28, 6), border_radius=2)
                pygame.draw.rect(surface, ink, (sx + lx - 14, sy - 6, 28, 6), 1, border_radius=2)
            for k in (0, 9):                                                      # exhaust pipes on its back
                ex = sx + lean - f * (w // 2 - 20 - k)
                pygame.draw.rect(surface, (40, 40, 46), (ex - 3, ty - 14, 6, 16))
                pygame.draw.rect(surface, light, (ex - 4, ty - 16, 8, 4))
        elif t == "sniper":
            eye_y = sy - h + 26
            for side in (-1, 1):
                pygame.draw.line(surface, dark, (sx + side * 11, sy - h + 24), (sx + side * 17, sy - 23), 1)      # armour seams
                pad = [(sx + side * 13, sy - h + 18), (sx + side * 27, sy - h + 24), (sx + side * 24, sy - h + 36), (sx + side * 15, sy - h + 32)]
                pygame.draw.polygon(surface, light, pad)                              # shoulder plates
                pygame.draw.polygon(surface, ink, pad, 2)
                pygame.draw.circle(surface, ink, (sx + side * 8, sy - 10), 4)        # knee joints
                pygame.draw.circle(surface, light, (sx + side * 8, sy - 10), 2)
            belt = pygame.Rect(sx - 23, sy - 40, 46, 7)
            pygame.draw.rect(surface, ink, belt)
            for i in range(4):                                                    # ammo pouches
                pygame.draw.rect(surface, (150, 130, 90), (belt.x + 3 + i * 11, belt.y - 1, 8, 9), border_radius=2)
                pygame.draw.rect(surface, ink, (belt.x + 3 + i * 11, belt.y - 1, 8, 9), 1, border_radius=2)
            pygame.draw.circle(surface, bolt, (sx, eye_y), 17, 1)                 # the scope's rim and glint
            pygame.draw.circle(surface, (255, 255, 255), (sx - 5, eye_y - 5), 2)
            angle = self.telegraph_angle if self.state == "snipe" else (0 if f > 0 else math.pi)
            ca, sa = math.cos(angle), math.sin(angle)
            pygame.draw.line(surface, (110, 116, 130), (sx + ca * 14 - sa * 2, eye_y + sa * 14 + ca * 2), (sx + ca * 44 - sa * 2, eye_y + sa * 44 + ca * 2), 1)
            for d in (24, 38):                                                    # rings along the barrel, and a muzzle brake
                pygame.draw.line(surface, (120, 126, 140), (sx + ca * d + sa * 5, eye_y + sa * d - ca * 5), (sx + ca * d - sa * 5, eye_y + sa * d + ca * 5), 3)
            pygame.draw.line(surface, ink, (sx - f * 14, sy - h + 24), (sx - f * 19, sy - h - 6), 2)       # radio antenna
            pygame.draw.circle(surface, (255, 80, 60), (sx - f * 19, sy - h - 7), 2)
        elif t == "swarm":
            cy = sy - h // 2
            pygame.draw.line(surface, dark, (sx, cy - 58), (sx, cy + 48), 1)      # the split down the middle of its shell
            for i, r in enumerate((w // 2, w // 2 - 6, w // 2 - 14)):             # a shiny ridge on each shell segment
                seg_y = cy - 18 + i * 20
                pygame.draw.arc(surface, light, (sx - r + 5, seg_y - r + 5, 2 * r - 10, 2 * r - 10), 1.7, 2.9, 3)
            for px, py in ((14, -34), (24, -14), (15, 6), (8, 26)):
                for side in (-1, 1):                                              # dimples in the shell
                    pygame.draw.circle(surface, dark, (sx + side * px, cy + py), 4)
                    pygame.draw.circle(surface, light, (sx + side * px - 1, cy + py - 1), 4, 1)
            eye_y = sy - h + 22
            for side in (-1, 1):                                                  # mandibles
                jaw = [(sx + side * 7, eye_y + 6), (sx + side * 15, eye_y + 12), (sx + side * 4, eye_y + 22)]
                pygame.draw.polygon(surface, (226, 214, 170), jaw)
                pygame.draw.polygon(surface, ink, jaw, 1)
            for lx in (-30, -16, 16, 30):                                         # leg joints and claws
                pygame.draw.circle(surface, ink, (sx + lx, sy - 22), 4)
                pygame.draw.circle(surface, light, (sx + lx, sy - 22), 2)
                fx = sx + lx + (6 if lx < 0 else -6)
                pygame.draw.polygon(surface, (226, 214, 170), [(fx - 4, sy - 5), (fx + 4, sy - 5), (fx, sy + 1)])
        elif t == "juggernaut":
            hull = pygame.Rect(sx - w // 2, sy - h + 30, w, h - 44)
            turret = [(sx - 26, hull.y + 2), (sx + 26, hull.y + 2), (sx + 19, hull.y - 17), (sx - 19, hull.y - 17)]
            pygame.draw.polygon(surface, self._shade(base, 12), turret)           # a turret joining the viewport to the hull
            pygame.draw.polygon(surface, ink, turret, 2)
            for vx in (sx - 24, sx + 24):
                pygame.draw.line(surface, dark, (vx, hull.y + 5), (vx, hull.bottom - 5), 2)            # armour plate seams
            pygame.draw.line(surface, dark, (hull.x + 8, hull.y + 20), (hull.right - 8, hull.y + 20), 1)
            rivets([(hull.x + 10 + i * 16, hull.y + 7) for i in range(8)] + [(hull.x + 10 + i * 16, hull.bottom - 8) for i in range(8)])
            skirt = pygame.Rect(sx - 58, sy - 24, 116, 9)
            pygame.draw.rect(surface, dark, skirt, border_radius=3)
            pygame.draw.rect(surface, ink, skirt, 1, border_radius=3)
            pygame.draw.line(surface, light, (skirt.x + 3, skirt.y + 1), (skirt.right - 4, skirt.y + 1), 1)
            for lx in (-42, -18, 18, 42):                                         # wheel hubs
                pygame.draw.circle(surface, bolt, (sx + lx, sy - 10), 2)
            vents(sx - 12, hull.y + 28, 24, 3)
            for k in (-8, 6):                                                     # headlights at the front
                pygame.draw.circle(surface, ink, (sx + f * (w // 2 - 16), hull.y + 34 + k), 4)
                pygame.draw.circle(surface, (255, 240, 170), (sx + f * (w // 2 - 16), hull.y + 34 + k), 2)
            ex = sx - f * (w // 2 - 34)                                           # exhaust stack at the back
            pygame.draw.rect(surface, (40, 40, 46), (ex - 3, hull.y - 16, 7, 18))
            pygame.draw.rect(surface, light, (ex - 5, hull.y - 19, 11, 4))
        elif t == "specter":
            if self.state != "teleport":
                for i in range(3):                                                # glowing chevrons down its chest
                    y = sy - h + 34 + i * 12
                    pygame.draw.lines(surface, (120, 240, 240), False, [(sx - 8, y), (sx, y + 7), (sx + 8, y)], 1)
                for side in (-1, 1):                                              # shoulder spikes and the bright edge of each blade
                    sh = (sx + side * (w // 3), sy - h + 30)
                    pygame.draw.polygon(surface, dark, [(sh[0] - side * 5, sh[1] - 3), (sh[0] + side * 9, sh[1] - 13), (sh[0] + side * 4, sh[1] + 3)])
                    pygame.draw.line(surface, (235, 255, 255), (sh[0] + side * 2, sh[1] - 1), (sh[0] + side * 20, sh[1] + 15), 1)
                pygame.draw.arc(surface, light, (sx - 10, sy - h + 2, 20, 22), 0.5, 2.6, 2)       # the rim of its hood
        elif t == "fortress":
            hull = pygame.Rect(sx - w // 2 + 6, sy - h + 24, w - 12, h - 46)
            for i, y in enumerate((hull.y + 34, hull.y + 58)):                    # armour blocks, laid like bricks
                pygame.draw.line(surface, dark, (hull.x + 4, y), (hull.right - 5, y), 1)
            for row, y0, y1 in ((0, hull.y + 12, hull.y + 34), (1, hull.y + 34, hull.y + 58), (2, hull.y + 58, hull.bottom - 4)):
                for vx in ((sx - 18, sx + 18) if row != 1 else (sx - 34, sx, sx + 34)):
                    pygame.draw.line(surface, dark, (vx, y0), (vx, y1), 1)
            rivets([(hull.x + 7, hull.y + 40), (hull.right - 8, hull.y + 40), (hull.x + 7, hull.bottom - 9), (hull.right - 8, hull.bottom - 9), (sx - 26, hull.bottom - 9), (sx + 26, hull.bottom - 9)])
            for i in range(3):                                                    # gun slits
                slit = pygame.Rect(sx - 31 + i * 25, hull.y + 66, 12, 5)
                pygame.draw.rect(surface, ink, slit)
                pygame.draw.rect(surface, light, slit.inflate(4, 4), 1)
            stripe(sx - w // 2 + 20, sy - h + 29, w - 40, 5)
            for x in range(sx - w // 2 + 5, sx + w // 2 - 4, 8):                   # tread links
                pygame.draw.line(surface, (70, 70, 80), (x, sy - 21), (x, sy - 17), 2)
                pygame.draw.line(surface, (70, 70, 80), (x, sy - 5), (x, sy - 1), 2)
            dx, dy = sx - f * 22, sy - h + 2                                       # a radar dish
            pygame.draw.line(surface, ink, (dx, dy + 2), (dx, dy - 8), 2)
            pygame.draw.polygon(surface, light, [(dx - 9, dy - 16), (dx + 9, dy - 12), (dx + 6, dy - 7), (dx - 7, dy - 9)])
            pygame.draw.polygon(surface, ink, [(dx - 9, dy - 16), (dx + 9, dy - 12), (dx + 6, dy - 7), (dx - 7, dy - 9)], 1)
        elif t == "dragon":
            cy = sy - h // 2
            for row in range(4):                                                  # overlapping armour scales along its body
                for col in range(8):
                    px, py = sx - 50 + col * 14 + (row % 2) * 7, cy - 12 + row * 8
                    if ((px - sx) / 54.0) ** 2 + ((py - cy - 1) / 18.0) ** 2 < 1 and abs(px - sx) > 13:
                        pygame.draw.arc(surface, dark, (px - 7, py - 7, 14, 12), 3.3, 6.1, 2)
            pygame.draw.arc(surface, light, (sx - 56, cy - 4, 112, 26), 3.5, 5.9, 2)           # its paler belly plates
            hx, hy = sx + f * 88, cy - 30 + int(4 * math.sin(self.anim_phase * 2))
            for i in range(4):                                                    # teeth
                tx = hx + f * (4 + i * 6)
                pygame.draw.polygon(surface, (240, 240, 230), [(tx - 2, hy + 4), (tx + 2, hy + 4), (tx, hy + 9)])
            for k in (0.3, 0.55, 0.8):                                            # neck rings
                nx, ny = sx + f * 55 + (hx - sx - f * 55) * k, cy - 12 + (hy - cy + 12) * k
                pygame.draw.circle(surface, dark, (int(nx), int(ny)), 6, 2)
        elif t == "titan":
            crouch = 12 if (self.state == "leap" and self.state_timer > 0) else 0
            top = sy - 152 + crouch
            rivets([(sx - 50, top + 6), (sx + 50, top + 6), (sx - 50, top + 74), (sx + 50, top + 74), (sx - 50, top + 38), (sx + 50, top + 38)])
            pygame.draw.line(surface, dark, (sx, top + 8), (sx, top + 30), 1)
            for side in (-1, 1):
                vents(sx + side * 34 - 9, top + 42, 18, 3)                        # vents either side of the reactor
                stripe(sx + side * 40 - 22 + f * 4, sy - 5, 44, 5)                 # hazard stripes on its feet
                pygame.draw.line(surface, bolt, (sx + side * 36, sy - 66 + crouch), (sx + side * 40, sy - 46 + crouch // 2), 3)      # leg pistons


    # -- The Titan: a giant enemy mech with two arm cannons, shoulder rocket pods and one glowing red eye --
    def _draw_titan(self, surface, sx, sy):
        f = self.face_dir
        base = BOSS_COLORS["titan"]
        plate, dark = self._shade(base, 38), self._shade(base, -38)
        hot = (255, 90, 50) if self.phase >= 2 else (255, 170, 60)
        crouch = 12 if (self.state == "leap" and self.state_timer > 0) else 0
        stride = math.sin(self.anim_phase * 4) * 8 if self.state in ("charge", "return") else 0
        if self.state == "leap" and self.state_timer > 0:                     # warning: a ring where it will land
            tx = int(self.leap_to - (self.x - sx))
            pygame.draw.circle(surface, (255, 80, 60), (tx, GROUND_Y - 4), 30 + (36 - self.state_timer), 3)
            pygame.draw.line(surface, (255, 80, 60), (tx - 12, GROUND_Y - 4), (tx + 12, GROUND_Y - 4), 3)
        for side, sw in ((-1, stride), (1, -stride)):                         # legs
            hx, kx = sx + side * 30, int(sx + side * 40 + sw)
            pygame.draw.line(surface, dark, (hx, sy - 76 + crouch), (kx, sy - 40 + crouch // 2), 24)
            pygame.draw.line(surface, dark, (kx, sy - 40 + crouch // 2), (kx + f * 4, sy - 10), 22)
            pygame.draw.circle(surface, plate, (kx, sy - 40 + crouch // 2), 11)
            pygame.draw.rect(surface, plate, (kx - 24 + f * 4, sy - 14, 48, 14), border_radius=4)
        top = sy - 152 + crouch
        body = pygame.Rect(sx - 56, top, 112, 82)
        pygame.draw.rect(surface, dark, body.inflate(6, 6), border_radius=12)
        pygame.draw.rect(surface, base, body, border_radius=10)
        pygame.draw.rect(surface, plate, (body.x + 8, body.y + 8, body.width - 16, 22), border_radius=6)
        pygame.draw.rect(surface, hot, (body.x + 10, body.bottom - 12, body.width - 20, 5), border_radius=2)
        core = 11 + int(3 * math.sin(self.anim_phase * 4))                    # the reactor in its chest
        draw_glow(surface, sx, top + 52, 34, hot, 0.5)
        pygame.draw.circle(surface, hot, (sx, top + 52), core)
        pygame.draw.circle(surface, (255, 236, 180), (sx, top + 52), max(3, core - 6))
        for side in (-1, 1):                                                  # shoulder rocket pods
            pod = pygame.Rect(sx + side * 66 - 17, top - 16, 34, 28)
            pygame.draw.rect(surface, dark, pod, border_radius=5)
            for i in range(4):
                lit = self.state == "rockets" and (self.state_timer // 4 + i) % 2 == 0
                pygame.draw.circle(surface, (255, 200, 90) if lit else (36, 30, 30), (pod.x + 9 + (i % 2) * 16, pod.y + 8 + (i // 2) * 12), 5)
        pygame.draw.circle(surface, dark, (sx, top - 6), 22)                  # the head, with one red eye
        pygame.draw.circle(surface, plate, (sx, top - 6), 18)
        eye = (255, 60, 40) if self.phase >= 2 else (255, 210, 70)
        draw_glow(surface, sx + f * 6, top - 8, 14, eye, 0.7)
        pygame.draw.rect(surface, eye, (sx + f * 6 - 9, top - 11, 18, 6), border_radius=3)
        a = self.gun_angle
        for k in (-1, 1):                                                     # the two arm cannons
            ox, oy = sx + k * 62, sy - 112 + crouch
            ex, ey = ox + math.cos(a) * 46, oy + math.sin(a) * 46
            pygame.draw.line(surface, dark, (ox, oy), (ex, ey), 14)
            pygame.draw.line(surface, plate, (ox, oy), (ex, ey), 7)
            pygame.draw.circle(surface, plate, (ox, oy), 13)
            pygame.draw.circle(surface, dark, (ox, oy), 13, 3)
            if self.state == "gatling" and self.state_timer < 66 and self.state_timer % 4 < 2:
                draw_glow(surface, int(ex), int(ey), 16, (255, 220, 120), 0.8)
        self._draw_cracks(surface, sx, sy, 31)

    # -- Mech Dragon: an armoured flying war machine with flapping blade wings, a glowing furnace heart and a fire-breathing jaw --
    def _draw_dragon(self, surface, sx, sy):
        f = self.face_dir
        base = BOSS_COLORS["dragon"]
        plate = self._shade(base, 30)
        dark = self._shade(base, -40)
        glow = (255, 150, 50) if self.phase == 1 else (255, 90, 40)
        cy = sy - self.height // 2                                            # the middle of its body
        flap = math.sin(self.wing)
        for side, shade in ((-1, dark), (1, plate)):                         # two wings: the far one darker
            wy = cy - 6 - side * 2
            tip_y = wy - int(70 * (0.35 + 0.65 * flap)) if side > 0 else wy - int(55 * (0.35 + 0.65 * flap))
            pts = [(sx - f * 10, wy), (sx - f * 40, tip_y), (sx - f * 95, tip_y + 18), (sx - f * 70, wy + 14), (sx - f * 30, wy + 12)]
            pygame.draw.polygon(surface, shade, pts)
            pygame.draw.polygon(surface, self._shade(shade, -30), pts, 2)
            for k in (0.35, 0.65):                                            # wing struts
                pygame.draw.line(surface, self._shade(shade, -35), (sx - f * 10, wy), (int(sx - f * (40 + 55 * k)), int(tip_y + 18 * k)), 2)
        tail = [(sx - f * 60, cy + 4), (sx - f * 95, cy + 14 + int(6 * math.sin(self.wing * 0.7))), (sx - f * 125, cy + 6 + int(10 * math.sin(self.wing * 0.7 + 1)))]
        pygame.draw.lines(surface, dark, False, tail, 9)
        pygame.draw.lines(surface, plate, False, tail, 5)
        pygame.draw.polygon(surface, glow, [tail[-1], (tail[-1][0] - f * 14, tail[-1][1] - 6), (tail[-1][0] - f * 12, tail[-1][1] + 8)])
        body = pygame.Rect(sx - 62, cy - 22, 124, 46)                         # the armoured body
        pygame.draw.ellipse(surface, dark, body.inflate(6, 6))
        pygame.draw.ellipse(surface, plate, body)
        for k in range(4):                                                    # armour plates along the back
            px = sx - f * (40 - k * 22)
            pygame.draw.polygon(surface, self._shade(plate, 20), [(px - 8, cy - 18), (px, cy - 32), (px + 8, cy - 18)])
        heart = 9 + int(2 * math.sin(self.anim_phase * 4))                    # the furnace heart
        draw_glow(surface, sx, cy + 2, 30, glow, 0.5)
        pygame.draw.circle(surface, glow, (sx, cy + 2), heart)
        pygame.draw.circle(surface, (255, 230, 160), (sx, cy + 2), max(3, heart - 5))
        for leg in (-1, 1):                                                   # claws tucked under
            lx = sx + leg * 26
            pygame.draw.line(surface, dark, (lx, cy + 18), (lx + f * 6, cy + 38), 5)
            pygame.draw.polygon(surface, (200, 200, 210), [(lx + f * 6, cy + 38), (lx + f * 14, cy + 42), (lx + f * 4, cy + 44)])
        nx, ny = sx + f * 55, cy - 12                                         # neck and head
        hx, hy = sx + f * 88, cy - 30 + int(4 * math.sin(self.anim_phase * 2))
        pygame.draw.line(surface, dark, (nx, ny), (hx, hy), 16)
        pygame.draw.line(surface, plate, (nx, ny), (hx, hy), 10)
        jaw = 10 if self.state == "firebreath" else 3
        head = [(hx - f * 12, hy - 12), (hx + f * 26, hy - 6), (hx + f * 30, hy + 2), (hx - f * 8, hy + 6)]
        pygame.draw.polygon(surface, plate, head)
        pygame.draw.polygon(surface, dark, head, 2)
        pygame.draw.polygon(surface, dark, [(hx - f * 6, hy + 6), (hx + f * 26, hy + 4 + jaw), (hx - f * 4, hy + 12 + jaw // 2)])
        pygame.draw.polygon(surface, plate, [(hx - f * 10, hy - 12), (hx - f * 22, hy - 26), (hx - f * 2, hy - 13)])      # horn
        eye = (255, 60, 40) if self.phase >= 2 else (255, 200, 60)
        draw_glow(surface, hx + f * 8, hy - 4, 10, eye, 0.7)
        pygame.draw.circle(surface, eye, (hx + f * 8, hy - 4), 3)
        if self.state == "firebreath":
            draw_glow(surface, hx + f * 30, hy + 4, 26, (255, 160, 60), 0.6)
        if self.state == "divebomb" and self.state_timer > 0:                   # warning: a target ring where it will land
            tx = int(self.dive_target[0] - (self.x - sx))
            pygame.draw.circle(surface, (255, 80, 60), (tx, GROUND_Y - 4), 24 + (34 - self.state_timer), 3)

    # -- Brute: hulking, heavily armored melee tank with twin shoulder cannons --
    def _draw_brute(self, surface, sx, sy):
        base = BOSS_COLORS["brute"]
        armor = self._shade(base, 25 if self.state == "charge" else 0)
        armor_dark = self._shade(base, -45)
        rivet = (200, 190, 170)
        lean = self.face_dir * (6 if self.state == "charge" else 0)

        # thick tracked legs
        for lx in (-28, 28):
            leg_rect = pygame.Rect(sx + lx - 12, sy - 26, 24, 26)
            pygame.draw.rect(surface, armor_dark, leg_rect, border_radius=4)
            pygame.draw.rect(surface, BLACK, leg_rect, 2, border_radius=4)
            for ty in range(sy - 22, sy - 4, 6):
                pygame.draw.circle(surface, (30, 30, 30), (sx + lx, ty), 3)

        # bulky torso
        torso = pygame.Rect(sx - self.width // 2 + lean, sy - self.height, self.width, self.height - 26)
        pygame.draw.rect(surface, armor, torso, border_radius=12)
        pygame.draw.rect(surface, BLACK, torso, 3, border_radius=12)
        pygame.draw.rect(surface, armor_dark, (torso.x + 6, torso.y + 10, torso.width - 12, 14), border_radius=4)
        for i in range(4):
            pygame.draw.circle(surface, rivet, (torso.x + 10 + i * (torso.width - 20) // 3, torso.y + 8), 2)

        self._draw_cracks(surface, sx + lean, sy - self.height // 2, seed=1)

        # shoulder-mounted twin cannons
        for sxo in (-1, 1):
            cx = sx + lean + sxo * (self.width // 2 - 6)
            cy = sy - self.height + 18
            pygame.draw.circle(surface, armor_dark, (cx, cy), 14)
            pygame.draw.circle(surface, BLACK, (cx, cy), 14, 2)
            barrel_x = cx + self.face_dir * 16
            pygame.draw.rect(surface, (35, 35, 38), (min(cx, barrel_x), cy - 4, abs(barrel_x - cx) + 6, 8), border_radius=2)
            pygame.draw.circle(surface, RED, (cx, cy), 4)

        # squat head with single glaring eye, ducked into the shoulders
        head_y = sy - self.height + 6
        pygame.draw.rect(surface, armor_dark, (sx + lean - 14, head_y - 6, 28, 16), border_radius=5)
        pygame.draw.rect(surface, BLACK, (sx + lean - 14, head_y - 6, 28, 16), 2, border_radius=5)
        eye_glow = 255 if self.phase == 1 else 200 + int(55 * math.sin(self.anim_phase * 4))
        pygame.draw.circle(surface, (eye_glow, 40, 30), (sx + lean + self.face_dir * 3, head_y + 1), 6)
        pygame.draw.circle(surface, WHITE, (sx + lean + self.face_dir * 3, head_y + 1), 2)

        if self.state == "charge":
            for i in range(3):
                lx = sx - self.face_dir * (30 + i * 14)
                pygame.draw.line(surface, (255, 255, 255, 120), (lx, sy - 20), (lx - self.face_dir * 10, sy - 20), 2)

    # -- Sniper: tall, thin, long-barreled marksman on stabilizer legs --
    def _draw_sniper_boss(self, surface, sx, sy):
        base = BOSS_COLORS["sniper"]
        armor = self._shade(base, 20 if self.state in ("snipe", "barrage") else 0)
        armor_dark = self._shade(base, -40)
        accent = (150, 200, 255)

        # narrow stabilizer legs, splayed for balance
        for lx in (-16, 16):
            pygame.draw.line(surface, armor_dark, (sx, sy - 20), (sx + lx, sy), 5)
            pygame.draw.circle(surface, BLACK, (sx + lx, sy), 4)

        # slim tapered torso
        torso_pts = [
            (sx - self.width // 2 + 10, sy - 20),
            (sx + self.width // 2 - 10, sy - 20),
            (sx + self.width // 2 - 18, sy - self.height + 20),
            (sx - self.width // 2 + 18, sy - self.height + 20),
        ]
        pygame.draw.polygon(surface, armor, torso_pts)
        pygame.draw.polygon(surface, BLACK, torso_pts, 3)
        pygame.draw.line(surface, accent, (sx, sy - 24), (sx, sy - self.height + 22), 2)

        self._draw_cracks(surface, sx, sy - self.height // 2, seed=2)

        # single large targeting eye/scope up top
        eye_y = sy - self.height + 26
        pulse = 12 + (2 if self.state == "snipe" else 0)
        pygame.draw.circle(surface, armor_dark, (sx, eye_y), pulse + 4)
        pygame.draw.circle(surface, BLACK, (sx, eye_y), pulse + 4, 2)
        core_color = (255, 90, 90) if self.state == "snipe" else accent
        pygame.draw.circle(surface, core_color, (sx, eye_y), pulse)
        pygame.draw.circle(surface, WHITE, (sx, eye_y), 3)

        # long rifle barrel aimed toward the telegraph angle while charging a shot
        if self.state == "snipe":
            angle = self.telegraph_angle
        else:
            angle = 0 if self.face_dir > 0 else math.pi
        barrel_base = (sx, eye_y)
        barrel_len = 46
        barrel_end = (sx + math.cos(angle) * barrel_len, eye_y + math.sin(angle) * barrel_len)
        pygame.draw.line(surface, (30, 30, 34), barrel_base, barrel_end, 6)
        pygame.draw.circle(surface, armor_dark, barrel_end, 4)

        # laser sight telegraph while winding up a shot
        if self.state == "snipe" and self.state_timer % 6 < 3:
            far_x = sx + math.cos(angle) * 600
            far_y = eye_y + math.sin(angle) * 600
            pygame.draw.line(surface, (255, 70, 70), barrel_end, (far_x, far_y), 1)

    # -- Swarm: insectoid hive-carrier bristling with drone launch pods --
    def _draw_swarm_boss(self, surface, sx, sy):
        base = BOSS_COLORS["swarm"]
        pulse_boost = 25 if self.summon_flash > 0 else 0
        armor = self._shade(base, pulse_boost)
        armor_dark = self._shade(base, -40)
        pod_color = (150, 220, 130)

        # segmented insectoid legs
        for lx, ly in ((-30, -6), (-16, -14), (16, -14), (30, -6)):
            knee = (sx + lx, sy - 22)
            foot = (sx + lx + (6 if lx < 0 else -6), sy)
            pygame.draw.line(surface, armor_dark, (sx + lx // 2, sy - self.height + 40), knee, 4)
            pygame.draw.line(surface, armor_dark, knee, foot, 4)

        # bulbous segmented thorax
        cy = sy - self.height // 2
        for i, seg_r in enumerate((self.width // 2, self.width // 2 - 6, self.width // 2 - 14)):
            seg_y = cy - 18 + i * 20
            pygame.draw.circle(surface, armor, (sx, seg_y), seg_r)
            pygame.draw.circle(surface, BLACK, (sx, seg_y), seg_r, 2)

        self._draw_cracks(surface, sx, cy, seed=3)

        # launch pods along the sides, glowing brighter right after a summon
        for podx in (-self.width // 2 + 4, self.width // 2 - 4):
            for pody in (cy - 26, cy - 2, cy + 20):
                glow = pod_color if self.summon_flash <= 0 else (220, 255, 200)
                pygame.draw.circle(surface, armor_dark, (sx + podx, pody), 6)
                pygame.draw.circle(surface, glow, (sx + podx, pody), 3)

        # cluster of small glinting eyes up front
        eye_y = sy - self.height + 22
        for i in range(5):
            ex = sx - 16 + i * 8
            blink = math.sin(self.anim_phase * 5 + i) > -0.6
            if blink:
                pygame.draw.circle(surface, (255, 230, 90), (ex, eye_y), 3)
            else:
                pygame.draw.circle(surface, armor_dark, (ex, eye_y), 3)

        # twitching antennae
        for side in (-1, 1):
            base_pt = (sx + side * 10, eye_y - 6)
            tip = (sx + side * (18 + int(4 * math.sin(self.anim_phase * 2))), eye_y - 22)
            pygame.draw.line(surface, armor_dark, base_pt, tip, 2)

    # -- Juggernaut: wide siege walker with a back-mounted mortar and a shield --
    def _draw_juggernaut(self, surface, sx, sy):
        base = BOSS_COLORS["juggernaut"]
        armor = self._shade(base, 20 if self.state == "mortar" else 0)
        armor_dark = self._shade(base, -40)
        accent = (230, 170, 60)

        # four wide-set stomping legs
        for lx in (-42, -18, 18, 42):
            pygame.draw.line(surface, armor_dark, (sx + lx // 2, sy - self.height + 50), (sx + lx, sy - 14), 6)
            pygame.draw.circle(surface, BLACK, (sx + lx, sy - 10), 7)
            pygame.draw.circle(surface, armor_dark, (sx + lx, sy - 10), 5)

        # wide low hull
        hull = pygame.Rect(sx - self.width // 2, sy - self.height + 30, self.width, self.height - 44)
        pygame.draw.rect(surface, armor, hull, border_radius=10)
        pygame.draw.rect(surface, BLACK, hull, 3, border_radius=10)

        self._draw_cracks(surface, sx, sy - self.height // 2, seed=5)

        # thick frontal shield plate facing the fight
        shield_x = sx + self.face_dir * (self.width // 2 - 4)
        shield_rect = pygame.Rect(shield_x - 6, sy - self.height + 20, 14, self.height - 46)
        pygame.draw.rect(surface, armor_dark, shield_rect, border_radius=4)
        pygame.draw.rect(surface, accent, shield_rect, 2, border_radius=4)

        # mortar tube mounted on the back, tilted up and away from the shield
        tube_base = (sx - self.face_dir * (self.width // 2 - 14), sy - self.height + 26)
        tube_tip = (tube_base[0] - self.face_dir * 10, tube_base[1] - 26)
        pygame.draw.line(surface, (40, 40, 44), tube_base, tube_tip, 10)
        pygame.draw.circle(surface, accent, tube_tip, 5)
        if self.state == "mortar":
            pygame.draw.circle(surface, (255, 230, 160), tube_tip, 9)

        # small reinforced viewport / eye up top
        eye_y = sy - self.height + 6
        pygame.draw.rect(surface, armor_dark, (sx - 16, eye_y - 6, 32, 14), border_radius=4)
        pygame.draw.rect(surface, BLACK, (sx - 16, eye_y - 6, 32, 14), 2, border_radius=4)
        glow = 200 + int(50 * math.sin(self.anim_phase * 3))
        pygame.draw.rect(surface, (clamp(glow, 0, 255), 60, 40), (sx - 12, eye_y - 3, 24, 6), border_radius=2)

    # -- Specter: cloaked assassin that flickers translucent and blinks around --
    def _draw_specter(self, surface, sx, sy):
        base = BOSS_COLORS["specter"]
        accent = (90, 230, 230)
        if self.state == "teleport":
            alpha = 60 if self.state_timer > 20 else int(60 + 195 * (1 - self.state_timer / 20))
        else:
            alpha = 210

        margin = 20
        temp = pygame.Surface((self.width + margin * 2, self.height + margin * 2), pygame.SRCALPHA)
        tx = temp.get_width() // 2
        ty = temp.get_height() - margin

        armor = base
        armor_dark = self._shade(base, -30)

        # slender blade-like legs
        for side in (-1, 1):
            knee = (tx + side * 16, ty - 30)
            foot = (tx + side * 10, ty)
            pygame.draw.line(temp, armor_dark, (tx, ty - self.height + 40), knee, 3)
            pygame.draw.line(temp, armor_dark, knee, foot, 3)

        # narrow tapered torso
        torso_pts = [
            (tx - self.width // 3, ty - 14),
            (tx + self.width // 3, ty - 14),
            (tx + self.width // 4, ty - self.height + 20),
            (tx - self.width // 4, ty - self.height + 20),
        ]
        pygame.draw.polygon(temp, armor, torso_pts)
        pygame.draw.polygon(temp, accent, torso_pts, 2)

        self._draw_cracks(temp, tx, ty - self.height // 2, seed=6)

        # trailing cloak tatters that sway
        for i in range(3):
            fx = tx + (i - 1) * 14
            fy = ty - 10 + int(6 * math.sin(self.anim_phase * 3 + i))
            pygame.draw.polygon(temp, armor_dark, [(fx - 5, fy), (fx + 5, fy), (fx, fy + 18)])

        # thin blade arms
        for side in (-1, 1):
            shoulder = (tx + side * (self.width // 3), ty - self.height + 30)
            blade_tip = (shoulder[0] + side * 20, shoulder[1] + 16)
            pygame.draw.line(temp, accent, shoulder, blade_tip, 3)

        # single vertical glowing eye-slit, flares red when it strikes
        eye_y = ty - self.height + 14
        pygame.draw.rect(temp, armor_dark, (tx - 8, eye_y - 10, 16, 20), border_radius=6)
        slit_glow = (255, 90, 90) if self.state == "aimed" else accent
        pygame.draw.rect(temp, slit_glow, (tx - 2, eye_y - 8, 4, 16), border_radius=2)

        temp.set_alpha(alpha)
        surface.blit(temp, (sx - tx, sy - ty))

    # -- Fortress: the final boss, a squat multi-turret bastion --
    def _draw_fortress(self, surface, sx, sy):
        base = BOSS_COLORS["fortress"]
        armor = self._shade(base, 15 if self.hit_flash > 0 else 0)
        armor_dark = self._shade(base, -40)
        accent = (255, 210, 140) if self.phase >= 2 else (170, 150, 210)

        # wide reinforced base / treads
        base_rect = pygame.Rect(sx - self.width // 2, sy - 22, self.width, 22)
        pygame.draw.rect(surface, armor_dark, base_rect, border_radius=6)
        pygame.draw.rect(surface, BLACK, base_rect, 3, border_radius=6)
        for i in range(6):
            pygame.draw.circle(surface, (25, 25, 28), (base_rect.x + 8 + i * (self.width - 16) // 5, sy - 11), 4)

        # main hull, stepped like a bunker
        hull_rect = pygame.Rect(sx - self.width // 2 + 6, sy - self.height + 24, self.width - 12, self.height - 46)
        pygame.draw.rect(surface, armor, hull_rect, border_radius=8)
        pygame.draw.rect(surface, BLACK, hull_rect, 3, border_radius=8)
        upper_rect = pygame.Rect(sx - self.width // 2 + 18, sy - self.height + 4, self.width - 36, 30)
        pygame.draw.rect(surface, armor, upper_rect, border_radius=8)
        pygame.draw.rect(surface, BLACK, upper_rect, 3, border_radius=8)

        self._draw_cracks(surface, sx, sy - self.height // 2, seed=4)

        # side turrets that track the fight
        for side in (-1, 1):
            tx = sx + side * (self.width // 2 - 8)
            ty = sy - self.height + 46
            pygame.draw.circle(surface, armor_dark, (tx, ty), 11)
            pygame.draw.circle(surface, BLACK, (tx, ty), 11, 2)
            bx = tx + self.face_dir * 14
            pygame.draw.line(surface, (30, 30, 34), (tx, ty), (bx, ty), 5)
            pygame.draw.circle(surface, accent, (tx, ty), 3)

        # central glowing core-eye, brighter and angrier in phase 2
        eye_y = sy - self.height + 18
        radius = 12 + (2 if self.phase >= 2 else 0) + (2 if self.phase == 3 else 0)
        flicker = int(30 * math.sin(self.anim_phase * 4))
        core_color = (min(255, accent[0] + flicker), max(0, accent[1] - flicker // 2), accent[2])
        pygame.draw.circle(surface, armor_dark, (sx, eye_y), radius + 5)
        pygame.draw.circle(surface, core_color, (sx, eye_y), radius)
        pygame.draw.circle(surface, WHITE, (sx, eye_y), 3)

        # antenna spires
        for side in (-1, 1):
            sxp = sx + side * (self.width // 2 - 20)
            pygame.draw.line(surface, armor_dark, (sxp, sy - self.height + 4), (sxp, sy - self.height - 14), 3)
            pygame.draw.circle(surface, RED if self.phase >= 2 else accent, (sxp, sy - self.height - 14), 3)


# ---------------------------------------------------------------------------
# Game state
# ---------------------------------------------------------------------------
# ===========================================================================
# ENDLESS = BASE DEFENSE. Waves of machines come at your BASE (and at you), relentlessly, from both ends of one arena.
# Each machine walks / flies / jumps straight at the nearest target (the base or a player) and never stops - like a horde.
# The base has its own health and a little auto-turret. Between waves: the base is repaired, fallen players come back, supplies drop.
# If the base is destroyed (or every player is out of lives) the run is over.
# ===========================================================================
BASE_MAX_HP = 1500
HORDE_WIDTH = 2400
BASE_X = HORDE_WIDTH // 2
HORDE_FIRST_FRAMES = 300            # the quiet before the first wave
HORDE_BREAK_FRAMES = 480            # the breather between waves
HORDE_ROSTER = [                    # (kind, how much of a wave's 'budget' it costs, first wave it can appear in, how common it is)
    ("walker", 1, 1, 10), ("jumper", 1, 2, 4), ("shielded", 2, 3, 3), ("wasp", 1, 4, 3),
    ("bomber", 2, 5, 3), ("splitter", 2, 6, 3), ("blinker", 2, 7, 2), ("gunship", 4, 9, 2),
]
BASE_BITE = {"miniboss": 22, "splitlet": 3, "wasp": 5, "gunship": 8}      # damage to the base per bite (7 for everything else)
horde = None                         # the wave manager's state (None outside ENDLESS)
horde_base = None                    # the Base (None outside ENDLESS)


class Base:
    """The thing you are defending: an armoured reactor bunker with an auto-turret on top."""
    width, height = 130, 128

    def __init__(self, x):
        self.x, self.y = x, GROUND_Y
        self.hp = self.max_hp = BASE_MAX_HP
        self.state = "normal"                      # "normal" or "dead" (enemies and bullets treat it like a player)
        self.flash = 0
        self.shoot_cd = 0
        self.aim = -math.pi / 2
        self.anim = 0
        self.last_clang = -99

    def get_rect(self):
        return pygame.Rect(int(self.x - self.width // 2), int(self.y - self.height), self.width, self.height)

    def take_hit(self, amount, quiet=False):
        if self.state != "normal":
            return
        self.hp -= amount * dcfg()["enemy_dmg"]
        self.flash = 6
        if horde is not None:
            horde["base_hit"] = True
        if frame_counter - self.last_clang > 14:
            self.last_clang = frame_counter
            play_sound("base_hit", self.x)
        if self.hp <= 0:
            self.hp = 0
            self.state = "dead"

    def repair(self, amount):
        if self.state == "normal":
            self.hp = min(self.max_hp, self.hp + amount)

    def update(self, enemies, bullets):
        """The auto-turret: it shoots the nearest machine in range (it gets a little stronger every wave)."""
        if self.state != "normal":
            return
        self.anim += 1
        if self.flash > 0:
            self.flash -= 1
        if self.shoot_cd > 0:
            self.shoot_cd -= 1
        bx, by = self.x, self.y - 100
        target, best = None, 460
        for e in enemies:
            if e.alive and e.awake and not (e.kind == "blinker" and e.mode in ("fade_out", "fade_in", "gone")):
                d = distance(bx, by, e.x, e.y - e.height // 2)
                if d < best:
                    best, target = d, e
        if target is not None:
            self.aim = math.atan2(target.y - target.height // 2 - by, target.x - bx)
            if self.shoot_cd <= 0:
                wave = horde["wave"] if horde is not None else 1
                dx, dy = math.cos(self.aim), math.sin(self.aim)
                bullets.append(Bullet(bx + dx * 30, by + dy * 30, dx, dy, min(24, 10 + 0.6 * wave), 12, (140, 235, 255), "player", style="pistol"))      # (damage, speed)
                self.shoot_cd = 24

    def draw(self, surface, cam_x):
        sx, gy = int(self.x - cam_x), int(self.y)
        if sx < -150 or sx > SCREEN_WIDTH + 150:
            return
        t = pygame.time.get_ticks()
        dark, metal = (46, 52, 64), (118, 126, 142)
        if self.state == "dead":                                                      # rubble and smoke
            pygame.draw.polygon(surface, dark, [(sx - 66, gy), (sx - 40, gy - 30), (sx - 10, gy - 18), (sx + 20, gy - 40), (sx + 60, gy - 14), (sx + 70, gy)])
            for i in range(4):
                r = ((t // 30) + i * 11) % 44
                draw_glow(surface, sx - 30 + i * 20, gy - 40 - r * 1.6, 16 + r // 3, (70, 70, 76), 0.3)
            return
        pct = self.hp / self.max_hp
        core = (90, 230, 160) if pct > 0.6 else (255, 210, 90) if pct > 0.3 else (255, 90, 70)
        if self.flash > 0:
            metal = (236, 238, 248)
        pygame.draw.rect(surface, dark, (sx - 70, gy - 16, 140, 16), border_radius=4)                  # the footing
        pygame.draw.rect(surface, (84, 92, 108), (sx - 70, gy - 16, 140, 4), border_radius=2)
        body = [(sx - 58, gy - 16), (sx + 58, gy - 16), (sx + 44, gy - 80), (sx - 44, gy - 80)]         # the armoured bunker
        pygame.draw.polygon(surface, metal, body)
        pygame.draw.polygon(surface, dark, body, 3)
        for i in range(3):
            y = gy - 28 - i * 17
            pygame.draw.line(surface, (92, 100, 116), (sx - 52 + i * 4, y), (sx + 52 - i * 4, y), 2)
        for rx in (-46, -30, 30, 46):
            pygame.draw.circle(surface, (170, 178, 194), (sx + rx, gy - 26), 3)
        pulse = 0.6 + 0.4 * math.sin(t / 260.0)
        draw_glow(surface, sx, gy - 50, 48, core, 0.5 * pulse)                                           # the reactor core
        pygame.draw.circle(surface, (16, 22, 32), (sx, gy - 48), 21)
        pygame.draw.circle(surface, tuple(int(c * 0.55) for c in core), (sx, gy - 48), 17)
        pygame.draw.circle(surface, core, (sx, gy - 48), int(10 + 3 * pulse))
        pygame.draw.circle(surface, (235, 255, 245), (sx - 3, gy - 51), 3)
        pygame.draw.rect(surface, dark, (sx - 26, gy - 106, 52, 28), border_radius=6)                    # the turret housing
        pygame.draw.rect(surface, metal, (sx - 22, gy - 102, 44, 8), border_radius=3)
        bx, by = sx, gy - 100
        ex, ey = bx + math.cos(self.aim) * 36, by + math.sin(self.aim) * 36
        pygame.draw.line(surface, dark, (bx, by), (ex, ey), 9)
        pygame.draw.line(surface, (160, 170, 190), (bx, by), (ex, ey), 5)
        pygame.draw.circle(surface, dark, (bx, by), 9)
        pygame.draw.line(surface, dark, (sx + 30, gy - 78), (sx + 30, gy - 124), 3)                      # antenna with a blinking light
        pygame.draw.circle(surface, (255, 70, 70) if (t // 350) % 2 == 0 else (90, 20, 20), (sx + 30, gy - 126), 4)
        if pct < 0.65:                                                                                     # damage: cracks, then smoke and sparks
            for ax, ay, bx2, by2 in ((-30, -70, -10, -50), (20, -74, 34, -44), (-4, -34, 14, -20)):
                pygame.draw.line(surface, (20, 22, 28), (sx + ax, gy + ay), (sx + bx2, gy + by2), 2)
        if pct < 0.45:
            for i in range(3):
                r = ((t // 35) + i * 13) % 40
                draw_glow(surface, sx - 24 + i * 24, gy - 84 - r * 1.5, 14 + r // 3, (80, 80, 86), 0.28)
        if pct < 0.25 and (t // 120) % 3 == 0:
            draw_glow(surface, sx + random.randint(-40, 40), gy - random.randint(30, 80), 12, (255, 190, 90), 0.6)


# ---- LASER TURRETS you build in ENDLESS: kills earn SCRAP; stand on a glowing pad to build a turret there, and keep standing on it to upgrade it ----
TURRET_COSTS = (100, 180, 300)             # scrap to build level 1, then upgrade to level 2, then level 3
TURRET_RANGE = (380, 440, 520)
TURRET_DAMAGE = (5, 8, 12)                 # damage per hit (a hit every 6 frames while its beam is on)
TURRET_BUILD_FRAMES = 60                   # how long you stand on the pad to build / upgrade
TURRET_PAD_OFFSETS = (-440, -320, -200, 200, 320, 440)
START_SCRAP = 120


class LaserTurret:
    """A pad at the foot of the base. Level 0 = an empty pad; levels 1-3 are laser turrets (they can't be destroyed)."""

    def __init__(self, x):
        self.x, self.y = x, GROUND_Y
        self.level = 0
        self.progress = 0              # frames you've stood on the pad toward the next level
        self.aim = -1.0
        self.heat = 0                  # frames the beam has been on; it rests briefly after a long burst
        self.rest = 0
        self.tick = 0
        self.beam_to = None            # where the beam is pointing right now (None = off)
        self.flash = 0                 # a burst of light for a few frames after it's built

    def next_cost(self):
        return TURRET_COSTS[self.level] if self.level < len(TURRET_COSTS) else None

    def muzzle(self):
        return self.x, self.y - 70

    def standing(self, players):
        return sum(1 for pl in players if pl.state == "normal" and abs(pl.x - self.x) < 40 and pl.y >= GROUND_Y - 6)

    def update(self, players, enemies):
        global score_credit
        if self.flash > 0:
            self.flash -= 1
        cost = self.next_cost()                                    # ---- building / upgrading
        n = self.standing(players)
        if cost is not None and n and horde is not None and horde["scrap"] >= cost:
            self.progress += min(2, n)
            if self.progress >= TURRET_BUILD_FRAMES:
                horde["scrap"] -= cost
                self.level += 1
                self.progress = 0
                self.flash = 20
                play_sound("prize_take" if self.level == 1 else "pickup_weapon", self.x)
                spawn_sparks(self.x, self.y - 40, (140, 235, 255), 14, 5, 22)
        else:
            self.progress = max(0, self.progress - 3)
        self.beam_to = None                                       # ---- shooting
        if self.level == 0:
            return
        if self.rest > 0:
            self.rest -= 1
            return
        mx, my = self.muzzle()
        reach = TURRET_RANGE[self.level - 1]
        target, best = None, reach + 1
        for e in enemies:
            if e.alive and e.awake:
                d = distance(mx, my, e.x, e.y - e.height // 2)
                if d < best:
                    target, best = e, d
        if target is None:
            self.heat = max(0, self.heat - 2)
            return
        tx, ty = target.x, target.y - target.height // 2
        self.aim = math.atan2(ty - my, tx - mx)
        if self.heat == 0:
            play_sound("shoot_laser", self.x)
        self.heat += 1
        self.tick += 1
        self.beam_to = (tx, ty)
        if self.tick >= 6:
            self.tick = 0
            score_credit = None                                    # (a turret's kills count for the team)
            dmg = TURRET_DAMAGE[self.level - 1]
            if self.level < 3:
                target.take_damage(dmg)
            else:                                                  # level 3: the beam pierces everything along the line, a little past the target too
                ex, ey = tx + math.cos(self.aim) * 90, ty + math.sin(self.aim) * 90
                self.beam_to = (ex, ey)
                for e in list(enemies):
                    if e.alive and e.awake and point_segment_distance(e.x, e.y - e.height // 2, mx, my, ex, ey) < max(14, e.width // 2):
                        e.take_damage(dmg)
        if self.heat >= 110:                                       # a short rest after a long burst
            self.heat, self.rest = 0, 30

    def draw(self, surface, cam_x):
        sx, gy = int(self.x - cam_x), int(self.y)
        if sx < -80 or sx > SCREEN_WIDTH + 80:
            return
        t = pygame.time.get_ticks()
        if self.level == 0:                                       # an empty pad: a glowing plate with a plus sign
            pulse = 0.55 + 0.45 * math.sin(t / 300.0 + self.x)
            near = any(pl.state == "normal" and abs(pl.x - self.x) < 260 for pl in players)
            affordable = horde is not None and horde["scrap"] >= TURRET_COSTS[0]
            col = (90, 230, 255) if affordable else (150, 110, 110)
            draw_glow(surface, sx, gy - 4, 40, col, 0.28 * pulse)
            pygame.draw.ellipse(surface, (34, 38, 50), (sx - 32, gy - 9, 64, 14))
            pygame.draw.ellipse(surface, col, (sx - 32, gy - 9, 64, 14), 2)
            pygame.draw.line(surface, col, (sx - 7, gy - 3), (sx + 7, gy - 3), 3)
            pygame.draw.line(surface, col, (sx, gy - 9), (sx, gy + 3), 3)
            if near:
                draw_text(surface, f"BUILD  {TURRET_COSTS[0]}", font_tiny, (255, 226, 130) if affordable else (255, 130, 120), (sx, gy - 34), center=True, outline=True)
        else:
            col = (110, 230, 255)
            pygame.draw.polygon(surface, (44, 48, 60), [(sx - 22, gy), (sx + 22, gy), (sx + 14, gy - 22), (sx - 14, gy - 22)])
            pygame.draw.polygon(surface, (96, 104, 124), [(sx - 22, gy), (sx + 22, gy), (sx + 14, gy - 22), (sx - 14, gy - 22)], 2)
            pygame.draw.rect(surface, (58, 62, 78), (sx - 7, gy - 62, 14, 42), border_radius=3)
            for i in range(self.level):                                              # level pips on the column
                pygame.draw.rect(surface, col, (sx - 4, gy - 28 - i * 9, 8, 5), border_radius=1)
            mx, my = sx, gy - 70
            pygame.draw.circle(surface, (36, 40, 52), (mx, my), 13)
            pygame.draw.circle(surface, col, (mx, my), 13, 2)
            ca, sa = math.cos(self.aim), math.sin(self.aim)
            offsets = {1: (0,), 2: (-3, 3), 3: (-5, 0, 5)}[self.level]
            for off in offsets:                                                      # one, two or three barrels
                bx, by = mx - sa * off, my + ca * off
                pygame.draw.line(surface, (28, 30, 38), (bx, by), (bx + ca * 28, by + sa * 28), 6)
                pygame.draw.line(surface, (130, 138, 158), (bx, by), (bx + ca * 28, by + sa * 28), 3)
            lens_on = self.beam_to is not None
            pygame.draw.circle(surface, (255, 255, 255) if lens_on else col, (int(mx + ca * 30), int(my + sa * 30)), 4)
            if self.level == 3:
                for side in (-1, 1):
                    pygame.draw.polygon(surface, col, [(mx - ca * 6 + sa * side * 10, my - sa * 6 - ca * side * 10), (mx - ca * 16 + sa * side * 16, my - sa * 16 - ca * side * 16), (mx + sa * side * 14, my - ca * side * 14)])
            if self.flash > 0:
                draw_glow(surface, mx, my, 40 + self.flash, col, 0.6 * self.flash / 20)
        cost = self.next_cost()                                                    # the progress bar and the price of the next upgrade
        if self.progress > 0:
            draw_bar(surface, sx - 22, gy - 96 if self.level else gy - 24, 44, 6, self.progress / TURRET_BUILD_FRAMES, (110, 230, 255))
        if self.level > 0 and cost is not None and any(pl.state == "normal" and abs(pl.x - self.x) < 60 for pl in players):
            ok = horde is not None and horde["scrap"] >= cost
            draw_text(surface, f"UPGRADE  {cost}", font_tiny, (255, 226, 130) if ok else (255, 130, 120), (sx, gy - 110), center=True, outline=True)

    def draw_beam(self, surface, cam_x):
        """The laser itself, drawn over the machines."""
        if self.beam_to is None or self.level == 0:
            return
        mx, my = self.muzzle()
        a = (int(mx - cam_x + math.cos(self.aim) * 30), int(my + math.sin(self.aim) * 30))
        b = (int(self.beam_to[0] - cam_x), int(self.beam_to[1]))
        w = (4, 6, 8)[self.level - 1]
        flick = 1 if (frame_counter // 2) % 2 == 0 else 0
        pygame.draw.line(surface, (30, 110, 150), a, b, w + 6)
        pygame.draw.line(surface, (110, 230, 255), a, b, w + flick)
        pygame.draw.line(surface, WHITE, a, b, max(2, w // 2))
        draw_glow(surface, b[0], b[1], 16 + 4 * self.level, (120, 235, 255), 0.7)


# ===========================================================================
# VS MODE: 2-4 players, every fighter for themselves, on one screen. First to VS_KILL_TARGET kills wins.
# Everything that hurts machines in the other modes (bullets, explosions, flames, drones, the Engineer's pulse) hurts the OTHER PLAYERS here.
# ===========================================================================
VS_KILL_TARGET = 10
VS_DAMAGE_SCALE = 0.7                     # weapons are tuned for machines: this keeps a fight between two 100-health fighters from being over in a blink
VS_WEAPON_BOOST = {"pistol": 2.0}         # ...and the starting pistol would be too weak against players, so it hits twice as hard
VS_PICKUP_EVERY = 330                     # a new pickup appears this often (frames)...
VS_MAX_PICKUPS = 5                        # ...up to this many at once
VS_PICKUP_WEIGHTS = {"spread": 5, "laser": 5, "missile": 4, "railgun": 3, "grenade": 4, "flamethrower": 4, "rapid": 2, "jetpack": 2, "health": 6}
VS_PLATFORMS = [(40, 130, 200), (660, 130, 200), (350, 175, 200), (150, 295, 190), (560, 295, 190)]       # (x, height above the ground, width)
vs = None                                 # the match state (None outside VS)
vs_splash_skip = None                     # the fighter an explosion has already hit directly (so the blast doesn't hit them twice)


def vs_available(mode):
    """VS needs 2 to 4 separate fighters (not a MIRROR squad, which is one fighter in several bodies)."""
    return mode[0] == "coop"


def vs_pick_spawn(player):
    """The spot on the ground furthest from every other fighter."""
    others = [q for q in players if q is not player and q.state == "normal"]
    best_x, best = 450, -1
    for x in range(70, 841, 40):
        d = min((abs(q.x - x) for q in others), default=500)
        if d > best:
            best, best_x = d, x
    return best_x


def vs_on_death(victim):
    """A fighter was knocked out: credit the kill (to whoever last hit them in the past 3 seconds), count the death, check for a winner."""
    global vs
    victim.deaths += 1
    if vs is None:
        return
    who = None
    if victim.last_attacker is not None and victim.last_attacker[0] is not victim and frame_counter - victim.last_attacker[1] <= 180:
        who = victim.last_attacker[0]
    victim.last_attacker = None
    if who is None:
        vs["feed"].append((frame_counter, f"P{players.index(victim) + 1} is out", (200, 205, 220)))
        return
    who.kills += 1
    vs["feed"].append((frame_counter, f"P{players.index(who) + 1}  >  P{players.index(victim) + 1}", lighten(who.color, 0.3)))
    if who.kills >= VS_KILL_TARGET and vs["winner"] is None:
        vs["winner"], vs["over_timer"] = who, 100
        show_notice(f"PLAYER {players.index(who) + 1} WINS!", 200)


def vs_bullet_hit(b, victim):
    """A player's bullet hit another player. Returns True if the bullet is used up."""
    global vs_splash_skip
    dmg = b.damage * VS_DAMAGE_SCALE * VS_WEAPON_BOOST.get(b.style, 1.0)
    victim.take_hit(dmg, attacker=b.shooter)
    b.hit_ids.add(id(victim))
    if b.style in SPLASH_STYLES:
        explosions.append(Explosion(b.x, b.y, scale=blast_mult(b)))
        vs_splash_skip = victim
        apply_splash(b.x, b.y, b.splash_radius * blast_mult(b), b.splash_damage, enemies, boss, None)
        vs_splash_skip = None
        return True
    b.pierce_left -= 1
    return b.pierce_left <= 0


def vs_splash(x, y, radius, damage):
    """An explosion (or the Engineer's pulse) at (x, y): everyone in range except the one who set it off is hurt, less so the further they are."""
    who = score_credit[0] if score_credit is not None and score_credit[1] == frame_counter else None
    for pl in players:
        if pl is who or pl is vs_splash_skip or pl.state != "normal":
            continue
        d = distance(x, y, pl.x, pl.y - pl.height // 2)
        if d < radius:
            pl.take_hit(damage * VS_DAMAGE_SCALE * (1.0 - 0.5 * d / radius), attacker=who)


def vs_spawn_pickup():
    kinds = list(VS_PICKUP_WEIGHTS)
    kind = random.choices(kinds, [VS_PICKUP_WEIGHTS[k] for k in kinds])[0]
    spots = [(x, GROUND_Y - 30) for x in range(100, 801, 100)] + [(px + pw // 2, GROUND_Y - ph - 30) for px, ph, pw in VS_PLATFORMS]
    random.shuffle(spots)
    for x, y in spots:
        if all(abs(pk.x - x) > 70 or abs(pk.y - y) > 40 for pk in pickups):
            pickups.append(Pickup(x, y, kind))
            return pickups[-1]
    return None


def setup_vs():
    """VS: a one-screen arena (the camera never moves), the fighters spread out along the floor, and no machines at all."""
    global enemies, mines, hazards, pickups, vs, current_level
    theme = random.randrange(LEVEL_COUNT)
    current_level = generate_level(theme)
    current_level.update(width=SCREEN_WIDTH, arena_left=10 ** 7, arena_width=0, spawns=[], hazard_spots=[], mine_spots=[], hazard=None, miniboss=None,
                         platforms=[pygame.Rect(x, GROUND_Y - h, w, 24) for x, h, w in VS_PLATFORMS])
    current_level["ruins"] = [r for r in current_level["ruins"] if r["x"] < SCREEN_WIDTH]
    current_level["fire_spots"] = [x for x in current_level["fire_spots"] if x < SCREEN_WIDTH]
    enemies, mines, hazards, pickups = [], [], [], []
    n = len(players)
    for i, pl in enumerate(players):
        pl.x, pl.y, pl.vx, pl.vy = 100 + i * (700 / max(1, n - 1)), GROUND_Y, 0, 0
        pl.kills = pl.deaths = 0
        pl.weapon, pl.last_attacker, pl.invuln_timer = "pistol", None, 90
    vs = {"winner": None, "over_timer": 0, "pickup_timer": 150, "feed": []}
    show_notice(f"VS  -  first to {VS_KILL_TARGET} kills wins!  Grab weapons from around the arena.", 360)


def update_vs():
    """Once a frame while playing VS: new pickups, and the end of the match."""
    global game_state, notice_timer
    v = vs
    if v is None:
        return
    if v["winner"] is not None:
        v["over_timer"] -= 1
        if v["over_timer"] <= 0:
            game_state = "vs_over"
            earn("vs_win")
            notice_timer = 0
        return
    v["pickup_timer"] -= 1
    if v["pickup_timer"] <= 0:
        v["pickup_timer"] = VS_PICKUP_EVERY
        if len(pickups) < VS_MAX_PICKUPS:
            vs_spawn_pickup()
    v["feed"] = [f for f in v["feed"] if frame_counter - f[0] < 240]


def vs_rematch():
    start_mode(run_mode, run_auto_aim, crazy=CRAZY_MODE, classes=run_classes, game_mode="vs", float_mode=FLOAT_MODE)


def draw_vs_hud(surface):
    """The scoreboard under the title (everyone's kills) and the kill feed."""
    v = vs
    if v is None:
        return
    n = len(players)
    cw = 70
    total = n * cw + 8
    x0 = SCREEN_WIDTH // 2 - total // 2
    draw_panel(surface, (x0, 58, total, 28), radius=8)
    for i, pl in enumerate(players):
        cx = x0 + 6 + i * cw
        lead = pl.kills == max(q.kills for q in players) and pl.kills > 0
        pygame.draw.circle(surface, pl.color, (cx + 11, 72), 10)
        draw_text(surface, str(i + 1), font_tiny, (10, 10, 20), (cx + 11, 65), center=True, shadow=False)
        draw_text(surface, str(pl.kills), font_hud, GOLD_TEXT if lead else WHITE, (cx + 26, 62), shadow=False)
    for k, (f, text, col) in enumerate(reversed(v["feed"][-4:])):
        age = frame_counter - f
        shade = max(0.35, 1.0 - age / 240.0)
        draw_text(surface, text, font_tiny, tuple(int(c * shade) for c in col), (SCREEN_WIDTH // 2, 94 + k * 15), center=True, outline=True)


def draw_vs_over(surface):
    """The results screen: the winner, and everyone's kills and deaths."""
    surface.blit(cached(("dim", 150), lambda: _flat_surface((0, 0, 8), 150)), (0, 0))
    v = vs
    win = v["winner"] if v else None
    wi = players.index(win) if win in players else 0
    col = lighten(players[wi].color, 0.3) if players else WHITE
    draw_glow(surface, SCREEN_WIDTH // 2, 120, 240, col, 0.3)
    draw_text(surface, f"PLAYER {wi + 1} WINS!", font_title, col, (SCREEN_WIDTH // 2, 40), center=True, outline=True)
    rows = sorted(range(len(players)), key=lambda i: (-players[i].kills, players[i].deaths))
    ph = 90 + 44 * len(rows)
    draw_panel(surface, (SCREEN_WIDTH // 2 - 280, 150, 560, ph), fill=(6, 8, 18, 220), radius=14)
    for x, label in ((SCREEN_WIDTH // 2 - 250, "FIGHTER"), (SCREEN_WIDTH // 2 + 20, "KILLS"), (SCREEN_WIDTH // 2 + 110, "DEATHS"), (SCREEN_WIDTH // 2 + 205, "K / D")):
        draw_text(surface, label, font_tiny, (255, 214, 120), (x, 164))
    for r, i in enumerate(rows):
        pl = players[i]
        y = 196 + r * 44
        pygame.draw.circle(surface, pl.color, (SCREEN_WIDTH // 2 - 238, y + 14), 12)
        draw_text(surface, f"PLAYER {i + 1}   {CLASSES[pl.cls]['name']}", font_small, GOLD_TEXT if pl is win else WHITE, (SCREEN_WIDTH // 2 - 214, y + 4))
        draw_text(surface, str(pl.kills), font_med, WHITE, (SCREEN_WIDTH // 2 + 20, y))
        draw_text(surface, str(pl.deaths), font_med, (200, 205, 220), (SCREEN_WIDTH // 2 + 110, y))
        draw_text(surface, f"{pl.kills / max(1, pl.deaths):.1f}", font_med, (200, 205, 220), (SCREEN_WIDTH // 2 + 205, y))
    draw_text(surface, "R: rematch      Esc / B: back to the menu", font_small, WHITE, (SCREEN_WIDTH // 2, 150 + ph + 24), center=True)


GOLD_TEXT = (255, 226, 130)


def horde_targets():
    """Who the machines go for: every player that's up, and the base."""
    return players + [horde_base] if horde_base is not None and horde_base.state == "normal" else players


def horde_steer(e, targets):
    """Melee machines that would normally patrol are turned to face the nearest target (the others already chase on their own)."""
    if e.kind in ("walker", "shielded"):
        t = nearest_target(e.x, e.y, targets)
        e.dir = 1 if t.x > e.x else -1
        e.fire_cooldown = 10 ** 6                       # they bite, they don't shoot


def horde_contact():
    """Machines touching the base bite it (once every 24 frames each)."""
    b = horde_base
    if b is None or b.state != "normal":
        return
    br = b.get_rect()
    for e in enemies:
        if not e.alive or not e.awake or e.kind == "bomber" or abs(e.x - b.x) > b.width // 2 + 90:
            continue
        if not e.get_rect().colliderect(br):
            continue
        cd = getattr(e, "base_cd", 0) - 1
        if cd <= 0:
            b.take_hit(BASE_BITE.get(e.kind, 7) * (1.5 if e.elite else 1.0))
            cd = 24
        e.base_cd = cd


def wave_plan(w, n_players=1):
    """What comes in wave w: a list of enemy kinds. Waves get bigger, new kinds unlock, every 5th wave has a mini-boss."""
    budget = int((6 + 3 * w) * (1 + 0.3 * (max(1, n_players) - 1)))
    avail = [r for r in HORDE_ROSTER if r[2] <= w]
    queue, spent = [], 0
    while spent < budget:
        fits = [r for r in avail if r[1] <= budget - spent] or [avail[0]]
        kind, cost, first, weight = random.choices(fits, [r[3] for r in fits])[0]
        queue.append(kind)
        spent += cost
    random.shuffle(queue)
    if w % 5 == 0:
        queue.insert(len(queue) // 2, "miniboss")
    return queue


def spawn_horde_enemy(kind, w):
    """A new machine arrives at one end of the arena."""
    side = random.choice((-1, 1))
    x = (40 if side < 0 else HORDE_WIDTH - 40) - side * random.randint(0, 100)
    flying = kind in FLYING_KINDS
    y = GROUND_Y - random.randint(160, 260) if flying else GROUND_Y
    mult = 1 + 0.07 * (w - 1)                          # (the difficulty's health multiplier is already applied by Enemy itself)
    if kind == "miniboss":
        e = Enemy("miniboss", x, GROUND_Y, 1.0 + 0.25 * (w // 5 - 1))
        e.setup_miniboss(MINIBOSS_VARIANTS[(w // 5 - 1) % len(MINIBOSS_VARIANTS)])
        e.hp = e.max_hp = int(e.max_hp * dcfg()["enemy_hp"])
    else:
        e = Enemy(kind, x, y, 1.0)
        e.hp = e.max_hp = max(1, int(e.max_hp * mult))
        e.speed *= min(1.5, 1 + 0.02 * w)
        if random.random() < min(0.30, 0.03 + 0.012 * w):
            e.make_elite(random.choice(list(ELITE_INFO)))
    e.awake = True
    e.hover_y = y
    enemies.append(e)
    return e


def apply_horde_theme(theme):
    """The look of the arena (it changes every 5 waves). Only the scenery comes from the generated level."""
    lv = generate_level(theme)
    current_level["index"] = current_level["stage"] = theme
    current_level["ruins"] = [r for r in lv["ruins"] if r["x"] < HORDE_WIDTH]
    current_level["fire_spots"] = [x for x in lv["fire_spots"] if x < HORDE_WIDTH]


def setup_horde():
    """ENDLESS: build the arena, the base and the wave manager (the normal level that start_level just made is thrown away)."""
    global enemies, mines, hazards, pickups, horde, horde_base, current_level
    theme = random.randrange(LEVEL_COUNT)
    current_level = generate_level(theme)
    current_level.update(width=HORDE_WIDTH, arena_left=10 ** 7, arena_width=0, spawns=[], hazard_spots=[], mine_spots=[], hazard=None, miniboss=None,
                         platforms=[pygame.Rect(BASE_X - 520, GROUND_Y - 150, 260, 28), pygame.Rect(BASE_X + 260, GROUND_Y - 150, 260, 28),
                                    pygame.Rect(BASE_X - 130, GROUND_Y - 280, 260, 28), pygame.Rect(BASE_X - 900, GROUND_Y - 150, 240, 28),
                                    pygame.Rect(BASE_X + 660, GROUND_Y - 150, 240, 28)])
    apply_horde_theme(theme)
    enemies, mines, hazards, pickups = [], [], [], []
    horde_base = Base(BASE_X)
    horde = {"scrap": START_SCRAP, "pads": [LaserTurret(BASE_X + off) for off in TURRET_PAD_OFFSETS], "wave": 0, "state": "break", "timer": HORDE_FIRST_FRAMES, "queue": [], "total": 0, "spawn_cd": 0, "fight_frames": 0, "base_hit": False,
             "banner": 200, "banner_text": "DEFEND THE BASE", "banner_sub": "the machines are coming...", "cleared": 0, "theme": theme, "dead_timer": 0}
    for i, pl in enumerate(players):
        pl.x = BASE_X - 90 + i * 60
    show_notice("ENDLESS  -  protect the base!  Kills earn scrap: stand on a glowing pad to build a laser turret.", 420)


def start_wave():
    h = horde
    h["wave"] += 1
    if h["wave"] >= 10:
        earn("wave10")
    w = h["wave"]
    h["queue"] = wave_plan(w, len(players))
    h["total"] = len(h["queue"])
    h["state"], h["spawn_cd"], h["fight_frames"], h["base_hit"] = "spawning", 40, 0, False
    h["banner"], h["banner_text"] = 150, f"WAVE {w}"
    h["banner_sub"] = f"{h['total']} machines incoming" + ("  -  MINI-BOSS!" if w % 5 == 0 else "")
    if (w - 1) % 5 == 0 and w > 1:
        apply_horde_theme((h["theme"] + (w - 1) // 5) % LEVEL_COUNT)
    play_sound("wave_start")


def wave_cleared():
    """Every machine in the wave is destroyed: bonus points, repairs, a revive, supplies, and sometimes an upgrade."""
    global shared_lives
    h, b = horde, horde_base
    w = h["wave"]
    h["cleared"] += 1
    bonus = add_score(500 * w, None, b.x, b.y - 150, color=(255, 226, 130))
    untouched = not h["base_hit"]
    if untouched:
        bonus += add_score(1000 * w)
    b.max_hp = min(4000, b.max_hp + 60)
    b.repair(0.25 * b.max_hp)
    h["scrap"] += 40 + 10 * w
    for pl in players:                                                    # everyone is patched up, and anyone who fell is back
        if pl.state == "dead":
            pl.state, pl.vx, pl.vy, pl.invuln_timer = "normal", 0, 0, INVULN_FRAMES
            pl.x, pl.y = b.x + random.randint(-100, 100), GROUND_Y
            pl.lives = max(pl.lives, 1)
        pl.hp = max_hp()
        pl.lives = min(5, pl.lives + 1)
    if MIRROR_MODE:
        shared_lives = min(5, shared_lives + 1)
        for pl in players:
            pl.lives = shared_lives
    kinds = ["health"] + random.choices(PICKUP_KINDS, [PICKUP_WEIGHTS[k] for k in PICKUP_KINDS], k=2)       # supply drops land around the base
    for i, kind in enumerate(kinds):
        pickups.append(Pickup(b.x + (i - 1) * 70 + random.randint(-12, 12), GROUND_Y - 30, kind))
    note = ""
    if w % 3 == 0:                                                        # every third wave the squad gets an upgrade
        perk = random.choice(("damage", "rate", "armor"))
        perks[perk] = perks.get(perk, 0) + 1
        note = f"   -   SQUAD UPGRADE: {perk.upper()}"
    h["state"], h["timer"] = "break", HORDE_BREAK_FRAMES
    h["banner"], h["banner_text"] = 170, f"WAVE {w} CLEARED"
    h["banner_sub"] = f"+{bonus:,}" + ("  -  BASE UNTOUCHED!" if untouched else "") + "   -   base repaired" + note
    play_sound("level_complete")


def update_horde():
    """Once a frame while playing ENDLESS: the base's turret, and the wave manager."""
    global game_state
    h, b = horde, horde_base
    if h is None or b is None:
        return
    b.update(enemies, bullets)
    if b.state == "normal":
        for pad in h["pads"]:
            pad.update(players, enemies)
    if b.state == "dead":
        h["dead_timer"] += 1
        if h["dead_timer"] == 1:
            for i in range(6):
                explosions.append(Explosion(b.x + random.randint(-50, 50), b.y - random.randint(10, 100)))
            play_sound("explosion", b.x)
            show_notice("THE BASE HAS BEEN DESTROYED!", 200)
        if h["dead_timer"] > 110:
            game_state = "defeat"
        return
    if h["banner"] > 0:
        h["banner"] -= 1
    if h["state"] == "break":
        h["timer"] -= 1
        if h["timer"] <= 0:
            start_wave()
    elif h["state"] == "spawning":
        h["fight_frames"] += 1
        h["spawn_cd"] -= 1
        if h["spawn_cd"] <= 0 and h["queue"]:
            spawn_horde_enemy(h["queue"].pop(), h["wave"])
            h["spawn_cd"] = max(8, 50 - 2 * h["wave"])
        if not h["queue"]:
            h["state"] = "fighting"
    elif h["state"] == "fighting":
        h["fight_frames"] += 1
        alive = sum(1 for e in enemies if e.alive) + len(spawn_queue)
        if alive == 0:
            wave_cleared()
        elif h["fight_frames"] > 4500 and alive <= 3:                  # a straggler that won't come: the next wave starts anyway
            start_wave()


def draw_horde_hud(surface):
    """The base's health bar, the wave countdown, arrows to the base and to the machines that are off-screen, and the big wave banner."""
    h, b = horde, horde_base
    if h is None or b is None:
        return
    pct = clamp(b.hp / b.max_hp, 0.0, 1.0)
    col = (90, 220, 130) if pct > 0.6 else (255, 210, 90) if pct > 0.3 else (255, 80, 70)
    x, y, w = SCREEN_WIDTH // 2 - 150, 87, 300
    flashing = b.flash > 0 or (pct < 0.3 and (pygame.time.get_ticks() // 250) % 2 == 0)
    draw_panel(surface, (x - 6, y - 3, w + 12, 24), fill=(40, 12, 12, 210) if flashing else (14, 18, 30, 215), border=col + (255,), radius=7)
    draw_bar(surface, x, y, w, 12, pct, col)
    draw_text(surface, f"BASE   {int(b.hp)} / {int(b.max_hp)}", font_tiny, WHITE, (SCREEN_WIDTH // 2, y - 1), center=True, outline=True)
    built = sum(pad.level for pad in h["pads"])
    draw_text(surface, f"SCRAP  {h['scrap']}      TURRETS  {sum(1 for pad in h['pads'] if pad.level)} / {len(h['pads'])}   (levels: {built})", font_tiny, (255, 226, 130), (SCREEN_WIDTH // 2, 109), center=True, outline=True)
    if h["state"] == "break" and b.state == "normal":
        draw_text(surface, f"NEXT WAVE IN {h['timer'] // 60 + 1}   -   R: bank your score and end the run", font_tiny, (255, 214, 120), (SCREEN_WIDTH // 2, 126), center=True, outline=True)
    sx = b.x - cam_x
    if b.state == "normal" and (sx < 24 or sx > SCREEN_WIDTH - 24):                         # the base is off-screen: an arrow points to it
        left = sx < 24
        px = 26 if left else SCREEN_WIDTH - 26
        d = -1 if left else 1
        pygame.draw.polygon(surface, col, [(px + d * 14, 330), (px - d * 10, 316), (px - d * 10, 344)])
        draw_text(surface, "BASE", font_tiny, col, (px + (0 if left else -30), 346), shadow=False)
    nl = sum(1 for e in enemies if e.alive and e.x < cam_x - 40)
    nr = sum(1 for e in enemies if e.alive and e.x > cam_x + SCREEN_WIDTH + 40)
    if nl:
        draw_text(surface, f"<< {nl}", font_small, (255, 140, 110), (10, 258), outline=True)
    if nr:
        draw_text(surface, f"{nr} >>", font_small, (255, 140, 110), (SCREEN_WIDTH - 10 - font_small.size(f"{nr} >>")[0], 258), outline=True)
    if h["banner"] > 0:
        fade = min(1.0, h["banner"] / 30)
        c1 = tuple(int(v * (0.35 + 0.65 * fade)) for v in (255, 214, 110))
        c2 = tuple(int(v * (0.35 + 0.65 * fade)) for v in (235, 238, 250))
        draw_glow(surface, SCREEN_WIDTH // 2, 190, 190, (255, 150, 70), 0.25 * fade)
        draw_text(surface, h["banner_text"], font_title, c1, (SCREEN_WIDTH // 2, 150), center=True, outline=True)
        draw_text(surface, h["banner_sub"], font_small, c2, (SCREEN_WIDTH // 2, 232), center=True, outline=True)


def build_enemies_for_level(level):
    enemies = []
    mult = level["difficulty_mult"]
    elites_in = {}
    for spawn in level["spawns"]:
        e = Enemy(spawn["type"], spawn["x"], spawn.get("y", GROUND_Y), mult)
        if spawn["type"] == "miniboss":
            e.setup_miniboss(spawn["variant"])
        if "range" in spawn:
            e.patrol_range = (spawn["x"], spawn["range"])
        else:
            e.patrol_range = None
        e.awake = False                       # asleep until a player gets close
        e.group = spawn.get("group")
        if spawn["type"] == "bomber" and level["index"] >= SUPER_BOMBER_FROM_LEVEL and random.random() < SUPER_BOMBER_CHANCE:
            e.make_super_bomber()                                       # (a SUPER BOMBER is never an elite as well)
        elif spawn["type"] not in ELITE_SKIP and elites_in.get(e.group, 0) < 2 and random.random() < clamp(elite_chance(level["index"]) + level.get("elite_bonus", 0.0), 0.0, 0.6):
            e.make_elite(random.choice(ELITE_AFFIXES))                  # (at most 2 elites per fight)
            elites_in[e.group] = elites_in.get(e.group, 0) + 1
        enemies.append(e)
    return enemies


def super_bomb_blast(x, y, by=None):
    """A SUPER BOMB goes off: EVERYTHING on the screen blows up. by=None: a SUPER BOMBER's bomb (it hits the players too, wherever
    they are - on the ground or up in the air). by=a player: YOUR super bomb (it only hits enemies, and the kills are yours)."""
    global score_credit, bomb_flash
    left, right = cam_x - 40, cam_x + SCREEN_WIDTH + 40
    bomb_flash = 30
    add_shake(14)
    play_sound("super_bomb", x, force=False)
    explosions.append(Explosion(x, y, 2.5))
    for _ in range(9):                                                     # booms all over the screen
        explosions.append(Explosion(random.uniform(cam_x + 40, cam_x + SCREEN_WIDTH - 40), random.uniform(80, GROUND_Y - 20), random.uniform(1.0, 1.8)))
    for b in bullets[:]:                                                   # it wipes out the enemy shots on screen too
        if b.owner == "enemy" and left < b.x < right:
            bullets.remove(b)
    score_credit = (by, frame_counter) if by is not None else None
    for e in list(enemies):
        if e.alive and left < e.x < right:
            e.take_damage(SUPER_BOMB_ENEMY_DAMAGE)
    if boss is not None and boss.alive and left < boss.x < right:
        boss.take_damage(SUPER_BOMB_BOSS_DAMAGE)
    if by is None:
        for p in players:
            if p.state == "normal" and left < p.x < right:
                p.take_hit(SUPER_BOMB_PLAYER_DAMAGE)
    else:
        show_notice("SUPER BOMB!", 90)


def apply_flamethrower(player, dx, dy, enemies, boss, particles, pickups, origin=None):
    global score_credit
    if origin is None and player.mech is not None:                 # MECH: the two turrets are twin flamethrowers
        for tip in player.mech_turret_tips(dx, dy):
            apply_flamethrower(player, dx, dy, enemies, boss, particles, pickups, origin=tip)
        return
    score_credit = (player, frame_counter)
    origin_x = player.x + dx * 15 if origin is None else origin[0]
    origin_y = player.y - player.height // 2 + dy * 15 if origin is None else origin[1]
    aim_angle = math.atan2(dy, dx)
    play_sound("flame", player.x)
    cone_half = math.radians(FLAME_CONE_DEG / 2)

    for _ in range(3):
        spread = random.uniform(-cone_half, cone_half)
        a = aim_angle + spread
        particles.append(FlameParticle(origin_x, origin_y, math.cos(a), math.sin(a)))

    for enemy in enemies:
        if not enemy.alive:
            continue
        vec_x = enemy.x - origin_x
        vec_y = enemy.y - origin_y
        dist = math.hypot(vec_x, vec_y)
        if dist > FLAME_RANGE:
            continue
        ang = math.atan2(vec_y, vec_x)
        if abs(angle_diff(ang, aim_angle)) < cone_half:
            enemy.take_damage(FLAME_TICK_DAMAGE * damage_mult() * player.weapon_power("flamethrower"))
            if not enemy.alive and random.random() < drop_chance():
                kind = random_pickup_kind()
                pickups.append(Pickup(enemy.x, enemy.y - enemy.height // 2, kind))

    w = secret_wall                                                 # flames burn SECRET WALLS too
    if w is not None and not w["broken"]:
        vec_x, vec_y = w["x"] - origin_x, (w["y"] - 29) - origin_y
        if math.hypot(vec_x, vec_y) <= FLAME_RANGE + 18 and abs(angle_diff(math.atan2(vec_y, vec_x), aim_angle)) < cone_half + 0.2:
            damage_secret_wall(FLAME_TICK_DAMAGE * damage_mult(), player)

    if boss is not None and boss.alive:
        vec_x = boss.x - origin_x
        vec_y = boss.y - origin_y
        dist = math.hypot(vec_x, vec_y)
        if dist <= FLAME_RANGE:
            ang = math.atan2(vec_y, vec_x)
            if abs(angle_diff(ang, aim_angle)) < cone_half:
                boss.take_damage(FLAME_TICK_DAMAGE * damage_mult() * player.weapon_power("flamethrower"))
    if GAME_MODE == "vs":                                           # VS: flames burn the other fighters (every frame: no hit-stun)
        for tp in players:
            if tp is player or tp.state != "normal":
                continue
            vx_, vy_ = tp.x - origin_x, tp.y - tp.height // 2 - origin_y
            if math.hypot(vx_, vy_) <= FLAME_RANGE and abs(angle_diff(math.atan2(vy_, vx_), aim_angle)) < cone_half:
                tp.take_hit(FLAME_TICK_DAMAGE * VS_DAMAGE_SCALE * 1.6, quiet=True, attacker=player)


def pick_class(classes, i):
    return classes[i] if classes and i < len(classes) and classes[i] in CLASSES else "vanguard"


def coop_count(mode):
    """How many separate fighters a co-op mode has: ("coop",) is 2 players, ("coop", 3) and ("coop", 4) are 3 and 4."""
    return mode[1] if len(mode) > 1 else 2


def spawn_players(co_op, auto_aim_p1=False, classes=None):
    """co_op: False = 1 player, True = 2 players, or a number (2 to 4) of separate fighters. Each has their own keys / controller,
    class, lives and drone (Player 1 can aim with the mouse, everyone else auto-aims)."""
    count = 1 if not co_op else 2 if co_op is True else max(1, min(4, int(co_op)))
    result = []
    for i in range(count):
        controls = (CONTROLS_P1_AUTO if auto_aim_p1 else CONTROLS_P1) if i == 0 else PLAYER_CONTROLS[i]
        result.append(Player(100 + i * 60, MIRROR_COLORS[i], controls))
        result[-1].look = dict(appearance[i])
        result[-1].set_class(pick_class(classes, i))
    return result


MIRROR_COLORS = [BLUE, CYAN_P2, (230, 90, 190), (230, 200, 60)]  # blue, cyan, magenta, gold
MIRROR_SPAWN_SPACING = 110      # gap between mirrored fighters for 2 and 3 player mirror
MIRROR_SPAWN_SPACING_4P = 75    # a bit tighter for 4 player mirror so the squad stays together


def mirror_spawn_spacing(count):
    return MIRROR_SPAWN_SPACING_4P if count >= 4 else MIRROR_SPAWN_SPACING


def spawn_players_mirror(count=2, auto_aim=False, classes=None):
    # All fighters read P1's exact controls, so one set of keys moves every
    # one of them together - CONTROLS_P2 itself is untouched, this just
    # gives each extra fighter a Player object wired to P1's input scheme.
    result = []
    spacing = mirror_spawn_spacing(count)
    for i in range(count):
        color = MIRROR_COLORS[i % len(MIRROR_COLORS)]
        result.append(Player(100 + i * spacing, color, CONTROLS_P1_AUTO if auto_aim else CONTROLS_P1))
        result[-1].set_class(pick_class(classes, 0))               # the whole squad shares one class
        result[-1].look = dict(appearance[0])                      # ...and Player 1's look (with the player colour as the accent unless they picked one)
    return result


def start_level(idx, keep_players=True):
    global current_level, level_index, enemies, bullets, pickups, explosions, flame_particles, bg_smoke
    global boss, boss_spawned, boss_active, cam_x, max_cam_x, game_state, mines, shared_lives, boss_death_timer, hazards
    global score, combo_count, combo_timer, level_frames, run_frames, level_hurt, level_lost_life, last_bonus, horde, horde_base, vs, coins

    level_index = idx
    reset_surprises(keep_active=keep_players)
    if MIRROR_MODE and len(players) >= 4:
        platform_tier = "huge"
    elif MIRROR_MODE and len(players) >= 3:
        platform_tier = "big"
    else:
        platform_tier = "normal"
    horde, horde_base, vs = None, None, None
    current_level = generate_level(idx, platform_tier=platform_tier)
    enemies = build_enemies_for_level(current_level)
    mines = [Mine(mx) for mx in current_level["mine_spots"]]
    hazards = [Hazard(sp) for sp in current_level["hazard_spots"]]
    bullets = []
    pickups = []
    explosions = []
    flame_particles = []
    bg_smoke = []
    particles.clear()
    spawn_queue.clear()
    boss = None
    boss_spawned = False
    boss_active = False
    cam_x = 0
    max_cam_x = 0
    boss_death_timer = 0
    global remix_partner
    remix_partner = random.choice([b for b in BOSS_CYCLE if b != current_level["boss_type"]]) if (REMIX_RUN and GAME_MODE == "rush") else None
    global secrets_found, medic_healed, boss_fight_hurt
    stand_up_downed()
    if not keep_players:
        secrets_found = 0
        medic_healed = 0.0
        secret_levels.clear()
    boss_fight_hurt = False
    place_secret_wall()
    place_mech_suit()
    place_movers()

    level_frames, level_hurt, level_lost_life = 0, False, False
    combo_count = combo_timer = 0
    score_popups.clear()
    damage_popups.clear()
    heal_zones.clear()
    if not keep_players:
        perks.update(lives=0, damage=0, rate=0, armor=0, scavenger=0)      # a brand-new game starts without perks
        coins = 0
        if coins_on() and missions["bank"] > 0:              # DAILY MISSIONS: the bank is paid out at the start of a campaign
            coins, missions["bank"] = missions["bank"], 0
            save_missions()
        for k in shop_levels:
            shop_levels[k] = 0
        score = run_frames = 0
        last_bonus = []
        for pl in players:
            pl.score = pl.kills = 0
    shared_lives = start_lives()

    spacing = mirror_spawn_spacing(len(players)) if MIRROR_MODE else 60
    for i, p in enumerate(players):
        p.x = 100 + i * spacing
        p.y = GROUND_Y
        p.vx = 0
        p.vy = 0
        p.state = "normal"
        p.invuln_timer = INVULN_FRAMES
        p.hp = max_hp()
        p.reset_ability()
        p.drone = None
        if not keep_players:
            p.lives = start_lives()
            p.weapon = "pistol"
            p.has_jetpack = False
            p.has_grapple = False
            p.jet_flight = False
            p.jetpack_fuel = 0
        else:
            p.lives = start_lives()  # every new level (and a boss-fight restart) tops lives back up

    if keep_players and shop_levels["key"] > 0 and GAME_MODE == "campaign":       # the shop's MECH KEY: everyone starts this level in a mech
        shop_levels["key"] = 0
        got = []
        for pl in players:                                  # (a random one of the three for each player)
            kind = random.choice(list(VEHICLES))
            pl.mech = {"hp": vehicle_max_hp(kind), "flash": 0, "kind": kind}
            got.append(VEHICLES[kind]["name"])
        show_notice("MECH KEY used: you start in a " + " / ".join(got) + "!  X jumps out.", 280)
    link_mirror_inventories()
    if current_level["boss_type"] == "titan" and GAME_MODE in ("campaign", "rush"):       # MECH WAR: everyone fights in a mech
        for pl in players:
            pl.mech = {"hp": mech_max_hp(), "flash": 0}
            pl.grapple = None
        show_notice("MECH WAR: everyone gets a MECH!  Smash through and take down the TITAN.", 320)
    if GAME_MODE in ("campaign", "rush") and stage_of(idx) == SPACE_LEVEL and special_run is None:       # DEEP SPACE: low gravity, and a jetpack to start with
        if GAME_MODE == "campaign":
            for i, pl in enumerate(players):
                if not pl.has_jetpack:
                    pickups.append(Pickup(pl.x + 90 + i * 30, GROUND_Y - 40, "jetpack"))
        show_notice("DEEP SPACE: almost no gravity! You jump HIGH and fall slowly. Watch out for meteors.", 340)
    if frozen_level():
        for pl in players:
            pl.ice_vx = 0.0
        show_notice("FROZEN WASTES: even the air is frozen! You keep sliding until you push the other way.", 340)
    if GAME_MODE == "campaign" and stage_of(idx) == SKY_LEVEL:       # SKY FORTRESS: everyone gets a jetpack to start with
        for i, pl in enumerate(players):
            if not pl.has_jetpack:
                pickups.append(Pickup(pl.x + 90 + i * 30, GROUND_Y - 40, "jetpack"))
            if not pl.has_grapple:
                pickups.append(Pickup(pl.x + 150 + i * 30, GROUND_Y - 40, "grapple"))
        show_notice("SKY FORTRESS: grab the JETPACK and GRAPPLING HOOK and take to the skies!", 300)
    if GAME_MODE == "rush":                                  # BOSS RUSH: no level at all, straight into the boss arena
        enemies, mines, hazards, pickups = [], [], [], []
        for i, pl in enumerate(players):
            pl.x = current_level["arena_left"] + 40 + i * spacing
        show_notice(f"BOSS RUSH  -  BOSS {idx + 1} OF {LEVEL_COUNT}", 220)
    elif GAME_MODE == "endless":                             # ENDLESS: one arena, a base to defend and waves of machines
        setup_horde()
    elif GAME_MODE == "vs":                                  # VS: a one-screen arena and nobody but the other fighters
        setup_vs()

    game_state = "playing"


def reset_game(co_op, auto_aim_p1=False, crazy=False, classes=None, game_mode="campaign"):
    global players, BOSS_ORDER, MIRROR_MODE, CRAZY_MODE, GAME_MODE
    GAME_MODE = game_mode if game_mode in ALL_MODES else "campaign"
    MIRROR_MODE = False
    CRAZY_MODE = crazy
    BOSS_ORDER = random.sample(BOSS_CYCLE, len(BOSS_CYCLE))
    pick_level_order(GAME_MODE)
    players = spawn_players(co_op, auto_aim_p1, classes)
    start_level(0, keep_players=False)


def reset_game_mirror(count=2, auto_aim=False, crazy=False, classes=None, game_mode="campaign"):
    global players, BOSS_ORDER, MIRROR_MODE, CRAZY_MODE, GAME_MODE
    GAME_MODE = game_mode if game_mode in ALL_MODES else "campaign"
    MIRROR_MODE = True
    CRAZY_MODE = crazy
    BOSS_ORDER = random.sample(BOSS_CYCLE, len(BOSS_CYCLE))
    pick_level_order(GAME_MODE)
    players = spawn_players_mirror(count, auto_aim, classes)
    start_level(0, keep_players=False)


def start_mode(mode, auto_aim, crazy=False, classes=None, game_mode="campaign", float_mode=False):
    global run_mode, victory_reached, run_stopped, run_auto_aim, run_classes, FLOAT_MODE, DAILY_RUN
    global REMIX_RUN
    DAILY_RUN = game_mode == "daily"
    REMIX_RUN = game_mode == "rush" and REMIX_PICK
    if game_mode == "campaign" and special_run is None:
        clear_checkpoint()                                     # (a new campaign replaces the saved one; CONTINUE restores it after this)
    if DAILY_RUN:
        game_mode = "rush"                                     # (the daily challenge plays like BOSS RUSH)
        refresh_daily_board()
    FLOAT_MODE = bool(float_mode)
    run_mode, victory_reached, run_stopped, run_auto_aim, run_classes = mode, False, False, auto_aim, classes
    """Start the game mode picked on the menu.
    mode is ("solo",), ("coop",) / ("coop", 3) / ("coop", 4) or ("mirror", how_many_fighters). auto_aim is for Player 1
    (the other players in a co-op mode always auto-aim, and every mirrored fighter shares the choice)."""
    if mode[0] == "solo":
        reset_game(False, auto_aim_p1=auto_aim, crazy=crazy, classes=classes, game_mode=game_mode)
    elif mode[0] == "coop":
        reset_game(coop_count(mode), auto_aim_p1=auto_aim, crazy=crazy, classes=classes, game_mode=game_mode)
    else:
        reset_game_mirror(mode[1], auto_aim=auto_aim, crazy=crazy, classes=classes, game_mode=game_mode)
    if GAME_MODE not in ("rush", "endless", "vs"):             # (BOSS RUSH, ENDLESS and VS have their own opening messages)
        show_notice("TAB shows the game's speed (FPS).   G switches graphics HIGH / LOW.", 420)
    if FLOAT_MODE:
        show_notice("FLOAT MODE: you drift slowly UPWARD. Jump does nothing - press it in the air to DIVE back down.", 480)
    if DAILY_RUN:
        r = daily_rules()
        for p in players:
            apply_daily_loadout(p)
        show_notice(f"DAILY CHALLENGE: {CLASSES[r['cls']]['name']} + {r['weapon'].upper()} + {MOD_INFO[r['mod']]['name']}" + ("  +  FLOAT" if r["float"] else "") + ".  Beat today's best!", 480)
    show_level_story()


def return_to_menu():
    global game_state, special_run
    game_state = "menu"
    special_run = None


# ---------------------------------------------------------------------------
# Drawing helpers
# ---------------------------------------------------------------------------
# ===========================================================================
# GRAPHICS TOOLKIT: level themes, cached glows / gradients / shadows, outlined text, particles
# ===========================================================================
def mix_color(c1, c2, t):
    return tuple(int(c1[i] + (c2[i] - c1[i]) * t) for i in range(3))


def lighten(c, t):
    return mix_color(c, (255, 255, 255), t)


def darken(c, t):
    return mix_color(c, (0, 0, 0), t)


# Every level has its own look. (sky = top / middle / horizon colors)
THEMES = [
    {"name": "EMBER RUINS", "sky": [(28, 20, 38), (120, 50, 50), (240, 125, 60)], "sun": (255, 180, 100), "sun_pos": (0.72, 0.64), "stars": False,
     "ground": (58, 44, 38), "ground_top": (110, 70, 48), "ruin_far": (74, 42, 48), "ruin": (32, 23, 29), "window": (255, 172, 72),
     "fire": [(200, 50, 20), (255, 140, 30), (255, 225, 130)], "glow": (255, 120, 40), "ambient": "embers", "fog": (176, 84, 54)},
    {"name": "DUSK HIGHWAY", "sky": [(18, 14, 46), (96, 42, 112), (244, 132, 124)], "sun": (255, 160, 170), "sun_pos": (0.28, 0.62), "stars": True,
     "ground": (44, 38, 54), "ground_top": (100, 76, 120), "ruin_far": (84, 50, 108), "ruin": (26, 20, 40), "window": (255, 214, 130),
     "fire": [(190, 50, 150), (255, 110, 200), (255, 215, 245)], "glow": (230, 90, 190), "ambient": "motes", "fog": (156, 84, 148)},
    {"name": "TOXIC MARSH", "sky": [(12, 28, 20), (62, 104, 40), (196, 214, 76)], "sun": (225, 255, 120), "sun_pos": (0.66, 0.66), "stars": False,
     "ground": (32, 46, 32), "ground_top": (76, 112, 58), "ruin_far": (42, 78, 48), "ruin": (16, 30, 22), "window": (176, 255, 96),
     "fire": [(50, 190, 70), (140, 255, 90), (230, 255, 170)], "glow": (100, 235, 70), "ambient": "spores", "fog": (124, 174, 74)},
    {"name": "FROZEN WASTES", "sky": [(18, 32, 66), (96, 146, 198), (226, 240, 252)], "sun": (255, 255, 255), "sun_pos": (0.7, 0.56), "stars": False,
     "ground": (72, 88, 110), "ground_top": (176, 200, 228), "ruin_far": (100, 132, 172), "ruin": (34, 52, 80), "window": (210, 240, 255),
     "fire": [(70, 160, 255), (150, 215, 255), (240, 252, 255)], "glow": (130, 195, 255), "ambient": "snow", "fog": (206, 226, 248)},
    {"name": "CRIMSON FOUNDRY", "sky": [(24, 4, 8), (112, 22, 22), (255, 104, 34)], "sun": (255, 150, 60), "sun_pos": (0.5, 0.72), "stars": False,
     "ground": (48, 30, 30), "ground_top": (118, 54, 42), "ruin_far": (80, 30, 30), "ruin": (28, 12, 14), "window": (255, 122, 44),
     "fire": [(255, 40, 20), (255, 120, 20), (255, 214, 70)], "glow": (255, 76, 30), "ambient": "embers", "fog": (194, 64, 42)},
    {"name": "NEON NIGHT", "sky": [(5, 6, 24), (26, 22, 72), (66, 44, 128)], "sun": (205, 225, 255), "sun_pos": (0.78, 0.3), "stars": True,
     "ground": (24, 26, 44), "ground_top": (58, 70, 116), "ruin_far": (38, 38, 90), "ruin": (14, 16, 34), "window": (90, 230, 255),
     "fire": [(30, 190, 255), (90, 240, 255), (215, 255, 255)], "glow": (60, 210, 255), "ambient": "sparks", "fog": (74, 64, 156)},
    {"name": "SKY FORTRESS", "sky": [(54, 104, 190), (130, 180, 236), (236, 244, 255)], "sun": (255, 250, 225), "sun_pos": (0.24, 0.3), "stars": False,
     "ground": (196, 210, 232), "ground_top": (246, 250, 255), "ruin_far": (150, 176, 214), "ruin": (84, 104, 146), "window": (255, 238, 160),
     "fire": [(120, 200, 255), (200, 235, 255), (255, 255, 255)], "glow": (170, 220, 255), "ambient": "motes", "fog": (222, 236, 252)},
    {"name": "DEEP SPACE", "sky": [(1, 1, 6), (5, 7, 20), (14, 16, 38)], "sun": (120, 170, 255), "sun_pos": (0.3, 0.4), "stars": True, "space": True,
     "ground": (88, 90, 102), "ground_top": (176, 178, 192), "ruin_far": (64, 68, 90), "ruin": (38, 42, 58), "window": (160, 230, 255),
     "fire": [(80, 160, 255), (160, 220, 255), (240, 250, 255)], "glow": (120, 190, 255), "ambient": "motes", "fog": (24, 28, 52)},
    {"name": "FORTRESS CORE", "sky": [(4, 2, 10), (48, 12, 62), (156, 32, 116)], "sun": (255, 90, 200), "sun_pos": (0.5, 0.74), "stars": True,
     "ground": (30, 22, 38), "ground_top": (92, 48, 108), "ruin_far": (62, 24, 72), "ruin": (18, 10, 24), "window": (255, 86, 206),
     "fire": [(190, 40, 255), (255, 90, 220), (255, 205, 255)], "glow": (222, 60, 232), "ambient": "motes", "fog": (156, 44, 136)},
    {"name": "MECH WAR", "sky": [(10, 10, 14), (58, 50, 48), (214, 120, 48)], "sun": (255, 196, 110), "sun_pos": (0.5, 0.68), "stars": False,
     "ground": (44, 42, 46), "ground_top": (124, 112, 100), "ruin_far": (70, 62, 62), "ruin": (22, 20, 24), "window": (255, 150, 60),
     "fire": [(255, 70, 20), (255, 150, 40), (255, 230, 130)], "glow": (255, 140, 50), "ambient": "embers", "fog": (150, 96, 60)},
    {"name": "OMEGA ZONE", "sky": [(2, 0, 4), (40, 4, 10), (150, 20, 30)], "sun": (255, 60, 60), "sun_pos": (0.5, 0.5), "stars": True,
     "ground": (22, 16, 18), "ground_top": (110, 30, 36), "ruin_far": (50, 14, 20), "ruin": (12, 6, 8), "window": (255, 60, 70),
     "fire": [(255, 30, 40), (255, 110, 60), (255, 220, 160)], "glow": (255, 40, 60), "ambient": "embers", "fog": (120, 20, 30)},
]


def theme_for(level):
    return THEMES[level.get("stage", level.get("index", 0)) % len(THEMES)]


_cache = {}


def _optimize(surf):
    """Convert a surface to the screen's own pixel format, which makes drawing it noticeably faster."""
    try:
        return surf.convert_alpha() if (surf.get_flags() & pygame.SRCALPHA) else surf.convert()
    except Exception:
        return surf


def cached(key, builder):
    """Build a surface once and keep it - drawing from a cache is much cheaper than redrawing every frame."""
    v = _cache.get(key)
    if v is None:
        if len(_cache) > 1200:
            _cache.clear()
        v = builder()
        if isinstance(v, pygame.Surface):
            v = _optimize(v)
        _cache[key] = v
    return v


def glow_surface(radius, color, strength=1.0):
    """A soft round light, made to be added on top of the picture (BLEND_RGBA_ADD)."""
    def build():
        r = max(2, int(radius))
        g = pygame.Surface((r * 2, r * 2))
        steps = int(clamp(r // 2, 6, 26))
        for i in range(steps):
            frac = i / steps                                   # 0 at the edge ... 1 in the middle
            rad = max(1, int(r * (1 - frac)))
            k = ((frac + 1.0 / steps) ** 2) * strength
            pygame.draw.circle(g, tuple(clamp(int(c * k), 0, 255) for c in color), (r, r), rad)
        return g
    return cached(("glow", int(radius), tuple(color), round(strength, 1)), build)


glow_hold = None              # while something is painted on a lighting canvas: [that canvas, [the glows asked for meanwhile]]


def draw_glow(surface, x, y, radius, color, strength=1.0):
    if QUALITY == "low" and radius < 30:                   # on LOW the many small glows (eyes, bullets...) are skipped
        return
    if glow_hold is not None and surface is glow_hold[0]:  # (a glow can't be added to a see-through canvas: it is put on the screen afterwards)
        glow_hold[1].append((x, y, radius, color, strength))
        return
    g = glow_surface(radius, color, strength)
    surface.blit(g, (int(x - g.get_width() // 2), int(y - g.get_height() // 2)), special_flags=pygame.BLEND_RGBA_ADD)


def gradient_surface(w, h, stops):
    """A vertical gradient. stops = [(0.0, color), (0.5, color), (1.0, color)]."""
    def build():
        sf = pygame.Surface((w, h))
        for y in range(h):
            t = y / max(1, h - 1)
            col = stops[-1][1]
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if t <= p1:
                    col = mix_color(c0, c1, clamp((t - p0) / max(1e-6, p1 - p0), 0, 1))
                    break
            pygame.draw.line(sf, col, (0, y), (w, y))
        return sf
    return cached(("grad", w, h, tuple((p, tuple(c)) for p, c in stops)), build)


def draw_text(surface, text, font, color, pos, center=False, shadow=True, outline=False):
    """Text with a drop shadow (or a full outline) so it stays readable on any background."""
    img = cached(("txt", id(font), text, tuple(color)), lambda: font.render(text, True, color))
    x, y = pos
    if center:
        x -= img.get_width() // 2
    if shadow or outline:
        dark = cached(("txd", id(font), text), lambda: font.render(text, True, (8, 8, 14)))
        if outline:
            for ox, oy in ((-2, 0), (2, 0), (0, -2), (0, 2), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                surface.blit(dark, (x + ox, y + oy))
        else:
            surface.blit(dark, (x + 2, y + 2))
    surface.blit(img, (x, y))
    return img.get_width()


def panel_surface(w, h, fill=(10, 12, 22, 175), border=(110, 124, 150, 255), radius=8):
    """A translucent rounded panel with a thin border and a faint sheen across the top."""
    def build():
        sf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(sf, fill, (0, 0, w, h), border_radius=radius)
        sheen = (min(255, fill[0] + 18), min(255, fill[1] + 18), min(255, fill[2] + 22), fill[3])
        pygame.draw.rect(sf, sheen, (3, 3, w - 6, min(10, max(2, h // 5))), border_radius=max(2, radius - 2))     # a thin highlight along the top
        pygame.draw.rect(sf, border, (0, 0, w, h), 2, border_radius=radius)
        return sf
    return cached(("panel", w, h, fill, border, radius), build)


def draw_panel(surface, rect, fill=(10, 12, 22, 175), border=(110, 124, 150, 255), radius=8):
    x, y, w, h = rect
    surface.blit(panel_surface(int(w), int(h), fill, border, radius), (int(x), int(y)))


def shadow_surface(width, alpha):
    """A soft dark oval, used as the shadow under characters."""
    def build():
        h = max(6, width // 4)
        sf = pygame.Surface((width, h), pygame.SRCALPHA)
        for i, a in enumerate((alpha // 3, alpha // 2, alpha)):
            inset = i * max(1, width // 9)
            pygame.draw.ellipse(sf, (0, 0, 0, a), (inset, i, max(2, width - 2 * inset), max(2, h - 2 * i)))
        return sf
    return cached(("shadow", int(width), int(alpha)), build)


def draw_shadow(surface, sx, width, height_above_ground=0):
    """A shadow on the ground under something. It fades and shrinks the higher the thing is."""
    fade = clamp(1.0 - height_above_ground / 380.0, 0.25, 1.0)
    w = max(10, int(width * (0.55 + 0.45 * fade)))
    w -= w % 2
    sh = shadow_surface(w, int(120 * fade))
    surface.blit(sh, (int(sx - w // 2), GROUND_Y - sh.get_height() // 2 - 1))


# ---------- particles: sparks, smoke, embers, debris, snow ----------
particles = []
QUALITY = "high"          # "high" or "low". F4 switches it; the game also drops to low by itself if it runs slowly.
AUTO_QUALITY = True       # becomes False once you press F4 yourself
QUALITY_PARTICLES = {"high": 420, "low": 130}
MAX_PARTICLES = QUALITY_PARTICLES["high"]
show_perf = False         # F3: show the speed numbers
notice_text, notice_timer = "", 0
perf_update_ms, perf_draw_ms = 0.0, 0.0


def show_notice(text, frames=260):
    global notice_text, notice_timer
    notice_text, notice_timer = text, frames


def set_quality(q, auto=False, quiet=False):
    """HIGH = everything. LOW = fewer glows, particles and screen layers, for slower computers."""
    global QUALITY, MAX_PARTICLES
    QUALITY = q
    MAX_PARTICLES = QUALITY_PARTICLES[q]
    del particles[MAX_PARTICLES:]
    if quiet:
        return
    play_sound("ui_select")
    write_save(quality=q, auto_quality=AUTO_QUALITY)
    if auto:
        show_notice("The game was running slowly, so graphics were set to LOW.  (Press G to switch them back.)")
    else:
        show_notice(f"Graphics: {q.upper()}")


class Particle:
    def __init__(self, x, y, vx, vy, life, color, size=2.0, gravity=0.0, kind="spark", drag=0.985):
        self.x, self.y, self.vx, self.vy = x, y, vx, vy
        self.life = self.max_life = max(1, life)
        self.color, self.size, self.gravity, self.kind, self.drag = color, size, gravity, kind, drag

    def update(self):
        self.vx *= self.drag
        self.vy = self.vy * self.drag + self.gravity
        self.x += self.vx
        self.y += self.vy
        self.life -= 1
        if self.kind == "smoke":
            self.size += 0.32
        elif self.kind == "snow":
            self.vx = math.sin(self.y * 0.03 + self.max_life) * 0.5
            if self.y > GROUND_Y:
                self.life = 0
        elif self.kind in ("debris", "spark") and self.y > GROUND_Y:
            self.y = GROUND_Y
            self.vy *= -0.35
            self.vx *= 0.6

    def draw(self, surface, cam_x):
        sx, sy = self.x - cam_x, self.y
        if sx < -40 or sx > SCREEN_WIDTH + 40 or sy < -40 or sy > SCREEN_HEIGHT + 40:
            return
        t = self.life / self.max_life
        if self.kind == "spark":
            col = tuple(int(c * (0.3 + 0.7 * t)) for c in self.color)
            pygame.draw.line(surface, col, (sx, sy), (sx - self.vx * 1.8, sy - self.vy * 1.8), max(1, int(self.size)))
        elif self.kind == "smoke":
            r = int(self.size)
            sm = cached(("smoke", r), lambda: _smoke_blob(r))
            sm.set_alpha(int(80 * t))
            surface.blit(sm, (int(sx - r), int(sy - r)))
        elif self.kind == "ember":
            pygame.draw.circle(surface, tuple(int(c * (0.4 + 0.6 * t)) for c in self.color), (int(sx), int(sy)), max(1, int(self.size)))
            if t > 0.3:
                draw_glow(surface, sx, sy, 7, self.color, 0.7 * t)
        elif self.kind == "snow":
            pygame.draw.circle(surface, (235, 245, 255), (int(sx), int(sy)), max(1, int(self.size)))
        elif self.kind == "debris":
            col = tuple(int(c * (0.35 + 0.65 * t)) for c in self.color)
            pygame.draw.rect(surface, col, (int(sx), int(sy), max(2, int(self.size)), max(2, int(self.size))))
        elif self.kind == "mote":
            draw_glow(surface, sx, sy, 8, self.color, 0.55 * math.sin(math.pi * t))


def _smoke_blob(r):
    sf = pygame.Surface((r * 2 + 2, r * 2 + 2), pygame.SRCALPHA)
    pygame.draw.circle(sf, (74, 68, 70, 255), (r + 1, r + 1), r)
    pygame.draw.circle(sf, (96, 90, 92, 255), (r, r), max(1, int(r * 0.6)))
    return sf


def add_particle(*args, **kw):
    if len(particles) >= MAX_PARTICLES:
        return
    if QUALITY == "low" and random.random() < 0.55:       # on LOW only about half of the particles are made
        return
    particles.append(Particle(*args, **kw))


def spawn_sparks(x, y, color, n=6, speed=4.0, life=16, size=2, gravity=0.18):
    for _ in range(n):
        a = random.uniform(0, math.tau)
        v = random.uniform(speed * 0.4, speed)
        add_particle(x, y, math.cos(a) * v, math.sin(a) * v - 1.0, random.randint(life // 2, life), color, size, gravity, "spark")


def spawn_smoke(x, y, n=3, size=6, rise=0.8):
    for _ in range(n):
        add_particle(x + random.uniform(-6, 6), y, random.uniform(-0.5, 0.5), -random.uniform(0.3, rise), random.randint(35, 60),
                     (80, 74, 76), size, -0.01, "smoke", 0.97)


def fx_dust(x, y, n=5, size=3):
    for _ in range(n):
        add_particle(x + random.uniform(-8, 8), y - 2, random.uniform(-1.4, 1.4), -random.uniform(0.1, 0.8), random.randint(16, 26),
                     (120, 105, 90), size, 0.0, "smoke", 0.94)


ENEMY_DEBRIS = {"laserturret": (110, 60, 64), "walker": (96, 84, 84), "turret": (90, 84, 112), "bomber": (70, 150, 84), "shielded": (80, 90, 130), "jumper": (150, 80, 124),
                "sniper": (92, 98, 92), "medic": (210, 214, 218), "drone": (80, 90, 116), "wasp": (230, 190, 50), "gunship": (92, 98, 112),
                "splitter": (70, 200, 160), "splitlet": (70, 200, 160), "blinker": (140, 90, 210), "sapper": (80, 110, 124), "shield_drone": (90, 140, 220)}


def fx_enemy_death(e):
    cx, cy = e.x, e.y - e.height // 2
    play_sound("enemy_die", e.x, 1.25 if e.kind == "gunship" else 1.0)
    spawn_sparks(cx, cy, (255, 205, 120), 12, 5.5, 26, 2, 0.2)
    col = ENEMY_DEBRIS.get(e.kind, (96, 84, 84))
    for _ in range(9):
        a = random.uniform(0, math.tau)
        v = random.uniform(1.5, 5)
        add_particle(cx, cy, math.cos(a) * v, math.sin(a) * v - 2, random.randint(24, 40), col, random.uniform(3, 6), 0.3, "debris", 0.98)
    spawn_smoke(cx, cy, 2, 7, 0.5)
    add_shake(2.5)


def elite_death(e):
    """An elite dies: it may drop loot, and a VOLATILE one blows up (hurting you AND the enemies around it)."""
    cx, cy = e.x, e.y - e.height // 2
    if e.elite == "volatile":
        explosions.append(Explosion(cx, cy, scale=1.5))
        play_sound("explosion", e.x)
        add_shake(6)
        for pl in players:
            if pl.state == "normal" and distance(pl.x, pl.y - 25, cx, cy) < ELITE_BLAST_RADIUS:
                pl.take_hit(ELITE_BLAST_DAMAGE)
        apply_splash(cx, cy, ELITE_BLAST_RADIUS, 30, enemies, boss, id(e))
    if random.random() < ELITE_LOOT_CHANCE:
        pickups.append(Pickup(cx, cy, random_pickup_kind()))


def miniboss_death(e):
    """A mini-boss falls: a big explosion, and a guaranteed heart and weapon (deeper levels can drop better weapons)."""
    cx, cy = e.x, e.y - e.height // 2
    explosions.append(Explosion(cx, cy, scale=2.0))
    play_sound("explosion_big", e.x)
    add_shake(10)
    spawn_sparks(cx, cy, (255, 220, 140), 30, 8, 40, 3, 0.15)
    pickups.append(Pickup(cx - 22, cy, "health"))
    pickups.append(Pickup(cx + 22, cy, random.choice(MINIBOSS_LOOT[:min(len(MINIBOSS_LOOT), 2 + level_index)])))
    show_notice(f"{e.name} DOWN!  Grab the loot.", 220)


def fx_explosion(x, y, scale=1.0):
    play_sound("explosion_big" if scale >= 1.6 else "explosion", x)
    spawn_sparks(x, y, (255, 190, 90), int(14 * scale) + 4, 6.5 * scale, 28, 2, 0.15)
    for _ in range(int(5 * scale) + 2):
        a = random.uniform(0, math.tau)
        v = random.uniform(1, 4.5) * scale
        add_particle(x, y, math.cos(a) * v, math.sin(a) * v - 1.5, random.randint(26, 44), (60, 54, 52), random.uniform(3, 6), 0.25, "debris", 0.97)
    spawn_smoke(x, y - 6, int(4 * scale) + 1, int(8 * scale), 1.0)
    if abs(x - cam_x - SCREEN_WIDTH / 2) < SCREEN_WIDTH * 0.7:
        add_shake(4.5 * scale)


def fx_muzzle(x, y, dx, dy, color):
    add_particle(x, y, 0, 0, 4, color, 3, 0.0, "mote", 1.0)                        # a quick flash of light
    for _ in range(3):
        a = math.atan2(dy, dx) + random.uniform(-0.35, 0.35)
        v = random.uniform(3, 6)
        add_particle(x, y, math.cos(a) * v, math.sin(a) * v, 8, color, 2, 0.0, "spark", 0.9)


def add_shake(amount):
    global screen_shake
    screen_shake = min(14.0, max(screen_shake, amount))


def add_hurt_flash(frames=14):
    global hurt_flash
    hurt_flash = max(hurt_flash, frames)


def update_ambient(cam_x, level):
    """Little drifting things that make each level's air feel different (embers, snow, spores...)."""
    th = theme_for(level)
    kind = th["ambient"]
    if QUALITY == "low" or len(particles) > MAX_PARTICLES - 80:
        return
    left = cam_x - 20
    if kind == "embers" and random.random() < 0.4:
        add_particle(left + random.uniform(0, SCREEN_WIDTH + 40), GROUND_Y - random.uniform(0, 40), random.uniform(-0.3, 0.7),
                     random.uniform(-1.8, -0.8), random.randint(80, 140), random.choice(th["fire"]), 1.8, -0.004, "ember", 0.995)
    elif kind == "snow" and random.random() < 0.55:
        add_particle(left + random.uniform(0, SCREEN_WIDTH + 40), -5, 0, random.uniform(0.9, 1.9), 460, (235, 245, 255), random.choice((1.5, 2, 2.5)), 0.0, "snow", 1.0)
    elif kind in ("spores", "motes") and random.random() < 0.3:
        add_particle(left + random.uniform(0, SCREEN_WIDTH + 40), random.uniform(180, GROUND_Y), random.uniform(-0.2, 0.2),
                     random.uniform(-0.5, -0.1), random.randint(100, 170), th["glow"], 3, 0.0, "mote", 1.0)
    elif kind == "sparks" and random.random() < 0.25:
        add_particle(left + random.uniform(0, SCREEN_WIDTH + 40), GROUND_Y - random.uniform(0, 20), random.uniform(-0.6, 0.6),
                     random.uniform(-2.4, -1.2), random.randint(30, 60), th["fire"][1], 1.5, 0.02, "spark", 0.99)


# ---------- the layered background ----------
def sky_surface(th):
    return gradient_surface(SCREEN_WIDTH, GROUND_Y, [(0.0, th["sky"][0]), (0.58, th["sky"][1]), (1.0, th["sky"][2])])


def star_field():
    def build():
        rng = random.Random(7)
        return [(rng.randint(0, SCREEN_WIDTH), rng.randint(0, int(GROUND_Y * 0.62)), rng.choice((1, 1, 2)), rng.uniform(0, 6.28)) for _ in range(110)]
    return cached(("stars",), build)


def cloud_layer(th):
    """A long strip of soft clouds in this level's colours (it drifts slowly across the sky)."""
    def build():
        sf = pygame.Surface((1800, 230), pygame.SRCALPHA)
        rng = random.Random(len(th["name"]) * 53)
        col = lighten(th["sky"][2], 0.45)
        for _ in range(11):
            cx, cy = rng.randint(0, 1800), rng.randint(50, 180)
            for _ in range(rng.randint(9, 16)):                        # each cloud is a heap of faint puffs
                w, h = rng.randint(60, 170), rng.randint(18, 46)
                puff = pygame.Surface((w, h), pygame.SRCALPHA)
                pygame.draw.ellipse(puff, col + (rng.randint(8, 15),), (0, 0, w, h))
                x, y = cx + rng.randint(-120, 120) - w // 2, cy + rng.randint(-22, 22) - h // 2
                for wrap in (0, -1800, 1800):                           # (so the strip joins up with itself)
                    sf.blit(puff, (x + wrap, y))
        return sf
    return cached(("clouds", th["name"]), build)


def nebula_layer(th):
    """Night skies: faint coloured gas clouds and hundreds of extra stars."""
    def build():
        sf = pygame.Surface((1400, 340), pygame.SRCALPHA)
        rng = random.Random(len(th["name"]) * 29)
        for _ in range(26):
            col = mix_color(th["glow"], rng.choice([th["sun"], (120, 80, 220), (60, 120, 220)]), rng.random())
            w, h = rng.randint(180, 420), rng.randint(70, 170)
            blob = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.ellipse(blob, col + (rng.randint(5, 11),), (0, 0, w, h))
            x, y = rng.randint(0, 1400) - w // 2, rng.randint(0, 300) - h // 2
            for wrap in (0, -1400, 1400):
                sf.blit(blob, (x + wrap, y))
        for _ in range(420):
            c = rng.randint(110, 255)
            pygame.draw.rect(sf, (c, c, min(255, c + 20), 255), (rng.randrange(1400), rng.randrange(330), 1, 1))
        for _ in range(26):                                             # a few big stars with little rays
            x, y, c = rng.randrange(8, 1392), rng.randrange(8, 300), rng.choice([(255, 255, 255), (190, 220, 255), (255, 230, 190)])
            pygame.draw.line(sf, c + (150,), (x - 4, y), (x + 4, y), 1)
            pygame.draw.line(sf, c + (150,), (x, y - 4), (x, y + 4), 1)
            pygame.draw.circle(sf, c + (255,), (x, y), 1)
        return sf
    return cached(("nebula", th["name"]), build)


def sun_rays(th):
    """Soft beams of light fanning out from the sun (added on top of the sky)."""
    def build():
        size = 560
        sf = pygame.Surface((size, size))
        rng = random.Random(11)
        c = size // 2
        col = tuple(int(v * 0.05) for v in lighten(th["sun"], 0.3))
        for i in range(22):
            a = i * math.tau / 22 + rng.uniform(-0.08, 0.08)
            spread, length = rng.uniform(0.03, 0.07), rng.uniform(170, 270)
            ray = pygame.Surface((size, size))
            pygame.draw.polygon(ray, col, [(c, c), (c + math.cos(a - spread) * length, c + math.sin(a - spread) * length),
                                           (c + math.cos(a + spread) * length, c + math.sin(a + spread) * length)])
            sf.blit(ray, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        soft = pygame.transform.smoothscale(sf, (size // 8, size // 8))            # (blurred, so the beams have soft edges)
        return pygame.transform.smoothscale(soft, (size, size))
    return cached(("rays", th["name"]), build)


def mountain_layer(th):
    """Far-off mountains (or crater walls, in space) behind the city: they hardly move, which makes the world look deep."""
    def build():
        width, height = 2000, 210
        sf = pygame.Surface((width, height), pygame.SRCALPHA)
        rng = random.Random(len(th["name"]) * 71)
        col = mix_color(th["sky"][2], th["ruin_far"], 0.38)
        pts, x = [(0, height)], 0
        y = rng.randint(60, 130)
        first_y = y
        while x < width:
            pts.append((x, y))
            x += rng.randint(40, 110)
            y = int(clamp(y + rng.randint(-55, 55), 20, 160))
        pts += [(width, first_y), (width, height)]
        pygame.draw.polygon(sf, col + (255,), pts)
        for (x0, y0), (x1, y1) in zip(pts[1:-2], pts[2:-1]):          # light on the slopes that face the sun
            if y1 < y0:
                pygame.draw.polygon(sf, lighten(col, 0.12) + (255,), [(x0, y0), (x1, y1), (x1, min(height, y1 + 60)), (x0, min(height, y0 + 30))])
        return sf
    return cached(("mountains", th["name"]), build)


def planet_surface(kind):
    """DEEP SPACE: the Earth hanging in the sky, and a small ringed planet."""
    def build():
        if kind == "earth":
            r = 92
            sf = pygame.Surface((r * 2 + 8, r * 2 + 8), pygame.SRCALPHA)
            c = r + 4
            pygame.draw.circle(sf, (120, 180, 255, 70), (c, c), r + 4)                 # the thin glow of its air
            pygame.draw.circle(sf, (28, 80, 170, 255), (c, c), r)
            rng = random.Random(4)
            for _ in range(15):                                                         # land
                a, d = rng.uniform(0, math.tau), rng.uniform(0, r * 0.62)
                w, h = rng.randint(20, 56), rng.randint(14, 34)
                pygame.draw.ellipse(sf, rng.choice([(52, 140, 76, 255), (70, 150, 80, 255), (150, 136, 90, 255)]), (c + math.cos(a) * d - w // 2, c + math.sin(a) * d - h // 2, w, h))
            for _ in range(12):                                                         # swirls of cloud
                a, d = rng.uniform(0, math.tau), rng.uniform(0, r * 0.7)
                w, h = rng.randint(30, 70), rng.randint(5, 11)
                pygame.draw.ellipse(sf, (240, 246, 255, 150), (c + math.cos(a) * d - w // 2, c + math.sin(a) * d - h // 2, w, h))
            shade = pygame.Surface(sf.get_size(), pygame.SRCALPHA)                      # its night side
            pygame.draw.circle(shade, (0, 0, 10, 215), (c, c), r + 1)
            pygame.draw.circle(shade, (0, 0, 0, 0), (c - 34, c - 26), r + 6)
            sf.blit(shade, (0, 0))
            return sf
        sf = pygame.Surface((150, 80), pygame.SRCALPHA)                                 # the ringed planet
        pygame.draw.ellipse(sf, (200, 170, 120, 150), (4, 28, 142, 24), 4)
        pygame.draw.circle(sf, (214, 160, 100, 255), (75, 40), 24)
        pygame.draw.ellipse(sf, (236, 196, 140, 255), (55, 30, 40, 8))
        pygame.draw.ellipse(sf, (180, 124, 80, 255), (56, 44, 38, 7))
        pygame.draw.arc(sf, (226, 200, 150, 235), (4, 28, 142, 24), math.pi, math.tau, 4)       # the front half of its ring
        return sf
    return cached(("planet", kind), build)


def foreground_strip(th):
    """Dark rubble and broken pipes along the very bottom of the screen, CLOSER than the action: they slide past faster."""
    def build():
        width, height = 1500, 60
        sf = pygame.Surface((width, height), pygame.SRCALPHA)
        rng = random.Random(len(th["name"]) * 97)
        col = darken(th["ground"], 0.82) + (238,)
        rim = mix_color(darken(th["ground"], 0.6), th["glow"], 0.25) + (238,)
        x = 0
        while x < width - 150:
            kind = rng.choice(["mound", "mound", "pipe", "rebar", "gap", "gap"])
            if kind == "mound":
                w, h = rng.randint(70, 170), rng.randint(12, 30)
                pts = [(x, height)] + [(x + w * i // 6, height - int(h * math.sin(math.pi * i / 6)) - rng.randint(0, 8)) for i in range(1, 6)] + [(x + w, height)]
                pygame.draw.polygon(sf, col, pts)
                pygame.draw.lines(sf, rim, False, pts[1:-1], 2)
                x += w
            elif kind == "pipe":
                w, top = rng.randint(90, 180), height - rng.randint(18, 30)
                pygame.draw.rect(sf, col, (x, top, w, 14), border_radius=6)
                pygame.draw.line(sf, rim, (x + 5, top + 1), (x + w - 6, top + 1), 2)
                for jx in (x + 12, x + w - 16):
                    pygame.draw.rect(sf, col, (jx, top - 3, 8, height - top + 3))
                x += w
            elif kind == "rebar":
                for _ in range(rng.randint(2, 4)):
                    bx = x + rng.randint(0, 50)
                    pygame.draw.line(sf, col, (bx, height), (bx + rng.randint(-14, 14), height - rng.randint(22, 52)), 3)
                x += 60
            x += rng.randint(60, 190)
        return sf
    return cached(("foreground", th["name"]), build)


def draw_foreground(surface, cam_x, level):
    if QUALITY == "low":
        return
    strip = foreground_strip(theme_for(level))
    x = -int(cam_x * 1.6) % 1500 - 1500
    while x < SCREEN_WIDTH:
        surface.blit(strip, (x, SCREEN_HEIGHT - 60))
        x += 1500


BLOOM_CUT, BLOOM_GAIN = 172, 125      # BLOOM: only parts brighter than CUT glow; GAIN (0-255) is how strongly


def apply_bloom(surface, bright_scene=False):
    """BLOOM: everything bright (flames, lasers, glowing eyes, explosions) spills a soft halo of light, like through a camera lens."""
    if not LIT_ART or QUALITY == "low":
        return
    small = pygame.transform.smoothscale(surface, (SCREEN_WIDTH // 4, SCREEN_HEIGHT // 4))
    cut, gain = (228, 70) if bright_scene else (BLOOM_CUT, BLOOM_GAIN)        # (a level that is bright all over, like SKY FORTRESS, gets much less)
    small.fill((cut, cut, cut), special_flags=pygame.BLEND_RGB_SUB)
    small.fill((gain, gain, gain), special_flags=pygame.BLEND_RGB_MULT)
    tiny = pygame.transform.smoothscale(small, (SCREEN_WIDTH // 10, SCREEN_HEIGHT // 10))
    surface.blit(pygame.transform.smoothscale(tiny, (SCREEN_WIDTH, SCREEN_HEIGHT)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)


def fog_surface(th, strength):
    def build():
        h = 190
        sf = pygame.Surface((SCREEN_WIDTH, h), pygame.SRCALPHA)
        for y in range(h):
            a = int(255 * strength * (y / h) ** 1.6)
            pygame.draw.line(sf, th["fog"] + (a,), (0, y), (SCREEN_WIDTH, y))
        return sf
    return cached(("fog", th["name"], round(strength, 2)), build)


def far_skyline(th):
    """A wide strip of distant, hazy buildings that repeats as the camera moves."""
    def build():
        width, height = 2400, 280
        sf = pygame.Surface((width, height), pygame.SRCALPHA)
        rng = random.Random(len(th["name"]) * 131)
        col = mix_color(th["sky"][2], th["ruin_far"], 0.72)
        x = 0
        while x < width:
            w = rng.randint(46, 118)
            h = rng.randint(70, 250)
            top = height - h
            pts = [(x, height), (x, top + rng.randint(0, 12))]
            for i in range(1, 4):
                pts.append((x + w * i // 4, top + rng.randint(0, 22)))
            pts += [(x + w, top + rng.randint(0, 12)), (x + w, height)]
            pygame.draw.polygon(sf, col + (255,), pts)
            if rng.random() < 0.45:                                    # an antenna
                ax = x + rng.randint(8, w - 8)
                pygame.draw.line(sf, col + (255,), (ax, top + 6), (ax, top - rng.randint(14, 38)), 2)
            for wy in range(top + 16, height - 10, 18):               # a few tiny lit windows
                for wx in range(x + 8, x + w - 8, 14):
                    if rng.random() < 0.16:
                        pygame.draw.rect(sf, mix_color(col, th["window"], 0.55) + (255,), (wx, wy, 3, 4))
            x += w + rng.randint(-10, 18)
        return sf
    return cached(("far", th["name"]), build)


def ruin_surface(w, h, th, seed):
    """A damaged building with a jagged top and lit / dark windows, drawn once and reused."""
    def build():
        sf = pygame.Surface((w, h + 16), pygame.SRCALPHA)
        rng = random.Random(seed)
        base, rim = th["ruin"], mix_color(th["ruin"], th["glow"], 0.22)
        pts = [(0, h + 16), (0, 16 + rng.randint(0, 8))]
        n = max(3, w // 20)
        for i in range(1, n):
            pts.append((w * i // n, rng.randint(0, 16)))
        pts += [(w, 16 + rng.randint(0, 8)), (w, h + 16)]
        pygame.draw.polygon(sf, base + (255,), pts)
        pygame.draw.line(sf, rim + (255,), (1, 22), (1, h + 16), 2)                  # light catching the edge
        pygame.draw.rect(sf, darken(base, 0.35) + (255,), (w - max(6, w // 6), 24, max(6, w // 6), h - 8))   # shaded side
        for row, wy in enumerate(range(26, h + 4, 22)):
            for wx in range(8, w - 14, 18):
                lit = rng.random() < 0.42
                col = mix_color(th["window"], base, rng.uniform(0.0, 0.35)) if lit else darken(base, 0.4)
                pygame.draw.rect(sf, col + (255,), (wx, wy, 8, 11))
                if lit:
                    pygame.draw.rect(sf, lighten(col, 0.4) + (255,), (wx + 1, wy + 1, 6, 3))
            if row % 3 == 2:
                pygame.draw.line(sf, darken(base, 0.45) + (255,), (0, wy + 15), (w, wy + 15), 2)   # a floor ledge
        return sf
    return cached(("ruin", th["name"], w, h, seed), build)


GROUND_TILE_W = 160


def ground_tile(th):
    def build():
        h = SCREEN_HEIGHT - GROUND_Y
        sf = pygame.Surface((GROUND_TILE_W, h))
        stops = [(0.0, th["ground_top"]), (0.12, th["ground"]), (1.0, darken(th["ground"], 0.5))]
        for y in range(h):
            t = y / max(1, h - 1)
            col = stops[-1][1]
            for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
                if t <= p1:
                    col = mix_color(c0, c1, clamp((t - p0) / max(1e-6, p1 - p0), 0, 1))
                    break
            pygame.draw.line(sf, col, (0, y), (GROUND_TILE_W, y))
        rng = random.Random(len(th["name"]) * 17)
        for _ in range(70):                                                         # speckles
            c = darken(th["ground"], 0.3) if rng.random() < 0.5 else lighten(th["ground"], 0.18)
            pygame.draw.rect(sf, c, (rng.randint(0, GROUND_TILE_W - 3), rng.randint(6, h - 3), rng.randint(1, 3), rng.randint(1, 2)))
        for _ in range(5):                                                          # cracks
            cx, cy = rng.randint(10, GROUND_TILE_W - 30), rng.randint(14, h - 14)
            pygame.draw.line(sf, darken(th["ground"], 0.55), (cx, cy), (cx + rng.randint(10, 22), cy + rng.randint(-4, 8)), 2)
        pygame.draw.line(sf, lighten(th["ground_top"], 0.3), (0, 0), (GROUND_TILE_W, 0), 2)      # lit top edge
        pygame.draw.line(sf, darken(th["ground"], 0.45), (0, 4), (GROUND_TILE_W, 4), 2)         # shadow just below it
        return sf
    return cached(("ground", th["name"]), build)


def _flash_surface(w, h, level):
    sf = pygame.Surface((w, h))
    pygame.draw.rect(sf, (level, level, level), (0, 0, w, h), border_radius=8)
    return sf


def draw_ground_fire(surface, sx, sy, ticks, th=None):
    th = th or THEMES[0]
    c1, c2, c3 = th["fire"]
    pulse = 0.78 + 0.22 * math.sin(ticks / 130 + sx * 0.7)
    draw_glow(surface, sx, sy - 20, 76, th["glow"], 0.7 * pulse)            # the light the fire throws
    for i, (w, hgt, col) in enumerate(((28, 36, c1), (19, 28, c2), (10, 18, c3))):
        sway = math.sin(ticks / 110 + sx * 0.3 + i) * (3 - i)
        h = hgt + int(math.sin(ticks / 90 + sx + i * 2) * 4)
        pts = [(sx - w // 2, sy), (sx - w // 4 + sway * 0.5, sy - h * 0.55), (sx + sway, sy - h),
               (sx + w // 4 + sway * 0.5, sy - h * 0.55), (sx + w // 2, sy)]
        pygame.draw.polygon(surface, col, pts)


def draw_background(surface, cam_x, level, arena=False):
    th = theme_for(level)
    ticks = pygame.time.get_ticks()
    surface.blit(sky_surface(th), (0, 0))

    space, fancy = th.get("space", False), QUALITY != "low"
    if th["stars"]:
        if fancy:                                                                  # gas clouds and hundreds of faint stars, far behind everything
            neb = nebula_layer(th)
            nx = -int(cam_x * 0.015) % 1400 - 1400
            while nx < SCREEN_WIDTH:
                surface.blit(neb, (nx, 0))
                nx += 1400
        for (x, y, size, ph) in star_field():
            tw = 0.55 + 0.45 * math.sin(ticks / 400 + ph)
            c = int(120 + 135 * tw)
            pygame.draw.rect(surface, (c, c, min(255, c + 10)), ((x - cam_x * 0.02) % SCREEN_WIDTH, y, size, size))

    sx_frac, sy_frac = th["sun_pos"]                                              # the sun / moon / glowing core
    sunx, suny = int(SCREEN_WIDTH * sx_frac - cam_x * 0.04), int(GROUND_Y * sy_frac)
    if space:                                                                      # DEEP SPACE: the Earth, and a ringed planet further off
        draw_glow(surface, sunx, suny, 190, (70, 120, 230), 0.4)
        earth = planet_surface("earth")
        surface.blit(earth, (sunx - earth.get_width() // 2, suny - earth.get_height() // 2))
        surface.blit(planet_surface("ringed"), (int(SCREEN_WIDTH * 0.78 - cam_x * 0.025) % (SCREEN_WIDTH + 200) - 100, 70))
    else:
        draw_glow(surface, sunx, suny, 150, th["sun"], 0.5)
        if fancy and not th["stars"]:                                              # beams of sunlight
            rays = sun_rays(th)
            surface.blit(rays, (sunx - rays.get_width() // 2, suny - rays.get_height() // 2), special_flags=pygame.BLEND_RGB_ADD)
        pygame.draw.circle(surface, lighten(th["sun"], 0.35), (sunx, suny), 34)
        pygame.draw.circle(surface, lighten(th["sun"], 0.7), (sunx - 6, suny - 6), 18)
        if th["stars"]:                                                            # a moon: a few grey craters on it
            for cx_, cy_, cr in ((8, 6, 6), (-12, 10, 4), (4, -14, 3), (-6, -6, 5)):
                pygame.draw.circle(surface, mix_color(th["sun"], (90, 100, 130), 0.35), (sunx + cx_, suny + cy_), cr)

    if fancy and not th["stars"]:                                                  # drifting clouds
        clouds = cloud_layer(th)
        cx_ = -int(cam_x * 0.05 + ticks * 0.006) % 1800 - 1800
        while cx_ < SCREEN_WIDTH:
            surface.blit(clouds, (cx_, 30))
            cx_ += 1800
    if fancy:                                                                      # mountains, a long way off
        mts = mountain_layer(th)
        mx_ = -int(cam_x * 0.06) % 2000 - 2000
        while mx_ < SCREEN_WIDTH:
            surface.blit(mts, (mx_, GROUND_Y - mts.get_height() + 4))
            mx_ += 2000

    far = far_skyline(th)                                                          # distant buildings, barely move
    fx = -int(cam_x * 0.12) % 2400 - 2400
    while fx < SCREEN_WIDTH:
        surface.blit(far, (fx, GROUND_Y - far.get_height() + 6))
        fx += 2400
    surface.blit(fog_surface(th, 0.3 if space else 0.55), (0, GROUND_Y - 190))

    parallax = cam_x * 0.3                                                         # nearer ruins move more
    for ruin in level["ruins"]:
        rx = ruin["x"] - parallax
        if -150 < rx < SCREEN_WIDTH + 150:
            surface.blit(ruin_surface(ruin["w"], ruin["h"], th, ruin["x"]), (int(rx), GROUND_Y - ruin["h"] - 16))
    if QUALITY != "low":
        surface.blit(fog_surface(th, 0.35), (0, GROUND_Y - 190))

    for fx_ in level["fire_spots"]:                                                # warm light on the ruins
        gx = fx_ - cam_x
        if -90 < gx < SCREEN_WIDTH + 90:
            draw_glow(surface, gx, GROUND_Y - 60, 110, th["glow"], 0.35 + 0.1 * math.sin(ticks / 150 + fx_))

    tile = ground_tile(th)
    gx0 = -int(cam_x) % GROUND_TILE_W - GROUND_TILE_W
    while gx0 < SCREEN_WIDTH:
        surface.blit(tile, (gx0, GROUND_Y))
        gx0 += GROUND_TILE_W
    first = int(cam_x // 56) * 56                                                  # a few rocks along the ground line
    for wx in range(first, first + SCREEN_WIDTH + 112, 56):
        r = (wx * 7919) % 100
        if r < 55:
            rw, rh = 8 + r % 14, 4 + r % 7
            pygame.draw.polygon(surface, darken(th["ground"], 0.25),
                                [(wx - cam_x - rw, GROUND_Y + 1), (wx - cam_x - rw // 3, GROUND_Y - rh), (wx - cam_x + rw // 2, GROUND_Y - rh + 2), (wx - cam_x + rw, GROUND_Y + 1)])

    for fx_ in level["fire_spots"]:
        gx = fx_ - cam_x
        if -50 < gx < SCREEN_WIDTH + 50:
            draw_ground_fire(surface, int(gx), GROUND_Y, ticks, th)

    if arena:                                                                      # the boss arena: a red tint and glowing force walls
        tint = cached(("arena_tint", th["name"]), lambda: _flat_surface((th["glow"][0] // 5, 10, th["glow"][2] // 6), 46))
        surface.blit(tint, (0, 0))
        for wall_x in (level["arena_left"] - cam_x, level["width"] - cam_x):
            if -40 < wall_x < SCREEN_WIDTH + 40:
                flick = 0.75 + 0.25 * math.sin(ticks / 90 + wall_x)
                beam = cached(("beam", th["name"], round(flick, 1)), lambda: _beam_surface(th["glow"], flick))
                surface.blit(beam, (int(wall_x - beam.get_width() // 2), 0), special_flags=pygame.BLEND_RGBA_ADD)
                pygame.draw.rect(surface, (20, 12, 28), (int(wall_x) - 3, 0, 6, SCREEN_HEIGHT))


def _flat_surface(color, alpha):
    sf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
    sf.fill(color + (alpha,))
    return sf


def _beam_surface(color, strength):
    sf = pygame.Surface((56, SCREEN_HEIGHT))
    for dx in range(56):
        k = max(0.0, 1 - abs(dx - 28) / 28.0) ** 2 * strength
        pygame.draw.line(sf, tuple(int(c * k) for c in color), (dx, 0), (dx, SCREEN_HEIGHT))
    return sf


def platform_surface(w, h, th):
    def build():
        sf = pygame.Surface((w, h + 6), pygame.SRCALPHA)
        steel = mix_color((100, 106, 120), th["ground_top"], 0.3)
        for y in range(h):
            t = y / max(1, h - 1)
            pygame.draw.line(sf, mix_color(lighten(steel, 0.18), darken(steel, 0.45), t) + (255,), (3, y), (w - 4, y))
        pygame.draw.rect(sf, darken(steel, 0.6) + (255,), (0, 0, w, h), 2, border_radius=4)
        pygame.draw.line(sf, lighten(steel, 0.5) + (255,), (4, 1), (w - 5, 1), 2)                        # top highlight
        for rx in range(10, w - 6, 26):                                                                  # rivets
            pygame.draw.circle(sf, darken(steel, 0.5) + (255,), (rx, h // 2 + 1), 3)
            pygame.draw.circle(sf, lighten(steel, 0.35) + (255,), (rx - 1, h // 2), 1)
        for dx in range(6, w - 10, 14):                                                                  # hazard stripes along the underside
            pygame.draw.polygon(sf, mix_color(th["glow"], steel, 0.35) + (255,),
                                [(dx, h - 1), (dx + 6, h - 1), (dx + 10, h - 5), (dx + 4, h - 5)])
        return sf
    return cached(("plat", th["name"], w, h), build)


def draw_platforms(surface, cam_x, level):
    th = theme_for(level)
    for plat in level["platforms"]:
        px = plat.x - cam_x
        if px < -plat.width or px > SCREEN_WIDTH:
            continue
        depth = GROUND_Y - plat.y
        alpha = int(clamp(115 - depth // 4, 28, 110))
        sh = shadow_surface(int(plat.width * 0.9) // 2 * 2, alpha)
        surface.blit(sh, (int(px + plat.width * 0.05), GROUND_Y - sh.get_height() // 2 - 1))              # its shadow on the ground
        surface.blit(platform_surface(plat.width, plat.height, th), (int(px), plat.y))


def vignette_surface(color=(0, 0, 0)):
    def build():
        sf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
        rings = 40
        for i in range(rings):
            a = int(118 * (1 - i / rings) ** 2.3)
            pygame.draw.rect(sf, color + (a,), (i, i, SCREEN_WIDTH - 2 * i, SCREEN_HEIGHT - 2 * i), 1)
        return sf
    return cached(("vignette", color), build)


def draw_world_overlay(surface):
    """Finishing touches on top of the world: darker corners, the red flash when you're hit, a low-health warning."""
    if QUALITY != "low":
        surface.blit(vignette_surface(), (0, 0))
    if bomb_flash > 0:                                                    # a SUPER BOMB just went off
        white = cached(("bombflash",), lambda: _solid((255, 250, 235)))
        white.set_alpha(int(min(230, bomb_flash * 12)))
        surface.blit(white, (0, 0))
    if hurt_flash > 0:
        red = cached(("hurt",), lambda: _solid((200, 20, 20)))
        red.set_alpha(int(min(120, hurt_flash * 9)))
        surface.blit(red, (0, 0))
    lowest = min((p.hp for p in players if p.state == "normal"), default=100)
    if lowest <= 30:
        warn = vignette_surface((190, 0, 0))
        warn.set_alpha(int(90 + 90 * math.sin(pygame.time.get_ticks() / 180)))
        surface.blit(warn, (0, 0))


def _solid(color):
    sf = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
    sf.fill(color)
    return sf


# ---------------------------------------------------------------------------
# HUD (the heads-up display)
# ---------------------------------------------------------------------------
def hp_color(frac):
    if frac > 0.6:
        return mix_color((236, 200, 60), (70, 205, 95), (frac - 0.6) / 0.4)      # yellow -> green
    return mix_color((222, 62, 62), (236, 200, 60), clamp(frac / 0.6, 0, 1))      # red -> yellow


def draw_bar(surface, x, y, w, h, frac, color, ticks=0, back=(16, 18, 26)):
    """A glossy bar: dark slot, coloured fill with a highlight, optional tick marks, thin frame."""
    frac = clamp(frac, 0, 1)
    rad = max(2, h // 2)
    pygame.draw.rect(surface, back, (x, y, w, h), border_radius=rad)
    fw = int(w * frac)
    if fw > 1:
        pygame.draw.rect(surface, color, (x, y, fw, h), border_radius=rad)
        pygame.draw.rect(surface, lighten(color, 0.4), (x + 2, y + 1, max(1, fw - 4), max(1, h // 3)), border_radius=rad)
    for i in range(1, ticks):
        tx = x + w * i // ticks
        pygame.draw.line(surface, (10, 12, 18), (tx, y + 1), (tx, y + h - 2), 1)
    pygame.draw.rect(surface, (190, 200, 222), (x, y, w, h), 1, border_radius=rad)


def draw_life_icon(surface, x, y, color):
    pygame.draw.rect(surface, (78, 82, 90), (x, y, 14, 15), border_radius=6)
    pygame.draw.rect(surface, (26, 28, 34), (x, y, 14, 15), 1, border_radius=6)
    pygame.draw.rect(surface, tuple(min(255, c + 60) for c in color), (x + 3, y + 5, 8, 3), border_radius=1)


def draw_weapon_icon(surface, kind, cx, cy):
    if kind == "pistol":
        pygame.draw.rect(surface, (150, 150, 158), (cx - 12, cy - 4, 20, 7), border_radius=2)
        pygame.draw.rect(surface, (110, 112, 120), (cx - 4, cy + 2, 7, 10), border_radius=2)
        pygame.draw.rect(surface, YELLOW, (cx + 6, cy - 3, 5, 5))
        return
    icon = Pickup(0, 0, kind)
    icon.bob = 0
    icon.x, icon.y = cx, cy
    icon.draw(surface, 0)


def draw_player_panel(surface, p, label, x0, y0, show_lives=True, lives_label=None):
    """One player's panel: name badge, lives, health bar, weapon and jetpack."""
    draw_panel(surface, (x0, y0, 268, 100))
    pygame.draw.circle(surface, darken(p.color, 0.35), (x0 + 23, y0 + 23), 13)
    pygame.draw.circle(surface, p.color, (x0 + 23, y0 + 23), 11)
    pygame.draw.circle(surface, lighten(p.color, 0.5), (x0 + 20, y0 + 19), 4)
    draw_text(surface, label, font_hud, WHITE, (x0 + 23, y0 + 14), center=True, shadow=False, outline=True)
    if GAME_MODE == "vs":                                   # VS has no lives: show the fighter's kills and deaths instead
        draw_text(surface, f"KILLS {p.kills}    DEATHS {p.deaths}", font_tiny, (255, 226, 130), (x0 + 46, y0 + 17))
    elif show_lives:
        lx = x0 + 46
        if lives_label:
            lx += draw_text(surface, lives_label, font_tiny, (200, 210, 230), (lx, y0 + 17)) + 6
        if p.lives <= 6:
            for i in range(p.lives):
                draw_life_icon(surface, lx + i * 18, y0 + 14, p.color)
        else:
            draw_life_icon(surface, lx, y0 + 14, p.color)
            draw_text(surface, f"x{p.lives}", font_hud, WHITE, (lx + 20, y0 + 13))
    frac = p.hp / max_hp()
    draw_bar(surface, x0 + 14, y0 + 42, 240, 16, frac, hp_color(frac), ticks=10)
    draw_text(surface, str(max(0, int(p.hp))), font_tiny, WHITE, (x0 + 134, y0 + 43), center=True, shadow=False, outline=True)
    draw_weapon_icon(surface, p.weapon, x0 + 38, y0 + 78)
    draw_text(surface, f"{VEHICLES[vkind(p)]['hud']}  {int(100 * clamp(p.mech['hp'] / vehicle_max_hp(vkind(p)), 0, 1))}%" if p.mech else p.weapon_label(), font_hud, (255, 200, 110) if p.mech else (226, 232, 246), (x0 + 66, y0 + 63))
    draw_ability_badge(surface, p, x0 + 241, y0 + 22)
    chips = [(MOD_INFO[m]["chip"], MOD_INFO[m]["color"]) for m in p.mods]
    if drone_level(p) > 0:
        chips.insert(0, (f"D{drone_level(p)}", DRONE_COLOR))
    combo = mod_combo(p)
    for i, (txt, col) in enumerate(chips[:3]):                         # little tags: the drone's level, then your weapon mods
        cx0 = x0 + 190 + i * 25
        pygame.draw.rect(surface, darken(col, 0.6), (cx0, y0 + 63, 23, 15), border_radius=4)
        is_mod = i >= len(chips) - len(p.mods)
        pygame.draw.rect(surface, COMBO_COLOR if (combo and is_mod) else col, (cx0, y0 + 63, 23, 15), 2 if (combo and is_mod) else 1, border_radius=4)
        draw_text(surface, txt, font_tiny, WHITE, (cx0 + 11, y0 + 63), center=True, shadow=False)
    draw_text(surface, CLASSES[p.cls]["name"], font_tiny, lighten(CLASSES[p.cls]["color"], 0.3), (x0 + 14, y0 + 101), outline=True)
    if combo:                                                          # the combo's name, where the drone gun line would go
        draw_text(surface, combo, font_tiny, COMBO_COLOR, (x0 + 112, y0 + 101), outline=True)
    elif p.drone_weapon in DRONE_WEAPONS and drone_level(p) > 0:
        draw_text(surface, "DRONE: " + p.drone_weapon.upper(), font_tiny, DRONE_COLOR, (x0 + 112, y0 + 101), outline=True)
    if p.has_jetpack:
        locked = p.jetpack_lock > 0
        draw_bar(surface, x0 + 66, y0 + 86, 128, 8, p.jetpack_fuel / jetpack_max_fuel(),
                 (120, 120, 132) if locked else (110, 200, 255))
        draw_text(surface, "EMP!" if locked else "FLIGHT" if p.jet_flight else "JETPACK", font_tiny, RED if locked else (160, 216, 255), (x0 + 202, y0 + 82))
    if p.gun_jam > 0:
        draw_text(surface, "GUN JAMMED!", font_tiny, RED, (x0 + 202, y0 + 68), outline=True)
    if p.super_bombs > 0:
        draw_text(surface, f"BOMB x{p.super_bombs}", font_tiny, PICKUP_COLORS["superbomb"], (x0 + 202, y0 + 96), outline=True)


def draw_mini_hud(surface, player, index, show_lives=False):
    """A smaller panel for the 3rd / 4th fighter, in the bottom corners: health, gun, ability, drone and (in 3 / 4 PLAYER) lives."""
    w, h = 190, 62
    left_side = (index % 2 == 0)
    x0 = 12 if left_side else SCREEN_WIDTH - w - 12
    y0 = SCREEN_HEIGHT - h - 10
    draw_panel(surface, (x0, y0, w, h), radius=8)
    pygame.draw.circle(surface, darken(player.color, 0.35), (x0 + 19, y0 + 20), 11)
    pygame.draw.circle(surface, player.color, (x0 + 19, y0 + 20), 9)
    draw_text(surface, str(index + 1), font_hud, WHITE, (x0 + 19, y0 + 11), center=True, shadow=False, outline=True)
    frac = player.hp / max_hp()
    draw_bar(surface, x0 + 38, y0 + 10, 138, 12, frac, hp_color(frac), ticks=10)
    draw_text(surface, player.weapon_label(), font_tiny, (226, 232, 246), (x0 + 38, y0 + 29))
    draw_ability_badge(surface, player, x0 + w - 22, y0 + 42, 10)
    if drone_level(player) > 0:
        draw_text(surface, "D%d" % drone_level(player), font_tiny, DRONE_COLOR, (x0 + 118, y0 + 29))
    if GAME_MODE == "vs":
        draw_text(surface, f"K {player.kills}  D {player.deaths}", font_tiny, (255, 226, 130), (x0 + 38, y0 + 44))
    elif show_lives:
        for i in range(min(player.lives, 6)):
            pygame.draw.circle(surface, player.color, (x0 + 42 + i * 11, y0 + 50), 4)
            pygame.draw.circle(surface, WHITE, (x0 + 42 + i * 11, y0 + 50), 4, 1)


def draw_surprise_banner(surface, y0=86):
    """The current surprise: its name (with a countdown if it wears off) plus a big announcement when it starts."""
    if surprise["name"] is not None:
        draw_text(surface, surprise["title"], font_hud, WHITE, (SCREEN_WIDTH // 2, y0), center=True, outline=True)
        if surprise["sticky"]:                    # sticks around: no countdown, just a reminder
            draw_text(surface, "until the next surprise", font_tiny, (240, 160, 222), (SCREEN_WIDTH // 2, y0 + 21), center=True)
        else:                                     # timed (Star Power): a countdown bar
            frac = clamp(surprise["timer"] / surprise["total"], 0, 1)
            draw_bar(surface, SCREEN_WIDTH // 2 - 90, y0 + 24, 180, 8, frac, (230, 90, 190))
    if surprise["banner"] > 0 and surprise["title"]:
        pulse = 1.0 + 0.05 * math.sin(surprise["banner"] * 0.5)
        draw_glow(surface, SCREEN_WIDTH // 2, 228, 200, (230, 90, 190), 0.3)
        draw_text(surface, surprise["title"], font_big, YELLOW if (surprise["banner"] // 6) % 2 else WHITE,
                  (SCREEN_WIDTH // 2, 200), center=True, outline=True)
        draw_text(surface, surprise["text"], font_med, WHITE, (SCREEN_WIDTH // 2, 258), center=True, outline=True)


def draw_perf_overlay(surface):
    """F3: how fast the game is running, and what is making it slow."""
    clk = clock.get_fps() if hasattr(clock, "get_fps") else 0.0
    col = (110, 235, 130) if clk >= 55 else (240, 210, 90) if clk >= 40 else (240, 90, 80)
    awake = awake_mobile_count()
    alive = sum(1 for e in enemies if e.alive)
    x0, y0 = SCREEN_WIDTH // 2 - 235, SCREEN_HEIGHT - 58
    draw_panel(surface, (x0, y0, 470, 48), fill=(6, 8, 18, 200), radius=8)
    draw_text(surface, f"FPS {clk:4.0f}", font_hud, col, (x0 + 12, y0 + 5))
    draw_text(surface, f"update {perf_update_ms:4.1f} ms   draw {perf_draw_ms:4.1f} ms   (60 FPS = 16.7 ms)", font_tiny, (210, 218, 235), (x0 + 108, y0 + 8))
    draw_text(surface, f"enemies {awake} chasing / {alive} alive   particles {len(particles)}   graphics {QUALITY.upper()}", font_tiny, (170, 180, 205), (x0 + 12, y0 + 28))


def draw_notice(surface):
    if notice_timer > 0:
        w = max(240, font_small.render(notice_text, True, WHITE).get_width() + 40)
        draw_panel(surface, (SCREEN_WIDTH // 2 - w // 2, SCREEN_HEIGHT - 116, w, 36), fill=(6, 8, 18, 210), border=(240, 200, 110, 255), radius=10)
        draw_text(surface, notice_text, font_small, WHITE, (SCREEN_WIDTH // 2, SCREEN_HEIGHT - 107), center=True)


def draw_hud(surface, players, level, cheat_timer):
    th = theme_for(level)
    p1 = players[0]
    if MIRROR_MODE:
        draw_player_panel(surface, p1, "1", 12, 10, True, "SHARED")
    else:
        draw_player_panel(surface, p1, "1", 12, 10)
    if len(players) > 1:
        draw_player_panel(surface, players[1], "2", SCREEN_WIDTH - 12 - 268, 10, show_lives=not MIRROR_MODE)
    if len(players) > 2:
        draw_mini_hud(surface, players[2], 2, show_lives=not MIRROR_MODE)
    if len(players) > 3:
        draw_mini_hud(surface, players[3], 3, show_lives=not MIRROR_MODE)
    perk_bits = perk_summary()
    if perk_bits:                                    # the perks you've won, as a small list under your panel
        draw_text(surface, "PERKS", font_tiny, (255, 210, 110), (14, 122), outline=True)
        for i, bit in enumerate(perk_bits):
            draw_text(surface, bit, font_tiny, (255, 240, 190), (14, 136 + i * 14), outline=True)

    # top centre: which level you're on
    draw_panel(surface, (SCREEN_WIDTH // 2 - 125, 8, 250, 46), radius=10)
    title = (f"BOSS RUSH  {level_index + 1} / {LEVEL_COUNT}" if GAME_MODE == "rush" else
             f"ENDLESS  -  WAVE {horde['wave']}" if GAME_MODE == "endless" and horde is not None else
             f"VS  -  FIRST TO {VS_KILL_TARGET}" if GAME_MODE == "vs" else "TRAINING" if special_run == "training" else
             "YOUR LEVEL" if special_run == "custom" else "OMEGA (LEVEL 11)" if special_run == "secret" else f"LEVEL {level_index + 1} / {CAMPAIGN_LEVELS if GAME_MODE == 'campaign' else LEVEL_COUNT}")
    draw_text(surface, title, font_hud, WHITE, (SCREEN_WIDTH // 2, 12), center=True)
    tag = "" if difficulty == "normal" else "   -   " + dcfg()["label"]
    draw_text(surface, th["name"] + tag, font_tiny, lighten(th["glow"], 0.25), (SCREEN_WIDTH // 2, 33), center=True)

    if GAME_MODE == "vs":
        draw_vs_hud(surface)
    else:
        draw_panel(surface, (SCREEN_WIDTH // 2 - 110, 58, 220, 24), radius=8)
        draw_text(surface, f"SCORE  {score:,}", font_hud, (255, 236, 160), (SCREEN_WIDTH // 2, 61), center=True)
        if coins_on():                                                   # the team's coins, next to the score
            draw_panel(surface, (SCREEN_WIDTH // 2 + 116, 58, 86, 24), radius=8)
            pygame.draw.circle(surface, (255, 215, 90), (SCREEN_WIDTH // 2 + 130, 70), 6)
            draw_text(surface, f"{coins:,}", font_hud, (255, 226, 130), (SCREEN_WIDTH // 2 + 142, 61))
    mods = CRAZY_MODE or FLOAT_MODE
    extra = (28 if mods else 0) + (46 if (surprise["name"] is not None and GAME_MODE != "vs") else 0)       # room for the CRAZY / FLOAT labels and the surprise's name
    hy = (50 if GAME_MODE == "endless" else 0) + extra                    # (ENDLESS has the base's health bar under the score)
    if GAME_MODE == "endless":
        draw_horde_hud(surface)
    if GAME_MODE == "rush" and not (combo_count >= 2 and combo_timer > 0):
        draw_text(surface, f"TIME  {fmt_time(run_frames)}", font_tiny, (255, 190, 150), (SCREEN_WIDTH // 2, 86 + hy), center=True, outline=True)
    if combo_count >= 2 and combo_timer > 0:                           # a running combo: its size, a bar that runs down, and the multiplier
        mult = min(COMBO_MAX, 1.0 + 0.1 * (combo_count - 1))
        draw_text(surface, f"COMBO x{combo_count}   ({mult:.1f}x points)", font_tiny, (255, 190, 90), (SCREEN_WIDTH // 2, 86 + hy), center=True, outline=True)
        draw_bar(surface, SCREEN_WIDTH // 2 - 60, 100 + hy, 120, 5, combo_timer / COMBO_WINDOW, (255, 170, 60))
    mb = next((e for e in enemies if e.miniboss and e.alive and e.awake), None)
    if mb is not None and not (boss is not None and boss.alive):      # a mini-boss that's awake gets its own bar at the top
        bw, bx, by = 340, SCREEN_WIDTH // 2 - 170, 110 + hy
        draw_panel(surface, (bx - 6, by, bw + 12, 40), fill=(26, 10, 8, 195), border=(255, 150, 90, 255), radius=8)
        draw_text(surface, "MINI-BOSS:  " + mb.name, font_tiny, (255, 214, 140), (SCREEN_WIDTH // 2, by + 4), center=True, outline=True)
        draw_bar(surface, bx, by + 22, bw, 11, clamp(mb.hp / mb.max_hp, 0, 1), (255, 120, 60), ticks=10)
    if boss is not None and boss.alive:                      # the boss bar sits just under the player panels
        by = 122 + extra
        bw = 480
        bx = SCREEN_WIDTH // 2 - bw // 2
        enraged = boss.phase >= 2
        draw_panel(surface, (bx - 8, by, bw + 16, 42), fill=(26, 6, 8, 195), border=(255, 140, 90, 255) if enraged else (200, 80, 70, 255), radius=9)
        tag = "   FINAL STAND!" if boss.phase == 3 else "   ENRAGED!" if boss.phase == 2 else ""
        draw_text(surface, boss_label(boss.boss_type) + tag, font_hud, (255, 120, 90) if boss.phase == 3 else (255, 214, 160) if enraged else WHITE, (bx + 2, by + 3))
        draw_bar(surface, bx, by + 24, bw, 12, boss.hp / boss.max_hp, (255, 60, 40) if boss.phase == 3 else (236, 90, 60) if enraged else (210, 56, 56), ticks=20)
        for frac in (0.5, 0.25):                                                       # marks where it will enrage / make its final stand
            pygame.draw.line(surface, (255, 235, 200), (bx + int(bw * frac), by + 22), (bx + int(bw * frac), by + 38), 2)
    y = 86 + (50 if GAME_MODE == "endless" else 74 if GAME_MODE == "vs" else 0)       # the labels for CRAZY / FLOAT (side by side) and the surprise's name, under everything else
    if mods:
        blink = (pygame.time.get_ticks() // 300) % 2
        labels = ([("CRAZY MODE", (110, 24, 96, 205), (255, 130, 225, 255) if blink else (255, 220, 120, 255), (255, 170, 240) if blink else YELLOW)] if CRAZY_MODE else []) + \
                 ([("FLOAT MODE", (16, 56, 112, 205), (130, 215, 255, 255), (190, 235, 255))] if FLOAT_MODE else [])
        for i, (text, fill, border, color) in enumerate(labels):
            cx = SCREEN_WIDTH // 2 + (0 if len(labels) == 1 else (-70 if i == 0 else 70))
            draw_panel(surface, (cx - 66, y, 132, 22), fill=fill, border=border, radius=11)
            draw_text(surface, text, font_hud, color, (cx, y + 1), center=True, shadow=False)
        y += 28
    draw_surprise_banner(surface, y)

    if special_run == "training" and game_state == "playing":
        draw_training(surface)
    if cheat_timer > 0:
        draw_text(surface, "CHEAT ACTIVATED!", font_med, YELLOW if cheat_timer % 10 < 5 else RED, (SCREEN_WIDTH // 2, y + 56), center=True, outline=True)


# ---------------------------------------------------------------------------
# Title screens and menus
# ---------------------------------------------------------------------------
def menu_level(theme_index):
    """A long, made-up level used only as the moving backdrop behind the menus."""
    def build():
        rng = random.Random(theme_index * 77 + 5)
        ruins, x = [], 0
        while x < 14000:
            ruins.append({"x": x + rng.randint(0, 60), "w": rng.randint(70, 130), "h": rng.randint(90, 230)})
            x += rng.randint(170, 300)
        fires = [600 + i * 900 + rng.randint(-100, 100) for i in range(42)]
        return {"index": theme_index, "ruins": ruins, "fire_spots": fires, "width": 10 ** 7, "arena_left": 10 ** 7, "platforms": []}
    return cached(("menulevel", theme_index), build)


def draw_title_scene(surface, theme_index, dim=0):
    """The slowly scrolling warzone behind every menu, with drifting particles."""
    ticks = pygame.time.get_ticks()
    cam = (ticks * 0.03) % 36000
    lvl = menu_level(theme_index)
    draw_background(surface, cam, lvl, False)
    update_ambient(cam, lvl)
    for pt in particles:
        pt.update()
    particles[:] = [pt for pt in particles if pt.life > 0]
    for pt in particles:
        pt.draw(surface, cam)
    surface.blit(vignette_surface(), (0, 0))
    if dim:
        surface.blit(cached(("dim", dim), lambda: _flat_surface((0, 0, 8), dim)), (0, 0))


def draw_title(surface, y=34):
    """ASHES OF THE (small) over IRON MACHINES (big): beveled letters with a hot glow behind them."""
    ticks = pygame.time.get_ticks()
    pulse = 0.8 + 0.2 * math.sin(ticks / 600)
    draw_glow(surface, SCREEN_WIDTH // 2, y + 40, 270, (255, 140, 60), 0.42 * pulse)
    for key, text, font, ty, offsets, tint in (
            ("small", "ASHES OF THE", font_med, y - 12, ((-2, 0), (2, 0), (0, -2), (0, 2), (0, 4)), (255, 214, 170)),
            ("big", "IRON MACHINES", font_title_two, y + 12, ((-3, 0), (3, 0), (0, -3), (0, 3), (-3, 3), (3, 3), (0, 6), (-3, 5), (3, 5)), (255, 238, 205))):
        dark = cached(("title", key, 3), lambda: font.render(text, True, (36, 10, 6)))
        mid = cached(("title", key, 2), lambda: font.render(text, True, (255, 140, 50)))
        light = cached(("title", key, 1), lambda: font.render(text, True, tint))
        x = SCREEN_WIDTH // 2 - light.get_width() // 2
        for ox, oy in offsets:
            surface.blit(dark, (x + ox, ty + oy))
        surface.blit(mid, (x, ty + 3))
        surface.blit(light, (x, ty))


def _button_surface(w, h, color, hover):
    sf = pygame.Surface((w, h), pygame.SRCALPHA)
    base = lighten(color, 0.14) if hover else color
    pygame.draw.rect(sf, darken(base, 0.5) + (255,), (0, 0, w, h), border_radius=12)
    pygame.draw.rect(sf, base + (255,), (2, 2, w - 4, h - 7), border_radius=10)
    pygame.draw.rect(sf, lighten(base, 0.3) + (255,), (6, 5, w - 12, max(4, h // 3)), border_radius=8)
    pygame.draw.rect(sf, lighten(base, 0.65 if hover else 0.45) + (255,), (2, 2, w - 4, h - 7), 1, border_radius=10)
    return sf


def draw_button(surface, rect, color, label, font=None, text_dy=-14):
    """A glossy button that lights up when the mouse is over it, and gets a bright frame when a controller / the arrow keys select it."""
    font = font or font_med
    mx, my = pygame.mouse.get_pos()
    hover = rect.collidepoint(mx, my)
    w, h = rect.width, rect.height
    lift = 2 if hover else 0
    surface.blit(panel_surface(w, h, (0, 0, 0, 110), (0, 0, 0, 0), 12), (rect.x + 2, rect.y + 6))
    if hover:
        draw_glow(surface, rect.centerx, rect.centery, max(w, h) // 2 + 34, color, 0.4)
    surface.blit(cached(("btn", w, h, tuple(color), hover), lambda: _button_surface(w, h, color, hover)), (rect.x, rect.y - lift))
    if ui_focus_visible and ui_focus_pos == (rect.x, rect.y):
        draw_glow(surface, rect.centerx, rect.centery, max(w, h) // 2 + 40, (255, 230, 120), 0.4)
        pygame.draw.rect(surface, (255, 240, 150), (rect.x - 4, rect.y - 4 - lift, w + 8, h + 8), 3, border_radius=14)
    lum = 0.3 * color[0] + 0.59 * color[1] + 0.11 * color[2]
    dark_text = lum > 150
    draw_text(surface, label, font, (20, 22, 30) if dark_text else WHITE, (rect.centerx, rect.centery + text_dy - lift), center=True, shadow=not dark_text)


def draw_hint_blink(surface, text, y):
    k = 0.55 + 0.45 * math.sin(pygame.time.get_ticks() / 380)
    draw_text(surface, text, font_small, mix_color((70, 76, 96), (235, 238, 250), k), (SCREEN_WIDTH // 2, y), center=True)


def draw_story(surface, lines, timer, title, title_color):
    """Story lines that fade in one after another on a dark panel."""
    draw_glow(surface, SCREEN_WIDTH // 2, 100, 230, title_color, 0.22)
    draw_text(surface, title, font_big, title_color, (SCREEN_WIDTH // 2, 76), center=True, outline=True)
    reveal = min(len(lines), timer // 65)
    if reveal > 0:
        draw_panel(surface, (SCREEN_WIDTH // 2 - 340, 200, 680, len(lines) * 34 + 28), fill=(6, 8, 16, 170), radius=12)
    for i in range(reveal):
        age = timer - 65 * (i + 1)
        k = clamp(age / 25.0, 0, 1)
        draw_text(surface, lines[i], font_small, mix_color((28, 32, 48), (228, 232, 246), k), (SCREEN_WIDTH // 2, 216 + i * 34), center=True)
    if timer > 30:
        draw_hint_blink(surface, "Press SPACE to continue", SCREEN_HEIGHT - 50)


# ---------------------------------------------------------------------------
# STORY SCENES: before every CAMPAIGN level, a comic-style panel: where you are, what the machines are up to, and a look at the boss
# waiting at the end. SPACE shows all the words at once; SPACE again starts the level.
# ---------------------------------------------------------------------------
LEVEL_STORY = [
    ["The machine legion has hit the colony of Ember.", "The city is burning and people are still trapped inside.", "Fight through the ruins and smash their commander."],
    ["The legion is racing down the old highway to the next city.", "Catch them before the sun goes down.", "Somebody left a MECH SUIT out here. Borrow it."],
    ["Their factories poured poison into the marsh.", "Stay out of the green pools - they burn.", "Whatever guards this place, it has to go."],
    ["A strange signal is coming from under the ice.", "The ground is slippery, so watch your step.", "Find out what the machines are hiding out here."],
    ["This is the foundry: where Iron Machines are built.", "Belts, furnaces and brand-new robots everywhere.", "Shut it down so they can't make any more."],
    ["The machines have taken the city of lights.", "Laser gates block every street.", "Take the city back, one block at a time."],
    ["A flying fortress guards the way to the core.", "Grab a jetpack and a grappling hook and head up.", "The MECH DRAGON is waiting in the clouds."],
    ["The machines built a base on the moon, out of reach.", "There's almost no gravity up here: you jump HIGH and fall slowly.", "Their MOTHERSHIP is hovering over it. Don't get caught in its beam."],
    ["This is it: the FORTRESS CORE, the brain of every machine.", "Everything they have left is in your way.", "Destroy the core and the legion falls silent."],
    ["The core is dark... but one machine is still moving.", "The TITAN, their biggest war mech, climbs out of the wreckage.", "Get in your mech, Vanguard. Finish this."],
    ["The TITAN is scrap... but deep underground, something wakes up.", "OMEGA: the machine that built ALL the other machines.", "This is the real end. Go down there and shut it off for good."],
]
STORY_ON = os.environ.get("IV_NO_STORY") is None       # (the automatic tests switch the story scenes off)
story = {"timer": 0, "boss": None, "twist": False}

# THE TITAN TWIST: between level 9 and level 10, a FAKE happy ending (fireworks, "you saved everyone!")... then the ground shakes,
# the screen goes dark, and the TITAN climbs out of the wreckage. After that comes level 10's normal story scene.
FAKE_END_LINES = [
    "The fortress core explodes in a ball of fire.",
    "All across the colonies, the machines stop moving.",
    "People climb out of their shelters and cheer. You did it!",
    "The war is over. Everyone is safe at last...",
]
TWIST_SHAKE_AT = 330          # (frames) the ground starts to rumble...
TWIST_RISE_AT = 450           # ...the TITAN bursts out of the ground...
TWIST_RISE_FRAMES = 130       # ...taking this long to climb all the way out...
TWIST_TEXT_AT = 520           # ...and the big red words come up
TWIST_DONE_AT = 620           # (after this, SPACE moves on)
TWIST_TITAN_SCALE = 17       # how big the TITAN is in the cutscene (in tenths: 17 = 1.7 times its normal size)


def show_level_story():
    """Called right after a CAMPAIGN level is set up: show its story scene first."""
    global game_state
    if not STORY_ON or GAME_MODE != "campaign" or DAILY_RUN or special_run is not None or game_state != "playing":
        return
    story["timer"] = 0
    story["boss"] = Boss(0, GROUND_Y, 100, 60, current_level["boss_type"])        # (a model of the boss, just for the picture)
    story["twist"] = level_index == MECH_LEVEL                                      # the last level: the FAKE ending comes first
    if notice_timer > 0:                                    # (a message for the level, like "everyone gets a MECH", waits until the story is over)
        story["notice"] = (notice_text, max(notice_timer, 200))
        show_notice("", 0)
    game_state = "story"


def story_lines():
    return LEVEL_STORY[stage_of(level_index) % len(LEVEL_STORY)]


def story_next():
    """SPACE / click on a story scene: first show all the words, then start the level."""
    global game_state
    if story.get("twist"):
        if story["timer"] < TWIST_SHAKE_AT:
            story["timer"] = TWIST_SHAKE_AT - 1         # (skipping the happy part still shows you the TITAN)
        elif story["timer"] >= TWIST_DONE_AT:
            story["twist"], story["timer"] = False, 0      # on to level 10's own story scene
        return
    all_shown = 40 + 70 * len(story_lines())
    if story["timer"] < all_shown:
        story["timer"] = all_shown
    else:
        game_state = "playing"


def draw_titan_twist(surface):
    """The FAKE ending, then: THE TITAN COMES!!!"""
    story["timer"] += 1
    t = story["timer"]
    if t == 2:
        play_sound("victory", force=False)
    if t < TWIST_SHAKE_AT + 30:                                              # 1) the happy ending (fireworks and all)
        draw_title_scene(surface, 3, 60)
        if random.random() < 0.08:
            col = random.choice([(255, 90, 90), (255, 220, 90), (110, 255, 140), (120, 190, 255), (255, 130, 230)])
            spawn_sparks(random.uniform(60, SCREEN_WIDTH - 60) + (pygame.time.get_ticks() * 0.03) % 36000, random.uniform(60, 280), col, 26, 6, 44, 2, 0.07)
        draw_story(surface, FAKE_END_LINES, min(t, 65 * len(FAKE_END_LINES) + 30), "YOU SAVED THE WORLD!", GREEN)
    shake = 0
    if t >= TWIST_SHAKE_AT:                                                  # 2) ...wait. The ground is shaking.
        if t == TWIST_SHAKE_AT:
            play_sound("boss_warn", force=False)
        if t % 40 == 0 and t < TWIST_RISE_AT:
            play_sound("boss_slam", force=False)
        shake = int(min(10, (t - TWIST_SHAKE_AT) / 10))
        dark = clamp((t - TWIST_SHAKE_AT) / 60.0, 0, 1)
        scene = cached(("twist_scene",), lambda: pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
        th = THEMES[MECH_LEVEL % len(THEMES)]
        scene.blit(sky_surface(th), (0, 0))
        scene.blit(cached(("dim", 150), lambda: _flat_surface((0, 0, 10), 150)), (0, 0))
        b = story.get("boss")
        if b is not None and t >= TWIST_RISE_AT:                            # 3) the TITAN climbs out of the ground
            if t == TWIST_RISE_AT:
                play_sound("boss_roar", force=False)
                play_sound("explosion_big", force=False)
            rise = clamp((t - TWIST_RISE_AT) / TWIST_RISE_FRAMES, 0, 1)
            rise = 1 - (1 - rise) ** 3
            b.anim_phase += 0.05
            b.face_dir = -1
            canvas = cached(("twist_titan",), lambda: pygame.Surface((420, 400), pygame.SRCALPHA))
            canvas.fill((0, 0, 0, 0))
            b.x, b.y = 210, 390
            b.draw(canvas, 0)
            big = pygame.transform.smoothscale(canvas, (420 * TWIST_TITAN_SCALE // 10, 400 * TWIST_TITAN_SCALE // 10))     # (it's HUGE)
            scene.blit(big, (SCREEN_WIDTH // 2 - big.get_width() // 2, int(GROUND_Y + 10 - big.get_height() + (1 - rise) * big.get_height() * 0.8)))
            age = t - TWIST_RISE_AT                                            # rocks flying up out of the hole
            if age < 110:
                for i in range(14):
                    vx, vy = (i - 6.5) * 1.6, -9 - (i * 7 % 5)
                    rx, ry = SCREEN_WIDTH // 2 + vx * age, GROUND_Y + vy * age + 0.25 * age * age
                    if ry < GROUND_Y:
                        pygame.draw.circle(scene, (110, 96, 84), (int(rx), int(ry)), 4 + i % 4)
        pygame.draw.rect(scene, th["ground"], (0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y))
        pygame.draw.rect(scene, th["ground_top"], (0, GROUND_Y, SCREEN_WIDTH, 6))
        for i in range(6):                                                    # cracks in the ground
            cx = SCREEN_WIDTH // 2 + (i - 2.5) * 70
            pygame.draw.line(scene, (20, 16, 14), (cx, GROUND_Y), (cx + (i - 2.5) * 18, GROUND_Y + 40 * dark), 3)
        scene.set_alpha(int(255 * dark))
        surface.blit(scene, (random.randint(-shake, shake), random.randint(-shake, shake)))
        if TWIST_SHAKE_AT + 40 < t < TWIST_RISE_AT:
            draw_text(surface, "...wait.  What's that rumbling?", font_med, (236, 230, 220), (SCREEN_WIDTH // 2, 120), center=True, outline=True)
        if TWIST_RISE_AT <= t < TWIST_RISE_AT + 14:                           # a red flash as it bursts out
            red = cached(("twist_red",), lambda: _solid((220, 30, 20)))
            red.set_alpha(int(180 * (1 - (t - TWIST_RISE_AT) / 14)))
            surface.blit(red, (0, 0))
    if t >= TWIST_TEXT_AT:                                                   # 4) THE TITAN COMES!!!
        k = clamp((t - TWIST_TEXT_AT) / 20.0, 0, 1)
        jitter = random.randint(-2, 2) if t < TWIST_TEXT_AT + 60 else 0
        draw_glow(surface, SCREEN_WIDTH // 2, 92, 260, (255, 40, 30), 0.35 * k)
        draw_text(surface, "THE TITAN COMES!!!", font_title, mix_color((60, 10, 10), (255, 60, 40), k), (SCREEN_WIDTH // 2 + jitter, 60 + jitter), center=True, outline=True)
    if t >= TWIST_DONE_AT:
        draw_hint_blink(surface, "Press SPACE", SCREEN_HEIGHT - 50)


# ---------------------------------------------------------------------------
# BOSS ENTRANCES (CAMPAIGN): when you reach a boss, the action freezes, black movie bars slide in, and the boss makes its own
# big entrance - then its name card. About 4.5 seconds; SPACE / Enter / Esc skips it.
#   BRUTE: charges in and skids to a stop      SNIPER: a red laser finds you, then it fades in      SWARM: hundreds of drones fly together
#   JUGGERNAUT: falls from the sky             SPECTER: flickers from place to place                FORTRESS: rises out of the ground
#   MECH DRAGON: swoops in over the clouds     MOTHERSHIP: comes down out of the sky               TITAN: leaps in and lands on the arena
# ---------------------------------------------------------------------------
BOSS_INTRO_ENTER = 110        # frames the boss takes to make its entrance
BOSS_INTRO_LEN = 270          # the whole cutscene
BOSS_INTRO_BAR = 84           # how tall the black movie bars get
BOSS_CARDS = {
    "brute": ("THE BRUTE", "It doesn't think. It just SMASHES."),
    "sniper": ("THE SNIPER", "Keep moving. It never misses a still target."),
    "swarm": ("THE SWARM", "A thousand little machines. One angry mind."),
    "juggernaut": ("THE JUGGERNAUT", "Armour like a mountain - and it hits like one too."),
    "specter": ("THE SPECTER", "Now you see it... now it's behind you."),
    "fortress": ("THE FORTRESS", "The brain of the whole legion. Shut it down for good."),
    "dragon": ("THE MECH DRAGON", "King of the clouds. Mind the fire."),
    "mothership": ("THE MOTHERSHIP", "Whatever you do, don't get caught in the beam."),
    "titan": ("THE TITAN", "The last machine standing. Finish this, Vanguard."),
    "omega": ("OMEGA", "The machine that built the machines. THIS is the real end."),
    "inferno": ("INFERNO", "A walking furnace. Everything it touches burns."),
    "roadhog": ("ROAD HOG", "Forty tons of armour, and no brakes."),
    "hive": ("THE HIVE QUEEN", "Every wasp in the marsh answers to her."),
    "cryo": ("THE CRYO KING", "Stay out of the beam, or you'll freeze where you stand."),
    "forge": ("THE FORGEMASTER", "It built the legion. Now it wants to build YOU into scrap."),
    "glitch": ("GLITCH", "Which one is real? Shoot fast, and find out."),
}
BOSS_ENTRANCE = {"omega": "titan", "inferno": "fortress", "roadhog": "brute", "hive": "swarm", "cryo": "juggernaut", "forge": "mothership", "glitch": "specter"}
# (each new boss borrows an entrance: INFERNO rises out of the ground, ROAD HOG drives in, the HIVE QUEEN's wasps gather, the CRYO KING
#  falls out of the sky, the FORGEMASTER is lowered in on a chain, GLITCH flickers into place)
boss_intro = None             # while a boss entrance plays: {"t", "backdrop", "cam0", "cam1"}
# BOSS FIGHTS: the screen follows you (left AND right) instead of staying put. An arrow at the edge shows where the boss is when it's off screen.
BOSS_CAM_FOLLOW = True
BOSS_CAM_LEFT_ROOM = 160      # how far left of the arena's wall the camera may look
BOSS_CAM_GLIDE = 0.12         # how fast the camera catches up (1.0 = instantly)


def draw_boss_arrow(surface, cam):
    """When the boss is off the side of the screen, a red arrow on that edge points at it."""
    if boss is None or not boss.alive or game_state != "playing":
        return
    sx = boss.x - cam
    half = boss.width / 2
    if -half < sx < SCREEN_WIDTH + half:
        return
    right = sx > 0
    pulse = 0.5 + 0.5 * math.sin(frame_counter * 0.2)
    x = SCREEN_WIDTH - 18 if right else 18
    y = int(clamp(boss.y - boss.height / 2, 140, GROUND_Y - 30))
    d = 1 if right else -1
    pts = [(x + d * 12, y), (x - d * 10, y - 16), (x - d * 10, y + 16)]
    pygame.draw.polygon(surface, (255, int(60 + 120 * pulse), 60), pts)
    pygame.draw.polygon(surface, (40, 0, 0), pts, 2)


def start_boss_intro():
    """The boss just appeared: play its entrance (CAMPAIGN only; tests and your own levels skip it)."""
    global game_state, boss_intro
    if not STORY_ON or GAME_MODE != "campaign" or special_run not in (None, "secret") or boss is None or game_state != "playing":
        return
    aim = clamp(boss.x - SCREEN_WIDTH * 0.6, 0, max(0, current_level["width"] - SCREEN_WIDTH))
    boss_intro = {"t": 0, "backdrop": screen.copy(), "cam0": cam_x, "cam1": aim}     # (the camera glides over to where the boss is)
    game_state = "boss_intro"


def end_boss_intro():
    global game_state, boss_intro, cam_x
    if boss_intro is not None and "cam1" in boss_intro:
        cam_x = boss_intro_cam(boss_intro)                   # (the fight starts where the movie left the camera; it then glides back to you)
    boss_intro = None
    if game_state == "boss_intro":
        game_state = "playing"


def _ease(e):
    e = clamp(e, 0.0, 1.0)
    return 1 - (1 - e) ** 3


BOSS_INTRO_PAN = 40           # frames the camera takes to glide over to the boss


def boss_intro_cam(bi):
    return bi["cam0"] + (bi["cam1"] - bi["cam0"]) * _ease(bi["t"] / BOSS_INTRO_PAN)


def draw_intro_world(surf, cam):
    """The arena as the camera sees it right now (for the boss entrance, which moves the camera to the boss)."""
    draw_background(surf, cam, current_level, True)
    draw_platforms(surf, cam, current_level)
    draw_hazards(surf, cam)
    for pk in pickups:
        if -60 < pk.x - cam < SCREEN_WIDTH + 60:
            pk.draw(surf, cam)
    for enemy in enemies:
        if enemy.alive and -100 < enemy.x - cam < SCREEN_WIDTH + 100:
            enemy.draw(surf, cam)
    for p in players:
        if p.state != "dead":
            p.draw(surf, cam)
    draw_foreground(surf, cam, current_level)


def cine_draw_boss(scene, b, cam, dx=0.0, dy=0.0, alpha=255, clip_ground=False):
    """Draw boss `b` moved by (dx, dy), see-through by `alpha`; clip_ground hides whatever is below the ground (rising out of it)."""
    canvas = cached(("cine_canvas",), lambda: pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
    canvas.fill((0, 0, 0, 0))
    ox, oy = b.x, b.y
    b.x, b.y = ox + dx, oy + dy
    try:
        b.draw(canvas, cam)
    finally:
        b.x, b.y = ox, oy
    if clip_ground:
        canvas.fill((0, 0, 0, 0), (0, GROUND_Y + 2, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y - 2))
    canvas.set_alpha(int(clamp(alpha, 0, 255)))
    scene.blit(canvas, (0, 0))
    canvas.set_alpha(255)                                    # (not None: that switches off the canvas's see-through pixels)


def draw_movie_bars(surface, t, length, bar=BOSS_INTRO_BAR):
    """The black bars at the top and bottom that make it look like a movie. Returns how tall they are right now."""
    k = min(clamp(t / 20.0, 0, 1), clamp((length - t) / 16.0, 0, 1))
    h = int(bar * k)
    if h > 0:
        pygame.draw.rect(surface, (0, 0, 0), (0, 0, SCREEN_WIDTH, h))
        pygame.draw.rect(surface, (0, 0, 0), (0, SCREEN_HEIGHT - h, SCREEN_WIDTH, h))
    return h


def draw_boss_intro(surface):
    bi = boss_intro
    if bi is None or boss is None:
        end_boss_intro()
        return
    bi["t"] += 1
    t, kind, enter = bi["t"], BOSS_ENTRANCE.get(boss.boss_type, boss.boss_type), BOSS_INTRO_ENTER
    e, ez = clamp(t / enter, 0, 1), _ease(t / enter)
    cam = boss_intro_cam(bi) if "cam1" in bi else cam_x
    bx, by = boss.x - cam, boss.y
    boss.anim_phase += 0.06
    if hasattr(boss, "wing"):
        boss.wing += 0.2
    scene = cached(("cine_scene",), lambda: pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
    if "cam1" in bi:
        draw_intro_world(scene, cam)                         # (the real arena, seen from where the boss is - so you can SEE it)
    else:
        scene.blit(bi["backdrop"], (0, 0))
    dim = cached(("cine_dim",), lambda: _solid((0, 0, 12)))
    dim.set_alpha(int(120 * clamp(t / 25.0, 0, 1)))
    scene.blit(dim, (0, 0))
    dx = dy = 0.0
    alpha, clip, shake = 255, False, 0
    if kind == "brute":                                      # charges in from the side and skids to a stop
        dx = (1 - ez) * 720
        if t < enter and t % 12 == 0:
            play_sound("land", force=False)
        if t == enter - 8:
            play_sound("boss_slam", force=False)
        if enter - 8 <= t < enter + 8:
            shake = 9
            pygame.draw.ellipse(scene, (150, 130, 110), (bx - 90, GROUND_Y - 14, 180, 22))
    elif kind == "juggernaut":                               # falls out of the sky: BOOM
        fall = clamp(t / 70.0, 0, 1)
        dy = -(1 - fall * fall) * 700
        if t < 70:
            w = int(60 + 140 * fall)
            pygame.draw.ellipse(scene, (10, 10, 14), (bx - w // 2, GROUND_Y - 8, w, 16))
        if t == 1:
            play_sound("boss_warn", force=False)
        if t == 70:
            play_sound("boss_slam", force=False)
            play_sound("explosion_big", force=False)
        if 70 <= t < 92:
            shake = 13
            r = (t - 70) * 14
            pygame.draw.ellipse(scene, (170, 150, 120), (bx - r, GROUND_Y - 10 - r // 8, r * 2, 20 + r // 4), 4)
    elif kind == "fortress":                                 # rises up out of the ground
        dy = (1 - ez) * (boss.height + 40)
        clip = True
        if t < enter:
            shake = 4
            if t % 30 == 1:
                play_sound("boss_slam", force=False)
    elif kind == "dragon":                                   # swoops in from the side in a big curve
        dx = -(1 - ez) * 900
        dy = -math.sin(ez * math.pi) * 140
        if t == 1:
            play_sound("boss_roar", force=False)
        if t == enter:
            play_sound("flame", force=False)
    elif kind == "mothership":                               # comes down out of the sky, then switches its beam on
        dy = -(1 - ez) * 380
        if t == 1:
            play_sound("boss_warn", force=False)
        if boss.boss_type == "forge":                       # (the FORGEMASTER hangs from a crane chain instead)
            pygame.draw.line(scene, (60, 56, 60), (int(bx), 0), (int(bx), int(by + dy - boss.height)), 6)
        elif t >= enter:
            beam = cached(("cine_beam",), lambda: pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA))
            beam.fill((0, 0, 0, 0))
            a = int(70 + 40 * math.sin(t / 5))
            pygame.draw.polygon(beam, (120, 220, 255, a), [(bx - 30, by + 6), (bx + 30, by + 6), (bx + 70, GROUND_Y), (bx - 70, GROUND_Y)])
            scene.blit(beam, (0, 0))
    elif kind == "titan":                                    # a giant leap from off the side - and it LANDS
        dx = (1 - e) * 640
        dy = -math.sin(e * math.pi) * 280
        if t == 1:
            play_sound("boss_roar", force=False)
        if t == enter:
            play_sound("boss_slam", force=False)
            play_sound("explosion_big", force=False)
        if enter <= t < enter + 20:
            shake = 12
    elif kind == "sniper":                                   # a red laser sweeps the arena and finds you... then it fades in
        alpha = int(255 * ez)
        if t < enter and players:
            tgt = players[0]
            sweep = math.sin(t / 9.0) * max(0, 1 - t / (enter * 0.7)) * 220
            tx, ty = clamp(tgt.x - cam + sweep, 10, SCREEN_WIDTH - 10), tgt.y - 30
            pygame.draw.line(scene, (255, 40, 40), (int(bx - 30), int(by - boss.height * 0.7)), (int(tx), int(ty)), 2)
            pygame.draw.circle(scene, (255, 90, 90), (int(tx), int(ty)), 5)
        if t == 1:
            play_sound("wasp_warn", force=False)
        if t == enter:
            play_sound("shoot_railgun", force=False)
    elif kind == "swarm":                                    # drones fly in from everywhere and come together
        alpha = int(255 * e * e)
        cx, cy = bx, by - boss.height // 2
        for i in range(48):
            ang = i * 2.39996
            r0 = 520 + (i * 37) % 200
            sx0, sy0 = cx + math.cos(ang) * r0, cy + math.sin(ang) * r0 * 0.6
            k = _ease(t / (enter * (0.7 + (i % 5) * 0.08)))
            px, py = sx0 + (cx - sx0) * k, sy0 + (cy - sy0) * k
            if k < 1:
                pygame.draw.circle(scene, (120, 255, 140), (int(px), int(py)), 3)
        if t % 20 == 1 and t < enter:
            play_sound("spore", force=False)
    elif kind == "specter":                                  # flickers from place to place, then appears for real
        if t < enter:
            spots = [(-280, 0), (230, -30), (-120, -10), (300, 0), (-40, -20)]
            dx, dy = spots[(t // 22) % len(spots)]
            alpha = 150 if t % 22 < 15 else 30
            if t % 22 == 0:
                play_sound("blink", force=False)
    else:
        alpha = int(255 * ez)
    if boss.boss_type == "roadhog" and t < enter and t % 12 == 0:
        play_sound("jet", force=False)
    if t == enter + 12 and kind not in ("dragon", "titan"):
        play_sound("boss_roar", force=False)
    cine_draw_boss(scene, boss, cam, dx, dy, alpha, clip)
    surface.blit(scene, (random.randint(-shake, shake), random.randint(-shake, shake)) if shake else (0, 0))
    bar = draw_movie_bars(surface, t, BOSS_INTRO_LEN)
    if t < enter and bar > 40 and (t // 14) % 2 == 0:
        draw_text(surface, "!   WARNING:  BOSS APPROACHING   !", font_med, (255, 80, 60), (SCREEN_WIDTH // 2, bar // 2 - 14), center=True)
    if t > 30 and bar > 40:
        draw_text(surface, "SPACE: skip", font_tiny, (150, 150, 170), (SCREEN_WIDTH - 90, SCREEN_HEIGHT - 22))
    if t >= enter - 10:                                      # the name card slides in along the bottom bar
        k = _ease((t - (enter - 10)) / 18.0)
        name, line = BOSS_CARDS.get(boss.boss_type, (boss_label(boss.boss_type), ""))
        x = int(40 - 500 * (1 - k))
        col = lighten(BOSS_COLORS.get(boss.boss_type, (120, 60, 60)), 0.65)
        draw_glow(surface, x + 160, SCREEN_HEIGHT - 120, 170, col, 0.25 * k)
        draw_text(surface, name, font_big, col, (x, SCREEN_HEIGHT - 150), outline=True)
        if t >= enter + 14:
            draw_text(surface, line, font_med, (232, 232, 242), (x + 4, SCREEN_HEIGHT - bar + 26), outline=True)
    if t >= BOSS_INTRO_LEN:
        end_boss_intro()


# ---------------------------------------------------------------------------
# THE OPENING (before the menu) and THE ENDING (after the TITAN): little animated movies in four scenes each.
# SPACE skips (the opening goes to the menu, the ending to the results), like before.
# ---------------------------------------------------------------------------
INTRO_SCENES = (0, 230, 480, 740)        # (frames) when each opening scene starts
OUTRO_SCENES = (0, 260, 520, 780)        # ...and each ending scene
cine_models = {}                          # the little actors (players, machines, the TITAN) the movies use


def cine_model(key, make):
    if key not in cine_models:
        cine_models[key] = make()
    return cine_models[key]


def cine_fade(surface, t, starts, length=22):
    """A quick fade through black between scenes."""
    for st in starts[1:]:
        d = abs(t - st)
        if d < length:
            black = cached(("cine_black",), lambda: _solid((0, 0, 0)))
            black.set_alpha(int(255 * (1 - d / length)))
            surface.blit(black, (0, 0))


def cine_caption(surface, text, age, y=SCREEN_HEIGHT - 150, font=None, color=(236, 238, 248)):
    """Words that type themselves out, one letter at a time."""
    n = int(clamp(age, 0, 10 ** 6) * 0.9)
    if n <= 0:
        return
    shown = text[:n]
    for i, part in enumerate(wrap_text(shown, 60)[:3]):
        draw_text(surface, part, font or font_med, color, (SCREEN_WIDTH // 2, y + i * 30), center=True, outline=True)


def cine_player(surface, x, y, scale=1.0, color=None, facing=1):
    """Draw a Vanguard soldier standing at (x, y) on the screen, any size."""
    pl = cine_model(("player", color), lambda: Player(0, color or BLUE, CONTROLS_P1))
    pl.facing = facing
    canvas = cached(("cine_pl",), lambda: pygame.Surface((120, 140), pygame.SRCALPHA))
    canvas.fill((0, 0, 0, 0))
    pl.x, pl.y, pl.state, pl.on_ground, pl.invuln_timer = 60, 130, "normal", True, 0      # (no invincible blinking in a movie)
    pl.draw(canvas, 0)
    if scale != 1.0:
        canvas = pygame.transform.smoothscale(canvas, (int(120 * scale), int(140 * scale)))
    surface.blit(canvas, (int(x - canvas.get_width() // 2), int(y - canvas.get_height() + 10 * scale)))


def cine_walker(surface, x, y, step=0.0, tilt=0.0, dark=0.0):
    """One of the machine legion's walkers: marching (step), toppling over (tilt, in degrees) and going dark (0..1)."""
    w = cine_model("walker", lambda: Enemy("walker", 0, 0, 1.0))
    w.dir, w.hop_phase, w.hit_flash, w.protect_timer = -1, step, 0, 0
    canvas = cached(("cine_wk",), lambda: pygame.Surface((90, 90), pygame.SRCALPHA))
    canvas.fill((0, 0, 0, 0))
    w.x, w.y = 45, 80
    painter = getattr(w, "_draw_walker")
    painter(canvas, 45, 80)
    if dark < 1:
        draw_glow(canvas, 45 + (3 if w.dir > 0 else -3), 80 - w.height - 2, 11, (255, 60, 40), 0.7 * (1 - dark))
    img = canvas
    if dark > 0 and hasattr(pygame, "BLEND_RGBA_MULT"):        # going dark: only the machine itself gets darker (not a box round it)
        img = canvas.copy()
        v = int(255 * (1 - 0.6 * dark))
        img.fill((v, v, v, 255), special_flags=pygame.BLEND_RGBA_MULT)
    if tilt:
        img = pygame.transform.rotate(img, tilt)
    lie = abs(math.sin(math.radians(tilt)))                   # (lying down, the machine is in the middle of the picture, not at its bottom)
    surface.blit(img, (int(x - img.get_width() // 2), int(y - img.get_height() + 10 + 36 * lie)))


def draw_intro(surface, intro_timer):
    """THE OPENING: a quiet city... the machines attack... the IRON VANGUARD... the title."""
    t = intro_timer
    s0, s1, s2, s3 = INTRO_SCENES
    if t < s1:                                               # 1) YEAR 2147: a quiet city at night
        draw_title_scene(surface, 5, 70)
        draw_text(surface, "YEAR 2147", font_title, (236, 238, 250), (SCREEN_WIDTH // 2, 200), center=True, outline=True)
        cine_caption(surface, "The colonies are quiet. Everyone is asleep.", t - 50)
    elif t < s2:                                             # 2) ...then the machine legion marches in, and the city burns
        age = t - s1
        draw_title_scene(surface, 0, 40)
        red = cached(("cine_red",), lambda: _solid((160, 20, 10)))
        red.set_alpha(int(min(90, age * 1.2)))
        surface.blit(red, (0, 0))
        if age % 23 == 0 or age % 37 == 0:                   # far-off explosions
            fx = (age * 97) % SCREEN_WIDTH
            draw_glow(surface, fx, 330 + (age * 13) % 90, 80, (255, 140, 50), 0.9)
            if age % 46 == 0:
                play_sound("explosion", force=False)
        for i in range(7):                                   # walkers marching from the right
            wx = SCREEN_WIDTH + 60 + i * 110 - age * 2.2
            if -60 < wx < SCREEN_WIDTH + 60:
                cine_walker(surface, wx, GROUND_Y - 30, step=age * 0.2 + i)
        cine_caption(surface, "Then the MACHINE LEGION came, and the outer colonies fell one by one.", age - 20, y=110)
    elif t < s3:                                             # 3) one soldier steps out of the smoke
        age = t - s2
        draw_title_scene(surface, 8, 170)
        draw_glow(surface, SCREEN_WIDTH // 2, 330, 220, (90, 150, 255), 0.35 * clamp(age / 60, 0, 1))
        rise = _ease(age / 90.0)
        cine_player(surface, SCREEN_WIDTH // 2, 470 + (1 - rise) * 60, scale=2.4)
        if age == 60:
            play_sound("shield_on", force=False)
        cine_caption(surface, "But one squad is still fighting. You are the IRON VANGUARD - humanity's last line of defense.", age - 40, y=90)
    else:                                                    # 4) the title, and the mission
        age = t - s3
        draw_title_scene(surface, 5, 90)
        if age == 1:
            play_sound("boss_slam", force=False)
        if age < 10:
            flash = cached(("cine_white",), lambda: _solid((255, 250, 235)))
            flash.set_alpha(int(200 * (1 - age / 10)))
            surface.blit(flash, (0, 0))
        draw_title(surface, 20)
        draw_story(surface, INTRO_LINES[3:], max(0, age - 10) + 65, "", WHITE)
    cine_fade(surface, t, INTRO_SCENES)
    bar = draw_movie_bars(surface, min(t, s3 - 1), s3, bar=56) if t < s3 else 0
    if 30 < t < s3:
        draw_text(surface, "SPACE: skip", font_tiny, (150, 150, 170), (SCREEN_WIDTH - 90, SCREEN_HEIGHT - 22))


def draw_victory_cutscene(surface, timer):
    """THE ENDING: OMEGA falls... the machines shut down... the sun comes up... and you're a hero."""
    t = timer
    s0, s1, s2, s3 = OUTRO_SCENES
    if t < s1:                                               # 1) OMEGA topples over in flames
        age = t
        draw_title_scene(surface, OMEGA_STAGE % len(THEMES), 80)
        titan = cine_model("omega", lambda: Boss(0, GROUND_Y, 100, 60, "omega"))
        titan.anim_phase += 0.02
        canvas = cached(("cine_titan",), lambda: pygame.Surface((420, 400), pygame.SRCALPHA))
        canvas.fill((0, 0, 0, 0))
        titan.x, titan.y, titan.face_dir = 210, 390, -1
        titan.draw(canvas, 0)
        fall = clamp((age - 60) / 120.0, 0, 1)
        img = pygame.transform.rotate(canvas, -85 * fall * fall)
        surface.blit(img, (SCREEN_WIDTH // 2 - img.get_width() // 2 + int(fall * 60), GROUND_Y + 20 - img.get_height() + int(fall * 90)))
        if age % 9 == 0 and age < 200:
            draw_glow(surface, SCREEN_WIDTH // 2 + random.randint(-120, 120), random.randint(260, 470), 70, (255, 150, 60), 1.0)
            if age % 27 == 0:
                play_sound("explosion", force=False)
        if age == 182:
            play_sound("boss_die", force=False)
        if 182 <= age < 200:
            flash = cached(("cine_white",), lambda: _solid((255, 250, 235)))
            flash.set_alpha(int(220 * (1 - (age - 182) / 18)))
            surface.blit(flash, (0, 0))
        cine_caption(surface, VICTORY_LINES[0], age - 30, y=100)
    elif t < s2:                                             # 2) all across the colonies, the machines stop... and fall over
        age = t - s1
        draw_title_scene(surface, 8, 120)
        for i in range(6):
            off = age - 30 - i * 22
            dark = clamp(off / 20.0, 0, 1)
            tilt = -80 * _ease((off - 20) / 30.0) if off > 20 else 0
            if off == 1:
                play_sound("enemy_die", force=False)
            cine_walker(surface, 140 + i * 125, GROUND_Y - 30, step=0, tilt=tilt, dark=dark)
        cine_caption(surface, VICTORY_LINES[1], age - 10, y=100)
    elif t < s3:                                             # 3) the sun comes up over the city
        age = t - s2
        k = clamp(age / 200.0, 0, 1)
        sky = cached(("cine_sky",), lambda: pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT)))
        for band in range(0, SCREEN_HEIGHT, 20):
            f = band / SCREEN_HEIGHT
            top, low = mix_color((20, 24, 60), (120, 170, 235), k), mix_color((60, 30, 50), (255, 190, 120), k)
            pygame.draw.rect(sky, mix_color(top, low, f), (0, band, SCREEN_WIDTH, 20))
        surface.blit(sky, (0, 0))
        sun_y = int(GROUND_Y + 40 - 260 * _ease(k))
        draw_glow(surface, SCREEN_WIDTH // 2, sun_y, 200, (255, 200, 120), 0.6)
        pygame.draw.circle(surface, (255, 236, 170), (SCREEN_WIDTH // 2, sun_y), 54)
        for i in range(9):                                   # the city, black against the sunrise
            bw, bh = 70 + (i * 37) % 50, 90 + (i * 53) % 140
            pygame.draw.rect(surface, (20, 20, 30), (i * 104 - 10, GROUND_Y - bh, bw, bh + 4))
        pygame.draw.rect(surface, (16, 16, 24), (0, GROUND_Y, SCREEN_WIDTH, SCREEN_HEIGHT - GROUND_Y))
        squad = [pl.color for pl in players] or [BLUE]
        for i, col in enumerate(squad[:4]):
            cine_player(surface, SCREEN_WIDTH // 2 + (i - (len(squad[:4]) - 1) / 2) * 90, GROUND_Y + 6, scale=1.6, color=col)
        cine_caption(surface, VICTORY_LINES[2], age - 30, y=90)
    else:                                                    # 4) fireworks: mission complete
        age = t - s3
        draw_title_scene(surface, 3, 60)
        if random.random() < 0.1:
            col = random.choice([(255, 90, 90), (255, 220, 90), (110, 255, 140), (120, 190, 255), (255, 130, 230)])
            spawn_sparks(random.uniform(60, SCREEN_WIDTH - 60) + (pygame.time.get_ticks() * 0.03) % 36000, random.uniform(60, 280), col, 26, 6, 44, 2, 0.07)
            if random.random() < 0.3:
                play_sound("explosion", force=False)
        draw_story(surface, VICTORY_LINES[3:] + ["Thanks for playing!"], age + 40, "WARZONE CLEARED", GREEN)
    cine_fade(surface, t, OUTRO_SCENES)
    if t < s3:
        draw_movie_bars(surface, min(t, s3 - 1), s3, bar=56)
        if t > 30:
            draw_text(surface, "SPACE: skip", font_tiny, (150, 150, 170), (SCREEN_WIDTH - 90, SCREEN_HEIGHT - 22))


def draw_level_story(surface):
    if story.get("twist"):
        draw_titan_twist(surface)
        return
    story["timer"] += 1
    t = story["timer"]
    th = THEMES[stage_of(level_index) % len(THEMES)]
    draw_title_scene(surface, stage_of(level_index) % len(THEMES), 120)
    draw_text(surface, f"LEVEL {level_index + 1}", font_med, (236, 240, 250), (SCREEN_WIDTH // 2, 30), center=True, outline=True)
    draw_text(surface, th["name"], font_big, lighten(th["glow"], 0.3), (SCREEN_WIDTH // 2, 58), center=True, outline=True)
    # the picture panel (left): the boss, like a page from a comic
    pic = pygame.Rect(60, 150, 330, 300)
    pygame.draw.rect(surface, (250, 246, 232), pic.inflate(12, 12), border_radius=6)
    art = cached(("story_art", pic.size), lambda: pygame.Surface(pic.size))      # (drawn on its own little canvas, so nothing spills out of the frame)
    art.blit(sky_surface(th), (-200, -150))
    pygame.draw.rect(art, th["ground"], (0, pic.height - 60, pic.width, 60))
    pygame.draw.rect(art, th["ground_top"], (0, pic.height - 60, pic.width, 6))
    b = story["boss"]
    if b is not None:
        b.anim_phase += 0.06
        b.wing += 0.2
        b.face_dir = -1
        b.y = pic.height - 60 if b.boss_type not in ("dragon", "mothership") else pic.height - 150 + int(8 * math.sin(t / 14))
        b.x = pic.width // 2 + max(0, 60 - t) * 4                                # it slides into the picture
        b.draw(art, 0)
    surface.blit(art, pic.topleft)
    pygame.draw.rect(surface, (20, 18, 24), pic, 4)
    if b is not None:
        tag = pygame.Rect(pic.x + 12, pic.y + 12, 150, 26)
        pygame.draw.rect(surface, (255, 222, 90), tag)
        pygame.draw.rect(surface, (20, 18, 24), tag, 3)
        draw_text(surface, "BOSS: " + boss_label(b.boss_type), font_tiny, (20, 18, 24), (tag.centerx, tag.y + 6), center=True, shadow=False)
    # the words (right): one speech box per line, appearing one after another
    lines = story_lines()
    for i, line in enumerate(lines):
        age = t - (40 + 70 * i)
        if age <= 0:
            break
        box = pygame.Rect(420, 160 + i * 96, 420, 80)
        k = clamp(age / 18.0, 0, 1)
        box.x += int((1 - k) * 40)
        pygame.draw.rect(surface, (250, 246, 232), box, border_radius=10)
        pygame.draw.rect(surface, (20, 18, 24), box, 3, border_radius=10)
        for j, part in enumerate(wrap_text(line, 44)[:3]):
            draw_text(surface, part, font_small, (26, 24, 34), (box.x + 16, box.y + 12 + j * 21), shadow=False)
    if t > 30:
        draw_hint_blink(surface, "Press SPACE to start the level" if t >= 40 + 70 * len(lines) else "Press SPACE", SCREEN_HEIGHT - 50)




def draw_menu(surface):
    global diff_buttons, ctrl_button, custom_button, scores_button
    draw_title_scene(surface, 0, 30)
    draw_title(surface, 18)
    draw_text(surface, f"{CAMPAIGN_LEVELS} warzones. Choose your squad size.", font_med, (240, 232, 220), (SCREEN_WIDTH // 2, 108), center=True)

    pill_w, pill_h, gap = 112, 30, 12
    npills = len(DIFFICULTIES)
    row_w = 86 + npills * pill_w + (npills - 1) * gap + 18 + 120 + 8 + 112          # the label, the pills, CONTROLLER and CUSTOMIZE side by side
    x0 = (SCREEN_WIDTH - row_w) // 2 + 86
    draw_text(surface, "DIFFICULTY", font_tiny, (225, 230, 245), (x0 - 86, 154))                              # label to the left of the pills
    pills = []
    for i, name in enumerate(DIFFICULTIES):
        r = pygame.Rect(x0 + i * (pill_w + gap), 146, pill_w, pill_h)
        col = DIFFICULTY_INFO[name]["color"]
        draw_button(surface, r, col if name == difficulty else darken(col, 0.6), DIFFICULTY_INFO[name]["label"], font_small, -9)
        pills.append(r)
    diff_buttons = pills
    ctrl_button = pygame.Rect(x0 + npills * pill_w + (npills - 1) * gap + 18, 146, 120, pill_h)
    draw_button(surface, ctrl_button, (96, 110, 150), "CONTROLLER", font_small, -9)
    custom_button = pygame.Rect(ctrl_button.right + 8, 146, 112, pill_h)
    draw_button(surface, custom_button, (150, 100, 160), "CUSTOMIZE", font_small, -9)
    scores_button = pygame.Rect(SCREEN_WIDTH - 184, 16, 168, 32)
    draw_button(surface, scores_button, (200, 150, 50), "HIGH SCORES (H)", font_small, -9)

    bw, bh = 220, 46
    btn1 = pygame.Rect(SCREEN_WIDTH // 2 - 260, 186, bw, bh)
    btn2 = pygame.Rect(SCREEN_WIDTH // 2 + 40, 186, bw, bh)
    btn6 = pygame.Rect(SCREEN_WIDTH // 2 - 260, 238, bw, bh)
    btn7 = pygame.Rect(SCREEN_WIDTH // 2 + 40, 238, bw, bh)
    btn3 = pygame.Rect(SCREEN_WIDTH // 2 - 260, 290, bw, bh)
    btn4 = pygame.Rect(SCREEN_WIDTH // 2 + 40, 290, bw, bh)
    btn5 = pygame.Rect(SCREEN_WIDTH // 2 - 110, 342, bw, bh)
    draw_button(surface, btn1, GREEN, "1 PLAYER (1)", text_dy=-10)
    draw_button(surface, btn2, BLUE, "2 PLAYER (2)", text_dy=-10)
    draw_button(surface, btn6, (230, 130, 60), "3 PLAYER (6)", text_dy=-10)
    draw_button(surface, btn7, (205, 70, 95), "4 PLAYER (7)", text_dy=-10)
    draw_button(surface, btn3, PURPLE, "MIRROR x2 (3)", text_dy=-10)
    draw_button(surface, btn4, (230, 90, 190), "MIRROR x3 (4)", text_dy=-10)
    draw_button(surface, btn5, (230, 200, 60), "MIRROR x4 (5)", text_dy=-10)
    global continue_button, train_button, builder_button
    train_button = pygame.Rect(SCREEN_WIDTH // 2 + 122, 342, 124, bh)
    builder_button = pygame.Rect(SCREEN_WIDTH // 2 + 252, 342, 124, bh)
    draw_button(surface, train_button, (70, 170, 110), "TRAINING (Z)", font_small, -9)
    draw_button(surface, builder_button, (190, 120, 60), "BUILDER (X)", font_small, -9)
    continue_button = None
    if checkpoint is not None:
        continue_button = pygame.Rect(SCREEN_WIDTH // 2 - 370, 342, 220, bh)
        draw_button(surface, continue_button, (60, 170, 120), f"CONTINUE  LV {checkpoint['next_level'] + 1} (L)", font_small, -9)

    controls = [
        "P1: A/D move, SPACE/W jump, Mouse aim, Click/J shoot, SHIFT/K special move, Q drone gun",
        "P2: Arrows move, R-Shift jump, R-Ctrl shoot, Enter or / special, . drone gun (aims & fires by itself)",
        "P3 (3-4 PLAYER): F/H move, T jump, E shoot, Y special, U drone gun (aims & fires by itself)",
        "P4 (4 PLAYER): number pad 4/6 move, 8 jump, 5 shoot, 0 special, . drone gun (aims & fires by itself)",
        "Controllers: controller N plays Player N (and then aims and fires by hand, no auto-fire).",
        "Every mode asks: manual or auto-aim (Player 1), then CRAZY mode, then each player picks a class.",
        "Mirror modes: one set of controls (P1's) drives every fighter, sharing one pool of lives.",
        "Boss arenas lock you in. Beat the boss to enter the PRIZE ROOM and pick a reward!",
        "Q/E difficulty  C pads  U looks  H scores  Y trophies  T sounds  M mute  K music  N hit nums  F auto-fire  A auto-switch",
        ("O: REPLAY OMEGA (LEVEL 11)     " if secret_unlocked() else "") + "J: DAILY MISSIONS     V: CREDITS",
    ]
    draw_panel(surface, (54, 396, SCREEN_WIDTH - 108, 198), fill=(6, 8, 18, 185), radius=12)
    for i, line in enumerate(controls):
        draw_text(surface, line, font_small, (222, 228, 242) if i < len(controls) - 1 else (140, 255, 190), (SCREEN_WIDTH // 2, 400 + i * 19), center=True)

    return btn1, btn2, btn3, btn4, btn5, btn6, btn7


CLASS_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)       # 1 - 4 (customize: pick a player)
CLASS_PICK_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5)       # 1 - 5 pick a class card


MODE_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5)       # 1 - 5 pick a game mode
mode_buttons = None


def pick_squad(mode):
    """The squad size has been picked on the main menu: now choose CAMPAIGN / BOSS RUSH / ENDLESS."""
    global pending_mode, game_state, special_run
    pending_mode, game_state = mode, "mode_choice"
    special_run = None


def choose_gamemode(g):
    global pending_gamemode, game_state
    if g == "daily":                                       # DAILY CHALLENGE: today's rules answer every question, so start straight away
        r = daily_rules()
        start_mode(pending_mode, False, crazy=True, classes=[r["cls"]] * class_picks_needed(pending_mode), game_mode="daily", float_mode=r["float"])
        return
    pending_gamemode, game_state = g, "aim_choice"


def draw_mode_icon(surface, key, cx, cy, color):
    if key == "campaign":                                   # a winding path with a flag
        pts = [(cx - 44, cy + 22), (cx - 18, cy - 6), (cx + 6, cy + 14), (cx + 40, cy - 22)]
        pygame.draw.lines(surface, color, False, pts, 4)
        for q in pts[:-1]:
            pygame.draw.circle(surface, color, q, 5)
        pygame.draw.line(surface, WHITE, (cx + 40, cy - 22), (cx + 40, cy - 46), 3)
        pygame.draw.polygon(surface, color, [(cx + 40, cy - 46), (cx + 62, cy - 38), (cx + 40, cy - 30)])
    elif key == "rush":                                      # a boss face with horns and angry eyes
        pygame.draw.circle(surface, darken(color, 0.4), (cx, cy), 34)
        pygame.draw.circle(surface, color, (cx, cy), 34, 3)
        for side in (-1, 1):
            pygame.draw.polygon(surface, color, [(cx + side * 24, cy - 24), (cx + side * 40, cy - 52), (cx + side * 12, cy - 32)])
            pygame.draw.polygon(surface, (255, 235, 150), [(cx + side * 6, cy - 6), (cx + side * 24, cy - 14), (cx + side * 22, cy + 2)])
        pygame.draw.rect(surface, (255, 235, 150), (cx - 14, cy + 14, 28, 6), border_radius=3)
    elif key == "daily":                                     # a calendar page
        pygame.draw.rect(surface, darken(color, 0.4), (cx - 32, cy - 30, 64, 60), border_radius=6)
        pygame.draw.rect(surface, color, (cx - 32, cy - 30, 64, 60), 3, border_radius=6)
        pygame.draw.rect(surface, color, (cx - 32, cy - 30, 64, 16), border_top_left_radius=6, border_top_right_radius=6)
        for side in (-1, 1):
            pygame.draw.line(surface, WHITE, (cx + side * 16, cy - 38), (cx + side * 16, cy - 24), 4)
        for row in range(2):
            for col in range(4):
                pygame.draw.rect(surface, (255, 236, 150) if (row, col) == (1, 2) else lighten(color, 0.3), (cx - 24 + col * 13, cy - 6 + row * 14, 9, 9), border_radius=2)
    elif key == "vs":                                        # two fighters facing each other, with a spark between them
        for side in (-1, 1):
            pygame.draw.circle(surface, darken(color, 0.4), (cx + side * 30, cy - 14), 12)
            pygame.draw.circle(surface, color, (cx + side * 30, cy - 14), 12, 3)
            pygame.draw.rect(surface, darken(color, 0.4), (cx + side * 30 - 9, cy, 18, 24), border_radius=5)
            pygame.draw.rect(surface, color, (cx + side * 30 - 9, cy, 18, 24), 3, border_radius=5)
            pygame.draw.line(surface, WHITE, (cx + side * 20, cy + 6), (cx + side * 6, cy + 4), 4)
        pygame.draw.polygon(surface, (255, 236, 150), [(cx + 2, cy - 22), (cx - 8, cy + 2), (cx - 1, cy + 2), (cx - 4, cy + 20), (cx + 8, cy - 6), (cx + 1, cy - 6)])
    else:                                                    # an infinity loop
        pygame.draw.circle(surface, color, (cx - 22, cy), 20, 5)
        pygame.draw.circle(surface, color, (cx + 22, cy), 20, 5)


def draw_mode_choice(surface, mode):
    """Which kind of run? Each card shows your best score for that mode (VS has no score: it needs 2-4 separate players)."""
    draw_title_scene(surface, 3, 70)
    draw_title(surface, 14)
    draw_text(surface, f"{mode_title(mode)}  -  CHOOSE A GAME MODE", font_med, WHITE, (SCREEN_WIDTH // 2, 104), center=True, outline=True)
    cards = []
    cw, ch, gap = 172, 330, 4
    x0 = (SCREEN_WIDTH - (len(ALL_MODES) * cw + (len(ALL_MODES) - 1) * gap)) // 2
    mx, my = pygame.mouse.get_pos()
    for i, key in enumerate(ALL_MODES):
        info = MODE_INFO[key]
        ok = key != "vs" or vs_available(mode)
        col = info["color"] if ok else (96, 98, 108)
        r = pygame.Rect(x0 + i * (cw + gap), 140, cw, ch)
        cards.append(r)
        hover = r.collidepoint(mx, my) and ok
        lift = 3 if hover else 0
        if hover:
            draw_glow(surface, r.centerx, r.centery, 150, col, 0.25)
        draw_panel(surface, (r.x, r.y - lift, r.width, r.height), fill=(8, 10, 22, 228), border=lighten(col, 0.1) + (255,), radius=12)
        pygame.draw.rect(surface, darken(col, 0.45), (r.x + 8, r.y + 8 - lift, cw - 16, 44), border_radius=8)
        draw_text(surface, info["name"], font_med, WHITE if ok else (150, 152, 164), (r.centerx, r.y + 14 - lift), center=True, outline=True)
        draw_glow(surface, r.centerx, r.y + 106 - lift, 54, col, 0.4 if ok else 0.12)
        draw_mode_icon(surface, key, r.centerx, r.y + 106 - lift, col)
        for j, line in enumerate(daily_lines() if key == "daily" else info["lines"]):
            fnt = font_tiny if font_tiny.size(line)[0] <= cw - 10 else font_micro          # long lines use smaller letters so they fit
            draw_text(surface, line, fnt, (226, 230, 244) if ok else (130, 132, 146), (r.centerx, r.y + 164 + j * 16 - lift), center=True)
        if key == "vs":
            label = "2-4 PLAYERS" if ok else "NEEDS 2-4 PLAYERS"
            draw_text(surface, label, font_hud if ok else font_small, (255, 214, 120) if ok else (200, 120, 110), (r.centerx, r.bottom - 58 - lift), center=True)
        else:
            best = best_score(key)
            draw_text(surface, f"BEST: {best:,}" if best else "BEST: -", font_hud, (255, 214, 120), (r.centerx, r.bottom - 58 - lift), center=True)
        draw_text(surface, f"({i + 1})", font_hud, YELLOW if ok else (130, 132, 146), (r.centerx, r.bottom - 30 - lift), center=True)
        if ok and ui_focus_visible and ui_focus_pos == (r.x, r.y):
            draw_glow(surface, r.centerx, r.centery, 150, (255, 230, 120), 0.3)
            pygame.draw.rect(surface, (255, 240, 150), (r.x - 4, r.y - 4 - lift, cw + 8, ch + 8), 3, border_radius=15)
    global remix_button
    rc = cards[ALL_MODES.index("rush")]
    remix_button = pygame.Rect(rc.x + 14, rc.bottom + 5, rc.width - 28, 22)
    on_col = MODE_INFO["rush"]["color"]
    pygame.draw.rect(surface, darken(on_col, 0.2) if REMIX_PICK else (30, 32, 44), remix_button, border_radius=8)
    pygame.draw.rect(surface, lighten(on_col, 0.3) if REMIX_PICK else (90, 92, 110), remix_button, 2, border_radius=8)
    draw_text(surface, ("REMIX: ON" if REMIX_PICK else "REMIX: OFF") + "  (X)", font_tiny, WHITE if REMIX_PICK else (170, 172, 190), remix_button.center, center=True)
    back = pygame.Rect(SCREEN_WIDTH // 2 - 80, 500, 160, 44)
    draw_button(surface, back, GRAY, "BACK (B)")
    return cards + [back]


def toggle_remix():
    """X on the mode screen: BOSS RUSH REMIX on / off (each boss gets a tag-team partner)."""
    global REMIX_PICK
    REMIX_PICK = not REMIX_PICK
    play_sound("ui_select")


def go_class_choice(crazy, float_mode=False):
    """The 'style' question has been answered (regular / CRAZY / FLOAT / both): now pick a class."""
    global pending_crazy, pending_float, pending_classes, class_pick_index, game_state
    pending_crazy, pending_float, pending_classes, class_pick_index = crazy, float_mode, [], 0
    game_state = "class_choice"


def choose_class(cls):
    """A class card was picked: the next player picks too (2 PLAYER), or the game starts."""
    global pending_classes, class_pick_index
    pending_classes = pending_classes + [cls]
    if len(pending_classes) < class_picks_needed(pending_mode):
        class_pick_index = len(pending_classes)
        play_sound("ui_select")
    else:
        picks, pending_classes, class_pick_index = pending_classes, [], 0
        start_mode(pending_mode, pending_aim, crazy=pending_crazy, classes=picks, game_mode=pending_gamemode, float_mode=pending_float)


def class_back():
    global pending_classes, class_pick_index, game_state
    if pending_classes:
        pending_classes = pending_classes[:-1]
        class_pick_index = len(pending_classes)
    else:
        game_state = "crazy_choice"


def mode_title(mode):
    if mode[0] == "solo":
        return "1 PLAYER"
    if mode[0] == "coop":
        return f"{coop_count(mode)} PLAYER"
    return f"MIRROR x{mode[1]}"


def draw_aim_choice(surface, mode):
    """Question 1 (after picking a mode): manual aim or auto-aim?"""
    draw_title_scene(surface, 5, 40)
    draw_title(surface, 18)
    who = "how does Player 1 aim?" if mode[0] == "coop" else "how do you want to aim?"
    draw_text(surface, f"{mode_title(mode)}  -  {who}", font_med, WHITE, (SCREEN_WIDTH // 2, 112), center=True, outline=True)

    btn_manual = pygame.Rect(SCREEN_WIDTH // 2 - 260, 215, 220, 80)
    btn_auto = pygame.Rect(SCREEN_WIDTH // 2 + 40, 215, 220, 80)
    btn_back = pygame.Rect(SCREEN_WIDTH // 2 - 80, 440, 160, 44)
    draw_button(surface, btn_manual, GREEN, "MANUAL AIM (1)")
    draw_button(surface, btn_auto, ORANGE, "AUTO-AIM (2)")
    draw_button(surface, btn_back, GRAY, "BACK (B)")

    if mode[0] == "mirror":
        manual_lines = ["Every fighter aims at the mouse."]
        auto_lines = ["Each fighter aims at its own", "nearest enemy. The mouse takes", "over when nothing is close."]
    else:
        manual_lines = ["Aim with the mouse."]
        auto_lines = ["You aim at the nearest enemy", "for you. The mouse takes over", "when nothing is close."]
    for rect, lines in ((btn_manual, manual_lines), (btn_auto, auto_lines)):
        draw_panel(surface, (rect.x - 18, rect.bottom + 8, rect.width + 36, len(lines) * 22 + 10), fill=(6, 8, 18, 170), radius=8)
        for i, line in enumerate(lines):
            draw_text(surface, line, font_small, (228, 232, 244), (rect.centerx, rect.bottom + 13 + i * 22), center=True)
    if mode[0] == "coop":
        draw_text(surface, "(Player 2 always auto-aims.)" if coop_count(mode) == 2 else "(Players 2 to %d always auto-aim.)" % coop_count(mode), font_small, WHITE, (SCREEN_WIDTH // 2, 395), center=True, outline=True)

    return btn_manual, btn_auto, btn_back


def draw_crazy_choice(surface, mode, auto_aim):
    """Question 2: pick a style - the regular game, CRAZY (random surprises), FLOAT (you drift upward) or both."""
    draw_title_scene(surface, 1, 40)
    draw_title(surface, 18)
    aim_name = "AUTO-AIM" if auto_aim else "MANUAL AIM"
    draw_text(surface, f"{mode_title(mode)}  ({aim_name})  -  choose your style", font_med, WHITE, (SCREEN_WIDTH // 2, 112), center=True, outline=True)
    bw, bh, gap = 200, 70, 14
    x0 = (SCREEN_WIDTH - (4 * bw + 3 * gap)) // 2
    specs = [("REGULAR (1)", GREEN, ["The regular game (one", "surprise per level, lasting", "until the next)."]),
             ("CRAZY (2)", (230, 90, 190), ["Random SURPRISES, a 35%", "drop chance, and jetpacks", "with a bigger, faster-", "refilling tank!"]),
             ("FLOAT (3)", (90, 190, 255), ["You slowly drift UPWARD.", "Jump does nothing: press", "it in the air to DIVE back", "down (it recharges).", "Score x1.15."]),
             ("CRAZY + FLOAT (4)", (160, 110, 240), ["Both at once: surprises", "while you drift upward.", "Score x1.4."])]
    rects = []
    for i, (label, col, lines) in enumerate(specs):
        r = pygame.Rect(x0 + i * (bw + gap), 205, bw, bh)
        rects.append(r)
        draw_button(surface, r, col, label, font_small, -9)
        draw_panel(surface, (r.x - 4, r.bottom + 8, r.width + 8, len(lines) * 19 + 12), fill=(6, 8, 18, 170), radius=8)
        for j, line in enumerate(lines):
            draw_text(surface, line, font_tiny, (228, 232, 244), (r.centerx, r.bottom + 15 + j * 19), center=True)
    btn_back = pygame.Rect(SCREEN_WIDTH // 2 - 80, 470, 160, 44)
    draw_button(surface, btn_back, GRAY, "BACK (B)")
    return rects + [btn_back]


def draw_ability_icon(surface, kind, cx, cy, size, color):
    """A little picture of an ability: chevrons for a DASH, a shield, or rings for a PULSE."""
    cx, cy, s = int(cx), int(cy), size
    if kind == "dash":
        for i in range(3):
            ox = (i - 1) * s * 0.42
            pts = [(cx + ox - s * 0.22, cy - s * 0.42), (cx + ox + s * 0.18, cy), (cx + ox - s * 0.22, cy + s * 0.42)]
            pygame.draw.lines(surface, color, False, pts, max(2, int(s * 0.16)))
    elif kind == "heal":
        w = max(3, int(s * 0.3))
        pygame.draw.rect(surface, color, (cx - w // 2, cy - int(s * 0.5), w, int(s)), border_radius=2)
        pygame.draw.rect(surface, color, (cx - int(s * 0.5), cy - w // 2, int(s), w), border_radius=2)
    elif kind == "shield":
        pts = [(cx - s * 0.5, cy - s * 0.45), (cx + s * 0.5, cy - s * 0.45), (cx + s * 0.5, cy + s * 0.05), (cx, cy + s * 0.55), (cx - s * 0.5, cy + s * 0.05)]
        pygame.draw.polygon(surface, darken(color, 0.3), pts)
        pygame.draw.polygon(surface, lighten(color, 0.45), pts, max(2, int(s * 0.1)))
    else:
        pygame.draw.circle(surface, color, (cx, cy), max(2, int(s * 0.16)))
        pygame.draw.circle(surface, color, (cx, cy), max(3, int(s * 0.36)), max(1, int(s * 0.08)))
        pygame.draw.circle(surface, color, (cx, cy), max(4, int(s * 0.56)), max(1, int(s * 0.06)))


def draw_ability_badge(surface, p, cx, cy, r=15):
    """Your ability in the HUD: lit up when it's ready, greyed out with a clock-hand ring while it recharges, one dot per charge."""
    cfg = CLASSES[p.cls]
    info = ABILITY_INFO[cfg["ability"]]
    ready = p.ability_charges > 0
    if p.shield_timer > 0:
        draw_glow(surface, cx, cy, r + 14, info["color"], 0.7)
    pygame.draw.circle(surface, (12, 14, 24), (cx, cy), r + 2)
    pygame.draw.circle(surface, darken(cfg["color"], 0.55) if ready else (40, 42, 54), (cx, cy), r)
    draw_ability_icon(surface, cfg["ability"], cx, cy, r * 1.05, cfg["color"] if ready else (112, 116, 130))
    if p.ability_charges < cfg["charges"] and p.ability_cd > 0:
        frac = clamp(1.0 - p.ability_cd / info["cooldown"], 0.0, 1.0)
        if frac > 0.01:
            pygame.draw.arc(surface, (255, 255, 255), pygame.Rect(cx - r - 2, cy - r - 2, 2 * r + 4, 2 * r + 4), math.pi / 2 - math.tau * frac, math.pi / 2, 3)
    if cfg["charges"] > 1:
        for i in range(cfg["charges"]):
            px = cx + (i - (cfg["charges"] - 1) / 2) * 9
            pygame.draw.circle(surface, cfg["color"] if i < p.ability_charges else (60, 62, 76), (int(px), cy + r + 7), 3)


def class_picks_needed(mode):
    return coop_count(mode) if mode and mode[0] == "coop" else 1


def draw_class_choice(surface, mode):
    """The last question: which class do you want to play? (in 2 PLAYER, each player picks one in turn)"""
    draw_title_scene(surface, 2, 60)
    draw_title(surface, 14)
    need = class_picks_needed(mode)
    who = f"PLAYER {class_pick_index + 1}:   " if need > 1 else ""
    draw_text(surface, who + "CHOOSE YOUR CLASS", font_med, WHITE, (SCREEN_WIDTH // 2, 104), center=True, outline=True)
    if mode and mode[0] == "mirror":
        note = "The whole squad shares one class."
    elif need > 1 and class_pick_index >= 1:
        note = ("Player %d's special move: %s (or B / LB on a controller)." % (class_pick_index + 1, ("ENTER or /", "Y", "NUM 0")[min(class_pick_index, 3) - 1]))
    else:
        note = "Your special move: SHIFT (or K) on the keyboard, B (or LB) on a controller."
    draw_text(surface, note, font_small, (200, 208, 226), (SCREEN_WIDTH // 2, 134), center=True)
    cards = []
    cw, ch, gap = 172, 322, 4
    x0 = (SCREEN_WIDTH - (len(CLASS_ORDER) * cw + (len(CLASS_ORDER) - 1) * gap)) // 2
    mx, my = pygame.mouse.get_pos()
    for i, key in enumerate(CLASS_ORDER):
        cfg = CLASSES[key]
        col = cfg["color"]
        r = pygame.Rect(x0 + i * (cw + gap), 160, cw, ch)
        cards.append(r)
        hover = r.collidepoint(mx, my)
        lift = 3 if hover else 0
        if hover:
            draw_glow(surface, r.centerx, r.centery, 150, col, 0.25)
        draw_panel(surface, (r.x, r.y - lift, r.width, r.height), fill=(8, 10, 22, 228), border=lighten(col, 0.1) + (255,), radius=12)
        pygame.draw.rect(surface, darken(col, 0.45), (r.x + 8, r.y + 8 - lift, cw - 16, 52), border_radius=8)
        draw_text(surface, cfg["name"], font_med, WHITE, (r.centerx, r.y + 10 - lift), center=True, outline=True)
        draw_text(surface, cfg["role"], font_tiny, lighten(col, 0.5), (r.centerx, r.y + 42 - lift), center=True)
        draw_glow(surface, r.centerx, r.y + 100 - lift, 46, col, 0.5)
        draw_ability_icon(surface, cfg["ability"], r.centerx, r.y + 100 - lift, 40, col)
        label = ABILITY_INFO[cfg["ability"]]["label"] + (f"  x{cfg['charges']}" if cfg["charges"] > 1 else "")
        draw_text(surface, label, font_hud, lighten(col, 0.4), (r.centerx, r.y + 134 - lift), center=True)
        for j, line in enumerate(cfg["lines"]):
            fnt = font_tiny if font_tiny.size(line)[0] <= cw - 10 else font_micro          # long lines use smaller letters so they fit the card
            draw_text(surface, line, fnt, (226, 230, 244), (r.centerx, r.y + 166 + j * 18 - lift), center=True)
        draw_text(surface, f"({i + 1})", font_hud, YELLOW, (r.centerx, r.bottom - 30 - lift), center=True)
        if ui_focus_visible and ui_focus_pos == (r.x, r.y):
            draw_glow(surface, r.centerx, r.centery, 160, (255, 230, 120), 0.3)
            pygame.draw.rect(surface, (255, 240, 150), (r.x - 4, r.y - 4 - lift, cw + 8, ch + 8), 3, border_radius=15)
    back = pygame.Rect(SCREEN_WIDTH // 2 - 80, 506, 160, 44)
    draw_button(surface, back, GRAY, "BACK (B)")
    return cards + [back]


run_mode = ("solo",)             # the squad / mode picked for this run (for the results screens)
run_auto_aim, run_classes = False, None       # ...and the other choices (so VS can offer a rematch)


def level_label(idx):
    if GAME_MODE == "rush":
        return f"BOSS {idx + 1}"
    return f"LEVEL {idx + 1}"


def level_complete_title(idx):
    return f"{level_label(idx)} DEFEATED" if GAME_MODE == "rush" else f"{level_label(idx)} COMPLETE"


def run_summary_line():
    """e.g. 'CAMPAIGN  -  2 PLAYERS  -  HARD  -  CRAZY' for the results screens."""
    who = "1 PLAYER" if run_mode[0] == "solo" else f"{coop_count(run_mode)} PLAYERS" if run_mode[0] == "coop" else f"MIRROR x{run_mode[1]}"
    return "  -  ".join(["DAILY CHALLENGE" if DAILY_RUN else "BOSS RUSH REMIX" if REMIX_RUN else GAME_MODE.replace("rush", "BOSS RUSH").upper(), who, dcfg()["label"]] + (["CRAZY"] if CRAZY_MODE else []) + (["FLOAT"] if FLOAT_MODE else []))


def run_detail():
    """How far you got, in words, for the results screens (and the high-score board)."""
    if GAME_MODE == "campaign":
        return f"ALL {CAMPAIGN_LEVELS} WARZONES CLEARED" if game_state in ("victory", "victory_cutscene") or victory_reached else f"Reached level {level_index + 1} of {CAMPAIGN_LEVELS}"
    if GAME_MODE == "rush":
        won = game_state in ("victory", "victory_cutscene") or victory_reached
        return f"ALL {LEVEL_COUNT} BOSSES DEFEATED  -  {fmt_time(run_frames)}" if won else f"Reached boss {level_index + 1} of {LEVEL_COUNT}  -  {fmt_time(run_frames)}"
    if horde is not None and horde_base is not None:
        pct = int(100 * horde_base.hp / horde_base.max_hp)
        return f"Wave {horde['wave']}  -  {horde['cleared']} cleared  -  " + ("base destroyed" if horde_base.state == "dead" else f"base at {pct}%")
    return f"Level {level_index + 1}"


victory_reached = False


def draw_level_complete(surface, idx):
    draw_title_scene(surface, idx % len(THEMES), 70)
    draw_glow(surface, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 40, 260, (90, 255, 140), 0.3)
    ph = 210 + 26 * len(last_bonus)
    top = SCREEN_HEIGHT // 2 - ph // 2 - 10
    draw_panel(surface, (SCREEN_WIDTH // 2 - 300, top, 600, ph), fill=(6, 14, 10, 190), border=(110, 230, 150, 255), radius=14)
    draw_text(surface, level_complete_title(idx), font_big, GREEN, (SCREEN_WIDTH // 2, top + 14), center=True, outline=True)
    y = top + 74
    for label, pts in last_bonus:
        draw_text(surface, label, font_small, (226, 232, 246), (SCREEN_WIDTH // 2 - 190, y))
        draw_text(surface, f"+{pts:,}", font_small, (255, 226, 130), (SCREEN_WIDTH // 2 + 90, y))
        y += 26
    draw_text(surface, f"SCORE   {score:,}", font_med, WHITE, (SCREEN_WIDTH // 2, y + 6), center=True, outline=True)
    if GAME_MODE == "campaign" and idx + 1 < CAMPAIGN_LEVELS:
        nxt = THEMES[stage_of(idx + 1) % len(THEMES)]
        draw_text(surface, f"Next stop: {nxt['name']}", font_small, lighten(nxt["glow"], 0.3), (SCREEN_WIDTH // 2, y + 44), center=True)
    elif GAME_MODE == "rush":
        draw_text(surface, "Next up: another boss", font_small, (255, 190, 150), (SCREEN_WIDTH // 2, y + 44), center=True)
    draw_text(surface, "Press SPACE to continue, or R to stop here and bank your score", font_small, WHITE, (SCREEN_WIDTH // 2, top + ph - 34), center=True)


def draw_end_screen(surface, message, color):
    if GAME_MODE == "campaign" and checkpoint is not None and special_run is None:         # the run is over: nothing to continue any more
        clear_checkpoint()
    surface.blit(cached(("dim", 150), lambda: _flat_surface((0, 0, 8), 150)), (0, 0))
    draw_glow(surface, SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2 - 30, 250, color, 0.3)
    draw_text(surface, message, font_title, color, (SCREEN_WIDTH // 2, 36), center=True, outline=True)
    pw = 520
    rows = (len(players) if (not MIRROR_MODE and len(players) > 1) else 1)
    ph = 218 + 28 * rows
    draw_panel(surface, (SCREEN_WIDTH // 2 - pw // 2, 140, pw, ph), fill=(6, 8, 18, 215), radius=14)
    draw_text(surface, run_summary_line(), font_tiny, (190, 198, 220), (SCREEN_WIDTH // 2, 152), center=True)
    draw_text(surface, "FINAL SCORE", font_hud, (255, 214, 120), (SCREEN_WIDTH // 2, 182), center=True)
    draw_text(surface, f"{score:,}", font_title, WHITE, (SCREEN_WIDTH // 2, 200), center=True, outline=True)
    y = 290
    if not MIRROR_MODE and len(players) > 1:
        for i, pl in enumerate(players):
            draw_text(surface, f"PLAYER {i + 1}", font_small, lighten(pl.color, 0.3), (SCREEN_WIDTH // 2 - 220, y))
            draw_text(surface, f"{pl.score:,}", font_small, WHITE, (SCREEN_WIDTH // 2 - 40, y))
            draw_text(surface, f"{pl.kills} kills", font_small, (190, 198, 220), (SCREEN_WIDTH // 2 + 110, y))
            y += 28
    else:
        draw_text(surface, f"{sum(pl.kills for pl in players)} kills", font_small, (190, 198, 220), (SCREEN_WIDTH // 2, y), center=True)
        y += 28
    draw_text(surface, run_detail(), font_small, (226, 232, 246), (SCREEN_WIDTH // 2, y + 12), center=True)
    draw_text(surface, end_screen_hint(), font_small, WHITE, (SCREEN_WIDTH // 2, 140 + ph + 22), center=True)


# ===========================================================================
# DIFFICULTY + SETTINGS (saved in a small file next to the game)
# ===========================================================================
DIFFICULTIES = ["easy", "normal", "hard", "impossible"]
DIFFICULTY_INFO = {
    "easy": {"label": "EASY", "enemy_hp": 0.75, "enemy_dmg": 0.7, "boss_hp": 0.8, "lives": 1, "drops": 0.05, "cap": -2,
             "color": (80, 190, 100), "text": "weaker enemies that hit softer, and an extra life every level"},
    "normal": {"label": "NORMAL", "enemy_hp": 1.0, "enemy_dmg": 1.0, "boss_hp": 1.0, "lives": 0, "drops": 0.0, "cap": 0,
               "color": (80, 140, 230), "text": "the game as designed"},
    "hard": {"label": "HARD", "enemy_hp": 1.3, "enemy_dmg": 1.3, "boss_hp": 1.25, "lives": -1, "drops": -0.04, "cap": 3,
             "color": (225, 80, 70), "text": "tougher enemies, bigger crowds, one less life, fewer drops"},
    # IMPOSSIBLE: enemies are 80% tougher, hit TWICE as hard and move 20% faster, bosses are 60% tougher and attack 15% more often, there's a
    # lot more of them, more are elites, almost nothing drops - and you get ONE life per level.
    "impossible": {"label": "IMPOSSIBLE", "enemy_hp": 1.8, "enemy_dmg": 2.0, "boss_hp": 1.6, "lives": -2, "drops": -0.10, "cap": 6,
                   "enemy_speed": 1.2, "boss_rate": 0.85, "elite": 0.10, "color": (170, 30, 100),
                   "text": "enemies hit twice as hard, bosses are brutal, ONE life per level, almost no drops"},
}
difficulty = "normal"


def dcfg():
    """The numbers for the difficulty you picked."""
    return DIFFICULTY_INFO[difficulty]


def settings_path():
    path = os.environ.get("IV_SAVE_PATH")
    if path:
        return path
    if "__file__" in globals():
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "iron_vanguard_save.json")
    return None                                   # (inside my test harness there is no file, so nothing is saved)


def load_save():
    path = settings_path()
    if path is None or not os.path.exists(path):
        return {}
    try:
        with open(path) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def write_save(**changes):
    """Update the save file. Anything else already in it (like future high scores) is kept."""
    path = settings_path()
    if path is None:
        return False
    data = load_save()
    data.update(changes)
    try:
        with open(path, "w") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception:
        return False                              # (a read-only folder shouldn't stop the game)


def set_difficulty(name, announce=True):
    global difficulty
    if name not in DIFFICULTY_INFO:
        return
    difficulty = name
    play_sound("ui_select")
    write_save(difficulty=name)
    if announce:
        show_notice(f"Difficulty: {dcfg()['label']}  -  {dcfg()['text']}", 320)


def cycle_difficulty(step):
    set_difficulty(DIFFICULTIES[(DIFFICULTIES.index(difficulty) + step) % len(DIFFICULTIES)])


def apply_saved_settings():
    global difficulty, AUTO_QUALITY
    data = load_save()
    if isinstance(data.get("difficulty"), str) and data["difficulty"] in DIFFICULTY_INFO:      # (isinstance first: a list or dict in a damaged file can't be looked up)
        difficulty = data["difficulty"]
    if isinstance(data.get("quality"), str) and data["quality"] in QUALITY_PARTICLES:
        AUTO_QUALITY = bool(data.get("auto_quality", True))
        set_quality(data["quality"], quiet=True)
    global sound_on, master_volume
    if isinstance(data.get("sound_on"), bool):
        sound_on = data["sound_on"]
    global show_damage_numbers
    if isinstance(data.get("damage_numbers"), bool):
        show_damage_numbers = data["damage_numbers"]
    global music_on
    if isinstance(data.get("music"), bool):
        music_on = data["music"]
    global auto_fire_on, auto_switch
    if isinstance(data.get("auto_fire"), bool):
        auto_fire_on = data["auto_fire"]
    if isinstance(data.get("auto_switch"), bool):
        auto_switch = data["auto_switch"]
    global checkpoint
    checkpoint = clean_checkpoint(data.get("checkpoint"))
    raw_levels = data.get("custom_levels")                         # your LEVEL BUILDER levels
    for i in range(BUILD_SLOTS):
        custom_levels[i] = clean_custom(raw_levels[i]) if isinstance(raw_levels, list) and i < len(raw_levels) else None
    load_missions(data)
    if isinstance(data.get("trophies"), list):                     # (only names we know; anything else in the file is ignored)
        trophies.clear()
        trophies.update(t for t in data["trophies"] if isinstance(t, str) and t in TROPHY_NAMES)
    if isinstance(data.get("volume"), (int, float)) and not isinstance(data.get("volume"), bool):
        master_volume = round(clamp(float(data["volume"]), 0.0, 1.0), 2)
    global last_name
    hs = data.get("highscores")
    if isinstance(hs, dict):
        for m in GAME_MODES:
            highscores[m] = clean_board(hs.get(m))
    if isinstance(data.get("last_name"), str):
        last_name = clean_name(data["last_name"]) or "PLAYER"
    saved_looks = data.get("appearance")
    if isinstance(saved_looks, list):
        for i in range(min(4, len(saved_looks))):
            appearance[i] = clean_look(saved_looks[i])
    c = data.get("controller")
    if isinstance(c, dict):                                    # (every value is checked, so a damaged file can't break anything)
        b = c.get("bindings")
        if isinstance(b, dict):
            for action, _name in PAD_ACTIONS:
                lst = b.get(action)
                if isinstance(lst, list) and lst and all(isinstance(x, str) and x in PAD_BUTTON_LABELS for x in lst):
                    pad_cfg["bindings"][action] = list(dict.fromkeys(lst))
        if isinstance(c.get("swap_sticks"), bool):
            pad_cfg["swap_sticks"] = c["swap_sticks"]
        if isinstance(c.get("deadzone"), (int, float)) and not isinstance(c.get("deadzone"), bool):
            pad_cfg["deadzone"] = round(clamp(float(c["deadzone"]), DEADZONE_MIN, DEADZONE_MAX), 2)
        if c.get("rumble") in RUMBLE_LEVELS:
            pad_cfg["rumble"] = c["rumble"]
        for act in ("ability", "drone", "bomb", "inventory", "mech"):           # (a newer action never steals a button you set up yourself)
            used = {btn for other, lst in pad_cfg["bindings"].items() if other != act for btn in lst}
            free = [btn for btn in pad_cfg["bindings"][act] if btn not in used]
            if not free:
                free = [btn for btn in ("lb", "y", "b", "l3", "r3", "back", "rb", "x", "lt") if btn not in used][:1]
            pad_cfg["bindings"][act] = free


# ===========================================================================
# CONTROLLERS (Xbox / PlayStation / Switch style pads)
# ===========================================================================
try:
    from pygame._sdl2 import controller as _sdl_controller        # the standard "game controller" layout, whatever pad you plug in
    _sdl_controller.init()
except Exception:
    _sdl_controller = None
try:
    pygame.joystick.init()
except Exception:
    pass

PAD_BUTTONS = {"a": "CONTROLLER_BUTTON_A", "b": "CONTROLLER_BUTTON_B", "x": "CONTROLLER_BUTTON_X", "y": "CONTROLLER_BUTTON_Y",
               "back": "CONTROLLER_BUTTON_BACK", "start": "CONTROLLER_BUTTON_START", "l3": "CONTROLLER_BUTTON_LEFTSTICK",
               "r3": "CONTROLLER_BUTTON_RIGHTSTICK", "lb": "CONTROLLER_BUTTON_LEFTSHOULDER", "rb": "CONTROLLER_BUTTON_RIGHTSHOULDER",
               "up": "CONTROLLER_BUTTON_DPAD_UP", "down": "CONTROLLER_BUTTON_DPAD_DOWN", "left": "CONTROLLER_BUTTON_DPAD_LEFT",
               "right": "CONTROLLER_BUTTON_DPAD_RIGHT"}
RAW_PAD_BUTTONS = {"a": 0, "b": 1, "x": 2, "y": 3, "lb": 4, "rb": 5, "back": 6, "start": 7, "l3": 8, "r3": 9}
# The controller settings you can change on the CONTROLLER SETTINGS screen (they are saved in the save file).
PAD_DEFAULTS = {"bindings": {"jump": ["a"], "shoot": ["rt", "x", "rb"], "ability": ["b", "lb"], "drone": ["y"], "bomb": ["lt"], "inventory": ["back"], "mech": ["r3"], "pause": ["start"]},
                "swap_sticks": False, "deadzone": 0.22, "rumble": "normal"}
pad_cfg = json.loads(json.dumps(PAD_DEFAULTS))           # our own copy, which the settings screen changes
PAD_ACTIONS = [("jump", "JUMP / FLY"), ("shoot", "SHOOT"), ("ability", "ABILITY"), ("drone", "DRONE GUN"), ("bomb", "SUPER BOMB"), ("inventory", "INVENTORY"), ("mech", "EXIT MECH"), ("pause", "PAUSE")]
PAD_BUTTON_LABELS = {"a": "A", "b": "B", "x": "X", "y": "Y", "lb": "LB", "rb": "RB", "lt": "LT", "rt": "RT",
                     "back": "BACK", "start": "START", "l3": "L3", "r3": "R3"}      # (PlayStation: A = Cross, B = Circle, X = Square, Y = Triangle)
RUMBLE_LEVELS = {"off": 0.0, "normal": 1.0, "strong": 1.7}
DEADZONE_MIN, DEADZONE_MAX = 0.05, 0.40


def _deadzone(x, y):
    dz = pad_cfg["deadzone"]
    m = math.hypot(x, y)
    if m < dz:
        return 0.0, 0.0
    k = (min(m, 1.0) - dz) / (1 - dz) / m
    return x * k, y * k


class Pad:
    """One game controller: sticks, triggers, buttons, D-pad and rumble, in a standard layout."""

    def __init__(self, index):
        self.index = index
        self.ctrl = None
        self.joy = None
        self.name = "Controller"
        if _sdl_controller is not None and _sdl_controller.is_controller(index):
            self.ctrl = _sdl_controller.Controller(index)
            self.name = getattr(self.ctrl, "name", "Controller") or "Controller"
        else:                                          # an unusual pad: use the plain joystick layout (best effort)
            self.joy = pygame.joystick.Joystick(index)
            self.joy.init()
            self.name = self.joy.get_name()
        self.down, self.prev = set(), set()
        self.lx = self.ly = self.rx = self.ry = self.lt = self.rt = 0.0
        self.active = False
        self.changed = False          # True on frames where something about the pad changed (a new press, a stick moved)
        self.raw = (0.0, 0.0, 0.0, 0.0)                    # the sticks before the dead zone (for the live view)
        self.mx = self.my = self.ax = self.ay = 0.0        # the MOVE stick and the AIM stick (the left / right ones, unless swapped)
        self.rep = {"up": 0, "down": 0, "left": 0, "right": 0}      # for holding a direction in the menus

    def is_attached(self):
        try:
            if self.ctrl is not None:
                return bool(self.ctrl.attached())
            return bool(self.joy.get_init())
        except Exception:
            return False

    def poll(self):
        self.prev = self.down
        down = set()
        lx = ly = rx = ry = lt = rt = 0.0
        try:
            if self.ctrl is not None:
                c = self.ctrl
                ax = lambda n: c.get_axis(getattr(pygame, n)) / 32767.0
                lx, ly = ax("CONTROLLER_AXIS_LEFTX"), ax("CONTROLLER_AXIS_LEFTY")
                rx, ry = ax("CONTROLLER_AXIS_RIGHTX"), ax("CONTROLLER_AXIS_RIGHTY")
                lt, rt = max(0.0, ax("CONTROLLER_AXIS_TRIGGERLEFT")), max(0.0, ax("CONTROLLER_AXIS_TRIGGERRIGHT"))
                for name, const in PAD_BUTTONS.items():
                    if c.get_button(getattr(pygame, const)):
                        down.add(name)
            else:
                j = self.joy
                na, nb = j.get_numaxes(), j.get_numbuttons()
                gax = lambda i: j.get_axis(i) if i < na else 0.0
                lx, ly, rx, ry = gax(0), gax(1), gax(2), gax(3)
                for name, idx in RAW_PAD_BUTTONS.items():
                    if idx < nb and j.get_button(idx):
                        down.add(name)
                if j.get_numhats() > 0:
                    hx, hy = j.get_hat(0)
                    if hx < 0: down.add("left")
                    if hx > 0: down.add("right")
                    if hy > 0: down.add("up")
                    if hy < 0: down.add("down")
        except Exception:
            pass
        old = (self.lx, self.ly, self.rx, self.ry)
        self.lx, self.ly = _deadzone(lx, ly)
        self.rx, self.ry = _deadzone(rx, ry)
        self.lt, self.rt = lt, rt
        self.raw = (lx, ly, rx, ry)
        if pad_cfg["swap_sticks"]:
            self.mx, self.my, self.ax, self.ay = self.rx, self.ry, self.lx, self.ly
        else:
            self.mx, self.my, self.ax, self.ay = self.lx, self.ly, self.rx, self.ry
        if lt > 0.45:
            down.add("lt")
        if rt > 0.45:
            down.add("rt")
        self.down = down
        self.changed = down != self.prev or any(abs(a - b) > 0.04 for a, b in zip(old, (self.lx, self.ly, self.rx, self.ry)))
        self.active = bool(down) or abs(self.lx) + abs(self.ly) + abs(self.rx) + abs(self.ry) > 0.0

    def pressed(self, name):
        return name in self.down and name not in self.prev

    def rumble(self, strength, ms=200):
        strength = min(1.0, strength * RUMBLE_LEVELS[pad_cfg["rumble"]])
        if strength <= 0:
            return                                                 # rumble is switched off
        try:
            if self.ctrl is not None:
                self.ctrl.rumble(strength, strength, int(ms))
        except Exception:
            pass


pads = []                    # the controllers that are plugged in (in the order they were found)
input_mode = "kbm"           # "pad" or "kbm": whichever you touched last decides how you aim
frame_counter = 0


def refresh_pads():
    """Look for controllers that were plugged in or pulled out. Returns the ones that just disappeared."""
    gone = []
    try:
        count = _sdl_controller.get_count() if _sdl_controller is not None else pygame.joystick.get_count()
    except Exception:
        return gone
    for pad in pads[:]:
        if not pad.is_attached():
            pads.remove(pad)
            gone.append(pad)
            show_notice("Controller disconnected", 240)
    have = {pad.index for pad in pads}
    for i in range(count):
        if i not in have:
            try:
                pads.append(Pad(i))
                show_notice("Controller connected: " + pads[-1].name, 240)
            except Exception:
                pass
    return gone


def assign_pads():
    """Controller 1 plays Player 1, controller 2 plays Player 2. In Mirror modes controller 1 drives the whole squad."""
    for i, p in enumerate(players):
        if MIRROR_MODE:
            p.pad = pads[0] if pads else None
        else:
            p.pad = pads[i] if i < len(pads) else None


def pad_owner(pad):
    for p in players:
        if p.pad is pad:
            return p
    return None


def pad_keys_down():
    """The keyboard keys that the controllers are pressing right now - so the rest of the game can't tell the difference."""
    out = set()
    for p in players:
        pad = p.pad
        if pad is None:
            continue
        c = p.controls
        if pad.mx < -0.35 or "left" in pad.down:
            out.add(c["left"])
        if pad.mx > 0.35 or "right" in pad.down:
            out.add(c["right"])
        if any(b in pad.down for b in pad_cfg["bindings"]["jump"]):
            out.add(c["jump"][0])
        if p.can_fly() and (pad.my < -0.5 or "up" in pad.down):
            out.add(c["jump"][0])                                # FLYING (flight pack, or FLOAT + jetpack): the move stick UP = fly up (down = fly down, sideways = move)
        if (pad.my > 0.5 or "down" in pad.down) and c.get("down"):
            out.add(c["down"][0])
        if any(b in pad.down for b in pad_cfg["bindings"]["shoot"]):
            out.add(c["shoot"][0])
    return out


class InputKeys:
    """Looks like pygame's key state, but also counts what the controllers are pressing."""

    def __init__(self, base, extra):
        self.base, self.extra = base, extra

    def __getitem__(self, k):
        return bool(self.base[k]) or k in self.extra


def _key_event(key):
    return pygame.event.Event(pygame.KEYDOWN, key=key, synthetic=True)


def pad_events():
    """Turn controller button presses into the same events the keyboard makes (jump, pause, menu moves...)."""
    global input_mode, ui_focus_visible, pad_capture
    evs = []
    for pad in pads:
        pad.poll()
        if pad.active and pad.changed:          # (only a NEW press / stick movement counts, so holding a stick steady doesn't beat the mouse)
            input_mode = "pad"
        if game_state in ("playing", "prize_room"):
            owner = pad_owner(pad)
            if owner is not None:
                if any(pad.pressed(b) for b in pad_cfg["bindings"]["jump"]):
                    evs.append(_key_event(owner.controls["jump"][0]))
                if game_state == "playing" and any(pad.pressed(b) for b in pad_cfg["bindings"]["ability"]):
                    evs.append(_key_event(owner.controls["ability"][0]))
                if game_state == "playing" and any(pad.pressed(b) for b in pad_cfg["bindings"]["drone"]):
                    evs.append(_key_event(owner.controls["drone"][0]))
                if game_state == "playing" and owner.controls.get("bomb") and any(pad.pressed(b) for b in pad_cfg["bindings"].get("bomb", [])):
                    evs.append(_key_event(owner.controls["bomb"][0]))
                for act in ("inventory", "mech"):
                    if game_state == "playing" and owner.controls.get(act) and any(pad.pressed(b) for b in pad_cfg["bindings"].get(act, [])):
                        evs.append(_key_event(owner.controls[act][0]))
                if game_state == "prize_room" and any(pad.pressed(b) for b in pad_cfg["bindings"]["shoot"]):
                    evs.append(_key_event(owner.controls["shoot"][0]))
            if any(pad.pressed(b) for b in pad_cfg["bindings"]["pause"]):
                evs.append(_key_event(pygame.K_p))
            continue
        if game_state == "pad_settings" and pad_capture is not None:         # waiting for you to press the button you want
            for btn in PAD_BUTTON_LABELS:
                if pad.pressed(btn):
                    set_binding(pad_capture, btn)
                    play_sound("ui_select")
                    show_notice(f"{dict(PAD_ACTIONS)[pad_capture]}: {PAD_BUTTON_LABELS[btn]}", 200)
                    pad_capture = None
                    break
            continue
        for name, key in (("up", pygame.K_UP), ("down", pygame.K_DOWN), ("left", pygame.K_LEFT), ("right", pygame.K_RIGHT)):
            held = (name in pad.down or (name == "up" and pad.ly < -0.5) or (name == "down" and pad.ly > 0.5)
                    or (name == "left" and pad.lx < -0.5) or (name == "right" and pad.lx > 0.5))
            if held:
                pad.rep[name] += 1
                n = pad.rep[name]
                if n == 1 or (n > 18 and (n - 18) % 6 == 0):          # one step, then it repeats while you hold it
                    evs.append(_key_event(key))
            else:
                pad.rep[name] = 0
        if pad.pressed("a"):
            evs.append(_key_event(pygame.K_RETURN))
        if pad.pressed("b"):
            evs.append(_key_event(pygame.K_b))
        if pad.pressed("start") or (game_state == "paused" and any(pad.pressed(b) for b in pad_cfg["bindings"]["pause"])):
            evs.append(_key_event(pygame.K_p if game_state == "paused" else pygame.K_b if game_state in ("pad_settings", "sound_test", "customize", "highscores") else pygame.K_SPACE))
        if game_state == "inventory" and any(pad.pressed(b) for b in pad_cfg["bindings"].get("inventory", [])):
            evs.append(_key_event(pygame.K_ESCAPE))       # (the inventory button closes it again)
        if game_state == "inventory" and pad.pressed("y"):
            evs.append(_key_event(pygame.K_u))            # (Y upgrades the highlighted gun)
        if pad.pressed("back") and game_state in ("level_complete", "victory", "defeat"):
            evs.append(_key_event(pygame.K_r))             # (Back = "return to the menu" on those screens)
        if game_state == "menu":
            if pad.pressed("lb"):
                evs.append(_key_event(pygame.K_q))
            if pad.pressed("rb"):
                evs.append(_key_event(pygame.K_e))
    return evs


# ===========================================================================
# MENU FOCUS (arrow keys / D-pad move a highlight, Enter / A presses it) and the PAUSE menu
# ===========================================================================
UI_NAV_KEYS = (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT, pygame.K_RETURN, pygame.K_KP_ENTER)
ui_focus = 0                  # which button is highlighted
ui_focus_visible = False      # (the frame only shows once you use the arrow keys / a controller)
ui_focus_pos = None
ui_last_state = None
diff_buttons = []
ctrl_button = None
custom_button = None
padset_rects = []
pad_capture = None            # the action that is waiting for you to press a controller button (or None)
pad_capture_timer = 0
pad_settings_return = "menu"
pause_backdrop = None
pause_return = "playing"
pause_buttons = []
pause_show_controls = False


def ui_rects_now():
    if game_state == "menu":
        return list(menu_buttons or []) + list(diff_buttons or []) + ([ctrl_button] if ctrl_button is not None else []) + ([custom_button] if custom_button is not None else []) + ([scores_button] if scores_button is not None else []) + [b for b in (train_button, builder_button) if b is not None]
    if game_state == "aim_choice":
        return list(choice_buttons or [])
    if game_state == "crazy_choice":
        return list(crazy_buttons or [])
    if game_state == "class_choice":
        return list(class_buttons or [])
    if game_state == "mode_choice":
        return list(mode_buttons or [])
    if game_state == "paused":
        return list(pause_buttons or [])
    if game_state == "pad_settings":
        return list(padset_rects or [])
    if game_state == "sound_test":
        return [it["rect"] for it in soundtest_layout()]
    if game_state == "customize":
        return custom_rects()
    if game_state == "highscores":
        return scores_rects()
    if game_state == "shop":
        return list(shop_buttons or [])
    return []


def ui_move(rects, idx, key):
    """Menu movement the way most games do it: left / right stay in the same row; up / down go to the nearest row
    above / below and pick the button in it that is closest sideways."""
    cx, cy = rects[idx].center
    cands = [(j, r.centerx - cx, r.centery - cy) for j, r in enumerate(rects) if j != idx]
    if key in (pygame.K_LEFT, pygame.K_RIGHT):
        sign = -1 if key == pygame.K_LEFT else 1
        same_row = [(abs(dx), j) for j, dx, dy in cands if abs(dy) <= 12 and dx * sign > 4]
        if same_row:
            return min(same_row)[1]
        return idx
    sign = -1 if key == pygame.K_UP else 1
    beyond = [(abs(dy), abs(dx), j) for j, dx, dy in cands if dy * sign > 12]
    if not beyond:
        return idx
    nearest_row = min(b[0] for b in beyond)
    row = [(adx, j) for ady, adx, j in beyond if ady - nearest_row <= 12]
    return min(row)[1]


def ui_key(key, loop_events):
    """Arrow keys / D-pad move the highlight; Enter / A presses the highlighted button (the first press just shows the highlight)."""
    global ui_focus, ui_focus_visible
    rects = ui_rects_now()
    if not rects:
        return
    ui_focus = int(clamp(ui_focus, 0, len(rects) - 1))
    if not ui_focus_visible:                  # the very first press only shows the highlight (so nothing happens by surprise)
        ui_focus_visible = True
        return
    if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        loop_events.append(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=rects[ui_focus].center, synthetic=True))
        return
    new_focus = ui_move(rects, ui_focus, key)
    if new_focus != ui_focus:
        play_sound("ui_move")
    ui_focus = new_focus


def enter_pause():
    global game_state, pause_backdrop, pause_return, pause_show_controls, ui_focus, ui_focus_visible
    if game_state not in ("playing", "prize_room"):
        return
    pause_return = game_state
    pause_backdrop = screen.copy()
    pause_show_controls = False
    ui_focus, ui_focus_visible = 0, True
    game_state = "paused"


def leave_pause():
    global game_state
    game_state = pause_return


def pause_action(i):
    global pause_show_controls, AUTO_QUALITY
    if i == 0:
        leave_pause()
    elif i == 1:
        AUTO_QUALITY = False
        set_quality("low" if QUALITY == "high" else "high")
    elif i == 2:
        toggle_sound()
    elif i == 3:
        pause_show_controls = True
    elif i == 4:
        open_pad_settings("paused")
    elif i == 5:
        open_sound_test("paused")
    elif i == 6:
        leave_pause()
        return_to_menu()


def pause_click(pos):
    global pause_show_controls
    if pause_show_controls:
        pause_show_controls = False
        return
    for i, r in enumerate(pause_buttons):
        if r.collidepoint(pos):
            if i == 2 and audio_ready and sound_on:              # click the left / right end of the SOUND row for quieter / louder
                if pos[0] < r.x + r.width // 4:
                    volume_step(-0.1)
                    return
                if pos[0] > r.right - r.width // 4:
                    volume_step(0.1)
                    return
            pause_action(i)
            return


def paused_key(key):
    global ui_focus, ui_focus_visible, pause_show_controls
    ui_focus_visible = True
    if pause_show_controls:
        pause_show_controls = False
        return
    if key in (pygame.K_p, pygame.K_b, pygame.K_ESCAPE, pygame.K_BACKSPACE):
        leave_pause()
        return
    n = max(1, len(pause_buttons))
    if key == pygame.K_UP:
        ui_focus = (ui_focus - 1) % n
        play_sound("ui_move")
    elif key == pygame.K_DOWN:
        ui_focus = (ui_focus + 1) % n
        play_sound("ui_move")
    elif key in (pygame.K_LEFT, pygame.K_RIGHT) and ui_focus == 1:
        pause_action(1)
    elif key in (pygame.K_LEFT, pygame.K_RIGHT) and ui_focus == 2:
        volume_step(-0.1 if key == pygame.K_LEFT else 0.1)
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        pause_action(ui_focus)


def draw_controls_help(surface):
    draw_panel(surface, (50, 40, SCREEN_WIDTH - 100, 520), fill=(8, 10, 22, 252), radius=14)
    draw_text(surface, "CONTROLS", font_big, WHITE, (SCREEN_WIDTH // 2, 48), center=True, outline=True)
    cols = [("PLAYER 1", BLUE), ("PLAYER 2", CYAN_P2), ("PLAYER 3", MIRROR_COLORS[2]), ("PLAYER 4", MIRROR_COLORS[3])]
    rows = [("MOVE", ["A / D", "ARROW KEYS", "F / H", "NUM 4 / 6"]), ("JUMP", ["SPACE or W", "R-SHIFT", "T", "NUM 8"]),
            ("SHOOT", ["J or CLICK", "R-CTRL", "E", "NUM 5"]), ("AIM", ["MOUSE (or auto)", "automatic", "automatic", "automatic"]),
            ("SPECIAL MOVE", ["SHIFT or K", "ENTER or /", "Y", "NUM 0"]), ("DRONE GUN", ["Q", ". (period)", "U", "NUM ."]),
            ("SUPER BOMB", ["I", ", (comma)", "O", "NUM 7"]), ("INVENTORY", ["C", "; (semicolon)", "6", "NUM +"]),
            ("EXIT MECH", ["X", "' (quote)", "7", "NUM -"])]
    x_label, x0, cw = 66, 226, 150
    for i, (name, col) in enumerate(cols):
        draw_text(surface, name, font_hud, lighten(col, 0.3), (x0 + i * cw + cw // 2 - 6, 112), center=True, outline=True)
    for r, (label, vals) in enumerate(rows):
        y = 136 + r * 19
        draw_text(surface, label, font_small, (255, 214, 120), (x_label, y))
        for i, v in enumerate(vals):
            draw_text(surface, v, font_small, (226, 232, 246), (x0 + i * cw + cw // 2 - 6, y), center=True)
    draw_text(surface, "Players 3 and 4 are for the 3 PLAYER and 4 PLAYER modes. Double-tap jump in mid-air to double jump; hold it with a jetpack to fly.", font_tiny, (190, 198, 220), (SCREEN_WIDTH // 2, 312), center=True)
    pygame.draw.line(surface, (70, 80, 110), (66, 332), (SCREEN_WIDTH - 66, 332), 1)
    draw_text(surface, "CONTROLLER", font_hud, (255, 214, 120), (66, 340))
    pad = ["Left stick or D-pad: move", "A: jump (hold with a jetpack to fly)", "RT, X or RB: shoot", "Right stick: aim",
           "B or LB: your special move", "Y: drone guns,   LT: SUPER BOMB", "Back: inventory,   R3: exit mech,   Start: pause", "Menus: D-pad / stick + A,   B = back"]
    for i, line in enumerate(pad):
        draw_text(surface, line, font_small, (226, 232, 246), (66 + (i // 4) * 400, 368 + (i % 4) * 24))
    draw_text(surface, "Controller 1 plays Player 1, controller 2 plays Player 2, and so on up to 4.   Change buttons in CONTROLLER SETTINGS.", font_tiny, (190, 198, 220), (SCREEN_WIDTH // 2, 474), center=True)
    pygame.draw.line(surface, (70, 80, 110), (66, 494), (SCREEN_WIDTH - 66, 494), 1)
    draw_text(surface, "P or Esc: pause    TAB: speed (FPS)    G: graphics HIGH / LOW    M: sound on / off    F11: fullscreen", font_tiny, (226, 232, 246), (SCREEN_WIDTH // 2, 502), center=True)
    draw_text(surface, "Press any button to go back", font_small, (190, 198, 220), (SCREEN_WIDTH // 2, 526), center=True)


def draw_pause(surface):
    global pause_buttons
    if pause_backdrop is not None:
        surface.blit(pause_backdrop, (0, 0))
    surface.blit(cached(("dim", 165), lambda: _flat_surface((0, 0, 10), 165)), (0, 0))
    if pause_show_controls:
        pause_buttons = []
        draw_controls_help(surface)
        return
    if special_run is None and GAME_MODE != "vs":
        draw_missions_panel(surface, 14, 150, 226)                # (your daily missions, on the left)
    th = theme_for(current_level)
    draw_panel(surface, (SCREEN_WIDTH // 2 - 200, 28, 400, 548), fill=(8, 10, 22, 228), border=lighten(th["glow"], 0.1) + (255,), radius=14)
    draw_text(surface, "PAUSED", font_title, WHITE, (SCREEN_WIDTH // 2, 32), center=True, outline=True)
    draw_text(surface, f"Level {level_index + 1}: {th['name']}   -   {dcfg()['label']}", font_small, lighten(th["glow"], 0.3), (SCREEN_WIDTH // 2, 112), center=True)
    labels = ["RESUME", f"GRAPHICS: {QUALITY.upper()}", f"SOUND: {sound_status_text()}", "CONTROLS", "CONTROLLER SETTINGS", "SOUND TEST", "QUIT TO MENU"]
    colors = [GREEN, BLUE, (200, 150, 50) if audio_ready else (90, 90, 100), PURPLE, (70, 160, 170), (200, 130, 60), (200, 70, 70)]
    rects = []
    for i, (lab, col) in enumerate(zip(labels, colors)):
        r = pygame.Rect(SCREEN_WIDTH // 2 - 170, 144 + i * 56, 340, 46)
        rects.append(r)
        draw_button(surface, r, col, lab, text_dy=-12)
    pause_buttons = rects
    draw_text(surface, "P, Esc or Start: resume.   Left / Right: volume.   A: auto-switch " + ("ON" if auto_switch else "OFF"), font_tiny, (190, 198, 220), (SCREEN_WIDTH // 2, 548), center=True)


# ===========================================================================
# CONTROLLER SETTINGS screen
# ===========================================================================
PADSET_ROWS = ["jump", "shoot", "ability", "drone", "bomb", "inventory", "mech", "pause", "sticks", "deadzone", "rumble", "reset", "back"]


def binding_text(action):
    return " / ".join(PAD_BUTTON_LABELS[b] for b in pad_cfg["bindings"][action])


def save_pad_cfg():
    write_save(controller=pad_cfg)


def set_binding(action, button):
    """Make `button` do `action`. If another action was using that button it loses it - and if that leaves it with
    nothing, it gets the button this action used to have (so nothing is ever left unbound)."""
    b = pad_cfg["bindings"]
    old = list(b[action])
    for other in b:
        if other != action and button in b[other]:
            remaining = [x for x in b[other] if x != button]
            b[other] = remaining if remaining else old
    b[action] = [button]
    save_pad_cfg()


def adjust_deadzone(step):
    pad_cfg["deadzone"] = round(clamp(pad_cfg["deadzone"] + step, DEADZONE_MIN, DEADZONE_MAX), 2)
    save_pad_cfg()


def cycle_rumble(step=1):
    order = ["off", "normal", "strong"]
    pad_cfg["rumble"] = order[(order.index(pad_cfg["rumble"]) + step) % len(order)]
    save_pad_cfg()
    for pad in pads:
        pad.rumble(0.8, 250)                       # a little buzz so you can feel the new strength


def reset_pad_cfg():
    global pad_cfg
    fresh_cfg = json.loads(json.dumps(PAD_DEFAULTS))
    pad_cfg.clear()
    pad_cfg.update(fresh_cfg)
    save_pad_cfg()


def open_pad_settings(return_to):
    global game_state, pad_settings_return, pad_capture, ui_focus, ui_focus_visible
    pad_settings_return = return_to
    pad_capture = None
    ui_focus, ui_focus_visible = 0, True
    game_state = "pad_settings"


def close_pad_settings():
    global game_state, pad_capture
    pad_capture = None
    game_state = pad_settings_return


def padset_activate(i, side=0):
    """Do what row i does. side = -1 / +1 for Left / Right (or clicking the left / right end of a row)."""
    global pad_capture, pad_capture_timer
    row = PADSET_ROWS[i]
    if row in ("jump", "shoot", "ability", "drone", "bomb", "inventory", "mech", "pause"):
        if side == 0:
            pad_capture, pad_capture_timer = row, 600              # now press the button you want (Esc cancels)
    elif row == "sticks":
        pad_cfg["swap_sticks"] = not pad_cfg["swap_sticks"]
        save_pad_cfg()
    elif row == "deadzone":
        if side == 0:                                              # Enter / A: step up, and wrap round at the top
            nxt = pad_cfg["deadzone"] + 0.03
            pad_cfg["deadzone"] = DEADZONE_MIN if nxt > DEADZONE_MAX + 0.001 else round(nxt, 2)
            save_pad_cfg()
        else:
            adjust_deadzone(0.03 * side)
    elif row == "rumble":
        cycle_rumble(side or 1)
    elif row == "reset":
        reset_pad_cfg()
        show_notice("Controller settings reset to the defaults", 200)
    elif row == "back":
        close_pad_settings()


def padset_key(key):
    global ui_focus, pad_capture
    if pad_capture is not None:
        if key == pygame.K_ESCAPE:
            pad_capture = None
            show_notice("Cancelled", 120)
        return
    n = len(PADSET_ROWS)
    if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_BACKSPACE):
        close_pad_settings()
    elif key == pygame.K_UP:
        ui_focus = (ui_focus - 1) % n
        play_sound("ui_move")
    elif key == pygame.K_DOWN:
        ui_focus = (ui_focus + 1) % n
        play_sound("ui_move")
    elif key == pygame.K_LEFT:
        padset_activate(ui_focus, -1)
    elif key == pygame.K_RIGHT:
        padset_activate(ui_focus, 1)
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        padset_activate(ui_focus, 0)


def padset_click(pos):
    global pad_capture, ui_focus
    if pad_capture is not None:
        pad_capture = None
        return
    for i, r in enumerate(padset_rects):
        if r.collidepoint(pos):
            ui_focus = i
            side = 0
            if PADSET_ROWS[i] in ("deadzone", "rumble"):           # click the left / right end to go down / up
                side = -1 if pos[0] < r.x + r.width // 4 else 1 if pos[0] > r.right - r.width // 4 else 0
            padset_activate(i, side)
            return


def draw_pad_visual(surface, x0, y0):
    """A live picture of the controller: sticks (with the dead zone ring), triggers and buttons light up as you use them."""
    draw_panel(surface, (x0, y0, 300, 340), fill=(8, 12, 26, 235), radius=12)
    draw_text(surface, "LIVE VIEW", font_hud, (255, 214, 120), (x0 + 150, y0 + 8), center=True)
    pad = pads[0] if pads else None
    if pad is None:
        for i, line in enumerate(("No controller found.", "Plug one in (or turn it on),", "and it will show up here.")):
            draw_text(surface, line, font_small, (200, 208, 226), (x0 + 150, y0 + 120 + i * 26), center=True)
        return
    draw_text(surface, pad.name[:34], font_tiny, (170, 180, 205), (x0 + 150, y0 + 32), center=True)
    dz = pad_cfg["deadzone"]
    roles = ("AIM", "MOVE") if pad_cfg["swap_sticks"] else ("MOVE", "AIM")
    for cx, label, role, (sx, sy) in ((x0 + 80, "LEFT STICK", roles[0], pad.raw[0:2]), (x0 + 220, "RIGHT STICK", roles[1], pad.raw[2:4])):
        cy, r = y0 + 108, 46
        pygame.draw.circle(surface, (26, 30, 46), (cx, cy), r)
        pygame.draw.circle(surface, (96, 106, 140), (cx, cy), r, 2)
        pygame.draw.circle(surface, (150, 110, 60), (cx, cy), max(2, int(r * dz)), 1)                 # the dead zone
        live = math.hypot(sx, sy) > dz
        pygame.draw.circle(surface, (120, 255, 150) if live else (200, 204, 214), (int(cx + clamp(sx, -1, 1) * r * 0.9), int(cy + clamp(sy, -1, 1) * r * 0.9)), 6)
        draw_text(surface, f"{label}", font_tiny, (200, 208, 226), (cx, y0 + 160), center=True, shadow=False)
        draw_text(surface, role, font_tiny, (120, 255, 150) if role == "MOVE" else (255, 200, 120), (cx, y0 + 175), center=True, shadow=False)
    for tx, name, val in ((x0 + 26, "LT", pad.lt), (x0 + 166, "RT", pad.rt)):
        draw_bar(surface, tx, y0 + 202, 108, 10, val, (120, 200, 255))
        draw_text(surface, name, font_tiny, (200, 208, 226), (tx + 54, y0 + 215), center=True, shadow=False)
    spots = {"lb": (40, 246), "rb": (260, 246), "back": (110, 246), "start": (190, 246),
             "up": (60, 292), "down": (60, 322), "left": (45, 307), "right": (75, 307),
             "y": (240, 282), "a": (240, 326), "x": (218, 304), "b": (262, 304), "l3": (115, 307), "r3": (185, 307)}
    for name, (bx, by) in spots.items():
        lit = name in pad.down
        wide = name in ("lb", "rb", "back", "start")
        rad = 13 if len(name) == 1 else 12 if name in ("l3", "r3") else 9 if name in ("up", "down", "left", "right") else 15
        col = (255, 226, 110) if lit else (44, 50, 72)
        if wide:
            pygame.draw.rect(surface, col, (x0 + bx - 24, y0 + by - 11, 48, 22), border_radius=8)
            pygame.draw.rect(surface, (110, 120, 150), (x0 + bx - 24, y0 + by - 11, 48, 22), 1, border_radius=8)
        else:
            pygame.draw.circle(surface, col, (x0 + bx, y0 + by), rad)
            pygame.draw.circle(surface, (110, 120, 150), (x0 + bx, y0 + by), rad, 1)
        if name in PAD_BUTTON_LABELS:
            draw_text(surface, PAD_BUTTON_LABELS[name], font_tiny, (20, 22, 30) if lit else (200, 208, 226), (x0 + bx, y0 + by - 7), center=True, shadow=False)


def draw_pad_settings(surface):
    global padset_rects
    if pad_settings_return == "paused" and pause_backdrop is not None:
        surface.blit(pause_backdrop, (0, 0))
        surface.blit(cached(("dim", 190), lambda: _flat_surface((0, 0, 10), 190)), (0, 0))
    else:
        draw_title_scene(surface, 5, 140)
    draw_panel(surface, (36, 30, SCREEN_WIDTH - 72, 540), fill=(8, 10, 22, 245), radius=14)
    draw_text(surface, "CONTROLLER SETTINGS", font_big, WHITE, (SCREEN_WIDTH // 2, 38), center=True, outline=True)
    names = dict(PAD_ACTIONS)
    rects = []
    for i, row in enumerate(PADSET_ROWS):
        r = pygame.Rect(60, 84 + i * 35, 450, 31)
        rects.append(r)
        if row in names:
            waiting = pad_capture == row
            label = f"{names[row]}:   " + ("press a button..." if waiting else binding_text(row))
            col = (230, 200, 60) if waiting else (80, 140, 230)
        elif row == "sticks":
            label = "STICKS:   " + ("SWAPPED (move with right)" if pad_cfg["swap_sticks"] else "STANDARD (move with left)")
            col = PURPLE
        elif row == "deadzone":
            label = f"DEAD ZONE:   <   {int(round(pad_cfg['deadzone'] * 100))}%   >"
            col = PURPLE
        elif row == "rumble":
            label = f"RUMBLE:   {pad_cfg['rumble'].upper()}"
            col = PURPLE
        elif row == "reset":
            label, col = "RESET TO DEFAULTS", (210, 130, 60)
        else:
            label, col = "BACK", (110, 116, 140)
        draw_button(surface, r, col, label, font_small, -7)
    padset_rects = rects
    draw_pad_visual(surface, 540, 104)
    hint = "Press a button on your controller NOW - Esc cancels" if pad_capture else \
        "Pick a row and press A / Enter to change it.   Left / Right adjusts the dead zone and rumble.   B or Esc = back"
    draw_text(surface, hint, font_small, (255, 226, 130) if pad_capture else (190, 198, 220), (SCREEN_WIDTH // 2, 548), center=True)


# ===========================================================================
# SOUND: every effect is built from simple waves and noise by the code itself (no sound files needed)
# ===========================================================================
SAMPLE_RATE = 22050                       # sounds are made at this rate, then converted to whatever your sound card uses
_rng = random.Random(2024)
_SINE = [math.sin(math.tau * i / 1024) for i in range(1024)]
_WAVES = {"sine": 0, "square": 1, "saw": 2, "tri": 3}
_NOISE = [_rng.uniform(-1.0, 1.0) for _ in range(1 << 16)]      # a table of random numbers that all the noise sounds are cut from
sounds = {}                               # name -> a pygame Sound
sound_variants = {}                       # name -> extra, slightly different versions of the same sound (so repeats don't sound mechanical)
sound_info = {}                           # name -> (length in seconds, how many versions)
_last_variant = {}
preview_count = {}
audio_ready = False                       # False if there's no sound card (the game then just runs silently)
sound_on = True
master_volume = 0.7
sound_last = {}                           # name -> the frame it last played
sounds_this_frame = 0
MAX_SOUNDS_PER_FRAME = 6


def _env(n, attack=0.004, power=2.0, release=0.006):
    """A volume curve: quick fade in, then it dies away (a bigger power = a faster fade), and a tiny fade out so there are no clicks."""
    a, r, inv = max(1, int(attack * SAMPLE_RATE)), max(1, int(release * SAMPLE_RATE)), 1.0 / n
    out = [(1.0 - i * inv) ** power for i in range(n)]
    for i in range(min(a, n)):
        out[i] *= i / a
    for i in range(max(a, n - r + 1), n):
        out[i] *= (n - i) / r
    return out


def _noise_src(n):
    off = _rng.randrange(len(_NOISE))
    seg = _NOISE[off:off + n]
    while len(seg) < n:
        seg = seg + _NOISE[:n - len(seg)]
    return seg


def _norm(layer, vol):
    """Scale a layer so its loudest point is `vol` - that way mixing layers is just a matter of choosing their relative volumes."""
    top = max(max(layer), -min(layer)) or 1.0
    k = vol / top
    return [v * k for v in layer]


def _osc(wave, f0, f1, dur, vol=0.5, power=2.0, attack=0.004):
    """A steady (or sliding) tone."""
    n = max(16, int(dur * SAMPLE_RATE))
    env = _env(n, attack, power)
    if f0 == f1:                                                       # a steady tone: much quicker to make
        k, sine = f0 / SAMPLE_RATE, _SINE
        if wave == "sine":
            return [sine[int(i * k * 1024.0) & 1023] * e * vol for i, e in enumerate(env)]
        if wave == "saw":
            return [(2.0 * ((i * k) % 1.0) - 1.0) * e * vol for i, e in enumerate(env)]
        if wave == "square":
            return [(1.0 if (i * k) % 1.0 < 0.5 else -1.0) * e * vol for i, e in enumerate(env)]
        return [(4.0 * abs((i * k) % 1.0 - 0.5) - 1.0) * e * vol for i, e in enumerate(env)]
    w, sine, sr, ph, f, df = _WAVES[wave], _SINE, float(SAMPLE_RATE), 0.0, float(f0), (f1 - f0) / n
    out = [0.0] * n
    for i in range(n):
        ph += f / sr
        f += df
        fr = ph - int(ph)
        if w == 0:
            v = sine[int(fr * 1024) & 1023]
        elif w == 1:
            v = 1.0 if fr < 0.5 else -1.0
        elif w == 2:
            v = 2.0 * fr - 1.0
        else:
            v = 4.0 * abs(fr - 0.5) - 1.0
        out[i] = v * env[i] * vol
    return out


def _bandnoise(dur, hi0, hi1, vol=1.0, power=3.0, lo=150, attack=0.001):
    """Hiss between `lo` and a top frequency that glides from hi0 to hi1 (a falling top = a fading 'shh', a rising top = a whoosh)."""
    n = max(16, int(dur * SAMPLE_RATE))
    src, env = _noise_src(n), _env(n, attack, power)
    k = 2.0 * math.pi / SAMPLE_RATE
    a_lo = 1.0 - math.exp(-k * lo)
    a = 1.0 - math.exp(-k * hi0)
    da = ((1.0 - math.exp(-k * hi1)) - a) / n
    y_hi = y_lo = 0.0
    out = [0.0] * n
    for i in range(n):
        x = src[i]
        y_hi += a * (x - y_hi)
        y_lo += a_lo * (x - y_lo)
        a += da
        out[i] = (y_hi - y_lo) * env[i]
    return _norm(out, vol)


def _lownoise(dur, vol=1.0, power=2.0, soft=0.2, attack=0.002):
    """Dull rumble (soft near 0.05) up to bright hiss (soft near 1)."""
    n = max(16, int(dur * SAMPLE_RATE))
    src, env = _noise_src(n), _env(n, attack, power)
    y, out = 0.0, [0.0] * n
    for i in range(n):
        y += soft * (src[i] - y)
        out[i] = y * env[i]
    return _norm(out, vol)


def _thump(f0, f1, dur, vol=1.0, power=3.0):
    """A low 'boom' that drops a little in pitch - the body of a gunshot, a landing, a heavy hit."""
    return _norm(_osc("sine", f0, f1, dur, 1.0, power, 0.002), vol)


def _clank(f, dur, vol=1.0, power=3.0):
    """A metal hit: several tones that aren't musically related, which is what makes it sound like metal and not like a note."""
    layers = []
    for k, (ratio, amp) in enumerate(((1.0, 1.0), (2.76, 0.6), (5.4, 0.4), (8.93, 0.25))):
        if f * ratio < 9500:
            layers.append(_osc("sine", f * ratio, f * ratio, dur, amp, power * (1 + 0.5 * k), 0.0005))
    return _norm(_mix(layers), vol)


def _bell(f, dur, vol=1.0, power=1.4):
    layers = [_osc("sine", f * r, f * r, dur, a, power * (1 + 0.4 * k), 0.001) for k, (r, a) in enumerate(((1.0, 1.0), (2.0, 0.5), (3.01, 0.3), (4.2, 0.15))) if f * r < 9500]
    return _norm(_mix(layers), vol)


def _crackle(dur, vol=1.0, density=0.2, power=2.0):
    """Electric spitting: random little pops that die away."""
    n = max(16, int(dur * SAMPLE_RATE))
    env, rnd, out = _env(n, 0.001, power), _rng.random, [0.0] * n
    for i in range(n):
        if rnd() < density * env[i]:
            out[i] = (rnd() * 2.0 - 1.0) * env[i]
    return _norm(out, vol)


def _whistle(dur, f0, f1, vol=1.0, power=1.0):
    """Air whistling through a narrow gap (a falling bomb)."""
    n = max(16, int(dur * SAMPLE_RATE))
    src, env = _noise_src(n), _env(n, 0.01, power)
    k = math.pi / SAMPLE_RATE
    f, df, lp, bp, damp = 2.0 * math.sin(k * f0), (2.0 * math.sin(k * f1) - 2.0 * math.sin(k * f0)) / n, 0.0, 0.0, 0.15
    out = [0.0] * n
    for i in range(n):
        hp = src[i] - lp - damp * bp
        bp += f * hp
        lp += f * bp
        f += df
        out[i] = bp * env[i]
    return _norm(out, vol)


def _drive(layer, amount=1.5):
    """Push it into distortion: it gets crunchier and punchier (the grit in an arcade sound)."""
    top = max(max(layer), -min(layer)) or 1.0
    t = math.tanh
    k, scale = amount / top, top / t(amount)
    return [t(v * k) * scale for v in layer]


def _am(layer, rate, depth=0.5):
    """Make it flutter (a flame, a jet, a growl)."""
    sr, sine = float(SAMPLE_RATE), _SINE
    return [v * (1.0 - depth * (0.5 + 0.5 * sine[int(i * rate / sr * 1024) & 1023])) for i, v in enumerate(layer)]


def _brass(f, dur, vol=1.0):
    """A blaring, slightly rough note (for fanfares): two saw waves a hair apart, softened a little."""
    a, b = _osc("saw", f, f, dur, 1.0, 0.9, 0.02), _osc("saw", f * 1.007, f * 1.007, dur, 1.0, 0.9, 0.02)
    y, out = 0.0, []
    for u, v in zip(a, b):
        y += 0.25 * ((u + v) * 0.5 - y)
        out.append(y)
    return _norm(out, vol)


def _mix(layers, offsets=None):
    offsets = offsets or [0] * len(layers)
    total = max(len(l) + o for l, o in zip(layers, offsets))
    out = [0.0] * total
    for layer, off in zip(layers, offsets):
        for i, v in enumerate(layer):
            out[off + i] += v
    return out


def _seq(layers, step):
    """Layers one after another, `step` seconds apart."""
    return _mix(layers, [int(i * step * SAMPLE_RATE) for i in range(len(layers))])


def _crack(dur, hi0, hi1, power=4.0, vol=1.0):
    """The sharp 'crack' at the start of a gunshot (vol > 1 makes it stand out above the body underneath)."""
    return _bandnoise(dur, hi0, hi1, vol, power, 250, 0.0005)


def _fx(t):
    return int(t * SAMPLE_RATE)


def _lp(layer, fc):
    """Soften a sound (takes the harsh edge off)."""
    a = 1.0 - math.exp(-2.0 * math.pi * fc / SAMPLE_RATE)
    y, out = 0.0, []
    for v in layer:
        y += a * (v - y)
        out.append(y)
    return out


def _fm(f, ratio, index, dur, vol=1.0, power=2.0, decay=4.0):
    """A glassy / metallic ping (FM synthesis, like a classic electric piano or a bell). A bigger index = a brighter, edgier ring."""
    n = max(16, int(dur * SAMPLE_RATE))
    env, sine = _env(n, 0.001, power), _SINE
    kc, km, d = f / SAMPLE_RATE, f * ratio / SAMPLE_RATE, math.exp(-decay / n)
    pc = pm = 0.0
    idx = index / 6.283185307
    out = [0.0] * n
    for i in range(n):
        pc += kc
        pm += km
        idx *= d
        m = sine[int((pm % 1.0) * 1024) & 1023]
        out[i] = sine[int(((pc + idx * m) % 1.0) * 1024) & 1023] * env[i]
    return _norm(out, vol)


def _pad(f, dur, vol=1.0, attack=0.03, power=0.8):
    """A smooth, warm synth note (three slightly detuned saw waves, softened) - for fanfares and jingles."""
    layers = [_osc("saw", f * r, f * r, dur, 1.0, power, attack) for r in (0.994, 1.0, 1.006)]
    return _norm(_lp(_mix(layers), 2800), vol)


def _room(core, tail_dur, tail_vol, hi0=4500, hi1=900, power=2.2, soften=4800):
    """Put a sound in a space: the dry sound in the middle, plus a soft, fading, left-right-different tail around it (reverb).
    This is what makes modern game sounds feel big and polished instead of dry and flat. Returns a stereo pair."""
    core = _norm(core, 1.0)
    if soften:                                                         # take the icy top off (two gentle passes = a smooth roll-off)
        core = _norm(_lp(_lp(core, soften), soften), 1.0)
    pre = int(0.005 * SAMPLE_RATE)
    tail_l = _bandnoise(tail_dur, hi0, hi1, tail_vol, power, 70, 0.012)
    tail_r = _bandnoise(tail_dur, hi0, hi1, tail_vol, power, 70, 0.012)
    if soften:                                                         # (reverb tails are soft and dark, never hissy)
        tail_l, tail_r = _lp(_lp(tail_l, soften), soften), _lp(_lp(tail_r, soften), soften)
    left, right = _mix([core, tail_l], [0, pre]), _mix([core, tail_r], [0, pre + 5])
    n = max(len(left), len(right))
    return (left + [0.0] * (n - len(left)), right + [0.0] * (n - len(right)))


def _norm2(left, right, vol):
    top = max(max(left), -min(left), max(right), -min(right)) or 1.0
    k = vol / top
    return [v * k for v in left], [v * k for v in right]


# name: (how to make it, how loud it is at its loudest).  Modern style: every sound is built in layers (a sharp click / crack on top,
# a punchy body underneath, a soft sub-bass, and a room tail), softened rather than crunched, and most are in stereo.
SOUND_RECIPES = {
    "shoot_pistol": (lambda: _room(_drive(_mix([_crack(0.03, 4200, 1400, 4.0, 3.0), _thump(170, 85, 0.08, 0.4), _thump(62, 46, 0.1, 0.2)]), 1.2), 0.34, 0.28, 4500, 900), 0.85),
    "shoot_rapid": (lambda: _room(_drive(_mix([_crack(0.022, 4800, 2200, 4.0, 2.6), _thump(150, 100, 0.04, 0.25)]), 1.1), 0.12, 0.2, 5000, 1500), 0.65),
    "shoot_spread": (lambda: _room(_drive(_mix([_crack(0.06, 5000, 900, 3.0, 2.6), _thump(110, 45, 0.2, 0.9), _thump(55, 35, 0.28, 0.5), _lownoise(0.2, 0.3, 2.5, 0.1)]), 1.4), 0.55, 0.38, 4000, 700), 0.95),
    "shoot_laser": (lambda: _room(_mix([_whistle(0.15, 4200, 1300, 1.0, 1.6), _bandnoise(0.14, 7000, 2500, 0.55, 2.0, 700), _fm(1800, 1.41, 3.0, 0.16, 0.4, 3.0)]), 0.4, 0.3, 8000, 2500, 1.8, soften=7000), 0.75),
    "shoot_missile": (lambda: _room(_mix([_bandnoise(0.45, 500, 4200, 1.0, 1.3, 90, 0.06), _thump(130, 60, 0.16, 0.7), _thump(55, 40, 0.3, 0.4)]), 0.6, 0.35, 3500, 700, 1.8), 0.85),
    "shoot_railgun": (lambda: _room(_drive(_mix([_crack(0.05, 6000, 1500, 3.0, 2.2), _thump(90, 38, 0.5, 1.0, 2.2), _thump(48, 30, 0.6, 0.7, 2.0), _whistle(0.3, 3200, 700, 0.35, 1.6)]), 1.4), 0.9, 0.5, 4500, 600, 1.8), 1.0),
    "shoot_grenade": (lambda: _room(_mix([_thump(125, 75, 0.12, 1.0), _bandnoise(0.08, 2200, 700, 1.1, 3.0, 200), _fm(520, 1.5, 2.5, 0.08, 0.3, 4.0)]), 0.3, 0.3, 3500, 800), 0.85),
    "flame": (lambda: _am(_lp(_lp(_mix([_bandnoise(0.12, 3200, 1100, 1.0, 0.6, 180, 0.02), _lownoise(0.12, 0.4, 0.6, 0.1)]), 3800), 3800), 28, 0.3), 0.55),
    "enemy_shoot": (lambda: _room(_drive(_mix([_crack(0.03, 3400, 1100, 4.0, 2.6), _thump(125, 80, 0.06, 0.3)]), 1.1), 0.22, 0.2, 3500, 900), 0.6),
    "emp": (lambda: _room(_mix([_crackle(0.26, 0.6, 0.25, 1.5), _whistle(0.26, 1200, 4000, 0.8, 1.2), _bandnoise(0.28, 900, 5000, 0.5, 1.5, 400, 0.02)]), 0.45, 0.3, 6000, 1500, 1.8, soften=9500), 0.7),
    "bomb_drop": (lambda: _room(_whistle(0.5, 2400, 700, 1.0, 1.0), 0.2, 0.2, 3000, 1000), 0.45),
    "spore": (lambda: _room(_fm(300, 0.5, 2.5, 0.28, 1.0, 1.4, 2.0), 0.2, 0.2, 2500, 800), 0.55),
    "boss_slam": (lambda: _room(_drive(_mix([_thump(90, 28, 0.5, 1.0, 1.6), _thump(140, 60, 0.2, 0.7), _bandnoise(0.15, 4000, 400, 0.8, 3.0, 90), _lownoise(0.35, 0.5, 2.0, 0.1)]), 1.4), 1.0, 0.5, 3500, 500, 1.6), 1.0),
    "hit": (lambda: _room(_mix([_fm(520, 2.76, 4.0, 0.09, 0.8, 4.0, 5.0), _bandnoise(0.025, 5000, 1200, 0.9, 3.0, 300), _thump(220, 120, 0.04, 0.4)]), 0.14, 0.18, 4500, 1500), 0.55),
    "enemy_die": (lambda: _room(_drive(_mix([_bandnoise(0.2, 4500, 600, 1.0, 2.2, 150), _thump(150, 60, 0.14, 0.8), _fm(700, 2.76, 3.0, 0.12, 0.3, 3.0, 4.0)]), 1.2), 0.4, 0.3, 4000, 700), 0.85),
    "explosion": (lambda: _room(_drive(_mix([_lownoise(0.55, 0.9, 1.8, 0.14), _bandnoise(0.35, 5000, 500, 0.8, 2.2, 120), _thump(90, 30, 0.45, 1.0, 1.8), _crackle(0.5, 0.3, 0.1, 1.5)]), 1.3), 0.9, 0.45, 3500, 500, 1.6), 0.95),
    "explosion_big": (lambda: _room(_drive(_mix([_lownoise(1.0, 1.0, 1.6, 0.09), _bandnoise(0.65, 5500, 450, 0.9, 1.8, 100), _thump(70, 26, 0.9, 1.0, 1.5), _crackle(0.8, 0.4, 0.12, 1.2)]), 1.4), 1.6, 0.5, 3000, 400, 1.4), 1.0),
    "hurt": (lambda: _room(_drive(_mix([_thump(130, 60, 0.12, 0.8), _bandnoise(0.14, 2500, 500, 0.9, 2.2, 100), _fm(300, 1.5, 2.0, 0.1, 0.25, 3.0, 4.0)]), 1.2), 0.28, 0.25, 3000, 700), 0.85),
    "player_die": (lambda: _room(_drive(_mix([_bandnoise(0.6, 3000, 150, 1.0, 1.4, 60), _thump(110, 32, 0.6, 1.0, 1.6), _fm(260, 1.5, 2.0, 0.5, 0.35, 1.8, 3.0)]), 1.2), 0.8, 0.4, 3000, 500, 1.6), 0.9),
    "respawn": (lambda: _room(_mix([_bandnoise(0.01, 4000, 2500, 0.5, 4.0, 400), _bandnoise(0.3, 300, 3800, 0.6, 1.3, 150, 0.05), _fm(1500, 2.0, 1.5, 0.3, 0.5, 1.8, 3.0)], [0, 0, _fx(0.12)]), 0.5, 0.3, 7000, 1500, 1.6, soften=9500), 0.7),
    "jump": (lambda: _room(_mix([_bandnoise(0.1, 600, 3000, 1.0, 1.6, 150, 0.02), _thump(120, 85, 0.04, 0.4)]), 0.1, 0.15, 3500, 1200), 0.5),
    "jump2": (lambda: _room(_bandnoise(0.09, 1200, 4800, 1.0, 1.8, 250, 0.015), 0.1, 0.15, 5000, 1500), 0.45),
    "land": (lambda: _room(_mix([_thump(95, 55, 0.08, 1.0, 2.5), _lownoise(0.07, 0.4, 3.0, 0.2)]), 0.14, 0.2, 2500, 700), 0.5),
    "jet": (lambda: _am(_lp(_lp(_bandnoise(0.1, 2400, 800, 1.0, 0.8, 100, 0.015), 3200), 3200), 36, 0.25), 0.35),
    "pickup_weapon": (lambda: _room(_mix([_clank(1700, 0.05, 1.0, 5.0), _clank(1200, 0.06, 0.8, 5.0), _fm(2400, 2.0, 1.5, 0.3, 0.4, 1.8, 3.0)], [0, _fx(0.07), _fx(0.08)]), 0.3, 0.25, 7000, 2000, soften=9500), 0.7),
    "pickup_health": (lambda: _room(_seq([_fm(1568, 2.0, 1.2, 0.4, 0.8, 1.4, 2.5), _fm(2093, 2.0, 1.2, 0.5, 0.7, 1.4, 2.5)], 0.07), 0.5, 0.3, 7000, 2000, 1.6, soften=9500), 0.65),
    "pickup_jetpack": (lambda: _room(_mix([_bandnoise(0.28, 300, 2800, 1.0, 1.3, 100, 0.05), _clank(1000, 0.05, 0.6, 5.0), _fm(2000, 2.0, 1.5, 0.3, 0.35, 1.8, 3.0)], [0, _fx(0.26), _fx(0.27)]), 0.4, 0.25, 6000, 1500, soften=9500), 0.6),
    "blink": (lambda: _room(_mix([_crackle(0.18, 0.7, 0.3, 2.0), _whistle(0.2, 3500, 800, 0.7, 1.5), _bandnoise(0.2, 4500, 700, 0.5, 1.8, 250)]), 0.4, 0.25, 6000, 1500, 1.8, soften=9500), 0.6),
    "wasp_warn": (lambda: _am(_mix([_lp(_osc("saw", 190, 190, 0.14, 1.0, 0.6, 0.01), 2400), _bandnoise(0.14, 5000, 2500, 0.3, 0.8, 800)]), 55, 0.6), 0.4),
    "dive": (lambda: _room(_bandnoise(0.24, 3500, 700, 1.0, 1.5, 150), 0.2, 0.2, 3000, 800), 0.5),
    "super_bomb": (lambda: _room(_drive(_mix([_whistle(0.35, 500, 2600, 0.6, 1.2), _lownoise(1.8, 1.0, 1.0, 0.06), _thump(55, 20, 1.5, 1.0, 1.2),
                                                _crackle(1.5, 0.45, 0.12, 1.0), _bandnoise(0.8, 6000, 300, 0.9, 1.5, 100)], [0, _fx(0.3), _fx(0.3), _fx(0.32), _fx(0.3)]), 1.5), 2.0, 0.55, 2600, 300, 1.4), 1.0),
    "beep": (lambda: _room(_fm(1200, 1.0, 0.8, 0.07, 1.0, 1.0, 3.0), 0.1, 0.2, 4000, 1500), 0.4),
    "mine_arm": (lambda: _room(_mix([_clank(1300, 0.05, 1.0, 5.0), _bandnoise(0.012, 4500, 2200, 0.8, 4.0, 300)]), 0.12, 0.2, 4000, 1500, soften=7500), 0.5),
    "split": (lambda: _room(_mix([_bandnoise(0.15, 400, 1900, 1.0, 2.0, 100), _thump(180, 90, 0.05, 0.5)]), 0.2, 0.2, 3500, 1000), 0.55),
    "boss_warn": (lambda: _room(_drive(_mix([_lp(_osc("saw", 55, 55, 0.7, 1.0, 0.7, 0.05), 600), _lp(_osc("saw", 58, 58, 0.7, 1.0, 0.7, 0.05), 600), _lownoise(0.6, 0.4, 0.8, 0.08)]), 1.2), 0.7, 0.35, 1500, 300, 1.4), 0.8),
    "boss_roar": (lambda: _room(_am(_drive(_mix([_lp(_osc("saw", 70, 55, 0.95, 1.0, 1.1, 0.05), 900), _lownoise(0.9, 0.9, 1.2, 0.1)]), 1.4), 22, 0.5), 0.9, 0.4, 2000, 350, 1.4), 0.95),
    "boss_hit": (lambda: _room(_mix([_fm(260, 2.76, 3.0, 0.14, 0.8, 3.0, 4.0), _thump(110, 60, 0.08, 0.8), _bandnoise(0.06, 3500, 800, 0.9, 3.0, 150)]), 0.3, 0.25, 3500, 800), 0.6),
    "boss_die": (lambda: _room(_drive(_mix([_lownoise(1.4, 1.0, 1.0, 0.07), _thump(75, 24, 1.2, 1.0, 1.2), _crackle(1.2, 0.4, 0.12, 1.0), _bandnoise(0.5, 4500, 400, 0.8, 1.5, 100)]), 1.4), 1.8, 0.5, 2800, 350, 1.3), 1.0),
    "surprise": (lambda: _room(_mix([_bandnoise(0.45, 300, 5500, 0.9, 1.0, 100, 0.12), _fm(1760, 2.0, 1.5, 0.5, 0.7, 1.4, 3.0)], [0, _fx(0.32)]), 0.7, 0.35, 7000, 1800, 1.5, soften=9500), 0.7),
    "starpower": (lambda: _room(_seq([_fm(f, 2.0, 1.5, 0.35, 0.7, 1.4, 3.0) for f in (1047, 1319, 1568, 2093)], 0.06), 0.6, 0.3, 8000, 2500, 1.6, soften=9500), 0.7),
    "prize_enter": (lambda: _room(_seq([_fm(f, 2.0, 1.5, 0.6, 0.7, 1.3, 2.0) for f in (784, 1047, 1568)], 0.1), 0.8, 0.4, 7000, 1800, 1.5, soften=9500), 0.7),
    "prize_take": (lambda: _room(_mix([_fm(784, 2.0, 1.5, 0.6, 0.8, 1.3, 2.0), _fm(988, 2.0, 1.5, 0.6, 0.7, 1.3, 2.0), _fm(1175, 2.0, 1.5, 0.6, 0.7, 1.3, 2.0), _bandnoise(0.25, 9000, 4000, 0.25, 2.0, 2500)]), 0.8, 0.4, 8000, 2000, 1.5, soften=9500), 0.8),
    "door_open": (lambda: _room(_mix([_lownoise(0.5, 0.8, 0.9, 0.1), _clank(150, 0.25, 0.6, 2.0), _bandnoise(0.4, 1500, 300, 0.5, 1.0, 100)]), 0.5, 0.3, 2500, 500), 0.7),
    "level_start": (lambda: _room(_bandnoise(0.32, 250, 2400, 1.0, 1.2, 80, 0.05), 0.3, 0.2, 3500, 900), 0.55),
    "level_complete": (lambda: _room(_seq([_mix([_pad(f, 0.55, 0.7), _pad(f * 2, 0.55, 0.25)]) for f in (523, 659, 784, 1047)], 0.13), 0.9, 0.45, 6000, 1500, 1.6, soften=9500), 0.8),
    "victory": (lambda: _room(_mix([_seq([_mix([_pad(f, 0.6, 0.7), _pad(f * 2, 0.6, 0.25)]) for f in (523, 659, 784, 1047, 784, 1047, 1319, 1568)], 0.15), _bandnoise(0.7, 600, 6000, 0.3, 0.6, 300, 0.3)]), 1.2, 0.45, 6500, 1500, 1.5, soften=9500), 0.85),
    "game_over": (lambda: _room(_seq([_mix([_pad(f, 0.6, 0.7), _thump(f / 4, f / 5, 0.5, 0.4, 1.5)]) for f in (392, 330, 262, 196)], 0.28), 1.0, 0.4, 3500, 600, 1.5), 0.75),
    "dash": (lambda: _room(_mix([_bandnoise(0.18, 500, 3500, 1.0, 1.5, 120, 0.02), _thump(150, 90, 0.06, 0.5)]), 0.2, 0.2, 3500, 900), 0.55),
    "shield_on": (lambda: _room(_mix([_fm(220, 1.5, 1.2, 0.35, 0.8, 1.2, 1.5), _bandnoise(0.3, 600, 4500, 0.5, 1.2, 150, 0.06), _fm(880, 2.0, 1.0, 0.3, 0.4, 1.5, 2.0)]), 0.5, 0.3, 6000, 1500, 1.6, soften=9000), 0.65),
    "shield_hit": (lambda: _room(_mix([_fm(600, 2.3, 3.0, 0.15, 0.9, 3.0, 5.0), _bandnoise(0.05, 5000, 1500, 0.6, 3.0, 400)]), 0.25, 0.25, 6000, 1500, soften=8000), 0.6),
    "pulse": (lambda: _room(_drive(_mix([_thump(120, 40, 0.35, 1.0, 1.8), _bandnoise(0.3, 4500, 300, 0.9, 1.6, 100), _crackle(0.3, 0.4, 0.15, 1.5)]), 1.3), 0.7, 0.4, 4000, 600, 1.6), 0.9),
    "ability_ready": (lambda: _room(_seq([_fm(1760, 2.0, 1.0, 0.25, 0.7, 1.6, 3.0), _fm(2349, 2.0, 1.0, 0.3, 0.6, 1.6, 3.0)], 0.06), 0.3, 0.25, 8000, 2500, soften=9500), 0.4),
    "drone_shot": (lambda: _room(_mix([_crack(0.02, 5000, 2500, 4.0, 2.0), _fm(1500, 1.4, 2.0, 0.05, 0.4, 3.0, 5.0)]), 0.1, 0.15, 5000, 1500), 0.3),
    "hazard_warn": (lambda: _room(_seq([_fm(900, 1.0, 1.0, 0.06, 0.8, 1.0, 3.0)] * 3, 0.09), 0.2, 0.2, 4000, 1200), 0.35),
    "hazard_burst": (lambda: _room(_mix([_bandnoise(0.5, 3500, 600, 1.0, 1.2, 100, 0.03), _thump(110, 50, 0.3, 0.7), _lownoise(0.45, 0.5, 1.5, 0.1)]), 0.5, 0.3, 3500, 700), 0.7),
    "hazard_zap": (lambda: _room(_mix([_crackle(0.3, 0.8, 0.3, 1.5), _whistle(0.25, 3500, 900, 0.6, 1.0), _bandnoise(0.2, 6000, 2000, 0.5, 2.0, 600)]), 0.4, 0.3, 6000, 1500, 1.8, soften=8000), 0.7),
    "hazard_crash": (lambda: _room(_drive(_mix([_thump(100, 40, 0.3, 1.0, 1.8), _bandnoise(0.2, 4000, 400, 0.9, 2.5, 100), _clank(300, 0.2, 0.5, 2.5)]), 1.3), 0.6, 0.35, 3500, 600), 0.8),
    "base_hit": (lambda: _room(_drive(_mix([_thump(120, 45, 0.2, 1.0, 2.2), _fm(310, 2.76, 3.0, 0.22, 0.6, 2.0, 7.0), _bandnoise(0.12, 3500, 600, 0.6, 2.5, 90)]), 1.3), 0.5, 0.3, 3500, 600, 1.8), 0.85),
    "wave_start": (lambda: _room(_am(_mix([_lp(_osc("saw", 220, 330, 0.8, 1.0, 1.0, 0.02), 1800), _thump(60, 40, 0.5, 0.6, 1.5)]), 6, 0.35), 0.7, 0.3, 3000, 600, 1.6), 0.85),
    "highscore": (lambda: _room(_seq([_mix([_pad(f, 0.45, 0.6), _fm(f * 2, 2.0, 1.2, 0.45, 0.5, 1.4, 3.0)]) for f in (659, 784, 988, 1319)], 0.1), 0.9, 0.4, 7000, 1800, 1.5, soften=9500), 0.8),
    "lag_warn": (lambda: _room(_seq([_fm(f, 1.0, 1.2, 0.22, 0.8, 1.4, 3.0) for f in (392, 294) * 3], 0.17), 0.45, 0.2, 5000, 1500), 0.6),
    "ui_move": (lambda: _room(_mix([_bandnoise(0.016, 3500, 1800, 1.0, 3.0, 500), _thump(300, 240, 0.014, 0.25)]), 0.07, 0.15, 3500, 1500), 0.4),
    "ui_select": (lambda: _room(_mix([_thump(420, 260, 0.05, 0.9, 3.0), _fm(1400, 1.0, 1.2, 0.1, 0.5, 2.0, 3.0)], [0, _fx(0.02)]), 0.14, 0.2, 5000, 1500), 0.5),
    "ui_back": (lambda: _room(_mix([_thump(300, 180, 0.06, 0.9, 3.0), _bandnoise(0.012, 2800, 1200, 0.4, 3.0, 300)]), 0.1, 0.18, 3500, 1200), 0.45),
    "pause_in": (lambda: _room(_bandnoise(0.16, 2800, 350, 1.0, 1.4, 100, 0.01), 0.2, 0.2, 3000, 800), 0.5),
    "pause_out": (lambda: _room(_bandnoise(0.16, 350, 2800, 1.0, 1.4, 100, 0.01), 0.2, 0.2, 3000, 800), 0.5),
}
SOUND_VARIANTS = {"shoot_pistol": 3, "shoot_rapid": 3, "shoot_spread": 3, "shoot_laser": 2, "shoot_grenade": 2, "enemy_shoot": 3, "hit": 3,
                  "enemy_die": 3, "explosion": 3, "hurt": 2, "jump": 2, "jump2": 2, "land": 2, "boss_hit": 2, "ui_move": 2, "pickup_weapon": 2}
VARIANT_RATIOS = (1.0, 0.92, 1.09)        # each extra version is the original sped up / slowed down a little
SOUND_VOLUME = {"hit": 0.8, "jet": 0.7, "flame": 0.8, "land": 0.8, "ui_move": 0.8}       # (how loud they are in the game, on top of the above)
SOUND_GAP = {"hazard_warn": 20, "hazard_burst": 15, "hazard_zap": 15, "hazard_crash": 8, "drone_shot": 2, "shield_hit": 6, "dash": 4, "ability_ready": 20, "shoot_rapid": 3, "shoot_pistol": 2, "hit": 3, "enemy_shoot": 3, "jet": 5, "flame": 6, "land": 4, "enemy_die": 2,
             "explosion": 2, "explosion_big": 2, "ui_move": 2, "boss_hit": 4, "beep": 6, "jump": 4, "jump2": 4, "hurt": 8}


def _resample(samples, ratio):
    """Play the sound faster (ratio > 1: higher and shorter) or slower (ratio < 1: lower and longer)."""
    if isinstance(samples, tuple):
        return tuple(_resample(c, ratio) for c in samples)
    m = int((len(samples) - 1) / ratio)
    out = [0.0] * m
    for i in range(m):
        pos = i * ratio
        j = int(pos)
        out[i] = samples[j] + (samples[j + 1] - samples[j]) * (pos - j)
    return out


def _to_pcm(samples, peak, freq, channels):
    """Floats (one channel, or a (left, right) pair) -> 16-bit sound data in the sound card's own format."""
    chans = list(samples) if isinstance(samples, tuple) else [samples]
    top = max(max(max(c), -min(c)) for c in chans) or 1.0
    k = peak * 32767.0 / top
    arrs = [array("h", [int(v * k) for v in c]) for c in chans]
    if freq != SAMPLE_RATE:
        fixed = []
        for arr in arrs:
            if freq == 2 * SAMPLE_RATE:                                 # (the common case: just repeat every sample)
                wide = array("h", [0]) * (len(arr) * 2)
                wide[0::2] = arr
                wide[1::2] = arr
                fixed.append(wide)
            else:
                ratio, last = SAMPLE_RATE / freq, len(arr) - 1
                fixed.append(array("h", [arr[min(last, int(i * ratio))] for i in range(int(len(arr) * freq / SAMPLE_RATE))]))
        arrs = fixed
    if channels == 2:
        left, right = arrs[0], arrs[-1]
        both = array("h", [0]) * (len(left) * 2)
        both[0::2] = left
        both[1::2] = right
        out = both
    elif len(arrs) == 2:                                                # a stereo sound on a mono sound card: blend the two sides
        out = array("h", [(a + b) // 2 for a, b in zip(arrs[0], arrs[1])])
    else:
        out = arrs[0]
    return out.tobytes()


SOUND_CODE_VERSION = "modern-8"
custom_sounds = {}                        # name -> the file(s) of yours that replace the built-in sound


def _sound_cache_file():
    path = os.environ.get("IV_SOUND_CACHE")
    if path:
        return path
    if "__file__" in globals():                              # (website: the sounds come ready-made in assets/)
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "iron_vanguard_sounds.cache")
    if "__file__" in globals():
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "iron_vanguard_sounds.cache")
    return None                                                      # (inside my test harness nothing is saved)


def _sound_cache_key():
    """A fingerprint of this game: edit the game and the remembered sounds are thrown away and rebuilt."""
    key = f"{SOUND_CODE_VERSION}|{SAMPLE_RATE}|{sys.byteorder}|{','.join(SOUND_RECIPES)}"
    if "__file__" in globals():
        try:
            with open(__file__, "rb") as f:
                key += "|" + hashlib.md5(f.read()).hexdigest()
        except Exception:
            pass
    return key


def _load_sound_cache():
    """The sounds, remembered from last time (or None if there's no usable memory of them)."""
    path = _sound_cache_file()
    if path is None or not os.path.exists(path):
        return None
    try:
        with open(path, "rb") as f:
            data = f.read()
        nl = data.index(b"\n")
        head = json.loads(data[:nl].decode())
        if head.get("key") != _sound_cache_key():
            return None
        built, off = {}, nl + 1
        for name, count, ch in head["sounds"]:
            parts = []
            for _ in range(ch):
                arr = array("h")
                arr.frombytes(data[off:off + 2 * count])
                if len(arr) != count:
                    return None
                parts.append([v / 32767.0 for v in arr])
                off += 2 * count
            built[name] = tuple(parts) if ch == 2 else parts[0]
        if set(built) != set(SOUND_RECIPES):
            return None
        return built
    except Exception:
        return None


def _save_sound_cache(built):
    path = _sound_cache_file()
    if path is None:
        return False
    try:
        parts, index = [], []
        for name in SOUND_RECIPES:
            samples = built[name]
            if isinstance(samples, tuple):
                left, right = _norm2(samples[0], samples[1], 1.0)
                chans = [left, right]
            else:
                chans = [_norm(samples, 1.0)]
            for c in chans:
                parts.append(array("h", [int(v * 32767.0) for v in c]).tobytes())
            index.append([name, len(chans[0]), len(chans)])
        with open(path, "wb") as f:
            f.write(json.dumps({"key": _sound_cache_key(), "sounds": index}).encode() + b"\n" + b"".join(parts))
        return True
    except Exception:
        return False                                                 # (a read-only folder just means no memory - never a problem)


def _custom_sound_dir():
    path = os.environ.get("IV_SOUNDS_DIR")
    if path:
        return path
    if "__file__" in globals():
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "sounds")
    return None


def _apply_custom_sounds():
    """Your own sound files replace the built-in sounds: put shoot_pistol.wav (or .ogg) in the 'sounds' folder next to the game.
    Extra versions (picked at random) are shoot_pistol_2.wav, shoot_pistol_3.wav ... A file that can't be read is just ignored."""
    folder = _custom_sound_dir()
    if folder is None or not os.path.isdir(folder):
        return
    for name in SOUND_RECIPES:
        found = []
        for suffix in ("", "_2", "_3", "_4"):
            for ext in (".wav", ".ogg"):
                path = os.path.join(folder, name + suffix + ext)
                if os.path.exists(path):
                    try:
                        found.append((pygame.mixer.Sound(file=path), path))
                    except Exception:
                        pass
                    break
        if found:
            sounds[name] = found[0][0]
            sound_variants.pop(name, None)
            if len(found) > 1:
                sound_variants[name] = [snd for snd, _ in found[1:]]
            custom_sounds[name] = [os.path.basename(path) for _, path in found]
            try:
                length = found[0][0].get_length()
            except Exception:
                length = 0.0
            sound_info[name] = (length, len(found))


def write_sounds_readme():
    """Sound Test screen, key O: make the 'sounds' folder for your own files, with a list of every sound's name."""
    folder = _custom_sound_dir()
    if folder is None:
        show_notice("Can't make a sounds folder here.", 240)
        return False
    try:
        os.makedirs(folder, exist_ok=True)
        lines = ["ASHES OF THE IRON MACHINES - YOUR OWN SOUNDS", "",
                 "Put sound files in this folder and the game uses them instead of its built-in sounds.",
                 "Name a file after the sound it replaces, e.g.  shoot_pistol.wav  (or .ogg).",
                 "Extra versions (the game picks one at random each time) are named  shoot_pistol_2.wav, shoot_pistol_3.wav, shoot_pistol_4.wav.",
                 "Restart the game after adding files. Use the SOUND TEST screen to hear what you've got.",
                 "A file the game can't read is simply ignored. Delete a file to go back to the built-in sound.", "",
                 "Where to find good, free game sounds (always check each pack's licence, and keep the credit if it asks for one):",
                 "  kenney.nl/assets  - big packs of CC0 (free to use) game sounds: 'Impact Sounds', 'Sci-fi Sounds', 'Interface Sounds', 'Digital Audio'",
                 "  opengameart.org   - search for 'gun', 'explosion', 'ui'",
                 "  freesound.org     - huge, but every sound has its own licence",
                 "Short sounds work best (under about 2 seconds).", "", "THE NAMES:"]
        for title, color, lst in SOUND_GROUPS:
            lines.append("")
            lines.append(f"-- {title} --")
            for name, label in lst:
                lines.append(f"  {name:16} {label}")
        with open(os.path.join(folder, "README.txt"), "w") as f:
            f.write("\n".join(lines) + "\n")
        show_notice("Made the 'sounds' folder next to the game - see README.txt in it.", 320)
        return True
    except Exception:
        show_notice("Couldn't make the 'sounds' folder here.", 240)
        return False


def init_audio():
    """Make every sound (and the extra versions of the often-repeated ones). If there is no usable sound card the game stays silent."""
    global audio_ready
    audio_ready = False
    sounds.clear()
    sound_variants.clear()
    sound_info.clear()
    custom_sounds.clear()
    try:
        if pygame.mixer.get_init() is None:
            pygame.mixer.init()
        fmt = pygame.mixer.get_init()
        if fmt is None:
            return False
        freq, size, channels = fmt
        if size != -16 or channels not in (1, 2):
            return False                                                # (a format I don't make sound data for)
        pygame.mixer.set_num_channels(24)
        built = _load_sound_cache()
        remembered = built is not None
        if not remembered:
            built = {name: build() for name, (build, peak) in SOUND_RECIPES.items()}
        for name, (build, peak) in SOUND_RECIPES.items():
            samples = built[name]
            count = SOUND_VARIANTS.get(name, 1)
            for v in range(count):
                data = samples if v == 0 else _resample(samples, VARIANT_RATIOS[v])
                snd = pygame.mixer.Sound(buffer=_to_pcm(data, peak, freq, channels))
                if v == 0:
                    sounds[name] = snd
                else:
                    sound_variants.setdefault(name, []).append(snd)
            first = samples[0] if isinstance(samples, tuple) else samples
            sound_info[name] = (len(first) / SAMPLE_RATE, count)
        _apply_custom_sounds()
        audio_ready = True
        if not remembered:
            _save_sound_cache(built)
    except Exception:
        audio_ready = False
        sounds.clear()
        sound_variants.clear()
    return audio_ready


FORCED_VOLUME = 0.5           # a forced sound (the LAG ALARM) is never quieter than this, even with the volume turned right down


def play_sound(name, x=None, vol=1.0, force=False):
    """Play a sound effect. x = where it happened in the world: sounds off to the side are quieter, and louder on that side.
    force=True plays it even when the sound is switched off (M) or the volume is at zero - only the LAG ALARM does that."""
    global sounds_this_frame
    if not audio_ready:
        return
    if not force and (not sound_on or master_volume <= 0):
        return
    snd = sounds.get(name)
    if snd is None:
        return
    if frame_counter - sound_last.get(name, -99) < SOUND_GAP.get(name, 1):          # (so a held fire button isn't a machine-gun of clicks)
        return
    if sounds_this_frame >= MAX_SOUNDS_PER_FRAME:
        return
    left = right = vol * SOUND_VOLUME.get(name, 1.0) * (max(master_volume, FORCED_VOLUME) if force else master_volume)
    if x is not None:
        rel = x - (cam_x + SCREEN_WIDTH / 2)
        away = abs(rel) - SCREEN_WIDTH / 2
        if away > 0:
            fade = 1.0 - away / 700.0                                              # past the edge of the screen it fades out
            if fade <= 0.03:
                return
            left *= fade
            right *= fade
        pan = clamp(rel / (SCREEN_WIDTH / 2), -1.0, 1.0)
        left *= 1.0 - 0.6 * max(0.0, pan)
        right *= 1.0 - 0.6 * max(0.0, -pan)
    if left < 0.01 and right < 0.01:
        return
    pool = sound_variants.get(name)
    if pool:                                                                       # a different version each time, and a slightly different loudness
        k = _rng.randrange(len(pool) + 1)
        if k == _last_variant.get(name):
            k = (k + 1) % (len(pool) + 1)
        _last_variant[name] = k
        if k > 0:
            snd = pool[k - 1]
        jitter = _rng.uniform(0.88, 1.0)
        left *= jitter
        right *= jitter
    sound_last[name] = frame_counter
    sounds_this_frame += 1
    ch = snd.play()
    if ch is not None:
        ch.set_volume(min(1.0, left), min(1.0, right))


# ===========================================================================
# MUSIC: a little sequencer. Instead of rendering whole songs (slow in plain Python), the game builds a handful of instrument
# notes (bass, lead, drums, pads) and plays them in time, 16 steps to a bar, every frame. Each level has its own song
# (key, speed, chords and rhythm), boss fights get a fast, heavy track, and the menus a calm one. K on the menu: music on / off.
# ===========================================================================
MUSIC_VOLUME = 0.38           # music loudness compared to the sound effects (it also follows the main volume and M)
MUSIC_CHANNELS = 5            # channels kept for the music, so sound effects never cut it off: kick, snare/hat, bass, lead, pad
music_on = True
_mus = {"track": None, "start": 0, "step": -1, "notes": {}, "drums": None, "chans": None, "chord_cache": {}}

# chords: (semitones above the key, "m" minor / "M" major). Every track loops 4 bars, one chord per bar.
MUSIC_TRACKS = {
    "menu":     {"key": 57, "bpm": 84,  "chords": [(0, "m"), (8, "M"), (3, "M"), (10, "M")], "drums": "none",  "bass": [0, 8],                 "lead": "slow", "pad": True},
    "level0":   {"key": 57, "bpm": 112, "chords": [(0, "m"), (8, "M"), (3, "M"), (10, "M")], "drums": "rock",  "bass": [0, 3, 6, 8, 11, 14],   "lead": "arp"},
    "level1":   {"key": 52, "bpm": 100, "chords": [(0, "m"), (5, "m"), (8, "M"), (7, "M")], "drums": "half",  "bass": [0, 6, 8, 14],          "lead": "arp2"},
    "level2":   {"key": 50, "bpm": 120, "chords": [(0, "m"), (10, "M"), (8, "M"), (10, "M")], "drums": "rock", "bass": [0, 2, 4, 8, 10, 12],   "lead": "arp"},
    "level3":   {"key": 59, "bpm": 92,  "chords": [(0, "m"), (8, "M"), (5, "m"), (7, "M")], "drums": "half",  "bass": [0, 8],                 "lead": "slow", "pad": True},
    "level4":   {"key": 48, "bpm": 128, "chords": [(0, "m"), (0, "m"), (8, "M"), (10, "M")], "drums": "four",  "bass": [0, 2, 4, 6, 8, 10, 12, 14], "lead": "arp2"},
    "level5":   {"key": 54, "bpm": 124, "chords": [(0, "m"), (3, "M"), (10, "M"), (8, "M")], "drums": "four",  "bass": [0, 3, 8, 11],          "lead": "arp"},
    "level6":   {"key": 55, "bpm": 132, "chords": [(0, "m"), (8, "M"), (10, "M"), (7, "M")], "drums": "rock",  "bass": [0, 3, 6, 8, 11, 14],   "lead": "arp2"},
    "level7":   {"key": 45, "bpm": 92,  "chords": [(0, "m"), (3, "M"), (8, "M"), (10, "M")], "drums": "half",  "bass": [0, 8],                 "lead": "slow", "pad": True},
    "level8":   {"key": 62, "bpm": 116, "chords": [(0, "m"), (5, "m"), (10, "M"), (3, "M")], "drums": "half",  "bass": [0, 6, 8, 14],          "lead": "arp", "pad": True},
    "level9":   {"key": 50, "bpm": 138, "chords": [(0, "m"), (3, "M"), (8, "M"), (7, "M")], "drums": "four",  "bass": [0, 2, 4, 6, 8, 10, 12, 14], "lead": "arp2"},
    "boss":     {"key": 52, "bpm": 152, "chords": [(0, "m"), (0, "m"), (8, "M"), (10, "M")], "drums": "boss",  "bass": list(range(0, 16, 2)), "lead": "fast"},
    "prize":    {"key": 60, "bpm": 96,  "chords": [(0, "M"), (9, "m"), (5, "M"), (7, "M")], "drums": "none",  "bass": [0, 8],                 "lead": "slow", "pad": True},
}
DRUM_PATTERNS = {   # step numbers (0-15) for kick / snare / hi-hat
    "rock": ([0, 8, 10], [4, 12], list(range(0, 16, 2))),
    "half": ([0, 10], [8], list(range(0, 16, 2))),
    "four": ([0, 4, 8, 12], [4, 12], [2, 6, 10, 14]),
    "boss": ([0, 3, 4, 8, 11, 12], [4, 12], list(range(16))),
    "none": ([], [], []),
}


def _midi_hz(m):
    return 440.0 * 2 ** ((m - 69) / 12.0)


def _chord_notes(track, bar):
    t = MUSIC_TRACKS[track]
    off, kind = t["chords"][bar % len(t["chords"])]
    root = t["key"] + off
    return root, [root, root + (3 if kind == "m" else 4), root + 7]


def _music_sound(key, build, peak):
    """Make (once) and remember one instrument note as a pygame Sound."""
    snd = _mus["notes"].get(key)
    if snd is None:
        fmt = pygame.mixer.get_init()
        snd = pygame.mixer.Sound(buffer=_to_pcm(build(), peak, fmt[0], fmt[2]))
        _mus["notes"][key] = snd
    return snd


def _bass_note(m):
    f = _midi_hz(m)
    return _music_sound(("bass", m), lambda: _lp(_mix([_osc("saw", f, f, 0.28, 1.0, 1.6, 0.004), _osc("sine", f, f, 0.28, 0.8, 1.2, 0.004)]), 900), 0.9)


def _lead_note(m, long=False):
    f = _midi_hz(m)
    return _music_sound(("lead", m, long), lambda: _fm(f, 2.0, 1.4, 0.9 if long else 0.32, 1.0, 1.4 if long else 2.4, 2.5), 0.7)


def _pad_chord(track, bar):
    root, notes = _chord_notes(track, bar)
    beat = 60.0 / MUSIC_TRACKS[track]["bpm"]
    return _music_sound(("pad", tuple(notes), round(beat, 2)),
                        lambda: _mix([_osc("tri", _midi_hz(m - 12), _midi_hz(m - 12), beat * 4, 1.0, 0.7, 0.25) for m in notes]), 0.55)


def _drum_sounds():
    if _mus["drums"] is None:
        fmt = pygame.mixer.get_init()
        mk = lambda data, peak: pygame.mixer.Sound(buffer=_to_pcm(data, peak, fmt[0], fmt[2]))
        _mus["drums"] = {"kick": mk(_thump(140, 45, 0.22, 1.0, 3.0), 1.0),
                         "snare": mk(_mix([_bandnoise(0.16, 6000, 2500, 1.0, 3.0, 900), _osc("tri", 190, 160, 0.08, 0.5, 3.0)]), 0.8),
                         "hat": mk(_bandnoise(0.05, 11000, 9000, 1.0, 4.0, 6000), 0.35)}
    return _mus["drums"]


# ---------------------------------------------------------------------------
# INVENTORY: press C (Back on a controller) and the game PAUSES while you pick a gun from everything you've collected.
# Arrow keys / WASD / D-pad move, Enter / SPACE / J (or A) equips, number keys 1-9 pick straight away, C / Esc / B closes.
# ---------------------------------------------------------------------------
WEAPON_ORDER = ["pistol", "rapid", "spread", "laser", "missile", "railgun", "grenade", "flamethrower", "annihilator"]
INV_COLS = 3
INV_NUM_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5, pygame.K_6, pygame.K_7, pygame.K_8, pygame.K_9)
inv_owner = None              # the player whose inventory is open
inv_sel = 0                   # which slot is highlighted


def inv_weapons(p):
    have = [w for w in WEAPON_ORDER if w in p.inventory]
    return have + [w for w in p.inventory if w not in have]


def link_mirror_inventories():
    """MIRROR mode: the whole squad shares ONE inventory (and one set of weapon upgrades)."""
    if not MIRROR_MODE or len(players) < 2:
        return
    base = players[0]
    for p in players[1:]:
        if p.inventory is not base.inventory:
            for w, left in p.inventory.items():
                base.inventory.setdefault(w, left)
            p.inventory = base.inventory
        if p.weapon_levels is not base.weapon_levels:
            for w, lv in p.weapon_levels.items():
                base.weapon_levels[w] = max(lv, base.weapon_levels.get(w, 0))
            p.weapon_levels = base.weapon_levels


def inv_equip(p, w):
    """Equip gun w from the inventory (in MIRROR mode: for every fighter at once)."""
    for t in (players if MIRROR_MODE else [p]):
        if t.state != "dead":
            t.equip(w)


def open_inventory(p):
    global game_state, inv_owner, inv_sel
    if game_state != "playing" or p.state != "normal":
        return False
    p.inv_sync()
    inv_owner = p
    ws = inv_weapons(p)
    inv_sel = ws.index(p.weapon) if p.weapon in ws else 0
    game_state = "inventory"
    play_sound("ui_select")
    return True


def close_inventory():
    global game_state, inv_owner
    inv_owner = None
    if game_state == "inventory":
        game_state = "playing"
    play_sound("ui_back")


def inventory_key(key):
    global inv_sel
    p = inv_owner
    if p is None:
        close_inventory()
        return
    ws = inv_weapons(p)
    n = len(ws)
    if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_BACKSPACE) or key in p.controls.get("inventory", []):
        close_inventory()
    elif key in (pygame.K_LEFT, pygame.K_a, p.controls.get("left")):
        inv_sel = (inv_sel - 1) % n
    elif key in (pygame.K_RIGHT, pygame.K_d, p.controls.get("right")):
        inv_sel = (inv_sel + 1) % n
    elif key in (pygame.K_UP, pygame.K_w):
        inv_sel = (inv_sel - INV_COLS) % n if n > INV_COLS else inv_sel
    elif key in (pygame.K_DOWN, pygame.K_s):
        inv_sel = (inv_sel + INV_COLS) % n if n > INV_COLS else inv_sel
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_j) or key in p.controls.get("shoot", []):
        inv_equip(p, ws[inv_sel % n])
        close_inventory()
        return
    elif key == pygame.K_u:
        p.upgrade_weapon(ws[inv_sel % n])
        return
    elif key in INV_NUM_KEYS[:n]:
        inv_sel = INV_NUM_KEYS.index(key)
        inv_equip(p, ws[inv_sel])
        close_inventory()
        return
    else:
        return
    play_sound("ui_move")


def draw_inventory(surface):
    p = inv_owner
    if p is None:
        return
    surface.blit(cached(("dim", 150), lambda: _flat_surface((0, 0, 10), 150)), (0, 0))
    ws = inv_weapons(p)
    rows = (len(ws) + INV_COLS - 1) // INV_COLS
    cw, ch, gap = 240, 118, 12
    w = INV_COLS * cw + (INV_COLS - 1) * gap + 60
    h = rows * ch + (rows - 1) * gap + 150
    x0, y0 = SCREEN_WIDTH // 2 - w // 2, max(20, SCREEN_HEIGHT // 2 - h // 2)
    draw_panel(surface, (x0, y0, w, h), fill=(8, 10, 22, 240), radius=14)
    who = "SQUAD " if MIRROR_MODE else f"PLAYER {players.index(p) + 1}  -  " if len(players) > 1 and p in players else ""
    draw_text(surface, who + "INVENTORY", font_big, WHITE, (SCREEN_WIDTH // 2, y0 + 10), center=True, outline=True)
    for i, wpn in enumerate(ws):
        cx = x0 + 30 + (i % INV_COLS) * (cw + gap)
        cy = y0 + 70 + (i // INV_COLS) * (ch + gap)
        sel, held = i == inv_sel, wpn == p.weapon
        col = WEAPON_STATS.get(wpn, {}).get("color", WHITE) if wpn != "pistol" else YELLOW
        r = pygame.Rect(cx, cy, cw, ch)
        pygame.draw.rect(surface, (40, 46, 74) if sel else (20, 24, 40), r, border_radius=10)
        pygame.draw.rect(surface, (255, 226, 110) if sel else col, r, 3 if sel else 1, border_radius=10)
        if wpn in PICKUP_COLORS:
            Pickup(cx + 34 + cam_x, cy + 40, wpn).draw(surface, cam_x, glow=False)
        else:
            pygame.draw.line(surface, (90, 90, 90), (cx + 22, cy + 40), (cx + 46, cy + 40), 6)
            pygame.draw.circle(surface, YELLOW, (cx + 46, cy + 40), 3)
        name = PRIZE_WEAPON_INFO.get(wpn, ("PISTOL" if wpn == "pistol" else wpn.upper(),))[0]
        draw_text(surface, f"{i + 1}. {name}", font_small, WHITE, (cx + 66, cy + 16))
        left = p.inv_ammo_left(wpn)
        if left is None:
            ammo = "never runs out"
        elif wpn == "flamethrower":
            ammo = f"fuel: {int(left / 6)}"
        else:
            ammo = f"shots: {int(left)}"
        draw_text(surface, ammo, font_tiny, (190, 198, 220), (cx + 66, cy + 46))
        if held:
            draw_text(surface, "EQUIPPED", font_tiny, (120, 255, 150), (cx + 66, cy + 72))
        lv = p.weapon_level(wpn)
        for k in range(len(WEAPON_UP_COSTS)):                    # its upgrade level: up to 3 stars
            pygame.draw.circle(surface, (255, 210, 80) if k < lv else (60, 64, 84), (cx + 24 + k * 16, cy + 92), 6)
        cost = p.upgrade_cost(wpn)
        if coins_on() and sel:
            draw_text(surface, "MAX LEVEL" if cost is None else f"U: upgrade ({cost} coins)", font_tiny,
                      (255, 210, 80) if cost is None or coins >= cost else (150, 150, 160), (cx + 76, cy + 86))
    if coins_on():
        draw_text(surface, f"COINS: {coins}", font_small, (255, 214, 90), (x0 + w - 150, y0 + 22))
    draw_text(surface, "Arrows / WASD: choose     Enter / SPACE / J: equip     1-9: quick pick     U: upgrade     C / Esc: close", font_tiny,
              (200, 206, 226), (SCREEN_WIDTH // 2, y0 + h - 58), center=True)
    draw_text(surface, "The game is paused.  If you die, you lose everything in here except the pistol!", font_tiny,
              (255, 170, 120), (SCREEN_WIDTH // 2, y0 + h - 34), center=True)


def wanted_music():
    """Which song fits what's on screen right now."""
    if game_state in ("playing", "paused", "inventory"):
        if boss_active and boss is not None:
            return "boss"
        idx = (current_level or {}).get("stage", current_level.get("index", 0)) if isinstance(current_level, dict) else 0
        return f"level{idx % LEVEL_COUNT}" if f"level{idx % LEVEL_COUNT}" in MUSIC_TRACKS else "level0"
    if game_state == "prize_room":
        return "prize"
    if game_state == "boss_intro":
        return "boss"
    if game_state == "story" and story.get("twist"):                    # the TITAN twist: quiet for the fake ending, then the boss song
        return "boss" if story["timer"] >= TWIST_RISE_AT else None
    if game_state in ("victory", "defeat", "victory_cutscene", "vs_over", "level_complete", "name_entry"):
        return None                                                     # (these screens have their own jingles)
    return "menu"


def music_level():
    return MUSIC_VOLUME * master_volume if (audio_ready and sound_on and music_on and master_volume > 0) else 0.0


def update_music():
    """Once a frame: switch songs when needed, and play every note whose time has come."""
    if not audio_ready:
        return
    try:
        if _mus["chans"] is None:
            _mus["chans"] = []                                          # (set up once only, even if something below fails)
            total = pygame.mixer.get_num_channels()
            pygame.mixer.set_num_channels(total + MUSIC_CHANNELS)
            pygame.mixer.set_reserved(MUSIC_CHANNELS)                   # (the first channels are kept for the music)
            _mus["chans"] = [pygame.mixer.Channel(i) for i in range(MUSIC_CHANNELS)]
        if not _mus["chans"]:
            return
        vol = music_level()
        want = wanted_music() if vol > 0 else None
        if game_state == "paused":
            vol *= 0.35                                                 # quieter while paused
        now = pygame.time.get_ticks()
        if want != _mus["track"]:
            _mus["track"], _mus["start"], _mus["step"] = want, now, -1
            for ch in _mus["chans"]:
                ch.fadeout(300)
        if want is None:
            return
        t = MUSIC_TRACKS[want]
        step_ms = 60000.0 / t["bpm"] / 4
        step = int((now - _mus["start"]) / step_ms)
        if step - _mus["step"] > 4:                                     # (after a long hitch, don't play a pile of notes at once)
            _mus["step"] = step - 1
        while _mus["step"] < step:
            _mus["step"] += 1
            _music_step(want, _mus["step"], vol)
    except Exception:
        pass                                                            # music must never crash the game


def _music_step(track, step, vol):
    t = MUSIC_TRACKS[track]
    s, bar = step % 16, (step // 16) % len(t["chords"])
    kick_ch, snare_ch, bass_ch, lead_ch, pad_ch = _mus["chans"]
    kicks, snares, hats = DRUM_PATTERNS[t["drums"]]
    drums = _drum_sounds() if t["drums"] != "none" else None
    if drums:
        if s in kicks:
            kick_ch.play(drums["kick"]); kick_ch.set_volume(vol * 0.9)
        if s in snares:
            snare_ch.play(drums["snare"]); snare_ch.set_volume(vol * 0.6)
        elif s in hats:
            snare_ch.play(drums["hat"]); snare_ch.set_volume(vol * 0.35)
    root, notes = _chord_notes(track, bar)
    if s in t["bass"]:
        bass_ch.play(_bass_note(root - 24 if root >= 52 else root - 12)); bass_ch.set_volume(vol * 0.75)
    style = t["lead"]
    if style == "slow" and s in (0, 6, 12):
        lead_ch.play(_lead_note(notes[(s // 6) % 3] + 12, True)); lead_ch.set_volume(vol * 0.35)
    elif style == "arp" and s % 2 == 0:
        lead_ch.play(_lead_note([notes[0], notes[1], notes[2], notes[1]][(s // 2) % 4] + 12)); lead_ch.set_volume(vol * 0.4)
    elif style == "arp2" and s in (0, 3, 6, 8, 11, 14):
        seq = [notes[0] + 12, notes[2], notes[1] + 12, notes[2] + 12, notes[1], notes[0] + 24]
        lead_ch.play(_lead_note(seq[[0, 3, 6, 8, 11, 14].index(s)])); lead_ch.set_volume(vol * 0.38)
    elif style == "fast":
        lead_ch.play(_lead_note([notes[0], notes[2], notes[1], notes[2]][s % 4] + 12)); lead_ch.set_volume(vol * 0.32)
    if t.get("pad") and s == 0:
        pad_ch.play(_pad_chord(track, bar)); pad_ch.set_volume(vol * 0.4)


def toggle_music():
    """K on the menu: music on / off (saved)."""
    global music_on
    music_on = not music_on
    write_save(music=music_on)
    show_notice("MUSIC: " + ("ON" if music_on else "OFF") + "   (K to change)", 200)


def preview_sound(name):
    """Sound Test: play a sound right now at the current volume. Pressing again plays its next version."""
    if not audio_ready:
        show_notice("No sound device was found, so there is nothing to play.", 220)
        return False
    if not sound_on or master_volume <= 0:
        show_notice("Sound is off - press M to turn it on.", 220)
        return False
    pool = [sounds[name]] + sound_variants.get(name, [])
    k = preview_count.get(name, 0) % len(pool)
    preview_count[name] = k + 1
    ch = pool[k].play()
    if ch is not None:
        ch.set_volume(min(1.0, master_volume))
    return True


def sound_status_text():
    if not audio_ready:
        return "N/A"
    return "OFF" if (not sound_on or master_volume <= 0) else f"{int(round(master_volume * 100))}%"


def toggle_sound():
    """M key / the SOUND row: mute or unmute."""
    global sound_on
    if not audio_ready:
        show_notice("No sound device was found, so the game is silent.", 240)
        return
    sound_on = not sound_on
    if sound_on and master_volume <= 0:
        set_master_volume(0.5)
    write_save(sound_on=sound_on, volume=master_volume)
    show_notice("Sound: " + sound_status_text(), 160)
    play_sound("ui_select")


def set_master_volume(v):
    global master_volume
    master_volume = round(clamp(v, 0.0, 1.0), 2)
    write_save(sound_on=sound_on, volume=master_volume)


def volume_step(step):
    """Left / Right on the SOUND row: change the volume by 10%."""
    global sound_on
    if not audio_ready:
        return
    set_master_volume(master_volume + step)
    if step > 0 and not sound_on:
        sound_on = True
        write_save(sound_on=True, volume=master_volume)
    show_notice("Sound: " + sound_status_text(), 120)
    play_sound("ui_move")


def state_sound(old, new):
    """The little noises when the game moves from one screen to another."""
    if new == "playing":
        if old in ("class_choice", "level_complete", "shop", "story"):
            play_sound("level_start")
        elif old == "paused":
            play_sound("pause_out")
    elif new == "paused" and old in ("playing", "prize_room"):
        play_sound("pause_in")
    elif new == "level_complete":
        play_sound("level_complete")
    elif new == "victory_cutscene":
        play_sound("victory")
    elif new == "defeat":
        play_sound("game_over")
    elif new == "vs_over":
        play_sound("victory")
    elif new == "prize_room":
        play_sound("prize_enter")
    elif new == "name_entry":
        play_sound("highscore")
    elif new == "highscores" and old == "menu":
        play_sound("ui_select")
    elif old == "highscores" and new == "menu":
        play_sound("ui_back")
    elif (new in ("aim_choice", "crazy_choice", "pad_settings", "sound_test", "customize") and old in ("menu", "aim_choice", "paused")) or (new == "class_choice" and old == "crazy_choice") or (new == "mode_choice" and old == "menu") or (new == "aim_choice" and old == "mode_choice"):
        play_sound("ui_select")
    elif old in ("mode_choice", "aim_choice", "crazy_choice", "class_choice", "pad_settings", "sound_test", "customize", "victory", "defeat", "paused") and new in ("menu", "mode_choice", "aim_choice", "crazy_choice", "paused"):
        play_sound("ui_back")
    elif old == "intro" and new == "menu":
        play_sound("ui_select")


# ===========================================================================
# SOUND TEST screen (pause menu, or T on the main menu): play any sound by name
# ===========================================================================
SOUND_GROUPS = [
    ("PLAYER WEAPONS", (214, 128, 50), [("shoot_pistol", "Pistol"), ("shoot_rapid", "Rapid fire"), ("shoot_spread", "Spread gun"), ("shoot_laser", "Laser"),
                                        ("shoot_missile", "Missile"), ("shoot_railgun", "Railgun"), ("shoot_grenade", "Grenade"), ("flame", "Flamethrower"),
                                        ("drone_shot", "Drone shot")]),
    ("PLAYER MOVES", (70, 120, 210), [("jump", "Jump"), ("jump2", "Double jump"), ("land", "Landing"), ("jet", "Jetpack"), ("hurt", "Player hurt"),
                                      ("player_die", "Player dies"), ("respawn", "Respawn"), ("dash", "Dash"), ("shield_on", "Shield up"),
                                      ("shield_hit", "Shield block"), ("pulse", "Pulse")]),
    ("ENEMIES", (190, 70, 64), [("enemy_shoot", "Enemy shot"), ("emp", "EMP shot"), ("bomb_drop", "Bomb falling"), ("spore", "Spore"), ("hit", "Enemy hit"),
                                ("enemy_die", "Enemy dies"), ("split", "Splitter splits"), ("blink", "Blink"), ("wasp_warn", "Wasp warning"),
                                ("dive", "Wasp dive"), ("beep", "Bomber fuse"), ("mine_arm", "Mine arms")]),
    ("BOOMS & BOSSES", (140, 56, 56), [("explosion", "Explosion"), ("explosion_big", "Big explosion"), ("boss_slam", "Boss slam"), ("boss_warn", "Boss warning"),
                                       ("boss_roar", "Boss roar"), ("boss_hit", "Boss hit"), ("boss_die", "Boss destroyed"), ("super_bomb", "SUPER BOMB"),
                                       ("hazard_warn", "Hazard warning"), ("hazard_burst", "Fire vent"), ("hazard_zap", "Laser gate"), ("hazard_crash", "Falling wreckage")]),
    ("PICKUPS & EVENTS", (70, 170, 92), [("pickup_weapon", "Weapon pickup"), ("pickup_health", "Health pickup"), ("pickup_jetpack", "Jetpack pickup"),
                                         ("surprise", "Surprise"), ("starpower", "Star power"), ("prize_enter", "Prize room"), ("prize_take", "Prize taken"),
                                         ("door_open", "Exit opens"), ("level_start", "Level start"), ("ability_ready", "Ability ready")]),
    ("JINGLES & MENUS", (140, 96, 200), [("level_complete", "Level complete"), ("victory", "Victory"), ("highscore", "High score"), ("wave_start", "Wave start (siren)"), ("base_hit", "Base hit"), ("game_over", "Game over"), ("ui_move", "Menu move"),
                                         ("ui_select", "Menu select"), ("ui_back", "Menu back"), ("pause_in", "Pause"), ("pause_out", "Resume"), ("lag_warn", "Slow game alarm")]),
]
sound_test_return = "paused"
_soundtest_items = None


def soundtest_layout():
    """Where every button on the Sound Test screen is (one column per kind of sound)."""
    global _soundtest_items
    if _soundtest_items is None:
        items, cw, gap = [], 134, 4
        x0 = (SCREEN_WIDTH - (6 * cw + 5 * gap)) // 2
        for col, (title, color, lst) in enumerate(SOUND_GROUPS):
            for row, (name, label) in enumerate(lst):
                items.append({"name": name, "label": label, "color": color, "col": col, "row": row, "group": title,
                              "rect": pygame.Rect(x0 + col * (cw + gap), 118 + row * 33, cw, 29)})
        _soundtest_items = items
    return _soundtest_items


def open_sound_test(return_to):
    global game_state, sound_test_return, ui_focus, ui_focus_visible
    sound_test_return = return_to
    ui_focus, ui_focus_visible = 0, True
    game_state = "sound_test"


def close_sound_test():
    global game_state
    game_state = sound_test_return


def soundtest_move(idx, key):
    items = soundtest_layout()
    col, row = items[idx]["col"], items[idx]["row"]
    in_col = lambda c: [i for i, it in enumerate(items) if it["col"] == c]
    if key in (pygame.K_UP, pygame.K_DOWN):
        mine = in_col(col)
        return mine[(row + (-1 if key == pygame.K_UP else 1)) % len(mine)]
    newc = col + (-1 if key == pygame.K_LEFT else 1)
    if not 0 <= newc < len(SOUND_GROUPS):
        return idx
    other = in_col(newc)
    return other[min(row, len(other) - 1)]


def soundtest_key(key):
    global ui_focus
    items = soundtest_layout()
    ui_focus = int(clamp(ui_focus, 0, len(items) - 1))
    if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_BACKSPACE):
        close_sound_test()
    elif key in (pygame.K_UP, pygame.K_DOWN, pygame.K_LEFT, pygame.K_RIGHT):
        ui_focus = soundtest_move(ui_focus, key)
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        preview_sound(items[ui_focus]["name"])
    elif key == pygame.K_o:
        write_sounds_readme()


def soundtest_click(pos):
    global ui_focus
    for i, it in enumerate(soundtest_layout()):
        if it["rect"].collidepoint(pos):
            ui_focus = i
            preview_sound(it["name"])
            return


def draw_sound_test(surface):
    if sound_test_return == "paused" and pause_backdrop is not None:
        surface.blit(pause_backdrop, (0, 0))
        surface.blit(cached(("dim", 190), lambda: _flat_surface((0, 0, 10), 190)), (0, 0))
    else:
        draw_title_scene(surface, 5, 140)
    draw_panel(surface, (24, 20, SCREEN_WIDTH - 48, 560), fill=(8, 10, 22, 245), radius=14)
    draw_text(surface, "SOUND TEST", font_big, WHITE, (SCREEN_WIDTH // 2, 22), center=True, outline=True)
    status = ("No sound device found" if not audio_ready else "Sound: OFF  (press M)" if not sound_on else f"Sound: {sound_status_text()}")
    draw_text(surface, "Pick a sound and press Enter / A (or click) to hear it.   " + status, font_small, (200, 208, 226), (SCREEN_WIDTH // 2, 80), center=True)
    items = soundtest_layout()
    shown = set()
    for it in items:
        if it["group"] not in shown:
            shown.add(it["group"])
            draw_text(surface, it["group"], font_tiny, lighten(it["color"], 0.45), (it["rect"].centerx, 98), center=True, shadow=False)
        draw_button(surface, it["rect"], it["color"], it["label"], font_tiny, -8)
    f = items[int(clamp(ui_focus, 0, len(items) - 1))]
    secs, versions = sound_info.get(f["name"], (0.0, 1))
    info = f"{f['name']}" + (f"     {secs:.2f} s     {versions} version{'s' if versions != 1 else ''}" + ("  (press again for the next one)" if versions > 1 else "") if audio_ready else "")
    if f["name"] in custom_sounds:
        info += "     YOUR FILE: " + ", ".join(custom_sounds[f["name"]])
    draw_text(surface, info, font_small, (255, 226, 130), (SCREEN_WIDTH // 2, 536), center=True)
    draw_text(surface, "Arrow keys / D-pad: move     Esc / B: back     O: set up a 'sounds' folder for your own sound files", font_tiny, (170, 178, 204), (SCREEN_WIDTH // 2, 562), center=True, shadow=False)


# ===========================================================================
# CUSTOMIZE screen (main menu button, or U): pick how each player's fighter looks
# ===========================================================================
custom_player = 0                  # which player's tab is showing
_custom_cache = None


def custom_layout():
    """Where everything is: 4 player tabs, one row for each part of the look, and the RANDOM / RESET / BACK buttons."""
    global _custom_cache
    if _custom_cache is None:
        tabs = [pygame.Rect(60 + i * 118, 92, 110, 36) for i in range(4)]
        rows = [pygame.Rect(60, 146 + i * 54, 440, 46) for i in range(len(LOOK_PARTS))]
        buttons = [pygame.Rect(60, 430, 140, 42), pygame.Rect(212, 430, 140, 42), pygame.Rect(364, 430, 136, 42)]
        _custom_cache = (tabs, rows, buttons)
    return _custom_cache


def custom_rects():
    tabs, rows, buttons = custom_layout()
    return tabs + rows + buttons                    # index 0-3 tabs, 4-8 rows, 9 RANDOM, 10 RESET, 11 BACK


def open_customize():
    global game_state, custom_player, ui_focus, ui_focus_visible
    custom_player, ui_focus, ui_focus_visible = 0, 4, True
    game_state = "customize"


def close_customize():
    global game_state
    game_state = "menu"


def custom_save():
    write_save(appearance=[dict(look) for look in appearance])


def custom_change(part, step):
    key, label, table = LOOK_PARTS[part]
    look = appearance[custom_player]
    for _ in range(len(table)):                                    # skip the looks you haven't unlocked yet
        look[key] = (look[key] + step) % len(table)
        if not look_locked(key, look[key]):
            break
    play_sound("ui_move")
    custom_save()


def custom_random():
    look = appearance[custom_player]
    for key, label, table in LOOK_PARTS:
        look[key] = random.choice([i for i in range(len(table)) if not look_locked(key, i)])
    play_sound("ui_select")
    custom_save()


def custom_reset():
    appearance[custom_player] = dict(DEFAULT_LOOK)
    play_sound("ui_back")
    custom_save()


def custom_key(key):
    global ui_focus, custom_player
    n = len(custom_rects())
    ui_focus = int(clamp(ui_focus, 0, n - 1))
    row = ui_focus - 4 if 4 <= ui_focus <= 8 else None
    if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_BACKSPACE):
        close_customize()
    elif key in CLASS_KEYS:                                           # 1-4: switch to that player
        custom_player = CLASS_KEYS.index(key)
    elif key == pygame.K_r:
        custom_random()
    elif key == pygame.K_UP:
        ui_focus = custom_player if ui_focus == 4 else ui_focus - 1 if row is not None else 8 if ui_focus >= 9 else ui_focus
    elif key == pygame.K_DOWN:
        ui_focus = 4 if ui_focus <= 3 else ui_focus + 1 if row is not None and row < 4 else 9 if row == 4 else ui_focus
    elif key in (pygame.K_LEFT, pygame.K_RIGHT):
        step = -1 if key == pygame.K_LEFT else 1
        if ui_focus <= 3:
            custom_player = int(clamp(custom_player + step, 0, 3))
            ui_focus = custom_player
        elif row is not None:
            custom_change(row, step)
        else:
            ui_focus = int(clamp(ui_focus + step, 9, 11))
    elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        if ui_focus <= 3:
            custom_player = ui_focus
        elif row is not None:
            custom_change(row, 1)
        elif ui_focus == 9:
            custom_random()
        elif ui_focus == 10:
            custom_reset()
        else:
            close_customize()


def custom_click(pos):
    global ui_focus, custom_player
    rects = custom_rects()
    for i, r in enumerate(rects):
        if not r.collidepoint(pos):
            continue
        ui_focus = i
        if i <= 3:
            custom_player = i
        elif i <= 8:
            custom_change(i - 4, -1 if pos[0] < r.x + 300 else 1)       # the left half of a row goes back, the right half forward
        elif i == 9:
            custom_random()
        elif i == 10:
            custom_reset()
        else:
            close_customize()
        return


PREVIEW_STEPS = 12


def look_preview_surface(index):
    """The fighter drawn big (3x) for the customize screen. It walks on the spot (12 frames of a walk cycle), so you see the legs and gear moving."""
    look = appearance[index]
    step = (pygame.time.get_ticks() // 85) % PREVIEW_STEPS

    def build():
        dummy = Player(0, MIRROR_COLORS[index], PLAYER_CONTROLS[index])
        dummy.look = dict(look)
        dummy.vx = 5.0
        dummy.walk_phase = step * math.tau / PREVIEW_STEPS
        sf = pygame.Surface((70, 96), pygame.SRCALPHA)
        dummy._render_body(sf, 35, 86, 1, 1.0, 0.0)
        return pygame.transform.scale(sf, (210, 288))
    return cached(("lookprev", index, step, tuple(sorted(look.items()))), build)


def look_swatch(index, key):
    """The colour of the current pick (the 'automatic' picks show what they turn into)."""
    look = appearance[index]
    if key == "armor":
        return ARMOR_COLORS[look["armor"]][1]
    accent = ACCENT_COLORS[look["accent"]][1] or MIRROR_COLORS[index]
    if key == "accent":
        return accent
    return VISOR_COLORS[look["visor"]][1] or tuple(min(255, c + 60) for c in accent)


def draw_customize(surface):
    draw_title_scene(surface, 5, 140)
    draw_panel(surface, (30, 20, SCREEN_WIDTH - 60, 560), fill=(8, 10, 22, 245), radius=14)
    draw_text(surface, "CUSTOMIZE YOUR FIGHTER", font_big, WHITE, (SCREEN_WIDTH // 2, 24), center=True, outline=True)
    tabs, rows, buttons = custom_layout()
    mouse = pygame.mouse.get_pos()
    for i, r in enumerate(tabs):
        col = MIRROR_COLORS[i]
        draw_button(surface, r, col if i == custom_player else darken(col, 0.55), f"PLAYER {i + 1}", font_tiny, -8)
        if i == custom_player:
            pygame.draw.rect(surface, WHITE, r.inflate(6, 6), 2, border_radius=14)
    look = appearance[custom_player]
    for i, (key, label, table) in enumerate(LOOK_PARTS):
        r = rows[i]
        focused = ui_focus_visible and ui_focus_pos == (r.x, r.y)
        lit = focused or r.collidepoint(mouse)
        draw_panel(surface, (r.x, r.y, r.width, r.height), fill=(40, 48, 80, 245) if lit else (22, 26, 44, 235),
                   border=(255, 230, 120, 255) if focused else (90, 104, 140, 255), radius=10)
        draw_text(surface, label, font_hud, (255, 214, 120), (r.x + 16, r.y + 13))
        name = table[look[key]][0]
        cx = r.x + 322
        if key in ("armor", "accent", "visor"):
            col = look_swatch(custom_player, key)
            pygame.draw.rect(surface, (14, 16, 26), (r.x + 220, r.y + 11, 28, 24), border_radius=5)
            pygame.draw.rect(surface, col, (r.x + 222, r.y + 13, 24, 20), border_radius=4)
        draw_text(surface, name, font_small, WHITE, (cx + 10, r.y + 14), center=True)
        locked_here = sum(1 for (k, i) in LOOK_LOCKS if k == key and look_locked(k, i))
        if locked_here:                                             # how many more looks this row has to unlock
            draw_text(surface, f"+{locked_here} locked", font_micro, (150, 156, 180), (r.x + 16, r.y + 31))
        for sx, direction in ((r.x + 202, -1), (r.right - 24, 1)):         # the < and > arrows
            ay = r.y + r.height // 2
            pygame.draw.polygon(surface, (255, 230, 120), [(sx + direction * 7, ay), (sx - direction * 5, ay - 8), (sx - direction * 5, ay + 8)])
    draw_button(surface, buttons[0], (200, 130, 60), "RANDOM  (R)", font_tiny, -8)
    draw_button(surface, buttons[1], (110, 120, 150), "RESET", font_small, -9)
    draw_button(surface, buttons[2], (96, 110, 150), "BACK", font_small, -9)
    pr = pygame.Rect(530, 92, 306, 380)
    slot = MIRROR_COLORS[custom_player]
    draw_panel(surface, tuple(pr), fill=(14, 18, 34, 235), border=lighten(slot, 0.1) + (255,), radius=12)
    draw_glow(surface, pr.centerx, pr.y + 220, 120, look_swatch(custom_player, "accent"), 0.22)
    draw_text(surface, f"PLAYER {custom_player + 1}", font_med, lighten(slot, 0.35), (pr.centerx, pr.y + 8), center=True, outline=True)
    pygame.draw.line(surface, (70, 80, 110), (pr.x + 30, pr.y + 330), (pr.right - 30, pr.y + 330), 2)
    img = look_preview_surface(custom_player)
    surface.blit(img, (pr.centerx - img.get_width() // 2, pr.y + 330 - img.get_height()))
    draw_text(surface, "Your picks are saved automatically.", font_tiny, (190, 198, 220), (pr.centerx, pr.y + 344), center=True, shadow=False)
    draw_text(surface, "Up / Down: choose a row     Left / Right (or click): change it     1-4: pick a player     R: random     Esc / B: back",
              font_tiny, (170, 178, 204), (SCREEN_WIDTH // 2, 500), center=True, shadow=False)
    draw_text(surface, "Every player can look different (MIRROR uses Player 1's look). Earn TROPHIES (Y on the menu) to unlock more looks!", font_tiny, (170, 178, 204),
              (SCREEN_WIDTH // 2, 522), center=True, shadow=False)


def trophy_layout():
    cells = []
    for i in range(len(TROPHIES)):
        col, row = i % 2, i // 2
        cells.append(pygame.Rect(48 + col * 408, 86 + row * 47, 396, 42))
    return cells, pygame.Rect(SCREEN_WIDTH // 2 - 70, 514, 140, 38)


def draw_trophies(surface):
    draw_title_scene(surface, 4, 150)
    draw_panel(surface, (30, 14, SCREEN_WIDTH - 60, 572), fill=(8, 10, 22, 245), radius=14)
    draw_text(surface, f"TROPHIES   {len(trophies)} / {len(TROPHIES)}", font_big, WHITE, (SCREEN_WIDTH // 2, 18), center=True, outline=True)
    cells, back = trophy_layout()
    for (tid, name, how), r in zip(TROPHIES, cells):
        got = tid in trophies
        draw_panel(surface, tuple(r), fill=(48, 38, 10, 235) if got else (18, 20, 34, 230), border=(255, 214, 90, 255) if got else (50, 56, 80, 255), radius=8)
        draw_trophy_icon(surface, r.x + 24, r.y + 21, got)
        draw_text(surface, name, font_small, (255, 230, 150) if got else (190, 194, 210), (r.x + 46, r.y + 3))
        draw_text(surface, how, font_tiny, (226, 230, 244) if got else (140, 146, 166), (r.x + 46, r.y + 22))
        looks = [f"{LOOK_PARTS[[p[0] for p in LOOK_PARTS].index(k)][2][i][0]} {k}" for (k, i), t in LOOK_LOCKS.items() if t == tid]
        if looks:                                                   # the look it unlocks, in the top right corner
            label = "+ " + looks[0].upper()
            draw_text(surface, label, font_micro, (140, 255, 200) if got else (110, 150, 140), (r.right - 8 - font_micro.size(label)[0], r.y + 5))
    draw_button(surface, back, (96, 110, 150), "BACK", font_small, -9)
    draw_text(surface, "Trophies are saved forever. Some unlock new looks in CUSTOMIZE (U).   Esc / B: back",
              font_tiny, (170, 178, 204), (SCREEN_WIDTH // 2, 562), center=True, shadow=False)


def open_trophies():
    global game_state
    game_state = "trophies"
    play_sound("ui_select")


def trophies_key(key):
    global game_state
    if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_y):
        game_state = "menu"
        play_sound("ui_back")


def trophies_click(pos):
    global game_state
    if trophy_layout()[1].collidepoint(pos):
        game_state = "menu"
        play_sound("ui_back")


# ===========================================================================
# RANKINGS: a top-10 board for each game mode, name entry for a new high score, and the HIGH SCORES screen
# ===========================================================================
BOARD_SIZE = 10
NAME_CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 "
NAME_MAX = 8
SQUAD_CODES = ("1P", "2P", "3P", "4P", "M2", "M3", "M4")
last_name = "PLAYER"
entry_name = []                  # the name being typed, one character per slot
entry_cursor = 0
entry_rank = 0
highlight = None                # (mode, rank) of the entry to flash on the HIGH SCORES screen
hs_tab = 0                      # which mode's board is showing
run_stopped = False             # you stopped the run yourself (R on the level-complete screen) instead of losing it
scores_button = None


def clean_name(raw):
    if not isinstance(raw, str):
        return ""
    return "".join(c for c in raw.upper() if c in NAME_CHARS).strip()[:NAME_MAX]


def squad_code(mode=None):
    mode = mode or run_mode
    return "1P" if mode[0] == "solo" else f"{coop_count(mode)}P" if mode[0] == "coop" else f"M{mode[1]}"


def clean_entry(raw):
    """One high-score entry from a save file, or None if anything in it is wrong."""
    if not isinstance(raw, dict):
        return None
    pts, name, detail = raw.get("score"), clean_name(raw.get("name")), raw.get("detail", "")
    if not isinstance(pts, int) or isinstance(pts, bool) or not 0 < pts <= 10 ** 9 or not name:
        return None
    return {"name": name, "score": pts, "squad": raw.get("squad") if raw.get("squad") in SQUAD_CODES else "1P",
            "difficulty": raw.get("difficulty") if isinstance(raw.get("difficulty"), str) and raw.get("difficulty") in DIFFICULTY_INFO else "normal",
            "crazy": raw.get("crazy") is True, "float": raw.get("float") is True, "detail": detail[:40] if isinstance(detail, str) else "",
            "day": raw.get("day") if isinstance(raw.get("day"), int) and not isinstance(raw.get("day"), bool) else 0, "remix": raw.get("remix") is True}


def clean_board(raw):
    entries = [e for e in (clean_entry(x) for x in raw) if e is not None] if isinstance(raw, list) else []
    entries.sort(key=lambda e: -e["score"])                       # (a stable sort: equal scores keep the order they were earned in)
    return entries[:BOARD_SIZE]


def board_rank(mode_key, pts):
    """The place (1 = best) this score would take on the board; ties go below the scores already there."""
    return 1 + sum(1 for e in highscores[mode_key] if e["score"] >= pts)


def board_qualifies(mode_key, pts):
    board = highscores[mode_key]
    return pts > 0 and (len(board) < BOARD_SIZE or pts > board[-1]["score"])


def add_highscore(mode_key, name, pts):
    """Put a score on the board (and save it). Returns its place."""
    rank = board_rank(mode_key, pts)
    entry = {"name": clean_name(name) or "PLAYER", "score": int(pts), "squad": squad_code(), "difficulty": difficulty, "crazy": bool(CRAZY_MODE), "float": bool(FLOAT_MODE), "detail": run_detail()[:40], "day": today_number(), "remix": bool(REMIX_RUN)}
    highscores[mode_key].insert(rank - 1, entry)
    del highscores[mode_key][BOARD_SIZE:]
    write_save(highscores={m: [dict(e) for e in highscores[m]] for m in GAME_MODES}, last_name=last_name)
    return rank


def end_screen_hint():
    if board_qualifies(board_key(), score):
        return f"NEW HIGH SCORE!  #{board_rank(board_key(), score)}   -   press R to enter your name"
    return "Press R to return to the menu"


def end_screen_continue():
    """R on the game-over / victory screen: enter your name if you made the board, otherwise back to the menu."""
    global game_state
    if board_qualifies(board_key(), score):
        open_name_entry()
    else:
        game_state = "menu"


def stop_run():
    """R on the level-complete screen: bank your score here (it goes through the same results / ranking screens as losing)."""
    global game_state, run_stopped
    run_stopped = True
    game_state = "defeat"


# ---- name entry ----
def open_name_entry():
    global game_state, entry_name, entry_cursor, entry_rank
    entry_name = list(clean_name(last_name) or "PLAYER")
    entry_cursor = len(entry_name)
    entry_rank = board_rank(board_key(), score)
    game_state = "name_entry"


def finish_name_entry(save=True):
    global last_name, game_state, highlight, hs_tab
    if save:
        name = clean_name("".join(entry_name)) or "PLAYER"
        last_name = name
        rank = add_highscore(board_key(), name, score)
        highlight, hs_tab = (board_key(), rank), GAME_MODES.index(board_key())
        game_state = "highscores"
    else:
        game_state = "menu"


def name_entry_key(event):
    """Type with the keyboard, or play it like an arcade machine: Up / Down change the letter, Left / Right move, Enter / A confirms."""
    global entry_cursor
    key = event.key
    if key in (pygame.K_RETURN, pygame.K_KP_ENTER):
        finish_name_entry()
    elif key == pygame.K_ESCAPE:
        finish_name_entry(save=False)
    elif key == pygame.K_BACKSPACE or (key == pygame.K_b and getattr(event, "synthetic", False)):
        if entry_cursor > 0:
            del entry_name[entry_cursor - 1]
            entry_cursor -= 1
            play_sound("ui_back")
    elif key == pygame.K_LEFT:
        entry_cursor = max(0, entry_cursor - 1)
        play_sound("ui_move")
    elif key == pygame.K_RIGHT:
        if entry_cursor < len(entry_name):                  # (the slot just after the name is the 'empty' one)
            entry_cursor += 1
            play_sound("ui_move")
    elif key in (pygame.K_UP, pygame.K_DOWN):
        if entry_cursor >= len(entry_name):                 # on the empty slot: Up / Down start a new letter at A
            if len(entry_name) < NAME_MAX:
                entry_name.append("A")
                play_sound("ui_move")
            return
        i = NAME_CHARS.index(entry_name[entry_cursor]) if entry_name[entry_cursor] in NAME_CHARS else 0
        entry_name[entry_cursor] = NAME_CHARS[(i + (-1 if key == pygame.K_UP else 1)) % len(NAME_CHARS)]
        play_sound("ui_move")
    else:
        ch = (getattr(event, "unicode", "") or "").upper()
        if len(ch) == 1 and ch in NAME_CHARS and len(entry_name) < NAME_MAX:
            entry_name.insert(entry_cursor, ch)
            entry_cursor += 1
            play_sound("ui_move")


def draw_name_entry(surface):
    draw_title_scene(surface, 4, 150)
    draw_glow(surface, SCREEN_WIDTH // 2, 200, 260, (255, 210, 90), 0.25)
    draw_text(surface, "NEW HIGH SCORE!", font_title, (255, 226, 130), (SCREEN_WIDTH // 2, 36), center=True, outline=True)
    draw_text(surface, f"{MODE_INFO[board_key()]['name']}   -   RANK #{entry_rank}", font_med, WHITE, (SCREEN_WIDTH // 2, 130), center=True, outline=True)
    draw_text(surface, f"{score:,}", font_big, (255, 236, 160), (SCREEN_WIDTH // 2, 168), center=True, outline=True)
    draw_text(surface, "ENTER YOUR NAME", font_hud, (200, 208, 226), (SCREEN_WIDTH // 2, 246), center=True)
    sw, gap = 54, 8
    x0 = (SCREEN_WIDTH - (NAME_MAX * sw + (NAME_MAX - 1) * gap)) // 2
    for i in range(NAME_MAX):
        r = pygame.Rect(x0 + i * (sw + gap), 282, sw, 70)
        active = i == entry_cursor
        draw_panel(surface, tuple(r), fill=(24, 30, 52, 240) if active else (12, 14, 28, 230), border=(255, 230, 120, 255) if active else (90, 104, 140, 255), radius=8)
        ch = entry_name[i] if i < len(entry_name) else ""
        if ch:
            draw_text(surface, ch if ch != " " else "_", font_title, WHITE, (r.centerx, r.y + 4), center=True, outline=True)
        if active and (pygame.time.get_ticks() // 400) % 2 == 0:
            pygame.draw.rect(surface, (255, 230, 120), (r.x + 8, r.bottom - 10, r.width - 16, 4), border_radius=2)
    draw_text(surface, "Type your name   -   Backspace: delete   -   Enter: done   -   Esc: skip", font_small, (200, 208, 226), (SCREEN_WIDTH // 2, 392), center=True)
    draw_text(surface, "Controller: Up / Down change the letter, Left / Right move, A: done, B: delete", font_small, (170, 178, 204), (SCREEN_WIDTH // 2, 418), center=True)
    draw_text(surface, f"{run_summary_line()}   -   {run_detail()}", font_tiny, (170, 178, 204), (SCREEN_WIDTH // 2, 470), center=True, shadow=False)


# ---- the HIGH SCORES screen ----
def scores_layout():
    n = len(GAME_MODES)
    w = (SCREEN_WIDTH - 120 - (n - 1) * 12) // n
    tabs = [pygame.Rect(60 + i * (w + 12), 80, w, 36) for i in range(n)]
    return tabs, pygame.Rect(SCREEN_WIDTH // 2 - 80, 526, 160, 40)


def scores_rects():
    tabs, back = scores_layout()
    return tabs + [back]


def open_highscores():
    global game_state, hs_tab, highlight
    highlight = None
    hs_tab = 0
    refresh_daily_board()
    game_state = "highscores"


def highscores_key(key):
    global hs_tab, ui_focus
    if key in (pygame.K_ESCAPE, pygame.K_b, pygame.K_BACKSPACE, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        close_highscores()
    elif key == pygame.K_LEFT:
        hs_tab = (hs_tab - 1) % len(GAME_MODES)
        play_sound("ui_move")
    elif key == pygame.K_RIGHT:
        hs_tab = (hs_tab + 1) % len(GAME_MODES)
        play_sound("ui_move")
    elif key in MODE_KEYS[:len(GAME_MODES)]:
        hs_tab = MODE_KEYS.index(key)
        play_sound("ui_move")


def close_highscores():
    global game_state
    game_state = "menu"


def highscores_click(pos):
    global hs_tab
    tabs, back = scores_layout()
    for i, r in enumerate(tabs):
        if r.collidepoint(pos):
            hs_tab = i
            play_sound("ui_move")
            return
    if back.collidepoint(pos):
        close_highscores()


def draw_highscores(surface):
    draw_title_scene(surface, 6, 150)
    draw_panel(surface, (30, 20, SCREEN_WIDTH - 60, 560), fill=(8, 10, 22, 245), radius=14)
    draw_text(surface, "HIGH SCORES", font_big, WHITE, (SCREEN_WIDTH // 2, 22), center=True, outline=True)
    tabs, back = scores_layout()
    for i, r in enumerate(tabs):
        key = GAME_MODES[i]
        col = MODE_INFO[key]["color"]
        draw_button(surface, r, col if i == hs_tab else darken(col, 0.55), MODE_INFO[key]["name"], font_small, -9)
        if i == hs_tab:
            pygame.draw.rect(surface, WHITE, r.inflate(6, 6), 2, border_radius=14)
    key = GAME_MODES[hs_tab]
    board = highscores[key]
    cols = (62, 120, 330, 440, 548)                       # rank, name, score, squad / difficulty, how far
    for x, label in zip(cols, ("#", "NAME", "SCORE", "SQUAD", "HOW FAR")):
        draw_text(surface, label, font_tiny, (255, 214, 120), (x, 130))
    for i in range(BOARD_SIZE):
        y = 154 + i * 35
        lit = highlight == (key, i + 1)
        flash = lit and (pygame.time.get_ticks() // 300) % 2 == 0
        draw_panel(surface, (50, y - 4, SCREEN_WIDTH - 100, 31), fill=(70, 60, 20, 235) if flash else (18, 22, 40, 215) if i % 2 == 0 else (12, 14, 28, 215), border=(255, 214, 90, 255) if lit else (40, 48, 74, 255), radius=6)
        if i < len(board):
            e = board[i]
            tag = ("" if e["difficulty"] == "normal" else DIFFICULTY_INFO[e["difficulty"]]["label"]) + (" CRAZY" if e.get("crazy") else "") + (" FLOAT" if e.get("float") else "") + (" REMIX" if e.get("remix") else "")
            medal = (255, 214, 90) if i == 0 else (205, 210, 222) if i == 1 else (214, 150, 90) if i == 2 else (226, 232, 246)
            draw_text(surface, str(i + 1), font_small, medal, (cols[0], y), shadow=False)
            draw_text(surface, e["name"], font_small, medal, (cols[1], y), shadow=False)
            draw_text(surface, f"{e['score']:,}", font_small, WHITE, (cols[2], y), shadow=False)
            draw_text(surface, (e["squad"] + ("  " + tag if tag else "")).strip(), font_tiny, (190, 198, 220), (cols[3], y + 3), shadow=False)
            draw_text(surface, e["detail"], font_tiny, (190, 198, 220), (cols[4], y + 3), shadow=False)
        else:
            draw_text(surface, str(i + 1), font_small, (90, 98, 120), (cols[0], y), shadow=False)
            draw_text(surface, "- - -", font_small, (90, 98, 120), (cols[1], y), shadow=False)
    draw_button(surface, back, (96, 110, 150), "BACK", font_small, -9)
    draw_text(surface, "Left / Right (or 1-4): switch mode      Enter / Esc / B: back", font_tiny, (170, 178, 204), (SCREEN_WIDTH // 2, 572), center=True, shadow=False)


# ===========================================================================
# PRIZE ROOM: after you beat a boss you walk into a vault and choose a reward
# ===========================================================================
PRIZE_COLORS = {"lives": (255, 110, 130), "jetpack": (120, 200, 255), "damage": (255, 160, 70), "rate": (255, 235, 110),
                "armor": (110, 170, 255), "scavenger": (255, 210, 80), "drone": DRONE_COLOR,
                **{"mod_" + m: MOD_INFO[m]["color"] for m in MOD_ORDER}}
PRIZE_WEAPON_INFO = {
    "rapid": ("RAPID FIRE", "A hail of very fast bullets"),
    "spread": ("SPREAD GUN", "Three shots in a fan"),
    "laser": ("LASER RIFLE", "Beams that pierce enemies"),
    "missile": ("MISSILES", "Rockets that explode"),
    "railgun": ("RAILGUN", "Massive damage per shot"),
    "grenade": ("GRENADES", "Lobbed bombs that explode"),
    "flamethrower": ("FLAMETHROWER", "Burns everything close"),
    "annihilator": ("ANNIHILATOR", "ONE shot kills any enemy"),
}
PRIZE_OTHER_INFO = {
    "lives": ("SPARE LIFE", "Start every level with 1 extra life"),
    "jetpack": ("JETPACK", "Fly! Full tank, yours for the run"),
    "damage": ("HEAVY ROUNDS", "+20% damage for the rest of the run"),
    "rate": ("QUICK TRIGGER", "Shoot 15% faster for the rest of the run"),
    "armor": ("ARMOR PLATING", "Take 12% less damage for the rest of the run"),
    "scavenger": ("SCAVENGER", "Enemies drop 6% more loot for the rest of the run"),
    "drone": ("COMBAT DRONE", "A helper that shoots. Q gives it your gun"),
    **{"mod_" + m: (MOD_INFO[m]["name"], MOD_INFO[m]["desc"]) for m in MOD_ORDER},
}
prize = None                     # the prize-room state while game_state == "prize_room"


def roll_prizes(count):
    """Pick which prizes are on offer: always at least one weapon (better ones the deeper you are), plus a mix of the rest."""
    weapons = ["rapid", "spread", "grenade", "flamethrower", "laser"]
    if level_index >= 1:
        weapons += ["missile"]
    if level_index >= 3:
        weapons += ["railgun"]
    equipped = {pl.weapon for pl in players}
    fresh_weapons = [w for w in weapons if w not in equipped] or weapons
    others = []
    if any(not pl.has_jetpack for pl in players):
        others.append("jetpack")
    others += [k for k in ("lives", "damage", "rate", "armor", "scavenger") if perks[k] < perk_cap(k)]
    if any(pl.drone_bonus < DRONE_CAP for pl in players):
        others.append("drone")
    others += ["mod_" + m for m in MOD_ORDER if any(m not in pl.mods for pl in players)]
    random.shuffle(others)
    items = [("weapon", random.choice(fresh_weapons))]
    if level_index >= 2 and len(fresh_weapons) > 1 and random.random() < 0.35 and count >= 4:
        items.append(("weapon", random.choice([w for w in fresh_weapons if w != items[0][1]])))
    while len(items) < count and others:
        items.append((others.pop(), None))
    while len(items) < count:                                        # (only if the other prizes ran out)
        extra = [w for w in weapons if ("weapon", w) not in items]
        if not extra:
            break
        items.append(("weapon", random.choice(extra)))
    random.shuffle(items)
    return items[:count]


def prize_picks_allowed():
    if MIRROR_MODE:
        return 1                                                     # the whole squad shares one pick
    return max(1, sum(1 for pl in players if pl.state != "dead"))    # otherwise each living player picks one


def stand_up_downed():
    """A new level or the prize room: anyone still knocked DOWN gets back up (with the revive health)."""
    for pl in players:
        if pl.state == "downed":
            pl.state, pl.hp = "normal", max(pl.hp, REVIVE_HP)


def enter_prize_room():
    stand_up_downed()
    """The boss is down: clear the field and walk everybody into the vault."""
    global game_state, prize, cam_x, max_cam_x
    enemies[:] = []
    bullets[:] = []
    pickups[:] = []
    explosions[:] = []
    flame_particles[:] = []
    mines[:] = []
    particles.clear()
    spawn_queue.clear()
    cam_x = max_cam_x = 0
    picks = prize_picks_allowed()
    count = picks + 2
    items = []
    for i, (kind, weapon) in enumerate(roll_prizes(count)):
        x = 190 + (500 * i / (count - 1) if count > 1 else 250)
        title, desc = PRIZE_WEAPON_INFO[weapon] if kind == "weapon" else PRIZE_OTHER_INFO[kind]
        color = PICKUP_COLORS[weapon] if kind == "weapon" else PRIZE_COLORS[kind]
        items.append({"kind": kind, "weapon": weapon, "x": int(x), "title": title, "desc": desc, "color": color, "taken": None})
    for i, pl in enumerate(players):
        if pl.state != "dead":
            pl.state = "normal"
        pl.x = 60 + i * (30 if MIRROR_MODE else 55)
        pl.y = GROUND_Y
        pl.vx = pl.vy = 0
        pl.invuln_timer = 0
    prize = {"items": items, "picks_left": picks, "claimed": set(), "timer": 0, "exit_open": False,
             "boss": boss_defeated_type, "msgs": []}
    game_state = "prize_room"
    for _ in range(3):
        spawn_sparks(450, 200, random.choice([(255, 220, 120), (120, 220, 255), (255, 130, 220)]), 22, 6, 40, 2, 0.1)


def apply_prize(item, receiver):
    """Give the prize. In mirror mode it goes to the whole squad; otherwise to the player who took it."""
    targets = list(players) if (MIRROR_MODE or receiver is None) else [receiver]
    kind = item["kind"]
    if kind == "weapon":
        for t in targets:
            t.pick_up_weapon(item["weapon"])
    elif kind == "jetpack":
        for t in targets:
            t.equip_jetpack()
    elif kind == "drone":
        for t in targets:
            t.drone_bonus = min(DRONE_CAP, t.drone_bonus + 1)
    elif kind.startswith("mod_"):
        for t in targets:
            t.add_mod(kind[4:])
    elif kind in perks:
        perks[kind] = min(perk_cap(kind), perks[kind] + 1)


def try_claim(pl):
    """A player pressed their shoot key: take the prize they're standing next to (if any are left for them)."""
    if prize is None or prize["picks_left"] <= 0 or pl.state == "dead":
        return False
    who = 0 if MIRROR_MODE else players.index(pl)
    if who in prize["claimed"]:
        return False
    candidates = players if MIRROR_MODE else [pl]
    best = None
    for it in prize["items"]:
        if it["taken"] is not None:
            continue
        for c in candidates:
            if c.state != "dead" and abs(c.x - it["x"]) < 55 and (best is None or abs(c.x - it["x"]) < best[0]):
                best = (abs(c.x - it["x"]), it, c)
    if best is None:
        return False
    _, it, _ = best
    apply_prize(it, None if MIRROR_MODE else pl)
    it["taken"] = who
    prize["claimed"].add(who)
    prize["picks_left"] -= 1
    spawn_sparks(it["x"], GROUND_Y - 120, it["color"], 36, 7, 46, 2, 0.1)
    add_shake(3)
    play_sound("prize_take")
    prize["msgs"].append({"text": it["title"] + "!", "x": it["x"], "y": GROUND_Y - 150, "color": it["color"], "life": 90})
    if prize["picks_left"] <= 0:
        prize["exit_open"] = True
        play_sound("door_open")
        prize["msgs"].append({"text": "EXIT OPEN  >>", "x": 735, "y": GROUND_Y - 190, "color": (130, 255, 160), "life": 200})
    return True


def twist_is_next():
    """True when the boss just beaten guards the FORTRESS CORE in the campaign: the next thing is the TITAN twist."""
    return GAME_MODE == "campaign" and not DAILY_RUN and special_run is None and level_index + 1 == MECH_LEVEL and STORY_ON


def straight_to_twist():
    """Count the level as cleared and save, then go right to the next level's story scene (the fake ending, then the TITAN)."""
    stand_up_downed()
    award_level_clear()
    save_checkpoint()
    start_level(level_index + 1)
    show_level_story()


def leave_prize_room():
    global game_state, victory_timer, prize
    prize = None
    award_level_clear()
    if is_final_level():
        award_run_bonus()
        game_state = "victory_cutscene"
        victory_timer = 0
    else:
        game_state = "level_complete"
        save_checkpoint()


# ---------------------------------------------------------------------------
# CONTINUE: after every CAMPAIGN level the run is saved (a "checkpoint"). Quit whenever you like; CONTINUE on the menu
# (or L) picks it up at the start of the next level, with your score, perks, guns, mods, drones and jetpacks.
# The checkpoint is wiped when the run ends (game over or victory) or when you start a new campaign.
# ---------------------------------------------------------------------------
checkpoint = None             # the saved run (loaded from the save file), or None
continue_button = None        # (where the CONTINUE button was drawn, for clicks)


def save_checkpoint():
    global checkpoint
    if GAME_MODE != "campaign" or DAILY_RUN or special_run is not None:
        return
    checkpoint = {
        "next_level": level_index + 1, "mode": list(run_mode), "auto_aim": bool(run_auto_aim), "classes": list(run_classes or []),
        "crazy": bool(CRAZY_MODE), "float": bool(FLOAT_MODE), "difficulty": difficulty, "score": int(score), "run_frames": int(run_frames),
        "perks": dict(perks), "boss_order": list(BOSS_ORDER), "level_order": list(LEVEL_ORDER), "secret_levels": sorted(secret_levels), "medic_healed": float(medic_healed),
        "coins": int(coins), "shop": dict(shop_levels),
        "players": [{"weapon": p.weapon, "mods": list(p.mods), "drone_bonus": int(p.drone_bonus), "drone_weapon": p.drone_weapon,
                     "jetpack": bool(p.has_jetpack), "grapple": bool(p.has_grapple), "flight": bool(p.jet_flight), "score": int(p.score), "kills": int(p.kills)} for p in players],
    }
    write_save(checkpoint=checkpoint)


def clear_checkpoint():
    global checkpoint
    if checkpoint is not None:
        checkpoint = None
        write_save(checkpoint=None)


def clean_checkpoint(raw):
    """A checkpoint from the save file: every part is checked, so a damaged file just means 'no checkpoint'."""
    try:
        if not isinstance(raw, dict):
            return None
        lvl = raw["next_level"]
        mode = raw["mode"]
        ok = (isinstance(lvl, int) and not isinstance(lvl, bool) and 1 <= lvl < CAMPAIGN_LEVELS
              and isinstance(mode, list) and mode and mode[0] in ("solo", "coop", "mirror")
              and all(isinstance(m, (str, int)) and not isinstance(m, bool) for m in mode)
              and isinstance(raw["classes"], list) and all(isinstance(c, str) and c in CLASSES for c in raw["classes"])
              and isinstance(raw["difficulty"], str) and raw["difficulty"] in DIFFICULTY_INFO
              and isinstance(raw["score"], int) and isinstance(raw["run_frames"], int)
              and isinstance(raw["perks"], dict) and all(isinstance(raw["perks"].get(k), int) for k in perks)
              and isinstance(raw["boss_order"], list) and sorted(raw["boss_order"]) in (sorted(BOSS_CYCLE), sorted(CLASSIC_BOSSES))      # (older saves have the old bosses)
              and isinstance(raw["players"], list) and raw["players"])
        if not ok:
            return None
        for p in raw["players"]:
            if not (isinstance(p, dict) and isinstance(p.get("weapon"), str) and p["weapon"] in WEAPON_STATS
                    and isinstance(p.get("mods"), list) and all(isinstance(m, str) and m in MOD_INFO for m in p["mods"])
                    and isinstance(p.get("drone_bonus"), int) and (p.get("drone_weapon") is None or p.get("drone_weapon") in DRONE_WEAPONS)):
                return None
        return raw
    except (KeyError, TypeError):
        return None


def continue_campaign():
    """CONTINUE: rebuild the saved run and start the next level."""
    global score, run_frames, BOSS_ORDER, medic_healed, shared_lives, checkpoint, coins
    global special_run
    special_run = None
    cp = clean_checkpoint(checkpoint)
    if cp is None:
        clear_checkpoint()
        return
    if cp["difficulty"] != difficulty:
        set_difficulty(cp["difficulty"], announce=False)
    mode = tuple(cp["mode"])
    start_mode(mode, cp["auto_aim"], crazy=cp.get("crazy") is True, classes=cp["classes"] or None, game_mode="campaign", float_mode=cp.get("float") is True)
    perks.update({k: cp["perks"][k] for k in perks})
    c, sh = cp.get("coins"), cp.get("shop")                    # the wallet and the shop upgrades (checked: a damaged save just means none)
    coins = c if isinstance(c, int) and not isinstance(c, bool) and 0 <= c < 10 ** 7 else 0
    caps = {it[0]: it[4] for it in SHOP_ITEMS}
    for k in shop_levels:
        v = sh.get(k) if isinstance(sh, dict) else 0
        shop_levels[k] = v if isinstance(v, int) and not isinstance(v, bool) and 0 <= v <= caps[k] else 0
    BOSS_ORDER = list(cp["boss_order"])
    global LEVEL_ORDER
    lo = cp.get("level_order")                                # (an older save has no order: the old fixed one)
    LEVEL_ORDER = list(lo) if isinstance(lo, list) and sorted(lo) == list(range(LEVEL_COUNT)) and all(isinstance(v, int) and not isinstance(v, bool) for v in lo) \
        and lo[-2:] == [FORTRESS_LEVEL, MECH_LEVEL] else list(range(LEVEL_COUNT))
    secret_levels.clear()
    secret_levels.update(x for x in cp.get("secret_levels", []) if isinstance(x, int))
    for p, saved in zip(players, cp["players"]):
        p.weapon, p.mods, p.drone_bonus, p.drone_weapon = saved["weapon"], list(saved["mods"])[:MOD_SLOTS], max(0, min(3, saved["drone_bonus"])), saved["drone_weapon"]
        p.score, p.kills = max(0, int(saved.get("score", 0))), max(0, int(saved.get("kills", 0)))
        if saved.get("jetpack") is True:
            p.equip_jetpack()
        p.has_grapple = saved.get("grapple") is True
        p.jet_flight = saved.get("flight") is True and p.has_jetpack
    start_level(cp["next_level"], keep_players=True)
    score, run_frames = max(0, cp["score"]), max(0, cp["run_frames"])
    hp = cp.get("medic_healed")
    medic_healed = float(hp) if isinstance(hp, (int, float)) and not isinstance(hp, bool) else 0.0
    show_notice(f"CONTINUE: welcome back! Level {cp['next_level'] + 1} of {CAMPAIGN_LEVELS}.", 300)
    checkpoint = cp                                            # (keep it: if you quit again during this level, you can still come back)
    write_save(checkpoint=cp)
    show_level_story()


# ---------------------------------------------------------------------------
# LEVEL BUILDER (X on the menu): make your own level. Pick a tool with 1-5, pick what it places with Q / E, click to put it down
# (right-click or the ERASER takes it away). A / D scroll along the level. B changes the boss, T the scenery, - and = the length.
# P plays it (solo). There are 3 slots ([ and ] switch); a level saves by itself whenever you play, switch slot or leave.
# ---------------------------------------------------------------------------
BUILD_ENEMIES = ["walker", "turret", "bomber", "shielded", "jumper", "sniper", "drone", "wasp", "gunship"]
BUILD_HAZARDS = ["vent", "toxic", "ice", "belt", "laser", "lava", "wind", "debris", "mine"]
BUILD_ITEMS = ["mech", "jetpack", "grapple"] + [k for k in PICKUP_COLORS if k in WEAPON_STATS]
BUILD_TOOLS = [("PLATFORM", ["platform"]), ("ENEMY", BUILD_ENEMIES), ("HAZARD", BUILD_HAZARDS), ("ITEM", BUILD_ITEMS), ("ERASER", ["eraser"])]
BUILD_KINDS = set(["platform"] + BUILD_ENEMIES + BUILD_HAZARDS + BUILD_ITEMS)
BUILD_BOSSES = list(STAGE_BOSSES) + ["dragon", "mothership", "fortress", "titan"] + list(CLASSIC_BOSSES)
BUILD_SLOTS = 3
BUILD_MIN_W, BUILD_MAX_W, BUILD_START, BUILD_ARENA, BUILD_MAX_ITEMS = 3000, 12000, 300, 800, 300
BUILD_HAZARD_W = {"toxic": 160, "ice": 280, "belt": 300, "lava": 140, "wind": 520, "debris": 520, "vent": 80, "laser": 40}
BUILD_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4, pygame.K_5)
custom_levels = [None] * BUILD_SLOTS                    # your saved levels (from the save file)
build = None                                            # the builder's state while it's open (see open_builder)
build_sprites = {}                                      # (the pictures of what you've placed)


def blank_custom():
    return {"width": 5000, "boss": "brute", "theme": 0, "items": []}


def clean_custom(raw):
    """One saved level, checked piece by piece (a damaged save file just gives an empty slot)."""
    try:
        if not isinstance(raw, dict):
            return None
        w, theme = raw["width"], raw["theme"]
        if not (isinstance(w, int) and not isinstance(w, bool) and BUILD_MIN_W <= w <= BUILD_MAX_W and isinstance(theme, int) and not isinstance(theme, bool)
                and 0 <= theme < len(THEMES) and isinstance(raw["boss"], str) and raw["boss"] in BUILD_BOSSES and isinstance(raw["items"], list)):
            return None
        items = []
        for it in raw["items"][:BUILD_MAX_ITEMS]:
            if (isinstance(it, list) and len(it) == 3 and isinstance(it[0], str) and it[0] in BUILD_KINDS
                    and all(isinstance(v, int) and not isinstance(v, bool) for v in it[1:]) and 0 <= it[1] <= w and 0 <= it[2] <= GROUND_Y):
                items.append([it[0], it[1], it[2]])
        return {"width": w, "boss": raw["boss"], "theme": theme, "items": items}
    except (KeyError, TypeError):
        return None


def builder_save():
    if build is None:
        return
    lv = clean_custom(build["level"])
    custom_levels[build["slot"]] = lv if lv is not None and lv["items"] else None       # (a level with nothing in it is just an empty slot)
    write_save(custom_levels=custom_levels)


def builder_load_slot(i):
    build["slot"] = i % BUILD_SLOTS
    lv = clean_custom(custom_levels[build["slot"]])
    build["level"] = lv if lv is not None else blank_custom()
    build["cam"], build["clear_armed"] = 0, 0
    build_sprites.clear()


def open_builder(msg=None):
    global game_state, build, special_run
    special_run = None
    if build is None:
        build = {"slot": 0, "tool": 0, "sub": [0] * len(BUILD_TOOLS), "cam": 0, "level": None, "msg": "", "msg_timer": 0, "clear_armed": 0}
        builder_load_slot(0)
    builder_msg(msg or "Click to place things. P plays your level!")
    game_state = "builder"


def close_builder():
    global game_state
    builder_save()
    game_state = "menu"


def builder_msg(text, frames=240):
    build["msg"], build["msg_timer"] = text, frames


def builder_kind():
    name, kinds = BUILD_TOOLS[build["tool"]]
    return kinds[build["sub"][build["tool"]] % len(kinds)]


def builder_item_pos(kind, wx, wy):
    """Where a thing really goes when you click at (wx, wy): snapped to a grid, the ground, or a sensible height."""
    lv = build["level"]
    x = int(clamp(round(wx / 20) * 20, BUILD_START, lv["width"] - BUILD_ARENA - 60))
    if kind == "platform":
        return int(clamp(x - 80, BUILD_START, lv["width"] - BUILD_ARENA - 220)), int(clamp(round(wy / 20) * 20, 160, 440))
    if kind in FLYING_KINDS:
        return x, int(clamp(wy, 110, 380))
    if kind in BUILD_ITEMS and kind != "mech":
        return x, int(clamp(wy, 110, GROUND_Y - 30))
    return x, GROUND_Y


def builder_place(pos):
    lv = build["level"]
    kind = builder_kind()
    wx, wy = pos[0] + build["cam"], pos[1]
    if pos[1] < 70 or pos[1] > SCREEN_HEIGHT - 62:          # (the bars at the top and bottom aren't part of the level)
        return False
    if kind == "eraser":
        return builder_erase(pos)
    if not BUILD_START <= wx <= lv["width"] - BUILD_ARENA:
        builder_msg("Not there: keep the START and the BOSS ARENA clear.", 150)
        play_sound("ui_back")
        return False
    if len(lv["items"]) >= BUILD_MAX_ITEMS:
        builder_msg(f"That's the most a level can hold ({BUILD_MAX_ITEMS} things).", 150)
        return False
    x, y = builder_item_pos(kind, wx, wy)
    if kind == "mech":                                       # (only one mech per level: a new one replaces the old one)
        lv["items"] = [it for it in lv["items"] if it[0] != "mech"]
    if [kind, x, y] in lv["items"]:
        return False
    lv["items"].append([kind, x, y])
    build["clear_armed"] = 0
    play_sound("ui_move")
    return True


def builder_erase(pos):
    lv = build["level"]
    wx, wy = pos[0] + build["cam"], pos[1]
    best = None
    for it in lv["items"]:
        cx, cy = (it[1] + 80, it[2] + 10) if it[0] == "platform" else (it[1], it[2] - 20)
        d = max(abs(cx - wx) / (2.2 if it[0] == "platform" else 1.0), abs(cy - wy))
        if d < 46 and (best is None or d < best[0]):
            best = (d, it)
    if best is None:
        return False
    lv["items"].remove(best[1])
    play_sound("ui_back")
    return True


def builder_key(key):
    """A key was pressed in the builder."""
    b, lv = build, build["level"]
    if key in BUILD_KEYS:
        b["tool"] = BUILD_KEYS.index(key)
    elif key in (pygame.K_q, pygame.K_e):
        n = len(BUILD_TOOLS[b["tool"]][1])
        b["sub"][b["tool"]] = (b["sub"][b["tool"]] + (1 if key == pygame.K_e else -1)) % n
    elif key == pygame.K_b:
        lv["boss"] = BUILD_BOSSES[(BUILD_BOSSES.index(lv["boss"]) + 1) % len(BUILD_BOSSES)]
        builder_msg("BOSS: " + boss_label(lv["boss"]), 120)
    elif key == pygame.K_t:
        lv["theme"] = (lv["theme"] + 1) % len(THEMES)
        builder_msg("SCENERY: " + THEMES[lv["theme"]]["name"], 120)
    elif key in (pygame.K_MINUS, pygame.K_EQUALS, pygame.K_PLUS):
        lv["width"] = int(clamp(lv["width"] + (-1000 if key == pygame.K_MINUS else 1000), BUILD_MIN_W, BUILD_MAX_W))
        lv["items"] = [it for it in lv["items"] if it[1] <= lv["width"] - BUILD_ARENA]          # (anything past the new end is removed)
        b["cam"] = clamp(b["cam"], 0, lv["width"] - SCREEN_WIDTH)
        builder_msg(f"LENGTH: {lv['width']}", 120)
    elif key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
        builder_save()
        builder_load_slot(b["slot"] + (1 if key == pygame.K_RIGHTBRACKET else -1))
        builder_msg(f"SLOT {b['slot'] + 1}" + ("" if custom_levels[b["slot"]] else "  (empty)"), 150)
    elif key == pygame.K_c:
        if b["clear_armed"] > 0:
            lv["items"] = []
            b["clear_armed"] = 0
            builder_msg("Cleared.", 120)
        else:
            b["clear_armed"] = 180
            builder_msg("Press C again to wipe this whole level.", 180)
    elif key in (pygame.K_p, pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
        play_custom()
    elif key in (pygame.K_ESCAPE, pygame.K_BACKSPACE):
        close_builder()


def update_builder():
    """Once a frame in the builder: A / D (or the arrows) scroll along the level."""
    b = build
    keys = pygame.key.get_pressed()
    step = (-14 if (keys[pygame.K_a] or keys[pygame.K_LEFT]) else 0) + (14 if (keys[pygame.K_d] or keys[pygame.K_RIGHT]) else 0)
    b["cam"] = clamp(b["cam"] + step, 0, b["level"]["width"] - SCREEN_WIDTH)
    if b["msg_timer"] > 0:
        b["msg_timer"] -= 1
    if b["clear_armed"] > 0:
        b["clear_armed"] -= 1


def custom_level_dict(data):
    """Turn a builder level into a real one (the same kind of thing generate_level makes)."""
    lv = generate_level(0)
    w = data["width"]
    arena_left = w - BUILD_ARENA
    items = data["items"]
    lv.update(index=data["theme"], width=w, arena_left=arena_left, arena_width=BUILD_ARENA, boss_type=data["boss"], boss_hp=420, boss_attack_base=60,
              difficulty_mult=1.3, miniboss=None, hazard="mixed",
              platforms=[pygame.Rect(x, y, 160, 20) for k, x, y in items if k == "platform"],
              spawns=[dict({"type": k, "x": x, "group": x // 500}, **({"y": y} if k in FLYING_KINDS else {}), **({"range": 100} if k in ("walker", "shielded") else {}))
                      for k, x, y in items if k in BUILD_ENEMIES],
              mine_spots=[x for k, x, y in items if k == "mine"],
              hazard_spots=[{"kind": k, "x": x - (BUILD_HAZARD_W[k] // 2 if k in GROUND_HAZARDS else 0), "w": BUILD_HAZARD_W[k], "dir": 1 if (x // 20) % 2 else -1}
                            for k, x, y in items if k in BUILD_HAZARDS and k != "mine"],
              ruins=[r for r in lv["ruins"] if r["x"] < w], fire_spots=[x for x in lv["fire_spots"] if x < arena_left])
    return lv


def play_custom():
    """P in the builder: play the level you made (solo, with the class you last used)."""
    global special_run, current_level, enemies, mines, hazards, pickups, mech_parked, secret_wall
    builder_save()
    data = clean_custom(build["level"])
    if data is None:
        return
    special_run = "custom"
    start_mode(("solo",), False, classes=run_classes if run_classes else None)
    current_level = custom_level_dict(data)
    enemies = build_enemies_for_level(current_level)
    mines = [Mine(mx) for mx in current_level["mine_spots"]]
    hazards = [Hazard(sp) for sp in current_level["hazard_spots"]]
    pickups = [Pickup(x, y, k) for k, x, y in data["items"] if k in BUILD_ITEMS and k != "mech"]
    mech = [x for k, x, y in data["items"] if k == "mech"]
    mech_parked = {"x": mech[0], "taken": False} if mech else None
    secret_wall = None
    movers.clear()
    surprise.update(next_in=10 ** 9, done=not CRAZY_MODE)
    show_notice("YOUR LEVEL!  Beat the boss at the end. Esc pauses (and lets you leave).", 300)


def builder_sprite(kind, x, y):
    """A stand-in object for something you've placed, so the builder can draw the real thing."""
    key = (kind, x, y)
    if key not in build_sprites:
        if kind in BUILD_ENEMIES:
            obj = Enemy(kind, x, y, 1.0)
        elif kind == "mine":
            obj = Mine(x)
        elif kind in BUILD_HAZARDS:
            obj = Hazard({"kind": kind, "x": x - (BUILD_HAZARD_W[kind] // 2 if kind in GROUND_HAZARDS else 0), "w": BUILD_HAZARD_W[kind], "dir": 1})
            obj.t = {"vent": VENT_BURST_AT + 10, "laser": LASER_ON_AT + 10, "wind": WIND_ON_AT + 10}.get(kind, 0)
            obj.shadows = [[x, 30]] if kind == "debris" else []
        elif kind in BUILD_ITEMS and kind != "mech":
            obj = Pickup(x, y, kind)
        else:
            obj = None
        build_sprites[key] = obj
    return build_sprites[key]


def draw_builder_item(surface, kind, x, y, cam, th, ghost=False):
    sx = int(x - cam)
    if kind == "platform":
        surface.blit(platform_surface(160, 20, th), (sx, y))
    elif kind == "mech":
        draw_mech_body(surface, sx, GROUND_Y, -1, -1, 0.25, empty=True)
    else:
        obj = builder_sprite(kind, x, y)
        if obj is None:
            return
        if kind in BUILD_HAZARDS and kind != "mine":
            obj.draw(surface, cam, th)
            draw_text(surface, HAZARD_NAMES[kind], font_tiny, (255, 220, 120), (sx, GROUND_Y - 74 if kind != "laser" else 150), center=True, outline=True)
        elif kind in BUILD_ITEMS:
            obj.draw(surface, cam, False)
        else:
            obj.draw(surface, cam)
    if ghost:
        pygame.draw.circle(surface, (255, 255, 255), (sx + (80 if kind == "platform" else 0), y + (10 if kind == "platform" else -4)), 5, 1)


def draw_builder(surface):
    b, lv = build, build["level"]
    cam = b["cam"]
    th = THEMES[lv["theme"]]
    draw_background(surface, cam, menu_level(lv["theme"]), False)
    # the start zone and the boss arena
    sx0, sx1 = int(BUILD_START - cam), int(lv["width"] - BUILD_ARENA - cam)
    if sx0 > 0:
        surface.blit(cached(("bzone",), lambda: _flat_surface((60, 200, 120), 40)), (0, 0), (0, 0, sx0, GROUND_Y))
        draw_text(surface, "START", font_med, (150, 255, 180), (max(60, sx0 - 110), GROUND_Y - 150), outline=True)
        pygame.draw.line(surface, (150, 255, 180), (sx0, 70), (sx0, GROUND_Y), 2)
    if sx1 < SCREEN_WIDTH:
        surface.blit(cached(("bzone2",), lambda: _flat_surface((220, 60, 50), 46)), (max(0, sx1), 0), (0, 0, SCREEN_WIDTH - max(0, sx1), GROUND_Y))
        pygame.draw.line(surface, (255, 120, 100), (sx1, 70), (sx1, GROUND_Y), 2)
        draw_text(surface, "BOSS ARENA", font_med, (255, 150, 130), (sx1 + 20, 90), outline=True)
        key = ("boss", lv["boss"], 0)
        if key not in build_sprites:
            build_sprites[key] = Boss(0, GROUND_Y, 100, 60, lv["boss"])
        boss_model = build_sprites[key]
        boss_model.x, boss_model.face_dir = lv["width"] - BUILD_ARENA // 2, -1
        boss_model.anim_phase += 0.05
        boss_model.wing += 0.15
        boss_model.draw(surface, cam)
    for kind, x, y in lv["items"]:
        if -560 < x - cam < SCREEN_WIDTH + 560:
            draw_builder_item(surface, kind, x, y, cam, th)
    # the thing you're about to place, under the mouse
    mx, my = pygame.mouse.get_pos()
    kind = builder_kind()
    if 70 <= my <= SCREEN_HEIGHT - 62:
        if kind == "eraser":
            pygame.draw.circle(surface, (255, 90, 80), (mx, my), 22, 3)
            pygame.draw.line(surface, (255, 90, 80), (mx - 14, my - 14), (mx + 14, my + 14), 3)
        elif BUILD_START <= mx + cam <= lv["width"] - BUILD_ARENA:
            gx, gy = builder_item_pos(kind, mx + cam, my)
            draw_builder_item(surface, kind, gx, gy, cam, th, ghost=True)
    # top bar: slot, boss, scenery, length
    draw_panel(surface, (0, 0, SCREEN_WIDTH, 66), fill=(8, 10, 20, 235), border=(110, 124, 150, 255), radius=0)
    draw_text(surface, f"LEVEL BUILDER   -   SLOT {b['slot'] + 1} / {BUILD_SLOTS}", font_med, (255, 200, 110), (14, 6))
    draw_text(surface, f"{len(lv['items'])} / {BUILD_MAX_ITEMS} things", font_tiny, (200, 208, 224), (SCREEN_WIDTH - 130, 12))
    draw_text(surface, f"BOSS (B): {lv['boss'].upper()}     SCENERY (T): {th['name']}     LENGTH (- / =): {lv['width']}     SLOT ([ / ])     CLEAR (C)",
              font_tiny, (226, 232, 246), (14, 42))
    # bottom bar: the tools
    by = SCREEN_HEIGHT - 58
    draw_panel(surface, (0, by, SCREEN_WIDTH, 58), fill=(8, 10, 20, 235), border=(110, 124, 150, 255), radius=0)
    for i, (name, kinds) in enumerate(BUILD_TOOLS):
        r = pygame.Rect(10 + i * 150, by + 6, 142, 30)
        on = i == b["tool"]
        draw_panel(surface, r, fill=(40, 70, 110, 240) if on else (20, 24, 36, 240), border=(130, 215, 255, 255) if on else (90, 96, 110, 255), radius=8)
        label = f"{i + 1} {name}" if len(kinds) == 1 else f"{i + 1} {kinds[b['sub'][i] % len(kinds)].upper()}"
        draw_text(surface, label, font_tiny, WHITE if on else (170, 176, 190), (r.centerx, r.y + 8), center=True)
    draw_text(surface, "Q / E: change what the tool places     A / D: scroll     RIGHT-CLICK: erase     P: PLAY     ESC: save + menu",
              font_tiny, (200, 208, 224), (14, by + 40))
    draw_text(surface, "P = PLAY", font_med, (130, 255, 160), (SCREEN_WIDTH - 130, by + 6))
    if b["msg_timer"] > 0:
        w = max(240, font_small.render(b["msg"], True, WHITE).get_width() + 40)
        draw_panel(surface, (SCREEN_WIDTH // 2 - w // 2, 76, w, 34), fill=(6, 8, 18, 220), border=(240, 200, 110, 255), radius=10)
        draw_text(surface, b["msg"], font_small, WHITE, (SCREEN_WIDTH // 2, 84), center=True)
    # a little map of the whole level along the top of the play area
    mw = SCREEN_WIDTH - 40
    pygame.draw.rect(surface, (20, 24, 36), (20, 116, mw, 6))
    pygame.draw.rect(surface, (220, 60, 50), (20 + int(mw * (lv["width"] - BUILD_ARENA) / lv["width"]), 116, int(mw * BUILD_ARENA / lv["width"]), 6))
    for kind, x, y in lv["items"]:
        pygame.draw.rect(surface, (255, 220, 120) if kind == "platform" else (255, 110, 110) if kind in BUILD_ENEMIES else (130, 215, 255),
                         (20 + int(mw * x / lv["width"]), 116, 2, 6))
    pygame.draw.rect(surface, WHITE, (20 + int(mw * cam / lv["width"]), 113, max(4, int(mw * SCREEN_WIDTH / lv["width"])), 12), 1)


def update_prize_room(keys):
    prize["timer"] += 1
    th = theme_for(current_level)
    for pl in players:
        if pl.state == "dead":
            continue
        pl.update(keys, [], SCREEN_WIDTH)
        pl.x = clamp(pl.x, 25, SCREEN_WIDTH - 25)
    if random.random() < 0.35:
        add_particle(random.uniform(80, 820), random.uniform(260, GROUND_Y - 20), random.uniform(-0.2, 0.2), random.uniform(-0.7, -0.2),
                     random.randint(70, 120), th["glow"], 3, 0.0, "mote", 1.0)
    for pt in particles:
        pt.update()
    particles[:] = [pt for pt in particles if pt.life > 0]
    for m in prize["msgs"]:
        m["y"] -= 0.7
        m["life"] -= 1
    prize["msgs"][:] = [m for m in prize["msgs"] if m["life"] > 0]
    if prize["exit_open"] and any(pl.state != "dead" and pl.x > 805 for pl in players):
        leave_prize_room()


def interact_key_label(pl):
    names = {pygame.K_j: "J", pygame.K_RCTRL: "R-CTRL", pygame.K_e: "E", pygame.K_KP5: "NUM 5"}
    label = "/".join(names.get(k, "?") for k in pl.controls["shoot"])
    if pl.controls.get("use_mouse_aim"):
        label += " or CLICK"
    return label


def wrap_text(text, width):
    lines, cur = [], ""
    for word in text.split():
        if cur and len(cur) + 1 + len(word) > width:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word).strip()
    if cur:
        lines.append(cur)
    return lines


def prize_icon(kind, weapon=None):
    """A big 96x96 picture for a prize (drawn once, then reused)."""
    def build():
        S = 96
        c = S // 2
        sf = pygame.Surface((S, S), pygame.SRCALPHA)
        if kind in ("weapon", "jetpack"):
            small = pygame.Surface((48, 48), pygame.SRCALPHA)
            ic = Pickup(24, 24, weapon if kind == "weapon" else "jetpack")
            ic.bob = 0
            ic.draw(small, 0, glow=False)
            sf.blit(pygame.transform.scale(small, (S, S)), (0, 0))
        elif kind == "lives":
            pygame.draw.rect(sf, (30, 32, 38, 255), (c - 26, c - 30, 52, 58), border_radius=22)
            pygame.draw.rect(sf, (86, 90, 100, 255), (c - 23, c - 27, 46, 52), border_radius=20)
            pygame.draw.rect(sf, (255, 110, 130, 255), (c - 17, c - 10, 34, 13), border_radius=5)
            pygame.draw.rect(sf, (255, 200, 210, 255), (c - 14, c - 8, 28, 4), border_radius=2)
            sf.blit(font_big.render("+1", True, (255, 235, 238)), (c - 22, c + 8))
        elif kind == "damage":
            pygame.draw.rect(sf, (255, 170, 70, 255), (c - 13, c - 26, 26, 42), border_radius=3)
            pygame.draw.polygon(sf, (255, 225, 160, 255), [(c - 13, c - 26), (c, c - 46), (c + 13, c - 26)])
            pygame.draw.rect(sf, (150, 100, 40, 255), (c - 13, c + 8, 26, 8))
            pygame.draw.polygon(sf, (255, 90, 40, 255), [(c - 11, c + 16), (c, c + 40), (c + 11, c + 16)])
            pygame.draw.polygon(sf, (255, 220, 90, 255), [(c - 5, c + 16), (c, c + 30), (c + 5, c + 16)])
        elif kind == "rate":
            pts = [(c + 8, c - 42), (c - 22, c + 4), (c - 3, c + 4), (c - 12, c + 40), (c + 24, c - 10), (c + 3, c - 10)]
            pygame.draw.polygon(sf, (255, 235, 110, 255), pts)
            pygame.draw.polygon(sf, (190, 140, 30, 255), pts, 3)
        elif kind == "armor":
            pts = [(c - 28, c - 30), (c + 28, c - 30), (c + 28, c + 4), (c, c + 40), (c - 28, c + 4)]
            pygame.draw.polygon(sf, (90, 140, 230, 255), pts)
            pygame.draw.polygon(sf, (200, 225, 255, 255), pts, 3)
            pygame.draw.polygon(sf, (140, 185, 250, 255), [(c - 18, c - 22), (c, c - 22), (c, c + 28), (c - 18, c + 2)])
        elif kind == "scavenger":
            pygame.draw.circle(sf, (150, 105, 25, 255), (c, c), 34)
            pygame.draw.circle(sf, (255, 205, 70, 255), (c, c), 30)
            pygame.draw.circle(sf, (255, 235, 150, 255), (c, c), 22, 3)
            sf.blit(font_big.render("$", True, (120, 80, 15)), (c - 13, c - 28))
        elif kind == "drone":
            for side in (-1, 1):
                pygame.draw.line(sf, (200, 230, 240, 255), (c + side * 18 - 14, c - 22), (c + side * 18 + 14, c - 22), 4)
                pygame.draw.line(sf, (90, 100, 120, 255), (c + side * 8, c - 4), (c + side * 18, c - 20), 4)
            pygame.draw.circle(sf, (40, 54, 66, 255), (c, c), 24)
            pygame.draw.circle(sf, DRONE_COLOR + (255,), (c, c), 20)
            pygame.draw.circle(sf, (230, 255, 250, 255), (c + 4, c + 2), 8)
            pygame.draw.circle(sf, (20, 40, 50, 255), (c + 5, c + 2), 3)
        elif kind == "mod_pierce":
            col = MOD_INFO["pierce"]["color"] + (255,)
            for cx2 in (c - 10, c + 14):
                pygame.draw.circle(sf, (70, 80, 100, 255), (cx2, c), 15)
                pygame.draw.circle(sf, (150, 160, 180, 255), (cx2, c), 15, 3)
            pygame.draw.line(sf, col, (c - 40, c), (c + 38, c), 6)
            pygame.draw.polygon(sf, col, [(c + 44, c), (c + 28, c - 11), (c + 28, c + 11)])
        elif kind == "mod_blast":
            col = MOD_INFO["blast"]["color"] + (255,)
            pts = []
            for i in range(16):
                r = 38 if i % 2 == 0 else 18
                a = math.tau * i / 16
                pts.append((c + math.cos(a) * r, c + math.sin(a) * r))
            pygame.draw.polygon(sf, col, pts)
            pygame.draw.polygon(sf, (255, 235, 170, 255), [(c + (x - c) * 0.5, c + (y - c) * 0.5) for x, y in pts])
        elif kind == "mod_homing":
            col = MOD_INFO["homing"]["color"] + (255,)
            pygame.draw.circle(sf, (70, 80, 100, 255), (c + 22, c - 18), 14)
            pygame.draw.circle(sf, col, (c + 22, c - 18), 14, 3)
            pygame.draw.circle(sf, col, (c + 22, c - 18), 4)
            pts = [(c - 34 + i * 4.4, c + 30 - math.sin(i / 10 * math.pi) * 38 - i * 2.2) for i in range(11)]
            pygame.draw.lines(sf, col, False, pts, 5)
            pygame.draw.circle(sf, WHITE + (255,), (int(pts[0][0]), int(pts[0][1])), 5)
        elif kind == "mod_leech":
            col = MOD_INFO["leech"]["color"] + (255,)
            pygame.draw.circle(sf, col, (c - 13, c - 8), 17)
            pygame.draw.circle(sf, col, (c + 13, c - 8), 17)
            pygame.draw.polygon(sf, col, [(c - 29, c - 1), (c + 29, c - 1), (c, c + 34)])
            pygame.draw.rect(sf, (255, 230, 235, 255), (c - 3, c - 16, 6, 24), border_radius=2)
            pygame.draw.rect(sf, (255, 230, 235, 255), (c - 12, c - 7, 24, 6), border_radius=2)
        return sf
    return cached(("prizeicon", kind, weapon), build)


def vault_surface(th):
    """The vault's back wall (bricks, pillars, an arch), drawn once per level theme."""
    def build():
        sf = pygame.Surface((SCREEN_WIDTH, GROUND_Y))
        top = darken(mix_color(th["sky"][0], th["ruin"], 0.5), 0.2)
        bottom = darken(mix_color(th["ruin_far"], th["sky"][1], 0.4), 0.45)
        for y in range(GROUND_Y):
            pygame.draw.line(sf, mix_color(top, bottom, y / GROUND_Y), (0, y), (SCREEN_WIDTH, y))
        brick = darken(bottom, 0.35)
        for row, y in enumerate(range(40, GROUND_Y, 30)):
            pygame.draw.line(sf, brick, (0, y), (SCREEN_WIDTH, y), 1)
            for x in range(-(row % 2) * 35, SCREEN_WIDTH, 70):
                pygame.draw.line(sf, brick, (x, y), (x, y + 30), 1)
        pygame.draw.ellipse(sf, mix_color(bottom, th["glow"], 0.22), (110, 70, 680, 620), 7)          # a big arch behind the prizes
        pygame.draw.ellipse(sf, mix_color(bottom, th["glow"], 0.1), (140, 100, 620, 560), 3)
        pygame.draw.rect(sf, darken(bottom, 0.5), (0, 0, SCREEN_WIDTH, 42))                          # ceiling beam
        pygame.draw.line(sf, mix_color(bottom, th["glow"], 0.3), (0, 42), (SCREEN_WIDTH, 42), 3)
        for px in (0, SCREEN_WIDTH - 64):                                                            # pillars
            for y in range(GROUND_Y):
                pygame.draw.line(sf, mix_color(lighten(bottom, 0.12), darken(bottom, 0.5), y / GROUND_Y), (px, y), (px + 63, y))
            pygame.draw.rect(sf, darken(bottom, 0.6), (px, 0, 64, 22))
            pygame.draw.rect(sf, darken(bottom, 0.6), (px - 4 if px else px, GROUND_Y - 24, 68, 24))
            pygame.draw.line(sf, lighten(bottom, 0.3), (px + 6, 24), (px + 6, GROUND_Y - 26), 2)
        for lx in (225, 450, 675):                                                                   # hanging lamps
            pygame.draw.line(sf, (20, 20, 26), (lx, 42), (lx, 78), 2)
            pygame.draw.polygon(sf, (30, 32, 40), [(lx - 18, 92), (lx + 18, 92), (lx + 8, 78), (lx - 8, 78)])
        return sf
    return cached(("vault", th["name"]), build)


def draw_prize_room(surface):
    th = theme_for(current_level)
    ticks = pygame.time.get_ticks()
    surface.blit(vault_surface(th), (0, 0))
    for lx in (225, 450, 675):
        draw_glow(surface, lx, 96, 130, th["glow"], 0.42 + 0.06 * math.sin(ticks / 200 + lx))
    tile = ground_tile(th)
    for gx in range(0, SCREEN_WIDTH, GROUND_TILE_W):
        surface.blit(tile, (gx, GROUND_Y))

    live = [pl for pl in players if pl.state != "dead"]
    for it in prize["items"]:
        x = it["x"]
        near = prize["picks_left"] > 0 and it["taken"] is None and any(abs(pl.x - x) < 55 for pl in live)
        locked = it["taken"] is None and prize["picks_left"] <= 0
        steel = mix_color((100, 106, 120), th["ground_top"], 0.3)
        pygame.draw.rect(surface, darken(steel, 0.45), (x - 38, GROUND_Y - 52, 76, 52), border_radius=3)         # the plinth
        pygame.draw.rect(surface, steel, (x - 34, GROUND_Y - 48, 68, 44), border_radius=3)
        pygame.draw.rect(surface, lighten(steel, 0.3), (x - 42, GROUND_Y - 58, 84, 9), border_radius=3)
        ring = it["color"] if not locked else (70, 74, 86)
        draw_glow(surface, x, GROUND_Y - 58, 46 if near else 34, ring, 0.9 if near else 0.55)
        if it["taken"] is None:
            bob = math.sin(ticks / 260 + x) * 6
            icon = prize_icon(it["kind"], it["weapon"])
            cy = GROUND_Y - 122 + bob
            if not locked:
                draw_glow(surface, x, cy, 70 if near else 56, it["color"], 0.7 if near else 0.45)
            else:
                icon.set_alpha(90)
            surface.blit(icon, (x - 48, int(cy) - 48))
            icon.set_alpha(255)
            if locked:                                                       # bars close over the ones you didn't pick
                for bx in range(x - 34, x + 35, 12):
                    pygame.draw.line(surface, (58, 62, 74), (bx, GROUND_Y - 176), (bx, GROUND_Y - 58), 3)
                pygame.draw.line(surface, (58, 62, 74), (x - 36, GROUND_Y - 176), (x + 36, GROUND_Y - 176), 4)
        pw = min(164, int(500 / max(1, len(prize["items"]) - 1)) - 12)          # labels never overlap, even with 4 prizes
        lines = wrap_text(it["desc"], max(14, pw // 8))
        ph = 34 + 15 * len(lines)
        draw_panel(surface, (x - pw // 2, 238, pw, ph), fill=(8, 10, 20, 205), border=lighten(it["color"], 0.1) + (255,) if (near and not locked) else (90, 98, 120, 255), radius=8)
        tfont = font_hud if font_hud.render(it["title"], True, WHITE).get_width() <= pw - 14 else font_small     # (long names use the smaller font)
        draw_text(surface, it["title"], tfont, it["color"] if not locked else (120, 126, 140), (x, 243 if tfont is font_hud else 245), center=True)
        for i, ln in enumerate(lines):
            draw_text(surface, ln, font_tiny, (226, 230, 244) if not locked else (120, 126, 140), (x, 266 + i * 15), center=True, shadow=False)
        if it["taken"] is not None:
            who = "TAKEN" if len(players) == 1 or MIRROR_MODE else f"TAKEN BY P{it['taken'] + 1}"
            draw_text(surface, who, font_tiny, (190, 200, 220), (x, GROUND_Y - 38), center=True, shadow=False)
        elif locked:
            draw_text(surface, "LOCKED", font_tiny, (140, 146, 160), (x, GROUND_Y - 38), center=True, shadow=False)

    ex = 845                                                                 # the exit gate
    openx = prize["exit_open"]
    gcol = (120, 255, 160) if openx else (255, 90, 80)
    pygame.draw.rect(surface, (14, 14, 20), (ex - 40, GROUND_Y - 180, 80, 180), border_radius=6)
    pygame.draw.rect(surface, mix_color((14, 14, 20), gcol, 0.25), (ex - 32, GROUND_Y - 172, 64, 172), border_radius=4)
    pygame.draw.rect(surface, gcol, (ex - 40, GROUND_Y - 180, 80, 180), 3, border_radius=6)
    pulse = 0.55 + 0.25 * math.sin(ticks / 220)
    draw_glow(surface, ex, GROUND_Y - 90, 100 if openx else 60, gcol, pulse if openx else 0.35)
    if openx:
        for i in range(3):
            a = (ticks // 160 + i) % 3
            col = tuple(int(v * (1.0 if a == 0 else 0.45)) for v in gcol)
            pygame.draw.polygon(surface, col, [(ex - 22 + i * 14, GROUND_Y - 112), (ex - 10 + i * 14, GROUND_Y - 98), (ex - 22 + i * 14, GROUND_Y - 84)])
        draw_text(surface, "EXIT", font_hud, gcol, (ex, GROUND_Y - 204), center=True, outline=True)
    else:
        for bx in range(ex - 28, ex + 29, 14):
            pygame.draw.line(surface, (40, 18, 22), (bx, GROUND_Y - 170), (bx, GROUND_Y - 4), 4)
        draw_text(surface, "LOCKED", font_hud, gcol, (ex, GROUND_Y - 204), center=True, outline=True)

    for pl in players:
        pl.draw(surface, 0)
    for pl in live:                                                           # "press J to take it" bubbles
        if prize["picks_left"] > 0 and (MIRROR_MODE and pl is players[0] or not MIRROR_MODE and players.index(pl) not in prize["claimed"]):
            cand = [it for it in prize["items"] if it["taken"] is None and any(abs(c.x - it["x"]) < 55 for c in (players if MIRROR_MODE else [pl]) if c.state != "dead")]
            if cand:
                tgt = [c for c in (players if MIRROR_MODE else [pl]) if c.state != "dead" and any(abs(c.x - it["x"]) < 55 for it in cand)]
                anchor = tgt[0] if tgt else pl
                label = f"{interact_key_label(pl)}: TAKE"
                w = font_tiny.render(label, True, WHITE).get_width() + 18
                draw_panel(surface, (int(anchor.x) - w // 2, int(anchor.y) - 96, w, 22), fill=(8, 10, 20, 225), border=(240, 210, 120, 255), radius=7)
                draw_text(surface, label, font_tiny, (255, 240, 170), (int(anchor.x), int(anchor.y) - 93), center=True, shadow=False)
    for pt in particles:
        pt.draw(surface, 0)
    for m in prize["msgs"]:
        draw_text(surface, m["text"], font_med, m["color"], (int(m["x"]), int(m["y"])), center=True, outline=True)
    draw_world_overlay(surface)
    if prize["timer"] < 32:                                                   # fade in from black
        fade = cached(("blackfade",), lambda: _solid((0, 0, 0)))
        fade.set_alpha(int(255 * (1 - prize["timer"] / 32)))
        surface.blit(fade, (0, 0))


def draw_prize_header(surface):
    th = theme_for(current_level)
    draw_panel(surface, (SCREEN_WIDTH // 2 - 270, 122, 540, 64), fill=(8, 10, 20, 215), border=lighten(th["glow"], 0.1) + (255,), radius=10)
    draw_text(surface, f"{boss_label(prize['boss'])} DEFEATED  -  PRIZE ROOM", font_med, lighten(th["glow"], 0.35), (SCREEN_WIDTH // 2, 127), center=True, outline=True)
    if prize["picks_left"] > 0:
        keys = interact_key_label(players[0]) if (MIRROR_MODE or len(players) == 1) else "  /  ".join(interact_key_label(pl) for pl in players)
        n = prize["picks_left"]
        msg = f"Walk up to a prize and press {keys} to take it.   Picks left: {n}"
    else:
        msg = "All picked! Walk through the exit on the right  >>"
    draw_text(surface, msg, font_small, (232, 236, 248), (SCREEN_WIDTH // 2, 158), center=True)


# ---------------------------------------------------------------------------
# Main loop
# ---------------------------------------------------------------------------
game_state = "intro"
intro_timer = 0
victory_timer = 0
players = []
current_level = None
level_index = 0
enemies = []
mines = []
bullets = []
pickups = []
explosions = []
flame_particles = []
bg_smoke = []
boss = None
boss_spawned = False
boss_active = False
boss_death_timer = 0     # counts up while a defeated boss blows up, before the prize room
boss_defeated_type = ""
cam_x = 0
max_cam_x = 0
menu_buttons = None
choice_buttons = None
pending_mode = None    # the mode picked on the menu, waiting for the aim / crazy questions
pending_crazy = False  # the answer to question 2 (True = crazy mode), waiting for the class pick
pending_float = False  # ...and whether FLOAT mode was picked too
pending_classes = []   # the classes picked so far (2 PLAYER: one for each player, in turn)
class_pick_index = 0   # whose turn it is to pick
class_buttons = None
pending_aim = False    # the answer to question 1 (True = auto-aim), waiting for question 2
crazy_buttons = None
secret_buffer = []
cheat_timer = 0

apply_saved_settings()
init_audio()
refresh_pads()
wake_tick = 0
play_frames = 0
slow_count = 0

running = True
async def _web_main():
    global AUTO_QUALITY, _gone, _rects, _t0, _t1, _t2, active_for_cam, ai_players, avg_x, b, base_lost, bomb_flash, boss, boss_active, boss_death_timer, boss_defeated_type, boss_fight_hurt, boss_spawned, br, btn1, btn2, btn3, btn4, btn5, btn6, btn7, btn_auto, btn_back, btn_manual, cam_x, card, cheat_timer, choice_buttons, class_buttons, collected, crazy_buttons, crazy_pick, credits_timer, crit, desired_cam, dx, dy, e, enemy, er, event, ex, fade, fire_held, float_pick, fp, fps_now, frame_counter, fx, game_state, goal, hit_mine, hurt_flash, i, input_mode, intro_timer, k, keys, kind, lo, loop_events, m, margin, max_cam_x, menu_buttons, mode_buttons, mouse_held, near_rects, nm, notice_timer, p, pad, pad_capture, pad_capture_timer, patrol, pending_aim, perf_draw_ms, perf_update_ms, picked, pill_hit, pk, play_frames, pr, pt, pulse, r, removed, running, s, score_credit, screen_shake, secret_buffer, shake_x, shake_y, shared_lives, show_perf, slow_count, sounds_this_frame, surf, t, tp, ui_focus, ui_focus_pos, ui_focus_visible, ui_last_state, victory_reached, victory_timer, visible_fires, wake_tick, wx, wy
    while running:
        await asyncio.sleep(0)          # (website: let the browser breathe every frame)
        clock.tick(frame_rate_now())
        _t0 = perf_counter()

        frame_counter += 1
        sounds_this_frame = 0
        if frame_counter % 60 == 1:                       # once a second: was a controller plugged in or pulled out?
            for _gone in refresh_pads():
                if game_state in ("playing", "prize_room"):
                    enter_pause()                         # a controller disconnected: pause so nobody gets hurt
        assign_pads()
        update_music()
        loop_events = list(pygame.event.get()) + pad_events()
        for event in loop_events:
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEMOTION:
                input_mode = "kbm"
                ui_focus_visible = False
            elif event.type == getattr(pygame, "WINDOWFOCUSLOST", -1):
                if game_state in ("playing", "prize_room"):
                    enter_pause()                         # you clicked away from the game: pause it
            elif event.type == pygame.KEYDOWN:
                if not getattr(event, "synthetic", False):
                    input_mode = "kbm"
                if game_state == "builder" and event.key != pygame.K_ESCAPE:   # the LEVEL BUILDER uses nearly every key itself
                    builder_key(event.key)
                    continue
                if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):          # on the simple screens Enter / A counts as Space / R
                    if game_state in ("intro", "victory_cutscene", "level_complete", "story", "boss_intro") or (game_state == "shop" and not ui_focus_visible):
                        event.key = pygame.K_SPACE
                    elif game_state in ("victory", "defeat", "vs_over"):
                        event.key = pygame.K_r
                if game_state == "inventory" and event.key != pygame.K_F11:      # the INVENTORY takes every key while it's open
                    inventory_key(event.key)
                    continue
                if game_state in ("credits", "missions") and event.key != pygame.K_F11:    # any key leaves these two screens
                    game_state = "menu"
                    play_sound("ui_back")
                    continue
                if event.key == pygame.K_ESCAPE:
                    if game_state in ("playing", "prize_room"):
                        enter_pause()
                    elif game_state == "paused":
                        paused_key(event.key)
                    elif game_state == "pad_settings":
                        padset_key(event.key)
                    elif game_state == "sound_test":
                        soundtest_key(event.key)
                    elif game_state == "customize":
                        custom_key(event.key)
                    elif game_state == "highscores":
                        highscores_key(event.key)
                    elif game_state == "trophies":
                        trophies_key(event.key)
                    elif game_state == "name_entry":
                        name_entry_key(event)
                    elif game_state == "vs_over":
                        return_to_menu()
                    elif game_state == "builder":
                        builder_key(event.key)
                    elif game_state == "story":
                        game_state = "playing"                # (Esc skips the story scene)
                    elif game_state == "shop":
                        leave_shop()
                    else:
                        pass                                    # (website: Esc on the menu doesn't quit)
                elif event.key == pygame.K_F11:
                    pygame.display.toggle_fullscreen()
                elif event.key in (pygame.K_TAB, pygame.K_F3):           # TAB works on every keyboard (Mac F-keys need fn)
                    show_perf = not show_perf
                elif event.key in (pygame.K_g, pygame.K_F4):
                    AUTO_QUALITY = False                      # you chose: the game stops switching it by itself
                    set_quality("low" if QUALITY == "high" else "high")
                elif event.key == pygame.K_m:
                    toggle_sound()
                elif event.key == pygame.K_n and game_state in ("menu", "playing", "paused"):
                    toggle_damage_numbers()
                elif event.key == pygame.K_a and game_state in ("menu", "paused"):
                    toggle_auto_switch()
                elif event.key == pygame.K_p and game_state in ("playing", "prize_room"):
                    enter_pause()
                elif game_state == "paused":
                    paused_key(event.key)
                elif game_state == "pad_settings":
                    padset_key(event.key)
                elif game_state == "sound_test":
                    soundtest_key(event.key)
                elif game_state == "customize":
                    custom_key(event.key)
                elif game_state == "highscores":
                    highscores_key(event.key)
                elif game_state == "trophies":
                    trophies_key(event.key)
                elif game_state == "name_entry":
                    name_entry_key(event)
                elif game_state == "menu" and event.key == pygame.K_l and checkpoint is not None:
                    continue_campaign()
                elif game_state == "menu" and event.key == pygame.K_k:
                    toggle_music()
                elif game_state == "menu" and event.key == pygame.K_f:
                    toggle_auto_fire()
                elif game_state == "menu" and event.key == pygame.K_y:
                    open_trophies()
                elif game_state == "menu" and event.key == pygame.K_h:
                    open_highscores()
                elif game_state == "menu" and event.key == pygame.K_u:
                    open_customize()
                elif game_state == "menu" and event.key == pygame.K_c:
                    open_pad_settings("menu")
                elif game_state == "menu" and event.key == pygame.K_t:
                    open_sound_test("menu")
                elif game_state == "menu" and event.key == pygame.K_z:
                    start_training()
                elif game_state == "menu" and event.key == pygame.K_o:
                    start_secret()
                elif game_state == "menu" and event.key == pygame.K_j:
                    refresh_missions()
                    game_state = "missions"
                    play_sound("ui_select")
                elif game_state == "menu" and event.key == pygame.K_v:
                    credits_timer = 0
                    game_state = "credits"
                    play_sound("ui_select")
                elif game_state == "menu" and event.key == pygame.K_x:
                    open_builder()
                elif game_state in ("menu", "aim_choice", "crazy_choice", "class_choice", "mode_choice") and event.key in UI_NAV_KEYS:
                    ui_key(event.key, loop_events)
                elif game_state == "menu" and event.key in (pygame.K_q, pygame.K_e):
                    cycle_difficulty(-1 if event.key == pygame.K_q else 1)
                elif game_state == "intro" and event.key == pygame.K_SPACE:
                    game_state = "menu"
                elif game_state == "boss_intro" and event.key in (pygame.K_SPACE, pygame.K_ESCAPE):
                    end_boss_intro()                  # (skip the boss's entrance)
                elif game_state == "victory_cutscene" and event.key == pygame.K_SPACE:
                    game_state = "victory"
                    victory_reached = True
                elif game_state == "menu":
                    if event.key == pygame.K_1:
                        pick_squad(("solo",))
                    elif event.key == pygame.K_2:
                        pick_squad(("coop",))
                    elif event.key == pygame.K_3:
                        pick_squad(("mirror", 2))
                    elif event.key == pygame.K_4:
                        pick_squad(("mirror", 3))
                    elif event.key == pygame.K_5:
                        pick_squad(("mirror", 4))
                    elif event.key == pygame.K_6:
                        pick_squad(("coop", 3))
                    elif event.key == pygame.K_7:
                        pick_squad(("coop", 4))
                elif game_state == "mode_choice":
                    if event.key in MODE_KEYS:
                        picked = ALL_MODES[MODE_KEYS.index(event.key)]
                        if picked != "vs" or vs_available(pending_mode):
                            choose_gamemode(picked)
                    elif event.key == pygame.K_x:
                        toggle_remix()
                    elif event.key in (pygame.K_b, pygame.K_BACKSPACE):
                        game_state = "menu"
                elif game_state == "aim_choice":
                    if event.key == pygame.K_1:
                        pending_aim, game_state = False, "crazy_choice"
                    elif event.key == pygame.K_2:
                        pending_aim, game_state = True, "crazy_choice"
                    elif event.key in (pygame.K_b, pygame.K_BACKSPACE):
                        game_state = "mode_choice"
                elif game_state == "crazy_choice":
                    if event.key == pygame.K_1:
                        go_class_choice(False)
                    elif event.key == pygame.K_2:
                        go_class_choice(True)
                    elif event.key == pygame.K_3:
                        go_class_choice(False, True)
                    elif event.key == pygame.K_4:
                        go_class_choice(True, True)
                    elif event.key in (pygame.K_b, pygame.K_BACKSPACE):
                        game_state = "aim_choice"
                elif game_state == "class_choice":
                    if event.key in CLASS_PICK_KEYS:
                        choose_class(CLASS_ORDER[CLASS_PICK_KEYS.index(event.key)])
                    elif event.key in (pygame.K_b, pygame.K_BACKSPACE):
                        class_back()
                elif game_state == "level_complete" and event.key == pygame.K_SPACE:
                    open_shop()
                elif game_state == "story":
                    if event.key == pygame.K_SPACE:
                        story_next()
                elif game_state == "shop":
                    if event.key == pygame.K_SPACE:
                        leave_shop()
                    elif event.key in SHOP_KEYS:
                        shop_buy(SHOP_KEYS.index(event.key))
                    elif event.key in UI_NAV_KEYS:
                        ui_key(event.key, loop_events)
                elif game_state == "level_complete" and event.key == pygame.K_r:
                    stop_run()
                elif game_state == "playing" and event.key == pygame.K_r and GAME_MODE == "endless" and horde is not None and horde["state"] == "break" and horde_base.state == "normal":
                    stop_run()                                                   # (between waves, R banks your score and ends the run)
                elif game_state in ("victory", "defeat") and event.key == pygame.K_r:
                    end_screen_continue()
                elif game_state == "vs_over":
                    if event.key == pygame.K_r:
                        vs_rematch()
                    elif event.key == pygame.K_b:
                        return_to_menu()
                elif game_state == "prize_room":
                    for p in players:
                        if event.key in p.controls["jump"]:
                            p.jump()
                        if event.key in p.controls["shoot"]:             # your shoot key takes the prize you're standing next to
                            try_claim(p)
                elif game_state == "playing":
                    for p in players:
                        if event.key in p.controls["jump"]:
                            p.jump()
                        if event.key in p.controls["ability"]:
                            p.use_ability()
                        if event.key in p.controls.get("bomb", []):
                            p.use_super_bomb()
                        if event.key in p.controls["drone"]:
                            p.hand_to_drone()                            # (works in a MECH too: it has its own key to jump out)
                        if event.key in p.controls.get("mech", []) and p.mech is not None:
                            p.leave_mech()
                        if event.key in p.controls.get("inventory", []):
                            open_inventory(p)
                            break

                if game_state == "playing":
                    secret_buffer.append(event.key)
                    secret_buffer[:] = secret_buffer[-len(LIVES_CODE):]
                    if secret_buffer[-len(LIVES_CODE):] == LIVES_CODE:
                        for p in players:
                            p.lives = 30
                        if MIRROR_MODE:
                            shared_lives = 30
                        cheat_timer = 120
                        secret_buffer = []
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and game_state == "builder":
                builder_erase(event.pos)
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if not getattr(event, "synthetic", False):
                    input_mode = "kbm"
                    ui_focus_visible = False
                if game_state == "paused":
                    pause_click(event.pos)
                elif game_state == "pad_settings":
                    padset_click(event.pos)
                elif game_state == "sound_test":
                    soundtest_click(event.pos)
                elif game_state == "customize":
                    custom_click(event.pos)
                elif game_state == "highscores":
                    highscores_click(event.pos)
                elif game_state == "trophies":
                    trophies_click(event.pos)
                elif game_state in ("credits", "missions"):
                    game_state = "menu"
                elif game_state == "prize_room":
                    if players and players[0].controls.get("use_mouse_aim"):
                        try_claim(players[0])
                elif game_state == "shop":
                    shop_click(event.pos)
                elif game_state == "story":
                    story_next()
                elif game_state == "builder":
                    builder_place(event.pos)
                elif game_state == "menu" and continue_button is not None and continue_button.collidepoint(event.pos):
                    continue_campaign()
                elif game_state == "menu" and train_button is not None and train_button.collidepoint(event.pos):
                    start_training()
                elif game_state == "menu" and builder_button is not None and builder_button.collidepoint(event.pos):
                    open_builder()
                elif game_state == "menu" and menu_buttons:
                    btn1, btn2, btn3, btn4, btn5, btn6, btn7 = menu_buttons
                    pill_hit = [nm for nm, r in zip(DIFFICULTIES, diff_buttons) if r.collidepoint(event.pos)]
                    if pill_hit:
                        set_difficulty(pill_hit[0])
                    elif ctrl_button is not None and ctrl_button.collidepoint(event.pos):
                        open_pad_settings("menu")
                    elif custom_button is not None and custom_button.collidepoint(event.pos):
                        open_customize()
                    elif scores_button is not None and scores_button.collidepoint(event.pos):
                        open_highscores()
                    elif btn1.collidepoint(event.pos):
                        pick_squad(("solo",))
                    elif btn2.collidepoint(event.pos):
                        pick_squad(("coop",))
                    elif btn3.collidepoint(event.pos):
                        pick_squad(("mirror", 2))
                    elif btn4.collidepoint(event.pos):
                        pick_squad(("mirror", 3))
                    elif btn5.collidepoint(event.pos):
                        pick_squad(("mirror", 4))
                    elif btn6.collidepoint(event.pos):
                        pick_squad(("coop", 3))
                    elif btn7.collidepoint(event.pos):
                        pick_squad(("coop", 4))
                elif game_state == "mode_choice" and remix_button is not None and remix_button.collidepoint(event.pos):
                    toggle_remix()
                elif game_state == "mode_choice" and mode_buttons:
                    for i, card in enumerate(mode_buttons[:-1]):
                        if card.collidepoint(event.pos):
                            if ALL_MODES[i] != "vs" or vs_available(pending_mode):
                                choose_gamemode(ALL_MODES[i])
                            break
                    else:
                        if mode_buttons[-1].collidepoint(event.pos):
                            game_state = "menu"
                elif game_state == "aim_choice" and choice_buttons:
                    btn_manual, btn_auto, btn_back = choice_buttons
                    if btn_manual.collidepoint(event.pos):
                        pending_aim, game_state = False, "crazy_choice"
                    elif btn_auto.collidepoint(event.pos):
                        pending_aim, game_state = True, "crazy_choice"
                    elif btn_back.collidepoint(event.pos):
                        game_state = "mode_choice"
                elif game_state == "crazy_choice" and crazy_buttons:
                    for i, (crazy_pick, float_pick) in enumerate(((False, False), (True, False), (False, True), (True, True))):
                        if crazy_buttons[i].collidepoint(event.pos):
                            go_class_choice(crazy_pick, float_pick)
                            break
                    else:
                        if crazy_buttons[-1].collidepoint(event.pos):
                            game_state = "aim_choice"
                elif game_state == "class_choice" and class_buttons:
                    for i, card in enumerate(class_buttons[:-1]):
                        if card.collidepoint(event.pos):
                            choose_class(CLASS_ORDER[i])
                            break
                    else:
                        if class_buttons[-1].collidepoint(event.pos):
                            class_back()

        if game_state == "intro":
            intro_timer += 1
        if game_state == "victory_cutscene":
            victory_timer += 1

        if cheat_timer > 0:
            cheat_timer -= 1

        if game_state == "playing":
            keys = InputKeys(pygame.key.get_pressed(), pad_keys_down())
            mouse_held = pygame.mouse.get_pressed()[0] and input_mode == "kbm"

            update_movers()
            if special_run == "training":
                update_training()
            for p in players:
                if p.state == "respawning":
                    p.update_respawn()
                elif p.state == "downed":
                    p.update_downed()
                    continue
                else:
                    p.update(keys, current_level["platforms"], current_level["width"])
                    dx, dy = p.aim_direction(cam_x, keys)
                    p.last_aim_dx, p.last_aim_dy = dx, dy
                    fire_held = (p.controls["use_mouse_aim"] and mouse_held) or any(keys[k] for k in p.controls["shoot"]) or auto_fire_wanted(p)
                    p.tick_charge(fire_held, dx, dy)
                    if fire_held and p.state == "normal" and p.gun_jam <= 0:          # (an EMP jams your gun for a moment)
                        if p.weapon == "flamethrower":
                            p.use_ammo()                                   # (the flamethrower burns ammo every frame it's on)
                        if p.weapon == "flamethrower" and vkind(p) != "tank":     # (a TANK always fires its cannon)
                            apply_flamethrower(p, dx, dy, enemies, boss, flame_particles, pickups)
                        else:
                            p.shoot(bullets, dx, dy)

            active_for_cam = [p for p in players if p.state != "dead"]
            if active_for_cam:
                avg_x = sum(p.x for p in active_for_cam) / len(active_for_cam)
            else:
                avg_x = players[0].x
            desired_cam = clamp(avg_x - SCREEN_WIDTH // 2, 0, current_level["width"] - SCREEN_WIDTH)
            if boss_active and BOSS_CAM_FOLLOW:           # BOSS FIGHT: the screen follows you both ways (it glides, so it doesn't jerk)
                lo = max(0, current_level["arena_left"] - BOSS_CAM_LEFT_ROOM)
                goal = clamp(desired_cam, min(lo, current_level["width"] - SCREEN_WIDTH), max(0, current_level["width"] - SCREEN_WIDTH))
                cam_x += (goal - cam_x) * BOSS_CAM_GLIDE
                if abs(goal - cam_x) < 0.5:
                    cam_x = goal
            else:
                max_cam_x = max(max_cam_x, desired_cam)
                cam_x = max_cam_x
            update_drones()

            for p in players:
                if boss_active:
                    p.x = clamp(p.x, current_level["arena_left"] + 30, current_level["width"] - 30)
                elif p.state == "normal":
                    p.x = max(p.x, cam_x + 20)

            if not boss_spawned and any(p.x > current_level["arena_left"] - 20 for p in players):
                boss_spawned = True
                boss_active = True
                boss_fight_hurt = False
                boss = Boss(
                    current_level["arena_left"] + current_level["arena_width"] // 2 + 100,
                    GROUND_Y,
                    int(current_level["boss_hp"] * dcfg()["boss_hp"] * squad_boss_mult() * (REMIX_HP if remix_partner else 1.0)),
                    current_level["boss_attack_base"],
                    current_level["boss_type"],
                )
                play_sound("boss_roar")
                start_boss_intro()                    # (CAMPAIGN: the boss makes its big entrance first)

            wake_tick += 1
            if wake_tick % 6 == 0:                # check who should wake up ten times a second
                update_wakeups()
            ai_players = horde_targets() if horde_base is not None else players          # (in ENDLESS the base is a target too)
            for enemy in enemies:
                if enemy.alive:
                    if enemy.awake:
                        patrol = getattr(enemy, "patrol_range", None)
                        if horde_base is not None:
                            horde_steer(enemy, ai_players)
                        enemy.update(ai_players, bullets, explosions, enemies, patrol)
                    elif enemy.protect_timer > 0:
                        enemy.protect_timer -= 1
            if spawn_queue:                       # e.g. the two halves of a splitter that just died
                enemies.extend(spawn_queue)
                spawn_queue.clear()

            if boss is not None:
                boss.update(players, bullets, enemies, current_level["arena_left"], current_level["width"])

            for m in mines:
                if not m.alive:
                    continue
                if m.state == "armed":
                    for p in players:
                        if p.state == "normal" and abs(p.x - m.x) < MINE_TRIGGER_RADIUS and p.y >= GROUND_Y - 6:
                            m.trigger()
                            break
                    if m.state == "armed":
                        for enemy in enemies:
                            if enemy.alive and enemy.awake and abs(enemy.x - m.x) < MINE_TRIGGER_RADIUS and enemy.y >= GROUND_Y - 5:   # flyers and sleepers don't set off mines
                                m.trigger()
                                break
                m.update(players, enemies, boss, explosions)
            mines[:] = [m for m in mines if m.alive]
            update_hazards()
            update_score_fx()
            update_heal_zones()
            update_secret_wall()
            update_mech_parked()
            update_horde()
            update_vs()

            for b in bullets[:]:
                if b.owner == "player":
                    hit_mine = False
                    for m in mines:
                        if m.alive and m.state == "armed" and b.get_rect().colliderect(m.get_rect()):
                            m.trigger()
                            hit_mine = True
                            break
                    if hit_mine and b.style != "laser":
                        if b in bullets:
                            bullets.remove(b)
                        continue
                    br = b.get_rect().inflate(10, 10)
                    for s in bullets:                                   # shoot down a boss's HEAT SEEKER
                        if s.alive and s.owner == "enemy" and s.style == "seeker" and br.collidepoint(s.x, s.y):
                            s.alive = False
                            mission_event("seeker")
                            explosions.append(Explosion(s.x, s.y, scale=0.5))
                            play_sound("explosion", s.x)
                            if b.style != "laser" and b in bullets:
                                b.alive = False
                            break

            # Only enemies near the screen can be hit or touch you, so only they are checked (much less work).
            near_rects = [(e, e.get_rect()) for e in enemies if e.alive and -260 < e.x - cam_x < SCREEN_WIDTH + 260]
            for b in bullets[:]:
                b.update(current_level["width"])
                if not b.alive:
                    bullets.remove(b)
                    continue

                if b.owner == "player":
                    removed = False
                    score_credit = (b.shooter, frame_counter) if b.shooter is not None else None
                    br = b.get_rect()
                    for enemy, er in near_rects:
                        if not enemy.alive or id(enemy) in b.hit_ids:
                            continue
                        if br.colliderect(er):
                            enemy.take_damage(b.damage, from_dx=b.dx)
                            b.hit_ids.add(id(enemy))
                            if b.style in SPLASH_STYLES:
                                explosions.append(Explosion(b.x, b.y, scale=blast_mult(b)))
                                apply_splash(b.x, b.y, b.splash_radius * blast_mult(b), b.splash_damage * (1.5 if blast_mult(b) > 1 else 1), enemies, boss, id(enemy))
                                removed = True
                            elif b.style == "laser":
                                b.pierce_left -= 1
                                removed = b.pierce_left <= 0
                            else:
                                b.pierce_left -= 1                       # (Piercing Rounds give a bullet more than one life)
                                removed = b.pierce_left <= 0
                                if b.tip_blast:
                                    bullet_tip_blast(b, id(enemy))
                            if not enemy.alive:
                                bullet_kill_bonus(b)
                            if not enemy.alive and random.random() < drop_chance():
                                kind = random_pickup_kind()
                                pickups.append(Pickup(enemy.x, enemy.y - enemy.height // 2, kind))
                            if removed:
                                break
                    if not removed and boss is not None and boss.alive and id(boss) not in b.hit_ids and b.get_rect().colliderect(boss.get_rect()):
                        crit = b.style != "annihilator" and boss.weak_spot_hit(b.x, b.y, b.radius)        # WEAK SPOT: double damage
                        if crit:
                            mission_event("weak")
                            wx, wy = boss.weak_spot()
                            spawn_sparks(wx, wy, (255, 220, 90), 8, 5, 18)
                        boss.take_damage(boss.max_hp * ANNIHILATOR_BOSS_SHARE / (0.2 if boss.shield_timer > 0 else 1) if b.style == "annihilator" else b.damage * (WEAK_SPOT_MULT if crit else 1.0))   # (it even cuts through a shield)
                        b.hit_ids.add(id(boss))
                        if b.style in SPLASH_STYLES:
                            explosions.append(Explosion(b.x, b.y, scale=blast_mult(b)))
                            apply_splash(b.x, b.y, b.splash_radius * blast_mult(b), b.splash_damage * (1.5 if blast_mult(b) > 1 else 1), enemies, boss, id(boss))
                            removed = True
                        elif b.style == "laser":
                            b.pierce_left -= 1
                            removed = b.pierce_left <= 0
                        else:
                            b.pierce_left -= 1
                            removed = b.pierce_left <= 0
                            if b.tip_blast:
                                bullet_tip_blast(b, id(boss))
                        if not boss.alive:
                            bullet_kill_bonus(b)
                    if not removed and GAME_MODE == "vs":                          # VS: your bullets hit the other fighters
                        for tp in players:
                            if tp is b.shooter or tp.state != "normal" or id(tp) in b.hit_ids:
                                continue
                            if br.colliderect(tp.get_rect()):
                                removed = vs_bullet_hit(b, tp)
                                if removed:
                                    break
                    if removed and b in bullets:
                        bullets.remove(b)
                else:
                    if horde_base is not None and horde_base.state == "normal" and b.get_rect().colliderect(horde_base.get_rect()):
                        horde_base.take_hit(b.damage)                                        # enemy shots hit the base too
                        if b in bullets:
                            bullets.remove(b)
                        continue
                    for p in players:
                        if p.state == "normal" and b.get_rect().colliderect(p.get_rect()):
                            if b.style == "emp" and p.invuln_timer <= 0 and p.shield_timer <= 0:
                                p.emp_hit()                   # an EMP hit: jetpack off + drained, gun jammed, slowed down
                            p.take_hit(b.damage)
                            if b in bullets:
                                bullets.remove(b)
                            break

            for p in players:
                if p.state != "normal":
                    continue
                pr = p.get_rect()
                for enemy, er in near_rects:
                    if enemy.kind != "bomber" and enemy.alive and enemy.awake and er.colliderect(pr):
                        p.take_hit(MINIBOSS_CONTACT if enemy.miniboss else CONTACT_DAMAGE)
                if boss is not None and boss.alive and p.get_rect().colliderect(boss.get_rect()):
                    p.take_hit(BOSS_CONTACT_DAMAGE)
            horde_contact()

            for pk in pickups[:]:
                pk.update()
                collected = False
                for p in players:
                    if p.get_rect().colliderect(pk.get_rect()):
                        if pk.kind == "health":
                            if GAME_MODE == "vs":
                                p.hp = min(max_hp(), p.hp + 50)           # (VS: health pickups heal instead of giving a life)
                            else:
                                p.lives += 1
                        elif pk.kind == "jetpack":
                            p.equip_jetpack()
                        elif pk.kind == "superbomb":
                            if p.super_bombs == 0:
                                show_notice("SUPER BOMB!  Press the BOMB key (I, or LT on a controller) to blow up every enemy on the screen.", 300)
                            p.super_bombs = min(SUPER_BOMB_MAX, p.super_bombs + 1)
                        elif pk.kind == "grapple":
                            if not p.has_grapple:
                                show_notice("GRAPPLING HOOK!  Press DOWN (S) to zip up to a platform above you.", 300)
                            p.has_grapple = True
                        else:
                            if pk.kind == "annihilator":
                                show_notice("ANNIHILATOR!  The rarest gun of all: ONE shot kills any enemy.", 300)
                            p.pick_up_weapon(pk.kind, equip=auto_switch)   # (into your INVENTORY, full - and into your hands if AUTO-SWITCH is on)
                            mission_event("pickup")
                        play_sound("pickup_" + (pk.kind if pk.kind in ("health", "jetpack") else "jetpack" if pk.kind in ("grapple", "superbomb") else "weapon"), p.x)
                        collected = True
                        break
                if collected:
                    pickups.remove(pk)

            for fp in flame_particles[:]:
                fp.update()
                if fp.life <= 0:
                    flame_particles.remove(fp)

            update_ambient(cam_x, current_level)
            if random.random() < 0.12:
                visible_fires = [fx for fx in current_level["fire_spots"] if -30 < fx - cam_x < SCREEN_WIDTH + 30]
                if visible_fires:
                    spawn_smoke(random.choice(visible_fires), GROUND_Y - 30, 1, 5)
            for pt in particles:
                pt.update()
            particles[:] = [pt for pt in particles if pt.life > 0]
            screen_shake *= 0.86
            if screen_shake < 0.3:
                screen_shake = 0.0
            if hurt_flash > 0:
                hurt_flash -= 1
            if bomb_flash > 0:
                bomb_flash -= 1

            update_surprises()            # CRAZY: a surprise every few seconds. NORMAL: one per level.
            handle_death_blasts()
            enemies[:] = [e for e in enemies if e.alive or not getattr(e, "blast_done", False)]     # dead ones are removed
            if not boss_active:                   # the screen never scrolls back, so anything far behind it is out of the game for good
                enemies[:] = [e for e in enemies if e.x > cam_x - 800]

            for ex in explosions[:]:
                ex.update()
                if ex.timer <= 0:
                    explosions.remove(ex)

            if boss is not None and not boss.alive:
                if boss_death_timer == 0:
                    boss_defeated_type = boss.boss_type
                    award_boss_kill()
                boss_death_timer += 1
                t = boss_death_timer                      # the boss blows up, the field is cleared, then it's off to the prize room
                for p in players:
                    p.invuln_timer = max(p.invuln_timer, 5)
                bullets[:] = [b for b in bullets if b.owner == "player"]
                for e in enemies:
                    if e.alive:
                        e.take_damage(999)
                if t < 80:
                    boss.hit_flash = 6 if t % 8 < 4 else 0
                    if t % 7 == 1:
                        explosions.append(Explosion(boss.x + random.uniform(-boss.width / 2, boss.width / 2),
                                                    boss.y - random.uniform(0.1, 0.95) * boss.height, scale=random.uniform(1.0, 1.8)))
                elif t == 80:
                    explosions.append(Explosion(boss.x, boss.y - boss.height / 2, scale=3.2))
                    spawn_sparks(boss.x, boss.y - boss.height / 2, (255, 220, 140), 40, 9, 50, 3, 0.12)
                    add_shake(14)
                    play_sound("boss_die")
                    for pad in pads:
                        pad.rumble(0.9, 500)
                if t >= 80 and remix_tag_in():                # BOSS RUSH REMIX: the partner jumps in (the fight goes on)
                    boss_fight_hurt = False
                elif t >= 125 and special_run is not None:
                    end_special(True)          # (your own level: beaten!)
                elif t >= 125:
                    if is_final_level():       # the FINAL boss: no prize room, straight to the victory cutscene
                        earn_run_won()
                        award_level_clear()
                        award_run_bonus()
                        game_state = "victory_cutscene"
                        victory_timer = 0
                    elif twist_is_next():      # the FORTRESS CORE in the campaign: no prize room, no "next level" screen, no shop -
                        straight_to_twist()    # straight into the FAKE ending (so nobody can tell the TITAN is coming)
                    else:
                        enter_prize_room()

            if all(p.state == "dead" for p in players):
                if special_run is not None:
                    end_special(False)
                elif boss_active and GAME_MODE == "campaign":      # (in the other modes, losing a boss fight ends the run)
                    start_level(level_index, keep_players=True)
                else:
                    game_state = "defeat"

        if game_state == "prize_room":
            update_prize_room(InputKeys(pygame.key.get_pressed(), pad_keys_down()))
        if game_state == "builder":
            update_builder()
        if notice_timer > 0:
            notice_timer -= 1
        if pad_capture is not None:                       # waiting for a button press on the settings screen: give up after 10 seconds
            pad_capture_timer -= 1
            if pad_capture_timer <= 0 or game_state != "pad_settings":
                pad_capture = None
                show_notice("Cancelled", 120)
        lag_alarm(clock.get_fps() if hasattr(clock, "get_fps") else 0.0)
        if game_state == "playing" and story.get("notice"):          # the story scene is over: NOW show the level's message
            show_notice(*story.pop("notice"))
        if game_state == "playing":
            play_frames += 1
            fps_now = clock.get_fps() if hasattr(clock, "get_fps") else 0.0
            if QUALITY == "high" and AUTO_QUALITY and play_frames > 240 and 0 < fps_now < 42:
                slow_count += 1
            else:
                slow_count = max(0, slow_count - 2)
            if slow_count > 180:                  # about 3 seconds of running slowly: switch to LOW by ourselves
                set_quality("low", auto=True)
                slow_count = 0
        _t1 = perf_counter()

        # ---- which menu button is highlighted ----
        if game_state != ui_last_state:
            state_sound(ui_last_state, game_state)
            ui_last_state = game_state
            ui_focus = 4 if game_state == "customize" else 0              # (the Customize screen starts on its first row)
            ui_focus_visible = (game_state in ("paused", "pad_settings", "sound_test", "customize", "highscores")) or (input_mode == "pad" and game_state in ("menu", "aim_choice", "crazy_choice", "class_choice", "mode_choice"))
        _rects = ui_rects_now()
        ui_focus_pos = (_rects[ui_focus].x, _rects[ui_focus].y) if _rects and 0 <= ui_focus < len(_rects) else None

        # ---- Drawing ----
        if game_state == "intro":
            draw_intro(screen, intro_timer)
        elif game_state == "boss_intro":
            draw_boss_intro(screen)
        elif game_state == "victory_cutscene":
            draw_victory_cutscene(screen, victory_timer)
        elif game_state == "menu":
            menu_buttons = draw_menu(screen)
        elif game_state == "aim_choice":
            choice_buttons = draw_aim_choice(screen, pending_mode)
        elif game_state == "crazy_choice":
            crazy_buttons = draw_crazy_choice(screen, pending_mode, pending_aim)
        elif game_state == "class_choice":
            class_buttons = draw_class_choice(screen, pending_mode)
        elif game_state == "mode_choice":
            mode_buttons = draw_mode_choice(screen, pending_mode)
        elif game_state == "shop":
            draw_shop(screen)
        elif game_state == "story":
            draw_level_story(screen)
        elif game_state == "builder":
            draw_builder(screen)
        elif game_state == "level_complete":
            draw_level_complete(screen, level_index)
        elif game_state == "paused":
            draw_pause(screen)
        elif game_state == "pad_settings":
            draw_pad_settings(screen)
        elif game_state == "sound_test":
            draw_sound_test(screen)
        elif game_state == "customize":
            draw_customize(screen)
        elif game_state == "highscores":
            draw_highscores(screen)
        elif game_state == "trophies":
            draw_trophies(screen)
        elif game_state == "credits":
            draw_credits(screen)
        elif game_state == "missions":
            draw_missions_screen(screen)
        elif game_state == "name_entry":
            draw_name_entry(screen)
        elif game_state == "prize_room":
            draw_prize_room(world_surface)
            screen.blit(world_surface, (0, 0))
            draw_hud(screen, players, current_level, cheat_timer)
            draw_prize_header(screen)
            if show_perf:
                draw_perf_overlay(screen)
        else:
            surf = world_surface                      # draw the whole world here first, then show it (shaken) on the screen
            draw_background(surf, cam_x, current_level, boss_active)
            draw_platforms(surf, cam_x, current_level)
            draw_hazards(surf, cam_x)
            for m in mines:
                if -60 < m.x - cam_x < SCREEN_WIDTH + 60:
                    m.draw(surf, cam_x)
            for pk in pickups:
                if -60 < pk.x - cam_x < SCREEN_WIDTH + 60:
                    pk.draw(surf, cam_x)
            if horde_base is not None:
                for pad in horde["pads"]:
                    pad.draw(surf, cam_x)
                horde_base.draw(surf, cam_x)
            for enemy in enemies:                       # (things off-screen aren't drawn at all)
                margin = 700 if enemy.kind == "laserturret" else 100                  # (a laser turret's beam is long, so it is drawn from further out)
                if -margin < enemy.x - cam_x < SCREEN_WIDTH + margin:
                    enemy.draw(surf, cam_x)
            if horde is not None:
                for pad in horde["pads"]:
                    pad.draw_beam(surf, cam_x)
            if boss is not None:
                boss.draw(surf, cam_x)
                boss.draw_weak_spot(surf, cam_x)
                draw_boss_arrow(surf, cam_x)
            for p in players:
                p.draw_reticle(surf, cam_x)
            for b in bullets:
                if -80 < b.x - cam_x < SCREEN_WIDTH + 80:
                    b.draw(surf, cam_x)
            for fp in flame_particles:
                fp.draw(surf, cam_x)
            for p in players:
                p.draw(surf, cam_x)
                p.draw_charge(surf, cam_x)
                if p.state == "downed":
                    p.draw_downed(surf, cam_x)
                if p.drone is not None and p.state != "dead":
                    p.drone.draw(surf, cam_x)
            for ex in explosions:
                ex.draw(surf, cam_x)
            draw_ability_rings(surf, cam_x)
            for pt in particles:
                pt.draw(surf, cam_x)
            draw_foreground(surf, cam_x, current_level)
            apply_bloom(surf, sum(theme_for(current_level)["sky"][2]) > 600)
            draw_score_popups(surf, cam_x)
            draw_world_overlay(surf)
            shake_x = shake_y = 0
            if screen_shake > 0.3:
                shake_x = int(random.uniform(-screen_shake, screen_shake))
                shake_y = int(random.uniform(-screen_shake, screen_shake))
                screen.fill(BLACK)
            screen.blit(surf, (shake_x, shake_y))
            draw_killcam(screen)
            if game_state not in ("victory", "defeat", "vs_over"):         # (the results screens have the whole screen to themselves)
                draw_hud(screen, players, current_level, cheat_timer)
            if boss_death_timer > 15:                    # "BOSS DEFEATED!" and a fade to black at the end
                pulse = 1.0 + 0.04 * math.sin(boss_death_timer * 0.4)
                draw_glow(screen, SCREEN_WIDTH // 2, 250, 230, (255, 210, 110), 0.3)
                draw_text(screen, "BOSS DEFEATED!", font_title, (255, 236, 160), (SCREEN_WIDTH // 2, 200), center=True, outline=True)
                if boss_death_timer > 95:
                    fade = cached(("blackfade",), lambda: _solid((0, 0, 0)))
                    fade.set_alpha(min(255, (boss_death_timer - 95) * 9))
                    screen.blit(fade, (0, 0))
            if show_perf:
                draw_perf_overlay(screen)

            if game_state == "inventory":
                draw_inventory(screen)
            elif game_state == "victory":
                draw_end_screen(screen, "GAME COMPLETE!", GREEN)
            elif game_state == "vs_over":
                draw_vs_over(screen)
            elif game_state == "defeat":
                base_lost = horde_base is not None and horde_base.state == "dead"
                draw_end_screen(screen, "BASE DESTROYED" if base_lost else "RUN ENDED" if run_stopped else "GAME OVER", (255, 200, 90) if run_stopped and not base_lost else RED)

        if game_state != "playing" and show_perf and game_state not in ("victory", "defeat"):
            draw_perf_overlay(screen)
        draw_notice(screen)
        draw_trophy_toasts(screen)
        draw_mission_toasts(screen)
        _t2 = perf_counter()
        perf_update_ms += ((_t1 - _t0) * 1000 - perf_update_ms) * 0.1
        perf_draw_ms += ((_t2 - _t1) * 1000 - perf_draw_ms) * 0.1
        pygame.display.flip()

    pygame.quit()
    sys.exit()



asyncio.run(_web_main())
