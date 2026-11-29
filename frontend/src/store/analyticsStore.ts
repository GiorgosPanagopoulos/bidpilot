import { create } from "zustand";
import { analyticsApi } from "../api/analytics";
import type { PricingStats, SupplierWinRate, TrendSeries } from "../api/types";
import { errorMessage } from "../lib/errors";

interface AnalyticsFilters {
  cpv: string;
  authority: string;
  from: string;
  to: string;
  interval: "month" | "quarter" | "year";
}

interface AnalyticsState extends AnalyticsFilters {
  pricing: PricingStats | null;
  winRates: SupplierWinRate[];
  trends: TrendSeries | null;
  isLoading: boolean;
  error: string | null;
  setFilter: <K extends keyof AnalyticsFilters>(key: K, value: AnalyticsFilters[K]) => void;
  fetchAll: () => Promise<void>;
}

// Local-date YYYY-MM-DD; toISOString would shift to UTC and can land on the previous day.
function isoDate(d: Date): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
}

export function lastTwelveMonths(today = new Date()): { from: string; to: string } {
  const from = new Date(today);
  from.setFullYear(from.getFullYear() - 1);
  return { from: isoDate(from), to: isoDate(today) };
}

export const useAnalyticsStore = create<AnalyticsState>((set, get) => ({
  cpv: "",
  authority: "",
  // Explicit range: Safari renders an empty date input as today, which reads like an active filter.
  ...lastTwelveMonths(),
  interval: "month",
  pricing: null,
  winRates: [],
  trends: null,
  isLoading: false,
  error: null,

  setFilter: (key, value) => set({ [key]: value } as Partial<AnalyticsState>),

  fetchAll: async () => {
    set({ isLoading: true, error: null });
    const { cpv, authority, from, to, interval } = get();
    const filters = {
      cpv: cpv || undefined,
      authority: authority || undefined,
      from: from || undefined,
      to: to || undefined,
      interval,
    };
    try {
      const [pricing, winRates, trends] = await Promise.all([
        analyticsApi.pricing(filters),
        analyticsApi.winRates(filters),
        analyticsApi.trends(filters),
      ]);
      set({ pricing, winRates, trends });
    } catch (e) {
      set({ error: errorMessage(e, "Οι αναλύσεις δεν φορτώθηκαν.") });
    } finally {
      set({ isLoading: false });
    }
  },
}));
