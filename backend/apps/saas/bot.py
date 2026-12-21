"""Platforma Telegram boti: ro'yxatdan o'tish va parolni tiklash kodlari.

Bot webhook orqali ishlaydi: ``python manage.py set_telegram_webhook``.
Foydalanuvchi saytdan ``t.me/<bot>?start=<token>`` havolasini ochadi, bot telefon raqamini
so'raydi (Telegram tasdiqlagan raqam), so'ng 6 xonali kod yuboradi.
"""

import logging

import httpx
from django.conf import settings
from django.utils import timezone

from .models import VerificationCode
from .services import normalize_phone, send_code_for

logger = logging.getLogger(__name__)

TEXTS = {
    "uz": {
        "share": "Telefon raqamingizni yuboring — pastdagi tugmani bosing 👇",
        "share_btn": "📱 Raqamni yuborish",
        "expired": "Havola eskirgan. Saytga qaytib, qaytadan boshlang: {site}",
        "hello": "Assalomu alaykum! Bu Savdolarim boti. Ro'yxatdan o'tish uchun saytga kiring: {site}",
        "own_contact": "Iltimos, faqat o'zingizning raqamingizni tugma orqali yuboring.",
        "no_pending": "Avval saytda ro'yxatdan o'tishni boshlang: {site}",
        "wrong_account": "Bu Telegram hisobi akkauntga bog'lanmagan. Parolni tiklash uchun "
        "ro'yxatdan o'tgan Telegram hisobingizdan foydalaning.",
        "code": "🔐 Tasdiqlash kodi: <b>{code}</b>\n\nKodni saytga kiriting. U 10 daqiqa amal qiladi. "
        "Kodni hech kimga bermang.",
        "phone_taken": "Bu raqam bilan akkaunt allaqachon bor. Saytda «Parolni unutdim» orqali "
        "kiring: {site}",
    },
    "ru": {
        "share": "Отправьте свой номер телефона — нажмите кнопку ниже 👇",
        "share_btn": "📱 Отправить номер",
        "expired": "Ссылка устарела. Вернитесь на сайт и начните заново: {site}",
        "hello": "Здравствуйте! Это бот Savdolarim. Для регистрации перейдите на сайт: {site}",
        "own_contact": "Пожалуйста, отправьте только свой номер через кнопку.",
        "no_pending": "Сначала начните регистрацию на сайте: {site}",
        "wrong_account": "Этот Telegram не привязан к аккаунту. Для восстановления пароля "
        "используйте Telegram, с которым регистрировались.",
        "code": "🔐 Код подтверждения: <b>{code}</b>\n\nВведите код на сайте. Он действует 10 минут. "
        "Никому не сообщайте код.",
        "phone_taken": "Аккаунт с этим номером уже есть. Войдите через «Забыли пароль» на сайте: "
        "{site}",
    },
    "en": {
        "share": "Send your phone number — tap the button below 👇",
        "share_btn": "📱 Share my number",
        "expired": "This link has expired. Go back to the site and start again: {site}",
        "hello": "Hello! This is the Savdolarim bot. To sign up, open the site: {site}",
        "own_contact": "Please share only your own number using the button.",
        "no_pending": "Start the sign-up on the site first: {site}",
        "wrong_account": "This Telegram account is not linked to an account. Use the Telegram "
        "account you signed up with to reset your password.",
        "code": "🔐 Verification code: <b>{code}</b>\n\nEnter it on the site. It is valid for 10 "
        "minutes. Never share it with anyone.",
        "phone_taken": "An account with this number already exists. Use “Forgot password” on the "
        "site: {site}",
    },
}


def _site() -> str:
    return f"https://{settings.APP_DOMAIN}"


def text(lang: str, key: str, **kw) -> str:
    return TEXTS.get(lang, TEXTS["uz"])[key].format(site=_site(), **kw)


def call(method: str, payload: dict) -> dict | None:
    token = settings.TELEGRAM_BOT_TOKEN
    if not token:
        logger.warning("TELEGRAM_BOT_TOKEN bo'sh — %s yuborilmadi", method)
        return None
    try:
        res = httpx.post(f"https://api.telegram.org/bot{token}/{method}", json=payload, timeout=10)
        return res.json()
    except httpx.HTTPError:
        logger.exception("Telegram %s xatosi", method)
        return None


