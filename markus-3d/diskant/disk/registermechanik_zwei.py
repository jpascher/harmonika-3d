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
#     17.12. nachmittags (Johann): Buegel starr mit den Schiebern -> je Buegel nur EIN Antriebsstift in der Kulisse,
#     die Kulisse hat nur 2 Nuten (M-Stift ueber der Luecke Reihe 3/2 auf dem Schlitz-X, R-Stift in der Luecke Reihe 4/3 13,6 mm weiter -X).
#     M (untere Stockhaelfte) statt R, weil die Kulisse vorne sonst um den ganzen Weg ueber den Rahmen hinausreicht.
#   R-Leiste UNTER den Streifen, in einer Gasse der POM-Grundplatte (Z 2,8-4,0), 4 Stifte nach oben in die R-Schlitze
#     (enden unter der M-Leiste). Ein Arm in der Luecke zwischen Reihe 4 und Reihe 3 nach -X, dort EIN Antriebsstift
#     nach oben in die Kulisse (5. Nut), seitlich neben den M-Nuten -> keine Kreuzung.
#   Kulisse (Messing 1 mm) bewegt sich in Y, angetrieben wie bisher Seite A vom Winkelhebel an der Rueckwand.
# Rastfolge: L -> L+R -> L+R+M -> L+M (in jedem Schritt bewegt sich nur ein Schieber).
import math
from shapely.geometry import Point, LineString, box as sbox
from shapely.affinity import rotate as srot, translate as shtrans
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
B_LEI = 4.6                                          # 17.12.: M-Leiste schmaler (Stockende Reihe 1/2 in Stellung auf)
RAND_INNEN = 1.0                                     # Steg der Kulisse links (Richtung Stockende)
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
    s_ = sorted(S, key=lambda s: s["ylo"])
    def luecke(a, b): return ((a["yhi"] + 4.9 + rs.RAND_2) + (b["ylo"] - 4.9 - rs.RAND_2)) / 2
    # R-Antrieb in der Luecke Reihe 4/3, M-Antrieb in der Luecke Reihe 3/2 (Nuten in Y getrennt, breiter Steg)
    return dict(G=G, hub=hub, xs=xs, S=S, yR=yR, yM=yM, yMa=luecke(s_[0], s_[1]), xMa=xs - DX_M, yMm=luecke(s_[1], s_[2]))


def kinematik(INSTR, n=600):
    """Bahnen der Folger in Kulissenkoordinaten (Kulisse bewegt sich +Y um w), Nuten, Pruefungen."""
    g = geometrie(INSTR); hub, xs = g["hub"], g["xs"]
    ws = [-UEBER + (T_RAST + 2 * UEBER) * i / n for i in range(n + 1)]
    folger = [("M", xs, g["yMm"]), ("R", g["xMa"], g["yMa"])]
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


# ===================================================================================================================
# 3D (17.12.2026): Teile der einseitigen Mechanik. Hebel, Welle, Kurbel und Koppelstange kommen wie bisher aus
# registermechanik (Variante knick_c), nur fuer Seite A; die Rastfolge hat 4 statt 6 Rasten.
# ===================================================================================================================
Z_LEI_R = (2.85, 3.95)                               # R-Leiste (Messing 1,1) in der Gasse der POM-Grundplatte, auf dem Boden
Z_HUELSE = (4.05, 4.6)                               # Huelse D3 auf dem M-Stift im Schieberschlitz (ueber der R-Leiste)
Z_STIFT_R = (Z_LEI_R[0], 4.55)                       # R-Stift D3 (unter der M-Leiste 4,65 zu Ende)
B_ARM_R = 5.0                                        # Arm der R-Leiste zum Antriebsstift
Y_ZUNGE = 14.0                                       # Kulisse nach hinten bis hier (Fuehrung auf der Verstaerkungsleiste)
LUFT = 0.2


def zwei_modus(rm):
    """Rastfolge und Rasten im Hebelmodul auf 4 Rasten umstellen, nur Seite A."""
    rm.FOLGE = list(FOLGE2)
    rm.DS = (rm.S1 - rm.S0) / (len(FOLGE2) - 1)
    rm.RASTEN = [math.degrees(math.asin(rm.S0 + k * rm.DS)) for k in range(len(FOLGE2))]
    rm.TH0 = rm.RASTEN[0]
    rm.SEITEN = ("A",)
    rm.ZWEI = True


