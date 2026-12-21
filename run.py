#!/usr/bin/env python3
"""PV-Daten + PNG (`main`). Mit E-Ink zusätzlich: ``python3 run_display.py`` im Projektverzeichnis.

    python3 run.py          # Dauerbetrieb
    python3 run.py --once   # einmal abfragen und PNG zeichnen
"""

from pv_anzeige.main import main

if __name__ == "__main__":
    main()
