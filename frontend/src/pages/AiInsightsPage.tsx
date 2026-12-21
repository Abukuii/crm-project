import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AlertTriangle, CheckCircle2, Lightbulb, RefreshCw, Sparkles } from "lucide-react";

import { Button, Card, EmptyState, PageHeader, Skeleton } from "@/components/ui";
import { t } from "@/i18n";
import { api } from "@/lib/api";
import { formatDateTime } from "@/lib/queries";
import { useSubscription, type AiResult } from "@/lib/saas";
import { toast } from "@/stores/toast";

function Section({ icon, title, items, tone }: { icon: React.ReactNode; title: string; items: string[]; tone: string }) {
  if (!items.length) return null;
  return (
    <Card className="p-5">
      <h2 className={`flex items-center gap-2 font-semibold ${tone}`}>{icon} {title}</h2>
      <ul className="mt-3 space-y-2 text-sm">
        {items.map((x, i) => (
          <li key={i} className="flex gap-2"><span className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-current opacity-50" />{x}</li>
        ))}
      </ul>
    </Card>
  );
}

export function AiInsightsPage() {
  const qc = useQueryClient();
  const sub = useSubscription();
  const last = useQuery({
    queryKey: ["saas", "ai"],
    queryFn: () => api<AiResult | undefined>("/saas/ai/insights/"),
  });
  const run = useMutation({
    mutationFn: () => api<AiResult>("/saas/ai/insights/", { method: "POST" }),
    onSuccess: (data) => qc.setQueryData(["saas", "ai"], data),
    onError: toast.error,
  });
  const r = last.data;

  return (
    <div className="mx-auto max-w-4xl space-y-4">
      <PageHeader
        title={t("AI tahlil")}
        subtitle={t("Sun'iy intellekt so'nggi 30 kunlik savdo, ombor va qarzlaringizni tahlil qilib, maslahat beradi")}
        actions={
          <Button loading={run.isPending} disabled={sub.data?.ai_enabled === false} onClick={() => run.mutate()}>
            {r ? <RefreshCw className="h-4 w-4" /> : <Sparkles className="h-4 w-4" />} {r ? t("Yangilash") : t("Tahlil qilish")}
          </Button>
        }
      />
      {sub.data?.ai_enabled === false && (
        <p className="rounded-lg bg-warning/10 px-3 py-2 text-sm text-warning">{t("AI tahlil hali yoqilmagan. Biz bilan bog'laning")}</p>
      )}
      {(last.isLoading || run.isPending) && (
        <div className="space-y-3"><Skeleton className="h-24" /><Skeleton className="h-40" /></div>
      )}
      {!last.isLoading && !run.isPending && !r && (
        <Card><EmptyState icon={<Sparkles className="h-6 w-6" />} title={t("Hali tahlil yo'q")} hint={t("«Tahlil qilish» tugmasini bosing — 20-30 soniya ichida tayyor bo'ladi.")} /></Card>
      )}
      {r && !run.isPending && (
        <>
          <Card className="border-brand/30 bg-brand-soft/40 p-5">
            <p className="flex items-center gap-2 text-sm font-semibold text-brand"><Sparkles className="h-4 w-4" /> {t("Xulosa")}</p>
            <p className="mt-2 leading-relaxed">{r.summary}</p>
            <p className="mt-3 text-xs text-muted">{formatDateTime(r.created_at)}</p>
          </Card>
          <div className="grid gap-4 md:grid-cols-2">
            <Section icon={<CheckCircle2 className="h-4 w-4" />} title={t("Yaxshi tomonlar")} items={r.good} tone="text-success" />
            <Section icon={<AlertTriangle className="h-4 w-4" />} title={t("E'tibor bering")} items={r.problems} tone="text-warning" />
          </div>
          <Section icon={<Lightbulb className="h-4 w-4" />} title={t("Tavsiyalar")} items={r.actions} tone="text-brand" />
          <p className="text-xs text-muted">{t("AI'ga mijozlaringizning ismi va telefoni yuborilmaydi — faqat yig'ma raqamlar va mahsulot nomlari.")}</p>
        </>
      )}
    </div>
  );
}
