# Bassteil Strasser dreireihig (1955) - nach Johanns Zeichnungen 0-strasser-55/Bassteil (30.11.2026):
# Gehaeuse 300 x 185 (Rohmass 302 x 187), Front nach Front.dxf (6 Hoerner, Knoepfe unten 6 Grundbass O11, oben 5 Begleiter O10,
# Teilung 20), Bassschild (Messing 1 mm) nach Bassschild-mit-Gravur.dxf, Bassdeckel zweigeteilt nach Deckel.dxf (vorne schmaler,
# abnehmbarer Teil mit zwei Rosetten und dem Luftknopf in der Mitte, Rest fest), Boden 4 mm: hinten 6 Grundbassklappen (boden.dxf,
# sechseckig) ueber 6 Basskammern Teilung 47 (trennwand2.dxf), vorne 5 gleiche Begleiter O18 Teilung 36 und Luftklappe
# (boden2.dxf), Begleiterstimmstock (Begleiterstimmstock1.dxf) leicht schraeg auf einem Keil (abgeschraegter Bodenteil wie Marie).
# Mechanik (mech_strasser.py): Achsen in hohen Lagerboecken ueber der Stirnwand der Basskammern, Grundbaesse mit den Schenkeln
# zum Boden, Begleiter mit den Schenkeln zum Deckel (gegensinnig), Tastenweg 6 mm.
# Achsen wie die anderen Bassteile: X = Laenge, Y = Tiefe (0 = Rueckteil aussen, B = Front aussen), Z ab Deckel aussen.
# Aufruf: python3 strasser.py ausgabe.step
import sys, os, math, ezdxf, ezdxf.path, cadquery as cq
from ezdxf import bbox
OUT = sys.argv[1]
T_KNOPF = 20.0
D, L, B = 5.5, 302.0, 187.0
T_DECKEL_BASS = 4.0
Z_BU, Z_BO = 34.5, 38.5                       # Boden 4 mm (wie 340 schmal: passt zu den Knopfhoehen der Front)
H_R = 68.0                                    # Rahmenhoehe (Front.dxf)
FI = B - D
O, XA, ZA = cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), cq.Vector(0, 0, 1)
def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))
def py(x0, x1, pts):                          # Profil (Y, Z) ueber X extrudiert
    return cq.Workplane("YZ").polyline(pts).close().extrude(x1 - x0).val().translate(cq.Vector(x0, 0, 0))
def stab(p0, p1, d):
    p0, p1 = cq.Vector(*p0), cq.Vector(*p1); v_ = p1 - p0
    return cq.Solid.makeCylinder(d / 2, v_.Length, p0, v_.normalized())
def pts_of(e, tol=0.1):
    p_ = [(v_.x, v_.y) for v_ in ezdxf.path.make_path(e).flattening(tol)]
    q_ = [p_[0]] + [b_ for a_, b_ in zip(p_[:-1], p_[1:]) if math.dist(a_, b_) > 1e-6]
    if len(q_) > 2 and math.dist(q_[0], q_[-1]) < 1e-6: q_ = q_[:-1]
    return q_
teile = []
# ---------- Rahmen 5,5 mm, Hoehe 68 (Front.dxf) ----------
FD = ezdxf.readfile("strasser_front.dxf").modelspace()
FX = lambda x_: x_ + 301.15                   # Front.dxf (von aussen gesehen, Mitte -150,15) -> X (Mitte 151)
FZ = lambda y_: y_ + 0.1                      # Unterkante Front = Deckel aussen
front = box(0, L, FI, B, 0, H_R)
rueck = box(0, L, 0, D, 0, H_R)
sl = box(0, D, D, FI, 0, H_R); sr = box(L - D, L, D, FI, 0, H_R)
# ---------- Knoepfe: Reihe 1 unten (Grundbass, O11), Reihe 2 oben (Begleiter, O10) ----------
_kc = [c for c in FD.query("CIRCLE") if c.dxf.radius < 6]
R1X = sorted(round(FX(c.dxf.center.x), 2) for c in _kc if abs(c.dxf.radius - 5.5) < 0.05)
R2X = sorted(round(FX(c.dxf.center.x), 2) for c in _kc if abs(c.dxf.radius - 5.0) < 0.05)
Z_RH = {1: round(FZ([c.dxf.center.y for c in _kc if abs(c.dxf.radius - 5.5) < 0.05][0]), 2),
        2: round(FZ([c.dxf.center.y for c in _kc if abs(c.dxf.radius - 5.0) < 0.05][0]), 2)}
