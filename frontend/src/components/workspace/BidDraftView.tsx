import { ShieldAlert } from "lucide-react";
import { useEffect, type ReactNode } from "react";
import type { BidDraft } from "../../api/types";
import { useDraftStore } from "../../store/draftStore";
import { card, sectionTitle } from "../ui/styles";
import { DraftSectionView } from "./DraftSection";
import { GapReportView } from "./GapReportView";
import { RequirementChecklistView } from "./RequirementChecklist";
import { TracePanel } from "./TracePanel";

function Block({ title, count, children }: { title: string; count?: number; children: ReactNode }) {
  return (
    <section className={`${card} p-5`}>
      <h3 className={`${sectionTitle} mb-4 flex items-center gap-2`}>
        {title}
        {count !== undefined && <span className="font-mono text-faint tabular">{count}</span>}
      </h3>
      {children}
    </section>
  );
}

export function BidDraftView({ draft }: { draft: BidDraft }) {
  const { trace, fetchTrace } = useDraftStore();

  useEffect(() => {
    void fetchTrace(draft.id);
  }, [draft.id, fetchTrace]);

  return (
    <div className="space-y-4">
      <div className="flex items-start gap-3 rounded-xl border border-warn/25 bg-warn-soft px-4 py-3">
        <ShieldAlert size={16} className="mt-0.5 shrink-0 text-warn" />
        <p className="text-sm text-warn">{draft.notice}</p>
      </div>

      <Block title="Κάλυψη απαιτήσεων">
        <GapReportView report={draft.gap_report} checklist={draft.checklist} />
      </Block>

      <Block title="Ενότητες σχεδίου" count={draft.sections.length}>
        <div className="space-y-2.5">
          {draft.sections.map((section, i) => (
            <DraftSectionView key={i} section={section} />
          ))}
        </div>
      </Block>

      <Block title="Απαιτήσεις" count={draft.checklist.items.length}>
        <RequirementChecklistView checklist={draft.checklist} />
      </Block>

      {trace && trace.length > 0 && <TracePanel steps={trace} />}

      <p className="font-mono text-[11px] text-faint">
        prompt {draft.prompt_version} · {new Date(draft.created_at).toLocaleString("el-GR")}
      </p>
    </div>
  );
}
