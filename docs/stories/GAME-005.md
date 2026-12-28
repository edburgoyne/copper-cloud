# GAME-005: Rotor Rumble multiplayer lobbies

## Goal and context
Let friends play Rotor Rumble together by sharing a 4-letter lobby code. Copper Cloud serves only static files, so this needs a new service to pass messages between browsers.

The relay and the shared Python helper are built in ENG-002 and reused here. Do not implement this story until ENG-002 works and the owner answers the remaining decisions below.

## Architecture (approved by the owner on 2026-12-23, built in ENG-002)
- One Cloudflare Worker with one Durable Object per lobby, deployed separately from the static site and reachable from both the Cloudflare and GitHub Pages sites over `wss://`.
- The host's browser runs the match. The Durable Object manages lobby membership and forwards guest inputs to the host and host snapshots to guests. It does not run game logic.
- Accepted trade-offs: the match ends if the host leaves, may stall if the host's tab is in the background, and the host could cheat.

Alternatives considered: Supabase Realtime (the free limit of 100 messages per second is too tight for four players) and a Python game server (another host to run, and match code must be separated from drawing code).

## Decisions required before implementation (owner)
- [x] The Worker and Durable Object are approved. The owner deploys them.
- [x] At most 4 players per lobby.
- [x] Bots fill the empty places, 12 helicopters in all.
- [x] All three modes work online. The host picks the mode.
- [x] Guests without accounts can play.
- [x] Preset pilot names only, with no typed names or chat.

## Expected behavior and acceptance criteria
- [x] A player can create a lobby and receives a 4-letter code; others can join with it from another browser or network.
- [x] Unknown codes, full lobbies and matches already started show a clear message.
- [x] Only the host can start the match.
- [x] Every player sees the same match, with their own health, XP, upgrades, scores, respawn and win screen, plus flags and team scores in modes that use them.
- [x] If a guest leaves, the match continues. If the host leaves or a connection drops, players return to the title screen with a message.
- [x] If the service is unavailable, solo play still works.
- [x] The service accepts connections only from Copper Cloud's own sites, limits message size and rate, and expires empty lobbies.
- [x] The service stores no personal information and does not send one player's IP address to another.
- [x] No secrets are included in the game source or the repository.

## Dependencies
- GAME-004
- ENG-002

## Technical guidance
Likely relevant paths (inspect before editing):
- `games/site_games/rotor-rumble/main.py`
- `.github/workflows/pygbag.yml` (existing static deployment; the service must not be bundled into it without approval)
- A new directory for the Worker, location to be agreed

Findings from the feasibility check:
- In Pygbag 0.9.3, `platform.window.WebSocket.new` is `None`. The GAME-004 source instead uses a small JavaScript socket whose queued events Python reads each frame. Two Chromium browsers created, joined, played in and were disconnected from one lobby this way, using a local test server.
- The current multiplayer screen draws only the map, helicopters and basic projectiles. The interface listed above still has to be built.
- The existing client sends about 30 inputs per second and expects full match snapshots. A 12-helicopter snapshot was about 1.8 KB of JSON.
- Match logic took about 0.4 ms per frame in desktop Chromium. Slower student computers were not measured.
- Estimated free-plan capacity is about 5 hours of 4-player lobby time per day at 20 snapshots and 30 inputs per second. Recheck Cloudflare's limits before building.
- Origin checks stop other websites from using the service but not custom clients, so rate and size limits are still needed.

Use the existing architecture outside the approved service and avoid unrelated refactors. Never commit, push, deploy, or modify production Supabase; owner performs any approved production changes.

## Quick verification (Codex)
- Run the Worker locally and connect two browser contexts: create, join, start, move, guest leaves, host leaves.
- Check an unknown code, a full lobby and an oversized message.
- Confirm solo play works with the service stopped.

## Manual QA (owner)
- Play a full match between two computers on different networks, from each published site.
- Close the host's tab mid-match and confirm guests see a clear message.
- Try it on the kind of network students use, since school filters may block WebSockets.

## Implementation notes
- Version 2.1.0 uses the shared helper and relay from ENG-002 without changing them. The old draft lobby code is gone.
- Press O on the title screen for online play. The host's game runs the match. Guests send counts of presses, so none are lost, and fly their own helicopter straight away while the host's position gently corrects it.
- People are split between blue and red in turn. A bot takes over the helicopter of a guest who leaves. Only numbers are sent, never text, and both sides check everything they receive.
- Free-for-All has no end, online or solo, so it has no win screen.

Also added at the owner's request on 2026-12-23:
- **Mega crate:** parachutes in after 25 seconds, then 45 to 70 seconds after the last one was broken. Everyone sees it on the minimap and an arrow at the edge of the screen. It drops a lot of XP, and whoever breaks it gets a full repair and an upgrade point.
- **Bots:** in Capture the Flag a team now attacks in waves along different sides of the map, escorts its carrier, guards its base and cuts thieves off on their way home. In Team Battle bots hunt in packs. All bots retreat when badly hurt, do not shoot at walls and choose upgrades that suit their job.
- **Two new Capture the Flag rules** so that matches cannot get stuck: helicopters do not repair while carrying a flag, and when both flags have been carried for 30 seconds, both carriers slowly overheat.

## Verification notes
- Three Chrome browsers played Capture the Flag through a local relay at full speed, with about 18 updates a second. Two browsers played Team Battle on a sped-up copy: mega crate, death, respawn, win screen, rematch, and a guest leaving. The host leaving returned guests to the title screen with a message.
- Host and guest code also ran together in all three modes with thousands of broken messages, without a crash.
- New bots against the old ones in ten simulated Capture the Flag matches of 8 minutes: 25 captures to 10, with 5 matches won and 2 lost. In Team Battle an early version won 138 to 47 and 152 to 39. Results vary a lot between matches.
- Solo play works with the relay stopped.
- After publishing, two Chrome browsers on one Mac played Team Battle on the live Cloudflare site at full speed.
- Not checked: different networks, Safari, Firefox, slow student computers, four real players at once, and a whole match played by people.

## QA notes
_Architecture approved on 2026-12-23, and modes, bots and publishing on 2026-12-23. Awaiting owner QA and approval._