def send(chat_id: int, message: str, **extra) -> None:
    call("sendMessage", {"chat_id": chat_id, "text": message, "parse_mode": "HTML",
                         "disable_web_page_preview": True, **extra})  # fmt: skip


def _pending_for(telegram_id: int) -> VerificationCode | None:
    return (
        VerificationCode.objects.filter(
            telegram_id=telegram_id,
            purpose__in=[VerificationCode.SIGNUP, VerificationCode.RESET],
            used_at=None,
            verified_at=None,
            expires_at__gt=timezone.now(),
        )
        .order_by("-created_at")
        .first()
    )


def handle_update(update: dict) -> None:
    """Telegram'dan kelgan bitta yangilanishni qayta ishlaydi. Xatolar loglanadi, tashqariga chiqmaydi."""
    message = update.get("message") or {}
    sender = message.get("from") or {}
    chat = message.get("chat") or {}
    if not sender or chat.get("type") != "private":
        return  # guruhlardagi xabarlar (savdo bildirishnomalari guruhi) e'tiborsiz
    tg_id = int(sender["id"])
    lang = (sender.get("language_code") or "uz")[:2]
    lang = lang if lang in TEXTS else "uz"

    raw = (message.get("text") or "").strip()
    if raw.startswith("/start"):
        _on_start(tg_id, sender, raw.removeprefix("/start").strip(), lang)
    elif message.get("contact"):
        _on_contact(tg_id, message["contact"], lang)
    else:
        pending = _pending_for(tg_id)
        if pending and not pending.code_hash:
            _ask_contact(tg_id, pending.language)
        else:
            send(tg_id, text(lang, "hello"))


def _ask_contact(tg_id: int, lang: str) -> None:
    send(
        tg_id,
        text(lang, "share"),
        reply_markup={
            "keyboard": [[{"text": text(lang, "share_btn"), "request_contact": True}]],
            "resize_keyboard": True,
            "one_time_keyboard": True,
        },
    )


def _on_start(tg_id: int, sender: dict, token: str, lang: str) -> None:
    if not token:
        send(tg_id, text(lang, "hello"))
        return
    vc = VerificationCode.objects.filter(
        token=token, purpose__in=[VerificationCode.SIGNUP, VerificationCode.RESET]
    ).first()
    if vc is None or vc.used_at or vc.verified_at or vc.is_expired:
        send(tg_id, text(vc.language if vc else lang, "expired"))
        return
    lang = vc.language
    if vc.purpose == VerificationCode.RESET:
        link = getattr(vc.user, "telegram_link", None) if vc.user else None
        if link is None or link.telegram_id != tg_id:
            send(tg_id, text(lang, "wrong_account"))
            return
        vc.telegram_id = tg_id
        vc.telegram_username = sender.get("username") or ""
        vc.save(update_fields=["telegram_id", "telegram_username", "updated_at"])
        send_code_for(vc)
        return
    vc.telegram_id = tg_id
    vc.telegram_username = sender.get("username") or ""
    vc.save(update_fields=["telegram_id", "telegram_username", "updated_at"])
    _ask_contact(tg_id, lang)


def _on_contact(tg_id: int, contact: dict, lang: str) -> None:
    vc = _pending_for(tg_id)
    if vc is None or vc.purpose != VerificationCode.SIGNUP:
        send(tg_id, text(lang, "no_pending"), reply_markup={"remove_keyboard": True})
        return
    if int(contact.get("user_id") or 0) != tg_id:
        send(tg_id, text(vc.language, "own_contact"))
        return
    phone = normalize_phone(contact.get("phone_number") or "")
    from django.contrib.auth import get_user_model

    if get_user_model().objects.filter(username=phone).exists():
        send(tg_id, text(vc.language, "phone_taken"), reply_markup={"remove_keyboard": True})
        return
    vc.phone = phone
    vc.save(update_fields=["phone", "updated_at"])
    send_code_for(vc)
