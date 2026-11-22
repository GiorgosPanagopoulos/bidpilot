// CSS variables, so charts follow the light/dark theme without re-rendering.
export const CHART = {
  accent: "var(--color-accent)",
  grid: "var(--color-line)",
  axis: "var(--color-muted)",
  label: "var(--color-ink-2)",
  font: "JetBrains Mono, ui-monospace, monospace",
};

export const axisTick = { fill: CHART.axis, fontSize: 11, fontFamily: CHART.font };

export const tooltipProps = {
  contentStyle: {
    background: "var(--color-surface)",
    border: "1px solid var(--color-line)",
    borderRadius: 8,
    fontSize: 12,
    boxShadow: "0 4px 16px -6px rgba(0,0,0,0.25)",
  },
  labelStyle: { color: "var(--color-ink)", fontWeight: 500 },
  itemStyle: { color: "var(--color-ink-2)" },
  cursor: { fill: "var(--color-sunken)" },
};

export const NO_DATA = "Δεν υπάρχουν δεδομένα";
