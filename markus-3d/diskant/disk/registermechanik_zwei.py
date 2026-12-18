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
from shapely.geometry import Point, LineString, Polygon, box as sbox
from shapely.affinity import rotate as srot, translate as shtrans
from shapely.ops import unary_union
import registerschieber as rs

FOLGE2 = [(0, 0), (1, 0), (1, 1), (0, 1)]            # (R auf, M auf) je Rast
NAMEN2 = {(0, 0): "L", (1, 0): "L+R", (1, 1): "L+R+M", (0, 1): "L+M"}
RAND, RAMPE = 0.04, 0.08                             # wie registermechanik
NUT_B, R_LAGER, RAND_KUL = 3.1, 1.5, 1.45
NUT_B_N, R_LAG_N, R_STIFT_N, B_LAG_N = 5.1, 2.5, 1.0, 2.0   # 18.12. (Johann): Nockenfolger Kugellager 5x2x2 (MR52), Nut 5,1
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
R_NOCKEN = 34.0                                      # 18.12. (Johann): Nockenkeil breiter (Richtung Verschraubung), war 26
R_NOCKEN_ALT = 26.0                                      # 17.12. abends (Variante 1): Folgerradius der Nockenscheiben
T_NOCKEN = 2.0                                       # Nockenscheibe Stahl 2
T_FL_2, H_FL_2 = 1.0, 5.0                             # 18.12. (Johann): Schubstangen Messing 1 x 5 (5 hoch fuer den Fuehrungsschlitz 2,2)
Z_FREI_NOCKEN = 4.5                                   # 18.12.: Nocken bleibt in jeder Stellung ueber Z 4,5 (Leiste dort ausgespart)
LA_ARM_2 = 11.0                                      # 18.12. (Johann): Schenkel laenger (war 8), Schubstangen schraeg
ZW_UEBER_2 = 8.0                                     # Wellen 8 ueber der hoeheren Schubstange am Nocken
LA_ARM_ALT = 8.0                                       # Arm Welle -> Zugstange (kurz: wenig Stangenweg, flache Nuten)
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
    rm.SEITEN = ()                                   # 17.12. abends: Nockenscheiben statt Kurbel/Koppelstange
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


def wellen(xs, hub, zw, zrod):
    """Registerwellen: Achsen symmetrisch um die Mitte des Schieberwegs (Abstand A_WELLE_2) auf Hoehe zw, Kontakt des
    Zapfens auf Schieberhoehe Z 4,3. phi = Zapfenwinkel aus der Senkrechten (+ = Spitze nach +X); Stellung zu phi0, auf phi1.
    Arm haengt in der Mitte des Weges senkrecht bis zur Zugstange (Hoehe zrod[art]); dx(s) = Weg der Zugstange (0 zu, 1 auf)."""
    zk = 4.3; H = zw - zk; xm = xs - hub / 2
    W = {"z": zw, "H": H}
    for art, sg in (("R", -1), ("M", 1)):
        xa = xm + sg * A_WELLE_2 / 2
        def phi(x, xa=xa): return math.atan((x - xa) / H)
        p0, p1 = phi(xs), phi(xs - hub)
        lz = H / math.cos(max(abs(p0), abs(p1))) + 1.5
        la = zw - zrod[art]
        c = -(p0 + p1) / 2
        def dx(s_, xa=xa, p0=p0, c=c, la=la, phi=phi):
            f = phi(xs - hub * s_)
            return la * (math.sin(f + c) - math.sin(p0 + c))
        W[art] = dict(xa=xa, phi0=p0, phi1=p1, lz=lz, la=la, psi0=p0 + c, dx=dx, hub_st=-dx(1.0), dphi=math.degrees(abs(p1 - p0)))
    return W


