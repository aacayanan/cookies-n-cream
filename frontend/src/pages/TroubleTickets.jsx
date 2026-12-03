import { cloneElement, useEffect, useId, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Button } from "@/components/ui/button";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { currentUser } from "@/lib/auth";
import { listCustomers } from "@/lib/customers-api";
import { ticketRequest } from "@/lib/tickets-api";
import { downloadTicketsCsv } from "@/lib/reports-api";

const statuses = { open: "Open", in_progress: "Being worked", closed: "Closed" };
const modules = {
  manual: "Manual report",
  order_entry: "Order entry",
  inventory: "Inventory",
  shipment_tracking: "Shipment tracking",
};
const ticketPath = "/api/trouble-tickets";
const problemPath = "/api/ticket-problems";
const panel = "rounded-xl border border-border bg-card p-5";
const control = "h-9 w-full rounded-md border border-input bg-background px-2 text-sm";
const emptyFilters = {
  customer: "",
  problem_type: "",
  status: "",
  reported_from: "",
  reported_to: "",
  resolved_from: "",
  resolved_to: "",
};
const filterLabels = {
  customer: "Customer",
  problem_type: "Problem type",
  status: "Status",
  reported_from: "Reported from",
  reported_to: "Reported to",
  resolved_from: "Resolved from",
  resolved_to: "Resolved to",
};

// One-line description of the applied filters for the printed report header.
function filterSummary(filters) {
  const parts = Object.entries(filters)
    .filter(([, value]) => value)
    .map(([key, value]) => {
      const label = filterLabels[key] ?? key;
      const shown = key === "status" ? statuses[value] ?? value : value;
      return `${label}: ${shown}`;
    });
  return parts.length ? parts.join(" · ") : "All tickets";
}

function Field({ label, children }) {
  const id = useId();
  return (
    <div className="grid min-w-0 gap-1 text-sm font-medium">
      <label htmlFor={id}>{label}</label>
      {cloneElement(children, { id })}
    </div>
  );
}

function StatusOptions() {
  return Object.entries(statuses).map(([value, label]) => (
    <option key={value} value={value}>{label}</option>
  ));
}

function Filters({ onApply }) {
  function apply(event) {
    event.preventDefault();
    const values = new FormData(event.currentTarget);
    onApply(Object.fromEntries([...values].filter(([, value]) => value.trim())));
  }

  return (
    <form className={panel} onSubmit={apply} data-print-hide>
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        <Field label="Customer name"><input className={control} name="customer" /></Field>
        <Field label="Problem type"><input className={control} name="problem_type" /></Field>
        <Field label="Status">
          <select className={control} name="status">
            <option value="">All statuses</option>
            <StatusOptions />
          </select>
        </Field>
        {Object.keys(emptyFilters).slice(3).map((name) => (
          <Field key={name} label={name[0].toUpperCase() + name.slice(1).replace("_", " ")}>
            <input className={control} type="date" name={name} />
          </Field>
        ))}
      </div>
      <div className="mt-4 flex gap-2">
        <Button type="submit">Apply filters</Button>
        <Button type="reset" variant="outline" onClick={() => onApply({})}>Clear filters</Button>
      </div>
    </form>
  );
}

