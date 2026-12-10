const BASE = (import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000").replace(/\/$/, "");
async function request(path, options = {}) {
  let response;
  try {
    response = await fetch(`${BASE}${path}`, {
      ...options,
      headers: { "Content-Type": "application/json", ...(options.headers || {}) }
    });
  } catch {
    throw new Error("Cannot reach the backend. Check that FastAPI is running and VITE_API_BASE_URL is correct.");
  }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const detail = typeof data.detail === "string" ? data.detail : `Request failed (${response.status})`;
    throw new Error(detail);
  }
  return data;
}
export const api = {
  health: () => request("/health"),
  analyze: (payload) => request("/api/analyze", { method: "POST", body: JSON.stringify(payload) }),
  merge: (payload) => request("/api/reply/merge", { method: "POST", body: JSON.stringify(payload) }),
  generateBrief: (payload) => request("/api/brief/generate", { method: "POST", body: JSON.stringify(payload) })
};