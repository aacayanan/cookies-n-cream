// Human-readable status labels: "ready_to_ship" → "Ready to ship".
// Lives outside component files so react-refresh fast-refresh stays happy
// (component modules must only export components).
const LABEL_OVERRIDES = {
  ok: "OK", // customer status — plain capitalize would yield "Ok"
};

export function formatStatus(status) {
  if (LABEL_OVERRIDES[status]) return LABEL_OVERRIDES[status];
  const text = status.replaceAll("_", " ");
  return text.charAt(0).toUpperCase() + text.slice(1);
}

// Money is stored/serialized as a number or numeric string; display it as
// US dollars with thousands separators and two decimals. Values that are not
// finite render as $0.00.
const USD_FORMATTER = new Intl.NumberFormat("en-US", {
  style: "currency",
  currency: "USD",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});

export function formatMoney(value) {
  const number = Number(value ?? 0);
  return USD_FORMATTER.format(Number.isFinite(number) ? number : 0);
}