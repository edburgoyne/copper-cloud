"""Makes the WEBSITE versions of Levi's games (for the Copper Cloud website, which runs pygame games in the browser with Pygbag).

Run it again whenever you change one of the real games, and the website copy is rebuilt from it:
    cd "Games/website_games" && ../../.venv/bin/python make_website_games.py

What it changes in each game (the real games are never touched):
  1. The main loop gets `await asyncio.sleep(0)` every frame, inside an `async def`, and the game is started with asyncio.run()
     - browsers need that, or the page freezes.
  2. Esc no longer QUITS the game (on a website that would just leave a black box).
  3. Save files (.json) are kept in the browser's localStorage, so your progress is still there next time you visit.
  4. Game-specific fixes (see GAMES below): e.g. Chess's computer player can't use a background thread in a browser.
Each game goes into its own folder: <id>/main.py, <id>/thumbnail.svg (and <id>/assets/ if it needs files).
"""
import ast
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GAMES_DIR = os.path.dirname(HERE)

# The little bit of code put at the top of every website game: keep .json save files in the browser (localStorage).
SAVE_SHIM = '''# ---- (website version) keep .json save files in the browser, so progress is still there next visit ----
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
            return "copper-cloud:%GAME_ID%:" + _web_os.path.basename(str(p))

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
'''

YIELD = "await asyncio.sleep(0)          # (website: let the browser breathe every frame)"


