"""Bilderrahmen-Gehäuse für die PV-Anzeige (Fusion-Skript).

Waveshare 7,5" e-Paper V2 + e-Paper Driver HAT (gesteckt auf Raspberry Pi Zero 2 W)
+ USB-C-Breakout an der Unterseite. Alles 3D-druckbar, ohne Schrauben.

Koordinaten (mm): x = Breite, y = Höhe (oben = +y), z = Tiefe (Front = 0, nach hinten +).
Ausführen in Fusion: Dienstprogramme > Skripte und Zusatzmodule, oder über das MCP.
Maße unten anpassen und das Skript in einem leeren Design neu laufen lassen.
"""
import math
import adsk.core
import adsk.fusion

# ---------------------------------------------------------------- Parameter (mm)
# Panel laut Datenblatt "7.5inch e-Paper V2", Seite 5
PANEL_W, PANEL_H, PANEL_T = 170.2, 111.2, 1.18
AA_W, AA_H = 163.2, 97.92
AA_TOP = 3.5              # Rand oben (gegenüber Flexkabel)
FPC_HALF = 17.0           # halbe Breite der Aussparung fürs Flexkabel (Kabel 22 mm)

WIN_EXTRA = 0.3           # Sichtfenster je Seite größer als aktive Fläche
BORDER = 18.0             # Rahmenbreite um das Sichtfenster
CORNER_R = 4.0
FRONT_T = 2.5             # Stärke der Frontplatte
SHELL_T = 2.4             # Außenwand
RING_T = 2.0              # Innenwand um das Panel
CLR = 0.3                 # Spiel Panel <-> Tasche
STANDOFF_H = 4.0          # Abstand Pi <-> Rückwand (Platz für Lötstellen/Kabel)
STACK = 11.0              # Pi-Oberseite bis HAT-Unterseite (Stiftleiste + Buchsenleiste)
HAT_GAP = 4.5             # Luft zwischen Panel-Rückseite und HAT-Oberseite
BACK_T = 2.4

# Raspberry Pi Zero 2 W / Driver HAT (65 x 30 mm, Löcher 3,5 mm vom Rand, Ø2,75)
PI_W, PI_H = 65.0, 30.0
PI_Y0 = -48.0             # Unterkante Pi/HAT (Flexkabel-Seite)

# USB-C-Breakout 6-polig (VBUS, GND, CC1, D-, D+, CC2), 21,45 x 12,5 mm,
# 2 Löcher Ø3 mit 16 mm Abstand, Lochmitte 2,5 mm von der Buchsenkante
USB_X = -50.0             # Position in x (von hinten gesehen links, von vorn rechts)
USB_PCB_W, USB_PCB_L, USB_PCB_T = 21.45, 12.5, 1.6
USB_HOLE_DX, USB_HOLE_Y, USB_PIN_D = 8.0, 2.5, 2.6   # halber Lochabstand, Abstand zur Kante, Stift-Ø
USB_REC_OVERHANG = 1.5    # wie weit die Buchse über die Platinenkante ragt
USB_REC_W, USB_REC_H, USB_REC_L = 8.94, 3.26, 7.35   # Buchse
USB_PCB_Z = 12.0          # Unterseite der Platine (z)

# ---------------------------------------------------------------- abgeleitete Maße
WIN_X = AA_W / 2 + WIN_EXTRA
WIN_Y = AA_H / 2 + WIN_EXTRA
PANEL_TOP = AA_H / 2 + AA_TOP
PANEL_BOT = PANEL_TOP - PANEL_H
OUT_X = WIN_X + BORDER
OUT_Y = WIN_Y + BORDER
P_X = PANEL_W / 2 + CLR                  # Tasche
P_TOP, P_BOT = PANEL_TOP + CLR, PANEL_BOT - CLR
R_X, R_TOP, R_BOT = P_X + RING_T, P_TOP + RING_T, P_BOT - RING_T
S_X, S_Y = OUT_X - SHELL_T, OUT_Y - SHELL_T     # Innenkontur Außenwand

