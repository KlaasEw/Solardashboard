#!/bin/bash
# Einmalige Systemeinrichtung auf dem Pi (braucht sudo):
#   sudo bash ~/pv-anzeige/deploy/pi_setup.sh
# Installiert Schriften, aktiviert SPI und richtet den Autostart-Dienst ein.
set -euo pipefail
[ "$(id -u)" -eq 0 ] || { echo "Bitte mit sudo starten."; exit 1; }
PROJECT="$(cd "$(dirname "$0")/.." && pwd)"
OWNER="$(stat -c %U "$PROJECT")"
OWNER_HOME="$(getent passwd "$OWNER" | cut -d: -f6)"
[ "$OWNER" != root ] || { echo "Projekt gehört root. Bitte als normaler Benutzer klonen."; exit 1; }

echo "== 1/3 Schriften und Python-Pakete"
apt-get update
apt-get install -y fonts-dejavu-core python3-venv python3-lgpio python3-gpiozero python3-spidev

echo "== 2/3 SPI fuer das E-Ink-Display"
raspi-config nonint do_spi 0

echo "== 3/3 Autostart-Dienst (startet beim naechsten Hochfahren)"
sed -e "s|__USER__|$OWNER|g" -e "s|__DIR__|$PROJECT|g" -e "s|__HOME__|$OWNER_HOME|g" \
  "$PROJECT/deploy/pv-anzeige.service" > /etc/systemd/system/pv-anzeige.service
chmod 644 /etc/systemd/system/pv-anzeige.service
systemctl daemon-reload
systemctl enable pv-anzeige.service

echo "Fertig. Der Dienst läuft als Benutzer $OWNER."
