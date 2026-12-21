import { AlertTriangle, Clock, Send } from "lucide-react";

import { t } from "@/i18n";
import { formatMoney } from "@/lib/format";
import { telegramHref, useSubscription } from "@/lib/saas";

/** Sinov tugashiga oz qolganda yoki obuna tugaganda ilova tepasida ko'rinadi. */
export function SubscriptionBanner() {
  const { data: s } = useSubscription();
  if (!s) return null;
  const tg = s.contacts.telegram;
  const pay = tg ? (
    <a href={telegramHref(tg)} target="_blank" rel="noopener noreferrer"
       className="inline-flex items-center gap-1 font-semibold underline underline-offset-2">
      <Send className="h-3.5 w-3.5" /> {tg}
    </a>
  ) : null;

  if (s.read_only) {
    return (
      <div role="alert" className="flex flex-wrap items-center gap-x-3 gap-y-1 border-b border-danger/30 bg-danger/10 px-4 py-2.5 text-sm text-danger print:hidden">
        <AlertTriangle className="h-4 w-4 shrink-0" />
        <span className="font-medium">{t("Obuna muddati tugagan — faqat ko'rish rejimi.")}</span>
        <span>{t("Ma'lumotlaringiz saqlanadi. Uzaytirish: oyiga {price}.", { price: formatMoney(s.monthly_price) })}</span>
        {pay}
      </div>
    );
  }
  if (s.status === "trial" || (s.status === "active" && s.days_left <= 5)) {
    const urgent = s.days_left <= 5;
    return (
      <div className={`flex flex-wrap items-center gap-x-3 gap-y-1 border-b px-4 py-2 text-sm print:hidden ${urgent ? "border-warning/30 bg-warning/10 text-warning" : "border-brand/20 bg-brand-soft text-brand"}`}>
        <Clock className="h-4 w-4 shrink-0" />
        <span className="font-medium">
          {s.status === "trial"
            ? t("Bepul sinov: {n} kun qoldi", { n: s.days_left })
            : t("Obuna tugashiga {n} kun qoldi", { n: s.days_left })}
        </span>
        {urgent && <span>{t("To'lov uchun bog'laning:")}</span>}
        {urgent && pay}
      </div>
    );
  }
  return null;
}
