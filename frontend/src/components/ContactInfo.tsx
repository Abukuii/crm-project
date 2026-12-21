import { Mail, Phone, Send } from "lucide-react";

import { t } from "@/i18n";
import { cn } from "@/lib/cn";
import { phoneHref, telegramHref, useContacts } from "@/lib/saas";

/** Platforma egasining kontaktlari (Telegram, telefon, email). Qiymatlar serverdan keladi. */
export function ContactInfo({ variant = "inline", className }: { variant?: "inline" | "card"; className?: string }) {
  const { data: c } = useContacts();
  if (!c) return null;
  const links = (
    <>
      {c.telegram && (
        <a href={telegramHref(c.telegram)} target="_blank" rel="noopener noreferrer"
           className="inline-flex items-center gap-1.5 py-1 text-brand hover:underline">
          <Send size={15} aria-hidden="true" /><span className="sr-only">Telegram </span>{c.telegram}
        </a>
      )}
      {c.phone && (
        <a href={phoneHref(c.phone)} className="inline-flex items-center gap-1.5 whitespace-nowrap py-1 text-brand hover:underline">
          <Phone size={15} aria-hidden="true" /><span className="sr-only">{t("Telefon")} </span>{c.phone}
        </a>
      )}
      {c.email && (
        <a href={`mailto:${c.email}`} className="inline-flex items-center gap-1.5 py-1 text-brand hover:underline">
          <Mail size={15} aria-hidden="true" /><span className="sr-only">Email </span>{c.email}
        </a>
      )}
    </>
  );
  if (variant === "card") {
    return (
      <address className={cn("rounded-2xl border border-border bg-surface/80 p-4 text-sm not-italic backdrop-blur", className)}>
        <p className="text-xs font-semibold uppercase tracking-wide text-muted">{t("Savol bormi? Bog‘laning")}</p>
        <p className="mt-1 font-semibold">{c.name}</p>
        <div className="mt-2 flex flex-col">{links}</div>
      </address>
    );
  }
  return (
    <address className={cn("flex flex-wrap items-center justify-center gap-x-5 gap-y-1 text-sm not-italic", className)}>
      <span className="text-muted">{t("Bog‘lanish uchun")} · <strong className="font-semibold text-fg">{c.name}</strong></span>
      {links}
    </address>
  );
}
