# Betaetigung der Registerschieber mit EINEM Daumenhebel - Direktantrieb ueber Kulissen (28.11.2026, Johann)
#
# Aussen: Hebel (gekroepft) auf einer Welle durch die hintere Gehaeusewand (Rahmen_hinten), in der Mitte; Rastbogen mit
#         6 Kerben auf die schraege Griffstock-Abdeckung geschraubt, Raststift am Hebel; Hebel gerade (29.11.).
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
import math, os
from shapely.geometry import Point, Polygon, LineString, box as sbox
from shapely.ops import unary_union
from shapely.affinity import rotate as srot, translate as shtrans
import registerschieber as rs

FOLGE = [(0, 0), (1, 0), (1, 1), (0, 1), (0, 2), (1, 2)]      # (A-Index, B-Index) je Rast
SEITEN, ZWEI, NOCKEN_TIEFE = ("B", "A"), False, 2.0                               # 17.12.2026: Variante zwei (register_art) nur Seite A, 4 Rasten (registermechanik_zwei)
TH_END, UEBER = 25.0, 2.0                                       # erste/letzte Rast bei -/+25 Grad, Ueberweg
RAND, RAMPE = 0.04, 0.08                                        # Raststueck je Seite / weicher Uebergang (Anteil je Schritt)
Z_W = 31.5                                                      # Wellenhoehe
L_HEB, R_RAST = 80.0, 72.0                                      # Hebellaenge (Daumen), Radius der Rastkerben
T_HEB, T_RB, LUFT_DECKEL = 2.0, 1.5, 0.5                       # Hebel 2 mm, Rastbogen/Scheibe 1,5 mm, Luft
R_STIFT, Z_P2, R_GRIFF, R_RAST2 = 71.5, -75.0, 27.0, 22.0       # Stift am oberen Hebel, Drehpunkt Bedienhebel (Z), Griff, Rasten
D_SCHR, DK_SCHR, HK_SCHR = 1.4, 2.6, 1.0                        # Schrauben M1,4 (POM-Teile, Rastbogen)
D_KERN = 1.1                                                    # 02.12.2026: Kernloch M1,4 im POM-Unterteil (Gewinde von Hand)
D_HOLZ, DK_HOLZ, D_HOLZ_LOCH = 2.0, 3.8, 2.0                    # 02.12.2026: Senkkopf-Holzschraube 2,0 (Unterteil -> Diskantboden), Loch mit dem 2-mm-Fraeser
Z_HOLZ_SPITZE = 0.5                                             # Holzschraube 2,0 x 3,5: Spitze 0,5 mm ueber der Bodenunterseite (unter dem POM 2,8 mm Boden)
SENKUNGEN = {}                                                  # Senkungen je Unterteil (fuer den Fraesexport wieder gefuellt - Senkung von Hand)
VERST_LOECHER, SPAET, VERST_TASCHEN, SEIL_SEITEN = [], [], [], {}
FLACH = {}                                                      # 03.12.2026: ebene Blechteile (Umriss mit Loechern, Dicke, Werkstoff) fuer die Fraesdaten                                   # Loecher in Teilen, die erst nach hebel.py entstehen
D_WELLE, D_STIFT = 5.0, 3.0
# Kurbel / Querschieber
R_KUR = 19.0                                                    # Kurbelradius (Zapfen bei Z 12,5 in der Mitte)
Y_KUR = (6.5, 8.5); Y_QS = (15.0, 18.0); Z_QS = (10.0, 18.0)    # Kurbelarm, Querschieber (hinter den Schraubenkoepfen Y 9-14)
# Winkelhebel
PY = 33.0; L1 = 33.0 - 16.5; LX = 38.1 * 16.5 / 19.0            # Drehpunkt Y, Arm 1 (zum Querschieber, Y 16,5), Arm 2 (Uebersetzung 2,005)
Z_WH = (18.5, 20.0)                                             # Winkelhebel 1,5 mm
# 29.11. (Johann): Variante "Knick" - ein Hebel, Lager am Knick Rahmen/Abdeckung, Achse senkrecht zur Abdeckung,
# Rahmen aussen eingeschnitten, innen schraeg aufgedoppelt, Querschieber oben an der Rueckwand.
#   knick_a: Winkelhebel hoch (Z 28,5), lange Kulissenstifte;  knick_b: Winkelhebel unten, lange Stifte am Querschieber
REG_HEBEL = os.environ.get("REG_HEBEL", "zwei").strip().lower() or "zwei"
KNICK = REG_HEBEL in ("knick_a", "knick_b", "knick_c", "seil")
SEIL = REG_HEBEL == "seil"                                       # 03.12.2026 (Johann): Seilzug - Segmentscheibe statt Kurbel, je Seite Stufenrolle 1:2,
# Seil direkt an die Kulisse (Zug in der Kulissenmitte knapp ueber dem Blech), Seilkreis geschlossen (beide Richtungen zwangsgefuehrt)
R_SEG, R_SR, R_BR, RHO = 33.0, 5.0, 10.5, 2.5                    # Segment, Stufenrolle klein/gross, Umlenkrollen (Seilradius)
UEB = R_BR / R_SR
Z_SR, Z_SF, Z_SK, D_SEIL = 8.9, 9.9, 28.0, 0.6                   # Seilhoehen: Kulisse hinten/vorne, oberer Kreis (Segment, Querseil)
KOPPEL = REG_HEBEL == "knick_c"                                # 29.11. (Johann): wie knick_b, aber Kurbel -> Winkelhebel ueber zwei Kugelgelenkstangen
A_DK, B_DK = 5.13, 0.1944                                       # Abdeckung (aussen): Y = A + B*z, wird in aussen() nachgemessen
Z_PK, R_G, T_DOPP, D_KUR = 11.0, 105.0, 5.5, 6.0                # Lager (Z am Knick), Griffradius, Aufdoppelung, Kurbelabstand
# 29.11. (Johann): Mittelwelle D8 in eingeklebter Huelse 10/8, Enden M6 zweiflach (SW 5) fuer Hebel und Kurbel, je eine flache
# Mutter M6 (SW 12, 1,8 mm); gerader Fuehrungsbuegel parallel zur Daumenleiste statt Rastbogen, Rastkerben radial,
# Federdraht im Hebel, angeschraubter Kurbelknopf (steht ca. 10 mm ab)
D_WK, M_WK, SF_WK, D_HUE = 8.0, 6.0, 5.0, 10.0
SW_MU, T_MU = 12.0, 1.8
S_BG, B_BG, T_BG = 88.0, 6.0, 1.0                               # Buegel: Abstand von der Achse, Breite, Dicke (Messing)
B_KERBE, T_KERBE = 2.0, 0.35                                    # 08.12.: Rastnuten im Buegel = 2-mm-Fraeser (eine Bahn), Tiefe; durchgehend bis ueber den Rand
R_KN, D_KN, H_KN = 101.0, 7.0, 10.0                             # Knopf: Lage, Schaft-D, Hoehe ueber dem Hebel
D_S2, DK_S2, HK_S2 = 2.0, 3.8, 1.2                              # Schrauben M2 (Buegel)
if KNICK:
    R_KUR = 34.0
    TH_END = math.degrees(math.asin(19.0 * math.sin(math.radians(25.0)) / R_KUR))   # gleicher Querschieberweg wie bisher
    UEBER = TH_END * 2.0 / 25.0
    Y_QS, Z_QS = (4.7, 7.7), (34.0, 44.0)                       # Querschieber oben an der Rueckwand
    if REG_HEBEL == "knick_a": Z_WH = (28.5, 30.0)
if KOPPEL:
    L1 = 18.6                                                   # kurzer Schenkel bis Kugelmitte (gleicher Kulissenweg wie mit Kreuzschleife)
    # 29.11. (Johann): alles M3 - Kugelbolzen mit Sechskantbund SW5,5, Hals D3,5, Kugel D6, Gewinde M3 in Kurbel bzw. Winkelhebel;
    # Pfanne: Kugelgehaeuse D8,5, Schaft D5,5 mit M3-Innengewinde, Gewindestange M3
    H_KUG, R_KUG, R_HALS = 5.5, 3.0, 1.75                       # Kugelmitte 5,5 ueber der Auflage
    SW_KB, H_KB = 5.5, 2.0                                      # Sechskantbund
    R_PF, R_PFS, L_PFS, R_STG = 4.25, 2.75, 10.0, 1.5           # Pfannengehaeuse, Pfannenschaft (bis 10 mm ab Kugelmitte), Stange M3
    E_KUG = 5.0                                                 # Kurbel: zwei Kugelbolzen nebeneinander quer zum Arm (B links, A rechts)
# Leiste / Kulisse
Z_LEI = (4.65, 6.65); B_LEI = 5.6                               # Leiste (Verbindungsbuegel) Alu 2 mm (02.12.2026 Johann) (01.12.2026, vorher 1,5) direkt auf den Schieberlaschen, Bolzen eingepresst
Z_BUND = 6.65                                                   # Bolzen D3 bis Leistenoberkante, darueber Zapfen D1
Z_KUL = (6.75, 7.75)                                            # Kulissenblech Messing 1 mm direkt auf der Leiste (01.12.2026: auf die 2-mm-Leiste angehoben)
R_LAGER, R_ZAPFEN, NUT_B = 1.5, 0.5, 3.1                        # Kugellager 681 (3x1x1), Nutbreite
R_LAGER_S, R_ZAPFEN_S, H_LAGER_S = 2.5, 1.0, 2.0                # 03.12.2026 (Johann): Kulissen-/Querschieberstift im Winkelhebel mit Lager 682 (2x5x2), Stift D2
Z_BOLZEN0 = 2.55                                                # 02.12.2026 abends: Passstift D1 (Z 2,55-7,85): unten zwei Lager im POM-Langloch/Schieberschlitz, Leiste (eingepresst), oben Lager in der Kulisse (Z 6,75-7,75)
D_PASS, L_PASS = 1.0, 5.3                                       # 02.12.2026 abends: kein Bodenleder -> Passstift D1 x 5,3 (Z 2,55-7,85); unten zwei, oben ein Kugellager 681
Z_LAGER_U = (2.6, 4.6)                                          # 02.12.2026 abends: zwei Lager 681 (3x1x1) uebereinander: unten im POM-Langloch, oben im 3-mm-Rastschlitz des Schiebers
B_LANG = 3.0                                                    # 02.12.2026 (Johann): Langloch 3 mm breit
# Lagerstapel unten: zwei 681 uebereinander, Z 2,6-4,0 im Langloch (durch die 1,2-mm-Platte, 0,25 in den Boden), 4,0-4,6 im 3-mm-Rastschlitz des Schiebers (Schieber 0,6 + Langloch = 2 mm)
Z_TR0, Z_TR1 = 2.8, 4.0                                         # 02.12.2026 abends (Johann): kein Bodenleder; 4-mm-POM -> Platte 1,2 mm in den Boden eingelassen, oben buendig (Unterteil 2,8-6,7 = 3,9 mm)
RAND_KUL = 1.45                                                 # Steg ausserhalb der Nuten
Z_TEIL = Z_KUL[0] - 0.05                                        # 01.12.2026: Trennebene Unterteil / Halterungen (Unterkante Kulisse)
Z_VERST = Z_KUL[0] - 0.2                                        # 03.12.2026 (Johann): Verstaerkungsleiste auf ganzer Laenge bis 0,2 unter die Kulissen
KUR_AB = False
if KOPPEL:                                                       # 03.12.2026 abends (Johann): Winkelhebel flach knapp ueber den Kulissen,
    Z_WH = (round(Z_KUL[1] + 1.25, 2), round(Z_KUL[1] + 3.25, 2))      # Lager unten (Z 11), Kurbel R34 nach oben, Schenkel 18,6/33 wie zuerst;
                                                                    # Koppelstangen schraeg nach oben zur Kurbel
if KOPPEL and os.environ.get("REG_Z_PK"):
    # 03.12.2026 (Johann): Lager des Hebels weiter Richtung Balg (Aufdoppelung innen hoeher), Kurbel zeigt nach unten,
    # Koppelstangen knapp ueber der Verstaerkungsleiste, Winkelhebel knapp ueber Kulisse und Halterungslippe.
    # Knopf und Fuehrungsbuegel bleiben an der Daumenleiste (Radien um die Verschiebung laenger), gleicher Daumenweg.
    Z_PK0, R_KN0 = Z_PK, R_KN
    Z_PK = float(os.environ["REG_Z_PK"])
    _k = math.sqrt(1 + B_DK * B_DK)
    DS_PK = (Z_PK - Z_PK0) * _k
    R_G, R_KN, S_BG = R_G + DS_PK, R_KN + DS_PK, S_BG + DS_PK
    KUR_AB = True
    Z_WH = (round(Z_KUL[1] + 1.25, 2), round(Z_KUL[1] + 2.75, 2))      # Halterungslippe bis Z_KUL[1] + 1,0
    _u_alt = 19.0 * math.sin(math.radians(25.0))                    # Kugelweg bisher (Kurbel R34, Schenkel 18,6)
    _th_alt = math.degrees(math.asin(_u_alt / 34.0))
    TH_END = math.degrees(math.asin(math.sin(math.radians(_th_alt)) * R_KN0 / R_KN))
    UEBER = TH_END * 2.0 / 25.0
    Z_KUG_K = Z_WH[1] + H_KUG - 3.0                                   # Kurbelkugel 3 mm tiefer als die Winkelhebelkugel
    R_KUR = round((Z_PK - (D_KUR + 2.0 + H_KUG) * B_DK / _k - Z_KUG_K) * _k, 1)
    L1 = round(18.6 * R_KUR * math.sin(math.radians(TH_END)) / _u_alt, 2)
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


