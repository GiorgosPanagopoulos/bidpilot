import { CheckCircle2, ExternalLink, FileText } from "lucide-react";
import { useAuthStore } from "../../store/authStore";
import { useDraftStore } from "../../store/draftStore";
import { btnSecondary, card, sectionTitle } from "../ui/styles";

export function IngestDocButton({ tenderId, docUri }: { tenderId: string; docUri: string }) {
  const { isIngesting, ingestedChunks, ingestError, ingestDoc } = useDraftStore();
  // ingest-doc is admin-only on the API: documents are shared across tenants
  const canIngest = useAuthStore((s) => s.user?.role === "admin");

  return (
    <section className={`${card} p-4`}>
      <h2 className={sectionTitle}>Έγγραφο διαγωνισμού</h2>

      {!docUri ? (
        <p className="mt-2 text-sm text-muted">
          Η προκήρυξη δεν έχει συνδεδεμένο έγγραφο, οπότε δεν γίνεται σύνταξη σχεδίου.
        </p>
      ) : (
        <>
          <a
            href={docUri}
            target="_blank"
            rel="noreferrer"
            className="mt-2 flex items-center gap-2 rounded-lg border border-line bg-sunken px-3 py-2 text-sm text-ink-2 hover:border-line-strong"
          >
            <FileText size={15} className="shrink-0 text-muted" />
            <span className="truncate">Προκήρυξη στο TED</span>
            <ExternalLink size={13} className="ml-auto shrink-0 text-faint" />
          </a>

          {ingestedChunks !== null ? (
            <p className="mt-3 flex items-center gap-1.5 text-sm text-ok">
              <CheckCircle2 size={15} />
              Φορτώθηκε ({ingestedChunks} τμήματα)
            </p>
          ) : canIngest ? (
            <>
              <p className="mt-3 text-xs leading-relaxed text-muted">
                Το σχέδιο χρειάζεται το κείμενο του εγγράφου. Η φόρτωση γίνεται μία φορά και ισχύει
                για όλες τις εταιρείες.
              </p>
              <button
                onClick={() => void ingestDoc(tenderId)}
                disabled={isIngesting}
                className={`${btnSecondary} mt-2 w-full`}
              >
                {isIngesting ? "Φόρτωση…" : "Φόρτωση εγγράφου"}
              </button>
            </>
          ) : (
            <p className="mt-3 text-xs leading-relaxed text-muted">
              Η φόρτωση του εγγράφου γίνεται από διαχειριστή.
            </p>
          )}
          {ingestError && <p className="mt-2 text-xs text-bad">{ingestError}</p>}
        </>
      )}
    </section>
  );
}
