import * as auth from "./auth.js";
import { supabase } from "./supabase-client.js";

const accessMessage = document.querySelector("#review-access-message");
const content = document.querySelector("#review-content");
const workspace = document.querySelector("#admin-workspace");
const adminTabs = [...document.querySelectorAll('.admin-tabs [role="tab"]')];
const count = document.querySelector("#review-count");
const message = document.querySelector("#review-message");
const actionSummary = document.querySelector("#review-action-summary");
const list = document.querySelector("#review-list");
const detail = document.querySelector("#review-detail");
const approvedSection = document.querySelector("#review-approved-section");
const approvedCount = document.querySelector("#review-approved-count");
const approvedMessage = document.querySelector("#review-approved-message");
const approvedList = document.querySelector("#review-approved-list");
const DEFAULT_COVER = "./site-assets/game-placeholder.svg";
const OPEN_STATUSES = ["submitted", "changes_requested"];
const APPROVED_STATUSES = ["approved", "implemented"];
const STATUS_LABELS = {
  submitted: "New submission",
  changes_requested: "Changes requested",
  approved: "Approved",
  implemented: "Implemented",
};
const HISTORY_EVENT_LABELS = {
  submitted: "Submitted",
  resubmitted: "Resubmitted",
  source_updated: "Source updated",
  metadata_updated: "Details updated",
  review_started: "Review started",
  approval_recommended: "Admin recommended approval",
  rejection_recommended: "Admin recommended rejection",
  changes_requested: "Changes requested",
  approved: "Approved",
  rejected: "Rejected",
  implemented: "Marked as implemented",
  published: "Published",
};
const ADMIN_RECOMMENDATIONS = new Set(["approve", "reject"]);

let activeSession = null;
let activeRole = null;
let generation = 0;
let roleGeneration = 0;
let currentSubmissions = [];
// Set when this page was opened from a submission card.
let linkedSubmissionId = null;
let coverUrlCache = new Map();
let creatorUsernames = new Map();

const QUEUE_COLUMNS = "id,user_id,title,description,controls,source_code,status,created_at,updated_at";

function selectAdminTab(tab) {
  if (!workspace || !["admin", "super_admin"].includes(activeRole)) return;
  if (tab.hidden || (tab.hasAttribute("data-super-admin") && activeRole !== "super_admin")) return;
  for (const candidate of adminTabs) {
    const selected = candidate === tab;
    candidate.setAttribute("aria-selected", String(selected));
    candidate.tabIndex = selected ? 0 : -1;
    document.getElementById(candidate.getAttribute("aria-controls")).hidden = !selected;
  }
  document.dispatchEvent(new CustomEvent("admin-tab", { detail: { panel: tab.getAttribute("aria-controls") } }));
}

function configureAdminWorkspace() {
  if (!workspace) return;
  const isSuperAdmin = activeRole === "super_admin";
  document.querySelector("#admin-role-label").textContent = isSuperAdmin ? "Super Admin workspace" : "Admin workspace";
  document.querySelector("#admin-role-description").textContent = isSuperAdmin
    ? "Review submissions, publish games, and manage Admins."
    : "Review submissions and send internal recommendations to Super Admins.";
  for (const tab of adminTabs) tab.hidden = tab.hasAttribute("data-super-admin") && !isSuperAdmin;
  document.dispatchEvent(new CustomEvent("admin-role", { detail: { role: activeRole } }));
  selectAdminTab(adminTabs[0]);
  workspace.hidden = Boolean(linkedSubmissionId);
}

for (const tab of adminTabs) {
  tab.addEventListener("click", () => selectAdminTab(tab));
  tab.addEventListener("keydown", (event) => {
    const visibleTabs = adminTabs.filter((candidate) => !candidate.hidden);
    const index = visibleTabs.indexOf(tab);
    let next;
    if (event.key === "ArrowRight") next = visibleTabs[(index + 1) % visibleTabs.length];
    if (event.key === "ArrowLeft") next = visibleTabs[(index - 1 + visibleTabs.length) % visibleTabs.length];
    if (event.key === "Home") next = visibleTabs[0];
    if (event.key === "End") next = visibleTabs[visibleTabs.length - 1];
    if (next) {
      event.preventDefault();
      selectAdminTab(next);
      next.focus();
    }
  });
}

