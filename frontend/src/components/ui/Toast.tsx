import { AlertCircle, X } from "lucide-react";

interface ToastProps {
  message: string;
  onClose: () => void;
}

export function Toast({ message, onClose }: ToastProps) {
  return (
    <div className="fixed bottom-6 right-6 z-50 flex items-start gap-3 rounded-xl border border-bad/30 bg-surface p-4 shadow-lg">
      <AlertCircle size={18} className="mt-0.5 shrink-0 text-bad" />
      <span className="text-sm text-ink">{message}</span>
      <button onClick={onClose} aria-label="Κλείσιμο" className="ml-2 text-muted hover:text-ink">
        <X size={16} />
      </button>
    </div>
  );
}
