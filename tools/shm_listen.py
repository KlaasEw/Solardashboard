#!/usr/bin/env python3
"""Lauscht auf die Speedwire-Multicast-Pakete des Sunny Home Manager 2.0
(SMA-Energy-Meter-Protokoll) und gibt Netzbezug/Einspeisung aus.

Aufruf:  python3 tools/shm_listen.py [Sekunden] [Interface-IP]
"""
import socket
import struct
import sys
import time

MCAST_GRP = "239.12.255.254"
PORT = 9522

# OBIS-Index -> (Name, Einheit, Teiler)
OBIS = {
    (1, 4): ("Bezug gesamt", "W", 10),
    (2, 4): ("Einspeisung gesamt", "W", 10),
    (1, 8): ("Zähler Bezug", "kWh", 3_600_000),
    (2, 8): ("Zähler Einspeisung", "kWh", 3_600_000),
    (21, 4): ("Bezug L1", "W", 10),
    (22, 4): ("Einspeisung L1", "W", 10),
    (41, 4): ("Bezug L2", "W", 10),
    (42, 4): ("Einspeisung L2", "W", 10),
    (61, 4): ("Bezug L3", "W", 10),
    (62, 4): ("Einspeisung L3", "W", 10),
    (32, 4): ("Spannung L1", "V", 1000),
    (52, 4): ("Spannung L2", "V", 1000),
    (72, 4): ("Spannung L3", "V", 1000),
    (14, 4): ("Netzfrequenz", "Hz", 1000),
}


def parse(data: bytes):
    if len(data) < 28 or data[:4] != b"SMA\x00":
        return None
    proto = struct.unpack(">H", data[16:18])[0]
    if proto != 0x6069:  # 0x6069 = Energy Meter / Home Manager
        return None
    susy_id, serial, ticker = struct.unpack(">HII", data[18:28])
    end = 18 + struct.unpack(">H", data[12:14])[0]
    values = {}
    pos = 28
    while pos + 4 <= min(end, len(data)):
        _chan, idx, typ, _tariff = data[pos:pos + 4]
        pos += 4
        if idx == 0 and typ == 0:
            break
        if idx == 144:  # Software-Version
            v = data[pos:pos + 4]
            values["Firmware"] = f"{v[0]}.{v[1]}.{v[2]}.{chr(v[3]) if 32 <= v[3] < 127 else v[3]}"
            pos += 4
            continue
        if typ == 4:
            raw = struct.unpack(">I", data[pos:pos + 4])[0]
            pos += 4
        elif typ == 8:
            raw = struct.unpack(">Q", data[pos:pos + 8])[0]
            pos += 8
        else:
            break
        if (idx, typ) in OBIS:
            name, unit, div = OBIS[(idx, typ)]
            values[name] = (raw / div, unit)
    return {"susy_id": susy_id, "serial": serial, "ticker": ticker, "values": values}


def main():
    duration = float(sys.argv[1]) if len(sys.argv) > 1 else 15
    iface = sys.argv[2] if len(sys.argv) > 2 else "0.0.0.0"
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    if hasattr(socket, "SO_REUSEPORT"):
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
    sock.bind(("", PORT))
    mreq = socket.inet_aton(MCAST_GRP) + socket.inet_aton(iface)
    sock.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, mreq)
    sock.settimeout(1.0)

    print(f"Lausche {duration:.0f}s auf {MCAST_GRP}:{PORT} ...")
    t_end = time.time() + duration
    seen_other = 0
    count = 0
    while time.time() < t_end:
        try:
            data, addr = sock.recvfrom(2048)
        except socket.timeout:
            continue
        msg = parse(data)
        if msg is None:
            seen_other += 1
            continue
        count += 1
        v = msg["values"]
        bezug = v.get("Bezug gesamt", (0, ""))[0]
        einsp = v.get("Einspeisung gesamt", (0, ""))[0]
        print(f"[{time.strftime('%H:%M:%S')}] von {addr[0]} (SN {msg['serial']}): "
              f"Bezug {bezug:7.1f} W | Einspeisung {einsp:7.1f} W | Netto {bezug - einsp:+8.1f} W")
        if count == 1:
            print("  Details erstes Paket:")
            for k, val in v.items():
                print(f"    {k:22s} {val if isinstance(val, str) else f'{val[0]:.3f} {val[1]}'}")
    print(f"\n{count} Home-Manager-Pakete empfangen, {seen_other} andere SMA/UDP-Pakete.")


if __name__ == "__main__":
    main()
