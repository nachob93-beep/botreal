"""
Computrabajo bloquea el scraping directo (robots.txt), así que en vez de
pelear contra eso usamos su propia alerta por email -- pero la re-filtramos
nosotros, porque su filtro nativo es flojo y termina mandando de todo.

SETUP (una sola vez):
1. Entrá a https://ar.computrabajo.com , buscá "recursos humanos", activá
   "¿Te avisamos si hay nuevas ofertas?" y elegí frecuencia diaria.
   Repetilo para cada ciudad si el sitio te deja filtrar por zona ahí mismo
   (si no, no importa, nosotros filtramos ubicación igual con LOCATION_KEYWORDS).
2. Necesitás una cuenta de Gmail (puede ser una nueva, dedicada a esto) y
   generar una "contraseña de aplicación": https://myaccount.google.com/apppasswords
   (Requiere tener verificación en 2 pasos activada en la cuenta.)
3. Guardá GMAIL_USER y GMAIL_APP_PASSWORD como GitHub Secrets.
"""

import email
import imaplib
import re
from datetime import datetime, timezone
from email.header import decode_header

from .. import config

IMAP_SERVER = "imap.gmail.com"


def _decode(value) -> str:
    if not value:
        return ""
    decoded_parts = decode_header(value)
    result = ""
    for part, enc in decoded_parts:
        if isinstance(part, bytes):
            result += part.decode(enc or "utf-8", errors="ignore")
        else:
            result += part
    return result


def _extract_jobs_from_html(html: str) -> list:
    """
    Extrae pares (título, url) de links de avisos dentro del HTML del mail.
    Los mails de alerta de Computrabajo listan los avisos como enlaces con
    el título del puesto como texto del link.
    """
    jobs = []
    # Busca <a href="https://ar.computrabajo.com/...">Título del puesto</a>
    pattern = re.compile(
        r'<a[^>]+href="(https://[^"]*computrabajo[^"]*)"[^>]*>([^<]{5,150})</a>',
        re.IGNORECASE,
    )
    for url, title in pattern.findall(html):
        title = title.strip()
        if not title or "computrabajo" in title.lower():
            continue
        jobs.append({"title": title, "url": url})
    return jobs


def fetch_new_jobs() -> list:
    if not config.ENABLE_COMPUTRABAJO_EMAIL:
        return []
    if not config.GMAIL_USER or not config.GMAIL_APP_PASSWORD:
        print("[computrabajo_email] Faltan GMAIL_USER / GMAIL_APP_PASSWORD, se omite.")
        return []

    jobs = []
    try:
        imap = imaplib.IMAP4_SSL(IMAP_SERVER)
        imap.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
        imap.select("INBOX")

        # Solo correos de las últimas 24hs del remitente de Computrabajo, no leídos
        status, message_ids = imap.search(
            None, f'(FROM "{config.COMPUTRABAJO_SENDER_DOMAIN}" UNSEEN)'
        )
        if status != "OK":
            return []

        for msg_id in message_ids[0].split():
            status, data = imap.fetch(msg_id, "(RFC822)")
            if status != "OK":
                continue
            msg = email.message_from_bytes(data[0][1])

            html_body = ""
            if msg.is_multipart():
                for part in msg.walk():
                    if part.get_content_type() == "text/html":
                        html_body = part.get_payload(decode=True).decode(
                            part.get_content_charset() or "utf-8", errors="ignore"
                        )
                        break
            else:
                if msg.get_content_type() == "text/html":
                    html_body = msg.get_payload(decode=True).decode(
                        msg.get_content_charset() or "utf-8", errors="ignore"
                    )

            for raw_job in _extract_jobs_from_html(html_body):
                job_id = f"computrabajo:{raw_job['url'].strip('/')}"
                jobs.append({
                    "job_id": job_id,
                    "title": raw_job["title"],
                    "company": "",
                    "location": "",  # no siempre viene en el mail; se revisa manualmente
                    "modality": "",
                    "published_at": datetime.now(timezone.utc),  # llegó en la alerta de hoy
                    "url": raw_job["url"],
                    "source": "Computrabajo (alerta email)",
                })

            # Marcarlo como leído para no reprocesarlo mañana
            imap.store(msg_id, "+FLAGS", "\\Seen")

        imap.logout()
    except Exception as exc:  # noqa: BLE001
        print(f"[computrabajo_email] Error leyendo el mail: {exc}")

    return jobs
