# Registervariante "zwei" (17.12.2026, Johann): einseitige Betaetigung am grossen X (Ende mit den langen Platten)
# 2D-Entwurf mit Kinematikpruefung, noch ohne 3D.
#
# Problem: alle 8 Rastschlitze (R und M je Stock) liegen auf gleichem X. Eine einzige Kulisse mit 8 Nuten geht nicht:
# die Bolzen liegen in Y nur 15-20 mm auseinander, die Nuten wuerden sich bei brauchbarem Kulissenweg kreuzen.
# Zwei Leisten in einer Ebene gehen auch nicht: R und M bewegen sich gegeneinander um +-Hub, die Leisten muessten
# Langloecher von 2*Hub haben und waeren zu breit fuer das 380er Gehaeuse.
#
# Loesung: zwei Ebenen.
#   M-Leiste UEBER den Streifen (wie die bisherige Leiste, Z_LEI), 4 Passstifte nach unten in die M-Schlitze,
#     oben mit Lager 681 in der Kulisse -> die M-Stifte sind selbst die Kulissenfolger (4 Nuten, 35 mm auseinander).
#     M (untere Stockhaelfte) statt R, weil die Kulisse vorne sonst um den ganzen Weg ueber den Rahmen hinausreicht.
#   R-Leiste UNTER den Streifen, in einer Gasse der POM-Grundplatte (Z 2,8-4,0), 4 Stifte nach oben in die R-Schlitze
#     (enden unter der M-Leiste). Ein Arm in der Luecke zwischen Reihe 4 und Reihe 3 nach -X, dort EIN Antriebsstift
#     nach oben in die Kulisse (5. Nut), seitlich neben den M-Nuten -> keine Kreuzung.
#   Kulisse (Messing 1 mm) bewegt sich in Y, angetrieben wie bisher Seite A vom Winkelhebel an der Rueckwand.
# Rastfolge: L -> L+R -> L+R+M -> L+M (in jedem Schritt bewegt sich nur ein Schieber).
import math
from shapely.geometry import Point, LineString, box as sbox
from shapely.ops import unary_union
import registerschieber as rs

FOLGE2 = [(0, 0), (1, 0), (1, 1), (0, 1)]            # (R auf, M auf) je Rast
NAMEN2 = {(0, 0): "L", (1, 0): "L+R", (1, 1): "L+R+M", (0, 1): "L+M"}
RAND, RAMPE = 0.04, 0.08                             # wie registermechanik
NUT_B, R_LAGER, RAND_KUL = 3.1, 1.5, 1.45
STEG_MIN = 1.0                                       # Mindeststeg zwischen zwei Nuten
T_RAST = 26.0                                        # Kulissenweg Rast 1 -> Rast 4
UEBER = 1.5                                          # Ueberweg je Ende (Nutende)
DX_M = 13.6                                          # Antriebsstift der unteren (R-)Leiste: so weit -X vom Schlitz
B_LEI = 5.6
RAND_LAPPEN = 1.0                                    # Steg aussen am Lappen fuer den Antriebsstift (Stockende Reihe 3/4)


def _rampe(t):
    u = min(1.0, max(0.0, (t - RAND) / (1.0 - 2 * RAND))); v = 1.0 / (1.0 - RAMPE)
    if u < RAMPE: return v * u * u / (2 * RAMPE)
    if u > 1.0 - RAMPE: return 1.0 - v * (1.0 - u) ** 2 / (2 * RAMPE)
    return v * (u - RAMPE / 2)


def zustand(w):
    """Kulissenweg w (0 = Rast 1) -> (R-Anteil, M-Anteil) je 0..1 (1 = auf)."""
    ds = T_RAST / (len(FOLGE2) - 1)
    k = w / ds
    if k <= 0: i0, t = 0, 0.0
    elif k >= len(FOLGE2) - 1: i0, t = len(FOLGE2) - 2, 1.0
    else: i0 = int(k); t = k - i0
    (r0, m0), (r1, m1) = FOLGE2[i0], FOLGE2[i0 + 1]
    g = _rampe(t)
    return r0 + (r1 - r0) * g, m0 + (m1 - m0) * g


def geometrie(INSTR):
    G = rs.mass_zwei(INSTR); hub = G["hub"]; xs = rs.schlitz_zwei(INSTR)
    S = rs.stoecke(INSTR)
    yR = [s["yhi"] + 4.9 + rs.RAND_2 - rs.ST / 2 for s in S]        # Mitte des R-Schlitzes (von der Aussenkante)
    yM = [s["ylo"] - 4.9 - rs.RAND_2 + rs.ST / 2 for s in S]
    # Luecke zwischen Reihe 4 (unten in Y) und Reihe 3 fuer den M-Antriebsstift
    s3, s4 = sorted(S, key=lambda s: s["ylo"])[:2]
    y_gap = ((s4["yhi"] + 4.9 + rs.RAND_2) + (s3["ylo"] - 4.9 - rs.RAND_2)) / 2
    return dict(G=G, hub=hub, xs=xs, S=S, yR=yR, yM=yM, yMa=y_gap, xMa=xs - DX_M)


