"""AI tahlil va admin paneli uchun raqamlar. AI'ga faqat yig'ma raqamlar va mahsulot nomlari
beriladi — mijozlarning ismi, telefoni va boshqa shaxsiy ma'lumotlari yuborilmaydi."""

from datetime import timedelta
from decimal import Decimal

from django.db.models import (
    Count,
    DecimalField,
    ExpressionWrapper,
    F,
    Max,
    OuterRef,
    Q,
    Subquery,
    Sum,
)
from django.db.models.functions import ExtractIsoWeekDay
from django.utils import timezone

ZERO = Decimal("0")


def _num(v) -> float:
    return float(v or 0)


def tenant_metrics(tenant, today=None) -> dict:
    from apps.finance.models import Expense
    from apps.inventory.models import StockBalance
    from apps.sales.models import Receivable, Sale, SaleLine

    today = today or timezone.localdate()
    cur_start = today - timedelta(days=29)
    prev_start = cur_start - timedelta(days=30)
    prev_end = cur_start - timedelta(days=1)

    def period(start, end):
        qs = Sale.objects.filter(tenant=tenant, status=Sale.POSTED, date__gte=start, date__lte=end)
        agg = qs.aggregate(n=Count("id"), total=Sum("total"), cost=Sum("cost_total"),
                           discount=Sum("discount_total"))  # fmt: skip
        n = agg["n"] or 0
        return {
            "sales_count": n,
            "revenue": _num(agg["total"]),
            "gross_profit": _num((agg["total"] or ZERO) - (agg["cost"] or ZERO)),
            "discounts": _num(agg["discount"]),
            "avg_check": _num((agg["total"] or ZERO) / n) if n else 0,
        }

    cur_sales = Sale.objects.filter(tenant=tenant, status=Sale.POSTED, date__gte=cur_start,
                                    date__lte=today)  # fmt: skip
    lines = SaleLine.objects.filter(sale__in=cur_sales)
    top = list(
        lines.values(name=F("product__name"))
        .annotate(qty=Sum("base_qty"), revenue=Sum("total"),
                  profit=Sum(F("total") - F("cost_total")))
        .order_by("-revenue")[:10]
    )  # fmt: skip

    sold_ids = lines.values("product_id")
    value = ExpressionWrapper(F("qty") * F("avg_cost"), output_field=DecimalField(max_digits=20,
                                                                                    decimal_places=2))  # fmt: skip
    slow = list(
        StockBalance.objects.filter(tenant=tenant, qty__gt=0, product__is_archived=False)
        .exclude(product_id__in=sold_ids)
        .values(name=F("product__name"))
        .annotate(total_qty=Sum("qty"), stock_value=Sum(value))
        .order_by("-stock_value")[:10]
    )  # fmt: skip
    low = list(
        StockBalance.objects.filter(tenant=tenant, qty__lte=F("product__min_stock"),
                                    product__is_archived=False, product__min_stock__gt=0)
        .values(name=F("product__name"))
        .annotate(total_qty=Sum("qty"), min_stock=Max("product__min_stock"))[:10]
    )  # fmt: skip
    stock_total = StockBalance.objects.filter(tenant=tenant, qty__gt=0).aggregate(s=Sum(value))["s"]

    open_r = Receivable.objects.filter(tenant=tenant, status=Receivable.OPEN)
    left = F("amount") - F("paid")
    debt = open_r.aggregate(s=Sum(left), n=Count("customer", distinct=True))
    overdue = open_r.filter(due_date__lt=today).aggregate(s=Sum(left), n=Count("id"))

    expenses = list(
        Expense.objects.filter(tenant=tenant, date__gte=cur_start, date__lte=today)
        .values(category_name=F("category__name"))
        .annotate(total=Sum("amount"))
        .order_by("-total")[:8]
    )  # fmt: skip
    weekdays = {
        r["wd"]: _num(r["s"])
        for r in cur_sales.annotate(wd=ExtractIsoWeekDay("date"))
        .values("wd")
        .annotate(s=Sum("total"))
    }
    names = ["Dushanba", "Seshanba", "Chorshanba", "Payshanba", "Juma", "Shanba", "Yakshanba"]

    return {
        "period": f"{cur_start.isoformat()} — {today.isoformat()} (30 kun)",
        "currency": "so'm",
        "last_30_days": period(cur_start, today),
        "previous_30_days": period(prev_start, prev_end),
        "top_products": [
            {
                "name": t["name"],
                "qty": _num(t["qty"]),
                "revenue": _num(t["revenue"]),
                "profit": _num(t["profit"]),
            }
            for t in top
        ],  # fmt: skip
        "not_sold_30_days_with_stock": [
            {"name": s["name"], "qty": _num(s["total_qty"]), "stock_value": _num(s["stock_value"])}
            for s in slow
        ],  # fmt: skip
        "low_stock": [
            {"name": x["name"], "qty": _num(x["total_qty"]), "min": _num(x["min_stock"])}
            for x in low
        ],  # fmt: skip
        "stock_value_total": _num(stock_total),
        "receivables": {
            "open_total": _num(debt["s"]),
            "debtors": debt["n"] or 0,
            "overdue_total": _num(overdue["s"]),
            "overdue_count": overdue["n"] or 0,
        },
        "expenses_by_category": [
            {"category": e["category_name"], "total": _num(e["total"])} for e in expenses
        ],
        "revenue_by_weekday": {names[k - 1]: v for k, v in sorted(weekdays.items())},
    }