Z_PANEL_BACK = FRONT_T + PANEL_T
Z_TRAY_FRONT = Z_PANEL_BACK + 0.12
Z_HAT_FRONT = Z_PANEL_BACK + HAT_GAP
Z_PI_FRONT = Z_HAT_FRONT + 1.6 + STACK
Z_PI_BACK = Z_PI_FRONT + 1.0
Z_BACK_IN = Z_PI_BACK + STANDOFF_H
DEPTH = Z_BACK_IN + BACK_T

T_X, T_TOP, T_BOT = P_X - 0.2, P_TOP - 0.2, P_BOT + 0.2   # Wanne außen
TW = 1.6                                                   # Wannenwand
GROOVE_Z0, GROOVE_Z1 = Z_PANEL_BACK + 2.3, Z_PANEL_BACK + 4.3
BUMP = 0.6

USB_REC_Z = USB_PCB_Z + USB_PCB_T + USB_REC_H / 2
USB_BLOCK_TOP = USB_PCB_Z + 1.0
USB_BLOCK_HW = USB_PCB_W / 2 + 1.8        # halbe Breite Auflageblock
USB_CUT_HW = USB_PCB_W / 2 + 2.3          # halbe Breite der Aussparungen
USB_EDGE_Y = -S_Y + USB_REC_OVERHANG      # Platinenkante auf der Buchsenseite

app = adsk.core.Application.get()


def v(mm):
    return mm / 10.0


def P(x, y, z=0.0):
    return adsk.core.Point3D.create(v(x), v(y), v(z))


def rrect(sk, x0, x1, y0, y1, r=0.0):
    L = sk.sketchCurves.sketchLines
    if r <= 0:
        L.addTwoPointRectangle(P(x0, y0), P(x1, y1))
        return
    A = sk.sketchCurves.sketchArcs
    L.addByTwoPoints(P(x0 + r, y0), P(x1 - r, y0))
    L.addByTwoPoints(P(x1, y0 + r), P(x1, y1 - r))
    L.addByTwoPoints(P(x1 - r, y1), P(x0 + r, y1))
    L.addByTwoPoints(P(x0, y1 - r), P(x0, y0 + r))
    h = math.pi / 2
    A.addByCenterStartSweep(P(x1 - r, y0 + r), P(x1 - r, y0), h)
    A.addByCenterStartSweep(P(x1 - r, y1 - r), P(x1, y1 - r), h)
    A.addByCenterStartSweep(P(x0 + r, y1 - r), P(x0 + r, y1), h)
    A.addByCenterStartSweep(P(x0 + r, y0 + r), P(x0, y0 + r), h)


def _extrude(comp, prof, z0, z1, op, body):
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(prof, op)
    inp.startExtent = adsk.fusion.OffsetStartDefinition.create(
        adsk.core.ValueInput.createByReal(v(z0)))
    inp.setOneSideExtent(
        adsk.fusion.DistanceExtentDefinition.create(adsk.core.ValueInput.createByReal(v(z1 - z0))),
        adsk.fusion.ExtentDirections.PositiveExtentDirection)
    if body is not None:
        inp.participantBodies = [body]
    f = ext.add(inp)
    return f.bodies.item(0) if f.bodies.count else body


NEW = adsk.fusion.FeatureOperations.NewBodyFeatureOperation
JOIN = adsk.fusion.FeatureOperations.JoinFeatureOperation
CUT = adsk.fusion.FeatureOperations.CutFeatureOperation


def box(comp, x0, x1, y0, y1, z0, z1, op, body=None, r=0.0, name=None):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    if name:
        sk.name = name
    rrect(sk, min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), r)
    return _extrude(comp, sk.profiles.item(0), z0, z1, op, body)


def cyl(comp, x, y, d, z0, z1, op, body=None):
    sk = comp.sketches.add(comp.xYConstructionPlane)
    sk.sketchCurves.sketchCircles.addByCenterRadius(P(x, y), v(d / 2))
    return _extrude(comp, sk.profiles.item(0), z0, z1, op, body)


