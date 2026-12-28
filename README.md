# Copper Cloud Arcade

Copper Cloud is a browser arcade for playing Pygame games and learning to make them. The live site is <https://copper-cloud.pages.dev/> (Cloudflare Pages), with a copy at <https://edburgoyne.github.io/copper-cloud/>.

- **Arcade:** GitHub Actions builds the published games with Pygbag and assembles a static site.
- **Game Studio:** students write, run and save Python games in the browser, including 3D games that use OpenGL.
- **Accounts and submissions:** Supabase handles sign-in, saved projects, game submissions, reviews, user roles and games published from the Admin area. Playing games needs no account.

See [docs/VISION.md](docs/VISION.md) for product direction and [AGENTS.md](AGENTS.md) for how stories are tracked. Production database changes are always applied by the project owner.

## Project layout

```text
games/manifest.json             # game metadata and publishing status
games/site_games/<game-id>/     # Python source, optional assets, and cover
scripts/manifest_utils.py       # manifest loading and validation
scripts/fetch_published_games.py # collect games published from the Admin area
scripts/prepare_games.py        # build published games with Pygbag
scripts/engine-lock.json        # pinned Python engine files and their hashes
scripts/engine_assets.py        # download, check and stage the engines
scripts/assemble_site.py        # assemble the static site and registry
scripts/check_site.py           # validate generated site files and links
site-assets/                    # shared CSS, JavaScript, and replaceable SVGs
*.html                          # site pages; create.html holds the Guide and Game Studio
experiments/browser-pygame-studio/ # Game Studio runtime: sandbox, worker, Pygame and OpenGL support
games/shared/copper_net.py      # online play for 2D games; see docs/MULTIPLAYER.md
games/shared/copper_save.py     # saved games in the browser and the player's account; see docs/SAVES.md
services/game-relay/            # multiplayer relay, deployed to Cloudflare separately by the owner
supabase/migrations/            # database changes, applied to production by the owner
GAME_CREATION_GUIDE.md          # student-facing downloadable guide
tests/                          # build, front-end and database tests
.github/workflows/pygbag.yml    # build, then publish to Cloudflare Pages and GitHub Pages
```

`build/` contains generated files and is ignored by Git. The frontend reads `build/site/games.json`, generated from published manifest entries and games published from the Admin area. Game cards and recommendations are created from that registry; do not hardcode cards into HTML.

The website wrapper for each game is `play.html?game=<game-id>`. The compiled games retain their existing direct routes at `games/live_games/<game-id>/`. Both kinds of links are relative to the site root so they work under a GitHub Pages project path as well as locally. Unpublished games are validated but omitted from the registry and assembled public routes.

## Set up

Use one Python 3.11 virtual environment (`.venv`) to match GitHub Actions. The workflow pins Pygbag 0.9.3; the same environment also holds the database test dependency from `requirements-db.txt` (psycopg). CI installs only Pygbag.

**Windows PowerShell**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install pygbag==0.9.3 -r requirements-db.txt
```

**macOS or Linux**

```sh
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install pygbag==0.9.3 -r requirements-db.txt
```

## Validate, build, and preview

Preview the assembled site in `build/site/`, not the repository root: the Game Studio runtime and the Python engines are only put in place by the build.

Run these from the repository root:

```sh
python scripts/manifest_utils.py
python -m unittest discover -s tests -v
node tests/test_frontend.cjs  # optional: requires Node.js, no packages
node --test tests/test_game_saves.cjs
python scripts/prepare_games.py
python scripts/assemble_site.py
python scripts/check_site.py
python -m http.server 8080 --directory build/site
```

Open `http://localhost:8080/`. Serve the assembled site over HTTP rather than opening the HTML files directly, so the browser can fetch the registry. Click inside a game after it loads to start it and give it keyboard focus. The game wrapper provides restart and, in browsers that support it, fullscreen. The original direct game link is also available below the controls.

The first build downloads the Python engines (about 50 MB) into `build/engine-cache/` and checks each file against `scripts/engine-lock.json`; later builds reuse them. Games and Game Studio then load everything from the site itself. A successful build confirms the output exists; actually play the game in a browser to verify gameplay.

To include games published from the Admin area, run `python scripts/fetch_published_games.py` before `prepare_games.py`. It only reads public data. Delete `build/published-games/` to go back to the repository's games alone.

The assembler stages a complete site before replacing `build/site/`, checks for required game builds first, and preserves the previous site if assembly fails. The build tests use temporary fixture repositories.

## Local Supabase database tests

These integration tests run against the local Supabase stack only. They create disposable local Auth users and never use the hosted project. Submitted source strings are stored as test data and are never executed. The baseline remains unchanged; reset applies it as-is.

Prerequisites: Docker, Supabase CLI 3.2.0 or compatible, and Python 3.11+.

