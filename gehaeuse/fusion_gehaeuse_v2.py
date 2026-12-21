"""Bilderrahmen-Gehäuse für die PV-Anzeige, Version 2 (Fusion-Skript).

Waveshare 7,5" e-Paper V2 mit Adapterplatine auf der Rückseite + e-Paper Driver HAT
(gesteckt auf Raspberry Pi Zero 2 W) + USB-C-Breakout an der Unterseite.
Verbindungen nur mit Zylinderkopfschrauben und Einschmelzmuttern (M2 / M3), keine Clips.
Zum Aufhängen an der Wand (Schlüssellöcher), Lüftungsschlitze oben und unten.

Koordinaten (mm): x = Breite, y = Höhe (oben = +y), z = Tiefe (Front = 0, nach hinten +).
Ausführen in einem leeren Fusion-Design (Dienstprogramme > Skripte und Zusatzmodule).

Schrauben:  Rückwand  6x M3x8   |  Pi  4x M2x6   |  USB-C  2x M3x8
Einschmelzmuttern: 6+2x M3 (Ø4,45), 4x M2 (Ø3,2)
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
# Adapterplatine auf der Displayrückseite (Gesamtdicke dort 6,2 mm)
ADAPTER_W, ADAPTER_H, ADAPTER_Y = 35.0, 20.0, 5.0    # Länge (x), Tiefe (y), Abstand Unterkante
ADAPTER_THICK = 6.2

WIN_EXTRA = 0.3           # Sichtfenster je Seite größer als aktive Fläche
BORDER = 18.0             # Rahmenbreite um das Sichtfenster
CORNER_R = 4.0
FRONT_T = 2.5             # Stärke der Frontplatte
SHELL_T = 2.4             # Außenwand
RING_T = 2.0              # Innenwand um das Panel
CLR = 0.5                 # Spiel Panel <-> Tasche (je Seite)
CORNER_RELIEF_D = 3.0     # Freistich in den Taschenecken
STANDOFF_H = 4.0          # Abstand Pi <-> Rückwand
STACK = 11.0              # Pi-Oberseite bis HAT-Unterseite (Stiftleiste + Buchsenleiste)
HAT_GAP = 4.5             # Luft zwischen Panel-Rückseite und HAT-Oberseite
BACK_T = 2.4

# Einschmelzmuttern / Schrauben
M2_INSERT_HOLE, M2_INSERT_DEPTH = 2.9, 5.5      # für Einschmelzmutter M2 Ø3,2
M3_INSERT_HOLE, M3_INSERT_DEPTH = 4.0, 7.0      # für Einschmelzmutter M3 Ø4,45
M2_CLEAR = 2.4
M3_CLEAR, M3_HEAD_D, M3_HEAD_H = 3.4, 6.0, 3.2   # Durchgang, Senkung für Zylinderkopf
BOSS_D = 9.0

# Raspberry Pi Zero 2 W / Driver HAT (65 x 30 mm, Löcher 3,5 mm vom Rand)
PI_W, PI_H = 65.0, 30.0
PI_Y0 = -10.0             # Unterkante Pi/HAT, oberhalb der Adapterplatine

# USB-C-Breakout 6-polig, 21,45 x 12,5 mm, 2 Löcher Ø3 mit 16 mm Abstand,
# Lochmitte 2,5 mm von der Platinenkante, Buchse steht 1,5 mm über
USB_X = -50.0             # Position in x (von hinten gesehen links, von vorn rechts)
USB_PCB_W, USB_PCB_L, USB_PCB_T = 21.45, 12.5, 1.6
USB_HOLE_DX, USB_HOLE_Y = 8.0, 2.5
USB_REC_OVERHANG = 1.5
USB_REC_W, USB_REC_H, USB_REC_L = 8.94, 3.26, 7.35
USB_PCB_Z = 12.0          # Unterseite der Platine (z)

# Lüftungsschlitze (in der Außenwand oben/unten)
VENT_W, VENT_PITCH = 2.0, 5.0
VENT_TOP_X = [x for x in range(-50, 51, 5) if abs(x) >= 10]
VENT_BOT_X = list(range(35, 71, 5))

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
Z_ADAPTER_BACK = FRONT_T + ADAPTER_THICK
Z_HAT_FRONT = Z_PANEL_BACK + HAT_GAP
Z_PI_FRONT = Z_HAT_FRONT + 1.6 + STACK
Z_PI_BACK = Z_PI_FRONT + 1.0
Z_BACK_IN = Z_PI_BACK + STANDOFF_H
DEPTH = Z_BACK_IN + BACK_T

T_X, T_TOP, T_BOT = P_X - 0.2, P_TOP - 0.2, P_BOT + 0.2   # Wanne außen
TW = 1.6                                                   # Wannenwand

USB_REC_Z = USB_PCB_Z + USB_PCB_T + USB_REC_H / 2
USB_BLOCK_TOP = USB_PCB_Z + 1.0
USB_BLOCK_HW = USB_PCB_W / 2 + 1.8
USB_CUT_HW = USB_PCB_W / 2 + 2.3
USB_EDGE_Y = -S_Y + USB_REC_OVERHANG
USB_HOLE_YC = USB_EDGE_Y + USB_HOLE_Y

# Verschraubung Rückwand: Säulen im Kanal zwischen Innen- und Außenwand
CH_X = (R_X + S_X) / 2                   # Mitte Seitenkanal
CH_TOP = (R_TOP + S_Y) / 2               # Mitte oberer Kanal
BACK_SCREWS = [(sx * CH_X, y) for sx in (-1, 1) for y in (CH_TOP, 0.0, P_BOT + 4.0)]
Z_COL_TOP = Z_BACK_IN - 3.0              # Säulenende; darüber der Dom der Rückwand

PI_HOLES = [(sx * (PI_W / 2 - 3.5), y) for sx in (-1, 1)
            for y in (PI_Y0 + 3.5, PI_Y0 + PI_H - 3.5)]
VENT_Z0, VENT_Z1 = 11.0, Z_BACK_IN - 2.0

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
    # Innenwand um das Panel, Tasche mit Freistichen in den Ecken
    box(c, -R_X, R_X, R_BOT, R_TOP, FRONT_T, Z_BACK_IN, JOIN, b)
    box(c, -P_X, P_X, P_BOT, P_TOP, FRONT_T, Z_BACK_IN, CUT, b, name='Paneltasche')
    for sx in (-1, 1):
        for y in (P_BOT, P_TOP):
            cyl(c, sx * (P_X - 0.3), y + (0.3 if y == P_BOT else -0.3), CORNER_RELIEF_D,
                FRONT_T, Z_BACK_IN, CUT, b)
    # Rippen zwischen Innen- und Außenwand
    for x in (-60, 0, 60):
        box(c, x - 0.8, x + 0.8, R_TOP - 0.5, S_Y + 0.5, FRONT_T, Z_BACK_IN, JOIN, b)
    for x in (30, 75, -80):
        box(c, x - 0.8, x + 0.8, -S_Y - 0.5, R_BOT + 0.5, FRONT_T, Z_BACK_IN, JOIN, b)
    for s in (-1, 1):
        for y in (-30, 30):
            box(c, s * (R_X - 0.5), s * (S_X + 0.5), y - 0.8, y + 0.8, FRONT_T, Z_BACK_IN, JOIN, b)
    # Schraubsäulen für die Rückwand (M3-Einschmelzmutter von hinten)
    for x, y in BACK_SCREWS:
        cyl(c, x, y, BOSS_D, FRONT_T, Z_COL_TOP, JOIN, b)
        cyl(c, x, y, M3_INSERT_HOLE, Z_COL_TOP - M3_INSERT_DEPTH, Z_COL_TOP, CUT, b)
    # Durchgang Flexkabel unten
    box(c, -FPC_HALF, FPC_HALF, R_BOT - 0.1, P_BOT + 0.2, FRONT_T, Z_PANEL_BACK + 10, CUT, b,
        name='FPC')
    # USB-C: Auflageblock (mit 45°-Fortsatz über der Paneltasche für die Einschmelzmuttern)
    box(c, USB_X - USB_BLOCK_HW, USB_X + USB_BLOCK_HW, -S_Y - 0.2, P_BOT, FRONT_T, USB_BLOCK_TOP,
        JOIN, b)
    ext = 4.0
    pl = offset_plane(c, c.yZConstructionPlane, USB_X, 'x')
    prism(c, pl, [(USB_X, P_BOT - 0.1, USB_BLOCK_TOP), (USB_X, P_BOT + ext, USB_BLOCK_TOP),
                  (USB_X, P_BOT + ext, Z_PANEL_BACK + 0.4 + ext),
                  (USB_X, P_BOT, Z_PANEL_BACK + 0.4), (USB_X, P_BOT - 0.1, Z_PANEL_BACK + 0.4)],
          2 * USB_BLOCK_HW, JOIN, b)
    box(c, USB_X - USB_CUT_HW, USB_X + USB_CUT_HW, R_BOT - 0.1, P_BOT + 0.2, USB_BLOCK_TOP,
        Z_BACK_IN, CUT, b)
    box(c, USB_X - USB_PCB_W / 2 - 0.2, USB_X + USB_PCB_W / 2 + 0.2, -S_Y, P_BOT + ext + 0.1,
        USB_PCB_Z, USB_BLOCK_TOP + 0.1, CUT, b, name='USB-Platine')
    for sx in (-1, 1):
        cyl(c, USB_X + sx * USB_HOLE_DX, USB_HOLE_YC, M3_INSERT_HOLE,
            USB_PCB_Z - M3_INSERT_DEPTH, USB_PCB_Z, CUT, b)
    box(c, USB_X - 4.7, USB_X + 4.7, -OUT_Y - 0.5, -S_Y + 0.6,
        USB_REC_Z - 1.8, USB_REC_Z + 1.8, CUT, b, r=1.2, name='USB-C')
    box(c, USB_X - 6.5, USB_X + 6.5, -OUT_Y - 0.5, -OUT_Y + 1.8,
        USB_REC_Z - 3.5, USB_REC_Z + 3.5, CUT, b, r=2.0, name='USB-Senkung')
    # Lüftungsschlitze oben/unten (Außenwand) + Fenster in der Innenwand dahinter
    for x in VENT_TOP_X:
        box(c, x - VENT_W / 2, x + VENT_W / 2, S_Y - 0.5, OUT_Y + 0.5, VENT_Z0, VENT_Z1, CUT, b)
    for x in VENT_BOT_X:
        box(c, x - VENT_W / 2, x + VENT_W / 2, -OUT_Y - 0.5, -S_Y + 0.5, VENT_Z0, VENT_Z1, CUT, b)
    for x0, x1 in ((min(VENT_TOP_X), -min(abs(x) for x in VENT_TOP_X)),
                   (min(abs(x) for x in VENT_TOP_X), max(VENT_TOP_X))):
        box(c, x0 - 1.5, x1 + 1.5, P_TOP - 0.1, R_TOP + 0.1, VENT_Z0, VENT_Z1, CUT, b)
    box(c, min(VENT_BOT_X) - 1.5, max(VENT_BOT_X) + 1.5, R_BOT - 0.1, P_BOT + 0.1,
        VENT_Z0, VENT_Z1, CUT, b)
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
    # Luftdurchlass in der Wanne hinter den Lüftungsschlitzen
    for x0, x1 in ((min(VENT_TOP_X), -min(abs(x) for x in VENT_TOP_X)),
                   (min(abs(x) for x in VENT_TOP_X), max(VENT_TOP_X))):
        box(c, x0 - 1.5, x1 + 1.5, T_TOP - TW - 0.2, T_TOP + 0.2, VENT_Z0, VENT_Z1, CUT, b)
    box(c, min(VENT_BOT_X) - 1.5, max(VENT_BOT_X) + 1.5, T_BOT - 0.2, T_BOT + TW + 0.2,
        VENT_Z0, VENT_Z1, CUT, b)
    # Schraubdome: Zylinderkopf versenkt, Durchgang zur Säule im Rahmen
    for x, y in BACK_SCREWS:
        cyl(c, x, y, BOSS_D, Z_COL_TOP + 0.2, Z_BACK_IN, JOIN, b)
        cyl(c, x, y, M3_CLEAR, Z_COL_TOP, DEPTH, CUT, b)
        cyl(c, x, y, M3_HEAD_D, DEPTH - M3_HEAD_H, DEPTH, CUT, b)
    # Pi-Abstandshalter mit M2-Einschmelzmuttern
    for x, y in PI_HOLES:
        cyl(c, x, y, 6.0, Z_PI_BACK, Z_BACK_IN, JOIN, b)
        cyl(c, x, y, M2_INSERT_HOLE, Z_PI_BACK, Z_PI_BACK + M2_INSERT_DEPTH, CUT, b)
    # Niederhalter USB-Buchse
    box(c, USB_X - 3, USB_X + 3, -S_Y + 2, R_BOT + 1.5,
        USB_PCB_Z + USB_PCB_T + USB_REC_H + 0.1, Z_BACK_IN, JOIN, b)
    # Schlüssellöcher: Loch + Schlitz, dahinter Hohlraum mit 45°-Giebeldach (ohne Stützen)
    pl = offset_plane(c, c.xZConstructionPlane, 34.0, 'y')
    for x in (-60, 60):
        cyl(c, x, 30, 8.5, Z_BACK_IN, DEPTH, CUT, b)
        box(c, x - 2.1, x + 2.1, 30, 38, Z_BACK_IN, DEPTH, CUT, b)
        for hw, length, op in ((6.35, 20.2, JOIN), (4.75, 17.0, CUT)):
            gable = [(x - hw, Z_BACK_IN), (x + hw, Z_BACK_IN), (x + hw, Z_BACK_IN - 3.0),
                     (x, Z_BACK_IN - 3.0 - hw), (x - hw, Z_BACK_IN - 3.0)]
            prism(c, pl, [(px, 34.0, pz) for px, pz in gable], length, op, b)
    return b


# ---------------------------------------------------------------- Referenzteile
def build_referenz(c):
    def ref(name, *args, r=0.0):
        bb = box(c, *args, NEW, r=r)
        bb.name = name
    ref('Panel', -PANEL_W / 2, PANEL_W / 2, PANEL_BOT, PANEL_TOP, FRONT_T, Z_PANEL_BACK)
    ref('Adapterplatine', -ADAPTER_W / 2, ADAPTER_W / 2, PANEL_BOT + ADAPTER_Y,
        PANEL_BOT + ADAPTER_Y + ADAPTER_H, Z_PANEL_BACK, Z_ADAPTER_BACK)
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
    build_referenz(new_comp(root, 'Referenz (nicht drucken)'))
    print('Aussenmasse: %.1f x %.1f x %.1f mm' % (2 * OUT_X, 2 * OUT_Y, DEPTH))
    for b in (rahmen, rueck):
        print(b.name, 'Volumen %.1f cm3' % b.volume)
