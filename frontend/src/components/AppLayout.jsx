import { useEffect, useState } from "react";
import { Navigate, NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  ChartColumn,
  CircleUserRound,
  ClipboardList,
  LayoutDashboard,
  LifeBuoy,
  LogOut,
  Package,
  Settings,
  SlidersHorizontal,
  ShoppingCart,
  Timer,
  Truck,
  UserPlus,
  Users,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  ACTIVITY_KEY,
  clearSession,
  getLastActivity,
  isAdmin,
  isSessionActive,
  touchActivity,
} from "@/lib/auth";
import { IDLE_TIMEOUT_MS, isIdle } from "@/lib/session";
import { apiFetch } from "@/lib/api";

// Single source of truth for the app section: the sidebar reads from this,
// so adding a page is one entry here plus one <Route> in App.jsx. Entries
// flagged adminOnly are hidden for members — presentation only; the backend
// enforces the role on every request (GEN-005).
const NAV_ITEMS = [
  { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { to: "/customers", label: "Customers", icon: Users },
  { to: "/orders", label: "Orders", icon: ShoppingCart },
  { to: "/inventory", label: "Inventory", icon: Package },
  { to: "/shipments", label: "Shipments", icon: Truck },
  { to: "/shipments/reports", label: "Shipment Reports", icon: ClipboardList },
  { to: "/reports", label: "Reports", icon: ChartColumn },
  { to: "/trouble-tickets", label: "Trouble Tickets", icon: LifeBuoy },
  { to: "/invitations", label: "Invitations", icon: UserPlus, adminOnly: true },
  {
    to: "/shipping-settings",
    label: "Shipping Settings",
    icon: Settings,
    adminOnly: true,
  },
  {
    to: "/validation-settings",
    label: "Validation Settings",
    icon: SlidersHorizontal,
    adminOnly: true,
  },
  { to: "/account", label: "Account", icon: CircleUserRound },
];

function navLinkClasses({ isActive }) {
  return [
    "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors",
    isActive
      ? "bg-muted text-foreground"
      : "text-muted-foreground hover:bg-muted/60 hover:text-foreground",
  ].join(" ");
}

// Shared sign-out: revoke server-side (best effort) then clear locally.
// Network failure must not keep the user signed in client-side.
async function signOut(navigate) {
  clearSession();
  navigate("/login", { state: { reason: "signedOut" } });
  apiFetch("/api/logout", { method: "POST" }).catch(() => {});
}

// GEN-007/GEN-008 (DEC-004): check expiry + shared idle timer, keep the
// timer fed by user activity, and follow other tabs' sign-outs/expiry via
// storage events. All clock math lives in lib/session.js (pure) — this hook
// only compares values, so no fake-timer React pitfalls.
const IDLE_CHECK_INTERVAL_MS = 15_000;
const ACTIVITY_WRITE_THROTTLE_MS = 5_000;

function useSessionGuard(navigate) {
  useEffect(() => {
    function onStorage(event) {
      if (event.key === ACTIVITY_KEY) {
        // Another tab was active; the timer is shared, so our read of last
        // activity follows it automatically on the next check.
        return;
      }
      // Session key removed or storage cleared: another tab signed out (or
      // expired). storage events never fire in the writing tab, so only the
      // other tabs land here.
      navigate("/login", { state: { reason: "signedOut" } });
    }

    function check() {
      if (!isSessionActive()) {
        // Token expired — isSessionActive() already cleared it.
        navigate("/login", { state: { reason: "expired" } });
        return;
      }
      if (isIdle(getLastActivity(), Date.now())) {
        // Idle past the DEC-004 interval: end the session (GEN-008).
        clearSession();
        navigate("/login", { state: { reason: "expired" } });
      }
    }

    function onActivity() {
      const nowMs = Date.now();
      const last = getLastActivity();
      // Throttle localStorage writes; activity in any tab counts because the
      // timestamp lives in a shared localStorage key.
      if (last === null || nowMs - last >= ACTIVITY_WRITE_THROTTLE_MS) {
        touchActivity(nowMs);
      }
    }

    window.addEventListener("storage", onStorage);
    const activityEvents = [
      "pointerdown",
      "keydown",
      "wheel",
      "visibilitychange",
    ];
    activityEvents.forEach((name) =>
      window.addEventListener(name, onActivity)
    );
    const interval = window.setInterval(check, IDLE_CHECK_INTERVAL_MS);

    return () => {
      window.removeEventListener("storage", onStorage);
      activityEvents.forEach((name) =>
        window.removeEventListener(name, onActivity)
      );
      window.clearInterval(interval);
    };
  }, [navigate]);
}

// Idle-timeout countdown badge (GEN-008, DEC-004): fixed overlay at the top
// right showing time left before the shared 5-minute idle timer signs the
// user out. Reads the shared last-activity key every tick, so it stays in
// sync with activity from any tab.
const IDLE_WARN_THRESHOLD_MS = 60_000;

function formatCountdown(ms) {
  const totalSeconds = Math.ceil(ms / 1000);
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  return `${minutes}:${String(seconds).padStart(2, "0")}`;
}

function IdleTimeoutBadge() {
  const [remaining, setRemaining] = useState(IDLE_TIMEOUT_MS);

  useEffect(() => {
    function tick() {
      const last = getLastActivity();
      const elapsed = last === null ? 0 : Date.now() - last;
      setRemaining(Math.max(0, IDLE_TIMEOUT_MS - elapsed));
    }

    tick();
    const interval = window.setInterval(tick, 1_000);
    // Another tab being active resets the shared timer — follow it.
    window.addEventListener("storage", tick);
    return () => {
      window.clearInterval(interval);
      window.removeEventListener("storage", tick);
    };
  }, []);

  const warning = remaining <= IDLE_WARN_THRESHOLD_MS;

  return (
    <div
      data-print-hide
      role="timer"
      aria-label={`Automatic sign-out in ${formatCountdown(remaining)}`}
      className={[
        "fixed top-4 right-4 z-50 flex items-center gap-2 rounded-full border px-3 py-1.5",
        "text-xs font-medium tabular-nums shadow-sm backdrop-blur",
        warning
          ? "border-destructive/30 bg-destructive/10 text-destructive"
          : "border-border bg-card/80 text-muted-foreground",
      ].join(" ")}
    >
      <Timer className="size-3.5" aria-hidden="true" />
      <span>Auto sign-out {formatCountdown(remaining)}</span>
    </div>
  );
}

function AppLayout() {
  const navigate = useNavigate();
  useSessionGuard(navigate);

  if (!isSessionActive()) {
    return <Navigate to="/login" replace />;
  }

  function handleSignOut() {
    signOut(navigate);
  }

  return (
    <div className="relative flex min-h-svh bg-background">
      <IdleTimeoutBadge />
      <aside
        data-print-hide
        className="flex w-64 shrink-0 flex-col border-r border-border bg-card"
      >
        <div className="flex items-center gap-2 border-b border-border px-5 py-4">
          <span className="text-base font-semibold tracking-tight">
            ICE TRACK
          </span>
        </div>

        <nav className="flex-1 space-y-1 overflow-y-auto p-3">
          {NAV_ITEMS.filter((item) => !item.adminOnly || isAdmin()).map(
            ({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} className={navLinkClasses}>
                <Icon className="size-4" aria-hidden="true" />
                {label}
              </NavLink>
            )
          )}
        </nav>

        <div className="border-t border-border p-3">
          <Button
            variant="ghost"
            className="w-full justify-start gap-3 text-muted-foreground"
            onClick={handleSignOut}
          >
            <LogOut className="size-4" aria-hidden="true" />
            Sign out
          </Button>
        </div>
      </aside>

      <main
        data-print-content
        className="flex-1 overflow-x-hidden p-8"
      >
        <Outlet />
      </main>
    </div>
  );
}

export default AppLayout;
