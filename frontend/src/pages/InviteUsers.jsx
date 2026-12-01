import { useCallback, useEffect, useState } from "react";
import { Navigate } from "react-router-dom";
import { Check, Copy } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { isAdmin } from "@/lib/auth";
import { apiFetch } from "@/lib/api";

// Derive a status label from a row's timestamps (client-side presentation
// only — the backend is the authority on whether a token still works).
function invitationStatus(invitation) {
  if (invitation.accepted_at) return "Used";
  if (new Date(invitation.expires_at) <= new Date()) return "Expired";
  return "Pending";
}

const STATUS_STYLES = {
  Pending: "text-foreground",
  Used: "text-muted-foreground",
  Expired: "text-destructive",
};

// Admin-only invitation management (DEC-003). The redirect below is UX
// only — the backend enforces the admin role on every endpoint regardless.
function InviteUsers() {
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("member");
  const [message, setMessage] = useState("");
  const [messageType, setMessageType] = useState("");
  const [inviteUrl, setInviteUrl] = useState("");
  const [copied, setCopied] = useState(false);
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [invitations, setInvitations] = useState([]);
  const [listError, setListError] = useState("");

  // Fetch-only helper: callers own the state updates, so the effect below
  // can set state from promise callbacks (not synchronously in its body).
  const fetchInvitations = useCallback(async () => {
    const response = await apiFetch("/api/invitations");
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Unable to load invitations");
    }
    return data.data ?? [];
  }, []);

  const listErrorMessage = (error) =>
    error instanceof Error ? error.message : "Unable to load invitations";

  useEffect(() => {
    if (!isAdmin()) return;
    fetchInvitations()
      .then((rows) => setInvitations(rows))
      .catch((error) => setListError(listErrorMessage(error)));
  }, [fetchInvitations]);

  if (!isAdmin()) {
    return <Navigate to="/dashboard" replace />;
  }

  async function handleCopy() {
    const fullUrl = `${window.location.origin}${inviteUrl}`;
    try {
      await navigator.clipboard.writeText(fullUrl);
      setCopied(true);
      window.setTimeout(() => setCopied(false), 2000);
    } catch {
      // Clipboard access can be denied; the link is still selectable text.
      setCopied(false);
    }
  }

  async function handleSubmit(event) {
    event.preventDefault();

    setMessage("");
    setMessageType("");
    setInviteUrl("");
    setCopied(false);
    setIsSubmitting(true);

    try {
      const response = await apiFetch("/api/invitations", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, role }),
      });

      const data = await response.json();
      if (!response.ok) {
        throw new Error(data.error || "Unable to create invitation");
      }

      // The raw invite token is shown exactly once — copy it now, it is
      // never retrievable again (only its hash is stored server-side).
      setInviteUrl(data.invite_url);
      setMessage("Invitation created — share the link below. It expires in 7 days.");
      setMessageType("success");
      setEmail("");
      setRole("member");
      fetchInvitations()
        .then((rows) => setInvitations(rows))
        .catch((error) => setListError(listErrorMessage(error)));
    } catch (error) {
      setMessage(
        error instanceof Error ? error.message : "Unable to connect to the backend"
      );
      setMessageType("error");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <div className="mx-auto flex w-full max-w-3xl flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Invitations</h1>
        <p className="text-sm text-muted-foreground">
          Invite people to your organization and manage outstanding links.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Invite a user</CardTitle>
          <CardDescription>
            The invitation link is shown once and expires after 7 days.
          </CardDescription>
        </CardHeader>
        <CardContent>
          <form
            onSubmit={handleSubmit}
            className="flex flex-col gap-4 sm:flex-row sm:items-end"
          >
            <div className="flex flex-1 flex-col gap-2">
              <Label htmlFor="invite-email">Email address</Label>
              <Input
                id="invite-email"
                type="email"
                placeholder="name@company.com"
                value={email}
                onChange={(event) => setEmail(event.target.value)}
                autoComplete="off"
                required
              />
            </div>

            <div className="flex flex-col gap-2">
              <Label htmlFor="invite-role">Role</Label>
              <select
                id="invite-role"
                value={role}
                onChange={(event) => setRole(event.target.value)}
                className="h-9 rounded-md border border-input bg-transparent px-3 text-sm shadow-xs outline-none focus-visible:border-ring focus-visible:ring-ring/50"
              >
                <option value="member">Member</option>
                <option value="admin">Admin</option>
              </select>
            </div>

            <Button type="submit" disabled={isSubmitting}>
              {isSubmitting ? "Creating..." : "Create invitation"}
            </Button>
          </form>

          {message && (
            <p
              className={
                messageType === "error"
                  ? "mt-4 text-sm font-medium text-destructive"
                  : "mt-4 text-sm font-medium text-muted-foreground"
              }
              role={messageType === "error" ? "alert" : "status"}
            >
              {message}
            </p>
          )}

          {inviteUrl && (
            <div className="mt-4 flex items-center gap-2 rounded-lg border border-border bg-muted/40 p-3">
              <code className="flex-1 truncate text-xs">
                {`${window.location.origin}${inviteUrl}`}
              </code>
              <Button
                type="button"
                variant="outline"
                size="sm"
                onClick={handleCopy}
                className="gap-2"
              >
                {copied ? (
                  <Check className="size-3.5" aria-hidden="true" />
                ) : (
                  <Copy className="size-3.5" aria-hidden="true" />
                )}
                {copied ? "Copied" : "Copy link"}
              </Button>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="text-lg">Invitation history</CardTitle>
          <CardDescription>
            Links from this organization, newest first.
          </CardDescription>
        </CardHeader>
        <CardContent>
          {listError ? (
            <p className="text-sm font-medium text-destructive" role="alert">
              {listError}
            </p>
          ) : invitations.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No invitations yet.
            </p>
          ) : (
            <ul className="divide-y divide-border">
              {invitations.map((invitation) => {
                const status = invitationStatus(invitation);
                return (
                  <li
                    key={invitation.id}
                    className="flex items-center justify-between gap-4 py-2.5"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {invitation.email}
                      </p>
                      <p className="text-xs text-muted-foreground">
                        {invitation.role} · invited{" "}
                        {new Date(invitation.created_at).toLocaleDateString()}
                      </p>
                    </div>
                    <span
                      className={`text-sm font-medium ${STATUS_STYLES[status]}`}
                    >
                      {status}
                    </span>
                  </li>
                );
              })}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default InviteUsers;
