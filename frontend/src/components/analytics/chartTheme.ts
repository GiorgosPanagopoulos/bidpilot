export const CHART = {
  accent: "#0f766e",
  accentSoft: "#5eaaa3",
  grid: "#ebe9e2",
  axis: "#6b6f68",
  font: "JetBrains Mono, ui-monospace, monospace",
};

export const axisTick = { fill: CHART.axis, fontSize: 11, fontFamily: CHART.font };

export const tooltipProps = {
  contentStyle: {
    background: "#ffffff",
    border: "1px solid #e4e2da",
    borderRadius: 8,
    fontSize: 12,
    boxShadow: "0 4px 16px -6px rgba(26,29,26,0.15)",
  },
  labelStyle: { color: "#1a1d1a", fontWeight: 500 },
  itemStyle: { color: "#3f433e" },
  cursor: { fill: "rgba(15,118,110,0.06)" },
};

export const NO_DATA = "Δεν υπάρχουν δεδομένα";