def offset_plane(comp, base, d, axis):
    planes = comp.constructionPlanes
    for sign in (1, -1):
        inp = planes.createInput()
        inp.setByOffset(base, adsk.core.ValueInput.createByReal(v(sign * d)))
        cp = planes.add(inp)
        o = cp.geometry.origin
        got = {'x': o.x, 'y': o.y}[axis]
        if abs(got - v(d)) < 1e-6:
            cp.isLightBulbOn = False
            return cp
        cp.deleteMe()
    raise RuntimeError('Konstruktionsebene nicht erzeugbar')


def prism(comp, plane, pts, width, op, body=None):
    """Polygon (Modellkoordinaten) auf plane, symmetrisch um die Ebene extrudiert."""
    sk = comp.sketches.add(plane)
    sp = [sk.modelToSketchSpace(P(*p)) for p in pts]
    L = sk.sketchCurves.sketchLines
    for i in range(len(sp)):
        L.addByTwoPoints(sp[i], sp[(i + 1) % len(sp)])
    ext = comp.features.extrudeFeatures
    inp = ext.createInput(sk.profiles.item(0), op)
    inp.setSymmetricExtent(adsk.core.ValueInput.createByReal(v(width)), True)
    if body is not None:
        inp.participantBodies = [body]
    f = ext.add(inp)
    return f.bodies.item(0) if f.bodies.count else body


def chamfer(comp, body, pick, dist):
    edges = adsk.core.ObjectCollection.create()
    for e in body.edges:
        if pick(e.boundingBox):
            edges.add(e)
    if edges.count == 0:
        return
    ch = comp.features.chamferFeatures
    inp = ch.createInput2()
    inp.chamferEdgeSets.addEqualDistanceChamferEdgeSet(
        edges, adsk.core.ValueInput.createByReal(v(dist)), False)
    ch.add(inp)


def new_comp(root, name, dx=0.0, dy=0.0, dz=0.0):
    m = adsk.core.Matrix3D.create()
    m.translation = adsk.core.Vector3D.create(v(dx), v(dy), v(dz))
    occ = root.occurrences.addNewComponent(m)
    occ.component.name = name
    return occ.component


