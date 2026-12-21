import { Moon, Sun } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router-dom";

import { ContactInfo } from "@/components/ContactInfo";
import { LangSwitcher } from "@/components/LangSwitcher";
import { t } from "@/i18n";
import { useTheme } from "@/stores/theme";

/** Ro'yxatdan o'tish va parolni tiklash sahifalari uchun umumiy qobiq. */
export function AuthShell({ title, subtitle, children }: { title: string; subtitle?: ReactNode; children: ReactNode }) {
  const { theme, cycle } = useTheme();
  return (
    <div className="relative min-h-dvh overflow-hidden bg-bg">
      <div className="pointer-events-none absolute inset-0">
        <div className="anim-blob absolute -left-32 -top-32 h-[26rem] w-[26rem] rounded-full bg-orange-500/20 blur-3xl" />
        <div className="anim-blob absolute -right-24 bottom-0 h-[22rem] w-[22rem] rounded-full bg-amber-400/15 blur-3xl" style={{ animationDelay: "-6s" }} />
      </div>
      <header className="relative z-10 mx-auto flex max-w-5xl items-center justify-between px-4 py-5">
        <Link to="/welcome" className="flex items-center gap-2.5">
          <img src="/savdo-icon.svg" width="34" height="34" alt="" className="rounded-lg shadow-lg shadow-orange-500/30" />
          <span className="text-lg font-semibold tracking-tight">Savdo</span>
        </Link>
        <div className="flex items-center gap-2">
          <LangSwitcher />
          <button onClick={cycle} className="rounded-lg p-2 text-muted hover:bg-surface-2 hover:text-fg" aria-label={t("Mavzuni almashtirish")}>
            {theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}
          </button>
        </div>
      </header>
      <main className="relative z-10 mx-auto grid max-w-5xl gap-6 px-4 pb-12 lg:grid-cols-[1fr_280px]">
        <div className="anim-pop rounded-3xl border border-border bg-surface/90 p-6 shadow-2xl backdrop-blur-xl sm:p-8">
          <h1 className="text-2xl font-bold tracking-tight">{title}</h1>
          {subtitle && <p className="mt-1 text-sm text-muted">{subtitle}</p>}
          <div className="mt-6">{children}</div>
        </div>
        <aside className="space-y-4">
          <ContactInfo variant="card" />
        </aside>
      </main>
    </div>
  );
}

/** Qadam ko'rsatkichi: 1 — ma'lumot, 2 — Telegram, 3 — parol. */
export function Steps({ current, labels }: { current: number; labels: string[] }) {
  return (
    <ol className="mb-6 flex items-center gap-2 text-xs font-medium">
      {labels.map((label, i) => (
        <li key={label} className="flex flex-1 items-center gap-2">
          <span
            className={
              i < current
                ? "grid h-6 w-6 shrink-0 place-items-center rounded-full bg-success text-white"
                : i === current
                  ? "grid h-6 w-6 shrink-0 place-items-center rounded-full bg-brand text-on-brand"
                  : "grid h-6 w-6 shrink-0 place-items-center rounded-full bg-surface-2 text-muted"
            }
          >
            {i < current ? "✓" : i + 1}
          </span>
          <span className={i === current ? "text-fg" : "text-muted"}>{label}</span>
          {i < labels.length - 1 && <span className="h-px flex-1 bg-border" />}
        </li>
      ))}
    </ol>
  );
}
