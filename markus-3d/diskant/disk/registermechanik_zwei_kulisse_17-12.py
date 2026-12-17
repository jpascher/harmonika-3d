# VORGEMERKT 17.12.2026 abends (Johann): Stand mit Registerwellen, Kulisse (2 Nuten) an der Rueckwand, Winkelhebel + Koppelstange.
# Eingefroren als Referenz (Commit a0ebb1c); aktiv ist registermechanik_zwei.py.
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
GS_L = 10.0                                          # 17.12. abends: Gleitstueck der Buegel in X (lang -> kein Verkanten)
B_SCHLITZ_F = 0.9                                    # 17.12. abends: Fuehrungsschlitz am Aussenrand der Kulisse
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
Z_HUELSE = (4.05, 4.6)
D_WELLE_2 = 2.4                                      # 17.12. abends (Johann): zwei Registerwellen D2,4 dicht nebeneinander,
A_WELLE_2 = 2.9                                      # in einer Nut der POM-Stuetze, Achsabstand
H_WELLE_2 = 20.0                                     # Achse ueber der Schiebermitte (Z 4,3)
D_ZAPFEN_2 = 1.5                                     # Zapfen (eingepresst) greifen von oben in die Rastschlitze
X_WH_A = 250.0                                       # 17.12. abends (Variante A): Winkelhebel-Drehpunkt nahe am Daumenhebel
T_RAST_A = 15.0                                      # Kulissenweg Rast 1 -> Rast 4 (Platz auf der Verstaerkungsleiste)
Z_STANGE = 8.95                                      # Zugstangen D2 ueber der Kulisse
Z_VB = (Z_STANGE + 1.0, Z_STANGE + 2.0)              # Verbinder am Stangenende
Y_VERB_M = 51.2                                      # Verbinderstift im M-Buegel (hinter dem Schlitz von Reihe 4)                               # Huelse D3 auf dem M-Stift im Schieberschlitz (ueber der R-Leiste)
Z_STIFT_R = (Z_LEI_R[0], 4.55)                       # R-Stift D3 (unter der M-Leiste 4,65 zu Ende)
B_ARM_R = 5.0                                        # Arm der R-Leiste zum Antriebsstift
Y_ZUNGE = 14.0                                       # Kulisse nach hinten bis hier (Fuehrung auf der Verstaerkungsleiste)
LUFT = 0.2
Z_TR0_2 = 1.5                                        # 17.12. abends (Johann): POM-Platte tiefer in den Boden (2,5 mm tief, 1,5 mm Holz bleibt)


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


def wellen(xs, hub):
    """Registerwellen: Achsen symmetrisch um die Mitte des Schieberwegs, Kontakt des Zapfens auf Schieberhoehe Z 4,3.
    phi = Zapfenwinkel aus der Senkrechten (+ = Spitze nach +X); Stellung zu (Schlitz bei xs) phi0, auf phi1.
    Arm haengt in der Mitte des Weges senkrecht bis zur Zugstange; dx(s) = Weg der Zugstange beim Anteil s (0 zu, 1 auf)."""
    zk = 4.3; zw = zk + H_WELLE_2; xm = xs - hub / 2
    W = {"z": zw}
    for art, sg in (("R", -1), ("M", 1)):
        xa = xm + sg * A_WELLE_2 / 2
        def phi(x, xa=xa): return math.atan((x - xa) / H_WELLE_2)
        p0, p1 = phi(xs), phi(xs - hub)
        lz = H_WELLE_2 / math.cos(max(abs(p0), abs(p1))) + 1.5      # Zapfen bis 1,5 mm unter die Schieberoberkante (schraeg)
        la = zw - Z_STANGE
        c = -(p0 + p1) / 2                                          # Arm in der Wegmitte senkrecht
        def dx(s_, xa=xa, p0=p0, c=c, la=la, phi=phi):
            f = phi(xs - hub * s_)
            return la * (math.sin(f + c) - math.sin(p0 + c))
        W[art] = dict(xa=xa, phi0=p0, phi1=p1, lz=lz, la=la, psi0=p0 + c, dx=dx, hub_st=-dx(1.0), dphi=math.degrees(abs(p1 - p0)))
    return W


