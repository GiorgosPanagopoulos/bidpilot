import { BarChart3, Building2, FileText, LogOut, Radar } from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useSessionActions } from "../../hooks/useSession";
import { ROLE_LABEL } from "../../lib/format";
import { useAuthStore } from "../../store/authStore";
import { useCompanyStore } from "../../store/companyStore";
import { btnGhost } from "../ui/styles";
import { ThemeToggle } from "../ui/ThemeToggle";
import { Logo } from "./Logo";

const links = [
  { to: "/", label: "Διαγωνισμοί", icon: Radar },
  { to: "/workspace", label: "Προσφορά", icon: FileText },
  { to: "/analytics", label: "Αναλύσεις", icon: BarChart3 },
];

export function Header() {
  const profile = useCompanyStore((s) => s.profile);
  const user = useAuthStore((s) => s.user);
  const { logout } = useSessionActions();
  const navigate = useNavigate();

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <header className="sticky top-0 z-30 border-b border-line bg-surface/90 backdrop-blur">
      <div className="mx-auto flex h-14 max-w-[1400px] items-center gap-3 px-4 sm:gap-8 sm:px-6">
        <Logo />

        <nav className="flex h-full items-stretch gap-1" aria-label="Κύρια πλοήγηση">
          {links.map(({ to, label, icon: Icon }) => (
            <NavLink
              key={to}
              to={to}
              end={to === "/"}
              aria-label={label}
              title={label}
              className={({ isActive }) =>
                `relative flex items-center gap-2 px-3 text-sm font-medium transition-colors ${
                  isActive
                    ? "text-ink after:absolute after:inset-x-3 after:-bottom-px after:h-0.5 after:rounded-full after:bg-accent"
                    : "text-muted hover:text-ink"
                }`
              }
            >
              <Icon size={16} strokeWidth={1.75} />
              {/* Icon-only below sm, otherwise the header overflows a phone screen. */}
              <span className="hidden sm:inline">{label}</span>
            </NavLink>
          ))}
        </nav>

        <div className="ml-auto flex items-center gap-3">
          <div className="hidden items-center gap-2 text-sm text-ink-2 md:flex">
            <Building2 size={15} className="text-muted" />
            <span className="max-w-48 truncate">{profile?.name ?? user?.company_id ?? ""}</span>
          </div>
          {user && (
            <>
              <span className="hidden h-5 w-px bg-line md:block" />
              <div className="flex items-center gap-2 text-xs">
                <span className="hidden text-muted lg:inline">{user.email}</span>
                <span className="hidden rounded-md bg-sunken px-1.5 py-0.5 font-medium text-ink-2 sm:inline">
                  {ROLE_LABEL[user.role]}
                </span>
                {user.is_demo && (
                  <span className="rounded-md bg-accent-soft px-1.5 py-0.5 font-medium text-accent-ink">
                    Demo
                  </span>
                )}
              </div>
            </>
          )}
          <ThemeToggle />
          <button
            onClick={handleLogout}
            aria-label="Αποσύνδεση"
            title="Αποσύνδεση"
            className={btnGhost}
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </header>
  );
}
