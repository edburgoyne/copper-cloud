import * as auth from "./auth.js";
import { supabase } from "./supabase-client.js";
import { confirmChecklist } from "./submission-checklist.js";
import { createSubmission, friendlyLookupError, friendlySubmissionError, getSubmissionAction, getSubmissionFeedback, listUserSubmissions, signedCoverUrl, uniqueSubmissionsById, validateSubmission, MAX_SOURCE_BYTES } from "./submissions.js";

const draftId = (id) => `form:${id}`;
const formSection = document.querySelector("#submission-form-section");
const form = document.querySelector("#submission-form");
const projectSelect = document.querySelector("#submission-project");
const titleInput = document.querySelector("#submission-title");
const descriptionInput = document.querySelector("#submission-description");
const controlsInput = document.querySelector("#submission-controls");
const coverFrame = document.querySelector("#submission-cover-frame");
const coverPreview = document.querySelector("#submission-cover-preview");
const coverBg = document.querySelector("#submission-cover-bg");
const sendButton = document.querySelector("#submission-send");
const message = document.querySelector("#submission-message");
const authNotice = document.querySelector("#submission-auth-notice");
const authLogin = document.querySelector("#submission-login-link");
const authSignup = document.querySelector("#submission-signup-link");
const sourceNote = document.querySelector("#submission-source-note");
const submissionsMessage = document.querySelector("#submissions-message");
const submissionsGrid = document.querySelector("#submissions-grid");
const statusLabels = {
  submitted: "Waiting for review",
  changes_requested: "Changes requested",
  approved: "Approved",
  // 'implemented' is internal Super Admin tracking; submitters always see it as approved.
  implemented: "Approved",
  rejected: "Not approved",
};
// Official Super Admin feedback only; internal recommendations are never returned to submitters.
const eventLabels = {
  changes_requested: "A reviewer requested changes",
  approved: "Your game was approved",
  rejected: "Your game was not approved",
};

let projectStore;
let session = null;
let ownerId = "guest";
let localProjects = [];
let selectedSource = "";
let selectedProjectId = "";
let restoredDraft = null;
let pending = false;
let submissionRefreshGeneration = 0;
let formSubmissionLookupGeneration = 0;
let selectedCover = null;
let existingCoverPath = null;
let removeExistingCover = false;
let coverPreviewUrl = null;
let coverPreviewVersion = 0;
let draftTimer = null;
let draftWrite = Promise.resolve(true);

function setMessage(text, error = false) {
  message.textContent = text;
  message.classList.toggle("is-error", error);
}

async function readDraft() {
  const draft = await projectStore.readSubmissionDraft(draftId(ownerId));
  if (draft && typeof draft.source === "string" && new TextEncoder().encode(draft.source).byteLength <= MAX_SOURCE_BYTES) return draft;
  return null;
}

function saveDraft() {
  clearTimeout(draftTimer);
  draftTimer = setTimeout(() => { void flushDraft(); }, 250);
}

async function flushDraft() {
  clearTimeout(draftTimer);
  const currentDraftId = draftId(ownerId);
  const draft = {
    projectId: selectedProjectId,
    projectTitle: projectSelect.selectedOptions[0]?.textContent || "",
    source: selectedSource,
    title: titleInput.value,
    description: descriptionInput.value,
    controls: controlsInput.value,
    cover: selectedCover,
    coverName: selectedCover?.name || "",
    removeCover: removeExistingCover,
  };
  draftWrite = draftWrite.then(() => projectStore.writeSubmissionDraft(currentDraftId, draft));
  if (!await draftWrite) sourceNote.textContent = "This browser could not save your form draft. Keep this page open until you submit.";
}

function thumbBgUrl(src) {
  return src ? `url("${String(src).replace(/["\\]/g, "\\$&")}")` : "";
}

