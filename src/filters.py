"""
Lógica de filtrado: decide si un aviso de trabajo matchea tus criterios.
"""

import unicodedata
from datetime import datetime, timedelta, timezone

from . import config


def normalize(text: str) -> str:
    """Minúsculas y sin tildes, para comparar sin problemas de acentos."""
    if not text:
        return ""
    text = text.lower().strip()
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    return text


def matches_role(title: str) -> bool:
    norm_title = normalize(title)
    return any(normalize(kw) in norm_title for kw in config.ROLE_KEYWORDS)


def matches_location(location: str, modality: str = "", title: str = "") -> bool:
    """
    Matchea si la ubicación publicada (o, en su defecto, el título -- útil
    para la alerta de Computrabajo por email, que no siempre trae ubicación
    estructurada) contiene alguna ciudad de la lista, o si el aviso es
    remoto (siempre válido según tu configuración).
    """
    norm_loc = normalize(location)
    norm_title = normalize(title)
    norm_mod = normalize(modality)

    if "remoto" in norm_mod or "remote" in norm_mod:
        return True

    return any(
        normalize(city) in norm_loc or normalize(city) in norm_title
        for city in config.LOCATION_KEYWORDS
    )


def matches_age(published_at: datetime) -> bool:
    """published_at debe estar en UTC (timezone-aware)."""
    if published_at is None:
        # Si no pudimos determinar la fecha, preferimos no descartarlo
        # pero lo marcamos para revisión manual (mejor un falso positivo
        # ocasional que perder un aviso válido).
        return True
    now = datetime.now(timezone.utc)
    return (now - published_at) <= timedelta(hours=config.MAX_AGE_HOURS)


def job_matches(job: dict) -> bool:
    """
    job es un dict con al menos: title, location, modality, published_at
    """
    return (
        matches_role(job.get("title", ""))
        and matches_location(
            job.get("location", ""), job.get("modality", ""), job.get("title", "")
        )
        and matches_age(job.get("published_at"))
    )
