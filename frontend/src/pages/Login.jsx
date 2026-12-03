import { useState } from "react";
import { Link, Navigate, useLocation, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { isSessionActive, setSession } from "@/lib/auth";
import loginImage from "@/assets/ice-creams.jpeg";

const IDLE_REASON_MESSAGES = {
  expired: "Your session expired. Please sign in again.",
  signedOut: "You have been signed out.",
  deactivated: "Your account has been deactivated. Contact an administrator.",
};

const API_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:5000";

function Login() {
  const navigate = useNavigate();
  const location = useLocation();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Reason the user landed here signed-out (from idle timeout / sign-out).
  const reason = IDLE_REASON_MESSAGES[location.state?.reason] ??
    IDLE_REASON_MESSAGES[new URLSearchParams(window.location.search).get("reason")] ??
    "";

  // Already signed in — straight to the dashboard. Expiry-aware: an expired
  // session is cleared instead of bouncing the user back into the app.
  if (isSessionActive()) {
    return <Navigate to="/dashboard" replace />;
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setMessage("");
    setMessageType("");
    setIsSubmitting(true);

    try {
      const response = await fetch(`${API_URL}/api/login`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          email,
          password,
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        throw new Error(data.error || "Login failed");
      }

      setMessage(data.message || "Login successful");
      setMessageType("success");

      // Persist the session (user + tokens), then enter the app.
      setSession({ user: data.user ?? { email }, session: data.session ?? null });
      navigate("/dashboard", { replace: true });
    } catch (error) {
      const errorMessage =
        error instanceof Error
          ? error.message
          : "Unable to connect to the backend";

      setMessage(errorMessage);
      setMessageType("error");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="grid min-h-svh grid-rows-[auto_1fr] bg-background lg:grid-cols-2 lg:grid-rows-1">
      {/* Small screens: the artwork becomes a banner above the form. */}
      <div className="overflow-hidden border-b border-border lg:hidden">
        <img
          src={loginImage}
          alt="Four pints of ice cream in matcha, strawberry swirl, galaxy and chocolate flavors"
          className="h-40 w-full object-cover object-center sm:h-52"
        />
      </div>

      {/* Large screens: brand artwork on the left. */}
      <aside className="hidden flex-col border-r border-border lg:flex">
        <div className="flex h-20 items-center px-10">
          <Link to="/" className="text-base font-semibold tracking-tight">
            ICE TRACK
          </Link>
        </div>

        <div className="flex flex-1 items-center justify-center px-8">
          <img
            src={loginImage}
            alt="Four pints of ice cream in matcha, strawberry swirl, galaxy and chocolate flavors"
            className="w-full max-w-2xl select-none"
            draggable="false"
          />
        </div>

        <div className="flex h-20 items-center border-t border-border px-10">
          <p className="text-sm text-muted-foreground">
            Business management for customers, orders, inventory and shipments.
          </p>
        </div>
      </aside>

      {/* Sign-in form. */}
      <section className="flex flex-col justify-center px-6 py-10 sm:px-10 sm:py-14">
        <div className="mx-auto w-full max-w-sm">
          <Link
            to="/"
            className="mb-10 inline-flex text-base font-semibold tracking-tight lg:hidden"
          >
            ICE TRACK
          </Link>

          <h1 className="text-2xl font-semibold tracking-tight">
            Welcome back
          </h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Sign in to access order and inventory management.
          </p>

          <form onSubmit={handleSubmit} className="mt-8 flex flex-col gap-5">
            <div className="flex flex-col gap-2">
              <Label htmlFor="email">Email address</Label>
              <Input
                id="email"
                type="email"
                placeholder="name@company.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="email"
                className="h-9"
                required
              />
            </div>

            <div className="flex flex-col gap-2">
              <div className="flex items-center justify-between">
                <Label htmlFor="password">Password</Label>
                <a
                  href="#forgot-password"
                  className="text-sm text-muted-foreground underline-offset-4 hover:text-foreground hover:underline"
                >
                  Forgot password?
                </a>
              </div>
              <Input
                id="password"
                type="password"
                placeholder="Enter your password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                autoComplete="current-password"
                className="h-9"
                required
              />
            </div>

            <label className="flex items-center gap-2 text-sm">
              <input type="checkbox" className="size-4 accent-primary" />
              Remember me
            </label>

            {(message || reason) && (
              <p
                className={
                  messageType === "error"
                    ? "text-sm font-medium text-destructive"
                    : "text-sm font-medium text-muted-foreground"
                }
                role={messageType === "error" ? "alert" : "status"}
              >
                {message || reason}
              </p>
            )}

            <Button
              type="submit"
              size="lg"
              className="mt-1 w-full"
              disabled={isSubmitting}
            >
              {isSubmitting ? "Signing in..." : "Sign in"}
            </Button>

            <p className="text-center text-sm text-muted-foreground">
              Accounts are created by invitation.
            </p>
          </form>
        </div>
      </section>
    </main>
  );
}

export default Login;