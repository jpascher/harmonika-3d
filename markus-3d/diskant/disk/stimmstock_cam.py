# Stimmstock (aufgeklappte Fraesversion) -> Mach3-NC ohne Fusion, 18.12.2026
# 2,5D aus dem STEP: Schnitte in Z-Ebenen, Taschen ausraeumen, schraege Waende in 0,5-mm-Stufen, Aussenkontur zuletzt.
# Werte nach Johanns CamBam-Daten fuer Holz: F800 / Eintauchen F300, gegenlaeufig, 2,5-mm-Fraeser Zustellung 3,
# Durchschnitt 1 mm in die Unterlage, keine Haltestege, Sicherheitsebene Z3, Nullpunkt Rohteilecke links vorne, Z0 Oberkante.
import sys, os, math, json
import numpy as np
import cadquery as cq
from shapely.geometry import Polygon, MultiPolygon, box as sbox, LineString, Point
from shapely.ops import unary_union, nearest_points
WZ = 2.5; R = WZ / 2; STEP_RAU = 2.5; F_TASCHE = 1500; F_VORHER = 600; VORHER_T = 2.0; STEP_WAND = 0.5; ABST = 0.4 * WZ
F, FP = 800, 300; Z_SICHER = 3.0; DICKE = 10.0; UNTERLAGE = 1.0; RAND = 6.0; EPS = 0.02
def flaechen_zu_poly(faces):
    ps = []
    for f in faces:
        def ring(w):
            from OCP.BRepTools import BRepTools_WireExplorer
            ex = BRepTools_WireExplorer(w.wrapped, f.wrapped); pts = []
            while ex.More():
                e = cq.Edge(ex.Current()); fw = ex.Orientation() == 0
                if e.geomType() == "LINE": ts = [0.0]
                else: n = max(4, int(e.Length() / 0.1)); ts = list(np.linspace(0, 1, n, endpoint=False))
                ps = e.positions(ts if fw else [1 - t for t in ts])
                pts += [(p.x, p.y) for p in ps]; ex.Next()
            return pts
        try: ps.append(Polygon(ring(f.outerWire()), [ring(w) for w in f.innerWires()]).buffer(0))
        except Exception as ex: print("Flaeche uebersprungen", ex)
    return unary_union(ps) if ps else Polygon()
def schnitt(S, z):
    try:
        return flaechen_zu_poly(cq.Workplane().add(S).section(z).faces().vals())
    except Exception:
        return Polygon()
def polys(g):
    if g.is_empty: return []
    return [g] if isinstance(g, Polygon) else [p for p in g.geoms if isinstance(p, Polygon) and p.area > 1e-6]
def ringe(g):
    out = []
    for p in polys(g):
        out.append(list(p.exterior.coords))
        out += [list(i.coords) for i in p.interiors]
    return out
def richtung(r, cw):
    a = 0.5 * sum(r[i][0]*r[i+1][1] - r[i+1][0]*r[i][1] for i in range(len(r)-1))
    return r if (a < 0) == cw else r[::-1]
def seiten(step):
    """aufgeklappte Lage wie gezeichnet: Vorderseite Y > 0, Rueckseite Y < 0, Mittelsteg (Sohlenlinie) dazwischen"""
    out = {}
    for s in cq.importers.importStep(step).solids().vals():
        b = s.BoundingBox()
        out["Mittelsteg" if b.ylen < 2.0 else ("Vorderseite" if b.center.y > 0 else "Rueckseite")] = s
    return out
def lage(S, seite):
    """jede Seite fuer sich, aber in den Koordinaten der aufgeklappten Zeichnung (wie CamBam): Nullpunkt rechts
    (X0 wie in der Zeichnung, Teil in -X), Y0 in der Mitte = Sohlenlinie (Mitte Mittelsteg), Z0 Oberkante, Innenseite oben"""
    return S.translate(cq.Vector(0, 0, -S.BoundingBox().zmax))
def abstufungen(dxf, seite):
    """Abstufungs-Rechtecke aus der Fraes-DXF (laufen von der Sohlenlinie bis ueber den Aussenrand): [(Tiefe, Polygon)]"""
    import ezdxf
    out = []
    for e in ezdxf.readfile(dxf).modelspace().query("LWPOLYLINE"):
        if not e.dxf.layer.startswith("Abstufung_Tiefe_"): continue
        p = Polygon([(v[0], v[1]) for v in e.get_points("xy")]).buffer(0)
        if (p.centroid.y > 0) == (seite == "Vorderseite"): out.append((float(e.dxf.layer.split("_")[-1]), p))
    return out
