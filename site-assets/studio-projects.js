import * as auth from "./auth.js";

const code = document.querySelector("#code");
const saveButton = document.querySelector("#save-project");
const saveState = document.querySelector("#save-state");
const titleNode = document.querySelector("#project-title");
const notice = document.querySelector("#project-notice");
const sourceStatus = document.querySelector("#source-status");
const importInput = document.querySelector("#import-file");
const restoreButton = document.querySelector("#restore-draft");
const loadTrigger = document.querySelector("#load-project-trigger");
const loadDialog = document.querySelector("#load-project-dialog");
const loadClose = document.querySelector("#load-dialog-close");
const loadCancel = document.querySelector("#load-dialog-cancel");
const loadConfirm = document.querySelector("#load-dialog-confirm");
const loadNewButton = document.querySelector("#load-new-game");
const loadFilter = document.querySelector("#load-project-filter");
const loadList = document.querySelector("#load-project-list");
const loadStatus = document.querySelector("#load-project-status");
const DEFAULT_COVER = "./site-assets/game-placeholder.svg";
const MAX_SOURCE_BYTES = 5 * 1024 * 1024;
let projects;
let ownerId = "guest";
let activeProject = null;
let edited = false;
let saveVersion = 0;
let recoveryTimer = null;
let saveChain = Promise.resolve();
let loadedProjects = [];
let selectedLoadId = "";
let loadCoverUrls = [];
let sampleSourceCache = null;

function showNotice(text, error = false) {
  notice.textContent = text;
  notice.classList.toggle("is-error", error);
}

function showSaveState(text, error = false) {
  saveState.textContent = text;
  saveState.classList.toggle("is-error", error);
}

function validateSource(source) {
  if (new TextEncoder().encode(source).byteLength > MAX_SOURCE_BYTES) throw new Error("This game is larger than the 5 MiB source limit.");
}

function markEditedAndQueueRecovery() {
  ++saveVersion;
  edited = true;
  clearTimeout(recoveryTimer);
  recoveryTimer = setTimeout(() => { void projects.writeRecovery(code.value, ownerId); }, 250);
  if (!activeProject) {
    showSaveState("Unsaved draft · save game to keep it in My Games");
    return;
  }
  showSaveState("Unsaved changes · save game to keep them");
}

async function saveProject() {
  if (saveButton.disabled) return;
  saveButton.disabled = true;
  saveButton.textContent = "Saving…";
  try {
    validateSource(code.value);
    clearTimeout(recoveryTimer);
    await projects.writeRecovery(code.value, ownerId);
    if (!activeProject) {
      const title = window.prompt("Name your game (3–100 characters).", "My game");
      if (title === null) return;
      activeProject = await projects.createProject({
        title,
        source: code.value,
        ownerId,
      });
      const url = new URL(location.href);
      url.searchParams.set("project", activeProject.id);
      url.searchParams.delete("new");
      history.replaceState(null, "", url);
    } else {
      const version = saveVersion;
      await saveChain;
      activeProject = await projects.updateProject(activeProject.id, code.value, ownerId, activeProject.updatedAt);
      if (version !== saveVersion) activeProject = await projects.updateProject(activeProject.id, code.value, ownerId, activeProject.updatedAt);
    }
    edited = false;
    await projects.clearRecovery(ownerId);
    titleNode.textContent = activeProject.title;
    saveButton.textContent = "Save game";
    showSaveState("Saved");
    showNotice("Saved in My Games. Further edits need to be saved explicitly.");
  } catch (error) {
    showSaveState(error.message || "Could not save this game.", true);
  } finally {
    saveButton.disabled = false;
    if (saveButton.textContent === "Saving…") saveButton.textContent = "Save game";
  }
}

function safeFilename(title) {
  const safe = String(title || "game").normalize("NFKD").replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9_-]+/g, "-").replace(/^-+|-+$/g, "").slice(0, 64);
  return `${safe || "game"}.py`;
}

