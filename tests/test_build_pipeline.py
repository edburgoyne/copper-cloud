"""Tests for manifest validation and static website assembly."""

import io
import json
from pathlib import Path
import tempfile
import shutil
import sys
import subprocess
import unittest
from urllib.error import HTTPError, URLError
import uuid
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from assemble_site import SITE_FILES, assemble_site
from check_site import check_site
from engine_assets import _fetch, add_helper_modules, load_lock, use_local_engine
from fetch_published_games import fetch_published_games
from manifest_utils import load_manifest, validate_games
from prepare_games import prepare_games, uses_opengl


class BuildPipelineTests(unittest.TestCase):
    def setUp(self):
        temp_parent = Path(__file__).resolve().parents[1] / "build" / "test-temp"
        temp_parent.mkdir(parents=True, exist_ok=True)
        self.root = temp_parent / f"fixture-{uuid.uuid4().hex}"
        self.root.mkdir(parents=True)
        (self.root / "games").mkdir()
        project_root = Path(__file__).resolve().parents[1]
        for filename in SITE_FILES:
            shutil.copy2(project_root / filename, self.root / filename)
        shutil.copytree(project_root / "site-assets", self.root / "site-assets")
        dino_source = project_root / "games" / "site_games" / "dino-runner" / "main.py"
        fixture_dino = self.root / "games" / "site_games" / "dino-runner" / "main.py"
        fixture_dino.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(dino_source, fixture_dino)
        studio_source = self.root / "experiments" / "browser-pygame-studio"
        studio_source.mkdir(parents=True)
        for filename in ("studio.js", "arcade-player.html", "arcade-player.js", "sandbox.html", "worker.mjs", "error-format.mjs", "pygame_bridge.py", "studio_gl.py"):
            shutil.copy2(project_root / "experiments" / "browser-pygame-studio" / filename, studio_source / filename)
        self.games = [self.game("public-game", True), self.game("draft-game", False)]
        self.write_manifest()
        engine = patch("assemble_site.stage_engine")  # Fixtures never download the engines.
        engine.start()
        self.addCleanup(engine.stop)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def game(self, game_id, published):
        game_dir = self.root / "games" / game_id
        game_dir.mkdir(parents=True)
        (game_dir / "main.py").write_text("print('fixture')\n", encoding="utf-8")
        (game_dir / "cover.png").write_bytes(b"test image fixture")
        return {
            "id": game_id,
            "title": game_id.title(),
            "description": "A fixture game.",
            "category": "Arcade",
            "creator": "Fixture Creator",
            "controls": ["Space: jump"],
            "aspect_ratio": [800, 400],
            "version": "1.0.0",
            "published": published,
            "featured": False,
            "source": f"games/{game_id}/main.py",
            "thumbnail": f"games/{game_id}/cover.png",
            "thumbnail_alt": "A fixture image.",
        }

    def write_manifest(self):
        (self.root / "games" / "manifest.json").write_text(
            json.dumps({"games": self.games}), encoding="utf-8"
        )

    def make_build(self, game_id):
        app = self.root / "build" / "game-apps" / game_id / "build" / "web"
        app.mkdir(parents=True)
        (app / "index.html").write_text("fixture build", encoding="utf-8")

    def test_valid_manifest_loads_and_filters_published_games(self):
        self.assertEqual(["public-game"], [g["id"] for g in load_manifest(
            published_only=True, validate=True,
            manifest_path=self.root / "games" / "manifest.json", root=self.root
        )])
        self.assertEqual(2, len(validate_games(self.games, root=self.root)))

    def test_3d_games_use_the_studio_player_instead_of_pygbag(self):
        self.assertTrue(uses_opengl("import pygame\nfrom OpenGL.GL import *\n"))
        self.assertTrue(uses_opengl("pygame.display.set_mode((8, 8), pygame.OPENGL | pygame.DOUBLEBUF)"))
        self.assertFalse(uses_opengl("# from OpenGL.GL import *\nprint('OPENGL')\n"))
        source = self.root / "games" / "public-game" / "main.py"
        source.write_text("from OpenGL.GL import *\n", encoding="utf-8")
        with patch("prepare_games.subprocess.run") as pygbag:
            prepare_games(self.root)
        pygbag.assert_not_called()
        assemble_site(self.root)
        check_site(self.root)
        route = self.root / "build" / "site" / "games" / "live_games" / "public-game"
        self.assertEqual(source.read_text(), (route / "main.py").read_text())
        self.assertIn("arcade-player.js", (route / "index.html").read_text())

    def test_empty_creator_is_valid_for_unattributed_games(self):
        self.games[0]["creator"] = ""
        self.assertEqual(2, len(validate_games(self.games, root=self.root)))

    def test_malformed_json_fails_gracefully(self):
        path = self.root / "games" / "manifest.json"
        path.write_text("{ invalid", encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "Could not read game manifest"):
            load_manifest(manifest_path=path, root=self.root)

    def test_missing_required_field_is_rejected(self):
        del self.games[0]["title"]
        with self.assertRaisesRegex(ValueError, "public-game.*title"):
            validate_games(self.games, root=self.root)

    def test_invalid_controls_and_aspect_ratio_are_rejected(self):
        self.games[0]["controls"] = []
        with self.assertRaisesRegex(ValueError, "public-game.*controls"):
            validate_games(self.games, root=self.root)
        self.games[0]["controls"] = ["Space: jump"]
        for dimensions in ([800, 0], [800, True], [800], "800 / 400"):
            self.games[0]["aspect_ratio"] = dimensions
            with self.subTest(dimensions=dimensions):
                with self.assertRaisesRegex(ValueError, "public-game.*aspect_ratio"):
                    validate_games(self.games, root=self.root)

    def test_duplicate_and_invalid_ids_are_rejected(self):
        self.games[1]["id"] = self.games[0]["id"]
        with self.assertRaisesRegex(ValueError, "Duplicate game ID"):
            validate_games(self.games, root=self.root)
        self.games[1]["id"] = "../draft"
        with self.assertRaisesRegex(ValueError, "Invalid game ID"):
            validate_games(self.games, root=self.root)
        self.games[1]["id"] = "con"
        with self.assertRaisesRegex(ValueError, "Invalid game ID"):
            validate_games(self.games, root=self.root)

    def test_invalid_source_and_thumbnail_paths_are_rejected(self):
        original = self.games[0]["source"]
        self.games[0]["source"] = "../outside.py"
        with self.assertRaisesRegex(ValueError, "containing '..'"):
            validate_games(self.games, root=self.root)
        self.games[0]["source"] = original
        self.games[0]["thumbnail"] = "C:\\outside.png"
        with self.assertRaisesRegex(ValueError, "absolute 'thumbnail'"):
            validate_games(self.games, root=self.root)
        self.games[0]["thumbnail"] = "games/public-game/missing.png"
        with self.assertRaisesRegex(ValueError, "Thumbnail.*does not exist"):
            validate_games(self.games, root=self.root)

    def test_symlink_cannot_escape_repository(self):
        outside = self.root.parent / (self.root.name + "-outside.py")
        outside.write_text("pass\n", encoding="utf-8")
        link = self.root / "games" / "outside.py"
        try:
            link.symlink_to(outside)
        except (OSError, NotImplementedError):
            self.skipTest("Symlink creation is unavailable on this system")
        try:
            self.games[0]["source"] = "games/outside.py"
            with self.assertRaisesRegex(ValueError, "outside the repository"):
                validate_games(self.games, root=self.root)
        finally:
            outside.unlink(missing_ok=True)

    def test_unpublished_game_is_excluded_from_registry_and_routes(self):
        self.make_build("public-game")
        assemble_site(self.root)
        check_site(self.root)
        site = self.root / "build" / "site"
        registry = json.loads((site / "games.json").read_text(encoding="utf-8"))
        self.assertEqual(["public-game"], [game["id"] for game in registry])
        self.assertEqual("Fixture Creator", registry[0]["creator"])
        self.assertEqual(["Space: jump"], registry[0]["controls"])
        self.assertEqual([800, 400], registry[0]["aspect_ratio"])
        self.assertEqual("./play.html?game=public-game", registry[0]["page_url"])
        self.assertEqual("./games/live_games/public-game/", registry[0]["url"])
        self.assertNotIn("source", registry[0])
        self.assertTrue((site / "create.html").is_file())
        self.assertTrue((site / "game-studio.html").is_file())
        self.assertTrue((site / "GAME_CREATION_GUIDE.md").is_file())
        self.assertTrue((site / "site-assets" / "logo.svg").is_file())
        self.assertTrue((site / "site-assets" / "game-studio-sample.py").is_file())
        self.assertEqual(
            (site / "site-assets" / "game-studio-sample.py").read_bytes(),
            (self.root / "games" / "site_games" / "dino-runner" / "main.py").read_bytes(),
        )
        self.assertTrue((site / "site-assets" / "game-studio-runtime" / "studio.js").is_file())
        built_sandbox = (site / "site-assets" / "game-studio-runtime" / "sandbox.html").read_text(encoding="utf-8")
        self.assertIn('"dino-runner"', built_sandbox)
        self.assertIn('message.type === "start" && !PUBLIC_DEMO_BUNDLE', built_sandbox)
        self.assertFalse((site / "experiments" / "browser-pygame-studio" / "index.html").exists())
        self.assertTrue((site / "games" / "live_games" / "public-game" / "index.html").is_file())
        self.assertFalse((site / "games" / "live_games" / "draft-game").exists())

    def test_missing_pygbag_output_fails_without_destroying_existing_site(self):
        site = self.root / "build" / "site"
        site.mkdir(parents=True)
        marker = site / "previous.html"
        marker.write_text("keep me", encoding="utf-8")
        with self.assertRaisesRegex(SystemExit, "No Pygbag build found.*public-game"):
            assemble_site(self.root)
        self.assertEqual("keep me", marker.read_text(encoding="utf-8"))

    def test_thumbnail_in_shared_assets_can_be_assembled(self):
        self.games[0]["thumbnail"] = "site-assets/logo.svg"
        self.write_manifest()
        self.make_build("public-game")
        assemble_site(self.root)
        check_site(self.root)
        self.assertTrue((self.root / "build" / "site" / "site-assets" / "logo.svg").is_file())

    def test_site_check_rejects_tampered_public_metadata(self):
        self.make_build("public-game")
        assemble_site(self.root)
        registry = self.root / "build" / "site" / "games.json"
        public_games = json.loads(registry.read_text(encoding="utf-8"))
        public_games[0]["controls"] = ["Incorrect controls"]
        registry.write_text(json.dumps(public_games), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "incorrect 'controls' metadata"):
            check_site(self.root)

    def test_failed_game_build_preserves_previous_compiled_output(self):
        build = self.root / "build" / "game-apps" / "public-game" / "build" / "web"
        build.mkdir(parents=True)
        marker = build / "index.html"
        marker.write_text("previous successful build", encoding="utf-8")
        with patch("prepare_games.subprocess.run", side_effect=subprocess.CalledProcessError(1, "pygbag")):
            with self.assertRaisesRegex(SystemExit, "building 'public-game'"):
                prepare_games(self.root)
        self.assertEqual("previous successful build", marker.read_text(encoding="utf-8"))
        self.assertFalse(any((self.root / "build").glob(".game-apps-staging-*")))


