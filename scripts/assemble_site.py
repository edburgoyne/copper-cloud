"""Assemble the static site and published Pygbag games under build/site."""

import json
import os
from pathlib import Path
import shutil
from urllib.parse import quote
import uuid

from engine_assets import stage_engine, use_local_engine
from manifest_utils import load_manifest, resolve_manifest_path


ROOT = Path(__file__).resolve().parents[1]
SITE_FILES = ("index.html", "games.html", "play.html", "create.html", "local-setup.html", "about.html", "game-studio.html", "my-games.html", "review-submissions.html", "auth.html", "account.html", "forgot-password.html", "reset-password.html", "GAME_CREATION_GUIDE.md")


def build_game_studio_runtime(root, staged_site):
    """Stage the editor runtime so it can load only after Run is requested."""
    runtime_source = root / "experiments" / "browser-pygame-studio"
    sample_path = root / "games" / "site_games" / "dino-runner" / "main.py"
    sandbox_template = runtime_source / "sandbox.html"
    required = (
        runtime_source / "studio.js",
        runtime_source / "arcade-player.js",
        runtime_source / "worker.mjs",
        runtime_source / "error-format.mjs",
        runtime_source / "pygame_bridge.py",
        runtime_source / "studio_gl.py",
        sandbox_template,
        sample_path,
    )
    missing = [path for path in required if not path.is_file()]
    if missing:
        raise SystemExit(f"Game Studio runtime input is missing: {missing[0]}")

    sample = sample_path.read_text(encoding="utf-8")
    if len(sample.encode("utf-8")) > 5242880:
        raise SystemExit("The approved Game Studio sample exceeds the 5 MiB source limit.")

    template = sandbox_template.read_text(encoding="utf-8")
    marker = "const PUBLIC_DEMO_BUNDLE = null;"
    if template.count(marker) != 1:
        raise SystemExit("Game Studio sandbox must contain exactly one public demo bundle marker.")
    public_sandbox = template

    runtime_output = staged_site / "site-assets" / "game-studio-runtime"
    runtime_output.mkdir(parents=True, exist_ok=True)
    (runtime_output.parent / "game-studio-sample.py").write_text(sample, encoding="utf-8")
    (runtime_output / "sandbox.html").write_text(public_sandbox, encoding="utf-8")
    shutil.copy2(runtime_source / "studio.js", runtime_output / "studio.js")
    shutil.copy2(runtime_source / "arcade-player.js", runtime_output / "arcade-player.js")
    shutil.copy2(runtime_source / "worker.mjs", runtime_output / "worker.mjs")
    shutil.copy2(runtime_source / "error-format.mjs", runtime_output / "error-format.mjs")
    shutil.copy2(runtime_source / "pygame_bridge.py", runtime_output / "pygame_bridge.py")
    shutil.copy2(runtime_source / "studio_gl.py", runtime_output / "studio_gl.py")


def assemble_site(root=ROOT):
    root = Path(root).resolve()
    manifest_path = root / "games" / "manifest.json"
    games = load_manifest(
        published_only=True, validate=True, manifest_path=manifest_path, root=root
    )
    site_root = root / "build" / "site"
    games_build_root = root / "build" / "game-apps"
    for filename in SITE_FILES:
        if not (root / filename).is_file():
            raise SystemExit(f"Site source is missing: {root / filename}")
    if not (root / "site-assets").is_dir():
        raise SystemExit(f"Site assets are missing: {root / 'site-assets'}")

    for game in games:
        game_id = game["id"]
        game_build = games_build_root / game_id / "build" / "web"
        if not (game_build / "index.html").is_file():
            raise SystemExit(
                f"No Pygbag build found for {game_id!r} at {game_build}. "
                "Run scripts/prepare_games.py first."
            )

    site_root.parent.mkdir(parents=True, exist_ok=True)
    staging_parent = site_root.parent / f".site-staging-{uuid.uuid4().hex}"
    staging_parent.mkdir()
    staged_site = staging_parent / "site"
    backup_site = staging_parent / "previous-site"
    staged_site.mkdir()
    try:
        public_games = []
        for game in games:
            game_id = game["id"]
            game_build = games_build_root / game_id / "build" / "web"
            route = Path("games") / "live_games" / game_id
            shutil.copytree(game_build, staged_site / route)
            page = staged_site / route / "index.html"
            page.write_text(use_local_engine(page.read_text(encoding="utf-8")), encoding="utf-8")

            thumbnail = resolve_manifest_path(
                game["thumbnail"], field="thumbnail", game_id=game_id, root=root
            )
            thumbnail_relative = thumbnail.relative_to(root)
            if thumbnail_relative.parts[:2] == ("build", "published-games"):
                thumbnail_relative = Path("games") / "covers" / thumbnail.name
            thumbnail_destination = staged_site / thumbnail_relative
            thumbnail_destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(thumbnail, thumbnail_destination)

            entry = {
                "id": game_id,
                "title": game["title"],
                "description": game["description"],
                "category": game["category"],
                "version": game["version"],
                "creator": game["creator"],
                "controls": game["controls"],
                "aspect_ratio": game["aspect_ratio"],
                "featured": game["featured"],
                "thumbnail": "./" + quote(thumbnail_relative.as_posix(), safe="/"),
                "thumbnail_alt": game["thumbnail_alt"],
                "url": "./" + route.as_posix() + "/",
                "page_url": "./play.html?game=" + quote(game_id, safe=""),
            }
            if "explore" in game:
                entry["explore"] = game["explore"]
            public_games.append(entry)
            print(f"Added {game_id} at /{route.as_posix()}/")

        for filename in SITE_FILES:
            shutil.copy2(root / filename, staged_site / filename)
        shutil.copytree(root / "site-assets", staged_site / "site-assets", dirs_exist_ok=True)
        build_game_studio_runtime(root, staged_site)
        stage_engine(root, staged_site)
        (staged_site / "games.json").write_text(
            json.dumps(public_games, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        (staged_site / ".nojekyll").touch()
        # Lets scheduled builds see whether anything was published since this one.
        published_version = root / "build" / "published-games" / "version.txt"
        if published_version.is_file():
            shutil.copy2(published_version, staged_site / "published-games-version.txt")
        # Cloudflare Pages reads this file; GitHub Pages ignores it.
        (staged_site / "_headers").write_text(
            "/engine/*\n"
            "  Cache-Control: public, max-age=604800\n",
            encoding="utf-8",
        )

        moved_previous = False
        try:
            if site_root.exists():
                os.replace(site_root, backup_site)
                moved_previous = True
            os.replace(staged_site, site_root)
        except OSError:
            if moved_previous and not site_root.exists():
                os.replace(backup_site, site_root)
            raise

        if backup_site.exists():
            shutil.rmtree(backup_site)
        print(f"Assembled {len(public_games)} published games in {site_root}")
    finally:
        shutil.rmtree(staging_parent, ignore_errors=True)


def main():
    try:
        assemble_site()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
