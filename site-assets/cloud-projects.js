import { supabase } from "./supabase-client.js";

const BUCKET = "project-covers";
const COLUMNS = "id,user_id,title,source_code,cover_image_path,migration_fingerprint,created_at,updated_at";

function client() {
  if (!supabase) throw new Error("Cloud projects are unavailable. Sign in again and retry.");
  return supabase;
}

function mapProject(row, cover = null) {
  return { id: row.id, ownerId: row.user_id, title: row.title, source: row.source_code,
    cover, coverPath: row.cover_image_path, createdAt: row.created_at, updatedAt: row.updated_at };
}

async function withCover(row) {
  if (!row.cover_image_path) return mapProject(row);
  const { data, error } = await client().storage.from(BUCKET).download(row.cover_image_path);
  if (error || !data) throw new Error(`Could not load the cover for “${row.title}”. Retry when connected.`);
  return mapProject(row, data);
}

async function one(id, ownerId) {
  const { data, error } = await client().from("game_projects").select(COLUMNS).eq("id", id).eq("user_id", ownerId).maybeSingle();
  if (error) throw error;
  return data;
}

export async function list(ownerId) {
  const { data, error } = await client().from("game_projects").select(COLUMNS).eq("user_id", ownerId).order("updated_at", { ascending: false });
  if (error) throw error;
  return Promise.all((data || []).map(async (row) => {
    try { return await withCover(row); }
    catch { return { ...mapProject(row), coverUnavailable: true }; }
  }));
}

export async function get(id, ownerId) {
  const row = await one(id, ownerId);
  return row ? withCover(row) : null;
}

export async function create(project) {
  const { data, error } = await client().from("game_projects").insert({
    id: project.id, user_id: project.ownerId, title: project.title, source_code: project.source,
  }).select(COLUMNS).single();
  if (error) throw error;
  return mapProject(data);
}

function coverExtension(cover) {
  const types = { "image/png": "png", "image/jpeg": "jpg", "image/webp": "webp" };
  if (!(cover instanceof Blob) || !types[cover.type] || cover.size < 1 || cover.size > 3145728) {
    throw new Error("Choose a PNG, JPEG, or WebP image no larger than 3 MiB.");
  }
  return types[cover.type];
}

async function uploadCover(ownerId, cover) {
  const path = `${ownerId}/${crypto.randomUUID()}.${coverExtension(cover)}`;
  const { error } = await client().storage.from(BUCKET).upload(path, cover, { contentType: cover.type, upsert: false });
  if (error) throw error;
  return path;
}

async function removeCover(path) {
  if (!path) return;
  try { await client().storage.from(BUCKET).remove([path]); } catch { /* Cleanup can be retried later. */ }
}

export async function update(id, ownerId, patch, expectedUpdatedAt) {
  if (!expectedUpdatedAt) throw new Error("Reload this game before saving changes.");
  const current = await one(id, ownerId);
  if (!current) throw new Error("This game is no longer available.");
  const values = {};
  if (Object.hasOwn(patch, "title")) values.title = patch.title;
  if (Object.hasOwn(patch, "source")) values.source_code = patch.source;
  let uploadedPath = null;
  if (Object.hasOwn(patch, "cover")) {
    if (patch.cover) uploadedPath = await uploadCover(ownerId, patch.cover);
    values.cover_image_path = uploadedPath;
  }
  try {
    const { data, error } = await client().from("game_projects").update(values)
      .eq("id", id).eq("user_id", ownerId).eq("updated_at", expectedUpdatedAt).select(COLUMNS).maybeSingle();
    if (error) throw error;
    if (!data) throw new Error("This game changed elsewhere. Reload it before saving; your current editor text is still here.");
    if (Object.hasOwn(patch, "cover") && current.cover_image_path !== data.cover_image_path) await removeCover(current.cover_image_path);
    return mapProject(data, Object.hasOwn(patch, "cover") ? patch.cover : null);
  } catch (error) {
    if (uploadedPath) {
      const after = await one(id, ownerId).catch(() => null);
      if (after && after.cover_image_path !== uploadedPath) await removeCover(uploadedPath);
    }
    throw error;
  }
}

export async function remove(id, ownerId, expectedUpdatedAt) {
  if (!expectedUpdatedAt) throw new Error("Reload this game before deleting it.");
  const { data, error } = await client().from("game_projects").delete().eq("id", id).eq("user_id", ownerId)
    .eq("updated_at", expectedUpdatedAt).select("cover_image_path").maybeSingle();
  if (error) throw error;
  if (!data) throw new Error("This game changed elsewhere. Reload it before deleting.");
  await removeCover(data.cover_image_path);
}

async function fingerprint(project) {
  const cover = project.cover instanceof Blob ? new Uint8Array(await project.cover.arrayBuffer()) : new Uint8Array();
  const content = new TextEncoder().encode(JSON.stringify([project.id, project.title, project.source, project.createdAt, project.updatedAt]));
  const bytes = new Uint8Array(content.length + cover.length);
  bytes.set(content);
  bytes.set(cover, content.length);
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return [...new Uint8Array(digest)].map((part) => part.toString(16).padStart(2, "0")).join("");
}

export async function migrate(project, ownerId) {
  const hash = await fingerprint(project);
  const legacyIdHash = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(project.id)
    ? null
    : [...new Uint8Array(await crypto.subtle.digest("SHA-256", new TextEncoder().encode(project.id)))]
      .map((part) => part.toString(16).padStart(2, "0")).join("");
  const id = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(project.id)
    ? project.id
    : `${legacyIdHash.slice(0, 8)}-${legacyIdHash.slice(8, 12)}-5${legacyIdHash.slice(13, 16)}-a${legacyIdHash.slice(17, 20)}-${legacyIdHash.slice(20, 32)}`;
  const existing = await one(id, ownerId);
  if (existing) {
    if (existing.migration_fingerprint !== hash) throw new Error(`“${project.title}” conflicts with a cloud project. Its local copy was kept.`);
    return;
  }
  let coverPath = null;
  if (project.cover instanceof Blob) coverPath = await uploadCover(ownerId, project.cover);
  try {
    const { error } = await client().from("game_projects").insert({ id, user_id: ownerId,
      title: project.title, source_code: project.source, cover_image_path: coverPath,
      migration_fingerprint: hash, created_at: project.createdAt, updated_at: project.updatedAt });
    if (error) throw error;
  } catch (error) {
    const after = await one(id, ownerId).catch(() => null);
    if (after?.migration_fingerprint === hash) return;
    if (error?.code === "23505") throw new Error(`“${project.title}” is already saved in another account. The copy in this browser was kept.`);
    if (coverPath && after && after.cover_image_path !== coverPath) await removeCover(coverPath);
    throw error;
  }
}
