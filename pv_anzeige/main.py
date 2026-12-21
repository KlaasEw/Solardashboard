"""Hauptschleife: Wechselrichter abfragen, Verlauf speichern, PNG zeichnen."""

from __future__ import annotations

import argparse
import signal
import sys
import threading
import time
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from pv_anzeige.config import (
    DISPLAY_INTERVAL_SECONDS,
    INVERTER_HOST,
    OUTPUT_PNG_PATH,
    POLL_INTERVAL_SECONDS,
    SHOW_BATTERY,
    TIMEZONE,
    WEATHER_REFRESH_SECONDS,
)
from pv_anzeige.history import History, day_totals
from pv_anzeige.renderer import fmt_power, render_png
from pv_anzeige.sma_modbus import Measurement, ModbusError, read_measurement
from pv_anzeige.weather import WeatherSummary, fetch_weather_summary

_shutdown = threading.Event()


def _request_shutdown(_signum: int | None = None, _frame: object | None = None) -> None:
    _shutdown.set()


def _clock_ok() -> bool:
    """Der Pi hat keine Uhr mit Batterie: nach dem Einschalten erst NTP abwarten."""
    if not Path("/run/systemd/timesync").is_dir():
        return True  # kein systemd-timesyncd (z. B. am Mac)
    return Path("/run/systemd/timesync/synchronized").exists()


class App:
    def __init__(self) -> None:
        self.history = History()
        self.last: Measurement | None = None
        self.last_ok_at: float | None = None
        self.error_since: float | None = None
        self.battery_seen = False
        self.weather: WeatherSummary | None = None
        self.weather_at = 0.0
        self.last_render = 0.0
        self.last_render_day: str | None = None

    # -- Daten -----------------------------------------------------------------
    def poll(self) -> None:
        try:
            m = read_measurement()
        except ModbusError as exc:
            if self.error_since is None:
                self.error_since = time.time()
            print(f"Fehler Modbus ({INVERTER_HOST}): {exc}", file=sys.stderr)
            return
        self.last, self.last_ok_at, self.error_since = m, m.timestamp, None
        self.battery_seen = self.battery_seen or m.has_battery
        if _clock_ok():
            self.history.add(m)
        else:
            print("Uhrzeit noch nicht synchronisiert - Messpunkt nicht gespeichert.", file=sys.stderr)
        print(
            f"{datetime.now():%H:%M:%S}  PV {fmt_power(m.pv_w):>8}  Haus {fmt_power(m.house_w):>8}  "
            f"Bezug {fmt_power(m.grid_import_w):>8}  Einsp. {fmt_power(m.grid_export_w):>8}  "
            f"WR-Zähler {m.yield_today_kwh} kWh  [{m.state_text}]"
        )

    def refresh_weather(self) -> None:
        if time.time() - self.weather_at < WEATHER_REFRESH_SECONDS:
            return
        fresh = fetch_weather_summary()
        self.weather_at = time.time()
        if fresh.ok or self.weather is None:
            self.weather = fresh
        if not fresh.ok and fresh.error and "Koordinaten" not in fresh.error:
            print(f"Hinweis Wetter: {fresh.error}", file=sys.stderr)

    # -- Anzeige ---------------------------------------------------------------
    def _show_battery(self) -> bool:
        if SHOW_BATTERY == "auto":
            return self.battery_seen
        return bool(SHOW_BATTERY)

    def _error_text(self) -> str | None:
        if self.error_since is None:
            return None
        if self.last_ok_at is None:
            return "Keine Verbindung zum Wechselrichter"
        since = datetime.fromtimestamp(self.last_ok_at, ZoneInfo(TIMEZONE))
        return f"Keine Verbindung zum Wechselrichter – letzte Werte von {since:%H:%M} Uhr"

    def render(self, force: bool = False) -> None:
        now = datetime.now(ZoneInfo(TIMEZONE))
        new_day = self.last_render_day != now.date().isoformat()
        if not force and not new_day and time.time() - self.last_render < DISPLAY_INTERVAL_SECONDS:
            return
        self.refresh_weather()
        samples = self.history.day(now)
        path = render_png(
            self.last,
            samples,
            day_totals(samples),
            OUTPUT_PNG_PATH,
            weather=self.weather,
            error=self._error_text(),
            show_battery=self._show_battery(),
            now=now,
        )
        self.last_render = time.time()
        if new_day:
            self.history.prune()
        self.last_render_day = now.date().isoformat()
        print(f"PNG gespeichert: {path}")


def run(once: bool = False) -> int:
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _request_shutdown)
    signal.signal(signal.SIGINT, _request_shutdown)

    app = App()
    if once:
        app.poll()
        app.render(force=True)
        return 0 if app.last else 1

    print(
        f"Abfrage alle {POLL_INTERVAL_SECONDS} s, Display alle {DISPLAY_INTERVAL_SECONDS} s. "
        f"PNG: {OUTPUT_PNG_PATH}\nBeenden: Strg+C bzw. sudo systemctl stop pv-anzeige.service"
    )
    had_error = False
    while not _shutdown.is_set():
        app.poll()
        # Verbindungsabbruch bzw. -wiederkehr sofort anzeigen, sonst im Display-Takt
        error_now = app.error_since is not None
        app.render(force=error_now != had_error)
        had_error = error_now
        if _shutdown.wait(timeout=POLL_INTERVAL_SECONDS):
            break
    app.history.close()
    print("\nProgramm beendet.")
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(description="PV-Anzeige: Modbus → Verlauf → PNG")
    parser.add_argument("--once", action="store_true", help="Einmal abfragen, PNG zeichnen, beenden")
    args = parser.parse_args()
    raise SystemExit(run(once=args.once))
