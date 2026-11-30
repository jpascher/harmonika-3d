# Bassteil Strasser dreireihig (1955), traditionell - als Variante des Standard-Bassteils Helikon 4/5
# (kugellager/kugel_bass2.py): gleicher Aufbau, nur die Abmessungen nach Johanns Strasser-Zeichnungen (30.11.2026).
# Aufruf: python3 strasser_kb.py <ausgabe.step>
# Quellen: Abmessungen.dxf (Schnitt: Deckel, Bassboden, Kammern 55 hoch, Stirnwand, schraeges abgesenktes Begleiterbrett,
# Begleiterstimmstock, Bassklappe, Achsen), strasser_front.dxf (Knopf- und Hornbohrungen), strasser_bassschild.dxf,
# strasser_deckel.dxf (Deckel: fest ueber die ganze Flaeche, vorne schmaler abnehmbarer Teil mit 2 Rosetten + Luftknopf),
# strasser_boden.dxf (6 Grundbassklappen, Teilung 47), strasser_boden2.dxf (Begleiterbrett: 5 Begleiter O18 Teilung 36,
# Luftklappe), strasser_trennwand.dxf (7 Trennwaende), strasser_begleiter.dxf (Begleiterstimmstock, je Begleiter 4 Kanzellen).
# Achsen wie kugel_bass2.py: X = Laenge, Y = Tiefe (0 = Rueckteil aussen, B = Front aussen), Z ab Deckel aussen Richtung Balg.
# Abweichungen zum Standard-Bassteil: Deckel ist die ganze Grundplatte (Rahmen steht darauf), Luftknopf statt Lufttaste,
# Bassklappen sechseckig, Begleiterklappen rund, Teiler flach (Schnitt), innere Knopfreihe (Begleiter) in 7 mm hohen
# Messinghuelsen auf dem Bassschild, keine Zusatzkammer.
import sys, os, math, ezdxf, ezdxf.path, cadquery as cq
from ezdxf import bbox
H = os.path.dirname(os.path.abspath(__file__))
KB = os.path.join(os.path.dirname(H), "kugellager")
OUT = sys.argv[1]
D, L, B = 5.0, 300.0, 185.0                                    # Gehaeuse aussen 300 x 185, Wand 5
H_RAHMEN, H_ZW = 68.0, 26.0                                    # Rahmen bis 68 (Front.dxf), Balgrahmen 68..94
T_DECKEL = 4.0
Z_UB, Z_OB = 21.0, 24.0                                        # Bassboden (Schnitt: Oberseite 24)
Z_KT = 79.0                                                    # Kammer-Oberkante: Trennwaende 55 hoch
T_LEDER, T_FILZ, T_KDECK = 0.5, 4.0, 0.5
T_KL = T_FILZ + T_KDECK
Z_KL_U = Z_UB - T_KL - T_LEDER
Y_BR0, Z_BR0 = 112.0, 62.0                                     # Begleiterbrett: Innenflaeche an der Stirnflaeche (Schnitt)
ALPHA = math.degrees(math.atan2(7.35, 62.53)); TA = math.tan(math.radians(ALPHA)); CA = math.cos(math.radians(ALPHA))
T_BRETT = 4.0
def box(x0, x1, y0, y1, z0, z1):
    return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))
def stab(p0, p1, d):
    p0, p1 = cq.Vector(*p0), cq.Vector(*p1); v = p1 - p0
    return cq.Solid.makeCylinder(d / 2, v.Length, p0, v.normalized())
def kugel(p, d): return cq.Solid.makeSphere(d / 2 + 0.01, cq.Vector(*p), angleDegrees1=-90, angleDegrees2=90)
def pfad(pts, d):
    s = None
    for a, b in zip(pts[:-1], pts[1:]):
        seg = stab(a, b, d).fuse(kugel(b, d)); s = seg if s is None else s.fuse(seg)
    return s.fuse(kugel(pts[0], d))
def pts_of(e, tol=0.1):
    p = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(tol)]
    q = [p[0]] + [b_ for a_, b_ in zip(p[:-1], p[1:]) if math.dist(a_, b_) > 1e-6]
    if len(q) > 2 and math.dist(q[0], q[-1]) < 1e-6: q = q[:-1]
    return q
def prisma_xy(pts, z0, z1): return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0)).val()
def mod(n): return os.path.join(H, n)
def schraeg(s): return s.rotate(cq.Vector(0, Y_BR0, Z_BR0), cq.Vector(1, Y_BR0, Z_BR0), ALPHA)
def lbox(x0, x1, y0, y1, z0, z1):
    return schraeg(box(x0, x1, Y_BR0 + y0, Y_BR0 + y1, Z_BR0 + z0, Z_BR0 + z1))
def lzyl(x, yl_, r, z0, z1):                                   # Zylinder senkrecht zum Brett
    return schraeg(cq.Solid.makeCylinder(r, z1 - z0, cq.Vector(x, Y_BR0 + yl_, Z_BR0 + z0)))
def yl(Yp): return (Yp - Y_BR0) / CA
def yg(yl_): return Y_BR0 + yl_ * CA                           # Brettlaenge -> Grundriss-Y
def z_innen(Yp): return Z_BR0 + (Yp - Y_BR0) * TA
def z_kl_u(Yp): return z_innen(Yp) - (T_KL + T_LEDER) / CA
def teil(n): return [k for k, (n_, _) in enumerate(teile) if n_ == n][0]
teile, mech = [], []
INNEN = box(D, L - D, D, B - D, -20, 300)

# ---------------- Rahmen (steht auf dem Deckel), Front nach Front.dxf, Hoerner ----------------
FD = ezdxf.readfile(mod("strasser_front.dxf")).modelspace()
FX = lambda x_: x_ + 300.15                                     # Front.dxf (von aussen, Mitte -150.15) -> X
FZ = lambda y_: y_ + 0.1                                        # Unterkante = Deckel aussen
_kc = [c for c in FD.query("CIRCLE") if c.dxf.radius < 6]
kn = []                                                         # (X, Z, r, reihe, index)
for rr, rad in ((1, 5.5), (2, 5.0)):
    cs = sorted([c for c in _kc if abs(c.dxf.radius - rad) < 0.05], key=lambda c: c.dxf.center.x)
    kn += [(round(FX(c.dxf.center.x), 2), round(FZ(c.dxf.center.y), 2), rad, rr, i + 1) for i, c in enumerate(cs)]
def knopf(rr, i): return [k for k in kn if k[3] == rr and k[4] == i][0]
hoerner_xz = sorted({(round(FX(c.dxf.center.x), 2), round(FZ(c.dxf.center.y), 2)) for c in FD.query("CIRCLE") if abs(c.dxf.radius - 8.5) < 0.05})
front = box(0, L, B - D, B, T_DECKEL, H_RAHMEN)
for X_, Z_, r_, rr, i_ in kn: front = front.cut(stab((X_, B - D - 1, Z_), (X_, B + 1, Z_), 2 * r_))
for X_, Z_ in hoerner_xz: front = front.cut(stab((X_, B - D - 1, Z_), (X_, B + 1, Z_), 17.0))
teile += [("Front", front), ("Rueckteil", box(0, L, 0, D, T_DECKEL, H_RAHMEN)),
          ("Seitenteil_links", box(0, D, D, B - D, T_DECKEL, H_RAHMEN)), ("Seitenteil_rechts", box(L - D, L, D, B - D, T_DECKEL, H_RAHMEN))]
RAHMEN_ = ("Front", "Rueckteil", "Seitenteil_links", "Seitenteil_rechts")
z0, z1 = H_RAHMEN, H_RAHMEN + H_ZW
_zA = [(0, 6), (12, 18), (24, H_ZW)]; _zB = [(6, 12), (18, 24)]
def _ecken_weg(s_, xr_, yr_, zl_):
    for (xa_, xb_) in xr_:
        for (ya_, yb_) in yr_:
            for (za_, zb_) in zl_: s_ = s_.cut(box(xa_, xb_, ya_, yb_, z0 + za_, z0 + zb_))
    return s_
_ex = [(-1, D), (L - D, L + 1)]; _ey = [(-1, D), (B - D, B + 1)]
bg_v = _ecken_weg(box(0, L, B - D, B, z0, z1), _ex, [(B - D - 1, B + 1)], _zA)
bg_h = _ecken_weg(box(0, L, 0, D, z0, z1), _ex, [(-1, D + 1)], _zA)
bg_l = _ecken_weg(box(0, D, 0, B, z0, z1), [(-1, D + 1)], _ey, _zB)
bg_r = _ecken_weg(box(L - D, L, 0, B, z0, z1), [(L - D - 1, L + 1)], _ey, _zB)
B_EL, H_EL = 10.0, 6.0
_xi0, _xi1, _yi0, _yi1 = D, L - D, D, B - D
teile += [("Balgrahmen_vorne", bg_v), ("Balgrahmen_hinten", bg_h), ("Balgrahmen_links", bg_l), ("Balgrahmen_rechts", bg_r),
          ("Balgrahmen_Einsatzleiste_hinten", box(_xi0, _xi1 - B_EL, _yi0, _yi0 + B_EL, z1 - H_EL, z1)),
          ("Balgrahmen_Einsatzleiste_rechts", box(_xi1 - B_EL, _xi1, _yi0, _yi1 - B_EL, z1 - H_EL, z1)),
          ("Balgrahmen_Einsatzleiste_vorne", box(_xi0 + B_EL, _xi1, _yi1 - B_EL, _yi1, z1 - H_EL, z1)),
          ("Balgrahmen_Einsatzleiste_links", box(_xi0, _xi0 + B_EL, _yi0 + B_EL, _yi1, z1 - H_EL, z1))]
HD = ezdxf.readfile(mod("horn.dxf")).modelspace()
segs = []
for e in HD.query('LINE ARC'):
    if e.dxftype() == "LINE" and abs(e.dxf.start.y) < 1e-6 and abs(e.dxf.end.y) < 1e-6: continue
    segs.append([(round(q.x, 4), round(q.y, 4)) for q in ezdxf.path.make_path(e).flattening(0.08)])