function showCoverPreview(file, name = file?.name || "Selected cover image") {
  coverPreviewVersion += 1;
  if (coverPreviewUrl) URL.revokeObjectURL(coverPreviewUrl);
  if (!file) {
    coverPreviewUrl = null;
    if (coverFrame) coverFrame.hidden = true;
    if (coverBg) coverBg.style.backgroundImage = "";
    coverPreview.hidden = true;
    coverPreview.removeAttribute("src");
    return;
  }
  coverPreviewUrl = URL.createObjectURL(file);
  coverPreview.src = coverPreviewUrl;
  coverPreview.alt = `Preview of ${name}`;
  coverPreview.hidden = false;
  if (coverBg) coverBg.style.backgroundImage = thumbBgUrl(coverPreviewUrl);
  if (coverFrame) coverFrame.hidden = false;
}

function loginUrl() {
  const returnTo = new URL("./my-games.html?submission=1", location.href).href;
  return `./auth.html?returnTo=${encodeURIComponent(returnTo)}`;
}

function setGuestPrompt() {
  authLogin.href = loginUrl();
  authSignup.href = `./auth.html?mode=signup&returnTo=${encodeURIComponent(new URL("./my-games.html?submission=1", location.href).href)}`;
  authNotice.hidden = false;
}

const SAVED_VERSION_NOTE = "Submissions use the last saved version of the game; unsaved editor changes are not included.";

function updateSourceNote() {
  if (!selectedSource) {
    sourceNote.textContent = `Python source is included automatically from the selected game. ${SAVED_VERSION_NOTE}`;
    return;
  }
  const size = new TextEncoder().encode(selectedSource).byteLength;
  sourceNote.textContent = `Python source is ready to include (${Math.ceil(size / 1024)} KiB). It will not run when you submit. ${SAVED_VERSION_NOTE}`;
}

async function loadProjects(draft = restoredDraft) {
  projectStore ||= await import("./project-store.js");
  localProjects = await projectStore.listProjects(ownerId);
  projectSelect.replaceChildren(new Option("Choose a game…", ""));
  for (const project of localProjects) projectSelect.add(new Option(project.title, project.id));
  selectedProjectId = "";
  selectedSource = "";
  let missingProjectNotice = "";

  if (draft?.source) {
    const localMatch = localProjects.find((project) => project.id === draft.projectId);
    if (localMatch) {
      projectSelect.value = localMatch.id;
      selectedProjectId = localMatch.id;
      selectedSource = localMatch.source;
      if (draft.projectTitle && !titleInput.value) titleInput.value = draft.projectTitle;
    } else {
      missingProjectNotice = "The saved project for this form draft is unavailable. Select a project from My Games before submitting.";
    }
    titleInput.value = draft.title || draft.projectTitle || titleInput.value;
    descriptionInput.value = draft.description || "";
    controlsInput.value = draft.controls || "";
    const selectedProject = localProjects.find((project) => project.id === selectedProjectId);
    selectedCover = selectedProject?.cover instanceof Blob ? selectedProject.cover : null;
    removeExistingCover = !selectedCover && Boolean(draft.removeCover);
    if (selectedCover) showCoverPreview(selectedCover, selectedProject.title);
  } else {
    existingCoverPath = null;
    removeExistingCover = false;
  }
  updateSourceNote();
  if (missingProjectNotice) sourceNote.textContent = missingProjectNotice;
}

async function openForm(projectId = "") {
  formSection.hidden = false;
  setMessage("");
  if (projectId) {
    await loadProjects(null);
    const project = localProjects.find((item) => item.id === projectId);
    if (project) {
      projectSelect.value = project.id;
      selectedProjectId = project.id;
      selectedSource = project.source;
      titleInput.value = project.title;
      selectedCover = project.cover instanceof Blob ? project.cover : null;
      if (selectedCover) showCoverPreview(selectedCover, project.title);
      else if (!existingCoverPath) showCoverPreview(null);
      removeExistingCover = false;
      await refreshFormSubmissionAction(project.id);
      if (selectedProjectId !== project.id) return;
      saveDraft();
      updateSourceNote();
    } else {
      setMessage("That saved game is not available in this account’s local library.", true);
    }
  } else if (!projectSelect.options.length || localProjects.length === 0) {
    await loadProjects(null);
  }
  formSection.scrollIntoView({ behavior: "smooth", block: "start" });
  projectSelect.focus();
}

