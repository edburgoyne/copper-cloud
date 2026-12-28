"""Saved games for Copper Cloud. See docs/SAVES.md for a guide.

    saves = copper_save.Saves("my-game")       # your game's ID, once at the start

    if saves.ready:                            # false for a moment, while it looks for older saves
        data = saves.load("campaign")          # what was saved, or None
    saves.save("campaign", {"level": 3})       # anything that json can store
    best = saves.high_score(1200)              # keeps the highest score and returns it

Players who are signed in find their saves on every computer. For everyone else,
and whenever the internet is down, saves stay in this browser. Nothing here waits,
so it never freezes a game. Treat what load() returns with care: a player can edit it.
"""
import json
import sys
import time

WEB = sys.platform == "emscripten"
MOST = 200_000                    # characters in one save
WAIT = 6                          # seconds to look for older saves before playing without the cloud
MESSAGES = {
    "looking": "Looking for your saved game...",
    "browser": "Saved in this browser. Sign in to play on other computers.",
    "saving": "Saving to your account...",
    "saved": "Saved to your account",
    "offline": "Saved in this browser. Your account can't be reached right now.",
    "desktop": "Saved on this computer",
}

# Keeps saves in the browser, and copies them to the player's account through
# site-assets/game-saves.js. Games never see the player's login.
# A save is {text, base, dirty, at}: base is the account's version it came from,
# and dirty means the account does not have it yet. Empty text means deleted.
_WEB_CODE = """
window.copperSaves = window.copperSaves || {
    create(game, options = {}) {
        const storage = options.storage || window.localStorage, now = options.now || Date.now;
        const pause = options.pause === undefined ? 4000 : options.pause;
        const loadCloud = options.loadCloud || (async () =>
            (await import(new URL("../../../site-assets/game-saves.js", document.baseURI).href)).cloud);
        const memory = new Map(), busy = new Set(), timers = new Set();
        let cloud = null, owner = "guest";
        const best = (text) => { try { const n = JSON.parse(text).best; return typeof n === "number" ? n : null; } catch { return null; } };
        const saves = {
            state: "looking",
            key(slot, who = owner) { return `copper-cloud:save:${who}:${game}:${slot}`; },
            read(key) {
                if (memory.has(key)) return memory.get(key);
                try {
                    const save = JSON.parse(storage.getItem(key));
                    return save && typeof save.text === "string" ? save : null;
                } catch { return null; }
            },
            write(key, save) {
                memory.set(key, save);
                try { storage.setItem(key, JSON.stringify(save)); return true; } catch { return false; }
            },
            slots(who) {
                const start = this.key("", who), found = new Set();
                for (let i = 0; i < storage.length; i += 1) {
                    const key = storage.key(i);
                    if (key.startsWith(start) && !key.endsWith(":other")) found.add(key.slice(start.length));
                }
                return [...found];
            },
            load(slot) { const save = this.read(this.key(slot)); return save ? save.text : ""; },
            save(slot, text) {
                const old = this.read(this.key(slot));
                const kept = this.write(this.key(slot), { text, base: old ? old.base : null, dirty: true, at: now() });
                if (cloud) this.later(slot, busy.has(slot) ? pause : Math.min(pause, 1000));
                return kept;
            },
            later(slot, wait) {
                if (timers.has(slot)) return;
                timers.add(slot);
                setTimeout(() => { timers.delete(slot); this.push(slot); }, wait);
            },
            async push(slot) {
                if (busy.has(slot)) return this.later(slot, pause);
                const key = this.key(slot), save = this.read(key);
                if (!cloud || !save || !save.dirty) return;
                busy.add(slot);
                this.state = "saving";
                try {
                    let base = await cloud.put(owner, game, slot, save.text, save.base);
                    if (base === null) {                   // another computer saved too: keep both, and go on with this one
                        const theirs = (await cloud.list(owner, game)).find((row) => row.slot === slot);
                        if (theirs && best(theirs.text) !== null && best(theirs.text) > (best(save.text) ?? -Infinity)) {
                            save.text = theirs.text;
                        } else if (theirs) this.write(key + ":other", { text: theirs.text, base: null, dirty: false, at: now() });
                        base = await cloud.put(owner, game, slot, save.text, theirs ? theirs.at : null);
                        if (base === null) throw new Error("conflict");
                    }
                    const newest = this.read(key);         // the game may have saved again meanwhile
                    const same = newest.at === save.at;
                    this.write(key, { ...newest, text: same ? save.text : newest.text, base: base || null, dirty: !same });
                    this.state = "saved";
                    if (!same) this.later(slot, pause);
                } catch {
                    this.state = "offline";                // it stays dirty, so it is tried again later
                    this.later(slot, Math.max(pause, 1) * 5);
                } finally { busy.delete(slot); }
            },
            async start() {
                try {
                    cloud = await loadCloud();
                    owner = (cloud && await cloud.user()) || "guest";
                    if (owner === "guest") { cloud = null; this.state = "browser"; return; }
                } catch { cloud = null; this.state = "browser"; return; }
                let rows;
                try { rows = await cloud.list(owner, game); } catch { this.state = "offline"; return; }
                const theirs = new Map(rows.map((row) => [row.slot, row]));
                for (const slot of this.slots("guest")) {  // playing before signing in: bring it along, unless there is one already
                    const mine = this.read(this.key(slot, "guest"));
                    if (mine && mine.text && !theirs.has(slot) && !this.read(this.key(slot)))
                        this.write(this.key(slot), { ...mine, base: null, dirty: true });
                }
                for (const slot of new Set([...theirs.keys(), ...this.slots(owner)])) {
                    const key = this.key(slot), mine = this.read(key), row = theirs.get(slot);
                    const cloudSave = row ? { text: row.text, base: row.at, dirty: false, at: Date.parse(row.at) } : null;
                    if (!mine) this.write(key, cloudSave);
                    else if (!mine.dirty) {
                        if (!cloudSave && mine.text) this.write(key + ":other", mine);         // deleted on another computer
                        this.write(key, cloudSave || { text: "", base: null, dirty: false, at: now() });
                    } else if (cloudSave && cloudSave.base !== mine.base) {                    // both changed: go on with the newest, keep both
                        const scores = best(mine.text) !== null && best(cloudSave.text) !== null;
                        const useMine = scores ? best(mine.text) > best(cloudSave.text) : mine.at > cloudSave.at;
                        if (!scores) this.write(key + ":other", useMine ? cloudSave : mine);
                        this.write(key, useMine ? { ...mine, base: cloudSave.base } : cloudSave);
                        if (useMine) this.later(slot, 0);
                    } else this.later(slot, 0);
                }
                this.state = "saved";
            },
        };
        return saves;
    },
};
"""