GAMES = [
    {"id": "iron-vanguard", "src": "Contra/contra.py", "loop": "module", "title": "Iron Vanguard", "size": (900, 600), "category": "Action",
     "desc": "A side-scrolling run-and-gun: 11 warzones, giant bosses, mechs, hoverbikes and tanks, an inventory, daily missions and more. Play solo or with friends on one keyboard.",
     "controls": ["A / D move, SPACE or W jump, mouse aim, click or J shoot", "SHIFT or K special move, Q drone gun, I super bomb", "C inventory, X jump out of a vehicle, P or Esc pause"],
     "color": ("#3a1c14", "#ff8a3c"), "icon": "vanguard",
     "patches": [("""screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.FULLSCREEN | pygame.SCALED)""",
                  """screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))          # (website: the page shows it in its own box)"""),
                 ("""                else:
                    running = False
            elif event.key == pygame.K_F11:""", """                else:
                    pass                                    # (website: Esc on the menu doesn't quit)
            elif event.key == pygame.K_F11:"""),
                 ("""def _sound_cache_file():
    path = os.environ.get("IV_SOUND_CACHE")
    if path:
        return path""", """def _sound_cache_file():
    path = os.environ.get("IV_SOUND_CACHE")
    if path:
        return path
    if "__file__" in globals():                              # (website: the sounds come ready-made in assets/)
        return os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "iron_vanguard_sounds.cache")""")],
     "sound_cache": True},
    {"id": "iron-vanguard-simple", "src": "Contra/contra_simple.py", "loop": "module", "title": "Iron Vanguard Simple", "size": (900, 600), "category": "Action",
     "desc": "A tiny version of Iron Vanguard: one soldier, one level, robots, and a boss at the end.",
     "controls": ["A / D move, W or SPACE jump, J shoot", "R play again"], "color": ("#25283a", "#5aaaff"), "icon": "simple",
     "patches": [("""            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_r""", """            if event.key == pygame.K_ESCAPE:
                pass                                        # (website: Esc doesn't quit)
            elif event.key == pygame.K_r""")]},
    {"id": "iron-vanguard-halloween", "src": "Contra/contra_halloween.py", "loop": "main", "title": "Iron Vanguard: Halloween", "size": (960, 600), "category": "Action",
     "desc": "A spooky Iron Vanguard: fight zombies, bats, skeletons and pumpkin heads through 3 levels and beat King Jack-o'-Lantern, the Swamp Witch and Count Nightfang. 1 or 2 players.",
     "controls": ["1 or 2 players (press 1 or 2)", "P1: A / D move, W or SPACE jump (twice = double jump), mouse aim, click or J shoot", "P2: arrows move and jump, RIGHT CTRL shoot", "P pause, R play again"],
     "color": ("#1e0e26", "#ff8c28"), "icon": "halloween",
     "patches": [("""                if event.key == pygame.K_ESCAPE:
                    running = False
                elif game is None and event.key in (pygame.K_1, pygame.K_2):""", """                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif game is None and event.key in (pygame.K_1, pygame.K_2):""")]},
    {"id": "iron-vanguard-christmas", "src": "Contra/contra_christmas.py", "loop": "main", "title": "Iron Vanguard: Christmas", "size": (960, 600), "category": "Action",
     "desc": "A snowy Iron Vanguard: fight evil snowmen, ornaments, toy soldiers and robo-elves through 3 levels and beat the Snow Golem, the Frost Dragon and the Toy Tyrant. 1 or 2 players.",
     "controls": ["1 or 2 players (press 1 or 2)", "P1: A / D move, W or SPACE jump (twice = double jump), mouse aim, click or J shoot", "P2: arrows move and jump, RIGHT CTRL shoot", "P pause, R play again"],
     "color": ("#0e1632", "#ff4a4a"), "icon": "christmas",
     "patches": [("""                if event.key == pygame.K_ESCAPE:
                    running = False
                elif game is None and event.key in (pygame.K_1, pygame.K_2):""", """                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif game is None and event.key in (pygame.K_1, pygame.K_2):""")]},
    {"id": "rotor-rumble", "src": "rotor_rumble.py", "loop": "main", "title": "Rotor Rumble", "size": (1000, 680), "category": "Action",
     "desc": "A top-down helicopter arena shooter: shoot the other helicopters, grab their energy, level up and pick upgrades, and top the leaderboard.",
     "controls": ["W A S D fly, mouse aim, hold click to shoot", "SPACE or right click: missile", "1-7 spend upgrade points, ENTER fly again"],
     "color": ("#1d3a22", "#3ce68c"), "icon": "copter",
     "patches": [("""                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_RETURN:""", """                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif event.key == pygame.K_RETURN:""")]},
    {"id": "block-crawler", "src": "minecraft_dungeons.py", "loop": "main", "title": "Block Crawler", "size": (880, 600), "category": "Adventure",
     "desc": "A top-down dungeon crawler: pick a Warrior, Archer or Mage, clear room after room, beat a boss every 5 rooms, shop for upgrades and find magic items.",
     "controls": ["W A S D move, mouse aim, click or J attack", "SPACE or right click: dodge roll, E open chests", "1-3 pick a hero, 1-5 buy in the shop, ENTER next room"],
     "color": ("#26242e", "#3ce682"), "icon": "sword",
     "patches": [("""                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_F11:""", """                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)
                elif event.key == pygame.K_F11:""")]},
    {"id": "chess", "src": "chess.py", "loop": "main", "title": "Chess", "size": (980, 690), "category": "Board games",
     "desc": "A complete game of chess: play a friend or the computer (3 levels), solve checkmate puzzles, use a chess clock, and try the robot pieces.",
     "controls": ["Click a piece (or drag it) to move", "U undo, F flip, H hint, N new game, Esc menu"], "color": ("#2a2c36", "#ffd66e"), "icon": "chess",
     "patches": [("""    "hard": {"depth": 6, "seconds": 4.0, "margin": 0, "book": 10},""",
                  """    "hard": {"depth": 6, "seconds": 1.5, "margin": 0, "book": 10},     # (website: thinks for less time, so the page doesn't freeze long)"""),
                 ("""    app = ChessApp()""", """    app = ChessApp(sync_ai=True)                         # (website: no background threads in a browser - the computer thinks between frames)"""),
                 ("""        elif kind == "quit":
            self.running = False""", """        elif kind == "quit":
            self.say("This is the website version - just close the page to stop")""")]},
    {"id": "cookie-bakery-tycoon", "src": "cookie.py", "loop": "module", "title": "Cookie Bakery Tycoon", "size": (1000, 700), "category": "Idle",
     "desc": "Click the cookie, buy bakeries that bake for you, catch golden cookies and cookie storms, earn achievements, and prestige for Heavenly Sprinkles.",
     "controls": ["Click the cookie to bake, click the shop to buy", "A achievements, P prestige, S save"], "color": ("#f1e0c3", "#8a5a30"), "icon": "cookie",
     "patches": [("""            elif event.key == pygame.K_ESCAPE:
                save_game()
                running = False""", """            elif event.key == pygame.K_ESCAPE:
                save_game()                                 # (website: Esc just saves)""")]},
    {"id": "space-bar-smash", "src": "spacebar_smash.py", "loop": "main", "title": "Space Bar Smash", "size": (700, 500), "category": "Party",
     "desc": "Mash SPACE as fast as you can before the time runs out! Combos get crazier the faster you go. Two players: SPACE against ENTER.",
     "controls": ["SPACE start and mash", "LEFT / RIGHT time limit, TAB 1 or 2 players, ENTER player 2"], "color": ("#19162a", "#ffcd46"), "icon": "space",
     "patches": [("""                if event.key == pygame.K_ESCAPE:
                    running = False

""", """                if event.key == pygame.K_ESCAPE:
                    pass                                    # (website: Esc doesn't quit)

""")]},
    {"id": "pong", "src": "pong.py", "loop": "module", "title": "Pong", "size": (800, 500), "category": "Classic",
     "desc": "The classic paddle game: play the computer or a friend. First to 7 wins!", "controls": ["1 vs computer, 2 two players", "Left: W / S, right: UP / DOWN", "SPACE play again, Esc menu"],
     "color": ("#000000", "#ffffff"), "icon": "pong",
     "patches": [("""                if state == "menu":
                    running = False
                else:""", """                if state == "menu":
                    pass                                    # (website: Esc on the menu doesn't quit)
                else:""")]},
    {"id": "dvd-bounce", "src": "dvd_bounce.py", "loop": "module", "title": "DVD Bounce", "size": (900, 600), "category": "Toys",
     "desc": "The old DVD screensaver: watch the logo bounce and wait for it to hit a corner exactly. Type your own logo text!",
     "controls": ["SPACE faster / slower, C new colour", "T type your own logo text (Enter = done)"], "color": ("#000000", "#ff9d28"), "icon": "dvd",
     "patches": [("""                screen = pygame.display.set_mode((0, 0) if fullscreen else (WIDTH, HEIGHT), pygame.FULLSCREEN if fullscreen else 0)""",
                  """                fullscreen = False                          # (website: no fullscreen switching inside the page)"""),
                 ("""            if event.key == pygame.K_ESCAPE:
                running = False
            elif event.key == pygame.K_t:""", """            if event.key == pygame.K_ESCAPE:
                pass                                        # (website: Esc doesn't quit)
            elif event.key == pygame.K_t:""")]},
]


