import { pct } from "../../lib/format";

interface ScoreBreakdownProps {
  semanticScore: number;
  ruleScore: number;
  finalScore: number;
}

function Bar({ label, value, testId }: { label: string; value: number; testId: string }) {
  const p = pct(value);
  return (
    <div className="grid grid-cols-[88px_1fr_32px] items-center gap-2 text-xs">
      <span className="text-muted">{label}</span>
      <div className="h-1.5 overflow-hidden rounded-full bg-sunken">
        <div
          className="h-full rounded-full bg-accent/70"
          style={{ width: `${p}%` }}
          data-testid={testId}
        />
      </div>
      <span className="text-right font-mono tabular text-ink-2">{p}</span>
    </div>
  );
}

export function ScoreBreakdown({ semanticScore, ruleScore, finalScore }: ScoreBreakdownProps) {
  const score = pct(finalScore);
  return (
    <div className="space-y-2" data-testid="score-breakdown">
      <div className="flex items-baseline gap-1.5">
        <span
          className={`font-mono text-[28px] font-semibold leading-none tabular ${
            score >= 60 ? "text-accent" : "text-ink"
          }`}
        >
          {score}
        </span>
        <span className="text-xs text-muted">/ 100</span>
      </div>
      <Bar label="Σημασιολογικό" value={semanticScore} testId="bar-semantic" />
      <Bar label="Κανόνες" value={ruleScore} testId="bar-rule" />
    </div>
  );
}
