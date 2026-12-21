"""Konfiguration des Solardashboards (Wechselrichter, Intervalle, Display, Wetter).

Eigene Werte (IP-Adresse, Koordinaten, ...) gehören in ``pv_anzeige/config_local.py``.
Die Datei überschreibt die Vorgaben hier und wird nicht ins Git-Repo aufgenommen.
Vorlage: ``pv_anzeige/config_local.example.py``.
"""

from pathlib import Path

PACKAGE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = PACKAGE_DIR.parent

# --- Wechselrichter (SMA Sunny Tripower 5.0 SE, Modbus TCP) -----------------
# Feste IP am besten in der Fritz!Box reservieren („Diesem Netzwerkgerät immer
# die gleiche IPv4-Adresse zuweisen“), sonst kann sie sich nach einem Neustart ändern.
INVERTER_HOST = "192.168.178.100"  # Beispiel, eigene Adresse in config_local.py
INVERTER_PORT = 502
INVERTER_UNIT_ID = 3
MODBUS_TIMEOUT_SECONDS = 5.0

# --- Intervalle --------------------------------------------------------------
# Messwerte abfragen und im Verlauf speichern
POLL_INTERVAL_SECONDS = 60
# Display höchstens so oft neu zeichnen (E-Ink: nicht unter ~180 s gehen)
DISPLAY_INTERVAL_SECONDS = 300

# --- Batterie ----------------------------------------------------------------
# "auto": Batterie-Kachel nur anzeigen, wenn der Wechselrichter echte Werte liefert
# True / False: immer bzw. nie anzeigen
SHOW_BATTERY = "auto"

# --- Display (Waveshare 7,5" V2) ---------------------------------------------
DISPLAY_WIDTH = 800
DISPLAY_HEIGHT = 480
OUTPUT_PNG_PATH = PROJECT_ROOT / "output" / "pv_anzeige.png"
# 4: Graustufen-Modus des Panels — glatte Schrift, aber jedes Update ist ein voller
#    Refresh (kurzes Flackern, kein Partial-Refresh möglich).
# 2: reines Schwarz/Weiß — etwas pixeligere Kanten, dafür flackerfreie Partial-Updates.
DISPLAY_GRAY_LEVELS = 4
TITLE = "Solaranlage"
# Obergrenze der Y-Achse im Tagesdiagramm (W); wird bei höheren Werten automatisch erweitert
CHART_MIN_MAX_W = 3000

# --- Verlauf -----------------------------------------------------------------
HISTORY_DB_PATH = PROJECT_ROOT / "data" / "verlauf.sqlite3"
HISTORY_KEEP_DAYS = 400
# Lücken zwischen zwei Messpunkten, die größer sind, werden nicht aufsummiert
HISTORY_MAX_GAP_SECONDS = 600

# --- Wetter (DWD Open Data über Bright Sky, https://api.brightsky.dev/) -------
# Koordinaten des Standorts in config_local.py eintragen. Bei None: keine Wetterzeile.
WEATHER_LAT: float | None = None
WEATHER_LON: float | None = None
BRIGHTSKY_BASE_URL = "https://api.brightsky.dev"
WEATHER_HTTP_TIMEOUT_SECONDS = 12.0
WEATHER_REFRESH_SECONDS = 1800

TIMEZONE = "Europe/Berlin"

# --- Eigene Werte (nicht im Repo) ---------------------------------------------
try:
    from pv_anzeige.config_local import *  # noqa: E402, F403
except ModuleNotFoundError as exc:
    if exc.name != "pv_anzeige.config_local":
        raise
