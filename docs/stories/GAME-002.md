# GAME-002: Remove leave-page warning from published games

## Goal and context
Published games should not trigger beforeunload confirmation; editor may warn only for truly unsaved changes.

## Expected behavior and acceptance criteria
- [ ] Navigating away from a published game never triggers a site-created unsaved-changes confirmation.
- [ ] Editor warning, if present, occurs only when changes are unsaved and at risk.
- [ ] Do not disable legitimate editor protection or change game controls.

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
_Not implemented under this story yet._

## Verification notes
_Not verified under this story yet._

## QA notes
_Awaiting implementation and owner approval._
