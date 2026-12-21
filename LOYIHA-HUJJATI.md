# Savdo CRM 2.0 — to'liq texnik hujjat

> **Maqsad:** bu bitta fayl loyihani to'liq tushuntiradi. Uni istalgan AI yoki dasturchiga
> berib, kodni ko'rmasdan ham loyiha nima qilishini, qanday qurilganini, qayerda
> ishlayotganini va qanday davom ettirishni tushunish mumkin.
>
> **Holat:** ishlab turibdi — <https://savdolarim.uz>
> **Hujjat sanasi:** 2026-12-16 · **Versiya:** 2.0 · **Oxirgi commit:** `d40161a`
> **Repozitoriy:** `github.com/Abukuii/crm-project` (private)

---

## 1. Loyiha nima

**Savdo** — do'konlar uchun savdo, ombor, nasiya (qarz) va moliya boshqaruv tizimi.
Ko'p mijozli (multi-tenant) SaaS: bitta server bir nechta do'konga xizmat qiladi, ularning
ma'lumotlari bir-biridan to'liq ajratilgan.

Tizim **qurilish mollari** savdosiga moslashtirilgan, chunki u yerda:

- birliklar murakkab — 1 pachka = 10 dona, 1 qop = 25 kg, metr/kvadrat metr;
- narxlar ham so'mda, ham dollarda yuritiladi (kurs har kuni o'zgaradi);
- nasiya (qarzga berish) savdoning katta qismini tashkil qiladi;
- ustalar/pudratchilar uchun alohida narx turlari bo'ladi.

### Tarix

| Versiya | Nima edi |
|---|---|
| **1.0** (`savdo_sayt/`) | Eski tizim. Faqat **ma'lumot ko'chirish uchun** saqlanmoqda, ishlatilmaydi. |
| **2.0** (`backend/` + `frontend/`) | 0 dan qayta yozilgan hozirgi tizim. `TZ.md` — to'liq texnik topshiriq. |

Nomi 1.0 da "Qurilish Mollari" edi, 2.0 da **"Savdo"** ga o'zgartirildi.

---

## 2. Texnologiyalar

### Backend

| Narsa | Versiya / tanlov | Nega |
|---|---|---|
| Til | Python 3.12 | |
| Framework | Django 5.2 | ORM, migratsiyalar, admin |
| API | Django REST Framework | |
| API hujjati | drf-spectacular (OpenAPI 3) | `backend/openapi.yml` — frontend tiplari shundan generatsiya qilinadi |
| Autentifikatsiya | SimpleJWT (access + refresh) | |
| Parol hash | Argon2 | |
| Baza | PostgreSQL 16 | |
| Kesh / navbat | Redis 7 | |
| Fon vazifalari | Celery + Celery Beat (`django-celery-beat`) | kurs olish, Telegram, push |
| Statik fayllar | WhiteNoise | Django admin statikasi |
| Server | Gunicorn (3 worker) | |
| Lint / format | Ruff | CI'da `ruff check` + `ruff format --check` |
| Testlar | pytest + pytest-django | 13 ta test fayli, **169 ta test** |

### Frontend

| Narsa | Versiya |
|---|---|
| React | 19 |
| TypeScript | 5.9 |
| Build | Vite 8 |
| Stil | Tailwind CSS 4 (`@tailwindcss/vite`) |
| Server holati | TanStack Query 5 |
| Lokal holat | Zustand 5 |
| Marshrutlar | react-router-dom 7 |
| Ikonkalar | lucide-react |
| PWA | vite-plugin-pwa 2 (`injectManifest`) + Workbox 7 |
| Testlar | Vitest |

### Infratuzilma

Docker + Docker Compose · Caddy 2 (HTTPS, reverse proxy) · GitHub Actions (CI/CD) ·
AWS EC2 (Ubuntu 24.04) · systemd taymerlar (avtomatik yangilanish va zaxira).

---

## 3. Papkalar tuzilmasi

```
crm-project/
├── TZ.md                     ← to'liq texnik topshiriq (eng batafsil manba)
├── README.md                 ← qisqa ishga tushirish qo'llanmasi
├── LOYIHA-HUJJATI.md         ← shu fayl
├── .github/workflows/ci.yml  ← CI/CD: testlar + production'ga chiqarish
│
├── backend/
│   ├── config/
│   │   ├── settings/{base,dev,prod,test}.py
│   │   ├── urls.py           ← barcha API marshrutlari shu yerda yig'iladi
│   │   ├── celery.py, wsgi.py, asgi.py
│   ├── apps/                 ← 13 ta modul (quyida)
│   ├── openapi.yml           ← generatsiya qilinadigan API sxemasi
│   ├── requirements/{base,dev}.txt
│   ├── Dockerfile
│   └── manage.py
│
├── frontend/
│   ├── src/
│   │   ├── main.tsx          ← marshrutlar va ruxsat tekshiruvi
│   │   ├── pages/            ← 15 ta ekran
│   │   ├── components/       ← AppLayout, ui.tsx, ProductPicker, ShiftPanel, Pwa...
│   │   ├── api/{schema.d.ts,types.ts}  ← schema.d.ts GENERATSIYA QILINADI, qo'lda tahrirlanmaydi
│   │   ├── lib/{api,queries,format,push,cn}.ts
│   │   ├── stores/{auth,theme,toast}.ts
│   │   ├── i18n/{index,ru,en}.ts
│   │   └── sw.ts             ← service worker (PWA + push)
│   ├── Caddyfile             ← HTTPS, SPA, /api → backend
│   ├── Dockerfile            ← build → Caddy
│   └── vite.config.ts        ← PWA manifest shu yerda
│
├── infra/
│   ├── docker-compose.yml       ← PRODUCTION
│   ├── docker-compose.dev.yml   ← lokal: faqat Postgres + Redis
│   ├── .env.example
│   ├── README.md                ← AWS'ga joylash qo'llanmasi
│   └── deploy/
│       ├── setup-server.sh      ← serverni bir buyruqda tayyorlash
│       ├── auto-update.sh       ← GitHub'dan avtomatik tortish
│       ├── backup.sh, restore.sh
│       ├── import-legacy.sh     ← eski bazadan ko'chirish
│       ├── common.sh
│       └── systemd/*.timer, *.service
│
└── savdo_sayt/               ← ESKI 1.0 (tegilmaydi, faqat ma'lumot ko'chirish uchun)
```

---