// A submission's own address shows only that submission, as a full page.
function setDetailMode(on) {
  document.body.classList.toggle("is-review-detail", on);
  detail.hidden = true;
  detail.replaceChildren();
}

function isMissingCoverImageColumn(error) {
  const detail = [error?.message, error?.details, error?.hint].filter(Boolean).join(" ").toLowerCase();
  return detail.includes("cover_image_path") && /column|schema cache|does not exist|not found|could not find/.test(detail);
}

// Super Admin-only RPC: moves an approved submission to 'implemented' and records an event.
// It never publishes anything; publishing remains a manual repository operation.
async function markSubmissionImplemented(submission) {
  const { error } = await supabase.rpc("mark_submission_implemented", {
    p_submission_id: submission.id,
  });
  if (error) throw error;
}

function explainQueueLoadError(error) {
  const text = String(error?.message || "").toLowerCase();
  if (/you must be logged in|not signed in/.test(text)) return "Your session ended. Log in again to load the review queue.";
  if (/admin permissions required|super admin permissions required/.test(text)) return "Your account does not have permission to view the review queue.";
  if (!navigator.onLine || /fetch|network|offline/.test(text)) return "We couldn’t reach Copper Cloud. Check your connection and try loading the review queue again.";
  return "The review queue couldn’t be loaded. Refresh the page and try again.";
}

function setAccess(text, linkToLogin = false) {
  detail.hidden = true;
  detail.replaceChildren();
  if (workspace) workspace.hidden = true;
  accessMessage.replaceChildren();
  accessMessage.hidden = false;
  const paragraph = document.createElement("p");
  paragraph.textContent = text;
  accessMessage.append(paragraph);
  if (linkToLogin) {
    const link = document.createElement("a");
    link.className = "button button-primary button-small";
    link.href = `./auth.html?returnTo=${encodeURIComponent(location.href)}`;
    link.textContent = "Log in";
    accessMessage.append(link);
  }
  content.hidden = true;
}

function explainError(error) {
  const text = String(error?.message || "").toLowerCase();
  if (/you must be logged in|not signed in/.test(text)) return "Your session ended. Log in again to continue reviewing.";
  if (/admin permissions required|super admin permissions required/.test(text)) return "Your account does not have permission to perform that action.";
  if (/no longer open|already has a final decision|submission not found|only approved submissions/.test(text)) return "This submission changed or was closed. Refresh the queue and review the latest version.";
  if (!navigator.onLine || /fetch|network|offline/.test(text)) return "We couldn’t reach Copper Cloud. Check your connection and try again.";
  return "We couldn’t complete that review. Refresh the page and try again.";
}

function statusLabel(status) { return STATUS_LABELS[status] || "Open submission"; }
function dateLabel(value) {
  const date = new Date(value);
  return Number.isNaN(date.getTime()) ? "Date unavailable" : date.toLocaleString();
}

// Usernames come from the reviewer-only get_submission_creator_usernames RPC; profiles stay private.
function resolveCreatorLabel(submission) {
  const username = creatorUsernames.get(submission.user_id);
  if (typeof username === "string" && username.trim()) return username.trim();
  if (typeof submission.user_id === "string" && submission.user_id.trim()) {
    return `Submitter (${submission.user_id.slice(0, 8)})`;
  }
  return "Submitter";
}

async function loadCreatorUsernames(submissions) {
  const missing = [...new Set(submissions
    .map((submission) => submission.user_id)
    .filter((id) => typeof id === "string" && id && !creatorUsernames.has(id)))];
  if (!missing.length) return;
  try {
    const { data, error } = await supabase.rpc("get_submission_creator_usernames", { p_user_ids: missing });
    if (error) return; // Fall back to short submitter IDs; usernames are display-only.
    for (const row of data || []) {
      if (row?.user_id && typeof row.username === "string") creatorUsernames.set(row.user_id, row.username);
    }
  } catch {
    // Display-only lookup; keep the fallback label.
  }
}

function summarizeDescription(text, maxLength = 140) {
  const clean = String(text || "").replace(/\s+/g, " ").trim();
  if (!clean) return "No description provided.";
  return clean.length > maxLength ? `${clean.slice(0, maxLength - 1).trimEnd()}…` : clean;
}

function addDetail(container, label, value) {
  const row = document.createElement("p");
  const name = document.createElement("strong");
  name.textContent = `${label}: `;
  row.append(name, document.createTextNode(value || "Not provided"));
  container.append(row);
}

