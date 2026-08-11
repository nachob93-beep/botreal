"""
Scraper de ZonaJobs (www.zonajobs.com.ar).

Es una aplicación en JavaScript, así que usamos Playwright (navegador headless)
en lugar de requests+BeautifulSoup.

IMPORTANTE: los selectores CSS de abajo son best-effort basados en la
estructura típica de portales de este tipo (tarjetas de aviso con título,
empresa, ubicación y fecha). Los sitios cambian su HTML con el tiempo sin
avisar, así que si un día este scraper devuelve 0 resultados, lo más probable
es que haya que actualizar los selectores. Ver README -> "Cómo depurar un
scraper roto".
"""

from datetime import datetime, timezone
from urllib.parse import urljoin

from playwright.sync_api import sync_playwright

from .. import config

BASE_URL = "https://www.zonajobs.com.ar"

# Selectores a ajustar si el sitio cambia su HTML.
SELECTOR_JOB_CARD = "a[data-testid='publishedAviso'], article.aviso, div.aviso-item"
SELECTOR_TITLE = "h2, h3, .aviso-titulo"
SELECTOR_COMPANY = ".aviso-empresa, [data-testid='publishedAviso-company']"
SELECTOR_LOCATION = ".aviso-ubicacion, [data-testid='publishedAviso-location']"
SELECTOR_DATE = "time, .aviso-fecha, [data-testid='publishedAviso-date']"


def _parse_relative_date(text: str):
    """
    Convierte textos tipo 'Hace 3 horas', 'Hoy', 'Ayer' a datetime UTC
    aproximado. Si no se puede interpretar, devuelve None (no descarta
    el aviso, ver filters.matches_age).
    """
    if not text:
        return None
    text = text.lower().strip()
    now = datetime.now(timezone.utc)

    try:
        if "hora" in text:
            n = int("".join(c for c in text if c.isdigit()) or 0)
            from datetime import timedelta
            return now - timedelta(hours=n)
        if "minuto" in text:
            n = int("".join(c for c in text if c.isdigit()) or 0)
            from datetime import timedelta
            return now - timedelta(minutes=n)
        if "hoy" in text:
            return now
        if "ayer" in text:
            from datetime import timedelta
            return now - timedelta(days=1)
        if "dia" in text or "día" in text:
            n = int("".join(c for c in text if c.isdigit()) or 0)
            from datetime import timedelta
            return now - timedelta(days=n)
    except ValueError:
        return None
    return None


def scrape() -> list:
    if not config.ENABLE_ZONAJOBS:
        return []

    jobs = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(
            user_agent=(
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                "(KHTML, like Gecko) Chrome/124.0 Safari/537.36"
            )
        )

        for search_url in config.ZONAJOBS_SEARCH_URLS:
            try:
                page.goto(search_url, wait_until="networkidle", timeout=30000)
                page.wait_for_timeout(2000)  # margen para hidratación JS

                cards = page.query_selector_all(SELECTOR_JOB_CARD)
                for card in cards:
                    title_el = card.query_selector(SELECTOR_TITLE)
                    company_el = card.query_selector(SELECTOR_COMPANY)
                    location_el = card.query_selector(SELECTOR_LOCATION)
                    date_el = card.query_selector(SELECTOR_DATE)

                    title = title_el.inner_text().strip() if title_el else ""
                    if not title:
                        continue

                    href = card.get_attribute("href") or ""
                    url = urljoin(BASE_URL, href)
                    job_id = f"zonajobs:{href.strip('/')}" if href else f"zonajobs:{title}"

                    jobs.append({
                        "job_id": job_id,
                        "title": title,
                        "company": company_el.inner_text().strip() if company_el else "",
                        "location": location_el.inner_text().strip() if location_el else "",
                        "modality": "",  # ZonaJobs suele mostrarlo en el detalle, no en la tarjeta
                        "published_at": _parse_relative_date(
                            date_el.inner_text() if date_el else ""
                        ),
                        "url": url,
                        "source": "ZonaJobs",
                    })
            except Exception as exc:  # noqa: BLE001
                print(f"[zonajobs] Error scrapeando {search_url}: {exc}")

        browser.close()

    return jobs
