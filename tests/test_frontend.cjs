// Run with: node tests/test_frontend.cjs
// Uses a small DOM harness so registry interactions can be checked without dependencies.
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const test = require("node:test");
const { pathToFileURL } = require("node:url");
const vm = require("node:vm");

const source = fs.readFileSync(path.join(__dirname, "../site-assets/site.js"), "utf8");
const studioPage = fs.readFileSync(path.join(__dirname, "../create.html"), "utf8");
const studioProjects = fs.readFileSync(path.join(__dirname, "../site-assets/studio-projects.js"), "utf8");
const studioHost = fs.readFileSync(path.join(__dirname, "../experiments/browser-pygame-studio/studio.js"), "utf8");
const studioSandbox = fs.readFileSync(path.join(__dirname, "../experiments/browser-pygame-studio/sandbox.html"), "utf8");
const authUi = fs.readFileSync(path.join(__dirname, "../site-assets/auth-ui.js"), "utf8");
const authApi = fs.readFileSync(path.join(__dirname, "../site-assets/auth.js"), "utf8");
const submissionPage = fs.readFileSync(path.join(__dirname, "../my-games.html"), "utf8");
const submissionUi = fs.readFileSync(path.join(__dirname, "../site-assets/submission-ui.js"), "utf8");
const submissionApi = fs.readFileSync(path.join(__dirname, "../site-assets/submissions.js"), "utf8");
const submissionMigration = fs.readFileSync(path.join(__dirname, "../supabase/migrations/20261126000000_submission_source_images.sql"), "utf8");
const lifecycleMigration = fs.readFileSync(path.join(__dirname, "../supabase/migrations/20261209000000_review_permissions_lifecycle.sql"), "utf8");
const reviewerUi = fs.readFileSync(path.join(__dirname, "../site-assets/review-submissions.js"), "utf8");
const projectStore = fs.readFileSync(path.join(__dirname, "../site-assets/project-store.js"), "utf8");
const games = [
  { id: "dino", title: "Dino Runner", category: "Arcade", description: "Jump over cacti", creator: "Cloud", controls: ["Space: jump"], aspect_ratio: [800, 400], featured: true, thumbnail: "./dino.svg", thumbnail_alt: "A dinosaur", page_url: "./play.html?game=dino", url: "./games/live_games/dino/" },
  { id: "battle", title: "Battle Royale", category: "Action", description: "Survive the storm", creator: "Cloud", controls: ["WASD: move"], aspect_ratio: [900, 600], featured: false, thumbnail: "./battle.svg", thumbnail_alt: "An arena", page_url: "./play.html?game=battle", url: "./games/live_games/battle/" },
];

class FakeElement {
  constructor(tag = "div") {
    this.tagName = tag.toUpperCase();
    this.children = [];
    this.attributes = {};
    this.listeners = {};
    this.style = {};
    this.hidden = false;
    this.value = "";
    this.textContent = "";
    const classes = new Set();
    this.classList = {
      add: (name) => classes.add(name),
      toggle: (name, force) => force ? classes.add(name) : classes.delete(name),
      contains: (name) => classes.has(name),
    };
  }
  append(...children) { this.children.push(...children); }
  replaceChildren(...children) { this.children = children; }
  setAttribute(name, value) { this.attributes[name] = value; }
  getAttribute(name) { return this.attributes[name] ?? null; }
  addEventListener(type, callback) { (this.listeners[type] ??= []).push(callback); }
  dispatch(type, details = {}) { for (const callback of this.listeners[type] ?? []) callback({ target: this, ...details }); }
  focus() { this.focused = true; }
}