function makeField(labelText, id, tagName, maxLength, helpText) {
  const wrapper = document.createElement("div");
  wrapper.className = "review-field";
  const label = document.createElement("label");
  label.htmlFor = id;
  label.textContent = labelText;
  const field = document.createElement(tagName);
  field.id = id;
  field.maxLength = maxLength;
  field.required = true;
  if (tagName === "textarea") field.rows = 4;
  const help = document.createElement("p");
  help.className = "field-help";
  help.textContent = helpText;
  wrapper.append(label, field, help);
  return { wrapper, field };
}

async function getSignedCoverUrl(path) {
  if (!path || !supabase?.storage) return null;
  if (!coverUrlCache.has(path)) {
    const promise = supabase.storage
      .from("submission-covers")
      .createSignedUrl(path, 60)
      .then(({ data, error }) => {
        if (error) throw error;
        return data?.signedUrl || null;
      })
      .catch(() => null);
    coverUrlCache.set(path, promise);
  }
  return coverUrlCache.get(path);
}

function thumbBgUrl(src) {
  return src ? `url("${String(src).replace(/["\\]/g, "\\$&")}")` : "";
}

function attachCoverImage(img, submission, ownGeneration, bg = null) {
  img.src = DEFAULT_COVER;
  img.alt = "";
  if (bg) bg.style.backgroundImage = thumbBgUrl(DEFAULT_COVER);
  img.addEventListener("error", () => {
    img.src = DEFAULT_COVER;
    img.alt = "";
    if (bg) bg.style.backgroundImage = thumbBgUrl(DEFAULT_COVER);
  });
  if (!submission.cover_image_path) return;
  void getSignedCoverUrl(submission.cover_image_path).then((url) => {
    if (ownGeneration !== generation || !url || !img.isConnected) return;
    img.src = url;
    img.alt = `Cover image submitted for ${submission.title}`;
    if (bg) bg.style.backgroundImage = thumbBgUrl(url);
  });
}

async function loadSubmissionHistory(submission, host) {
  const loading = document.createElement("p");
  loading.textContent = "Loading submission history…";
  host.replaceChildren(loading);
  const { data, error } = await supabase.from("submission_events")
    .select("event_type,details,created_at")
    .eq("submission_id", submission.id)
    .order("created_at", { ascending: true });
  if (error) throw error;
  host.replaceChildren();
  if (!data?.length) {
    const empty = document.createElement("p");
    empty.textContent = "No submission history recorded yet.";
    host.append(empty);
    return;
  }
  const history = document.createElement("ul");
  history.className = "review-history";
  for (const item of data) {
    const entry = document.createElement("li");
    const heading = document.createElement("strong");
    heading.textContent = HISTORY_EVENT_LABELS[item.event_type] || "Submission update";
    const time = document.createElement("time");
    time.dateTime = item.created_at;
    time.textContent = dateLabel(item.created_at);
    entry.append(heading, time);
    if (item.details?.feedback) {
      const feedback = document.createElement("p");
      feedback.textContent = item.details.feedback;
      entry.append(feedback);
    }
    history.append(entry);
  }
  host.append(history);
}

function actionStatus(node, text, error = false) {
  node.textContent = text;
  node.classList.toggle("is-error", error);
}

function bindReviewerActions(form, submission, buttons, status, allowedValues, roleMode) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const recommendation = event.submitter?.value;
    if (!allowedValues.has(recommendation)) return;
    const feedback = form.querySelector("textarea").value.trim();
    if (!feedback || feedback.length > 2000) {
      const prompt = roleMode === "admin"
        ? "Add a note of 1–2,000 characters for the Super Admin."
        : "Add a note of 1–2,000 characters for the submitter.";
      actionStatus(status, prompt, true);
      form.querySelector("textarea").focus();
      return;
    }
    buttons.forEach((button) => { button.disabled = true; });
    actionStatus(status, roleMode === "admin" ? "Saving your recommendation…" : "Sending change request…");
    try {
      // Admin recommendations are internal; Super Admin change requests are official decisions.
      const { error } = roleMode === "admin"
        ? await supabase.rpc("review_submission", {
          p_submission_id: submission.id,
          p_recommendation: recommendation,
          p_feedback: feedback,
        })
        : await supabase.rpc("decide_submission", {
          p_submission_id: submission.id,
          p_decision: recommendation,
          p_feedback: feedback,
        });
      if (error) throw error;
      actionSummary.textContent = roleMode === "admin"
        ? `Recommendation saved for “${submission.title}”. Only Super Admins can view internal recommendations.`
        : `Changes requested for “${submission.title}”. The submitter can see your feedback in My Submissions.`;
      actionSummary.hidden = false;
      await refreshQueue();
    } catch (error) {
      actionStatus(status, explainError(error), true);
      buttons.forEach((button) => { button.disabled = false; });
    }
  });
}