function exportSource() {
  const blob = new Blob([code.value], { type: "text/x-python;charset=utf-8" });
  const href = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = href;
  anchor.download = safeFilename(activeProject?.title || "game");
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(href), 0);
}

async function importSource() {
  const [file] = importInput.files || [];
  if (!file) return;
  try {
    if (!file.name.toLowerCase().endsWith(".py")) throw new Error("Choose a file ending in .py.");
    if (file.size > MAX_SOURCE_BYTES) throw new Error("Python files must be 5 MiB or smaller.");
    if (activeProject && !window.confirm("Replace the code in this saved game with the imported file?")) return;
    let source;
    try { source = new TextDecoder("utf-8", { fatal: true }).decode(await file.arrayBuffer()); }
    catch { throw new Error("This file is not valid UTF-8 Python source."); }
    validateSource(source);
    code.value = source;
    code.dispatchEvent(new Event("input", { bubbles: true }));
    sourceStatus.textContent = `Imported ${file.name}. The code has not been run.`;
    showNotice("Imported source. Save it to update the saved game.");
  } catch (error) {
    showNotice(error.message || "Could not import that file.", true);
  } finally {
    importInput.value = "";
  }
}

async function initializeProjects() {
  projects = await import("./project-store.js");
  try {
    const { data } = await auth.getSession();
    ownerId = data.session?.user?.id || "guest";
  } catch { ownerId = "guest"; }
  await new Promise((resolve) => {
    if (["ready", "error"].includes(document.querySelector("#status")?.dataset.phase)) resolve();
    else {
      document.addEventListener("studio-ready", resolve, { once: true });
      document.addEventListener("studio-load-error", resolve, { once: true });
    }
  });
  if (document.querySelector("#status")?.dataset.phase !== "ready") {
    saveButton.disabled = true;
    showSaveState("The editor did not finish loading.", true);
    return;
  }
  // Bring over guest games and drafts before looking for them in the account.
  if (ownerId !== "guest") await projects.migrateProjects(ownerId);
  const params = new URLSearchParams(location.search);
  const submissionId = params.get("editSubmission");
  if (submissionId) {
    showNotice("Submitted copies cannot be edited here. Save the linked project, then resubmit it from My Games.", true);
  } else {
    const id = params.get("project");
    if (id) {
      const project = await projects.getProject(id, ownerId);
      if (project) {
        activeProject = project;
        code.value = project.source;
        titleNode.textContent = project.title;
        saveState.textContent = "Saved";
      } else {
        showNotice("That saved game could not be found under this account. Your starter code is still available.", true);
      }
    }
  }
  const recovery = submissionId ? null : await projects.readRecovery(ownerId);
  restoreButton.hidden = submissionId || !recovery || recovery.source === code.value;
  restoreButton.addEventListener("click", async () => {
    const draft = await projects.readRecovery(ownerId);
    if (!draft) { restoreButton.hidden = true; return; }
    code.value = draft.source;
    code.dispatchEvent(new Event("input", { bubbles: true }));
    restoreButton.hidden = true;
  });
  saveButton.addEventListener("click", saveProject);
  document.querySelector("#export-source").addEventListener("click", exportSource);
  importInput.addEventListener("change", importSource);
  code.addEventListener("input", () => {
    try { validateSource(code.value); }
    catch (error) { showSaveState(error.message, true); return; }
    markEditedAndQueueRecovery();
  });
  document.addEventListener("studio-ready", () => {
    saveButton.disabled = false;
    if (!edited) showSaveState(activeProject ? "Saved" : "Draft · save game to keep it");
  }, { once: true });
  try {
    auth.onAuthStateChange(async (_event, session) => {
      const nextOwner = session?.user?.id || "guest";
      if (nextOwner !== ownerId) {
        await projects.writeRecovery(code.value, ownerId);
        location.reload();
      }
    });
  } catch { /* Local projects work when sign-in is unavailable. */ }
  addEventListener("pagehide", () => {
    if (edited) void projects.writeRecovery(code.value, ownerId);
  });
  addEventListener("beforeunload", (event) => {
    if (edited) { event.preventDefault(); event.returnValue = ""; }
  });
  if (document.querySelector("#status")?.dataset.phase === "ready") document.dispatchEvent(new Event("studio-ready"));
}

