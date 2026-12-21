import { useMutation, useQueryClient } from "@tanstack/react-query";
import { CheckCircle2, CreditCard, Mail, Send } from "lucide-react";
import { useState } from "react";

import { Badge, Button, Card, Input } from "@/components/ui";
import { t } from "@/i18n";
import { api } from "@/lib/api";
import { formatMoney } from "@/lib/format";
import { formatDate } from "@/lib/queries";
import { telegramHref, useSubscription, type MySubscription } from "@/lib/saas";
import { toast } from "@/stores/toast";

const TONE = { trial: "brand", active: "success", expired: "danger", blocked: "danger" } as const;

export function SubscriptionCard() {
  const { data: s } = useSubscription();
  if (!s) return null;
  return (
    <Card className="space-y-3 p-5">
      <div className="flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-semibold"><CreditCard className="h-4 w-4 text-brand" /> {t("Obuna")}</h2>
        <Badge tone={TONE[s.status as keyof typeof TONE] ?? "neutral"}>{t(s.status_label)}</Badge>
      </div>
      <dl className="grid grid-cols-2 gap-3 text-sm">
        <div><dt className="text-muted">{t("Amal qiladi")}</dt><dd className="font-medium">{formatDate(s.ends_at)}</dd></div>
        <div><dt className="text-muted">{t("Qolgan kunlar")}</dt><dd className="font-medium">{s.days_left}</dd></div>
        <div><dt className="text-muted">{t("Oylik to'lov")}</dt><dd className="font-medium">{formatMoney(s.monthly_price)}</dd></div>
      </dl>
      <p className="text-sm text-muted">
        {t("To'lov hozircha administrator orqali qabul qilinadi.")}{" "}
        {s.contacts.telegram && (
          <a href={telegramHref(s.contacts.telegram)} target="_blank" rel="noopener noreferrer" className="inline-flex items-center gap-1 font-medium text-brand hover:underline">
            <Send className="h-3.5 w-3.5" /> {s.contacts.telegram}
          </a>
        )}{" "}
        {s.contacts.phone}
      </p>
    </Card>
  );
}

export function EmailCard() {
  const { data: s } = useSubscription();
  const qc = useQueryClient();
  const [email, setEmail] = useState("");
  const [code, setCode] = useState("");
  const [sent, setSent] = useState(false);
  const start = useMutation({
    mutationFn: () => api("/saas/email/start/", { method: "POST", body: { email } }),
    onSuccess: () => (setSent(true), toast.success(t("Kod emailingizga yuborildi"))),
    onError: toast.error,
  });
  const verify = useMutation({
    mutationFn: () => api<MySubscription>("/saas/email/verify/", { method: "POST", body: { code } }),
    onSuccess: (data) => {
      qc.setQueryData(["saas", "subscription"], data);
      setSent(false);
      setCode("");
      toast.success(t("Email ulandi"));
    },
    onError: toast.error,
  });
  if (!s) return null;
  return (
    <Card className="space-y-3 p-5">
      <h2 className="flex items-center gap-2 font-semibold"><Mail className="h-4 w-4 text-brand" /> {t("Gmail (email) ulash")}</h2>
      {s.email_verified && !sent ? (
        <p className="flex items-center gap-2 text-sm"><CheckCircle2 className="h-4 w-4 text-success" /> {s.email}</p>
      ) : (
        <p className="text-sm text-muted">{t("Hisobotlar va muhim xabarlar uchun emailingizni ulang. Tasdiqlash kodi emailga yuboriladi.")}</p>
      )}
      {!sent ? (
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
          <div className="flex-1">
            <Input label={s.email_verified ? t("Boshqa email") : "Email"} type="email" placeholder="nom@gmail.com" value={email} onChange={(e) => setEmail(e.target.value)} />
          </div>
          <Button loading={start.isPending} disabled={!/^\S+@\S+\.\S+$/.test(email)} onClick={() => start.mutate()}>{t("Kod yuborish")}</Button>
        </div>
      ) : (
        <div className="flex flex-col gap-2 sm:flex-row sm:items-end">
          <div className="flex-1">
            <Input label={t("Emaildagi kod")} inputMode="numeric" maxLength={6} value={code} onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} />
          </div>
          <Button loading={verify.isPending} disabled={code.length !== 6} onClick={() => verify.mutate()}>{t("Tasdiqlash")}</Button>
        </div>
      )}
      {s.telegram_linked && <p className="text-xs text-muted">{t("Telegram ulangan: parolni unutsangiz, kod Telegram'ga keladi.")}</p>}
    </Card>
  );
}