function bindApproval(form, submission, buttons, status) {
  form.addEventListener("submit", async (event) => {
    event.preventDefault();
    const decision = event.submitter?.value;
    if (!new Set(["approve", "reject"]).has(decision)) return;
    const feedback = form.querySelector("textarea").value.trim();
    if (!feedback || feedback.length > 2000) {
      actionStatus(status, "Add a final note of 1–2,000 characters for the submitter.", true);
      form.querySelector("textarea").focus();
      return;
    }
    const prompt = decision === "approve"
      ? `Approve “${submission.title}”? This records approval but does not publish the game.`
      : `Reject “${submission.title}”? The submitter will see your final decision and note.`;
    if (!window.confirm(prompt)) return;
    buttons.forEach((button) => { button.disabled = true; });
    actionStatus(status, "Saving the final decision…");
    try {
      const { error } = await supabase.rpc("decide_submission", {
        p_submission_id: submission.id,
        p_decision: decision,
        p_feedback: feedback,
      });
      if (error) throw error;
      const decisionLabel = decision === "approve" ? "Approved" : "Rejected";
      actionStatus(status, `${decisionLabel}. The submitter can see the decision and note in My Submissions.${decision === "approve" ? " The game has not been published." : ""}`);
      actionSummary.textContent = `${decisionLabel} “${submission.title}”. The submitter can see your decision and note in My Submissions.${decision === "approve" ? " The game has not been published." : ""}`;
      actionSummary.hidden = false;
      await refreshQueue();
    } catch (error) {
      buttons.forEach((button) => { button.disabled = false; });
      actionStatus(status, explainError(error), true);
    }
  });
}

function buildAdminActions(submission) {
  const form = document.createElement("form");
  form.className = "review-action-form review-recommendation-form";
  const feedbackField = makeField(
    "Internal recommendation note for Super Admin",
    `review-feedback-${submission.id}`,
    "textarea",
    2000,
    "Required (1–2,000 characters). Visible only to Super Admins, not to the submitter.",
  );
  const actionStatusNode = document.createElement("p");
  actionStatusNode.className = "review-action-status";
  actionStatusNode.setAttribute("role", "status");
  form.append(feedbackField.wrapper);
  const buttons = [];
  for (const [value, label, className] of [
    ["approve", "Recommend approval", "button-primary"],
    ["reject", "Recommend not approved", "button-secondary"],
  ]) {
    const button = document.createElement("button");
    button.type = "submit";
    button.name = "recommendation";
    button.value = value;
    button.className = `button ${className} button-small`;
    button.textContent = label;
    buttons.push(button);
    form.append(button);
  }
  form.append(actionStatusNode);
  bindReviewerActions(form, submission, buttons, actionStatusNode, ADMIN_RECOMMENDATIONS, "admin");
  return form;
}

