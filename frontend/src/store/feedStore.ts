import { create } from "zustand";
import { matchesApi } from "../api/matches";
import type { MatchResult } from "../api/types";
import { errorMessage } from "../lib/errors";

export type StatusFilter = "" | "open" | "closed" | "awarded";

interface FeedState {
  matches: MatchResult[];
  loadedFor: string | null;
  isLoadingMatches: boolean;
  isRunningMatch: boolean;
  error: string | null;
  eligibleOnly: boolean;
  statusFilter: StatusFilter;
  cpvFilter: string;
  setEligibleOnly: (v: boolean) => void;
  setStatusFilter: (v: StatusFilter) => void;
  setCpvFilter: (v: string) => void;
  runMatch: (companyId: string) => Promise<void>;
  fetchMatches: (companyId: string) => Promise<void>;
  reset: () => void;
}

// One request per company at a time, so StrictMode's double effect and
// re-renders that hand us a fresh profile object never fire a second GET.
const inFlight = new Map<string, Promise<void>>();

export const useFeedStore = create<FeedState>((set, get) => ({
  matches: [],
  loadedFor: null,
  isLoadingMatches: false,
  isRunningMatch: false,
  error: null,
  eligibleOnly: false,
  statusFilter: "",
  cpvFilter: "",
  setEligibleOnly: (v) => set({ eligibleOnly: v }),
  setStatusFilter: (v) => set({ statusFilter: v }),
  setCpvFilter: (v) => set({ cpvFilter: v }),

  runMatch: async (companyId) => {
    set({ isRunningMatch: true, error: null });
    try {
      const matches = await matchesApi.run(companyId);
      set({ matches, loadedFor: companyId });
    } catch (e) {
      set({ error: errorMessage(e, "Το ταίριασμα απέτυχε.") });
    } finally {
      set({ isRunningMatch: false });
    }
  },

  fetchMatches: (companyId) => {
    if (get().loadedFor === companyId) return Promise.resolve();
    const pending = inFlight.get(companyId);
    if (pending) return pending;

    const req = (async () => {
      set({ isLoadingMatches: true, error: null });
      try {
        const matches = await matchesApi.list(companyId);
        set({ matches, loadedFor: companyId });
      } catch (e) {
        set({ error: errorMessage(e, "Τα αποτελέσματα δεν φορτώθηκαν.") });
      } finally {
        set({ isLoadingMatches: false });
        inFlight.delete(companyId);
      }
    })();
    inFlight.set(companyId, req);
    return req;
  },

  reset: () => set({ matches: [], loadedFor: null, error: null }),
}));

export function filterMatches(
  matches: MatchResult[],
  {
    eligibleOnly,
    statusFilter,
    cpvFilter,
  }: Pick<FeedState, "eligibleOnly" | "statusFilter" | "cpvFilter">,
): MatchResult[] {
  const cpv = cpvFilter.replace(/\D/g, "").replace(/0+$/, "");
  return matches.filter((m) => {
    if (eligibleOnly && !m.eligibility.passed) return false;
    if (statusFilter && m.tender?.status !== statusFilter) return false;
    if (cpv && !m.tender?.cpv_codes.some((c) => c.startsWith(cpv))) return false;
    return true;
  });
}
