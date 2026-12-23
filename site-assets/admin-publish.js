import { supabase } from "./supabase-client.js";
import { normalizeCoverImage } from "./project-store.js";
import { confirmChecklist, findScreenSize } from "./submission-checklist.js";

const $ = (selector) => document.querySelector(selector);
const form = $("#publish-form");
const picker = $("#publish-game");
const approvedPicker = $("#publish-submission");
const approvedFields = $("#publish-approved-fields");
const details = $("#publish-details");
const modeTabs = [$("#publish-mode-approved"), $("#publish-mode-file")];
const message = $("#publish-message");
const sendButton = $("#publish-send");
const removeButton = $("#publish-remove");
const sourceInput = $("#publish-source");
const sourceNote = $("#publish-source-note");
const coverInput = $("#publish-cover");
const coverNote = $("#publish-cover-note");
const history = $("#publish-history");
const field = (name) => form.elements[name];

const MAX_SOURCE_BYTES = 5 * 1024 * 1024;
const COVER_TYPES = { "image/png": "png", "image/jpeg": "jpg", "image/webp": "webp" };
const COLUMNS = "id,title,description,category,creator,controls,aspect_width,aspect_height,version,thumbnail_alt,featured,explore,published,cover_path";
const CATEGORIES = ["Action", "Adventure", "Arcade", "Board games", "Idle", "Party", "Puzzle", "Racing", "Sports", "Strategy", "Toys"];
const EVENT_LABELS = { published: "published", updated: "updated", unpublished: "removed" };

let isSuperAdmin = false;
let games = new Map();
let approved = new Map(); // Approved submissions, without their code.
let submission = null; // The approved submission being published, if any.
let ownFile = false;
let wanted = new URLSearchParams(location.search).get("publish"); // Opened from a submission.
let choice = 0;
let busy = false;
let request = 0;

function show(text, error = false) {
  message.textContent = text;
  message.classList.toggle("is-error", error);
}

function explain(error) {
  const text = String(error?.message || "");
  if (error?.friendly) return text;
  if (/could not find the (function|table)|schema cache|bucket not found/i.test(text)) return "Publishing is not set up in the database yet.";
  if (/only approved|not uploaded|not published/i.test(text)) return `${text.replace(/\.$/, "")}.`;
  if (/permissions required|row-level security/i.test(text)) return "Your account does not have permission to publish games.";
  if (/check constraint|violates/i.test(text)) return "One of the details is not in the right format. Check each field and try again.";
  if (!navigator.onLine || /fetch|network/i.test(text)) return "We couldn’t reach Copper Cloud. Check your connection and try again.";
  return "The game could not be published. Refresh the page and try again.";
}

function problem(text) {
  const error = new Error(text);
  error.friendly = true;
  return error;
}

async function siteGames() {
  const response = await fetch("./games.json", { cache: "no-cache" });
  if (!response.ok) throw problem("The list of games could not be loaded.");
  return response.json();
}

async function load(selected = "") {
  const own = ++request;
  show("Loading games…");
  try {
    const [site, stored, events, submissions] = await Promise.all([
      siteGames(),
      supabase.from("published_games").select(COLUMNS).order("title"),
      supabase.from("published_game_events").select("game_id,event_type,version,actor_username,created_at").order("id", { ascending: false }).limit(20),
      supabase.from("game_submissions").select("id,user_id,title,status").in("status", ["approved", "implemented"]).order("updated_at", { ascending: false }),
    ]);
    if (stored.error) throw stored.error;
    if (submissions.error) throw submissions.error;
    if (own !== request || !isSuperAdmin) return;
    games = new Map(site.map((game) => [game.id, { ...game, explore: game.explore === true, onSite: true }]));
    for (const row of stored.data) {
      const base = games.get(row.id);
      if (row.published || !base) {
        games.set(row.id, { ...row, aspect_ratio: [row.aspect_width, row.aspect_height], onSite: Boolean(base), stored: true, live: row.published });
      }
    }
    approved = new Map(submissions.data.map((item) => [item.id, item]));
    listApproved();
    listCategories();
    picker.replaceChildren(new Option("A new game", ""));
    for (const game of [...games.values()].sort((a, b) => a.title.localeCompare(b.title))) {
      picker.add(new Option(`${game.title}${game.stored && !game.live ? " (removed)" : ""}`, game.id));
    }
    picker.value = games.has(selected) ? selected : "";
    history.replaceChildren(...(events.data || []).map((event) => {
      const item = document.createElement("li");
      item.textContent = `${new Date(event.created_at).toLocaleString()}: ${event.actor_username} ${EVENT_LABELS[event.event_type]} ${event.game_id} (version ${event.version})`;
      return item;
    }));
    if (!history.children.length) {
      const item = document.createElement("li");
      item.textContent = "Nothing has been published from here yet.";
      history.append(item);
    }
    show("");
    sendButton.disabled = false;
  } catch (error) {
    if (own !== request) return;
    sendButton.disabled = true;
    show(explain(error), true);
  }
}