kette = segs.pop(0)
while segs:
    for i, s in enumerate(segs):
        if math.dist(s[0], kette[-1]) < 0.05: kette += s[1:]; segs.pop(i); break
        if math.dist(s[-1], kette[-1]) < 0.05: kette += s[::-1][1:]; segs.pop(i); break
    else: raise SystemExit("Hornprofil nicht geschlossen")
horn_prof = kette[:-1] if math.dist(kette[0], kette[-1]) < 0.05 else kette
for i, (X_, Z_) in enumerate(hoerner_xz):
    w = cq.Workplane("XY").polyline([(r_, a_) for a_, r_ in horn_prof]).close().revolve(360, (0, 0, 0), (0, 1, 0))
    teile.append((f"Horn_{i+1}", w.val().translate(cq.Vector(X_, B - 4.01, Z_))))
HORNLOCH = [stab((X_, B - D - 30, Z_), (X_, B + 1, Z_), 18.0) for X_, Z_ in hoerner_xz]
print("Rahmen 300 x 185 x", H_RAHMEN, "auf dem Deckel, Knoepfe", [(k[3], k[0], k[1]) for k in kn], "Hoerner", hoerner_xz)

# ---------------- Bassboden mit sechseckigen Oeffnungen, Bassklappen (strasser_boden.dxf) ----------------
from shapely.geometry import Polygon as SPoly, Point as SPt
B_SL = 2.25                                                    # seitliche Leisten bis an die aeusseren Trennwaende
Y_FL = 112.0                                                   # Stirnflaeche der Basskammern (Vorderleiste 6 = Stirnwand 4 + Brett 2)
Y_LV0, Y_LV1 = 106.0, Y_FL
B1D = ezdxf.readfile(mod("strasser_boden.dxf")).modelspace()
RAND_O = 3.5
boden = box(D + B_SL, L - D - B_SL, D, Y_FL, Z_UB, Z_OB)
bass_hex, bass_kl = [], []
for e in sorted(B1D.query('LWPOLYLINE'), key=lambda e: bbox.extents([e]).extmin.x):
    if not e.closed or len(e) < 6: continue
    hx = SPoly([(p[0] + 300.0, 110.57 - p[1]) for p in e.get_points()]).buffer(0)
    oe = hx.buffer(-RAND_O, join_style=2)
    boden = boden.cut(prisma_xy(list(oe.exterior.coords)[:-1], Z_UB - 1, Z_OB + 1))
    bass_hex.append(hx); x0_, y0_, x1_, y1_ = hx.bounds; bass_kl.append((x0_, x1_, y0_, y1_))
teile.append(("Bassboden", boden))
for i, hx in enumerate(bass_hex):
    hp_ = list(hx.exterior.coords)[:-1]; hi_ = list(hx.buffer(-0.5, join_style=2).exterior.coords)[:-1]
    teile.append((f"Bassklappe_{i+1}_Leder", prisma_xy(hp_, Z_UB - T_LEDER, Z_UB)))
    teile.append((f"Bassklappe_{i+1}_Filz", prisma_xy(hi_, Z_UB - T_LEDER - T_FILZ, Z_UB - T_LEDER)))
    teile.append((f"Bassklappe_{i+1}", prisma_xy(hi_, Z_KL_U, Z_UB - T_LEDER - T_FILZ)))
print("Bassboden: Klappen", len(bass_kl), [(round((k[0] + k[1]) / 2, 1), round(k[2], 1), round(k[3], 1)) for k in bass_kl])

# ---------------- Basskammern: 7 Trennwaende Teilung 47 (3.5), 98 lang, 55 hoch ----------------
L_TW, T_TW = 98.0, 3.5
Y_TW1 = Y_LV1 - 3.0; Y_TW0 = Y_TW1 - L_TW
Y_LH0, Y_LH1 = D, Y_TW0 + 3.0                                  # Hinterleiste 5..14 (Schnitt)
TW_X = [D + B_SL + 47.0 * i for i in range(7)]
lh = box(D + B_SL, L - D - B_SL, Y_LH0, Y_LH1, Z_OB, Z_KT); lv = box(D + B_SL, L - D - B_SL, Y_LV0, Y_LV1, Z_OB, Z_KT)
teile += [("Basskammer_Leiste_links", box(D, D + B_SL, Y_LH0, Y_LV1, Z_UB, Z_KT)), ("Basskammer_Leiste_rechts", box(L - D - B_SL, L - D, Y_LH0, Y_LV1, Z_UB, Z_KT))]
for i, x_ in enumerate(TW_X):
    tw_ = box(x_, x_ + T_TW, Y_TW0, Y_TW1, Z_OB, Z_KT)
    teile.append((f"Basskammer_Trennwand_{i+1}", tw_)); lh = lh.cut(tw_); lv = lv.cut(tw_)
teile += [("Basskammer_Leiste_hinten", lh), ("Basskammer_Leiste_vorne", lv)]
# Teiler flach nach dem Schnitt: 1.5 stark bei Z 50, von der Stirnwand bis Y 38, beidseits 1 mm in die Trennwaende genutet
T_TEIL, T_NUT = 1.5, 1.0
Z_TEIL, Y_TEIL0 = 50.0, 38.0
def teiler_xy(x0_, x1_): return box(x0_, x1_, Y_TEIL0, Y_LV0, Z_TEIL, Z_TEIL + T_TEIL)
for i in range(len(TW_X) - 1):
    teile.append((f"Basskammer_Teiler_{i+1}", teiler_xy(TW_X[i] + T_TW - T_NUT, TW_X[i + 1] + T_NUT)))
for k_ in [k for k, (n_, _) in enumerate(teile) if n_.startswith("Basskammer_Trennwand_")]:
    s_ = teile[k_][1]
    for i in range(len(TW_X) - 1): s_ = s_.cut(teiler_xy(TW_X[i] + T_TW - T_NUT - 0.05, TW_X[i + 1] + T_NUT + 0.05))
    teile[k_] = (teile[k_][0], s_)
# Helikon-Stimmplatten wie beim Standard-Bassteil: Rand 2 oben auf den Waenden, Keil 5 -> 16 nach innen in die Kammer
T_DUENN, T_DICK, T_RAND, RUECK = 5.0, 16.0, 2.0, 2.0
Z1 = Z_KT
pl_info = []
for i in range(len(TW_X) - 1):
    xm0, xm1 = TW_X[i] + T_TW / 2, TW_X[i + 1] + T_TW / 2
    PX0, PX1 = xm0 + 0.5, xm1 - 0.5
    PY0, PY1 = Y_TW0, Y_TW1
    breit = PX1 - PX0
    pl = box(PX0, PX1, PY0, PY1, Z1, Z1 + T_RAND)
    a0, a1, b0, b1 = Y_LH1 + 0.5, Y_LV0 - 0.5, PX0 + RUECK, PX1 - RUECK
    prof = [(a0, Z1), (a1, Z1), (a1, Z1 + T_RAND - T_DICK), (a0, Z1 + T_RAND - T_DUENN)]
    pl = pl.fuse(cq.Workplane("YZ").polyline(prof).close().extrude(b1 - b0).translate((b0, 0, 0)).val())
    for (o_, sb, sll) in [(4.1, 7.5, 51.0), (14.9, 9.2, 71.5), (26.9, 9.2, 71.5), (39.4, 7.5, 51.0)]:   # Markus-Muster auf 46 Breite
        o_ = o_ * breit / 53.0 + (breit - breit) / 2
        pl = pl.cut(box(PX0 + o_, PX0 + o_ + sb, PY1 - 5.5 - sll, PY1 - 5.5, Z1 - T_DICK - 1, Z1 + T_RAND + 1))
    teile.append((f"Stimmplatte_{i+1}", pl)); pl_info.append((i + 1, PX0, PX1, PY0, PY1, breit))
D_HAKEN, L_KURZ = 1.8, 5.0
ZH = Z1 + T_RAND + D_HAKEN / 2
def haken_pl(xc, py_, dy_, l_lang, leiste):
    hk = stab((xc, py_, ZH - l_lang), (xc, py_, ZH + 0.3), D_HAKEN).fuse(stab((xc, py_ - dy_ * 0.3, ZH), (xc, py_ + dy_ * L_KURZ, ZH), D_HAKEN)).clean()
    _i = teil(leiste)
    teile[_i] = (teile[_i][0], teile[_i][1].cut(stab((xc, py_, ZH - l_lang - 0.5), (xc, py_, Z1 + 0.1), D_HAKEN)))
    return hk
for (nr, x0_, x1_, y0_, y1_, br_) in pl_info:
    xc = (x0_ + x1_) / 2; off = 0.1 + D_HAKEN / 2
    teile.append((f"Stimmplatte_{nr}_Haken_hinten", haken_pl(xc, y0_ - off, 1, 15.0, "Basskammer_Leiste_hinten")))
    teile.append((f"Stimmplatte_{nr}_Haken_vorne", haken_pl(xc, y1_ + off, -1, 8.5, "Basskammer_Leiste_vorne")))
print("Basskammern: Trennwaende X", TW_X, "Kammern", len(pl_info), "Platten", [round(p[5], 1) for p in pl_info], "x", L_TW,
      "| Kammer innen Y", Y_LH1, "-", Y_LV0, "Z", Z_OB, "-", Z_KT)