# ---------------------------------------------------------------- Rahmen
def build_rahmen(c):
    b = box(c, -OUT_X, OUT_X, -OUT_Y, OUT_Y, 0, DEPTH, NEW, r=CORNER_R, name='Aussen')
    b.name = 'Rahmen'
    box(c, -S_X, S_X, -S_Y, S_Y, FRONT_T, DEPTH, CUT, b, r=CORNER_R - SHELL_T)
    box(c, -WIN_X, WIN_X, -WIN_Y, WIN_Y, 0, FRONT_T, CUT, b, name='Sichtfenster')
    # Innenwand um das Panel
    box(c, -R_X, R_X, R_BOT, R_TOP, FRONT_T, Z_BACK_IN, JOIN, b)
    box(c, -P_X, P_X, P_BOT, P_TOP, FRONT_T, Z_BACK_IN, CUT, b, name='Paneltasche')
    # Rippen zwischen Innen- und Außenwand (Auflage der Rückwand)
    for x in (-60, 0, 60):
        box(c, x - 0.8, x + 0.8, R_TOP - 0.5, S_Y + 0.5, FRONT_T, Z_BACK_IN, JOIN, b)
    for x in (30, 75, -80):
        box(c, x - 0.8, x + 0.8, -S_Y - 0.5, R_BOT + 0.5, FRONT_T, Z_BACK_IN, JOIN, b)
    for s in (-1, 1):
        for y in (-30, 0, 30):
            box(c, s * (R_X - 0.5), s * (S_X + 0.5), y - 0.8, y + 0.8, FRONT_T, Z_BACK_IN, JOIN, b)
    # Rastnut für die Rückwand
    box(c, -(P_X + 0.8), P_X + 0.8, P_BOT - 0.8, P_TOP + 0.8, GROOVE_Z0, GROOVE_Z1, CUT, b,
        name='Rastnut')
    # Durchgang Flexkabel unten
    box(c, -FPC_HALF, FPC_HALF, R_BOT - 0.1, P_BOT + 0.2, FRONT_T, Z_PANEL_BACK + 10, CUT, b,
        name='FPC')
    # USB-C: Auflage, Platinentasche, Durchbruch, Senkung für Stecker
    box(c, USB_X - USB_BLOCK_HW, USB_X + USB_BLOCK_HW, -S_Y - 0.2, P_BOT, FRONT_T, USB_BLOCK_TOP,
        JOIN, b)
    box(c, USB_X - USB_CUT_HW, USB_X + USB_CUT_HW, R_BOT - 0.1, P_BOT + 0.2, USB_BLOCK_TOP,
        Z_BACK_IN, CUT, b)
    box(c, USB_X - USB_PCB_W / 2 - 0.2, USB_X + USB_PCB_W / 2 + 0.2, -S_Y, P_BOT,
        USB_PCB_Z, USB_BLOCK_TOP + 0.1, CUT, b, name='USB-Platine')
    for sx in (-1, 1):   # Zentrierstifte in die Befestigungslöcher
        cyl(c, USB_X + sx * USB_HOLE_DX, USB_EDGE_Y + USB_HOLE_Y, USB_PIN_D,
            USB_PCB_Z, USB_PCB_Z + USB_PCB_T + 0.4, JOIN, b)
    box(c, USB_X - 4.7, USB_X + 4.7, -OUT_Y - 0.5, -S_Y + 0.6,
        USB_REC_Z - 1.8, USB_REC_Z + 1.8, CUT, b, r=1.2, name='USB-C')
    box(c, USB_X - 6.5, USB_X + 6.5, -OUT_Y - 0.5, -OUT_Y + 1.8,
        USB_REC_Z - 3.5, USB_REC_Z + 3.5, CUT, b, r=2.0, name='USB-Senkung')
    # Griffmulde zum Öffnen (oben)
    box(c, -10, 10, S_Y - 0.5, OUT_Y + 0.5, DEPTH - 2.0, DEPTH, CUT, b, name='Griffmulde')
    # Fasen an der Front
    eps = 1e-5
    chamfer(c, b, lambda bb: bb.maxPoint.z < eps and abs(bb.maxPoint.x) <= v(WIN_X) + eps
            and abs(bb.minPoint.x) <= v(WIN_X) + eps and abs(bb.maxPoint.y) <= v(WIN_Y) + eps
            and abs(bb.minPoint.y) <= v(WIN_Y) + eps, 1.0)
    chamfer(c, b, lambda bb: bb.maxPoint.z < eps and (abs(bb.maxPoint.x) > v(OUT_X) - 0.5
            or abs(bb.minPoint.x) > v(OUT_X) - 0.5 or abs(bb.maxPoint.y) > v(OUT_Y) - 0.5
            or abs(bb.minPoint.y) > v(OUT_Y) - 0.5), 1.2)
    return b


