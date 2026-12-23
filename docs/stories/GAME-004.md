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
- Replaced `games/site_games/rotor-rumble/main.py` with the owner's `rotor-rumble-main.py`, unmodified. `SERVER_URL` is empty.
- Updated the `rotor-rumble` manifest description and controls, and set its version to 2.0.0. The game ID, source path and URL are unchanged.
- Added a note to `website_games/README.md` and the generator that writes it: the published game is now maintained in this repository and must not be replaced with the older generated copy.
- Kept the supplied behavior for both open questions (kills reset on death; bot capture rate). They still need an owner decision.

## Verification notes
- `python scripts/manifest_utils.py`: passed, 13 games. Pipeline and board tests: passed, 16/16. `node tests/test_frontend.cjs`: no failures.
- Headless simulation, 3 minutes per mode, each with at least one respawn: no errors; 50% XP and unspent points confirmed. No match reached its goal in that time (Team Battle 21-8, Capture the Flag 0-0).
- Headless checks using forced kills and captures: Team Battle ends at 30 kills, Capture the Flag at 3 captures. A missile did 42 damage without flares and 0 with them.
- Headless run of the real main loop: mode selection by number keys, arrows and mouse; C and J do nothing; rematch, respawn and ESC work; no sockets opened.
- Built only this game with Pygbag 0.9.3, assembled the site and passed `scripts/check_site.py`. In the desktop app's built-in browser, on the play page: title screen, mouse and number selection, all three modes starting, flares, and ESC to the title.
- Not verified in a browser: a full match, a win, death and respawn, rematch, fullscreen ESC, or speed on a student computer.

## QA notes
_Ready for owner manual QA and approval._
- 2026-12-22: the owner chose to publish the new version with the next push to `main`. Full approval is still pending.