def _schraube(cq, x, y, ztop, zbot, versenkt):
    """Schraube M1,4 senkrecht von oben: (Schraube, Werkzeug fuer das Teil, Werkzeug fuer den Untergrund)."""
    V = cq.Vector
    zk = ztop - HK_SCHR if versenkt else ztop
    sch = cq.Solid.makeCylinder(D_SCHR / 2, zk - zbot + 0.01, V(x, y, zbot)).fuse(cq.Solid.makeCylinder(DK_SCHR / 2, HK_SCHR - 0.05, V(x, y, zk)))
    wz = cq.Solid.makeCylinder(D_SCHR / 2 + 0.05, ztop - zbot + 2, V(x, y, zbot - 1))
    if versenkt: wz = wz.fuse(cq.Solid.makeCylinder(DK_SCHR / 2 + 0.1, HK_SCHR + 2, V(x, y, zk - 0.1)))
    return sch, wz, cq.Solid.makeCylinder(D_SCHR / 2 + 0.05, ztop - zbot + 2, V(x, y, zbot - 1))


def _stift_lager(cq, x, y, z0, z1):
    """Senkrechter Stift von z0 bis z1: D3, im Winkelhebel (Z_WH) Zapfen D2 mit Kugellager 682 (2x5x2) (03.12.2026, vorher 681)."""
    V = cq.Vector
    za, zb = Z_WH[0] - 0.3, Z_WH[1] + 0.3
    teile_ = []
    lo, hi = min(z0, z1), max(z0, z1)
    if za > lo: teile_.append(cq.Solid.makeCylinder(D_STIFT / 2, min(za, hi) - lo, V(x, y, lo)))
    if hi > zb: teile_.append(cq.Solid.makeCylinder(D_STIFT / 2, hi - max(zb, lo), V(x, y, max(zb, lo))))
    teile_.append(cq.Solid.makeCylinder(R_ZAPFEN_S, min(hi, zb) - max(lo, za) + 0.02, V(x, y, max(lo, za) - 0.01)))
    zm = (Z_WH[0] + Z_WH[1]) / 2
    teile_.append(cq.Solid.makeCylinder(R_LAGER_S, H_LAGER_S, V(x, y, zm - H_LAGER_S / 2)).cut(cq.Solid.makeCylinder(R_ZAPFEN_S + 0.01, 4.0, V(x, y, zm - 2.0))))
    s_ = teile_[0]
    for t_ in teile_[1:]: s_ = s_.fuse(t_)
    return s_


def _kugelbolzen(cq, km, ax, t_gew):
    """Kugelbolzen M3: Gewinde t_gew tief ins Teil, Sechskantbund SW5,5, Hals, Kugel D6 (Kugelmitte km, Achse ax nach aussen)."""
    V = cq.Vector
    fl = km - ax * H_KUG                                                     # Auflageflaeche
    xd = ax.cross(V(0, 0, 1)) if abs(ax.z) < 0.9 else V(1, 0, 0)
    pl = cq.Plane(origin=fl, xDir=xd.normalized(), normal=ax)
    kb = cq.Solid.makeCylinder(1.5, t_gew + 0.01, fl - ax * t_gew, ax)
    kb = kb.fuse(cq.Workplane(pl).polygon(6, SW_KB / math.cos(math.radians(30))).extrude(H_KB).val())
    kb = kb.fuse(cq.Solid.makeCylinder(R_HALS, H_KUG - H_KB + 0.01, fl + ax * (H_KB - 0.01), ax))
    return kb.fuse(cq.Solid.makeSphere(R_KUG, km, angleDegrees1=-90, angleDegrees2=90))


def _pfanne(cq, c, d, ax):
    """Kugelpfanne um die Kugel c, Schaft in Richtung d (zur Stange), Hals-Oeffnung gegen ax (Bolzenachse)."""
    pf = cq.Solid.makeSphere(R_PF, c, angleDegrees1=-90, angleDegrees2=90).fuse(cq.Solid.makeCylinder(R_PFS, L_PFS - 2.0, c + d * 2.0, d))
    pf = pf.cut(cq.Solid.makeSphere(R_KUG + 0.05, c, angleDegrees1=-90, angleDegrees2=90))
    pf = pf.cut(cq.Solid.makeCylinder(2.6, 8.0, c, ax * -1))                 # Oeffnung fuer den Hals
    return pf.cut(cq.Solid.makeCylinder(R_STG, L_PFS, c + d * 5.0, d))       # M3-Innengewinde


def u_qs(th): return R_KUR * math.sin(math.radians(th))                     # Querschieber X
def _phi_q(th): return math.degrees(math.atan(u_qs(th) / L1))                 # Winkelhebel (CCW +), Kreuzschleife


def _kug_k(th, nm="B"):
    """Kugelmitte am Kurbelkopf (Variante knick_c) bei Hebelwinkel th; Kugel B links (-x), A rechts (+x) neben der Armmitte."""
    XM = KIN["XM"]; k_ = math.sqrt(1 + B_DK * B_DK)
    n_ = (0.0, 1.0 / k_, -B_DK / k_); u_ = (0.0, B_DK / k_, 1.0 / k_)
    d_ = D_KUR + 2.0 + H_KUG; t_ = math.radians(th); e_ = -E_KUG if nm == "B" else E_KUG
    r_ = -R_KUR if KUR_AB else R_KUR                                                # 03.12.: Kurbel nach unten
    lx = e_ * math.cos(t_) + r_ * math.sin(t_); ls = -e_ * math.sin(t_) + r_ * math.cos(t_)     # wie drehe(): rechtsdrehend
    return (XM + lx, A_DK + B_DK * Z_PK + n_[1] * d_ + u_[1] * ls, Z_PK + n_[2] * d_ + u_[2] * ls)


def _kug_w(nm, ph):
    f_ = math.radians(ph)
    return (KIN["piv"][nm] + L1 * math.sin(f_), PY - L1 * math.cos(f_), Z_WH[1] + H_KUG)


_PHI_CACHE = {}
def _phi_k(th, nm):
    """Winkelhebelwinkel aus der Koppelstange (Laenge aus der Mittellage th = 0, phi = 0)."""
    key = (round(th, 6), nm, KIN["XM"], KIN["piv"][nm])
    if key in _PHI_CACHE: return _PHI_CACHE[key]
    def dist(a, b): return math.sqrt(sum((p - q) ** 2 for p, q in zip(a, b)))
    lr = dist(_kug_w(nm, 0.0), _kug_k(0.0, nm)); T = _kug_k(th, nm)
    lo, hi = -60.0, 60.0
    flo = dist(_kug_w(nm, lo), T) - lr
    for _ in range(80):
        mi = (lo + hi) / 2; fm = dist(_kug_w(nm, mi), T) - lr
        if (fm > 0) == (flo > 0): lo, flo = mi, fm
        else: hi = mi
    _PHI_CACHE[key] = (lo + hi) / 2
    return _PHI_CACHE[key]


def phi(th, nm="B"): return _phi_k(th, nm) if KOPPEL else _phi_q(th)
def yd(th, s):                                                                # Kulissen-Antriebsstift Y (B: s=-1, A: s=+1)
    if SEIL: return PY + s * UEB * R_SEG * math.radians(th)                    # Seil: linear im Winkel
    if KOPPEL: return PY + s * LX * math.tan(math.radians(_phi_k(th, "B" if s < 0 else "A")))
    return PY + s * LX * u_qs(th) / L1


