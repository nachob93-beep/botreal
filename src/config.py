"""
Configuración central de la búsqueda de empleo.
Editá esta lista para ajustar tus criterios sin tocar el resto del código.
"""

import os

# ---------------------------------------------------------------------------
# ROLES / PALABRAS CLAVE
# Un aviso matchea si el TÍTULO contiene alguna de estas palabras (no distingue
# mayúsculas/tildes, ver src/filters.py -> normalize()).
# ---------------------------------------------------------------------------
ROLE_KEYWORDS = [
    "analista de recursos humanos",
    "analista rrhh",
    "administracion de personal",
    "administrativo de personal",
    "liquidacion de sueldos",
    "liquidador de sueldos",
    "liquidador/a de sueldos",
    "recursos humanos",
    "rrhh",
    "hr generalist",
    "hr analyst",
    "payroll",
]

# ---------------------------------------------------------------------------
# UBICACIONES
# Un aviso matchea si la ciudad/zona publicada contiene alguna de estas,
# O si la modalidad es remota (ver MODALITIES abajo).
# ---------------------------------------------------------------------------
LOCATION_KEYWORDS = [
    "campana",
    "zarate",
    "zárate",
    "pilar",
    "general rodriguez",
    "gral. rodriguez",
    "gral rodriguez",
    "lujan",
    "luján",
    "canuelas",
    "cañuelas",
]

# Modalidades aceptadas: onsite, hibrido, remoto -> todas sirven según lo que
# pediste, así que no filtramos por modalidad, solo la mostramos en el mensaje.
MODALITIES_ALL_VALID = True

# ---------------------------------------------------------------------------
# ANTIGÜEDAD MÁXIMA DEL AVISO (en horas)
# ---------------------------------------------------------------------------
MAX_AGE_HOURS = 24

# ---------------------------------------------------------------------------
# PORTALES A CONSULTAR
# ---------------------------------------------------------------------------
ENABLE_ZONAJOBS = True
ENABLE_BUMERAN = True
ENABLE_COMPUTRABAJO_EMAIL = True  # via alerta por email, no scraping directo
ENABLE_LINKEDIN_EMAIL = True  # via alerta por email, no scraping directo

ZONAJOBS_SEARCH_URLS = [
    # Búsqueda amplia por "recursos humanos" en todo el país, filtramos
    # ubicación y rol nosotros después con más precisión.
    "https://www.zonajobs.com.ar/empleos-busqueda-recursos-humanos.html",
]

BUMERAN_SEARCH_URLS = [
    "https://www.bumeran.com.ar/empleos-busqueda-recursos-humanos.html",
]

# ---------------------------------------------------------------------------
# TELEGRAM (se leen de variables de entorno / GitHub Secrets, no hardcodear)
# ---------------------------------------------------------------------------
TELEGRAM_BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.environ.get("TELEGRAM_CHAT_ID", "")

# ---------------------------------------------------------------------------
# EMAIL (para leer las alertas nativas de Computrabajo y LinkedIn)
# Misma cuenta de Gmail para ambas.
# ---------------------------------------------------------------------------
GMAIL_USER = os.environ.get("GMAIL_USER", "")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
COMPUTRABAJO_SENDER_DOMAIN = "computrabajo.com"

# ---------------------------------------------------------------------------
# ALMACENAMIENTO DE AVISOS YA ENVIADOS (evita duplicados/spam)
# ---------------------------------------------------------------------------
SEEN_JOBS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "seen_jobs.json"
)
