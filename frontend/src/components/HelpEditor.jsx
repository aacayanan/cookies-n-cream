import { useState } from "react";
import { Button } from "@/components/ui/button";
import { resetHelp, saveHelp } from "@/lib/help-api";

const MAX_LENGTH = 2000; // matches HELP_BODY_MAX_LENGTH in backend/app.py

// Inline editor for one help text (GEN-019). Shown to admins only; the
// server rejects edits from anyone else (GEN-020).
function HelpEditor({ helpKey, text, isCustom, onDone }) {
  const [draft, setDraft] = useState(text);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const inputId = `help-editor-${helpKey}`;

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      onDone();
    } catch (err) {
      setError(err.message || "Unable to save help");
      setBusy(false);
    }
  }

  const trimmed = draft.trim();
  const canSave = !busy && trimmed !== "" && trimmed !== text.trim();

  return (
    // A div, not a form: FormField sits inside the page's own <form>, and
    // forms cannot nest. Every button is type="button" for the same reason.
    <div
      data-print-hide
      className="flex flex-col gap-2 rounded-md border border-border bg-card p-2.5"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.stopPropagation();
          onDone();
        }
      }}
    >
      <label htmlFor={inputId} className="text-xs font-medium">
        Edit help text
      </label>
      <textarea
        id={inputId}
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        maxLength={MAX_LENGTH}
        rows={3}
        autoFocus
        disabled={busy}
        className="w-full resize-y rounded-md border border-input bg-background px-2 py-1.5 text-xs outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
      />
      {error && <p className="text-xs text-destructive">{error}</p>}
      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          size="xs"
          disabled={!canSave}
          onClick={() => run(() => saveHelp(helpKey, trimmed))}
        >
          {busy ? "Saving…" : "Save"}
        </Button>
        <Button
          type="button"
          size="xs"
          variant="ghost"
          disabled={busy}
          onClick={onDone}
        >
          Cancel
        </Button>
        {isCustom && (
          <Button
            type="button"
            size="xs"
            variant="ghost"
            className="ml-auto text-muted-foreground"
            disabled={busy}
            onClick={() => run(() => resetHelp(helpKey))}
          >
            Reset to default
          </Button>
        )}
      </div>
    </div>
  );
}

export default HelpEditor;