function revokeLoadCoverUrls() {
  for (const url of loadCoverUrls) URL.revokeObjectURL(url);
  loadCoverUrls = [];
}

function closeLoadDialog() {
  if (!loadDialog) return;
  revokeLoadCoverUrls();
  if (typeof loadDialog.close === "function" && loadDialog.open) loadDialog.close();
  else loadDialog.removeAttribute("open");
}

function confirmReplaceUnsaved() {
  if (!edited) return true;
  return window.confirm("You have unsaved changes in the editor. Replace them?");
}

function updateStudioUrl(projectId = null) {
  if (typeof history?.replaceState !== "function") return;
  const url = new URL(location.href);
  if (projectId) url.searchParams.set("project", projectId);
  else url.searchParams.delete("project");
  url.searchParams.delete("new");
  url.searchParams.delete("edit");
  url.hash = "#studio";
  history.replaceState(null, "", `${url.pathname}${url.search}${url.hash}`);
}

async function fetchDefaultSample() {
  if (sampleSourceCache !== null) return sampleSourceCache;
  const sampleUrl = document.body.dataset.sampleSource || "./site-assets/game-studio-sample.py";
  const response = await fetch(sampleUrl, { cache: "no-cache" });
  if (!response.ok) throw new Error("Could not load the starter sample code.");
  sampleSourceCache = await response.text();
  return sampleSourceCache;
}

function applyLoadedProject(project) {
  if (!confirmReplaceUnsaved()) return;
  clearTimeout(recoveryTimer);
  activeProject = project;
  edited = false;
  code.value = project.source;
  titleNode.textContent = project.title;
  saveState.textContent = "Saved";
  saveState.classList.remove("is-error");
  restoreButton.hidden = true;
  showNotice(`Loaded “${project.title}”.`);
  updateStudioUrl(project.id);
  closeLoadDialog();
  code.focus();
}

async function startNewSampleGame() {
  if (!confirmReplaceUnsaved()) return;
  try {
    const sample = await fetchDefaultSample();
    clearTimeout(recoveryTimer);
    activeProject = null;
    edited = false;
    code.value = sample;
    titleNode.textContent = "New game";
    saveState.textContent = "Draft · save game to keep it";
    saveState.classList.remove("is-error");
    restoreButton.hidden = true;
    showNotice("Started a new game from the default starter.");
    updateStudioUrl(null);
    closeLoadDialog();
    code.focus();
  } catch (error) {
    if (loadStatus) {
      loadStatus.hidden = false;
      loadStatus.textContent = error.message || "Could not start a new game.";
      loadStatus.classList.add("is-error");
    }
  }
}