R_RH = {1: 5.5, 2: 5.0}
REIHEN_N = {1: len(R1X), 2: len(R2X)}
X_KM = L / 2
kn = [(X_, Z_RH[1], R_RH[1], 1) for X_ in R1X] + [(X_, Z_RH[2], R_RH[2], 2) for X_ in R2X]
def knx(r_, i_): return (R1X if r_ == 1 else R2X)[i_]
knopf_bohr = []
for X_, Z_, r_, rr in kn:
    cyl = stab((X_, FI - 15, Z_), (X_, B + 1, Z_), 2 * r_)
    front = front.cut(cyl); knopf_bohr.append(cyl)
wx0, wx1 = min(k[0] for k in kn) - 12.0, max(k[0] for k in kn) + 12.0
# ---------- Hoerner (horn.dxf-Profil wie Markus) in den Bohrungen O17 der Front ----------
HD = ezdxf.readfile("horn.dxf").modelspace()
segs = []
for e in HD.query('LINE ARC'):
    if e.dxftype() == "LINE" and abs(e.dxf.start.y) < 1e-6 and abs(e.dxf.end.y) < 1e-6: continue
    segs.append([(round(q.x, 4), round(q.y, 4)) for q in ezdxf.path.make_path(e).flattening(0.02)])
kette = segs.pop(0)
while segs:
    for i_, s_ in enumerate(segs):
        if math.dist(s_[0], kette[-1]) < 0.05: kette += s_[1:]; segs.pop(i_); break
        if math.dist(s_[-1], kette[-1]) < 0.05: kette += s_[::-1][1:]; segs.pop(i_); break
    else: raise SystemExit("Hornprofil nicht geschlossen")
