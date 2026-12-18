# 18.12.2026 (Johann): Fraesdaten fuer ALLE Teile der Registervariante "zwei" (Nockenscheiben) als 2D-Teile.
# Aufruf (in markus-3d/diskant/disk):  REG_Z_PK=25 SCHIEBER=1 REG_HEBEL=knick_c python3 ../fusion_POM_Fraesen/zwei_export.py <Tastenliste> <Ausgabeordner>
# Jedes Flachteil wird flach gelegt (groesste ebene Flaeche nach unten, Langseite X, auf den Nullpunkt) und als
# durchgehende Kontur extrudiert: Bohrungen senkrecht zur Platte, Innenkonturen, Aussenkontur. Bohrungen quer zur
# Platte (z. B. Schrauben von oben in die POM-Boecke, Fuehrungsstifte) und Senkungen werden von Hand gebohrt - sie
# stehen in der Liste unter "hand".
# Ergebnis:  <Ausgabe>/bleche_liste.json + STEP je Teil  -> Fusion POM_Fraesen, modus.txt = "zwei"
#            <Ausgabe>/schieber_liste.json (FR4 0,6)     -> wird im selben Lauf mit dem 1,5-mm-Fraeser angelegt
import os, sys, json, math
os.environ.setdefault("REG_HEBEL", "knick_c"); os.environ.setdefault("SCHIEBER", "1"); os.environ.setdefault("REG_Z_PK", "25")
sys.path.insert(0, ".")
import instrument as ins, cadquery as cq
import registermechanik as rm, registerschieber as rs
from shapely.geometry import Polygon, MultiPolygon
from shapely.ops import unary_union
from shapely.affinity import rotate as srot, translate as stra

tl, O = sys.argv[1], sys.argv[2]
os.makedirs(O, exist_ok=True)
I = ins.erzeuge(ins.lies(tl)); L = round(I["gehaeuse_x"], 2)
def box(x0, x1, y0, y1, z0, z1): return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))
out, sch = rm.teile(I, L, 5.5 - 1.0, 205.0, box)

# welche Teile, Material, Dicke-Vorgabe
TEILE = {   # Name-Anfang: (Material, Plattengruppe)
    "Register_Nocken_R": "Stahl", "Register_Nocken_M": "Stahl", "Register_Nocken_Distanz": "Stahl",
    "Register_Zwei_Welle_R_Arm": "Messing", "Register_Zwei_Welle_M_Arm": "Messing",
    "Register_Zwei_Leiste_R_Zugstange": "Messing", "Register_Zwei_Leiste_M_Zugstange": "Messing",
    "Register_Wellenstuetze_hinten_Deckel": "Messing", "Register_Wellenstuetze_vorne_Deckel": "Messing",
    "Register_Wellenstuetze_hinten": "POM", "Register_Wellenstuetze_vorne": "POM",
    "Register_Stangenlager_1": "POM", "Register_Fuehrungstraeger_A": "POM",
}
DREH = ("Welle", "Zapfen", "Stift", "Schraube", "Folgerlager", "Sicherungsscheibe", "Gelenkzapfen")   # Kaufteile/Drehteile

def ebenen(s):
    fl = [f for f in s.Faces() if f.geomType() == "PLANE"]
    return sorted(fl, key=lambda f: -f.Area())

def flachlegen(s):
    """groesste ebene Flaeche -> Normale auf -Z; Rueckgabe gedrehter Koerper"""
    f = ebenen(s)[0]; n = f.normalAt(f.Center())
    z = cq.Vector(0, 0, -1); ax = n.cross(z)
    if ax.Length > 1e-9:
        ang = math.degrees(math.acos(max(-1.0, min(1.0, n.dot(z)))))
        s = s.rotate(cq.Vector(0, 0, 0), ax.normalized(), ang)
    elif n.z > 0: s = s.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180)
    bb = s.BoundingBox(); return s.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))

def poly_aus(face):
    def ring(w): return [(p.x, p.y) for p in w.discretize(0.02)] if hasattr(w, "discretize") else [(v.X, v.Y) for v in w.Vertices()]
    def pts(w):
        e = cq.Wire.assembleEdges(w.Edges()) if False else w
        return [(v.x, v.y) for v in [e.positionAt(t / 200.0) for t in range(200)]]
    P = Polygon(pts(face.outerWire()), [pts(w) for w in face.innerWires()])
    return P.buffer(0)

def profil(s):
    """Material, das ueber die ganze Dicke durchgeht: Vereinigung der Schnitte bei 10/50/90 % der Dicke -> nur durchgehende Loecher"""
    t = s.BoundingBox().zlen; ps = []
    for q in (0.1, 0.5, 0.9):
        sec = s.intersect(cq.Face.makePlane(1000, 1000, cq.Vector(0, 0, t * q), cq.Vector(0, 0, 1)))
        fl = sec.Faces()
        ps.append(unary_union([poly_aus(f) for f in fl]))
    return unary_union(ps).buffer(0.001).buffer(-0.001), t

