import { ArrowRight, CalendarClock, Euro, MapPin } from "lucide-react";
import type { MatchResult } from "../../api/types";
import { daysUntil, deadlineLabel, formatDate, formatEur } from "../../lib/format";
import { useDraftStore } from "../../store/draftStore";
import { btnSecondary } from "../ui/styles";
import { EligibilityBadge } from "./EligibilityBadge";
import { ScoreBreakdown } from "./ScoreBreakdown";

interface MatchCardProps {
  match: MatchResult;
  onOpen: () => void;
}

export function MatchCard({ match, onOpen }: MatchCardProps) {
  const { tender, eligibility } = match;
  const selectTender = useDraftStore((s) => s.selectTender);
  const budget = formatEur(tender?.budget);
  const days = tender ? daysUntil(tender.deadline) : null;
  const urgent = days !== null && days <= 10;

  function handleOpen() {
    if (tender) selectTender(tender);
    onOpen();
  }

  return (
    <article
      className={`grid gap-5 rounded-xl border bg-surface p-5 transition-shadow hover:shadow-[0_1px_0_rgba(0,0,0,0.02),0_4px_16px_-6px_rgba(26,29,26,0.12)] md:grid-cols-[1fr_220px] ${
        eligibility.passed ? "border-line" : "border-line bg-surface/70"
      }`}
    >
      <div className="min-w-0">
        <div className="flex items-start justify-between gap-3">
          <h3
            className={`line-clamp-2 text-[15px] font-medium leading-snug ${
              eligibility.passed ? "text-ink" : "text-ink-2"
            }`}
            title={tender?.title}
          >
            {tender?.title ?? (
              <span className="font-mono text-sm text-muted">{match.tender_id}</span>
            )}
          </h3>
          <div className="shrink-0">
            <EligibilityBadge
              passed={eligibility.passed}
              failedCriteria={eligibility.failed_criteria}
              warnings={eligibility.warnings}
            />
          </div>
        </div>

        {tender && (
          <dl className="mt-2.5 flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted">
            <div className={`flex items-center gap-1.5 ${urgent ? "text-warn" : ""}`}>
              <CalendarClock size={13} />
              <dt className="sr-only">Προθεσμία</dt>
              <dd>
                {formatDate(tender.deadline)} · {deadlineLabel(tender.deadline)}
              </dd>
            </div>
            {budget && (
              <div className="flex items-center gap-1.5">
                <Euro size={13} />
                <dt className="sr-only">Προϋπολογισμός</dt>
                <dd className="tabular">{budget}</dd>
              </div>
            )}
            {tender.nuts.length > 0 && (
              <div className="flex items-center gap-1.5">
                <MapPin size={13} />
                <dt className="sr-only">Περιοχή</dt>
                <dd className="font-mono">{tender.nuts.slice(0, 3).join(" · ")}</dd>
              </div>
            )}
            {tender.cpv_codes.length > 0 && (
              <div className="font-mono text-faint">
                <dt className="sr-only">CPV</dt>
                <dd>
                  {tender.cpv_codes.slice(0, 3).join(" ")}
                  {tender.cpv_codes.length > 3 && ` +${tender.cpv_codes.length - 3}`}
                </dd>
              </div>
            )}
          </dl>
        )}

        {(match.reasons.length > 0 || eligibility.warnings.length > 0) && (
          <ul className="mt-3.5 flex flex-wrap gap-1.5">
            {match.reasons.map((r) => (
              <li key={r} className="rounded-md bg-accent-soft px-2 py-0.5 text-xs text-accent-ink">
                {r}
              </li>
            ))}
            {eligibility.warnings.map((w) => (
              <li key={w} className="rounded-md bg-warn-soft px-2 py-0.5 text-xs text-warn">
                {w}
              </li>
            ))}
          </ul>
        )}

        {!eligibility.passed && eligibility.failed_criteria.length > 0 && (
          <p className="mt-3 text-xs text-bad">{eligibility.failed_criteria.join(" · ")}</p>
        )}

        {eligibility.passed && tender && (
          <button onClick={handleOpen} className={`${btnSecondary} mt-4 px-3 py-1.5 text-xs`}>
            Άνοιγμα για προσφορά
            <ArrowRight size={13} />
          </button>
        )}
      </div>

      <div className="border-t border-line pt-4 md:border-l md:border-t-0 md:pl-5 md:pt-0">
        <ScoreBreakdown
          semanticScore={match.semantic_score}
          ruleScore={match.rule_score}
          finalScore={match.score}
        />
      </div>
    </article>
  );
}
