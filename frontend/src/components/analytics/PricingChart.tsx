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
    { name: "Ελάχ.", value: stats.min ?? 0 },
    { name: "P25", value: stats.p25 ?? 0 },
    { name: "Διάμεσος", value: stats.median ?? 0 },
    { name: "P75", value: stats.p75 ?? 0 },
    { name: "Μέγ.", value: stats.max ?? 0 },
  ];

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
          <YAxis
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
