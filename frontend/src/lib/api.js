// Shared API fetch helper: attaches the backend session access token to requests and
// handles 401 by signing out locally and redirecting to /login with a
// session-expired flag. Pages should use this instead of raw fetch so auth
// state stays in sync with the backend.
import { getSession, clearSession } from "./auth";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";

export function sessionExpiredRedirect() {
  clearSession();
  window.location.href = "/login?reason=expired";
}

export async function apiFetch(url, options = {}) {
  const session = getSession();
  const headers = new Headers(options.headers || {});
  if (session?.session?.access_token) {
    headers.set("Authorization", `Bearer ${session.session.access_token}`);
  }

  const response = await fetch(`${API_URL}${url}`, { ...options, headers });

  if (response.status === 401 && getSession() !== null) {
    sessionExpiredRedirect();
  }
  return response;
}