horn_prof = [(a_, r_) for a_, r_ in kette[:-1]] if math.dist(kette[0], kette[-1]) < 0.05 else kette
horn_pos = sorted({(round(FX(c.dxf.center.x), 2), round(FZ(c.dxf.center.y), 2)) for c in FD.query("CIRCLE") if abs(c.dxf.radius - 8.5) < 0.05})
aus_front = []
for X_, Z_ in horn_pos:
    r = 8.5
    front = front.cut(stab((X_, FI - 1, Z_), (X_, B + 1, Z_), 2 * r))
    w = cq.Workplane("XY").polyline([(r_, a_) for a_, r_ in horn_prof]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    teile.append((f"Horn_{len(aus_front)+1}", w.val().translate(cq.Vector(X_, FI - 4.01 + D, Z_))))
    aus_front.append(cq.Workplane("XZ").center(X_, Z_).circle(r + 5.0).extrude(-(6.0 + 2)).translate((0, FI - 6.0 - 1, 0)).val())
# ---------- Bassschild 1 mm (Messing) aussen auf der Front, Bohrungen und Fenster nach der Zeichnung ----------
SD = ezdxf.readfile("strasser_bassschild.dxf").modelspace()
_sp = sorted([e for e in SD.query('LWPOLYLINE[layer=="AUSSCHNEIDEN"]') if e.closed], key=lambda e: -bbox.extents([e]).size.x)
T_SCH = 1.0
def xz_platte(pts, y0, t):
    return cq.Workplane("XZ").polyline([(FX(x_), FZ(y_)) for x_, y_ in pts]).close().extrude(-t).translate((0, y0, 0)).val()
schild = xz_platte(pts_of(_sp[0], 0.1), B, T_SCH)
for e in _sp[1:]:
    try: schild = schild.cut(xz_platte(pts_of(e, 0.1), B - 1, T_SCH + 2))
    except Exception as ex: print("Schildfenster uebersprungen", ex)
for c in SD.query('CIRCLE[layer=="AUSSCHNEIDEN"]'):
    schild = schild.cut(stab((FX(c.dxf.center.x), B - 1, FZ(c.dxf.center.y)), (FX(c.dxf.center.x), B + 3, FZ(c.dxf.center.y)), 2 * c.dxf.radius))
teile.append(("Bassschild", schild))
# Knoepfe wie Markus: Kopf O15,5 x 4,5 vor dem Schild, Knopfzylinder O7,5 durch die Front, Filzeinlage in der Frontbohrung
D_ZYL, D_KOPF, H_KOPF, L_ZYL, SPALT = 7.5, 15.5, 4.5, 20.0, 6.5
for X_, Z_, r_, rr in kn:
    ya = B + T_SCH; yk = ya + SPALT; lz = yk - (B + SPALT - L_ZYL)
    teile.append((f"Knopf_R{rr}_{X_:.0f}", stab((X_, yk, Z_), (X_, yk + H_KOPF, Z_), D_KOPF)))
    teile.append((f"Knopfzylinder_R{rr}_{X_:.0f}", stab((X_, yk - lz, Z_), (X_, yk, Z_), D_ZYL)))
    teile.append((f"Filzeinlage_R{rr}_{X_:.0f}", stab((X_, FI, Z_), (X_, B, Z_), 2 * r_).cut(stab((X_, FI - 1, Z_), (X_, B + 1, Z_), D_ZYL))))
print("Front: Reihen", len(R1X), "/", len(R2X), "R1", R1X, "Z", Z_RH[1], "| R2", R2X, "Z", Z_RH[2], "| Hoerner", horn_pos)
# Innenleiste hinten 4 mm vom Boden bis Oberkante Kammern, vorne 4 mm vom Boden bis Rahmenoberkante
Z_KO = Z_BO + 55.0                            # Kammerhoehe 55 (trennwand2.dxf)
teile.append(("Innenleiste_hinten", box(D, L - D, D, D + 4.0, Z_BO, Z_KO)))
afo = box(D, L - D, FI - 4.0, FI, Z_BO, H_R)
for b_ in knopf_bohr: afo = afo.cut(b_)
for a_ in aus_front: afo = afo.cut(a_)
teile.append(("Innenleiste_vorne", afo))
# ---------- Deckelauflage wie Markus (6 mm, vom Deckel bis zur Bodenunterseite) ----------
B_AUF = 6.0
za0 = T_DECKEL_BASS; za1 = za0 + 6.0
def mit_aus(s_, l_):
    for a_ in l_: s_ = s_.cut(a_)
    return s_
teile += [("Deckelauflage_hinten", box(D, L - D, D, D + B_AUF, za0, Z_BU)), ("Deckelauflage_links", box(D, D + B_AUF, D + B_AUF, FI, za0, Z_BU)),
          ("Deckelauflage_rechts", box(L - D - B_AUF, L - D, D + B_AUF, FI, za0, Z_BU)),
          ("Deckelauflage_vorne_links", mit_aus(box(D + B_AUF, wx0, FI - B_AUF, FI, za0, za1), aus_front)),
          ("Deckelauflage_vorne_rechts", mit_aus(box(wx1, L - D - B_AUF, FI - B_AUF, FI, za0, za1), aus_front))]
# ---------- Bassdeckel 4 mm zweigeteilt (Deckel.dxf): vorne schmaler Teil 61 mit zwei Rosetten und Luftknopf, Rest fest ----------
DD = ezdxf.readfile("strasser_deckel.dxf").modelspace()
DX = lambda x_: x_ - 0.7                      # Deckel.dxf (300 breit ab 1,7) -> X
DY = lambda y_: -y_ - 0.9                     # Deckel.dxf: Kante -186,9 ist die Front
_ds = [e for e in DD.query('LWPOLYLINE') if e.closed and bbox.extents([e]).size.y < 70][0]
Y_FUGE = DY(bbox.extents([_ds]).extmax.y)     # Fuge zwischen festem und schmalem Deckel
BLK, D_DS, D_BL = 15.0, 3.5, 3.0
deckel_f = box(D, L - D, D, Y_FUGE, 0.0, T_DECKEL_BASS)
deckel_s = box(D, L - D, Y_FUGE, FI, 0.0, T_DECKEL_BASS)
xi0, xi1 = D + B_AUF, L - D - B_AUF
yi0, yi1 = D + B_AUF, FI - B_AUF
ecken = [(xi0, yi0), (xi1 - BLK, yi0), (xi0, yi1 - BLK), (xi1 - BLK, yi1 - BLK)]
for k, (bx, by) in enumerate(ecken):
    cx, cy = bx + BLK / 2, by + BLK / 2
    teile.append((f"Eckblock_{k+1}", box(bx, bx + BLK, by, by + BLK, T_DECKEL_BASS, Z_BU).cut(cq.Solid.makeCylinder(D_BL / 2, 30, cq.Vector(cx, cy, T_DECKEL_BASS - 1)))))
    loch_d = cq.Solid.makeCylinder(D_DS / 2, T_DECKEL_BASS + 2, cq.Vector(cx, cy, -1))
    if cy > Y_FUGE: deckel_s = deckel_s.cut(loch_d)
    else: deckel_f = deckel_f.cut(loch_d)
_ros = sorted({(round(DX(c.dxf.center.x), 2), round(DY(c.dxf.center.y), 2), round(c.dxf.radius, 2)) for c in DD.query("CIRCLE") if c.dxf.radius > 4.5})
LK_X, LK_Y, LK_R = [(round(DX(c.dxf.center.x), 2), round(DY(c.dxf.center.y), 2), c.dxf.radius) for c in DD.query("CIRCLE") if c.dxf.radius < 4.5][0]
for (x_, y_, r_) in _ros: deckel_s = deckel_s.cut(cq.Solid.makeCylinder(r_, T_DECKEL_BASS + 2, cq.Vector(x_, y_, -1)))
deckel_s = deckel_s.cut(cq.Solid.makeCylinder(LK_R, T_DECKEL_BASS + 2, cq.Vector(LK_X, LK_Y, -1)))
teile.append(("Bassdeckel_Auflage_Fuge", box(xi0 + BLK + 0.5, xi1 - BLK - 0.5, Y_FUGE - 3.0, Y_FUGE + 3.0, T_DECKEL_BASS, T_DECKEL_BASS + 2.0)))
print(f"Deckel: Fuge Y {Y_FUGE:.1f}, Rosettenloecher {len(_ros)}, Luftknopf X {LK_X:.1f} Y {LK_Y:.1f} O{2 * LK_R:.0f}")
# ---------- Boden 4 mm ueber die ganze Innenflaeche: hinten Grundbass (boden.dxf), vorne Begleiter + Luft (boden2.dxf) ----------
boden = box(D, L - D, D, FI, Z_BU, Z_BO)
B1D = ezdxf.readfile("strasser_boden.dxf").modelspace()
B2D = ezdxf.readfile("strasser_boden2.dxf").modelspace()
Y_B2V = FI - 4.0                              # Vorderkante Boden 2 (an der Innenleiste vorne)
B2X = lambda x_: x_ + 285.4 + (L - 285.0) / 2
B2Y = lambda y_: Y_B2V - (y_ - 1.2)
Y_STW = B2Y(67.2)                             # Stoss Boden 2 / Bassboden = Stirnwand der Basskammern
B1X = lambda x_: x_ + 295.0 + (L - 290.0) / 2
B1Y = lambda y_: Y_STW - (y_ + 0.4)
RAND_V, TIEF_V, SPIEL = 3.5, 2.0, 0.5
from shapely.geometry import Polygon as SPoly
def prisma_xy(pg, z0, z1):
    return cq.Workplane("XY").polyline(list(pg.exterior.coords)[:-1]).close().extrude(z1 - z0).translate((0, 0, z0)).val()
klappen, GB_KL = [], []
for e in sorted(B1D.query('LWPOLYLINE'), key=lambda e: bbox.extents([e]).extmin.x):
    if not e.closed or len(e) < 6: continue
    hx = SPoly([(B1X(p[0]), B1Y(p[1])) for p in e.get_points()]).buffer(0)    # Sechseck = Klappenrand (37 x 25)
    i = len(GB_KL) + 1; GB_KL.append(hx)
    oe = hx.buffer(-RAND_V, join_style=2)
    boden = boden.cut(prisma_xy(oe, Z_BU - 1, Z_BO + 1)).cut(prisma_xy(hx, Z_BU - 1, Z_BU + TIEF_V))
    z_ = Z_BU + TIEF_V; kp = hx.buffer(-SPIEL, join_style=2)
    for nm, dk in (("Leder", 1.0), ("Filz", 4.0), ("Epoxy", 1.5)):
        klappen.append((f"Klappe_{i}_{nm}", prisma_xy(kp, z_ - dk, z_))); z_ -= dk
nb = 0; bg_kr = []
for c in sorted(B2D.query("CIRCLE"), key=lambda c: c.dxf.center.x):
    cx_, cy_ = B2X(c.dxf.center.x), B2Y(c.dxf.center.y); rk_ = 12.0
    boden = boden.cut(cq.Solid.makeCylinder(c.dxf.radius, 10, cq.Vector(cx_, cy_, Z_BU - 1))).cut(cq.Solid.makeCylinder(rk_ + SPIEL, TIEF_V + 1, cq.Vector(cx_, cy_, Z_BU - 1)))
    nb += 1; z_ = Z_BU + TIEF_V; bg_kr.append((round(cx_, 2), round(cy_, 2)))
    for nm, dk in (("Leder", 1.0), ("Filz", 4.0), ("Epoxy", 1.5)):
        klappen.append((f"Begleiterklappe_{nb}_{nm}", cq.Solid.makeCylinder(rk_, dk, cq.Vector(cx_, cy_, z_ - dk)))); z_ -= dk
_lr = sorted([bbox.extents([e]) for e in B2D.query('LWPOLYLINE') if e.closed and bbox.extents([e]).size.y < 20], key=lambda b_: b_.size.x)
LO = (B2X(_lr[0].extmin.x), B2X(_lr[0].extmax.x), B2Y(_lr[0].extmax.y), B2Y(_lr[0].extmin.y))      # Luftoeffnung 65 x 11,5
LKR = (B2X(_lr[1].extmin.x), B2X(_lr[1].extmax.x), B2Y(_lr[1].extmax.y), B2Y(_lr[1].extmin.y))     # Luftklappe 69 x 15,5
boden = boden.cut(box(*LO, Z_BU - 1, Z_BO + 1))
print("Boden: Grundbassklappen", len(GB_KL), [round(p.centroid.x, 1) for p in GB_KL], "Y", round(GB_KL[0].bounds[1], 1), "-", round(GB_KL[0].bounds[3], 1),
      "| Begleiter", bg_kr, "| Luftoeffnung", [round(v, 1) for v in LO], "| Stirnwand Y", round(Y_STW, 1))
# ---------- Basskammern: 6 Spalten Teilung 47 (trennwand2.dxf), Trennwaende 3,6, Hoehe 55, Stirnwand vorne 3, Platte 46 x 94 ----------
TD = ezdxf.readfile("strasser_trennwand.dxf").modelspace()
_tw = sorted((bbox.extents([e]) for e in TD.query('LWPOLYLINE[layer=="LAYER1"]')), key=lambda b_: b_.extmin.x)
_txm = sum((b_.extmin.x + b_.extmax.x) / 2 for b_ in _tw) / len(_tw)
XW = [round(L / 2 + (b_.extmin.x + b_.extmax.x) / 2 - _txm, 2) for b_ in sorted(_tw, key=lambda b_: b_.extmin.x)]
T_TW = round(_tw[0].size.x, 2)
PL_L, PL_B, RST = 94.0, 46.0, 1.5
T_RAND, T_DUENN, T_DICK = 2.0, 5.0, 16.0
T_STI = 3.0
Y_K0, Y_K1 = D + 4.0, Y_STW                   # Kammern von der Innenleiste hinten bis zur Stirnwand
def stimmplatte0(px0, px1, l_):                # flach: Y 0..l_, Z 0 = Unterseite Rand; dickes Ende bei Y = l_
    pl = box(px0, px1, 0, l_, 0, T_RAND)
    a0, a1 = RST, l_ - RST
    pl = pl.fuse(py(px0 + RST, px1 - RST, [(a0, 0.01), (a1, 0.01), (a1, T_RAND - T_DICK), (a0, T_RAND - T_DUENN)]))
    for (o_, sb, sll) in [(3.8, 7.5, 51.0), (12.8, 9.2, 71.5), (24.0, 9.2, 71.5), (34.7, 7.5, 51.0)]:
        pl = pl.cut(box(px0 + o_, px0 + o_ + sb, l_ - 5.5 - sll, l_ - 5.5, -T_DICK - 1, T_RAND + 1))
    return pl
kasten = box(XW[0] - T_TW / 2, XW[-1] + T_TW / 2, Y_K0, Y_K1, Z_BO, Z_KO)
XS_K = [(a_ + b_) / 2 for a_, b_ in zip(XW[:-1], XW[1:])]
for a_, b_ in zip(XW[:-1], XW[1:]):
    kasten = kasten.cut(box(a_ + T_TW / 2, b_ - T_TW / 2, Y_K0 - 1, Y_K1 - T_STI, Z_BO - 1, Z_KO + 1))
teile.append(("HB_Kammern", kasten))
D_HAKEN = 1.8
for k_, x_ in enumerate(XS_K):
    p0 = stimmplatte0(x_ - PL_B / 2, x_ + PL_B / 2, PL_L).mirror("XY").translate(cq.Vector(0, Y_K0 + (Y_K1 - Y_K0 - PL_L) / 2, Z_KO))
    teile.append((f"HB_Stimmplatte_{k_+1}", p0))
print("Basskammern: Trennwaende X", XW, "Spalten", [round(x, 1) for x in XS_K], f"Y {Y_K0:.1f}-{Y_K1:.1f} Z {Z_BO}-{Z_KO}")
# ---------- Begleiterstimmstock (Begleiterstimmstock1.dxf): 5 Begleiter Teilung 36, je 2 Kammern 15 auf beiden Seiten,
# Sole 186 x 28 auf einem Keil (abgeschraegter Bodenteil), oben 7 Grad zur Front geneigt (wie Marie) ----------
GD = ezdxf.readfile("strasser_begleiter.dxf").modelspace()
_bgc = sorted(c.dxf.center.x for c in GD.query('CIRCLE[layer=="Füllung-Rund-groß-Begleiter"]'))
BG_X = [x_ for x_, y_ in bg_kr]; BG_Y = bg_kr[0][1]
T_SOLE, B_SOLE, B_ST, H_ST, K_H, K_T = 6.0, 28.0, 20.0, 50.0, 45.0, 9.5
T_SPL, B_SPL, H_SPL = 2.5, 16.8, 47.0
NEIG_BG = 7.0
L_ST = 186.0; XM_ST = sum(BG_X) / len(BG_X)
sx0, sx1 = XM_ST - L_ST / 2, XM_ST + L_ST / 2
sy0, sy1 = BG_Y - B_SOLE / 2, BG_Y + B_SOLE / 2
Z_K0 = Z_BO + 1.0                              # Keil: vorne 1 mm, nach hinten ansteigend (Neigung 7 Grad)
P_DREH = cq.Vector(0, sy1, Z_K0)
dz_keil = (sy1 - sy0) * math.tan(math.radians(NEIG_BG))
keil = py(sx0, sx1, [(sy0, Z_BO), (sy1, Z_BO), (sy1, Z_K0), (sy0, Z_K0 + dz_keil)])
for x_ in BG_X: keil = keil.cut(cq.Solid.makeCylinder(9.0, 20, cq.Vector(x_, BG_Y, Z_BO - 1)))
teile.append(("Begleiter_Keil", keil))
sole = box(sx0, sx1, sy0, sy1, Z_K0, Z_K0 + T_SOLE)
bym = BG_Y; by0, by1 = bym - B_ST / 2, bym + B_ST / 2
blk = box(sx0 + 4.0, sx1 - 4.0, by0, by1, Z_K0 + T_SOLE, Z_K0 + T_SOLE + H_ST)
plt_ = []
for xc in BG_X:
    for (ka, kb) in ((-16.05, -1.05), (0.95, 15.95)):
        kx0, kx1 = xc + ka, xc + kb
        for (ya_, yb_, sg) in ((by0 - 1, by0 + K_T, -1), (by1 - K_T, by1 + 1, 1)):
            blk = blk.cut(box(kx0, kx1, ya_, yb_, Z_K0 + T_SOLE - 1, Z_K0 + T_SOLE + K_H))
            sole = sole.cut(box(kx0, kx1, max(ya_, by0), min(yb_, by1), Z_K0 - 1, Z_K0 + T_SOLE + 1))
            yp = by0 - T_SPL if sg < 0 else by1
            xcp = (kx0 + kx1) / 2; zb_ = Z_K0 + T_SOLE + 0.5
            spl_ = box(xcp - B_SPL / 2, xcp + B_SPL / 2, yp, yp + T_SPL, zb_, zb_ + H_SPL)
            for dx_ in (-3.5, 3.5):
                spl_ = spl_.cut(box(xcp + dx_ - 1.3, xcp + dx_ + 1.3, yp - 1, yp + T_SPL + 1, zb_ + 6.0, zb_ + 40.0))
                spl_ = spl_.cut(stab((xcp + dx_, yp - 1, zb_ + 3.0), (xcp + dx_, yp + T_SPL + 1, zb_ + 3.0), 1.6))
            plt_.append(spl_)
_rot_bg = lambda s_: s_.rotate(P_DREH, P_DREH + cq.Vector(1, 0, 0), -NEIG_BG)
teile.append(("Begleiter_Sole", _rot_bg(sole))); teile.append(("Begleiterstimmstock", _rot_bg(blk)))
for q_, p_ in enumerate(plt_): teile.append((f"Begleiter_Stimmplatte_{q_+1}", _rot_bg(p_)))
print(f"Begleiterstimmstock: X {sx0:.1f}-{sx1:.1f}, Y {sy0:.1f}-{sy1:.1f}, Begleiter X {[round(x, 1) for x in BG_X]}, Neigung {NEIG_BG} Grad, Keil {dz_keil:.1f}")
# ---------- Luft: Luftknopf in der Mitte des schmalen Deckels, Wippe (Lufthebel) zur Luftklappe im Boden 2 ----------
lg = []
HUB_LT, D_LK = 4.0, 2 * LK_R - 0.5
k0, k1, k2, k3 = LKR
Y_LH = (k2 + k3) / 2                           # Luftklappenmitte
lk_ = [("Luftklappe_Leder", box(k0, k1, k2, k3, Z_BU + TIEF_V - 1.0, Z_BU + TIEF_V)), ("Luftklappe_Filz", box(k0, k1, k2, k3, Z_BU + TIEF_V - 5.0, Z_BU + TIEF_V - 1.0)),
       ("Luftklappe", box(k0, k1, k2, k3, Z_BU + TIEF_V - 6.5, Z_BU + TIEF_V - 5.0))]
boden = boden.cut(box(k0 - SPIEL, k1 + SPIEL, k2 - SPIEL, k3 + SPIEL, Z_BU - 1, Z_BU + TIEF_V))
Z_LH1 = Z_BU + TIEF_V - 6.5                    # Klappenoberseite (Deckelseite) = Unterseite Lufthebel
T_LH, B_LH = 2.0, 6.0
X_LP = (LK_X + k0) / 2 + 4.0                   # Drehpunkt der Wippe zwischen Knopf und Klappe
Z_LP = Z_LH1 - T_LH / 2
hebel_l = box(LK_X - 4.0, k1 - 6.0, Y_LH - B_LH / 2, Y_LH + B_LH / 2, Z_LH1 - T_LH, Z_LH1)
lager_l = []
for j_, yb_ in enumerate((Y_LH - B_LH / 2 - 2.6, Y_LH + B_LH / 2 + 2.6)):
    b_ = box(X_LP - 4.0, X_LP + 4.0, yb_ - 2.0, yb_ + 2.0, Z_LP - 3.0, Z_BU).cut(stab((X_LP, yb_ - 3, Z_LP), (X_LP, yb_ + 3, Z_LP), 2.5))
    lager_l.append((f"Lufthebel_Lagerbock_{j_+1}", b_))
    lager_l.append((f"Lufthebel_Lagerbock_Schraube_{j_+1}", stab((X_LP, yb_, Z_LP + 3.0), (X_LP, yb_, Z_BO - 0.5), 1.4)))
    boden = boden.cut(stab((X_LP, yb_, Z_BU - 1), (X_LP, yb_, Z_BO), 1.1))
ach_l = stab((X_LP, Y_LH - B_LH / 2 - 4.6, Z_LP), (X_LP, Y_LH + B_LH / 2 + 4.6, Z_LP), 2.4)
auge = stab((X_LP, Y_LH - B_LH / 2, Z_LP), (X_LP, Y_LH + B_LH / 2, Z_LP), 4.6).cut(ach_l)
hebel_l = hebel_l.fuse(auge).cut(ach_l)
knopf_l = stab((LK_X, LK_Y, -HUB_LT - 2.0), (LK_X, LK_Y, -HUB_LT), D_LK + 4.0).fuse(stab((LK_X, LK_Y, -HUB_LT), (LK_X, LK_Y, Z_LH1 - T_LH - 0.2), D_LK - 1.5))
lg += lk_ + lager_l + [("Lufthebel_Achse", ach_l), ("Lufthebel", hebel_l), ("Luftknopf", knopf_l)]
lt_filz = cq.Solid.makeCylinder(LK_R, T_DECKEL_BASS, cq.Vector(LK_X, LK_Y, 0)).cut(cq.Solid.makeCylinder(D_LK / 2 - 0.75 + 0.1, T_DECKEL_BASS + 2, cq.Vector(LK_X, LK_Y, -1)))
lg.append(("Lufttaste_Filz", lt_filz))
# gedrueckt: Knopf 4 tiefer, Wippe um den Drehpunkt, Klappe mit
_w_lh = math.degrees(math.atan2(HUB_LT, X_LP - LK_X))
_rl = lambda s_: s_.rotate(cq.Vector(X_LP, 0, Z_LP), cq.Vector(X_LP, 1, Z_LP), _w_lh)
_t = _rl(cq.Vertex.makeVertex(LK_X, Y_LH, Z_LH1)).Center()
if _t.z < Z_LH1: _rl = lambda s_: s_.rotate(cq.Vector(X_LP, 0, Z_LP), cq.Vector(X_LP, 1, Z_LP), -_w_lh)
lg_g = [("Luftknopf_gedrueckt", knopf_l.translate(cq.Vector(0, 0, HUB_LT)))] + [(n_ + "_gedrueckt", _rl(s_)) for n_, s_ in lk_ + [("Lufthebel", hebel_l)]]
teile += lg
print(f"Luft: Knopf X {LK_X:.1f} Y {LK_Y:.1f}, Klappe X {k0:.1f}-{k1:.1f} Y {k2:.1f}-{k3:.1f}, Wippe Drehpunkt X {X_LP:.1f} Z {Z_LP:.1f}, gedrueckt {_w_lh:.1f} Grad")
teile += [("Bassdeckel_fest", deckel_f), ("Bassdeckel_schmal", deckel_s)]
# ---------- Fuesse (fus2.dxf-Profil wie Markus) unter den Eckbloecken ----------
L_FUSS = 21.5
aussen = [(0, 0), (0, 7.0), (-0.5, 7.5), (-3.0, 7.5)]
_c, _r = (-8.889409, 11.283499), 7.0
for i in range(1, 30):
    t = math.radians(327.0 - (327.0 - 223.0) * i / 30)
    aussen.append((_c[0] + _r * math.cos(t), _c[1] + _r * math.sin(t)))
aussen += [(-14.0, 6.5), (-16.0, 6.5), (-16.0, 7.5), (-21.5, 7.5), (-21.5, 0)]
innen = [(0, 0), (0, 6.75), (-2.5, 6.75), (-2.5, 4.0), (-4.0, 4.0), (-4.0, 4.75), (-5.5, 4.75), (-5.5, 4.0), (-7.5, 2.0), (-21.5, 2.0), (-21.5, 0)]
def drehteil(profil):
    pts = [(r_, -(L_FUSS + x_)) for x_, r_ in profil]
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()
fuss_roh = drehteil(aussen).cut(drehteil(innen))
for k, (bx, by) in enumerate(ecken):
    cx, cy = bx + BLK / 2, by + BLK / 2
    teile.append((f"Fuss_{k+1}", fuss_roh.translate(cq.Vector(cx, cy, 0))))
    z_k0, z_k1 = -(L_FUSS - 5.5), -(L_FUSS - 7.5)
    kopf = cq.Solid.makeCone(4.0, 1.5, z_k1 - z_k0, cq.Vector(cx, cy, z_k0), cq.Vector(0, 0, 1))
    sc = cq.Workplane("XY").center(cx, cy).circle(D_BL / 2).extrude(L_FUSS - 7.5 + T_DECKEL_BASS + 12).translate((0, 0, z_k1)).val().fuse(kopf)
    teile.append((f"Fuss_Schraube_{k+1}", sc))
# ---------- Ausgabe ----------
teile = [("Front", front), ("Rueckteil", rueck), ("Seitenteil_links", sl), ("Seitenteil_rechts", sr), ("Bassboden", boden)] + teile + klappen
FARBEN = [("Gaze", (0.78, 0.80, 0.82)), ("Fuss_Schraube", (0.6, 0.6, 0.62)), ("Fuss", (0.28, 0.20, 0.14)), ("Bassschild", (0.85, 0.68, 0.25)),
          ("Front", (0.78, 0.60, 0.38)), ("Horn", (0.05, 0.05, 0.05)), ("Knopfzylinder", (0.95, 0.95, 0.92)), ("Knopf", (0.15, 0.15, 0.15)), ("Filzeinlage", (0.55, 0.55, 0.20)),
          ("Rueck", (0.74, 0.56, 0.36)), ("Seiten", (0.70, 0.52, 0.33)), ("Bassboden", (0.90, 0.82, 0.62)), ("Bassdeckel_Auflage", (0.60, 0.45, 0.28)),
          ("Bassdeckel", (0.30, 0.22, 0.15)), ("Deckelauflage", (0.60, 0.45, 0.28)), ("Eckblock", (0.55, 0.40, 0.25)), ("Innenleiste", (0.55, 0.40, 0.25)),
          ("HB_Stimmplatte", (0.80, 0.82, 0.86)), ("HB_", (0.65, 0.75, 0.88)), ("Begleiter_Stimmplatte", (0.80, 0.82, 0.86)), ("Begleiter_Sole", (0.55, 0.68, 0.45)),
          ("Begleiter_Keil", (0.90, 0.82, 0.62)), ("Begleiter", (0.62, 0.72, 0.55)), ("Lufttaste_Filz", (0.85, 0.15, 0.15)), ("Luftknopf", (0.15, 0.15, 0.15)),
          ("Lufthebel_Lagerbock_Schraube", (0.40, 0.40, 0.42)), ("Lufthebel_Lagerbock", (0.25, 0.75, 0.35)), ("Lufthebel_Achse", (0.55, 0.55, 0.60)), ("Lufthebel", (0.70, 0.72, 0.78)),
          ("Luftklappe_Leder", (0.45, 0.30, 0.20)), ("Luftklappe_Filz", (0.85, 0.85, 0.80)), ("Luftklappe", (0.20, 0.20, 0.22))]
def farbe(n):
    if n.startswith(("Klappe_", "Begleiterklappe_")): return (0.45, 0.30, 0.20) if "Leder" in n else (0.85, 0.85, 0.80) if "Filz" in n else (0.20, 0.20, 0.22)
    for p_, c_ in FARBEN:
        if n.startswith(p_) and c_: return c_
    print("FARBE ohne Zuordnung:", n); return (0.6, 0.6, 0.6)
if not os.environ.get("OHNE_MECHANIK"): exec(open("mech_strasser.py").read())
a = cq.Assembly(name="Bassteil_Strasser")
for n, s_ in teile:
    a.add(s_, name=n, color=cq.Color(*farbe(n)))
a.save(OUT)
print("gespeichert", OUT, len(teile), "Teile")