class _WebStore:
    def __init__(self, game):
        import platform
        platform.window.eval(_WEB_CODE)
        self.js = platform.window.copperSaves.create(game)
        self.js.start()
        self.state = "looking"

    def look(self):
        self.state = str(self.js.state)
        return self.state

    def load(self, slot):
        return str(self.js.load(slot) or "")

    def save(self, slot, text):
        return bool(self.js.save(slot, text))


class _DesktopStore:
    """One file in a "saves" folder next to the game."""

    def __init__(self, game):
        from pathlib import Path
        self.path = Path(sys.argv[0]).resolve().parent / "saves" / f"{game}.json"
        try:
            self.slots = {str(k): str(v) for k, v in json.loads(self.path.read_text(encoding="utf-8")).items()}
        except (OSError, ValueError, AttributeError):
            self.slots = {}

    def look(self):
        return "desktop"

    def load(self, slot):
        return self.slots.get(slot, "")

    def save(self, slot, text):
        self.slots[slot] = text
        try:
            self.path.parent.mkdir(exist_ok=True)
            new = self.path.with_suffix(".tmp")
            new.write_text(json.dumps(self.slots), encoding="utf-8")
            new.replace(self.path)
            return True
        except OSError:
            return False


class Saves:
    """All saves of one game. A slot is the name of one save, such as "campaign": small letters, digits and dashes."""

    def __init__(self, game):
        self.game, self._full, self._late = game, False, time.monotonic() + WAIT
        self._store = (_WebStore if WEB else _DesktopStore)(game)

    @property
    def ready(self):
        """True once load() gives the player's newest save. Never takes longer than a few seconds."""
        return self._store.look() != "looking" or time.monotonic() > self._late

    @property
    def message(self):
        """Where the game is being saved, in words you can show the player."""
        if self._full:
            return "This browser can't keep your save. It will be gone when you close the game."
        return MESSAGES.get(self._store.look(), "")

    @staticmethod
    def _check(slot):
        if not slot or len(slot) > 40 or set(slot) - set("abcdefghijklmnopqrstuvwxyz0123456789-"):
            raise ValueError(f"Not a good name for a save: {slot!r}")
        return slot

    def load(self, slot="main"):
        """The saved data, or None."""
        text = self._store.load(self._check(slot))
        try:
            return json.loads(text) if text else None
        except (ValueError, RecursionError):
            return None

    def save(self, slot, data):
        """Save data that json can store. Replaces what was there. Returns False if it could not be kept."""
        text = json.dumps(data, separators=(",", ":"))
        if len(text) > MOST:
            raise ValueError(f"A save can be at most {MOST} characters, and this one has {len(text)}")
        self._full = not self._store.save(self._check(slot), text)
        return not self._full

    def delete(self, slot="main"):
        self._store.save(self._check(slot), "")

    def high_score(self, score=None, slot="high-score"):
        """Give it the score after a game: it keeps the highest ever, and returns it."""
        old = self.load(slot)
        best = old.get("best") if isinstance(old, dict) else None
        if isinstance(best, bool) or not isinstance(best, (int, float)):
            best = None
        if score is not None and (best is None or score > best):
            best = score
            self.save(slot, {"best": best})
        return 0 if best is None else best
