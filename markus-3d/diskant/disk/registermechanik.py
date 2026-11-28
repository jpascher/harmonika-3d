# Betaetigung der Registerschieber mit EINEM Daumenhebel - Direktantrieb ueber Kulissen (28.11.2026, Johann)
#
# Aussen: Hebel (gekroepft) auf einer Welle durch die hintere Gehaeusewand (Rahmen_hinten), in der Mitte; Rastblech mit
#         6 Kerben am Griffstockdeckel, Raststift am Hebel.
# Innen:  Kurbel auf der Welle (Radius R_KUR) mit Kurbelzapfen in einem senkrechten Schlitz des Querschiebers
#         (Kreuzschleife): der Querschieber laeuft entlang der Rueckwand in X (auf der Verstaerkungsleiste gefuehrt).
#         An beiden Enden je ein Winkelhebel (Drehpunkt senkrecht, Arm 1 zum Querschieber, Arm 2 zum Kulissenblech)
#         setzt die X-Bewegung in eine Y-Bewegung des Kulissenblechs um (B nach hinten, A nach vorne).
#         Je Seite liegen zwei Lagen ueber den Schieberlaschen: unten eine schmale Leiste (bewegt sich nur in X) mit
#         4 eingenieteten Bolzen (unten D3 im Rastschlitz des Schiebers, oben Zapfen D1 mit Kugellager 681 = 1x3x1),
#         darueber das Kulissenblech (Messing 1 mm, bewegt sich nur in Y) mit 4 Kurvennuten. Die Nuten enthalten die
#         ganze Rastfolge (Raststuecke + Rampen) - keine Walze, kein Kegelrad.
# Rastfolge (in jedem Schritt bewegt sich nur ein Schieber): LMR, L-R, L--, LM-, -MR, --R.
# Die Rasten am Hebel sind so verteilt, dass jeder Schritt gleich viel Kulissenweg ergibt (gleiche Abstaende in sin).
import math
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from shapely.affinity import rotate as srot
import registerschieber as rs

FOLGE = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2), (1, 2)]      # (A-Index, B-Index) je Rast
TH_END, UEBER = 25.0, 2.0                                       # erste/letzte Rast bei -/+25 Grad, Ueberweg
RAND, RAMPE = 0.04, 0.08                                        # Raststueck je Seite / weicher Uebergang (Anteil je Schritt)
Z_W = 31.5                                                      # Wellenhoehe
L_HEB, R_RAST = 80.0, 72.0                                      # Hebellaenge (Daumen), Radius der Rastkerben
Y_HEB = (-22.5, -20.5); Y_RB = (-19.5, -17.4)
Y_HEB_OBEN = (-3.0, -1.5); Y_NABE = (-6.0, -3.0); R_KROEPF = 26.0
D_WELLE, D_STIFT = 5.0, 3.0
# Kurbel / Querschieber
R_KUR = 19.0                                                    # Kurbelradius (Zapfen bei Z 12,5 in der Mitte)
Y_KUR = (6.5, 8.5); Y_QS = (15.0, 18.0); Z_QS = (10.0, 18.0)    # Kurbelarm, Querschieber (hinter den Schraubenkoepfen Y 9-14)
# Winkelhebel
PY = 33.0; L1 = 33.0 - 16.5; LX = 38.1 * 16.5 / 19.0            # Drehpunkt Y, Arm 1 (zum Querschieber, Y 16,5), Arm 2 (Uebersetzung 2,005)
Z_WH = (18.5, 20.0)                                             # Winkelhebel 1,5 mm
# Leiste / Kulisse
Z_LEI = (5.6, 7.6); B_LEI = 5.6                                 # Leiste ueber den Schieberlaschen (Z 5,0-5,5)
Z_BUND = 10.0                                                   # Bolzen D3 bis hier, darueber Zapfen D1
Z_KUL = (11.5, 12.5)                                            # Kulissenblech Messing 1 mm (ueber den Schraubenkoepfen auf der Verstaerkungsleiste, Z 9-11)
R_LAGER, R_ZAPFEN, NUT_B = 1.5, 0.5, 3.1                        # Kugellager 681 (3x1x1), Nutbreite
Z_BOLZEN0 = 5.02                                                # Bolzen D3 greift ueber die ganze Schieberstaerke (Z 5,0-5,5)
RAND_KUL = 1.45                                                 # Steg ausserhalb der Nuten
KIN = {}


