"""
Guarda qué avisos ya fueron notificados para no repetir (evitar spam).
Se persiste como JSON en el repo; el workflow de GitHub Actions lo
commitea de vuelta después de cada corrida.
"""

import json
import os
from datetime import datetime, timedelta, timezone

from . import config

# Cuántos días mantenemos un job_id en el historial antes de "olvidarlo"
# (para que el archivo no crezca para siempre).
RETENTION_DAYS = 30


def load_seen() -> dict:
    if not os.path.exists(config.SEEN_JOBS_PATH):
        return {}
    try:
        with open(config.SEEN_JOBS_PATH, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, FileNotFoundError):
        return {}


def save_seen(seen: dict) -> None:
    os.makedirs(os.path.dirname(config.SEEN_JOBS_PATH), exist_ok=True)
    with open(config.SEEN_JOBS_PATH, "w", encoding="utf-8") as f:
        json.dump(seen, f, ensure_ascii=False, indent=2)


def prune_old(seen: dict) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=RETENTION_DAYS)
    pruned = {}
    for job_id, seen_at_str in seen.items():
        try:
            seen_at = datetime.fromisoformat(seen_at_str)
        except ValueError:
            continue
        if seen_at >= cutoff:
            pruned[job_id] = seen_at_str
    return pruned


def filter_new_jobs(jobs: list, seen: dict) -> list:
    return [j for j in jobs if j["job_id"] not in seen]


def mark_as_seen(jobs: list, seen: dict) -> dict:
    now_iso = datetime.now(timezone.utc).isoformat()
    for j in jobs:
        seen[j["job_id"]] = now_iso
    return seen
