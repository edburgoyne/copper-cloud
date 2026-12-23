# GAME-002: Remove leave-page warning from published games

## Goal and context
Published games should not trigger beforeunload confirmation; editor may warn only for truly unsaved changes.

## Expected behavior and acceptance criteria
- [x] Navigating away from a published game never triggers a site-created unsaved-changes confirmation.
- [x] Editor warning, if present, occurs only when changes are unsaved and at risk.
- [x] Do not disable legitimate editor protection or change game controls.

## Dependencies
- None

## Technical guidance
Likely relevant paths (inspect before editing):
- `play.html`
- `site-assets/site.js`
- `site-assets/game-studio-runtime/`
- `games/site_games/`

Use the existing architecture and avoid unrelated refactors. Never commit, push, deploy, or modify production Supabase; owner performs any approved production changes.

## Quick verification (Codex)
- Locate beforeunload handlers in source and generated runtime; run a focused check.

## Manual QA (owner)
- Navigate away from multiple published games; test editor with saved and unsaved source.

## Implementation notes
- Published play pages load the shared site script and do not load `studio-projects.js`; neither the shared site script nor published game sources register `beforeunload` handlers.
- The existing editor handler is limited to `edited` state and saving clears that state. Kept this protection intact.
- The warning actually came from the game engine, which registers its own leave-page prompt. Assembly now turns it off with the engine's `can_close` setting (2026-12-22).
- Added a focused frontend regression check for the published-page/editor separation and unsaved-edit guard.

## Verification notes
- `node tests/test_frontend.cjs`: passed, 15/15, including the new leave-page protection regression check.
- Source and assembled runtime search found the `beforeunload` handler only in the Game Studio project script (and its generated copy); no handler appears in published play pages, shared site code, or game sources.
- In Chrome, a running game no longer has a leave-page handler (checked on Pong; every game page gets the same setting).

## QA notes
_Ready for owner manual QA. Navigate away from multiple published games and check the editor with saved and unsaved source._
