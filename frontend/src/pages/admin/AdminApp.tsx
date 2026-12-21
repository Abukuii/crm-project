/**
 * Platforma egasi paneli: savdolarim.uz/admin
 * Faqat superuser kira oladi. Interfeys faqat o'zbek tilida (i18n ishlatilmaydi).
 */
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Activity,
  AlertTriangle,
  Ban,
  CalendarPlus,
  CheckCircle2,
  Clock,
  KeyRound,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Moon,
  RefreshCw,
  Search,
  Sparkles,
  Store,
  Sun,
  User,
  Users,
  Wallet,
  type LucideIcon,
} from "lucide-react";
import { useEffect, useMemo, useState, type FormEvent, type ReactNode } from "react";
import { Navigate, NavLink, Route, Routes, useNavigate } from "react-router-dom";
import { create } from "zustand";

import { Drawer } from "@/components/overlay";
import { Badge, Button, Card, Input, Select, Skeleton, Table, Td, Th, Textarea } from "@/components/ui";
import { ApiError } from "@/lib/api";
import {
  adminApi,
  adminRefresh,
  setAdminToken,
  type AdminAi,
  type AdminMe,
  type AdminOverview,
  type AdminTenant,
  type AdminTenantDetail,
} from "@/lib/adminApi";
import { cn } from "@/lib/cn";
import { formatMoney } from "@/lib/format";
import { formatDate, formatDateTime } from "@/lib/queries";
import { useTheme } from "@/stores/theme";

/* ── Sessiya ─────────────────────────────────────────────────────────────── */

interface AdminAuth {
  status: "loading" | "in" | "out";
  me: AdminMe | null;
  boot: () => Promise<void>;
  login: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
}

const useAdmin = create<AdminAuth>((set) => ({
  status: "loading",
  me: null,
  async boot() {
    if (!(await adminRefresh())) return set({ status: "out", me: null });
    try {
      set({ status: "in", me: await adminApi<AdminMe>("/me/") });
    } catch {
      set({ status: "out", me: null });
    }
  },
  async login(username, password) {
    const data = await adminApi<{ access: string; user: AdminMe }>("/auth/login/", { method: "POST", body: { username, password } }, false);
    setAdminToken(data.access);
    set({ status: "in", me: data.user });
  },
  async logout() {
    await adminApi("/auth/logout/", { method: "POST" }, false).catch(() => undefined);
    setAdminToken(null);
    set({ status: "out", me: null });
  },
}));

const STATUS: Record<string, { label: string; tone: "brand" | "success" | "danger" | "warning" | "neutral" }> = {
  trial: { label: "Sinovda", tone: "brand" },
  active: { label: "To'langan", tone: "success" },
  expired: { label: "Muddati tugagan", tone: "danger" },
  blocked: { label: "Bloklangan", tone: "neutral" },
};

function money(v: string | number | null | undefined) {
  return formatMoney(v ?? 0);
}

function ActivityBadge({ days }: { days: number | null | undefined }) {
  if (days === null || days === undefined) return <Badge tone="neutral">Hech ishlatilmagan</Badge>;
  if (days < 1) return <Badge tone="success">Bugun faol</Badge>;
  if (days < 7) return <Badge tone="success">{days} kun oldin</Badge>;
  if (days < 14) return <Badge tone="warning">{days} kundan beri nofaol</Badge>;
  return <Badge tone="danger">{days} kundan beri nofaol</Badge>;
}

/* ── Kirish ──────────────────────────────────────────────────────────────── */