class PublishedGamesTests(unittest.TestCase):
    setUp = BuildPipelineTests.setUp
    tearDown = BuildPipelineTests.tearDown
    game = BuildPipelineTests.game
    write_manifest = BuildPipelineTests.write_manifest
    make_build = BuildPipelineTests.make_build

    def row(self, game_id, **changes):
        return {
            "id": game_id, "title": "From the site", "description": "A game.", "category": "Arcade", "creator": "Admin",
            "controls": ["Space: jump"], "aspect_width": 640, "aspect_height": 480, "version": "2.0.0", "thumbnail_alt": "Cover.",
            "featured": True, "explore": True, "updated_at": "2026-12-22T00:00:00Z", "source_code": "print('new')\n",
            "cover_path": f"{game_id}/12345678-0000-4000-8000-000000000000.png",
        } | changes

    def fetch(self, rows):
        def get(url, _key):
            if "/storage/" in url:
                return b"new cover"
            if "select=source_code" in url:
                return json.dumps([{"source_code": row["source_code"]} for row in rows if url.endswith(f"id=eq.{row['id']}")]).encode()
            return json.dumps(rows).encode()
        with patch("sys.stdout", io.StringIO()) as output:
            return fetch_published_games(self.root, settings=("https://example.invalid", "key"), get=get), output.getvalue()

    def test_new_and_updated_games_reach_the_assembled_site(self):
        self.fetch([
            self.row("public-game", source_code=None, cover_path=None),
            self.row("site-game"),
            self.row("no-files", source_code=None, cover_path=None),
        ])
        games = {game["id"]: game for game in load_manifest(validate=True, manifest_path=self.root / "games" / "manifest.json", root=self.root)}
        self.assertEqual(set(games), {"public-game", "site-game"})
        self.assertEqual((games["public-game"]["version"], games["public-game"]["source"]), ("2.0.0", "games/public-game/main.py"))
        self.assertEqual((self.root / games["site-game"]["source"]).read_text(encoding="utf-8"), "print('new')\n")
        for game_id in games:
            self.make_build(game_id)
        with patch("sys.stdout", io.StringIO()):
            assemble_site(self.root)
            check_site(self.root)
        site = self.root / "build" / "site"
        public = {game["id"]: game for game in json.loads((site / "games.json").read_text(encoding="utf-8"))}
        self.assertEqual(public["site-game"]["thumbnail"], "./games/covers/site-game-12345678.png")
        self.assertEqual((site / "games" / "covers" / "site-game-12345678.png").read_bytes(), b"new cover")
        self.assertTrue((site / "published-games-version.txt").is_file())
        # Removing a game from Supabase brings back the repository's version.
        self.fetch([])
        games = load_manifest(manifest_path=self.root / "games" / "manifest.json", root=self.root)
        self.assertEqual([(game["id"], game["version"]) for game in games], [("public-game", "1.0.0")])

    def test_fingerprint_changes_only_with_content_or_commit(self):
        first = self.fetch([self.row("site-game")])[0]
        self.assertEqual(first, self.fetch([self.row("site-game")])[0])
        self.assertNotEqual(first, self.fetch([self.row("site-game", updated_at="2026-12-23T00:00:00Z")])[0])
        with patch.dict("os.environ", {"GITHUB_SHA": "another-commit"}):
            self.assertNotEqual(first, self.fetch([self.row("site-game")])[0])

    def test_missing_table_is_allowed_but_other_failures_stop_the_build(self):
        def failing(error):
            def get(_url, _key):
                raise error
            return get
        missing = HTTPError("", 404, "", None, io.BytesIO(b'{"code":"PGRST205"}'))
        with patch("sys.stdout", io.StringIO()) as output:
            fetch_published_games(self.root, settings=("https://example.invalid", "key"), get=failing(missing))
        self.assertIn("not set up", output.getvalue())
        for error in (HTTPError("", 503, "", None, io.BytesIO(b"down")), HTTPError("", 401, "", None, io.BytesIO(b'{"code":"42501"}')), URLError("offline")):
            with self.assertRaises(OSError):
                fetch_published_games(self.root, settings=("https://example.invalid", "key"), get=failing(error))

    def test_unsafe_names_are_refused_and_broken_code_is_reported(self):
        for row in (self.row("../escape"), self.row("site-game", cover_path="../../x.png")):
            with self.assertRaisesRegex(ValueError, "Unexpected"):
                self.fetch([row])
        self.assertIn("may not run", self.fetch([self.row("site-game", source_code="def broken(:")])[1])


