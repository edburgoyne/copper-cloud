# Copper Cloud coding-agent instructions

## Purpose and authority
Copper Cloud is a browser arcade built from Pygame games with Pygbag and published on both GitHub Pages and Cloudflare. Its long-term vision includes a Game Studio for editing, running, saving, and submitting games for manual review and publishing. Do not mistake planned features for implemented features.

Read `docs/VISION.md` for product direction. For a story ID, locate the entry in `docs/board.json`, then read its linked `docs/stories/<ID>.md` specification. `docs/backlog.json` holds ideas and stories not yet moved to active work.

The two JSON files are authoritative for story ID, title, status, and specification path. Each ID must occur in exactly one file. Markdown specifications are authoritative for expected behavior and acceptance criteria. If metadata disagrees, preserve the JSON value; do not overwrite user edits from Markdown.

## Default implementation workflow

Before implementing a story, check its depends_on entries in the JSON board. If any prerequisite is not Complete, inform me and ask whether to proceed. Do not automatically block work if I explicitly authorize it.

1. Implement only a story that exists in `docs/board.json` and has status `ready`, `in_progress`, or `testing` (the last for requested fixes). If it is only in backlog, ask the user to move it to the board first.
2. Read its specification and inspect relevant code. The specification is the plan; do not require separate plan approval for routine changes.
3. For a `ready` story, set status to `in_progress` while working. Make the smallest complete change that satisfies acceptance criteria.
4. Run one or a few quick, relevant checks, normally within a roughly 1-3 minute budget. Do not run broad browser suites, full rebuilds, or long investigations by default. The user may explicitly request targeted or comprehensive testing.
5. If implementation is ready for manual QA, set status to `testing` in `docs/board.json`. Update the story Markdown's implementation notes and verification notes with what actually changed and what was checked. Clearly identify unverified behavior.
6. If blocked or a critical check fails, do not mark it `testing`; leave it `in_progress`, document the blocker, and report it.
7. Only set status to `complete` after the user explicitly approves that story. Record the approval in QA notes. If the user reports a failure, make the requested fix and return it to `testing` after quick checks.

If a story contains a genuinely unresolved decision that affects data integrity, permissions, or architecture, ask me before making that decision.

If a story is not clear enough, instead of inventing something, ask me for more clarification

Never commit, push, deploy, or publish. The user owns all Git commits. Ask before changing architecture, authentication/authorization rules, privacy/security boundaries, publishing authority, or product behavior not specified in the story. Do not ask for approval for ordinary implementation choices.

## Project constraints
- Preserve existing published game IDs and direct URLs unless explicitly directed otherwise.
- `games/manifest.json` controls game publishing and metadata. Unpublished games must not appear in public generated routes or registry.
- Do not edit generated `build/` output as source.
- The existing arcade uses a static publishing pipeline. Introducing services for the future Studio requires an explicit approved story and architecture decision.
- Browser execution of user-supplied code requires careful isolation and security review; do not treat client-side sandboxing as a complete security boundary.
- Keep changes scoped to the story. Update relevant documentation when implementation changes behavior.
- If an existing repository-specific testing instruction or skill is referenced but unavailable, say so rather than inventing its requirements.

## Board operations
To move all `ready` stories from backlog to board, run `python scripts/update_board.py`. Do not manually copy a story between JSON files unless explicitly asked. The script validates the files and refuses duplicate IDs. Statuses in backlog: `backlog`, `ready`. Statuses on board: `ready`, `in_progress`, `testing`, `complete`.

## Final response for implementation tasks
Report: story ID; changes made; quick checks run and results; what remains for manual QA; current board status. Do not claim browser behavior was verified unless it was actually exercised.
