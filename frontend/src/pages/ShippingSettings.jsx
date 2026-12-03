import { useEffect, useState } from "react";
import { Plus, Trash2 } from "lucide-react";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import {
  createCatalogueEntry,
  deleteCatalogueEntry,
  emptyMethodForm,
  emptyRateForm,
  emptyRegionForm,
  emptyVendorForm,
  listMethods,
  listRates,
  listRegions,
  listVendors,
  toPayload,
  validateCatalogueForm,
} from "@/lib/shipping-catalog-api";
import { VENDOR_RATINGS } from "@/lib/shipments-api";

// Matches the Input component's styling so the selects blend in.
const fieldClasses =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2.5 text-base transition-colors outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 md:text-sm";

// The maintained shipping catalogue (SHP-004/005/006). Regions are global
// geography; methods, vendors and rates belong to the organization and are
// admin-maintained.
function ShippingSettings() {
  const [regions, setRegions] = useState([]);
  const [methods, setMethods] = useState([]);
  const [vendors, setVendors] = useState([]);
  const [rates, setRates] = useState([]);
  const [regionForm, setRegionForm] = useState(emptyRegionForm());
  const [methodForm, setMethodForm] = useState(emptyMethodForm());
  const [vendorForm, setVendorForm] = useState(emptyVendorForm());
  const [rateForm, setRateForm] = useState(emptyRateForm());
  const [errors, setErrors] = useState({});
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  function load() {
    Promise.all([listRegions(), listMethods(), listVendors(), listRates()])
      .then(([regionRows, methodRows, vendorRows, rateRows]) => {
        setRegions(regionRows);
        setMethods(methodRows);
        setVendors(vendorRows);
        setRates(rateRows);
      })
      .catch((err) => {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load the shipping catalogue",
        );
      });
  }

  useEffect(load, []);

  async function submit(collection, form, setForm, payload) {
    const validation = validateCatalogueForm(collection, form);
    setErrors(validation);
    if (Object.keys(validation).length > 0) return;

    setError("");
    setNotice("");
    try {
      await createCatalogueEntry(collection, payload);
      setForm(
        collection === "regions"
          ? emptyRegionForm()
          : collection === "methods"
            ? emptyMethodForm()
            : collection === "vendors"
              ? emptyVendorForm()
              : emptyRateForm(),
      );
      setNotice("Entry saved.");
      load();
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to save the entry",
      );
    }
  }

  async function remove(collection, id) {
    setError("");
    setNotice("");
    try {
      await deleteCatalogueEntry(collection, id);
      setNotice("Entry deleted.");
      load();
    } catch (err) {
      setError(
        err instanceof Error ? err.message : "Unable to delete the entry",
      );
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">
          Shipping settings
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          The destination regions, shipping methods, authorized vendors and
          rates that shipments use.
        </p>
      </div>

      {error && (
        <p className="text-sm font-medium text-destructive" role="alert">
          {error}
        </p>
      )}
      {notice && (
        <p className="text-sm font-medium text-muted-foreground" role="status">
          {notice}
        </p>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Regions</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <ul className="divide-y divide-border">
              {regions.map((region) => (
                <li
                  key={region.id}
                  className="flex items-center justify-between gap-3 py-2 text-sm"
                >
                  <span>
                    {region.name}
                    {region.description ? (
                      <span className="block text-xs text-muted-foreground">
                        {region.description}
                      </span>
                    ) : null}
                  </span>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => remove("regions", region.id)}
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                submit("regions", regionForm, setRegionForm, toPayload(regionForm));
              }}
              className="flex flex-col gap-3 border-t border-border pt-4"
            >
              <div>
                <Label htmlFor="region-name" className="text-xs">
                  Name
                </Label>
                <Input
                  id="region-name"
                  value={regionForm.name}
                  onChange={(event) =>
                    setRegionForm((current) => ({
                      ...current,
                      name: event.target.value,
                    }))
                  }
                  placeholder="Pacific Northwest"
                  className="mt-1"
                />
                {errors.name && (
                  <p className="mt-1 text-xs text-destructive">{errors.name}</p>
                )}
              </div>
              <div>
                <Label htmlFor="region-description" className="text-xs">
                  Description
                </Label>
                <Input
                  id="region-description"
                  value={regionForm.description}
                  onChange={(event) =>
                    setRegionForm((current) => ({
                      ...current,
                      description: event.target.value,
                    }))
                  }
                  placeholder="WA / OR"
                  className="mt-1"
                />
              </div>
              <Button type="submit" size="sm" className="self-start">
                <Plus aria-hidden="true" />
                Add region
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Shipping methods</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <ul className="divide-y divide-border">
              {methods.map((method) => (
                <li
                  key={method.id}
                  className="flex items-center justify-between gap-3 py-2 text-sm"
                >
                  <span>
                    {method.name}
                    <span className="block text-xs text-muted-foreground">
                      {method.shipping_type} · {method.region_name}
                    </span>
                  </span>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => remove("methods", method.id)}
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                submit("methods", methodForm, setMethodForm, toPayload(methodForm));
              }}
              className="flex flex-col gap-3 border-t border-border pt-4"
            >
              <div>
                <Label htmlFor="method-name" className="text-xs">
                  Name
                </Label>
                <Input
                  id="method-name"
                  value={methodForm.name}
                  onChange={(event) =>
                    setMethodForm((current) => ({
                      ...current,
                      name: event.target.value,
                    }))
                  }
                  placeholder="Frozen LTL"
                  className="mt-1"
                />
                {errors.name && (
                  <p className="mt-1 text-xs text-destructive">{errors.name}</p>
                )}
              </div>
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <Label htmlFor="method-type" className="text-xs">
                    Shipping type
                  </Label>
                  <Input
                    id="method-type"
                    value={methodForm.shipping_type}
                    onChange={(event) =>
                      setMethodForm((current) => ({
                        ...current,
                        shipping_type: event.target.value,
                      }))
                    }
                    placeholder="frozen"
                    className="mt-1"
                  />
                  {errors.shipping_type && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.shipping_type}
                    </p>
                  )}
                </div>
                <div>
                  <Label htmlFor="method-region" className="text-xs">
                    Region
                  </Label>
                  <select
                    id="method-region"
                    value={methodForm.region_id}
                    onChange={(event) =>
                      setMethodForm((current) => ({
                        ...current,
                        region_id: event.target.value,
                      }))
                    }
                    className={`${fieldClasses} mt-1`}
                  >
                    <option value="">Choose a region</option>
                    {regions.map((region) => (
                      <option key={region.id} value={region.id}>
                        {region.name}
                      </option>
                    ))}
                  </select>
                  {errors.region_id && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.region_id}
                    </p>
                  )}
                </div>
              </div>
              <Button type="submit" size="sm" className="self-start">
                <Plus aria-hidden="true" />
                Add method
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Shipping vendors</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <ul className="divide-y divide-border">
              {vendors.map((vendor) => (
                <li
                  key={vendor.id}
                  className="flex items-center justify-between gap-3 py-2 text-sm"
                >
                  <span>
                    {vendor.name}
                    <span className="block text-xs text-muted-foreground">
                      {vendor.shipping_type} · {vendor.region_name} ·{" "}
                      {vendor.rating}
                    </span>
                  </span>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => remove("vendors", vendor.id)}
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                submit("vendors", vendorForm, setVendorForm, toPayload(vendorForm));
              }}
              className="flex flex-col gap-3 border-t border-border pt-4"
            >
              <div>
                <Label htmlFor="vendor-name" className="text-xs">
                  Name
                </Label>
                <Input
                  id="vendor-name"
                  value={vendorForm.name}
                  onChange={(event) =>
                    setVendorForm((current) => ({
                      ...current,
                      name: event.target.value,
                    }))
                  }
                  placeholder="Polar Parcel"
                  className="mt-1"
                />
                {errors.name && (
                  <p className="mt-1 text-xs text-destructive">{errors.name}</p>
                )}
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <div>
                  <Label htmlFor="vendor-type" className="text-xs">
                    Shipping type
                  </Label>
                  <Input
                    id="vendor-type"
                    value={vendorForm.shipping_type}
                    onChange={(event) =>
                      setVendorForm((current) => ({
                        ...current,
                        shipping_type: event.target.value,
                      }))
                    }
                    placeholder="frozen"
                    className="mt-1"
                  />
                  {errors.shipping_type && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.shipping_type}
                    </p>
                  )}
                </div>
                <div>
                  <Label htmlFor="vendor-region" className="text-xs">
                    Region
                  </Label>
                  <select
                    id="vendor-region"
                    value={vendorForm.region_id}
                    onChange={(event) =>
                      setVendorForm((current) => ({
                        ...current,
                        region_id: event.target.value,
                      }))
                    }
                    className={`${fieldClasses} mt-1`}
                  >
                    <option value="">Choose a region</option>
                    {regions.map((region) => (
                      <option key={region.id} value={region.id}>
                        {region.name}
                      </option>
                    ))}
                  </select>
                  {errors.region_id && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.region_id}
                    </p>
                  )}
                </div>
                <div>
                  <Label htmlFor="vendor-rating" className="text-xs">
                    Rating
                  </Label>
                  <select
                    id="vendor-rating"
                    value={vendorForm.rating}
                    onChange={(event) =>
                      setVendorForm((current) => ({
                        ...current,
                        rating: event.target.value,
                      }))
                    }
                    className={`${fieldClasses} mt-1`}
                  >
                    {VENDOR_RATINGS.map((rating) => (
                      <option key={rating} value={rating}>
                        {rating}
                      </option>
                    ))}
                  </select>
                </div>
              </div>
              <Button type="submit" size="sm" className="self-start">
                <Plus aria-hidden="true" />
                Add vendor
              </Button>
            </form>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="border-b border-border pb-4">
            <CardTitle>Shipping rates</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <ul className="divide-y divide-border">
              {rates.map((rate) => (
                <li
                  key={rate.id}
                  className="flex items-center justify-between gap-3 py-2 text-sm"
                >
                  <span>
                    ${rate.rate.toFixed(2)}
                    <span className="block text-xs text-muted-foreground">
                      {rate.region_name} · effective {rate.effective_from}
                    </span>
                  </span>
                  <Button
                    type="button"
                    size="sm"
                    variant="ghost"
                    onClick={() => remove("rates", rate.id)}
                  >
                    <Trash2 aria-hidden="true" />
                  </Button>
                </li>
              ))}
            </ul>

            <form
              onSubmit={(event) => {
                event.preventDefault();
                submit("rates", rateForm, setRateForm, toPayload(rateForm));
              }}
              className="flex flex-col gap-3 border-t border-border pt-4"
            >
              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <Label htmlFor="rate-vendor" className="text-xs">
                    Vendor
                  </Label>
                  <select
                    id="rate-vendor"
                    value={rateForm.shipping_vendor_id}
                    onChange={(event) =>
                      setRateForm((current) => ({
                        ...current,
                        shipping_vendor_id: event.target.value,
                      }))
                    }
                    className={`${fieldClasses} mt-1`}
                  >
                    <option value="">Choose a vendor</option>
                    {vendors.map((vendor) => (
                      <option key={vendor.id} value={vendor.id}>
                        {vendor.name}
                      </option>
                    ))}
                  </select>
                  {errors.shipping_vendor_id && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.shipping_vendor_id}
                    </p>
                  )}
                </div>
                <div>
                  <Label htmlFor="rate-method" className="text-xs">
                    Method
                  </Label>
                  <select
                    id="rate-method"
                    value={rateForm.shipping_method_id}
                    onChange={(event) =>
                      setRateForm((current) => ({
                        ...current,
                        shipping_method_id: event.target.value,
                      }))
                    }
                    className={`${fieldClasses} mt-1`}
                  >
                    <option value="">Choose a method</option>
                    {methods.map((method) => (
                      <option key={method.id} value={method.id}>
                        {method.name}
                      </option>
                    ))}
                  </select>
                  {errors.shipping_method_id && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.shipping_method_id}
                    </p>
                  )}
                </div>
              </div>
              <div className="grid gap-3 sm:grid-cols-3">
                <div>
                  <Label htmlFor="rate-region" className="text-xs">
                    Region
                  </Label>
                  <select
                    id="rate-region"
                    value={rateForm.region_id}
                    onChange={(event) =>
                      setRateForm((current) => ({
                        ...current,
                        region_id: event.target.value,
                      }))
                    }
                    className={`${fieldClasses} mt-1`}
                  >
                    <option value="">Choose a region</option>
                    {regions.map((region) => (
                      <option key={region.id} value={region.id}>
                        {region.name}
                      </option>
                    ))}
                  </select>
                  {errors.region_id && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.region_id}
                    </p>
                  )}
                </div>
                <div>
                  <Label htmlFor="rate-value" className="text-xs">
                    Rate
                  </Label>
                  <Input
                    id="rate-value"
                    type="number"
                    min="0"
                    step="0.01"
                    value={rateForm.rate}
                    onChange={(event) =>
                      setRateForm((current) => ({
                        ...current,
                        rate: event.target.value,
                      }))
                    }
                    className="mt-1"
                  />
                  {errors.rate && (
                    <p className="mt-1 text-xs text-destructive">
                      {errors.rate}
                    </p>
                  )}
                </div>
                <div>
                  <Label htmlFor="rate-effective" className="text-xs">
                    Effective from
                  </Label>
                  <Input
                    id="rate-effective"
                    type="date"
                    value={rateForm.effective_from}
                    onChange={(event) =>
                      setRateForm((current) => ({
                        ...current,
                        effective_from: event.target.value,
                      }))
                    }
                    className="mt-1"
                  />
                </div>
              </div>
              <Button type="submit" size="sm" className="self-start">
                <Plus aria-hidden="true" />
                Add rate
              </Button>
            </form>
          </CardContent>
        </Card>
      </div>
    </div>
  );
}

export default ShippingSettings;
