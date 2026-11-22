import { Pencil } from "lucide-react";
import { useState } from "react";
import { companiesApi } from "../../api/companies";
import type { CompanyProfile } from "../../api/types";
import { errorMessage } from "../../lib/errors";
import { formatEur } from "../../lib/format";
import { useAuthStore } from "../../store/authStore";
import { useCompanyStore } from "../../store/companyStore";
import { ErrorAlert } from "../ui/Alert";
import { btnGhost, btnPrimary, card, input, label, sectionTitle } from "../ui/styles";

const FIELDS = [
  ["name", "Επωνυμία", "Π.χ. Demo Supplier ΑΕ"],
  ["cpv_codes", "Κωδικοί CPV", "72000000, 48000000"],
  ["regions", "Περιφέρειες NUTS", "EL303, EL301"],
  ["annual_turnover", "Ετήσιος κύκλος εργασιών (€)", "500000"],
  ["capacity_tags", "Δυνατότητες", "ανάπτυξη λογισμικού, συντήρηση"],
  ["exclusion_flags", "Κριτήρια αποκλεισμού", "προαιρετικό"],
] as const;

type FormState = Record<(typeof FIELDS)[number][0], string>;

function split(v: string): string[] {
  return v
    .split(",")
    .map((s) => s.trim())
    .filter(Boolean);
}

function toForm(p: CompanyProfile | null): FormState {
  return {
    name: p?.name ?? "",
    cpv_codes: p?.cpv_codes.join(", ") ?? "",
    regions: p?.regions.join(", ") ?? "",
    annual_turnover: p?.annual_turnover?.toString() ?? "",
    capacity_tags: p?.capacity_tags.join(", ") ?? "",
    exclusion_flags: p?.exclusion_flags.join(", ") ?? "",
  };
}

function Chips({ items, mono = false }: { items: string[]; mono?: boolean }) {
  if (items.length === 0) return <p className="text-xs text-faint">Κανένα</p>;
  return (
    <ul className="flex flex-wrap gap-1">
      {items.map((i) => (
        <li
          key={i}
          className={`rounded-md border border-line bg-sunken px-1.5 py-0.5 text-xs text-ink-2 ${
            mono ? "font-mono" : ""
          }`}
        >
          {i}
        </li>
      ))}
    </ul>
  );
}

export function CompanyPanel() {
  const { profile, setCompany } = useCompanyStore();
  const canEdit = useAuthStore((s) => s.user?.role === "admin");
  const [showForm, setShowForm] = useState(!profile && canEdit);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [form, setForm] = useState<FormState>(() => toForm(profile));

  async function handleSave() {
    setSaving(true);
    setError(null);
    try {
      const saved = await companiesApi.create({
        name: form.name,
        cpv_codes: split(form.cpv_codes),
        regions: split(form.regions),
        annual_turnover: parseFloat(form.annual_turnover) || 0,
        capacity_tags: split(form.capacity_tags),
        exclusion_flags: split(form.exclusion_flags),
      });
      setCompany(saved);
      setShowForm(false);
    } catch (e) {
      setError(errorMessage(e, "Η αποθήκευση απέτυχε."));
    } finally {
      setSaving(false);
    }
  }

  if (!profile && !canEdit) {
    return (
      <div className={`${card} p-4 text-sm text-muted`}>
        Δεν υπάρχει ακόμα προφίλ εταιρείας. Πρέπει να το συμπληρώσει ένας διαχειριστής.
      </div>
    );
  }

  if (!showForm && profile) {
    const turnover = formatEur(profile.annual_turnover);
    return (
      <section className={`${card} p-4`}>
        <div className="flex items-start justify-between gap-2">
          <div className="min-w-0">
            <h2 className={sectionTitle}>Προφίλ εταιρείας</h2>
            <p className="mt-1.5 truncate text-sm font-semibold text-ink">{profile.name}</p>
            {turnover && <p className="text-xs text-muted tabular">Κύκλος εργασιών {turnover}</p>}
          </div>
          {canEdit && (
            <button
              onClick={() => {
                setForm(toForm(profile));
                setShowForm(true);
              }}
              aria-label="Επεξεργασία προφίλ"
              className={btnGhost}
            >
              <Pencil size={14} />
            </button>
          )}
        </div>
        <div className="mt-4 space-y-3">
          <div>
            <p className="mb-1 text-xs text-muted">CPV</p>
            <Chips items={profile.cpv_codes} mono />
          </div>
          <div>
            <p className="mb-1 text-xs text-muted">Περιφέρειες</p>
            <Chips items={profile.regions} mono />
          </div>
          <div>
            <p className="mb-1 text-xs text-muted">Δυνατότητες</p>
            <Chips items={profile.capacity_tags} />
          </div>
        </div>
      </section>
    );
  }

  return (
    <section className={`${card} p-4`}>
      <h2 className={sectionTitle}>Προφίλ εταιρείας</h2>
      <div className="mt-3 space-y-3">
        {FIELDS.map(([field, text, placeholder]) => (
          <div key={field}>
            <label htmlFor={`company-${field}`} className={label}>
              {text}
            </label>
            <input
              id={`company-${field}`}
              type="text"
              inputMode={field === "annual_turnover" ? "numeric" : undefined}
              value={form[field]}
              placeholder={placeholder}
              onChange={(e) => setForm((f) => ({ ...f, [field]: e.target.value }))}
              className={input}
            />
          </div>
        ))}
      </div>
      <p className="mt-2 text-xs text-faint">Πολλές τιμές χωρίζονται με κόμμα.</p>
      {error && (
        <div className="mt-3">
          <ErrorAlert>{error}</ErrorAlert>
        </div>
      )}
      <div className="mt-4 flex gap-2">
        <button onClick={handleSave} disabled={saving || !form.name} className={btnPrimary}>
          {saving ? "Αποθήκευση…" : "Αποθήκευση"}
        </button>
        {profile && (
          <button onClick={() => setShowForm(false)} className={btnGhost}>
            Άκυρο
          </button>
        )}
      </div>
    </section>
  );
}
