import * as cloud from "./cloud-projects.js";

const DATABASE_NAME = "copper-cloud-projects";
const DATABASE_VERSION = 2;
const PROJECTS_STORE = "projects";
const DRAFTS_STORE = "drafts";
const RECOVERY_KEY = "copper-cloud-studio-recovery-v1";
const MAX_SOURCE_BYTES = 5 * 1024 * 1024;
const migrations = new Map();

// Moves games saved in this browser to the signed-in account. Each game is moved on
// its own, so one problem never blocks the rest, and a local copy is deleted only
// after the cloud copy is confirmed. Resolves to a list of problems.
async function moveLocalProjects(ownerId) {
  const problems = [];
  let localProjects = [];
  try {
    localProjects = [...await listLocalProjects(ownerId), ...await listLocalProjects("guest")];
  } catch (error) {
    return [error.message];
  }
  for (const project of localProjects) {
    try {
      await cloud.migrate(project, ownerId);
      const unchanged = await transact("readwrite", (store, setValue) => {
        const request = store.get(project.id);
        request.onsuccess = () => {
          const current = request.result;
          if (!current) { setValue(true); return; }
          const same = current.updatedAt === project.updatedAt && current.title === project.title && current.source === project.source;
          if (same) store.delete(project.id);
          setValue(same);
        };
      });
      if (!unchanged) problems.push(`“${project.title}” changed while it was being moved. Reload the page to try again.`);
    } catch (error) {
      problems.push(error.message.includes(project.title) ? error.message : `“${project.title}”: ${error.message}`);
    }
  }
  // Carry over unsaved editor work, unless the account already has its own draft.
  const draft = await readRecovery("guest");
  if (draft && !await readRecovery(ownerId) && await writeRecovery(draft.source, ownerId)) await clearRecovery("guest");
  return problems;
}

async function migrateLocalProjects(ownerId) {
  if (ownerId === "guest") return [];
  if (!migrations.has(ownerId)) {
    migrations.set(ownerId, moveLocalProjects(ownerId).finally(() => migrations.delete(ownerId)));
  }
  return migrations.get(ownerId);
}

export async function migrateProjects(ownerId) { return migrateLocalProjects(ownerId); }

function openDatabase() {
  if (!globalThis.indexedDB) {
    return Promise.reject(new Error("This browser does not provide local project storage."));
  }
  return new Promise((resolve, reject) => {
    let request;
    try {
      request = indexedDB.open(DATABASE_NAME, DATABASE_VERSION);
    } catch (error) {
      reject(storageError(error));
      return;
    }
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(PROJECTS_STORE)) {
        const store = database.createObjectStore(PROJECTS_STORE, { keyPath: "id" });
        store.createIndex("updatedAt", "updatedAt", { unique: false });
      }
      if (!database.objectStoreNames.contains(DRAFTS_STORE)) database.createObjectStore(DRAFTS_STORE, { keyPath: "key" });
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () => reject(storageError(request.error));
    request.onblocked = () => reject(new Error("Project storage is busy in another tab. Close the other Copper Cloud tab and try again."));
  });
}

function storageError(error) {
  if (error?.name === "QuotaExceededError") {
    return new Error("The browser is out of storage space. Export an important project and try again.");
  }
  if (error?.name === "SecurityError") {
    return new Error("The browser blocked local project storage. Check its privacy settings and try again.");
  }
  return new Error(error?.message || "Local project storage is unavailable in this browser.");
}

async function transact(mode, action, storeName = PROJECTS_STORE) {
  const database = await openDatabase();
  return new Promise((resolve, reject) => {
    let transaction;
    let value;
    let hasValue = false;
    let actionError = null;
    try {
      transaction = database.transaction(storeName, mode);
      const store = transaction.objectStore(storeName);
      action(store, (result) => { value = result; hasValue = true; }, (error) => { actionError = error; });
    } catch (error) {
      database.close();
      reject(storageError(error));
      return;
    }
    transaction.oncomplete = () => {
      database.close();
      resolve(hasValue ? value : undefined);
    };
    transaction.onerror = () => {
      database.close();
      reject(actionError || storageError(transaction.error));
    };
    transaction.onabort = () => {
      database.close();
      reject(actionError || storageError(transaction.error));
    };
  });
}

