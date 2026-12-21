import { ArrowRight, KeyRound, MessageCircle, Send, Store, User } from "lucide-react";
import { useEffect, useState, type FormEvent } from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";

import type { AuthResponse } from "@/api/types";
import { AuthShell, Steps } from "@/components/AuthShell";
import { Button, Input } from "@/components/ui";
import { t, useLang } from "@/i18n";
import { ApiError, api, tokenStore } from "@/lib/api";
import type { Flow, FlowStatus } from "@/lib/saas";
import { useAuth } from "@/stores/auth";

function errorText(err: unknown): string {
  return err instanceof ApiError ? t(err.message) : t("Kutilmagan xatolik");
}

/** Bot kod yuborganini kutish: har 2,5 soniyada holatni so'raydi. */
export function useFlowStatus(token: string | null) {
  const [status, setStatus] = useState<FlowStatus | null>(null);
  useEffect(() => {
    if (!token) return;
    let alive = true;
    const tick = async () => {
      try {
        const s = await api<FlowStatus>(`/saas/flow/${token}/`, {}, false);
        if (alive) setStatus(s);
      } catch {
        /* tarmoq uzilsa keyingi safar */
      }
    };
    void tick();
    const id = window.setInterval(tick, 2500);
    return () => {
      alive = false;
      window.clearInterval(id);
    };
  }, [token]);
  return status;
}