# ---------------- schraeges, abgesenktes Begleiterbrett (strasser_boden2.dxf, Brettlaenge ab der Stirnflaeche) ----------------
B2D = ezdxf.readfile(mod("strasser_boden2.dxf")).modelspace()
B2X = lambda x_: x_ + 292.86                                   # Brett 285 breit, mittig
B2L = lambda y_: 67.19 - y_                                    # y 67.19 = Stirnwand -> Laenge auf dem Brett
BG_C = sorted((B2X(c.dxf.center.x), B2L(c.dxf.center.y), c.dxf.radius) for c in B2D.query("CIRCLE"))
_lr = sorted([bbox.extents([e]) for e in B2D.query('LWPOLYLINE') if e.closed and bbox.extents([e]).size.y < 20], key=lambda b_: b_.size.x)
LO = (B2X(_lr[0].extmin.x), B2X(_lr[0].extmax.x), B2L(_lr[0].extmax.y), B2L(_lr[0].extmin.y))      # Luftoeffnung (Brettsystem)
LKR = (B2X(_lr[1].extmin.x), B2X(_lr[1].extmax.x), B2L(_lr[1].extmax.y), B2L(_lr[1].extmin.y))     # Luftklappe
brett = lbox(D, L - D, -3.0, yl(B - D) + 5, 0, T_BRETT).intersect(INNEN)
for (x_, l_, r_) in BG_C: brett = brett.cut(lzyl(x_, l_, r_, -5, T_BRETT + 5))
brett = brett.cut(lbox(LO[0], LO[1], LO[2], LO[3], -5, T_BRETT + 5))
brett = brett.cut(box(0, L, 0, Y_FL - 2.0, 0, 200))           # 2 mm Nut in der Vorderleiste
teile[teil("Basskammer_Leiste_vorne")] = ("Basskammer_Leiste_vorne", teile[teil("Basskammer_Leiste_vorne")][1].cut(brett))
for _n in ("Basskammer_Leiste_links", "Basskammer_Leiste_rechts"):
    teile[teil(_n)] = (_n, teile[teil(_n)][1].cut(brett))
teile.append(("Begleiterbrett", brett))
_ueber = lbox(-10, L + 10, 0, yl(B - D) + 20, 0, 60).intersect(box(-10, L + 10, Y_LV1, B + 10, 0, 200))
for _n in ("Basskammer_Leiste_links", "Basskammer_Leiste_rechts"):
    _x0 = D if _n.endswith("links") else L - D - B_SL
    teile[teil(_n)] = (_n, box(_x0, _x0 + B_SL, Y_LH0, B - D, Z_UB, Z_KT).cut(_ueber).cut(brett))
_zfr = max(k[1] for k in kn) + 3.75 + 1.5
_fx0, _fx1 = min(k[0] for k in kn) - 9.0, max(k[0] for k in kn) + 9.0
_fl = box(D + B_SL, L - D - B_SL, B - D - 6.0, B - D, _zfr, 120)
_fl = _fl.fuse(box(D + B_SL, _fx0, B - D - 6.0, B - D, Z_UB, 120)).fuse(box(_fx1, L - D - B_SL, B - D - 6.0, B - D, Z_UB, 120))
for h_ in HORNLOCH: _fl = _fl.cut(h_)
teile.append(("Begleiterbrett_Leiste_vorne", _fl.cut(_ueber).cut(brett).clean()))
# Klappen unter dem Brett: Begleiter rund O24 (Oeffnung O18), Luftklappe 69 x 15.5
R_BK = 12.0
begl_kl = []
for i, (x_, l_, r_) in enumerate(BG_C):
    nm = f"Begleiterklappe_{i+1}"
    teile.append((nm + "_Leder", lzyl(x_, l_, R_BK, -T_LEDER, 0)))
    teile.append((nm + "_Filz", lzyl(x_, l_, R_BK - 0.5, -T_LEDER - T_FILZ, -T_LEDER)))
    teile.append((nm, lzyl(x_, l_, R_BK - 0.5, -T_LEDER - T_KL, -T_LEDER - T_FILZ)))
    begl_kl.append((x_ - R_BK, x_ + R_BK, yg(l_ - R_BK), yg(l_ + R_BK)))
def schraeg_klappe(nm, x0, x1, l0, l1):
    teile.append((nm + "_Leder", lbox(x0, x1, l0, l1, -T_LEDER, 0)))
    teile.append((nm + "_Filz", lbox(x0 + 0.5, x1 - 0.5, l0 + 0.5, l1 - 0.5, -T_LEDER - T_FILZ, -T_LEDER)))
    teile.append((nm, lbox(x0 + 0.5, x1 - 0.5, l0 + 0.5, l1 - 0.5, -T_LEDER - T_KL, -T_LEDER - T_FILZ)))
schraeg_klappe("Luftklappe", *LKR)
luft_kl = (LKR[0], LKR[1], yg(LKR[2]), yg(LKR[3]))
print("Begleiterbrett: Neigung", round(ALPHA, 2), "Grad, Z", Z_BR0, "-", round(z_innen(B - D), 1), "| Begleiter X", [round(c[0], 1) for c in BG_C],
      "Brett-Laenge", BG_C[0][1], "| Luftoeffnung", [round(v, 1) for v in LO])
# Begleiterstimmstock (strasser_begleiter.dxf): Block 186, je Begleiter 4 Kanzellen 15 breit / 45 hoch, Sole 28
GD = ezdxf.readfile(mod("strasser_begleiter.dxf")).modelspace()
_bgm = sum(c.dxf.center.x for c in GD.query('CIRCLE')) / len(GD.query('CIRCLE'))
BGX = sum(c[0] for c in BG_C) / len(BG_C) - _bgm
yc = BG_C[0][1]
T_SOLE, B_ST, H_ST, K_T, K_H = 3.0, 20.0, 50.0, 9.5, 45.0
T_SPL, B_SPL, H_SPL = 2.5, 13.8, 47.0
A_SL, B_SL_Z, L_SL_Z, Z_SL0, Z_NIET, D_NIET = 7.0, 2.6, 34.0, 6.0, 3.0, 1.6
_so = [bbox.extents([e]) for e in GD.query('LWPOLYLINE[layer=="2-BassgestängeQuer"]') if bbox.extents([e]).size.x > 150][0]
bx0, bx1 = _so.extmin.x + BGX, _so.extmax.x + BGX
B_SO = _so.size.y
L_VERL = 10.0
so0, so1 = bx0 - L_VERL, bx1 + L_VERL
sole = lbox(so0, so1, yc - B_SO / 2, yc + B_SO / 2, T_BRETT, T_BRETT + T_SOLE)
blk = lbox(bx0, bx1, yc - B_ST / 2, yc + B_ST / 2, T_BRETT + T_SOLE, T_BRETT + T_SOLE + H_ST)
kz = sorted({(round(bbox.extents([e]).extmin.x, 2), round(bbox.extents([e]).extmax.x, 2)) for e in GD.query('LWPOLYLINE[layer=="KANZELLE"]')})
n_spl = 0
for (k0, k1) in kz:
    x0_, x1_ = k0 + BGX, k1 + BGX; xm_ = (x0_ + x1_) / 2
    for sg in (-1, 1):
        ya, yb = (yc - B_ST / 2, yc - B_ST / 2 + K_T) if sg < 0 else (yc + B_ST / 2 - K_T, yc + B_ST / 2)
        blk = blk.cut(lbox(x0_, x1_, ya - (1 if sg < 0 else 0), yb + (1 if sg > 0 else 0), T_BRETT + T_SOLE - 1, T_BRETT + T_SOLE + K_H))
        sole = sole.cut(lbox(x0_ + 0.5, x1_ - 0.5, ya, yb, T_BRETT - 1, T_BRETT + T_SOLE + 1))
        yp0, yp1 = (yc - B_ST / 2 - T_SPL, yc - B_ST / 2) if sg < 0 else (yc + B_ST / 2, yc + B_ST / 2 + T_SPL)
        n_spl += 1
        zb_ = T_BRETT + T_SOLE + 0.5
        spl_ = lbox(xm_ - B_SPL / 2, xm_ + B_SPL / 2, yp0, yp1, zb_, zb_ + H_SPL)
        for dx_ in (-A_SL / 2, A_SL / 2):
            spl_ = spl_.cut(lbox(xm_ + dx_ - B_SL_Z / 2, xm_ + dx_ + B_SL_Z / 2, yp0 - 1, yp1 + 1, zb_ + Z_SL0, zb_ + Z_SL0 + L_SL_Z))
            spl_ = spl_.cut(schraeg(stab((xm_ + dx_, Y_BR0 + yp0 - 1, Z_BR0 + zb_ + Z_NIET), (xm_ + dx_, Y_BR0 + yp1 + 1, Z_BR0 + zb_ + Z_NIET), D_NIET)))
        teile.append((f"Begleiter_Stimmplatte_{n_spl}", spl_))
H_ST2 = 10.0
sole_huelle = lbox(so0, so1, yc - B_SO / 2, yc + B_SO / 2, T_BRETT, T_BRETT + T_SOLE)
schr_st = []
for sg, xe in ((-1, bx0), (1, bx1)):
    xa2, xb2 = sorted((xe, xe + sg * L_VERL))
    ext = lbox(xa2, xb2, yc - B_ST / 2, yc + B_ST / 2, T_BRETT + T_SOLE, T_BRETT + H_ST2)
    xs_ = (xa2 + xb2) / 2
    sc_ = schraeg(stab((xs_, Y_BR0 + yc, Z_BR0 + 0.5), (xs_, Y_BR0 + yc, Z_BR0 + T_BRETT + H_ST2), 3.0).fuse(
        stab((xs_, Y_BR0 + yc, Z_BR0 + T_BRETT + H_ST2), (xs_, Y_BR0 + yc, Z_BR0 + T_BRETT + H_ST2 + 2.0), 5.5)))
    blk = blk.fuse(ext.cut(sole_huelle).cut(sc_)).clean()
    schr_st.append(sc_)
_b3 = teile[teil("Begleiterbrett")][1]
for sc_ in schr_st: _b3 = _b3.cut(sc_)
teile[teil("Begleiterbrett")] = ("Begleiterbrett", _b3)
sole = sole.cut(schr_st[0]).cut(schr_st[1])
teile += [("Begleiter_Sole", sole), ("Begleiterstimmstock", blk)]
teile += [(f"Begleiterstimmstock_{j_+1}_Schraube", sc_) for j_, sc_ in enumerate(schr_st)]
print("Begleiterstimmstock: Kanzellen", 2 * len(kz), "Stimmplatten", n_spl, "Block X", round(bx0, 1), "-", round(bx1, 1), "Brett-Laenge Mitte", yc)

