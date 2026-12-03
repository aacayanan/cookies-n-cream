import { useState } from "react";
import { CircleHelp, Pencil, X } from "lucide-react";
import { Button } from "@/components/ui/button";
import HelpEditor from "@/components/HelpEditor";
import { isAdmin } from "@/lib/auth";
import { getScreenHelp } from "@/lib/help-content";
import { useHelpText } from "@/lib/help-api";

// Screen-level help (GEN-021): a Help button that toggles a short panel
// explaining the current screen. Hidden when printing.
//
// Usage: <ScreenHelp screen="customers" />
function ScreenHelp({ screen }) {
  const [open, setOpen] = useState(false);
  const [editing, setEditing] = useState(false);
  const help = getScreenHelp(screen);
  // The org's edited text (GEN-019) wins over the built-in default.
  const { text: body, isCustom } = useHelpText(screen, help?.body);
  if (!help) return null;

  const panelId = `screen-help-${screen}`;

  return (
    <div className="relative" data-print-hide>
      <Button
        type="button"
        variant="ghost"
        aria-expanded={open}
        aria-controls={panelId}
        onClick={() => setOpen((prev) => !prev)}
      >
        <CircleHelp aria-hidden="true" />
        Help
      </Button>

      {open && (
        <div
          id={panelId}
          role="region"
          aria-label={`${help.title} help`}
          className="absolute top-full right-0 z-10 mt-2 w-80 rounded-lg border border-border bg-card p-4 text-sm shadow-md"
        >
          <div className="flex items-start justify-between gap-4">
            <p className="font-medium">{help.title}</p>
            <button
              type="button"
              onClick={() => {
                setOpen(false);
                setEditing(false);
              }}
              className="text-muted-foreground hover:text-foreground"
              aria-label="Close help"
            >
              <X className="size-4" aria-hidden="true" />
            </button>
          </div>
          {editing ? (
            <div className="mt-2">
              <HelpEditor
                helpKey={screen}
                text={body}
                isCustom={isCustom}
                onDone={() => setEditing(false)}
              />
            </div>
          ) : (
            <>
              <p className="mt-2 text-muted-foreground">{body}</p>
              {/* UI only: the server enforces admin-only edits (GEN-020). */}
              {isAdmin() && (
                <button
                  type="button"
                  onClick={() => setEditing(true)}
                  className="mt-3 inline-flex items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
                >
                  <Pencil className="size-3" aria-hidden="true" />
                  Edit help{isCustom ? " (customized)" : ""}
                </button>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}

export default ScreenHelp;
