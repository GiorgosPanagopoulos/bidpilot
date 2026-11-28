import { Bar, BarChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { SupplierWinRate } from "../../api/types";
import { axisTick, CHART, tooltipProps } from "./chartTheme";
import { NoData } from "./NoData";

export function WinRatesChart({ rates }: { rates: SupplierWinRate[] }) {
  if (rates.length === 0) return <NoData />;

  const top = rates.slice(0, 10).map((r) => ({ ...r, label: shorten(r.supplier_name) }));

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
          dataKey="label"
          tick={{ ...axisTick, fontFamily: "Inter, sans-serif", fill: CHART.label }}
          axisLine={false}
          tickLine={false}
          width={190}
          interval={0}
        />
        <Tooltip
          formatter={(v: number) => [v, "Κατακυρώσεις"]}
          labelFormatter={(_, payload) => payload?.[0]?.payload?.supplier_name ?? ""}
          {...tooltipProps}
        />
        <Bar dataKey="awards_won" fill={CHART.accent} radius={[0, 4, 4, 0]} maxBarSize={20} />
      </BarChart>
    </ResponsiveContainer>
  );
}

// One line per bar; recharts wraps long Greek company names into overlapping lines.
function shorten(name: string, max = 26): string {
  return name.length > max ? `${name.slice(0, max - 1).trimEnd()}…` : name;
}
