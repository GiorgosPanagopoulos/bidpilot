import { Monitor, Moon, Sun } from "lucide-react";
import { nextPref, useTheme, type ThemePref } from "../../lib/theme";
import { btnGhost } from "./styles";

const META: Record<ThemePref, { icon: typeof Sun; text: string }> = {
  system: { icon: Monitor, text: "Θέμα συστήματος" },
  light: { icon: Sun, text: "Φωτεινό θέμα" },
  dark: { icon: Moon, text: "Σκοτεινό θέμα" },
};

export function ThemeToggle({ className = "" }: { className?: string }) {
  const [pref, setPref] = useTheme();
  const { icon: Icon, text } = META[pref];
  const next = META[nextPref(pref)].text;

  return (
    <button
      type="button"
      onClick={() => setPref(nextPref(pref))}
      aria-label={`${text}. Αλλαγή σε: ${next}`}
      title={`${text} (κλικ για αλλαγή)`}
      className={`${btnGhost} ${className}`}
    >
      <Icon size={16} />
    </button>
  );
}
