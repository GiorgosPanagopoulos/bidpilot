import { ChevronDown, Terminal } from "lucide-react";
import { useState } from "react";
import type { TraceStep } from "../../api/types";

function StepCard({ step, index }: { step: TraceStep; index: number }) {
  const [open, setOpen] = useState(false);

  return (
    <li className="rounded-lg border border-line">
      <button
        className="flex w-full items-center gap-2.5 px-3 py-2 text-left"
        onClick={() => setOpen((v) => !v)}
        aria-expanded={open}
      >
        <span className="font-mono text-[11px] text-faint tabular">
          {String(index + 1).padStart(2, "0")}
        </span>
        <span className="font-mono text-xs text-ink">{step.action}</span>
        <ChevronDown
          size={13}
          className={`ml-auto text-muted transition-transform ${open ? "rotate-180" : ""}`}
        />
      </button>
      {open && (
        <div className="space-y-2.5 border-t border-line p-3 text-xs">
          {step.thought && (
            <div>
              <p className="mb-1 font-medium text-muted">Σκέψη</p>
              <p className="leading-relaxed text-ink-2">{step.thought}</p>
            </div>
          )}
          <div>
            <p className="mb-1 font-medium text-muted">Είσοδος</p>
            <pre className="overflow-x-auto rounded-md bg-sunken p-2 font-mono text-ink-2">
              {step.action_input}
            </pre>
          </div>
          <div>
            <p className="mb-1 font-medium text-muted">Αποτέλεσμα</p>
            <pre className="max-h-40 overflow-auto rounded-md bg-sunken p-2 font-mono text-ink-2">
              {step.observation}
            </pre>
          </div>
        </div>
      )}
    </li>
  );
}

export function TracePanel({ steps }: { steps: TraceStep[] }) {
  const [panelOpen, setPanelOpen] = useState(false);

  return (
    <div className="rounded-xl border border-line bg-surface">
      <button
        className="flex w-full items-center gap-2 px-4 py-3"
        onClick={() => setPanelOpen((v) => !v)}
        aria-expanded={panelOpen}
      >
        <Terminal size={14} className="text-muted" />
        <span className="text-sm font-medium text-ink">Βήματα του agent</span>
        <span className="font-mono text-xs text-faint tabular">{steps.length}</span>
        <ChevronDown
          size={15}
          className={`ml-auto text-muted transition-transform ${panelOpen ? "rotate-180" : ""}`}
        />
      </button>
      {panelOpen && (
        <ol className="space-y-2 border-t border-line p-4">
          {steps.map((step, i) => (
            <StepCard key={i} step={step} index={i} />
          ))}
        </ol>
      )}
    </div>
  );
}