function listApproved() {
  const groups = [["approved", "Ready to publish"], ["implemented", "Already published"]].map(([status, label]) => {
    const group = document.createElement("optgroup");
    group.label = label;
    for (const item of approved.values()) if (item.status === status) group.append(new Option(item.title, item.id));
    return group;
  }).filter((group) => group.children.length);
  approvedPicker.replaceChildren(new Option(groups.length ? "Choose a game" : "No approved games yet", ""), ...groups);
}

function listCategories() {
  const names = new Set([...CATEGORIES, ...[...games.values()].map((game) => game.category)]);
  const current = field("category").value;
  field("category").replaceChildren(new Option("Choose a category", ""), ...[...names].sort((a, b) => a.localeCompare(b)).map((name) => new Option(name, name)));
  field("category").value = current;
}

function setMode(own) {
  ownFile = own;
  modeTabs.forEach((tab, index) => {
    const selected = index === Number(own);
    tab.classList.toggle("is-active", selected);
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
  });
  form.setAttribute("aria-labelledby", modeTabs[Number(own)].id);
  form.classList.toggle("is-own-file", own);
  approvedFields.hidden = own;
  approvedPicker.required = !own;
  details.open = own;
}

function fillSize(source) {
  const size = findScreenSize(source);
  if (size) [field("aspect_width").value, field("aspect_height").value] = size;
  return Boolean(size);
}

function fillForm(game) {
  form.reset();
  picker.value = game?.id || ""; // The picker is part of the form, so reset() clears it.
  approvedPicker.value = "";
  submission = null;
  choice += 1;
  setMode(ownFile);
  field("id").value = game?.id || "";
  field("id").readOnly = Boolean(game);
  if (game) {
    for (const name of ["title", "description", "category", "creator", "version", "thumbnail_alt"]) field(name).value = game[name] || "";
    field("controls").value = game.controls.join("\n");
    [field("aspect_width").value, field("aspect_height").value] = game.aspect_ratio;
    field("featured").checked = Boolean(game.featured);
    field("explore").checked = Boolean(game.explore);
  }
  sourceNote.textContent = game ? "Leave this empty to keep the current code." : "Choose the game’s main.py file.";
  coverNote.textContent = game ? "Leave this empty to keep the current cover." : "PNG, JPEG or WebP, up to 3 MiB.";
  removeButton.hidden = !(game?.stored && game.live);
  sendButton.textContent = game ? "Update game" : "Publish game";
}

const slug = (title) => title.normalize("NFKD").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 64).replace(/-+$/, "");

function nextVersion(version) {
  const parts = /^(.*?)(\d+)$/.exec(version || "");
  return parts ? `${parts[1]}${Number(parts[2]) + 1}` : "1.0.0";
}

