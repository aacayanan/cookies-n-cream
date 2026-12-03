import { useId, useRef, useState } from "react";
import { ChevronDown, Pencil } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { isAdmin } from "@/lib/auth";
import { filterValues, parseValueListText } from "@/lib/value-lists";
import {
  resetValueList,
  saveValueList,
  useValueList,
} from "@/lib/value-lists-api";

// Text input with a user-maintained value list (GEN-012).
//
// Keyboard: Alt+↓ or F4 opens the list; ↑/↓ move; Enter picks; Esc closes.
// Typing while the list is open filters it. The field stays free text — the
// list helps entry, it does not restrict it.
//
// onChange is called with an event-like { target: { value } } when a value
// is picked, so pages can keep using their usual update(field) handlers.
// Extra props (aria-* from FormField, placeholder, ...) go to the input.
function ValueListInput({ id, listKey, value, onChange, ...inputProps }) {
  const { values, isCustom } = useValueList(listKey);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [editing, setEditing] = useState(false);
  const wrapperRef = useRef(null);
  const inputRef = useRef(null);
  const listboxId = useId();

  const options = filterValues(values, open ? value : "");
  const activeIndex = Math.min(active, Math.max(options.length - 1, 0));

  function openList() {
    setActive(0);
    setOpen(true);
  }

  function closeList() {
    setOpen(false);
    setEditing(false);
  }

  function pick(next) {
    onChange?.({ target: { value: next } });
    closeList();
    inputRef.current?.focus();
  }

  function handleKeyDown(event) {
    if ((event.altKey && event.key === "ArrowDown") || event.key === "F4") {
      event.preventDefault();
      if (open) closeList();
      else openList();
      return;
    }
    if (!open) return;
    if (event.key === "ArrowDown") {
      event.preventDefault();
      setActive((activeIndex + 1) % Math.max(options.length, 1));
    } else if (event.key === "ArrowUp") {
      event.preventDefault();
      setActive(
        (activeIndex - 1 + options.length) % Math.max(options.length, 1),
      );
    } else if (event.key === "Enter") {
      // Pick instead of submitting the surrounding form.
      event.preventDefault();
      if (options[activeIndex] !== undefined) pick(options[activeIndex]);
    } else if (event.key === "Escape") {
      event.preventDefault();
      closeList();
    }
  }

  return (
    <div
      ref={wrapperRef}
      className="relative"
      onBlur={(event) => {
        if (!wrapperRef.current?.contains(event.relatedTarget)) closeList();
      }}
    >
      <Input
        {...inputProps}
        ref={inputRef}
        id={id}
        value={value}
        onChange={(event) => {
          onChange?.(event);
          setActive(0);
        }}
        onKeyDown={handleKeyDown}
        role="combobox"
        autoComplete="off"
        aria-autocomplete="list"
        aria-expanded={open}
        aria-controls={open ? listboxId : undefined}
        aria-activedescendant={
          open && options.length ? `${listboxId}-${activeIndex}` : undefined
        }
        aria-keyshortcuts="Alt+ArrowDown F4"
        className="pr-8"
      />
      <button
        type="button"
        tabIndex={-1}
        data-print-hide
        aria-label="Show list"
        onMouseDown={(event) => event.preventDefault()}
        onClick={() => {
          if (open) closeList();
          else openList();
          inputRef.current?.focus();
        }}
        className="absolute top-0 right-0 flex h-8 w-8 items-center justify-center text-muted-foreground hover:text-foreground"
      >
        <ChevronDown className="size-4" aria-hidden="true" />
      </button>

      {/* Rendered in the page flow, not floating: cards clip overflow. */}
      {open && (
        <div
          data-print-hide
          className="mt-1 rounded-lg border border-border bg-card shadow-sm"
        >
          {editing ? (
            <ValueListEditor
              listKey={listKey}
              values={values}
              isCustom={isCustom}
              onDone={() => {
                setEditing(false);
                inputRef.current?.focus();
              }}
            />
          ) : (
            <>
              <ul
                id={listboxId}
                role="listbox"
                className="max-h-56 overflow-y-auto py-1 text-sm"
              >
                {options.length === 0 && (
                  <li className="px-2.5 py-1.5 text-xs text-muted-foreground">
                    No matches. You can still type any value.
                  </li>
                )}
                {options.map((option, index) => (
                  <li
                    key={option}
                    id={`${listboxId}-${index}`}
                    role="option"
                    aria-selected={index === activeIndex}
                    onMouseDown={(event) => event.preventDefault()}
                    onMouseEnter={() => setActive(index)}
                    onClick={() => pick(option)}
                    className={
                      index === activeIndex
                        ? "cursor-pointer bg-muted px-2.5 py-1.5"
                        : "cursor-pointer px-2.5 py-1.5"
                    }
                  >
                    {option}
                  </li>
                ))}
              </ul>
              {/* UI only: the server enforces admin-only edits. */}
              {isAdmin() && (
                <button
                  type="button"
                  onClick={() => setEditing(true)}
                  className="flex w-full items-center gap-1 border-t border-border px-2.5 py-1.5 text-xs text-muted-foreground hover:text-foreground"
                >
                  <Pencil className="size-3" aria-hidden="true" />
                  Edit list{isCustom ? " (customized)" : ""}
                </button>
              )}
            </>
          )}
        </div>
      )}
    </div>
  );
}

function ValueListEditor({ listKey, values, isCustom, onDone }) {
  const [draft, setDraft] = useState(values.join("\n"));
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const textareaId = useId();
  const parsed = parseValueListText(draft);

  async function run(action) {
    setBusy(true);
    setError("");
    try {
      await action();
      onDone();
    } catch (err) {
      setError(err.message || "Unable to save the list");
      setBusy(false);
    }
  }

  // A div, not a form: this sits inside the page's own <form>.
  return (
    <div
      className="flex flex-col gap-2 p-2.5"
      onKeyDown={(event) => {
        if (event.key === "Escape") {
          event.preventDefault();
          event.stopPropagation();
          onDone();
        }
      }}
    >
      <label htmlFor={textareaId} className="text-xs font-medium">
        One value per line ({parsed.length})
      </label>
      <textarea
        id={textareaId}
        value={draft}
        onChange={(event) => setDraft(event.target.value)}
        rows={8}
        autoFocus
        disabled={busy}
        className="w-full resize-y rounded-md border border-input bg-background px-2 py-1.5 font-mono text-xs outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50"
      />
      {error && <p className="text-xs text-destructive">{error}</p>}
      <div className="flex flex-wrap items-center gap-2">
        <Button
          type="button"
          size="xs"
          disabled={busy || parsed.length === 0}
          onClick={() => run(() => saveValueList(listKey, parsed))}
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
            onClick={() => run(() => resetValueList(listKey))}
          >
            Reset to default
          </Button>
        )}
      </div>
    </div>
  );
}

export default ValueListInput;
