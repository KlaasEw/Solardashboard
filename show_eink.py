#!/usr/bin/env python3
"""
Zeigt das gerenderte PNG (Standard: output/pv_anzeige.png) auf einem
Waveshare 7,5\" E-Ink V2 (800×480, epd7in5_V2) an.

Modus je nach ``DISPLAY_GRAY_LEVELS`` in ``pv_anzeige/config.py``:

- 4: Graustufen (``init_4Gray`` + ``display_4Gray``) — glatte Schrift, jedes
  Update ist ein voller Refresh.
- 2: Schwarz/Weiß wie folgt:
- Zwischen den vollen Aktualisierungen: Partial-Modus (``init_part`` +
  ``display_Partial``) — deutlich kürzer als ein kompletter Refresh.
- Mindestens alle 30 Minuten (konfigurierbar): voller Refresh (``init`` +
  ``display``) gegen Ghosting.

Nach jedem Update geht das Panel in den Ruhezustand (``sleep``). Bliebe die
Hochspannung dauerhaft an, würde das Bild nach einigen Tagen ausbleichen; außerdem
öffnet jedes ``init`` die SPI-Verbindung neu, die erst ``sleep`` wieder schließt.

Voraussetzung auf dem Raspberry Pi: Waveshare-Python-Library im PYTHONPATH,
z. B. Repo https://github.com/waveshare/e-Paper klonen und setzen::

    export WSEPD_LIB=$HOME/e-Paper/RaspberryPi_JetsonNano/python/lib

Siehe docs/RASPBERRY_PI_EINRICHTUNG.md.
"""

from __future__ import annotations

import argparse
import logging
import os
import signal
import sys
import time
from pathlib import Path

_shutdown = False


def _request_shutdown(_signum: int | None = None, _frame: object | None = None) -> None:
    global _shutdown
    _shutdown = True


def _prepend_waveshare_lib(explicit: str | None) -> None:
    """Fügt das Verzeichnis hinzu, das das Paket ``waveshare_epd`` enthält."""
    candidates: list[str] = []
    if explicit:
        candidates.append(os.path.abspath(explicit))
    env = os.environ.get("WSEPD_LIB")
    if env:
        candidates.append(os.path.abspath(env.strip()))
    here = Path(__file__).resolve().parent
    candidates.append(str(here / "e-Paper" / "RaspberryPi_JetsonNano" / "python" / "lib"))
    for p in candidates:
        if p and os.path.isdir(os.path.join(p, "waveshare_epd")):
            if p not in sys.path:
                sys.path.insert(0, p)
            return
    raise ImportError(
        "Paket waveshare_epd nicht gefunden. Klone https://github.com/waveshare/e-Paper "
        "und setze WSEPD_LIB auf …/RaspberryPi_JetsonNano/python/lib "
        "oder lege den Ordner als ./e-Paper/.../lib ins Projekt."
    )


def _panel_sleep(epd) -> None:
    """Schaltet das Panel stromlos und schließt SPI; das Bild bleibt stehen."""
    try:
        epd.sleep()
    except OSError as exc:
        log.warning("sleep() fehlgeschlagen: %s", exc)


def _load_epd_module(libdir: str | None):
    _prepend_waveshare_lib(libdir)
    from waveshare_epd import epd7in5_V2  # type: ignore  # noqa: PLC0415

    return epd7in5_V2