function statusLabel(status) {
  return statusLabels[status] || "Status update pending";
}

function applyFormSubmissionAction(status, options = {}) {
  const action = getSubmissionAction(status, options);
  sendButton.disabled = pending || action.disabled;
  sendButton.textContent = action.formLabel;
  return action;
}

async function refreshFormSubmissionAction(projectId = selectedProjectId, { showStatusMessage = true, showLookupError = true } = {}) {
  const generation = ++formSubmissionLookupGeneration;
  existingCoverPath = null;
  if (!projectId) {
    applyFormSubmissionAction(null);
    return null;
  }

  const userId = session?.user?.id;
  if (!userId) {
    applyFormSubmissionAction(null);
    return null;
  }

  applyFormSubmissionAction(null, { checking: true });
  try {
    if (!supabase) throw new Error("Submission status lookup is unavailable.");
    const { data: linked, error } = await supabase.from("game_submissions")
      .select("id,status,cover_image_path,updated_at")
      .eq("user_id", userId).eq("source_project_id", projectId).maybeSingle();
    if (error) throw error;
    if (generation !== formSubmissionLookupGeneration || selectedProjectId !== projectId || session?.user?.id !== userId) return null;
    existingCoverPath = linked?.cover_image_path || null;
    const action = applyFormSubmissionAction(linked?.status ?? null);
    if (showStatusMessage) {
      if (linked && action.disabled) setMessage("This game’s submission status is unfamiliar. Reload the page before submitting.", true);
      else if (linked) setMessage("Resubmitting replaces the snapshot and preserves its review history.");
      else setMessage("");
    }
    return { ...linked, action };
  } catch (error) {
    if (generation !== formSubmissionLookupGeneration || selectedProjectId !== projectId || session?.user?.id !== userId) return null;
    existingCoverPath = null;
    applyFormSubmissionAction(null, { lookupFailed: true });
    if (showLookupError) setMessage(friendlyLookupError(error), true);
    return null;
  }
}

function readableDate(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString();
}

function detailLine(label, value) {
  const row = document.createElement("p");
  const strong = document.createElement("strong");
  strong.textContent = `${label}: `;
  row.append(strong, document.createTextNode(value || "Not provided"));
  return row;
}

async function loadFeedback(submission, card, host, button, generation, state) {
  if (state.status === "loading" || state.status === "loaded") return;
  state.status = "loading";
  host.replaceChildren();
  button.textContent = "Loading feedback…";
  button.disabled = true;
  const request = ++state.request;
  const isActive = () => request === state.request
    && generation === submissionRefreshGeneration
    && card.isConnected;
  try {
    const feedback = await getSubmissionFeedback(supabase, submission.id);
    if (!isActive()) return;
    const list = document.createElement("ul");
    list.className = "submission-feedback-list";
    if (!feedback.length) {
      const empty = document.createElement("p");
      empty.textContent = "No reviewer feedback yet.";
      host.append(empty);
    } else {
      // The existing RPC returns newest first. Reverse its result to show the available history chronologically.
      for (const item of [...feedback].reverse()) {
        const entry = document.createElement("li");
        const heading = document.createElement("strong");
        heading.textContent = eventLabels[item.event_type] || "Review update";
        const date = document.createElement("time");
        date.dateTime = item.created_at;
        date.textContent = readableDate(item.created_at);
        const note = document.createElement("p");
        note.textContent = item.feedback || "No extra note was added.";
        entry.append(heading, date, note);
        list.append(entry);
      }
      host.append(list);
    }
    state.status = "loaded";
  } catch (error) {
    if (!isActive()) return;
    state.status = "idle";
    button.textContent = "Retry feedback";
    const problem = document.createElement("p");
    problem.className = "is-error";
    problem.textContent = friendlySubmissionError(error);
    host.append(problem);
  } finally {
    if (!isActive()) return;
    if (state.status === "loaded") {
      button.textContent = "Feedback loaded";
      button.disabled = true;
    } else {
      button.textContent = "Retry feedback";
      button.disabled = false;
    }
  }
}

