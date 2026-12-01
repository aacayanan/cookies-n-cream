// Shared API fetch helper: attaches the backend session access token to requests and
// handles 401 by signing out locally and redirecting to /login with a
// session-expired flag. A 403 "Account is deactivated" (GEN-005: the backend
// re-checks the profile on every request) also ends the session locally;
// other 403s are passed through for the page to surface. Pages should use
// this instead of raw fetch so auth state stays in sync with the backend.
import { getSession, clearSession } from "./auth";

const API_URL = import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";

export function sessionExpiredRedirect() {
  clearSession();
  window.location.href = "/login?reason=expired";
}

function accountDeactivatedRedirect() {
  clearSession();
  window.location.href = "/login?reason=deactivated";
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
  if (response.status === 403) {
    // clone() keeps the original body readable for the caller.
    const body = await response
      .clone()
      .json()
      .catch(() => null);
    if (body?.error === "Account is deactivated") {
      accountDeactivatedRedirect();
    }
  }
  return response;
}