# ---------------- Bassdeckel (strasser_deckel.dxf): feste Grundplatte ueber die ganze Flaeche, vorne schmaler Teil ----------------
DM = ezdxf.readfile(mod("strasser_deckel.dxf")).modelspace()
DX = lambda x_: x_ - 1.65; DY = lambda y_: -y_ - 1.92
_ds = [e for e in DM.query('LWPOLYLINE') if e.closed and bbox.extents([e]).size.y < 70][0]
Y_FUGE = DY(bbox.extents([_ds]).extmax.y)
deckel_f = box(0, L, 0, B, 0, T_DECKEL).cut(box(D, L - D, Y_FUGE, B - D, -1, T_DECKEL + 1))
deckel_s = box(D, L - D, Y_FUGE, B - D, 0, T_DECKEL)
_ros = sorted({(round(DX(c.dxf.center.x), 2), round(DY(c.dxf.center.y), 2), round(c.dxf.radius, 2)) for c in DM.query("CIRCLE") if c.dxf.radius > 4.5})
LT_X, LT_Y, LK_R = [(round(DX(c.dxf.center.x), 2), round(DY(c.dxf.center.y), 2), c.dxf.radius) for c in DM.query("CIRCLE") if c.dxf.radius < 4.5][0]
for (x_, y_, r_) in _ros: deckel_s = deckel_s.cut(cq.Solid.makeCylinder(r_, T_DECKEL + 2, cq.Vector(x_, y_, -1)))
deckel_s = deckel_s.cut(cq.Solid.makeCylinder(LK_R, T_DECKEL + 2, cq.Vector(LT_X, LT_Y, -1)))
B_AUF = 6.0
FI_ = B - D
_kx0 = min(k[0] for k in kn) - 9.0; _kx1 = max(k[0] for k in kn) + 9.0
_dv = [box(D + B_AUF, _kx0, FI_ - B_AUF, FI_, T_DECKEL, Z_UB), box(_kx1, L - D - B_AUF, FI_ - B_AUF, FI_, T_DECKEL, Z_UB)]
for j_ in range(2):
    for h_ in HORNLOCH: _dv[j_] = _dv[j_].cut(h_)
teile += [("Deckelauflage_hinten", box(D, L - D, D, D + B_AUF, T_DECKEL, Z_UB)),
          ("Deckelauflage_links", box(D, D + B_AUF, D + B_AUF, FI_, T_DECKEL, Z_UB)),
          ("Deckelauflage_rechts", box(L - D - B_AUF, L - D, D + B_AUF, FI_, T_DECKEL, Z_UB)),
          ("Deckelauflage_vorne_links", _dv[0]), ("Deckelauflage_vorne_rechts", _dv[1])]
_r1 = sorted(k[0] for k in kn if k[3] == 1); _lu = [(a_ + b_) / 2 for a_, b_ in zip(_r1[:-1], _r1[1:])]
_kl_x = [min(_lu, key=lambda x_: abs(x_ - (_kx0 + (_kx1 - _kx0) * f_))) for f_ in (1 / 3, 2 / 3)]
for j_, xk_ in enumerate(_kl_x):
    teile.append((f"Deckelauflage_Klotz_vorne_{j_+1}", box(xk_ - 4.0, xk_ + 4.0, FI_ - B_AUF, FI_, T_DECKEL, T_DECKEL + 4.0)))
BLK, D_DS, D_BL, L_FUSS = 15.0, 3.5, 3.0, 21.5
_xi0, _xi1, _yi0, _yi1 = D + B_AUF, L - D - B_AUF, D + B_AUF, FI_ - B_AUF
_ecken = [(_xi0, _yi0, 15.5), (_xi1 - BLK, _yi0, 15.5), (_xi0, _yi1 - BLK, B - 15.5), (_xi1 - BLK, _yi1 - BLK, B - 15.5)]
_aussen = [(0, 0), (0, 7.0), (-0.5, 7.5), (-3.0, 7.5)]
_c, _r = (-8.889409, 11.283499), 7.0
for i in range(1, 30):
    t_ = math.radians(327.0 - (327.0 - 223.0) * i / 30)
    _aussen.append((_c[0] + _r * math.cos(t_), _c[1] + _r * math.sin(t_)))
_aussen += [(-14.0, 6.5), (-16.0, 6.5), (-16.0, 7.5), (-21.5, 7.5), (-21.5, 0)]
_innen = [(0, 0), (0, 6.75), (-2.5, 6.75), (-2.5, 4.0), (-4.0, 4.0), (-4.0, 4.75), (-5.5, 4.75), (-5.5, 4.0), (-7.5, 2.0), (-21.5, 2.0), (-21.5, 0)]
def _drehteil(profil):
    pts = [(r_, -(L_FUSS + x_)) for x_, r_ in profil]
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0)).val()
_fuss_roh = _drehteil(_aussen).cut(_drehteil(_innen))
_kuppe = [(0.4 + 0.6 * (1 - (r_ / 6.25) ** 2), r_) for r_ in [6.25 - 6.25 * i / 12 for i in range(13)]]
_gp_roh = _drehteil([(-5.5, 0), (-5.5, 4.75), (-4.0, 4.75), (-4.0, 4.0), (-2.5, 4.0), (-2.5, 6.75), (0, 6.75), (0, 6.25)] + _kuppe)
for k, (bx, by, cy) in enumerate(_ecken):
    cx = bx + BLK / 2
    teile.append((f"Eckblock_{k+1}", box(bx, bx + BLK, by, by + BLK, T_DECKEL, Z_UB).cut(cq.Solid.makeCylinder(D_BL / 2, 20, cq.Vector(cx, cy, T_DECKEL - 1)))))
    loch = cq.Solid.makeCylinder(D_DS / 2, T_DECKEL + 2, cq.Vector(cx, cy, -1))
    if cy > Y_FUGE: deckel_s = deckel_s.cut(loch)
    else: deckel_f = deckel_f.cut(loch)
    teile.append((f"Fuss_{k+1}", _fuss_roh.translate(cq.Vector(cx, cy, 0))))
    z_k0, z_k1 = -(L_FUSS - 5.5), -(L_FUSS - 7.5)
    kopf = cq.Solid.makeCone(4.0, 1.5, z_k1 - z_k0, cq.Vector(cx, cy, z_k0), cq.Vector(0, 0, 1))
    teile.append((f"Fuss_{k+1}_Gummipfropfen", _gp_roh.translate(cq.Vector(cx, cy, 0))))
    teile.append((f"Fuss_{k+1}_Schraube", cq.Solid.makeCylinder(D_BL / 2, L_FUSS - 7.5 + T_DECKEL + 12, cq.Vector(cx, cy, z_k1)).fuse(kopf).clean()))
teile.append(("Bassdeckel_Auflage_Fuge", box(_xi0 + BLK + 0.5, _xi1 - BLK - 0.5, Y_FUGE - 3.0, Y_FUGE + 3.0, T_DECKEL, T_DECKEL + 2.0)))
print(f"Deckel: fest 300 x 185 (Rahmen steht darauf), schmaler Teil Y {Y_FUGE:.1f}-{B - D:.1f}, Rosettenloecher {len(_ros)}, Luftknopf X {LT_X} Y {LT_Y}")

# ---------------- Bassschild (Messing 1) mit 7 mm Huelsen fuer die innere Reihe, Knoepfe ----------------
SD = ezdxf.readfile(mod("strasser_bassschild.dxf")).modelspace()
_sp = sorted([e for e in SD.query('LWPOLYLINE[layer=="AUSSCHNEIDEN"]') if e.closed], key=lambda e: -bbox.extents([e]).size.x)
T_SCH, H_HUE, DA_HUE = 1.0, 7.0, 12.0
def xz_platte(pts, y0, t):
    return cq.Workplane("XZ").polyline([(FX(x_), FZ(y_)) for x_, y_ in pts]).close().extrude(-t).translate((0, y0, 0)).val()
schild = xz_platte(pts_of(_sp[0], 0.1), B, T_SCH)
for e in _sp[1:]:
    try: schild = schild.cut(xz_platte(pts_of(e, 0.1), B - 1, T_SCH + 2))
    except Exception as ex: print("Schildfenster uebersprungen", ex)
for c in SD.query('CIRCLE[layer=="AUSSCHNEIDEN"]'):
    schild = schild.cut(stab((FX(c.dxf.center.x), B - 1, FZ(c.dxf.center.y)), (FX(c.dxf.center.x), B + 3, FZ(c.dxf.center.y)), 2 * c.dxf.radius))
for X_, Z_, r_, rr, i_ in kn: schild = schild.cut(stab((X_, B - 1, Z_), (X_, B + 3, Z_), 2 * r_))
teile.append(("Bassschild", schild))
D_ZYL, D_KOPF, H_KOPF, L_ZYL, SPALT = 7.5, 15.5, 4.5, 20.0, 6.5
Y_KN_END = B + SPALT - L_ZYL
for X_, Z_, r_, rr, i_ in kn:
    ya = B + T_SCH + (H_HUE if rr == 2 else 0.0); yk = ya + SPALT; lz = yk - Y_KN_END
    if rr == 2:
        teile.append((f"Huelse_R2_{X_:.0f}", stab((X_, B + T_SCH, Z_), (X_, ya, Z_), DA_HUE).cut(stab((X_, B, Z_), (X_, ya + 1, Z_), 2 * r_))))
        teile.append((f"Filzeinlage_R2_{X_:.0f}", stab((X_, B + T_SCH, Z_), (X_, ya, Z_), 2 * r_).cut(stab((X_, B, Z_), (X_, ya + 1, Z_), D_ZYL))))
    else:
        teile.append((f"Filzeinlage_R1_{X_:.0f}", stab((X_, B - D, Z_), (X_, B, Z_), 2 * r_).cut(stab((X_, B - D - 1, Z_), (X_, B + 1, Z_), D_ZYL))))
    teile.append((f"Knopf_R{rr}_{X_:.0f}", stab((X_, yk, Z_), (X_, yk + H_KOPF, Z_), D_KOPF)))
    teile.append((f"Knopfzylinder_R{rr}_{X_:.0f}", stab((X_, Y_KN_END, Z_), (X_, yk, Z_), D_ZYL)))
print("Bassschild + Huelsen R2", H_HUE, "mm, Knopfzylinder bis Y", Y_KN_END)