# ---------------------------------------------------------------- Rückwand
def build_rueckwand(c):
    b = box(c, -(S_X - 0.2), S_X - 0.2, -(S_Y - 0.2), S_Y - 0.2, Z_BACK_IN, DEPTH, NEW,
            r=CORNER_R - SHELL_T - 0.2, name='Platte')
    b.name = 'Rueckwand'
    # Wanne, drückt das Panel an
    box(c, -T_X, T_X, T_BOT, T_TOP, Z_TRAY_FRONT, Z_BACK_IN, JOIN, b)
    box(c, -(T_X - TW), T_X - TW, T_BOT + TW, T_TOP - TW, Z_TRAY_FRONT, Z_BACK_IN, CUT, b)
    box(c, -FPC_HALF, FPC_HALF, T_BOT - 0.2, T_BOT + TW + 0.2, Z_TRAY_FRONT,
        Z_PANEL_BACK + 10, CUT, b, name='FPC')
    box(c, USB_X - USB_CUT_HW, USB_X + USB_CUT_HW, T_BOT - 0.2, T_BOT + TW + 0.2, Z_TRAY_FRONT,
        USB_REC_Z + 4, CUT, b, name='USB')
    # Rastzungen: Schlitze + Nocken
    zs = Z_PANEL_BACK + 14
    zb = (GROOVE_Z0 + GROOVE_Z1) / 2
    yz = offset_plane  # Kurzname
    for x, top in ((-50, True), (50, True), (30, False), (65, False)):
        y0, y1 = (T_TOP - TW - 0.1, T_TOP + 0.1) if top else (T_BOT - 0.1, T_BOT + TW + 0.1)
        for dx in (-11, 10):
            box(c, x + dx, x + dx + 1, y0, y1, Z_TRAY_FRONT, zs, CUT, b)
        pl = yz(c, c.yZConstructionPlane, x, 'x')
        yo = T_TOP if top else T_BOT
        s = 1 if top else -1
        prism(c, pl, [(x, yo - s * 0.2, zb - 0.8), (x, yo + s * BUMP, zb), (x, yo - s * 0.2, zb + 0.8)],
              18, JOIN, b)
    for s in (-1, 1):
        x0, x1 = s * (T_X - TW - 0.1), s * (T_X + 0.1)
        for dy in (-11, 10):
            box(c, x0, x1, dy, dy + 1, Z_TRAY_FRONT, zs, CUT, b)
        pl = yz(c, c.xZConstructionPlane, 0.0, 'y')
        prism(c, pl, [(s * (T_X - 0.2), 0, zb - 0.8), (s * (T_X + BUMP), 0, zb),
                      (s * (T_X - 0.2), 0, zb + 0.8)], 18, JOIN, b)
    # Pi-Abstandshalter mit Zentrierstiften
    for x in (-(PI_W / 2 - 3.5), PI_W / 2 - 3.5):
        for y in (PI_Y0 + 3.5, PI_Y0 + PI_H - 3.5):
            cyl(c, x, y, 6.0, Z_PI_BACK, Z_BACK_IN, JOIN, b)
            cyl(c, x, y, 2.5, Z_PI_FRONT - 3.8, Z_PI_BACK, JOIN, b)
    build_steckhuelsen(c, b)
    # Niederhalter USB-Buchse
    box(c, USB_X - 3, USB_X + 3, -S_Y + 2, R_BOT + 1.5,
        USB_PCB_Z + USB_PCB_T + USB_REC_H + 0.1, Z_BACK_IN, JOIN, b)
    # Schlüssellöcher zum Aufhängen: Loch + Schlitz in der Platte, dahinter ein Hohlraum
    # mit 45°-Giebeldach (druckt ohne Stützen, stoppt den Nagel vor dem Display)
    pl = offset_plane(c, c.xZConstructionPlane, 34.0, 'y')
    for x in (-60, 60):
        cyl(c, x, 30, 8.5, Z_BACK_IN, DEPTH, CUT, b)
        box(c, x - 2.1, x + 2.1, 30, 38, Z_BACK_IN, DEPTH, CUT, b)
        for hw, length, op in ((6.35, 20.2, JOIN), (4.75, 17.0, CUT)):
            gable = [(x - hw, Z_BACK_IN), (x + hw, Z_BACK_IN), (x + hw, Z_BACK_IN - 3.0),
                     (x, Z_BACK_IN - 3.0 - hw), (x - hw, Z_BACK_IN - 3.0)]
            prism(c, pl, [(px, 34.0, pz) for px, pz in gable], length, op, b)
    # Lüftungsschlitze über/unter dem Pi
    for i in range(10):
        x = -27 + i * 6
        box(c, x - 1, x + 1, -13, -3, Z_BACK_IN, DEPTH, CUT, b)
        box(c, x - 1, x + 1, -55, -51, Z_BACK_IN, DEPTH, CUT, b)
    return b


