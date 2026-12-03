import { useEffect, useMemo, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { ChevronDown, IceCreamBowl } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { isAdmin } from "@/lib/auth";
import { listFlavors } from "@/lib/flavors-api";
import { flavorImage } from "@/lib/inventory-images";
import { ticketRequest } from "@/lib/tickets-api";

const input = "h-9 w-full rounded-md border border-input bg-background px-2 text-sm";

function FlavorCard({ flavor, skus, focusItemId, admin, busy, onRecord }) {
  const [pickedId, setPickedId] = useState(null);
  const image = flavorImage(flavor.image_key);

  // `skus === null` means inventory is still loading. The `?item=` link from a
  // trouble ticket preselects that size; otherwise the first size is shown.
  const selected =
    skus?.find((item) => item.id === (pickedId ?? focusItemId)) ??
    skus?.[0] ??
    null;

  return (
    <Card>
      {image ? (
        <img
          src={image}
          alt={flavor.name}
          loading="lazy"
          className="aspect-[4/3] w-full object-cover"
        />
      ) : (
        <div
          className="flex aspect-[4/3] w-full items-center justify-center bg-muted"
          aria-hidden="true"
        >
          <IceCreamBowl className="size-10 text-muted-foreground/60" />
        </div>
      )}
      <CardHeader>
        <CardTitle>{flavor.name}</CardTitle>
        {flavor.description && (
          <CardDescription>{flavor.description}</CardDescription>
        )}
      </CardHeader>
      <CardContent>
        {skus === null ? (
          <p className="text-sm text-muted-foreground">Loading stock…</p>
        ) : skus.length === 0 ? (
          <p className="text-sm text-muted-foreground">
            No stock items for this flavor yet.
          </p>
        ) : (
          <div className="grid gap-3">
            <div className="flex items-end justify-between gap-3">
              <label className="grid flex-1 gap-1 text-sm">
                <span className="text-xs font-medium tracking-wide text-muted-foreground uppercase">
                  Size
                </span>
                <div className="relative">
                  <select
                    className={`${input} appearance-none pr-8`}
                    value={selected.id}
                    onChange={(event) => setPickedId(event.target.value)}
                  >
                    {skus.map((item) => (
                      <option key={item.id} value={item.id}>
                        {item.container_size_name || "Unspecified size"}
                      </option>
                    ))}
                  </select>
                  <ChevronDown
                    className="pointer-events-none absolute top-1/2 right-2.5 size-4 -translate-y-1/2 text-muted-foreground"
                    aria-hidden="true"
                  />
                </div>
              </label>
              <div className="text-right">
                <p className="text-2xl font-semibold tracking-tight tabular-nums">
                  {selected.quantity_available}
                </p>
                <p className="text-xs text-muted-foreground">available</p>
              </div>
            </div>
            <div className="flex flex-wrap items-center justify-between gap-2 border-t border-border pt-3">
              <p className="text-xs text-muted-foreground">{selected.sku}</p>
              {admin && (
                <Button
                  type="button"
                  variant="outline"
                  disabled={busy || selected.quantity_available < 1}
                  onClick={() => onRecord(selected)}
                >
                  Record removal
                </Button>
              )}
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

export default function Inventory() {
  const [params, setParams] = useSearchParams();
  const selectedId = params.get("item");
  const [items, setItems] = useState(null);
  const [flavors, setFlavors] = useState(null);
  const [recording, setRecording] = useState(null);
  const [ticket, setTicket] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [flavorError, setFlavorError] = useState("");
  const admin = isAdmin();

  useEffect(() => {
    let active = true;

    // Fetch independently: a flavor-catalogue problem must not hide the stock,
    // and an inventory problem must not hide the cards.
    ticketRequest("/api/inventory")
      .then((rows) => {
        if (active) setItems(rows);
      })
      .catch((failure) => {
        if (active) setError(failure.message);
      });

    listFlavors()
      .then((rows) => {
        if (active) setFlavors(rows);
      })
      .catch((failure) => {
        if (active) setFlavorError(failure.message);
      });

    return () => {
      active = false;
    };
  }, []);

  // Inventory arrives flat; group it by flavor so each card can offer that
  // flavor's sizes. Flavors with no stock still render with an empty state.
  const skusByFlavor = useMemo(() => {
    const grouped = {};
    for (const item of items ?? []) {
      if (!item.flavor_id || item.is_active === false) continue;
      (grouped[item.flavor_id] ??= []).push(item);
    }
    for (const skus of Object.values(grouped)) {
      skus.sort(
        (a, b) =>
          (a.container_size_sort_order ?? 0) -
            (b.container_size_sort_order ?? 0) ||
          a.sku.localeCompare(b.sku),
      );
    }
    return grouped;
  }, [items]);

  // A trouble ticket links to /inventory?item=<id>: show that flavor's card
  // and let it preselect the size. An unknown/retired item falls back to the
  // full grid.
  const focusItem = selectedId
    ? (items ?? []).find((item) => item.id === selectedId)
    : null;
  const visibleFlavors =
    focusItem && flavors
      ? flavors.filter((flavor) => flavor.id === focusItem.flavor_id)
      : flavors;

  async function saveRemoval(event) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setError("");
    setBusy(true);
    try {
      const data = await ticketRequest(`/api/inventory/${recording.id}/removals`, "POST", {
        quantity: Number(form.get("quantity")),
        disposition: form.get("disposition"),
        notes: form.get("notes"),
      });
      setTicket(data);
      setRecording(null);
      setItems(await ticketRequest("/api/inventory"));
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="grid gap-5">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">Inventory</h1>
        <p className="mt-1 text-sm text-muted-foreground">
          The flavor catalogue and its current stock.
        </p>
      </div>
      {ticket && (
        <p className="rounded-lg border bg-card p-3 text-sm" role="status">
          Removal recorded. <Link className="font-medium underline" to={`/trouble-tickets?ticket=${ticket.ticket_id}`}>View ticket #{ticket.ticket_number}</Link>
        </p>
      )}
      {error && <p className="text-sm text-destructive" role="alert">{error}</p>}
      {recording && (
        <form key={recording.id} className="rounded-xl border border-border bg-card p-5" onSubmit={saveRemoval}>
          <h2 className="text-lg font-semibold">Record removal from {recording.name}</h2>
          <p className="mb-4 text-sm text-muted-foreground">Defect and spoilage removals open a trouble ticket.</p>
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="grid gap-1 text-sm">
              <label htmlFor="removal-reason">Reason</label>
              <select className={input} id="removal-reason" name="disposition" required>
                <option value="">Select a reason</option>
                <option value="defective">Defective product</option>
                <option value="spoilage">Product spoilage</option>
              </select>
            </div>
            <label className="grid gap-1 text-sm">Quantity
              <input className={input} name="quantity" type="number" min="1" max={recording.quantity_available} step="1" required />
            </label>
            <label className="grid gap-1 text-sm sm:col-span-2">Notes
              <textarea className={`${input} h-auto py-2`} name="notes" rows={3} />
            </label>
          </div>
          <div className="mt-4 flex gap-2">
            <Button type="submit" disabled={busy}>{busy ? "Recording…" : "Record removal"}</Button>
            <Button type="button" variant="outline" disabled={busy} onClick={() => setRecording(null)}>Cancel</Button>
          </div>
        </form>
      )}

      <section className="grid gap-4">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <h2 className="text-lg font-semibold tracking-tight">Flavors</h2>
          {selectedId && (
            <Button type="button" variant="outline" onClick={() => setParams({})}>
              Show all flavors
            </Button>
          )}
        </div>
        {flavorError && (
          <p className="text-sm text-destructive" role="alert">
            {flavorError}
          </p>
        )}
        {flavors === null && !flavorError && (
          <p className="text-sm text-muted-foreground">Loading flavors…</p>
        )}
        {visibleFlavors && visibleFlavors.length === 0 && (
          <p className="text-sm text-muted-foreground">
            No flavors in the catalogue yet.
          </p>
        )}
        {visibleFlavors && visibleFlavors.length > 0 && (
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
            {visibleFlavors.map((flavor) => (
              <FlavorCard
                key={flavor.id}
                flavor={flavor}
                skus={
                  items === null ? null : (skusByFlavor[flavor.id] ?? [])
                }
                focusItemId={selectedId}
                admin={admin}
                busy={busy}
                onRecord={(item) => {
                  setRecording(item);
                  setTicket(null);
                  setError("");
                }}
              />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