function renderSubmission(submission, generation) {
  const card = document.createElement("article");
  let feedbackState = { status: "idle", request: 0 };
  card.className = "submission-card";
  card.dataset.submissionId = submission.id;
  const heading = document.createElement("div");
  heading.className = "submission-card-heading";
  const title = document.createElement("h3");
  title.textContent = submission.title;
  const status = document.createElement("span");
  status.className = `submission-status submission-status-${submission.status === "implemented" ? "approved" : submission.status}`;
  status.textContent = statusLabel(submission.status);
  heading.append(title, status);
  const date = document.createElement("time");
  date.className = "project-modified";
  date.dateTime = submission.created_at;
  date.textContent = `Submitted ${readableDate(submission.created_at)}`;
  const details = document.createElement("details");
  const summary = document.createElement("summary");
  summary.textContent = "View details and feedback";
  const content = document.createElement("div");
  content.className = "submission-details";
  content.append(
    detailLine("Description", submission.description),
    detailLine("Controls", submission.controls),
    detailLine("Last updated", readableDate(submission.updated_at)),
  );
  if (submission.cover_image_path) {
    const coverWrap = document.createElement("div");
    coverWrap.className = "game-thumb submission-cover-frame";
    const cover = document.createElement("img");
    cover.className = "submission-cover";
    cover.alt = `Cover image for ${submission.title}`;
    cover.loading = "lazy";
    const bg = document.createElement("span");
    bg.className = "game-thumb-bg";
    bg.setAttribute("aria-hidden", "true");
    coverWrap.append(cover, bg);
    content.prepend(coverWrap);
    void signedCoverUrl(supabase, submission.cover_image_path).then((url) => {
      if (url) {
        cover.src = url;
        bg.style.backgroundImage = thumbBgUrl(url);
      } else {
        coverWrap.remove();
      }
    }).catch(() => coverWrap.remove());
  }
  const feedbackHeading = document.createElement("h4");
  feedbackHeading.textContent = "Reviewer feedback";
  const feedbackHost = document.createElement("div");
  const feedbackButton = document.createElement("button");
  feedbackButton.type = "button";
  feedbackButton.className = "button button-secondary button-small";
  feedbackButton.textContent = "Load feedback";
  feedbackButton.addEventListener("click", () => void loadFeedback(submission, card, feedbackHost, feedbackButton, generation, feedbackState));
  content.append(feedbackHeading, feedbackButton, feedbackHost);
  if (["submitted", "changes_requested", "rejected", "approved", "implemented"].includes(submission.status)) {
    const note = document.createElement("p");
    note.className = "submission-resubmit-instructions";
    note.textContent = submission.source_project_id
      ? "To resubmit, choose the linked saved game from My Games and select Update / Resubmit. The latest saved version, including its cover image, will replace this submission."
      : "This is a legacy submission with no linked saved game, so resubmission is unavailable.";
    content.append(note);
  }
  details.append(summary, content);
  card.append(heading, date, details);
  return card;
}

async function refreshSubmissions() {
  const generation = ++submissionRefreshGeneration;
  const userId = session?.user?.id || null;
  submissionsGrid.replaceChildren();
  submissionsMessage.classList.remove("is-error");
  if (!userId) {
    submissionsMessage.hidden = false;
    submissionsMessage.textContent = "Log in to see your submissions.";
    return true;
  }
  submissionsMessage.hidden = false;
  submissionsMessage.textContent = "Loading your submissions…";
  try {
    if (!supabase) throw new Error("Submission service is unavailable.");
    const submissions = uniqueSubmissionsById(await listUserSubmissions(supabase, userId));
    if (generation !== submissionRefreshGeneration || session?.user?.id !== userId) return false;
    if (!submissions.length) {
      submissionsMessage.textContent = "You haven’t submitted a game yet. Choose Submit Game on one of your saved projects when you’re ready.";
      return true;
    }
    submissionsMessage.hidden = true;
    submissionsGrid.replaceChildren(...submissions.map((submission) => renderSubmission(submission, generation)));
    return true;
  } catch (error) {
    if (generation !== submissionRefreshGeneration || session?.user?.id !== userId) return false;
    submissionsMessage.textContent = friendlySubmissionError(error);
    submissionsMessage.classList.add("is-error");
    return false;
  }
}