function validateTitle(title) {
  if (typeof title !== "string" || !title.trim()) throw new Error("Give this game a name before saving.");
  const clean = title.trim();
  if (clean.length < 3) throw new Error("Game names must be at least 3 characters long.");
  if (clean.length > 100) throw new Error("Game names must be 100 characters or fewer.");
  return clean;
}

function validateSource(source) {
  if (typeof source !== "string") throw new Error("Game source must be text.");
  if (new TextEncoder().encode(source).byteLength > MAX_SOURCE_BYTES) {
    throw new Error("This game is larger than the 5 MiB source limit.");
  }
  return source;
}

function newId() {
  if (globalThis.crypto?.randomUUID) return crypto.randomUUID();
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  const hex = [...bytes].map((part) => part.toString(16).padStart(2, "0")).join("");
  return `${hex.slice(0, 8)}-${hex.slice(8, 12)}-${hex.slice(12, 16)}-${hex.slice(16, 20)}-${hex.slice(20)}`;
}

export async function createProject({ title, source, ownerId = "guest" }) {
  const now = new Date().toISOString();
  const project = {
    id: newId(),
    ownerId,
    title: validateTitle(title),
    source: validateSource(source),
    createdAt: now,
    updatedAt: now,
  };
  if (ownerId !== "guest") {
    await migrateLocalProjects(ownerId);
    return cloud.create(project);
  }
  await transact("readwrite", (store) => store.add(project));
  return project;
}

export async function getProject(id, ownerId = "guest") {
  if (typeof id !== "string" || !id) return null;
  if (ownerId !== "guest") {
    await migrateLocalProjects(ownerId);
    return cloud.get(id, ownerId);
  }
  return transact("readonly", (store, setValue) => {
    const request = store.get(id);
    request.onsuccess = () => setValue(request.result && (request.result.ownerId || "guest") === ownerId ? request.result : null);
  });
}

async function listLocalProjects(ownerId = "guest") {
  const projects = await transact("readonly", (store, setValue) => {
    const request = store.getAll();
    request.onsuccess = () => setValue(request.result || []);
  });
  return projects.filter((project) => (project.ownerId || "guest") === ownerId)
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}

export async function listProjects(ownerId = "guest") {
  if (ownerId === "guest") return listLocalProjects(ownerId);
  await migrateLocalProjects(ownerId);
  return cloud.list(ownerId);
}

export async function updateProject(id, source, ownerId = "guest", expectedUpdatedAt = null) {
  validateSource(source);
  if (ownerId !== "guest") {
    await migrateLocalProjects(ownerId);
    return cloud.update(id, ownerId, { source }, expectedUpdatedAt);
  }
  return transact("readwrite", (store, setValue, fail) => {
    const request = store.get(id);
    request.onsuccess = () => {
      if (!request.result || (request.result.ownerId || "guest") !== ownerId) {
        fail(new Error("This saved game was removed in another tab. Export your changes before leaving."));
        store.transaction.abort();
        return;
      }
      const project = { ...request.result, source, updatedAt: new Date().toISOString() };
      const put = store.put(project);
      put.onsuccess = () => setValue(project);
    };
  });
}

export async function renameProject(id, title, ownerId = "guest", expectedUpdatedAt = null) {
  const cleanTitle = validateTitle(title);
  if (ownerId !== "guest") {
    await migrateLocalProjects(ownerId);
    return cloud.update(id, ownerId, { title: cleanTitle }, expectedUpdatedAt);
  }
  return transact("readwrite", (store, setValue, fail) => {
    const request = store.get(id);
    request.onsuccess = () => {
      if (!request.result || (request.result.ownerId || "guest") !== ownerId) {
        fail(new Error("This saved game was removed in another tab."));
        store.transaction.abort();
        return;
      }
      const project = { ...request.result, title: cleanTitle, updatedAt: new Date().toISOString() };
      const put = store.put(project);
      put.onsuccess = () => setValue(project);
    };
  });
}

const COVER_TYPES = ["image/png", "image/jpeg", "image/webp"];
const MAX_COVER_BYTES = 3 * 1024 * 1024;
const COVER_WIDTH = 1280;
const COVER_HEIGHT = 720;

