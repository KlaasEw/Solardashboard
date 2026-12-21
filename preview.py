#!/usr/bin/env python3
"""Layout-Vorschau ohne Wechselrichter: zeichnet ein PNG mit erfundenen Tagesdaten.

    python3 preview.py                 # sonniger Tag, ohne Batterie
    python3 preview.py --battery       # mit Speicher-Kachel
    python3 preview.py --error         # mit Fehlerbalken
"""

from __future__ import annotations

import argparse
import math
import random
from datetime import datetime, time as dtime
from zoneinfo import ZoneInfo

from pv_anzeige.config import PROJECT_ROOT, TIMEZONE
from pv_anzeige.history import Sample, day_totals
from pv_anzeige.renderer import render_png
from pv_anzeige.sma_modbus import Measurement
from pv_anzeige.weather import WeatherSummary


def demo_samples(now: datetime, peak_w: float = 4200, charge_w: float = 0.0) -> list[Sample]:
    rnd = random.Random(42)
    start = datetime.combine(now.date(), dtime.min, now.tzinfo).timestamp()
    out = []
    for minute in range(0, int((now.timestamp() - start) // 60), 1):
        ts = start + minute * 60
        h = minute / 60
        sun = max(0.0, math.sin((h - 7) / 11 * math.pi)) if 7 < h < 18 else 0.0
        clouds = 0.55 + 0.45 * rnd.random() if 11 < h < 13.5 else 1.0
        pv = peak_w * sun**1.4 * clouds
        house = 250 + rnd.random() * 120
        if 7 <= h < 8 or 18 <= h < 20:
            house += 900
        if 12.0 <= h < 13.0:
            house += 1800  # Mittagessen kochen
        bat = min(charge_w, max(0.0, pv - house))  # Überschuss zuerst in den Speicher
        imp, exp = max(0.0, house - pv), max(0.0, pv - house - bat)
        out.append(Sample(ts, pv, house, imp, exp, bat, None, None))
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--battery", action="store_true")
    p.add_argument("--error", action="store_true")
    p.add_argument("--time", default="14:35", help="Uhrzeit der Vorschau (HH:MM)")
    p.add_argument("--out", default="vorschau.png", help="Dateiname im Ordner output/")
    args = p.parse_args()

    tz = ZoneInfo(TIMEZONE)
    hh, mm = map(int, args.time.split(":"))
    now = datetime.now(tz).replace(hour=hh, minute=mm, second=0, microsecond=0)
    samples = demo_samples(now, charge_w=850 if args.battery else 0.0)
    last = samples[-1]
    totals = day_totals(samples)
    m = Measurement(
        timestamp=now.timestamp(),
        state=307,
        ac_power_w=last.pv_w - last.battery_w,
        dc_power_a_w=last.pv_w / 0.97,
        dc_power_b_w=0,
        yield_today_kwh=totals.pv_kwh,
        yield_total_kwh=1234.5,
        grid_import_w=last.grid_import_w,
        grid_export_w=last.grid_export_w,
        battery_soc_pct=63 if args.battery else 0,
        battery_charge_w=last.battery_w,
        battery_discharge_w=0,
    )
    weather = WeatherSummary(ok=True, temperature_c=8.4, sky_text="teils bewölkt",
                             sun_hours_today=5.2, sun_hours_tomorrow=1.5)
    out = render_png(
        m, samples, totals, PROJECT_ROOT / "output" / args.out,
        weather=weather,
        error="Keine Verbindung zum Wechselrichter – letzte Werte von 14:20 Uhr" if args.error else None,
        show_battery=args.battery, now=now,
    )
    print(f"Vorschau gespeichert: {out}")


if __name__ == "__main__":
    main()