function buildSuperAdminActions(submission) {
  const container = document.createDocumentFragment();

  const history = document.createElement("section");
  history.className = "review-recommendations";
  const heading = document.createElement("h4");
  heading.textContent = "Submission history";
  const historyContent = document.createElement("div");
  history.append(heading, historyContent);
  container.append(history);

  void loadSubmissionHistory(submission, historyContent).catch((error) => {
    const problem = document.createElement("p");
    problem.className = "is-error";
    problem.textContent = explainError(error);
    historyContent.replaceChildren(problem);
  });

  const switcher = document.createElement("fieldset");
  switcher.className = "review-workflow-switch";
  const legend = document.createElement("legend");
  legend.textContent = "Choose review workflow";
  const optionsRow = document.createElement("div");
  optionsRow.className = "review-workflow-options";

  const radioName = `review-workflow-${submission.id}`;
  const makeRadio = (value, labelText, checked) => {
    const label = document.createElement("label");
    label.className = "review-workflow-option";
    const input = document.createElement("input");
    input.type = "radio";
    input.name = radioName;
    input.value = value;
    input.checked = checked;
    label.append(input, document.createTextNode(labelText));
    return { label, input };
  };

  const changesOption = makeRadio("request_changes", "Request changes", true);
  const decisionOption = makeRadio("decision", "Approve / Reject", false);
  optionsRow.append(changesOption.label, decisionOption.label);
  switcher.append(legend, optionsRow);
  container.append(switcher);

  const changesForm = document.createElement("form");
  changesForm.className = "review-action-form review-recommendation-form";
  const changesField = makeField(
    "Feedback for submitter",
    `review-feedback-${submission.id}`,
    "textarea",
    2000,
    "Required (1–2,000 characters). Explain what the submitter should update before resubmitting.",
  );
  const changesStatus = document.createElement("p");
  changesStatus.className = "review-action-status";
  changesStatus.setAttribute("role", "status");
  const requestChangesBtn = document.createElement("button");
  requestChangesBtn.type = "submit";
  requestChangesBtn.name = "recommendation";
  requestChangesBtn.value = "request_changes";
  requestChangesBtn.className = "button button-primary button-small";
  requestChangesBtn.textContent = "Request changes";
  changesForm.append(changesField.wrapper, requestChangesBtn, changesStatus);
  bindReviewerActions(changesForm, submission, [requestChangesBtn], changesStatus, new Set(["request_changes"]), "super_admin");

  const finalForm = document.createElement("form");
  finalForm.className = "review-action-form review-final-form";
  finalForm.hidden = true;
  const finalField = makeField(
    "Final decision note for submitter",
    `final-feedback-${submission.id}`,
    "textarea",
    2000,
    "Required for either final decision (1–2,000 characters).",
  );
  const decisionStatus = document.createElement("p");
  decisionStatus.className = "review-action-status";
  decisionStatus.setAttribute("role", "status");
  const approve = document.createElement("button");
  approve.type = "submit";
  approve.value = "approve";
  approve.className = "button button-primary button-small";
  approve.textContent = "Approve game";
  const reject = document.createElement("button");
  reject.type = "submit";
  reject.value = "reject";
  reject.className = "button button-secondary button-small";
  reject.textContent = "Reject game";
  finalForm.append(finalField.wrapper, approve, reject, decisionStatus);
  bindApproval(finalForm, submission, [approve, reject], decisionStatus);

  const syncWorkflow = () => {
    const isDecision = decisionOption.input.checked;
    changesForm.hidden = isDecision;
    finalForm.hidden = !isDecision;
  };
  changesOption.input.addEventListener("change", syncWorkflow);
  decisionOption.input.addEventListener("change", syncWorkflow);

  container.append(changesForm, finalForm);
  return container;
}

function buildApprovedActions(submission) {
  const container = document.createDocumentFragment();

  const history = document.createElement("section");
  history.className = "review-recommendations";
  const heading = document.createElement("h4");
  heading.textContent = "Submission history";
  const historyContent = document.createElement("div");
  history.append(heading, historyContent);
  container.append(history);

  void loadSubmissionHistory(submission, historyContent).catch((error) => {
    const problem = document.createElement("p");
    problem.className = "is-error";
    problem.textContent = explainError(error);
    historyContent.replaceChildren(problem);
  });

  if (submission.status === "approved") {
    const form = document.createElement("div");
    form.className = "review-action-form review-implemented-form";
    const implementedButton = document.createElement("button");
    implementedButton.type = "button";
    implementedButton.className = "button button-primary button-small";
    implementedButton.textContent = "Implemented";
    const statusNode = document.createElement("p");
    statusNode.className = "review-action-status";
    statusNode.setAttribute("role", "status");
    implementedButton.addEventListener("click", async () => {
      if (implementedButton.disabled) return;
      implementedButton.disabled = true;
      actionStatus(statusNode, "Marking as implemented…");
      try {
        await markSubmissionImplemented(submission);
        actionSummary.textContent = `Marked “${submission.title}” as implemented.`;
        actionSummary.hidden = false;
        await refreshQueue();
      } catch (error) {
        implementedButton.disabled = false;
        actionStatus(statusNode, explainError(error), true);
      }
    });
    form.append(implementedButton, statusNode);
    container.append(form);
  }

  const publishButton = document.createElement("button");
  publishButton.type = "button";
  publishButton.className = "button button-secondary button-small";
  publishButton.textContent = "Open in Publish games";
  publishButton.addEventListener("click", () => {
    location.href = `./review-submissions.html?publish=${encodeURIComponent(submission.id)}`;
  });
  container.append(publishButton);

  return container;
}

