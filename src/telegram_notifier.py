"""
Envío de notificaciones a Telegram.

Setup rápido (una sola vez):
1. Hablá con @BotFather en Telegram, mandale /newbot, elegí un nombre.
   Te da un TOKEN -> eso va en el secret TELEGRAM_BOT_TOKEN.
2. Iniciá una conversación con tu bot recién creado (mandale cualquier mensaje).
3. Abrí en el navegador: https://api.telegram.org/bot<TU_TOKEN>/getUpdates
   Ahí vas a ver "chat":{"id": 123456789, ...} -> ese número es tu
   TELEGRAM_CHAT_ID.
"""

import requests

from . import config

TELEGRAM_API_URL = "https://api.telegram.org/bot{token}/sendMessage"
MAX_MESSAGE_LENGTH = 4000  # Telegram limita a 4096 caracteres por mensaje


def _post(text: str) -> None:
    if not config.TELEGRAM_BOT_TOKEN or not config.TELEGRAM_CHAT_ID:
        raise RuntimeError(
            "Faltan TELEGRAM_BOT_TOKEN y/o TELEGRAM_CHAT_ID como variables de entorno."
        )
    url = TELEGRAM_API_URL.format(token=config.TELEGRAM_BOT_TOKEN)
    resp = requests.post(
        url,
        json={
            "chat_id": config.TELEGRAM_CHAT_ID,
            "text": text,
            "parse_mode": "HTML",
            "disable_web_page_preview": True,
        },
        timeout=15,
    )
    resp.raise_for_status()


def format_job(job: dict) -> str:
    return (
        f"🔹 <b>{job.get('title', 'Sin título')}</b>\n"
        f"🏢 {job.get('company', 'Empresa no especificada')}\n"
        f"📍 {job.get('location', 'Ubicación no especificada')} — {job.get('modality', 'Modalidad no especificada')}\n"
        f"🌐 Fuente: {job.get('source', '?')}\n"
        f"🔗 {job.get('url', '')}"
    )


def send_daily_digest(jobs: list) -> None:
    if not jobs:
        _post("🔍 Búsqueda diaria de empleo: no hubo matches nuevos hoy.")
        return

    header = f"📋 <b>{len(jobs)} nuevo(s) aviso(s) que matchean tu búsqueda:</b>\n\n"

    messages = []
    current = header
    for job in jobs:
        block = format_job(job) + "\n\n"
        if len(current) + len(block) > MAX_MESSAGE_LENGTH:
            messages.append(current)
            current = block
        else:
            current += block
    if current:
        messages.append(current)

    for msg in messages:
        _post(msg)
