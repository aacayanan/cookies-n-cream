import { useState } from "react";
import { areaPath, linePath, niceMax } from "@/lib/chart";
import { formatMoney } from "@/lib/format";

// One measure at a time, one y-axis: the chart never puts orders (a count)
// and revenue (dollars) on competing scales. The toggle in the card header
// picks the series.
const METRICS = {
  orders: {
    unit: "orders placed",
    value: (point) => point.orders,
    format: (amount) => `${Math.round(amount)}`,
    axis: (amount) => `${Math.round(amount)}`,
  },
  revenue: {
    unit: "revenue received",
    value: (point) => point.revenue,
    format: (amount) => formatMoney(amount),
    axis: (amount) => {
      if (amount >= 1000000) return `$${(amount / 1000000).toFixed(1)}M`;
      if (amount >= 1000) return `$${Math.round(amount / 1000)}K`;
      return formatMoney(amount);
    },
  },
};

const WIDTH = 720;
const HEIGHT = 260;
const PAD = { top: 16, right: 24, bottom: 32, left: 54 };
const PLOT_WIDTH = WIDTH - PAD.left - PAD.right;
const PLOT_HEIGHT = HEIGHT - PAD.top - PAD.bottom;

function shortDate(iso) {
  return new Date(`${iso}T00:00:00`).toLocaleDateString("en-US", {
    month: "short",
    day: "numeric",
  });
}

function xAt(index, count) {
  return count <= 1 ? PLOT_WIDTH / 2 : (index / (count - 1)) * PLOT_WIDTH;
}

function yAt(value, max) {
  return PLOT_HEIGHT - (Math.min(Math.max(value, 0), max) / max) * PLOT_HEIGHT;
}

// Evenly spaced integer ticks for small counts; four steps otherwise.
function yTicks(max, metric) {
  if (metric === "orders") {
    const step = max <= 5 ? 1 : Math.ceil(max / 4);
    const ticks = [];
    for (let value = 0; value <= max; value += step) ticks.push(value);
    if (ticks[ticks.length - 1] !== max) ticks.push(max);
    return ticks;
  }
  return [0, 0.25, 0.5, 0.75, 1].map((fraction) => max * fraction);
}

function xTickIndices(count) {
  // A week fits every date; longer windows get six evenly spaced ticks.
  if (count <= 7) return Array.from({ length: count }, (_, index) => index);
  const ticks = 6;
  const indices = new Set();
  for (let i = 0; i < ticks; i += 1) {
    indices.add(Math.round((i * (count - 1)) / Math.max(ticks - 1, 1)));
  }
  return [...indices];
}