def tenants_queryset():
    """Admin ro'yxati: har bir do'kon uchun faollik va savdo ko'rsatkichlari."""
    from apps.sales.models import Sale
    from apps.tenancy.models import Tenant

    since = timezone.localdate() - timedelta(days=29)
    last_sale = (
        Sale.objects.filter(tenant=OuterRef("pk"), status=Sale.POSTED)
        .order_by("-created_at")
        .values("created_at")[:1]
    )
    sales_30 = (
        Sale.objects.filter(tenant=OuterRef("pk"), status=Sale.POSTED, date__gte=since)
        .values("tenant")
        .annotate(s=Sum("total"), n=Count("id"))
    )
    return Tenant.objects.select_related("subscription").annotate(
        last_sale_at=Subquery(last_sale),
        revenue_30d=Subquery(sales_30.values("s")[:1]),
        sales_30d=Subquery(sales_30.values("n")[:1]),
        users_count=Count("users", filter=Q(users__is_active=True), distinct=True),
        last_login_at=Max("users__last_login"),
    )


def last_activity(t):
    values = [v for v in (getattr(t, "last_sale_at", None), getattr(t, "last_login_at", None),
                          getattr(getattr(t, "subscription", None), "last_seen_at", None)) if v]  # fmt: skip
    return max(values) if values else None


def inactive_days(t) -> int | None:
    last = last_activity(t)
    if last is None:
        return None
    return (timezone.now() - last).days


def admin_overview() -> dict:
    from .models import Subscription, SubscriptionPayment

    now = timezone.now()
    subs = list(Subscription.objects.select_related("tenant"))
    counts = {k: 0 for k in Subscription.STATUS_LABELS}
    mrr = ZERO
    for s in subs:
        counts[s.status] += 1
        if s.status == Subscription.ACTIVE:
            mrr += s.monthly_price
    tenants = list(tenants_queryset())
    active_7 = sum(1 for t in tenants if (d := inactive_days(t)) is not None and d < 7)
    inactive_14 = sum(1 for t in tenants if (d := inactive_days(t)) is None or d >= 14)

    start = timezone.localdate() - timedelta(days=29)
    by_day = {}
    for s in subs:
        d = timezone.localtime(s.created_at).date()
        if d >= start:
            by_day[d] = by_day.get(d, 0) + 1
    signups = [{"date": (start + timedelta(days=i)).isoformat(),
                "count": by_day.get(start + timedelta(days=i), 0)} for i in range(30)]  # fmt: skip
    month_start = timezone.localdate().replace(day=1)
    paid_this_month = SubscriptionPayment.objects.filter(
        created_at__date__gte=month_start
    ).aggregate(s=Sum("amount"))["s"]
    expiring = sorted(
        (s for s in subs if s.status in (Subscription.TRIAL, Subscription.ACTIVE)
         and s.ends_at <= now + timedelta(days=7)),
        key=lambda s: s.ends_at,
    )  # fmt: skip
    return {
        "total": len(subs),
        "by_status": counts,
        "mrr": mrr,
        "paid_this_month": paid_this_month or ZERO,
        "active_7d": active_7,
        "inactive_14d": inactive_14,
        "signups_30d": signups,
        "expiring_7d": [
            {
                "tenant_id": s.tenant_id,
                "name": s.tenant.name,
                "status": s.status,
                "ends_at": s.ends_at,
                "days_left": s.days_left,
            }
            for s in expiring
        ],  # fmt: skip
    }


def admin_ai_metrics() -> list[dict]:
    """Admin AI tahlili uchun har bir do'kon bo'yicha qisqa ko'rsatkichlar (shaxsiy ma'lumotlarsiz)."""
    rows = []
    for t in tenants_queryset():
        sub = getattr(t, "subscription", None)
        rows.append({
            "id": t.pk,
            "shop": t.name,
            "status": sub.status if sub else "unknown",
            "days_left": sub.days_left if sub else None,
            "created": timezone.localtime(t.created_at).date().isoformat(),
            "inactive_days": inactive_days(t),
            "sales_30d": t.sales_30d or 0,
            "revenue_30d": _num(t.revenue_30d),
            "users": t.users_count,
        })  # fmt: skip
    return rows
