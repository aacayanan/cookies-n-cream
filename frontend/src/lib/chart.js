// Geometry and formatting helpers for the dashboard trend chart. Kept pure
// (and out of the component file) so the paths can be unit-tested.

const round = (n) => Math.round(n * 100) / 100;

// The next friendly axis maximum: 1, 2 or 5 × 10^n above `value`. A flat
// series still gets a usable scale of 1.
export function niceMax(value) {
  const max = Number(value) || 0;
  if (max <= 0) return 1;
  const magnitude = 10 ** Math.floor(Math.log10(max));
  const normalized = max / magnitude;
  const step =
    normalized <= 1 ? 1 : normalized <= 2 ? 2 : normalized <= 5 ? 5 : 10;
  return step * magnitude;
}

function xAt(index, count, width) {
  return count <= 1 ? width / 2 : (index / (count - 1)) * width;
}

function yAt(value, max, height) {
  const clamped = Math.min(Math.max(Number(value) || 0, 0), max);
  return height - (clamped / max) * height;
}

// An SVG path through `values`, stretched across a width×height plot area.
// One point sits in the middle; an empty series has no path.
export function linePath(values, { width, height, max }) {
  if (!values.length) return "";
  const top = max > 0 ? max : 1;
  return values
    .map((value, index) => {
      const x = round(xAt(index, values.length, width));
      const y = round(yAt(value, top, height));
      return `${index === 0 ? "M" : "L"}${x},${y}`;
    })
    .join(" ");
}

// The line plus a straight drop to the baseline, closed, for the area wash.
export function areaPath(values, { width, height, max }) {
  if (!values.length) return "";
  return `${linePath(values, { width, height, max })} L${round(width)},${round(
    height,
  )} L0,${round(height)} Z`;
}

// Percent change against the previous window, with a direction for styling.
// "New" means the previous window was empty; "—" means neither had activity.
export function changeFrom(current, previous) {
  const now = Number(current) || 0;
  const before = Number(previous) || 0;
  if (before === 0) {
    return now === 0
      ? { direction: "flat", label: "—" }
      : { direction: "up", label: "New" };
  }
  const pct = ((now - before) / before) * 100;
  const direction = pct > 0 ? "up" : pct < 0 ? "down" : "flat";
  const rounded =
    Math.abs(pct) >= 10 ? Math.round(pct) : Math.round(pct * 10) / 10;
  return {
    direction,
    label: `${rounded > 0 ? "+" : ""}${rounded}%`,
  };
}
