import { create } from "zustand";
import { createJSONStorage, persist } from "zustand/middleware";
import { draftsApi } from "../api/drafts";
import { tendersApi } from "../api/tenders";
import type { BidDraft, Tender, TraceStep } from "../api/types";
import { errorMessage } from "../lib/errors";

interface DraftState {
  selectedTender: Tender | null;
  isIngesting: boolean;
  ingestedChunks: number | null;
  ingestError: string | null;
  isDrafting: boolean;
  draft: BidDraft | null;
  trace: TraceStep[] | null;
  draftError: string | null;
  selectTender: (tender: Tender) => void;
  ingestDoc: (tenderId: string) => Promise<void>;
  runDraft: (companyId: string, tenderId: string) => Promise<void>;
  fetchTrace: (draftId: string) => Promise<void>;
  clearDraft: () => void;
  reset: () => void;
}

const empty = {
  selectedTender: null,
  isIngesting: false,
  ingestedChunks: null,
  ingestError: null,
  isDrafting: false,
  draft: null,
  trace: null,
  draftError: null,
};

export const useDraftStore = create<DraftState>()(
  persist(
    (set) => ({
      ...empty,

      selectTender: (tender) => set({ ...empty, selectedTender: tender }),

      ingestDoc: async (tenderId) => {
        set({ isIngesting: true, ingestError: null });
        try {
          const res = await tendersApi.ingestDoc(tenderId);
          set({ ingestedChunks: res.chunks_ingested, draftError: null });
        } catch (e) {
          set({ ingestError: errorMessage(e, "Η φόρτωση του εγγράφου απέτυχε.") });
        } finally {
          set({ isIngesting: false });
        }
      },

      runDraft: async (companyId, tenderId) => {
        set({ isDrafting: true, draftError: null, draft: null, trace: null });
        try {
          const draft = await draftsApi.run(companyId, tenderId);
          set({ draft });
        } catch (e) {
          set({ draftError: errorMessage(e, "Η σύνταξη του σχεδίου απέτυχε.") });
        } finally {
          set({ isDrafting: false });
        }
      },

      fetchTrace: async (draftId) => {
        try {
          set({ trace: await draftsApi.getTrace(draftId) });
        } catch {
          // trace is optional context, the draft stands on its own
        }
      },

      clearDraft: () => set({ draft: null, trace: null, draftError: null }),
      reset: () => set(empty),
    }),
    {
      name: "bidpilot-workspace",
      // Survive a reload of /workspace without keeping drafts in storage.
      storage: createJSONStorage(() => sessionStorage),
      partialize: (s) => ({ selectedTender: s.selectedTender }),
    },
  ),
);
