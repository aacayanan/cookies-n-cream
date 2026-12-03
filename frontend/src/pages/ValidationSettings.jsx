import { useEffect, useState } from "react";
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
import ScreenHelp from "@/components/ScreenHelp";
import { isAdmin } from "@/lib/auth";
import {
  listValidationSettings,
  resetValidationSetting,
  saveValidationSetting,
} from "@/lib/validation-settings-api";

function formatValue(setting, value) {
  if (setting.unit === "dollars") {
    return `$${Number(value).toLocaleString("en-US", {
      minimumFractionDigits: 2,
      maximumFractionDigits: 2,
    })}`;
  }
  return `${value} ${setting.unit}`;
}

// Validation settings (GEN-011): the business-rule numbers admins can change
// without a code change. The server validates every value and enforces the
// admin-only rule; members see the current values read-only.
function ValidationSettings() {
  const [settings, setSettings] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const admin = isAdmin();

  useEffect(() => {
    let ignore = false;
    listValidationSettings()
      .then((data) => {
        if (!ignore) setSettings(data);
      })
      .catch((err) => {
        if (!ignore)
          setError(
            err instanceof Error ? err.message : "Unable to load settings",
          );
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, []);

  function replace(updated) {
    setSettings((prev) =>
      prev.map((setting) => (setting.key === updated.key ? updated : setting)),
    );
  }

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">
            Validation settings
          </h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Limits and terms the app checks against.{" "}
            {admin
              ? "Changes apply to your organization right away."
              : "Only admins can change them."}
          </p>
        </div>
        <ScreenHelp screen="validation-settings" />
      </div>

      {error && (
        <p className="text-sm font-medium text-destructive" role="alert">
          {error}
        </p>
      )}
      {loading && (
        <p className="text-sm text-muted-foreground">Loading settings…</p>
      )}

      {settings.map((setting) => (
        <SettingCard
          key={setting.key}
          setting={setting}
          editable={admin}
          onChange={replace}
        />
      ))}
    </div>
  );
}

function SettingCard({ setting, editable, onChange }) {
  const [draft, setDraft] = useState(String(setting.value));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const inputId = `setting-${setting.key}`;

  async function run(action, done) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
      setMessage(done);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Unable to save");
    } finally {
      setBusy(false);
    }
  }

  function save(event) {
    event.preventDefault();
    run(async () => {
      const updated = await saveValidationSetting(setting.key, draft.trim());
      onChange(updated);
      setDraft(String(updated.value));
    }, "Saved.");
  }

  function reset() {
    run(async () => {
      await resetValidationSetting(setting.key);
      onChange({ ...setting, value: setting.default, customized: false });
      setDraft(String(setting.default));
    }, "Back to the default.");
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>{setting.label}</CardTitle>
        <CardDescription>{setting.description}</CardDescription>
      </CardHeader>
      <CardContent>
        {editable ? (
          <form onSubmit={save} className="flex flex-wrap items-end gap-3">
            <div className="w-48">
              <Label htmlFor={inputId} className="text-xs">
                Value ({setting.unit})
              </Label>
              <Input
                id={inputId}
                type="number"
                min={setting.min}
                max={setting.max}
                step={setting.integer ? 1 : 0.01}
                value={draft}
                onChange={(event) => setDraft(event.target.value)}
                className="mt-1"
              />
            </div>
            <Button
              type="submit"
              disabled={busy || draft.trim() === String(setting.value)}
            >
              {busy ? "Saving…" : "Save"}
            </Button>
            {setting.customized && (
              <Button
                type="button"
                variant="ghost"
                disabled={busy}
                onClick={reset}
              >
                Reset to default
              </Button>
            )}
          </form>
        ) : (
          <p className="text-lg font-semibold">
            {formatValue(setting, setting.value)}
          </p>
        )}
        <p className="mt-2 text-xs text-muted-foreground">
          Default {formatValue(setting, setting.default)} · allowed{" "}
          {formatValue(setting, setting.min)} to{" "}
          {formatValue(setting, setting.max)}
          {setting.customized ? " · changed for your organization" : ""}
        </p>
        {message && (
          <p className="mt-2 text-xs text-emerald-600" role="status">
            {message}
          </p>
        )}
        {error && (
          <p className="mt-2 text-xs text-destructive" role="alert">
            {error}
          </p>
        )}
      </CardContent>
    </Card>
  );
}

export default ValidationSettings;
