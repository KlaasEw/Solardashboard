"""Messwerte per Modbus TCP aus dem SMA-Wechselrichter lesen (nur lesend).

Ohne externe Abhängigkeiten: Modbus TCP, Funktionscode 0x03, direkt über ``socket``.
Registeradressen laut SMA-Modbus-Registerliste (Sunny Tripower Smart Energy).
"""

from __future__ import annotations

import socket
import struct
import time
from dataclasses import dataclass

from pv_anzeige.config import (
    INVERTER_HOST,
    INVERTER_PORT,
    INVERTER_UNIT_ID,
    MODBUS_TIMEOUT_SECONDS,
)

# SMA kennzeichnet „kein Wert“ mit diesen Rohwerten
_NAN = {
    "U32": {0xFFFFFFFF, 0xFFFFFFFD},
    "S32": {-0x80000000},
}

# Feldname -> (Register, Typ, Teiler)
REGISTERS: dict[str, tuple[int, str, float]] = {
    "state": (30201, "U32", 1),
    "ac_power_w": (30775, "S32", 1),
    "dc_power_a_w": (30773, "S32", 1),
    "dc_power_b_w": (30961, "S32", 1),
    "yield_today_kwh": (30535, "U32", 1000),
    "yield_total_kwh": (30529, "U32", 1000),
    "grid_import_w": (30865, "S32", 1),
    "grid_export_w": (30867, "S32", 1),
    "battery_soc_pct": (30845, "U32", 1),
    "battery_charge_w": (31393, "U32", 1),
    "battery_discharge_w": (31395, "U32", 1),
}

STATE_TEXT = {35: "Fehler", 303: "Aus", 307: "Ok", 455: "Warnung"}


class ModbusError(OSError):
    """Verbindungs- oder Protokollfehler bei der Modbus-Abfrage."""


@dataclass(frozen=True)
class Measurement:
    """Ein Satz Momentanwerte. Leistungen in W, Energien in kWh."""

    timestamp: float
    state: int | None
    ac_power_w: float | None
    dc_power_a_w: float | None
    dc_power_b_w: float | None
    yield_today_kwh: float | None
    yield_total_kwh: float | None
    grid_import_w: float | None
    grid_export_w: float | None
    battery_soc_pct: float | None
    battery_charge_w: float | None
    battery_discharge_w: float | None

    @property
    def state_text(self) -> str:
        return STATE_TEXT.get(self.state, "?") if self.state is not None else "?"

    @property
    def pv_dc_w(self) -> float:
        """Leistung der Module (DC), vor den Verlusten im Wechselrichter."""
        return max(0.0, (self.dc_power_a_w or 0) + (self.dc_power_b_w or 0))

    @property
    def pv_w(self) -> float:
        """Nutzbare Sonnenleistung: WR-Ausgang + Batterieladung − Entladung.

        So geht die Anzeige auf: Sonne + Bezug + Entladung = Haus + Einspeisung + Ladung.
        Nach oben durch die Modulleistung begrenzt, damit Batterieverluste nachts
        nicht als Sonne erscheinen.
        """
        return min(self.pv_dc_w, max(0.0, (self.ac_power_w or 0) + self.battery_w))

    @property
    def battery_w(self) -> float:
        """Positiv = Batterie lädt, negativ = Batterie entlädt."""
        return (self.battery_charge_w or 0) - (self.battery_discharge_w or 0)

    @property
    def house_w(self) -> float:
        """Hausverbrauch = WR-Ausgang + Netzbezug − Einspeisung."""
        return max(
            0.0,
            (self.ac_power_w or 0) + (self.grid_import_w or 0) - (self.grid_export_w or 0),
        )

    @property
    def has_battery(self) -> bool:
        return bool(
            (self.battery_soc_pct or 0) > 0
            or (self.battery_charge_w or 0) > 0
            or (self.battery_discharge_w or 0) > 0
        )


class _Client:
    def __init__(self, host: str, port: int, unit: int, timeout: float) -> None:
        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._unit = unit
        self._tid = 0

    def close(self) -> None:
        self._sock.close()

    def __enter__(self) -> _Client:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    def _recv_exact(self, n: int) -> bytes:
        buf = b""
        while len(buf) < n:
            chunk = self._sock.recv(n - len(buf))
            if not chunk:
                raise ModbusError("Verbindung vom Wechselrichter geschlossen")
            buf += chunk
        return buf

    def read(self, address: int, count: int) -> bytes:
        self._tid = (self._tid + 1) & 0xFFFF
        pdu = struct.pack(">BHH", 0x03, address, count)
        self._sock.sendall(struct.pack(">HHHB", self._tid, 0, len(pdu) + 1, self._unit) + pdu)
        tid, _proto, length, _unit = struct.unpack(">HHHB", self._recv_exact(7))
        body = self._recv_exact(length - 1)
        if tid != self._tid:
            raise ModbusError(f"Unerwartete Transaktions-ID {tid}")
        if body[0] & 0x80:
            raise ModbusError(f"Modbus-Exception {body[1]} bei Register {address}")
        return body[2 : 2 + body[1]]


def _decode(raw: bytes, typ: str, div: float) -> float | None:
    val = struct.unpack(">i" if typ == "S32" else ">I", raw[:4])[0]
    if val in _NAN[typ]:
        return None
    return val / div


def read_measurement(
    host: str = INVERTER_HOST,
    port: int = INVERTER_PORT,
    unit: int = INVERTER_UNIT_ID,
    timeout: float = MODBUS_TIMEOUT_SECONDS,
) -> Measurement:
    """Liest alle Werte aus ``REGISTERS``. Wirft ``ModbusError`` bei Problemen."""
    values: dict[str, float | None] = {}
    try:
        with _Client(host, port, unit, timeout) as client:
            for name, (addr, typ, div) in REGISTERS.items():
                values[name] = _decode(client.read(addr, 2), typ, div)
    except (OSError, struct.error) as exc:
        if isinstance(exc, ModbusError):
            raise
        raise ModbusError(str(exc)) from exc

    state = values.pop("state")
    return Measurement(
        timestamp=time.time(),
        state=int(state) if state is not None else None,
        **values,  # type: ignore[arg-type]
    )
