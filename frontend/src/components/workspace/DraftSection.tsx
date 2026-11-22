import { AlertTriangle, CheckCircle2, ChevronDown } from "lucide-react";
import { useState } from "react";
import ReactMarkdown from "react-markdown";
import type { BidDraftSection } from "../../api/types";
import { CitationChip } from "./CitationChip";

const markdown =
  "text-sm leading-relaxed text-ink-2 [&_h1]:mb-2 [&_h1]:text-base [&_h1]:font-semibold [&_h1]:text-ink [&_h2]:mb-2 [&_h2]:font-semibold [&_h2]:text-ink [&_h3]:mb-1.5 [&_h3]:font-semibold [&_h3]:text-ink [&_li]:mb-1 [&_ol]:mb-3 [&_ol]:list-decimal [&_ol]:pl-5 [&_p]:mb-3 [&_p:last-child]:mb-0 [&_strong]:font-semibold [&_strong]:text-ink [&_ul]:mb-3 [&_ul]:list-disc [&_ul]:pl-5";

export function DraftSectionView({ section }: { section: BidDraftSection }) {
  const [collapsed, setCollapsed] = useState(false);
  const ok = section.self_check_status === "ok";

  return (
    <div className="rounded-xl border border-line bg-surface">
      <button
        className="flex w-full items-center gap-2.5 px-4 py-3 text-left"
        onClick={() => setCollapsed((v) => !v)}
        aria-expanded={!collapsed}
      >
        {ok ? (
          <CheckCircle2 size={15} className="shrink-0 text-ok" aria-label="Αυτοέλεγχος εντάξει" />
        ) : (
          <AlertTriangle size={15} className="shrink-0 text-warn" aria-label="Έχει κενά" />
        )}
        <span className="text-sm font-medium text-ink">{section.title}</span>
        <ChevronDown
          size={15}
          className={`ml-auto shrink-0 text-muted transition-transform ${collapsed ? "" : "rotate-180"}`}
        />
      </button>

      {!collapsed && (
        <div className="border-t border-line px-4 py-4">
          <div className={markdown}>
            <ReactMarkdown>{section.content}</ReactMarkdown>
          </div>
          {section.citations.length > 0 && (
            <div className="mt-4 flex flex-wrap gap-1.5">
              {section.citations.map((c, i) => (
                <CitationChip key={i} locator={c.locator} snippet={c.snippet} />
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
