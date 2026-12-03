import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ArrowLeft, Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import {
  TICKET_PRIORITY_LABELS,
  downloadTicketsCsv,
  formatPeriodLabel,
  getOpenTicketSummary,
  getTicketDailyStatus,
  getTicketProblems,
} from "@/lib/reports-api";

const selectClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function localIso(date) {
  const offset = date.getTimezoneOffset() * 60000;
  return new Date(date.getTime() - offset).toISOString().slice(0, 10);
}

function daysAgo(days) {
  const date = new Date();
  date.setDate(date.getDate() - days);
  return localIso(date);
}

function formatDay(iso) {
  const [year, month, day] = iso.split("-").map(Number);
  return new Date(year, month - 1, day).toLocaleDateString();
}

function errorText(err) {
  return err instanceof Error ? err.message : "Unable to load the report";
}

// Trouble ticket statistics (C6): open now (TKT-010), problems per period
// with average time to close (TKT-011), daily open / being-worked averages
// from the status history (TKT-012), and the CSV export (TKT-013).
function TicketReports() {
  const [exportError, setExportError] = useState("");

  return (
    <div className="flex flex-col gap-6">
      <header data-print-only className="border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">
          Trouble ticket reports · printed {new Date().toLocaleDateString()}
        </p>
      </header>

      <div>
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
            Trouble ticket reports
          </h1>
          <div className="flex items-center gap-2" data-print-hide>
            <ScreenHelp screen="ticket-reports" />
            <Button
              type="button"
              variant="outline"
              onClick={() =>
                downloadTicketsCsv().catch((err) =>
                  setExportError(errorText(err)),
                )
              }
            >
              <Download aria-hidden="true" />
              Export all (CSV)
            </Button>
            <PrintButton />
          </div>
        </div>
        <p className="mt-2 text-sm text-muted-foreground">
          To export only some tickets, filter them on the Trouble tickets page
          and use Export CSV there.
        </p>
        {exportError && (
          <p className="mt-2 text-sm text-destructive" role="alert">
            {exportError}
          </p>
        )}
      </div>

      <OpenSummary />
      <ProblemsByPeriod />
      <DailyStatus />
    </div>
  );
}

function OpenSummary() {
  const [summary, setSummary] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;
    getOpenTicketSummary()
      .then((data) => {
        if (!ignore) setSummary(data);
      })
      .catch((err) => {
        if (!ignore) setError(errorText(err));
      });
    return () => {
      ignore = true;
    };
  }, []);

  return (
    <Card data-print-card>
      <CardHeader className="border-b border-border pb-4">
        <CardTitle>Open right now</CardTitle>
        <CardDescription>
          Tickets that are open or being worked, by priority and problem type.
        </CardDescription>
      </CardHeader>
      <CardContent>
        {error && <p className="text-sm text-destructive">{error}</p>}
        {summary && (
          <div className="flex flex-col gap-5">
            <div className="grid grid-cols-3 gap-3">
              <Stat label="Open" value={summary.totals.open} />
              <Stat label="Being worked" value={summary.totals.in_progress} />
              <Stat
                label="Oldest reported"
                value={
                  summary.oldest_reported_on
                    ? formatDay(summary.oldest_reported_on)
                    : "—"
                }
              />
            </div>
            <div className="grid gap-5 md:grid-cols-2">
              <CountTable
                title="By priority"
                rows={summary.by_priority.map((row) => ({
                  ...row,
                  name: TICKET_PRIORITY_LABELS[row.priority] ?? row.priority,
                }))}
              />
              <CountTable
                title="By problem type"
                rows={summary.by_problem_type.map((row) => ({
                  ...row,
                  name: row.problem_type,
                }))}
                empty="Nothing open."
              />
            </div>
          </div>
        )}
      </CardContent>
    </Card>
  );
}

