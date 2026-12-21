import { KeyRound, Phone } from "lucide-react";
import { useState, type FormEvent } from "react";
import { Link } from "react-router-dom";

import { AuthShell } from "@/components/AuthShell";
import { Button, Input } from "@/components/ui";
import { t, useLang } from "@/i18n";
import { ApiError, api } from "@/lib/api";
import type { Flow } from "@/lib/saas";
import { TelegramStep, useFlowStatus } from "@/pages/RegisterPage";

export function ResetPasswordPage() {
  const lang = useLang((s) => s.lang);
  const [login, setLogin] = useState("");
  const [flow, setFlow] = useState<Flow | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [done, setDone] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const status = useFlowStatus(flow && !done ? flow.token : null);

  async function run(fn: () => Promise<void>) {
    setError(null);
    setLoading(true);
    try {
      await fn();
    } catch (err) {
      setError(err instanceof ApiError ? t(err.message) : t("Kutilmagan xatolik"));
    } finally {
      setLoading(false);
    }
  }

  const start = (e: FormEvent) => {
    e.preventDefault();
    void run(async () => {
      const f = await api<Flow>("/saas/reset/start/", { method: "POST", body: { login, language: lang } }, false);
      setFlow(f);
      window.open(f.telegram_url, "_blank", "noopener");
    });
  };
  const finish = (e: FormEvent) => {
    e.preventDefault();
    void run(async () => {
      await api("/saas/reset/complete/", { method: "POST", body: { token: flow!.token, code, password } }, false);
      setDone(true);
    });
  };
  const alert = error && <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{error}</p>;

  return (
    <AuthShell title={t("Parolni tiklash")} subtitle={t("Kod ro'yxatdan o'tgan Telegram hisobingizga yuboriladi")}>
      {done ? (
        <div className="space-y-4">
          <p className="rounded-lg bg-success/10 px-3 py-2 text-sm text-success">{t("Parol yangilandi. Endi yangi parol bilan kiring.")}</p>
          <Link to="/welcome#login" className="inline-flex h-10 items-center rounded-lg bg-brand px-4 text-sm font-medium text-on-brand">{t("Kirish")}</Link>
        </div>
      ) : !flow ? (
        <form onSubmit={start} className="space-y-4" noValidate>
          <Input label={t("Telefon yoki login")} icon={<Phone className="h-4 w-4" />} autoComplete="username"
                 value={login} onChange={(e) => setLogin(e.target.value)} />
          {alert}
          <Button type="submit" className="h-11 w-full" loading={loading} disabled={!login.trim()}>{t("Davom etish")}</Button>
          <p className="text-xs text-muted">{t("Xodimlar parolini do'kon egasi «Xodimlar» bo'limida almashtiradi.")}</p>
        </form>
      ) : (
        <TelegramStep flow={flow} status={status} reset>
          <form onSubmit={finish} className="space-y-3" noValidate>
            <Input label={t("Tasdiqlash kodi")} inputMode="numeric" autoComplete="one-time-code" maxLength={6}
                   className="text-center text-lg tracking-[0.5em]" value={code}
                   onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} />
            <Input label={t("Yangi parol")} type="password" autoComplete="new-password" icon={<KeyRound className="h-4 w-4" />}
                   hint={t("Kamida 8 belgi, faqat raqamlardan iborat bo'lmasin")}
                   value={password} onChange={(e) => setPassword(e.target.value)} />
            {alert}
            <Button type="submit" className="h-11 w-full" loading={loading} disabled={code.length !== 6 || password.length < 8}>{t("Parolni saqlash")}</Button>
          </form>
        </TelegramStep>
      )}
    </AuthShell>
  );
}
