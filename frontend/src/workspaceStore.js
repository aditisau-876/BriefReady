const STORAGE_KEY = "briefready.workspace.v1";
const MAX_PROJECTS = 100;

function safeParse(value, fallback) {
  try { return JSON.parse(value); } catch { return fallback; }
}

export function listSavedProjects() {
  if (typeof window === "undefined") return [];
  try {
    const stored = safeParse(window.localStorage.getItem(STORAGE_KEY), []);
    return Array.isArray(stored) ? stored.filter(isValidProject).sort((a, b) => b.updatedAt - a.updatedAt) : [];
  } catch {
    return [];
  }
}

export function isValidProject(project) {
  return Boolean(
    project && typeof project === "object" &&
    typeof project.id === "string" &&
    typeof project.name === "string" &&
    typeof project.source === "string" &&
    typeof project.updatedAt === "number"
  );
}

function writeProjects(projects) {
  if (typeof window === "undefined") throw new Error("Browser storage is unavailable.");
  try {
    window.localStorage.setItem(STORAGE_KEY, JSON.stringify(projects.slice(0, MAX_PROJECTS)));
  } catch (error) {
    if (error?.name === "QuotaExceededError") {
      throw new Error("Browser storage is full. Export a backup and remove older projects before saving again.");
    }
    throw new Error("Could not save this project in browser storage.");
  }
}

export function saveProject(project) {
  const projects = listSavedProjects();
  const now = Date.now();
  const existing = projects.find((item) => item.id === project.id);
  const next = {
    ...project,
    createdAt: existing?.createdAt || project.createdAt || now,
    updatedAt: now,
    schemaVersion: 1,
  };
  const updated = [next, ...projects.filter((item) => item.id !== next.id)];
  writeProjects(updated);
  return next;
}

export function deleteProject(id) {
  writeProjects(listSavedProjects().filter((project) => project.id !== id));
}

export function importWorkspace(payload) {
  const incoming = Array.isArray(payload) ? payload : payload?.projects;
  if (!Array.isArray(incoming)) throw new Error("This file is not a BriefReady workspace backup.");
  const valid = incoming.filter(isValidProject);
  if (!valid.length && incoming.length) throw new Error("No valid BriefReady projects were found in this backup.");
  const current = listSavedProjects();
  const byId = new Map(current.map((project) => [project.id, project]));
  for (const project of valid) byId.set(project.id, { ...project, updatedAt: Number(project.updatedAt) || Date.now() });
  const merged = [...byId.values()].sort((a, b) => b.updatedAt - a.updatedAt).slice(0, MAX_PROJECTS);
  writeProjects(merged);
  return merged;
}

export function exportWorkspace() {
  return {
    application: "BriefReady",
    schemaVersion: 1,
    exportedAt: new Date().toISOString(),
    projects: listSavedProjects(),
  };
}
