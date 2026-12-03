import { Link } from "react-router-dom";
import { ChevronRight } from "lucide-react";
import { Card, CardContent } from "@/components/ui/card";
import ScreenHelp from "@/components/ScreenHelp";

// Report index (C6). Each report has its own page with filters and
// Print / Preview (GEN-017/018).
const REPORTS = [
  {
    to: "/reports/outstanding-invoices",
    title: "Outstanding invoices",
    description:
      "Unpaid and part-paid orders by customer, with amount due, due date, and days overdue.",
  },
  {
    to: "/reports/inventory-disposition",
    title: "Inventory disposition",
    description:
      "Units shipped, defective, and spoiled, summarized by week, month, or year.",
  },
  {
    to: "/reports/tickets",
    title: "Trouble ticket reports",
    description:
      "Tickets open now, problems by period with average time to close, average open per day, and CSV export.",
  },
  {
    to: "/shipments/reports",
    title: "Shipment reports",
    description:
      "Ready to ship, shipped but not delivered, and lost or damaged shipments by period.",
  },
];

function Reports() {
  return (
    <div>
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">Reports</h1>
        <ScreenHelp screen="reports" />
      </div>
      <p className="mt-2 text-sm text-muted-foreground">
        Pick a report. Every report can be filtered and printed.
      </p>

      <div className="mt-6 flex flex-col gap-3">
        {REPORTS.map((report) => (
          <Link key={report.to} to={report.to} className="group">
            <Card className="transition-colors group-hover:bg-muted/50">
              <CardContent className="flex items-center justify-between gap-4">
                <div>
                  <p className="font-medium">{report.title}</p>
                  <p className="mt-1 text-sm text-muted-foreground">
                    {report.description}
                  </p>
                </div>
                <ChevronRight
                  className="size-4 shrink-0 text-muted-foreground"
                  aria-hidden="true"
                />
              </CardContent>
            </Card>
          </Link>
        ))}
      </div>
    </div>
  );
}

export default Reports;
