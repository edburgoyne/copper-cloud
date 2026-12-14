import * as auth from "./auth.js";
import { supabase } from "./supabase-client.js";
import { friendlyLookupError, getSubmissionAction, listUserSubmissions, uniqueSubmissionsById } from "./submissions.js";

const grid = document.querySelector("#project-grid");
const count = document.querySelector("#project-count");
const message = document.querySelector("#project-message");
const scope = document.querySelector("#storage-scope");
const DEFAULT_COVER = "./site-assets/game-placeholder.svg";
let projectStore;
let ownerId = "guest";
let refreshGeneration = 0;

function showMessage(text, isError = false) {
  message.hidden = false;
  message.textContent = text;
  message.classList.toggle("is-error", isError);
}

function actionButton(label, action) {
  const button = document.createElement("button");
  button.className = "button button-secondary button-small";
  button.type = "button";
  button.textContent = label;
  button.addEventListener("click", async () => {
    if (button.disabled) return;
    button.disabled = true;
    button.textContent = `${label}…`;
    try { await action(); }
    catch (error) { showMessage(error.message || `Could not ${label.toLowerCase()} this game.`, true); }
    finally { if (button.isConnected) { button.disabled = false; button.textContent = label; } }
  });
  return button;
}

function coverUrl(project) {
  if (!project.cover) return DEFAULT_COVER;
  try { return URL.createObjectURL(project.cover); }
  catch { return DEFAULT_COVER; }
}

function thumbBgUrl(src) {
  return src ? `url("${String(src).replace(/["\\]/g, "\\$&")}")` : "";
}

function renderProject(project, submissionsByProject, lookupFailed) {
  const card = document.createElement("article");
  card.className = "project-card";
  card.dataset.projectId = project.id;
  const art = document.createElement("div");
  art.className = "project-thumbnail game-thumb";
  const initialSrc = coverUrl(project);
  const image = document.createElement("img");
  const bg = document.createElement("span");
  bg.className = "game-thumb-bg";
  bg.setAttribute("aria-hidden", "true");
  image.src = initialSrc;
  bg.style.backgroundImage = thumbBgUrl(initialSrc);
  image.alt = project.cover ? `Cover image for ${project.title}` : "";
  image.addEventListener("error", () => {
    image.src = DEFAULT_COVER;
    image.alt = "";
    bg.style.backgroundImage = thumbBgUrl(DEFAULT_COVER);
  }, { once: true });
  art.append(image, bg);

  const body = document.createElement("div");
  body.className = "project-card-body";
  const title = document.createElement("h3");
  title.textContent = project.title;
  const modified = document.createElement("p");
  modified.className = "project-modified";
  const date = new Date(project.updatedAt);
  modified.textContent = `Last changed ${Number.isNaN(date.getTime()) ? "recently" : date.toLocaleString()}`;
  body.append(title, modified);
  if (project.coverUnavailable) {
    const warning = document.createElement("p");
    warning.className = "is-error";
    warning.textContent = "Cover unavailable. Retry when connected before submitting this game.";
    body.append(warning);
  }
  const actions = document.createElement("div");
  actions.className = "project-card-actions";

  const open = document.createElement("a");
  open.className = "button button-primary button-small";
  open.href = `./create.html?project=${encodeURIComponent(project.id)}#studio`;
  open.textContent = "Open / Edit";
  actions.append(open);
  actions.append(actionButton("Export .py", () => projectStore.exportProjectSource(project.title, project.source)));
  actions.append(actionButton("Rename", async () => {
    const nextTitle = window.prompt("Choose a name for this game.", project.title);
    if (nextTitle === null || !nextTitle.trim()) return;
    await projectStore.renameProject(project.id, nextTitle, ownerId, project.updatedAt);
    await refresh();
  }));
  const photoLabel = document.createElement("label");
  photoLabel.className = "button button-secondary button-small project-photo-label";
  photoLabel.textContent = "Change card photo";
  const photoInput = document.createElement("input");
  photoInput.type = "file";
  photoInput.accept = "image/png,image/jpeg,image/webp";
  photoInput.setAttribute("aria-label", `Upload a card photo for ${project.title}`);
  photoInput.addEventListener("change", async () => {
    const [file] = photoInput.files || [];
    if (!file) return;
    try {
      await projectStore.updateProjectCard(project.id, ownerId, { cover: file }, project.updatedAt);
      await refresh();
    } catch (error) { showMessage(error.message, true); }
    finally { photoInput.value = ""; }
  });
  photoLabel.append(photoInput);
  actions.append(photoLabel);
  actions.append(actionButton("Delete", async () => {
    if (!window.confirm(`Delete “${project.title}”? This cannot be undone.`)) return;
    await projectStore.deleteProject(project.id, ownerId, project.updatedAt);
    await refresh();
  }));
  const submission = submissionsByProject.get(project.id);
  const submissionAction = getSubmissionAction(submission?.status ?? null, { lookupFailed });
  const submitButton = actionButton(submissionAction.projectLabel, () => {
    window.dispatchEvent(new CustomEvent("copper-submit-saved-game", { detail: { projectId: project.id } }));
  });
  submitButton.disabled = submissionAction.disabled || Boolean(project.coverUnavailable);
  actions.append(submitButton);

  body.append(actions);
  card.append(art, body);
  return card;
}