## 4. Backend modullari (`backend/apps/`)

Modullar bog'liqlik tartibida ro'yxatlangan — yuqoridagisi pastdagisini bilmaydi.

| Modul | Vazifasi |
|---|---|
| `core` | Asosiy sinflar: `TenantModel`, `TimeStampedModel`, `ImmutableModelMixin`, `Counter` (hujjat raqamlari), `AuditLog`, pul uchun `money.py`, xatoliklar, paginatsiya, `/api/health/` |
| `tenancy` | `Tenant` (do'kon), `Branch` (filial), yangi do'kon ochish (`provision_tenant`) |
| `accounts` | `User`, `Role`, ruxsatlar reyestri (`perms.py`), login / PIN-login / refresh / logout |
| `catalog` | `Unit`, `Category`, `Brand`, `PriceType`, `Product`, `ProductUnit`, `Barcode`, `Price`, `PriceHistory` |
| `currency` | `ExchangeRate` — Markaziy bank (cbu.uz) kursi yoki qo'lda kiritilgan kurs |
| `inventory` | `Warehouse`, `StockMove` (o'zgarmas jurnal), `StockBalance` (joriy qoldiq + o'rtacha tannarx) |
| `purchasing` | `Supplier`, `Purchase` + `PurchaseLine` (kirim hujjati), `SupplierPayment`, akt sverka |
| `sales` | `Customer`, `Sale` + `SaleLine` + `SalePayment`, `Receivable` (nasiya), `CustomerPayment` + `PaymentAllocation`, `Shift` (smena), `CashMovement`, `SaleReturn` + `SaleReturnLine` |
| `finance` | `ExpenseCategory`, `Expense` |
| `reminders` | `Reminder` — eslatmalar |
| `notifications` | `PushSubscription` (Web Push), Telegram xabarlari, Celery vazifalari |
| `reports` | Dashboard hisoboti (davr bo'yicha savdo, foyda, TOP mahsulot, qarzlar) |
| `dataio` | Excel import/eksport (mahsulot, savdo, umumiy statistika), eski bazadan ko'chirish |

---

## 5. Ma'lumotlar bazasi

### 5.1. Asosiy jadvallar va bog'lanishlar

```
Tenant (do'kon)
 ├── Branch (filial) ──── Warehouse (ombor)
 ├── User ──M2M── Role (ruxsatlar JSON massivi)
 │     └──M2M── Branch (xodim qaysi filiallarda ishlaydi)
 ├── Catalog
 │     Category (daraxt, parent) ─┐
 │     Brand ──────────────────────┤
 │     Unit (dona, kg, metr; allow_fraction) ─┐
 │                                            ├── Product
 │     PriceType (chakana, optom, usta) ──────┤     ├── ProductUnit (1 pachka = 10 dona)
 │                                            │     ├── Barcode (shtrix / QR, birlikka ham bog'lanadi)
 │                                            │     ├── Price (narx turi bo'yicha)
 │                                            └─────┴── PriceHistory (kim, qachon o'zgartirdi)
 ├── Inventory
 │     StockMove  (O'ZGARMAS jurnal: +/- miqdor, tannarx, doc_type, doc_id)
 │     StockBalance (warehouse + product → qty, avg_cost)
 ├── Purchasing
 │     Supplier ── Purchase (draft→posted→cancelled) ── PurchaseLine
 │              └─ SupplierPayment
 ├── Sales
 │     Customer ── Sale (posted / cancelled) ── SaleLine
 │              │                            └─ SalePayment (naqd/karta/o'tkazma/nasiya)
 │              ├─ Receivable (nasiya qarz, OneToOne Sale)
 │              └─ CustomerPayment ── PaymentAllocation ── Receivable
 │     Shift (smena: X/Z hisobot) ── CashMovement
 │     Sale ── SaleReturn ── SaleReturnLine ── SaleLine
 ├── Finance: ExpenseCategory ── Expense
 ├── Reminder
 ├── ExchangeRate (USD/EUR/RUB; manba: cbu | manual)
 ├── PushSubscription (brauzer obunasi)
 ├── Counter (hujjat raqamlari: savdo #1, #2, ...)
 └── AuditLog (kim nima qildi: before/after JSON, IP)
```

### 5.2. Muhim modellar — maydonlari

**`Product`** — `sku` (artikul), `name`, `category`, `brand`, `base_unit`,
`price_currency` (UZS/USD), `mxik_code` (soliq IKPU), `min_stock`, `is_archived`,
`search_text` (kirill+lotin qidiruv uchun oldindan hisoblangan matn).

**`StockMove`** (o'zgarmas) — `warehouse`, `product`, `qty` (+ kirim / − chiqim),
`cost` (shu harakat tannarxi), `doc_type` (`sale`, `purchase`, `return`, `writeoff`...),
`doc_id`, `created_by`. **Hech qachon o'chirilmaydi va tahrirlanmaydi.**

**`Sale`** — `number`, `client_uuid` (takroriy yuborishdan himoya), `date`, `status`,
`warehouse`, `cashier`, `customer`, `price_type`, summalar, `shift`, bekor qilish maydonlari.

**`Shift`** — `number`, `warehouse`, `cashier`, `status` (open/closed), `opened_at`,
`closed_at`, boshlang'ich/yakuniy naqd, `report` (Z-hisobot JSON).

**`SaleReturn`** — `sale`, `shift`, `refund_method`, `reason`, `status`;
bekor qilish uchun `cancelled_at`, `cancelled_by`, `cancel_reason`, `cancel_shift`.

### 5.3. Buzilmas qoidalar (arxitektura invariantlari)

Bular loyihaning asosi. **Kodni davom ettirganda bularni buzmaslik kerak:**

1. **Tenant izolyatsiyasi** — har bir view `TenantScopedMixin` dan meros oladi,
   har bir tashqi kalit maydon serializatorda `TenantRelatedField` orqali beriladi.
   Shunda boshqa do'konning ma'lumotiga murojaat qilib bo'lmaydi.
2. **Qoldiq faqat hujjat orqali o'zgaradi** — `StockBalance` ga to'g'ridan-to'g'ri yozish
   taqiqlangan. Faqat `inventory.services.post_moves(...)` orqali, va har bir harakat
   albatta biror hujjatga tegishli (`doc_type` + `doc_id`).
3. **Pul faqat `Decimal`** — `float` ishlatilmaydi (`apps/core/money.py`).
4. **O'chirish yo'q** — mahsulot, mijoz, xodim arxivlanadi yoki nofaol qilinadi.
   Hujjatlar bekor qilinadi (storno), o'chirilmaydi.
5. **Hujjat hayot sikli** — `draft` → `posted` → `cancelled`. Faqat `posted` hujjat
   qoldiqqa ta'sir qiladi; `cancelled` qilinganda teskari harakatlar yoziladi.
6. **Audit** — muhim amallar `apps.core.audit.record` orqali `AuditLog` ga tushadi.
7. **O'rtacha tannarx** — kirim bo'lganda o'rtacha og'irlikli tannarx qayta hisoblanadi;
   chiqimda shu tannarx ishlatiladi (foyda shundan hisoblanadi).

---

## 6. Ruxsatlar va rollar

Ruxsat — oddiy matnli kod. Rol — shu kodlar to'plami (`permissions` JSON massivi).
`"*"` — hamma narsa (egasi).

### 6.1. Ruxsat kodlari (`backend/apps/accounts/perms.py`)

| Kod | Ma'nosi |
|---|---|
| `catalog.view` | Katalogni ko'rish |
| `catalog.manage` | Mahsulot, kategoriya, birliklarni boshqarish |
| `price.edit` | Narx va valyuta kursini o'zgartirish |
| `cost.view` | Tannarx va foydani ko'rish |
| `inventory.view` | Qoldiqlarni ko'rish |
| `inventory.manage` | Kirim, ko'chirish, hisobdan chiqarish |
| `inventory.audit` | Inventarizatsiyani tasdiqlash |
| `sales.create` | Sotish (kassa) |
| `sales.refund` | Qaytarish |
| `sales.discount_over_limit` | Limitdan ortiq chegirma |
| `customers.view` / `customers.manage` | Mijozlar |
| `debts.collect` | Nasiya to'lovlarini qabul qilish |
| `expenses.manage` | Xarajatlar |
| `reminders.manage` | Eslatmalar |
| `finance.view` / `finance.manage` | Moliya |
| `reports.view` | Hisobotlar |
| `users.manage` | Xodimlar va rollar |
| `settings.manage` | Sozlamalar |
| `audit.view` | Audit jurnali |

### 6.2. Standart rollar

Yangi do'kon ochilganda avtomatik yaratiladi (`is_system=True`, o'chirib bo'lmaydi).
Kodda o'zgartirilsa, ilova ishga tushganda bazadagisi moslanadi (`accounts/apps.py`).

| Rol | Ruxsatlar | Maks. chegirma |
|---|---|---|
| **Egasi** | `*` | 100% |
| **Menejer** | katalog, narx, ombor, kassa, qaytarish, mijozlar, qarz, xarajat, hisobot | 15% |
| **Kassir** | katalog ko'rish, qoldiq ko'rish, sotish, mijozlar, qarz yig'ish | 5% |
| **Omborchi** | katalog ko'rish, qoldiq ko'rish va boshqarish | 0% |
| **Buxgalter** | katalog, tannarx, qoldiq, mijozlar, moliya, xarajat, hisobot | 0% |

### 6.3. Qanday tekshiriladi

- **Backend:** har bir view'da `read_perm`, `write_perm`, `action_perms` ko'rsatiladi.
  **Ko'rsatilmagan yozish amali — rad etiladi** (xavfsiz standart).
- **Frontend:** `main.tsx` dagi `<Perm perm="...">` komponenti marshrutni yopadi;
  ichkarida esa `can("...")` tugmalarni yashiradi.
- Filial cheklovi: `user.can_access_branch(...)` — xodim faqat o'z filialida ishlaydi.
- Hisobot ruxsati bo'lmagan xodim faqat **o'z** savdolarini ko'radi (`sales_for_user`).

---

## 7. Autentifikatsiya (kirish) — ketma-ketlik

Ikki xil kirish bor: **parol** (to'liq) va **PIN** (kassada tez almashish uchun).

```
┌─ Oddiy kirish ──────────────────────────────────────────────────────────┐
│ 1. Brauzer: POST /api/v1/auth/login/  {username, password}              │
│ 2. Server: access token (JSON javobida) + refresh token (httpOnly cookie)│
│    cookie: name=crm_refresh, path=/api/v1/auth/, secure, samesite=Lax   │
│ 3. Frontend access token'ni FAQAT XOTIRADA saqlaydi (localStorage'da    │
│    emas — XSS orqali o'g'irlab bo'lmaydi)                               │
│ 4. Har bir so'rov: Authorization: Bearer <access>                       │
│ 5. Access 15 daqiqada tugaydi → 401 → frontend avtomatik                │
│    POST /api/v1/auth/refresh/ (cookie o'zi ketadi) → yangi access →      │
│    so'rov qaytariladi. Bir vaqtda kelgan 401'lar bitta refresh'ga       │
│    birlashtiriladi (lib/api.ts)                                         │
│ 6. Refresh rotatsiya qilinadi, eskisi blacklist'ga tushadi, lekin       │
│    JWT_ROTATION_GRACE_SECONDS=60 soniya ishlaydi (bir nechta vkladka)   │
│ 7. POST /api/v1/auth/logout/ → cookie o'chadi, token blacklist'ga       │
└─────────────────────────────────────────────────────────────────────────┘

┌─ PIN bilan kirish (kassa) ───────────────────────────────────────────────┐
│ GET  /api/v1/auth/pin-users/  → shu qurilmada ishlaydigan xodimlar      │
│ POST /api/v1/auth/pin-login/  {user_id, pin} → xuddi shunday tokenlar   │
└─────────────────────────────────────────────────────────────────────────┘
```

Himoya: login urinishlari **5/min**, PIN **10/min** (throttling).
Parollar **Argon2** bilan hashlanadi, minimal uzunlik 8.

---

## 8. API — barcha endpointlar

Bazaviy manzil: `/api/v1/`. Hujjati: `/api/docs/` (Swagger, kirgandan keyin ko'rinadi),
sxemasi: `/api/schema/`, sog'liq: `/api/health/`, Django admin: `/django-admin/`, platforma paneli (SPA): `/admin`.

| Prefiks | Endpointlar |
|---|---|
| `auth/` | `login/`, `refresh/`, `logout/`, `me/`, `pin-login/`, `pin-users/` |
| `accounts/` | `users/`, `roles/`, `permissions/`; `users/{id}/set-password/`, `users/{id}/set-pin/` |
| `tenancy/` | `current/`, `branches/` |
| `catalog/` | `units/`, `categories/`, `brands/`, `price-types/`, `products/`; `products/by-barcode/`, `products/{id}/price-history/` |
| `currency/` | `rates/`, `rates/current/` |
| `inventory/` | `warehouses/`, `balances/`, `moves/` |
| `purchasing/` | `suppliers/`, `purchases/`; `purchases/{id}/lines/`, `purchases/{id}/post/`, `purchases/{id}/cancel/`, yetkazib beruvchi to'lovi va akt sverka |
| `sales/` | `customers/`, `sales/`, `shifts/` |
| `sales/sales/` qo'shimcha amallari | `pos-catalog/` (kassa katalogi), `{id}/returns/` (qaytarish), `{id}/returns/{return_id}/cancel/` (qaytarishni bekor qilish), `{id}/cancel/`, `{id}/receipt/` (chek) |
| `sales/shifts/` | `current/`, `open/`, `{id}/close/`, `{id}/report/` (X/Z hisobot), `{id}/cash/` (naqd kirim/chiqim) |
| `finance/` | `expense-categories/`, `expenses/`, `expenses/summary/` |
| `notes/` | `reminders/` |
| `reports/` | `dashboard/` |
| `dataio/` | `products/template/`, `products/import/`, `products/export/`, `sales/export/`, `stats/export/` |
| `notifications/` | `push/config/`, `push/subscribe/`, `push/unsubscribe/`, `push/test/` |

**Xatolik formati** (barcha endpointlar uchun bir xil):

```json
{ "error": { "code": "price_missing", "message": "...", "details": { "product_id": 12 } } }
```

---

## 9. Asosiy jarayonlar — ketma-ketliklar

### 9.1. Sotish (kassa)

```
1. Kassir kassani ochadi → GET  sales/shifts/current/
   (agar sozlamada require_shift=true bo'lsa, smenasiz sotib bo'lmaydi)
2. Mahsulot qidiradi (nomi / artikul / shtrix-kod) yoki QR/shtrixni skanerlaydi
   → GET catalog/products/by-barcode/?code=... → topilsa SAVATGA AVTOMATIK qo'shiladi
3. Savatda: birlik tanlanadi (dona/pachka/qop), miqdor, kerak bo'lsa kelishilgan narx
   (chegirma rolning max_discount_percent limitidan oshsa — rad etiladi yoki
    sales.discount_over_limit ruxsati talab qilinadi)
4. To'lov: naqd / karta / o'tkazma / nasiya (bir nechta usulni aralashtirish mumkin)
5. POST sales/sales/  {client_uuid, warehouse, items[], payments[], customer, due_date}
6. Server (create_sale, bitta tranzaksiyada):
   a) client_uuid tekshiriladi — takroriy yuborilgan bo'lsa avvalgi savdo qaytariladi
   b) filial ruxsati, arxivlangan mahsulot/mijoz, bo'sh savat tekshiruvi
   c) narx turi aniqlanadi (mijozniki → standart), dollar narxlar kursda so'mga o'giriladi
   d) har bir qator: birlik koeffitsienti (factor), base_qty, kasr ruxsati,
      ro'yxat narxi, chegirma hisoblanadi
   e) post_moves(...) → StockMove (−) yoziladi, StockBalance yangilanadi,
      tannarx qatorlarga yoziladi (foyda shu yerda belgilanadi)
   f) nasiya bo'lsa → Receivable yaratiladi (due_date = bugun + mijozning payment_days)
   g) Counter orqali savdo raqami beriladi, AuditLog yoziladi
   h) Fon vazifasi: Telegram xabari + push bildirishnoma, kam qolgan tovar ogohlantirishi
7. Chek: GET sales/sales/{id}/receipt/ → chop etish
```

### 9.2. Kirim (mahsulot keltirish)

```
1. POST purchasing/purchases/            → draft hujjat
2. POST purchasing/purchases/{id}/lines/ → qatorlar (mahsulot, birlik, miqdor, narx)
   Qo'shimcha xarajat (yetkazib berish) summa ulushi bo'yicha qatorlarga taqsimlanadi
   → har bir qatorning haqiqiy tannarxi chiqadi
3. POST purchasing/purchases/{id}/post/  → posted:
   StockMove (+) yoziladi, o'rtacha og'irlikli tannarx qayta hisoblanadi,
   yetkazib beruvchiga qarz yoziladi
4. Xato bo'lsa: POST .../cancel/ → tovar AYNAN kirim tannarxi bilan chiqariladi
```

### 9.3. Mahsulot qo'shish va boshlang'ich qoldiq

Mahsulot qo'shish formasida "Hozirgi qoldiq" maydoni bor. U to'ldirilsa, tizim
qoldiqni to'g'ridan-to'g'ri yozmaydi — **"Boshlang'ich qoldiq" turidagi kirim
hujjatini** yaratib, uni darhol `posted` qiladi
(`catalog/services.py → store_opening_stock` → `purchasing.save_draft` + `post_purchase`).
Shunda tannarx hisobi va ombor tarixi buzilmaydi.

Talablar: `inventory.manage` ruxsati, qoldiq bilan birga tannarx ham kiritilishi,
butun birliklar uchun kasr miqdor rad etilishi, ombor ko'rsatilmasa — birinchi faol ombor.
Mavjud mahsulotning qoldig'ini bu yerda o'zgartirib bo'lmaydi (faqat kirim hujjati orqali).

### 9.4. Nasiya (qarz) va to'lov

```
Nasiyaga sotish → Receivable (ochiq qarz, due_date bilan)
Mijoz pul olib keldi → POST sales/customers/{id}/payments/
  → CustomerPayment yaratiladi
  → PaymentAllocation orqali ochiq qarzlarga FIFO (eng eskisidan) taqsimlanadi
  → to'liq yopilgan Receivable → status=closed
Mijoz kartochkasida: umumiy qarz, muddati o'tgan qarz, to'lovlar tarixi
```

### 9.5. Qaytarish (vozvrat) va uni bekor qilish

```
Qaytarish:
  Savdo tarixi → savdo qatoridagi "Qaytarish" tugmasi (yoki Dashboard → Tovar qaytarish)
  → POST sales/sales/{id}/returns/  {lines[], refund_method, reason}
  → qisman qaytarish mumkin (har bir qatordan kerakli miqdor)
  → tovar omborga qaytadi (StockMove +), pul qaytariladi yoki qarz kamayadi

Xato qaytarishni bekor qilish:
  → POST sales/sales/{id}/returns/{return_id}/cancel/
  → teskari harakatlar yoziladi, SaleReturn.status=cancelled
```

Qaytarish tugmasi **uch joyda** ko'rinadi (topish oson bo'lishi uchun):
Dashboard sarlavhasida, "Tezkor amallar" kartasida va Savdo tarixidagi har bir qatorda.
`/sales?refund=1` manzili qanday qaytarishni tushuntiruvchi banner bilan ochiladi.

### 9.6. Smena (X/Z hisobot)

```
POST sales/shifts/open/        → smena ochiladi (boshlang'ich naqd pul kiritiladi)
... savdolar va qaytarishlar shu smenaga bog'lanadi ...
POST sales/shifts/{id}/cash/   → naqd kirim/chiqim (inkassatsiya, maydalash uchun pul)
GET  sales/shifts/{id}/report/ → X-hisobot (smena yopilmasdan joriy holat)
POST sales/shifts/{id}/close/  → yakuniy naqd kiritiladi, farq hisoblanadi,
                                 Z-hisobot JSON sifatida Shift.report ga saqlanadi
```

### 9.7. Valyuta kursi

```
Celery Beat har kuni 09:05, 12:05, 18:05 da:
  apps.currency.tasks.fetch_cbu_rates_task
  → cbu.uz JSON API → USD, EUR, RUB kurslari saqlanadi (source=cbu)
Do'kon o'z kursini ishlatishi mumkin: Sozlamalar → "Do'kon kursi (qo'lda)" (source=manual)
Qaysi manba ishlatilishi tenant sozlamasidagi rate_source bilan belgilanadi.
cbu.uz javob bermasa — tizim qayta urinadi, shu orada qo'lda kurs ishlatiladi.
```

### 9.8. Excel import / eksport

- **Shablon:** `GET dataio/products/template/`
- **Import:** `POST dataio/products/import/` — avval tekshiruv (qaysi qator xato,
  nega), keyin saqlash. Chegara: 5000 qator, 5 MB.
- **Eksport:** mahsulotlar, savdolar, **umumiy statistika** (`dataio/stats/export/`).

---

## 10. Frontend — ekranlar va oqim

### 10.1. Marshrutlar (`src/main.tsx`)

| Manzil | Ekran | Talab qilinadigan ruxsat |
|---|---|---|
| `/welcome` | Animatsiyali landing + yon tarafda kirish formasi | — (ochiq) |
| `/login` | → `/welcome` ga yo'naltiradi | — |
| `/` | Dashboard | kirgan bo'lish |
| `/pos` | Kassa | `sales.create` |
| `/shifts` | Smenalar (X/Z hisobot) | `sales.create` |
| `/sales` | Savdo tarixi (+ qaytarish) | `sales.create` |
| `/customers` | Mijozlar va qarzlar | `customers.view` |
| `/products` | Mahsulotlar | `catalog.view` |
| `/stock` | Qoldiqlar | `inventory.view` |
| `/purchases` | Kirim hujjatlari | `inventory.manage` |
| `/suppliers` | Yetkazib beruvchilar | `inventory.view` |
| `/expenses` | Xarajatlar | `expenses.manage` |
| `/reminders` | Eslatmalar | `reminders.manage` |
| `/users` | Xodimlar va rollar | `users.manage` |
| `/settings` | Sozlamalar | `settings.manage` |
| `/profile` | Profil (til, mavzu, PIN, bildirishnomalar) | kirgan bo'lish |

### 10.2. Kassa (POS) ishlash tartibi

- Mahsulotlar **qator ko'rinishida**, va **odatiy holda ko'rinmaydi** — faqat qidiruvga
  yozilganda chiqadi (ekran toza turadi, katalog katta bo'lsa ham tez ishlaydi).
- QR yoki shtrix-kod skanerlanganda mahsulot **avtomatik savatga** tushadi
  (skaner klaviatura sifatida ishlaydi — kod + Enter).
- To'lov oynasi: avval **bitta usul** so'raladi ("Mijoz qanday to'laydi?"), bir nechta
  usulni aralashtirish kerak bo'lsa alohida tugma bilan ochiladi.
  Naqdda "Mijoz qancha pul berdi?" → qaytim o'zi hisoblanadi.
  Nasiyada "… nomiga … qarz yoziladi" va "Qachon to'lab beradi?" ko'rsatiladi.

### 10.3. Holat boshqaruvi

- **Server ma'lumoti:** TanStack Query (`lib/queries.ts`) — kesh, qayta so'rash,
  o'zgarishdan keyin `invalidateQueries`.
- **Lokal holat:** Zustand — `auth` (foydalanuvchi, ruxsatlar), `theme` (yorug'/qorong'i),
  `toast` (bildirishnomalar).
- **API klienti:** `lib/api.ts` — token, avtomatik refresh, bir xil xatolik formati.

### 10.4. Tillar (i18n)

O'z yechimi: `t("O'zbekcha matn")` — kalit sifatida **o'zbekcha matnning o'zi** ishlatiladi,
`ru.ts` va `en.ts` esa lug'at. Test (`i18n.test.ts`) **100% qamrovni majburlaydi** —
tarjimasi yo'q satr qo'shilsa, CI yiqiladi. Tilni almashtirish: sarlavhadagi `LangSwitcher`.

### 10.5. Tiplar — backend bilan bog'liqlik

```
backend (serializerlar o'zgardi)
   │  python manage.py spectacular --file openapi.yml
   ▼
backend/openapi.yml
   │  npm run gen:api   (openapi-typescript)
   ▼
frontend/src/api/schema.d.ts   ← QO'LDA TAHRIRLANMAYDI
```

CI ikkalasini ham tekshiradi: sxema dolzarbmi va `schema.d.ts` sxemaga mosmi.
Mos bo'lmasa — build yiqiladi. Shuning uchun backend API'ni o'zgartirgach,
**albatta** shu ikki buyruqni ishlating.

---

## 11. PWA (telefon/planshet/kompyuterga o'rnatiladigan ilova)

- **Manifest** — `vite.config.ts` ichida: nomi "Savdo", `display: standalone`,
  ikonkalar (192, 512, maskable), tezkor yorliqlar (Kassa, Savdo tarixi, Qoldiqlar),
  rang `#ea580c`.
- **Service worker** — `src/sw.ts`, `injectManifest` strategiyasi (o'zimiz yozganmiz,
  chunki push kerak). Ilova qobig'i (`index.html`, JS, CSS, ikonkalar) keshlanadi;
  `/api/`, `/django-admin/`, `/static/`, `/media/` — **har doim tarmoqqa ketadi**.
- **Yangilanish** — `registerType: "prompt"`: yangi versiya o'zi qayta yuklamaydi,
  foydalanuvchidan so'raladi (kassir savdo o'rtasida uzilib qolmasligi uchun).
- **Push bildirishnomalar** — Web Push + VAPID (`py_vapid` / `pywebpush`).
  Xodim: Profil → Bildirishnomalar → Yoqish. Obuna `PushSubscription` da saqlanadi.
  Yuboriladi: yangi savdo, kam qolgan tovar.
  VAPID kalitlari bo'sh bo'lsa — push shunchaki o'chiq bo'ladi, tizim ishlayveradi.

Lokalda service worker faqat `npm run build && npm run preview` da ishlaydi
(dev serverda ataylab o'chirilgan).

---

## 12. Server va joylashuv (deployment)

### 12.1. Qayerda turadi

| Narsa | Qiymat |
|---|---|
| Domen | `savdolarim.uz` (+ `www.` → asosiyga yo'naltiriladi) |
| Bulut | **AWS EC2**, Ubuntu 24.04 LTS, kamida `t3.small` (2 GB RAM + 2 GB swap), disk 20–30 GB gp3 |
| IP | Elastic IP (qayta ishga tushganda o'zgarmasligi uchun) |
| Kod joyi | `/opt/savdo` |
| Maxfiy sozlamalar | `/opt/savdo/infra/.env` (git'da **yo'q**) |
| SSL | Caddy avtomatik oladi va yangilaydi (Let's Encrypt) |
| Zaxiralar | `/var/backups/savdo/` — har kuni 03:00 va har yangilanishdan oldin, 14 kun; ixtiyoriy S3 |

**Security group** (kiruvchi portlar): 22 — faqat o'z IP'ingiz; 80 va 443 TCP — hamma uchun;
443 UDP — HTTP/3 uchun (ixtiyoriy).

### 12.2. Konteynerlar (`infra/docker-compose.yml`)

| Servis | Nima qiladi |
|---|---|
| `db` | PostgreSQL 16 (`pgdata` volume) |
| `redis` | Redis 7, appendonly, 128 MB limit |
| `migrate` | Har yangilanishda bir marta: `manage.py migrate`, keyin to'xtaydi |
| `api` | Gunicorn, 3 worker, `/api/health/` healthcheck |
| `worker` | Celery worker (concurrency 2) |
| `beat` | Celery beat (jadval bo'yicha vazifalar) |
| `web` | Caddy: HTTPS, SPA statikasi, `/api/*`, `/admin/*`, `/static/*` → `api:8000` |

Loglar aylantiriladi (10 MB × 5) — kichik serverda disk to'lib qolmasligi uchun.
Ishga tushish tartibi: `db` + `redis` sog'lom → `migrate` tugaydi → `api`/`worker`/`beat` → `web`.

### 12.3. So'rov yo'li (request flow)

```
Brauzer / PWA
   │ https://savdolarim.uz
   ▼
Caddy (web konteyner, 443)
   ├── /api/*, /admin/*, /static/*  → reverse_proxy api:8000 (Gunicorn → Django)
   └── qolgan hammasi              → /srv dagi SPA fayllari, try_files → index.html
                                      (assets — 1 yil kesh, index.html — no-cache)
   │
Django ──► PostgreSQL (db:5432)
       ├─► Redis (redis:6379) — kesh va Celery navbati
       └─► Celery worker/beat ──► cbu.uz (kurs), Telegram API, Web Push
```

Xavfsizlik sarlavhalari Caddy'da: HSTS, `X-Content-Type-Options`, `X-Frame-Options: DENY`,
`Referrer-Policy`, `Server` sarlavhasi olib tashlanadi. Django tomonda: HTTPS'ga
yo'naltirish, xavfsiz cookie'lar, HSTS bir yil.

### 12.4. CI/CD — avtomatik yangilanish

```
Siz: git push → main
        │
        ▼
GitHub Actions (.github/workflows/ci.yml)
  ├── backend job:   ruff check + ruff format --check
  │                  makemigrations --check (migratsiya unutilmaganmi)
  │                  spectacular --validate + diff openapi.yml (sxema dolzarbmi)
  │                  pytest (haqiqiy PostgreSQL 16 bilan)
  └── frontend job:  npm run gen:api + git diff --exit-code (tiplar mosmi)
                     npm test, npm run build
        │  IKKALASI HAM YASHIL bo'lsa (faqat main'ga push'da)
        ▼
  promote job: git push origin HEAD:refs/heads/production --force
        │
        ▼  (server har 2 daqiqada tekshiradi — systemd taymer savdo-update.timer)
AWS EC2: infra/deploy/auto-update.sh
  0. flock — bir vaqtda faqat bitta yangilanish
  1. bazaning zaxira nusxasi (pre-deploy)
  2. git reset --hard origin/production
  3. docker compose build --pull && up -d
     (migrate konteyneri migratsiyalarni o'zi qo'llaydi)
  4. /api/health/ tekshiruvi (240 soniyagacha kutadi)
     ishlamasa → AVVALGI COMMIT'GA QAYTADI (rollback) va Telegram'ga xabar
  5. eski image'lar tozalanadi, Telegram'ga "✅ Yangilandi" xabari
```

**Muhim:** testdan o'tmagan kod hech qachon serverga chiqmaydi. Agar CI yiqilsa,
`production` branch yangilanmaydi va sayt eski holida qoladi — ya'ni "sayt yangilanmadi"
degani odatda "CI yiqilgan" degani. Buni `git ls-remote origin main production` bilan
tekshirish mumkin: ikkala hash bir xil bo'lsa — yangilangan.

> GitHub sozlamasi (bir marta): Settings → Actions → General → Workflow permissions →
> **Read and write permissions** (CI `production` branch'ini yangilashi uchun kerak).

### 12.5. Serverni birinchi marta tayyorlash

```bash
curl -fsSL https://raw.githubusercontent.com/Abukuii/crm-project/main/infra/deploy/setup-server.sh -o setup.sh
sudo bash setup.sh --domain savdolarim.uz --email admin@savdolarim.uz
# private repo uchun: --ssh  (deploy kaliti yaratiladi, GitHub → Deploy keys ga qo'shiladi)
```

Skript o'zi qiladi: swap, Docker, kodni `/opt/savdo` ga, tasodifiy parollar bilan
`infra/.env`, VAPID kalitlari, systemd taymerlari va birinchi ishga tushirish.

### 12.6. Kundalik buyruqlar

| Vazifa | Buyruq |
|---|---|
| Yangilanish holati | `journalctl -u savdo-update -n 100` |
| Taymerlar | `systemctl list-timers 'savdo-*'` |
| Hozir yangilash | `sudo /opt/savdo/infra/deploy/auto-update.sh --force` |
| Loglar | `cd /opt/savdo/infra && sudo docker compose logs -f api` |
| Qo'lda zaxira | `sudo /opt/savdo/infra/deploy/backup.sh manual` |
| Zaxiradan tiklash | `sudo /opt/savdo/infra/deploy/restore.sh /var/backups/savdo/<fayl>.sql.gz` |
| Yangi do'kon ochish | `sudo docker compose exec api python manage.py create_tenant --name "..." --owner ...` |
| Superuser | `sudo docker compose exec api python manage.py createsuperuser` |

### 12.7. Muhit o'zgaruvchilari (`infra/.env`)

`APP_DOMAIN`, `ACME_EMAIL`, `DJANGO_SECRET_KEY`, `LOG_LEVEL`, `GUNICORN_WORKERS`,
`POSTGRES_DB/USER/PASSWORD`, `TELEGRAM_BOT_TOKEN`, `DEPLOY_TELEGRAM_CHAT_ID`,
`VAPID_PUBLIC_KEY/PRIVATE_KEY/SUBJECT`, `DEPLOY_BRANCH` (standart: `production`),
`BACKUP_KEEP_DAYS` (14), `BACKUP_S3_URI`.

Namuna: `infra/.env.example`. **Bu fayl hech qachon git'ga qo'shilmaydi.**

---

## 13. Lokal ishlab chiqish

Talablar: Python 3.12, Node 22, Docker Desktop.

```powershell
# 1) Baza va Redis
docker compose -f infra/docker-compose.dev.yml up -d

# 2) Backend
cd backend
python -m venv .venv
.venv\Scripts\pip install -r requirements/dev.txt
copy .env.example .env
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py create_tenant --name "Mening do'konim" --owner admin
.venv\Scripts\python manage.py fetch_rates
.venv\Scripts\python manage.py runserver        # http://localhost:8000

# 3) Frontend (yangi terminalda)
cd frontend
npm install
npm run dev                                      # http://localhost:5173
```

Vite dev serveri `/api` so'rovlarini `localhost:8000` ga proksilaydi.
API hujjati: <http://localhost:8000/api/docs/>.

### Push qilishdan oldin — CI'ning hamma bosqichini lokalda o'tkazing

```powershell
cd backend
.venv\Scripts\ruff check .
.venv\Scripts\ruff format --check .
$env:DJANGO_SETTINGS_MODULE="config.settings.test"; .venv\Scripts\python manage.py makemigrations --check --dry-run
.venv\Scripts\python -m pytest

cd ../frontend
npm run gen:api; git diff --exit-code src/api/schema.d.ts
npm test
npm run build
```

> `ruff format --check` ni unutmang — faqat `ruff check` yetarli emas.
> Aynan shu sabab bir marta CI yiqilib, sayt yangilanmay qolgan.

---

## 14. Nimalar qila oladi (funksiyalar ro'yxati)

| Modul | Imkoniyatlar |
|---|---|
| **Kassa** | Qidiruv va shtrix/QR skanerlash (avtomatik savatga), birlik tanlash, kelishilgan narx (rol chegirma limiti bilan), naqd + karta + o'tkazma + nasiya (aralash to'lov), qaytim hisobi, chek chop etish, takroriy yuborishdan himoya (`client_uuid`) |
| **Smena** | Ochish/yopish, boshlang'ich va yakuniy naqd, naqd kirim/chiqim, X-hisobot (joriy), Z-hisobot (yopilganda saqlanadi), farqni ko'rsatish |
| **Savdo tarixi** | Filtrlar, yig'indi (to'lov turlari bo'yicha, foyda), savdoni bekor qilish (tovar omborga qaytadi), har bir qatorda qaytarish tugmasi, Excel eksport |
| **Qaytarish** | Qisman qaytarish, pul yoki qarz hisobidan, sabab, **xato qaytarishni bekor qilish** |
| **Mijozlar va qarzlar** | Turi (jismoniy shaxs / usta / tashkilot), narx turi, kredit limiti, nasiya muddati, qisman va to'liq to'lov (FIFO taqsimot), muddati o'tgan qarzlar |
| **Mahsulotlar** | Qo'shimcha birliklar (1 pachka = 10 dona), shtrix-kodlar (birlik darajasida ham), narx turlari va narx tarixi, kirill/lotin qidiruv, MXIK (IKPU) kodi, Excel import (oldindan tekshiruv bilan) va eksport, boshlang'ich qoldiq |
| **Ombor** | O'zgarmas qoldiq jurnali, o'rtacha og'irlikli tannarx, kam qolganlar, bir nechta ombor va filial |
| **Kirim** | Hujjat (draft → posted → cancelled), qo'shimcha xarajat taqsimoti, bekor qilish aynan kirim tannarxi bilan |
| **Yetkazib beruvchilar** | Qarz, to'lovlar, akt sverka (davr boshidagi qoldiq → harakatlar → yakuniy qoldiq) |
| **Xarajatlar** | Kategoriyalar, filial, davr bo'yicha jami |
| **Eslatmalar** | Matn, muhimlik darajasi, muddat, bajarildi belgisi |
| **Dashboard** | Bugungi va oylik savdo, sof foyda (tannarx va xarajatlar ayrilgan), haftalik grafik, TOP mahsulotlar, qarzlar, dollar kursi, tezkor amallar |
| **Hisobotlar** | Davr bo'yicha hisobot, umumiy statistikani Excel'ga yuklash |
| **Valyuta** | Markaziy bank kursi avtomatik (kuniga 3 marta) yoki do'kon kursi qo'lda |
| **Boshqaruv** | Rollar va granular ruxsatlar, filiallar, xodimlar, PIN bilan kirish, audit jurnali, sozlamalar |
| **Bildirishnomalar** | Telegram xabarlari, brauzer/telefon push bildirishnomalari |
| **Interfeys** | 3 til (o'zbek, rus, ingliz), yorug'/qorong'i mavzu, animatsiyali landing sahifa (`/welcome`), PWA ilovasi |

---

## 15. Kodni davom ettirish uchun qoidalar

Yangi funksiya qo'shayotganda shu tartibga rioya qiling:

1. **Avval TZ.md ni o'qing** — u eng batafsil manba.
2. **Model** → `apps/<modul>/models.py`, `TenantModel` dan meros.
   Keyin `makemigrations` (CI buni tekshiradi).
3. **Biznes mantiq** → `services.py` ga, view'ga emas. View faqat
   validatsiya + servis chaqiruvi + javob.
   Tranzaksiya kerak bo'lsa `@transaction.atomic`.
4. **Qoldiqqa ta'sir qiladimi?** → faqat `inventory.services.post_moves`,
   va albatta hujjat (`doc_type` + `doc_id`) bilan.
5. **Serializator** → FK maydonlar `TenantRelatedField`, view → `TenantScopedMixin`,
   ruxsat → `read_perm` / `write_perm` / `action_perms`.
6. **Test yozing** → `apps/<modul>/tests/test_*.py`. Ruxsat tekshiruvi va
   xato holatlari ham sinalsin.
7. **Sxema va tiplar** → `manage.py spectacular --file openapi.yml`, keyin
   frontendda `npm run gen:api`.
8. **Frontend** → sahifa `src/pages/`, umumiy elementlar `components/ui.tsx`
   (`Input`, `Select`, `Textarea` da `placeholder` va `hint` bor — foydalaning),
   so'rovlar `lib/queries.ts`.
9. **Matnlar** → `t("...")` ichida, va `i18n/ru.ts` + `i18n/en.ts` ga tarjima
   qo'shing (aks holda test yiqiladi).
10. **Push qilishdan oldin** — 13-bo'limdagi barcha tekshiruvlarni lokalda o'tkazing.

### Nimalarni qilmaslik kerak

- `StockBalance` ga to'g'ridan-to'g'ri yozmaslik.
- `float` bilan pul hisoblamaslik.
- Hujjat yoki mahsulotni **o'chirmaslik** (arxivlash / bekor qilish bor).
- `schema.d.ts` ni qo'lda tahrirlamaslik.
- Tizim rollarini (`is_system`) kod orqali emas, qo'lda o'zgartirmaslik.
- Serverdagi fayllarni qo'lda tahrirlamaslik — hammasi GitHub orqali.
- VAPID kalitlarini almashtirmaslik (eski obunalar ishlamay qoladi).

---

## 16. Keyingi bosqichlar (TZ 15-bo'lim)

Hali qilinmagan, rejadagi ishlar:

- Offline kassa (internet uzilganda ham sotish, keyin sinxronizatsiya)
- Inventarizatsiya (sanoq) hujjati
- Fiskal chek (soliq talablari)
- Click / Payme orqali to'lov
- Yetkazib berish moduli
- Mahsulot rasmlari
- Mobil ilova (hozir PWA bor)

---

## 17. Tez-tez uchraydigan muammolar

| Muammo | Sabab va yechim |
|---|---|
| Sayt yangilanmadi | CI yiqilgan → `production` yangilanmagan. GitHub Actions'ni tekshiring; `git ls-remote origin main production` — hash'lar bir xilmi? |
| CI'da Lint yiqildi | `ruff format --check .` ni lokalda ishlatmagansiz. `ruff format .` qiling. |
| CI'da "sxema dolzarbmi" yiqildi | `manage.py spectacular --file openapi.yml` ni unutgansiz. |
| CI'da "tiplar mos" yiqildi | Frontendda `npm run gen:api` qilmagansiz. |
| Yangilanish ishlamadi | Server avvalgi versiyaga o'zi qaytadi + Telegram xabari. Yangi migratsiya qo'llangan bo'lsa `restore.sh` bilan `pre-deploy` zaxirasidan tiklang. |
| SSL olinmadi | DNS A-yozuvi serverga qaraganini va 80/443 ochiqligini tekshiring: `docker compose logs web`. |
| Kurs kelmayapti | cbu.uz ba'zan xorijiy IP'larni cheklaydi. Tizim qayta urinadi; shu orada Sozlamalarda "Do'kon kursi (qo'lda)" ni tanlang. |
| Push ishlamayapti | `infra/.env` da VAPID kalitlari bormi? Yo'q bo'lsa: `docker compose run --rm api python manage.py generate_vapid_keys --env`, keyin `docker compose up -d`. |
| Testlar lokalda osilib qoldi | Docker Desktop o'chiq → PostgreSQL yo'q. Ishga tushiring. |

---

## 18. Qisqa xulosa (AI uchun kontekst)

> Savdo CRM 2.0 — Django 5.2 + DRF backend va React 19 + Vite SPA frontenddan iborat
> ko'p mijozli savdo/ombor boshqaruv tizimi. PostgreSQL 16, Redis 7, Celery.
> Autentifikatsiya: JWT (access xotirada, refresh httpOnly cookie, avtomatik yangilanadi),
> granular ruxsat kodlari va rollar. Ombor qoldig'i o'zgarmas `StockMove` jurnali orqali
> yuritiladi, har bir harakat hujjatga bog'langan; tannarx o'rtacha og'irlikli.
> Frontend tiplari backend OpenAPI sxemasidan generatsiya qilinadi, CI mosligini tekshiradi.
> PWA (o'rnatiladigan ilova + Web Push), 3 til. AWS EC2'da Docker Compose + Caddy (HTTPS)
> bilan `savdolarim.uz` domenida ishlaydi. Deploy: `main` ga push → CI testlari yashil →
> `production` branch → server systemd taymer orqali har 2 daqiqada tortib oladi,
> zaxira oladi, qayta quradi, sog'liqni tekshiradi, ishlamasa orqaga qaytadi.
> Asosiy qoidalar: tenant izolyatsiyasi, qoldiq faqat `post_moves` orqali, pul faqat
> `Decimal`, o'chirish o'rniga arxivlash, muhim amallar audit jurnalida.

---

*Hujjat kod holatidan avtomatik tahlil qilib yozilgan — commit `d40161a`, 2026-12-16.*