function renderSubmissionDetail(submission, ownGeneration) {
  const wrapper = document.createElement("div");
  wrapper.className = "review-detail-inner";
  wrapper.dataset.submissionId = submission.id;

  const header = document.createElement("div");
  header.className = "review-detail-header";
  const titleGroup = document.createElement("div");
  titleGroup.className = "review-detail-title-group";
  const title = document.createElement("h1");
  title.id = "review-detail-title";
  title.textContent = submission.title;
  const meta = document.createElement("div");
  meta.className = "review-detail-meta";
  const status = document.createElement("span");
  status.className = `submission-status submission-status-${submission.status}`;
  status.textContent = statusLabel(submission.status);
  const creator = document.createElement("span");
  creator.textContent = `By ${resolveCreatorLabel(submission)}`;
  const timestamp = document.createElement("time");
  timestamp.dateTime = submission.created_at;
  timestamp.textContent = `Submitted ${dateLabel(submission.created_at)}`;
  meta.append(status, creator, timestamp);
  titleGroup.append(title, meta);

  const back = document.createElement("a");
  back.className = "button button-secondary button-small review-detail-back";
  back.href = "./review-submissions.html";
  back.textContent = "All submissions";
  header.append(titleGroup, back);

  const body = document.createElement("div");
  body.className = "review-card-body";
  const coverFrame = document.createElement("div");
  coverFrame.className = "game-thumb review-cover-frame";
  const cover = document.createElement("img");
  cover.className = "review-cover";
  const coverBg = document.createElement("span");
  coverBg.className = "game-thumb-bg";
  coverBg.setAttribute("aria-hidden", "true");
  attachCoverImage(cover, submission, ownGeneration, coverBg);
  coverFrame.append(cover, coverBg);
  body.append(coverFrame);
  addDetail(body, "Description", submission.description);
  addDetail(body, "Controls", submission.controls);
  addDetail(body, "Last updated", dateLabel(submission.updated_at));

  const source = document.createElement("details");
  source.className = "review-source";
  const sourceSummary = document.createElement("summary");
  sourceSummary.textContent = "View Python source (read only)";
  const code = document.createElement("pre");
  code.className = "review-code";
  code.tabIndex = 0;
  code.setAttribute("aria-label", `Read-only source code for ${submission.title}`);
  code.textContent = submission.source_code;
  source.append(sourceSummary);
  if (activeRole === "super_admin") {
    const copyButton = document.createElement("button");
    copyButton.type = "button";
    copyButton.className = "button button-secondary button-small review-copy-source";
    copyButton.textContent = "Copy source code";
    copyButton.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(submission.source_code);
        copyButton.textContent = "Copied";
      } catch {
        copyButton.textContent = "Copy unavailable";
      }
      copyButton.disabled = true;
      setTimeout(() => { if (copyButton.isConnected) { copyButton.disabled = false; copyButton.textContent = "Copy source code"; } }, 1800);
    });
    source.append(copyButton);
  }
  source.append(code);

  const actions = document.createElement("div");
  actions.className = "review-action-panel";
  if (activeRole === "super_admin") {
    actions.append(APPROVED_STATUSES.includes(submission.status)
      ? buildApprovedActions(submission)
      : buildSuperAdminActions(submission));
  } else if (activeRole === "admin") {
    actions.append(buildAdminActions(submission));
  }

  wrapper.append(header, body, source, actions);
  return wrapper;
}

function showSubmissionDetail(submission) {
  if (submission) {
    document.title = `${submission.title} — Copper Cloud`;
    detail.replaceChildren(renderSubmissionDetail(submission, generation));
  } else {
    const note = document.createElement("p");
    note.className = "empty-state";
    note.textContent = message.classList.contains("is-error") ? message.textContent : "This submission is not waiting for review. It may already have a final decision. ";
    const back = document.createElement("a");
    back.href = "./review-submissions.html";
    back.textContent = "See all submissions";
    note.append(document.createElement("br"), back);
    detail.replaceChildren(note);
  }
  detail.hidden = false;
}