export function TelegramStep({ flow, status, reset, children }: { flow: Flow; status: FlowStatus | null; reset?: boolean; children: React.ReactNode }) {
  const stage = status?.stage ?? "waiting_start";
  return (
    <div className="space-y-5">
      <div className="rounded-2xl border border-border bg-surface-2/60 p-4 text-sm">
        <ol className="list-decimal space-y-1.5 pl-5 text-muted">
          <li>{t("Pastdagi tugma orqali Telegram botni oching va «Start» ni bosing")}</li>
          {!reset && <li>{t("Bot so'raganda «Raqamni yuborish» tugmasini bosing")}</li>}
          <li>{t("Bot yuborgan 6 xonali kodni shu yerga kiriting")}</li>
        </ol>
      </div>
      <a href={flow.telegram_url} target="_blank" rel="noopener noreferrer"
         className="flex h-12 w-full items-center justify-center gap-2 rounded-xl bg-[#229ED9] text-base font-semibold text-white shadow-lg shadow-sky-500/20 transition hover:brightness-110">
        <Send className="h-5 w-5" /> {t("Telegram'da tasdiqlash")}
      </a>
      <p className="flex items-center justify-center gap-2 text-sm text-muted" role="status">
        {stage === "waiting_start" && <><span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" /> {t("Botda «Start» bosilishi kutilmoqda…")}</>}
        {stage === "waiting_contact" && <><span className="h-2 w-2 animate-pulse rounded-full bg-amber-500" /> {t("Botga telefon raqamingizni yuboring…")}</>}
        {stage === "code_sent" && <><MessageCircle className="h-4 w-4 text-success" /> {t("Kod Telegram'ga yuborildi")} {status?.phone}</>}
        {stage === "expired" && <span className="text-danger">{t("Havola eskirgan. Qaytadan boshlang")}</span>}
      </p>
      {stage === "code_sent" && children}
    </div>
  );
}

export function RegisterPage() {
  const status = useAuth((s) => s.status);
  const navigate = useNavigate();
  const lang = useLang((s) => s.lang);
  const [step, setStep] = useState(0);
  const [info, setInfo] = useState({ full_name: "", shop_name: "" });
  const [flow, setFlow] = useState<Flow | null>(null);
  const [code, setCode] = useState("");
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const flowStatus = useFlowStatus(step === 1 ? flow?.token ?? null : null);

  if (status === "authenticated" && step < 2) return <Navigate to="/" replace />;

  async function run(fn: () => Promise<void>) {
    setError(null);
    setLoading(true);
    try {
      await fn();
    } catch (err) {
      setError(errorText(err));
    } finally {
      setLoading(false);
    }
  }

  const start = (e: FormEvent) => {
    e.preventDefault();
    void run(async () => {
      const f = await api<Flow>("/saas/signup/start/", { method: "POST", body: { ...info, language: lang } }, false);
      setFlow(f);
      setStep(1);
      window.open(f.telegram_url, "_blank", "noopener");
    });
  };

  const verify = (e: FormEvent) => {
    e.preventDefault();
    void run(async () => {
      await api("/saas/signup/verify/", { method: "POST", body: { token: flow!.token, code: code.trim() } }, false);
      setStep(2);
    });
  };

  const complete = (e: FormEvent) => {
    e.preventDefault();
    if (password !== password2) {
      setError(t("Parollar bir xil emas"));
      return;
    }
    void run(async () => {
      const data = await api<AuthResponse>("/saas/signup/complete/", { method: "POST", body: { token: flow!.token, password } }, false);
      tokenStore.set(data.access);
      useAuth.setState({ status: "authenticated", user: data.user });
      navigate("/?welcome=1", { replace: true });
    });
  };

  const alert = error && (
    <p role="alert" className="anim-pop rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{error}</p>
  );

  return (
    <AuthShell
      title={t("Ro'yxatdan o'tish")}
      subtitle={t("30 kun bepul. Karta kerak emas. Keyin oyiga {price} so'm.", { price: "300 000" })}
    >
      <Steps current={step} labels={[t("Ma'lumot"), "Telegram", t("Parol")]} />

      {step === 0 && (
        <form onSubmit={start} className="space-y-4" noValidate>
          <Input label={t("Ismingiz")} name="name" autoComplete="name" required icon={<User className="h-4 w-4" />}
                 value={info.full_name} onChange={(e) => setInfo({ ...info, full_name: e.target.value })} />
          <Input label={t("Do'kon nomi")} name="shop" required icon={<Store className="h-4 w-4" />}
                 hint={t("Masalan: «Baraka qurilish mollari»")}
                 value={info.shop_name} onChange={(e) => setInfo({ ...info, shop_name: e.target.value })} />
          {alert}
          <Button type="submit" className="h-11 w-full text-base" loading={loading}
                  disabled={!info.full_name.trim() || !info.shop_name.trim()}>
            {t("Davom etish")} <ArrowRight className="h-4 w-4" />
          </Button>
          <p className="text-center text-sm text-muted">
            {t("Akkauntingiz bormi?")} <Link to="/welcome#login" className="font-medium text-brand hover:underline">{t("Kirish")}</Link>
          </p>
        </form>
      )}

      {step === 1 && flow && (
        <TelegramStep flow={flow} status={flowStatus}>
          <form onSubmit={verify} className="space-y-3" noValidate>
            <Input label={t("Tasdiqlash kodi")} name="code" inputMode="numeric" autoComplete="one-time-code" maxLength={6}
                   className="text-center text-lg tracking-[0.5em]" value={code}
                   onChange={(e) => setCode(e.target.value.replace(/\D/g, ""))} />
            {alert}
            <Button type="submit" className="h-11 w-full" loading={loading} disabled={code.length !== 6}>{t("Tasdiqlash")}</Button>
          </form>
        </TelegramStep>
      )}
      {step === 1 && flowStatus?.stage === "expired" && (
        <Button variant="secondary" className="mt-4 w-full" onClick={() => (setFlow(null), setStep(0))}>{t("Qaytadan boshlash")}</Button>
      )}

      {step === 2 && (
        <form onSubmit={complete} className="space-y-4" noValidate>
          <p className="rounded-lg bg-success/10 px-3 py-2 text-sm text-success">
            {t("Telefon tasdiqlandi. Endi parol o'rnating — keyin telefon raqamingiz va shu parol bilan kirasiz.")}
          </p>
          <Input label={t("Parol")} type="password" autoComplete="new-password" icon={<KeyRound className="h-4 w-4" />}
                 hint={t("Kamida 8 belgi, faqat raqamlardan iborat bo'lmasin")}
                 value={password} onChange={(e) => setPassword(e.target.value)} />
          <Input label={t("Parolni takrorlang")} type="password" autoComplete="new-password" icon={<KeyRound className="h-4 w-4" />}
                 value={password2} onChange={(e) => setPassword2(e.target.value)} />
          {alert}
          <Button type="submit" className="h-11 w-full text-base" loading={loading} disabled={password.length < 8 || !password2}>
            {t("Akkauntni ochish")} <ArrowRight className="h-4 w-4" />
          </Button>
        </form>
      )}
    </AuthShell>
  );
}