# ---------------- Mechanik wie Standard-Bassteil: U-Achsen an der Stirnflaeche ----------------
# Belegung: Grundbass Reihe 1 Knopf i -> Bassklappe i (von links), Begleiter Reihe 2 Knopf j -> Begleiterklappe j; alle entkoppelt.
Y_AX = Y_FL + 2.5; Y_SK = Y_AX + 4.0
Z_BASS = [Z_OB + 0.5, Z_OB + 7.0, Z_OB + 11.5]; Z_BEGL = [Z_BR0 - 14.64, Z_BR0 - 9.84]
Z_RB, R_UE, HUB = Z_BR0 - 13.84, 1.25, 6.0
ach = []
for i, k_ in enumerate(sorted([k for k in kn if k[3] == 1], key=lambda k: k[0])):
    ach.append(dict(art="Bass", kn=[k_], kl=bass_kl[i], nm=f"Bassklappe_{i+1}"))
for i, k_ in enumerate(sorted([k for k in kn if k[3] == 2], key=lambda k: k[0])):
    ach.append(dict(art="Begleiter", kn=[k_], kl=begl_kl[i], nm=f"Begleiterklappe_{i+1}"))
KX = [k[0] for k in kn]
hx_list = []
_r1x = sorted(k[0] for k in kn if k[3] == 1); _r2x = sorted(k[0] for k in kn if k[3] == 2)
XH_FIX = {"Bassklappe_3": _r1x[1] + 5.0, "Begleiterklappe_2": _r2x[0] + 5.0, "Begleiterklappe_3": _r2x[2] + 5.0}   # Hebel zwischen die Knoepfe
L_AX_MIN = 16.0
def frei(x, abst, kx_=None): return all(abs(x - k) >= abst for k in (KX if kx_ is None else kx_)) and all(abs(x - h) >= 5.0 for h in hx_list)
for a in ach:
    k = a["kl"]; xm = (k[0] + k[1]) / 2
    kx_ = None
    for d_ in [0] + [s_ * j_ * 0.1 for j_ in range(1, 300) for s_ in (1, -1)]:
        if k[0] + 4 <= xm + d_ <= k[1] - 4 and frei(xm + d_, 4.9, kx_): a["xh"] = xm + d_; break
    else: a["xh"] = xm; print("WARNUNG Hebel ohne freie Lage", a["nm"])
    kx_ = [kk[0] for kk in a["kn"]]
    if max(kx_ + [a["xh"]]) - min(kx_ + [a["xh"]]) < 24:
        kand = [x_ for x_ in [k[0] + 4 + 0.1 * j_ for j_ in range(int((k[1] - k[0] - 8) / 0.1) + 1)] if frei(x_, 3.5)]
        if kand: a["xh"] = max(kand, key=lambda x_: min(abs(x_ - q_) for q_ in kx_))
    if a["nm"] in XH_FIX: a["xh"] = XH_FIX[a["nm"]]
    hx_list.append(a["xh"])
    xs_ = kx_ + [a["xh"]]; a["x0"], a["x1"] = min(xs_), max(xs_)
    if a["x1"] - a["x0"] < L_AX_MIN:                          # kurze Achse ueber den Knopfschenkel hinaus verlaengert (Platz fuer die Schelle)
        if a["xh"] > kx_[0]: a["x0"] = a["x1"] - L_AX_MIN
        else: a["x1"] = a["x0"] + L_AX_MIN
for art, lv_ in (("Bass", Z_BASS), ("Begleiter", Z_BEGL)):
    for a in sorted([a for a in ach if a["art"] == art], key=lambda a: a["x0"]):
        for z_ in lv_:
            if all(b_.get("z") != z_ or a["x1"] < b_["x0"] - 3 or b_["x1"] < a["x0"] - 3 for b_ in ach if b_ is not a):
                a["z"] = z_; break
        else: a["z"] = lv_[-1]; print("WARNUNG keine freie Ebene", a["nm"])
belegt = []
for a in ach:
    s0_ = 1 if a["art"] == "Bass" else -1
    for kk in a["kn"]: belegt.append((kk[0], min(a["z"], a["z"] + 3 * s0_) - 1.2, max(a["z"], a["z"] + 3 * s0_) + 1.2))
    belegt.append((a["xh"], min(a["z"], a["z"] - 3 * s0_) - 1.2, max(a["z"], a["z"] - 3 * s0_) + 1.2))
DR_F, DI_F, N_F = 0.5, 2.8, 3
D_W = 2.4
L_FED = N_F * (DR_F + 0.15) + DR_F
federn = []
for a in ach:
    for kk_ in a["kn"]:
        x_e = kk_[0]; seite = 1 if abs(x_e - a["x0"]) < 0.01 else -1 if abs(x_e - a["x1"]) < 0.01 else (1 if a["xh"] > x_e else -1)
        federn.append((x_e + seite * 1.3, x_e + seite * (1.3 + L_FED), a["z"], 1 if a["art"] == "Bass" else -1)); a.setdefault("fed", []).append((federn[-1], x_e, seite))
sch = []
def sch_ok(xs_, z0_, z1_, a):
    if any(abs(xs_ - b_[0]) < 2.95 and b_[1] < z1_ and b_[2] > z0_ for b_ in belegt): return False
    if any(min(f_[0], f_[1]) - 1.7 < xs_ < max(f_[0], f_[1]) + 1.7 and z0_ - 0.8 < max(f_[2] - 2.2, f_[2] + f_[3] * 6.6) and min(f_[2] - 2.2, f_[2] + f_[3] * 6.6, f_[2] + 2.2) < z1_ + 0.8 for f_ in federn): return False
    if any(b_ is not a and b_["x0"] - 1.6 < xs_ < b_["x1"] + 1.6 and z0_ - 1.05 < b_["z"] < z1_ + 1.05 for b_ in ach): return False
    if z0_ < Z_UB or z1_ > z_innen(Y_FL) - 0.5: return False
    return all(abs(xs_ - s_[0]) >= 3.2 or s_[2] < z0_ or s_[1] > z1_ for s_ in sch)
for a in ach:
    for seite, x_e in ((1, a["x0"]), (-1, a["x1"])):
        ff = [f_ for f_, xe2, s2 in a.get("fed", []) if s2 == seite and abs(xe2 - x_e) < 0.01]
        x_s = (max(ff[0][0], ff[0][1]) if seite > 0 else min(ff[0][0], ff[0][1])) if ff else x_e + seite * 1.3
        ok = False
        for j_ in range(0, 120):
            xs_ = x_s + seite * (1.7 + 0.5 * j_)
            if not (a["x0"] + 2 < xs_ < a["x1"] - 2): break
            for richt in (-1, 1):
                z0_, z1_ = (a["z"] - 5.8, a["z"] + 2.6) if richt < 0 else (a["z"] - 2.6, a["z"] + 5.8)
                if sch_ok(xs_, z0_, z1_, a): sch.append((xs_, z0_, z1_, richt, a["z"])); a.setdefault("sch", []).append(xs_); ok = True; break
            if ok: break
        if not ok: print("WARNUNG keine Schellenlage", a["nm"])
for i, (xs_, z0_, z1_, richt, za) in enumerate(sch):
    s_ = box(xs_ - 1.5, xs_ + 1.5, Y_FL, Y_FL + 5.29, z0_, z1_)
    s_ = s_.cut(stab((xs_ - 3, Y_AX, za), (xs_ + 3, Y_AX, za), D_W + 0.1))
    s_ = s_.cut(box(xs_ - 3, xs_ + 3, Y_FL - 1, Y_AX, za - 0.38, za + 0.38))
    zs_ = za + 3.9 * (-1 if richt < 0 else 1)
    s_ = s_.cut(stab((xs_, Y_FL - 1, zs_), (xs_, Y_FL + 6, zs_), 1.5))
    mech.append((f"Lagerschelle_{i+1}", s_))
    mech.append((f"Lagerschelle_{i+1}_Schraube", stab((xs_, Y_FL - 2.8, zs_), (xs_, Y_FL + 5.29, zs_), 1.4).fuse(
        stab((xs_, Y_FL + 5.29, zs_), (xs_, Y_FL + 5.9, zs_), 2.6))))
print("Lagerschellen", len(sch))
_lv = teile[teil("Basskammer_Leiste_vorne")][1]
for n_, s2 in mech:
    if n_.endswith("_Schraube"): _lv = _lv.cut(s2)
teile[teil("Basskammer_Leiste_vorne")] = ("Basskammer_Leiste_vorne", _lv)
_gk = cq.importers.importStep(mod("kb_gelenkkopf.stp")).solids().vals()
GK = _gk[0].fuse(_gk[1]).clean()
GK_H, GK_L, GK_R = 3.19, 13.0, 2.0
GK = GK.cut(stab((0, 0.5, 0), (0, -GK_L - 1, 0), D_W)).cut(stab((-3, GK_H, 0), (3, GK_H, 0), 1.5))
L_GABEL = 10.0
def gelenk(P, s_, draht_s, draht_st, nm):
    x, y, z = P
    kopf = GK.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 180).translate(cq.Vector(x, y + GK_H, z)).cut(draht_st)
    mech.append((f"Gelenkkopf_{nm}", kopf))
    g = stab((x - GK_R, y, z), (x + GK_R, y, z), 2 * GK_R).fuse(stab((x, y, z), (x, y, z - s_ * L_GABEL), 2 * GK_R))
    g = g.cut(box(x - 1.05, x + 1.05, y - 2.4, y + 6, *sorted((z - s_ * 2.4, z + s_ * 2.4))))
    g = g.cut(stab((x, y, z - s_ * GK_H), (x, y, z - s_ * (L_GABEL + 1)), D_W)).cut(stab((x - 3, y, z), (x + 3, y, z), 1.5)).cut(draht_s)
    mech.append((f"Gelenkgabel_{nm}", g))
    mech.append((f"Gelenkbolzen_{nm}", stab((x - 2.4, y, z), (x + 2.4, y, z), 1.4)))