def lage(rm, n_, s_, th):
    """Bewegte Teile der Variante zwei: Wellen drehen, Zugstangen/Mitnehmer/Gabeln verschieben (None: kein Teil davon)."""
    import cadquery as cq
    W = rm.KIN.get("wellen")
    if not W: return None
    r, m = zustand_th(rm, th); r0, m0 = zustand_th(rm, rm.TH0)
    for art, st, st0 in (("R", r, r0), ("M", m, m0)):
        if n_.startswith(f"Register_Zwei_Welle_{art}"):
            xs = rm.KIN["zwei"]["xs"]; hub = rm.KIN["zwei"]["hub"]
            f = math.atan((xs - hub * st - W[art]["xa"]) / H_WELLE_2); f0 = math.atan((xs - hub * st0 - W[art]["xa"]) / H_WELLE_2)
            a_ = W[art]["xa"]; z_ = W["z"]
            return s_.rotate(cq.Vector(a_, 0, z_), cq.Vector(a_, 1, z_), -math.degrees(f - f0))
        if n_.startswith(f"Register_Zwei_Leiste_{art}"):
            return s_.translate(cq.Vector(W[art]["dx"](st) - W[art]["dx"](st0), 0, 0))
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

    # ---- 17.12. abends (Johann, Variante A): Kulisse nahe am Daumenhebel auf der Verstaerkungsleiste (Y 4,5-47, frei),
    # bewegt sich in Y; zwei Folger auf zwei Zugstangen in X laufen an der Rueckwand zum Ende und treiben die Buegel.
    piv = X_WH_A
    rm.KIN.clear(); rm.KIN.update(XM=XM, G=G, L=L, piv={"A": piv})
    lx = rm.LX
    for _ in range(4):
        dy = lx * (math.tan(math.radians(rm.phi(rm.RASTEN[-1], "A"))) - math.tan(math.radians(rm.phi(rm.RASTEN[0], "A"))))
        lx *= T_RAST_A / dy
    rm.LX = lx
    xk = piv + lx
    th0 = rm.TH0
    yst = rm.yd(th0, 1)
    def w_th(th): return rm.yd(th, 1) - yst
    n_ = 500
    ths = [rm.TH_MIN + (rm.TH_MAX - rm.TH_MIN) * i / n_ for i in range(n_ + 1)]
    w_all = [w_th(t) for t in ths]; w_min, w_max = min(w_all), max(w_all)
    yf = RI + 0.5 + NUT_B / 2 + RAND_KUL + (w_max - w_min)           # Folger-Y: Kulisse hinten gerade vor der Rueckwand
    xRf = xk + 14.0; xMf = xRf + 15.5                                 # Folger R und M (Stellung zu)
    folger = [("R", xRf, yf), ("M", xMf, yf)]
    W = wellen(xs, hub)
    rm.KIN["wellen"] = W
    nuten, steil = [], 0.0
    for art, x0, y0 in folger:
        pts = []
        for th in ths:
            r, m = zustand_th(rm, th)
            pts.append((x0 + W[art]["dx"](m if art == "M" else r), y0 - w_th(th)))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            if abs(y2 - y1) > 1e-9: steil = max(steil, math.degrees(math.atan(abs(x2 - x1) / abs(y2 - y1))))
        nuten.append(LineString(pts).buffer(NUT_B / 2, quad_segs=8))
    steg = nuten[0].distance(nuten[1])
    kx0, kx1 = xk - rm.R_LAGER_S - 1.0, xMf + NUT_B / 2 + RAND_KUL
    ky0 = min(min(n.bounds[1] for n in nuten), yst - rm.R_LAGER_S) - RAND_KUL
    ky1 = max(max(n.bounds[3] for n in nuten), yst + rm.R_LAGER_S) + 0.8          # vorne schmaler Steg (Sohle Reihe 4)
    kul = sbox(kx0, ky0, kx1, ky1).difference(unary_union(nuten))
    s_kul = xy(kul, *rm.Z_KUL).fuse(rm._stift_lager(cq, xk, yst, rm.Z_KUL[1] - 0.01, rm.Z_WH[1] + 0.6))
    rm.FLACH["Register_Kulisse_A"] = (kul.difference(Point(xk, yst).buffer(rm.R_ZAPFEN_S)), rm.Z_KUL[1] - rm.Z_KUL[0], "Messing")
    out.append(("Register_Kulisse_A", s_kul, "Messing"))
    if ky0 + w_min < RI + 0.5 or ky1 + w_max > 47.0: print(f"   ACHTUNG Kulisse: Y {ky0 + w_min:.1f}..{ky1 + w_max:.1f} ausserhalb der Verstaerkungsleiste")
    rm.KIN["A"] = dict(ky0=ky0, ky1=ky1, kx=(kx0, kx1))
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

    # ---- 17.12. abends (Johann): statt der Buegel zwei Registerwellen D2,4 in Y, dicht nebeneinander ueber der Mitte des
    # Schieberwegs, vorne und hinten in einer Nut einer POM-Stuetze gelagert; je Schieber ein Zapfen D1,5 von oben in den
    # Rastschlitz (unten in einem Langloch der POM-Platte); hinten je ein Arm zur Zugstange.
    yv = B - RI
    s_alle = rs.umrisse_zwei(INSTR)
    zw = W["z"]
    y_w0, y_w1 = min(yf - 3.2, yf + 3.2) - 2.5, yv - 3.0               # Wellen von den Armen hinten bis vor die vordere Stuetze
    lang = []
    for art, ys_l in (("R", g["yR"]), ("M", g["yM"])):
        w_ = W[art]; xa_ = w_["xa"]
        nmW = f"Register_Zwei_Welle_{art}"
        welle_ = zyl(D_WELLE_2 / 2, (xa_, y_w0, zw), (0, 1, 0), y_w1 - y_w0)
        for i, y_ in enumerate(ys_l):
            f0 = w_["phi0"]; L_ = w_["lz"]
            d_ = (math.sin(f0), 0.0, -math.cos(f0))
            out.append((f"{nmW}_Zapfen_{i+1}", zyl(D_ZAPFEN_2 / 2, (xa_, y_, zw), d_, L_), "Stahl"))
            welle_ = welle_.cut(zyl(D_ZAPFEN_2 / 2, (xa_, y_, zw), d_, L_))
            # Langloch fuer die Zapfenspitze in der POM-Platte (Spitze ueber den ganzen Weg)
            xt = [xa_ + L_ * math.sin(f) for f in (w_["phi0"], w_["phi1"])]
            lang.append(sbox(min(xt) - 1.3, y_ - 1.3, max(xt) + 1.3, y_ + 1.3))
        out.append((nmW, welle_, "Stahl"))
        # Arm hinten (Messing 1, auf die Welle geloetet), unten Langloch fuer den Stift der Zugstange
        ya_ = yf - 3.2 if art == "R" else yf + 3.2
        a0 = w_["psi0"]; la = w_["la"]
        pa = (xa_ + la * math.sin(a0), zw - la * math.cos(a0))
        arm = LineString([(xa_, zw), pa]).buffer(1.6, cap_style=1)
        xo_ = W["M" if art == "R" else "R"]["xa"]
        arm = arm.difference(Point(xo_, zw).buffer(D_WELLE_2 / 2 + 0.25))           # frei von der anderen Welle
        arm = max(getattr(arm, "geoms", [arm]), key=lambda q: q.area)
        arm_s = cq.Workplane("XZ").polyline(list(arm.exterior.coords)[:-1]).close().extrude(-1.0).translate((0, ya_ + 1.2, 0)).val()
        arm_s = arm_s.cut(zyl(D_WELLE_2 / 2, (xa_, ya_ - 1, zw), (0, 1, 0), 4))
        ux, uz = (pa[0] - xa_) / la, (pa[1] - zw) / la                       # Langloch in Armrichtung (Hoehenversatz des Stifts)
        sl_ = LineString([(pa[0] - ux * 1.2, pa[1] - uz * 1.2), (pa[0] + ux * 0.6, pa[1] + uz * 0.6)]).buffer(0.6)
        arm_s = arm_s.cut(cq.Workplane("XZ").polyline(list(sl_.exterior.coords)[:-1]).close().extrude(-3.0).translate((0, ya_, 0)).val())
        out.append((f"{nmW}_Arm", arm_s, "Messing"))
        W[art]["pa"] = pa; W[art]["ya"] = ya_
    # POM-Stuetzen vorne und hinten: Block mit zwei Nuten (oben offen), Deckel Messing 1 mit 2 Schrauben M1,4
    xw0, xw1 = min(W[a]["xa"] for a in "RM") - D_WELLE_2 / 2 - 2.5, max(W[a]["xa"] for a in "RM") + D_WELLE_2 / 2 + 2.5
    for nm2, (yy0, yy1), zb in (("hinten", (yf + 3.2 + 5.5, yf + 3.2 + 11.5), rm.Z_VERST), ("vorne", (yv - 9.0, yv - 3.5), rm.Z_TR1)):
        st = box(xw0, xw1, yy0, yy1, zb, zw + D_WELLE_2 / 2)
        for a in "RM": st = st.cut(box(W[a]["xa"] - D_WELLE_2 / 2 - 0.05, W[a]["xa"] + D_WELLE_2 / 2 + 0.05, yy0 - 1, yy1 + 1, zw - D_WELLE_2 / 2 - 0.05, zw + 5))
        de = box(xw0, xw1, yy0, yy1, zw + D_WELLE_2 / 2, zw + D_WELLE_2 / 2 + 1.0)
        for j, xx_ in enumerate((xw0 + 1.2, xw1 - 1.2)):
            sc, wz, wu = rm._schraube(cq, xx_, (yy0 + yy1) / 2, zw + D_WELLE_2 / 2 + 1.0 + rm.HK_SCHR, zb + 1.0, False)
            st = st.cut(wu); de = de.cut(wz)
            out.append((f"Register_Wellenstuetze_{nm2}_Schraube_{j+1}", sc, "Stahl"))
        if nm2 == "hinten":
            for j, xx_ in enumerate((xw0 + 1.2, xw1 - 1.2)): rm.VERST_LOECHER.append(zyl(0.55, (xx_, (yy0 + yy1) / 2, 3.9), (0, 0, 1), rm.Z_VERST - 3.9 + 0.5))
        out.append((f"Register_Wellenstuetze_{nm2}", st, "POM"))
        out.append((f"Register_Wellenstuetze_{nm2}_Deckel", de, "Messing"))

    # ---- POM-Grundplatte (eben mit dem Boden, 2,5 tief): unter den Stoecken frei, Langloecher fuer die Zapfenspitzen
    y_lo = min(min(Ph.bounds[1], Pl.bounds[1]) for s, Ph, Pl, x_ in s_alle)
    xe_kurz = min(s["tri"][-1][0] + G["stock_ende"] for s in g["S"])
    pl = sbox(xe_kurz + 0.5, max(y_lo - 3.0, 47.3), L - RI, yv - 0.5)
    for s_ in g["S"]:
        xe_ = s_["tri"][-1][0] + G["stock_ende"]
        pl = pl.difference(sbox(0, s_["ylo"] - 4.9 - rs.RAND_2 - 1.0, xe_ + 1.0, s_["yhi"] + 4.9 + rs.RAND_2 + 1.0))
    _ue = [(x_, y_) for R_ in INSTR["reihen"].values() for x_, y_ in R_.get("loecher", []) if pl.intersects(Point(x_, y_).buffer(5.25 + 0.5))]
    print("   Grundplatte: " + (f"ACHTUNG {len(_ue)} Stimmstockoeffnungen ueberdeckt {_ue[:4]}" if _ue else "keine Stimmstockoeffnung ueberdeckt"))
    pl = max(getattr(pl, "geoms", [pl]), key=lambda q: q.area) if pl.geom_type != "Polygon" else pl
    LANG = unary_union(lang)
    tr = xy(pl, Z_TR0_2, rm.Z_TR1)
    for q_ in getattr(LANG, "geoms", [LANG]): tr = tr.cut(xy(q_, Z_TR0_2 - 0.1, rm.Z_TR1 + 1.0))
    lasch = unary_union([shtrans(P_, -hub * k / 4.0, 0) for s, Ph, Pl, x_ in s_alle for P_ in (Ph, Pl) for k in range(5)])
    frei_ = pl.buffer(-(rm.DK_HOLZ / 2 + 0.6)).difference(lasch.buffer(rm.DK_HOLZ / 2 + 0.3)).difference(LANG.buffer(rm.DK_HOLZ / 2 + 0.5))
    pkt = []
    for q in sorted(getattr(frei_, "geoms", [frei_]), key=lambda q: -q.area):
        if q.is_empty: continue
        c = q.representative_point(); pkt.append((c.x, c.y))
        if len(pkt) == 4: break
    for j, (x_, y_) in enumerate(pkt):
        sch = (cq.Solid.makeCylinder(rm.D_HOLZ / 2, rm.Z_TR1 - rm.Z_HOLZ_SPITZE, V(x_, y_, rm.Z_HOLZ_SPITZE))
               .fuse(cq.Solid.makeCone(rm.D_HOLZ / 2, rm.DK_HOLZ / 2, (rm.DK_HOLZ - rm.D_HOLZ) / 2, V(x_, y_, rm.Z_TR1 - (rm.DK_HOLZ - rm.D_HOLZ) / 2))))
        tr = tr.cut(zyl(rm.D_HOLZ_LOCH / 2, (x_, y_, Z_TR0_2 - 1), (0, 0, 1), 10))
        keg = cq.Solid.makeCone(rm.D_HOLZ_LOCH / 2, rm.DK_HOLZ / 2 + 0.1, (rm.DK_HOLZ + 0.2 - rm.D_HOLZ_LOCH) / 2, V(x_, y_, rm.Z_TR1 - (rm.DK_HOLZ + 0.2 - rm.D_HOLZ_LOCH) / 2 + 0.001))
        tr = tr.cut(keg); rm.SENKUNGEN.setdefault("A", []).append(keg)
        schnitte.append(("Diskantboden", cq.Solid.makeCylinder(0.6, Z_TR0_2 - rm.Z_HOLZ_SPITZE + 0.5, V(x_, y_, rm.Z_HOLZ_SPITZE))))
        out.append((f"Register_Holzschraube_Traeger_A_{j+1}", sch, "Stahl"))
    out.append(("Register_Fuehrungstraeger_A", tr, "POM"))
    schnitte.append(("Diskantboden", xy(pl.buffer(0.1), Z_TR0_2, 4.01)))

    # ---- Kulissenfuehrung auf der Verstaerkungsleiste: zwei POM-Schienen an den Kulissenkanten (in Y), Lippe ueber dem
    # Blech, je 2 Schrauben M1,4 in die Verstaerkungsleiste; rechts ueber den Zugstangen ausgeklinkt
    zl = (rm.Z_KUL[1] + 0.1, rm.Z_KUL[1] + 0.9)
    ys_ = (RI + 0.5, 45.6)
    for nm2, (a_, b_), (c_, d_) in (("links", (kx0 - 2.8, kx0 - LUFT), (kx0 - 2.8, kx0 + 0.8)), ("rechts", (kx1 + LUFT, kx1 + 2.8), (kx1 - 0.8, kx1 + 2.8))):
        sch_ = box(a_, b_, *ys_, rm.Z_VERST, zl[1]).fuse(box(c_, d_, *ys_, *zl))
        if nm2 == "rechts": sch_ = sch_.cut(box(c_ - 1, d_ + 1, yf - 5.0, yf + 5.0, rm.Z_KUL[1] + 0.05, zl[1] + 1))
        xm_ = (a_ + b_) / 2
        for j, yy_ in enumerate((ys_[0] + 3.0, ys_[1] - 3.0)):
            sc, wz, wu = rm._schraube(cq, xm_, yy_, zl[1], rm.Z_VERST - 2.4, nm2 == "links")   # links versenkt (Winkelhebel darueber)
            sch_ = sch_.cut(wz); rm.VERST_LOECHER.append(wu)
            out.append((f"Register_Kulissenfuehrung_{nm2}_Schraube_{j+1}", sc, "Stahl"))
        out.append((f"Register_Kulissenfuehrung_{nm2}", sch_, "POM"))

    # ---- Zugstangen D2 an der Rueckwand (R hinten, M vorne), Mitnehmer mit Folgerstift D1 + Lager 681 in der Kulisse,
    # zwei POM-Lagerboecke auf der Verstaerkungsleiste; am Ende Verbinder (Messing 1) zum Buegel
    zst = Z_STANGE
    yR_, yM_ = yf - 3.2, yf + 3.2
    x_end = {a: W[a]["xa"] + W[a]["la"] * math.sin(W[a]["psi0"]) for a in "RM"}
    for art, x0, ys2 in (("R", xRf, yR_), ("M", xMf, yM_)):
        nmA = f"Register_Zwei_Leiste_{art}"
        out.append((f"{nmA}_Zugstange", zyl(1.0, (x0 - 2.0, ys2, zst), (1, 0, 0), x_end[art] + 1.0 - (x0 - 2.0)).cut(zyl(0.5, (x_end[art], ys2 - 2, zst), (0, 1, 0), 4)), "Stahl"))
        mt = box(x0 - 2.0, x0 + 2.0, min(ys2, yf) - 1.5, max(ys2, yf) + 1.5, zst - 1.0, zst + 1.0).cut(zyl(1.0, (x0 - 3, ys2, zst), (1, 0, 0), 6))
        out.append((f"{nmA}_Mitnehmer", mt, "Messing"))
        out.append((f"{nmA}_Folgerstift", zyl(rm.D_PASS / 2, (x0, yf, rm.Z_KUL[0]), (0, 0, 1), zst - 1.0 - rm.Z_KUL[0] + 0.01), "Stahl"))
        out.append((f"{nmA}_Folgerlager", zyl(rm.R_LAGER, (x0, yf, rm.Z_KUL[0]), (0, 0, 1), 1.0).cut(zyl(rm.R_ZAPFEN + 0.01, (x0, yf, 0), (0, 0, 1), 9)), "Stahl"))
    for art, ys2 in (("R", yR_), ("M", yM_)):               # Stift D1 quer durch das Stangenende in das Langloch des Arms
        nmA = f"Register_Zwei_Leiste_{art}"; pa = W[art]["pa"]
        out.append((f"{nmA}_Armstift", zyl(0.5, (pa[0], ys2 - 1.0, zst), (0, 1, 0), 3.4), "Stahl"))
    x_arm_min = min(x_end[a] - W[a]["hub_st"] for a in "RM") - 1.7       # Arme samt Stift in Stellung auf
    for j, xb_ in enumerate((kx1 + 2.8 + 4.0, x_arm_min - 4.5)):
        lb_ = box(xb_ - 3.0, xb_ + 3.0, yf - 7.5, yf + 7.5, rm.Z_VERST, zst + 2.0)
        for ys2 in (yR_, yM_): lb_ = lb_.cut(zyl(1.1, (xb_ - 4, ys2, zst), (1, 0, 0), 8))
        for k_, yy_ in enumerate((yf - 5.8, yf + 5.8)):
            sc, wz, wu = rm._schraube(cq, xb_, yy_, zst + 2.0, rm.Z_VERST - 2.4, False)
            lb_ = lb_.cut(wz); rm.VERST_LOECHER.append(wu)
            out.append((f"Register_Stangenlager_{j+1}_Schraube_{k_+1}", sc, "Stahl"))
        out.append((f"Register_Stangenlager_{j+1}", lb_, "POM"))

    rm.KIN.update(XM=XM, piv={"A": piv}, G=G, L=L)
    print(f"   Registermechanik zwei (Kulisse an der Rueckwand): Hebel mit {len(FOLGE2)} Rasten " + " / ".join(f"{t:+.1f}" for t in rm.RASTEN) + " Grad ("
          + ", ".join(NAMEN2[f] for f in FOLGE2) + f"); Winkelhebel A Drehpunkt X {piv:.1f} Y {rm.PY:g}, Arm {rm.L1:g}/{lx:.2f}, Kulissenweg Rast 1-4 {T_RAST_A:g} mm "
          f"(gesamt {w_max - w_min:.1f}); Kulisse X {kx0:.1f}..{kx1:.1f}, Y {ky0 + w_min:.1f}..{ky1 + w_max:.1f} ueber den Weg; Folger Y {yf:.1f} X R {xRf:.1f} / M {xMf:.1f}; "
          f"Nut max {steil:.0f} Grad, Steg {steg:.1f} mm; Zugstangen D2 Z {zst:g}, Weg R {W['R']['hub_st']:.2f} / M {W['M']['hub_st']:.2f}; "
          f"Wellen D{D_WELLE_2:g} X {W['R']['xa']:.2f} / {W['M']['xa']:.2f} Z {zw:.2f}, Drehwinkel {W['R']['dphi']:.1f} Grad, Zapfen {W['R']['lz']:.1f}; Hub {hub:g}")
    return out, schnitte
