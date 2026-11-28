import { api } from "./client";
import type { PricingStats, SupplierWinRate, TrendSeries } from "./types";

export interface AnalyticsFilters {
  cpv?: string;
  authority?: string;
  from?: string;
  to?: string;
  interval?: "month" | "quarter" | "year";
  top_n?: number;
}

function buildParams(filters: AnalyticsFilters): string {
  const params = new URLSearchParams();
  if (filters.cpv) params.set("cpv", filters.cpv);
  if (filters.authority) params.set("authority", filters.authority);
  if (filters.from) params.set("from", filters.from);
  if (filters.to) params.set("to", filters.to);
  if (filters.interval) params.set("interval", filters.interval);
  if (filters.top_n !== undefined) params.set("top_n", String(filters.top_n));
  const qs = params.toString();
  return qs ? `?${qs}` : "";
}

// Pydantic sends Decimal as a JSON string; charts need numbers.
const num = (v: unknown): number => Number(v);
const numOrNull = (v: unknown): number | null => (v === null || v === undefined ? null : Number(v));

export const analyticsApi = {
  pricing: async (filters: AnalyticsFilters = {}): Promise<PricingStats> => {
    const s = await api.get<PricingStats>(`/analytics/pricing${buildParams(filters)}`);
    return {
      ...s,
      min: numOrNull(s.min),
      max: numOrNull(s.max),
      mean: numOrNull(s.mean),
      median: numOrNull(s.median),
      p25: numOrNull(s.p25),
      p75: numOrNull(s.p75),
    };
  },
  winRates: async (filters: AnalyticsFilters = {}): Promise<SupplierWinRate[]> => {
    const rates = await api.get<SupplierWinRate[]>(`/analytics/win-rates${buildParams(filters)}`);
    return rates.map((r) => ({ ...r, total_value: num(r.total_value) }));
  },
  trends: async (filters: AnalyticsFilters = {}): Promise<TrendSeries> => {
    const t = await api.get<TrendSeries>(`/analytics/trends${buildParams(filters)}`);
    return {
      ...t,
      points: t.points.map((p) => ({
        ...p,
        total_value: num(p.total_value),
        mean_value: num(p.mean_value),
      })),
    };
  },
};