def zustand_th(rm, th):
    k = (math.sin(math.radians(th)) - rm.S0) / rm.DS
    if k <= 0: i0, t = 0, 0.0
    elif k >= len(FOLGE2) - 1: i0, t = len(FOLGE2) - 2, 1.0
    else: i0 = int(k); t = k - i0
    (r0, m0), (r1, m1) = FOLGE2[i0], FOLGE2[i0 + 1]
    g = _rampe(t)
    return r0 + (r1 - r0) * g, m0 + (m1 - m0) * g


def versatz(rm, n_, th):
    """X-Verschiebung der Leisten gegenueber Rast 1 (None: Teil gehoert nicht zu einer Leiste)."""
    hub = rm.KIN["zwei"]["hub"]
    r, m = zustand_th(rm, th); r0, m0 = zustand_th(rm, rm.TH0)
    if n_.startswith("Register_Zwei_Leiste_M"): return -hub * (m - m0)
    if n_.startswith("Register_Zwei_Leiste_R"): return -hub * (r - r0)
    return None


def teile3d(rm, INSTR, L, RI, B, box):
    import cadquery as cq
    V = cq.Vector
    zwei_modus(rm)
    rm.SENKUNGEN.clear(); rm.VERST_LOECHER.clear(); rm.SPAET.clear(); rm.VERST_TASCHEN.clear(); rm.FLACH.clear()
    g = geometrie(INSTR); G = g["G"]; hub, xs = g["hub"], g["xs"]
    XM = L / 2.0
    out, schnitte = [], []

    def zyl(r, p, d, h): return cq.Solid.makeCylinder(r, h, V(*p), V(*d))
    def xy(poly, z0, z1):
        s_ = cq.Workplane("XY").polyline(list(poly.exterior.coords)[:-1]).close().extrude(z1 - z0).translate((0, 0, z0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane("XY").polyline(list(h_.coords)[:-1]).close().extrude(z1 - z0 + 2).translate((0, 0, z0 - 1)).val())
        return s_

    # ---- Kulissenstift und Winkelhebel: Arm 2 so lang, dass Rast 1 -> Rast 4 genau T_RAST Kulissenweg ergibt
    xk = xs - hub / 2.0
    rm.KIN.clear(); rm.KIN.update(XM=XM, G=G, L=L)
    lx = rm.LX
    for _ in range(4):
        rm.KIN["piv"] = {"A": xk - lx}
        dy = lx * (math.tan(math.radians(rm.phi(rm.RASTEN[-1], "A"))) - math.tan(math.radians(rm.phi(rm.RASTEN[0], "A"))))
        lx *= T_RAST / dy
    rm.LX = lx
    piv = xk - lx
    rm.KIN["piv"] = {"A": piv}
    th0 = rm.TH0
    yst = rm.yd(th0, 1)
    def w_th(th): return rm.yd(th, 1) - yst

    # ---- Nuten aus der Bewegung (Kulissenlage bei Rast 1 = Modelllage)
    n_ = 500
    ths = [rm.TH_MIN + (rm.TH_MAX - rm.TH_MIN) * i / n_ for i in range(n_ + 1)]
    folger = [("M", xs, g["yMm"]), ("R", g["xMa"], g["yMa"])]
    nuten, steil = [], 0.0
    for art, x0, y0 in folger:
        pts = []
        for th in ths:
            r, m = zustand_th(rm, th)
            pts.append((x0 - hub * (m if art == "M" else r), y0 - w_th(th)))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(y2 - y1) > 1e-9: steil = max(steil, math.degrees(math.atan(abs(x2 - x1) / abs(y2 - y1))))
        nuten.append(LineString(pts).buffer(NUT_B / 2, quad_segs=8))
    steg = min(nuten[i].distance(nuten[j]) for i in range(len(nuten)) for j in range(i + 1, len(nuten)))
    nm_ = nuten[:-1]; na = nuten[-1]
    kx0, kx1 = xs - hub - NUT_B / 2 - RAND_INNEN, xs + NUT_B / 2 + RAND_KUL
    ky1 = max(n.bounds[3] for n in nm_) + RAND_KUL
    ky0 = min(n.bounds[1] for n in nm_) - RAND_KUL
    zy0 = min(Y_ZUNGE, yst - rm.R_LAGER_S - 2.0)
    kul = unary_union([sbox(kx0, zy0, kx1, ky1),             # nach hinten verlaengert: Fuehrung auf der Verstaerkungsleiste
                       sbox(na.bounds[0] - RAND_LAPPEN, na.bounds[1] - RAND_LAPPEN, kx0 + 0.01, na.bounds[3] + RAND_LAPPEN)]).difference(unary_union(nuten))
    s_kul = xy(kul, *rm.Z_KUL).fuse(rm._stift_lager(cq, xk, yst, rm.Z_KUL[1] - 0.01, rm.Z_WH[1] + 0.6))
    rm.FLACH["Register_Kulisse_A"] = (kul.difference(Point(xk, yst).buffer(rm.R_ZAPFEN_S)), rm.Z_KUL[1] - rm.Z_KUL[0], "Messing")
    out.append(("Register_Kulisse_A", s_kul, "Messing"))
    w_min, w_max = min(w_th(t) for t in ths), max(w_th(t) for t in ths)
    rm.KIN["A"] = dict(ky0=zy0, ky1=ky1, kx=(kx0, kx1))
    rm.KIN["zwei"] = dict(hub=hub, xs=xs, w=(w_min, w_max), steil=steil, steg=steg)

    # ---- Winkelhebel A (wie registermechanik, Arm 2 nach +X zur Kulisse)
    P = (piv, rm.PY)
    phmax = max(abs(rm.phi(rm.TH_MIN, "A")), abs(rm.phi(rm.TH_MAX, "A")))
    rmin2, rmax2 = lx - rm.R_LAGER_S - 0.5, lx / math.cos(math.radians(phmax)) + rm.R_LAGER_S + 0.5
    B_ARM = rm.R_LAGER_S + 2.0
    rmax1 = rm.L1 + 1.6
    wh = unary_union([Point(*P).buffer(5.0), sbox(P[0] - B_ARM, P[1] - rmax1 - 2.5, P[0] + B_ARM, P[1]),
                      sbox(P[0], P[1] - B_ARM, P[0] + rmax2 + 1.2, P[1] + B_ARM)])
    wh = wh.difference(Point(*P).buffer(2.0)).difference(Point(P[0], P[1] - rm.L1).buffer(1.5))
    wh = wh.difference(sbox(P[0] + rmin2, P[1] - rm.R_LAGER_S - 0.05, P[0] + rmax2, P[1] + rm.R_LAGER_S + 0.05))
    rm.FLACH["Register_Winkelhebel_A"] = (wh.union(Point(P[0], P[1] - rm.L1).buffer(1.5)).difference(Point(P[0], P[1] - rm.L1).buffer(1.25)), rm.Z_WH[1] - rm.Z_WH[0], "Messing")
    wh = srot(wh, rm.phi(th0, "A"), origin=P)
    s_wh = xy(wh, *rm.Z_WH).fuse(rm._kugelbolzen(cq, V(*rm._kug_w("A", rm.phi(th0, "A"))), V(0, 0, 1), rm.Z_WH[1] - rm.Z_WH[0]))
    hue = zyl(2.5, (P[0], P[1], rm.Z_WH[0] - 0.9), (0, 0, 1), 0.91).fuse(zyl(2.0, (P[0], P[1], rm.Z_WH[0]), (0, 0, 1), rm.Z_WH[1] - rm.Z_WH[0])) \
        .fuse(zyl(2.5, (P[0], P[1], rm.Z_WH[1] - 0.01), (0, 0, 1), 0.41)).cut(zyl(rm.D_STIFT / 2 + 0.05, (P[0], P[1], rm.Z_WH[0] - 2), (0, 0, 1), 5))
    out.append(("Register_Winkelhebel_A", s_wh.fuse(hue), "Messing"))
    z_sr = rm.Z_WH[1] + 0.5
    ach = zyl(rm.D_STIFT / 2, (P[0], P[1], 2.0), (0, 0, 1), z_sr + 0.9 - 2.0).cut(
        zyl(rm.D_STIFT / 2 + 0.1, (P[0], P[1], z_sr), (0, 0, 1), 0.6).cut(zyl(1.15, (P[0], P[1], z_sr - 1), (0, 0, 1), 3)))
    out.append(("Register_Winkelhebel_A_Achse", ach, "Stahl"))
    out.append(("Register_Winkelhebel_A_Sicherungsring", zyl(3.2, (P[0], P[1], z_sr), (0, 0, 1), 0.6).cut(zyl(1.16, (P[0], P[1], z_sr - 1), (0, 0, 1), 3)), "Stahl"))
    lb = zyl(4.0, (P[0], P[1], rm.Z_VERST), (0, 0, 1), rm.Z_WH[0] - 0.9 - rm.Z_VERST).cut(zyl(rm.D_STIFT / 2 + 0.05, (P[0], P[1], rm.Z_VERST - 1), (0, 0, 1), 5))
    out.append(("Register_Winkelhebel_A_Anlaufscheibe", lb, "POM"))
    rm.VERST_LOECHER.append(zyl(rm.D_STIFT / 2, (P[0], P[1], 3.9), (0, 0, 1), rm.Z_VERST - 3.9 + 0.5))
    schnitte.append(("Diskantboden", zyl(rm.D_STIFT / 2, (P[0], P[1], 2.0), (0, 0, 1), 4.0 - 2.0 + 0.1)))

    # ---- M-Leiste (oben, Alu 2) starr mit den M-Schiebern: 4 Passstifte D1 mit Huelse D3 im M-Schlitz, ein Antriebsstift mit Lager 681 in der Kulisse
    ly = (min(g["yM"]) - 4.5, max(g["yM"]) + 4.5)
    lei_m = sbox(xs - B_LEI / 2, ly[0], xs + B_LEI / 2, ly[1]).difference(unary_union([Point(xs, y).buffer(rm.D_PASS / 2) for y in g["yM"] + [g["yMm"]]]))
    rm.FLACH["Register_Zwei_Leiste_M"] = (lei_m, rm.Z_LEI[1] - rm.Z_LEI[0], "Alu")
    out.append(("Register_Zwei_Leiste_M", xy(lei_m, *rm.Z_LEI), "Alu"))
    for i, y in enumerate(g["yM"]):
        out.append((f"Register_Zwei_Leiste_M_Stift_{i+1}", zyl(rm.D_PASS / 2, (xs, y, Z_HUELSE[0]), (0, 0, 1), rm.Z_LEI[1] - Z_HUELSE[0]), "Stahl"))
        out.append((f"Register_Zwei_Leiste_M_Huelse_{i+1}", zyl(1.5, (xs, y, Z_HUELSE[0]), (0, 0, 1), Z_HUELSE[1] - Z_HUELSE[0]).cut(zyl(rm.D_PASS / 2 + 0.01, (xs, y, 0), (0, 0, 1), 9)), "Messing"))
    ym_ = g["yMm"]                                       # Antriebsstift der M-Leiste (ueber der Luecke Reihe 3/2)
    out.append(("Register_Zwei_Leiste_M_Antrieb", zyl(rm.D_PASS / 2, (xs, ym_, rm.Z_LEI[0]), (0, 0, 1), rm.Z_KUL[1] + 0.1 - rm.Z_LEI[0]), "Stahl"))
    out.append(("Register_Zwei_Leiste_M_Antrieb_Lager", zyl(rm.R_LAGER, (xs, ym_, rm.Z_KUL[0]), (0, 0, 1), 1.0).cut(zyl(rm.R_ZAPFEN + 0.01, (xs, ym_, 0), (0, 0, 1), 9)), "Stahl"))

    # ---- R-Leiste (unten, Messing 1,1) mit 4 Stiften D3 in den R-Schlitzen und Arm zum Antriebsstift (Lager 681 in der Kulisse)
    lyr = (min(g["yR"]) - 4.0, max(g["yR"]) + 4.0)
    xa = g["xMa"]; ya = g["yMa"]
    lei_r = unary_union([sbox(xs - B_LEI / 2, lyr[0], xs + B_LEI / 2, lyr[1]), sbox(xa - B_ARM_R / 2, ya - B_ARM_R / 2, xs, ya + B_ARM_R / 2),
                         Point(xa, ya).buffer(B_ARM_R / 2)])
    lei_r_f = lei_r.difference(unary_union([Point(xs, y).buffer(1.5) for y in g["yR"]] + [Point(xa, ya).buffer(rm.D_PASS / 2)]))
    rm.FLACH["Register_Zwei_Leiste_R"] = (lei_r_f, Z_LEI_R[1] - Z_LEI_R[0], "Messing")
    out.append(("Register_Zwei_Leiste_R", xy(lei_r_f, *Z_LEI_R), "Messing"))
    for i, y in enumerate(g["yR"]):
        out.append((f"Register_Zwei_Leiste_R_Stift_{i+1}", zyl(1.5, (xs, y, Z_STIFT_R[0]), (0, 0, 1), Z_STIFT_R[1] - Z_STIFT_R[0]), "Stahl"))
    out.append(("Register_Zwei_Leiste_R_Antrieb", zyl(rm.D_PASS / 2, (xa, ya, Z_LEI_R[0]), (0, 0, 1), rm.Z_KUL[1] + 0.1 - Z_LEI_R[0]), "Stahl"))
    out.append(("Register_Zwei_Leiste_R_Antrieb_Lager", zyl(rm.R_LAGER, (xa, ya, rm.Z_KUL[0]), (0, 0, 1), 1.0).cut(zyl(rm.R_ZAPFEN + 0.01, (xa, ya, 0), (0, 0, 1), 9)), "Stahl"))

    # ---- POM-Grundplatte (Z 2,8-4,0, eben mit dem Boden): Gasse fuer die R-Leiste ueber den ganzen Weg
    gasse = unary_union([shtrans(lei_r, -hub * k / 10.0, 0) for k in range(11)]).buffer(LUFT)
    yv = B - RI
    s_alle = rs.umrisse_zwei(INSTR)
    y_lo = min(min(Ph.bounds[1], Pl.bounds[1]) for s, Ph, Pl, x_ in s_alle)
    y_hi = max(max(Ph.bounds[3], Pl.bounds[3]) for s, Ph, Pl, x_ in s_alle)
    xe_kurz = min(s["tri"][-1][0] + G["stock_ende"] for s in g["S"])
    pl = sbox(xe_kurz + 0.5, max(y_lo - 3.0, rm.Y_VERST if hasattr(rm, "Y_VERST") else 47.3), L - RI, min(y_hi + 6.0, yv - 0.5))
    pl = pl.difference(gasse)
    pl = max(getattr(pl, "geoms", [pl]), key=lambda q: q.area) if pl.geom_type != "Polygon" else pl
    tr = xy(pl, rm.Z_TR0, rm.Z_TR1)
    # 4 Holzschrauben 2,0 auf freier Platte (nicht unter den Streifen, nicht in der Gasse)
    lasch = unary_union([shtrans(P_, -hub * k / 4.0, 0) for s, Ph, Pl, x_ in s_alle for P_ in (Ph, Pl) for k in range(5)])
    frei_ = pl.buffer(-(rm.DK_HOLZ / 2 + 0.6)).difference(lasch.buffer(rm.DK_HOLZ / 2 + 0.3))
    pkt = []
    for q in sorted(getattr(frei_, "geoms", [frei_]), key=lambda q: -q.area):
        if q.is_empty: continue
        c = q.representative_point(); pkt.append((c.x, c.y))
        if len(pkt) == 4: break
    for j, (x_, y_) in enumerate(pkt):
        sch = (cq.Solid.makeCylinder(rm.D_HOLZ / 2, rm.Z_TR1 - rm.Z_HOLZ_SPITZE, V(x_, y_, rm.Z_HOLZ_SPITZE))
               .fuse(cq.Solid.makeCone(rm.D_HOLZ / 2, rm.DK_HOLZ / 2, (rm.DK_HOLZ - rm.D_HOLZ) / 2, V(x_, y_, rm.Z_TR1 - (rm.DK_HOLZ - rm.D_HOLZ) / 2))))
        tr = tr.cut(zyl(rm.D_HOLZ_LOCH / 2, (x_, y_, rm.Z_TR0 - 1), (0, 0, 1), 10))
        keg = cq.Solid.makeCone(rm.D_HOLZ_LOCH / 2, rm.DK_HOLZ / 2 + 0.1, (rm.DK_HOLZ + 0.2 - rm.D_HOLZ_LOCH) / 2, V(x_, y_, rm.Z_TR1 - (rm.DK_HOLZ + 0.2 - rm.D_HOLZ_LOCH) / 2 + 0.001))
        tr = tr.cut(keg); rm.SENKUNGEN.setdefault("A", []).append(keg)
        schnitte.append(("Diskantboden", cq.Solid.makeCylinder(0.6, rm.Z_TR0 - rm.Z_HOLZ_SPITZE + 0.5, V(x_, y_, rm.Z_HOLZ_SPITZE))))
        out.append((f"Register_Holzschraube_Traeger_A_{j+1}", sch, "Stahl"))
    out.append(("Register_Fuehrungstraeger_A", tr, "POM"))
    schnitte.append(("Diskantboden", xy(pl.buffer(0.1), rm.Z_TR0, 4.01)))
    schnitte.append(("Diskantboden", xy(gasse, Z_LEI_R[0] - 0.05, 4.01)))

    # ---- Kulissenfuehrung: aussen Messingwinkel am Rahmen ueber die ganze Laenge (Lippe ueber dem Kulissenrand),
    # hinten eine POM-Schiene mit Lippe am linken Rand auf der Verstaerkungsleiste (dort keine Stoecke) -> Fuehrung in X
    zl = (rm.Z_KUL[1] + 0.1, rm.Z_KUL[1] + 1.0)
    wa = (kx1 + LUFT, L - RI)
    yw1 = min(ky1 + w_max + 1.0, yv - 0.5)
    win = box(*wa, RI + 0.5, yw1, rm.Z_VERST, zl[1]).fuse(box(kx1 - 0.8, wa[1], RI + 0.5, yw1, *zl))
    out.append(("Register_Kulissenfuehrung_aussen", win, "Messing"))
    yz = (RI + 0.5, 47.3)
    sch_ = box(kx0 - 3.0, kx0 - LUFT, *yz, rm.Z_VERST, zl[1]).fuse(box(kx0 - 3.0, kx0 + 0.8, *yz, *zl))
    out.append(("Register_Kulissenfuehrung_hinten", sch_, "POM"))
    if zy0 + w_max > yz[1] - 5.0: print(f"   ACHTUNG Kulisse: hinten nur {yz[1] - zy0 - w_max:.1f} mm in der Fuehrung")

    rm.KIN.update(XM=XM, piv={"A": piv}, G=G, L=L)
    print(f"   Registermechanik zwei: Hebel mit {len(FOLGE2)} Rasten " + " / ".join(f"{t:+.1f}" for t in rm.RASTEN) + " Grad ("
          + ", ".join(NAMEN2[f] for f in FOLGE2) + f"); Winkelhebel A Drehpunkt X {piv:.1f}, Arm {rm.L1:g}/{lx:.2f}, Kulissenweg Rast 1-4 {T_RAST:g} mm "
          f"(gesamt {w_max - w_min:.1f}); Kulisse X {kx0:.1f}..{kx1:.1f}, Lappen ab X {na.bounds[0] - RAND_LAPPEN:.1f}, Y {zy0:.1f}..{ky1:.1f} bei Rast 1; "
          f"Nut max {steil:.0f} Grad, Steg min {steg:.1f} mm; M- und R-Leiste starr mit den Schiebern, je ein Antriebsstift (2 Nuten), R-Leiste unten mit Antriebsstift X {xa:.1f} Y {ya:.1f}")
    return out, schnitte