async function handleSubmit(event) {
  event.preventDefault();
  if (pending || sendButton.disabled) return;
  let resubmission = false;
  try {
    if (!selectedSource) throw new Error("Choose a saved game first.");
    const savedProject = await projectStore.getProject(selectedProjectId, ownerId);
    if (!savedProject) throw new Error("That saved project is no longer available. Choose it again from My Games.");
    selectedSource = savedProject.source;
    // The saved game's card photo is the submission cover; users cannot attach a different image here.
    selectedCover = savedProject.cover instanceof Blob ? savedProject.cover : null;
    removeExistingCover = Boolean(existingCoverPath && !selectedCover);
    if (session?.user?.id) {
      if (!supabase) {
        applyFormSubmissionAction(null, { lookupFailed: true });
        setMessage(friendlyLookupError(new Error("Submission status lookup is unavailable.")), true);
        return;
      }
      const { data: linked, error } = await supabase.from("game_submissions")
        .select("id,status").eq("user_id", session.user.id).eq("source_project_id", savedProject.id).maybeSingle();
      if (error) {
        applyFormSubmissionAction(null, { lookupFailed: true });
        setMessage(friendlyLookupError(error), true);
        return;
      }
      // Every known status, including approved and implemented, can be resubmitted (returns to 'submitted').
      if (linked && getSubmissionAction(linked.status).disabled) {
        applyFormSubmissionAction(null, { lookupFailed: true });
        setMessage("This game’s submission status is unfamiliar. Reload the page before submitting.", true);
        return;
      }
      resubmission = Boolean(linked);
    }
    const fields = { title: titleInput.value, description: descriptionInput.value, controls: controlsInput.value };
    validateSubmission(fields, selectedSource);
    await flushDraft();
    let currentSession = session;
    try {
      const result = await auth.getSession();
      if (result.error) throw result.error;
      currentSession = result.data?.session || null;
      session = currentSession;
    } catch (error) {
      setMessage(friendlySubmissionError(error), true);
      return;
    }
    if (!currentSession?.user?.id) {
      setGuestPrompt();
      setMessage("Log in or create an account to send this game. Your selected code and form stay saved in this browser.");
      authNotice.scrollIntoView({ behavior: "smooth", block: "nearest" });
      authLogin.focus();
      return;
    }
    const confirmed = await confirmChecklist({
      heading: resubmission ? "Before you resubmit" : "Before you submit",
      note: resubmission
        ? "The last saved version of your game replaces the one you sent before. Its review history is kept."
        : "The last saved version of your game will be sent for review.",
      source: selectedSource,
      confirmLabel: resubmission ? "Resubmit game" : "Submit game",
    });
    if (!confirmed) {
      setMessage("Nothing was sent. Your form is still filled in.");
      return;
    }
  } catch (error) {
    setMessage(friendlySubmissionError(error), true);
    return;
  }

  pending = true;
  sendButton.disabled = true;
  sendButton.textContent = "Sending…";
  setMessage("Sending your game for review…");
  try {
    const id = await createSubmission(supabase, selectedProjectId, {
      title: titleInput.value,
      description: descriptionInput.value,
      controls: controlsInput.value,
    }, selectedSource, selectedCover, { removeCover: removeExistingCover });
    if (!id) throw new Error("Submission was not confirmed by the server.");
    await projectStore.clearSubmissionDraft(draftId(ownerId));
    restoredDraft = null;
    selectedCover = null;
    existingCoverPath = null;
    removeExistingCover = false;
    showCoverPreview(null);
    setMessage(resubmission
      ? "Your updated game was resubmitted. Its existing review history is preserved."
      : "Your game was submitted! You can follow its status below.");
    authNotice.hidden = true;
    await refreshSubmissions();
    window.dispatchEvent(new CustomEvent("copper-submission-changed", {
      detail: { projectId: selectedProjectId, submissionId: id, status: "submitted" },
    }));
    submissionsGrid.scrollIntoView({ behavior: "smooth", block: "start" });
  } catch (error) {
    setMessage(friendlySubmissionError(error), true);
  } finally {
    pending = false;
    await refreshFormSubmissionAction(selectedProjectId, { showStatusMessage: false, showLookupError: !resubmission });
  }
}

