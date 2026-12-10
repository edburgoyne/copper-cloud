export const MAX_SOURCE_BYTES = 5 * 1024 * 1024;
export const MAX_COVER_BYTES = 3 * 1024 * 1024;
const COVER_BUCKET = "submission-covers";

const SUBMISSION_ACTIONS = {
  submitted: { projectLabel: "Update / Resubmit", formLabel: "Update / Resubmit", disabled: false },
  changes_requested: { projectLabel: "Revise and Resubmit", formLabel: "Revise and Resubmit", disabled: false },
  rejected: { projectLabel: "Revise and Resubmit", formLabel: "Revise and Resubmit", disabled: false },
  // Approved and implemented games can be resubmitted; they return to the review queue.
  // Resubmission never changes the published arcade.
  approved: { projectLabel: "Update / Resubmit", formLabel: "Update / Resubmit", disabled: false },
  implemented: { projectLabel: "Update / Resubmit", formLabel: "Update / Resubmit", disabled: false },
};
const NO_SUBMISSION_ACTION = { projectLabel: "Submit Game", formLabel: "Submit for review", disabled: false };
const UNAVAILABLE_SUBMISSION_ACTION = { projectLabel: "Submission status unavailable", formLabel: "Submission status unavailable", disabled: true };
const CHECKING_SUBMISSION_ACTION = { projectLabel: "Checking submission status…", formLabel: "Checking submission status…", disabled: true };

export function getSubmissionAction(status, { checking = false, lookupFailed = false } = {}) {
  if (checking) return CHECKING_SUBMISSION_ACTION;
  if (lookupFailed) return UNAVAILABLE_SUBMISSION_ACTION;
  if (status == null) return NO_SUBMISSION_ACTION;
  return Object.prototype.hasOwnProperty.call(SUBMISSION_ACTIONS, status)
    ? SUBMISSION_ACTIONS[status]
    : UNAVAILABLE_SUBMISSION_ACTION;
}

export function uniqueSubmissionsById(submissions) {
  const unique = new Map();
  for (const submission of submissions || []) {
    if (submission?.id && !unique.has(submission.id)) unique.set(submission.id, submission);
  }
  return [...unique.values()];
}

function inputError(message) {
  const error = new Error(message);
  error.name = "SubmissionValidationError";
  return error;
}

export function validateSubmission({ title, description, controls }, sourceCode) {
  const clean = {
    title: typeof title === "string" ? title.trim() : "",
    description: typeof description === "string" ? description.trim() : "",
    controls: typeof controls === "string" ? controls.trim() : "",
  };
  if (clean.title.length < 3 || clean.title.length > 100) throw inputError("Title must be 3–100 characters long.");
  if (!clean.description || clean.description.length > 2000) throw inputError("Add a description of up to 2,000 characters.");
  if (!clean.controls || clean.controls.length > 1000) throw inputError("Add controls of up to 1,000 characters.");
  if (typeof sourceCode !== "string" || !sourceCode || new TextEncoder().encode(sourceCode).byteLength > MAX_SOURCE_BYTES) {
    throw inputError("Choose a saved game with Python source no larger than 5 MiB.");
  }
  return clean;
}

export function friendlySubmissionError(error) {
  const message = String(error?.message || "").toLowerCase();
  if (error?.name === "SubmissionValidationError") return error.message;
  if (/choose a saved game first|no saved project selected/.test(message)) return "Choose one of your saved games before submitting.";
  if (/already have three open|three open game submissions/.test(message)) {
    return "You already have 3 games waiting for review. Wait for a decision or update one before submitting another.";
  }
  if (/cannot be resubmitted|approved and finalized|approved submissions are finalized/.test(message)) {
    return "This game can't be resubmitted right now. Reload the page and try again.";
  }
  if (/submission changed; refresh/.test(message)) {
    return "This submission changed since you opened the form. Reload the page and try again.";
  }
  if (/no longer available/.test(message)) return "That saved game is no longer available. Choose it again from My Games.";
  if (/cover image is unavailable/.test(message)) {
    return "The cover image couldn't be used. Choose the image again and try again.";
  }
  if (/not linked to this project/.test(message)) {
    return "This submission isn't linked to the selected saved game, so it can't be resubmitted from here.";
  }
  if (/already has a submission/.test(message)) {
    return "This saved game already has a submission. Reload the page to resubmit it.";
  }
  if (/saved project is required/.test(message)) return "Choose one of your saved games before submitting.";
  if (/replacement cover image or cover removal/.test(message)) return "Choose either a new cover image or cover removal, not both.";
  if (/must be logged in|not signed in|session/.test(message)) return "Log in to submit a game. Your form is saved here.";
  if (/fetch|network|offline|failed to reach/.test(message) || !navigator.onLine) {
    return "We couldn’t reach Copper Cloud. Check your connection and try again.";
  }
  return "We couldn’t submit this game right now. Please try again in a moment.";
}

