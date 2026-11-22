import type { RequirementChecklist, RequirementItem } from "../../api/types";
import { CitationChip } from "./CitationChip";

const CATEGORIES: { key: RequirementItem["category"]; text: string }[] = [
  { key: "technical", text: "Τεχνικές" },
  { key: "financial", text: "Οικονομικές" },
  { key: "legal", text: "Νομικές" },
  { key: "administrative", text: "Διοικητικές" },
  { key: "submission", text: "Υποβολή" },
];

export function RequirementChecklistView({ checklist }: { checklist: RequirementChecklist }) {
  const groups = CATEGORIES.map((c) => ({
    ...c,
    items: checklist.items.filter((i) => i.category === c.key),
  })).filter((g) => g.items.length > 0);

  return (
    <div className="space-y-5">
      {groups.map(({ key, text, items }) => (
        <div key={key}>
          <h4 className="mb-2 flex items-center gap-2 text-xs font-medium text-muted">
            {text}
            <span className="font-mono tabular text-faint">{items.length}</span>
          </h4>
          <ul className="divide-y divide-line rounded-lg border border-line">
            {items.map((item) => (
              <li key={item.id} className="flex items-start gap-3 px-3 py-2.5">
                <span
                  className={`mt-0.5 w-[88px] shrink-0 rounded px-1.5 py-0.5 text-center text-[11px] font-medium ${
                    item.mandatory ? "bg-bad-soft text-bad" : "bg-sunken text-muted"
                  }`}
                >
                  {item.mandatory ? "Υποχρεωτική" : "Προαιρετική"}
                </span>
                <div className="min-w-0 flex-1">
                  <p className="text-sm text-ink">{item.text}</p>
                  <div className="mt-1.5">
                    <CitationChip locator={item.citation.locator} snippet={item.citation.snippet} />
                  </div>
                </div>
              </li>
            ))}
          </ul>
        </div>
      ))}
    </div>
  );
}