function renderLoadList() {
  if (!loadList || !loadStatus || !loadConfirm) return;
  revokeLoadCoverUrls();
  loadList.replaceChildren();
  loadStatus.classList.remove("is-error");

  const query = (loadFilter?.value || "").trim().toLocaleLowerCase();
  const matches = loadedProjects.filter((project) => project.title.toLocaleLowerCase().includes(query));

  if (!loadedProjects.length) {
    loadStatus.hidden = false;
    loadStatus.textContent = "No saved games yet. Save a project in Game Studio or start a new one below.";
    loadConfirm.disabled = true;
    return;
  }
  if (!matches.length) {
    loadStatus.hidden = false;
    loadStatus.textContent = "No saved games match that filter.";
    loadConfirm.disabled = true;
    return;
  }
  loadStatus.hidden = true;
  if (!matches.some((project) => project.id === selectedLoadId)) {
    selectedLoadId = matches[0].id;
  }
  loadConfirm.disabled = !selectedLoadId;

  for (const project of matches) {
    const item = document.createElement("li");
    item.className = "studio-load-item";
    item.setAttribute("role", "option");
    item.tabIndex = 0;
    const isSelected = project.id === selectedLoadId;
    item.classList.toggle("is-selected", isSelected);
    item.setAttribute("aria-selected", String(isSelected));

    const thumb = document.createElement("span");
    thumb.className = "game-thumb studio-load-thumb";
    const img = document.createElement("img");
    let coverSrc = DEFAULT_COVER;
    if (project.cover instanceof Blob) {
      try {
        coverSrc = URL.createObjectURL(project.cover);
        loadCoverUrls.push(coverSrc);
      } catch { coverSrc = DEFAULT_COVER; }
    }
    img.src = coverSrc;
    img.alt = "";
    const bg = document.createElement("span");
    bg.className = "game-thumb-bg";
    bg.setAttribute("aria-hidden", "true");
    bg.style.backgroundImage = `url("${coverSrc.replace(/["\\]/g, "\\$&")}")`;
    img.addEventListener("error", () => {
      img.src = DEFAULT_COVER;
      bg.style.backgroundImage = `url("${DEFAULT_COVER}")`;
    }, { once: true });
    thumb.append(img, bg);

    const meta = document.createElement("span");
    meta.className = "studio-load-meta";
    const title = document.createElement("strong");
    title.textContent = project.title;
    const updated = document.createElement("small");
    const date = new Date(project.updatedAt);
    updated.textContent = `Updated ${Number.isNaN(date.getTime()) ? "recently" : date.toLocaleString()}`;
    meta.append(title, updated);

    const openBtn = document.createElement("span");
    openBtn.className = "studio-load-open";
    openBtn.textContent = "Open →";

    const selectItem = () => {
      selectedLoadId = project.id;
      for (const sibling of loadList.children) {
        const match = sibling === item;
        sibling.classList.toggle("is-selected", match);
        sibling.setAttribute("aria-selected", String(match));
      }
      loadConfirm.disabled = false;
    };

    item.addEventListener("click", selectItem);
    item.addEventListener("dblclick", () => applyLoadedProject(project));
    item.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        if (selectedLoadId === project.id) applyLoadedProject(project);
        else selectItem();
      }
    });

    item.append(thumb, meta, openBtn);
    loadList.append(item);
  }
}

async function openLoadDialog() {
  if (!loadDialog) return;
  if (loadFilter) loadFilter.value = "";
  selectedLoadId = activeProject?.id || "";
  loadList?.replaceChildren();
  if (loadConfirm) loadConfirm.disabled = true;
  if (loadStatus) {
    loadStatus.hidden = false;
    loadStatus.classList.remove("is-error");
    loadStatus.textContent = "Loading saved games…";
  }
  if (typeof loadDialog.showModal === "function") {
    if (!loadDialog.open) loadDialog.showModal();
  } else {
    loadDialog.setAttribute("open", "");
  }
  try {
    projects ||= await import("./project-store.js");
    loadedProjects = await projects.listProjects(ownerId);
    renderLoadList();
    loadFilter?.focus();
  } catch (error) {
    if (loadStatus) {
      loadStatus.hidden = false;
      loadStatus.classList.add("is-error");
      loadStatus.textContent = error.message || "Could not load saved games.";
    }
  }
}

function bindLoadDialog() {
  if (!loadTrigger || !loadDialog) return;
  loadTrigger.addEventListener("click", () => { void openLoadDialog(); });
  loadClose?.addEventListener("click", closeLoadDialog);
  loadCancel?.addEventListener("click", closeLoadDialog);
  loadDialog.addEventListener("click", (event) => {
    if (event.target === loadDialog) closeLoadDialog();
  });
  loadDialog.addEventListener("close", revokeLoadCoverUrls);
  loadFilter?.addEventListener("input", renderLoadList);
  loadConfirm?.addEventListener("click", () => {
    const project = loadedProjects.find((entry) => entry.id === selectedLoadId);
    if (project) applyLoadedProject(project);
  });
  loadNewButton?.addEventListener("click", () => { void startNewSampleGame(); });
}

bindLoadDialog();

void initializeProjects().catch((error) => {
  showNotice(`Project storage is unavailable: ${error.message}`, true);
  saveButton.disabled = true;
});