// Fill everything from an approved submission. "game" is the one it updates, if any.
function fillFromSubmission(item, creator, game) {
  fillForm(game);
  submission = item;
  approvedPicker.value = item.id;
  field("title").value = item.title;
  if (!game) field("id").value = slug(item.title);
  field("description").value = item.description;
  field("controls").value = item.controls;
  if (!game || !field("creator").value) field("creator").value = creator;
  field("version").value = game ? nextVersion(game.version) : "1.0.0";
  if (!game) field("thumbnail_alt").value = `${item.title} cover image`;
  sourceNote.textContent = "The approved submission’s code will be used. Choose a file only to replace it.";
  coverNote.textContent = item.cover_image_path
    ? "The submission’s cover will be used. Choose an image only to replace it."
    : game ? "This submission has no cover, so the current one is kept." : "This submission has no cover, so choose one.";
  // Open the details only when something in them still needs an answer.
  details.open = (!fillSize(item.source_code) && !game) || (!game && !item.cover_image_path);
}

async function chooseSubmission(id) {
  const entry = approved.get(id);
  fillForm(null);
  if (!entry) return;
  approvedPicker.value = id;
  const own = choice;
  sendButton.disabled = true;
  show("Loading the approved game…");
  try {
    const [item, names, earlier] = await Promise.all([
      supabase.from("game_submissions").select("id,title,description,controls,source_code,cover_image_path").eq("id", id).maybeSingle(),
      supabase.rpc("get_submission_creator_usernames", { p_user_ids: [entry.user_id] }),
      supabase.from("published_game_events").select("game_id").eq("submission_id", id).order("id", { ascending: false }).limit(1),
    ]);
    if (own !== choice || !isSuperAdmin) return;
    if (item.error || !item.data) throw problem("The approved game could not be loaded. Refresh the page and try again.");
    fillFromSubmission(item.data, names.data?.[0]?.username || "", games.get(earlier.data?.[0]?.game_id) || null);
    show("");
  } catch (error) {
    if (own !== choice) return;
    approvedPicker.value = "";
    show(explain(error), true);
  } finally {
    if (isSuperAdmin && !busy) sendButton.disabled = false;
  }
}

async function readSource() {
  const [file] = sourceInput.files;
  if (!file) return submission?.source_code || null;
  if (!file.name.toLowerCase().endsWith(".py")) throw problem("Choose a code file ending in .py.");
  if (file.size > MAX_SOURCE_BYTES) throw problem("The code file must be 5 MiB or smaller.");
  let text;
  try { text = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer()); }
  catch { throw problem("The code file is not valid UTF-8 text."); }
  if (!text.trim()) throw problem("The code file is empty.");
  return text;
}

async function readCover() {
  let cover = coverInput.files[0] || null;
  if (!cover && submission?.cover_image_path) {
    const { data, error } = await supabase.storage.from("submission-covers").download(submission.cover_image_path);
    if (error || !data) throw problem("The submission’s cover could not be loaded. Choose the image here instead.");
    cover = data;
  }
  if (!cover) return null;
  if (!COVER_TYPES[cover.type] || cover.size > 3145728) throw problem("The cover must be a PNG, JPEG or WebP image no larger than 3 MiB.");
  return normalizeCoverImage(cover);
}