# Pi-Halterung: Steckhülsen auf der Rückwand + separat gedruckte Klammern (flach liegend
# gedruckt, damit die Schichtlinien längs durch die Klammer laufen).
# (Achse, Kantenkoordinate, Richtung nach außen, Mitte entlang der Kante)
# Schmalseiten nahe der Stiftleisten-Ecken, Längsseite mittig zwischen Mini-HDMI und Micro-USB.
CLIP_W = 5.0
CLIP_SOCKETS = (
    ('x', PI_W / 2, 1, PI_Y0 + PI_H - 4.5),
    ('x', -PI_W / 2, -1, PI_Y0 + PI_H - 4.5),
    ('y', PI_Y0, -1, 0.0),
)
# Steckhülse: Schlitz k 0,15..3,15 (3,0 mm), 5,3 mm breit, 5 mm tief; in der Außenwand ein
# Fenster, in das die Rastnase der Klammer einrastet.
# Klammer (k = Abstand nach außen von der Platinenkante, z = Tiefe): Bein als Gabel mit
# Längsschlitz, äußere Zinke federt nach innen (biegt in Druckrichtung = entlang der Schichten).
SLOT_K0, SLOT_K1 = 0.15, 3.15
SOCKET_WALL = 1.4
WIN_Z0, WIN_Z1, WIN_HW = Z_BACK_IN - 1.8, Z_BACK_IN - 0.2, 1.75
CLIP_K0, CLIP_K1 = 0.25, 3.05            # Bein: 0,1 mm Spiel zu beiden Schlitzwänden
CLIP_SLIT = (1.25, 2.05)                 # Längsschlitz -> innere Zinke 1,0, äußere 1,0 mm
CLIP_BOTTOM = Z_BACK_IN + 1.1
CLIP_TOP = Z_PI_FRONT - 3.3              # Vorderkante Grifflasche
GRIP_Z1 = Z_PI_FRONT - 2.1
SLIT_TOP = GRIP_Z1 + 0.3
BARB = 0.4                               # Rastnase steht 0,4 mm vor, 3 mm breit (Fenster 3,5)
BARB_Z = WIN_Z0 + 0.1                    # Rastfläche liegt am vorderen Fensterrand an


def build_steckhuelsen(c, b):
    z_top = Z_PI_BACK + 0.2
    hw = CLIP_W / 2 + 1.75
    for axis, e, s, t in CLIP_SOCKETS:
        for k0, k1, w, z0, z1, op in (
                (-2.0, SLOT_K1 + SOCKET_WALL, hw, z_top, Z_BACK_IN, JOIN),
                (SLOT_K0, SLOT_K1, CLIP_W / 2 + 0.15, z_top, Z_BACK_IN + 1.2, CUT),
                (SLOT_K1 - 0.2, SLOT_K1 + SOCKET_WALL + 0.2, WIN_HW, WIN_Z0, WIN_Z1, CUT)):
            n0, n1 = sorted((e + s * k0, e + s * k1))
            if axis == 'x':
                box(c, n0, n1, t - w, t + w, z0, z1, op, b)
            else:
                box(c, t - w, t + w, n0, n1, z0, z1, op, b)


def build_klammer_koerper(c, pl, e, t):
    """Klammer an der Hülse mit Kante e (Achse x, nach außen +) und Mitte t, auf Ebene y = t."""
    def pr(pts, width, op, body=None):
        return prism(c, pl, [(e + k, t, z) for k, z in pts], width, op, body)
    def rect(k0, k1, z0, z1):
        return [(k0, z0), (k1, z0), (k1, z1), (k0, z1)]
    kb = pr(rect(CLIP_K0, CLIP_K1, CLIP_TOP, CLIP_BOTTOM), CLIP_W, NEW)                 # Bein
    pr(rect(-0.8, CLIP_K0 + 0.1, Z_PI_FRONT - 1.25, Z_PI_FRONT - 0.05), CLIP_W, JOIN, kb)  # Nase
    pr(rect(CLIP_K1 - 0.1, CLIP_K1 + 1.45, CLIP_TOP, GRIP_Z1), CLIP_W, JOIN, kb)         # Griff
    pr(rect(CLIP_SLIT[0], CLIP_SLIT[1], SLIT_TOP, CLIP_BOTTOM + 0.5), CLIP_W + 1, CUT, kb)  # Schlitz
    pr([(CLIP_K1 - 0.1, BARB_Z), (CLIP_K1 + BARB, BARB_Z), (CLIP_K1 - 0.1, BARB_Z + 1.3)],
       3.0, JOIN, kb)                                                                     # Rastnase
    kb.name = 'Pi-Klammer'
    return kb


