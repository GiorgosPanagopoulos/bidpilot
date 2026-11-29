import { Play, Radar } from "lucide-react";
import { useEffect, useMemo } from "react";
import { useNavigate } from "react-router-dom";
import { CompanyPanel } from "../components/feed/CompanyPanel";
import { MatchCard } from "../components/feed/MatchCard";
import { EmptyState, ErrorAlert } from "../components/ui/Alert";
import { Skeleton } from "../components/ui/Skeleton";
import { btnPrimary, card, input, label, sectionTitle } from "../components/ui/styles";
import { useAuthStore } from "../store/authStore";
import { useCompanyStore } from "../store/companyStore";
import { filterMatches, useFeedStore, type StatusFilter } from "../store/feedStore";

const STATUSES: { value: StatusFilter; text: string }[] = [
  { value: "", text: "Όλες" },
  { value: "open", text: "Ανοιχτοί" },
  { value: "closed", text: "Κλειστοί" },
  { value: "awarded", text: "Κατακυρωμένοι" },
];

export function FeedPage() {
  const profileId = useCompanyStore((s) => s.profile?.id);
  const isDemo = useAuthStore((s) => s.user?.is_demo ?? false);
  const {
    matches,
    isLoadingMatches,
    isRunningMatch,
    error,
    eligibleOnly,
    statusFilter,
    cpvFilter,
    setEligibleOnly,
    setStatusFilter,
    setCpvFilter,
    fetchMatches,
    runMatch,
  } = useFeedStore();
  const navigate = useNavigate();

  useEffect(() => {
    if (profileId) void fetchMatches(profileId);
  }, [profileId, fetchMatches]);

  const visible = useMemo(
    () => filterMatches(matches, { eligibleOnly, statusFilter, cpvFilter }),
    [matches, eligibleOnly, statusFilter, cpvFilter],
  );
  const eligibleCount = matches.filter((m) => m.eligibility.passed).length;

  return (
    <div className="grid items-start gap-6 lg:grid-cols-[300px_1fr]">
      {/* On phones the tender list comes first; profile and filters follow it. */}
      <aside className="order-last space-y-4 lg:sticky lg:top-20 lg:order-none">
        <CompanyPanel key={profileId ?? "none"} />

        {profileId && (
          <section className={`${card} p-4`}>
            <h2 className={sectionTitle}>Ταίριασμα</h2>
            <p className="mt-1.5 text-xs leading-relaxed text-muted">
              Συγκρίνει το προφίλ με τους ανοιχτούς διαγωνισμούς και αντικαθιστά τα προηγούμενα
              αποτελέσματα.
            </p>
            <button
              onClick={() => void runMatch(profileId)}
              disabled={isRunningMatch}
              className={`${btnPrimary} mt-3 w-full`}
            >
              <Play size={14} />
              {isRunningMatch ? "Εκτέλεση…" : "Εκτέλεση ταιριάσματος"}
            </button>
            {isDemo && (
              <p className="mt-2 text-center text-[11px] text-faint">
                Στο demo έως 10 εκτελέσεις την ημέρα
              </p>
            )}
          </section>
        )}

        <section className={`${card} space-y-3 p-4`}>
          <h2 className={sectionTitle}>Φίλτρα</h2>
          <label className="flex cursor-pointer items-center gap-2 text-sm text-ink">
            <input
              type="checkbox"
              checked={eligibleOnly}
              onChange={(e) => setEligibleOnly(e.target.checked)}
              className="h-4 w-4 rounded accent-accent"
            />
            Μόνο κατάλληλοι
          </label>
          <div>
            <label htmlFor="status-filter" className={label}>
              Κατάσταση
            </label>
            <select
              id="status-filter"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value as StatusFilter)}
              className={input}
            >
              {STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.text}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="cpv-filter" className={label}>
              CPV
            </label>
            <input
              id="cpv-filter"
              type="text"
              inputMode="numeric"
              value={cpvFilter}
              onChange={(e) => setCpvFilter(e.target.value)}
              placeholder="π.χ. 72000000"
              className={`${input} font-mono`}
            />
            <p className="mt-1 text-[11px] text-faint">Περιλαμβάνει και τους υποκωδικούς.</p>
          </div>
        </section>
      </aside>

      <section className="min-w-0">
        <div className="mb-4 flex flex-wrap items-end justify-between gap-2">
          <div>
            <h1 className="text-xl font-semibold tracking-tight text-ink">
              Διαγωνισμοί για την εταιρεία σας
            </h1>
            {matches.length > 0 && (
              <p className="mt-0.5 text-sm text-muted">
                <span className="font-medium text-ink tabular">{eligibleCount}</span> κατάλληλοι από{" "}
                <span className="tabular">{matches.length}</span>
                {visible.length !== matches.length && (
                  <>
                    {" "}
                    · εμφανίζονται <span className="tabular">{visible.length}</span>
                  </>
                )}
              </p>
            )}
          </div>
        </div>

        {error && (
          <div className="mb-4">
            <ErrorAlert>{error}</ErrorAlert>
          </div>
        )}

        {isLoadingMatches || (isRunningMatch && matches.length === 0) ? (
          <div className="space-y-3">
            {Array.from({ length: 4 }).map((_, i) => (
              <Skeleton key={i} className="h-40 w-full" />
            ))}
          </div>
        ) : matches.length === 0 ? (
          <EmptyState
            icon={<Radar size={28} strokeWidth={1.5} />}
            title={profileId ? "Δεν υπάρχουν αποτελέσματα ακόμα" : "Χρειάζεται προφίλ εταιρείας"}
            hint={
              profileId
                ? "Πατήστε «Εκτέλεση ταιριάσματος» για να δείτε ποιοι διαγωνισμοί σας ταιριάζουν."
                : "Συμπληρώστε το προφίλ για να ξεκινήσει το ταίριασμα."
            }
          />
        ) : visible.length === 0 ? (
          <EmptyState
            icon={<Radar size={28} strokeWidth={1.5} />}
            title="Κανένα αποτέλεσμα με αυτά τα φίλτρα"
          />
        ) : (
          <div className={`space-y-3 transition-opacity ${isRunningMatch ? "opacity-50" : ""}`}>
            {visible.map((m) => (
              <MatchCard key={m.tender_id} match={m} onOpen={() => navigate("/workspace")} />
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