def feder(f_, x_e, seite, z, P, s_):
    xa_, xb_ = min(f_[0], f_[1]), max(f_[0], f_[1]); rm = (DI_F + DR_F) / 2
    h_ = cq.Wire.makeHelix((xb_ - xa_ - DR_F) / N_F, xb_ - xa_ - DR_F, rm)
    pr = cq.Wire.makeCircle(DR_F / 2, cq.Vector(rm, 0, 0), cq.Vector(0, 1, 0))
    sp = cq.Solid.sweep(pr, [], h_, isFrenet=True).rotate(cq.Vector(0, 0, 0), cq.Vector(0, 1, 0), 90).translate(cq.Vector(xa_ + DR_F / 2, Y_AX, z))
    x_nah = xa_ + DR_F / 2 if seite > 0 else xb_ - DR_F / 2
    x_fern = xb_ - DR_F / 2 if seite > 0 else xa_ + DR_F / 2
    zr_ = P[2] - s_ * 6.0
    r_ring = GK_R + 0.1 + DR_F / 2
    u_ = [(P[0] + seite * r_ring * math.cos(math.radians(w_)), P[1] - r_ring * math.sin(math.radians(w_)), zr_) for w_ in range(0, 181, 15)]
    ring = pfad(u_, DR_F)
    haken = pfad([(x_nah, Y_AX, z - rm), (P[0] + seite * r_ring, Y_AX + 2.5, z - rm), u_[0]], DR_F)
    gs = pfad([(x_fern, Y_AX, z - rm), (x_fern, Y_FL + DR_F / 2 + 0.05, z - rm + s_ * 0.8), (x_fern, Y_FL + DR_F / 2 + 0.05, z + s_ * 6.0)], DR_F)
    return sp.fuse(ring).fuse(haken).fuse(gs)
for i, a in enumerate(ach):
    z = a["z"]; nm = f"{i+1}"; s_ = 1 if a["art"] == "Bass" else -1
    achse = stab((a["x0"], Y_AX, z), (a["x1"], Y_AX, z), D_W)
    mech.append((f"Achse_{nm}", achse))
    for kk in a["kn"]:
        X_, Zk = kk[0], kk[1]
        if a["art"] == "Bass": P = (X_, Y_SK + 3.0, Z_RB); arm_l = Z_RB - z
        else: arm_l = ((a["kl"][2] + a["kl"][3]) / 2 + 3.0 - Y_AX) / R_UE; P = (X_, Y_SK + 1.5, z - arm_l)
        Q = (X_, P[1], P[2] - s_ * 4.5); A = (X_, P[1], P[2] - s_ * (L_GABEL + 1.5))
        arm = pfad([(X_, Y_AX, z), (X_, Y_SK, z + s_ * 3.0), A, Q], D_W).cut(achse)
        mech.append((f"Schenkel_Knopf_{nm}_R{kk[3]}_{X_:.0f}", arm)); a.setdefault("arm_l", arm_l)
        y_e = Y_KN_END - 1.25; y_r = y_e - abs(Zk - P[2])
        if abs(X_ - LT_X) < 4.0:                                   # Umweg um die Luftknopf-Schubstange
            xu_ = LT_X + 4.6; stange = pfad([(X_, P[1] + 4.6, P[2]), (X_, LT_Y - 9.0, P[2]), (xu_, LT_Y - 5.0, P[2]), (xu_, LT_Y + 5.0, P[2]),
                                            (X_, LT_Y + 9.0, P[2] - (P[2] - Zk) * 0.3), (X_, y_e, Zk)], D_W)
        else: stange = pfad([(X_, P[1] + 4.6, P[2]), (X_, y_r, P[2]), (X_, y_e, Zk)], D_W)
        mech.append((f"Druckstange_R{kk[3]}_{X_:.0f}", stange))
        gelenk(P, s_, arm, stange, f"{nm}_R{kk[3]}_{X_:.0f}")
    k = a["kl"]; xh = a["xh"]
    L_FUSS_S, B_FUSS, T_FUSS = 6.0, 4.0, 1.0
    if a["art"] == "Bass":
        zt = Z_KL_U - 0.05 - T_FUSS - 0.9; yt = (k[2] + k[3]) / 2 - 3.0
        hp = [(xh, Y_AX, z), (xh, Y_SK, z - 3.0)] + ([(xh, Y_AX + 2.7, Z_UB)] if z - 3.0 > Z_UB + 0.1 else []) + [(xh, Y_FL + 3.0, Z_UB - 4.5), (xh, k[3] + 1.0, zt), (xh, yt - L_FUSS_S / 2 + 1.2, zt)]
        fuss = box(xh - B_FUSS / 2, xh + B_FUSS / 2, yt - L_FUSS_S / 2, yt + L_FUSS_S / 2, Z_KL_U - 0.05 - T_FUSS, Z_KL_U - 0.05)
    else:
        yt = (k[2] + k[3]) / 2 + 3.0
        dzf = (0.05 + D_W / 2) / CA
        hp = [(xh, Y_AX, z), (xh, Y_SK, z + 2.0), (xh, yt - 9.0, z_kl_u(yt - 9.0) - dzf), (xh, yt + 3.0, z_kl_u(yt + 3.0) - dzf)]
        fuss = None
    a["yt"] = yt
    _sk = pfad(hp, D_W)
    mech.append((f"Schenkel_Klappe_{nm}", (_sk.fuse(fuss) if fuss is not None else _sk).cut(achse)))
    for (f_, x_e, seite) in a.get("fed", []):
        P_ = (x_e, Y_SK + 3.0, Z_RB) if a["art"] == "Bass" else (x_e, Y_SK + 1.5, z - a["arm_l"])
        mech.append((f"Feder_{nm}_{'ab'[0 if seite > 0 else 1]}", feder(f_, x_e, seite, z, P_, s_)))
    print(f"   Achse {nm}: {' + '.join(f'R{kk[3]} X {kk[0]:.1f}' for kk in a['kn'])} -> {a['nm']} (Schenkel X {xh:.1f}), "
          f"X {a['x0']:.1f}-{a['x1']:.1f}, Z {z:.1f}, Arm {a['arm_l']:.1f}, Angriff Y {yt:.1f}, Klappenhub {abs(yt - Y_AX) / a['arm_l'] * HUB:.1f}, Schellen {[round(x_, 1) for x_ in a.get('sch', [])]}")

