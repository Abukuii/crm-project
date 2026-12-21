# Savdolarim — ommaviy platforma (SaaS)

Istalgan do'kon o'zi ro'yxatdan o'tadi, 30 kun bepul ishlatadi, keyin oyiga 300 000 so'm.
Kod: `backend/apps/saas/` (API), `frontend/src/pages/RegisterPage.tsx`, `ResetPasswordPage.tsx`,
`AiInsightsPage.tsx`, `pages/admin/AdminApp.tsx` (platforma paneli).

## Ro'yxatdan o'tish

```
Sayt /register: ism + do'kon nomi  →  POST saas/signup/start/  → token + t.me/<bot>?start=<token>
Telegram: foydalanuvchi "Start" bosadi → bot "Raqamni yuborish" tugmasini beradi
         → foydalanuvchi o'z raqamini yuboradi (Telegram tasdiqlagan raqam)
         → bot 6 xonali kod yuboradi (10 daqiqa, 5 urinish)
Sayt har 2,5 soniyada GET saas/flow/<token>/ — "code_sent" bo'lsa kod maydoni chiqadi
POST saas/signup/verify/ {token, code}  →  POST saas/signup/complete/ {token, password}
  → provision_tenant(): do'kon, filial, ombor, rollar; login = telefon (998901234567)
  → Subscription: 30 kun sinov; TelegramLink; sizga Telegram'da "Yangi akkaunt" xabari
```

- Bitta telefon / bitta Telegram — bitta akkaunt (sinovni qayta-qayta olib bo'lmaydi).
- Kirish: telefon raqami istalgan ko'rinishda (`+998 90 123-45-67`) yoki eski login.
- Parolni tiklash (`/reset`): kod ro'yxatdan o'tgan Telegram'ga keladi.
- Email (Gmail) ulash: Profil → kod emailga yuboriladi → tasdiqlanadi.

## Obuna

| Holat | Ma'nosi |
|---|---|
| `trial` | 30 kunlik bepul sinov |
| `active` | to'langan muddat tugamagan |
| `expired` | muddat tugagan — **faqat ko'rish rejimi**: ko'rish va eksport mumkin, yangi yozuv yo'q (HTTP 402 `subscription_expired`). Ma'lumot o'chmaydi |
| `blocked` | admin bloklagan (`Tenant.is_active=False`) — kirib bo'lmaydi |

- To'lov hozircha qo'lda: admin panelda akkauntni ochib, "+1 oy" (yoki 2, 3, 6, 12). Muddat
  hozirgi tugash vaqtidan uzaytiriladi, sinov kunlari yo'qolmaydi. Har bir to'lov tarixda qoladi.
- Har kuni 10:00 da: tugashiga 3 va 1 kun qolganda hamda tugagan kuni egasiga Telegram eslatma.
- Platformadan oldingi do'konlar (migratsiya `saas.0002`) ishga tushgan kundan 30 kun bepul oladi.
- Har bir akkaunt uchun oylik narxni alohida o'zgartirish mumkin (chegirma).

## Platforma paneli — `savdolarim.uz/admin`

Faqat superuser. Do'kon sessiyasidan alohida (o'z cookie'si). Django admin endi `/django-admin/`.

- Dashboard: MRR, shu oy tushgan pul, akkauntlar holati, 7 kunda faollar, 14+ kun nofaollar,
  30 kunlik ro'yxatdan o'tish grafigi, 7 kunda tugaydiganlar, AI tahlil.
- Akkauntlar: qidiruv (do'kon, ism, telefon), holat va faollik filtri, har biri necha kundan beri
  nofaol, 30 kunlik savdo. Akkaunt kartasi: kontaktlar, muddatlar, to'lov qabul qilish,
  bloklash, izoh, to'lovlar tarixi.
- Faollik = oxirgi savdo, oxirgi kirish va oxirgi sessiya yangilanishidan eng so'nggisi.

## AI tahlil

- Do'kon: `/insights` — 30 kunlik savdo va oldingi 30 kun bilan solishtirma, TOP tovarlar,
  30 kun sotilmagan qoldiqlar, kam qolganlar, nasiya, xarajatlar, hafta kunlari. Kuniga 5 marta.
- Admin: barcha akkauntlar bo'yicha — kim ketib qolish xavfida, kim bilan bog'lanish kerak.
- AI'ga **mijozlarning ismi va telefoni yuborilmaydi** — faqat yig'ma raqamlar va mahsulot nomlari.
- Tannarx ko'rish huquqi yo'q xodimga foyda raqamlari berilmaydi.

## Ishga tushirish (serverda, bir marta)

`infra/.env` ga qo'shing (namuna: `infra/.env.example`):

```bash
TELEGRAM_BOT_USERNAME=savdolarim_bot      # mavjud TELEGRAM_BOT_TOKEN botining nomi
TELEGRAM_WEBHOOK_SECRET=$(openssl rand -hex 32)
SAAS_ADMIN_TELEGRAM_CHAT_ID=              # sizning Telegram ID'ingiz (yangi akkaunt xabari)
SAAS_CONTACT_EMAIL=                       # login sahifasida ko'rinadigan email
AI_API_KEY=                               # Groq kaliti (console.groq.com)
EMAIL_HOST=smtp.gmail.com                 # + EMAIL_HOST_USER, EMAIL_HOST_PASSWORD (ilova paroli)
```

So'ng:

```bash
cd /opt/savdo/infra
sudo docker compose up -d
sudo docker compose exec api python manage.py set_telegram_webhook
sudo docker compose exec api python manage.py createsuperuser   # /admin uchun
```

Bo'sh qoldirilgan sozlamada tegishli imkoniyat shunchaki o'chiq bo'ladi (masalan, AI kaliti
bo'lmasa "AI tahlil hali yoqilmagan" yoziladi), tizimning qolgan qismi ishlayveradi.

**Diqqat:** bot webhook'ga o'tgach, `getUpdates` (polling) ishlamaydi. Savdo xabarlari
guruhlarga yuborilishi o'zgarmaydi.