async function decodeImageSource(blob) {
  if (typeof globalThis.createImageBitmap === "function") {
    const bitmap = await createImageBitmap(blob);
    return {
      source: bitmap,
      width: bitmap.width,
      height: bitmap.height,
      cleanup: () => bitmap.close?.(),
    };
  }
  if (typeof Image === "undefined" || typeof URL?.createObjectURL !== "function") return null;
  const objectUrl = URL.createObjectURL(blob);
  try {
    const image = await new Promise((resolve, reject) => {
      const node = new Image();
      node.onload = () => resolve(node);
      node.onerror = () => reject(new Error("Could not decode cover image."));
      node.src = objectUrl;
    });
    return {
      source: image,
      width: image.naturalWidth || image.width,
      height: image.naturalHeight || image.height,
      cleanup: () => URL.revokeObjectURL(objectUrl),
    };
  } catch (error) {
    URL.revokeObjectURL(objectUrl);
    throw error;
  }
}

function canvasToBlob(canvas, type, quality) {
  return new Promise((resolve) => {
    canvas.toBlob((result) => resolve(result), type, quality);
  });
}

export async function normalizeCoverImage(blob) {
  if (!(blob instanceof Blob) || !COVER_TYPES.includes(blob.type)) return blob;
  if (typeof document === "undefined" || typeof document.createElement !== "function") return blob;
  let decoded;
  try {
    decoded = await decodeImageSource(blob);
  } catch {
    return blob;
  }
  if (!decoded || !decoded.width || !decoded.height) {
    decoded?.cleanup?.();
    return blob;
  }
  try {
    const canvas = document.createElement("canvas");
    canvas.width = COVER_WIDTH;
    canvas.height = COVER_HEIGHT;
    const ctx = canvas.getContext?.("2d");
    if (!ctx) return blob;

    ctx.fillStyle = "#121215";
    ctx.fillRect(0, 0, COVER_WIDTH, COVER_HEIGHT);

    const { source, width: srcW, height: srcH } = decoded;
    if (Math.abs(srcW / srcH - COVER_WIDTH / COVER_HEIGHT) > 0.01) {
      const overscan = 28;
      const coverScale = Math.max((COVER_WIDTH + overscan * 2) / srcW, (COVER_HEIGHT + overscan * 2) / srcH);
      const bgW = srcW * coverScale;
      const bgH = srcH * coverScale;
      ctx.save();
      if ("filter" in ctx) ctx.filter = "blur(24px) brightness(0.45)";
      ctx.drawImage(source, (COVER_WIDTH - bgW) / 2, (COVER_HEIGHT - bgH) / 2, bgW, bgH);
      ctx.restore();
    }

    const containScale = Math.min(COVER_WIDTH / srcW, COVER_HEIGHT / srcH);
    const drawW = Math.round(srcW * containScale);
    const drawH = Math.round(srcH * containScale);
    ctx.drawImage(source, Math.round((COVER_WIDTH - drawW) / 2), Math.round((COVER_HEIGHT - drawH) / 2), drawW, drawH);

    let normalized = await canvasToBlob(canvas, blob.type, 0.9);
    if (normalized && normalized.size > MAX_COVER_BYTES && blob.type !== "image/jpeg") {
      const compact = await canvasToBlob(canvas, "image/jpeg", 0.88);
      if (compact && compact.size <= MAX_COVER_BYTES) normalized = compact;
    }
    return normalized && normalized.size <= MAX_COVER_BYTES ? normalized : blob;
  } finally {
    decoded.cleanup?.();
  }
}

export async function updateProjectCard(id, ownerId, patch, expectedUpdatedAt = null) {
  if (Object.hasOwn(patch, "title")) patch = { ...patch, title: validateTitle(patch.title) };
  if (Object.hasOwn(patch, "cover")) {
    let cover = patch.cover;
    if (cover && (!(cover instanceof Blob) || !COVER_TYPES.includes(cover.type) || cover.size > MAX_COVER_BYTES)) {
      throw new Error("Choose a PNG, JPEG, or WebP image no larger than 3 MiB.");
    }
    if (cover) {
      cover = await normalizeCoverImage(cover);
      if (!(cover instanceof Blob) || !COVER_TYPES.includes(cover.type) || cover.size > MAX_COVER_BYTES) {
        throw new Error("Choose a PNG, JPEG, or WebP image no larger than 3 MiB.");
      }
      patch = { ...patch, cover };
    }
  }
  if (ownerId !== "guest") {
    await migrateLocalProjects(ownerId);
    return cloud.update(id, ownerId, patch, expectedUpdatedAt);
  }
  return transact("readwrite", (store, setValue, fail) => {
    const request = store.get(id);
    request.onsuccess = () => {
      if (!request.result || (request.result.ownerId || "guest") !== ownerId) {
        fail(new Error("This saved game could not be found."));
        store.transaction.abort();
        return;
      }
      const project = { ...request.result, ...patch, updatedAt: new Date().toISOString() };
      const put = store.put(project);
      put.onsuccess = () => setValue(project);
    };
  });
}