def _rampe(t):
    u = min(1.0, max(0.0, (t - RAND) / (1.0 - 2 * RAND))); v = 1.0 / (1.0 - RAMPE)
    if u < RAMPE: return v * u * u / (2 * RAMPE)
    if u > 1.0 - RAMPE: return 1.0 - v * (1.0 - u) ** 2 / (2 * RAMPE)
    return v * (u - RAMPE / 2)


S0, S1 = math.sin(math.radians(-TH_END)), math.sin(math.radians(TH_END))
DS = (S1 - S0) / (len(FOLGE) - 1)
RASTEN = [math.degrees(math.asin(S0 + k * DS)) for k in range(len(FOLGE))]
TH0 = RASTEN[0]
TH_MIN, TH_MAX = -TH_END - UEBER, TH_END + UEBER


def verlauf(G, th):
    """Schieberlagen (a, b) beim Hebelwinkel th (Grad); Schritte gleich lang im Kulissenweg (sin th)."""
    RA, RB = G["RA"], G["RB"]
    k = (math.sin(math.radians(th)) - S0) / DS
    if k <= 0: i0, t = 0, 0.0
    elif k >= len(FOLGE) - 1: i0, t = len(FOLGE) - 2, 1.0
    else: i0 = int(k); t = k - i0
    (a0, b0), (a1, b1) = FOLGE[i0], FOLGE[i0 + 1]
    g = _rampe(t)
    return RA[a0] + (RA[a1] - RA[a0]) * g, RB[b0] + (RB[b1] - RB[b0]) * g


def u_qs(th): return R_KUR * math.sin(math.radians(th))                     # Querschieber X
def phi(th): return math.degrees(math.atan(u_qs(th) / L1))                    # Winkelhebel (CCW +)
def yd(th, s): return PY + s * LX * u_qs(th) / L1                             # Kulissen-Antriebsstift Y (B: s=-1, A: s=+1)


