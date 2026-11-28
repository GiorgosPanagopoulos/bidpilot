import {
  Bar,
  BarChart,
  CartesianGrid,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { PricingStats } from "../../api/types";
import { formatCompact } from "../../lib/format";
import { axisTick, CHART, tooltipProps } from "./chartTheme";
import { NoData } from "./NoData";

export function PricingChart({ stats }: { stats: PricingStats }) {
  if (stats.count === 0) return <NoData />;

  const data = [
    { name: "Ελάχ.", value: stats.min },
    { name: "P25", value: stats.p25 },
    { name: "Διάμεσος", value: stats.median },
    { name: "P75", value: stats.p75 },
    { name: "Μέγ.", value: stats.max },
  ].map((d) => ({ ...d, value: Math.max(d.value ?? 0, 1) })); // log scale needs > 0

  return (
    <div>
      <div className="mb-4 flex items-baseline gap-2">
        <span className="font-mono text-[28px] font-semibold leading-none text-ink tabular">
          {formatCompact(stats.mean)}
        </span>
        <span className="text-xs text-muted">
          μέση τιμή · {stats.count} κατακυρώσεις · {stats.currency}
        </span>
      </div>
      <ResponsiveContainer width="100%" height={200}>
        <BarChart data={data} margin={{ top: 4, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke={CHART.grid} />
          <XAxis dataKey="name" tick={axisTick} axisLine={false} tickLine={false} />
          {/* Award values span 4-5 orders of magnitude; linear hides everything below P75 */}
          <YAxis
            scale="log"
            domain={[1, "auto"]}
            allowDataOverflow
            tickFormatter={formatCompact}
            tick={axisTick}
            axisLine={false}
            tickLine={false}
            width={44}
          />
          <Tooltip formatter={(v: number) => [formatCompact(v), "Τιμή"]} {...tooltipProps} />
          <Bar dataKey="value" fill={CHART.accent} radius={[4, 4, 0, 0]} maxBarSize={48} />
          {stats.mean !== null && (
            <ReferenceLine y={stats.mean} stroke={CHART.axis} strokeDasharray="4 3" />
          )}
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