async function setup(page, options = {}) {
  const nodes = new Map();
  const node = (selector) => {
    if (!nodes.has(selector)) nodes.set(selector, new FakeElement());
    return nodes.get(selector);
  };
  const document = {
    documentElement: new FakeElement("html"),
    body: { dataset: { page } },
    title: "",
    fullscreenEnabled: true,
    querySelector: node,
    createElement: (tag) => new FakeElement(tag),
    addEventListener: (...args) => node("document").addEventListener(...args),
  };
  node(".menu-toggle").setAttribute("aria-expanded", "false");
  const frame = node("#game-frame");
  frame.requestFullscreen = async () => { document.fullscreenElement = frame; };
  const errors = [];
  const historyCalls = [];
  const context = {
    document,
    window: {
      location: {
        href: `https://copper.example/${page}.html${options.search ?? ""}${options.hash ?? ""}`,
        pathname: `/${page}.html`,
        search: options.search ?? "",
        hash: options.hash ?? "",
      },
      addEventListener: (...args) => node("window").addEventListener(...args),
      scrollTo: () => {},
    },
    history: {
      replaceState: (_state, _title, url) => historyCalls.push(String(url)),
    },
    URL,
    URLSearchParams,
    console: { error: (...args) => errors.push(args) },
    fetch: async (url, fetchOptions) => {
      assert.equal(url, "./games.json");
      assert.equal(fetchOptions.cache, "no-cache");
      if (options.fail) return { ok: false, status: 503 };
      return { ok: true, json: async () => options.games ?? games };
    },
  };
  vm.runInNewContext(source, context);
  await new Promise(setImmediate);
  return { node, document, errors, historyCalls };
}

test("homepage shows featured entries and a discovery selection from the registry", async () => {
  const { node } = await setup("home");
  const featured = node("#featured-grid").children;
  const discovered = node("#discover-grid").children;
  assert.equal(featured.length, 1);
  assert.equal(featured[0].children[0].href, "./play.html?game=dino");
  const footer = featured[0].children[1].children.find((child) => child.className === "game-card-footer");
  assert.equal(footer.children[0].href, "./play.html?game=dino");
  assert.equal(footer.children[1].textContent, "Created by Cloud");
  assert.equal(discovered.length, 1);
  assert.equal(discovered[0].children[0].href, "./play.html?game=battle");
  assert.equal(node("#featured-status").hidden, true);
  const cover = featured[0].children[0].children[0];
  cover.dispatch("error");
  assert.equal(cover.src, "./site-assets/game-placeholder.svg");
  assert.equal(cover.alt, "");
});

test("library searches, combines category filters, and explains empty results", async () => {
  const { node } = await setup("games");
  assert.equal(node("#library-count").textContent, "2 games");
  assert.deepEqual(node("#game-category").children.map((option) => option.value), ["Action", "Arcade"]);
  node("#game-search").value = "STORM";
  node("#game-search").dispatch("input");
  assert.equal(node("#library-count").textContent, "1 game");
  assert.equal(node("#library-grid").children[0].children[0].href, "./play.html?game=battle");
  node("#game-category").value = "Arcade";
  node("#game-category").dispatch("change");
  assert.equal(node("#library-count").textContent, "0 games");
  assert.equal(node("#library-message").hidden, false);
  assert.match(node("#library-message").textContent, /No games match/);
  node("#game-search").value = "";
  node("#game-search").dispatch("input");
  assert.equal(node("#library-grid").children[0].children[0].href, "./play.html?game=dino");
});

test("player uses registry metadata, reloads its frame, and requests fullscreen", async () => {
  const { node, document } = await setup("play", { search: "?game=battle" });
  const frame = node("#game-frame");
  assert.equal(node("#play-title").textContent, "Battle Royale");
  assert.equal(node("#play-creator").textContent, "Cloud");
  assert.equal(node("#play-creator-line").hidden, false);
  assert.equal(node("#play-controls").children[0].textContent, "WASD: move");
  assert.equal(frame.src, "./games/live_games/battle/");
  assert.equal(frame.style.aspectRatio, "900 / 600");
  assert.equal(node("#recommendations").children[0].children[0].href, "./play.html?game=dino");
  frame.src = "changed";
  node("#restart-game").dispatch("click");
  assert.equal(frame.src, "./games/live_games/battle/");
  assert.match(node("#game-action-status").textContent, /restarted/i);
  node("#fullscreen-game").dispatch("click");
  await new Promise(setImmediate);
  assert.equal(document.fullscreenElement, frame);
  assert.equal(frame.focused, true);
});