async function refresh() {
  const generation = ++refreshGeneration;
  grid.replaceChildren();
  message.hidden = true;
  try {
    projectStore ||= await import("./project-store.js");
    const currentOwner = ownerId;
    const [projectResult, submissionResult] = await Promise.allSettled([
      projectStore.listProjects(currentOwner),
      currentOwner === "guest"
        ? Promise.resolve([])
        : supabase
          ? listUserSubmissions(supabase, currentOwner)
          : Promise.reject(new Error("Submission status is unavailable.")),
    ]);
    if (generation !== refreshGeneration) return;
    if (projectResult.status === "rejected") throw projectResult.reason;
    const projects = projectResult.value;
    const lookupFailed = currentOwner !== "guest" && submissionResult.status === "rejected";
    const submissions = submissionResult.status === "fulfilled" ? uniqueSubmissionsById(submissionResult.value) : [];
    const submissionsByProject = new Map();
    for (const submission of submissions) {
      if (submission.source_project_id && !submissionsByProject.has(submission.source_project_id)) {
        submissionsByProject.set(submission.source_project_id, submission);
      }
    }
    count.textContent = `${projects.length} ${projects.length === 1 ? "game" : "games"} saved here`;
    if (!projects.length) {
      if (lookupFailed) {
        showMessage(`${friendlyLookupError(submissionResult.reason)} There are no saved games to display.`, true);
        return;
      }
      showMessage("You haven’t saved a game yet. Start in Game Studio, then press Save whenever you’re ready to give your project a name.");
      return;
    }
    for (const project of projects) grid.append(renderProject(project, submissionsByProject, lookupFailed));
    if (lookupFailed) showMessage(`${friendlyLookupError(submissionResult.reason)} Submitting is disabled until the status check succeeds.`, true);
  } catch (error) {
    if (generation !== refreshGeneration) return;
    count.textContent = "Your projects could not be loaded";
    showMessage(`${error.message} Your saved games have not been removed. Retry when connected.`, true);
  }
}

async function initialize() {
  try {
    const { data, error } = await auth.getSession();
    if (error) throw error;
    ownerId = data.session?.user?.id || "guest";
    scope.textContent = data.session
      ? "Your games are saved to your account and available across devices."
      : "Your projects are saved in this browser. Browser data can be cleared, and projects do not move between devices, so export the games you want to keep.";
    await refresh();
  } catch {
    ownerId = "guest";
    scope.textContent = "Your projects are saved in this browser. Export important games as .py files for a backup.";
    await refresh();
  }
  try {
    auth.onAuthStateChange((_event, session) => {
      ownerId = session?.user?.id || "guest";
      scope.textContent = session?.user
        ? "Your games are saved to your account and available across devices."
        : "Your projects are saved in this browser. Browser data can be cleared, and projects do not move between devices, so export the games you want to keep.";
      void refresh();
    });
  } catch { /* Browser-local projects remain available if authentication is not configured. */ }
  window.addEventListener("copper-submission-changed", () => void refresh());
}

void initialize();
