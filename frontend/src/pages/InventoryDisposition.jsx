import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { listInventory } from "@/lib/orders-api";
import { formatPeriodLabel, getInventoryDisposition } from "@/lib/reports-api";

const selectClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

const PERIOD_LABELS = { week: "Weekly", month: "Monthly", year: "Yearly" };

function localIso(date) {
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 10);
}

function defaultFilters() {
  const now = new Date();
  return {
    period: "month",
    from: localIso(new Date(now.getFullYear(), 0, 1)),
    to: localIso(now),
    itemId: "",
  };
}

function formatDay(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString();
}

// Inventory disposition summary (INV-010): units shipped, defective and
// spoiled per week, month or year. Filters give the "parts" view (GEN-018);
// Print / Preview prints what is on screen (GEN-017).
function InventoryDisposition() {
  const [items, setItems] = useState([]);
  const [filters, setFilters] = useState(defaultFilters);
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listInventory()
      .then(setItems)
      .catch(() => setItems([]));
  }, []);

  // Initial run with the default filters (this year, monthly, all items).
  useEffect(() => {
    let ignore = false;
    getInventoryDisposition(defaultFilters())
      .then((data) => {
        if (!ignore) setReport(data);
      })
      .catch((err) => {
        if (!ignore)
          setError(
            err instanceof Error ? err.message : "Unable to load the report",
          );
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });
    return () => {
      ignore = true;
    };
  }, []);

  async function run(event) {
    event.preventDefault();
    setLoading(true);
    setError("");
    try {
      setReport(await getInventoryDisposition(filters));
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load the report",
      );
    } finally {
      setLoading(false);
    }
  }

  function update(field) {
    return (event) =>
      setFilters((prev) => ({ ...prev, [field]: event.target.value }));
  }

  const selectedItem = items.find((item) => String(item.id) === filters.itemId);

  return (
    <div>
      <header data-print-only className="mb-6 border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Inventory disposition · {report ? PERIOD_LABELS[report.period] : ""} ·{" "}
          {report ? `${formatDay(report.from)} – ${formatDay(report.to)}` : ""}
          {selectedItem ? ` · ${selectedItem.name}` : " · All items"}
          {" · "}printed {new Date().toLocaleDateString()}
        </p>
      </header>

      <Link
        to="/reports"
        data-print-hide
        className="inline-flex items-center gap-1 text-sm text-muted-foreground hover:text-foreground"
      >
        <ArrowLeft className="size-4" aria-hidden="true" />
        Reports
      </Link>

      <div className="mt-3 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">
          Inventory disposition
        </h1>
        <div className="flex items-center gap-2" data-print-hide>
          <ScreenHelp screen="inventory-disposition" />
          <PrintButton />
        </div>
      </div>
      <p className="mt-2 text-sm text-muted-foreground">
        Units that left inventory, and why: shipped, defective, or spoiled.
      </p>

      <form
        data-print-hide
        className="mt-6 flex flex-wrap items-end gap-3"
        onSubmit={run}
      >
        <div className="w-32">
          <Label htmlFor="disposition-period" className="text-xs">
            Group by
          </Label>
          <select
            id="disposition-period"
            value={filters.period}
            onChange={update("period")}
            className={`${selectClasses} mt-1`}
          >
            <option value="week">Week</option>
            <option value="month">Month</option>
            <option value="year">Year</option>
          </select>
        </div>
        <div>
          <Label htmlFor="disposition-from" className="text-xs">
            From
          </Label>
          <Input
            id="disposition-from"
            type="date"
            value={filters.from}
            onChange={update("from")}
            className="mt-1"
          />
        </div>
        <div>
          <Label htmlFor="disposition-to" className="text-xs">
            To
          </Label>
          <Input
            id="disposition-to"
            type="date"
            value={filters.to}
            onChange={update("to")}
            className="mt-1"
          />
        </div>
        <div className="w-64">
          <Label htmlFor="disposition-item" className="text-xs">
            Item
          </Label>
          <select
            id="disposition-item"
            value={filters.itemId}
            onChange={update("itemId")}
            className={`${selectClasses} mt-1`}
          >
            <option value="">All items</option>
            {items.map((item) => (
              <option key={item.id} value={item.id}>
                {item.name}
                {item.sku ? ` (${item.sku})` : ""}
              </option>
            ))}
          </select>
        </div>
        <Button type="submit" disabled={loading}>
          {loading ? "Loading…" : "Run report"}
        </Button>
      </form>

      {error && (
        <p className="mt-4 text-sm font-medium text-destructive" role="alert">
          {error}
        </p>
      )}

      {report && (
        <div className="mt-6 grid grid-cols-4 gap-3" data-print-card>
          <Summary label="Shipped" value={report.totals.shipped} />
          <Summary label="Defective" value={report.totals.defective} />
          <Summary label="Spoilage" value={report.totals.spoilage} />
          <Summary label="Total out" value={report.totals.total} />
        </div>
      )}

      {report && (
        <Card className="mt-6" data-print-card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>{PERIOD_LABELS[report.period]} summary</CardTitle>
          </CardHeader>
          <CardContent>
            {report.periods.length === 0 ? (
              <p className="text-sm text-muted-foreground">
                No stock left inventory in this date range.
              </p>
            ) : (
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs text-muted-foreground">
                    <th className="py-2">Period</th>
                    <th className="py-2 text-right">Shipped</th>
                    <th className="py-2 text-right">Defective</th>
                    <th className="py-2 text-right">Spoilage</th>
                    <th className="py-2 text-right">Total out</th>
                  </tr>
                </thead>
                <tbody>
                  {report.periods.map((row) => (
                    <tr
                      key={row.period_start}
                      className="border-b border-border"
                    >
                      <td className="py-2">
                        {formatPeriodLabel(row.period_start, report.period)}
                      </td>
                      <td className="py-2 text-right">{row.shipped}</td>
                      <td className="py-2 text-right">{row.defective}</td>
                      <td className="py-2 text-right">{row.spoilage}</td>
                      <td className="py-2 text-right font-medium">
                        {row.total}
                      </td>
                    </tr>
                  ))}
                </tbody>
                <tfoot>
                  <tr className="font-medium">
                    <td className="py-2">Total</td>
                    <td className="py-2 text-right">{report.totals.shipped}</td>
                    <td className="py-2 text-right">
                      {report.totals.defective}
                    </td>
                    <td className="py-2 text-right">
                      {report.totals.spoilage}
                    </td>
                    <td className="py-2 text-right">{report.totals.total}</td>
                  </tr>
                </tfoot>
              </table>
            )}
          </CardContent>
        </Card>
      )}
    </div>
  );
}

function Summary({ label, value }) {
  return (
    <div className="rounded-lg border border-border p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 text-lg font-semibold">{value}</p>
    </div>
  );
}

export default InventoryDisposition;
