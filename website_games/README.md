# Website games (for the Copper Cloud website)

These are made AUTOMATICALLY from the real games by `make_website_games.py` - don't edit the main.py files here;
change the real game, then run:

```
cd "Games/website_games" && ../../.venv/bin/python make_website_games.py
```

Each folder is one game in the website's layout: `main.py`, `thumbnail.svg`, and `assets/` if the game needs files.
Below is what goes in the website's manifest for each game (title, description, category, controls, screen size).

**Rotor Rumble:** the published game (`games/site_games/rotor-rumble/main.py`) is a newer version maintained directly in this repository (GAME-004). The copy and details below come from the older original, so don't copy them over the published game or its manifest entry.

## Iron Vanguard  (`iron-vanguard`)
- **Category:** Action
- **Screen:** 900 x 600
- **Description:** A side-scrolling run-and-gun: 11 warzones, giant bosses, mechs, hoverbikes and tanks, an inventory, daily missions and more. Play solo or with friends on one keyboard.
- **Controls:**
  - A / D move, SPACE or W jump, mouse aim, click or J shoot
  - SHIFT or K special move, Q drone gun, I super bomb
  - C inventory, X jump out of a vehicle, P or Esc pause
- **Assets:** `assets/iron_vanguard_sounds.cache` (the game's sounds, ready-made: 3 MB)

## Iron Vanguard Simple  (`iron-vanguard-simple`)
- **Category:** Action
- **Screen:** 900 x 600
- **Description:** A tiny version of Iron Vanguard: one soldier, one level, robots, and a boss at the end.
- **Controls:**
  - A / D move, W or SPACE jump, J shoot
  - R play again

## Iron Vanguard: Halloween  (`iron-vanguard-halloween`)
- **Category:** Action
- **Screen:** 960 x 600
- **Description:** A spooky Iron Vanguard: fight zombies, bats, skeletons and pumpkin heads through 3 levels and beat King Jack-o'-Lantern, the Swamp Witch and Count Nightfang. 1 or 2 players.
- **Controls:**
  - 1 or 2 players (press 1 or 2)
  - P1: A / D move, W or SPACE jump (twice = double jump), mouse aim, click or J shoot
  - P2: arrows move and jump, RIGHT CTRL shoot
  - P pause, R play again

## Iron Vanguard: Christmas  (`iron-vanguard-christmas`)
- **Category:** Action
- **Screen:** 960 x 600
- **Description:** A snowy Iron Vanguard: fight evil snowmen, ornaments, toy soldiers and robo-elves through 3 levels and beat the Snow Golem, the Frost Dragon and the Toy Tyrant. 1 or 2 players.
- **Controls:**
  - 1 or 2 players (press 1 or 2)
  - P1: A / D move, W or SPACE jump (twice = double jump), mouse aim, click or J shoot
  - P2: arrows move and jump, RIGHT CTRL shoot
  - P pause, R play again

## Rotor Rumble  (`rotor-rumble`)
- **Category:** Action
- **Screen:** 1000 x 680
- **Description:** A top-down helicopter arena shooter: shoot the other helicopters, grab their energy, level up and pick upgrades, and top the leaderboard.
- **Controls:**
  - W A S D fly, mouse aim, hold click to shoot
  - SPACE or right click: missile
  - 1-7 spend upgrade points, ENTER fly again

## Block Crawler  (`block-crawler`)
- **Category:** Adventure
- **Screen:** 880 x 600
- **Description:** A top-down dungeon crawler: pick a Warrior, Archer or Mage, clear room after room, beat a boss every 5 rooms, shop for upgrades and find magic items.
- **Controls:**
  - W A S D move, mouse aim, click or J attack
  - SPACE or right click: dodge roll, E open chests
  - 1-3 pick a hero, 1-5 buy in the shop, ENTER next room

## Chess  (`chess`)
- **Category:** Board games
- **Screen:** 980 x 690
- **Description:** A complete game of chess: play a friend or the computer (3 levels), solve checkmate puzzles, use a chess clock, and try the robot pieces.
- **Controls:**
  - Click a piece (or drag it) to move
  - U undo, F flip, H hint, N new game, Esc menu

## Cookie Bakery Tycoon  (`cookie-bakery-tycoon`)
- **Category:** Idle
- **Screen:** 1000 x 700
- **Description:** Click the cookie, buy bakeries that bake for you, catch golden cookies and cookie storms, earn achievements, and prestige for Heavenly Sprinkles.
- **Controls:**
  - Click the cookie to bake, click the shop to buy
  - A achievements, P prestige, S save

## Space Bar Smash  (`space-bar-smash`)
- **Category:** Party
- **Screen:** 700 x 500
- **Description:** Mash SPACE as fast as you can before the time runs out! Combos get crazier the faster you go. Two players: SPACE against ENTER.
- **Controls:**
  - SPACE start and mash
  - LEFT / RIGHT time limit, TAB 1 or 2 players, ENTER player 2

## Pong  (`pong`)
- **Category:** Classic
- **Screen:** 800 x 500
- **Description:** The classic paddle game: play the computer or a friend. First to 7 wins!
- **Controls:**
  - 1 vs computer, 2 two players
  - Left: W / S, right: UP / DOWN
  - SPACE play again, Esc menu

## DVD Bounce  (`dvd-bounce`)
- **Category:** Toys
- **Screen:** 900 x 600
- **Description:** The old DVD screensaver: watch the logo bounce and wait for it to hit a corner exactly. Type your own logo text!
- **Controls:**
  - SPACE faster / slower, C new colour
  - T type your own logo text (Enter = done)

Not here: **Voxel Frontier** (it uses 3D OpenGL graphics, which the browser version of pygame can't do).