function AdminLogin() {
  const login = useAdmin((s) => s.login);
  const [f, setF] = useState({ username: "", password: "" });
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const submit = async (e: FormEvent) => {
    e.preventDefault();
    setError(null);
    setLoading(true);
    try {
      await login(f.username.trim(), f.password);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Xatolik");
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="grid min-h-dvh place-items-center bg-bg p-4">
      <form onSubmit={submit} className="anim-pop w-full max-w-sm space-y-4 rounded-3xl border border-border bg-surface p-8 shadow-2xl">
        <div className="flex items-center gap-3">
          <img src="/savdo-icon.svg" width="36" height="36" alt="" />
          <div>
            <p className="font-semibold">Savdolarim · Admin</p>
            <p className="text-xs text-muted">Faqat platforma egasi uchun</p>
          </div>
        </div>
        <Input label="Login" autoComplete="username" icon={<User className="h-4 w-4" />} value={f.username} onChange={(e) => setF({ ...f, username: e.target.value })} />
        <Input label="Parol" type="password" autoComplete="current-password" icon={<KeyRound className="h-4 w-4" />} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} />
        {error && <p role="alert" className="rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{error}</p>}
        <Button type="submit" className="h-11 w-full" loading={loading} disabled={!f.username || !f.password}>Kirish</Button>
      </form>
    </div>
  );
}

/* ── Dashboard ───────────────────────────────────────────────────────────── */

function Stat({ icon: Icon, label, value, hint, tone = "text-brand" }: { icon: LucideIcon; label: string; value: ReactNode; hint?: string; tone?: string }) {
  return (
    <Card className="p-4">
      <div className="flex items-center gap-2 text-sm text-muted"><Icon className={cn("h-4 w-4", tone)} /> {label}</div>
      <p className="mt-2 text-2xl font-bold tracking-tight">{value}</p>
      {hint && <p className="mt-0.5 text-xs text-muted">{hint}</p>}
    </Card>
  );
}

function SignupChart({ data }: { data: { date: string; count: number }[] }) {
  const max = Math.max(1, ...data.map((d) => d.count));
  return (
    <div className="flex h-32 items-end gap-1">
      {data.map((d) => (
        <div key={d.date} className="group relative flex-1">
          <div className="rounded-t bg-brand/80 transition-all group-hover:bg-brand" style={{ height: `${Math.max(3, (d.count / max) * 120)}px` }} />
          <span className="pointer-events-none absolute -top-7 left-1/2 hidden -translate-x-1/2 whitespace-nowrap rounded bg-fg px-1.5 py-0.5 text-[10px] text-bg group-hover:block">
            {formatDate(d.date)}: {d.count}
          </span>
        </div>
      ))}
    </div>
  );
}

function AiPanel() {
  const qc = useQueryClient();
  const last = useQuery({ queryKey: ["admin", "ai"], queryFn: () => adminApi<AdminAi | undefined>("/ai/") });
  const run = useMutation({
    mutationFn: () => adminApi<AdminAi>("/ai/", { method: "POST" }),
    onSuccess: (d) => qc.setQueryData(["admin", "ai"], d),
  });
  const r = last.data;
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between gap-3">
        <h2 className="flex items-center gap-2 font-semibold"><Sparkles className="h-4 w-4 text-brand" /> AI: akkauntlar tahlili</h2>
        <Button size="sm" loading={run.isPending} onClick={() => run.mutate()}>
          <RefreshCw className="h-3.5 w-3.5" /> {r ? "Yangilash" : "Tahlil qilish"}
        </Button>
      </div>
      {run.error && <p className="mt-3 rounded-lg bg-danger/10 px-3 py-2 text-sm text-danger">{(run.error as Error).message}</p>}
      {!r && !run.isPending && <p className="mt-3 text-sm text-muted">Qaysi akkaunt ketib qolish xavfida, kim to'lovga tayyor va kim bilan bog'lanish kerakligini AI aytib beradi.</p>}
      {run.isPending && <Skeleton className="mt-3 h-24" />}
      {r && !run.isPending && (
        <div className="mt-3 space-y-3 text-sm">
          <p className="leading-relaxed">{r.summary}</p>
          {[
            { title: "Yaxshi", items: r.good, icon: CheckCircle2, tone: "text-success" },
            { title: "Xavflar", items: r.problems, icon: AlertTriangle, tone: "text-warning" },
            { title: "Nima qilish kerak", items: r.actions, icon: Lightbulb, tone: "text-brand" },
          ].map((s) => s.items.length > 0 && (
            <div key={s.title}>
              <p className={cn("flex items-center gap-1.5 font-medium", s.tone)}><s.icon className="h-4 w-4" /> {s.title}</p>
              <ul className="mt-1 list-disc space-y-1 pl-5 text-muted">{s.items.map((x, i) => <li key={i}>{x}</li>)}</ul>
            </div>
          ))}
          <p className="text-xs text-muted">{formatDateTime(r.created_at)}</p>
        </div>
      )}
    </Card>
  );
}