function TrendChart({ points, metric = "orders", rangeLabel }) {
  const [activeIndex, setActiveIndex] = useState(null);
  const config = METRICS[metric] ?? METRICS.orders;
  const values = points.map(config.value);
  const max = niceMax(Math.max(0, ...values));
  const allZero = values.every((value) => value === 0);
  const total = values.reduce((sum, value) => sum + value, 0);

  if (points.length === 0) {
    return (
      <p className="flex h-56 items-center justify-center text-sm text-muted-foreground">
        No activity in this range.
      </p>
    );
  }

  const active =
    activeIndex === null ? null : Math.min(activeIndex, points.length - 1);
  const activePoint = active === null ? null : points[active];

  const move = (delta) => {
    if (active === null) {
      setActiveIndex(points.length - 1);
      return;
    }
    setActiveIndex(
      Math.min(Math.max(active + delta, 0), points.length - 1),
    );
  };

  const onKeyDown = (event) => {
    if (event.key === "ArrowRight") {
      event.preventDefault();
      move(1);
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      move(-1);
    } else if (event.key === "Home") {
      event.preventDefault();
      setActiveIndex(0);
    } else if (event.key === "End") {
      event.preventDefault();
      setActiveIndex(points.length - 1);
    } else if (event.key === "Escape") {
      setActiveIndex(null);
    }
  };

  const onPointerMove = (event) => {
    const bounds = event.currentTarget.getBoundingClientRect();
    if (bounds.width === 0) return;
    const ratio = (event.clientX - bounds.left) / bounds.width;
    const index = Math.round(ratio * (points.length - 1));
    setActiveIndex(Math.min(Math.max(index, 0), points.length - 1));
  };

  const tooltipWidth = 156;
  const tooltipHeight = 64;
  const tooltipX =
    active === null
      ? 0
      : xAt(active, points.length) + 12 + tooltipWidth > PLOT_WIDTH
        ? xAt(active, points.length) - 12 - tooltipWidth
        : xAt(active, points.length) + 12;

  return (
    <div
      className="relative rounded-lg outline-none focus-visible:ring-3 focus-visible:ring-ring/50"
      tabIndex={0}
      role="group"
      aria-label={`${config.unit} trend, ${rangeLabel}. Use the arrow keys to inspect a day.`}
      onKeyDown={onKeyDown}
      onBlur={() => setActiveIndex(null)}
    >
      {allZero ? (
        <p className="flex h-56 items-center justify-center text-sm text-muted-foreground">
          No {config.unit} in this range.
        </p>
      ) : (
        <svg
          viewBox={`0 0 ${WIDTH} ${HEIGHT}`}
          className="h-56 w-full"
          role="img"
          aria-label={`${config.unit} per day for ${rangeLabel}: ${config.format(
            total,
          )} in total.`}
        >
          <title>{`${config.unit} for ${rangeLabel}`}</title>
          <g transform={`translate(${PAD.left} ${PAD.top})`}>
            {/* Hairline gridlines and y-axis labels, one step off the surface. */}
            {yTicks(max, metric).map((tick) => {
              const y = yAt(tick, max);
              return (
                <g key={tick}>
                  <line
                    x1={0}
                    x2={PLOT_WIDTH}
                    y1={y}
                    y2={y}
                    className="stroke-border"
                    strokeWidth={1}
                  />
                  <text
                    x={-10}
                    y={y + 4}
                    textAnchor="end"
                    className="fill-muted-foreground text-[11px] tabular-nums"
                  >
                    {config.axis(tick)}
                  </text>
                </g>
              );
            })}

            {/* x-axis labels: first and last anchor inward so they never clip. */}
            {xTickIndices(points.length).map((index) => {
              const x = xAt(index, points.length);
              return (
                <text
                  key={points[index].date}
                  x={x}
                  y={PLOT_HEIGHT + 22}
                  textAnchor={
                    index === 0
                      ? "start"
                      : index === points.length - 1
                        ? "end"
                        : "middle"
                  }
                  className="fill-muted-foreground text-[11px]"
                >
                  {shortDate(points[index].date)}
                </text>
              );
            })}

            <path
              d={areaPath(values, {
                width: PLOT_WIDTH,
                height: PLOT_HEIGHT,
                max,
              })}
              style={{ fill: "var(--foreground)", fillOpacity: 0.08 }}
            />
            <path
              d={linePath(values, {
                width: PLOT_WIDTH,
                height: PLOT_HEIGHT,
                max,
              })}
              fill="none"
              className="stroke-foreground"
              strokeWidth={2}
              strokeLinecap="round"
              strokeLinejoin="round"
            />

            {/* End marker, ringed in the card surface so it reads over the line. */}
            <circle
              cx={xAt(points.length - 1, points.length)}
              cy={yAt(values[values.length - 1], max)}
              r={4}
              className="fill-foreground stroke-card"
              strokeWidth={2}
            />

            {/* Crosshair layer: the whole plot is the hit target. */}
            <rect
              x={0}
              y={0}
              width={PLOT_WIDTH}
              height={PLOT_HEIGHT}
              fill="transparent"
              onPointerMove={onPointerMove}
              onPointerLeave={() => setActiveIndex(null)}
            />

            {active !== null && (
              <g pointerEvents="none">
                <line
                  x1={xAt(active, points.length)}
                  x2={xAt(active, points.length)}
                  y1={0}
                  y2={PLOT_HEIGHT}
                  className="stroke-muted-foreground"
                  strokeWidth={1}
                />
                <circle
                  cx={xAt(active, points.length)}
                  cy={yAt(values[active], max)}
                  r={4}
                  className="fill-foreground stroke-card"
                  strokeWidth={2}
                />
                <g transform={`translate(${tooltipX} 4)`}>
                  <rect
                    width={tooltipWidth}
                    height={tooltipHeight}
                    rx={8}
                    className="fill-card stroke-border"
                    strokeWidth={1}
                  />
                  <text
                    x={10}
                    y={18}
                    className="fill-muted-foreground text-[11px]"
                  >
                    {shortDate(activePoint.date)}
                  </text>
                  <text x={10} y={37} className="fill-foreground text-[12px]">
                    {METRICS.orders.format(activePoint.orders)}{" "}
                    {activePoint.orders === 1 ? "order" : "orders"}
                  </text>
                  <text x={10} y={54} className="fill-foreground text-[12px]">
                    {METRICS.revenue.format(activePoint.revenue)} revenue
                  </text>
                </g>
              </g>
            )}
          </g>
        </svg>
      )}

      <details className="mt-2">
        <summary className="cursor-pointer text-xs text-muted-foreground underline-offset-4 hover:text-foreground hover:underline">
          View data
        </summary>
        <div className="mt-2 max-h-56 overflow-auto rounded-lg border border-border">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border text-left text-muted-foreground">
                <th className="px-3 py-2 font-medium">Date</th>
                <th className="px-3 py-2 text-right font-medium">Orders</th>
                <th className="px-3 py-2 text-right font-medium">Revenue</th>
              </tr>
            </thead>
            <tbody>
              {points.map((point) => (
                <tr key={point.date} className="border-b border-border last:border-0">
                  <td className="px-3 py-1.5">{shortDate(point.date)}</td>
                  <td className="px-3 py-1.5 text-right tabular-nums">
                    {point.orders}
                  </td>
                  <td className="px-3 py-1.5 text-right tabular-nums">
                    {formatMoney(point.revenue)}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </div>
  );
}

export default TrendChart;
