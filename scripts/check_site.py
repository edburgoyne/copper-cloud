"""Validate generated public files and their links against the manifest."""

import json
from pathlib import Path
from urllib.parse import quote, unquote

from assemble_site import SITE_FILES
from engine_assets import STARTUP_FILE, STARTUP_PATCHES, load_lock
from manifest_utils import load_manifest


ROOT = Path(__file__).resolve().parents[1]


def check_site(root=ROOT):
    root = Path(root).resolve()
    site = root / "build" / "site"
    homepage = site / "index.html"
    registry = site / "games.json"
    if not homepage.is_file():
        raise ValueError(f"Assembled homepage is missing: {homepage}")
    if not registry.is_file():
        raise ValueError(f"Generated game registry is missing: {registry}")
    for filename in SITE_FILES:
        if not (site / filename).is_file():
            raise ValueError(f"Assembled site file is missing: {filename}")
    for filename in (
        "styles.css", "site.js", "logo.svg", "favicon.svg", "game-placeholder.svg",
        "game-studio-sample.py", "game-studio-preview.svg", "supabase-config.js",
        "supabase-client.js", "auth.js", "auth-ui.js", "guide-lessons.js", "project-store.js", "cloud-projects.js", "my-games.js", "studio-projects.js", "submissions.js", "submission-ui.js", "submission-checklist.js", "review-submissions.js", "admin-publish.js", "admin-roles.js", "game-saves.js",
    ):
        if not (site / "site-assets" / filename).is_file():
            raise ValueError(f"Assembled site asset is missing: {filename}")
    original_dino_source = root / "games" / "site_games" / "dino-runner" / "main.py"
    public_dino_source = site / "site-assets" / "game-studio-sample.py"
    if not original_dino_source.is_file() or public_dino_source.read_bytes() != original_dino_source.read_bytes():
        raise ValueError("Public Game Studio source must exactly match the original Dino Runner game.")

    try:
        public_games = json.loads(registry.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Generated game registry is not valid JSON: {exc}") from exc
    if not isinstance(public_games, list):
        raise ValueError("Generated game registry must contain a JSON list.")

    manifest_games = load_manifest(
        published_only=True,
        validate=True,
        manifest_path=root / "games" / "manifest.json",
        root=root,
    )
    expected_ids = [game["id"] for game in manifest_games]
    actual_ids = [game.get("id") for game in public_games if isinstance(game, dict)]
    if actual_ids != expected_ids or len(public_games) != len(expected_ids):
        raise ValueError(
            f"Public registry game IDs {actual_ids!r} do not match published manifest IDs "
            f"{expected_ids!r}."
        )

    public_fields = (
        "title", "description", "category", "creator", "controls", "aspect_ratio",
        "featured", "thumbnail_alt", "version",
    )
    for manifest_game, public_game in zip(manifest_games, public_games):
        for field in public_fields:
            if public_game.get(field) != manifest_game[field]:
                raise ValueError(
                    f"Public game {manifest_game['id']!r} has incorrect {field!r} metadata."
                )
        if "explore" in manifest_game and public_game.get("explore") != manifest_game["explore"]:
            raise ValueError(
                f"Public game {manifest_game['id']!r} has incorrect 'explore' metadata."
            )

    frontend_script = (site / "site-assets" / "site.js").read_text(encoding="utf-8")
    for marker in ('fetch("./games.json"', 'cache: "no-cache"', "createGameCard", "game.page_url"):
        if marker not in frontend_script:
            raise ValueError(f"Frontend does not appear to load and render games.json ({marker}).")
    html_pages = ("index.html", "games.html", "play.html", "create.html", "local-setup.html", "about.html", "game-studio.html", "my-games.html", "review-submissions.html", "auth.html", "account.html", "forgot-password.html", "reset-password.html")
    for filename in html_pages:
        page = (site / filename).read_text(encoding="utf-8")
        if "./site-assets/styles.css" not in page or "./site-assets/site.js" not in page:
            raise ValueError(f"Site page {filename!r} is missing shared frontend assets.")
        if "./site-assets/vendor/supabase-js-2.121.0.js" not in page or './site-assets/auth-ui.js' not in page:
            raise ValueError(f"Site page {filename!r} is missing shared authentication initialization.")
        if 'href="./create.html"' not in page:
            raise ValueError(f"Site page {filename!r} is missing the Create navigation link.")
        if 'id="auth-nav"' not in page:
            raise ValueError(f"Site page {filename!r} is missing the shared account navigation mount.")

    games_page = (site / "games.html").read_text(encoding="utf-8")
    if 'href="./create.html#studio"' not in games_page:
        raise ValueError("Games page is missing its contextual Game Studio link.")

    studio_page = (site / "create.html").read_text(encoding="utf-8")
    for marker in ('id="tab-guide"', 'id="tab-studio"', 'id="panel-guide"', 'id="panel-studio"', 'id="code"', 'id="save-project"', 'id="import-file"', 'id="export-source"', 'id="run"', 'id="stop"', 'id="restart"', 'href="./my-games.html"'):
        if marker not in studio_page:
            raise ValueError(f"Create / Game Studio page is missing required markup ({marker}).")
    if "readonly" in studio_page.lower() or 'data-studio-mode="editor"' not in studio_page:
        raise ValueError("Create / Game Studio must expose its editable project editor.")

    my_games_page = (site / "my-games.html").read_text(encoding="utf-8")
    for marker in ('id="submission-form"', 'id="submission-project"', 'id="submission-title"', 'id="submission-description"', 'id="submission-controls"', 'id="submission-cover-preview"', 'The cover image saved with this game will carry over to the submission.', 'id="submissions-grid"', 'site-assets/submission-ui.js'):
        if marker not in my_games_page:
            raise ValueError(f"My Games submission flow is missing required markup ({marker}).")
    submission_script = (site / "site-assets" / "submissions.js").read_text(encoding="utf-8")
    for marker in ('"submit_game"', '"resubmit_game"', "p_project_id:", "p_cover_image_path:", "p_source_code:", "p_remove_cover:", "p_expected_updated_at:"):
        if marker not in submission_script:
            raise ValueError(f"My Games submission flow must use the project-linked submission RPC contract ({marker}).")
    submission_ui = (site / "site-assets" / "submission-ui.js").read_text(encoding="utf-8")
    if "savedProject.cover instanceof Blob" not in submission_ui:
        raise ValueError("My Games submissions must carry over the selected saved game's cover image.")
    if 'id="submission-cover"' in my_games_page:
        raise ValueError("My Games submission flow must not provide a separate cover image upload.")

    review_page = (site / "review-submissions.html").read_text(encoding="utf-8")
    for marker in ('id="review-access-message"', 'id="review-content"', 'id="review-list"', 'site-assets/review-submissions.js'):
        if marker not in review_page:
            raise ValueError(f"Submission review page is missing required markup ({marker}).")
    review_script = (site / "site-assets" / "review-submissions.js").read_text(encoding="utf-8")
    for marker in ('"review_submission"', '"decide_submission"', '"approve"', '"reject"', 'source_code', 'cover_image_path', 'View Python source (read only)'):
        if marker not in review_script:
            raise ValueError(f"Submission review page is missing reviewer behavior ({marker}).")
    if "published_games" in review_script or "insert(" in review_script:
        raise ValueError("Submission review must not automatically publish or add games.")
    if root == ROOT:
        source_limit_migration = root / "supabase" / "migrations" / "20261126000000_submission_source_images.sql"
        if not source_limit_migration.is_file():
            raise ValueError("Incremental source and cover image migration is missing.")
        source_limit_sql = source_limit_migration.read_text(encoding="utf-8")
        for marker in ("5242880", "3145728", "public = false", "submit_game (", "resubmit_game (", "DROP FUNCTION IF EXISTS public.edit_submission"):
            if marker not in source_limit_sql:
                raise ValueError(f"Incremental source and image migration is missing required configuration ({marker}).")

    runtime_dir = site / "site-assets" / "game-studio-runtime"
    sandbox = runtime_dir / "sandbox.html"
    host_script = runtime_dir / "studio.js"
    if not sandbox.is_file() or not host_script.is_file():
        raise ValueError("Assembled Game Studio runner files are missing.")
    sandbox_source = sandbox.read_text(encoding="utf-8")
    if "const PUBLIC_DEMO_BUNDLE = null;" not in sandbox_source:
        raise ValueError("Game Studio sandbox must load user programs from the isolated host, not embed project code.")
    if 'message.type === "start" && !PUBLIC_DEMO_BUNDLE' not in sandbox_source:
        raise ValueError("Game Studio sandbox must accept source only through its isolated worker protocol.")
    if "default-src 'none'" not in sandbox_source or "script-src 'unsafe-inline' 'unsafe-eval'" not in sandbox_source:
        raise ValueError("Public runtime sandbox is missing its restrictive iframe Content Security Policy.")
    host_source = host_script.read_text(encoding="utf-8")
    if 'type: "start", code: session.source' not in host_source:
        raise ValueError("Game Studio host does not send edited source to its sandbox runtime.")
    if 'frame.setAttribute("sandbox", "allow-scripts")' not in host_source or '"allow-same-origin"' in host_source:
        raise ValueError("Public Game Studio host must retain an opaque-origin sandboxed iframe.")
    for runtime_file in ("arcade-player.js", "worker.mjs", "error-format.mjs", "pygame_bridge.py", "studio_gl.py"):
        if not (runtime_dir / runtime_file).is_file():
            raise ValueError(f"Game Studio runtime dependency is missing: {runtime_file}")

    if root == ROOT:
        for item in load_lock():
            staged = site / "engine" / item["path"]
            if item["path"] == STARTUP_FILE:
                complete = staged.is_file() and all(patched in staged.read_text(encoding="utf-8") for _line, patched in STARTUP_PATCHES)
            else:
                complete = staged.is_file() and staged.stat().st_size == item["size"]
            if not complete:
                raise ValueError(f"Engine file is missing from the site: {item['path']}")

    for entry in public_games:
        game_id = entry["id"]
        built_page = site / "games" / "live_games" / game_id / "index.html"
        if built_page.is_file() and "pygame-web.github.io" in built_page.read_text(encoding="utf-8"):
            raise ValueError(f"Public game {game_id!r} still loads its engine from another site.")
        if entry.get("url") != f"./games/live_games/{game_id}/":
            raise ValueError(f"Public game {game_id!r} has an incorrect direct game URL.")
        if entry.get("page_url") != "./play.html?game=" + quote(game_id, safe=""):
            raise ValueError(f"Public game {game_id!r} has an incorrect game page URL.")
        for field in ("url", "thumbnail"):
            value = entry.get(field)
            if not isinstance(value, str) or not value.startswith("./"):
                raise ValueError(f"Public game {game_id!r} has an invalid {field} URL: {value!r}")
            target = (site / unquote(value[2:])).resolve()
            try:
                target.relative_to(site)
            except ValueError as exc:
                raise ValueError(f"Public game {game_id!r} {field} escapes the site: {value!r}") from exc
            if field == "url":
                target = target / "index.html"
            elif target.suffix.lower() not in {".svg", ".png", ".jpg", ".jpeg", ".gif", ".webp"}:
                raise ValueError(f"Public game {game_id!r} thumbnail is not an image URL: {value!r}")
            if not target.is_file():
                raise ValueError(f"Public game {game_id!r} {field} target is missing: {target}")

    for game in load_manifest(
        published_only=False,
        validate=True,
        manifest_path=root / "games" / "manifest.json",
        root=root,
    ):
        if game["published"]:
            continue
        route = site / "games" / "live_games" / game["id"]
        if route.exists():
            raise ValueError(f"Unpublished game {game['id']!r} has a generated public route: {route}")

    print(f"Checked {len(public_games)} public games, routes, metadata, thumbnails, and shared site files.")


def main():
    try:
        check_site()
    except (ValueError, OSError) as exc:
        raise SystemExit(str(exc)) from exc


if __name__ == "__main__":
    main()