function TicketEditor({ ticket, customers, problems, user, initialProblem = "", onSave, onCancel }) {
  const manual = !ticket || ticket.source_module === "manual";
  const admin = user?.role === "admin";
  const editReport = manual && (!ticket || admin || ticket.created_by === user?.id);
  const editLifecycle = Boolean(ticket && admin);
  const [reporter, setReporter] = useState(ticket?.reporter_kind ?? "internal");
  const [classification, setClassification] = useState(ticket?.typical_problem_id ?? initialProblem);
  const [status, setStatus] = useState(ticket?.status ?? "open");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const guide = problems.find((problem) => problem.id === classification);

  async function save(event) {
    event.preventDefault();
    const form = Object.fromEntries(new FormData(event.currentTarget));
    if (ticket && !editLifecycle) delete form.status;
    if (status !== "closed") delete form.resolved_on;
    setBusy(true);
    setError("");
    try {
      const saved = await ticketRequest(
        ticket ? `${ticketPath}/${ticket.id}` : ticketPath,
        ticket ? "PATCH" : "POST",
        form,
      );
      onSave(saved);
    } catch (failure) {
      setError(failure.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className={panel} onSubmit={save} data-print-hide>
      <h2 className="mb-4 text-lg font-semibold">{ticket ? "Edit ticket" : "New ticket"}</h2>
      <div className="grid gap-3 sm:grid-cols-2">
        {editReport && (
          <>
            <Field label="Title"><input className={control} name="title" required defaultValue={ticket?.title} /></Field>
            <Field label="Priority">
              <select className={control} name="priority" defaultValue={ticket?.priority ?? "medium"}>
                <option value="low">Low</option><option value="medium">Medium</option>
                <option value="high">High</option><option value="urgent">Urgent</option>
              </select>
            </Field>
            {(!ticket || ticket.reporter_kind !== "customer" || ticket.customer_id) && (
              <>
                <Field label="Reporter">
                  <select className={control} name="reporter_kind" value={reporter} onChange={(event) => setReporter(event.target.value)}>
                    <option value="internal">Internal</option><option value="customer">Customer</option>
                  </select>
                </Field>
                <Field label={reporter === "customer" ? "Reporting customer" : "Associated customer"}>
                  <select className={control} name="customer_id" required={reporter === "customer"} defaultValue={ticket?.customer_id ?? ""}>
                    <option value="">{reporter === "customer" ? "Select a customer" : "None"}</option>
                    {customers.map((customer) => <option key={customer.id} value={customer.id}>{customer.name}</option>)}
                  </select>
                </Field>
              </>
            )}
            <Field label="Reported date">
              <input className={control} type="date" name="reported_on" required={Boolean(ticket)} defaultValue={ticket?.reported_on ?? new Date().toISOString().slice(0, 10)} />
            </Field>
            <Field label="Detected date"><input className={control} type="date" name="detected_on" defaultValue={ticket?.detected_on ?? ""} /></Field>
            <div className="sm:col-span-2">
              <Field label="Description">
                <textarea className={`${control} h-auto py-2`} rows={3} name="description" required defaultValue={ticket?.description} />
              </Field>
            </div>
          </>
        )}
        <Field label="Typical problem">
          <select className={control} name="typical_problem_id" value={classification} onChange={(event) => setClassification(event.target.value)}>
            <option value="">Custom problem type</option>
            {problems.map((problem) => <option key={problem.id} value={problem.id}>{problem.name}</option>)}
          </select>
        </Field>
        {!guide && (
          <Field label="Problem type"><input className={control} name="problem_type" required defaultValue={ticket?.problem_type} /></Field>
        )}
        {guide?.actions.length > 0 && (
          <div className="sm:col-span-2">
            <p className="text-sm font-medium">Recommended actions</p>
            <ul className="list-disc pl-5 text-sm text-muted-foreground">
              {guide.actions.map((item) => <li key={item.id}>{item.action}</li>)}
            </ul>
          </div>
        )}
        {editLifecycle && (
          <>
            <Field label="Status">
              <select className={control} name="status" value={status} onChange={(event) => setStatus(event.target.value)}><StatusOptions /></select>
            </Field>
            {status === "closed" && (
              <Field label="Resolved date"><input className={control} type="date" name="resolved_on" defaultValue={ticket.resolved_at?.slice(0, 10) ?? ""} /></Field>
            )}
            <div className="sm:col-span-2">
              <Field label="Resolution">
                <textarea className={`${control} h-auto py-2`} rows={3} name="resolution" required={status === "closed"} defaultValue={ticket.resolution ?? ""} />
              </Field>
            </div>
          </>
        )}
      </div>
      {error && <p className="mt-3 text-sm text-destructive" role="alert">{error}</p>}
      <div className="mt-4 flex gap-2">
        <Button type="submit" disabled={busy}>{busy ? "Saving…" : "Save ticket"}</Button>
        <Button type="button" variant="outline" onClick={onCancel}>Cancel</Button>
      </div>
    </form>
  );
}

function TicketDetail({ ticket, user, problems, onEdit, onDelete }) {
  const canEdit = user?.role === "admin" || (ticket.source_module === "manual" && ticket.created_by === user?.id);
  const guide = problems.find((problem) => problem.id === ticket.typical_problem_id);
  const fields = [
    ["Status", statuses[ticket.status]],
    ["Problem type", ticket.problem_type],
    ["Reporter", `${ticket.reporter_name || "Unknown"} (${ticket.reporter_kind})`],
    ["Associated customer", ticket.customer_name],
    ["Priority", ticket.priority],
    ["Reported", ticket.reported_on],
    ["Detected", ticket.detected_on],
    ["Resolved", ticket.resolved_at?.slice(0, 10)],
    ["Source", modules[ticket.source_module]],
  ];
  return (
    <section className={panel} aria-labelledby="ticket-detail" data-print-card>
      <div className="flex flex-wrap justify-between gap-3">
        <h2 id="ticket-detail" className="text-lg font-semibold">#{ticket.ticket_number} {ticket.title}</h2>
        <div className="flex gap-2" data-print-hide>
          {canEdit && <Button type="button" onClick={onEdit}>Edit ticket</Button>}
          {user?.role === "admin" && <Button type="button" variant="destructive" onClick={onDelete}>Delete</Button>}
        </div>
      </div>
      <dl className="mt-4 grid gap-3 text-sm sm:grid-cols-3">
        {fields.map(([label, value]) => (
          <div key={label}><dt className="text-muted-foreground">{label}</dt><dd>{value || "—"}</dd></div>
        ))}
      </dl>
      <div className="mt-4 flex flex-wrap gap-3 text-sm">
        {ticket.order_id && <Link className="underline" to={`/orders/${ticket.order_id}`}>Order #{ticket.order_number}</Link>}
        {ticket.shipment_id && <Link className="underline" to={`/shipments/${ticket.shipment_id}`}>Shipment{ticket.tracking_number ? ` ${ticket.tracking_number}` : ""}</Link>}
        {ticket.inventory_movement_id && (
          <Link className="underline" to={`/inventory?item=${ticket.inventory_item_id}`}>Inventory item</Link>
        )}
      </div>
      {ticket.shortage_lines?.length > 0 && (
        <div className="mt-4">
          <h3 className="text-sm font-medium">Requested items</h3>
          <ul className="list-disc pl-5 text-sm">
            {ticket.shortage_lines.map((line) => (
              <li key={line.inventory_item_id}>
                {line.quantity} × <Link className="underline" to={`/inventory?item=${line.inventory_item_id}`}>{line.inventory_item_id}</Link>
              </li>
            ))}
          </ul>
        </div>
      )}
      {[
        ["Description", ticket.description],
        ["Resolution", ticket.resolution],
      ].map(([label, value]) => (
        <div className="mt-4" key={label}>
          <h3 className="text-sm font-medium">{label}</h3>
          <p className="whitespace-pre-wrap text-sm">{value || "—"}</p>
        </div>
      ))}
      {guide?.actions.length > 0 && (
        <div className="mt-4">
          <h3 className="text-sm font-medium">Recommended actions</h3>
          <ul className="list-disc pl-5 text-sm">
            {guide.actions.map((item) => <li key={item.id}>{item.action}</li>)}
          </ul>
        </div>
      )}
    </section>
  );
}

function GuideEntry({ label, value = "", onSave, onDelete, disabled }) {
  async function submit(event) {
    event.preventDefault();
    const form = event.currentTarget;
    const saved = await onSave(new FormData(form).get("text"));
    if (saved && !value) form.reset();
  }

  return (
    <form className="flex flex-wrap items-end gap-2" onSubmit={submit}>
      <div className="min-w-44 flex-1">
        <Field label={label}><input name="text" className={control} defaultValue={value} required /></Field>
      </div>
      <Button type="submit" size="lg" variant="outline" disabled={disabled}>{value ? "Save" : "Add"}</Button>
      {onDelete && (
        <Button type="button" size="lg" variant="destructive" disabled={disabled} onClick={onDelete}>Delete</Button>
      )}
    </form>
  );
}

function ProblemGuide({ problems, admin, onChanged, onUse }) {
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function change(path, method, data, confirmation) {
    if (confirmation && !window.confirm(confirmation)) return false;
    setBusy(true);
    setError("");
    try {
      await ticketRequest(path, method, data);
      await onChanged();
      return true;
    } catch (failure) {
      setError(failure.message);
      return false;
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className={panel} aria-labelledby="problem-guide" data-print-hide>
      <h2 className="mb-4 text-lg font-semibold" id="problem-guide">Typical problems and recommended actions</h2>
      {admin && <GuideEntry label="New typical problem" disabled={busy} onSave={(name) => change(problemPath, "POST", { name })} />}
      {problems.length === 0 && <p className="mt-3 text-sm text-muted-foreground">No typical problems yet.</p>}
      {problems.map((problem) => {
        const path = `${problemPath}/${problem.id}`;
        return (
          <details className="mt-3 rounded-lg border border-border p-3" key={problem.id}>
            <summary className="cursor-pointer text-sm font-medium">{problem.name}</summary>
            <div className="mt-3 grid gap-3">
              <Button className="w-fit" type="button" variant="outline" onClick={() => onUse(problem.id)}>Create ticket for this problem</Button>
              {admin && (
                <GuideEntry
                  key={problem.name} label="Problem name" value={problem.name} disabled={busy}
                  onSave={(name) => change(path, "PATCH", { name })}
                  onDelete={() => change(path, "DELETE", undefined, "Delete this problem and its recommended actions?")}
                />
              )}
              {problem.actions.map((item) => admin ? (
                <GuideEntry
                  key={`${item.id}-${item.action}`} label="Recommended action" value={item.action} disabled={busy}
                  onSave={(action) => change(`${path}/actions/${item.id}`, "PATCH", { action })}
                  onDelete={() => change(`${path}/actions/${item.id}`, "DELETE", undefined, "Delete this recommended action?")}
                />
              ) : <p key={item.id} className="text-sm">{item.action}</p>)}
              {admin && <GuideEntry label="New recommended action" disabled={busy} onSave={(action) => change(`${path}/actions`, "POST", { action })} />}
              {!admin && problem.actions.length === 0 && <p className="text-sm text-muted-foreground">No recommended actions yet.</p>}
            </div>
          </details>
        );
      })}
      {error && <p className="mt-3 text-sm text-destructive" role="alert">{error}</p>}
    </section>
  );
}

export default function TroubleTickets() {
  const [params, setParams] = useSearchParams();
  const selection = params.get("ticket");
  const [filters, setFilters] = useState({});
  const [rows, setRows] = useState(null);
  const [ticket, setTicket] = useState(null);
  const [editor, setEditor] = useState(null);
  const [guideOpen, setGuideOpen] = useState(false);
  const [customers, setCustomers] = useState([]);
  const [problems, setProblems] = useState([]);
  const [revision, setRevision] = useState(0);
  const [listError, setListError] = useState("");
  const [detailError, setDetailError] = useState("");
  const [lookupError, setLookupError] = useState("");
  const [message, setMessage] = useState("");
  const user = currentUser();

  useEffect(() => {
    let active = true;
    const query = new URLSearchParams(filters).toString();
    ticketRequest(query ? `${ticketPath}?${query}` : ticketPath)
      .then((data) => { if (active) { setRows(data); setListError(""); } })
      .catch((failure) => { if (active) setListError(failure.message); });
    return () => { active = false; };
  }, [filters, revision]);

  useEffect(() => {
    if (!selection) return;
    let active = true;
    ticketRequest(`${ticketPath}/${encodeURIComponent(selection)}`)
      .then((data) => { if (active) { setTicket(data); setDetailError(""); } })
      .catch((failure) => { if (active) setDetailError(failure.message); });
    return () => { active = false; };
  }, [selection, revision]);

  useEffect(() => {
    let active = true;
    Promise.all([listCustomers(), ticketRequest(problemPath)])
      .then(([customerList, problemList]) => {
        if (active) { setCustomers(customerList); setProblems(problemList); }
      })
      .catch((failure) => { if (active) setLookupError(failure.message); });
    return () => { active = false; };
  }, []);

  function select(id) {
    setDetailError("");
    setEditor(null);
    setGuideOpen(false);
    setParams(id ? { ticket: id } : {});
  }

  function startTicket(problem = "") {
    select(null);
    setMessage("");
    setEditor({ problem });
  }

  function saved(data) {
    select(data.id);
    setTicket(data);
    setMessage(`Ticket #${data.ticket_number} saved.`);
    setRevision((value) => value + 1);
  }

  async function remove() {
    if (!window.confirm(`Delete ticket #${ticket.ticket_number}?`)) return;
    try {
      await ticketRequest(`${ticketPath}/${ticket.id}`, "DELETE");
      select(null);
      setMessage("Ticket deleted.");
      setRevision((value) => value + 1);
    } catch (failure) {
      setDetailError(failure.message);
    }
  }

  return (
    <div className="grid gap-5">
      <header data-print-only className="border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Trouble tickets · {filterSummary(filters)} · printed{" "}
          {new Date().toLocaleDateString()}
        </p>
      </header>
      <header className="flex flex-wrap items-center justify-between gap-3">
        <h1 className="text-2xl font-semibold tracking-tight">Trouble tickets</h1>
        <div className="flex items-center gap-2" data-print-hide>
          <ScreenHelp screen="trouble-tickets" />
          <PrintButton />
          {/* TKT-013 (C6): export exactly the tickets the filters below select. */}
          <Button
            type="button" variant="outline"
            onClick={() => downloadTicketsCsv(filters).catch((failure) => setListError(failure.message))}
          >
            Export CSV
          </Button>
          <Button type="button" variant="outline" aria-expanded={guideOpen} onClick={() => setGuideOpen(!guideOpen)}>Problem guide</Button>
          <Button type="button" onClick={() => startTicket()}>New ticket</Button>
        </div>
      </header>
      {message && <p className="text-sm text-muted-foreground" role="status" data-print-hide>{message}</p>}
      {[lookupError, detailError, listError].filter(Boolean).map((error, index) => (
        <p key={index} className="text-sm text-destructive" role="alert">{error}</p>
      ))}
      {guideOpen && (
        <ProblemGuide
          problems={problems} admin={user?.role === "admin"} onUse={startTicket}
          onChanged={async () => setProblems(await ticketRequest(problemPath))}
        />
      )}
      {editor && (
        <TicketEditor
          key={editor.ticket?.id ?? `new-${editor.problem}`} ticket={editor.ticket} user={user} initialProblem={editor.problem}
          customers={customers} problems={problems} onSave={saved} onCancel={() => setEditor(null)}
        />
      )}
      {!editor && ticket?.id === selection && (
        <TicketDetail ticket={ticket} user={user} problems={problems} onEdit={() => setEditor({ ticket })} onDelete={remove} />
      )}
      <Filters onApply={setFilters} />
      <section className="overflow-x-auto print:overflow-visible rounded-xl border border-border bg-card" aria-label="Ticket results" data-print-card>
        {rows === null && !listError && <p className="p-4 text-sm">Loading tickets…</p>}
        {rows?.length === 0 && <p className="p-4 text-sm text-muted-foreground">No tickets match these filters.</p>}
        {rows?.length > 0 && (
          <table className="w-full text-left text-sm">
            <thead className="border-b bg-muted/50">
              <tr>{["Ticket", "Problem type", "Customer", "Status", "Reported", "Resolved"].map((label) => <th key={label} scope="col" className="whitespace-nowrap px-4 py-3 font-medium">{label}</th>)}</tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr className="border-b last:border-b-0" key={row.id}>
                  <td className="px-4 py-3">
                    <Link
                      className="font-medium underline"
                      aria-current={selection === row.id || undefined}
                      onClick={() => { setEditor(null); setDetailError(""); setGuideOpen(false); }}
                      to={`?ticket=${row.id}`}
                    >
                      #{row.ticket_number} {row.title}
                    </Link>
                  </td>
                  <td className="px-4 py-3">{row.problem_type}</td>
                  <td className="px-4 py-3">{row.customer_name || "—"}</td>
                  <td className="whitespace-nowrap px-4 py-3">{statuses[row.status]}</td>
                  <td className="px-4 py-3">{row.reported_on}</td>
                  <td className="px-4 py-3">{row.resolved_at?.slice(0, 10) || "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </section>
    </div>
  );
}
