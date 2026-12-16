import { identity } from "./identity";

const BASE = import.meta.env.VITE_API_URL || "";

export class ApiError extends Error {
  constructor(message, status, retryAfter) {
    super(message);
    this.status = status;
    this.retryAfter = retryAfter;
  }
}

async function request(method, path, body) {
  let res;
  try {
    res = await fetch(BASE + path, {
      method,
      headers: {
        "Content-Type": "application/json",
        "X-User-Id": identity.userId,
        "X-Role": identity.role,
      },
      body: body ? JSON.stringify(body) : undefined,
    });
  } catch {
    throw new ApiError("Can't reach the server. Is the backend running?", 0);
  }
  if (res.status === 204) return null;
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    // FastAPI sends {detail: "..."} for our errors and a list for validation errors
    const detail = Array.isArray(data.detail) ? "Please check what you typed." : data.detail;
    throw new ApiError(detail || "Something went wrong.", res.status,
      Number(res.headers.get("Retry-After")) || undefined);
  }
  return data;
}

export const api = {
  getComments({ parentId, after, limit = 10 }) {
    const q = new URLSearchParams({ limit });
    if (parentId != null) q.set("parent_id", parentId);
    if (after != null) q.set("after", after);
    return request("GET", `/api/comments?${q}`);
  },
  postComment: (text, parentId) =>
    request("POST", "/api/comments", {
      text, parent_id: parentId ?? null, author_name: identity.name || "Anonymous",
    }),
  report: (id) => request("POST", `/api/comments/${id}/report`),
  queue: () => request("GET", "/api/moderation/queue"),
  approve: (id) => request("POST", `/api/moderation/${id}/approve`),
  remove: (id) => request("POST", `/api/moderation/${id}/remove`),
  latestEventId: () => request("GET", "/api/events/latest"),
  streamUrl: (lastId) => `${BASE}/api/events/stream?last_event_id=${lastId}`,
};