test("unknown games and registry failures produce useful states", async () => {
  const missing = await setup("play", { search: "?game=missing" });
  assert.match(missing.node("#play-status").textContent, /couldn't find/);
  const failed = await setup("games", { fail: true });
  assert.equal(failed.node("#library-count").textContent, "Games unavailable");
  assert.match(failed.node("#library-message").textContent, /could not be loaded/);
  assert.equal(failed.errors.length, 1);
});

test("empty creator labels are omitted from cards and player pages", async () => {
  const gamesWithoutCreators = games.map((game) => ({ ...game, creator: " " }));
  const library = await setup("games", { games: gamesWithoutCreators });
  const footer = library.node("#library-grid").children[0].children[1].children.find((child) => child.className === "game-card-footer");
  assert.equal(footer.children.length, 1);
  const player = await setup("play", { search: "?game=dino", games: gamesWithoutCreators });
  assert.equal(player.node("#play-creator-line").hidden, true);
});

test("leave-page protection stays in the editor and only applies to unsaved edits", () => {
  const publishedPlayer = fs.readFileSync(path.join(__dirname, "../play.html"), "utf8");
  assert.doesNotMatch(publishedPlayer, /studio-projects\.js|beforeunload/);
  assert.doesNotMatch(source, /beforeunload/);
  assert.match(studioProjects, /addEventListener\("beforeunload",\s*\(event\)\s*=>\s*\{\s*if \(edited\)/);
  assert.match(studioProjects, /edited = false;/);
});

test("compact navigation exposes and closes its menu", async () => {
  const { node } = await setup("about");
  const toggle = node(".menu-toggle");
  toggle.dispatch("click");
  assert.equal(toggle.getAttribute("aria-expanded"), "true");
  assert.equal(node("#site-nav").classList.contains("is-open"), true);
  node("document").dispatch("keydown", { key: "Escape" });
  assert.equal(toggle.getAttribute("aria-expanded"), "false");
  assert.equal(toggle.focused, true);
});

test("Game Studio is discoverable and exposes saved project controls", () => {
  for (const filename of ["index.html", "games.html", "play.html", "create.html", "about.html", "game-studio.html", "my-games.html"]) {
    const page = fs.readFileSync(path.join(__dirname, `../${filename}`), "utf8");
    assert.match(page, /href="\.\/create\.html(?:#studio)?"/);
  }
  assert.match(fs.readFileSync(path.join(__dirname, "../games.html"), "utf8"), /href="\.\/create\.html#studio"/);
  assert.match(studioPage, /id="tab-guide"/);
  assert.match(studioPage, /id="tab-studio"/);
  assert.match(studioPage, /id="panel-guide"/);
  assert.match(studioPage, /id="panel-studio"/);
  assert.match(studioPage, /id="code"/);
  assert.match(studioPage, /id="save-project"/);
  assert.match(studioPage, /id="import-file"/);
  assert.match(studioPage, /id="export-source"/);
  assert.match(studioPage, /id="run"/);
  assert.match(studioPage, /id="stop"/);
  assert.match(studioPage, /id="restart"/);
  assert.match(studioPage, /data-studio-mode="editor"/);
  assert.match(studioPage, /id="load-project-trigger"/);
  assert.match(studioPage, /id="load-project-dialog"/);
  assert.match(studioPage, /id="load-new-game"/);
  assert.match(studioPage, /href="\.\/my-games\.html"/);
  assert.doesNotMatch(studioPage, /readonly|contenteditable/i);
});

test("create workshop tabs switch seamlessly and honor deep links", async () => {
  const defaultView = await setup("create");
  assert.equal(defaultView.node("#panel-guide").hidden, false);
  assert.equal(defaultView.node("#panel-studio").hidden, true);
  assert.equal(defaultView.node("#tab-guide").getAttribute("aria-selected"), "true");
  assert.equal(defaultView.node("#tab-studio").getAttribute("aria-selected"), "false");

  defaultView.node("#tab-studio").dispatch("click");
  assert.equal(defaultView.node("#panel-guide").hidden, true);
  assert.equal(defaultView.node("#panel-studio").hidden, false);
  assert.equal(defaultView.historyCalls.at(-1), "/create.html#studio");

  defaultView.node("#tab-studio").dispatch("keydown", { key: "ArrowLeft", preventDefault() {} });
  assert.equal(defaultView.node("#panel-guide").hidden, false);
  assert.equal(defaultView.node("#panel-studio").hidden, true);
  assert.equal(defaultView.historyCalls.at(-1), "/create.html");

  for (const opts of [{ hash: "#studio" }, { search: "?project=abc" }, { search: "?edit=1" }]) {
    const deep = await setup("create", opts);
    assert.equal(deep.node("#panel-guide").hidden, true);
    assert.equal(deep.node("#panel-studio").hidden, false);
    assert.equal(deep.node("#tab-studio").getAttribute("aria-selected"), "true");
  }
});

test("shared auth navigation is initialized on every site page and uses profiles for usernames", () => {
  for (const filename of ["index.html", "games.html", "play.html", "create.html", "local-setup.html", "about.html", "game-studio.html", "my-games.html", "review-submissions.html", "auth.html", "account.html", "forgot-password.html", "reset-password.html"]) {
    const page = fs.readFileSync(path.join(__dirname, `../${filename}`), "utf8");
    assert.match(page, /id="auth-nav"/);
    assert.match(page, /site-assets\/auth-ui\.js/);
    assert.match(page, /site-assets\/vendor\/supabase-js-/);
  }
  assert.match(authUi, /auth\.getSession\(\)/);
  assert.match(authUi, /auth\.onAuthStateChange\(/);
  assert.match(authUi, /data-logout/);
  assert.match(authUi, /auth\.getProfile\(profileId\(session\)\)/);
  assert.match(authApi, /from\("profiles"\)\.select\("id, username, role, created_at"\)/);
  assert.match(authUi, /Log In/);
  assert.match(authUi, /Sign Up/);
  assert.match(authUi, /Account[\s\S]*My Games/);
  assert.match(authUi, /Log Out/);
  assert.match(authUi, /\["admin", "super_admin"\]\.includes\(data\.role\)/);
  assert.match(authUi, /renderVersion/);
  assert.match(authUi, /review-submissions\.html/);
});

test("auth navigation is not connected to Game Studio worker or iframe messaging", () => {
  assert.doesNotMatch(studioHost, /supabase|access_token|refresh_token/i);
  assert.doesNotMatch(studioSandbox, /supabase|access_token|refresh_token/i);
  assert.doesNotMatch(authUi, /postMessage|contentWindow/);
});

test("editable projects run only through the opaque-origin sandbox protocol", () => {
  assert.match(studioHost, /type: "start", code: session\.source/);
  assert.match(studioHost, /frame\.setAttribute\("sandbox", "allow-scripts"\)/);
  assert.doesNotMatch(studioHost, /"allow-same-origin"/);
  assert.match(studioSandbox, /event\.source !== parent/);
  assert.match(studioSandbox, /message\.type === "start" && !PUBLIC_DEMO_BUNDLE/);
  assert.match(studioPage, /site-assets\/studio-projects\.js/);
  assert.match(studioProjects, /Unsaved changes · save game to keep them/);
  assert.doesNotMatch(studioProjects, /projects\.updateProject\(activeProject\.id, source/);
  assert.match(studioHost, /runtimePromise/);
});

test("submission frontend uses the existing authenticated RPCs and preserves the user-scoped list", () => {
  for (const marker of ['id="submission-project"', 'id="submission-title"', 'id="submission-description"', 'id="submission-controls"', 'id="submissions-grid"']) {
    assert.ok(submissionPage.includes(marker), `submission page includes ${marker}`);
  }
  assert.match(submissionApi, /client\.rpc\(existing \? "resubmit_game" : "submit_game"/);
  assert.match(submissionApi, /p_project_id: projectId/);
  assert.match(submissionApi, /p_submission_id: existing\.id/);
  assert.match(submissionApi, /\.eq\("user_id", userId\)/);
  assert.match(submissionApi, /client\.rpc\("get_submission_feedback"/);
  assert.match(submissionUi, /writeSubmissionDraft\(currentDraftId/);
  assert.match(submissionUi, /draftId\(ownerId\)/);
  assert.match(submissionUi, /auth\.safeReturnUrl|auth\.getSession\(\)/);
  assert.match(submissionUi, /changes_requested:[\s\S]*approved:[\s\S]*rejected:/);
  assert.match(submissionPage, /id="submission-cover-preview"/);
  assert.match(submissionUi, /savedProject\.cover instanceof Blob/);
  assert.doesNotMatch(submissionPage, /id="submission-cover"/);
  assert.doesNotMatch(submissionUi, /Edit Submission|editSubmission=/);
  assert.doesNotMatch(submissionApi, /client\.rpc\("edit_submission"/);
  assert.match(projectStore, /MAX_SOURCE_BYTES = 5 \* 1024 \* 1024/);
  assert.match(projectStore, /createObjectStore\(DRAFTS_STORE/);
  assert.match(reviewerUi, /p_decision: decision/);
  assert.match(reviewerUi, /textContent = "Reject game"/);
  assert.match(reviewerUi, /p_recommendation: recommendation/);
  assert.match(reviewerUi, /textContent = "Reject game"/);
  assert.match(reviewerUi, /p_decision: decision/);
  assert.match(submissionApi, /MAX_SOURCE_BYTES = 5 \* 1024 \* 1024/);
  assert.match(submissionApi, /MAX_COVER_BYTES = 3 \* 1024 \* 1024/);
  assert.match(submissionPage, /The cover image saved with this game will carry over to the submission/);
  assert.match(submissionUi, /legacy submission with no linked saved game/i);
  assert.match(submissionMigration, /ADD COLUMN source_project_id uuid/);
  assert.match(submissionMigration, /CREATE OR REPLACE FUNCTION public\.resubmit_game/);
  assert.match(submissionMigration, /FOR UPDATE/);
  assert.match(submissionMigration, /p_expected_updated_at/);
  assert.match(submissionMigration, /'resubmitted'::text/);
  assert.match(submissionMigration, /event_type\s*,\s*details/);
  assert.match(submissionMigration, /GREATEST\(clock_timestamp\(\), OLD\.updated_at \+ interval '1 microsecond'\)/);
  assert.match(submissionMigration, /INSERT INTO public\.submission_events\(submission_id,actor_id,event_type,details\)\s*VALUES \(p_submission_id,v_user_id,'resubmitted'/);
  assert.doesNotMatch(submissionMigration, /SET status = 'under_review'/);
  assert.match(submissionApi, /\.eq\("user_id", userId\)\.eq\("source_project_id", projectId\)/);
  assert.equal((submissionUi.match(/\.eq\("user_id", userId\)\.eq\("source_project_id"/g) || []).length, 1, "form opening and project selection share one user-scoped status lookup");
  assert.match(submissionUi, /\.eq\("user_id", session\.user\.id\)\.eq\("source_project_id"/);
  assert.doesNotMatch(submissionUi.replace(/\.eq\("user_id", userId\)\.eq\("source_project_id"/g, "").replace(/\.eq\("user_id", session\.user\.id\)\.eq\("source_project_id"/g, ""), /\.eq\("source_project_id"/);
  assert.match(submissionApi, /await coverIsReferenced\(client, userId, projectId, path\) === false/);
  assert.match(submissionUi, /friendlyLookupError\(error\), true/);
  assert.match(submissionMigration, /status = ANY \(ARRAY\['submitted'::text, 'changes_requested'::text, 'approved'::text, 'rejected'::text\]\)/);
});

test("submission errors map to accurate plain messages and keep a generic fallback", async () => {
  Object.defineProperty(globalThis, "navigator", { value: { onLine: true }, configurable: true });
  const submissionsUrl = pathToFileURL(path.resolve(__dirname, "../site-assets/submissions.js")).href;
  const { friendlySubmissionError, friendlyLookupError } = await import(submissionsUrl);
  const text = (message) => friendlySubmissionError(new Error(message));
  // Texts below are the RAISE EXCEPTION messages in the migration (or the form's own thrown errors).
  assert.match(lifecycleMigration, /This submission cannot be resubmitted/);
  assert.match(text("This submission cannot be resubmitted"), /can't be resubmitted right now/);
  assert.match(submissionMigration, /Submission changed; refresh before resubmitting/);
  assert.match(text("Submission changed; refresh before resubmitting"), /Reload the page and try again/);
  assert.match(submissionMigration, /Cover image is unavailable or does not belong to this account/);
  assert.match(text("Cover image is unavailable or does not belong to this account"), /cover image couldn't be used/);
  assert.match(text("The cover image is unavailable or does not belong to this account"), /cover image couldn't be used/);
  assert.match(text("That saved project is no longer available. Choose it again from My Games."), /saved game is no longer available/);
  assert.match(text("Submission is not linked to this project or is unavailable"), /isn't linked to the selected saved game/);
  assert.match(text("You already have three open game submissions"), /3 games waiting for review/);
  assert.match(text("something unexpected happened"), /couldn’t submit this game right now/);
  assert.match(friendlyLookupError(new Error("lookup failed")), /check whether this game was already submitted/);
  assert.doesNotMatch(friendlyLookupError(new Error("lookup failed")), /couldn’t submit/);
});

test("submission actions are centralized and duplicate records collapse by ID", async () => {
  const submissionsUrl = pathToFileURL(path.resolve(__dirname, "../site-assets/submissions.js")).href;
  const { getSubmissionAction, uniqueSubmissionsById } = await import(submissionsUrl);
  assert.deepEqual(getSubmissionAction(null), { projectLabel: "Submit Game", formLabel: "Submit for review", disabled: false });
  assert.equal(getSubmissionAction("submitted").projectLabel, "Update / Resubmit");
  assert.equal(getSubmissionAction("changes_requested").formLabel, "Revise and Resubmit");
  assert.equal(getSubmissionAction("rejected").projectLabel, "Revise and Resubmit");
  for (const status of ["approved", "implemented"]) {
    assert.equal(getSubmissionAction(status).disabled, false);
    assert.equal(getSubmissionAction(status).projectLabel, "Update / Resubmit");
  }
  assert.equal(getSubmissionAction(null, { lookupFailed: true }).disabled, true);
  const duplicate = { id: "same-id", source_project_id: "project-1" };
  assert.deepEqual(uniqueSubmissionsById([duplicate, { ...duplicate }, { id: "other-id" }]), [duplicate, { id: "other-id" }]);
});

test("review permissions and lifecycle are enforced by RPCs and hidden from submitters", () => {
  // Super Admin change requests are official decisions; Admin recommendations stay internal.
  assert.match(reviewerUi, /rpc\("decide_submission"[\s\S]*p_decision: recommendation/);
  assert.match(reviewerUi, /rpc\("mark_submission_implemented"/);
  assert.match(reviewerUi, /rpc\("get_submission_creator_usernames"/);
  assert.doesNotMatch(reviewerUi, /from\("profiles"\)/);
  assert.doesNotMatch(reviewerUi + submissionApi, /REV-004 backend handoff/);
  assert.doesNotMatch(submissionUi, /approval_recommended|rejection_recommended/);
  assert.match(submissionUi, /implemented: "Approved"/);
  assert.match(lifecycleMigration, /p_recommendation NOT IN \('approve', 'reject'\)/);
  assert.match(lifecycleMigration, /e\.event_type IN \('changes_requested', 'approved', 'rejected'\)/);
  assert.match(lifecycleMigration, /'submitted', 'changes_requested', 'rejected', 'approved', 'implemented'/);
  assert.doesNotMatch(lifecycleMigration, /published_games|INSERT INTO public\.games/);
});

test("the submission checklist points out code that would fail in the browser", async () => {
  const { findSourceProblems } = await import(pathToFileURL(path.join(__dirname, "../site-assets/submission-checklist.js")).href);
  const good = "import asyncio\nimport pygame\nasync def main():\n    while True:\n        await asyncio.sleep(0)\nasyncio.run(main())\n";
  assert.deepEqual(findSourceProblems(good), []);
  // Comments and text do not count as code.
  assert.deepEqual(findSourceProblems(`${good}# input() and time.sleep(1)\nprint("input()")\n`), []);
  assert.match(findSourceProblems(good.replace("await asyncio.sleep(0)", "pass  # await asyncio.sleep(0)")).join(), /asyncio\.sleep/);
  assert.match(findSourceProblems(`${good}name = input("Name?")`).join(), /input\(\)/);
  assert.match(findSourceProblems(`${good}time.sleep(1)`).join(), /time\.sleep/);
  assert.match(findSourceProblems(`${good}import tkinter`).join(), /tkinter/);
  assert.deepEqual(findSourceProblems(`from OpenGL.GL import *\n${good}`), []); // 3D games can be published.
  assert.match(findSourceProblems(`${good}pygame.image.load("player.png")`).join(), /files/);
  assert.equal(findSourceProblems("").length, 3);
  for (const id of ["dino-runner", "pong", "rotor-rumble"]) {
    assert.deepEqual(findSourceProblems(fs.readFileSync(path.join(__dirname, `../games/site_games/${id}/main.py`), "utf8")), [], id);
  }
});

test("the screen size is read from the code, including constants", async () => {
  const { findScreenSize } = await import(pathToFileURL(path.join(__dirname, "../site-assets/submission-checklist.js")).href);
  assert.deepEqual(findScreenSize("pygame.display.set_mode((640, 480), OPENGL)"), [640, 480]);
  assert.deepEqual(findScreenSize("WIDTH = 800  # wide\nHEIGHT = 600\npygame.display.set_mode((WIDTH, HEIGHT))"), [800, 600]);
  assert.deepEqual(findScreenSize("W, H = 900, 500\npygame.display.set_mode([W, H])"), [900, 500]);
  assert.deepEqual(findScreenSize("SIZE = (320, 200)\npygame.display.set_mode(SIZE)"), [320, 200]);
  assert.equal(findScreenSize("pygame.display.set_mode(pick_size())"), null);
  assert.equal(findScreenSize("print(1)"), null);
});

test("publishing and submitting both go through the checklist, and only Super Admin tabs offer publishing", () => {
  const publish = fs.readFileSync(path.join(__dirname, "../site-assets/admin-publish.js"), "utf8");
  const reviewPage = fs.readFileSync(path.join(__dirname, "../review-submissions.html"), "utf8");
  assert.ok(publish.indexOf("await confirmChecklist(") < publish.indexOf('rpc("publish_game"'));
  assert.ok(submissionUi.indexOf("await confirmChecklist(") < submissionUi.indexOf("await createSubmission("));
  for (const tab of ["publish", "roles"]) assert.match(reviewPage, new RegExp(`id="admin-tab-${tab}"[^>]*data-super-admin hidden`));
  assert.match(reviewerUi, /order\("created_at", \{ ascending: true \}\);\n  if \(error\)/);
});
