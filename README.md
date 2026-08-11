# Job Alert Bot — Búsqueda diaria de empleo (RRHH, zona norte/oeste GBA)

Busca avisos nuevos en ZonaJobs, Bumeran, Computrabajo y LinkedIn todos los
días y te manda un resumen por Telegram con los que matchean tus criterios:

- **Roles:** Analista de RRHH, Administración de personal, Liquidación de
  sueldos, y roles relacionados (editable en `src/config.py`)
- **Zonas:** Campana, Zárate, Pilar, General Rodríguez, Luján, Cañuelas (+ remoto)
- **Antigüedad:** solo avisos de las últimas 24hs
- **Modalidad:** presencial, híbrido o remoto — todas sirven

## Por qué Computrabajo y LinkedIn funcionan distinto

Computrabajo bloquea el scraping automatizado en su `robots.txt`, y LinkedIn
no da API pública para esto y persigue legalmente el scraping de su sitio.
En vez de saltarnos esas restricciones, usamos la función de alerta por
email de cada uno (que vos activás una vez) y las re-filtramos acá con
criterios más estrictos, así no te llega el spam que mandan sus alertas
nativas sin filtrar bien.

ZonaJobs y Bumeran sí se scrapean directo con un navegador headless
(Playwright), porque son apps de JavaScript sin HTML estático y no
restringen el acceso de bots en su `robots.txt`.

## Setup (una sola vez, ~15-20 minutos)

### 1. Crear el bot de Telegram
1. Abrí Telegram, buscá **@BotFather**, mandale `/newbot` y seguí los pasos.
2. Te va a dar un **token** (algo como `123456:ABC-...`) → guardalo. 8781321750:AAHarlJ8S7JUIiVDkACNPSwlsbb1ly3xqBs
3. Buscá tu bot recién creado por su username y mandale cualquier mensaje
   (ej: "hola") para iniciar la conversación.
4. Abrí en el navegador, reemplazando `<TU_TOKEN>`:
   `https://api.telegram.org/bot<TU_TOKEN>/getUpdates`
5. Buscá `"chat":{"id":` en la respuesta — ese número es tu **chat_id**. -- 902720755

### 2. Activar las alertas de Computrabajo y LinkedIn + Gmail para leerlas
1. En [ar.computrabajo.com](https://ar.computrabajo.com), buscá "recursos
   humanos", activá "¿Te avisamos si hay nuevas ofertas?" con frecuencia diaria.
2. En LinkedIn, hacé una búsqueda de empleo (ej: "Recursos Humanos",
   ubicación Buenos Aires) y activá el toggle **"Alerta de empleo"** arriba
   de los resultados, con frecuencia diaria. Podés repetir esto con otras
   búsquedas (ej: "Liquidación de sueldos") para más cobertura — LinkedIn
   permite varias alertas activas.
3. Necesitás una cuenta de Gmail (puede ser una nueva, dedicada solo a esto)
   con verificación en 2 pasos activada. Ahí te van a llegar ambas alertas.
4. Generá una "contraseña de aplicación" en
   https://myaccount.google.com/apppasswords → guardala (no es tu contraseña normal).

### 3. Subir este proyecto a GitHub
```bash
cd job-alert-bot
git init
git add .
git commit -m "Setup inicial"
gh repo create job-alert-bot --private --source=. --push
# o subilo manualmente desde github.com si no tenés gh CLI
```

### 4. Configurar los secrets en GitHub
En tu repo → **Settings → Secrets and variables → Actions → New repository secret**,
agregá estos 4:

| Secret | Valor |
|---|---|
| `TELEGRAM_BOT_TOKEN` | El token del paso 1 |
| `TELEGRAM_CHAT_ID` | El chat_id del paso 1 |
| `GMAIL_USER` | Tu email de Gmail |
| `GMAIL_APP_PASSWORD` | La contraseña de aplicación del paso 2 |

### 5. Probarlo manualmente
En tu repo → pestaña **Actions** → "Búsqueda diaria de empleo" →
**Run workflow**. Revisá los logs; si todo está bien configurado, en un
par de minutos te llega el primer mensaje a Telegram.

A partir de ahí corre solo, todos los días a las 09:00 (hora Argentina).

## Cómo depurar un scraper roto

Los sitios cambian su HTML sin avisar. Si un día ZonaJobs o Bumeran dejan de
traer resultados:

1. Mirá los logs de la Action (dice cuántos avisos encontró cada scraper).
2. Si dice 0, el selector CSS cambió. Entrá al sitio con el navegador,
   inspeccioná (F12) una tarjeta de aviso, y actualizá las constantes
   `SELECTOR_*` en `src/scrapers/zonajobs.py` o `bumeran.py`.
3. Si Bumeran/ZonaJobs empiezan a bloquear el navegador headless (aparece
   un captcha o página en blanco), avisame y lo resolvemos — hay opciones
   como espaciar más las requests o rotar user-agents, pero no vamos a
   usar técnicas para evadir bloqueos anti-bot activos.

## Ajustar criterios de búsqueda

Todo se edita en `src/config.py`:
- `ROLE_KEYWORDS`: palabras que deben aparecer en el título del aviso
- `LOCATION_KEYWORDS`: ciudades/zonas válidas
- `MAX_AGE_HOURS`: antigüedad máxima del aviso

## Costos

- GitHub Actions: gratis (el uso diario de este bot es mínimo, muy por
  debajo del límite gratuito de repos privados)
- Telegram: gratis
- Gmail: gratis

## Limitación conocida

Las alertas de Computrabajo y LinkedIn por email no siempre incluyen la
ubicación de forma estructurada, así que para esos avisos el filtro de zona
busca la ciudad dentro del título del puesto. Si el título no menciona la
ciudad, ese aviso no va a matchear aunque sea de tu zona — es un trade-off
por evitar scrapear sitios que lo prohíben explícitamente. Si te genera
muchos falsos negativos, una alternativa es crear alertas separadas por
ciudad en cada portal (si te lo permiten) en vez de una sola alerta
genérica de "recursos humanos".
