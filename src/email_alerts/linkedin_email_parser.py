"""
LinkedIn no da API de empleos a desarrolladores individuales y tiene
historial de perseguir legalmente el scraping de su sitio, así que -- igual
que con Computrabajo -- usamos su alerta nativa por email y la re-filtramos
acá con tus criterios exactos (rol, zona, antigüedad), en vez de confiar en
su filtro.

SETUP (una sola vez):
1. En LinkedIn, andá a una búsqueda de empleo (ej: "Recursos Humanos" +
   ubicación Buenos Aires) y activá el toggle "Alerta de empleo" arriba de
   los resultados. Elegí frecuencia diaria.
2. Repetí la búsqueda para otras palabras clave si querés más cobertura
   (ej: "Liquidación de sueldos"), LinkedIn permite tener varias alertas
   activas a la vez.
3. Usa la misma cuenta de Gmail que ya configuraste para Computrabajo --
   no hace falta nada nuevo, este parser reusa GMAIL_USER / GMAIL_APP_PASSWORD.
"""

import email
import imaplib
import re
from datetime import datetime, timezone
from email.header import decode_header

from .. import config

IMAP_SERVER = "imap.gmail.com"
SENDER_DOMAIN = "linkedin.com"


def _extract_jobs_from_html(html: str) -> list:
    """
    Los mails de alerta de LinkedIn listan cada aviso como un link a
    linkedin.com/jobs/view/<id> con el título del puesto como texto del link
    (a veces con el nombre de la empresa en un <span> cercano, que acá no
    intentamos separar -- se filtra igual solo por el título).
    """
    jobs = []
    pattern = re.compile(
        r'<a[^>]+href="(https://[^"]*linkedin\.com/(?:comm/)?jobs/view/[^"]*)"[^>]*>([^<]{5,150})</a>',
        re.IGNORECASE,
    )
    for url, title in pattern.findall(html):
        title = title.strip()
        if not title or "linkedin" in title.lower() or "ver empleo" in title.lower():
            continue
        # LinkedIn agrega parámetros de tracking larguísimos a la URL; los
        # sacamos para que el job_id (usado para dedup) sea estable.
        clean_url = url.split("?")[0]
        jobs.append({"title": title, "url": clean_url})
    return jobs


def fetch_new_jobs() -> list:
    if not config.ENABLE_LINKEDIN_EMAIL:
        return []
    if not config.GMAIL_USER or not config.GMAIL_APP_PASSWORD:
        print("[linkedin_email] Faltan GMAIL_USER / GMAIL_APP_PASSWORD, se omite.")
        return []

    jobs = []
    try:
        imap = imaplib.IMAP4_SSL(IMAP_SERVER)
        imap.login(config.GMAIL_USER, config.GMAIL_APP_PASSWORD)
        imap.select("INBOX")

        status, message_ids = imap.search(None, f'(FROM "{SENDER_DOMAIN}" UNSEEN)')
        if status != "OK":
            return []

        for msg_id in message_ids[0].split():
            status, data = imap.fetch(msg_id, "(RFC822)")
            if status != "OK":
                continue
            msg = email.message_from_bytes(data[0][1])

            # Solo nos interesan los mails de alertas de empleo, no todo lo
            # que manda LinkedIn (invitaciones, notificaciones, etc.)
            subject = ""
            if msg.get("Subject"):
                subject = "".join(
                    part.decode(enc or "utf-8", errors="ignore") if isinstance(part, bytes) else part
                    for part, enc in decode_header(msg.get("Subject"))
                ).lower()
            is_job_alert = any(
                kw in subject for kw in ["empleo", "job alert", "empleos para ti", "nuevo empleo", "vacante"]
            )
            if not is_job_alert:
                continue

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
                job_id = f"linkedin:{raw_job['url'].rstrip('/')}"
                jobs.append({
                    "job_id": job_id,
                    "title": raw_job["title"],
                    "company": "",
                    "location": "",  # rara vez viene estructurada en el mail
                    "modality": "",
                    "published_at": datetime.now(timezone.utc),  # llegó en la alerta de hoy
                    "url": raw_job["url"],
                    "source": "LinkedIn (alerta email)",
                })

            imap.store(msg_id, "+FLAGS", "\\Seen")

        imap.logout()
    except Exception as exc:  # noqa: BLE001
        print(f"[linkedin_email] Error leyendo el mail: {exc}")

    return jobs
