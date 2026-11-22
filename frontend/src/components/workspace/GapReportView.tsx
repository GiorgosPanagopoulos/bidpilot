import type { GapItem, GapReport, RequirementChecklist } from "../../api/types";

const STATUS: Record<GapItem["status"], { text: string; cls: string; dot: string }> = {
  met: { text: "Καλύπτεται", cls: "text-ok", dot: "bg-ok" },
  partial: { text: "Μερικώς", cls: "text-warn", dot: "bg-warn" },
  unmet: { text: "Δεν καλύπτεται", cls: "text-bad", dot: "bg-bad" },
};

interface Props {
  report: GapReport;
  checklist: RequirementChecklist;
}

export function GapReportView({ report, checklist }: Props) {
  const pct = Math.round(report.coverage_ratio * 100);
  const reqText = Object.fromEntries(checklist.items.map((i) => [i.id, i.text]));
  const counts = { met: 0, partial: 0, unmet: 0 };
  for (const i of report.items) counts[i.status] += 1;
  const total = Math.max(report.items.length, 1);

  return (
    <div>
      <div className="flex flex-wrap items-end gap-x-6 gap-y-2">
        <div>
          <span className="font-mono text-[28px] font-semibold leading-none text-accent tabular">
            {pct}%
          </span>
          <span className="ml-1.5 text-xs text-muted">κάλυψη</span>
        </div>
        <div className="flex gap-4 text-xs text-muted">
          {(Object.keys(counts) as GapItem["status"][]).map((k) => (
            <span key={k} className="flex items-center gap-1.5">
              <span className={`h-2 w-2 rounded-full ${STATUS[k].dot}`} />
              {STATUS[k].text} <span className="font-mono tabular text-ink">{counts[k]}</span>
            </span>
          ))}
        </div>
      </div>
      <div className="mt-3 flex h-2 overflow-hidden rounded-full bg-sunken">
        {(Object.keys(counts) as GapItem["status"][]).map((k) => (
          <div
            key={k}
            className={STATUS[k].dot}
            style={{ width: `${(counts[k] / total) * 100}%` }}
          />
        ))}
      </div>

      <ul className="mt-4 divide-y divide-line rounded-lg border border-line">
        {report.items.map((item) => (
          <li key={item.requirement_id} className="px-3 py-2.5">
            <div className="flex items-start justify-between gap-3">
              <p className="text-sm text-ink">
                {reqText[item.requirement_id] ?? item.requirement_id}
              </p>
              <span className={`shrink-0 text-xs font-medium ${STATUS[item.status].cls}`}>
                {STATUS[item.status].text}
              </span>
            </div>
            {item.note && <p className="mt-1 text-xs text-muted">{item.note}</p>}
          </li>
        ))}
      </ul>
    </div>
  );
}
