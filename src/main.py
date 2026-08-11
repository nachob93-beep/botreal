"""
Punto de entrada. Este script es lo que corre GitHub Actions todos los días.

Flujo:
1. Scrapea ZonaJobs y Bumeran (Playwright).
2. Lee la alerta por email de Computrabajo (IMAP).
3. Filtra todo por rol + ubicación + antigüedad (src/filters.py).
4. Descarta lo que ya se envió antes (src/storage.py).
5. Manda un único resumen por Telegram.
6. Guarda el nuevo estado de "avisos ya enviados".
"""

from . import filters, storage, telegram_notifier
from .email_alerts import computrabajo_email_parser, linkedin_email_parser
from .scrapers import bumeran, zonajobs


def run() -> None:
    print("Iniciando búsqueda diaria de empleo...")

    all_jobs = []

    print("→ Scrapeando ZonaJobs...")
    all_jobs.extend(zonajobs.scrape())

    print("→ Scrapeando Bumeran...")
    all_jobs.extend(bumeran.scrape())

    print("→ Leyendo alerta de Computrabajo por email...")
    all_jobs.extend(computrabajo_email_parser.fetch_new_jobs())

    print("→ Leyendo alerta de LinkedIn por email...")
    all_jobs.extend(linkedin_email_parser.fetch_new_jobs())

    print(f"Total de avisos recolectados: {len(all_jobs)}")

    matched = [j for j in all_jobs if filters.job_matches(j)]
    print(f"Avisos que matchean tus criterios: {len(matched)}")

    seen = storage.load_seen()
    seen = storage.prune_old(seen)
    new_matches = storage.filter_new_jobs(matched, seen)
    print(f"Avisos nuevos (no notificados antes): {len(new_matches)}")

    telegram_notifier.send_daily_digest(new_matches)

    seen = storage.mark_as_seen(new_matches, seen)
    storage.save_seen(seen)

    print("Listo.")


if __name__ == "__main__":
    run()
