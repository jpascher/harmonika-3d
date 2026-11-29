# Strasser-Griffstock (Johann 29.11.2026, 0-strasser-55/Diskant/griffstock/griffstock.dxf, gerade Variante x > -340):
# zwei Teile, Teil 1 (hinten, 17 mm, unten 21 mm, 84 hoch) mit der Stufe fuer Reihe G (Tastenliste Reihe 2),
# Teil 2 (vorne, 14 mm, 60 hoch) mit den Stufen fuer C (Reihe 3) und F (Reihe 4); Achsen auf Layer 2-BassgestaengeQuer.
# Zeichnung: y = 83,95 ist die Bodenseite, x waechst zur Knopfseite. Modell: u = 83,95 - y, Y = Y_FRONT + (x + 291,6).
# Rahmen fuer trad.py ("S-Rahmen"): Modell um die Neigung PHI der Rueckwand gedreht, so dass die Waende senkrecht stehen
# und die Stufen links liegen (wie trad_schnitt.dxf).
import math, ezdxf
Y_FRONT = 36.64                                         # Vorderkante unten wie beim traditionellen Marie-Griffstock
X_F0, Y_BODEN = -291.6, 83.95
def modell_z(p):                                        # Zeichnung -> (u, Y)
    return (Y_BODEN - p[1], Y_FRONT + (p[0] - X_F0))
P1_Z = [(-308.03, 0.0), (-326.99, 1.39), (-322.66, 83.95), (-305.64, 83.95), (-308.78, 23.95), (-304.78, 23.95)]
P2_Z = [(-308.78, 23.95), (-300.77, 23.95), (-298.93, 39.95), (-294.42, 39.95), (-291.6, 83.95), (-305.64, 83.95)]
def lade(pfad):
    """prueft die Zeichnung (Achsen) und gibt alles in Modellkoordinaten zurueck"""
    m = ezdxf.readfile(pfad).modelspace()
    ach = sorted([(float(c.dxf.center.x), float(c.dxf.center.y)) for c in m.query("CIRCLE") if c.dxf.center.x > -340.0])
    a1 = [a for a in ach if a[0] < -305.0][0]; a2 = [a for a in ach if a[0] > -305.0][0]
    # Neigung der Rueckwand (Teil 1 aussen): Winkel zur Bodennormalen
    phi = math.atan2(P1_Z[2][0] - P1_Z[1][0], P1_Z[2][1] - P1_Z[1][1])     # 4,33 / 82,56 -> 3,0 Grad (oben nach hinten)
    n = (math.sin(phi), math.cos(phi))                  # Knopfachse (u, Y), senkrecht zur Wand, nach vorne
    # Knoepfe: Scheibe mittig auf der 16er-Stufe C, G 16 hoeher, F 16 tiefer (Teilung 16 wie bei Marie)
    faces = {2: ((-304.78, 23.95), (-308.03, 0.0)), 3: ((-300.77, 23.95), (-298.93, 39.95)), 4: ((-294.42, 39.95), (-291.6, 83.95))}
    ys = {2: 15.95, 3: 31.95, 4: 47.95}
    knopf = {}
    for r, (a, b) in faces.items():
        t = (ys[r] - a[1]) / (b[1] - a[1]); pz = (a[0] + t * (b[0] - a[0]), ys[r])
        u, Y = modell_z(pz); knopf[r] = (u + 3.5 * n[0], Y + 3.5 * n[1])
    return {"P1": [modell_z(p) for p in P1_Z], "P2": [modell_z(p) for p in P2_Z], "A1": modell_z(a1), "A2": modell_z(a2),
            "phi": phi, "richt": n, "knopf": knopf}
def rahmen(phi):
    """(M, Minv): S-Rahmen (x, y) <-> Modell (u, Y)"""
    c, s = math.cos(phi), math.sin(phi)
    def M(p):
        x, y = p; return (-x * s + y * c, -x * c - y * s)
    def Minv(q):
        u, Y = q; return (-(Y * c + u * s), u * c - Y * s)
    return M, Minv
if __name__ == "__main__":
    d = lade("muster/strasser_griffstock.dxf")
    print({k: v for k, v in d.items() if k not in ("P1", "P2")}, math.degrees(d["phi"]))
    M, Mi = rahmen(d["phi"])
    for p in d["P1"]: print("P1", [round(v, 2) for v in Mi(p)])
    for p in d["P2"]: print("P2", [round(v, 2) for v in Mi(p)])
    print(M(Mi((10.0, 20.0))))
