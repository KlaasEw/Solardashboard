#!/usr/bin/env python3
"""Liest wichtige Messwerte per Modbus TCP aus einem SMA-Wechselrichter.
Nur Standardbibliothek, nur lesende Zugriffe (Funktionscode 0x03).

Aufruf:  python3 tools/modbus_read.py [IP] [Unit-ID]   (Standard: Werte aus der Konfiguration)
"""
import socket
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pv_anzeige.config import INVERTER_HOST, INVERTER_UNIT_ID  # noqa: E402

HOST = sys.argv[1] if len(sys.argv) > 1 else INVERTER_HOST
UNIT = int(sys.argv[2]) if len(sys.argv) > 2 else INVERTER_UNIT_ID
PORT = 502

# Register, Name, Typ, Teiler, Einheit
REGISTERS = [
    (30201, "Gerätezustand", "U32", 1, "enum"),
    (30775, "AC-Leistung gesamt", "S32", 1, "W"),
    (30773, "DC-Leistung String A", "S32", 1, "W"),
    (30961, "DC-Leistung String B", "S32", 1, "W"),
    (30771, "DC-Spannung String A", "S32", 100, "V"),
    (30959, "DC-Spannung String B", "S32", 100, "V"),
    (30535, "Tagesertrag", "U32", 1000, "kWh"),
    (30529, "Gesamtertrag", "U32", 1000, "kWh"),
    (30865, "Netzbezug", "S32", 1, "W"),
    (30867, "Netzeinspeisung", "S32", 1, "W"),
    (30783, "Netzspannung L1", "U32", 100, "V"),
    (30785, "Netzspannung L2", "U32", 100, "V"),
    (30787, "Netzspannung L3", "U32", 100, "V"),
    (30803, "Netzfrequenz", "U32", 100, "Hz"),
    (30845, "Batterie Ladezustand", "U32", 1, "%"),
    (31393, "Batterie Ladeleistung", "U32", 1, "W"),
    (31395, "Batterie Entladeleistung", "U32", 1, "W"),
    (30849, "Batterie Temperatur", "S32", 10, "°C"),
    (30953, "Innentemperatur", "S32", 10, "°C"),
]

STATES = {35: "Fehler", 303: "Aus", 307: "Ok", 455: "Warnung"}
NAN = {"U32": {0xFFFFFFFF, 0xFFFFFFFD}, "S32": {-0x80000000}}

_tid = 0


def read_regs(sock, addr, count):
    global _tid
    _tid = (_tid + 1) & 0xFFFF
    pdu = struct.pack(">BHH", 0x03, addr, count)
    sock.sendall(struct.pack(">HHHB", _tid, 0, len(pdu) + 1, UNIT) + pdu)
    header = sock.recv(7)
    _, _, length, _ = struct.unpack(">HHHB", header)
    body = b""
    while len(body) < length - 1:
        body += sock.recv(length - 1 - len(body))
    if body[0] & 0x80:
        raise IOError(f"Modbus-Exception {body[1]}")
    return body[2:2 + body[1]]


def main():
    print(f"Verbinde mit {HOST}:{PORT} (Unit-ID {UNIT}) ...\n")
    with socket.create_connection((HOST, PORT), timeout=5) as sock:
        for addr, name, typ, div, unit in REGISTERS:
            try:
                raw = read_regs(sock, addr, 2)
            except Exception as e:  # noqa: BLE001
                print(f"  {addr}  {name:26s} Fehler: {e}")
                continue
            val = struct.unpack(">i" if typ == "S32" else ">I", raw)[0]
            if val in NAN[typ]:
                text = "– (kein Wert)"
            elif unit == "enum":
                text = f"{STATES.get(val, '?')} ({val})"
            else:
                text = f"{val / div:g} {unit}"
            print(f"  {addr}  {name:26s} {text}")


if __name__ == "__main__":
    main()