# ---------------- Luftknopf (rund, Mitte des schmalen Deckels) + Lufthebel wie Standard-Bassteil ----------------
# Lufthebel-Profil kb_lufthebel.dxf auf den kuerzeren Abstand Knopf -> Luftklappe in X gestaucht (Faktor S_LH), Hebelauge
# ueber dem Luftknopf; Gruppe im Standard-Rahmen gebaut (Klappe bei -X) und um die Knopfmitte nach +X gespiegelt.
HUB_LT = 6.0
D_SCH_K, D_KOPF_K, H_KOPF_K, T_FILZ_LK = 6.0, 12.0, 3.0, 1.0
luftknopf = stab((LT_X, LT_Y, -HUB_LT - H_KOPF_K), (LT_X, LT_Y, -HUB_LT), D_KOPF_K).fuse(stab((LT_X, LT_Y, -HUB_LT), (LT_X, LT_Y, T_DECKEL + 1.0), D_SCH_K))
lk_filz = stab((LT_X, LT_Y, 0), (LT_X, LT_Y, T_DECKEL), 2 * LK_R).cut(stab((LT_X, LT_Y, -1), (LT_X, LT_Y, T_DECKEL + 1), D_SCH_K + 0.1))
teile.append(("Luftknopf_Filz", lk_filz)); mech.append(("Luftknopf", luftknopf))
LH = ezdxf.readfile(os.path.join(KB, "kb_lufthebel.dxf")).modelspace()
S_LH = min(1.0, (luft_kl[1] - 6.0 - LT_X) / (158.95 - 12.65))
LHX = LT_X + 12.65 * S_LH
T_LH = 3.0
DZ_LH = float(os.environ.get('DZ_LH', '2.0'))
def luft_gruppe(LY):
    grp = []
    Z_B0 = z_innen(LY)
    Z_LH = Z_B0 - (T_KL + T_LEDER) - 0.05 + 5.35 - DZ_LH
    def mx(a): return LHX + S_LH * a
    def lh_xz(p_): return [(mx(a), Z_LH - b) for a, b in p_]
    def platte_xz(pts, y0, y1): return cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0)).val()
    hp_ = lh_xz(pts_of([e for e in LH.query('LWPOLYLINE[layer=="2-Gelenk-makierung"]')][0], 0.05))
    kr = [(mx(c.dxf.center.x), Z_LH - c.dxf.center.y, c.dxf.radius) for c in LH.query('CIRCLE[layer=="0"]')]
    XP, ZP = [(k[0], k[1]) for k in kr if abs(k[2] - 1.0) < 0.01 and abs(k[0] - mx(-55.0)) < 0.6][0]
    XA, ZA_ = [(k[0], k[1]) for k in kr if abs(k[2] - 0.54) < 0.01][0]
    hebel = platte_xz(hp_, LY - T_LH / 2, LY + T_LH / 2).fuse(stab((XP, LY - T_LH / 2, ZP), (XP, LY + T_LH / 2, ZP), 5.0))
    hebel = hebel.cut(stab((XP, LY - 3, ZP), (XP, LY + 3, ZP), 2.05)).cut(stab((XA, LY - 3, ZA_), (XA, LY + 3, ZA_), 1.08))
    grp.append(("Lufthebel", hebel))
    L_FL = N_F * (DR_F + 0.15) + DR_F
    W_LB = 8.0
    y_f = [(LY - T_LH / 2 - 0.15 - L_FL, LY - T_LH / 2 - 0.15), (LY + T_LH / 2 + 0.15, LY + T_LH / 2 + 0.15 + L_FL)]
    y_w = [(y_f[0][0] - 0.15 - W_LB, y_f[0][0] - 0.15), (y_f[1][1] + 0.15, y_f[1][1] + 0.15 + W_LB)]
    bk = [p_ for p_ in [pts_of(e, 0.05) for e in LH.query('LWPOLYLINE[layer=="2-Gelenke"]')] if min(a for a, _ in p_) < -40][0]
    xb0, xb1 = min(a for a, _ in lh_xz(bk)), max(a for a, _ in lh_xz(bk))
    x_schr = mx(-64.0)
    schr = []
    for k_, (y0_, y1_) in enumerate(y_w):
        w_ = platte_xz(lh_xz(bk), y0_, y1_).fuse(box(xb0, xb1, y0_, y1_, Z_LH - 0.5, Z_B0 + 3.0))
        w_ = w_.cut(box(xb0 - 1, xb1 + 1, y0_ - 1, y1_ + 1, Z_B0, Z_B0 + 10)).cut(stab((XP, LY - 30, ZP), (XP, LY + 30, ZP), 2.05))
        for dy_ in (-2.0, 2.0):
            yc_ = (y0_ + y1_) / 2 + dy_
            sc_ = stab((x_schr, yc_, Z_LH - 2.53 - 0.9), (x_schr, yc_, Z_LH - 2.53), 2.6).fuse(stab((x_schr, yc_, Z_LH - 2.53), (x_schr, yc_, Z_B0 + 3.5), 1.4))
            w_ = w_.cut(stab((x_schr, yc_, Z_LH - 4), (x_schr, yc_, Z_B0 + 1), 1.5)); schr.append(sc_)
        grp.append((f"Lufthebel_Stuetze_{k_+1}", w_))
    for j_, sc_ in enumerate(schr): grp.append((f"Lufthebel_Stuetze_Schraube_{j_+1}", sc_))
    grp.append(("Lufthebel_Bolzen", stab((XP, y_w[0][0] - 0.6, ZP), (XP, y_w[1][1] + 0.6, ZP), 2.0)))
    def kante_oben(x_):
        zz_ = []
        for (xa_, za_), (xb_, zb_) in [(hp_[i], hp_[i + 1]) for i in range(len(hp_) - 1)]:
            if min(xa_, xb_) <= x_ <= max(xa_, xb_) and abs(xb_ - xa_) > 1e-6: zz_.append(za_ + (zb_ - za_) * (x_ - xa_) / (xb_ - xa_))
        return max(zz_)
    rmf = (DI_F + DR_F) / 2
    for k_, ((ya0, ya1), sg) in enumerate(((y_f[0], -1), (y_f[1], 1))):
        y_in = ya1 if sg < 0 else ya0; y_out = ya0 if sg < 0 else ya1
        h_ = cq.Wire.makeHelix((L_FL - DR_F) / N_F, L_FL - DR_F, rmf)
        pr = cq.Wire.makeCircle(DR_F / 2, cq.Vector(rmf, 0, 0), cq.Vector(0, 1, 0))
        sp = cq.Solid.sweep(pr, [], h_, isFrenet=True).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90 * sg)
        sp = sp.translate(cq.Vector(XP, y_in + sg * DR_F / 2, ZP))
        p0 = (XP + rmf, y_in + sg * DR_F / 2, ZP); p1 = (XP + rmf, y_out - sg * DR_F / 2, ZP)
        x_u = XP + 15.0 * S_LH + 0.6 * sg
        z_u = max(kante_oben(XP + 15.0 * S_LH - 0.6), kante_oben(XP + 15.0 * S_LH + 0.6)) + DR_F / 2 + 0.05 + (DR_F + 0.15 if sg > 0 else 0.0)
        y_a, y_b = LY + sg * (T_LH / 2 + DR_F / 2 + 0.05), LY - sg * (T_LH / 2 + DR_F / 2 + 0.05)
        haken = pfad([p0, (XP + rmf + 3.0, y_a, ZP + 0.5), (x_u - 1.6, y_a, z_u), (x_u, y_a, z_u), (x_u, y_b, z_u), (x_u, y_b, z_u - 2.0)], DR_F)
        zb_ = Z_B0 - DR_F / 2 - 0.05
        s1 = pfad([p1, (XP + rmf + 3.0, y_out - sg * DR_F / 2, zb_), (XP + rmf + 12.0, y_out - sg * DR_F / 2, zb_)], DR_F)
        grp.append((f"Lufthebel_Feder_{k_+1}", sp.fuse(haken).fuse(s1)))
    G_L, D_GS = 10.0, 6.0
    gg = stab((XA, LY, ZA_ + 3.0), (XA, LY, ZA_ - G_L), D_GS).cut(box(XA - 4, XA + 4, LY - T_LH / 2 - 0.4, LY + T_LH / 2 + 0.4, ZA_ - 3.0, ZA_ + 4))
    gg = gg.cut(stab((XA, LY - 4, ZA_), (XA, LY + 4, ZA_), 1.9)).cut(stab((XA, LY, ZA_ - 3.5), (XA, LY, ZA_ - G_L - 1), 3.0))
    grp.append(("Luftknopf_Gabelgelenk", gg))
    grp.append(("Luftknopf_Gelenkbolzen", stab((XA, LY - D_GS / 2, ZA_), (XA, LY + D_GS / 2, ZA_), 1.0)))
    ax0 = cq.Vector(0, LY, Z_B0); ax1 = cq.Vector(1, LY, Z_B0)
    grp = [(n_, s_.rotate(ax0, ax1, ALPHA)) for n_, s_ in grp]
    def kp(v_): return cq.Vector(*cq.Solid.makeSphere(0.01, v_).rotate(ax0, ax1, ALPHA).Center().toTuple())
    E = kp(cq.Vector(XA, LY, ZA_ - 3.6)); F_ = kp(cq.Vector(XA, LY, ZA_ - 50.0)); d_ = (F_ - E).normalized()
    z_end = T_DECKEL - HUB_LT - 0.5
    Pb = E + d_ * ((E.z - z_end) / (-d_.z))
    return grp, E, Pb, (XP, ZP, XA, ZA_)
LY = (luft_kl[2] + luft_kl[3]) / 2
grp, E, Pb, _info = luft_gruppe(LY)
Pb = cq.Vector(Pb.x, LT_Y, Pb.z)
_XP, _ZP, _XA, _ZA = _info
_E0 = cq.Solid.makeSphere(0.01, cq.Vector(_XA, LY, _ZA)).rotate(cq.Vector(0, LY, z_innen(LY)), cq.Vector(1, LY, z_innen(LY)), ALPHA).Center()
_d_alt = (E - _E0).normalized(); _d_neu = (Pb - _E0).normalized()
_dw = math.degrees(math.atan2(_d_neu.y, -_d_neu.z) - math.atan2(_d_alt.y, -_d_alt.z))
grp = [(n_, s_.rotate(_E0, _E0 + cq.Vector(1, 0, 0), _dw) if n_ == "Luftknopf_Gabelgelenk" else s_) for n_, s_ in grp]
E = _E0 + _d_neu * (E - _E0).Length
grp.append(("Luftknopf_Schubstange", stab(E.toTuple(), Pb.toTuple(), 3.0).cut(luftknopf)))
_sp_x = lambda s_: s_.mirror("YZ", (LT_X, 0, 0))                  # Klappe liegt bei +X: Gruppe um die Knopfmitte spiegeln
grp = [(n_, _sp_x(s_)) for n_, s_ in grp]
mech.extend(grp)
_br = teile[teil("Begleiterbrett")][1]
for n_, s_ in grp:
    if "Schraube" in n_: _br = _br.cut(s_)
teile[teil("Begleiterbrett")] = ("Begleiterbrett", _br)
_xarm = 2 * LT_X - (LHX + S_LH * -158.95)
print(f"Luftknopf X {LT_X} Y {LT_Y} Hub {HUB_LT}, Lufthebel gestaucht {S_LH:.2f}, Drehpunkt X {2 * LT_X - _XP:.1f}, Armende X {_xarm:.1f}, "
      f"Luftklappe X {luft_kl[0]:.1f}-{luft_kl[1]:.1f} Y {luft_kl[2]:.1f}-{luft_kl[3]:.1f}, Hebelebene Y {LY:.1f}")

teile += [("Bassdeckel_fest", deckel_f), ("Bassdeckel_schmal", deckel_s)]

