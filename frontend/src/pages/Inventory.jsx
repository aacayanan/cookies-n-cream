import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import { isAdmin } from "@/lib/auth";
import { ticketRequest } from "@/lib/tickets-api";

const input = "h-9 w-full rounded-md border border-input bg-background px-2 text-sm";

export default function Inventory() {
  const [params, setParams] = useSearchParams();
  const selectedId = params.get("item");
  const [items, setItems] = useState(null);
  const [recording, setRecording] = useState(null);
  const [ticket, setTicket] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const admin = isAdmin();

  useEffect(() => {
    let active = true;
    ticketRequest("/api/inventory")
      .then((data) => { if (active) setItems(data); })
      .catch((failure) => { if (active) setError(failure.message); });
    return () => { active = false; };
  }, []);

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
      <h1 className="text-2xl font-semibold tracking-tight">Inventory</h1>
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
      {selectedId && <Button type="button" className="w-fit" variant="outline" onClick={() => setParams({})}>Show all inventory</Button>}
      {items === null && !error && <p className="text-sm">Loading inventory…</p>}
      {items && (
        <div className="overflow-x-auto rounded-xl border border-border bg-card">
          <table className="w-full text-left text-sm">
            <thead className="border-b bg-muted/50">
              <tr>{["Product", "SKU", "On hand", "Committed", "Available", ...(admin ? ["Actions"] : [])].map((label) => (
                <th className="whitespace-nowrap px-4 py-3 font-medium" key={label} scope="col">{label}</th>
              ))}</tr>
            </thead>
            <tbody>
              {items.filter((item) => !selectedId || item.id === selectedId).map((item) => (
                <tr className="border-b last:border-b-0" key={item.id}>
                  <td className="px-4 py-3 font-medium">{item.name}</td>
                  <td className="px-4 py-3">{item.sku}</td>
                  <td className="px-4 py-3">{item.quantity_on_hand}</td>
                  <td className="px-4 py-3">{item.quantity_committed}</td>
                  <td className="px-4 py-3">{item.quantity_available}</td>
                  {admin && (
                    <td className="px-4 py-3">
                      <Button type="button" variant="outline" disabled={busy || item.quantity_available < 1} onClick={() => { setRecording(item); setTicket(null); setError(""); }}>
                        Record removal
                      </Button>
                    </td>
                  )}
                </tr>
              ))}
              {!items.some((item) => !selectedId || item.id === selectedId) && (
                <tr><td className="px-4 py-3 text-muted-foreground" colSpan={admin ? 6 : 5}>No inventory items found.</td></tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
