# Solardashboard

Ein stromsparendes E-Ink-Display für den Flur, das die wichtigsten Werte einer
Solaranlage mit SMA-Hybridwechselrichter zeigt: Erzeugung, Hausverbrauch, Netz,
Speicher, Tageskurve, Tagessummen und Wetter.

![Das fertige Solardashboard an der Wand](docs/bilder/dashboard.jpg)

*Mockup auf Basis eines echten Fotos, Displayinhalt mit erfundenen Beispieldaten*

- **Lokal:** Der Raspberry Pi liest den Wechselrichter direkt im Heimnetz per Modbus TCP aus.
  Kein Server, kein Tablet, keine SMA-Cloud. Nur das Wetter kommt aus dem Internet.
- **Nur lesend:** Am Wechselrichter wird nichts verändert (nur Funktionscode 0x03).
- **Wartungsarm:** Startet nach einem Stromausfall von selbst, die SD-Karte lässt sich
  schreibgeschützt betreiben.

## Hardware

| Bauteil | Verwendet |
|---|---|
| Rechner | Raspberry Pi Zero 2 W mit Raspberry Pi OS Lite (64-bit) |
| Display | Waveshare 7,5″ E-Ink V2 (800×480) mit e-Paper Driver HAT |
| Wechselrichter | SMA Sunny Tripower 5.0 Smart Energy (STP5.0-3SE-40) |
| Gehäuse | 3D-gedruckter Bilderrahmen, siehe [Gehäuse](#gehäuse) |

Andere SMA-Wechselrichter mit Modbus TCP können funktionieren, sind aber nicht getestet.
Die Registeradressen stehen in [`pv_anzeige/sma_modbus.py`](pv_anzeige/sma_modbus.py).

## Funktionsweise

```mermaid
flowchart TD
    WR["SMA-Wechselrichter"] -->|"Modbus TCP, jede Minute"| RUN["run.py"]
    DWD["Bright Sky (DWD-Wetter)"] -->|"HTTPS, alle 30 Minuten"| RUN
    RUN <--> DB[("Verlauf (SQLite)")]
    RUN -->|"alle 5 Minuten"| PNG["pv_anzeige.png"]
    PNG --> EINK["show_eink.py"]
    EINK -->|SPI| DISP["E-Ink-Display"]
```

`run_display.py` startet `run.py` und `show_eink.py` gemeinsam und läuft auf dem Pi als
systemd-Dienst. Bricht die Verbindung zum Wechselrichter ab, zeigt das Display unten
einen schwarzen Hinweisbalken.

### Angezeigte Werte

![Vorschau des Displays mit Beispieldaten](docs/bilder/vorschau.png)

*Vorschau mit erfundenen Beispieldaten*

| Anzeige | Berechnung (Modbus-Register) |
|---|---|
| Sonne | AC-Leistung (`30775`) + Laden (`31393`) − Entladen (`31395`), höchstens die Modulleistung (`30773` + `30961`) |
| Haus | AC-Leistung (`30775`) + Netzbezug (`30865`) − Einspeisung (`30867`) |
| Netz | Bezug oder Einspeisung, je nachdem, was größer ist |
| Speicher | Ladezustand (`30845`), Laden (`31393`), Entladen (`31395`) |
| Ertrag heute, Verbrauch, Eingespeist | aus den Minutenwerten aufsummiert |
| Selbst gedeckt | 1 − Netzbezug / Verbrauch |

- **Ertrag:** Der Tageszähler des Wechselrichters (`30535`) wird bewusst nicht verwendet,
  weil er auch Strom aus dem Speicher mitzählt.
- **Lücken:** Die Tagessummen umfassen nur die Zeit, in der das Programm läuft.
- **Speicher:** Die Kachel erscheint automatisch, sobald Batteriewerte ankommen.

## Schnellstart am Computer

Voraussetzung ist Python 3.10 oder neuer.

```bash
git clone https://github.com/KlaasEw/Solardashboard.git
cd Solardashboard
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
```

Layout mit Beispieldaten ansehen, ganz ohne Wechselrichter:

```bash
.venv/bin/python preview.py --battery     # Ergebnis: output/vorschau.png
```

Für echte Werte zuerst die [Konfiguration](#konfiguration) anlegen, dann im Heimnetz der Anlage:

```bash
.venv/bin/python run.py --once            # einmal abfragen, Ergebnis: output/pv_anzeige.png
.venv/bin/python run.py                   # Dauerbetrieb, Strg+C beendet
```

**Installation auf dem Raspberry Pi:** [Schritt-für-Schritt-Anleitung](docs/RASPBERRY_PI_EINRICHTUNG.md)

## Wechselrichter vorbereiten

1. **Modbus einschalten:** In der Weboberfläche des Wechselrichters als Installateur anmelden,
   dann *Gerätekonfiguration → Externe Kommunikation → Modbus → TCP-Server* aktivieren (Port 502).
   Die Bezeichnungen können je nach Firmware abweichen. Netzparameter dabei nicht verändern.
2. **Feste IP vergeben:** Im Router einstellen, dass der Wechselrichter immer dieselbe
   IPv4-Adresse bekommt.

> **Sicherheit:** Modbus TCP kennt kein Passwort. Jedes Gerät im selben Netz kann darüber
> lesen und auch schreiben. Port 502 niemals ins Internet freigeben.

## Konfiguration

Eigene Werte gehören in `pv_anzeige/config_local.py`. Git ignoriert diese Datei, IP-Adresse
und Standort landen also nicht im Repo:

```bash
cp pv_anzeige/config_local.example.py pv_anzeige/config_local.py
```

| Einstellung | Bedeutung | Vorgabe |
|---|---|---|
| `INVERTER_HOST` | IP-Adresse des Wechselrichters | Beispieladresse, **anpassen** |
| `INVERTER_UNIT_ID` | Modbus-Unit-ID | `3` |
| `WEATHER_LAT`, `WEATHER_LON` | Standort für das Wetter | `None` (keine Wetterzeile) |
| `POLL_INTERVAL_SECONDS` | Abstand der Abfragen | `60` |
| `DISPLAY_INTERVAL_SECONDS` | Abstand der Display-Updates, nicht unter 180 | `300` |
| `DISPLAY_GRAY_LEVELS` | `4` = glatte Schrift, `2` = Schwarz/Weiß | `4` |
| `SHOW_BATTERY` | Speicher-Kachel: `"auto"`, `True` oder `False` | `"auto"` |

Alle Einstellungen stehen in [`pv_anzeige/config.py`](pv_anzeige/config.py).

**Graustufen oder Schwarz/Weiß:** Mit 4 Graustufen wirkt die Schrift glatter, dafür flackert
das Display bei jedem Update kurz. In Schwarz/Weiß sind Teil-Updates ohne Flackern möglich,
nur alle 30 Minuten wird komplett neu gezeichnet.

## Gehäuse

Im Ordner [`gehaeuse/`](gehaeuse) liegen Druckdateien (STL), STEP-Modelle und die
Fusion-Skripte, mit denen sich die Maße anpassen lassen.

| Version | Dateien | Aufbau |
|---|---|---|
| **2** | `stl_v2/`, `fusion_gehaeuse_v2.py` | verschraubt mit Einschmelzmuttern, zum Aufhängen an der Wand |
| 1 | `stl/`, `fusion_gehaeuse.py`, `PV-Anzeige_Gehaeuse.step` | gesteckt, ohne Schrauben, mit Aufstellfüßen |

Schrauben für Version 2: 8 × M3×8 und 4 × M2×6 mit passenden Einschmelzmuttern.

## Projektstruktur

```text
├── run.py                  Abfrage, Verlauf und PNG
├── show_eink.py            PNG auf dem Display ausgeben
├── run_display.py          beides zusammen (für den Dienst)
├── preview.py              Layout-Vorschau mit Beispieldaten
├── pv_anzeige/
│   ├── config.py           Vorgaben
│   ├── config_local.example.py   Vorlage für eigene Werte
│   ├── sma_modbus.py       Modbus-TCP-Client (nur Standardbibliothek)
│   ├── history.py          Verlauf und Tagessummen
│   ├── weather.py          Wetter und Sonnenstunden
│   ├── renderer.py         Layout
│   └── main.py             Hauptschleife
├── tools/
│   ├── modbus_read.py      alle Register einmal ausgeben (Diagnose)
│   └── shm_listen.py       Sunny Home Manager 2.0 mitlesen (Diagnose, optional)
├── deploy/                 Setup-Skript und systemd-Dienst
├── docs/                   Installationsanleitung
├── gehaeuse/               3D-Druck
├── data/                   Verlauf (wird automatisch angelegt)
└── output/                 erzeugte Bilder
```

## Wetterdaten

Wetter und Sonnenstunden stammen vom **Deutschen Wetterdienst (DWD)**, abgefragt über
[Bright Sky](https://brightsky.dev/). Es gelten die
[Nutzungsbedingungen des DWD](https://www.dwd.de/EN/service/legal_notice/legal_notice.html) (CC BY 4.0).

## Hinweis

Privates Projekt ohne Verbindung zu SMA oder Waveshare. Die genannten Marken gehören
ihren jeweiligen Inhabern. Nutzung auf eigene Verantwortung.