def assigned_names(node):
    """Every name a piece of code assigns to (so the loop, moved into a function, can say they're `global`)."""
    names = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names.add(n.id)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            for a in n.names:
                names.add((a.asname or a.name).split(".")[0])
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
    return names


def convert_module_loop(src):
    """The game's main loop is plain top-level code: move it (and everything after it) into `async def _web_main()`."""
    tree = ast.parse(src)
    loop = None
    for node in tree.body:
        if isinstance(node, ast.While):
            loop = node
    if loop is None:
        raise ValueError("no top-level while loop found")
    lines = src.split("\n")
    start = loop.lineno - 1
    tail_nodes = [n for n in tree.body if n.lineno >= loop.lineno]
    names = set()
    for n in tail_nodes:
        names |= assigned_names(n)
    head, tail = lines[:start], lines[start:]
    body_indent = None
    for ln in tail[1:]:
        if ln.strip() and not ln.strip().startswith("#"):
            body_indent = len(ln) - len(ln.lstrip())
            break
    out = head + ["async def _web_main():"]
    if names:
        out.append("    global " + ", ".join(sorted(names)))
    out.append("    " + tail[0])
    out.append("    " + " " * body_indent + YIELD)
    out += [("    " + ln) if ln.strip() else ln for ln in tail[1:]]
    out += ["", "", "asyncio.run(_web_main())", ""]
    return "\n".join(out)


def convert_main_func(src):
    """The game has a main() function: make it async, yield every frame, and start it with asyncio.run()."""
    m = re.search(r"^def main\(\):\n", src, re.M)
    if not m:
        raise ValueError("no main() found")
    src = src[:m.start()] + "async def main():\n" + src[m.end():]
    after = src[m.start():]
    w = re.search(r"^(    )while [^\n]*:\n", after, re.M)
    if not w:
        raise ValueError("no loop inside main()")
    rest = after[w.end():]
    body = re.match(r"( +)\S", rest)
    insert = body.group(1) + YIELD + "\n"
    after = after[:w.end()] + insert + rest
    src = src[:m.start()] + after
    tail = 'if __name__ == "__main__":\n    main()'
    if tail not in src:
        raise ValueError("no `if __name__ == '__main__': main()` at the end")
    return src.replace(tail, "asyncio.run(main())")


