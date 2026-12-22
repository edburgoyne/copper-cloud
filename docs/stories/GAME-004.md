# GAME-004: Upgrade Rotor Rumble solo play (modes, map, flares)

## Goal and context
Replace the published Rotor Rumble source with the owner's upgraded version: Free-for-All, Team Battle and Capture the Flag against bots, a larger map with solid obstacles and fly-through hangars, decoy flares, and partial XP kept on respawn. This story is solo only; lobbies are GAME-005.

The owner supplies the source: the corrected copy delivered as `rotor-rumble-main.py`. It is not in the repository. If it is unavailable, ask for it rather than recreating it.

## Expected behavior and acceptance criteria
- [ ] The game ID `rotor-rumble` and its direct URL are unchanged.
- [ ] The title screen offers all three modes by number keys, arrow keys and mouse.
- [ ] Team Battle ends at 30 kills and Capture the Flag at 3 captures; the win screen offers a rematch.
- [ ] Capture the Flag attacker and roamer bots head for the flag while fighting, instead of chasing every nearby enemy.
- [ ] Respawning keeps 50% of XP as unspent upgrade points.
- [ ] SHIFT deploys flares that divert enemy missiles.
- [ ] No multiplayer option is shown and the game opens no network connection (`SERVER_URL` is empty).
- [ ] ESC returns to the title screen and does not leave a blank game window.
- [ ] The manifest description, controls and version match the new game.

## Dependencies
- None

## Open questions (owner)
- Kills reset to 0 on each death, so the team-mode MVP line shows only the current life. Keep this, or count kills for the whole match?
- Bots rarely complete captures (0-2 per 6-minute simulated match). Is that acceptable for release?

## Technical guidance
Likely relevant paths (inspect before editing):
- `games/site_games/rotor-rumble/main.py`
- `games/manifest.json`
- `website_games/make_website_games.py` and `website_games/README.md` (this generator builds website copies from original games outside the repository; the upgraded website source will differ from that original)

Use the existing architecture and avoid unrelated refactors. Never commit, push, deploy, or modify production Supabase; owner performs any approved production changes.

## Quick verification (Codex)
- Run `python scripts/manifest_utils.py`.
- Run a short headless simulation of each mode with `SDL_VIDEODRIVER=dummy`, including one respawn.
- Build only this game with Pygbag 0.9.3 and confirm the title screen loads in a browser.

## Manual QA (owner)
- Play each mode in the assembled site, including a win, a death and respawn, and a rematch.
- Check controls inside the play page and in fullscreen, where ESC may also exit fullscreen.
- Confirm speed is acceptable on a typical student computer.

## Implementation notes
_Not implemented under this story yet._

## Verification notes
_Not verified under this story yet._

## QA notes
_Awaiting implementation and owner approval._