Activate the `.venv` created in [Set up](#set-up) (it already includes `requirements-db.txt`), then run from the repository root:

```sh
supabase start --exclude studio,mailpit,realtime,edge-runtime,logflare,vector
supabase db reset --local
python tests/test_supabase_db.py
supabase db reset --local  # discard disposable test accounts and restore the baseline
supabase stop
```

The test runner reads the local API URL, anonymous key, and database URL from `supabase status` without printing them. Use `python tests/test_supabase_db.py` to rerun the tests; reset first when you want a clean database. No service role key is used by the tests.

## Game Studio security

A game runs in a new worker inside a sandboxed iframe that has no access to the site's pages, storage or sign-in. The page hands it the Python engine as data, and its Content Security Policy blocks all network requests. Browser-side controls are not a complete security boundary, so submitted code is never run on a server or opened automatically for reviewers. See [the runtime report](experiments/browser-pygame-studio/REPORT.md) and [remaining work](experiments/browser-pygame-studio/REMAINING_WORK.md); both describe the original prototype.

3D support comes from `studio_gl.py`, which provides `OpenGL.GL`, `OpenGL.GLU` and basic `OpenGL.GLUT` on top of WebGL 2. Published 2D games use Pygbag, which has no OpenGL. `prepare_games.py` spots 3D games by their source and packages them with `arcade-player.html` instead, which runs them in the same sandbox and engine as Game Studio. 3D games are limited to one Python file, a 1280x960 window and no sound, and cannot save data.

## Publish from the Admin area

Super Admins can add, update and remove games under **Admin > Publish games**, without changing this repository. Games are stored in Supabase and collected by the next build, which runs about every half hour and does nothing when nothing changed. An entry with the same ID as a repository game replaces its details, and its code and cover if new ones were uploaded; removing the entry brings the repository version back. Only single-file games can be published this way, though an updated repository game keeps its existing `assets/` folder.

This needs the `20261222000000_user_roles.sql` and `20261222010000_published_games.sql` migrations. Both were applied to production on 2026-12-22. On a database without them, the build prints a warning and uses the repository's games only.

## Add a game to the repository

1. Create `games/site_games/<game-id>/main.py` with an asynchronous Pygbag-compatible loop that yields every frame. Use lowercase letters and digits separated by single hyphens for the ID.
2. Add a cover image and, if needed, an `assets/` folder. Use relative paths inside the game.
3. Add a manifest entry. For example:

```json
{
  "id": "new-runner",
  "title": "New Runner",
  "description": "A short description shown on the game card.",
  "category": "Arcade",
  "creator": "Copper Cloud",
  "controls": ["Space: jump", "R: restart"],
  "aspect_ratio": [800, 400],
  "version": "1.0.0",
  "published": false,
  "featured": false,
  "source": "games/site_games/new-runner/main.py",
  "assets": "games/site_games/new-runner/assets",
  "thumbnail": "games/site_games/new-runner/thumbnail.svg",
  "thumbnail_alt": "A short description of the cover image."
}
```

`creator` is a public display label and can be changed per game without an account. `controls` is a nonempty list of instructions, and `aspect_ratio` contains the game's positive screen width and height. Omit `assets` when there is no assets folder. The validator checks every entry, including drafts, for required metadata, valid unique IDs, Boolean flags, readable source and thumbnail files, and safe repository-relative paths. Do not include private account information or secrets.

Only games with `published: true` are built and listed; only published entries with `featured: true` appear in the featured section. Set publishing status only when the game is ready. To test a draft without publishing it in the shared manifest, use an isolated local copy with its status changed, then build and play that copy. Never rename an existing ID unless changing its direct URL is intended.

## Branding and frontend

The temporary marks are `site-assets/logo.svg` and `site-assets/favicon.svg`; replace those files to update the shared header and favicon. `site-assets/game-placeholder.svg` is used when a cover cannot load. Theme colors and other shared styles are centralized in `site-assets/styles.css`, while `site-assets/site.js` handles navigation, registry cards, filtering, and the player. The site uses plain HTML, CSS, and JavaScript.

## Deployment

The workflow in `.github/workflows/pygbag.yml` collects games published from the Admin area, validates the manifest, runs tests, builds the games, assembles and checks the site, and publishes `build/site/` to Cloudflare Pages and to the `gh-pages` branch. The Cloudflare upload needs two GitHub Actions secrets, `CLOUDFLARE_API_TOKEN` (Account > Cloudflare Pages > Edit) and `CLOUDFLARE_ACCOUNT_ID`; without them it is skipped with a warning. It runs on pushes to `main`, on manual dispatch, and on a schedule. If Supabase cannot be read, the build stops and the live site stays as it is. No generated build files should be committed.

Scheduled runs only work from the `main` branch, may start late, and are paused by GitHub after 60 days without repository activity; re-enable them on the Actions page. To publish straight away, open Actions, choose the workflow and select **Run workflow**.

Battle Royale Mini's existing direct URL is `https://edburgoyne.github.io/copper-cloud/games/live_games/battle-royale/`. The registry is fetched with `cache: "no-cache"` so browsers can revalidate it after updates.