function Dashboard({ onOpen }: { onOpen: (id: number) => void }) {
  const { data: o, isLoading } = useQuery({ queryKey: ["admin", "overview"], queryFn: () => adminApi<AdminOverview>("/overview/") });
  if (isLoading || !o) return <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">{[1, 2, 3, 4].map((i) => <Skeleton key={i} className="h-28" />)}</div>;
  const bs = o.by_status;
  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Stat icon={Wallet} label="Oylik daromad (MRR)" value={money(o.mrr)} hint={`Shu oy tushgan: ${money(o.paid_this_month)}`} tone="text-success" />
        <Stat icon={Store} label="Jami akkauntlar" value={o.total} hint={`${bs.trial ?? 0} sinovda · ${bs.active ?? 0} to'langan`} />
        <Stat icon={Activity} label="Faol (7 kun)" value={o.active_7d} hint={`${o.inactive_14d} ta 14+ kun nofaol`} tone="text-success" />
        <Stat icon={AlertTriangle} label="Muddati tugagan" value={bs.expired ?? 0} hint={`${bs.blocked ?? 0} ta bloklangan`} tone="text-danger" />
      </div>
      <div className="grid gap-4 lg:grid-cols-[1.4fr_1fr]">
        <Card className="p-5">
          <h2 className="font-semibold">Yangi ro'yxatdan o'tishlar (30 kun)</h2>
          <div className="mt-4"><SignupChart data={o.signups_30d as { date: string; count: number }[]} /></div>
        </Card>
        <Card className="p-5">
          <h2 className="flex items-center gap-2 font-semibold"><Clock className="h-4 w-4 text-warning" /> 7 kunda tugaydi</h2>
          {o.expiring_7d.length === 0 && <p className="mt-3 text-sm text-muted">Hozircha yo'q</p>}
          <ul className="mt-3 divide-y divide-border">
            {(o.expiring_7d as { tenant_id: number; name: string; status: string; days_left: number }[]).map((x) => (
              <li key={x.tenant_id}>
                <button className="flex w-full items-center justify-between gap-2 py-2 text-left text-sm hover:text-brand" onClick={() => onOpen(x.tenant_id)}>
                  <span className="truncate font-medium">{x.name}</span>
                  <span className="flex shrink-0 items-center gap-2"><Badge tone={STATUS[x.status]?.tone ?? "neutral"}>{STATUS[x.status]?.label}</Badge> {x.days_left} kun</span>
                </button>
              </li>
            ))}
          </ul>
        </Card>
      </div>
      <AiPanel />
    </div>
  );
}

/* ── Akkauntlar ──────────────────────────────────────────────────────────── */