def teile(INSTR, L, RI, B, box):
    import cadquery as cq
    V = cq.Vector
    G = rs.mass(INSTR); RA, RB = G["RA"], G["RB"]
    S = rs.stoecke(INSTR); U = rs.umrisse(INSTR)
    sa, sb = U[0][3], U[0][4]                                   # Schlitzmitten in Zeichnungslage
    XM = L / 2.0
    out, schnitte = [], []

    def zyl(r, p, d, h): return cq.Solid.makeCylinder(r, h, V(*p), V(*d))
    def xz(poly, y0, y1):
        pts = list(poly.exterior.coords)[:-1]
        s_ = cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane("XZ").polyline(list(h_.coords)[:-1]).close().extrude(-(y1 - y0) - 2).translate((0, y0 - 1, 0)).val())
        return s_
    def xy(poly, z0, z1):
        pts = list(poly.exterior.coords)[:-1]
        s_ = cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane("XY").polyline(list(h_.coords)[:-1]).close().extrude(z1 - z0 + 2).translate((0, 0, z0 - 1)).val())
        return s_
    def richt(th, r): return (XM + r * math.sin(math.radians(th)), Z_W - r * math.cos(math.radians(th)))

    # ---- Rasten pruefen und ausgeben
    namen = {v: k for k, v in G["REGISTER"].items()}
    for k, (ia, ib) in enumerate(FOLGE):
        th = RASTEN[k]
        print(f"   Registerhebel Rast {k+1}: {th:+.1f} Grad  A {RA[ia]:+.2f} B {RB[ib]:+.2f}  -> {namen[(RA[ia], RB[ib])]}")
    assert len({namen[(RA[ia], RB[ib])] for ia, ib in FOLGE}) == 6
    th0 = TH0

    # ---- aussen: Hebel (gekroepft), Nabe, Rastblech
    k0, k1 = Z_W - R_KROEPF, Z_W - R_KROEPF - 2.0
    oben = unary_union([Point(XM, Z_W).buffer(8.0), sbox(XM - 4.5, k1, XM + 4.5, Z_W)])
    oben = srot(oben, th0, origin=(XM, Z_W)).difference(Point(XM, Z_W).buffer(D_WELLE / 2 + 0.01))
    steg = srot(sbox(XM - 4.5, k1, XM + 4.5, k0), th0, origin=(XM, Z_W))
    unten = srot(unary_union([sbox(XM - 4.5, Z_W - L_HEB, XM + 4.5, k0), Point(XM, Z_W - L_HEB).buffer(9.0)]), th0, origin=(XM, Z_W))
    s_heb = xz(oben, *Y_HEB_OBEN).fuse(xz(steg, Y_HEB[0], Y_HEB_OBEN[1])).fuse(xz(unten, *Y_HEB))
    px, pz = richt(th0, R_RAST)
    s_heb = s_heb.fuse(zyl(1.5, (px, Y_HEB[1] - 0.01, pz), (0, 1, 0), Y_RB[1] - 0.4 - Y_HEB[1]))     # Raststift
    out.append(("Registerhebel", s_heb, "Stahl"))
    out.append(("Registerhebel_Nabe", zyl(7.0, (XM, Y_NABE[0], Z_W), (0, 1, 0), Y_NABE[1] - Y_NABE[0])
                .cut(zyl(D_WELLE / 2 + 0.01, (XM, Y_NABE[0] - 1, Z_W), (0, 1, 0), 30)), "Messing"))
    w0, w1 = RASTEN[0] - 6.0, RASTEN[-1] + 6.0
    ring = Polygon([richt(w0 + (w1 - w0) * i / 60, R_RAST) for i in range(61)] +
                   [richt(w1 - (w1 - w0) * i / 60, R_RAST - 9.0) for i in range(61)])
    for th in RASTEN: ring = ring.difference(Point(*richt(th, R_RAST)).buffer(1.7))
    out.append(("Registerhebel_Rastblech", xz(ring, *Y_RB), "Stahl"))

    # ---- Welle mit Buchse durch die Rueckwand, innen Kurbel mit Zapfen
    out.append(("Registerhebel_Welle", zyl(D_WELLE / 2, (XM, Y_NABE[0], Z_W), (0, 1, 0), Y_KUR[1] - Y_NABE[0]), "Stahl"))
    out.append(("Registerhebel_Buchse", zyl(4.49, (XM, -1.0, Z_W), (0, 1, 0), RI + 1.0)
                .cut(zyl(D_WELLE / 2 + 0.05, (XM, -2, Z_W), (0, 1, 0), 10)), "Messing"))
    schnitte.append(("Rahmen_hinten", zyl(4.5, (XM, -3.0, Z_W), (0, 1, 0), RI + 4.0)))
    kur = unary_union([Point(XM, Z_W).buffer(6.0), sbox(XM - 3.2, Z_W - R_KUR, XM + 3.2, Z_W), Point(XM, Z_W - R_KUR).buffer(3.2)])
    kur = srot(kur, th0, origin=(XM, Z_W)).difference(Point(XM, Z_W).buffer(D_WELLE / 2 + 0.01))
    kx, kz = richt(th0, R_KUR)
    s_kur = xz(kur, *Y_KUR).fuse(zyl(D_STIFT / 2, (kx, Y_KUR[1] - 0.01, kz), (0, 1, 0), Y_QS[1] + 0.3 - Y_KUR[1]))
    out.append(("Register_Kurbel", s_kur, "Stahl"))

    # ---- Winkelhebel-Drehpunkte und Kulissenlagen
    xk = {"B": None, "A": None}
    # Kulissen-/Leistenbreite: B zwischen Rahmen und Stimmstock, A zwischen Stimmstock und Rahmen
    bx = (sb + min(RB) - R_LAGER - RAND_KUL, sb + max(RB) + R_LAGER + RAND_KUL)
    ax = (sa + min(RA) - R_LAGER - RAND_KUL - 0.5, sa + max(RA) + R_LAGER + RAND_KUL)
    xk["B"], xk["A"] = (bx[0] + bx[1]) / 2, (ax[0] + ax[1]) / 2
    piv = {"B": xk["B"] + LX, "A": xk["A"] - LX}
    sgn = {"B": -1, "A": 1}

    # ---- Querschieber (Kreuzschleife) mit Fuehrungen auf der Verstaerkungsleiste
    u0 = u_qs(th0)
    qs = box(piv["B"] - 5.0 + u0, piv["A"] + 5.0 + u0, *Y_QS, *Z_QS)
    pz_ = [Z_W - R_KUR * math.cos(math.radians(t)) for t in (TH_MIN, 0.0, TH_MAX)]
    qs = qs.cut(box(kx - D_STIFT / 2 - 0.05, kx + D_STIFT / 2 + 0.05, Y_QS[0] - 1, Y_QS[1] + 1, min(pz_) - D_STIFT / 2 - 0.3, max(pz_) + D_STIFT / 2 + 0.3))
    for nm in ("B", "A"):
        qs = qs.fuse(zyl(D_STIFT / 2, (piv[nm] + u0, (Y_QS[0] + Y_QS[1]) / 2, Z_QS[1] - 0.01), (0, 0, 1), Z_WH[1] + 0.6 - Z_QS[1]))
    out.append(("Register_Querschieber", qs, "Stahl"))
    hub_qs = u_qs(TH_MAX) - u_qs(TH_MIN)
    for i, xg in enumerate((XM - 40.0, XM + 40.0)):
        f_ = box(xg - 4, xg + 4, Y_QS[0] - 1.0, Y_QS[1] + 1.0, Z_QS[0] - 1.0, Z_QS[1] + 1.0)
        f_ = f_.cut(box(xg - 5, xg + 5, Y_QS[0] - 0.1, Y_QS[1] + 0.1, Z_QS[0] - 0.1, Z_QS[1] + 0.1))
        out.append((f"Register_Fuehrung_Querschieber_{i+1}", f_, "POM"))

    # ---- je Seite: Winkelhebel, Leiste mit Bolzen und Lagern, Kulissenblech, Fuehrungen
    steil = {}
    for nm in ("B", "A"):
        s_ = sgn[nm]; P = (piv[nm], PY)
        # Winkelhebel (Arm 1 nach -Y zum Querschieber, Arm 2 nach -X (B) bzw. +X (A) zur Kulisse)
        d2 = -1 if nm == "B" else 1
        rmin2, rmax2 = LX - 2.0, LX / math.cos(math.radians(max(abs(phi(TH_MIN)), abs(phi(TH_MAX))))) + 2.0
        rmin1, rmax1 = L1 - 1.6, L1 / math.cos(math.radians(max(abs(phi(TH_MIN)), abs(phi(TH_MAX))))) + 1.6
        wh = unary_union([Point(*P).buffer(5.0), sbox(P[0] - 3.0, P[1] - rmax1 - 2.5, P[0] + 3.0, P[1]),
                          sbox(min(P[0], P[0] + d2 * (rmax2 + 2.5)), P[1] - 3.0, max(P[0], P[0] + d2 * (rmax2 + 2.5)), P[1] + 3.0)])
        wh = wh.difference(Point(*P).buffer(D_STIFT / 2 + 0.05))
        wh = wh.difference(sbox(P[0] - D_STIFT / 2 - 0.05, P[1] - rmax1, P[0] + D_STIFT / 2 + 0.05, P[1] - rmin1))
        wh = wh.difference(sbox(min(P[0] + d2 * rmin2, P[0] + d2 * rmax2), P[1] - D_STIFT / 2 - 0.05,
                                max(P[0] + d2 * rmin2, P[0] + d2 * rmax2), P[1] + D_STIFT / 2 + 0.05))
        wh = srot(wh, phi(th0), origin=P)
        out.append((f"Register_Winkelhebel_{nm}", xy(wh, *Z_WH), "Messing"))
        out.append((f"Register_Winkelhebel_{nm}_Achse", zyl(D_STIFT / 2, (P[0], P[1], 9.0), (0, 0, 1), Z_WH[1] + 1.0 - 9.0), "Stahl"))
        out.append((f"Register_Winkelhebel_{nm}_Lagerbock", zyl(4.0, (P[0], P[1], 9.0), (0, 0, 1), Z_WH[0] - 0.1 - 9.0)
                    .cut(zyl(D_STIFT / 2 + 0.05, (P[0], P[1], 8.0), (0, 0, 1), 20)), "POM"))

        # Leiste mit Nietbolzen (unten D3 im Schieberschlitz, oben Zapfen D1 mit Lager 681)
        if nm == "B": xs0, ys = sb + RB[0], [s["ylo"] - 2.0 for s in S]
        else: xs0, ys = sa + RA[0], [s["ylo"] - 4.7 for s in S]
        ly0, ly1 = min(ys) - 4.5, max(ys) + 4.5
        lei = box(xs0 - B_LEI / 2, xs0 + B_LEI / 2, ly0, ly1, *Z_LEI)
        for y_ in ys: lei = lei.cut(zyl(D_STIFT / 2, (xs0, y_, Z_LEI[0] - 1), (0, 0, 1), 5))
        out.append((f"Register_Leiste_{nm}", lei, "Messing"))
        hub = (max(RB) - min(RB)) if nm == "B" else (max(RA) - min(RA))
        xlo = (sb + min(RB)) if nm == "B" else (sa + min(RA))
        for i, y_ in enumerate(ys):
            bol = zyl(D_STIFT / 2, (xs0, y_, Z_BOLZEN0), (0, 0, 1), Z_BUND - Z_BOLZEN0).fuse(
                zyl(R_ZAPFEN, (xs0, y_, Z_BUND - 0.01), (0, 0, 1), Z_KUL[1] + 0.3 - Z_BUND))
            out.append((f"Register_Leiste_{nm}_Bolzen_{i+1}", bol, "Stahl"))
            lag = zyl(R_LAGER, (xs0, y_, Z_KUL[0]), (0, 0, 1), 1.0).cut(zyl(R_ZAPFEN + 0.01, (xs0, y_, Z_KUL[0] - 1), (0, 0, 1), 3))
            out.append((f"Register_Leiste_{nm}_Lager_{i+1}", lag, "Stahl"))
        # Fuehrungen der Leiste an beiden Enden (Tasche haelt die Leiste in Y, laesst sie in X laufen)
        gx = (bx[0] + 0.7, bx[1] - 0.5) if nm == "B" else (ax[0] + 0.5, ax[1] - 0.5)
        for nm2, (y0_, y1_, p0, p1) in (("hinten", (max(ly0 - 2.0, 47.3), ly0 + 3.0, ly0 - 0.2, ly0 + 3.2)), ("vorne", (ly1 - 3.0, ly1 + 2.0, ly1 - 3.2, ly1 + 0.2))):
            f_ = box(gx[0], gx[1], y0_, y1_, 5.6, Z_KUL[0] - 0.3).cut(box(gx[0] - 1, gx[1] + 1, p0, p1, Z_LEI[0] - 0.2, Z_LEI[1] + 0.2))
            out.append((f"Register_Fuehrung_Leiste_{nm}_{nm2}", f_, "POM"))

        # Kulissenblech: Nuten aus der Bewegung (Bolzen X ueber th, Blech Y ueber th), Lage bei th0
        kx0 = bx if nm == "B" else ax
        nuten, n_ = [], 400
        ths = [TH_MIN + (TH_MAX - TH_MIN) * i / n_ for i in range(n_ + 1)]
        mx = 0.0
        for y_ in ys:
            pts = []
            for th in ths:
                a_, b_ = verlauf(G, th)
                x_ = (sb + b_) if nm == "B" else (sa + a_)
                pts.append((x_, y_ - (yd(th, s_) - yd(th0, s_))))
            for (x1_, y1_), (x2_, y2_) in zip(pts, pts[1:]):
                if abs(y2_ - y1_) > 1e-9: mx = max(mx, math.degrees(math.atan(abs(x2_ - x1_) / abs(y2_ - y1_))))
            nuten.append(LineString(pts).buffer(NUT_B / 2, quad_segs=8))
        steil[nm] = mx
        ys_all = [p_[1] for nu in nuten for p_ in nu.exterior.coords]
        yst = yd(th0, s_)
        ky0 = min(min(ys_all) - RAND_KUL, yst - 3.0); ky1 = max(ys_all) + RAND_KUL
        kul = sbox(kx0[0], ky0, kx0[1], ky1).difference(unary_union(nuten))
        s_kul = xy(kul, *Z_KUL).fuse(zyl(D_STIFT / 2, (xk[nm], yst, Z_KUL[1] - 0.01), (0, 0, 1), Z_WH[1] + 0.6 - Z_KUL[1]))
        out.append((f"Register_Kulisse_{nm}", s_kul, "Messing"))
        KIN[nm] = dict(ky0=ky0, ky1=ky1, kx=kx0)
        # Fuehrungsschienen an den Blechkanten (Winkel mit Auflage und Niederhalter), nur ueber dem Bodenleder (Y >= 47,5)
        yv = B - RI
        aussen = (RI, kx0[0]) if nm == "B" else (kx0[1], L - RI)
        innen_frei = (kx0[1], kx0[1] + 3.6) if nm == "B" else (kx0[0] - 3.6, kx0[0])
        for nm2, (xa, xb), (yy0, yy1), inn in (("aussen", aussen, (47.5, yv - 0.5), False), ("innen", innen_frei, (47.5, 115.5), True)):
            if nm == "B":
                wand = (xa, xb - 0.1) if not inn else (xa + 0.3, xb)
                led = (xb - 0.1, xb + 0.6) if not inn else (xa - 0.4, xa + 0.3)
            else:
                wand = (xa + 0.3, xb) if not inn else (xa, xb - 0.3)
                led = (xa - 0.4, xa + 0.3) if not inn else (xb - 0.3, xb + 0.4)
            f_ = box(*wand, yy0, yy1, 5.6, Z_KUL[1] + 1.0)
            f_ = f_.fuse(box(*led, yy0, yy1, Z_BUND, Z_KUL[0] - 0.1)).fuse(box(min(wand[0], led[0]), max(wand[1], led[1]), yy0, yy1, Z_KUL[1] + 0.2, Z_KUL[1] + 1.0))
            out.append((f"Register_Fuehrung_Kulisse_{nm}_{nm2}", f_, "POM"))

    KIN.update(XM=XM, piv=piv, G=G, sa=sa, sb=sb)
    print(f"   Registerhebel: Welle X {XM:.1f} Z {Z_W:.1f} durch die Rueckwand, Hebel {L_HEB:.0f} mm, Rasten bei "
          + " / ".join(f"{t:+.1f}" for t in RASTEN) + " Grad; Kurbel R" + f"{R_KUR:g}, Querschieber-Weg {hub_qs:.1f} mm, "
          f"Winkelhebel {L1:g}/{LX:g} (Drehpunkte X {piv['B']:.1f} / {piv['A']:.1f}), Kulissenweg {abs(yd(TH_MAX,1)-yd(TH_MIN,1)):.1f} mm, "
          f"Nutwinkel max B {steil['B']:.0f} / A {steil['A']:.0f} Grad; Lager 681 an den Leistenbolzen")
    print(f"   Kulisse B X {bx[0]:.1f}..{bx[1]:.1f} Y {KIN['B']['ky0']:.1f}..{KIN['B']['ky1']:.1f}; "
          f"Kulisse A X {ax[0]:.1f}..{ax[1]:.1f} Y {KIN['A']['ky0']:.1f}..{KIN['A']['ky1']:.1f} (bei Rast 1)")
    return out, schnitte