export async function deleteProject(id, ownerId = "guest", expectedUpdatedAt = null) {
  if (ownerId !== "guest") {
    await migrateLocalProjects(ownerId);
    return cloud.remove(id, ownerId, expectedUpdatedAt);
  }
  return transact("readwrite", (store, _setValue, fail) => {
    const request = store.get(id);
    request.onsuccess = () => {
      if (!request.result || (request.result.ownerId || "guest") !== ownerId) {
        fail(new Error("This saved game could not be found."));
        store.transaction.abort();
        return;
      }
      store.delete(id);
    };
  });
}

function recoveryKey(ownerId) { return `${RECOVERY_KEY}:${ownerId || "guest"}`; }

export async function readRecovery(ownerId = "guest") {
  try {
    const value = localStorage.getItem(recoveryKey(ownerId));
    if (value) {
      const legacy = JSON.parse(value);
      if (typeof legacy.source === "string" && legacy.source && Number.isFinite(legacy.updatedAt)) {
        validateSource(legacy.source);
        if (await writeRecovery(legacy.source, ownerId)) localStorage.removeItem(recoveryKey(ownerId));
      } else localStorage.removeItem(recoveryKey(ownerId));
    }
  } catch { /* Continue with the IndexedDB copy. */ }
  try {
    return await transact("readonly", (store, setValue) => {
      const request = store.get(`studio:${ownerId || "guest"}`);
      request.onsuccess = () => setValue(request.result || null);
    }, DRAFTS_STORE);
  } catch { return null; }
}

export async function writeRecovery(source, ownerId = "guest") {
  try {
    validateSource(source);
    await transact("readwrite", (store) => store.put({ key: `studio:${ownerId || "guest"}`, source, updatedAt: Date.now() }), DRAFTS_STORE);
    return true;
  } catch {
    return false;
  }
}

export async function clearRecovery(ownerId = "guest") {
  try { await transact("readwrite", (store) => store.delete(`studio:${ownerId || "guest"}`), DRAFTS_STORE); } catch { /* Recovery is best-effort. */ }
}

export async function readSubmissionDraft(submissionId) {
  if (!submissionId) return null;
  try {
    return await transact("readonly", (store, setValue) => {
      const request = store.get(`submission:${submissionId}`);
      request.onsuccess = () => setValue(request.result?.draft || null);
    }, DRAFTS_STORE);
  } catch { return null; }
}

export async function writeSubmissionDraft(submissionId, draft) {
  if (!submissionId || !draft || typeof draft.source !== "string") return false;
  try {
    validateSource(draft.source);
    await transact("readwrite", (store) => store.put({ key: `submission:${submissionId}`, draft: { ...draft, updatedAt: Date.now() } }), DRAFTS_STORE);
    return true;
  } catch { return false; }
}

export async function clearSubmissionDraft(submissionId) {
  if (!submissionId) return;
  try { await transact("readwrite", (store) => store.delete(`submission:${submissionId}`), DRAFTS_STORE); } catch { /* Best-effort cleanup. */ }
}

export function projectExportName(title) {
  const safe = String(title || "game")
    .normalize("NFKD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-zA-Z0-9_-]+/g, "-")
    .replace(/^-+|-+$/g, "")
    .slice(0, 64);
  return `${safe || "game"}.py`;
}

export function exportProjectSource(title, source) {
  const blob = new Blob([source], { type: "text/x-python;charset=utf-8" });
  const anchor = document.createElement("a");
  const objectUrl = URL.createObjectURL(blob);
  anchor.href = objectUrl;
  anchor.download = projectExportName(title);
  anchor.click();
  setTimeout(() => URL.revokeObjectURL(objectUrl), 0);
}