function Accounts({ onOpen }: { onOpen: (id: number) => void }) {
  const [search, setSearch] = useState("");
  const [q, setQ] = useState("");
  const [status, setStatus] = useState("");
  const [activity, setActivity] = useState("");
  useEffect(() => {
    const id = window.setTimeout(() => setQ(search), 300);
    return () => window.clearTimeout(id);
  }, [search]);
  const { data, isLoading } = useQuery({
    queryKey: ["admin", "tenants", q, status, activity],
    queryFn: () => adminApi<AdminTenant[]>("/tenants/", { query: { search: q, status, activity } }),
  });
  return (
    <div className="space-y-4">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-end">
        <div className="flex-1"><Input placeholder="Do'kon, ism yoki telefon…" icon={<Search className="h-4 w-4" />} value={search} onChange={(e) => setSearch(e.target.value)} /></div>
        <Select value={status} onChange={(e) => setStatus(e.target.value)}>
          <option value="">Barcha holatlar</option>
          {Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v.label}</option>)}
        </Select>
        <Select value={activity} onChange={(e) => setActivity(e.target.value)}>
          <option value="">Faollik: hammasi</option>
          <option value="active">Faol (7 kun ichida)</option>
          <option value="inactive">Nofaol (7+ kun)</option>
        </Select>
      </div>
      {isLoading ? <Skeleton className="h-64" /> : (
        <Table head={<><Th>Do'kon</Th><Th>Egasi</Th><Th>Holat</Th><Th>Faollik</Th><Th right>Savdo (30 kun)</Th><Th>Ochilgan</Th></>}>
          {(data ?? []).map((r) => (
            <tr key={r.id} className="cursor-pointer hover:bg-surface-2" onClick={() => onOpen(r.id)}>
              <Td><p className="font-medium">{r.name}</p><p className="text-xs text-muted">{r.users_count} xodim</p></Td>
              <Td><p>{r.owner_name}</p><p className="text-xs text-muted">{r.phone || r.owner_login}</p></Td>
              <Td><Badge tone={STATUS[r.status]?.tone ?? "neutral"}>{STATUS[r.status]?.label ?? r.status}</Badge><p className="mt-1 text-xs text-muted">{r.status === "expired" ? `${formatDate(r.ends_at)} tugagan` : `${r.days_left} kun qoldi`}</p></Td>
              <Td><ActivityBadge days={r.inactive_days} /></Td>
              <Td right><p className="font-medium">{money(r.revenue_30d)}</p><p className="text-xs text-muted">{r.sales_30d} ta chek</p></Td>
              <Td className="text-xs text-muted">{formatDate(r.created_at)}</Td>
            </tr>
          ))}
          {data?.length === 0 && <tr><Td className="py-8 text-center text-muted">Topilmadi</Td></tr>}
        </Table>
      )}
    </div>
  );
}

