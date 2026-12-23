"""Stage and pygbag-build every published game in games/manifest.json."""

from pathlib import Path
import os
import re
import shutil
import subprocess
import sys
import uuid

from engine_assets import add_helper_modules, imports_module
from manifest_utils import load_manifest, resolve_manifest_path


ROOT = Path(__file__).resolve().parents[1]
OPENGL_PATTERN = re.compile(
    r"^[ \t]*(?:import|from)[ \t]+OpenGL\b|^[^#\n]*\bset_mode\b[^#\n]*\bOPENGL\b", re.MULTILINE
)


def uses_opengl(source):
    """Tell whether Python source is a 3D game, which Pygbag cannot run."""
    return OPENGL_PATTERN.search(source) is not None


def build_3d_game(root, app, game):
    """Package a 3D game with the player page that runs it in the Studio runtime."""
    assets = app / "assets"
    if assets.is_dir() and any(path.is_file() and not path.name.startswith(".") for path in assets.rglob("*")):
        raise ValueError(f"3D game {game['id']!r} cannot use files from an assets folder yet.")
    web = app / "build" / "web"
    web.mkdir(parents=True)
    shutil.copy2(root / "experiments" / "browser-pygame-studio" / "arcade-player.html", web / "index.html")
    shutil.copy2(app / "main.py", web / "main.py")


def prepare_games(root=ROOT):
    root = Path(root).resolve()
    manifest_path = root / "games" / "manifest.json"
    games = load_manifest(
        published_only=True, validate=True, manifest_path=manifest_path, root=root
    )
    build_root = root / "build" / "game-apps"
    build_root.mkdir(parents=True, exist_ok=True)
    staging_root = root / "build" / f".game-apps-staging-{uuid.uuid4().hex}"
    staging_root.mkdir()

    try:
        for game in games:
            game_id = game["id"]
            source = resolve_manifest_path(
                game["source"], field="source", game_id=game_id, root=root
            )
            app = staging_root / game_id
            app.mkdir()
            shutil.copy2(source, app / "main.py")

            assets_rel = game.get("assets")
            if assets_rel:
                assets = resolve_manifest_path(
                    assets_rel, field="assets", game_id=game_id, root=root
                )
                shutil.copytree(assets, app / "assets")

            app_arg = app.relative_to(root).as_posix()
            print(f"\n=== Building {game_id} from {source.relative_to(root)} ===", flush=True)
            code = source.read_text(encoding="utf-8", errors="replace")
            if uses_opengl(code):
                if imports_module(code, "copper_net"):
                    print(f"::warning::{game_id} is a 3D game, so it cannot play online yet.")
                build_3d_game(root, app, game)
            else:
                add_helper_modules(root, app, code)
                try:
                    subprocess.run(
                        [sys.executable, "-u", "-m", "pygbag", "--build", app_arg],
                        cwd=root,
                        check=True,
                    )
                except subprocess.CalledProcessError as exc:
                    raise SystemExit(
                        f"Pygbag failed while building {game_id!r} (exit {exc.returncode})."
                    ) from exc

            destination = build_root / game_id
            previous = staging_root / f"previous-{game_id}"
            moved_previous = False
            try:
                if destination.exists():
                    os.replace(destination, previous)
                    moved_previous = True
                os.replace(app, destination)
            except OSError:
                if moved_previous and not destination.exists():
                    os.replace(previous, destination)
                raise
    finally:
        shutil.rmtree(staging_root, ignore_errors=True)


def main():
    try:
        prepare_games()
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
