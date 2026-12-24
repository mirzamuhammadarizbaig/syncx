// Framework-free client for the SyncX API. Works in browsers and Node 18+.
export const API_BASE_URL = "http://localhost:8000/api/v1"; // change per environment

export class ApiError extends Error {
  constructor(status, code, message, details, retryAfter) {
    super(message);
    Object.assign(this, { status, code, details, retryAfter });
  }
}

export async function api(path, { method = "GET", body, token, baseUrl = API_BASE_URL } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";
  if (token) headers["Authorization"] = `Bearer ${token}`;
  const response = await fetch(`${baseUrl}${path}`, {
    method,
    headers,
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  if (response.status === 204) return null;
  const data = await response.json().catch(() => null);
  if (!response.ok) {
    throw new ApiError(response.status, data?.error?.code, data?.error?.message ?? "Request failed",
      data?.error?.details, Number(response.headers.get("Retry-After")) || null);
  }
  return data;
}

/** Send one student message. Keep the returned session_id and pass it back next time. */
export const sendMessage = (slug, message, sessionId = null, options = {}) =>
  api("/chat", { ...options, method: "POST", body: { institute_slug: slug, session_id: sessionId, message } });

export const getInstitute = (slug, options) => api(`/institutes/${slug}`, options);
export const getCourses = (slug, options) => api(`/institutes/${slug}/courses`, options);
export const getFaqs = (slug, options) => api(`/institutes/${slug}/faqs`, options);

export const adminLogin = async (email, password, options = {}) =>
  (await api("/admin/auth/login", { ...options, method: "POST", body: { email, password } })).data.access_token;