def main() -> int:
    parser = argparse.ArgumentParser(description="PNG auf Waveshare 7,5″ E-Ink (V2) ausgeben.")
    parser.add_argument(
        "--image",
        type=Path,
        default=None,
        help="PNG-Datei (Standard: OUTPUT_PNG_PATH aus pv_anzeige.config)",
    )
    parser.add_argument(
        "--waveshare-lib",
        type=str,
        default=None,
        help="Pfad zu …/RaspberryPi_JetsonNano/python/lib (alternativ Umgebung WSEPD_LIB)",
    )
    parser.add_argument(
        "--full-interval",
        type=float,
        default=1800.0,
        metavar="SEC",
        help="Mindestabstand für vollen Refresh in Sekunden (Standard: 1800 = 30 min)",
    )
    parser.add_argument(
        "--poll",
        type=float,
        default=1.0,
        metavar="SEC",
        help="Prüfintervall, ob die Bilddatei neu geschrieben wurde (Standard: 1)",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Debug-Logging (waveshare / PIL)",
    )
    args = parser.parse_args()

    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )
    log = logging.getLogger("show_eink")

    if args.verbose:
        logging.getLogger("PIL").setLevel(logging.INFO)

    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _request_shutdown)
    signal.signal(signal.SIGINT, _request_shutdown)

    try:
        from pv_anzeige.config import DISPLAY_GRAY_LEVELS, OUTPUT_PNG_PATH  # noqa: PLC0415
    except ImportError:
        log.error("pv_anzeige nicht importierbar — Skript im Projektroot ausführen.")
        return 1

    image_path = Path(args.image) if args.image is not None else Path(OUTPUT_PNG_PATH)
    full_interval = max(60.0, float(args.full_interval))
    poll_sec = max(0.2, float(args.poll))

    try:
        epd7in5_V2 = _load_epd_module(args.waveshare_lib)
    except ImportError as exc:
        log.error("%s", exc)
        return 1

    from PIL import Image  # noqa: PLC0415

    epd = epd7in5_V2.EPD()
    last_full_mono = 0.0
    last_buf: bytearray | None = None
    last_mtime: float | None = None

    use_gray = DISPLAY_GRAY_LEVELS == 4
    if use_gray and not all(
        hasattr(epd, n) for n in ("init_4Gray", "getbuffer_4Gray", "display_4Gray")
    ):
        log.warning(
            "Waveshare-Library ohne 4-Graustufen-Funktionen — weiter in Schwarz/Weiß. "
            "Library aktualisieren oder DISPLAY_GRAY_LEVELS = 2 setzen."
        )
        use_gray = False

    if use_gray:
        log.info("E-Ink: %s×%s, Bild %s, 4 Graustufen (jedes Update voller Refresh).",
                 epd.width, epd.height, image_path.resolve())
    else:
        log.info(
            "E-Ink: %s×%s, Bild %s, voller Refresh alle %.0f s, Partial dazwischen.",
            epd.width,
            epd.height,
            image_path.resolve(),
            full_interval,
        )

    while not _shutdown:
        try:
            st = image_path.stat()
        except FileNotFoundError:
            log.debug("Warte auf %s …", image_path)
            time.sleep(poll_sec)
            continue

        mtime = st.st_mtime
        if last_mtime is not None and mtime == last_mtime:
            time.sleep(poll_sec)
            continue
        last_mtime = mtime

        try:
            img = Image.open(image_path)
        except OSError as exc:
            log.warning("PNG konnte nicht gelesen werden: %s", exc)
            time.sleep(poll_sec)
            continue

        if img.size != (epd.width, epd.height):
            log.error(
                "Bildgröße %s passt nicht zum Panel %s×%s.",
                img.size,
                epd.width,
                epd.height,
            )
            time.sleep(poll_sec)
            continue

        if use_gray:
            # 4-Graustufen-Modus: jedes Update ist ein voller Refresh (kein Partial möglich)
            try:
                log.info("Voller Display-Refresh (4 Graustufen)")
                if epd.init_4Gray() not in (0, None):
                    log.error("epd.init_4Gray() fehlgeschlagen")
                    time.sleep(poll_sec)
                    continue
                epd.display_4Gray(epd.getbuffer_4Gray(img.convert("L")))
            except OSError as exc:
                log.exception("Display-Update fehlgeschlagen: %s", exc)
                time.sleep(5.0)
            finally:
                _panel_sleep(epd)
            time.sleep(poll_sec)
            continue

        if img.mode not in ("RGB", "L", "1"):
            img = img.convert("RGB")
        if img.mode == "L":
            # Falls doch ein Graustufen-PNG kommt: hart auf Schwarz/Weiß
            img = img.point(lambda v: 255 if v >= 128 else 0).convert("1")

        buf = epd.getbuffer(img)
        now = time.monotonic()
        need_full = (now - last_full_mono) >= full_interval or last_buf is None

        try:
            if need_full:
                log.info("Voller Display-Refresh")
                if epd.init() != 0:
                    log.error("epd.init() fehlgeschlagen")
                    time.sleep(poll_sec)
                    continue
                epd.display(buf)
                last_full_mono = now
            else:
                log.debug("Partial-Modus (init_part)")
                if epd.init_part() != 0:
                    log.error("epd.init_part() fehlgeschlagen")
                    time.sleep(poll_sec)
                    continue
                # Der Bildspeicher ist nach dem Ruhezustand leer: vorheriges Bild wieder
                # als „alt“ laden (invertiert, wie in epd.display()).
                epd.send_command(0x10)
                epd.send_data2(bytearray(b ^ 0xFF for b in last_buf))
                epd.display_Partial(buf, 0, 0, epd.width, epd.height)
            last_buf = buf
        except OSError as exc:
            log.exception("Display-Update fehlgeschlagen: %s", exc)
            last_buf = None  # Bildinhalt unklar: nächstes Update als voller Refresh
            time.sleep(5.0)
            continue
        finally:
            _panel_sleep(epd)

        time.sleep(poll_sec)

    # Das Panel schläft bereits seit dem letzten Update, nur noch die Pins freigeben
    log.info("Beenden …")
    try:
        epd7in5_V2.epdconfig.module_exit(cleanup=True)  # type: ignore[attr-defined]
    except (OSError, AttributeError):
        pass

    log.info("Fertig.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