class EngineTests(unittest.TestCase):
    PAGE = (
        '<script src="https://pygame-web.github.io/cdn/0.9.3/pythons.js"></script>\n'
        '<script src="https://pygame-web.github.io/cdn/0.9.3//browserfs.min.js"></script>\n'
        'can_close : 0,\ncdn : "https://pygame-web.github.io/cdn/0.9.3/",\n'
    )

    def test_built_page_uses_the_site_engine_and_never_prompts(self):
        page = use_local_engine(self.PAGE)
        self.assertNotIn("pygame-web.github.io", page)
        self.assertNotIn("browserfs", page)
        self.assertIn('src="../../../engine/pygbag/0.9.3/pythons.js"', page)
        self.assertIn("can_close : 1", page)

    def test_changed_template_stops_the_build(self):
        with self.assertRaisesRegex(ValueError, "template changed"):
            use_local_engine(self.PAGE.replace("can_close : 0", ""))

    def test_missing_standard_modules_are_added_only_to_games_that_import_them(self):
        with tempfile.TemporaryDirectory() as folder, patch("engine_assets._fetch"):
            root = Path(folder)
            cached = root / "build" / "engine-cache" / "pygbag" / "stdlib" / "wave.py"
            cached.parent.mkdir(parents=True)
            cached.write_text("real = True\n", encoding="utf-8")
            for name, code, added in (("a", "import wave as w\n", True), ("b", "import waves  # wave\n", False)):
                (root / name).mkdir()
                add_helper_modules(root, root / name, code)
                self.assertEqual((root / name / "wave.py").exists(), added)
            shared = root / "games" / "shared" / "copper_net.py"
            shared.parent.mkdir(parents=True)
            shared.write_text("online = True\n", encoding="utf-8")
            (root / "d").mkdir()
            add_helper_modules(root, root / "d", "import copper_net\n")
            self.assertEqual([path.name for path in (root / "d").iterdir()], ["copper_net.py"])
            self.assertFalse((root / "b" / "copper_net.py").exists())
            (root / "c").mkdir()
            (root / "c" / "wave.py").write_text("own = True\n", encoding="utf-8")
            add_helper_modules(root, root / "c", "from wave import own\n")
            self.assertEqual((root / "c" / "wave.py").read_text(encoding="utf-8"), "own = True\n")

    def test_lock_is_safe_and_hash_mismatch_is_rejected(self):
        self.assertTrue(all(len(item["sha256"]) == 64 for item in load_lock()))
        cache = Path(__file__).resolve().parents[1] / "build" / "test-temp" / uuid.uuid4().hex
        self.addCleanup(shutil.rmtree, cache, ignore_errors=True)
        item = {"path": "a.js", "url": "https://example.test/a.js", "size": 3, "sha256": "0" * 64}
        with patch("engine_assets.urllib.request.urlopen", return_value=io.BytesIO(b"bad")):
            with self.assertRaisesRegex(ValueError, "pinned hash"):
                _fetch(item, cache)
        self.assertFalse((cache / "a.js").exists())


if __name__ == "__main__":
    unittest.main()
