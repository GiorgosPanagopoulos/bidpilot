import { ArrowLeft, FileText, Sparkles } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";
import { EmptyState, ErrorAlert } from "../components/ui/Alert";
import { btnPrimary, btnSecondary, card, sectionTitle } from "../components/ui/styles";
import { AgentWorking } from "../components/workspace/AgentWorking";
import { BidDraftView } from "../components/workspace/BidDraftView";
import { IngestDocButton } from "../components/workspace/IngestDocButton";
import { deadlineLabel, formatDate, formatEur } from "../lib/format";
import { useCompanyStore } from "../store/companyStore";
import { useDraftStore } from "../store/draftStore";

const STATUS_LABEL = { open: "Ανοιχτός", closed: "Κλειστός", awarded: "Κατακυρωμένος" } as const;

function Detail({ term, children }: { term: string; children: ReactNode }) {
  return (
    <div className="grid grid-cols-[116px_1fr] gap-2 py-2 text-sm">
      <dt className="text-muted">{term}</dt>
      <dd className="min-w-0 text-ink">{children}</dd>
    </div>
  );
}

export function WorkspacePage() {
  const profile = useCompanyStore((s) => s.profile);
  const { selectedTender: tender, isDrafting, draft, draftError, runDraft } = useDraftStore();

  if (!tender) {
    return (
      <EmptyState
        icon={<FileText size={28} strokeWidth={1.5} />}
        title="Δεν έχει επιλεγεί διαγωνισμός"
        hint="Ανοίξτε έναν κατάλληλο διαγωνισμό από τη λίστα για να ξεκινήσει η προσφορά."
      />
    );
  }

  const budget = formatEur(tender.budget);

  return (
    <div>
      <Link to="/" className="inline-flex items-center gap-1.5 text-sm text-muted hover:text-ink">
        <ArrowLeft size={14} />
        Διαγωνισμοί
      </Link>
      <h1 className="mt-2 max-w-4xl text-base font-semibold leading-snug tracking-tight text-ink sm:text-xl">
        {tender.title}
      </h1>

      <div className="mt-6 grid items-start gap-6 lg:grid-cols-[1fr_320px]">
        <div className="min-w-0">
          {isDrafting ? (
            <AgentWorking />
          ) : draft ? (
            <BidDraftView draft={draft} />
          ) : (
            <section className={`${card} p-8`}>
              <div className="mx-auto max-w-md text-center">
                <span className="mx-auto flex h-11 w-11 items-center justify-center rounded-xl bg-accent-soft text-accent">
                  <Sparkles size={20} />
                </span>
                <h2 className="mt-4 text-base font-semibold text-ink">Σχέδιο προσφοράς</h2>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">
                  Εξάγονται οι απαιτήσεις από το έγγραφο, συγκρίνονται με το προφίλ σας και
                  συντάσσονται ενότητες με παραπομπές. Διαρκεί έως ένα λεπτό.
                </p>
                {draftError && (
                  <div className="mt-4 text-left">
                    <ErrorAlert>{draftError}</ErrorAlert>
                  </div>
                )}
                <button
                  onClick={() => profile && void runDraft(profile.id, tender.id)}
                  disabled={!profile || !tender.raw_doc_uri}
                  className={`${btnPrimary} mt-5 px-5 py-2.5`}
                >
                  Σύνταξη σχεδίου
                </button>
                {!profile && (
                  <p className="mt-2 text-xs text-muted">Χρειάζεται πρώτα προφίλ εταιρείας.</p>
                )}
              </div>
            </section>
          )}
          {draft && !isDrafting && (
            <button
              onClick={() => profile && void runDraft(profile.id, tender.id)}
              className={`${btnSecondary} mt-4`}
            >
              Νέα σύνταξη
            </button>
          )}
        </div>

        <aside className="space-y-4 lg:sticky lg:top-20">
          <section className={`${card} p-4`}>
            <h2 className={sectionTitle}>Στοιχεία</h2>
            <dl className="mt-1 divide-y divide-line">
              <Detail term="Προθεσμία">
                {formatDate(tender.deadline)}
                <span className="ml-1.5 text-xs text-muted">{deadlineLabel(tender.deadline)}</span>
              </Detail>
              {budget && (
                <Detail term="Προϋπολογισμός">
                  <span className="tabular">{budget}</span>
                </Detail>
              )}
              <Detail term="Κατάσταση">{STATUS_LABEL[tender.status]}</Detail>
              {tender.cpv_codes.length > 0 && (
                <Detail term="CPV">
                  <span className="font-mono text-xs leading-relaxed">
                    {tender.cpv_codes.join(" ")}
                  </span>
                </Detail>
              )}
              {tender.nuts.length > 0 && (
                <Detail term="NUTS">
                  <span className="font-mono text-xs">{tender.nuts.join(" ")}</span>
                </Detail>
              )}
              <Detail term="Πηγή">
                <span className="font-mono text-xs">
                  {tender.source} · {tender.id}
                </span>
              </Detail>
            </dl>
          </section>
          <IngestDocButton tenderId={tender.id} docUri={tender.raw_doc_uri} />
        </aside>
      </div>
    </div>
  );
}