def add_shim(src, game_id):
    """Put the website part (asyncio + browser save files) right after the module's docstring and before the imports."""
    tree = ast.parse(src)
    shim = SAVE_SHIM.replace("%GAME_ID%", game_id)
    if tree.body and isinstance(tree.body[0], ast.Expr) and isinstance(getattr(tree.body[0], "value", None), ast.Constant) and isinstance(tree.body[0].value.value, str):
        end = tree.body[0].end_lineno
        lines = src.split("\n")
        return "\n".join(lines[:end]) + "\n" + shim + "\n".join(lines[end:])
    return shim + src


from thumbnails import thumbnail_svg                 # (the pictures themselves are in thumbnails.py)


def make_thumbnail(game):
    bg, fg = game["color"]
    return thumbnail_svg(game["id"], game["title"], bg, fg)


def build(game):
    src = open(os.path.join(GAMES_DIR, game["src"])).read()
    for old, new in game.get("patches", []):
        if src.count(old) != 1:
            raise ValueError(f"{game['id']}: a patch didn't match exactly once - the game has changed, update make_website_games.py:\n{old}")
        src = src.replace(old, new)
    src = convert_module_loop(src) if game["loop"] == "module" else convert_main_func(src)
    src = add_shim(src, game["id"])
    compile(src, game["id"] + "/main.py", "exec")
    out = os.path.join(HERE, game["id"])
    os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, "main.py"), "w") as f:
        f.write(src)
    with open(os.path.join(out, "thumbnail.svg"), "w") as f:
        f.write(make_thumbnail(game))
    if game.get("sound_cache"):
        build_sound_cache(out)
    return out


SOUND_BUILDER = r"""
import os, sys
import tempfile
os.environ["SDL_VIDEODRIVER"] = "dummy"; os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ["IV_SAVE_PATH"] = os.path.join(tempfile.mkdtemp(), "throwaway_save.json")     # (so no save file lands in the website folder)
path = sys.argv[1]
src = open(path).read().replace("asyncio.run(_web_main())", "")
ns = {"__name__": "web_build", "__file__": path}
exec(compile(src, path, "exec"), ns)          # (setting the game up builds every sound and saves them in assets/)
print("sounds ready:", ns["audio_ready"])
"""


def build_sound_cache(out):
    """Iron Vanguard makes its sounds with maths, which is slow in a browser: build them here once and ship them in assets/."""
    import subprocess
    os.makedirs(os.path.join(out, "assets"), exist_ok=True)
    cache = os.path.join(out, "assets", "iron_vanguard_sounds.cache")
    if os.path.exists(cache):
        os.remove(cache)                                    # (always rebuilt: it has to match this exact main.py)
    subprocess.run([sys.executable, "-c", SOUND_BUILDER, os.path.join(out, "main.py")], check=True, cwd=out)
    print("  sound file:", os.path.getsize(cache) // 1024, "KB")


def write_readme():
    rows = ["# Website games (for the Copper Cloud website)", "",
            "These are made AUTOMATICALLY from the real games by `make_website_games.py` - don't edit the main.py files here;",
            "change the real game, then run:", "", "```", 'cd "Games/website_games" && ../../.venv/bin/python make_website_games.py', "```", "",
            "Each folder is one game in the website's layout: `main.py`, `thumbnail.svg`, and `assets/` if the game needs files.",
            "Below is what goes in the website's manifest for each game (title, description, category, controls, screen size).", "",
            "**Rotor Rumble:** the published game (`games/site_games/rotor-rumble/main.py`) is a newer version maintained directly in this repository (GAME-004). The copy and details below come from the older original, so don't copy them over the published game or its manifest entry.", ""]
    for g in GAMES:
        rows += [f"## {g['title']}  (`{g['id']}`)", f"- **Category:** {g['category']}", f"- **Screen:** {g['size'][0]} x {g['size'][1]}",
                 f"- **Description:** {g['desc']}", "- **Controls:**"] + [f"  - {c}" for c in g["controls"]] + \
                (["- **Assets:** `assets/iron_vanguard_sounds.cache` (the game's sounds, ready-made: 3 MB)"] if g.get("sound_cache") else []) + [""]
    rows += ["Not here: **Voxel Frontier** (it uses 3D OpenGL graphics, which the browser version of pygame can't do).", ""]
    with open(os.path.join(HERE, "README.md"), "w") as f:
        f.write("\n".join(rows))


if __name__ == "__main__":
    wanted = sys.argv[1:]
    for g in GAMES:
        if wanted and g["id"] not in wanted:
            continue
        print("built", build(g))
    write_readme()
