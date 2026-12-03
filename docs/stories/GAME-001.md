# GAME-001: Display developer credits on game cards and game pages

## Goal and context
Manifest already contains creator metadata; verify rendering and fix missing displays.

## Expected behavior and acceptance criteria
- [ ] Every published game card and player page visibly displays the manifest creator label.
- [ ] Unknown or empty labels degrade gracefully without exposing private information.
- [ ] Do not hardcode individual developer names in HTML.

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
_Not implemented under this story yet._

## Verification notes
_Not verified under this story yet._

## QA notes
_Awaiting implementation and owner approval._
