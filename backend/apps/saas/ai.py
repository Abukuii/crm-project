"""AI tahlil: OpenAI-mos API (standart — Groq). Kalit: ``AI_API_KEY``."""

import json
import logging

import httpx
from django.conf import settings
from rest_framework import status

from apps.core.exceptions import DomainError

logger = logging.getLogger(__name__)

LANG_NAMES = {"uz": "o'zbek (lotin yozuvida)", "ru": "русский", "en": "English"}

SHAPE = (
    'Faqat JSON qaytar: {"summary": "2-3 gaplik umumiy xulosa", '
    '"good": ["yaxshi tomonlar"], "problems": ["muammolar va xavflar"], '
    '"actions": ["aniq, raqamlarga asoslangan 3-6 ta tavsiya"]}. '
    "Har bir band qisqa (1-2 gap) bo'lsin, raqamlarni keltir, umumiy maslahat yozma."
)

TENANT_PROMPT = (
    "Sen kichik do'konlar (ayniqsa qurilish mollari) uchun tajribali savdo tahlilchisisan. "
    "Quyida do'konning so'nggi 30 kunlik ko'rsatkichlari va oldingi 30 kun bilan solishtirma "
    "berilgan. Do'kon egasiga savdo, foyda, sotilmayotgan tovarlar, kam qolgan tovarlar, nasiya "
    "qarzlari va xarajatlar bo'yicha amaliy tahlil ber. Ma'lumot kam bo'lsa, buni ochiq ayt va "
    "tizimdan to'liqroq foydalanish bo'yicha maslahat ber. "
)

ADMIN_PROMPT = (
    "Sen SaaS platforma egasiga yordam beradigan tahlilchisan. Platforma — do'konlar uchun savdo "
    "dasturi, oylik obuna. Quyida barcha akkauntlar ro'yxati: holati, necha kundan beri nofaol, "
    "30 kunlik savdolari. Qaysi akkauntlar ketib qolish xavfida, qaysilari to'lovga tayyor, kim "
    "bilan bog'lanish kerak va platformani o'stirish uchun nima qilish kerakligini ayt. "
    "Akkauntlarni nomi bilan ko'rsat. "
)


def is_configured() -> bool:
    return bool(settings.AI_API_KEY)


def ask(system: str, data, language: str) -> dict:
    if not is_configured():
        raise DomainError(
            "AI tahlil hali yoqilmagan. Biz bilan bog'laning",
            code="ai_unavailable",
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
        )
    lang = LANG_NAMES.get(language, LANG_NAMES["uz"])
    payload = {
        "model": settings.AI_MODEL,
        "temperature": 0.3,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": f"{system}{SHAPE} Javob tili: {lang}."},
            {"role": "user", "content": json.dumps(data, ensure_ascii=False, default=str)},
        ],
    }
    try:
        res = httpx.post(
            f"{settings.AI_BASE_URL.rstrip('/')}/chat/completions",
            headers={"Authorization": f"Bearer {settings.AI_API_KEY}"},
            json=payload,
            timeout=60,
        )
        res.raise_for_status()
        content = res.json()["choices"][0]["message"]["content"]
        result = json.loads(content)
    except (httpx.HTTPError, KeyError, IndexError, ValueError):
        logger.exception("AI so'rovi xatosi")
        raise DomainError(
            "AI hozir javob bermadi. Birozdan keyin qayta urinib ko'ring",
            code="ai_failed",
            status_code=status.HTTP_502_BAD_GATEWAY,
        ) from None
    return {
        "summary": str(result.get("summary", "")),
        "good": [str(x) for x in result.get("good", []) if x][:8],
        "problems": [str(x) for x in result.get("problems", []) if x][:8],
        "actions": [str(x) for x in result.get("actions", []) if x][:8],
    }