def _lage(n_, s_, th):
    """Teil n_ in der Hebelstellung th (Ausgangslage im Modell: Rast 1)."""
    import cadquery as cq
    V = cq.Vector
    th0, XM, G = TH0, KIN["XM"], KIN["G"]
    if n_.startswith("Registerhebel") or n_ == "Register_Kurbel":
        if n_ in ("Registerhebel_Buchse", "Registerhebel_Rastblech"): return None
        return s_.rotate(V(XM, 0, Z_W), V(XM, 1, Z_W), -(th - th0))
    if n_ == "Register_Querschieber": return s_.translate(V(u_qs(th) - u_qs(th0), 0, 0))
    for nm in ("B", "A"):
        if n_ == f"Register_Winkelhebel_{nm}":
            P = KIN["piv"][nm]; return s_.rotate(V(P, PY, 0), V(P, PY, 1), phi(th) - phi(th0))
        if n_ == f"Register_Kulisse_{nm}":
            s = -1 if nm == "B" else 1; return s_.translate(V(0, yd(th, s) - yd(th0, s), 0))
        if n_.startswith(f"Register_Leiste_{nm}"):
            a, b = verlauf(G, th); a0, b0 = verlauf(G, th0)
            return s_.translate(V((b - b0) if nm == "B" else (a - a0), 0, 0))
    return None


