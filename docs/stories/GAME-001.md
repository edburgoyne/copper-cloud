# GAME-001: Display developer credits on game cards and game pages

## Goal and context
Manifest already contains creator metadata; verify rendering and fix missing displays.

## Expected behavior and acceptance criteria
- [x] Every published game card and player page visibly displays the manifest creator label.
- [x] Unknown or empty labels degrade gracefully without exposing private information.
- [x] Do not hardcode individual developer names in HTML.

## Dependencies
- None

## Technical guidance
Likely relevant paths (inspect before editing):
- `games/manifest.json`
- `site-assets/site.js`
- `play.html`
- `games.html`

Use the existing architecture and avoid unrelated refactors. Never commit, push, deploy, or modify production Supabase; owner performs any approved production changes.

## Quick verification (Codex)
- Inspect registry-to-UI mapping and run relevant frontend tests.

## Manual QA (owner)
- Check several games in library, featured section and player page.

## Implementation notes
- Set the manifest creator to `CopperKing` for Dino Runner and `DaGamerZ` for the other 12 published games.
- Shared game cards now show a “Created by” label from registry metadata. The player page displays the same metadata and hides its credit line when the value is empty or missing.
- Manifest validation accepts an empty creator string for unattributed games while still requiring the field to be a string.
- Owner QA adjustment: moved card credits into a footer beside Play game, aligned right and bold. Card footers align at the bottom and wrap on narrow cards or for long credits.

## Verification notes
- Card placement adjustment: `node tests/test_frontend.cjs` passed 15/15, including the updated footer/empty-credit checks; `git diff --check` passed. Bottom-right placement, wrapping, and bold appearance remain for owner visual QA.
- `node tests/test_frontend.cjs`: passed, 14/14, including card and player credit rendering and empty-credit omission.
- `python -m unittest discover -s tests -p test_build_pipeline.py`: passed, 13/13, including empty creator validation.
- `python scripts/manifest_utils.py`: passed; validated all 13 manifest games.
- `git diff --check`: passed. Browser behavior on the assembled site has not been manually checked.

## QA notes
_Ready for owner manual QA and approval. Check credits in the library, featured section, and player page._