function renderSubmissionCard(submission, ownGeneration) {
  const card = document.createElement("article");
  card.className = "review-card";
  card.dataset.submissionId = submission.id;

  const trigger = document.createElement("a");
  trigger.href = `./review-submissions.html?submission=${encodeURIComponent(submission.id)}`;
  trigger.target = "_blank";
  trigger.rel = "noopener";
  trigger.className = "review-card-trigger";
  trigger.setAttribute("aria-label", `Review ${submission.title} (opens in a new tab)`);

  const coverWrap = document.createElement("div");
  coverWrap.className = "review-card-cover game-thumb";
  const cover = document.createElement("img");
  cover.loading = "lazy";
  const coverBg = document.createElement("span");
  coverBg.className = "game-thumb-bg";
  coverBg.setAttribute("aria-hidden", "true");
  attachCoverImage(cover, submission, ownGeneration, coverBg);
  coverWrap.append(cover, coverBg);

  const cardContent = document.createElement("div");
  cardContent.className = "review-card-content";

  const top = document.createElement("div");
  top.className = "review-card-heading";
  const title = document.createElement("h3");
  title.textContent = submission.title;
  const status = document.createElement("span");
  status.className = `submission-status submission-status-${submission.status}`;
  status.textContent = statusLabel(submission.status);
  top.append(title, status);

  const creator = document.createElement("p");
  creator.className = "review-card-creator";
  creator.textContent = `By ${resolveCreatorLabel(submission)}`;

  const summary = document.createElement("p");
  summary.className = "review-card-summary";
  summary.textContent = summarizeDescription(submission.description);

  const timestamp = document.createElement("time");
  timestamp.dateTime = submission.created_at;
  timestamp.textContent = `Submitted ${dateLabel(submission.created_at)}`;

  cardContent.append(top, creator, summary, timestamp);
  trigger.append(coverWrap, cardContent);
  card.append(trigger);
  return card;
}

async function refreshApprovedSection(ownGeneration) {
  if (!approvedSection || !approvedList) return [];
  if (activeRole !== "super_admin") {
    approvedSection.hidden = true;
    approvedList.replaceChildren();
    return [];
  }
  approvedSection.hidden = false;
  approvedList.replaceChildren();
  if (approvedMessage) {
    approvedMessage.hidden = false;
    approvedMessage.classList.remove("is-error");
    approvedMessage.textContent = "Loading approved submissions…";
  }
  try {
    let result = await supabase.from("game_submissions")
      .select(`${QUEUE_COLUMNS},cover_image_path`)
      .in("status", APPROVED_STATUSES)
      .order("updated_at", { ascending: false });
    if (result.error && isMissingCoverImageColumn(result.error)) {
      result = await supabase.from("game_submissions")
        .select(QUEUE_COLUMNS)
        .in("status", APPROVED_STATUSES)
        .order("updated_at", { ascending: false });
    }
    const { data, error } = result;
    if (error) throw error;
    if (ownGeneration !== generation) return [];
    const approved = data || [];
    if (approvedCount) {
      approvedCount.textContent = `${approved.length} ${approved.length === 1 ? "approved game" : "approved games"}`;
    }
    if (!approved.length) {
      if (approvedMessage) approvedMessage.textContent = "No approved submissions yet.";
      return [];
    }
    await loadCreatorUsernames(approved);
    if (ownGeneration !== generation) return [];
    if (approvedMessage) approvedMessage.hidden = true;
    for (const submission of approved) approvedList.append(renderSubmissionCard(submission, ownGeneration));
    return approved;
  } catch (error) {
    if (ownGeneration !== generation) return [];
    if (approvedMessage) {
      approvedMessage.hidden = false;
      approvedMessage.classList.add("is-error");
      approvedMessage.textContent = explainQueueLoadError(error);
    }
    if (approvedCount) approvedCount.textContent = "Approved submissions could not be loaded";
    return [];
  }
}

