const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");

// The browser half of games/shared/copper_save.py, with a pretend browser and a pretend account.
const python = fs.readFileSync(path.resolve(__dirname, "../games/shared/copper_save.py"), "utf8");
const code = python.match(/_WEB_CODE = """\n([\s\S]*?)"""/)[1];
const window = {};
new Function("window", "document", code)(window, {});

class Storage {
  constructor() { this.map = new Map(); }
  get length() { return this.map.size; }
  key(i) { return [...this.map.keys()][i]; }
  getItem(key) { return this.map.get(key) ?? null; }
  setItem(key, value) { if (this.full) throw new Error("full"); this.map.set(key, value); }
}

class Account {
  constructor() { this.rows = new Map(); this.time = 1000; this.owner = "ann"; this.puts = 0; }
  async user() { return this.owner; }
  async list() { if (this.down) throw new Error("down"); return [...this.rows].map(([slot, row]) => ({ slot, ...row })); }
  async put(owner, game, slot, text, base) {
    if (this.down) throw new Error("down");
    this.puts += 1;
    const old = this.rows.get(slot);
    if (!text && !base) return "";
    if ((old ? old.at : null) !== base) return null;
    if (!text) { this.rows.delete(slot); return ""; }
    const at = new Date(this.time += 1000).toISOString();
    this.rows.set(slot, { text, at });
    return at;
  }
}

const rest = (ms = 25) => new Promise((resolve) => setTimeout(resolve, ms));
let clock = 0;
async function open(storage, account) {
  const saves = window.copperSaves.create("game", { storage, pause: 1, now: () => clock += 1, loadCloud: async () => account });
  await saves.start();
  await rest();
  return saves;
}

test("without an account, saves stay in the browser", async () => {
  const storage = new Storage();
  const saves = await open(storage, null);
  assert.equal(saves.save("main", "[1]"), true);
  await rest();
  assert.equal(saves.state, "browser");
  assert.equal((await open(storage, null)).load("main"), "[1]");
});

test("a save reaches the account and another computer", async () => {
  const account = new Account();
  const first = await open(new Storage(), account);
  first.save("main", "[1]"); first.save("main", "[2]"); first.save("main", "[3]");
  await rest();
  assert.equal(account.rows.get("main").text, "[3]");
  assert.equal(account.puts, 1, "quick saves go out together");
  assert.equal(first.state, "saved");
  assert.equal((await open(new Storage(), account)).load("main"), "[3]");
});

test("signing in brings along the save from before, but never replaces one", async () => {
  const account = new Account(), storage = new Storage();
  (await open(storage, null)).save("main", '["guest"]');
  await open(storage, account);
  assert.equal(account.rows.get("main").text, '["guest"]');
  const other = new Storage();
  (await open(other, null)).save("main", '["other"]');
  assert.equal((await open(other, account)).load("main"), '["guest"]');
});

test("two accounts on one computer stay apart", async () => {
  const storage = new Storage(), ann = new Account(), bob = new Account();
  bob.owner = "bob";
  (await open(storage, ann)).save("main", '["ann"]');
  await rest();
  assert.equal((await open(storage, bob)).load("main"), "");
});

test("offline saves are kept and sent later", async () => {
  const account = new Account(), storage = new Storage();
  const saves = await open(storage, account);
  account.down = true;
  saves.save("main", "[5]");
  await rest();
  assert.equal(saves.state, "offline");
  assert.equal(saves.load("main"), "[5]");
  account.down = false;
  await rest(60);
  assert.equal(account.rows.get("main").text, "[5]");
});

test("when both sides changed, the newest is used and the other is kept", async () => {
  const account = new Account(), storage = new Storage();
  const saves = await open(storage, account);
  saves.save("main", '["old"]');
  await rest();
  const elsewhere = await open(new Storage(), account);
  elsewhere.save("main", '["theirs"]');
  await rest();
  saves.save("main", '["mine"]');
  await rest(60);
  assert.equal(account.rows.get("main").text, '["mine"]');
  assert.match(storage.getItem(saves.key("main") + ":other"), /theirs/);
});

test("the highest score always wins", async () => {
  const account = new Account(), storage = new Storage();
  const saves = await open(storage, account);
  await rest();
  (await open(new Storage(), account)).save("high-score", '{"best":90}');
  await rest();
  saves.save("high-score", '{"best":40}');
  await rest(60);
  assert.equal(account.rows.get("high-score").text, '{"best":90}');
  assert.equal(saves.load("high-score"), '{"best":90}');
});

test("deleting reaches the account, and a full or damaged browser does not crash", async () => {
  const account = new Account(), storage = new Storage();
  const saves = await open(storage, account);
  saves.save("main", "[1]");
  await rest();
  saves.save("main", "");
  await rest();
  assert.equal(account.rows.size, 0);
  storage.full = true;
  assert.equal(saves.save("main", "[2]"), false);
  assert.equal(saves.load("main"), "[2]");
  const broken = new Storage();
  broken.setItem("copper-cloud:save:guest:game:main", "{nonsense");
  assert.equal((await open(broken, null)).load("main"), "");
});