async function publish(event) {
  event.preventDefault();
  if (busy || !isSuperAdmin) return;
  busy = true;
  sendButton.disabled = true;
  let done = "";
  try {
    const id = field("id").value.trim();
    const existing = games.get(id);
    const controls = field("controls").value.split("\n").map((line) => line.trim()).filter(Boolean);
    if (!ownFile && !submission) throw problem("Choose an approved game first.");
    if (!controls.length || controls.length > 20) throw problem("Add between 1 and 20 controls, one on each line.");
    if (existing && picker.value !== id) throw problem(`The game ID “${id}” is already used. Choose that game from the list to update it, or pick another ID.`);
    const source = await readSource();
    const cover = await readCover();
    if (!existing && !source) throw problem("Choose the game’s code file.");
    if (!existing && !cover) throw problem("Choose a cover image.");

    show("");
    const title = field("title").value.trim();
    const confirmed = await confirmChecklist({
      heading: existing ? `Before you update “${title}”` : `Before you publish “${title}”`,
      note: "The change goes to the public site the next time the site is built.",
      source,
      confirmLabel: existing ? "Update game" : "Publish game",
      publishing: true,
    });
    if (!confirmed) return;

    show("Sending the game…");
    let coverPath = null;
    if (cover) {
      coverPath = `${id}/${crypto.randomUUID()}.${COVER_TYPES[cover.type]}`;
      const { error } = await supabase.storage.from("published-covers").upload(coverPath, cover, { contentType: cover.type, upsert: false });
      if (error) throw error;
    }
    const { error } = await supabase.rpc("publish_game", {
      p_id: id,
      p_title: title,
      p_description: field("description").value,
      p_category: field("category").value,
      p_creator: field("creator").value,
      p_controls: controls,
      p_aspect_width: Number(field("aspect_width").value),
      p_aspect_height: Number(field("aspect_height").value),
      p_version: field("version").value,
      p_thumbnail_alt: field("thumbnail_alt").value,
      p_featured: field("featured").checked,
      p_explore: field("explore").checked,
      p_source_code: source,
      p_cover_path: coverPath,
      p_submission_id: submission?.id || null,
    });
    if (error) throw error;
    done = `“${title}” was saved. It will appear on the site after the next build, usually within an hour.`;
    document.dispatchEvent(new CustomEvent("admin-published"));
    await load(id);
    fillForm(ownFile ? games.get(id) || null : null);
  } catch (error) {
    show(explain(error), true);
  } finally {
    busy = false;
    sendButton.disabled = false;
    if (done) show(done);
  }
}

removeButton.addEventListener("click", async () => {
  const game = games.get(picker.value);
  if (!game || busy) return;
  if (!window.confirm(`Remove “${game.title}” from what was published here? If the site’s own files include this game, that version comes back. Otherwise the game leaves the arcade after the next build.`)) return;
  busy = true;
  removeButton.disabled = true;
  const { error } = await supabase.rpc("unpublish_game", { p_id: game.id });
  busy = false;
  removeButton.disabled = false;
  if (error) { show(explain(error), true); return; }
  await load();
  fillForm(null);
  show(`“${game.title}” will be removed after the next build.`);
});
form.addEventListener("submit", publish);
picker.addEventListener("change", () => {
  show("");
  const game = games.get(picker.value) || null;
  if (submission) fillFromSubmission(submission, field("creator").value, game);
  else fillForm(game);
});
approvedPicker.addEventListener("change", () => { void chooseSubmission(approvedPicker.value); });
modeTabs.forEach((tab, index) => {
  const choose = (own) => {
    if (busy || own === ownFile) return;
    ownFile = own;
    show("");
    fillForm(null);
  };
  tab.addEventListener("click", () => choose(Boolean(index)));
  tab.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight", "Home", "End"].includes(event.key)) return;
    event.preventDefault();
    const next = event.key === "Home" ? 0 : event.key === "End" ? 1 : 1 - index;
    choose(Boolean(next));
    modeTabs[Number(ownFile)].focus();
  });
});
sourceInput.addEventListener("change", async () => {
  const [file] = sourceInput.files;
  if (file && file.size <= MAX_SOURCE_BYTES) fillSize(await file.text());
});
// A required field inside closed details cannot be shown by the browser.
form.addEventListener("invalid", () => { details.open = true; }, true);
field("title").addEventListener("input", () => {
  if (!picker.value && !submission) field("id").value = slug(field("title").value);
});
document.addEventListener("admin-role", (event) => {
  isSuperAdmin = event.detail.role === "super_admin";
  request += 1;
  games = new Map();
  picker.replaceChildren(new Option("A new game", ""));
  history.replaceChildren();
  sendButton.disabled = true;
  approved = new Map();
  listApproved();
  listCategories();
  fillForm(null);
  show("");
});
document.addEventListener("admin-tab", (event) => {
  // Keep a half-filled form when switching between tabs.
  if (event.detail.panel === "admin-publish" && isSuperAdmin && !games.size) {
    void load().then(() => {
      if (wanted && games.size) void chooseSubmission(wanted);
      wanted = null;
    });
  }
});
