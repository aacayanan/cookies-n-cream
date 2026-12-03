import { Children, cloneElement, isValidElement, useState } from "react";
import { Pencil } from "lucide-react";
import { Label } from "@/components/ui/label";
import HelpEditor from "@/components/HelpEditor";
import { isAdmin } from "@/lib/auth";
import { getFieldHelp } from "@/lib/help-content";
import { useHelpText } from "@/lib/help-api";

// Shared form field with field-level help (GEN-022).
//
// - Marks mandatory fields with * and announces "required" to screen readers.
// - Shows the field's help text while focus is inside the field.
// - Wires aria-describedby / aria-required / aria-invalid onto the control,
//   so the single child must be an input, select, or textarea that accepts them.
//
// Usage:
//   <FormField id="name" helpKey="customer.name" label="Name" error={errors.name}>
//     <Input id="name" ... />
//   </FormField>
function FormField({ id, label, helpKey, required, error, children }) {
  const [focused, setFocused] = useState(false);
  const [editing, setEditing] = useState(false);
  const help = helpKey ? getFieldHelp(helpKey) : null;
  // The org's edited text (GEN-019) wins over the built-in default.
  const { text: helpText, isCustom } = useHelpText(helpKey, help?.text);
  // UI only: the server enforces admin-only edits (GEN-020).
  const canEdit = Boolean(help) && isAdmin();
  const isRequired = required ?? help?.required ?? false;

  const helpId = help ? `${id}-help` : undefined;
  const errorId = error ? `${id}-error` : undefined;
  const describedBy = [errorId, helpId].filter(Boolean).join(" ") || undefined;

  const control = Children.only(children);
  const enhanced = isValidElement(control)
    ? cloneElement(control, {
        "aria-describedby": describedBy,
        "aria-required": isRequired || undefined,
        "aria-invalid": Boolean(error) || undefined,
      })
    : control;

  return (
    <div
      className="flex flex-col gap-2"
      onFocus={() => setFocused(true)}
      onBlur={(event) => {
        // Stay open while focus moves between elements inside this field.
        if (!event.currentTarget.contains(event.relatedTarget))
          setFocused(false);
      }}
    >
      <Label htmlFor={id}>
        {label}
        {isRequired && (
          <>
            <span aria-hidden="true" className="text-destructive">
              *
            </span>
            <span className="sr-only">(required)</span>
          </>
        )}
      </Label>

      {enhanced}

      {error && (
        <p id={errorId} className="text-xs text-destructive">
          {error}
        </p>
      )}

      {help && (
        <p
          id={helpId}
          data-print-hide
          className={
            focused && !editing
              ? "rounded-md bg-muted px-2.5 py-1.5 text-xs text-muted-foreground"
              : "sr-only"
          }
        >
          {isRequired ? "Required. " : "Optional. "}
          {helpText}
        </p>
      )}

      {canEdit && focused && !editing && (
        <button
          type="button"
          data-print-hide
          onClick={() => setEditing(true)}
          className="inline-flex w-fit items-center gap-1 text-xs text-muted-foreground hover:text-foreground"
        >
          <Pencil className="size-3" aria-hidden="true" />
          Edit help{isCustom ? " (customized)" : ""}
        </button>
      )}

      {canEdit && editing && (
        <HelpEditor
          helpKey={helpKey}
          text={helpText}
          isCustom={isCustom}
          onDone={() => {
            // The editor unmounts with focus inside it, so no blur fires.
            setEditing(false);
            setFocused(false);
          }}
        />
      )}
    </div>
  );
}

export default FormField;
