import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, PackagePlus, Search } from "lucide-react";
import { buttonVariants } from "@/components/ui/button";
import {
  Card,
  CardAction,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { StatusPill } from "@/components/StatusPill";
import { isAdmin } from "@/lib/auth";
import { listShipments, SHIPMENT_STATUSES } from "@/lib/shipments-api";
import { formatStatus } from "@/lib/format";

// Matches the Input component's styling so the filter select blends in.
const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

function Shipments() {
  const [filters, setFilters] = useState({
    customer: "",
    city: "",
    status: "",
    shipped_from: "",
    expected_to: "",
  });
  const [shipments, setShipments] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  // The list is filtered server-side (SHP-007): the customer name uses the
  // DEC-020 glob syntax, and the dates are date ranges.
  useEffect(() => {
    let ignore = false;
    const timer = setTimeout(
      () => {
        listShipments(filters)
          .then((rows) => {
            if (ignore) return;
            setShipments(rows);
            setError("");
          })
          .catch((err) => {
            if (ignore) return;
            setError(
              err instanceof Error ? err.message : "Unable to load shipments",
            );
          })
          .finally(() => {
            if (!ignore) setLoading(false);
          });
      },
      filters.customer ? 250 : 0,
    );

    return () => {
      ignore = true;
      clearTimeout(timer);
    };
  }, [filters]);

  function update(key, value) {
    setFilters((current) => ({ ...current, [key]: value }));
  }

  return (
    <div>
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Shipments</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Shipment status, boxes and activity history.
          </p>
        </div>
        {isAdmin() && (
          <Link to="/shipments/new" className={buttonVariants()}>
            <PackagePlus aria-hidden="true" />
            New shipment
          </Link>
        )}
      </div>

      <Card className="mt-6">
        <CardHeader className="border-b border-border pb-4">
          <CardTitle>Shipment list</CardTitle>
          <CardAction>
            <span className="text-sm text-muted-foreground">
              {shipments.length} {shipments.length === 1 ? "shipment" : "shipments"}
            </span>
          </CardAction>
        </CardHeader>
        <CardContent>
          <div className="pb-4">
            <Label htmlFor="shipment-customer" className="sr-only">
              Search shipments by customer
            </Label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute top-1/2 left-2.5 size-4 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                id="shipment-customer"
                type="search"
                placeholder="Search by customer name…"
                value={filters.customer}
                onChange={(event) => update("customer", event.target.value)}
                className="pl-8"
              />
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              Wildcards: <code>*</code> matches any characters, <code>?</code>{" "}
              matches one (for example, <code>Har*</code>).
            </p>

            <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <Label htmlFor="shipment-city" className="text-xs">
                  Destination city
                </Label>
                <Input
                  id="shipment-city"
                  value={filters.city}
                  onChange={(event) => update("city", event.target.value)}
                  placeholder="Seattle"
                  className="mt-1"
                />
              </div>
              <div>
                <Label htmlFor="shipment-status" className="text-xs">
                  Status
                </Label>
                <select
                  id="shipment-status"
                  value={filters.status}
                  onChange={(event) => update("status", event.target.value)}
                  className={`${fieldClasses} mt-1`}
                >
                  <option value="">Any status</option>
                  {SHIPMENT_STATUSES.map((status) => (
                    <option key={status} value={status}>
                      {formatStatus(status)}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <Label htmlFor="shipment-shipped-from" className="text-xs">
                  Shipped from
                </Label>
                <Input
                  id="shipment-shipped-from"
                  type="date"
                  value={filters.shipped_from}
                  onChange={(event) => update("shipped_from", event.target.value)}
                  className="mt-1"
                />
              </div>
              <div>
                <Label htmlFor="shipment-expected-to" className="text-xs">
                  Expected by
                </Label>
                <Input
                  id="shipment-expected-to"
                  type="date"
                  value={filters.expected_to}
                  onChange={(event) => update("expected_to", event.target.value)}
                  className="mt-1"
                />
              </div>
            </div>
          </div>

          {error ? (
            <p
              className="border-t border-border py-6 text-center text-sm font-medium text-destructive"
              role="alert"
            >
              {error}
            </p>
          ) : loading ? (
            <p className="border-t border-border py-6 text-center text-sm text-muted-foreground">
              Loading shipments…
            </p>
          ) : shipments.length === 0 ? (
            <p className="border-t border-border py-6 text-center text-sm text-muted-foreground">
              No shipments match these filters.
            </p>
          ) : (
            <ul className="divide-y divide-border border-t border-border">
              {shipments.map((shipment) => (
                <li key={shipment.id}>
                  <Link
                    to={`/shipments/${shipment.id}`}
                    className="flex items-center justify-between gap-3 py-3 hover:bg-muted/60"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {shipment.customer_name}
                        <span className="text-muted-foreground">
                          {" "}
                          · Order #{shipment.order_number}
                        </span>
                      </p>
                      <p className="truncate text-xs text-muted-foreground">
                        {shipment.tracking_number || "No tracking number"}
                        {shipment.destination?.city
                          ? ` · ${shipment.destination.city}`
                          : ""}
                        {" · "}
                        {shipment.box_count}{" "}
                        {shipment.box_count === 1 ? "box" : "boxes"}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-3">
                      <StatusPill status={shipment.status} />
                      <ChevronRight
                        className="size-4 text-muted-foreground"
                        aria-hidden="true"
                      />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

export default Shipments;
