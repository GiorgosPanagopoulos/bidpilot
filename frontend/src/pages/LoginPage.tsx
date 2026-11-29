import { ArrowRight, FileSearch, ScanSearch, ShieldCheck } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Navigate, useLocation, useNavigate } from "react-router-dom";
import { authApi } from "../api/auth";
import type { TokenResponse } from "../api/types";
import { LogoMark } from "../components/layout/Logo";
import { ErrorAlert } from "../components/ui/Alert";
import { btnPrimary, btnSecondary, input, label } from "../components/ui/styles";
import { ThemeToggle } from "../components/ui/ThemeToggle";
import { useSessionActions } from "../hooks/useSession";
import { errorMessage } from "../lib/errors";
import { isAuthenticated } from "../store/authStore";

const DEMO_ENABLED = import.meta.env.VITE_DEMO_ENABLED === "true";

const FEATURES = [
  {
    icon: ScanSearch,
    title: "Ταίριασμα με το προφίλ σας",
    text: "Διαγωνισμοί από το TED, βαθμολογημένοι με CPV, περιφέρεια και σημασιολογική ομοιότητα.",
  },
  {
    icon: ShieldCheck,
    title: "Έλεγχος καταλληλότητας",
    text: "Κύκλος εργασιών, προθεσμίες και κριτήρια αποκλεισμού πριν ξοδέψετε χρόνο.",
  },
  {
    icon: FileSearch,
    title: "Σχέδιο προσφοράς με παραπομπές",
    text: "Απαιτήσεις, κενά κάλυψης και ενότητες που παραπέμπουν στο ίδιο το έγγραφο.",
  },
];

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { start } = useSessionActions();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const from = (location.state as { from?: string } | null)?.from ?? "/";

  if (isAuthenticated()) return <Navigate to={from} replace />;

  async function signIn(call: () => Promise<TokenResponse>) {
    setBusy(true);
    setError(null);
    try {
      start(await call());
      navigate(from, { replace: true });
    } catch (e) {
      setError(errorMessage(e, "Η σύνδεση απέτυχε. Δοκιμάστε ξανά."));
    } finally {
      setBusy(false);
    }
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    void signIn(() => authApi.login(email, password));
  }

  return (
    <div className="grid min-h-screen bg-canvas lg:grid-cols-[1.1fr_1fr]">
      <aside className="relative hidden overflow-hidden bg-brand-panel px-14 py-12 text-white lg:flex lg:flex-col">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute inset-0 opacity-[0.07]"
          style={{
            backgroundImage:
              "linear-gradient(#fff 1px, transparent 1px), linear-gradient(90deg, #fff 1px, transparent 1px)",
            backgroundSize: "44px 44px",
          }}
        />
        <div className="relative flex items-center gap-2.5">
          <LogoMark size={32} />
          <span className="text-lg font-semibold tracking-tight">BidPilot</span>
        </div>

        <div className="relative mt-auto max-w-md">
          <h1 className="text-[34px] font-semibold leading-[1.15] tracking-tight">
            Οι δημόσιοι διαγωνισμοί που αξίζουν τον χρόνο σας.
          </h1>
          <p className="mt-4 text-[15px] leading-relaxed text-white/70">
            Για ελληνικές εταιρείες που θέλουν να βλέπουν νωρίς ποιοι διαγωνισμοί τους ταιριάζουν
            και να ξεκινούν την προσφορά από έτοιμη βάση.
          </p>

          <ul className="mt-10 space-y-5">
            {FEATURES.map(({ icon: Icon, title, text }) => (
              <li key={title} className="flex gap-3.5">
                <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-white/10">
                  <Icon size={16} />
                </span>
                <div>
                  <p className="text-sm font-medium">{title}</p>
                  <p className="mt-0.5 text-sm leading-relaxed text-white/60">{text}</p>
                </div>
              </li>
            ))}
          </ul>
        </div>

        <p className="relative mt-12 font-mono text-[11px] text-white/40">
          Πηγές δεδομένων: TED · Διαύγεια
        </p>
      </aside>

      <section className="relative flex items-start justify-center px-6 pb-12 pt-20 lg:items-center lg:py-12">
        <ThemeToggle className="absolute right-4 top-4" />
        <div className="w-full max-w-sm">
          <div className="mb-8 flex items-center gap-2.5 lg:hidden">
            <LogoMark size={32} />
            <span className="text-lg font-semibold tracking-tight text-ink">BidPilot</span>
          </div>

          <h2 className="text-2xl font-semibold tracking-tight text-ink">Σύνδεση</h2>
          <p className="mt-1.5 text-sm text-muted">Μπείτε με τον λογαριασμό της εταιρείας σας.</p>

          {DEMO_ENABLED && (
            <>
              <button
                type="button"
                disabled={busy}
                onClick={() => void signIn(authApi.demo)}
                className={`${btnSecondary} group mt-8 w-full justify-between py-3`}
              >
                <span className="text-left">
                  <span className="block font-medium">Δοκιμή χωρίς λογαριασμό</span>
                  <span className="block text-xs font-normal text-muted">
                    Demo εταιρεία με πραγματικούς διαγωνισμούς
                  </span>
                </span>
                <ArrowRight
                  size={16}
                  className="text-accent transition-transform group-hover:translate-x-0.5"
                />
              </button>
              <div className="my-6 flex items-center gap-3 text-xs text-faint">
                <span className="h-px flex-1 bg-line" />ή με email
                <span className="h-px flex-1 bg-line" />
              </div>
            </>
          )}

          <form onSubmit={handleSubmit} className={`space-y-4 ${DEMO_ENABLED ? "" : "mt-8"}`}>
            <div>
              <label htmlFor="email" className={label}>
                Email
              </label>
              <input
                id="email"
                type="email"
                autoComplete="username"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="onoma@etaireia.gr"
                className={input}
              />
            </div>
            <div>
              <label htmlFor="password" className={label}>
                Κωδικός
              </label>
              <input
                id="password"
                type="password"
                autoComplete="current-password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className={input}
              />
            </div>

            {error && <ErrorAlert>{error}</ErrorAlert>}

            <button type="submit" disabled={busy} className={`${btnPrimary} w-full py-2.5`}>
              {busy ? "Σύνδεση…" : "Σύνδεση"}
            </button>
          </form>
        </div>
      </section>
    </div>
  );
}
