// Pure session-state helpers so expiry and idle checks are unit-testable
// with a controllable clock (GEN-007/GEN-008, DEC-004).

// DEC-004: 5 minutes of inactivity logs the user out. The admin-facing
// settings control is REQ-010 (separate ticket).
export const IDLE_TIMEOUT_MS = 5 * 60 * 1000;

// Supabase-py returns expires_at in unix seconds; a value below 1e12 can't be
// a millisecond timestamp before year ~33658, so treat small values as
// seconds and large ones as milliseconds. A missing session or expires_at
// (signup's auto sign-in can return null) is not treated as expired — expiry
// can only be enforced when the backend supplied a timestamp.
export function isExpired(session, nowSeconds) {
  if (!session || typeof session.expires_at !== "number") {
    return false;
  }
  const expiresAtSeconds =
    session.expires_at < 1e12 ? session.expires_at : session.expires_at / 1000;
  return expiresAtSeconds <= nowSeconds;
}

// lastActivityMs / nowMs are millisecond epochs. Exactly at the boundary the
// session counts as idle (elapsed >= timeout).
export function isIdle(lastActivityMs, nowMs, idleMs = IDLE_TIMEOUT_MS) {
  if (typeof lastActivityMs !== "number") {
    return false;
  }
  return nowMs - lastActivityMs >= idleMs;
}