def kinematik(INSTR, n=600):
    """Bahnen der Folger in Kulissenkoordinaten (Kulisse bewegt sich +Y um w), Nuten, Pruefungen."""
    g = geometrie(INSTR); hub, xs = g["hub"], g["xs"]
    ws = [-UEBER + (T_RAST + 2 * UEBER) * i / n for i in range(n + 1)]
    folger = [("M", xs, y) for y in g["yM"]] + [("R", g["xMa"], g["yMa"])]
    bahnen, steil = [], 0.0
    for art, x0, y0 in folger:
        pts = []
        for w in ws:
            r, m = zustand(w)
            pts.append((x0 - hub * (r if art == "R" else m), y0 - w))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            steil = max(steil, math.degrees(math.atan2(abs(x2 - x1), abs(y2 - y1))))
        bahnen.append((art, x0, y0, LineString(pts)))
    nuten = [b.buffer(NUT_B / 2, quad_segs=8) for a, x0, y0, b in bahnen]
    steg = min(nuten[i].distance(nuten[j]) for i in range(len(nuten)) for j in range(i + 1, len(nuten)))
    xb = (min(n_.bounds[0] for n_ in nuten) - RAND_LAPPEN, max(n_.bounds[2] for n_ in nuten) + RAND_KUL)
    na = nuten[-1]                                   # Nut des Antriebsstifts -> Lappen
    lappen = (na.bounds[0] - RAND_LAPPEN, na.bounds[1] - RAND_LAPPEN - UEBER, na.bounds[3] + RAND_LAPPEN + T_RAST + UEBER)
    # Rasten pruefen: jeder Schieber genau in seiner Stellung
    rasten = []
    for k, (r_, m_) in enumerate(FOLGE2):
        r, m = zustand(k * T_RAST / 3)
        rasten.append((k + 1, NAMEN2[(r_, m_)], round(-hub * r, 3), round(-hub * m, 3)))
    # Kulisse vorne (groesstes Y ueber den ganzen Weg): Nutende + Steg, um den ganzen Weg verschoben
    y_vorn = max(n_.bounds[3] for n_ in nuten) + RAND_KUL + (T_RAST + UEBER)
    y_hinten = min(n_.bounds[1] for n_ in nuten) - RAND_KUL - UEBER
    return dict(g=g, bahnen=bahnen, nuten=nuten, steil=steil, steg=steg, xb=xb, rasten=rasten, lappen=lappen, y_vorn=y_vorn, y_hinten=y_hinten)


def pruefe(INSTR, x_innen, y_vorn=None):
    k = kinematik(INSTR); g = k["g"]; f = []
    if k["steg"] < STEG_MIN: f.append(f"Steg zwischen Nuten {k['steg']:.2f} < {STEG_MIN}")
    if k["steil"] > 55.0: f.append(f"Nut zu steil ({k['steil']:.1f} Grad)")
    if k["xb"][1] > x_innen: f.append(f"Kulisse bis X {k['xb'][1]:.2f} > Rahmen innen {x_innen:.2f}")
    if y_vorn is not None and k["y_vorn"] > y_vorn: f.append(f"Kulisse vorne bis Y {k['y_vorn']:.2f} > {y_vorn:.2f}")
    # Lappen neben den kuerzeren Stoecken (Reihe 3/4): Abstand zum Stockende, oben unter dem naechsten langen Stock bleiben
    G = g["G"]; S = g["S"]
    lx, ly0, ly1 = k["lappen"]
    for s in S:
        xe = s["tri"][-1][0] + G["stock_ende"]
        y0s, y1s = s["ylo"] - 4.9 - rs.RAND_2, s["yhi"] + 4.9 + rs.RAND_2
        if y1s > ly0 and y0s < ly1 and lx < xe + 1.0: f.append(f"Lappen X {lx:.2f} zu nah am Stockende Reihe {s['reihe']} ({xe:.2f})")
        if y1s > g["yMa"] - 20 and y0s < g["yMa"] + 20 and g["xMa"] - g["hub"] - R_LAGER < xe + 0.5:
            f.append(f"Antriebsstift zu nah am Stockende Reihe {s['reihe']}")
    # M-Leiste (oben) und R-Antriebsstift duerfen sich nicht treffen (Stift D1 + Lager 3 im Kulissenbereich, Leiste B_LEI)
    lei_x0 = g["xs"] - g["hub"] - B_LEI / 2
    m_x1 = g["xMa"] + 0.5                            # auf Hoehe der Leiste nur der Stift D1
    if m_x1 > lei_x0 - 0.5: f.append(f"R-Antriebsstift ({m_x1:.2f}) zu nah an der M-Leiste ({lei_x0:.2f})")
    return k, f
