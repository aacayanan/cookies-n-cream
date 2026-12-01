// Client-side session storage: { user: { id, email }, session: { access_token,
// refresh_token, expires_at, token_type } } as returned by POST /api/login.
//
// There is no refresh endpoint (A2 decision): once expires_at passes the
// session is treated as signed out and the user signs in again. The backend
// enforces the same idle timeout and revocation server-side (GEN-007/008).
import { isExpired } from "./session";

const STORAGE_KEY = "ice-track.session";
export const ACTIVITY_KEY = "ice-track.lastActivity";

export function getSession() {
  try {
    const raw = window.localStorage.getItem(STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

// Expiry-aware: an expired session is cleared on read instead of leaving a
// broken authenticated state.
export function isSessionActive() {
  const stored = getSession();
  if (!stored) return false;
  if (isExpired(stored.session, Date.now() / 1000)) {
    clearSession();
    return false;
  }
  return true;
}

// Kept for callers that only need a boolean; prefer isSessionActive.
export function isAuthenticated() {
  return isSessionActive();
}

export function setSession(session) {
  window.localStorage.setItem(STORAGE_KEY, JSON.stringify(session));
  touchActivity();
}

export function clearSession() {
  window.localStorage.removeItem(STORAGE_KEY);
  window.localStorage.removeItem(ACTIVITY_KEY);
}

// Shared last-activity timestamp: all tabs read/write the same key, so one
// timer is shared across tabs (DEC-004). Writes are throttled by callers.
export function touchActivity(nowMs = Date.now()) {
  window.localStorage.setItem(ACTIVITY_KEY, String(nowMs));
}

export function getLastActivity() {
  try {
    const raw = window.localStorage.getItem(ACTIVITY_KEY);
    return raw ? Number(raw) : null;
  } catch {
    return null;
  }
}