def teile(INSTR, L, RI, B, box):
    if rs.art(INSTR) == "zwei":                                  # 17.12.2026 (Johann): einseitige Mechanik, zwei Leisten, eine Kulisse
        import registermechanik_zwei as _z, sys as _sys
        return _z.teile3d(_sys.modules[__name__], INSTR, L, RI, B, box)
    import cadquery as cq
    V = cq.Vector
    SENKUNGEN.clear()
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

    # ---- aussen (Hebel, Abstandsbuchse, Rastbogen, Welle) erst in aussen(), wenn die Griffstock-Abdeckung steht
    VERST_LOECHER.clear(); SPAET.clear(); VERST_TASCHEN.clear(); SEIL_SEITEN.clear(); FLACH.clear()

    # ---- Welle mit Buchse durch die Rueckwand, innen Kurbel mit Zapfen
    if not KNICK:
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
    KIN.update(XM=XM, piv=piv)

    # ---- Bereich, den die Schieberlaschen ueberstreichen (Z 5,0-5,5): Schrauben in den Boden muessen daneben liegen
    _sw = []
    for s_u, Ap_, Bp_, sa_, sb_ in U:
        for P_, rr in ((Ap_, RA), (Bp_, RB)):
            for k_ in range(int((max(rr) - min(rr)) / 0.5) + 1):
                _sw.append(shtrans(P_, xoff=min(rr) + k_ * 0.5))
    SWEEP = unary_union(_sw).buffer(0.3)
    def frei(x_, y_, y_lo, y_hi):
        for d_ in [0.0] + [v * s_ for v in [0.25 * i for i in range(1, 200)] for s_ in (1, -1)]:
            if y_lo <= y_ + d_ <= y_hi and not SWEEP.intersects(Point(x_, y_ + d_).buffer(DK_SCHR / 2)):
                return y_ + d_
        return None

    # ---- Querschieber (Kreuzschleife) mit Fuehrungen auf der Verstaerkungsleiste (entfaellt bei knick_c: Koppelstangen)
    u0 = u_qs(th0)
    hub_qs = u_qs(TH_MAX) - u_qs(TH_MIN)
    if not KOPPEL and not SEIL:
        qs = box(piv["B"] - 5.0 + u0, piv["A"] + 5.0 + u0, *Y_QS, *Z_QS)
        if KNICK:
            kx = XM + u0
            k_ = math.sqrt(1 + B_DK * B_DK); P_ = (A_DK + B_DK * Z_PK, Z_PK)          # Lager (Y, Z) auf der Abdeckungsebene
            def stift_z(t, y_):                                    # Z des Kurbelstifts (Achse ~Y) bei Y = y_
                c_ = math.cos(math.radians(t))
                y0_ = P_[0] + (R_KUR * c_ * B_DK + D_KUR) / k_; z0_ = P_[1] + (R_KUR * c_ - D_KUR * B_DK) / k_
                return z0_ + (y0_ - y_) * B_DK
            pz_ = [stift_z(t, y_) for t in (TH_MIN, 0.0, TH_MAX) for y_ in Y_QS]
        else:
            pz_ = [Z_W - R_KUR * math.cos(math.radians(t)) for t in (TH_MIN, 0.0, TH_MAX)]
        qs = qs.cut(box(kx - D_STIFT / 2 - 0.05, kx + D_STIFT / 2 + 0.05, Y_QS[0] - 1, Y_QS[1] + 1, min(pz_) - D_STIFT / 2 - 0.3, max(pz_) + D_STIFT / 2 + 0.3))
        for nm in ("B", "A"):
            if KNICK:                                              # Arm vom Querschieber zur Winkelhebel-Ebene, Stift nach unten
                qs = qs.fuse(box(piv[nm] + u0 - 4.0, piv[nm] + u0 + 4.0, Y_QS[1] - 0.01, PY - L1 + 3.5, Z_QS[0], Z_QS[0] + 2.0))
                qs = qs.fuse(_stift_lager(cq, piv[nm] + u0, PY - L1, Z_WH[0] - 0.6, Z_QS[0] + 0.01))
            else:
                qs = qs.fuse(_stift_lager(cq, piv[nm] + u0, (Y_QS[0] + Y_QS[1]) / 2, Z_QS[1] - 0.01, Z_WH[1] + 0.6))
        out.append(("Register_Querschieber", qs, "Stahl"))
        for i, xg in enumerate((XM - 40.0, XM + 40.0) if KNICK else ()):   # Fuehrungen an der Rueckwand, je 2 Schrauben in den Rahmen
            f_ = box(xg - 5, xg + 5, RI, Y_QS[1] + 1.0, Z_QS[0] - 2.5, Z_QS[1] + 2.5)
            f_ = f_.cut(box(xg - 6, xg + 6, RI - 1, Y_QS[1] + 0.1, Z_QS[0] - 0.1, Z_QS[1] + 0.1))
            for j, zs_ in enumerate((Z_QS[0] - 1.3, Z_QS[1] + 1.3)):
                ye_ = Y_QS[1] + 1.0
                sch = zyl(D_SCHR / 2, (xg, ye_ - HK_SCHR, zs_), (0, -1, 0), ye_ - HK_SCHR - RI + 3.5).fuse(zyl(DK_SCHR / 2, (xg, ye_, zs_), (0, -1, 0), HK_SCHR))
                f_ = f_.cut(zyl(DK_SCHR / 2 + 0.1, (xg, ye_ + 0.1, zs_), (0, -1, 0), HK_SCHR + 0.2)).cut(zyl(D_SCHR / 2 + 0.05, (xg, ye_ + 1, zs_), (0, -1, 0), 10))
                schnitte.append(("Rahmen_hinten", zyl(D_SCHR / 2 + 0.05, (xg, RI + 1.0, zs_), (0, -1, 0), 5)))
                out.append((f"Register_Schraube_Querschieberfuehrung_{i+1}_{j+1}", sch, "Stahl"))
            out.append((f"Register_Fuehrung_Querschieber_{i+1}", f_, "POM"))
        for i, xg in enumerate(() if KNICK else (XM - 40.0, XM + 40.0)):
            f_ = box(xg - 4, xg + 4, Y_QS[0] - 1.0, Y_QS[1] + 1.0, Z_QS[0] - 1.0, Z_QS[1] + 1.0)
            f_ = f_.cut(box(xg - 5, xg + 5, Y_QS[0] - 0.1, Y_QS[1] + 0.1, Z_QS[0] - 0.1, Z_QS[1] + 0.1))
            f_ = f_.fuse(box(xg - 4, xg + 4, Y_QS[1] + 1.0, Y_QS[1] + 5.5, Z_QS[0] - 1.0, Z_QS[0] + 0.5))     # Fuss neben dem Querschieber
            for j, xs_ in enumerate((xg - 2.2, xg + 2.2)):
                sch, wz, wu = _schraube(cq, xs_, Y_QS[1] + 3.25, Z_QS[0] + 0.5 + HK_SCHR, 9.0 - 4.0, False)
                f_ = f_.cut(wz); VERST_LOECHER.append(wu)
                out.append((f"Register_Schraube_Querschieberfuehrung_{i+1}_{j+1}", sch, "Stahl"))
            out.append((f"Register_Fuehrung_Querschieber_{i+1}", f_, "POM"))

    # ---- je Seite: Winkelhebel, Leiste mit Bolzen und Lagern, Kulissenblech, Fuehrungen
    steil = {}
    for nm in ("B", "A"):
        s_ = sgn[nm]; P = (piv[nm], PY)
        if not SEIL:
            # Winkelhebel (Arm 1 nach -Y zum Querschieber, Arm 2 nach -X (B) bzw. +X (A) zur Kulisse)
            d2 = -1 if nm == "B" else 1
            phmax = max(abs(phi(TH_MIN, nm)), abs(phi(TH_MAX, nm)))
            rmin2, rmax2 = LX - R_LAGER_S - 0.5, LX / math.cos(math.radians(phmax)) + R_LAGER_S + 0.5
            B_ARM = R_LAGER_S + 2.0                                      # 03.12.: Armbreite fuer das Lager 682; 08.12. (Johann): beide Arme 9 mm
            rmin1, rmax1 = L1 - 1.6, (L1 + 1.6 if KOPPEL else L1 / math.cos(math.radians(phmax)) + 1.6)
            wh = unary_union([Point(*P).buffer(5.0), sbox(P[0] - B_ARM, P[1] - rmax1 - 2.5, P[0] + B_ARM, P[1]),
                              sbox(min(P[0], P[0] + d2 * (rmax2 + 2.5)), P[1] - B_ARM, max(P[0], P[0] + d2 * (rmax2 + 2.5)), P[1] + B_ARM)])
            wh = wh.difference(Point(*P).buffer(2.0))                  # Loch fuer die Huelse (vernietet)
            if KOPPEL: wh = wh.difference(Point(P[0], P[1] - L1).buffer(1.5))          # Gewinde M3 fuer den Kugelbolzen
            else: wh = wh.difference(sbox(P[0] - R_LAGER_S - 0.05, P[1] - rmax1 - 1.0, P[0] + R_LAGER_S + 0.05, P[1] - rmin1 + 1.0))
            wh = wh.difference(sbox(min(P[0] + d2 * rmin2, P[0] + d2 * rmax2), P[1] - R_LAGER_S - 0.05,
                                    max(P[0] + d2 * rmin2, P[0] + d2 * rmax2), P[1] + R_LAGER_S + 0.05))
            FLACH[f"Register_Winkelhebel_{nm}"] = (wh.union(Point(P[0], P[1] - L1).buffer(1.5)).difference(Point(P[0], P[1] - L1).buffer(1.25)) if KOPPEL else wh, Z_WH[1] - Z_WH[0], "Messing")   # M3: Kernloch D2,5
            wh = srot(wh, phi(th0, nm), origin=P)
            s_wh = xy(wh, *Z_WH)
            if KOPPEL:                                             # Kugelbolzen M3 im kurzen Schenkel eingeschraubt (dreht mit dem Hebel)
                s_wh = s_wh.fuse(_kugelbolzen(cq, V(*_kug_w(nm, phi(th0, nm))), V(0, 0, 1), Z_WH[1] - Z_WH[0]))
            # 29.11. (Johann): abgesetzte Huelse, mit dem Winkelhebel vernietet; Achse im Lagerbock eingepresst, oben Sicherungsring
            hue = zyl(2.5, (P[0], P[1], Z_WH[0] - 0.9), (0, 0, 1), 0.91).fuse(zyl(2.0, (P[0], P[1], Z_WH[0]), (0, 0, 1), Z_WH[1] - Z_WH[0])) \
                .fuse(zyl(2.5, (P[0], P[1], Z_WH[1] - 0.01), (0, 0, 1), 0.41)).cut(zyl(D_STIFT / 2 + 0.05, (P[0], P[1], Z_WH[0] - 2), (0, 0, 1), 5))
            s_wh = s_wh.fuse(hue)
            out.append((f"Register_Winkelhebel_{nm}", s_wh, "Messing"))
            z_sr = Z_WH[1] + 0.5
            z_ach = 9.0 if Z_WH[0] - 1.0 - Z_VERST > 3.0 else 2.0      # 03.12.: Winkelhebel tief -> Achse durch die Leiste in den Boden
            ach = zyl(D_STIFT / 2, (P[0], P[1], z_ach), (0, 0, 1), z_sr + 0.9 - z_ach).cut(
                zyl(D_STIFT / 2 + 0.1, (P[0], P[1], z_sr), (0, 0, 1), 0.6).cut(zyl(1.15, (P[0], P[1], z_sr - 1), (0, 0, 1), 3)))   # Nut fuer den Ring
            out.append((f"Register_Winkelhebel_{nm}_Achse", ach, "Stahl"))
            out.append((f"Register_Winkelhebel_{nm}_Sicherungsring", zyl(3.2, (P[0], P[1], z_sr), (0, 0, 1), 0.6).cut(zyl(1.16, (P[0], P[1], z_sr - 1), (0, 0, 1), 3)), "Stahl"))
            if z_ach > 5.0:
                lb = zyl(4.0, (P[0], P[1], 9.0), (0, 0, 1), Z_WH[0] - 1.0 - 9.0).fuse(zyl(7.5, (P[0], P[1], 9.0), (0, 0, 1), 1.5))
                lb = lb.cut(zyl(D_STIFT / 2 + 0.05, (P[0], P[1], 8.0), (0, 0, 1), 40))
                for j, dx_ in enumerate((-5.75, 5.75)):
                    sch, wz, wu = _schraube(cq, P[0] + dx_, P[1], 10.5 + HK_SCHR, 9.0 - 4.0, False)
                    lb = lb.cut(wz); VERST_LOECHER.append(wu)
                    out.append((f"Register_Schraube_Lagerbock_{nm}_{j+1}", sch, "Stahl"))
                out.append((f"Register_Winkelhebel_{nm}_Lagerbock", lb, "POM"))
            else:                                                       # Achse in Leiste und Boden eingepresst, POM-Anlaufscheibe
                lb = zyl(4.0, (P[0], P[1], Z_VERST), (0, 0, 1), Z_WH[0] - 0.9 - Z_VERST).cut(zyl(D_STIFT / 2 + 0.05, (P[0], P[1], Z_VERST - 1), (0, 0, 1), 5))
                out.append((f"Register_Winkelhebel_{nm}_Anlaufscheibe", lb, "POM"))
                VERST_LOECHER.append(zyl(D_STIFT / 2, (P[0], P[1], 3.9), (0, 0, 1), Z_VERST - 3.9 + 0.5))
                schnitte.append(("Diskantboden", zyl(D_STIFT / 2, (P[0], P[1], z_ach), (0, 0, 1), 4.0 - z_ach + 0.1)))

        # Leiste mit Nietbolzen (unten D3 im Schieberschlitz, oben Zapfen D1 mit Lager 681)
        if nm == "B": xs0, ys = sb + RB[0], [s["ylo"] - 2.0 for s in S]
        else: xs0, ys = sa + RA[0], [s["ylo"] - 4.7 for s in S]
        ly0, ly1 = min(ys) - 4.5, max(ys) + 4.5
        # 29.11. (Johann): Leiste und Anschlaege ueber die Schieber hinaus (vorne und hinten 1 mm Luft zur Schieberkante),
        # damit Endfuehrungen und Schrauben neben den Schiebern liegen und die Schieber von oben einlegbar bleiben
        _yy = [b_ for su_, Ap_, Bp_, a_, bb_ in U for b_ in ((Bp_ if nm == "B" else Ap_).bounds[1], (Bp_ if nm == "B" else Ap_).bounds[3])]
        ly0, ly1 = min(ly0, min(_yy) - 1.0), max(ly1, max(_yy) + 1.0)
        lei = box(xs0 - B_LEI / 2, xs0 + B_LEI / 2, ly0, ly1, *Z_LEI)
        for y_ in ys: lei = lei.cut(zyl(D_PASS / 2, (xs0, y_, Z_LEI[0] - 1), (0, 0, 1), 5))      # Passstift eingepresst
        FLACH[f"Register_Leiste_{nm}"] = (sbox(xs0 - B_LEI / 2, ly0, xs0 + B_LEI / 2, ly1).difference(unary_union([Point(xs0, y_).buffer(D_PASS / 2) for y_ in ys])), Z_LEI[1] - Z_LEI[0], "Alu")
        out.append((f"Register_Leiste_{nm}", lei, "Alu"))
        hub = (max(RB) - min(RB)) if nm == "B" else (max(RA) - min(RA))
        xlo = (sb + min(RB)) if nm == "B" else (sa + min(RA))
        for i, y_ in enumerate(ys):
            bol = zyl(D_PASS / 2, (xs0, y_, Z_BOLZEN0), (0, 0, 1), L_PASS)
            out.append((f"Register_Leiste_{nm}_Passstift_{i+1}", bol, "Stahl"))
            lag = zyl(R_LAGER, (xs0, y_, Z_KUL[0]), (0, 0, 1), 1.0).cut(zyl(R_ZAPFEN + 0.01, (xs0, y_, Z_KUL[0] - 1), (0, 0, 1), 3))
            out.append((f"Register_Leiste_{nm}_Lager_{i+1}", lag, "Stahl"))
            for k_, z_ in enumerate((Z_LAGER_U[0], Z_LAGER_U[0] + 1.0)):
                lag_u = zyl(R_LAGER, (xs0, y_, z_ + 0.005), (0, 0, 1), 0.99).cut(zyl(R_ZAPFEN + 0.01, (xs0, y_, z_ - 1), (0, 0, 1), 3))
                out.append((f"Register_Leiste_{nm}_Lager_unten{k_ + 1}_{i+1}", lag_u, "Stahl"))
        # 29.11. (Johann): je Seite EIN POM-Traeger - Grundplatte (2 mm in den Boden eingelassen) mit Aussparungen fuer die
        # Schieberlaschen und Langloechern fuer die Bolzen, darauf die kurzen Endfuehrungen der Leiste und die langen
        # Kulissenschienen; vorne verlaengert und dort mit dem Boden verschraubt
        gx = (bx[0] + 0.7, bx[1] - 0.5) if nm == "B" else (ax[0] + 0.5, ax[1] - 0.5)
        ztop_f = Z_KUL[0] - 0.05                                     # Endfuehrungen oben offen, die Kulisse haelt die Leiste
        tr_teile, tr_flaeche, tr_wz, tr_schr, tr_halt, SCHR_HALT, ZAPFEN_N = [], [], [], [], [], {}, {}
        for nm2, (y0_, y1_, p0, p1) in (("hinten", (max(ly0 - 5.5, 47.3), ly0 + 3.0, ly0 - 0.2, ly0 + 3.2)), ("vorne", (ly1 - 3.0, ly1 + 5.5, ly1 - 3.2, ly1 + 0.2))):
            # 02.12.2026 (Johann): keine Endfuehrungen mehr - Platte eben, nur die Randfuehrungen; Leiste fuehren die Passstifte
            wand = (y0_, p0) if nm2 == "hinten" else (p1, y1_)
            if nm2 == "hinten" and wand[1] - wand[0] >= 3.2:
                tr_schr += [(gx[0] + 3.0, (wand[0] + wand[1]) / 2, Z_TR1, True, wand), (gx[1] - 3.0, (wand[0] + wand[1]) / 2, Z_TR1, True, wand)]
        y_vorn = ly1 + 12.0                                          # Verlaengerung nach vorne zum Verschrauben
        tr_schr += [(gx[0] + 3.0, ly1 + 8.75, Z_TR1, True, (ly1 + 6.5, y_vorn - 1.5)), (gx[1] - 3.0, ly1 + 8.75, Z_TR1, True, (ly1 + 6.5, y_vorn - 1.5))]
        tr_flaeche.append(sbox(gx[0] - 0.7, max(ly0 - 5.5, 47.3), gx[1] + 0.5, y_vorn))
        tr_lang = [sbox(xlo - B_LANG / 2, y_ - B_LANG / 2, xlo + hub + B_LANG / 2, y_ + B_LANG / 2) for y_ in ys]   # 02.12.: Langloch fuer das untere Lager 681
        y_fuehr_ende = ly0 + 3.6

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
        ky0 = min(min(ys_all) - RAND_KUL, yst - 3.0) if not SEIL else min(ys_all) - RAND_KUL; ky1 = max(ys_all) + RAND_KUL
        kul = sbox(kx0[0], ky0, kx0[1], ky1).difference(unary_union(nuten))
        if SEIL:                                                      # Seilmitnehmer am hinteren Blechende, in der Kulissenmitte
            s_kul = xy(kul, *Z_KUL).fuse(box(xk[nm] - 1.5, xk[nm] + 1.5, ky0, ky0 + 3.0, Z_KUL[1] - 0.01, Z_SF + 0.7))
            dys_ = [yd(t_, s_) - yd(th0, s_) for t_ in [TH_MIN + (TH_MAX - TH_MIN) * i / 60 for i in range(61)]]
            SEIL_SEITEN[nm] = dict(xk=xk[nm], kx=kx0, ky0=ky0, lo=ky0 + min(dys_), hi=ky0 + 3.0 + max(dys_))
        else:
            s_kul = xy(kul, *Z_KUL).fuse(_stift_lager(cq, xk[nm], yst, Z_KUL[1] - 0.01, Z_WH[1] + 0.6))
            FLACH[f"Register_Kulisse_{nm}"] = (kul.difference(Point(xk[nm], yst).buffer(R_ZAPFEN_S)), Z_KUL[1] - Z_KUL[0], "Messing")   # Stift D2 eingenietet
        out.append((f"Register_Kulisse_{nm}", s_kul, "Messing"))
        KIN[nm] = dict(ky0=ky0, ky1=ky1, kx=kx0)
        # Verstaerkungsleiste unter dem Kulissenlappen absenken (Tasche, Boden Z_KUL - 0,4)
        tz_ = Z_KUL[0] - 0.4
        VERST_TASCHEN.append(((kx0[0] - 0.5, RI, kx0[1] + 0.5, 47.5), tz_))
        VERST_LOECHER.append(box(kx0[0] - 0.5, kx0[1] + 0.5, RI - 1, 47.5, tz_, 9.5))
        # Fuehrungsschienen an den Blechkanten (Winkel mit Auflage und Niederhalter), nur ueber dem Bodenleder (Y >= 47,5)
        yv = B - RI
        aussen = (RI, kx0[0]) if nm == "B" else (kx0[1], L - RI)
        innen_frei = (kx0[1], kx0[1] + 3.6) if nm == "B" else (kx0[0] - 3.6, kx0[0])
        for nm2, (xa, xb), (yy0, yy1), inn in (("aussen", aussen, (47.5, yv - 0.5), False), ("innen", innen_frei, (y_fuehr_ende, 115.5), True)):
            if nm == "B":
                wand = (xa, xb - 0.1) if not inn else (xa + 0.3, xb)
                led = (xb - 0.1, xb + 0.6) if not inn else (xa - 0.4, xa + 0.3)
            else:
                wand = (xa + 0.3, xb) if not inn else (xa, xb - 0.3)
                led = (xa - 0.4, xa + 0.3) if not inn else (xb - 0.3, xb + 0.4)
            # 01.12.2026 (Johann): Traeger in der Hoehe geteilt, beide Teile aus 5-mm-POM nur von oben fraesbar.
            # Unterteil (mit dem Boden verklebt und verschraubt): Wand und Auflage bis Unterkante Kulisse, Auflage bis auf die
            # Grundplatte voll (keine Hinterschneidung); danach Schieber und Kulissenblech von oben einlegen.
            # Halterung (Niederhalter): Wand ab Unterkante Kulisse mit Lippe ueber dem Blech, mit zwei Zapfen im Unterteil
            # verrastet und mit den Schrauben dieser Schiene festgeschraubt (Fraesen von der Unterseite her).
            f_ = box(*wand, yy0, yy1, Z_TR1 - 0.01, Z_TEIL)
            for ya_, yb_ in ((yy0, ly0 - 0.5), (ly1 + 0.5, yy1)):        # Auflage nur ausserhalb der Leiste (dort traegt die Leiste)
                if yb_ - ya_ > 1.0: f_ = f_.fuse(box(*led, ya_, yb_, Z_TR1 - 0.01, Z_KUL[0] - 0.05))
            tr_flaeche.append(sbox(min(wand[0], led[0]), yy0, max(wand[1], led[1]), yy1))
            # Halterung je Schiene als ein Stueck: sie wird erst nach dem Einlegen der Schieber und des Kulissenblechs
            # aufgesetzt und liegt ganz ueber der Leiste (ab Z_TEIL) -> die Laschengassen muessen nur im Unterteil offen sein.
            # Feder/Nut und Schrauben nur dort, wo das Unterteil steht (ausserhalb der Gassen).
            x0h_, x1h_ = min(wand[0], led[0]), max(wand[1], led[1])
            xz_ = (wand[0] + wand[1]) / 2
            xw = xz_ if wand[1] - wand[0] < 3.0 else (wand[0] + 1.6 if (nm == "B") != inn else wand[1] - 1.6)
            gasse_ = SWEEP.buffer(0.5)
            hal = box(*wand, yy0, yy1, Z_TEIL, Z_KUL[1] + 1.0).fuse(box(x0h_, x1h_, yy0, yy1, Z_KUL[1] + 0.2, Z_KUL[1] + 1.0))
            # Verrastung als Laengsnut (Johann 01.12.2026): Nut 1,5 breit x 1,1 tief im Unterteil (mit dem 1,5-mm-Fraeser),
            # Feder 1,4 breit x 1,0 hoch an der Halterung; nur wo das Unterteil steht (nicht ueber den Laschengassen),
            # Feder je Ende 0,8 kuerzer (runde Nutenden des Fraesers)
            NB_ = float(os.environ.get("REG_NUT_B", "1.5"))
            st_ = sbox(xz_ - NB_ / 2, yy0 + 1.0, xz_ + NB_ / 2, yy1 - 1.0).difference(gasse_.buffer(0.3))
            zap_ = []
            for g_ in (getattr(st_, "geoms", None) or [st_]):
                if g_.is_empty or g_.geom_type != "Polygon": continue
                ya_, yb_ = g_.bounds[1], g_.bounds[3]
                if yb_ - ya_ < 4.0: continue
                f_ = f_.cut(box(xz_ - NB_ / 2, xz_ + NB_ / 2, ya_, yb_, Z_TEIL - 1.1, Z_TEIL + 0.01))
                hal = hal.fuse(box(xz_ - NB_ / 2 + 0.05, xz_ + NB_ / 2 - 0.05, ya_ + 0.8, yb_ - 0.8, Z_TEIL - 1.0, Z_TEIL + 0.01))
                zap_.append(round(yb_ - ya_ - 1.6, 1))
            n_s = max(2, int((yy1 - yy0) // 35.0) + 1)
            for j in range(n_s):
                tr_schr.append((xw, yy0 + 4.5 + (yy1 - yy0 - 9.0) * j / (n_s - 1), Z_KUL[1] + 1.0 + HK_SCHR, False, (yy0 + 3.0, yy1 - 3.0)))
            tr_halt.append((nm2, hal, yy0, yy1)); ZAPFEN_N[nm2] = zap_
            tr_teile.append(f_)
        # Traeger zusammensetzen: Grundplatte + Endfuehrungen + Schienen, Aussparungen, Schrauben, Tasche im Boden
        fl = unary_union(tr_flaeche).intersection(sbox(RI, 0, L - RI, B - RI))
        tr = xy(fl, Z_TR0, Z_TR1)
        for t_ in tr_teile: tr = tr.fuse(t_)
        # 29.11. (Johann): ueber dem ganzen Laschenweg (Ruhelage bis ganz ausgefahren) oben offen -> Schieber von oben einlegbar,
        # auch wenn der Traeger schon verschraubt ist; die Laschen laufen in einer nach oben offenen Gasse (0,5 mm Luft je Seite)
        kanal = SWEEP.buffer(0.5).intersection(fl.buffer(1.0)); KANAL_WZ = None
        if not kanal.is_empty:
            for g_ in (getattr(kanal, "geoms", None) or [kanal]):
                if g_.area > 0.01:
                    w_ = xy(g_, Z_TR1, Z_KUL[1] + 3.0); tr = tr.cut(w_)
                    KANAL_WZ = w_ if KANAL_WZ is None else KANAL_WZ.fuse(w_)
        if Z_BOLZEN0 < Z_TR1 + 0.2:                                  # Langloecher nur, wenn die Passstifte unter die Plattenoberkante reichen
            for g_ in tr_lang:
                tr = tr.cut(xy(g_, Z_LAGER_U[0] - 0.5, Z_TR1 + 0.5))   # durch die Platte
                if Z_LAGER_U[0] - 0.05 < Z_TR0: schnitte.append(("Diskantboden", xy(g_, Z_LAGER_U[0] - 0.05, Z_TR0 + 0.01)))   # Rest der Nut im Boden
        n_ok = 0; n_holz = 0
        # 02.12.2026 (Johann): Unterteil mit 4 Senkkopf-Holzschrauben in den Diskantboden (Loch D2 mit dem 2-mm-Fraeser,
        # Senkung von Hand); Halterungsschrauben M1,4 greifen in ein Metallgewinde im Unterteil (Kernloch D1,1), nicht in den Boden
        pl_schr = []
        for (xs_, ys_, zt_, vs_, (lo_, hi_)) in tr_schr:
            if zt_ != Z_TR1: continue
            ys_ = frei(xs_, ys_, lo_, hi_)
            if ys_ is None or any(g_.buffer(DK_HOLZ / 2 + 0.5).intersects(Point(xs_, ys_)) for g_ in tr_lang): continue
            if not tr_flaeche[0].intersection(fl).buffer(-(DK_HOLZ / 2 + 0.6)).contains(Point(xs_, ys_)): continue   # Senkung ganz in der Platte
            if SWEEP.buffer(DK_HOLZ / 2 + 0.3).contains(Point(xs_, ys_)): continue
            pl_schr.append((xs_, ys_))
        if len(pl_schr) < 4:                                           # fehlende Holzschrauben auf freier Platte (nicht im Schieberweg)
            wand_ = unary_union(tr_flaeche[1:]) if len(tr_flaeche) > 1 else Polygon()
            frei_ = tr_flaeche[0].intersection(fl).buffer(-(DK_HOLZ / 2 + 0.6)).difference(SWEEP.buffer(DK_HOLZ / 2 + 0.5)).difference(
                wand_.buffer(DK_HOLZ / 2 + 0.3)).difference(unary_union(tr_lang).buffer(DK_HOLZ / 2 + 0.8))
            for p_ in pl_schr: frei_ = frei_.difference(Point(p_).buffer(8.0))
            while len(pl_schr) < 4 and not frei_.is_empty:
                kp_ = [c_ for g_ in (getattr(frei_, "geoms", None) or [frei_]) for c_ in g_.exterior.coords]
                ym_ = sum(p_[1] for p_ in pl_schr) / max(1, len(pl_schr)); xm_ = (gx[0] + gx[1]) / 2
                p_ = max(kp_, key=lambda c_: abs(c_[0] - xm_) + abs(c_[1] - ym_) if pl_schr else -c_[1])
                pl_schr.append(p_); frei_ = frei_.difference(Point(p_).buffer(10.0))
        for (xs_, ys_) in pl_schr:
            sch = (cq.Solid.makeCylinder(D_HOLZ / 2, Z_TR1 - Z_HOLZ_SPITZE, V(xs_, ys_, Z_HOLZ_SPITZE))
                   .fuse(cq.Solid.makeCone(D_HOLZ / 2, DK_HOLZ / 2, (DK_HOLZ - D_HOLZ) / 2, V(xs_, ys_, Z_TR1 - (DK_HOLZ - D_HOLZ) / 2))))
            tr = tr.cut(cq.Solid.makeCylinder(D_HOLZ_LOCH / 2, 10, V(xs_, ys_, Z_TR0 - 1)))
            kegel = cq.Solid.makeCone(D_HOLZ_LOCH / 2, DK_HOLZ / 2 + 0.1, (DK_HOLZ + 0.2 - D_HOLZ_LOCH) / 2, V(xs_, ys_, Z_TR1 - (DK_HOLZ + 0.2 - D_HOLZ_LOCH) / 2 + 0.001))
            tr = tr.cut(kegel); SENKUNGEN.setdefault(nm, []).append(kegel)
            schnitte.append(("Diskantboden", cq.Solid.makeCylinder(0.6, Z_TR0 - Z_HOLZ_SPITZE + 0.5, V(xs_, ys_, Z_HOLZ_SPITZE))))
            n_holz += 1; out.append((f"Register_Holzschraube_Traeger_{nm}_{n_holz}", sch, "Stahl"))
        for j, (xs_, ys_, zt_, vs_, (lo_, hi_)) in enumerate(tr_schr):
            if zt_ == Z_TR1: continue
            ys_ = frei(xs_, ys_, lo_, hi_)
            if ys_ is None or any(g_.buffer(DK_SCHR / 2 + 0.3).contains(Point(xs_, ys_)) for g_ in tr_lang): continue
            sch, wz, wu = _schraube(cq, xs_, ys_, zt_, Z_TR0 + 0.6, vs_)
            tr = tr.cut(cq.Solid.makeCylinder(D_KERN / 2, Z_TEIL - Z_TR0 - 0.4 + 0.5, V(xs_, ys_, Z_TR0 + 0.4))); n_ok += 1
            tr_halt = [(h_n, h_.cut(wz), a_, b_) for h_n, h_, a_, b_ in tr_halt]
            for h_ in tr_halt:
                bb_ = h_[1].BoundingBox()
                if h_[2] <= ys_ <= h_[3] and bb_.xmin <= xs_ <= bb_.xmax: SCHR_HALT[h_[0]] = SCHR_HALT.get(h_[0], 0) + 1
            out.append((f"Register_Schraube_Traeger_{nm}_{j+1}", sch, "Stahl"))
        out.append((f"Register_Fuehrungstraeger_{nm}", tr, "POM"))
        for h_n, h_, a_, b_ in tr_halt:
            if SCHR_HALT.get(h_n, 0) == 0 or not ZAPFEN_N.get(h_n): print(f"   ACHTUNG Halterung {nm} {h_n}: {SCHR_HALT.get(h_n, 0)} Schrauben, Feder {ZAPFEN_N.get(h_n)}")
            out.append((f"Register_Fuehrungstraeger_{nm}_Halterung_{h_n}", h_, "POM"))
        tasche = xy(fl.buffer(0.1), Z_TR0, 4.01)
        schnitte += [("Diskantboden", tasche), ("Bodenleder", xy(fl.buffer(0.1), 3.99, 5.01))]
        print(f"   Fuehrungstraeger {nm}: ein POM-Teil (Platte Z {Z_TR0:g}-{Z_TR1:g} eben mit dem Diskantboden, {4.0 - Z_TR0:g} mm im Boden), Randfuehrungen angeformt (bis Z {Z_TEIL:g}), {len(tr_halt)} Halterungen aufgesetzt (Feder/Nut 1,5 mm, Federlaengen {ZAPFEN_N}, Schrauben je Halterung {list(SCHR_HALT.values())}), {n_ok} Schrauben M1,4 in Gewinde im Unterteil (Kernloch D{D_KERN:g}), {n_holz} Senkkopf-Holzschrauben D{D_HOLZ:g} in den Boden (Loch D{D_HOLZ_LOCH:g})")

    if SEIL: out += _seil_teile(cq, box, zyl, xy, RI, L, schnitte)
    KIN.update(XM=XM, piv=piv, G=G, sa=sa, sb=sb, L=L)
    print(f"   Registerhebel: Welle X {XM:.1f} Z {Z_W:.1f} durch die Rueckwand, Hebel {L_HEB:.0f} mm, Rasten bei "
          + " / ".join(f"{t:+.1f}" for t in RASTEN) + " Grad; Kurbel R" + f"{R_KUR:g}, Querschieber-Weg {hub_qs:.1f} mm, "
          f"Winkelhebel {L1:g}/{LX:g} (Drehpunkte X {piv['B']:.1f} / {piv['A']:.1f}), Kulissenweg {abs(yd(TH_MAX,1)-yd(TH_MIN,1)):.1f} mm, "
          f"Nutwinkel max B {steil['B']:.0f} / A {steil['A']:.0f} Grad; Lager 681 an den Leistenbolzen")
    print(f"   Kulisse B X {bx[0]:.1f}..{bx[1]:.1f} Y {KIN['B']['ky0']:.1f}..{KIN['B']['ky1']:.1f}; "
          f"Kulisse A X {ax[0]:.1f}..{ax[1]:.1f} Y {KIN['A']['ky0']:.1f}..{KIN['A']['ky1']:.1f} (bei Rast 1)")
    return out, schnitte


def _seil(cq, a, b):
    """Seil D0,6 als gerader Strang von a nach b (Tupel)."""
    V = cq.Vector; d_ = V(*b) - V(*a)
    return cq.Solid.makeCylinder(D_SEIL / 2, d_.Length, V(*a), d_)


def _seil_teile(cq, box, zyl, xy, RI, L, schnitte):
    """03.12.2026 (Johann): Seilzug. Je Seite eine Stufenrolle (senkrechte Achse, klein R_SR oben fuer den Kreis
    Segment - Stufenrolle B - Querseil - Stufenrolle A - Segment, gross R_BR unten fuer den Kulissenkreis), eine
    Umlenkrolle hinten (zieht die Kulisse nach hinten) und zwei Rollen auf einer Bruecke vor dem Mitnehmer (ziehen nach
    vorne). Seile als gerade Straenge in der Lage Rast 1."""
    V = cq.Vector
    out = []
    SS = SEIL_SEITEN
    y_low = min(d["lo"] - 1.5 - 2 * RHO for d in SS.values())        # Seillinie hinten (Unterkante Umlenkrolle)
    if y_low < RI + 1.0: print(f"   ACHTUNG Seil: hintere Seillinie Y {y_low:.1f} zu nahe an der Rueckwand")
    y_pr, cy = y_low + RHO, y_low + R_BR
    def rolle(x_, y_, z_, nm_, h_=1.2):
        r_ = zyl(RHO + 0.4, (x_, y_, z_ - h_ / 2), (0, 0, 1), h_).cut(zyl(1.5, (x_, y_, z_ - 2), (0, 0, 1), 4))      # Rolle mit Lager 681 (3x1x1)
        r_ = r_.cut(zyl(RHO + 0.5, (x_, y_, z_ - 0.25), (0, 0, 1), 0.5).cut(zyl(RHO, (x_, y_, z_ - 1), (0, 0, 1), 2)))   # Rille
        out.append((nm_, r_, "Messing"))
        out.append((nm_ + "_Lager", zyl(1.5, (x_, y_, z_ - 0.5), (0, 0, 1), 1.0).cut(zyl(0.51, (x_, y_, z_ - 1), (0, 0, 1), 2)), "Stahl"))
    cxs = {}
    for nm, d in SS.items():
        sd = 1 if nm == "B" else -1
        xk, kx = d["xk"], d["kx"]
        x_d = (kx[1] + 3.0) if nm == "B" else (kx[0] - 3.0)          # Seillinie neben der Kulisse (ausserhalb Blech/Halterung)
        cx = x_d + sd * R_BR; cxs[nm] = cx
        y_br = d["hi"] + 1.5 + RHO                                     # Bruecke vor dem vordersten Mitnehmerweg
        # Stufenrolle: Welle D3 von der Leiste (Lagerbuchse) bis zum Lagerwinkel an der Rueckwand
        st = zyl(R_BR, (cx, cy, Z_SR - 0.7), (0, 0, 1), Z_SF - Z_SR + 1.4).fuse(zyl(R_SR, (cx, cy, Z_SK - 1.0), (0, 0, 1), 2.0)) \
            .fuse(zyl(2.5, (cx, cy, Z_SF + 0.7), (0, 0, 1), Z_SK - 1.0 - Z_SF - 0.7))
        st = st.cut(zyl(1.55, (cx, cy, 0), (0, 0, 1), 40))
        for z_ in (Z_SR, Z_SF): st = st.cut(zyl(R_BR + 1, (cx, cy, z_ - 0.25), (0, 0, 1), 0.5).cut(zyl(R_BR - 0.4, (cx, cy, z_ - 1), (0, 0, 1), 2)))
        out.append((f"Register_Stufenrolle_{nm}", st, "Messing"))
        out.append((f"Register_Stufenrolle_{nm}_Welle", zyl(1.5, (cx, cy, Z_VERST - 1.5), (0, 0, 1), Z_SK + 3.0 - Z_VERST + 1.5), "Stahl"))
        VERST_LOECHER.append(zyl(1.5, (cx, cy, 3.9), (0, 0, 1), Z_VERST))
        out.append((f"Register_Stufenrolle_{nm}_Scheibe", zyl(3.5, (cx, cy, Z_VERST), (0, 0, 1), Z_SR - 0.7 - Z_VERST).cut(zyl(1.55, (cx, cy, 0), (0, 0, 1), 20)), "POM"))
        lw = box(cx - 4.0, cx + 4.0, RI, cy + 4.0, Z_SK + 1.6, Z_SK + 3.0).cut(zyl(1.55, (cx, cy, 0), (0, 0, 1), 40))
        lw = lw.fuse(box(cx - 4.0, cx + 4.0, RI, RI + 3.0, Z_SK - 6.0, Z_SK + 3.0))
        out.append((f"Register_Stufenrolle_{nm}_Lagerwinkel", lw, "Messing"))
        # Umlenkrolle hinten (Stift in der Leiste)
        xpr = xk + sd * RHO
        rolle(xpr, y_pr, Z_SR, f"Register_Umlenkrolle_{nm}_hinten")
        out.append((f"Register_Umlenkrolle_{nm}_hinten_Stift", zyl(0.5, (xpr, y_pr, Z_VERST - 1.5), (0, 0, 1), Z_SR + 1.0 - Z_VERST + 1.5), "Stahl"))
        VERST_LOECHER.append(zyl(0.5, (xpr, y_pr, 3.9), (0, 0, 1), Z_VERST))
        # Bruecke mit zwei Rollen vor dem Mitnehmer (Fuesse auf den Halterungen)
        x1r, x2r = xk + sd * RHO, x_d - sd * RHO
        rolle(x1r, y_br, Z_SF, f"Register_Umlenkrolle_{nm}_vorne_1")
        rolle(x2r, y_br, Z_SF, f"Register_Umlenkrolle_{nm}_vorne_2")
        bx0, bx1 = (RI + 0.5, x_d + 1.5) if nm == "B" else (x_d - 1.5, L - RI - 0.5)
        br = box(bx0, bx1, y_br - 3.5, y_br + 4.6, Z_SF + 1.2, Z_SF + 2.4)
        # Fuesse: aussen auf der Halterung ueber die ganze Breite, innen nur vor der Rolle 2 (Seil und Rolle frei)
        fx = (((RI + 0.5, kx[0] - 0.4), (y_br - 3.5, y_br + 4.6)), ((kx[1] + 0.4, kx[1] + 3.2), (y_br + RHO + 0.8, y_br + 4.6))) if nm == "B" else \
             (((kx[1] + 0.4, L - RI - 0.5), (y_br - 3.5, y_br + 4.6)), ((kx[0] - 3.2, kx[0] - 0.4), (y_br + RHO + 0.8, y_br + 4.6)))
        for (a_, b_), (c_, d_) in fx:
            if b_ - a_ > 0.8: br = br.fuse(box(a_, b_, c_, d_, Z_KUL[1] + 1.02, Z_SF + 1.21))
        for x_ in (x1r, x2r):
            br = br.fuse(zyl(0.5, (x_, y_br, Z_SF - 1.0), (0, 0, 1), 2.3))
        out.append((f"Register_Seilbruecke_{nm}", br, "POM"))
        # Seile Kulissenkreis
        ky0 = d["ky0"]
        out.append((f"Register_Seil_{nm}_hinten_1", _seil(cq, (xk, ky0 - 0.01, Z_SR), (xk, y_pr, Z_SR))))
        out.append((f"Register_Seil_{nm}_hinten_2", _seil(cq, (xpr, y_low, Z_SR), (cx, y_low, Z_SR))))
        out.append((f"Register_Seil_{nm}_vorne_1", _seil(cq, (x_d, cy, Z_SF), (x_d, y_br, Z_SF))))
        out.append((f"Register_Seil_{nm}_vorne_2", _seil(cq, (x2r, y_br + RHO, Z_SF), (x1r, y_br + RHO, Z_SF))))
        out.append((f"Register_Seil_{nm}_vorne_3", _seil(cq, (xk, y_br, Z_SF), (xk, ky0 + 3.01, Z_SF))))
        print(f"   Seilzug {nm}: Stufenrolle X {cx:.1f} Y {cy:.1f} (R{R_SR:g}/R{R_BR:g}), Umlenkrolle hinten Y {y_pr:.1f}, Bruecke Y {y_br:.1f}, "
              f"Mitnehmer Y {d['lo']:.1f}..{d['hi']:.1f}")
    out.append(("Register_Seil_quer", _seil(cq, (cxs["B"], cy + R_SR, Z_SK), (cxs["A"], cy + R_SR, Z_SK))))
    KIN["seil"] = dict(cx=cxs, cy=cy)
    return [(n_, s_, "Seil") if len(t_) == 0 else (n_, s_, t_[0]) for n_, s_, *t_ in out]


def _lage(n_, s_, th):
    """Teil n_ in der Hebelstellung th (Ausgangslage im Modell: Rast 1)."""
    import cadquery as cq
    V = cq.Vector
    th0, XM, G = TH0, KIN["XM"], KIN["G"]
    if KNICK and (n_.startswith("Register_Nocken") or n_ in ("Registerhebel", "Registerhebel_Welle", "Register_Kurbel", "Register_Kurbel_Mutter", "Registerhebel_Mutter_aussen",
                         "Registerhebel_Knopf", "Registerhebel_Knopfschraube", "Registerhebel_Rastfeder")):
        P = KIN["knick_P"]; nn = KIN["knick_n"]
        return s_.rotate(P, P + nn, th - th0)
    if KNICK and n_.startswith("Registerhebel"): return None
    if n_ == "Registerhebel_Bedienhebel":
        P = KIN["pl_p2"]; nn = KIN["n_bh"]
        return s_.rotate(P, P + nn, -(KIN["psi"](th) - KIN["psi0"]))
    if n_ in ("Registerhebel_Lagerstift", "Registerhebel_Scheibe"): return None
    if n_.startswith("Registerhebel") or n_ == "Register_Kurbel":
        if n_ == "Registerhebel_Buchse" or n_.startswith("Registerhebel_Rastbogen"): return None
        return s_.rotate(V(XM, 0, Z_W), V(XM, 1, Z_W), -(th - th0))
    if n_ == "Register_Querschieber": return s_.translate(V(u_qs(th) - u_qs(th0), 0, 0))
    if n_.startswith("Register_Koppelstange_"):
        nm = n_.split("_")[2]
        k0, w0 = V(*_kug_k(th0, nm)), V(*_kug_w(nm, phi(th0, nm))); k1, w1 = V(*_kug_k(th, nm)), V(*_kug_w(nm, phi(th, nm)))
        a0, a1 = (w0 - k0).normalized(), (w1 - k1).normalized()
        ach = a0.cross(a1); w_ = math.degrees(math.asin(min(1.0, ach.Length)))
        if ach.Length > 1e-9: s_ = s_.rotate(k0, k0 + ach.normalized(), w_)
        return s_.translate(k1 - k0)
    if ZWEI:
        import registermechanik_zwei as _z, sys as _sys
        l_ = _z.lage(_sys.modules[__name__], n_, s_, th)
        if l_ is not None: return l_
    for nm in ("B", "A"):
        if n_ == f"Register_Winkelhebel_{nm}":
            P = KIN["piv"][nm]; return s_.rotate(V(P, PY, 0), V(P, PY, 1), phi(th, nm) - phi(th0, nm))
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
    feste = [(n_, s_, s_.BoundingBox()) for n_, s_, f_ in teile if n_ not in namen_bew and not n_.startswith("Registerschieber") and not n_.startswith("Register_Seil_")]   # Schieber laufen mit den Bolzen; Seile laufen mit
    def trifft(a, b):
        return not (a.xmax < b.xmin or b.xmax < a.xmin or a.ymax < b.ymin or b.ymax < a.ymin or a.zmax < b.zmin or b.zmax < a.zmin)
    paare = [("Registerhebel", "Registerhebel_Bedienhebel"), ("Register_Kurbel", "Register_Querschieber"), ("Register_Querschieber", "Register_Winkelhebel_B"),
             ("Register_Querschieber", "Register_Winkelhebel_A"), ("Register_Winkelhebel_B", "Register_Kulisse_B"),
             ("Register_Winkelhebel_A", "Register_Kulisse_A")]
    kop = sorted(n_ for n_ in namen_bew if n_.startswith("Register_Koppelstange_"))
    for k_ in kop:
        paare += [(k_, o_) for o_ in ("Register_Kurbel", "Register_Winkelhebel_B", "Register_Winkelhebel_A", "Register_Kulisse_B", "Register_Kulisse_A")]
        paare += [(k_, o_) for o_ in kop if o_.split("_")[2] != k_.split("_")[2] and o_ > k_]
    for nm in ("B", "A"):
        paare += [(f"Register_Kulisse_{nm}", n_) for n_ in namen_bew if n_.startswith(f"Register_Leiste_{nm}_")]
    if ZWEI:                                                      # Kulisse gegen alle Leistenteile, Leisten gegeneinander
        zl_ = sorted(n_ for n_ in namen_bew if n_.startswith("Register_Zwei_Leiste_"))
        paare += [("Register_Kulisse_A", n_) for n_ in zl_]
        paare += [(a_, b_) for a_ in zl_ if a_.startswith("Register_Zwei_Leiste_M") for b_ in zl_ if b_.startswith("Register_Zwei_Leiste_R")]
        zw_ = sorted(n_ for n_ in namen_bew if n_.startswith("Register_Zwei_Welle_"))     # Wellen/Zapfen/Arme gegeneinander und gegen die Stangen
        paare += [(a_, b_) for a_ in zw_ if a_.startswith("Register_Zwei_Welle_R") for b_ in zw_ if b_.startswith("Register_Zwei_Welle_M")]
        paare += [(a_, b_) for a_ in zw_ for b_ in zl_]
        paare += [(a_, b_) for a_ in namen_bew if a_.startswith("Register_Nocken") for b_ in zl_]
    koll = {}
    for th in ths:
        lage = {n_: _lage(n_, s_, th) for n_, s_ in bew}
        bb = {n_: s_.BoundingBox() for n_, s_ in lage.items()}
        for n_, s_ in lage.items():
            for nb, sb_, bbb in feste:
                if n_ in ("Registerhebel", "Registerhebel_Bedienhebel") and nb == "Registerhebel_Rastbogen": continue   # Raststift federt ueber die Rasten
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


def aussen(teile, box):
    """29.11. (Johann): Hebel gerade, liegt unten an der schraegen Griffstock-Abdeckung an (Abstandsbuchse zum Rahmen);
    Rastbogen liegt auf der Abdeckung und ist mit 3 Schrauben M1,4 verschraubt. Die Lage der Abdeckung wird gemessen.
    Ausserdem: Loecher fuer die POM-Schrauben in der Verstaerkungsleiste."""
    import cadquery as cq
    V = cq.Vector
    XM, th0 = KIN["XM"], TH0
    T = {n_: (s_, f_) for n_, s_, f_ in teile}
    neu = []
    for n_, s_, f_ in teile:
        if n_ == "Verstaerkungsleiste_innen":
            for w_ in VERST_LOECHER: s_ = s_.cut(w_)
        neu.append((n_, s_, f_))
    teile = neu
    # Aussenflaeche der Abdeckung: Y = a + b*z (in der Hebelebene X = XM gemessen)
    dk = T["Griffstock_Abdeckung"][0] if "Griffstock_Abdeckung" in T else None
    def y_aussen(z):
        sl = dk.intersect(cq.Solid.makeBox(20, 80, 0.2, V(XM - 10, -40, z)))
        return sl.BoundingBox().ymin if sl.Volume() > 0 else None
    za, zb = -20.0, Z_W - L_HEB
    ya, yb = (y_aussen(za), y_aussen(zb)) if dk is not None else (None, None)
    if ya is None or yb is None:
        a_, b_ = -17.4, 0.0                                    # ohne Abdeckung: senkrechte Flaeche wie bisher
    else:
        b_ = (ya - yb) / (za - zb); a_ = ya - b_ * za
    def yd_(z): return a_ + b_ * z
    if KNICK: return _knick_aussen(teile, a_, b_)
    # 29.11. (Johann): zweiteilig - oberer Hebel auf der Welle mit Stift, Bedienhebel mit eigenem Lager auf der schraegen
    # Abdeckung (Gabel nimmt den Stift auf), Griff und Rastbogen unten Richtung Daumenleiste
    def richt(th, r): return (XM + r * math.sin(math.radians(th)), Z_W - r * math.cos(math.radians(th)))
    def xz(poly, y0, y1):
        pts = list(poly.exterior.coords)[:-1]
        s_ = cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane("XZ").polyline(list(h_.coords)[:-1]).close().extrude(-(y1 - y0) - 2).translate((0, y0 - 1, 0)).val())
        return s_
    k_ = math.sqrt(1 + b_ * b_)
    n_ = V(0, -1, b_).normalized()                               # Abdeckung, nach aussen
    def flaeche(x, z): return V(x, yd_(z), z)
    def lokal(x, z): return (x - XM, (z - Z_P2) * k_)            # Abdeckungsebene: (x, s) um den Drehpunkt P2
    def psi(th):
        x_ = R_STIFT * math.sin(math.radians(th)); z_ = Z_W - R_STIFT * math.cos(math.radians(th))
        return math.degrees(math.atan2(x_, (z_ - Z_P2) * k_))
    def abst(th):
        x_ = R_STIFT * math.sin(math.radians(th)); z_ = Z_W - R_STIFT * math.cos(math.radians(th))
        return math.hypot(x_, (z_ - Z_P2) * k_)
    ths = [TH_MIN + (TH_MAX - TH_MIN) * i / 40 for i in range(41)]
    d_min, d_max = min(abst(t) for t in ths), max(abst(t) for t in ths)
    psi0 = psi(th0)
    # Ebene des Bedienhebels: auf Scheibe/Rastbogen T_RB ueber der Abdeckung
    pl_bh = cq.Plane(origin=flaeche(XM, Z_P2) + n_ * T_RB, xDir=V(1, 0, 0), normal=n_)
    pl_ab = cq.Plane(origin=flaeche(XM, Z_P2), xDir=V(1, 0, 0), normal=n_)
    def platte(poly, pl, t, z0=0.0):
        s_ = cq.Workplane(pl).workplane(offset=z0).polyline(list(poly.exterior.coords)[:-1]).close().extrude(t).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane(pl).workplane(offset=z0 - 1).polyline(list(h_.coords)[:-1]).close().extrude(t + 2).val())
        return s_
    # oberer Hebel: Ebene so weit draussen, dass der Bedienhebel darunter frei laeuft
    z_un = Z_W - R_STIFT - 5.0
    y_hi = yd_(z_un) - (T_RB + T_HEB) * k_ - LUFT_DECKEL           # Innenseite oberer Hebel
    y_he = (y_hi - T_HEB, y_hi)
    heb = unary_union([Point(XM, Z_W).buffer(8.0), sbox(XM - 4.0, Z_W - R_STIFT, XM + 4.0, Z_W), Point(XM, Z_W - R_STIFT).buffer(5.0)])
    heb = srot(heb, th0, origin=(XM, Z_W)).difference(Point(XM, Z_W).buffer(D_WELLE / 2 + 0.01))
    s_heb = xz(heb, *y_he)
    px, pz = richt(th0, R_STIFT)
    y_tip = min(yd_(Z_W - R_STIFT * math.cos(math.radians(t))) for t in ths) - 0.3   # Stiftende (tiefste Lage, Mitte)
    s_heb = s_heb.fuse(cq.Solid.makeCylinder(D_STIFT / 2, y_tip - y_hi + 0.01, V(px, y_hi - 0.01, pz), V(0, 1, 0)))   # Stift in die Gabel
    teile.append(("Registerhebel", s_heb, "Stahl"))
    teile.append(("Registerhebel_Abstandsbuchse", cq.Solid.makeCylinder(5.0, -1.0 - 0.5 - y_hi, V(XM, y_hi, Z_W), V(0, 1, 0))
                  .cut(cq.Solid.makeCylinder(D_WELLE / 2 + 0.01, 40, V(XM, y_hi - 5, Z_W), V(0, 1, 0))), "Messing"))
    teile.append(("Registerhebel_Welle", cq.Solid.makeCylinder(D_WELLE / 2, Y_KUR[1] - (y_he[0] - 1.0), V(XM, y_he[0] - 1.0, Z_W), V(0, 1, 0)), "Stahl"))
    # Bedienhebel (in der Abdeckungsebene, Lage Rast 1): oben Gabel, unten Griff mit Raststift
    bh = unary_union([Point(0, 0).buffer(6.0), sbox(-4.0, 0, 4.0, d_max + 3.0), sbox(-4.5, -R_GRIFF, 4.5, 0), Point(0, -R_GRIFF).buffer(6.5)])
    bh = bh.difference(sbox(-D_STIFT / 2 - 0.3, d_min - 3.5, D_STIFT / 2 + 0.3, d_max + 10.0))       # Gabel (offen)
    bh = bh.difference(Point(0, 0).buffer(D_STIFT / 2 + 0.05))
    bh = srot(bh, -psi0, origin=(0, 0))
    s_bh = platte(bh, pl_bh, T_HEB)
    rx_, rs_ = srot(Point(0, -R_RAST2), -psi0, origin=(0, 0)).coords[0]
    s_bh = s_bh.fuse(cq.Workplane(pl_bh).center(rx_, rs_).circle(1.5).extrude(-1.2).val())                 # Raststift nach unten
    teile.append(("Registerhebel_Bedienhebel", s_bh, "Stahl"))
    lag = cq.Workplane(pl_ab).circle(D_STIFT / 2).extrude(T_RB + T_HEB + 0.6).val().fuse(
        cq.Workplane(pl_ab).workplane(offset=T_RB + T_HEB + 0.6).circle(2.5).extrude(1.0).val()).fuse(
        cq.Workplane(pl_ab).circle(D_STIFT / 2).extrude(-3.0).val())
    teile.append(("Registerhebel_Lagerstift", lag, "Stahl"))
    teile.append(("Registerhebel_Scheibe", platte(Point(0, 0).buffer(5.0).difference(Point(0, 0).buffer(D_STIFT / 2 + 0.05)), pl_ab, T_RB), "POM"))
    loch_l = cq.Workplane(pl_ab).circle(D_STIFT / 2 + 0.05).extrude(-6.0).val()
    teile = [(nm_, s_.cut(loch_l) if nm_ == "Griffstock_Abdeckung" else s_, f_) for nm_, s_, f_ in teile]
    # Rastbogen flach auf der Abdeckung unter dem Griff, Kerben bei den Rasten des Bedienhebels
    ps_ = [psi(t) for t in RASTEN]
    a0_, a1_ = min(ps_) - 8.0, max(ps_) + 8.0
    def pkt(ang, r): return (-r * math.sin(math.radians(ang)), -r * math.cos(math.radians(ang)))
    ring = Polygon([pkt(a0_ + (a1_ - a0_) * i / 60, R_RAST2 + 4.0) for i in range(61)] + [pkt(a1_ - (a1_ - a0_) * i / 60, R_RAST2 - 1.0) for i in range(61)])
    for a_k in ps_: ring = ring.difference(Point(*pkt(a_k, R_RAST2)).buffer(1.7))
    rb = platte(ring, pl_ab, T_RB)
    for j, a_k in enumerate((a0_ + 3.0, 0.0, a1_ - 3.0)):
        sx_, ss_ = pkt(a_k, R_RAST2 + 2.4)
        sch = cq.Workplane(pl_ab).workplane(offset=T_RB - HK_SCHR).center(sx_, ss_).circle(DK_SCHR / 2).extrude(HK_SCHR - 0.02).val().fuse(
            cq.Workplane(pl_ab).workplane(offset=-3.0).center(sx_, ss_).circle(D_SCHR / 2).extrude(3.0 + T_RB - HK_SCHR).val())
        loch = cq.Workplane(pl_ab).workplane(offset=T_RB - HK_SCHR - 0.05).center(sx_, ss_).circle(DK_SCHR / 2 + 0.1).extrude(3.0).val().fuse(
            cq.Workplane(pl_ab).workplane(offset=-4.0).center(sx_, ss_).circle(D_SCHR / 2 + 0.05).extrude(8.0).val())
        rb = rb.cut(loch)
        teile = [(nm_, s_.cut(loch) if nm_ == "Griffstock_Abdeckung" else s_, f_) for nm_, s_, f_ in teile]
        teile.append((f"Registerhebel_Rastbogen_Schraube_{j+1}", sch, "Stahl"))
    teile.append(("Registerhebel_Rastbogen", rb, "Stahl"))
    KIN.update(pl_p2=flaeche(XM, Z_P2) + n_ * T_RB, n_bh=n_, psi=psi, psi0=psi0)
    print(f"   Registerhebel zweiteilig: oberer Hebel Ebene Y {y_he[0]:.1f}..{y_he[1]:.1f}, Stift bei R{R_STIFT:g}, Abstandsbuchse {-1.5 - y_hi:.1f} mm; "
          f"Bedienhebel auf der Abdeckung (Y = {a_:.2f} + {b_:.4f}*z, {math.degrees(math.atan(b_)):.1f} Grad), Drehpunkt Z {Z_P2:g}, "
          f"Gabel R{d_min:.1f}..{d_max:.1f}, Griff R{R_GRIFF:g}, Rasten am Bedienhebel " + " / ".join(f"{p:+.1f}" for p in ps_) + " Grad, "
          f"Daumenweg {R_GRIFF * math.radians(max(ps_) - min(ps_)):.0f} mm; Rastbogen {T_RB} mm mit 3 Schrauben M1,4; "
          f"{len(VERST_LOECHER)} Schraubloecher in der Verstaerkungsleiste")
    return teile