def taschen_dxf(dxf, seite):
    """alle Taschen aus der Fraes-DXF (Johann 18.12.: Kanzellen laufen durch die Keilverlaengerung bis zur Sohlenlinie,
    Abstufungen bis ueber den Rand): [(Tiefe, Polygon)] der gewaehlten Seite"""
    import ezdxf
    out = []
    for e in ezdxf.readfile(dxf).modelspace().query("LWPOLYLINE"):
        if not e.dxf.layer.startswith(("Kanzelle_Tiefe_", "Abstufung_Tiefe_")): continue
        p = Polygon([(v[0], v[1]) for v in e.get_points("xy")]).buffer(0)
        if (p.centroid.y > 0) == (seite == "Vorderseite"): out.append((float(e.dxf.layer.split("_")[-1]), p))
    return out
def main(S, out_nc, titel, schutz=(), abst=(), dxf_taschen=None):
    """18.12. 19:16 (Johann): Aussenrand NICHT fraesen, Zustellung 2,5, Abstufungen (Oberkanten) bis zum Brettrand,
    Kammern nie zur Sohle hin offen (nie ueber den Umriss hinaus), innen keine Schraegen -> nur Taschen auf ihren Boeden"""
    bb = S.BoundingBox(); zt = bb.zmax
    sohle_unten = bb.center.y > 0                        # Vorderseite: Sohlenkante bei kleinem Y, Oberkante bei grossem Y
    boeden = sorted({round(f.Center().z - zt, 2) for f in S.Faces() if f.geomType() == "PLANE" and f.normalAt().z > 0.99 and f.Center().z < zt - 0.05}, reverse=True)
    boeden = [b for b in boeden if b > -DICKE + 0.05]
    raster = [round(-STEP_RAU * k, 2) for k in range(1, int(DICKE / STEP_RAU) + 1) if STEP_RAU * k < DICKE - 1e-6]
    rau = sorted(set(raster + boeden), reverse=True)
    M = {}; acc = Polygon()
    for z in rau:
        acc = unary_union([acc, schnitt(S, zt + z + EPS)]).buffer(0); M[z] = acc
    alle = unary_union([schnitt(S, zt - k * 0.25 - EPS) for k in range(0, int(DICKE / 0.25))] + [schnitt(S, zt - DICKE + EPS)]).buffer(0)
    O = unary_union([Polygon(p.exterior) for p in polys(alle) if p.area > 50]).buffer(0)     # Grundriss des Teils (Umriss)
    if dxf_taschen:                                      # Taschen aus der DXF statt aus dem STEP
        boeden = sorted({-d for d, p in dxf_taschen}, reverse=True)
        rau = sorted(set(raster + boeden), reverse=True)
    def taschen(z):
        if dxf_taschen:
            frei = unary_union([p for d, p in dxf_taschen if d >= -z - 0.01] or [Polygon()]).buffer(0)
            return [p for p in polys(frei) if not p.buffer(-R).is_empty]
        frei = O.difference(M[z])
        draussen = unary_union([p for d, p in abst if d >= -z - 0.01] or [Polygon()]).difference(O)   # Abstufung ueber den Rand hinaus
        frei = unary_union([frei, draussen]).buffer(0)
        return [p for p in polys(frei) if not p.buffer(-R).is_empty]
    L = ["( %s )" % titel,
         "( eigenes Brett - Innenseite oben - Koordinaten wie die aufgeklappte Zeichnung: Nullpunkt rechts - Y0 Mitte = Sohlenlinie - %s - Z0 Oberkante - Holz %g mm )" % ("Teil in +Y" if sohle_unten else "Teil in -Y", DICKE),
         "( T0 : %.1f  zuerst die Abstufungen - dann Kammer fuer Kammer - je Tasche Innenprofil %.1f tief F%d - Tasche von innen nach aussen 40 Prozent - Zustellung %.1f - F%d - Eintauchen F%d - Aussenrand nicht gefraest )" % (WZ, VORHER_T, F_VORHER, STEP_RAU, F_TASCHE, FP),
         "G21 G90 G64 G40", "G0 Z%.1f" % Z_SICHER, "T0 M6", "G17", "M3 S1000"]
    bahnen = []
    def fahre(ring, zc, f=None):
        f = f or F_TASCHE
        L.append("G0 Z%.1f" % Z_SICHER); L.append("G0 X%.4f Y%.4f" % ring[0])
        L.append("G1 F%d Z%.3f" % (FP, zc)); L.append("G1 F%d X%.4f Y%.4f" % (f, ring[1][0], ring[1][1]))
        L.extend("G1 X%.4f Y%.4f" % (x, y) for x, y in ring[2:]); bahnen.append((ring, zc))
    from shapely.geometry import Point as _P
    def ausraeumen(region, z):
        """Ringe von innen nach aussen (CamBam InsideOutsideOffsets, 40 %)"""
        out = []
        for tp in polys(region):
            if tp.buffer(-R).is_empty: continue
            rs = []; d = R
            while True:
                g = tp.buffer(-d, 32)
                if g.is_empty: break
                rs.append(g); d += ABST
            for g in reversed(rs):
                for r_ in ringe(g): out.append((richtung(r_, cw=False), z))
        return out
    kanz = [(d, p) for d, p in dxf_taschen if True] if dxf_taschen else []
    abst_ = [(d, p) for d, p in abst] if abst else []
    if dxf_taschen:
        abst_ = [(d, p) for d, p in dxf_taschen if p.bounds[3] - p.bounds[1] > 0 and any(abs(d - d2) < 1e-6 and p.equals(p2) for d2, p2 in abst)] or abst_
        kanz = [(d, p) for d, p in dxf_taschen if not any(p.equals(p2) for d2, p2 in abst_)]
    def A(z): return unary_union([p for d, p in abst_ if d >= -z - 0.01] or [Polygon()]).buffer(0)
    # --- 1. zuerst die Oberflaechen: alle Abstufungen auf ihre Tiefe ---
    if abst_:
        tiefen_a = sorted({-d for d, p in abst_}, reverse=True)
        ebenen_a = sorted(set([z for z in raster if z > tiefen_a[-1] + 1e-6] + tiefen_a), reverse=True)
        for k_, reg in enumerate(sorted(polys(A(ebenen_a[0])), key=lambda p: -p.centroid.x)):
            for r_ in ringe(reg.buffer(-R, 32)): fahre(richtung(r_, cw=False), -min(VORHER_T, -ebenen_a[0]), F_VORHER)
        for i, z in enumerate(ebenen_a):
            reg = A(z)
            if z not in raster and i + 1 < len(ebenen_a):
                reg = reg.difference(A(ebenen_a[i + 1]).buffer(-R, 16)).buffer(0)
            for r_, zz in ausraeumen(reg, z): fahre(r_, zz)
    # --- 2. dann die Kammern, Kammer fuer Kammer bis zum Boden (CamBam DepthFirst), von rechts nach links ---
    tiefen_k = sorted({-d for d, p in kanz}, reverse=True)
    ebenen_k = sorted(set(raster + tiefen_k), reverse=True)
    def Kz(z): return unary_union([p for d, p in kanz if d >= -z - 0.01] or [Polygon()]).buffer(0)
    for grp in sorted(polys(unary_union([p for d, p in kanz]).buffer(0)), key=lambda p: -p.centroid.x):
        # Oberkante dieser Kammer: tiefste Abstufung, die sie ganz ueberdeckt (sonst Brettoberkante)
        deck = max([d for d, p in abst_ if p.buffer(0.01).contains(grp)] or [0.0])
        z_v = -(deck + VORHER_T)
        for r_ in ringe(grp.buffer(-R, 32)): fahre(richtung(r_, cw=False), z_v, F_VORHER)
        for i, z in enumerate(ebenen_k):
            if z >= -deck - 1e-6: continue                 # schon von der Abstufung weg
            reg = Kz(z).intersection(grp)
            if z not in raster and i + 1 < len(ebenen_k):
                reg = reg.difference(Kz(ebenen_k[i + 1]).intersection(grp).buffer(-R, 16))
            reg = reg.difference(A(z)).buffer(0)           # was die Abstufung schon so tief geraeumt hat
            for r_, zz in ausraeumen(reg, z): fahre(r_, zz)
    L += ["G0 Z%.1f" % Z_SICHER, "M5", "M30", ""]
    open(out_nc, "w", newline="\r\n").write("\n".join(L))
    info = dict(zt=zt, boeden=boeden, rau=rau, n_bahnen=len(bahnen), zeilen=len(L), O=list(O.exterior.coords))
    json.dump(info, open(out_nc + ".json", "w"))
    print(os.path.basename(out_nc), {k: v for k, v in info.items() if k != "O"})
    return S, bahnen, info
if __name__ == "__main__":
    step, ordner = sys.argv[1], sys.argv[2]
    os.makedirs(ordner, exist_ok=True)
    name = os.path.basename(step).replace("_fraesen.step", "")
    T = seiten(step)
    for seite in ("Vorderseite", "Rueckseite"):
        S = lage(T[seite], seite); schutz = []
        main(S, os.path.join(ordner, "%s_%s_T25.nc" % (name, seite)), "%s %s, Holz %g mm, aufgeklappt" % (name, seite, DICKE), schutz,
             abstufungen(step[:-5] + ".dxf", seite) if os.path.exists(step[:-5] + ".dxf") else [],
             taschen_dxf(step[:-5] + ".dxf", seite) if os.path.exists(step[:-5] + ".dxf") else None)
