import { BookOpen } from "lucide-react";
import { useState } from "react";

interface CitationChipProps {
  locator: string;
  snippet: string;
}

export function CitationChip({ locator, snippet }: CitationChipProps) {
  const [open, setOpen] = useState(false);

  return (
    <span className="relative inline-block">
      <button
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-1 rounded-md border border-accent/25 bg-accent-soft px-1.5 py-0.5 font-mono text-[11px] text-accent-ink transition-colors hover:border-accent/50"
        aria-expanded={open}
        aria-label={`Παραπομπή ${locator}`}
      >
        <BookOpen size={10} />
        {locator}
      </button>
      {open && (
        <div className="absolute left-0 top-full z-20 mt-1 w-80 rounded-lg border border-line bg-surface p-3 text-xs shadow-lg">
          <p className="mb-1 font-mono font-medium text-accent-ink">{locator}</p>
          <p className="leading-relaxed text-ink-2">{snippet}</p>
        </div>
      )}
    </span>
  );
}