def wege(INSTR, L, teile, schritt=2.0):
    """Alle bewegten Teile ueber den ganzen Hebelweg gegen die festen Teile und gegeneinander (Kurbel/Querschieber,
    Querschieber/Winkelhebel, Winkelhebel/Kulisse, Kulisse/Leistenbolzen und Lager). Liefert (Teil, Teil, mm3)."""
    n = int(math.ceil((TH_MAX - TH_MIN) / schritt))
    ths = [TH_MIN + (TH_MAX - TH_MIN) * i / n for i in range(n + 1)]
    bew = [(n_, s_) for n_, s_, f_ in teile if _lage(n_, s_, TH0) is not None]
    namen_bew = {n_ for n_, s_ in bew}
    feste = [(n_, s_, s_.BoundingBox()) for n_, s_, f_ in teile if n_ not in namen_bew and not n_.startswith("Registerschieber")]   # Schieber laufen mit den Bolzen
    def trifft(a, b):
        return not (a.xmax < b.xmin or b.xmax < a.xmin or a.ymax < b.ymin or b.ymax < a.ymin or a.zmax < b.zmin or b.zmax < a.zmin)
    paare = [("Register_Kurbel", "Register_Querschieber"), ("Register_Querschieber", "Register_Winkelhebel_B"),
             ("Register_Querschieber", "Register_Winkelhebel_A"), ("Register_Winkelhebel_B", "Register_Kulisse_B"),
             ("Register_Winkelhebel_A", "Register_Kulisse_A")]
    for nm in ("B", "A"):
        paare += [(f"Register_Kulisse_{nm}", n_) for n_ in namen_bew if n_.startswith(f"Register_Leiste_{nm}_")]
    koll = {}
    for th in ths:
        lage = {n_: _lage(n_, s_, th) for n_, s_ in bew}
        bb = {n_: s_.BoundingBox() for n_, s_ in lage.items()}
        for n_, s_ in lage.items():
            for nb, sb_, bbb in feste:
                if n_ == "Registerhebel" and nb == "Registerhebel_Rastblech": continue   # Raststift federt ueber die Rasten
                if not trifft(bb[n_], bbb): continue
                try: v_ = s_.intersect(sb_).Volume()
                except Exception: v_ = -1.0
                if v_ > 0.5 or v_ < 0: koll[(n_ + " (Weg)", nb)] = max(koll.get((n_ + " (Weg)", nb), 0.0), round(v_, 1))
        for a_, b_ in paare:
            if a_ not in lage or b_ not in lage or not trifft(bb[a_], bb[b_]): continue
            try: v_ = lage[a_].intersect(lage[b_]).Volume()
            except Exception: v_ = -1.0
            if v_ > 0.05 or v_ < 0: koll[(a_ + " (Weg)", b_)] = max(koll.get((a_ + " (Weg)", b_), 0.0), round(v_, 2))
    print(f"   Registermechanik Wege: {len(bew)} bewegte Teile, {len(ths)} Stellungen geprueft, {len(koll)} Kollisionen")
    return [(a, b, v) for (a, b), v in koll.items()]