async function initialize() {
  projectStore = await import("./project-store.js");
  try {
    const { data, error } = await auth.getSession();
    if (error) throw error;
    session = data.session;
    ownerId = session?.user?.id || "guest";
  } catch { session = null; ownerId = "guest"; }
  restoredDraft = await readDraft();
  await loadProjects(restoredDraft);
  if (restoredDraft) {
    formSection.hidden = false;
    setMessage("Your saved submission form is ready to continue.");
    if (restoredDraft.projectId && !localProjects.some((project) => project.id === restoredDraft.projectId)) {
      sourceNote.textContent = "This saved game is unavailable under this account. Select an available game before submitting.";
    }
  }
  if (new URLSearchParams(location.search).get("submission") === "1") formSection.hidden = false;
  if (!session) setGuestPrompt();
  document.querySelector("#open-submit-form").addEventListener("click", () => void openForm());
  window.addEventListener("copper-submit-saved-game", (event) => void openForm(event.detail?.projectId || ""));
  window.addEventListener("copper-submission-changed", () => void refreshSubmissions());
  projectSelect.addEventListener("change", async () => {
    const project = localProjects.find((item) => item.id === projectSelect.value);
    selectedProjectId = project?.id || "";
    selectedSource = project?.source || "";
    if (project) titleInput.value = project.title;
    selectedCover = project?.cover instanceof Blob ? project.cover : null;
    if (selectedCover) showCoverPreview(selectedCover, project.title);
    else if (!existingCoverPath) showCoverPreview(null);
    removeExistingCover = false;
    setMessage("");
    await refreshFormSubmissionAction(selectedProjectId);
    if (selectedProjectId !== (project?.id || "")) return;
    updateSourceNote();
    saveDraft();
  });
  form.addEventListener("input", saveDraft);
  form.addEventListener("submit", handleSubmit);
  addEventListener("pagehide", () => { void flushDraft(); });
  try {
    auth.onAuthStateChange(async (_event, nextSession) => {
      const previousOwner = ownerId;
      session = nextSession;
      ownerId = session?.user?.id || "guest";
      const submissionsRefresh = refreshSubmissions();
      if (previousOwner !== ownerId) {
        clearTimeout(draftTimer);
        selectedProjectId = "";
        selectedSource = "";
        selectedCover = null;
        showCoverPreview(null);
        titleInput.value = "";
        descriptionInput.value = "";
        controlsInput.value = "";
        restoredDraft = await readDraft();
        await loadProjects(restoredDraft);
        if (restoredDraft) formSection.hidden = false;
      }
      if (!session) setGuestPrompt();
      else authNotice.hidden = true;
      await refreshFormSubmissionAction(selectedProjectId);
      await submissionsRefresh;
    });
  } catch { /* Local project selection and draft recovery still work without auth setup. */ }
  await refreshSubmissions();
}

void initialize().catch((error) => {
  submissionsMessage.hidden = false;
  submissionsMessage.classList.add("is-error");
  submissionsMessage.textContent = `My Submissions could not be loaded: ${friendlySubmissionError(error)}`;
});
