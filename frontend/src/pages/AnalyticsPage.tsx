import { useEffect, type FormEvent, type ReactNode } from "react";
import { PricingChart } from "../components/analytics/PricingChart";
import { TrendsChart } from "../components/analytics/TrendsChart";
import { WinRatesChart } from "../components/analytics/WinRatesChart";
import { ErrorAlert } from "../components/ui/Alert";
import { Skeleton } from "../components/ui/Skeleton";
import { btnPrimary, card, input, label, sectionTitle } from "../components/ui/styles";
import { useAnalyticsStore } from "../store/analyticsStore";

const INTERVALS = [
  { value: "month", text: "Μήνας", per: "μήνα" },
  { value: "quarter", text: "Τρίμηνο", per: "τρίμηνο" },
  { value: "year", text: "Έτος", per: "έτος" },
] as const;

// iOS Safari gives date inputs an intrinsic min width that overflows narrow cards.
const dateInput = `${input} min-w-0 appearance-none min-h-[38px]`;

function Panel({
  title,
  className = "",
  children,
}: {
  title: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <section className={`${card} p-5 ${className}`}>
      <h2 className={`${sectionTitle} mb-4`}>{title}</h2>
      {children}
    </section>
  );
}

export function AnalyticsPage() {
  const {
    cpv,
    authority,
    from,
    to,
    interval,
    pricing,
    winRates,
    trends,
    isLoading,
    error,
    setFilter,
    fetchAll,
  } = useAnalyticsStore();

  useEffect(() => {
    void fetchAll();
  }, [fetchAll]);

  function applyFilters(e: FormEvent) {
    e.preventDefault();
    void fetchAll();
  }

  const per = INTERVALS.find((i) => i.value === interval)?.per ?? interval;

  return (
    <div>
      <h1 className="text-xl font-semibold tracking-tight text-ink">Αναλύσεις κατακυρώσεων</h1>
      <p className="mt-0.5 text-sm text-muted">
        Τιμές, νικητές και τάσεις από κατακυρωμένους διαγωνισμούς.
      </p>

      <form
        onSubmit={applyFilters}
        className={`${card} mt-5 grid gap-3 p-4 sm:grid-cols-2 lg:grid-cols-[1fr_1.4fr_auto_auto_auto_auto] lg:items-end`}
      >
        <div>
          <label htmlFor="a-cpv" className={label}>
            CPV
          </label>
          <input
            id="a-cpv"
            value={cpv}
            onChange={(e) => setFilter("cpv", e.target.value)}
            placeholder="72000000"
            className={`${input} font-mono`}
          />
        </div>
        <div>
          <label htmlFor="a-auth" className={label}>
            Αναθέτουσα αρχή
          </label>
          <input
            id="a-auth"
            value={authority}
            onChange={(e) => setFilter("authority", e.target.value)}
            className={input}
          />
        </div>
        <div>
          <label htmlFor="a-from" className={label}>
            Από
          </label>
          <input
            id="a-from"
            type="date"
            value={from}
            onChange={(e) => setFilter("from", e.target.value)}
            className={dateInput}
          />
        </div>
        <div>
          <label htmlFor="a-to" className={label}>
            Έως
          </label>
          <input
            id="a-to"
            type="date"
            value={to}
            onChange={(e) => setFilter("to", e.target.value)}
            className={dateInput}
          />
        </div>
        <div>
          <label htmlFor="a-int" className={label}>
            Ανά
          </label>
          <select
            id="a-int"
            value={interval}
            onChange={(e) => setFilter("interval", e.target.value as typeof interval)}
            className={input}
          >
            {INTERVALS.map((i) => (
              <option key={i.value} value={i.value}>
                {i.text}
              </option>
            ))}
          </select>
        </div>
        <button type="submit" disabled={isLoading} className={btnPrimary}>
          Εφαρμογή
        </button>
      </form>

      {error && (
        <div className="mt-4">
          <ErrorAlert>{error}</ErrorAlert>
        </div>
      )}

      <div className="mt-5 grid gap-5 lg:grid-cols-2">
        <Panel title="Τιμές κατακύρωσης">
          {isLoading ? (
            <Skeleton className="h-56 w-full" />
          ) : pricing ? (
            <PricingChart stats={pricing} />
          ) : null}
        </Panel>
        <Panel title="Συχνότεροι ανάδοχοι">
          {isLoading ? <Skeleton className="h-56 w-full" /> : <WinRatesChart rates={winRates} />}
        </Panel>
        <Panel title={`Κατακυρώσεις ανά ${per}`} className="lg:col-span-2">
          {isLoading ? <Skeleton className="h-56 w-full" /> : <TrendsChart series={trends} />}
        </Panel>
      </div>
    </div>
  );
}
