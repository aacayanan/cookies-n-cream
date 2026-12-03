import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { StatusPill } from "@/components/StatusPill";
import { listCustomers } from "@/lib/customers-api";
import { formatMoney } from "@/lib/format";
import {
  getOutstandingInvoices,
  groupInvoicesByCustomer,
} from "@/lib/reports-api";

const selectClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function today() {
  const now = new Date();
  const offset = now.getTimezoneOffset() * 60000;
  return new Date(now.getTime() - offset).toISOString().slice(0, 10);
}

function formatDay(iso) {
  // Report dates are plain YYYY-MM-DD; parse as local so they don't shift.
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString();
}

// Outstanding invoices report (ORD-016): sorted by customer, with amount due,
// due date and days overdue. The customer and as-of filters give the "parts"
// view (GEN-018); Print / Preview prints exactly what is on screen (GEN-017).
function OutstandingInvoices() {
  const [customers, setCustomers] = useState([]);
  const [filters, setFilters] = useState({ asOf: today(), customerId: "" });
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listCustomers()
      .then(setCustomers)
      .catch(() => setCustomers([]));
  }, []);

  async function load(nextFilters) {
    setLoading(true);
    setError("");
    try {
      setReport(await getOutstandingInvoices(nextFilters));
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to load the report",
      );
    } finally {
      setLoading(false);
    }
  }

  // Initial run with the default filters (today, all customers).
  useEffect(() => {
    let ignore = false;
    getOutstandingInvoices({ asOf: today() })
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

  const groups = groupInvoicesByCustomer(report);
  const selectedCustomer = customers.find(
    (customer) => String(customer.id) === filters.customerId,
  );

  return (
    <div>
      <header data-print-only className="mb-6 border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Outstanding invoices as of{" "}
          {report ? formatDay(report.as_of) : filters.asOf}
          {selectedCustomer
            ? ` · ${selectedCustomer.name}`
            : " · All customers"}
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
          Outstanding invoices
        </h1>
        <div className="flex items-center gap-2" data-print-hide>
          <ScreenHelp screen="outstanding-invoices" />
          <PrintButton />
        </div>
      </div>
      <p className="mt-2 text-sm text-muted-foreground">
        Orders with an unpaid balance, by customer.
        {report &&
          ` Payment is due ${report.terms_days} days after the order date.`}
      </p>

      <form
        data-print-hide
        className="mt-6 flex flex-wrap items-end gap-3"
        onSubmit={(event) => {
          event.preventDefault();
          load(filters);
        }}
      >
        <div className="w-64">
          <Label htmlFor="report-customer" className="text-xs">
            Customer
          </Label>
          <select
            id="report-customer"
            value={filters.customerId}
            onChange={(event) =>
              setFilters((prev) => ({
                ...prev,
                customerId: event.target.value,
              }))
            }
            className={`${selectClasses} mt-1`}
          >
            <option value="">All customers</option>
            {customers.map((customer) => (
              <option key={customer.id} value={customer.id}>
                {customer.name}
              </option>
            ))}
          </select>
        </div>
        <div>
          <Label htmlFor="report-as-of" className="text-xs">
            As of
          </Label>
          <Input
            id="report-as-of"
            type="date"
            value={filters.asOf}
            onChange={(event) =>
              setFilters((prev) => ({ ...prev, asOf: event.target.value }))
            }
            className="mt-1"
          />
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
        <div className="mt-6 grid grid-cols-3 gap-3" data-print-card>
          <Summary label="Total due" value={formatMoney(report.total_due)} />
          <Summary label="Invoices" value={report.invoices.length} />
          <Summary label="Overdue" value={report.overdue_count} />
        </div>
      )}

      {report && groups.length === 0 && !loading && (
        <p className="mt-6 text-sm text-muted-foreground">
          No outstanding invoices. Everything is paid.
        </p>
      )}

      <div className="mt-6 flex flex-col gap-4">
        {groups.map((group) => (
          <Card key={group.customer_id} data-print-card>
            <CardHeader className="border-b border-border pb-4">
              <div className="flex items-center justify-between gap-4">
                <CardTitle>{group.customer_name}</CardTitle>
                <p className="text-sm font-medium">
                  {formatMoney(group.amount_due)} due
                </p>
              </div>
            </CardHeader>
            <CardContent>
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b border-border text-left text-xs text-muted-foreground">
                    <th className="py-2">Order</th>
                    <th className="py-2">Status</th>
                    <th className="py-2">Order date</th>
                    <th className="py-2">Due date</th>
                    <th className="py-2 text-right">Days overdue</th>
                    <th className="py-2 text-right">Total</th>
                    <th className="py-2 text-right">Paid</th>
                    <th className="py-2 text-right">Amount due</th>
                  </tr>
                </thead>
                <tbody>
                  {group.invoices.map((invoice) => (
                    <tr
                      key={invoice.order_id}
                      className="border-b border-border"
                    >
                      <td className="py-2">
                        <Link
                          to={`/orders/${invoice.order_id}`}
                          className="hover:underline"
                        >
                          #{invoice.order_number}
                        </Link>
                      </td>
                      <td className="py-2">
                        <StatusPill status={invoice.status} />
                      </td>
                      <td className="py-2">
                        {formatDay(invoice.invoice_date)}
                      </td>
                      <td className="py-2">{formatDay(invoice.due_date)}</td>
                      <td
                        className={
                          invoice.days_overdue > 0
                            ? "py-2 text-right font-medium text-destructive"
                            : "py-2 text-right"
                        }
                      >
                        {invoice.days_overdue > 0 ? invoice.days_overdue : "—"}
                      </td>
                      <td className="py-2 text-right">
                        {formatMoney(invoice.total_amount)}
                      </td>
                      <td className="py-2 text-right">
                        {formatMoney(invoice.amount_paid)}
                      </td>
                      <td className="py-2 text-right font-medium">
                        {formatMoney(invoice.amount_due)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        ))}
      </div>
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

export default OutstandingInvoices;