# ---------------- Eckverzierungen (strasser_verdeck_ecken.dxf, Edelstahl 0.5): flach gezeichnet (Fraeskontur), im Modell in der
# Mitte (Marken A/V) um 90 Grad ueber die senkrechte Gehaeuseecke geknickt. Am Bass die schmalen (48 breit, Schenkel 24 -
# laesst das Bassschild frei), an allen vier Ecken, mittig auf der Rahmenhoehe.
ECK_ART = os.environ.get("ECK_ART", "schmal")
T_ECK = 0.5
def eckblech_2d(art):
    from shapely.ops import unary_union
    ED = ezdxf.readfile(mod("strasser_verdeck_ecken.dxf")).modelspace()
    x0, x1, y0, y1 = {"breit": (33.4, 101.4, -145.18, -98.7), "schmal": (118.21, 166.21, -145.18, -98.7)}[art]
    def drin(e):
        bb_ = bbox.extents([e]); return bb_.has_data and bb_.extmin.x >= x0 - 0.1 and bb_.extmax.x <= x1 + 0.1 and bb_.extmin.y >= y0 - 0.1 and bb_.extmax.y <= y1 + 0.1
    um = [SPoly(pts_of(e, 0.05)).buffer(0) for e in ED.query('LWPOLYLINE[layer=="AUSSCHNEIDEN1"]') if e.closed and drin(e)][0]
    loe = [SPoly(pts_of(e, 0.05)).buffer(0) for e in ED.query('LWPOLYLINE[layer=="DURCHBRUCHE"]') if e.closed and drin(e)]
    loe += [SPt(c.dxf.center.x, c.dxf.center.y).buffer(c.dxf.radius, 16) for c in ED.query('CIRCLE[layer=="DURCHBRUCHE"]') if drin(c)]
    pg = um.difference(unary_union(loe)).buffer(0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    from shapely import affinity
    return affinity.translate(pg, -cx, -cy)                    # u = 0 Knicklinie, v = 0 Mitte
def _flach(pg, plane, sgn_v, t_):
    out = None
    for g_ in (getattr(pg, "geoms", None) or [pg]):
        if g_.area < 0.05: continue
        so_ = cq.Workplane(plane).polyline([(u_, sgn_v * v_) for u_, v_ in list(g_.exterior.coords)[:-1]]).close().extrude(t_).val()
        for h_ in g_.interiors:
            hp_ = [(u_, sgn_v * v_) for u_, v_ in list(h_.coords)[:-1]]
            if SPoly(hp_).area > 0.02: so_ = so_.cut(cq.Workplane(plane).polyline(hp_).close().extrude(t_ + 2).translate(cq.Vector(*plane.zDir.toTuple()) * -1).val())
        out = so_ if out is None else out.fuse(so_)
    return out
def eckblech(pg, xc_, yc_, sx_, sy_, zc_):
    from shapely.geometry import box as sbox
    from shapely import affinity
    w_ = pg.bounds[2] - pg.bounds[0]
    vorne = pg.intersection(sbox(0, -100, 100, 100)).buffer(0)
    seite = affinity.scale(pg.intersection(sbox(-100, -100, 0, 100)).buffer(0), -1, 1, origin=(0, 0))
    pv_ = cq.Plane(origin=(xc_, yc_, zc_), xDir=(-sx_, 0, 0), normal=(0, sy_, 0))
    ps_ = cq.Plane(origin=(xc_, yc_, zc_), xDir=(0, -sy_, 0), normal=(sx_, 0, 0))
    s1 = _flach(vorne, pv_, sx_ * sy_, T_ECK); s2 = _flach(seite, ps_, -sx_ * sy_, T_ECK)
    kn_ = pg.intersection(sbox(-0.3, -100, 0.3, 100))
    vv_ = [b_ for g_ in (getattr(kn_, "geoms", None) or [kn_]) for b_ in (g_.bounds[1], g_.bounds[3])]
    ecke = box(*sorted((xc_, xc_ + sx_ * T_ECK)), *sorted((yc_, yc_ + sy_ * T_ECK)), zc_ + min(vv_), zc_ + max(vv_))
    return s1.fuse(s2).fuse(ecke).clean()
_epg = eckblech_2d(ECK_ART)
_zc = (T_DECKEL + H_RAHMEN) / 2
for j_, (xc_, yc_, sx_, sy_) in enumerate(((0, B, -1, 1), (L, B, 1, 1), (0, 0, -1, -1), (L, 0, 1, -1))):
    teile.append((f"Eckverzierung_{j_+1}", eckblech(_epg, xc_, yc_, sx_, sy_, _zc)))
print("Eckverzierungen", ECK_ART, "Breite", round(_epg.bounds[2] - _epg.bounds[0], 1), "Hoehe", round(_epg.bounds[3] - _epg.bounds[1], 1), "Mitte Z", _zc)

# ---------------- Fliegengitter innen ueber den Rosetten und Hornbohrungen ----------------
T_GZ, R_GZ = 0.3, 3.0
sys.path.insert(0, KB); from gaze2d import gaze_platte
gaze = []; _g2d = {}
_mitten = [(x_, y_) for x_, y_, r_ in _ros if sum(1 for a_, b_, _ in _ros if 0 < math.hypot(a_ - x_, b_ - y_) < 25) >= 8]
for j_, (mx_, my_) in enumerate(sorted(_mitten)):
    rr_ = max(math.hypot(x_ - mx_, y_ - my_) + r_ for x_, y_, r_ in _ros if math.hypot(x_ - mx_, y_ - my_) < 30) + R_GZ
    gaze.append((f"Gaze_Rosette_{j_+1}", cq.Solid.makeCylinder(rr_, T_GZ, cq.Vector(mx_, my_, T_DECKEL)), "Bassdeckel_schmal"))
    _g2d[gaze[-1][0]] = (SPt(mx_, my_).buffer(rr_, 32), "XY", T_DECKEL)
for j_, (X_, Z_) in enumerate(hoerner_xz):
    gaze.append((f"Gaze_Horn_{j_+1}", cq.Solid.makeCylinder(9.0 + R_GZ, T_GZ, cq.Vector(X_, B - D - T_GZ, Z_), cq.Vector(0, 1, 0)), "Front"))
    _g2d[gaze[-1][0]] = (SPt(X_, Z_).buffer(9.0 + R_GZ, 32), "XZ", B - D - T_GZ)
_aus = []
for k_ in range(len(teile)):
    n_, s_ = teile[k_]
    if n_ in RAHMEN_ or n_.startswith("Bassdeckel"): continue
    for gn_, gs_, _ in gaze:
        if s_.BoundingBox().zmin < 200 and s_.intersect(gs_).Volume() > 1e-3:
            s_ = s_.cut(gs_); _aus.append((n_, gn_))
    teile[k_] = (n_, s_)
teile += [(gn_, gaze_platte(_g2d[gn_][0], _g2d[gn_][1], _g2d[gn_][2], T_GZ, 4.0, 0.4)[0]) for gn_, gs_, tr_ in gaze]
print("Gaze:", len(gaze), "Stueck, Aussparungen in", sorted({a_ for a_, _ in _aus}))

# ---------------- Kollisionspruefung: jedes Mechanikteil gegen alle Teile, Ruhelage ----------------
def _bb_ueber(a_, b_, t_=0.01):
    return a_.xmin < b_.xmax - t_ and b_.xmin < a_.xmax - t_ and a_.ymin < b_.ymax - t_ and b_.ymin < a_.ymax - t_ and a_.zmin < b_.zmax - t_ and b_.zmin < a_.zmax - t_
_alle = teile + mech; _mn = {n_ for n_, _ in mech}; _kol = []
_bbs = {n_: s_.BoundingBox() for n_, s_ in _alle}
for n1, s1 in mech:
    for n2, s2 in _alle:
        if n2 == n1 or (n2 in _mn and n2 < n1) or not _bb_ueber(_bbs[n1], _bbs[n2]): continue
        try: v_ = s1.intersect(s2).Volume()
        except Exception: continue
        if v_ > 0.05:
            _bi = s1.intersect(s2).BoundingBox(); _kol.append((n1, n2, round(v_, 2), [round(q, 1) for q in (_bi.xmin, _bi.xmax, _bi.ymin, _bi.ymax, _bi.zmin, _bi.zmax)]))
print("KOLLISIONEN Mechanik:", len(_kol))
for k_ in _kol: print("KOLLISION", k_)
if os.environ.get("NUR_PRUEFEN"): raise SystemExit

# ---------------- Ausgabe ----------------
FARBEN = [
    ("Gaze", (0.78, 0.80, 0.82)), ("Eckverzierung", (0.82, 0.83, 0.85)), ("Bassschild", (0.85, 0.68, 0.25)), ("Huelse", (0.85, 0.68, 0.25)), ("Front", (0.78, 0.60, 0.38)), ("Rueck", (0.74, 0.56, 0.36)), ("Seiten", (0.70, 0.52, 0.33)),
    ("Balgrahmen_Einsatzleiste", (0.60, 0.45, 0.28)), ("Balgrahmen", (0.86, 0.70, 0.48)), ("Horn", (0.05, 0.05, 0.05)),
    ("Bassboden", (0.90, 0.82, 0.62)), ("Deckelauflage", (0.60, 0.45, 0.28)), ("Eckblock", (0.55, 0.40, 0.25)), ("Fuss", (0.28, 0.20, 0.14)), ("Begleiterbrett_Leiste", (0.60, 0.45, 0.28)), ("Begleiterbrett", (0.84, 0.86, 0.60)), ("Bassdeckel_Auflage", (0.60, 0.45, 0.28)), ("Bassdeckel", (0.30, 0.22, 0.15)),
    ("Stimmplatte_", (0.80, 0.82, 0.86)), ("Basskammer_Teiler", (0.95, 0.80, 0.45)), ("Basskammer_Trennwand", (0.65, 0.75, 0.88)), ("Basskammer", (0.50, 0.62, 0.80)),
    ("Begleiter_Stimmplatte", (0.80, 0.82, 0.86)), ("Begleiter_Sole", (0.55, 0.68, 0.45)), ("Begleiterstimmstock", (0.62, 0.72, 0.55)),
    ("Luftknopf_Filz", (0.85, 0.15, 0.15)), ("Luftknopf_Gabelgelenk", (0.95, 0.45, 0.10)), ("Luftknopf_Gelenkbolzen", (0.95, 0.85, 0.20)),
    ("Luftknopf_Schubstange", (0.10, 0.60, 0.60)), ("Luftknopf", (0.15, 0.15, 0.15)),
    ("Lufthebel_Feder", (0.75, 0.10, 0.75)), ("Lufthebel_Stuetze_Schraube", (0.40, 0.40, 0.42)), ("Lufthebel_Stuetze", (0.25, 0.75, 0.35)), ("Lufthebel_Bolzen", (0.95, 0.85, 0.20)), ("Lufthebel", (0.70, 0.72, 0.78)),
    ("Knopfzylinder", (0.95, 0.95, 0.92)), ("Knopf", (0.12, 0.12, 0.12)), ("Filzeinlage", (0.85, 0.15, 0.15)),
    ("Achse", (0.55, 0.55, 0.60)), ("Schenkel_Knopf", (0.20, 0.40, 0.85)), ("Schenkel_Klappe", (0.10, 0.65, 0.30)),
    ("Druckstange", (0.10, 0.60, 0.60)), ("Gelenkgabel", (0.95, 0.45, 0.10)), ("Gelenkkopf", (0.60, 0.20, 0.70)),
    ("Gelenkbolzen", (0.95, 0.85, 0.20)), ("Feder", (0.75, 0.10, 0.75)), ("Lagerschelle", (0.25, 0.75, 0.35)),
]
def farbe(n):
    if n.startswith("Stimmplatte") and "_Haken" in n: return (0.40, 0.40, 0.42)
    if n.endswith("_Filz"): return (0.85, 0.15, 0.15)
    if n.endswith("_Schraube"): return (0.40, 0.40, 0.42)
    if n.endswith("_Gummipfropfen"): return (0.08, 0.08, 0.08)
    if "klappe" in n.lower(): return (0.22, 0.22, 0.25)
    for p_, c_ in FARBEN:
        if n.startswith(p_): return c_
    return (0.60, 0.60, 0.63)
# Alle Zeichnungen sind von aussen gezeichnet (wie beim Standard-Bassteil): zum Schluss alles in X spiegeln, damit Bassschild,
# Deckel und Boden von aussen seitenrichtig sind (Bass steht auf den Fuessen, Front zum Betrachter: rechts = -X).
a_ = cq.Assembly(name="Bassteil_Strasser_traditionell")
for n, s in teile + mech: a_.add(s.mirror("YZ", (L / 2, 0, 0)), name=n, color=cq.Color(*farbe(n)))
a_.save(OUT)
print(f"Bassteil Strasser traditionell: 300 x 185, Teile {len(teile) + len(mech)} -> {OUT}")
