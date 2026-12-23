// Checks a running relay. Start one with `npx wrangler dev`, then: node test_relay.mjs [address]
const BASE = process.argv[2] || "ws://127.0.0.1:8787";
const SITE = "https://copper-cloud.pages.dev";
let failed = 0;
const ok = (good, name) => { if (!good) failed += 1; console.log(good ? "ok  " : "FAIL", name); };
const nap = (ms) => new Promise((done) => setTimeout(done, ms));

function open(path, origin = SITE) {
  const ws = new WebSocket(BASE + path, { headers: { Origin: origin } });
  const p = { ws, got: [], closed: false, send: (text) => ws.send(text), leave: () => ws.close() };
  ws.onmessage = (event) => p.got.push(event.data);
  ws.onclose = () => { p.closed = true; };
  ws.onerror = () => {};
  p.until = async (test, ms = 5000) => {
    for (const end = Date.now() + ms; Date.now() < end; await nap(5)) {
      const hit = p.got.find((text) => { try { return test(text[0] === "J" ? JSON.parse(text.slice(1)) : text); } catch { return false; } });
      if (hit !== undefined) return hit[0] === "J" ? JSON.parse(hit.slice(1)) : hit;
    }
    return null;
  };
  p.news = (type, ms) => p.until((m) => m.type === type, ms);
  return p;
}
const create = (max = 2, game = "pong", version = "1.1.0") => open(`/create?game=${game}&version=${version}&max=${max}`);
const join = (code, game = "pong", version = "1.1.0") => open(`/join?code=${code}&game=${game}&version=${version}`);
const refused = async (p) => (await p.news("error", 10000))?.reason || `no answer (${p.got.join(" ") || "nothing"}, closed: ${p.closed})`;

const host = create(3);
const hello = await host.news("welcome", 40000);
ok(hello?.you === 1 && /^[BCDFGHJKMNPQRTVWXZ]{4}$/.test(hello.code) && hello.max === 3, "a new room gives the host a four-letter code");
const [guest, wrongGame, wrongVersion, unknown] = [join(hello.code.toLowerCase()), join(hello.code, "chess"), join(hello.code, "pong", "1.0.0"), join("ZZZZ")];
ok((await guest.news("welcome"))?.you === 2, "a guest joins with the code, in small letters too");
ok(await refused(wrongGame) === "other_game", "another game is refused");
ok(await refused(wrongVersion) === "other_version", "another version is refused");
ok(await refused(unknown) === "no_room", "an unknown code is refused");
const third = join(hello.code); ok((await third.news("welcome"))?.you === 3, "a third player fits when the game allows three");
const list = await host.until((m) => m.type === "players" && m.players.length === 3);
ok(new Set(list?.players.map((p) => p.name)).size === 3, "everyone gets a different preset name");
const answer = await refused(join(hello.code)); ok(answer === "full", `a full room is refused: ${answer}`);

guest.send('D{"up":true}'); third.send("D3"); host.send('D{"ball":[1,2]}');
ok(await host.until((m) => m === 'D2{"up":true}') && await host.until((m) => m === "D33"), "guests' data reaches the host, marked with who sent it");
ok(await guest.until((m) => m === 'D1{"ball":[1,2]}') && await third.until((m) => m === 'D1{"ball":[1,2]}'), "the host's data reaches every guest");
ok(!third.got.some((m) => m.includes('"up"')), "guests do not receive each other's data");
guest.send("S"); await nap(200); ok(!guest.got.some((m) => m.includes('"start"')), "a guest cannot start the match");
host.send("S"); ok(await guest.news("start") && await host.news("start"), "the host starts the match");
third.leave(); ok(await host.until((m) => m.type === "players" && m.players.length === 2 && host.got.at(-1).includes("players")), "the host hears that a guest left");
ok(await refused(join(hello.code)) === "started", "nobody joins a match that has started");
guest.send("P"); ok(await guest.until((m) => m === "P"), "the relay answers a ping");

const times = []; for (let i = 0; i < 30; i += 1) { const t = performance.now(); guest.send(`Dt${i}`); await host.until((m) => m === `D2t${i}`); times.push(performance.now() - t); }
console.log("     one message takes", times.sort((a, b) => a - b)[15].toFixed(1), "ms (middle),", times.at(-2).toFixed(1), "ms (slow)");
for (let i = 0; i < 100; i += 1) host.send(`D${i}`);
await guest.until((m) => m === "D199"); ok(guest.got.filter((m) => /^D1\d+$/.test(m)).length === 100, "a short burst arrives complete and in order");
host.leave(); ok((await guest.news("closed"))?.reason === "host_left", "guests are told when the host leaves");
await nap(300); ok(await refused(join(hello.code)) === "no_room", "the room is gone afterwards");

const flooded = create(); const floodedHello = await flooded.news("welcome"); const flooder = join(floodedHello.code); await flooder.news("welcome");
for (let i = 0; i < 300; i += 1) flooder.send("Dx");
ok(await refused(flooder) === "too_fast", "too many messages close that connection");
ok(!flooded.closed, "and leave the host connected");
const big = join(floodedHello.code); await big.news("welcome"); big.send("D" + "x".repeat(3000));
ok(await refused(big) === "too_big", "an oversized message closes that connection");
flooded.leave();

const stranger = open("/create?game=pong&version=1.1.0", "https://example.com"); await nap(800);
ok(stranger.got.length === 0 && stranger.closed, "other websites are refused");
const local = open("/create?game=pong&version=1.1.0", "http://localhost:9000"); ok(await local.news("welcome"), "local development is allowed"); local.leave();
// Cloudflare counts visitors loosely, so the limit can start late: keep guessing for a while.
let stopped = 0, guesses = 0;
while (!stopped && guesses < 100) {
  const answers = await Promise.all(Array.from({ length: 25 }, () => refused(join("ZZZZ"))));
  guesses += answers.length; stopped = answers.filter((reason) => reason === "too_many_tries").length;
}
ok(stopped > 0, `guessing codes quickly is slowed down (${stopped} of the last 25 refused, after ${guesses} guesses)`);
console.log(failed ? `${failed} failed` : "all passed"); process.exit(failed ? 1 : 0);
