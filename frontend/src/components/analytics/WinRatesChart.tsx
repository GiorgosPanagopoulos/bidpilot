import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { SupplierWinRate } from "../../api/types";
import { axisTick, CHART, tooltipProps } from "./chartTheme";
import { NoData } from "./NoData";

export function WinRatesChart({ rates }: { rates: SupplierWinRate[] }) {
  if (rates.length === 0) return <NoData />;

  const top = rates.slice(0, 10);

  return (
    <ResponsiveContainer width="100%" height={Math.max(180, top.length * 34)}>
      <BarChart layout="vertical" data={top} margin={{ top: 0, right: 16, bottom: 0, left: 0 }}>
        <XAxis
          type="number"
          tick={axisTick}
          axisLine={false}
          tickLine={false}
          allowDecimals={false}
        />
        <YAxis
          type="category"
          dataKey="supplier_name"
          tick={{ ...axisTick, fontFamily: "Inter, sans-serif", fill: CHART.label }}
          axisLine={false}
          tickLine={false}
          width={150}
        />
        <Tooltip formatter={(v: number) => [v, "Κατακυρώσεις"]} {...tooltipProps} />
        <Bar dataKey="awards_won" fill={CHART.accent} radius={[0, 4, 4, 0]} maxBarSize={20} />
      </BarChart>
    </ResponsiveContainer>
  );
}