async function refreshQueue() {
  const ownGeneration = ++generation;
  coverUrlCache = new Map();
  list.replaceChildren();
  message.hidden = false;
  message.classList.remove("is-error");
  message.textContent = "Loading open submissions…";
  const approvedPromise = refreshApprovedSection(ownGeneration);
  let openSubmissions = [];
  try {
    let result = await supabase.from("game_submissions")
      .select(`${QUEUE_COLUMNS},cover_image_path`)
      .in("status", OPEN_STATUSES)
      .order("created_at", { ascending: true });
    if (result.error && isMissingCoverImageColumn(result.error)) {
      result = await supabase.from("game_submissions")
        .select(QUEUE_COLUMNS)
        .in("status", OPEN_STATUSES)
        .order("created_at", { ascending: true });
    }
    const { data, error } = result;
    if (error) throw error;
    if (ownGeneration !== generation) return;
    openSubmissions = data || [];
    currentSubmissions = openSubmissions;
    count.textContent = `${openSubmissions.length} ${openSubmissions.length === 1 ? "submission" : "submissions"} awaiting a decision`;
    if (!openSubmissions.length) {
      message.textContent = "There are no open submissions right now.";
    } else {
      await loadCreatorUsernames(openSubmissions);
      if (ownGeneration !== generation) return;
      message.hidden = true;
      for (const submission of openSubmissions) list.append(renderSubmissionCard(submission, ownGeneration));
    }
  } catch (error) {
    if (ownGeneration !== generation) return;
    message.classList.add("is-error");
    message.textContent = explainQueueLoadError(error);
    count.textContent = "The review queue could not be loaded";
  }
  const approvedSubmissions = await approvedPromise;
  if (ownGeneration !== generation) return;
  if (linkedSubmissionId) {
    showSubmissionDetail([...openSubmissions, ...approvedSubmissions].find((item) => item.id === linkedSubmissionId));
  }
}

async function loadRole(session) {
  const ownRoleGeneration = ++roleGeneration;
  activeSession = session;
  activeRole = null;
  linkedSubmissionId = new URLSearchParams(location.search).get("submission");
  setDetailMode(Boolean(linkedSubmissionId));
  if (workspace) {
    workspace.hidden = true;
    for (const tab of adminTabs) {
      if (tab.hasAttribute("data-super-admin")) tab.hidden = true;
      document.getElementById(tab.getAttribute("aria-controls")).hidden = true;
    }
  }
  document.dispatchEvent(new CustomEvent("admin-role", { detail: { role: null } }));
  currentSubmissions = [];
  creatorUsernames = new Map();
  generation++;
  list.replaceChildren();
  if (approvedSection) approvedSection.hidden = true;
  if (approvedList) approvedList.replaceChildren();
  count.textContent = "";
  message.hidden = true;
  if (session?.user?.id) setAccess("Checking reviewer permissions…");
  if (!session?.user?.id) {
    setAccess("Log in with an admin or super-admin account to review game submissions.", true);
    return;
  }
  const { data, error } = await auth.getProfile(session.user.id);
  if (ownRoleGeneration !== roleGeneration) return;
  if (error || !data) {
    setAccess("We couldn’t verify your reviewer permissions. Refresh the page or log in again.");
    return;
  }
  if (!["admin", "super_admin"].includes(data.role)) {
    setAccess("This page is for admins and super admins. Your account can still use Game Studio and My Games.");
    return;
  }
  activeRole = data.role;
  accessMessage.hidden = true;
  content.hidden = false;
  configureAdminWorkspace();
  if (!linkedSubmissionId && new URLSearchParams(location.search).has("publish")) selectAdminTab(document.querySelector("#admin-tab-publish"));
  await refreshQueue();
}

// Decisions are made in other tabs, so update the list on returning to this one.
document.addEventListener("visibilitychange", () => {
  if (document.visibilityState === "visible" && activeRole && !linkedSubmissionId) void refreshQueue();
});
document.addEventListener("admin-published", () => { void refreshQueue(); });

async function initialize() {
  setDetailMode(new URLSearchParams(location.search).has("submission"));
  if (!supabase) {
    setAccess("Reviewer tools are unavailable because sign-in is not configured.");
    return;
  }
  const { data, error } = await auth.getSession();
  if (error) {
    setAccess("We couldn’t check your account. Check your connection and refresh the page.");
    return;
  }
  await loadRole(data.session);
  auth.onAuthStateChange((_event, session) => {
    if (session?.user?.id !== activeSession?.user?.id) {
      activeRole = null;
      void loadRole(session);
    }
  });
}

void initialize().catch(() => setAccess("Reviewer tools could not be loaded. Refresh the page and try again."));
