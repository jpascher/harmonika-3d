# Normale Klappen (Reihen 1-3) Register zwei: Fraes- (Holz 4 mm) und Laserdaten (Filz/Leder), 18.12.2026
# Kontur = Klappen-rand-aussen aus boden.dxf (Block *U3, 29,5 x 30,1), Nullpunkt Mitte Lochgruppe
import math, os, sys, ezdxf
import ezdxf.path as EP
from shapely.geometry import Polygon
from shapely.ops import unary_union
from shapely import affinity
from ezdxf.math import Matrix44
BODEN = sys.argv[2] if len(sys.argv)>2 else "boden.dxf"
OUT = sys.argv[1] if len(sys.argv)>1 else "."
ANZ = 40                     # 50 Klappen - 12 innere Reihe = 38, + 2 Reserve
SPALTEN = 8
WZ = 2.4; T_HOLZ = 4.0; UNTERLAGE = 1.0; ZUST = 2.0; F, FP = 800, 300; Z_SICHER = 3.0; RAND_ROH = 5.0
src = ezdxf.readfile(BODEN)
ent = [e for e in src.blocks['*U3'] if e.dxftype()=='LWPOLYLINE' and e.dxf.layer=='Klappen-rand-aussen'][0]
M0 = Matrix44.translate(0, -6.0, 0)          # Lochgruppe (0,0)/(+-6,12) -> Mitte (0,6) auf 0
def form(dreh, x, y):
    return M0 @ Matrix44.z_rotate(math.radians(dreh)) @ Matrix44.translate(x, y, 0)
def poly(dreh=0, x=0, y=0):
    p = EP.make_path(ent).transform(form(dreh, x, y))
    return Polygon([(v.x, v.y) for v in p.flattening(0.003)]).buffer(0)
def anordnung(abstand):
    P, Q = poly(0), poly(180)
    def suche(A, B, dx, dy):
        lo, hi = 0, 60
        for _ in range(40):
            m = (lo+hi)/2
            if A.distance(affinity.translate(B, dx*m, dy*m)) >= abstand: hi = m
            else: lo = m
        return hi
    px = suche(P, Q, 1, 0)
    reihe = [(i*px, 0, (i % 2)*180) for i in range(SPALTEN)]
    U = unary_union([poly(d, x, y) for x, y, d in reihe])
    py = suche(U, U, 0, 1)
    pos = [(x, y + j*py, d) for j in range(math.ceil(ANZ/SPALTEN)) for x, y, d in reihe]
    return pos[:ANZ]
def ursprung(pos):
    ps = [poly(d, x, y) for x, y, d in pos]
    x0 = min(p.bounds[0] for p in ps); y0 = min(p.bounds[1] for p in ps)
    x1 = max(p.bounds[2] for p in ps); y1 = max(p.bounds[3] for p in ps)
    return x0-RAND_ROH, y0-RAND_ROH, x1-x0+2*RAND_ROH, y1-y0+2*RAND_ROH
def dxf_lage(name, pos, layer, text, roh=True):
    ox, oy, W, H = ursprung(pos)
    d = ezdxf.new('R2010'); d.units = ezdxf.units.MM; m = d.modelspace()
    for l, c in ((layer, 1), ('Rohteil', 8), ('Text', 7)): d.layers.add(l, color=c)
    for x, y, dd in pos:
        e = m.add_lwpolyline(list(ent.get_points('xyseb')), format='xyseb', close=True, dxfattribs={'layer': layer})
        e.transform(form(dd, x-ox, y-oy))
    if roh: m.add_lwpolyline([(0, 0), (W, 0), (W, H), (0, H)], close=True, dxfattribs={'layer': 'Rohteil'})
    m.add_text(text, height=2.5, dxfattribs={'layer': 'Text'}).set_placement((0, -6))
    d.saveas(os.path.join(OUT, name)); return ox, oy, W, H
os.makedirs(OUT, exist_ok=True)
pos_f = anordnung(WZ+1.6)
ox, oy, W, H = ursprung(pos_f)
dxf_lage("Klappen_normal_Fraesen_Holz4.dxf", pos_f, "Kontur_aussen_Fraeser2,4",
    "Klappen Reihen 1-3 Register zwei, %d Stk (38 + 2 Reserve), Holz 4 mm, Rohteil %.1f x %.1f, Nullpunkt Rohteilecke links vorne, Z0 Oberkante" % (ANZ, W, H))
tiefen = []; z = 0.0; zend = -(T_HOLZ+UNTERLAGE)
while z > zend+1e-9: z = max(z-ZUST, zend); tiefen.append(z)
L = ["( Klappen Reihen 1-3 Register zwei - %d Stk, Holz 4 mm, 29,5 x 30,1 )" % ANZ,
     "( Rohteil %.1f x %.1f, Nullpunkt Rohteilecke links vorne, Z0 Oberkante Holz )" % (W, H),
     "( T0 : %.1f  Profil aussen gegenlaeufig, F%d / Eintauchen F%d, Zustellung %.1f, Endtiefe %.1f = %.1f + %.1f Unterlage, keine Haltestege )" % (WZ, F, FP, ZUST, zend, T_HOLZ, UNTERLAGE),
     "G21 G90 G64 G40", "G0 Z%.1f" % Z_SICHER, "T0 M6", "G17", "M3 S1000"]
folge = sorted(range(len(pos_f)), key=lambda i: -(pos_f[i][1]*1000+pos_f[i][0]))
for k, i in enumerate(folge):
    x, y, dd = pos_f[i]
    B = affinity.translate(poly(dd, x, y), -ox, -oy).buffer(WZ/2, 128).simplify(0.004)
    c = list(B.exterior.coords)
    if Polygon(c).exterior.is_ccw: c = c[::-1]           # Uhrzeigersinn = gegenlaeufig aussen
    L.append("( Klappe %d / %d )" % (k+1, len(pos_f)))
    L.append("G0 X%.4f Y%.4f" % c[0]); L.append("G0 Z%.1f" % (Z_SICHER-1))
    for zt in tiefen:
        L.append("G1 F%d Z%.4f" % (FP, zt)); L.append("G1 F%d X%.4f Y%.4f" % (F, c[1][0], c[1][1]))
        L += ["G1 X%.4f Y%.4f" % p for p in c[2:]]
    L.append("G0 Z%.1f" % Z_SICHER)
L += ["M5", "M30", ""]
open(os.path.join(OUT, "Klappen_normal_Holz4_T24.nc"), "w", newline="\r\n").write("\n".join(L))
pos_l = anordnung(1.5)
for mat in ("Filz", "Leder"):
    _, _, Wl, Hl = dxf_lage("Klappen_normal_Laser_%s.dxf" % mat, pos_l, "Laser_schneiden",
        "Klappen Reihen 1-3 Register zwei - %s, %d Stk, Kontur = Klappe (29,5 x 30,1)" % (mat, ANZ), roh=False)
print("Rohteil Fraesen %.1f x %.1f, Tiefen %s, Laserlage %.1f x %.1f" % (W, H, tiefen, Wl-2*RAND_ROH, Hl-2*RAND_ROH))
