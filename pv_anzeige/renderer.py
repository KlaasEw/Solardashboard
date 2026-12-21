"""PV-Übersicht als PNG — reines Schwarz/Weiß für E-Ink (800×480)."""

from __future__ import annotations

import os
from datetime import datetime, time as dtime
from pathlib import Path
from zoneinfo import ZoneInfo

from PIL import Image, ImageDraw, ImageFont

from pv_anzeige.config import (
    CHART_MIN_MAX_W,
    DISPLAY_GRAY_LEVELS,
    DISPLAY_HEIGHT,
    DISPLAY_WIDTH,
    TIMEZONE,
    TITLE,
)
from pv_anzeige.history import DayTotals, Sample
from pv_anzeige.sma_modbus import Measurement
from pv_anzeige.weather import WeatherSummary

BLACK = 0
WHITE = 255
WOCHENTAGE = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"]

_REGULAR = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    r"C:\Windows\Fonts\arial.ttf",
]
_BOLD = [
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    r"C:\Windows\Fonts\arialbd.ttf",
]


def _font(size: int, bold: bool = False) -> ImageFont.ImageFont:
    for path in (_BOLD if bold else []) + _REGULAR:
        if os.path.isfile(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default()


# --- Formatierung -------------------------------------------------------------


def _de(value: float, digits: int) -> str:
    return f"{value:.{digits}f}".replace(".", ",")


def fmt_power(w: float | None) -> str:
    if w is None:
        return "–"
    if abs(w) < 1000:
        return f"{round(w)} W"
    return f"{_de(w / 1000, 2 if abs(w) < 10000 else 1)} kW"


def fmt_kwh(kwh: float | None) -> str:
    if kwh is None:
        return "–"
    return f"{_de(kwh, 1 if kwh >= 10 else 2)} kWh"


# --- Zeichenhilfen ------------------------------------------------------------


def _text_size(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont) -> tuple[int, int]:
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    return int(r - l), int(b - t)


def _text_center(draw, cx: int, y: int, text: str, font, fill=BLACK) -> None:
    w, _ = _text_size(draw, text, font)
    draw.text((cx - w // 2, y), text, font=font, fill=fill)


def _triangle(draw, cx: int, cy: int, size: int, up: bool) -> None:
    h = size
    if up:
        pts = [(cx, cy - h // 2), (cx - h // 2, cy + h // 2), (cx + h // 2, cy + h // 2)]
    else:
        pts = [(cx, cy + h // 2), (cx - h // 2, cy - h // 2), (cx + h // 2, cy - h // 2)]
    draw.polygon(pts, fill=BLACK)


# --- Bereiche -----------------------------------------------------------------


def _draw_header(draw, now: datetime, width: int) -> int:
    f_title = _font(30, bold=True)
    f_meta = _font(20)
    draw.text((24, 12), TITLE, font=f_title, fill=BLACK)
    stamp = f"{WOCHENTAGE[now.weekday()]}, {now:%d.%m.} · {now:%H:%M} Uhr"
    w, _ = _text_size(draw, stamp, f_meta)
    draw.text((width - 24 - w, 20), stamp, font=f_meta, fill=BLACK)
    draw.rectangle((0, 56, width, 58), fill=BLACK)
    return 58


def _draw_tiles(draw, m: Measurement | None, show_battery: bool, top: int, width: int) -> int:
    height = 140
    f_label = _font(20)
    f_value = _font(46, bold=True)
    f_sub = _font(18)

    tiles: list[tuple[str, str, str, bool | None]] = []  # label, value, sub, arrow up/down/None
    if m is None:
        tiles = [("Sonne", "–", "", None), ("Haus", "–", "", None), ("Netz", "–", "", None)]
    else:
        tiles.append(("Sonne", fmt_power(m.pv_w), "Erzeugung", None))
        tiles.append(("Haus", fmt_power(m.house_w), "Verbrauch", None))
        imp, exp = m.grid_import_w or 0, m.grid_export_w or 0
        if exp > imp:
            tiles.append(("Netz", fmt_power(exp), "Einspeisung", True))
        else:
            tiles.append(("Netz", fmt_power(imp), "Bezug", False))
        if show_battery:
            soc = f"{round(m.battery_soc_pct)} %" if m.battery_soc_pct is not None else "–"
            bw = m.battery_w
            if bw > 20:
                sub, arrow = f"lädt {fmt_power(bw)}", False
            elif bw < -20:
                sub, arrow = f"entlädt {fmt_power(-bw)}", True
            else:
                sub, arrow = "Ruhe", None
            tiles.append(("Speicher", soc, sub, arrow))

    n = len(tiles)
    col_w = width // n
    # Schriften sind je nach System unterschiedlich breit: Werte passend verkleinern
    size = 46
    while size > 24 and max(_text_size(draw, t[1], f_value)[0] for t in tiles) > col_w - 20:
        size -= 1
        f_value = _font(size, bold=True)
    for i, (label, value, sub, arrow) in enumerate(tiles):
        x0 = i * col_w
        cx = x0 + col_w // 2
        if i > 0:
            draw.rectangle((x0 - 1, top + 18, x0, top + height - 12), fill=BLACK)
        _text_center(draw, cx, top + 16, label, f_label)
        _text_center(draw, cx, top + 46 + (46 - size) // 2, value, f_value)
        sub_w, _ = _text_size(draw, sub, f_sub)
        sx = cx - sub_w // 2
        if arrow is not None:
            sx += 10
            _triangle(draw, sx - 14, top + 113, 12, up=arrow)
        draw.text((sx, top + 102), sub, font=f_sub, fill=BLACK)
    bottom = top + height
    draw.rectangle((0, bottom, width, bottom + 1), fill=BLACK)
    return bottom + 2


def _draw_chart(img, draw, samples: list[Sample], now: datetime, top: int, bottom: int, width: int) -> None:
    f_axis = _font(15)
    f_legend = _font(16)
    left, right = 70, width - 20
    ctop, cbot = top + 26, bottom - 22

    peak = max([CHART_MIN_MAX_W] + [max(s.pv_w, s.house_w) for s in samples])
    step = 500 if peak <= 3000 else 1000 if peak <= 6000 else 2000
    y_max = ((int(peak) + step - 1) // step) * step

    day_start = datetime.combine(now.date(), dtime.min, now.tzinfo).timestamp()

    def xpos(ts: float) -> float:
        return left + (ts - day_start) / 86400 * (right - left)

    def ypos(w: float) -> float:
        return cbot - max(0.0, min(w, y_max)) / y_max * (cbot - ctop)

    # Raster + Achsen
    for v in range(0, y_max + 1, step * (2 if y_max / step > 6 else 1)):
        y = round(ypos(v))
        for x in range(left, right, 6):
            draw.point((x, y), fill=BLACK)
        label = f"{v // 1000} kW" if v % 1000 == 0 else f"{_de(v / 1000, 1)} kW"
        lw, lh = _text_size(draw, label, f_axis)
        draw.text((left - 8 - lw, y - lh // 2 - 2), label, font=f_axis, fill=BLACK)
    for h in range(0, 25, 3):
        x = round(left + h / 24 * (right - left))
        draw.line((x, cbot, x, cbot + 4), fill=BLACK)
        _text_center(draw, x, cbot + 6, f"{h:02d}", f_axis)
    draw.line((left, cbot, right, cbot), fill=BLACK, width=2)

    # PV-Fläche schraffiert + Kontur
    pts = [(xpos(s.ts), ypos(s.pv_w)) for s in samples]
    if len(pts) >= 2:
        draw.polygon([(pts[0][0], cbot)] + pts + [(pts[-1][0], cbot)], fill=WHITE)
        mask = Image.new("1", img.size, 0)
        ImageDraw.Draw(mask).polygon([(pts[0][0], cbot)] + pts + [(pts[-1][0], cbot)], fill=1)
        hatch = Image.new("L", img.size, WHITE)
        hd = ImageDraw.Draw(hatch)
        for x in range(left, right, 3):
            hd.line((x, ctop, x, cbot), fill=BLACK)
        img.paste(hatch, (0, 0), mask)
        draw.line(pts, fill=BLACK, width=2)

    # Verbrauch als dicke Linie
    hpts = [(xpos(s.ts), ypos(s.house_w)) for s in samples]
    if len(hpts) >= 2:
        draw.line(hpts, fill=BLACK, width=3, joint="curve")

    # Jetzt-Markierung
    xn = round(xpos(now.timestamp()))
    for y in range(ctop, cbot, 4):
        draw.line((xn, y, xn, y + 1), fill=BLACK)

    # Legende
    lx, ly = left, top + 2
    draw.rectangle((lx, ly + 3, lx + 22, ly + 17), outline=BLACK)
    for x in range(lx + 1, lx + 22, 3):
        draw.line((x, ly + 4, x, ly + 16), fill=BLACK)
    draw.text((lx + 30, ly), "Sonne", font=f_legend, fill=BLACK)
    lx2 = lx + 30 + _text_size(draw, "Sonne", f_legend)[0] + 26
    draw.line((lx2, ly + 10, lx2 + 22, ly + 10), fill=BLACK, width=3)
    draw.text((lx2 + 30, ly), "Verbrauch", font=f_legend, fill=BLACK)


def _draw_totals(
    draw, totals: DayTotals, has_data: bool, top: int, width: int
) -> int:
    f_label = _font(16)
    f_value = _font(24, bold=True)
    autarkie = totals.self_sufficiency_pct
    items = [
        ("Ertrag heute", fmt_kwh(totals.pv_kwh if has_data else None)),
        ("Verbrauch", fmt_kwh(totals.house_kwh if has_data else None)),
        ("Eingespeist", fmt_kwh(totals.export_kwh if has_data else None)),
        ("Selbst gedeckt", f"{round(autarkie)} %" if autarkie is not None else "–"),
    ]
    draw.rectangle((0, top, width, top + 1), fill=BLACK)
    col_w = width // len(items)
    for i, (label, value) in enumerate(items):
        cx = i * col_w + col_w // 2
        _text_center(draw, cx, top + 8, label, f_label)
        _text_center(draw, cx, top + 30, value, f_value)
    return top + 62


def _draw_footer(draw, weather: WeatherSummary | None, error: str | None, top: int, width: int, height: int) -> None:
    f = _font(18)
    if error:
        draw.rectangle((0, top, width, height), fill=BLACK)
        _text_center(draw, width // 2, top + (height - top - 22) // 2, error, f, fill=WHITE)
        return
    draw.rectangle((0, top, width, top + 1), fill=BLACK)
    if weather is None or not weather.ok:
        return
    parts = []
    if weather.temperature_c is not None:
        parts.append(f"{round(weather.temperature_c)} °C")
    if weather.sky_text:
        parts.append(weather.sky_text)
    if weather.sun_hours_today is not None:
        parts.append(f"Sonne heute {_de(weather.sun_hours_today, 1)} h")
    if weather.sun_hours_tomorrow is not None:
        parts.append(f"morgen {_de(weather.sun_hours_tomorrow, 1)} h")
    _text_center(draw, width // 2, top + 6, "  ·  ".join(parts), f)


def _to_panel(img: Image.Image, gray_levels: int) -> Image.Image:
    """Auf die Farbtiefe des Panels reduzieren.

    2: reines Schwarz/Weiß (Schwelle 50 %).
    4: Waveshare-4-Graustufen (0x00, 0x80, 0xC0, 0xFF) — die Kantenglättung der
       Schrift bleibt als Grau erhalten, Zahlen wirken deutlich glatter.
    """
    if gray_levels == 4:
        lut = [0x00 if v < 64 else 0x80 if v < 150 else 0xC0 if v < 225 else 0xFF for v in range(256)]
        return img.point(lut, "L")
    return img.convert("1", dither=Image.Dither.NONE)


# --- Öffentliche Funktion -------------------------------------------------------


def render_png(
    measurement: Measurement | None,
    samples: list[Sample],
    totals: DayTotals,
    output_path: str | Path,
    *,
    weather: WeatherSummary | None = None,
    error: str | None = None,
    show_battery: bool = False,
    now: datetime | None = None,
    width: int = DISPLAY_WIDTH,
    height: int = DISPLAY_HEIGHT,
    gray_levels: int = DISPLAY_GRAY_LEVELS,
) -> Path:
    now = now or datetime.now(ZoneInfo(TIMEZONE))
    img = Image.new("L", (width, height), WHITE)
    draw = ImageDraw.Draw(img)

    y = _draw_header(draw, now, width)
    y = _draw_tiles(draw, measurement, show_battery, y, width)
    footer_top = height - 32
    totals_top = footer_top - 62
    _draw_chart(img, draw, samples, now, y + 4, totals_top - 2, width)

    # Ertrag bewusst aus dem Verlauf: Der Tagesertrag des WR (30535) zählt auch
    # Strom aus dem Speicher mit.
    _draw_totals(draw, totals, len(samples) >= 2, totals_top, width)
    _draw_footer(draw, weather, error, footer_top, width, height)

    out = Path(output_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".tmp.png")
    _to_panel(img, gray_levels).save(tmp)
    os.replace(tmp, out)  # atomar, damit show_eink nie ein halbes Bild liest
    return out
