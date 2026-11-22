// Shared class strings so every screen draws controls the same way.
export const card = "rounded-xl border border-line bg-surface";

export const btnBase =
  "inline-flex items-center justify-center gap-2 rounded-lg text-sm font-medium transition-colors disabled:cursor-not-allowed disabled:opacity-50";

export const btnPrimary = `${btnBase} bg-accent px-4 py-2 text-on-accent hover:bg-accent-hover`;

export const btnSecondary = `${btnBase} border border-line-strong bg-surface px-4 py-2 text-ink hover:bg-sunken`;

export const btnGhost = `${btnBase} px-2.5 py-1.5 text-muted hover:bg-sunken hover:text-ink`;

export const input =
  "w-full rounded-lg border border-line-strong bg-surface px-3 py-2 text-sm text-ink placeholder:text-faint outline-none transition-colors focus:border-accent focus:ring-2 focus:ring-accent/15";

export const label = "mb-1 block text-xs font-medium text-ink-2";

export const sectionTitle = "text-xs font-semibold uppercase tracking-[0.08em] text-muted";
