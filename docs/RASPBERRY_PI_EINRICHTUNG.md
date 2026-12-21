# Solardashboard auf dem Raspberry Pi einrichten

Vom leeren Raspberry Pi bis zur laufenden Anzeige.

| Schritt | Inhalt |
|---|---|
| [1](#1-sd-karte-vorbereiten) | SD-Karte vorbereiten |
| [2](#2-display-anschließen) | Display anschließen |
| [3](#3-pi-finden-und-anmelden) | Pi finden und anmelden |
| [4](#4-software-installieren) | Software installieren |
| [5](#5-konfigurieren-und-abfrage-testen) | Konfigurieren und Abfrage testen |
| [6](#6-schriften-spi-und-autostart) | Schriften, SPI und Autostart |
| [7](#7-gegen-stromausfall-absichern) | Gegen Stromausfall absichern |
| [8](#8-aktualisieren-und-warten) | Aktualisieren und warten |
| [9](#9-fehlersuche) | Fehlersuche |

**Du brauchst:**
- Raspberry Pi Zero 2 W mit Stiftleiste und Netzteil (5 V, Micro-USB)
- Waveshare 7,5″ E-Ink V2 (800×480) mit e-Paper Driver HAT
- microSD-Karte ab 8 GB
- einen Wechselrichter mit aktiviertem Modbus TCP, siehe
  [Wechselrichter vorbereiten](../README.md#wechselrichter-vorbereiten)

In den Beispielen heißt der Pi `solardashboard` und der Benutzer `solar`.
Hast du andere Namen gewählt, passe die Befehle an.

---

## 1. SD-Karte vorbereiten

Mit dem [Raspberry Pi Imager](https://www.raspberrypi.com/software/):

1. **Gerät:** Raspberry Pi Zero 2 W
2. **Betriebssystem:** *Raspberry Pi OS (other)* → **Raspberry Pi OS Lite (64-bit)**
3. **Einstellungen anpassen**, bevor geschrieben wird:

| Einstellung | Wert |
|---|---|
| Hostname | `solardashboard` |
| Benutzer | `solar` mit sicherem Passwort |
| WLAN | Name und Passwort des Netzes **am späteren Standort**, Land `DE` |
| Zeitzone | `Europe/Berlin` |
| SSH | aktivieren |

Der Pi Zero 2 W kann nur WLAN mit **2,4 GHz**.

## 2. Display anschließen

> Das Display immer nur **stromlos** an- oder abstecken.

1. Flachbandkabel des Displays mit dem Driver HAT verbinden.
2. HAT auf die Stiftleiste des Pi stecken.
3. SD-Karte einsetzen, dann erst den Strom anschließen.

Wer das HAT per Kabel anschließt, braucht diese Pins:

| HAT | Raspberry Pi (GPIO) |
|---|---|
| VCC / GND | 3,3 V / GND |
| DIN / CLK | 10 (MOSI) / 11 (SCLK) |
| CS / DC | 8 / 25 |
| RST / BUSY | 17 / 24 |
| PWR (falls vorhanden) | 18 |

## 3. Pi finden und anmelden

Der erste Start dauert einige Minuten. Danach am Computer:

```bash
ssh solar@solardashboard.local
```

Beim ersten Mal mit `yes` bestätigen und das Passwort aus dem Imager eingeben.

Wird der Name nicht gefunden, steht die IP-Adresse in der Geräteliste des Routers.
Oder das Netz nach SSH-Geräten durchsuchen (Adressbereich anpassen):

```bash
nmap -p 22 --open 192.168.178.0/24
```

Alle weiteren Befehle laufen **auf dem Pi**.

## 4. Software installieren

```bash
sudo apt update
sudo apt install -y git python3-venv python3-lgpio python3-gpiozero python3-spidev
```

Projekt holen und Python-Umgebung anlegen:

```bash
git clone https://github.com/KlaasEw/Solardashboard.git ~/pv-anzeige
cd ~/pv-anzeige
python3 -m venv --system-site-packages venv
./venv/bin/pip install -r requirements.txt
```

`--system-site-packages` ist nötig, damit die Umgebung die Pakete für GPIO und SPI
aus `apt` sieht.

Displaytreiber von Waveshare holen (nur den benötigten Ordner):

```bash
git clone --depth 1 --filter=blob:none --sparse https://github.com/waveshare/e-Paper.git ~/e-Paper
git -C ~/e-Paper sparse-checkout set RaspberryPi_JetsonNano/python/lib
```

## 5. Konfigurieren und Abfrage testen

```bash
cd ~/pv-anzeige
cp pv_anzeige/config_local.example.py pv_anzeige/config_local.py
nano pv_anzeige/config_local.py
```

IP-Adresse des Wechselrichters und Koordinaten des Standorts eintragen, speichern mit
`Strg+O`, `Enter`, beenden mit `Strg+X`. Dann einmal abfragen:

```bash
./venv/bin/python run.py --once
```

Erwartet wird eine Zeile mit aktuellen Werten und danach `PNG gespeichert: …`, zum Beispiel:

```text
11:08:08  PV      0 W  Haus    245 W  Bezug      3 W  Einsp.      0 W  WR-Zähler 0.338 kWh  [Ok]
```

## 6. Schriften, SPI und Autostart

```bash
sudo bash ~/pv-anzeige/deploy/pi_setup.sh
sudo reboot
```

Das Skript installiert die Schriften, schaltet SPI für das Display ein und richtet den
Dienst `pv-anzeige` ein. Benutzer und Pfade erkennt es selbst.

Nach dem Neustart sollte das Display nach ein bis zwei Minuten das erste Bild zeigen.
Status und laufendes Protokoll:

```bash
systemctl status pv-anzeige
journalctl -u pv-anzeige -f
```

## 7. Gegen Stromausfall absichern

Nach einem Stromausfall startet die Anzeige von selbst. Wird der Strom aber genau beim
Schreiben getrennt, kann die SD-Karte beschädigt werden. Davor schützt der Schreibschutz
(„Overlay“). Schalte ihn erst ein, **wenn alles fertig eingerichtet ist**:

```bash
sudo raspi-config nonint do_overlayfs 0
sudo reboot
```

Nach dem Neustart prüfen, die Antwort sollte `overlay` sein:

```bash
findmnt -no FSTYPE /
```

**Was sich dadurch ändert:**
- Alle Änderungen liegen nur im Arbeitsspeicher und sind nach einem Neustart weg.
- Tageskurve und Tagessummen beginnen nach jedem Neustart neu.
- `systemd-remount-fs` wird als fehlgeschlagen gemeldet. Das ist harmlos.

Schreibschutz wieder ausschalten:

```bash
sudo raspi-config nonint do_overlayfs 1
sudo reboot
```

Eine Kopie der fertigen SD-Karte als Reserve ist trotzdem sinnvoll.

## 8. Aktualisieren und warten

1. Schreibschutz ausschalten und neu starten (Schritt 7).
2. Neue Version holen:

   ```bash
   cd ~/pv-anzeige
   git pull
   ./venv/bin/pip install -r requirements.txt
   sudo systemctl restart pv-anzeige
   ```

3. Schreibschutz wieder einschalten und neu starten.

`config_local.py` bleibt bei `git pull` erhalten. Auch für ein neues WLAN-Passwort
(`sudo nmtui`) muss der Schreibschutz vorher aus sein.

## 9. Fehlersuche

| Problem | Lösung |
|---|---|
| Pi nicht im Netz | Einige Minuten warten; WLAN-Daten prüfen; Netz muss 2,4 GHz anbieten |
| „Keine Verbindung zum Wechselrichter“ | Adresse in `config_local.py` prüfen; Test: `nc -vz -w 5 <IP> 502`. Bei „refused“ ist Modbus ausgeschaltet |
| Einzelne Werte fehlen oder wirken falsch | Alle Register ausgeben: `./venv/bin/python tools/modbus_read.py` |
| Schrift winzig, Umlaute fehlen | `sudo apt install fonts-dejavu-core` |
| Display bleibt leer | `ls /dev/spidev*` muss Einträge zeigen; Flachbandkabel prüfen; Protokoll ansehen |
| `waveshare_epd nicht gefunden` | Ordner `~/e-Paper/RaspberryPi_JetsonNano/python/lib` prüfen (Schritt 4) |
| Fehler zu `gpiozero` oder `lgpio` | Umgebung `venv` mit `--system-site-packages` neu anlegen (Schritt 4) |
| Keine Wetterzeile | Koordinaten in `config_local.py` und Internetverbindung prüfen |
| „Uhrzeit noch nicht synchronisiert“ | Direkt nach dem Start normal; bleibt es so, fehlt die Internetverbindung |
| Änderungen nach Neustart weg | Der Schreibschutz ist aktiv (Schritt 7) |
| Dienst startet nicht | `journalctl -u pv-anzeige -n 50` |

Display von Hand testen, vorher den Dienst stoppen:

```bash
sudo systemctl stop pv-anzeige
cd ~/pv-anzeige
WSEPD_LIB=~/e-Paper/RaspberryPi_JetsonNano/python/lib ./venv/bin/python run_display.py
```