def build_klammer(root):
    """Klammer an der +x-Steckhülse, dazu zwei weitere Exemplare an den anderen Hülsen."""
    c = new_comp(root, 'Pi-Klammer (3x drucken)')
    _, e, _, t = CLIP_SOCKETS[0]
    pl = offset_plane(c, c.xZConstructionPlane, t, 'y')
    kb = build_klammer_koerper(c, pl, e, t)
    for ang, tx, ty in ((180, 0.0, 2 * t), (-90, -t, PI_Y0 + e)):
        m = adsk.core.Matrix3D.create()
        m.setToRotation(math.radians(ang), adsk.core.Vector3D.create(0, 0, 1),
                        adsk.core.Point3D.create(0, 0, 0))
        m.translation = adsk.core.Vector3D.create(v(tx), v(ty), 0)
        root.occurrences.addExistingComponent(c, m)
    return kb


# ---------------------------------------------------------------- Aufstellfuß
def build_fuss(c):
    a = math.radians(15)
    w = DEPTH + 0.6
    p0 = (20.0, 12.0)
    n = (math.cos(a), -math.sin(a))
    u = (math.sin(a), math.cos(a))
    p1 = (p0[0] + w * n[0], p0[1] + w * n[1])
    p2 = (p1[0] + 40 * u[0], p1[1] + 40 * u[1])
    p3 = (p0[0] + 40 * u[0], p0[1] + 40 * u[1])
    outline = [(0, 0), (75, 0), (75, 16), (64, 26), (11, 26), (0, 16)]
    b = prism(c, c.yZConstructionPlane, [(0, y, z) for y, z in outline], 30, NEW)
    b.name = 'Fuss'
    prism(c, c.yZConstructionPlane, [(0, y, z) for y, z in (p0, p1, p2, p3)], 40, CUT, b)
    return b


# ---------------------------------------------------------------- Referenzteile
def build_referenz(c):
    def ref(name, *args, r=0.0):
        bb = box(c, *args, NEW, r=r)
        bb.name = name
    ref('Panel', -PANEL_W / 2, PANEL_W / 2, PANEL_BOT, PANEL_TOP, FRONT_T, Z_PANEL_BACK)
    ref('Driver HAT', -PI_W / 2, PI_W / 2, PI_Y0, PI_Y0 + 30.2, Z_HAT_FRONT, Z_HAT_FRONT + 1.6)
    ref('Stiftleiste', -25.4, 25.4, PI_Y0 + PI_H - 6, PI_Y0 + PI_H - 1, Z_HAT_FRONT + 1.6, Z_PI_FRONT)
    ref('Pi Zero 2 W', -PI_W / 2, PI_W / 2, PI_Y0, PI_Y0 + PI_H, Z_PI_FRONT, Z_PI_BACK, r=3.0)
    ref('USB-C Platine', USB_X - USB_PCB_W / 2, USB_X + USB_PCB_W / 2, USB_EDGE_Y,
        USB_EDGE_Y + USB_PCB_L, USB_PCB_Z, USB_PCB_Z + USB_PCB_T)
    ref('USB-C Buchse', USB_X - USB_REC_W / 2, USB_X + USB_REC_W / 2, -S_Y, -S_Y + USB_REC_L,
        USB_PCB_Z + USB_PCB_T, USB_PCB_Z + USB_PCB_T + USB_REC_H)


def run(_context: str):
    design = adsk.fusion.Design.cast(app.activeProduct)
    design.designType = adsk.fusion.DesignTypes.ParametricDesignType
    root = design.rootComponent
    rahmen = build_rahmen(new_comp(root, 'Rahmen'))
    rueck = build_rueckwand(new_comp(root, 'Rueckwand'))
    build_klammer(root)
    build_referenz(new_comp(root, 'Referenz (nicht drucken)'))
    build_fuss(new_comp(root, 'Aufstellfuss (2x drucken)', dy=-OUT_Y - 100))
    print('Aussenmasse: %.1f x %.1f x %.1f mm' % (2 * OUT_X, 2 * OUT_Y, DEPTH))
    for b in (rahmen, rueck):
        print(b.name, 'Volumen %.1f cm3' % b.volume)
