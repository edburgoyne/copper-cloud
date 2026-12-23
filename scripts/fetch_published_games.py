"""Download the games Super Admins published on the site, ready for the build.

Writes build/published-games/, which manifest_utils merges with games/manifest.json.
Any problem reading Supabase stops the build, so the live site stays as it is.
"""

import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import sys
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

from manifest_utils import GAME_ID_PATTERN


ROOT = Path(__file__).resolve().parents[1]
FIELDS = "id,title,description,category,creator,controls,aspect_width,aspect_height,version,thumbnail_alt,featured,explore,cover_path,updated_at"
MISSING_TABLE = {"PGRST205", "PGRST202", "42P01"}
COVER_PATH = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*/([0-9a-f]{8})[0-9a-f-]{28}\.(png|jpg|webp)\Z")


def site_settings(root):
    """Read the public address and key that the site itself uses."""
    config = (root / "site-assets" / "supabase-config.js").read_text(encoding="utf-8")
    values = [re.search(rf'{name}\s*=\s*"([^"]+)"', config) for name in ("SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY")]
    if not all(values):
        raise ValueError("The Supabase address or public key is missing from site-assets/supabase-config.js.")
    return tuple(match.group(1) for match in values)


def _get(url, key):
    with urlopen(Request(url, headers={"apikey": key}), timeout=60) as response:
        return response.read()


def fetch_published_games(root=ROOT, *, settings=None, get=_get):
    root = Path(root)
    url, key = settings or site_settings(root)
    table = f"{url}/rest/v1/published_games"
    try:
        rows = json.loads(get(f"{table}?select={FIELDS}&published=is.true&order=id", key))
    except HTTPError as error:
        try:
            code = json.loads(error.read()).get("code")
        except ValueError:
            code = None
        if code not in MISSING_TABLE:
            raise
        print("::warning::Publishing from the site is not set up in Supabase yet, so only the repository's games are built.")
        rows = []

    output = root / "build" / "published-games"
    shutil.rmtree(output, ignore_errors=True)
    for folder in ("sources", "covers"):
        (output / folder).mkdir(parents=True)

    base_ids = {game["id"] for game in json.loads((root / "games" / "manifest.json").read_text(encoding="utf-8"))["games"]}
    games = []
    for row in rows:
        game_id = row["id"]
        if not GAME_ID_PATTERN.fullmatch(game_id):
            raise ValueError(f"Unexpected game ID: {game_id!r}")
        game = {name: row[name] for name in ("id", "title", "description", "category", "creator", "controls", "version", "thumbnail_alt", "featured", "explore")}
        game |= {"aspect_ratio": [row["aspect_width"], row["aspect_height"]], "published": True}
        [stored] = json.loads(get(f"{table}?select=source_code&id=eq.{quote(game_id, safe='')}", key))
        if stored["source_code"]:
            source = output / "sources" / f"{game_id}.py"
            source.write_text(stored["source_code"], encoding="utf-8")
            game["source"] = source.relative_to(root).as_posix()
            try:
                compile(stored["source_code"], f"{game_id}.py", "exec")
            except (SyntaxError, ValueError) as error:
                print(f"::warning::The code for {game_id} may not run: {error}")
        if row["cover_path"]:
            match = COVER_PATH.fullmatch(row["cover_path"])
            if not match:
                raise ValueError(f"Unexpected cover address for {game_id}: {row['cover_path']!r}")
            # A new name for each new cover, so browsers do not keep showing the old one.
            cover = output / "covers" / f"{game_id}-{match.group(1)}.{match.group(2)}"
            cover.write_bytes(get(f"{url}/storage/v1/object/public/published-covers/{row['cover_path']}", key))
            game["thumbnail"] = cover.relative_to(root).as_posix()
        if game_id not in base_ids and not ("source" in game and "thumbnail" in game):
            print(f"::warning::{game_id} was skipped because it has no code or no cover.")
            continue
        games.append(game)

    (output / "games.json").write_text(json.dumps({"games": games}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    # Includes the commit, so a scheduled run also catches up if a push build was missed.
    state = [os.environ.get("GITHUB_SHA", ""), [[row["id"], row["updated_at"]] for row in rows]]
    fingerprint = hashlib.sha256(json.dumps(state).encode()).hexdigest()
    (output / "version.txt").write_text(fingerprint + "\n", encoding="utf-8")
    print(f"Collected {len(games)} games published from the site.")
    return fingerprint


if __name__ == "__main__":
    try:
        fetch_published_games()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(f"The games published on the site could not be collected, so nothing was built: {error}")
