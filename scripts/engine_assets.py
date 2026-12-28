"""Download, verify and stage the pinned browser engines served from /engine/.

Published games use Pygbag's Python runtime and Game Studio uses Pyodide. Both
are listed with SHA-256 hashes in engine-lock.json. Downloads are cached in the
ignored build/ directory, so no engine binaries are committed to Git.
"""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import urllib.request


ROOT = Path(__file__).resolve().parents[1]
LOCK_PATH = Path(__file__).resolve().with_name("engine-lock.json")
MAX_FILE_BYTES = 25 * 1024 * 1024  # Cloudflare Pages rejects larger files.
PYGBAG_CDN = "https://pygame-web.github.io/cdn/0.9.3/"
# Built games live at /games/live_games/<id>/, three levels below the site root.
LOCAL_CDN = "../../../engine/pygbag/0.9.3/"
LOCAL_PACKAGES = "../../../engine/pygbag/"
STARTUP_FILE = "pygbag/0.9.3/cpythonrc.py"
_HOME_LINE = '    os.environ["HOME"] = home\n'
_CHECK_LINE = "            deps = await aio.pep0723.check_list(code)\n"
STARTUP_PATCHES = (
    # PYGPI is Pygbag's own setting for its package index (pygame-ce and NumPy).
    (_HOME_LINE, _HOME_LINE + f'    os.environ["PYGPI"] = "{LOCAL_PACKAGES}"\n'),
    # Pygbag looks up any module it lacks on PyPI, where a stranger's package may
    # have the same name. Games may only load files from this site.
    (_CHECK_LINE, """            def site_files_only(url, *args, _open=aio.pep0723.fopen, **options):
                if str(url).startswith("https://pypi.org/"):
                    raise FileNotFoundError(url)
                return _open(url, *args, **options)

            aio.pep0723.fopen = site_files_only
""" + _CHECK_LINE),
)
# Standard modules that Pygbag's Python leaves out, added next to the games that use them.
STANDARD_MODULES = {"wave": "pygbag/stdlib/wave.py"}
# Copper Cloud's own helpers, added the same way.
SHARED_MODULES = {"copper_net": "games/shared/copper_net.py", "copper_save": "games/shared/copper_save.py"}


def load_lock(lock_path=LOCK_PATH):
    files = json.loads(Path(lock_path).read_text(encoding="utf-8"))["files"]
    for item in files:
        path = PurePosixPath(item["path"])
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Unsafe engine path: {item['path']!r}")
        if item["size"] > MAX_FILE_BYTES:
            raise ValueError(f"Engine file is too large to host: {item['path']}")
    return files


def _matches(path, item):
    return (
        path.is_file()
        and path.stat().st_size == item["size"]
        and hashlib.sha256(path.read_bytes()).hexdigest() == item["sha256"]
    )


def _fetch(item, cache):
    destination = cache / item["path"]
    if _matches(destination, item):
        return
    last_error = None
    for _attempt in range(3):
        try:
            with urllib.request.urlopen(item["url"], timeout=30) as response:
                data = response.read()
            break
        except OSError as exc:
            last_error = exc
    else:
        raise ValueError(f"Could not download {item['url']}: {last_error}")
    if hashlib.sha256(data).hexdigest() != item["sha256"]:
        raise ValueError(f"Engine file does not match its pinned hash: {item['url']}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_name(destination.name + ".partial")
    partial.write_bytes(data)
    os.replace(partial, destination)


def imports_module(source, name):
    return re.search(rf"^[ \t]*(?:import|from)[ \t]+{name}\b", source, re.MULTILINE) is not None


def add_helper_modules(root, app, source):
    """Copy the shared helpers, and the standard modules that Pygbag lacks, into a game that imports them."""
    for name, path in SHARED_MODULES.items():
        if imports_module(source, name) and not (app / f"{name}.py").exists():
            shutil.copyfile(Path(root) / path, app / f"{name}.py")
    for name, path in STANDARD_MODULES.items():
        if (app / f"{name}.py").exists() or not imports_module(source, name):
            continue
        [item] = [item for item in load_lock() if item["path"] == path]
        cache = Path(root) / "build" / "engine-cache"
        _fetch(item, cache)
        shutil.copyfile(cache / path, app / f"{name}.py")


def stage_engine(root, staged_site):
    """Place verified engine files under <site>/engine/."""
    cache = Path(root) / "build" / "engine-cache"
    files = load_lock()
    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(lambda item: _fetch(item, cache), files))
    for item in files:
        target = Path(staged_site) / "engine" / item["path"]
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(cache / item["path"], target)
    startup = Path(staged_site) / "engine" / STARTUP_FILE
    text = startup.read_text(encoding="utf-8")
    for line, patched in STARTUP_PATCHES:
        if text.count(line) != 1:
            raise ValueError("The Pygbag startup file changed; the package settings could not be set.")
        text = text.replace(line, patched)
    startup.write_text(text, encoding="utf-8")
    for name in ("NOTICE.txt", "LGPL-2.1.txt"):
        shutil.copyfile(LOCK_PATH.with_name(f"engine-{name}"), Path(staged_site) / "engine" / name)


def use_local_engine(html):
    """Point one Pygbag page at the site's engine and drop its leave-page prompt."""
    if PYGBAG_CDN not in html:
        return html
    replacements = (
        (f'cdn : "{PYGBAG_CDN}"', f'cdn : new URL("{LOCAL_CDN}", location.href).href'),
        # Pygbag 0.9.3 asks for this file, but it has never existed on its CDN.
        (f'<script src="{PYGBAG_CDN}/browserfs.min.js"></script>', ""),
        # can_close = 0 makes the engine ask before leaving the page.
        ("can_close : 0", "can_close : 1"),
    )
    for old, new in replacements:
        if html.count(old) != 1:
            raise ValueError(f"The Pygbag page template changed; expected one {old!r}.")
        html = html.replace(old, new)
    html = html.replace(PYGBAG_CDN, LOCAL_CDN)
    if "pygame-web.github.io" in html:
        raise ValueError("A built game still refers to the external Pygbag engine.")
    return html