// Used when checking whether a saved game already has a submission, before anything is sent.
export function friendlyLookupError(error) {
  const message = String(error?.message || "").toLowerCase();
  if (/fetch|network|offline|failed to reach/.test(message) || !navigator.onLine) {
    return "We couldn’t reach Copper Cloud to check whether this game was already submitted. Check your connection and try again.";
  }
  return "We couldn’t check whether this game was already submitted. Reload the page and try again before submitting.";
}

function coverExtension(file) {
  const extensions = { "image/png": "png", "image/jpeg": "jpg", "image/webp": "webp" };
  if (!file || !extensions[file.type] || file.size < 1 || file.size > MAX_COVER_BYTES) {
    throw inputError("Choose a PNG, JPEG, or WebP cover image no larger than 3 MiB.");
  }
  return extensions[file.type];
}

export async function signedCoverUrl(client, path) {
  if (!client || !path) return null;
  const { data, error } = await client.storage.from(COVER_BUCKET).createSignedUrl(path, 60);
  if (error) throw error;
  return data?.signedUrl || null;
}

export async function removeCover(client, path) {
  if (!client || !path) return;
  const { error } = await client.storage.from(COVER_BUCKET).remove([path]);
  if (error) throw error;
}

// true: the submission references the path; false: it clearly does not; null: could not tell.
async function coverIsReferenced(client, userId, projectId, path) {
  try {
    const { data, error } = await client.from("game_submissions")
      .select("cover_image_path").eq("user_id", userId).eq("source_project_id", projectId).maybeSingle();
    if (error) return null;
    return data?.cover_image_path === path;
  } catch { return null; }
}

export async function createSubmission(client, projectId, fields, sourceCode, coverFile = null, { removeCover: shouldRemoveCover = false } = {}) {
  if (!client) throw new Error("Submission is temporarily unavailable. Please try again later.");
  const { data: sessionData, error: sessionError } = await client.auth.getSession();
  if (sessionError) throw sessionError;
  const userId = sessionData.session?.user?.id;
  if (!userId) throw new Error("You must be logged in to submit a game.");
  const clean = validateSubmission(fields, sourceCode);
  if (!projectId) throw inputError("Choose a saved project before submitting.");
  if (coverFile && shouldRemoveCover) throw inputError("Choose either a new cover image or cover removal, not both.");
  const { data: existing, error: lookupError } = await client.from("game_submissions")
    .select("id,status,cover_image_path,updated_at").eq("user_id", userId).eq("source_project_id", projectId).maybeSingle();
  if (lookupError) throw lookupError;
  let path = null;
  if (coverFile) {
    const extension = coverExtension(coverFile);
    const objectId = globalThis.crypto?.randomUUID?.();
    if (!objectId) throw new Error("Secure cover uploads are unavailable in this browser. Try a modern browser over HTTPS.");
    path = `${userId}/${objectId}.${extension}`;
    const { error } = await client.storage.from(COVER_BUCKET).upload(path, coverFile, {
      contentType: coverFile.type,
      cacheControl: "3600",
      upsert: false,
    });
    if (error) throw error;
  }
  try {
    const { data, error } = await client.rpc(existing ? "resubmit_game" : "submit_game", existing ? {
      p_submission_id: existing.id,
      p_project_id: projectId,
      p_expected_updated_at: existing.updated_at,
      p_title: clean.title,
      p_description: clean.description,
      p_controls: clean.controls,
      p_source_code: sourceCode,
      p_cover_image_path: path,
      p_remove_cover: Boolean(shouldRemoveCover),
    } : {
      p_title: clean.title,
      p_description: clean.description,
      p_controls: clean.controls,
      p_source_code: sourceCode,
      p_cover_image_path: path,
      p_project_id: projectId,
    });
    if (error) throw error;
    // The RPC keeps the existing cover unless it was replaced or explicitly removed.
    if (existing?.cover_image_path && ((path && existing.cover_image_path !== path) || (!path && shouldRemoveCover))) {
      try { await removeCover(client, existing.cover_image_path); } catch { /* Retired cover cleanup is best effort after commit. */ }
    }
    return data;
  } catch (error) {
    // Delete the new cover only when the submission clearly does not reference it. If the RPC committed but the
    // response was lost, or the check itself fails, keep the object: an orphan is safer than a dangling reference.
    if (path && await coverIsReferenced(client, userId, projectId, path) === false) {
      try { await removeCover(client, path); } catch { /* A failed submission must not block best-effort cleanup. */ }
    }
    throw error;
  }
}

export async function listUserSubmissions(client, userId) {
  if (!client || !userId) return [];
  const { data, error } = await client.from("game_submissions")
    .select("id,user_id,title,description,controls,status,created_at,updated_at,cover_image_path,source_project_id")
    .eq("user_id", userId)
    .order("created_at", { ascending: false });
  if (error) throw error;
  return data || [];
}

export async function getSubmissionFeedback(client, submissionId) {
  const { data, error } = await client.rpc("get_submission_feedback", {
    p_submission_id: submissionId,
  });
  if (error) throw error;
  return data || [];
}
