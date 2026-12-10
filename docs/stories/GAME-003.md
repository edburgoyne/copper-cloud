# GAME-003: Warn users that username changes do not update published game credits

## Goal and context
Published game creator credits are maintained manually in `games/manifest.json`. Changing an account username does not change those credits, so users should know this before they save a new username.

## Expected behavior and acceptance criteria
- [ ] When an authenticated user enters a different username on the account page, show a clear warning before the change is saved.
- [ ] Explain that published game credits are maintained separately and will continue to show their existing attribution after a username change.
- [ ] The warning does not prevent the user from saving the username change.
- [ ] The warning is not shown when the entered username matches the current username.

## Dependencies
- None

## Technical guidance
- Likely relevant paths: `account.html`, `site-assets/auth-ui.js`, and `site-assets/styles.css`.
- Keep published creator credits in the static manifest; do not add a database dependency or automatically rewrite credits as part of this story.

## Quick verification (Codex)
- Check the account form behavior for unchanged and changed usernames with relevant frontend checks.

## Manual QA (owner)
- Change a username and confirm the warning appears before saving and the update can still be completed.
- Enter the current username and confirm no warning appears.

## Implementation notes
_Not implemented under this story yet._

## Verification notes
_Not verified under this story yet._

## QA notes
_Awaiting implementation and owner approval._
