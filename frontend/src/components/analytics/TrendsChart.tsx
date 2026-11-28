import {
  Bar,
  BarChart,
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
      {/* Bars, not a smoothed area: a few monthly counts must not read as a continuous trend */}
      <BarChart data={series.points} margin={{ top: 4, right: 28, bottom: 0, left: 0 }}>
        <CartesianGrid vertical={false} stroke={CHART.grid} />
        <XAxis dataKey="period" tick={axisTick} axisLine={false} tickLine={false} />
        <YAxis tick={axisTick} axisLine={false} tickLine={false} width={36} allowDecimals={false} />
        <Tooltip formatter={(v: number) => [v, "Κατακυρώσεις"]} {...tooltipProps} />
        <Bar dataKey="count" fill={CHART.accent} radius={[4, 4, 0, 0]} maxBarSize={48} />
      </BarChart>
    </ResponsiveContainer>
  );
}
