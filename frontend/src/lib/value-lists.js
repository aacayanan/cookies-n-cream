// Built-in field value lists (GEN-012). An organization's admins can replace
// any list in the app; their version is stored by the backend
// (value_list_items) and wins over the default here (see value-lists-api.js).
//
// Keys use the help-key format "<screen>.<field>". Several fields can share
// one list: both customer address forms use "customer.state".

const US_STATES = [
  "AL",
  "AK",
  "AZ",
  "AR",
  "CA",
  "CO",
  "CT",
  "DE",
  "DC",
  "FL",
  "GA",
  "HI",
  "ID",
  "IL",
  "IN",
  "IA",
  "KS",
  "KY",
  "LA",
  "ME",
  "MD",
  "MA",
  "MI",
  "MN",
  "MS",
  "MO",
  "MT",
  "NE",
  "NV",
  "NH",
  "NJ",
  "NM",
  "NY",
  "NC",
  "ND",
  "OH",
  "OK",
  "OR",
  "PA",
  "RI",
  "SC",
  "SD",
  "TN",
  "TX",
  "UT",
  "VT",
  "VA",
  "WA",
  "WV",
  "WI",
  "WY",
];

export const DEFAULT_VALUE_LISTS = {
  "customer.state": US_STATES,
};

export function getDefaultValueList(key) {
  return DEFAULT_VALUE_LISTS[key] ?? [];
}

// Values matching what the user has typed: prefix matches first, then
// matches anywhere, case-insensitive. An empty query returns the whole list.
export function filterValues(values, query) {
  const needle = (query ?? "").trim().toLowerCase();
  if (!needle) return values;
  const starts = [];
  const contains = [];
  for (const value of values) {
    const lower = value.toLowerCase();
    if (lower.startsWith(needle)) starts.push(value);
    else if (lower.includes(needle)) contains.push(value);
  }
  return [...starts, ...contains];
}

// Textarea text (one value per line) -> cleaned list, mirroring the backend:
// trimmed, blanks and case-insensitive duplicates dropped, order kept.
export function parseValueListText(text) {
  const seen = new Set();
  const values = [];
  for (const line of (text ?? "").split("\n")) {
    const value = line.trim();
    const folded = value.toLowerCase();
    if (!value || seen.has(folded)) continue;
    seen.add(folded);
    values.push(value);
  }
  return values;
}
