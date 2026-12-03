import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { ChevronRight, Search, UserPlus } from "lucide-react";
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
import PrintButton from "@/components/PrintButton";
import ScreenHelp from "@/components/ScreenHelp";
import { isAdmin } from "@/lib/auth";
import { listCustomers } from "@/lib/customers-api";

function Customers() {
  const [query, setQuery] = useState("");
  const [customers, setCustomers] = useState([]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  // Debounced server-side search (GEN-014). The backend translates the glob
  // syntax (`*` any run, `?` one character) into SQL ILIKE.
  useEffect(() => {
    let ignore = false;
    const timer = setTimeout(
      () => {
        listCustomers(query)
          .then((rows) => {
            if (ignore) return;
            setCustomers(rows);
            setError("");
          })
          .catch((err) => {
            if (ignore) return;
            setError(
              err instanceof Error ? err.message : "Unable to load customers",
            );
          })
          .finally(() => {
            if (!ignore) setLoading(false);
          });
      },
      query ? 250 : 0,
    );

    return () => {
      ignore = true;
      clearTimeout(timer);
    };
  }, [query]);

  return (
    <div>
      <header data-print-only className="mb-6 border-b border-black pb-3">
        <p className="text-sm font-semibold">ICE TRACK</p>
        <p className="text-xs">Customer records</p>
      </header>

      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Customers</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            Customer records reused by orders, shipments, and trouble tickets.
          </p>
        </div>
        <div className="flex items-center gap-2" data-print-hide>
          <ScreenHelp screen="customers" />
          <PrintButton />
          {isAdmin() && (
            <Link to="/customers/new" className={buttonVariants()}>
              <UserPlus aria-hidden="true" />
              Add customer
            </Link>
          )}
        </div>
      </div>

      <Card className="mt-6" data-print-card>
        <CardHeader className="border-b border-border pb-4">
          <CardTitle>Customer list</CardTitle>
          <CardAction>
            <span className="text-sm text-muted-foreground">
              {customers.length}{" "}
              {customers.length === 1 ? "customer" : "customers"}
            </span>
          </CardAction>
        </CardHeader>
        <CardContent>
          <div className="pb-4" data-print-hide>
            <Label htmlFor="customer-search" className="sr-only">
              Search customers
            </Label>
            <div className="relative">
              <Search
                className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground"
                aria-hidden="true"
              />
              <Input
                id="customer-search"
                type="search"
                placeholder="Search by name, email, or phone…"
                value={query}
                onChange={(event) => setQuery(event.target.value)}
                className="pl-8"
              />
            </div>
            <p className="mt-2 text-xs text-muted-foreground">
              Wildcards: <code>*</code> matches any characters, <code>?</code>{" "}
              matches one (for example, <code>Sm*</code>).
            </p>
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
              Loading customers…
            </p>
          ) : customers.length === 0 ? (
            <p className="border-t border-border py-6 text-center text-sm text-muted-foreground">
              {query.trim()
                ? `No customers match “${query.trim()}”.`
                : "No customers yet."}
            </p>
          ) : (
            <ul className="divide-y divide-border border-t border-border">
              {customers.map((customer) => (
                <li key={customer.id}>
                  <Link
                    to={`/customers/${customer.id}`}
                    className="flex items-center justify-between gap-3 py-3 hover:bg-muted/60"
                  >
                    <div className="min-w-0">
                      <p className="truncate text-sm font-medium">
                        {customer.name}
                      </p>
                      <p className="truncate text-xs text-muted-foreground">
                        {customer.email || "No email"}
                        {customer.phone ? ` · ${customer.phone}` : ""}
                      </p>
                    </div>
                    <div className="flex shrink-0 items-center gap-3">
                      <StatusPill status={customer.status} />
                      <ChevronRight
                        className="size-4 text-muted-foreground"
                        data-print-hide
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

export default Customers;
