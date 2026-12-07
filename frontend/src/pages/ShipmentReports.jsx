import { useEffect, useState } from "react";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { StatusPill } from "@/components/StatusPill";
import { formatMoney } from "@/lib/format";
import {
  getLostDamagedReport,
  getReadyToShipReport,
  getShippedNotDeliveredReport,
} from "@/lib/shipments-api";

function formatDate(value) {
  if (!value) return "—";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleDateString();
}

// The three shipment-status reports (SHP-012/013/014). Print / Preview uses
// the shared C6 print facility (GEN-017): filters and buttons are hidden on
// paper and each card is kept on one page where possible.
function ShipmentReports() {
  const [readyToShip, setReadyToShip] = useState([]);
  const [notDelivered, setNotDelivered] = useState([]);
  const [lostDamaged, setLostDamaged] = useState([]);
  const [summary, setSummary] = useState(null);
  const [period, setPeriod] = useState({ from: "", to: "" });
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let ignore = false;

    Promise.all([
      getReadyToShipReport(),
      getShippedNotDeliveredReport(),
      getLostDamagedReport(),
    ])
      .then(([ready, open, damaged]) => {
        if (ignore) return;
        setReadyToShip(ready);
        setNotDelivered(open);
        setLostDamaged(damaged.data);
        setSummary(damaged.summary);
        setError("");
      })
      .catch((err) => {
        if (ignore) return;
        setError(
          err instanceof Error ? err.message : "Unable to load the reports",
        );
      })
      .finally(() => {
        if (!ignore) setLoading(false);
      });

    return () => {
      ignore = true;
    };
  }, []);

  async function loadLostDamaged(event) {
    event.preventDefault();
    setError("");
    try {
      const result = await getLostDamagedReport(period);
      setLostDamaged(result.data);
      setSummary(result.summary);
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load the report",
      );
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <header data-print-only className="border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Shipment reports · printed {new Date().toLocaleDateString()}
        </p>
      </header>
      <div>
        <div className="flex flex-wrap items-center justify-between gap-4">
          <h1 className="text-2xl font-semibold tracking-tight">
            Shipment reports
          </h1>
          <div className="flex items-center gap-2" data-print-hide>
            <ScreenHelp screen="shipment-reports" />
            <PrintButton />
          </div>
        </div>
        <p className="mt-2 text-sm text-muted-foreground">
          Ready to ship, shipped but not delivered, and lost or damaged
          shipments.
        </p>
      </div>

      {error && (
        <p className="text-sm font-medium text-destructive" role="alert">
          {error}
        </p>
      )}
      {loading && (
        <p className="text-sm text-muted-foreground">Loading reports…</p>
      )}

      <Card data-print-card>
        <CardHeader className="border-b border-border pb-4">
          <CardTitle>Ready to ship (SHP-012)</CardTitle>
        </CardHeader>
        <CardContent>
          {readyToShip.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No order is ready to ship.
            </p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="py-2">Order</th>
                  <th className="py-2">Customer</th>
                  <th className="py-2 text-right">Total</th>
                </tr>
              </thead>
              <tbody>
                {readyToShip.map((row) => (
                  <tr key={row.order_id} className="border-b border-border">
                    <td className="py-2">#{row.order_number}</td>
                    <td className="py-2">{row.customer_name}</td>
                    <td className="py-2 text-right tabular-nums">
                      {formatMoney(row.order_total)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      <Card data-print-card>
        <CardHeader className="border-b border-border pb-4">
          <CardTitle>Shipped but not delivered (SHP-013)</CardTitle>
        </CardHeader>
        <CardContent>
          {notDelivered.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Every shipment has been delivered.
            </p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="py-2">Order</th>
                  <th className="py-2">Customer</th>
                  <th className="py-2">Status</th>
                  <th className="py-2">Shipped</th>
                  <th className="py-2">Expected</th>
                </tr>
              </thead>
              <tbody>
                {notDelivered.map((row) => (
                  <tr
                    key={row.shipment_id}
                    className="border-b border-border"
                  >
                    <td className="py-2">#{row.order_number}</td>
                    <td className="py-2">{row.customer_name}</td>
                    <td className="py-2">
                      <StatusPill status={row.status} />
                    </td>
                    <td className="py-2">
                      {formatDate(row.shipped_at)}
                    </td>
                    <td className="py-2">
                      {formatDate(row.estimated_delivery_date)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>

      <Card data-print-card>
        <CardHeader className="border-b border-border pb-4">
          <CardTitle>Lost and damaged shipments (SHP-014)</CardTitle>
        </CardHeader>
        <CardContent>
          <form
            data-print-hide
            onSubmit={loadLostDamaged}
            className="flex flex-wrap items-end gap-3 pb-4"
          >
            <div>
              <Label htmlFor="report-from" className="text-xs">
                From
              </Label>
              <Input
                id="report-from"
                type="date"
                value={period.from}
                onChange={(event) =>
                  setPeriod((current) => ({
                    ...current,
                    from: event.target.value,
                  }))
                }
                className="mt-1"
              />
            </div>
            <div>
              <Label htmlFor="report-to" className="text-xs">
                To
              </Label>
              <Input
                id="report-to"
                type="date"
                value={period.to}
                onChange={(event) =>
                  setPeriod((current) => ({
                    ...current,
                    to: event.target.value,
                  }))
                }
                className="mt-1"
              />
            </div>
            <button
              type="submit"
              className="h-8 rounded-lg border border-input px-3 text-sm hover:bg-muted"
            >
              Apply period
            </button>
          </form>

          {summary ? (
            <div className="flex flex-wrap gap-6 pb-4 text-sm">
              <p>
                <span className="text-muted-foreground">Lost: </span>
                {summary.counts.lost} ({formatMoney(summary.total_cost.lost)})
              </p>
              <p>
                <span className="text-muted-foreground">Damaged: </span>
                {summary.counts.damaged} (
                {formatMoney(summary.total_cost.damaged)})
              </p>
              <p>
                <span className="text-muted-foreground">Total: </span>
                {formatMoney(summary.grand_total)}
              </p>
            </div>
          ) : null}

          {lostDamaged.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              No lost or damaged shipments in this period.
            </p>
          ) : (
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="py-2">Order</th>
                  <th className="py-2">Customer</th>
                  <th className="py-2">Problem</th>
                  <th className="py-2">Vendor</th>
                  <th className="py-2 text-right">Cost</th>
                </tr>
              </thead>
              <tbody>
                {lostDamaged.map((row) => (
                  <tr key={row.id} className="border-b border-border">
                    <td className="py-2">#{row.order_number}</td>
                    <td className="py-2">{row.customer_name}</td>
                    <td className="py-2">
                      {row.problem_type}
                      <span className="block text-xs text-muted-foreground">
                        {row.description}
                      </span>
                    </td>
                    <td className="py-2">{row.vendor_name}</td>
                    <td className="py-2 text-right tabular-nums">
                      {formatMoney(row.cost)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default ShipmentReports;