def lage(rm, n_, s_, th):
    """Bewegte Teile der Variante zwei: Wellen drehen, Zugstangen/Folger verschieben (None: kein Teil davon)."""
    import cadquery as cq
    W = rm.KIN.get("wellen")
    if not W: return None
    r, m = zustand_th(rm, th); r0, m0 = zustand_th(rm, rm.TH0)
    for art, st, st0 in (("R", r, r0), ("M", m, m0)):
        if n_.startswith(f"Register_Zwei_Welle_{art}"):
            xs = rm.KIN["zwei"]["xs"]; hub = rm.KIN["zwei"]["hub"]
            f = math.atan((xs - hub * st - W[art]["xa"]) / W["H"]); f0 = math.atan((xs - hub * st0 - W[art]["xa"]) / W["H"])
            a_ = W[art]["xa"]; z_ = W["z"]
            return s_.rotate(cq.Vector(a_, 0, z_), cq.Vector(a_, 1, z_), -math.degrees(f - f0))
        if n_.startswith(f"Register_Zwei_Leiste_{art}"):
            return s_.translate(cq.Vector(W[art]["dx"](st) - W[art]["dx"](st0), 0, 0))
    return None


def teile3d(rm, INSTR, L, RI, B, box):
    """17.12.2026 abends (Johann, Variante 1): zwei Nockenscheiben direkt auf der Hebelwelle (Lager Z 25), Folger radial
    in X = Zugstangen an der Rueckwand, zwei Registerwellen am Ende mit Zapfen in den Rastschlitzen."""
    import cadquery as cq
    V = cq.Vector
    zwei_modus(rm)
    rm.SENKUNGEN.clear(); rm.VERST_LOECHER.clear(); rm.SPAET.clear(); rm.VERST_TASCHEN.clear(); rm.FLACH.clear()
    g = geometrie(INSTR); G = g["G"]; hub, xs = g["hub"], g["xs"]
    XM = L / 2.0
    out, schnitte = [], []
    if abs(rm.Z_PK - 25.0) > 0.5: print(f"   ACHTUNG Nockenscheiben: Hebellager Z {rm.Z_PK:g} (REG_Z_PK=25 setzen)")

    def zyl(r, p, d, h): return cq.Solid.makeCylinder(r, h, V(*p), V(*d))
    def xy(poly, z0, z1):
        s_ = cq.Workplane("XY").polyline(list(poly.exterior.coords)[:-1]).close().extrude(z1 - z0).translate((0, 0, z0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane("XY").polyline(list(h_.coords)[:-1]).close().extrude(z1 - z0 + 2).translate((0, 0, z0 - 1)).val())
        return s_

    # ---- Hebelachse (wie registermechanik._knick_aussen, Abdeckung nominell Y = A_DK + B_DK*z)
    k_ = math.sqrt(1 + rm.B_DK ** 2)
    n_in = V(0, 1, -rm.B_DK).normalized(); u_ = V(0, rm.B_DK, 1).normalized(); ex_ = V(1, 0, 0)
    P = V(XM, rm.A_DK + rm.B_DK * rm.Z_PK, rm.Z_PK)
    def npl(d): return cq.Plane(origin=P + n_in * d, xDir=ex_, normal=n_in * -1)
    def platte(poly, d0, d1):
        s_ = cq.Workplane(npl(d0)).polyline(list(poly.exterior.coords)[:-1]).close().extrude(-(d1 - d0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane(npl(d0 - 1)).polyline(list(h_.coords)[:-1]).close().extrude(-(d1 - d0 + 2)).val())
        return s_
    D0 = rm.D_KUR
    DPL = {"R": (D0, D0 + T_NOCKEN), "M": (D0 + 5.0, D0 + 5.0 + T_NOCKEN)}
    DROD = {"R": D0 + 3.5, "M": D0 + 8.5}
    rm.NOCKEN_TIEFE = DPL["M"][1] - D0
    ROD = {}
    for a in "RM":
        q_ = P + n_in * DROD[a]
        ROD[a] = dict(y=q_.y, z=q_.z)
    zw = max(ROD[a]["z"] for a in "RM") + ZW_UEBER_2
    W = wellen(xs, hub, zw, {a: zw - LA_ARM_2 for a in "RM"})      # Arm-Ende (Gelenk) auf zw - LA, Stange schraeg dorthin
    th0 = rm.TH0
    _kn = {k: v for k, v in rm.KIN.items() if k.startswith("knick_")}
    rm.KIN.clear(); rm.KIN.update(XM=XM, G=G, L=L, piv={}, **_kn)
    rm.KIN["wellen"] = W
    rm.KIN["knick_P"], rm.KIN["knick_n"] = P, n_in                 # fuer die Nockenlage schon vor aussen()
    rm.KIN["zwei"] = dict(hub=hub, xs=xs)

    # ---- Nockenscheiben (Stahl 2): Nut aus der Bewegung, Folger radial bei Hoehe s = 0 rechts der Achse
    n_ = 600
    ths = [rm.TH_MIN + (rm.TH_MAX - rm.TH_MIN) * i / n_ for i in range(n_ + 1)]
    druck = {}
    zf = Point(0, 0).buffer(rm.M_WK / 2 + 0.02).intersection(sbox(-(rm.SF_WK + 0.04) / 2, -rm.M_WK, (rm.SF_WK + 0.04) / 2, rm.M_WK))
    zf = srot(zf, -th0, origin=(0, 0))
    for art in "RM":
        pts = []
        for th in ths:
            r, m = zustand_th(rm, th); st = r if art == "R" else m
            xl = R_NOCKEN + W[art]["dx"](st)
            pts.append(srot(Point(xl, 0.0), th - th0, origin=(0, 0)).coords[0])
        mx = 0.0
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            r1, r2 = math.hypot(x1, y1), math.hypot(x2, y2)
            da = abs(math.atan2(y2, x2) - math.atan2(y1, y1 * 0 + x1))
            if da > 1e-9: mx = max(mx, math.degrees(math.atan(abs(r2 - r1) / ((r1 + r2) / 2 * da))))
        druck[art] = mx
        nut = LineString(pts).buffer(NUT_B_N / 2, quad_segs=8)
        angs = [math.degrees(math.atan2(y_, x_v)) for x_v, y_ in pts]
        a0_, a1_ = min(angs) - 9.0, max(angs) + 9.0
        r_out = R_NOCKEN + NUT_B_N / 2 + 2.0
        sek = Polygon([(0, 0)] + [(r_out * math.cos(math.radians(a0_ + (a1_ - a0_) * i / 30)), r_out * math.sin(math.radians(a0_ + (a1_ - a0_) * i / 30))) for i in range(31)])
        nk = unary_union([sek, Point(0, 0).buffer(7.0)]).difference(nut).difference(zf)
        # 18.12.: in keiner Hebelstellung unter die Verstaerkungsleiste (Z_VERST + 0,6) tauchen
        smin_ = (Z_FREI_NOCKEN - P.z - n_in.z * DPL[art][1]) / u_.z     # Platte liegt schraeg (Tiefe d senkt Z um d*b/k)
        a_vor = nk.area
        for k_ in range(41):
            th_ = rm.TH_MIN + (rm.TH_MAX - rm.TH_MIN) * k_ / 40
            for sg_ in (1, -1):                                    # beide Drehsinne (sicher)
                nk = nk.intersection(srot(sbox(-200, smin_, 200, 200), sg_ * (th_ - th0), origin=(0, 0)))
        nk = max(getattr(nk, "geoms", [nk]), key=lambda q: q.area)
        wand_ = LineString(pts).buffer(NUT_B_N / 2 + 1.0).difference(nut)
        print(f"   Nocken {art}: unten beschnitten {a_vor - nk.area:.0f} mm2, Nutwand angeschnitten {wand_.difference(nk).area:.1f} mm2")
        rm.FLACH[f"Register_Nocken_{art}"] = (srot(nk, th0, origin=(0, 0)), T_NOCKEN, "Stahl")
        out.append((f"Register_Nocken_{art}", platte(nk, *DPL[art]), "Stahl"))
        # Folger: Stift D1 parallel zur Achse von der Scheibe in die Zugstange, Lager 681 in der Nut
        fo = P + n_in * DPL[art][0] + ex_ * R_NOCKEN
        lfo = DROD[art] - DPL[art][0] + 0.9
        out.append((f"Register_Zwei_Leiste_{art}_Folgerstift", cq.Solid.makeCylinder(R_STIFT_N, lfo, fo, n_in), "Stahl"))
        out.append((f"Register_Zwei_Leiste_{art}_Folgerlager", cq.Solid.makeCylinder(R_LAG_N, B_LAG_N, fo, n_in).cut(
            cq.Solid.makeCylinder(R_STIFT_N + 0.01, 4, fo - n_in, n_in)), "Stahl"))
    hub_s = Point(0, 0).buffer(6.0).difference(zf)
    out.append(("Register_Nocken_Distanz", platte(hub_s, DPL["R"][1], DPL["M"][0]), "Stahl"))

    # ---- 17.12. abends (Johann): statt der Buegel zwei Registerwellen D2,4 in Y, dicht nebeneinander ueber der Mitte des
    # Schieberwegs, vorne und hinten in einer Nut einer POM-Stuetze gelagert; je Schieber ein Zapfen D1,5 von oben in den
    # Rastschlitz (unten in einem Langloch der POM-Platte); hinten je ein Arm zur Zugstange.
    yv = B - RI
    s_alle = rs.umrisse_zwei(INSTR)
    zw = W["z"]
    # 18.12. (Johann): hinterer Lagerbock an die Rueckwand, hinter die Arme (Abdeckung Y = A_DK + B_DK*z)
    yh1_ = min(ROD[a]["y"] for a in "RM") - T_FL_2 / 2 - 1.8               # Platz fuer Zapfenende und Sicherungsscheibe
    yh0_ = yh1_ - 5.0                                                   # 18.12.: POM 5
    y_w0, y_w1 = yh0_, yv - 3.0                                         # Wellen vom Lagerbock an der Rueckwand bis vor die vordere Stuetze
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
        ya_ = ROD[art]["y"]
        a0 = w_["psi0"]; la = w_["la"]
        pa = (xa_ + la * math.sin(a0), zw - la * math.cos(a0))
        arm = unary_union([LineString([(xa_, zw), pa]).buffer(1.6, cap_style=1), Point(pa).buffer(2.6)])   # 18.12.: Auge fuer den Nietzapfen
        xo_ = W["M" if art == "R" else "R"]["xa"]
        arm = arm.difference(Point(xo_, zw).buffer(D_WELLE_2 / 2 + 0.25))           # frei von der anderen Welle
        arm = max(getattr(arm, "geoms", [arm]), key=lambda q: q.area)
        arm_s = cq.Workplane("XZ").polyline(list(arm.exterior.coords)[:-1]).close().extrude(-1.0).translate((0, ya_ + 1.2, 0)).val()
        arm_s = arm_s.cut(zyl(D_WELLE_2 / 2, (xa_, ya_ - 1, zw), (0, 1, 0), 4))
        arm_s = arm_s.cut(zyl(1.0, (pa[0], ya_ - 1, pa[1]), (0, 1, 0), 5))     # 18.12. (Johann): Nietloch D2 fuer den Gelenkzapfen
        # Gelenkzapfen Stahl: Nietschaft D2 im Arm (Kopf aussen), Zapfen D3 durch die Schubstange, Sicherungsscheibe 2,3 (DIN 6799)
        y_a0, y_a1 = ya_ + 1.2, ya_ + 2.2                                     # Arm (Messing 1)
        y_s0 = ya_ - T_FL_2 / 2                                               # Unterseite Schubstange
        zp_ = zyl(1.0, (pa[0], y_a0, pa[1]), (0, 1, 0), 1.0).fuse(zyl(1.75, (pa[0], y_a1, pa[1]), (0, 1, 0), 0.5)) \
            .fuse(zyl(1.5, (pa[0], y_s0 - 0.9, pa[1]), (0, 1, 0), y_a0 - (y_s0 - 0.9)))
        zp_ = zp_.cut(zyl(1.6, (pa[0], y_s0 - 0.75, pa[1]), (0, 1, 0), 0.6).cut(zyl(1.15, (pa[0], y_s0 - 0.8, pa[1]), (0, 1, 0), 0.7)))
        out.append((f"{nmW}_Gelenkzapfen", zp_, "Stahl"))
        ss_ = zyl(3.0, (pa[0], y_s0 - 0.75, pa[1]), (0, 1, 0), 0.6).cut(zyl(1.15, (pa[0], y_s0 - 1, pa[1]), (0, 1, 0), 1.2))
        out.append((f"{nmW}_Sicherungsscheibe", ss_, "Stahl"))
        out.append((f"{nmW}_Arm", arm_s, "Messing"))
        W[art]["pa"] = pa; W[art]["ya"] = ya_
    # POM-Stuetzen vorne und hinten: Block mit zwei Nuten (oben offen), Deckel Messing 1 mit 2 Schrauben M1,4
    xw0, xw1 = min(W[a]["xa"] for a in "RM") - D_WELLE_2 / 2 - 2.5, max(W[a]["xa"] for a in "RM") + D_WELLE_2 / 2 + 2.5
    for nm2, (yy0, yy1), zb in (("hinten", (yh0_, yh1_), rm.Z_VERST), ("vorne", (yv - 8.5, yv - 3.5), rm.Z_TR1)):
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

    # ---- Zugstangen D2 an der Rueckwand (Hoehe/Lage aus der Hebelachse), zwei POM-Lagerboecke auf der Verstaerkungsleiste
    x_end = {a: W[a]["xa"] + W[a]["la"] * math.sin(W[a]["psi0"]) for a in "RM"}
    x_fo = XM + R_NOCKEN
    for art in "RM":                                        # 18.12. (Johann): flach 1 x 3, Gelenk am Arm -> keine zweite Fuehrung
        nmA = f"Register_Zwei_Leiste_{art}"; ys2, zs2 = ROD[art]["y"], ROD[art]["z"]
        fo = P + n_in * DPL[art][0] + ex_ * R_NOCKEN
        pa_ = W[art]["pa"]
        xa0, za0, xa1, za1 = x_fo - 2.5, zs2, pa_[0] + 1.5, pa_[1]          # 18.12. (Johann): schraeg, nicht parallel zum Boden
        lg_ = math.hypot(xa1 - xa0, za1 - za0); ang_ = math.degrees(math.atan2(za1 - za0, xa1 - xa0))
        stg = cq.Solid.makeBox(lg_, T_FL_2, H_FL_2, V(0, -T_FL_2 / 2, -H_FL_2 / 2)).rotate(V(0, 0, 0), V(0, -1, 0), ang_).translate(V(xa0, ys2, za0))
        W[art]["stange"] = (xa0, za0, xa1, za1)
        xbl_ = x_fo + 3.6 + 6.0; zbl_ = za0 + (za1 - za0) * (xbl_ - xa0) / (xa1 - xa0)
        W[art]["zbl"] = zbl_
        stg = stg.cut(box(xbl_ - 1.1, xbl_ + W[art]["hub_st"] + 1.1, ys2 - 1, ys2 + 1, zbl_ - 1.1, zbl_ + 1.1))   # 18.12.: Schlitz 2,2 fuer den Fuehrungsstift D2 (mit dem 2-mm-Fraeser fraesbar)
        stg = stg.fuse(zyl(3.0, (pa_[0], ys2 - T_FL_2 / 2, pa_[1]), (0, 1, 0), T_FL_2))          # Auge am Gelenk
        stg = stg.fuse(cq.Solid.makeCylinder(2.6, 6, fo + n_in * (DROD[art] - DPL[art][0] - 3), n_in).intersect(
            box(xa0 - 5, xa1 + 5, ys2 - T_FL_2 / 2, ys2 + T_FL_2 / 2, -50, 80)))                  # Auge am Folgerstift D2
        stg = stg.cut(zyl(1.65, (pa_[0], ys2 - 2, pa_[1]), (0, 1, 0), 4)).cut(zyl(R_STIFT_N + 0.05, (fo.x, ys2 - 2, fo.z + n_in.z * (DROD[art] - DPL[art][0])), (0, 1, 0), 4))   # senkrecht zur Stange gebohrt (CAM)
        out.append((f"{nmA}_Zugstange", stg, "Messing"))                     # 18.12. (Johann): Messingblech 1 mm
    # 18.12. (Johann: alle Teile im CAM): Bock aus POM 5 (Dicke in X), liegend gefraest; Durchgaenge 1,6 breit (1,5-mm-Fraeser),
    # Fuehrungsstifte D2 und Schrauben quer dazu werden von Hand gebohrt
    yl0, yl1 = ROD["R"]["y"] - 5.0, ROD["M"]["y"] + 5.0
    zl1 = max(ROD[a]["z"] for a in "RM") + H_FL_2 / 2 + 2.0
    xb_ = x_fo + 3.6 + 6.0
    lb_ = box(xb_ - 2.5, xb_ + 2.5, yl0, yl1, rm.Z_VERST, zl1)
    for a in "RM":
        xa0, za0, xa1, za1 = W[a]["stange"]; zb_ = za0 + (za1 - za0) * (xb_ - xa0) / (xa1 - xa0)
        lb_ = lb_.cut(box(xb_ - 4, xb_ + 4, ROD[a]["y"] - 0.8, ROD[a]["y"] + 0.8, zb_ - H_FL_2 / 2 - 0.6, zb_ + H_FL_2 / 2 + 0.6))
    for a, (ys_a, ys_b) in (("R", (ROD["R"]["y"] - 2.0, ROD["R"]["y"] + 2.3)), ("M", (ROD["M"]["y"] - 2.2, ROD["M"]["y"] + 2.0))):
        st_ = zyl(1.0, (xb_, ys_a, W[a]["zbl"]), (0, 1, 0), ys_b - ys_a)
        lb_ = lb_.cut(st_)
        out.append((f"Register_Stangenlager_1_Stift_{a}", st_, "Stahl"))
    for k2, yy_ in enumerate((yl0 + 1.6, yl1 - 1.6)):
        sc, wz, wu = rm._schraube(cq, xb_, yy_, zl1, rm.Z_VERST - 2.4, False)
        lb_ = lb_.cut(wz); rm.VERST_LOECHER.append(wu)
        out.append((f"Register_Stangenlager_1_Schraube_{k2+1}", sc, "Stahl"))
    out.append(("Register_Stangenlager_1", lb_, "POM"))

    print(f"   Registermechanik zwei (Nockenscheiben auf der Hebelwelle): Hebellager Z {rm.Z_PK:g}, Rasten " + " / ".join(f"{t:+.1f}" for t in rm.RASTEN)
          + " Grad (" + ", ".join(NAMEN2[f] for f in FOLGE2) + f"); Nocken R{R_NOCKEN:g} (Folger Kugellager 5x2x2, Nut {NUT_B_N:g}), Druckwinkel max R {druck['R']:.0f} / M {druck['M']:.0f} Grad; "
          f"Schubstangen Messing {T_FL_2:g}x{H_FL_2:g}, Gelenk Nietzapfen D2/D3 mit Sicherungsscheibe, Y {ROD['R']['y']:.1f}/{ROD['M']['y']:.1f} Z {ROD['R']['z']:.1f}/{ROD['M']['z']:.1f}, Weg R {W['R']['hub_st']:.2f} / M {W['M']['hub_st']:.2f}; "
          f"Wellen D{D_WELLE_2:g} X {W['R']['xa']:.2f}/{W['M']['xa']:.2f} Z {zw:.2f}, Drehwinkel {W['R']['dphi']:.1f} Grad, Zapfen {W['R']['lz']:.1f}, Arm {W['R']['la']:.1f}/{W['M']['la']:.1f} mit Gelenk; Lagerbock hinten Y {yh0_:.1f}-{yh1_:.1f}; Hub {hub:g}")
    return out, schnitte
