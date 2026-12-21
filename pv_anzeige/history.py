"""Verlauf der Messwerte in einer kleinen SQLite-Datei (ein Eintrag pro Abfrage)."""

from __future__ import annotations

import sqlite3
import sys
import time
from dataclasses import dataclass
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

from pv_anzeige.config import (
    HISTORY_DB_PATH,
    HISTORY_KEEP_DAYS,
    HISTORY_MAX_GAP_SECONDS,
    TIMEZONE,
)
from pv_anzeige.sma_modbus import Measurement

_SCHEMA = """
CREATE TABLE IF NOT EXISTS samples (
    ts            INTEGER PRIMARY KEY,
    pv_w          REAL,
    house_w       REAL,
    grid_import_w REAL,
    grid_export_w REAL,
    battery_w     REAL,
    battery_soc   REAL,
    yield_today   REAL
)
"""


@dataclass(frozen=True)
class Sample:
    ts: float
    pv_w: float
    house_w: float
    grid_import_w: float
    grid_export_w: float
    battery_w: float
    battery_soc: float | None
    yield_today: float | None


@dataclass(frozen=True)
class DayTotals:
    """Tagessummen in kWh, aus den Messpunkten aufintegriert."""

    pv_kwh: float
    house_kwh: float
    import_kwh: float
    export_kwh: float

    @property
    def self_sufficiency_pct(self) -> float | None:
        """Autarkie: Anteil des Verbrauchs, der nicht aus dem Netz kam."""
        if self.house_kwh <= 0.01:
            return None
        return max(0.0, min(100.0, 100.0 * (1 - self.import_kwh / self.house_kwh)))


class History:
    def __init__(self, path: Path = HISTORY_DB_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        try:
            self._db = self._open(path)
        except sqlite3.OperationalError:
            raise  # z. B. gesperrt oder keine Rechte: Datei nicht anfassen
        except sqlite3.DatabaseError as exc:
            # Beschädigt (z. B. nach Stromausfall): beiseitelegen, neu anfangen
            broken = path.with_name(path.name + ".defekt")
            print(f"Verlauf beschädigt ({exc}), gesichert als {broken.name}", file=sys.stderr)
            path.replace(broken)
            self._db = self._open(path)

    @staticmethod
    def _open(path: Path) -> sqlite3.Connection:
        db = sqlite3.connect(str(path))
        try:
            result = db.execute("PRAGMA quick_check").fetchone()[0]
            if result != "ok":
                raise sqlite3.DatabaseError(result)
            db.execute(_SCHEMA)
            db.commit()
        except sqlite3.Error:
            db.close()
            raise
        return db

    def close(self) -> None:
        self._db.close()

    def add(self, m: Measurement) -> None:
        self._db.execute(
            "INSERT OR REPLACE INTO samples VALUES (?,?,?,?,?,?,?,?)",
            (
                int(m.timestamp),
                m.pv_w,
                m.house_w,
                m.grid_import_w or 0.0,
                m.grid_export_w or 0.0,
                m.battery_w,
                m.battery_soc_pct,
                m.yield_today_kwh,
            ),
        )
        self._db.commit()

    def prune(self, keep_days: int = HISTORY_KEEP_DAYS) -> None:
        cutoff = int(time.time() - keep_days * 86400)
        self._db.execute("DELETE FROM samples WHERE ts < ?", (cutoff,))
        self._db.commit()

    def day(self, day: datetime | None = None) -> list[Sample]:
        """Alle Messpunkte des (lokalen) Kalendertags, Standard: heute."""
        tz = ZoneInfo(TIMEZONE)
        d = (day or datetime.now(tz)).astimezone(tz).date()
        start = datetime.combine(d, dtime.min, tz).timestamp()
        rows = self._db.execute(
            "SELECT * FROM samples WHERE ts >= ? AND ts < ? ORDER BY ts",
            (int(start), int(start + 86400)),
        ).fetchall()
        return [Sample(*row) for row in rows]


def day_totals(samples: list[Sample], max_gap: float = HISTORY_MAX_GAP_SECONDS) -> DayTotals:
    """Trapez-Integration der Leistungen; Lücken > ``max_gap`` werden übersprungen."""
    pv = house = imp = exp = 0.0
    for a, b in zip(samples, samples[1:]):
        dt = b.ts - a.ts
        if dt <= 0 or dt > max_gap:
            continue
        h = dt / 3600.0 / 1000.0  # W·s -> kWh
        pv += (a.pv_w + b.pv_w) / 2 * h
        house += (a.house_w + b.house_w) / 2 * h
        imp += (a.grid_import_w + b.grid_import_w) / 2 * h
        exp += (a.grid_export_w + b.grid_export_w) / 2 * h
    return DayTotals(pv_kwh=pv, house_kwh=house, import_kwh=imp, export_kwh=exp)