function CountTable({ title, rows, empty }) {
  return (
    <table className="w-full text-sm">
      <thead>
        <tr className="border-b border-border text-left text-xs text-muted-foreground">
          <th className="py-2">{title}</th>
          <th className="py-2 text-right">Open</th>
          <th className="py-2 text-right">Being worked</th>
          <th className="py-2 text-right">Total</th>
        </tr>
      </thead>
      <tbody>
        {rows.length === 0 && (
          <tr>
            <td colSpan={4} className="py-2 text-muted-foreground">
              {empty}
            </td>
          </tr>
        )}
        {rows.map((row) => (
          <tr key={row.name} className="border-b border-border">
            <td className="py-2">{row.name}</td>
            <td className="py-2 text-right">{row.open}</td>
            <td className="py-2 text-right">{row.in_progress}</td>
            <td className="py-2 text-right font-medium">{row.total}</td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function ProblemsByPeriod() {
  const [filters, setFilters] = useState({
    period: "month",
    from: daysAgo(364),
    to: localIso(new Date()),
  });
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;
    getTicketProblems({ period: "month", from: daysAgo(364) })
      .then((data) => {
        if (!ignore) setReport(data);
      })
      .catch((err) => {
        if (!ignore) setError(errorText(err));
      });
    return () => {
      ignore = true;
    };
  }, []);

  async function run(event) {
    event.preventDefault();
    setError("");
    try {
      setReport(await getTicketProblems(filters));
    } catch (err) {
      setError(errorText(err));
    }
  }

  const update = (field) => (event) =>
    setFilters((prev) => ({ ...prev, [field]: event.target.value }));

  return (
    <Card data-print-card>
      <CardHeader className="border-b border-border pb-4">
        <CardTitle>Problems by period</CardTitle>
        <CardDescription>
          Tickets reported per period, how many are closed, and the average days
          from reported to resolved.
          {report && ` ${formatDay(report.from)} – ${formatDay(report.to)}.`}
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <form
          data-print-hide
          onSubmit={run}
          className="flex flex-wrap items-end gap-3"
        >
          <div className="w-32">
            <Label htmlFor="problems-period" className="text-xs">
              Group by
            </Label>
            <select
              id="problems-period"
              value={filters.period}
              onChange={update("period")}
              className={`${selectClasses} mt-1`}
            >
              <option value="week">Week</option>
              <option value="month">Month</option>
              <option value="year">Year</option>
            </select>
          </div>
          <DateField
            id="problems-from"
            label="Reported from"
            value={filters.from}
            onChange={update("from")}
          />
          <DateField
            id="problems-to"
            label="To"
            value={filters.to}
            onChange={update("to")}
          />
          <Button type="submit">Run</Button>
        </form>
        {error && <p className="text-sm text-destructive">{error}</p>}
        {report && report.periods.length === 0 && (
          <p className="text-sm text-muted-foreground">
            No tickets were reported in this range.
          </p>
        )}
        {report && report.periods.length > 0 && (
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border text-left text-xs text-muted-foreground">
                <th className="py-2">Period / problem type</th>
                <th className="py-2 text-right">Reported</th>
                <th className="py-2 text-right">Closed</th>
                <th className="py-2 text-right">Avg days to close</th>
              </tr>
            </thead>
            <tbody>
              {report.periods.map((period) => [
                <tr
                  key={period.period_start}
                  className="border-b border-border font-medium"
                >
                  <td className="py-2">
                    {formatPeriodLabel(period.period_start, report.period)}
                  </td>
                  <td className="py-2 text-right">{period.reported}</td>
                  <td className="py-2 text-right">{period.closed}</td>
                  <td className="py-2 text-right">
                    {period.average_days_to_close ?? "—"}
                  </td>
                </tr>,
                ...period.by_problem_type.map((row) => (
                  <tr
                    key={`${period.period_start}-${row.problem_type}`}
                    className="border-b border-border text-muted-foreground"
                  >
                    <td className="py-1.5 pl-4">{row.problem_type}</td>
                    <td className="py-1.5 text-right">{row.reported}</td>
                    <td className="py-1.5 text-right">{row.closed}</td>
                    <td className="py-1.5 text-right">
                      {row.average_days_to_close ?? "—"}
                    </td>
                  </tr>
                )),
              ])}
            </tbody>
            <tfoot>
              <tr className="font-semibold">
                <td className="py-2">Total</td>
                <td className="py-2 text-right">{report.totals.reported}</td>
                <td className="py-2 text-right">{report.totals.closed}</td>
                <td className="py-2 text-right">
                  {report.totals.average_days_to_close ?? "—"}
                </td>
              </tr>
            </tfoot>
          </table>
        )}
      </CardContent>
    </Card>
  );
}

function DailyStatus() {
  const [filters, setFilters] = useState({
    from: daysAgo(29),
    to: localIso(new Date()),
  });
  const [report, setReport] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    let ignore = false;
    getTicketDailyStatus({ from: daysAgo(29), to: localIso(new Date()) })
      .then((data) => {
        if (!ignore) setReport(data);
      })
      .catch((err) => {
        if (!ignore) setError(errorText(err));
      });
    return () => {
      ignore = true;
    };
  }, []);

  async function run(event) {
    event.preventDefault();
    setError("");
    try {
      setReport(await getTicketDailyStatus(filters));
    } catch (err) {
      setError(errorText(err));
    }
  }

  const update = (field) => (event) =>
    setFilters((prev) => ({ ...prev, [field]: event.target.value }));
  const peak = report
    ? Math.max(1, ...report.days.map((day) => day.open + day.in_progress))
    : 1;

  return (
    <Card data-print-card>
      <CardHeader className="border-b border-border pb-4">
        <CardTitle>Average open per day</CardTitle>
        <CardDescription>
          How many tickets were open and being worked at the end of each day,
          from the ticket status history.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <form
          data-print-hide
          onSubmit={run}
          className="flex flex-wrap items-end gap-3"
        >
          <DateField
            id="daily-from"
            label="From"
            value={filters.from}
            onChange={update("from")}
          />
          <DateField
            id="daily-to"
            label="To"
            value={filters.to}
            onChange={update("to")}
          />
          <Button type="submit">Run</Button>
        </form>
        {error && <p className="text-sm text-destructive">{error}</p>}
        {report && (
          <>
            <div className="grid grid-cols-2 gap-3">
              <Stat label="Average open per day" value={report.average_open} />
              <Stat
                label="Average being worked per day"
                value={report.average_in_progress}
              />
            </div>
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="py-2">Day</th>
                  <th className="py-2 text-right">Open</th>
                  <th className="py-2 text-right">Being worked</th>
                  <th className="w-1/3 py-2" aria-hidden="true" />
                </tr>
              </thead>
              <tbody>
                {report.days.map((day) => (
                  <tr key={day.date} className="border-b border-border">
                    <td className="py-1">{formatDay(day.date)}</td>
                    <td className="py-1 text-right">{day.open}</td>
                    <td className="py-1 text-right">{day.in_progress}</td>
                    <td className="py-1 pl-3" aria-hidden="true">
                      <div className="flex h-2 overflow-hidden rounded-full bg-muted">
                        <div
                          className="bg-primary/70"
                          style={{ width: `${(day.open / peak) * 100}%` }}
                        />
                        <div
                          className="bg-primary"
                          style={{
                            width: `${(day.in_progress / peak) * 100}%`,
                          }}
                        />
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </>
        )}
      </CardContent>
    </Card>
  );
}

function DateField({ id, label, value, onChange }) {
  return (
    <div>
      <Label htmlFor={id} className="text-xs">
        {label}
      </Label>
      <Input
        id={id}
        type="date"
        value={value}
        onChange={onChange}
        className="mt-1"
      />
    </div>
  );
}

function Stat({ label, value }) {
  return (
    <div className="rounded-lg border border-border p-3">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="mt-1 text-lg font-semibold">{value}</p>
    </div>
  );
}

export default TicketReports;
