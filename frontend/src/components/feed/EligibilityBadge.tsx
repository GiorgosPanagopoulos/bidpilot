import { AlertTriangle, CheckCircle2, XCircle } from "lucide-react";
import { useState } from "react";

interface EligibilityBadgeProps {
  passed: boolean;
  failedCriteria: string[];
  warnings: string[];
}

const pill = "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs font-medium";

export function EligibilityBadge({ passed, failedCriteria, warnings }: EligibilityBadgeProps) {
  const [showTooltip, setShowTooltip] = useState(false);

  if (passed && warnings.length === 0) {
    return (
      <span className={`${pill} bg-ok-soft text-ok`}>
        <CheckCircle2 size={12} />
        Κατάλληλος
      </span>
    );
  }

  if (!passed) {
    return (
      <div className="relative inline-block">
        <button
          className={`${pill} bg-bad-soft text-bad`}
          onMouseEnter={() => setShowTooltip(true)}
          onMouseLeave={() => setShowTooltip(false)}
          onFocus={() => setShowTooltip(true)}
          onBlur={() => setShowTooltip(false)}
          aria-label={`Μη κατάλληλος: ${failedCriteria.join(", ")}`}
        >
          <XCircle size={12} />
          Μη κατάλληλος
        </button>
        {showTooltip && failedCriteria.length > 0 && (
          <div className="absolute right-0 top-full z-10 mt-1 w-60 rounded-lg border border-line bg-surface p-2.5 text-xs text-ink-2 shadow-lg">
            {failedCriteria.map((c) => (
              <div key={c} className="py-0.5">
                {c}
              </div>
            ))}
          </div>
        )}
      </div>
    );
  }

  return (
    <span className={`${pill} bg-warn-soft text-warn`}>
      <AlertTriangle size={12} />
      Με επιφυλάξεις
    </span>
  );
}