def _knick_aussen(teile, a_, b_):
    """Variante Knick: ein Hebel, Lager am Knick, Achse senkrecht zur Abdeckung (Ebene Y = a_ + b_*z)."""
    import cadquery as cq
    V = cq.Vector
    XM, th0, L = KIN["XM"], TH0, KIN["L"]
    if abs(a_ - A_DK) > 0.3 or abs(b_ - B_DK) > 0.005:
        print(f"   WARNUNG Knick: Abdeckung gemessen Y = {a_:.2f} + {b_:.4f}*z, geplant {A_DK} + {B_DK}*z (Querschieberschlitz pruefen)")
    k_ = math.sqrt(1 + b_ * b_)
    n_in = V(0, 1, -b_).normalized(); u_ = V(0, b_, 1).normalized(); x_ = V(1, 0, 0)
    P = V(XM, a_ + b_ * Z_PK, Z_PK)                               # Lager auf der Abdeckungsebene
    def pl(d): return cq.Plane(origin=P + n_in * d, xDir=x_, normal=n_in * -1)   # lokales y = aufwaerts entlang der Abdeckung
    def platte(poly, d0, d1):
        s_ = cq.Workplane(pl(d0)).polyline(list(poly.exterior.coords)[:-1]).close().extrude(-(d1 - d0)).val()
        for h_ in poly.interiors:
            s_ = s_.cut(cq.Workplane(pl(d0 - 1)).polyline(list(h_.coords)[:-1]).close().extrude(-(d1 - d0 + 2)).val())
        return s_
    def drehe(poly, th): return srot(poly, -th, origin=(0, 0))    # (x, s): Winkel wie die Kurbel (rechtsdrehend um n_in)
    ths = [TH_MIN + (TH_MAX - TH_MIN) * i / 28 for i in range(29)]
    D_HEB = (-T_HEB - 0.2, -0.2)                                   # Hebel 0,2 mm ueber der Abdeckung, unter dem Fuehrungsbuegel
    def zweiflach(r_, sf_): return Point(0, 0).buffer(r_).intersection(sbox(-sf_ / 2, -r_ - 1, sf_ / 2, r_ + 1))
    def mutter(): return Polygon([(SW_MU / math.sqrt(3) * math.cos(math.radians(30 + 60 * i)), SW_MU / math.sqrt(3) * math.sin(math.radians(30 + 60 * i))) for i in range(6)]).difference(Point(0, 0).buffer(M_WK / 2 + 0.02))
    # Hebel: Nabe am Lager (Doppel-D fuer das M6-Ende der Welle), Griff nach unten Richtung Daumenleiste
    heb0 = unary_union([Point(0, 0).buffer(8.0), sbox(-4.5, -R_KN, 4.5, 0), Point(0, -R_KN).buffer(6.5)])   # 08.12. (Johann): Knopf mittig in der runden Enderweiterung
    heb = drehe(heb0.difference(zweiflach(M_WK / 2 + 0.02, SF_WK + 0.04)), th0)
    FLACH["Registerhebel"] = (heb0.difference(zweiflach(M_WK / 2 + 0.02, SF_WK + 0.04)).difference(Point(0, -R_KN).buffer(1.25)), T_HEB, "Stahl")   # Knopf M3: Kernloch D2,5
    s_heb = platte(heb, *D_HEB)
    # Federdraht-Raste (Platzhalter): Draht D0,6 in einer Nut auf der Hebeloberseite unter dem Buegel, Rastkerben radial im Buegel
    nut_f = drehe(sbox(-0.35, -S_BG - 5.0, 0.35, -S_BG + 5.0), th0)
    s_heb = s_heb.cut(platte(nut_f, D_HEB[0] - 0.01, D_HEB[0] + 0.6))
    teile.append(("Registerhebel_Rastfeder", platte(drehe(sbox(-0.3, -S_BG - 4.8, 0.3, -S_BG + 4.8), th0), D_HEB[0] + 0.01, D_HEB[0] + 0.6), "Stahl"))
    # Knopf (kleiner Kurbelknopf) mit Schraube M3 von oben in den Hebel
    kx0_, ks0_ = drehe(Point(0, -R_KN), th0).coords[0]
    pk_ = P + x_ * kx0_ + u_ * ks0_
    dt_ = D_HEB[0]                                                # Hebeloberseite (aussen)
    kn = cq.Solid.makeCylinder(D_KN / 2, H_KN - 3.0, pk_ + n_in * dt_, n_in * -1).fuse(cq.Solid.makeSphere(4.2, pk_ + n_in * (dt_ - H_KN + 4.2), angleDegrees1=-90, angleDegrees2=90))
    kn = kn.cut(cq.Solid.makeCylinder(1.6, H_KN + 2, pk_ + n_in * (dt_ + 0.5), n_in * -1)).cut(cq.Solid.makeCylinder(2.9, 2.5, pk_ + n_in * (dt_ - H_KN - 0.5), n_in))
    sk_ = cq.Solid.makeCylinder(2.75, 1.6, pk_ + n_in * (dt_ - H_KN + 0.1), n_in).fuse(cq.Solid.makeCylinder(1.5, H_KN - 1.6 + T_HEB - 0.15, pk_ + n_in * (dt_ - H_KN + 1.69), n_in))
    s_heb = s_heb.cut(cq.Solid.makeCylinder(1.5, T_HEB + 1, pk_ + n_in * (dt_ - 0.5), n_in))
    teile.append(("Registerhebel_Knopf", kn, "Holz"))
    teile.append(("Registerhebel_Knopfschraube", sk_, "Stahl"))
    teile.append(("Registerhebel", s_heb, "Stahl"))
    teile.append(("Registerhebel_Mutter_aussen", platte(drehe(mutter(), th0), D_HEB[0] - T_MU, D_HEB[0]), "Stahl"))
    R_RG = S_BG
    # Freiraum fuer den Hebel (ueberstrichene Flaeche + 0,5) in Rahmen, Boden, Leder, Verstaerkungsleiste
    frei = unary_union([drehe(heb0.buffer(0.5), t) for t in ths + [TH_MIN - 1, TH_MAX + 1]])
    frei_s = platte(frei, D_HEB[0] - 0.5, D_HEB[1] + 0.15)
    # Aufdoppelung innen: Keil zwischen Rahmen-Innenseite (Y = RI) und der Ebene T_DOPP hinter der Abdeckungsebene
    RI = 4.5
    zlo, zhi = 4.0, max(28.0, min(Z_PK + 12.0, 45.8))           # 03.12.: bis ueber das hoehere Lager (Balgleiste ab Z 46)
    def ye(z, d): return a_ + b_ * z + d * k_
    dopp = (cq.Workplane("YZ").polyline([(RI, zlo), (RI, zhi), (ye(zhi, T_DOPP), zhi), (ye(zlo, T_DOPP), zlo)]).close()
            .extrude(44.0).translate((XM - 22.0, 0, 0)).val())
    welle_l = cq.Solid.makeCylinder(D_HUE / 2 + 0.05, T_DOPP + 1.0, P - n_in * 0.5, n_in)      # Bohrung fuer die eingeklebte Huelse
    dopp = dopp.cut(frei_s).cut(welle_l)
    db_ = dopp.BoundingBox()
    for nm_, s_, f_ in teile:                                   # Koepfe der Dreieck-Schrauben: Taschen in der Aufdoppelung
        if nm_.startswith("Schraube_Boden_Dreieck_"):
            bb = s_.BoundingBox()
            if bb.xmax > db_.xmin and bb.xmin < db_.xmax and bb.ymax > db_.ymin and bb.ymin < db_.ymax and bb.zmax > db_.zmin:
                dopp = dopp.cut(cq.Solid.makeBox(bb.xlen + 0.6, bb.ylen + 0.6, bb.zmax - db_.zmin + 0.31, V(bb.xmin - 0.3, bb.ymin - 0.3, db_.zmin - 0.01)))
    teile.append(("Register_Aufdoppelung", dopp, "Holz"))
    teile.append(("Registerhebel_Huelse", cq.Solid.makeCylinder(D_HUE / 2, T_DOPP, P, n_in).cut(cq.Solid.makeCylinder(D_WK / 2 + 0.02, T_DOPP + 2, P - n_in, n_in)), "Messing"))
    # Welle: Koerper D8 (in der Huelse), Enden M6 zweiflach SW5 fuer Hebel (aussen) und Kurbel (innen)
    zf_ = drehe(zweiflach(M_WK / 2, SF_WK), th0)
    s_w = cq.Solid.makeCylinder(D_WK / 2, D_KUR + 0.2, P - n_in * 0.2, n_in)
    d_mu = D_KUR + (NOCKEN_TIEFE if ZWEI else 2.0)                # 17.12. abends: Variante zwei - Nockenscheiben statt Kurbel
    s_w = s_w.fuse(platte(zf_, D_HEB[0] - T_MU - 0.8, -0.19)).fuse(platte(zf_, D_KUR - 0.01, d_mu + T_MU + 0.8))
    teile.append(("Registerhebel_Welle", s_w, "Stahl"))
    teile.append(("Register_Kurbel_Mutter", platte(drehe(mutter(), th0), d_mu, d_mu + T_MU), "Stahl"))
    # Kurbel (zeigt nach oben, 03.12. bei knick_c nach unten) mit Stift zur Rueckwand in den Querschieber bzw. Kugelbolzen
    rk_ = -R_KUR if KUR_AB else R_KUR
    if SEIL:                                                      # 03.12.: Segmentscheibe R_SEG (+-38 Grad) statt Kurbel
        rk_ = R_SEG
        sek_ = Polygon([(0, 0)] + [(R_SEG * math.sin(math.radians(a_)), R_SEG * math.cos(math.radians(a_))) for a_ in range(-38, 39, 2)]) \
            .difference(Point(0, 0).buffer(R_SEG - 4.0))
        kur = unary_union([Point(0, 0).buffer(7.0), sbox(-3.2, 0, 3.2, R_SEG - 3.0), sek_])
    else: kur = unary_union([Point(0, 0).buffer(7.0), sbox(-3.2, min(0, rk_), 3.2, max(0, rk_)), Point(0, rk_).buffer(3.2)]
                      + ([Point(-E_KUG, rk_).buffer(4.0), Point(E_KUG, rk_).buffer(4.0), sbox(-E_KUG, rk_ - 4.0, E_KUG, rk_ + 4.0)] if KOPPEL else []))
    FLACH["Register_Kurbel"] = (kur.difference(zweiflach(M_WK / 2 + 0.02, SF_WK + 0.04)).difference(
        unary_union([Point(-E_KUG, rk_).buffer(1.25), Point(E_KUG, rk_).buffer(1.25)]) if KOPPEL else Polygon()), 2.0, "Stahl")   # Kugelbolzen M3: Kernloch D2,5
    kur = drehe(kur.difference(zweiflach(M_WK / 2 + 0.02, SF_WK + 0.04)), th0)
    s_kur = platte(kur, D_KUR, D_KUR + 2.0)
    kx_, ks_ = drehe(Point(0, rk_), th0).coords[0]
    p_k = P + n_in * (D_KUR + 0.01) + x_ * kx_ + u_ * ks_
    if KOPPEL:                                                    # Kugelbolzen nach innen, zwei Koppelstangen zu den Winkelhebeln
        for nm in SEITEN:                                            # je ein Kugelbolzen M3, im Kurbelkopf eingeschraubt
            s_kur = s_kur.fuse(_kugelbolzen(cq, V(*_kug_k(th0, nm)), n_in, 2.0))
        for nm in SEITEN:
            kmit = V(*_kug_k(th0, nm))
            wmit = V(*_kug_w(nm, phi(th0, nm)))
            ax_ = (wmit - kmit).normalized(); lg_ = (wmit - kmit).Length
            teile.append((f"Register_Koppelstange_{nm}_Pfanne_Kurbel", _pfanne(cq, kmit, ax_, n_in), "Kunststoff"))
            teile.append((f"Register_Koppelstange_{nm}_Pfanne_Winkelhebel", _pfanne(cq, wmit, ax_ * -1, V(0, 0, 1)), "Kunststoff"))
            teile.append((f"Register_Koppelstange_{nm}_Gewindestange", cq.Solid.makeCylinder(R_STG, lg_ - 10.0, kmit + ax_ * 5.0, ax_), "Stahl"))
            print(f"   Koppelstange {nm}: M3, Laenge {lg_:.1f} mm (Kugelmitte zu Kugelmitte), Gewindestange {lg_ - 10.0:.1f} mm, Neigung {math.degrees(math.asin(abs(ax_.z))):.1f} Grad")
    elif SEIL:                                                    # Seile vom Segment zu den kleinen Stufenrollen (Tangente in der Segmentebene)
        sk_ = KIN["seil"]; o_ = P + n_in * (D_KUR + 1.0)
        for nm in ("B", "A"):
            T = V(sk_["cx"][nm], sk_["cy"] - R_SR, Z_SK)
            tx, ts = (T - o_).dot(x_), (T - o_).dot(u_)
            dd = math.hypot(tx, ts); be = math.atan2(ts, tx); al = math.acos(R_SEG / dd)
            ang = max((be + al, be - al), key=lambda a_: math.sin(a_))
            tp = o_ + x_ * (R_SEG * math.cos(ang)) + u_ * (R_SEG * math.sin(ang))
            teile.append((f"Register_Seil_Segment_{nm}", _seil(cq, (tp.x, tp.y, tp.z), (T.x, T.y, T.z)), "Seil"))
            print(f"   Seil Segment-{nm}: Abgang Z {tp.z:.1f}, Laenge {(T - tp).Length:.0f} mm, Neigung {math.degrees(math.asin(abs((T - tp).normalized().z))):.1f} Grad")
    else:
        laenge = (p_k.y - (Y_QS[0] + 0.2)) * k_
        s_kur = s_kur.fuse(cq.Solid.makeCylinder(D_STIFT / 2, laenge, p_k, n_in * -1))
    if ZWEI: FLACH.pop("Register_Kurbel", None)
    else: teile.append(("Register_Kurbel", s_kur, "Stahl"))
    # Fuehrungsbuegel (gerade, parallel zur Daumenleiste) ueber dem Hebel, 2 Schrauben M2 in die Abdeckung, Rastkerben radial
    tm_ = math.radians(max(abs(TH_MIN), abs(TH_MAX)) + 1.0)
    xe_ = S_BG * math.tan(tm_) + 4.5 / math.cos(tm_) + 0.8
    db0, db1 = D_HEB[0] - 0.3 - T_BG, D_HEB[0] - 0.3              # Buegelplatte (aussen), Luft 0,3 ueber dem Hebel
    bg = platte(sbox(-xe_ - 6.0, -S_BG - B_BG / 2, xe_ + 6.0, -S_BG + B_BG / 2), db0, db1)
    for sx in (-1, 1):
        bg = bg.fuse(platte(sbox(min(sx * xe_, sx * (xe_ + 6.0)), -S_BG - B_BG / 2, max(sx * xe_, sx * (xe_ + 6.0)), -S_BG + B_BG / 2), db1 - 0.01, 0.0))
    # 08.12. (Johann): Nuten bis an den Rand, Fraeserbahn je um den Fraeserdurchmesser ueber beide Laengskanten hinaus
    nut_l = [drehe(LineString([(0, -S_BG - B_BG / 2 - 8.0), (0, -S_BG + B_BG / 2 + 8.0)]), a_k)
             .intersection(sbox(-xe_ - 6.0, -S_BG - B_BG / 2 - B_KERBE, xe_ + 6.0, -S_BG + B_BG / 2 + B_KERBE)) for a_k in RASTEN]
    kerben = [l_.buffer(B_KERBE / 2, cap_style=2) for l_ in nut_l]
    for k_p in kerben:                                            # Kerben in der Unterseite, radial zur Hebelachse
        bg = bg.cut(platte(k_p, db1 - T_KERBE, db1 + 0.05))
    bg_f = sbox(-xe_ - 6.0, -S_BG - B_BG / 2, xe_ + 6.0, -S_BG + B_BG / 2)
    FLACH["Registerhebel_Fuehrungsbuegel"] = (bg_f.difference(unary_union([Point(sx * (xe_ + 3.0), -S_BG).buffer(D_S2 / 2 + 0.2) for sx in (-1, 1)])), T_BG, "Messing",
                                              [(k_p.intersection(bg_f), T_KERBE, l_) for k_p, l_ in zip(kerben, nut_l)])   # Rastnuten (Flaeche, Tiefe, Fraeserbahn); Fuesse = Distanzhuelsen M2
    schrauben = []
    for j, sx in enumerate((-1, 1)):
        cx_ = sx * (xe_ + 3.0); cs_ = -S_BG
        sch = cq.Workplane(pl(db0)).center(cx_, cs_).circle(DK_S2 / 2).extrude(HK_S2 - 0.02).val().fuse(
            cq.Workplane(pl(db0 - HK_S2)).center(cx_, cs_).circle(D_S2 / 2).extrude(-(HK_S2 + 4.0 - db0)).val())
        loch = cq.Workplane(pl(db0)).center(cx_, cs_).circle(D_S2 / 2 + 0.05).extrude(-(6.0 - db0)).val()
        bg = bg.cut(loch); schrauben.append(loch)
        teile.append((f"Registerhebel_Buegel_Schraube_{j+1}", sch, "Stahl"))
    teile.append(("Registerhebel_Fuehrungsbuegel", bg, "Messing"))
    # Schnitte
    # Balgleiste innen (Rahmenleiste_vorne, Z ab 46) oertlich ausklinken: Kurbelbogen und Deckel der Querschieberfuehrungen
    ausk = []
    xk_ = R_KUR * math.sin(math.radians(max(abs(TH_MIN), abs(TH_MAX)) + 1.0)) + 4.5 + (E_KUG + 1.0 if KOPPEL else 0.0)
    if not KUR_AB and not SEIL: ausk.append(cq.Solid.makeBox(2 * xk_, 5.0, 4.0, V(XM - xk_, RI - 1.0, 45.0)))
    for nm_, s_, f_ in teile:
        if nm_.startswith("Register_Fuehrung_Querschieber_"):
            bb = s_.BoundingBox()
            ausk.append(cq.Solid.makeBox(bb.xlen + 1.0, 5.0, bb.zmax + 0.5 - 45.0, V(bb.xmin - 0.5, RI - 1.0, 45.0)))
    # aussen: Freiraum fuer Mutter und Wellenende; innen: flache Tasche im Boden fuer Kurbelnabe und Mutter (SW 12)
    mu_frei = cq.Solid.makeCylinder(8.5, 40.0, P + n_in * (D_HEB[0] + 0.3), n_in * -1)   # Steckschluessel SW12 (D17, 03.12.: bleibt unter der Balgleiste Z 46) von aussen bis zur Mutter
    ku_frei = cq.Solid.makeCylinder(7.4, 4.6, P + n_in * 5.6, n_in)
    raus = {"Rahmen_hinten": [frei_s, welle_l, mu_frei], "Diskantboden": [frei_s, ku_frei, mu_frei], "Bodenleder": [frei_s, ku_frei, mu_frei], "Rahmenleiste_vorne": ausk,
            "Register_Aufdoppelung": [mu_frei],
            "Verstaerkungsleiste_innen": [frei_s, cq.Solid.makeBox(48.0, 40.0, 6.0, V(XM - 24.0, RI, 4.0))] + ([cq.Solid.makeBox(18.4, 40.0, 6.0, V(XM + 22.0, RI, 4.0))] if ZWEI else []),   # 18.12.: Platz fuer die Nockenscheiben
            "Griffstock_Abdeckung": schrauben + [frei_s]}
    neu = []
    for nm_, s_, f_ in teile:
        for w_ in raus.get(nm_, []): s_ = s_.cut(w_)
        neu.append((nm_, s_, f_))
    KIN.update(knick_P=P, knick_n=n_in)
    print(f"   Registerhebel Knick ({REG_HEBEL}): ein Hebel, Lager Z {Z_PK:g} auf der Abdeckungsebene (Y = {a_:.2f} + {b_:.4f}*z, "
          f"{math.degrees(math.atan(b_)):.1f} Grad), Achse senkrecht zur Abdeckung, Griff R{R_G:g}, Rasten R{R_RG:g} bei "
          + " / ".join(f"{t:+.1f}" for t in RASTEN) + f" Grad, Daumenweg {2 * R_RG * math.sin(math.radians(RASTEN[-1])):.0f} mm; "
          f"Kurbel R{R_KUR:g}, Querschieber an der Rueckwand Z {Z_QS[0]:g}-{Z_QS[1]:g}, Winkelhebel Z {Z_WH[0]:g}; "
          f"Aufdoppelung innen Z {zlo:g}-{zhi:g}, Rahmen/Boden fuer den Hebel ausgenommen")
    return neu
