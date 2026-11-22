import { motion } from "framer-motion";
import { card } from "../ui/styles";

const STEPS = [
  "Εξαγωγή απαιτήσεων από το έγγραφο",
  "Σύγκριση με τις δυνατότητες της εταιρείας",
  "Ανάκτηση σχετικών όρων",
  "Σύνταξη ενοτήτων με παραπομπές",
  "Αυτοέλεγχος",
];

export function AgentWorking() {
  return (
    <section className={`${card} p-8`} aria-live="polite" aria-busy="true">
      <p className="text-sm font-medium text-ink">Συντάσσεται το σχέδιο…</p>
      <p className="mt-0.5 text-xs text-muted">Συνήθως διαρκεί 30 με 60 δευτερόλεπτα.</p>
      <ol className="mt-6 space-y-3">
        {STEPS.map((step, i) => (
          <motion.li
            key={step}
            className="flex items-center gap-3 text-sm text-ink-2"
            initial={{ opacity: 0.35 }}
            animate={{ opacity: 1 }}
            transition={{ delay: i * 0.8, duration: 0.4 }}
          >
            <motion.span
              className="h-2 w-2 shrink-0 rounded-full bg-accent"
              animate={{ opacity: [0.25, 1, 0.25] }}
              transition={{ duration: 1.4, delay: i * 0.8, repeat: Infinity }}
            />
            {step}
          </motion.li>
        ))}
      </ol>
    </section>
  );
}
