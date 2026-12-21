"""Wetter und Sonnenaussicht aus DWD Open Data (Bright-Sky-Gateway)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import requests

from pv_anzeige.config import (
    BRIGHTSKY_BASE_URL,
    TIMEZONE,
    WEATHER_HTTP_TIMEOUT_SECONDS,
    WEATHER_LAT,
    WEATHER_LON,
)

_ICON_DE = {
    "clear-day": "klar",
    "clear-night": "klar",
    "partly-cloudy-day": "teils bewölkt",
    "partly-cloudy-night": "teils bewölkt",
    "cloudy": "bewölkt",
    "fog": "Nebel",
    "wind": "windig",
    "rain": "Regen",
    "sleet": "Schneeregen",
    "snow": "Schnee",
    "hail": "Hagel",
    "thunderstorm": "Gewitter",
}


@dataclass(frozen=True)
class WeatherSummary:
    ok: bool
    temperature_c: float | None = None
    sky_text: str = ""
    sun_hours_today: float | None = None
    sun_hours_tomorrow: float | None = None
    error: str | None = None


def _sun_hours(records: list[dict]) -> float | None:
    minutes = [r.get("sunshine") for r in records if isinstance(r.get("sunshine"), (int, float))]
    if not minutes:
        return None
    return sum(minutes) / 60.0


def fetch_weather_summary(
    lat: float | None = WEATHER_LAT,
    lon: float | None = WEATHER_LON,
    timeout: float = WEATHER_HTTP_TIMEOUT_SECONDS,
) -> WeatherSummary:
    """Aktuelles Wetter + Sonnenstunden heute/morgen. Fehler -> ``ok=False``."""
    if lat is None or lon is None:
        return WeatherSummary(ok=False, error="Keine Koordinaten konfiguriert")

    base = BRIGHTSKY_BASE_URL.rstrip("/")
    headers = {"Accept": "application/json"}
    try:
        cur = requests.get(
            f"{base}/current_weather",
            params={"lat": lat, "lon": lon},
            timeout=timeout,
            headers=headers,
        )
        cur.raise_for_status()
        w = cur.json().get("weather") or {}

        tz = ZoneInfo(TIMEZONE)
        today = datetime.now(tz).date()
        tomorrow = today + timedelta(days=1)
        fc = requests.get(
            f"{base}/weather",
            params={
                "lat": lat,
                "lon": lon,
                "date": today.isoformat(),
                "last_date": (tomorrow + timedelta(days=1)).isoformat(),
                "tz": TIMEZONE,
            },
            timeout=timeout,
            headers=headers,
        )
        fc.raise_for_status()
        hourly = fc.json().get("weather") or []
    except (requests.RequestException, ValueError, AttributeError) as exc:
        return WeatherSummary(ok=False, error=str(exc))

    by_day: dict[str, list[dict]] = {today.isoformat(): [], tomorrow.isoformat(): []}
    for rec in hourly:
        day = str(rec.get("timestamp", ""))[:10]
        if day in by_day:
            by_day[day].append(rec)

    temp = w.get("temperature")
    return WeatherSummary(
        ok=True,
        temperature_c=float(temp) if isinstance(temp, (int, float)) else None,
        sky_text=_ICON_DE.get(str(w.get("icon")), ""),
        sun_hours_today=_sun_hours(by_day[today.isoformat()]),
        sun_hours_tomorrow=_sun_hours(by_day[tomorrow.isoformat()]),
    )
