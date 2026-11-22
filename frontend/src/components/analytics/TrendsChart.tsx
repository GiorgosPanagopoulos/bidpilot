import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { TrendSeries } from "../../api/types";
import { axisTick, CHART, tooltipProps } from "./chartTheme";
import { NoData } from "./NoData";

export function TrendsChart({ series }: { series: TrendSeries | null }) {
  if (!series || series.points.length === 0) return <NoData />;

  return (
    <ResponsiveContainer width="100%" height={240}>
      <AreaChart data={series.points} margin={{ top: 4, right: 28, bottom: 0, left: 0 }}>
        <defs>
          <linearGradient id="accentFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={CHART.accent} stopOpacity={0.18} />
            <stop offset="100%" stopColor={CHART.accent} stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid vertical={false} stroke={CHART.grid} />
        <XAxis dataKey="period" tick={axisTick} axisLine={false} tickLine={false} />
        <YAxis tick={axisTick} axisLine={false} tickLine={false} width={36} allowDecimals={false} />
        <Tooltip formatter={(v: number) => [v, "Κατακυρώσεις"]} {...tooltipProps} />
        <Area
          type="monotone"
          dataKey="count"
          stroke={CHART.accent}
          fill="url(#accentFill)"
          strokeWidth={2}
          dot={false}
        />
      </AreaChart>
    </ResponsiveContainer>
  );
}