function AccountDrawer({ id, onClose }: { id: number | null; onClose: () => void }) {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["admin", "tenant", id],
    queryFn: () => adminApi<AdminTenantDetail>(`/tenants/${id}/`),
    enabled: id !== null,
  });
  const [ext, setExt] = useState({ months: "1", amount: "", method: "cash", note: "" });
  const [note, setNote] = useState<string | null>(null);
  const done = (d: AdminTenantDetail) => {
    qc.setQueryData(["admin", "tenant", id], d);
    void qc.invalidateQueries({ queryKey: ["admin", "tenants"] });
    void qc.invalidateQueries({ queryKey: ["admin", "overview"] });
  };
  const extend = useMutation({
    mutationFn: () => adminApi<AdminTenantDetail>(`/tenants/${id}/extend/`, {
      method: "POST",
      body: { months: Number(ext.months), amount: ext.amount ? ext.amount : null, method: ext.method, note: ext.note },
    }),
    onSuccess: (d) => (done(d), setExt({ months: "1", amount: "", method: "cash", note: "" })),
  });
  const patch = useMutation({
    mutationFn: (body: Record<string, unknown>) => adminApi<AdminTenantDetail>(`/tenants/${id}/`, { method: "PATCH", body }),
    onSuccess: (d) => (done(d), setNote(null)),
  });
  const t = data?.tenant;
  const price = Number(t?.monthly_price ?? 0) * Number(ext.months || 1);

  return (
    <Drawer open={id !== null} onClose={onClose} title={t?.name ?? "Akkaunt"}>
      {!t ? <Skeleton className="h-64" /> : (
        <div className="space-y-5 text-sm">
          <div className="flex flex-wrap items-center gap-2">
            <Badge tone={STATUS[t.status]?.tone ?? "neutral"}>{STATUS[t.status]?.label}</Badge>
            <ActivityBadge days={t.inactive_days} />
            <Badge tone="neutral">{t.source === "web" ? "Saytdan" : t.source === "legacy" ? "Eski mijoz" : "Admin"}</Badge>
          </div>
          <dl className="grid grid-cols-2 gap-3">
            <div><dt className="text-muted">Egasi</dt><dd className="font-medium">{t.owner_name}</dd></div>
            <div><dt className="text-muted">Login</dt><dd className="font-medium">{t.owner_login}</dd></div>
            <div><dt className="text-muted">Telefon</dt><dd>{t.phone || "—"}</dd></div>
            <div><dt className="text-muted">Telegram</dt><dd>{t.owner_telegram ? `@${t.owner_telegram}` : "—"}</dd></div>
            <div><dt className="text-muted">Email</dt><dd>{t.owner_email || "—"}</dd></div>
            <div><dt className="text-muted">Ochilgan</dt><dd>{formatDate(t.created_at)}</dd></div>
            <div><dt className="text-muted">Sinov tugashi</dt><dd>{formatDate(t.trial_ends_at)}</dd></div>
            <div><dt className="text-muted">To'langan muddat</dt><dd>{t.paid_until ? formatDate(t.paid_until) : "—"}</dd></div>
            <div><dt className="text-muted">Oxirgi faollik</dt><dd>{t.last_activity_at ? formatDateTime(t.last_activity_at) : "—"}</dd></div>
            <div><dt className="text-muted">Oxirgi savdo</dt><dd>{t.last_sale_at ? formatDateTime(t.last_sale_at) : "—"}</dd></div>
            <div><dt className="text-muted">Savdo (30 kun)</dt><dd>{money(t.revenue_30d)} · {t.sales_30d} chek</dd></div>
            <div><dt className="text-muted">Oylik narx</dt><dd>{money(t.monthly_price)}</dd></div>
          </dl>

          <Card className="space-y-3 p-4">
            <p className="flex items-center gap-2 font-semibold"><CalendarPlus className="h-4 w-4 text-success" /> To'lov qabul qilish</p>
            <div className="grid grid-cols-2 gap-3">
              <Select label="Muddat" value={ext.months} onChange={(e) => setExt({ ...ext, months: e.target.value })}>
                {[1, 2, 3, 6, 12].map((m) => <option key={m} value={m}>{m} oy</option>)}
              </Select>
              <Select label="Usul" value={ext.method} onChange={(e) => setExt({ ...ext, method: e.target.value })}>
                <option value="cash">Naqd</option><option value="card">Karta</option><option value="transfer">O'tkazma</option>
                <option value="click">Click</option><option value="payme">Payme</option><option value="other">Boshqa</option>
              </Select>
              <Input label="Summa (so'm)" inputMode="decimal" placeholder={String(price)} value={ext.amount} onChange={(e) => setExt({ ...ext, amount: e.target.value.replace(/[^\d.]/g, "") })} hint="Bo'sh qoldirsangiz: oylik narx × oy" />
              <Input label="Izoh" value={ext.note} onChange={(e) => setExt({ ...ext, note: e.target.value })} />
            </div>
            {extend.error && <p className="text-danger">{(extend.error as Error).message}</p>}
            <Button loading={extend.isPending} onClick={() => extend.mutate()}>+{ext.months} oy qo'shish</Button>
          </Card>

          <div className="space-y-2">
            <Textarea label="Izoh (faqat siz ko'rasiz)" rows={3} value={note ?? t.admin_note} onChange={(e) => setNote(e.target.value)} />
            <div className="flex flex-wrap gap-2">
              <Button size="sm" variant="secondary" disabled={note === null} loading={patch.isPending} onClick={() => patch.mutate({ admin_note: note ?? "" })}>Izohni saqlash</Button>
              <Button size="sm" variant={t.is_active ? "danger" : "secondary"} loading={patch.isPending}
                      onClick={() => window.confirm(t.is_active ? `${t.name} bloklansinmi? Xodimlari kira olmaydi.` : "Blokdan chiqarilsinmi?") && patch.mutate({ is_active: !t.is_active })}>
                <Ban className="h-3.5 w-3.5" /> {t.is_active ? "Bloklash" : "Blokdan chiqarish"}
              </Button>
            </div>
          </div>

          <div>
            <p className="font-semibold">To'lovlar tarixi</p>
            {data.payments.length === 0 ? <p className="mt-1 text-muted">Hali to'lov yo'q</p> : (
              <ul className="mt-2 divide-y divide-border">
                {data.payments.map((p) => (
                  <li key={p.id} className="flex items-center justify-between gap-2 py-2">
                    <span>{formatDate(p.created_at)} · {p.months} oy · {p.method}{p.note ? ` · ${p.note}` : ""}</span>
                    <span className="font-medium">{money(p.amount)}</span>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
      )}
    </Drawer>
  );
}

/* ── Qobiq ───────────────────────────────────────────────────────────────── */

const NAV = [
  { to: "/admin", label: "Dashboard", icon: LayoutDashboard },
  { to: "/admin/accounts", label: "Akkauntlar", icon: Users },
];

function Shell() {
  const { me, logout } = useAdmin();
  const { theme, cycle } = useTheme();
  const [open, setOpen] = useState<number | null>(null);
  const navigate = useNavigate();
  const nav = useMemo(() => NAV, []);
  return (
    <div className="min-h-dvh bg-bg">
      <header className="sticky top-0 z-30 border-b border-border bg-surface/80 backdrop-blur">
        <div className="mx-auto flex h-14 max-w-7xl items-center gap-4 px-4">
          <button className="flex items-center gap-2" onClick={() => navigate("/admin")}>
            <img src="/savdo-icon.svg" width="28" height="28" alt="" />
            <span className="font-semibold">Savdolarim <span className="text-muted">· Admin</span></span>
          </button>
          <nav className="flex gap-1">
            {nav.map(({ to, label, icon: Icon }) => (
              <NavLink key={to} to={to} end className={({ isActive }) => cn("flex h-9 items-center gap-2 rounded-lg px-3 text-sm font-medium", isActive ? "bg-brand-soft text-brand" : "text-muted hover:bg-surface-2 hover:text-fg")}>
                <Icon className="h-4 w-4" /> <span className="hidden sm:inline">{label}</span>
              </NavLink>
            ))}
          </nav>
          <div className="flex-1" />
          <button onClick={cycle} className="rounded-lg p-2 text-muted hover:bg-surface-2" aria-label="Mavzu">{theme === "dark" ? <Sun className="h-4 w-4" /> : <Moon className="h-4 w-4" />}</button>
          <span className="hidden text-sm text-muted sm:inline">{me?.name}</span>
          <Button variant="ghost" size="icon" onClick={() => void logout()} aria-label="Chiqish"><LogOut className="h-4 w-4" /></Button>
        </div>
      </header>
      <main className="mx-auto max-w-7xl p-4 md:p-6">
        <Routes>
          <Route index element={<Dashboard onOpen={setOpen} />} />
          <Route path="accounts" element={<Accounts onOpen={setOpen} />} />
          <Route path="*" element={<Navigate to="/admin" replace />} />
        </Routes>
      </main>
      <AccountDrawer id={open} onClose={() => setOpen(null)} />
    </div>
  );
}

export function AdminApp() {
  const { status, boot } = useAdmin();
  useEffect(() => {
    void boot();
  }, [boot]);
  if (status === "loading") return <div className="grid min-h-dvh place-items-center"><div className="h-8 w-8 animate-spin rounded-full border-2 border-brand border-t-transparent" /></div>;
  return status === "in" ? <Shell /> : <AdminLogin />;
}