def kreis(h):
    P = Polygon(h); c = P.centroid; r = [math.hypot(x - c.x, y - c.y) for x, y in h.coords]; rm_ = sum(r) / len(r)
    return (c.x, c.y, rm_) if len(h.coords) > 12 and max(r) - min(r) < 0.02 * max(r) and abs(P.area / (math.pi * rm_ * rm_) - 1) < 0.02 else None

def solid(pg, t):
    res = None
    for p in (pg.geoms if isinstance(pg, MultiPolygon) else [pg]):
        w = cq.Workplane("XY").polyline(list(p.exterior.coords)[:-1]).close().extrude(t).val()
        for h in p.interiors:
            k = kreis(h)
            if k:
                r_ = 1.0 if 0.95 < k[2] < 1.1 else round(k[2] * 20) / 20.0      # D1,9..2,2 -> D2 (mit dem 2-mm-Fraeser gebohrt)
                w = w.cut(cq.Solid.makeCylinder(r_, t + 2, cq.Vector(k[0], k[1], -1)))
            else: w = w.cut(cq.Workplane("XY").polyline(list(h.coords)[:-1]).close().extrude(t + 2).translate((0, 0, -1)).val())
        res = w if res is None else res.fuse(w)
    return res

def lage(pg):
    best = None
    for a in range(0, 180):
        q = srot(pg, a, origin=(0, 0)); b = q.bounds; w, h = b[2] - b[0], b[3] - b[1]
        if h > w: continue
        if best is None or w * h < best[0]: best = (w * h, a)
    pg = srot(pg, best[1], origin=(0, 0)); b = pg.bounds
    return stra(pg, -b[0], -b[1])

liste, hand, uebersprungen = [], [], []
for n, s, f in out:
    if n not in TEILE:
        if n.startswith("Register") and not any(k in n for k in DREH): uebersprungen.append(n)
        continue
    mat = TEILE[n]
    s2 = flachlegen(s); pg, t = profil(s2)
    t = round(t, 2)
    if mat == "Messing": t = 1.0
    if mat == "Stahl": t = 2.0
    pg = lage(pg)
    vol_voll = s.Volume(); vol_2d = pg.area * t
    if vol_2d - vol_voll > 0.5: hand.append("%s: %.1f mm3 nicht 2D (Quer-/Sackbohrungen, Nuten, Senkungen von Hand)" % (n, vol_2d - vol_voll))
    so = solid(pg, t); fn = n + ".step"; cq.exporters.export(so, os.path.join(O, fn))
    ik = sum(1 for p in (pg.geoms if isinstance(pg, MultiPolygon) else [pg]) for h in p.interiors if not (kreis(h) and 2 * kreis(h)[2] < 2.1))
    eng = [min(Polygon(h).minimum_rotated_rectangle.exterior.length / 2 - max(0, 0), 99) for p in (pg.geoms if isinstance(pg, MultiPolygon) else [pg]) for h in p.interiors]
    def breite(h):
        r_ = Polygon(h).minimum_rotated_rectangle; c = list(r_.exterior.coords)
        return min(math.dist(c[0], c[1]), math.dist(c[1], c[2]))
    schmal = any(2.0 < breite(h) < 2.3 or breite(h) <= 2.0 and not kreis(h) for p in (pg.geoms if isinstance(pg, MultiPolygon) else [pg]) for h in p.interiors)
    liste.append(dict(name=n, step=fn, dicke=t, material=mat, x=round(pg.bounds[2], 2), y=round(pg.bounds[3], 2), innenkonturen=ik, nuten=[],
                      **({"wz_innen": "1.5s"} if schmal else {})))
    print("%-42s %-7s %5.2f mm  %6.1f x %5.1f  Innenkonturen %d" % (n, mat, t, pg.bounds[2], pg.bounds[3], ik))

# Schieber FR4 0,6 (zwei Streifen je Stock)
S = []
for n, pg in rs.flach_zwei(I):
    pg = lage(pg.simplify(0.002)); so = solid(pg, rs.T_SCH); fn = n + ".step"
    cq.exporters.export(so, os.path.join(O, fn))
    S.append(dict(name=n, step=fn, dicke=rs.T_SCH, material="FR4", x=round(pg.bounds[2], 2), y=round(pg.bounds[3], 2),
                  innenkonturen=len(pg.interiors) if pg.geom_type == "Polygon" else 1, nuten=[]))
    print("%-42s FR4     %5.2f mm  %6.1f x %5.1f  Fenster/Langloch %d" % (n, rs.T_SCH, pg.bounds[2], pg.bounds[3], S[-1]["innenkonturen"]))
json.dump(dict(teile=liste, hand=hand, nicht_gefraest=uebersprungen), open(os.path.join(O, "bleche_liste.json"), "w"), indent=1, ensure_ascii=False)
json.dump(dict(teile=S), open(os.path.join(O, "schieber_liste.json"), "w"), indent=1, ensure_ascii=False)
print("von Hand:", *hand, sep="\n  ")
print("nicht in der Liste (Register, keine Dreh-/Kaufteile):", uebersprungen)
