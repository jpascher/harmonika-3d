# ---------- Bassmechanik Strasser (von strasser.py per exec eingebunden) ----------
# Wie Marie, nur schmaeler (Johann 30.11.2026): Achsen O2,4 in hohen Lagerboecken auf dem Boden ueber der Stirnwand der
# Basskammern (Achse Z 17,4 in der Mitte des Mechanikraums). Grundbaesse: Klappen hinter der Achse, Schenkel zum Boden
# (Gelenk Z 27), Begleiter: Klappen vor der Achse, Schenkel zum Deckel (Gelenk Z 7,8) - gegensinnig. Tastenweg 6 mm.
# Bauteile wie Markus/V3: Gelenkkopf (kb_gelenkkopf.stp) + Gabel + Bolzen, Schubstange O2,4 vom Knopfzylinder zum Gelenk,
# Klappenhebel O2,4 von der Achse unter die Klappenmitte. Je Klappe eine Achse.
Z_UB = Z_BU
Z_ACHSE = 17.4
D_ACHSE = D_STANGE = 2.4
GK_H, GK_L, GK_R, L_GABEL = 3.19, 13.0, 2.0, 8.0
Z_GG = T_DECKEL_BASS + 0.3 + GK_R + 1.5                    # Gelenk oben (Begleiter)
Z_GD = 27.0                                                 # Gelenk unten (Grundbass)
Z_KL_U = min(s.BoundingBox().zmin for n_, s in klappen if n_.startswith(("Klappe_", "Begleiterklappe_")))
Z_KH = Z_KL_U - D_STANGE / 2 - 0.05
HUB_K = 6.0
HL, HB = 4.3, 2.0                                           # halbe Bocklaenge / -breite
mech = []
def _bbt(b1, b2): return not (b1.xmax < b2.xmin or b2.xmax < b1.xmin or b1.ymax < b2.ymin or b2.ymax < b1.ymin or b1.zmax < b2.zmin or b2.zmax < b1.zmin)
R_Z = Z_RH
Y_A, Y_B, Y_C = 100.5, 105.0, 111.0                         # Gassen: Grundbass hinten/vorne, Begleiter (vor der Stirnwand)
GBK = [(round(p.centroid.x, 2), round(p.centroid.y, 2)) for p in GB_KL]
# Begleiter: Schenkel und Hebel auf der Klappenmitte (kurze Achsen); Grundbass-Stangen laufen in den Gassen zwischen den
# Begleiterklappen nach hinten (zwei Stangen in der mittleren Gasse), Schenkel dort, Achse bis zur Grundbassklappe
_bx = [x_ for x_, y_ in bg_kr]
_gas = [(a_ + b_) / 2 for a_, b_ in zip(_bx[:-1], _bx[1:])]                  # Gassenmitten 99,5 135,5 171,5 207,5
X_GS = [_gas[0], _gas[1] - 2.5, _gas[1] + 2.5, _gas[2] - 3.0, _gas[3] - 2.5, _gas[3] + 2.5]   # G4 allein, G5/G6 in der letzten Gasse
ACHSEN = []                                                 # (Name, Y, [(Reihe, Schenkel-X)], [(Hebel-X, Klappenmitte)])
KNOPF_X = {}
for i_, (kx_, ky_) in enumerate(GBK):
    n_ = f"G{i_+1}"; ACHSEN.append((n_, Y_A if i_ % 2 == 0 else Y_B, [(1, X_GS[i_])], [(kx_, (kx_, ky_))])); KNOPF_X[(n_, 1, X_GS[i_])] = R1X[i_]
for i_, (kx_, ky_) in enumerate(bg_kr):
    n_ = f"B{i_+1}"; ACHSEN.append((n_, Y_C, [(2, kx_)], [(kx_, (kx_, ky_))])); KNOPF_X[(n_, 2, kx_)] = R2X[i_]
RICHT = {n_: (1 if n_.startswith("G") else -1) for n_, *_ in ACHSEN}     # +1 Schenkel zum Boden, -1 zum Deckel
Z_GEL = {n_: (Z_GD if RICHT[n_] > 0 else Z_GG) for n_ in RICHT}
HEBEL_WEG = {}
for q_ in ACHSEN: print("Achse", q_[0], q_[1], q_[2], [(round(h[0], 1), tuple(round(v, 1) for v in h[1])) for h in q_[3]])
# Hindernisse im Grundriss (unter dem Boden): Sechseckklappen fein, Begleiterklappen rund, Eckbloecke, Lufthebel
from shapely.geometry import box as _sbox, Point as _SPt, LineString as _SLS
HIND = [p.buffer(0.8) for p in GB_KL] + [_SPt(x_, y_).buffer(12.0 + 0.8) for x_, y_ in bg_kr]
HIND += [_sbox(b_.xmin - 0.3, b_.ymin - 0.3, b_.xmax + 0.3, b_.ymax + 0.3) for b_ in
         [s_.BoundingBox() for n_, s_ in teile if n_.startswith(("Eckblock_", "Deckelauflage", "Lufthebel_Lagerbock", "Lufthebel"))]]
HIND += [_sbox(k0 - 0.8, k2 - 0.8, k1 + 0.8, k3 + 0.8)]
arme_alle = [(n_, x_, y_) for n_, y_, a_, h_ in ACHSEN for r_, x_ in a_]
hebel_pa = {n_: [list(h) for h in h_] for n_, y_, a_, h_ in ACHSEN}
# Korridore der Grundbass-Gelenke/Stangen unten (Z 27): von der Gasse bis hinter die Begleitergasse
KORR = [(x_, y_, 146.0) for n_, y_, a_, h_ in ACHSEN if RICHT[n_] > 0 for r_, x_ in a_]
def hebel_seg(n2, pax, y2, pk):
    pts_ = [(pax, y2)] + HEBEL_WEG.get(n2, []) + [pk]
    return list(zip(pts_[:-1], pts_[1:]))
achs_x = {}
boecke = []
def bock_frei(nm, x, y, eigene):
    r = _sbox(x - HL, y - HB, x + HL, y + HB)
    if y - HB < 11.8 or y + HB > FI - 0.3: return False
    if any(r.intersects(h_) for h_ in HIND): return False
    for (n2, bx, by) in boecke:
        if abs(bx - x) < 2 * HL + 0.3 and abs(by - y) < 2 * HB + 0.3: return False
    for n2, y2, a2, h2 in ACHSEN:
        if n2 == nm: continue
        xs2 = achs_x.get(n2)
        if xs2 and abs(y2 - y) < HB + D_ACHSE / 2 + 0.15 and r.bounds[0] < xs2[1] and xs2[0] < r.bounds[2]: return False
    for (n2, ax, ay) in arme_alle:
        if r.distance(_SPt(ax, ay)) < (GK_R + 0.5 if n2 != nm else D_STANGE / 2 + 0.5): return False
    for (kx, ky0, ky1) in KORR:
        if ky0 - HB - 0.5 < y < ky1 + HB and abs(kx - x) < HL + GK_R + 0.4: return False
    for n2, y2, a2, h2 in ACHSEN:
        if n2 == nm: continue
        for (pax, pk) in hebel_pa[n2]:
            if any(r.distance(_SLS([a_, b_])) < D_STANGE / 2 + 0.3 for a_, b_ in hebel_seg(n2, pax, y2, pk)): return False
    return True
A_FREI = HL + D_STANGE / 2 + 0.6
A_ARM = HL + GK_R + 0.8
FEAT = {n_: sorted([(x_, "A") for r_, x_ in a_] + [(h[0], "H") for h in hebel_pa[n_]]) for n_, y_, a_, h_ in ACHSEN}
def _abst(kind): return A_ARM if kind == "A" else A_FREI
def _erlaubt(n_, x_, art):
    f_ = FEAT[n_]
    if any(abs(x_ - fx) < _abst(fk) for fx, fk in f_): return False
    if art == "lo": return x_ < f_[0][0]
    if art == "hi": return x_ > f_[-1][0]
    return f_[0][0] < x_ < f_[-1][0]
bock_soll = {n_: [[FEAT[n_][0][0] - _abst(FEAT[n_][0][1]), "lo"], [FEAT[n_][-1][0] + _abst(FEAT[n_][-1][1]), "hi"]] for n_, *_ in ACHSEN}
def _achs_x_neu():
    for n_, y_, a_, h_ in ACHSEN:
        xs_ = [f[0] for f in FEAT[n_]] + [b[0] for b in bock_soll[n_]]
        achs_x[n_] = (min(xs_), max(xs_))
_achs_x_neu()
geteilt = set()
namen = [q[0] for q in ACHSEN]; ay = {q[0]: q[1] for q in ACHSEN}
for i_, n1 in enumerate(namen):
    for n2 in namen[i_ + 1:]:
        if abs(ay[n1] - ay[n2]) > 0.05: continue
        for e1 in bock_soll[n1]:
            for e2 in bock_soll[n2]:
                if abs(e1[0] - e2[0]) < 2 * HL + 0.3:
                    m_ = (e1[0] + e2[0]) / 2; e1[0] = m_; e2[0] = m_; e1[1] = e2[1] = "geteilt"; geteilt.add((n2, round(m_, 2)))
                    print("Gemeinsamer Bock", n1, n2, "bei X", round(m_, 1))
_achs_x_neu()
for n_, y_, a_, h_ in ACHSEN:
    for e in bock_soll[n_]:
        if (n_, round(e[0], 2)) in geteilt: continue
        x0_ = e[0]; gef = None
        for k in range(0, 81):
            for sg_ in (-1, 1):
                x_ = x0_ + sg_ * 0.5 * k
                if e[1] not in ("geteilt",) and not _erlaubt(n_, x_, e[1]): continue
                if e[1] == "geteilt" and k > 0: continue
                if bock_frei(n_, x_, y_, []): gef = x_; break
            if gef is not None: break
        if gef is None: print("HINWEIS Bock nicht frei", n_, e[1], round(x0_, 1), round(y_, 1)); gef = x0_
        elif abs(gef - x0_) > 0.01: print("Bock verschoben", n_, e[1], round(x0_, 1), "->", round(gef, 1))
        e[0] = gef; boecke.append((n_, gef, y_)); _achs_x_neu()
print("Mechanik: Achsen", len(ACHSEN), "Lagerboecke", len(boecke))
# Lagerbock: Hartholzklotz 8,6 x 4 vom Boden bis 3 mm ueber die Achse (geleimt), Achsbohrung
for k_, (n_, bx_, by_) in enumerate(boecke):
    lb = box(bx_ - HL, bx_ + HL, by_ - HB, by_ + HB, Z_ACHSE - 3.0, Z_UB).cut(stab((bx_ - 5, by_, Z_ACHSE), (bx_ + 5, by_, Z_ACHSE), D_ACHSE + 0.1))
    mech.append((f"Lagerbock_{n_}_{k_+1}", lb))
for n_, y_, a_, h_ in ACHSEN:
    x0_, x1_ = achs_x[n_]
    mech.append((f"Achse_{n_}", stab((x0_ + 1.0, y_, Z_ACHSE), (x1_ - 1.0, y_, Z_ACHSE), D_ACHSE)))
# ---- Gelenk (wie Markus/V3) ----
_gk = cq.importers.importStep("kb_gelenkkopf.stp").solids().vals()
GK = _gk[0].fuse(_gk[1]).clean()
GK = GK.cut(stab((0, 0.5, 0), (0, -GK_L - 1, 0), D_STANGE)).cut(stab((-3, GK_H, 0), (3, GK_H, 0), 1.5))
def gelenk(P, s_, draht_s, draht_st, nm):
    x, y, z = P
    mech.append((f"Gelenkkopf_{nm}", GK.rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 180).translate(cq.Vector(x, y + GK_H, z)).cut(draht_st)))
    g = stab((x - GK_R, y, z), (x + GK_R, y, z), 2 * GK_R).fuse(stab((x, y, z), (x, y, z - s_ * L_GABEL), 2 * GK_R))
    g = g.cut(box(x - 1.05, x + 1.05, y - 2.4, y + 6, *sorted((z - s_ * 2.4, z + s_ * 2.4))))
    g = g.cut(stab((x, y, z - s_ * GK_H), (x, y, z - s_ * (L_GABEL + 1)), D_STANGE)).cut(stab((x - 3, y, z), (x + 3, y, z), 1.5)).cut(draht_s)
    mech.append((f"Gelenkgabel_{nm}", g))
    mech.append((f"Gelenkbolzen_{nm}", stab((x - 2.4, y, z), (x + 2.4, y, z), 1.4)))
def pfad_stab(pfad):
    st = None
    for p_a, p_b in zip(pfad[:-1], pfad[1:]):
        seg = stab(p_a, p_b, D_STANGE).fuse(cq.Solid.makeSphere(D_STANGE / 2 + 0.01, cq.Vector(*p_b)))
        st = seg if st is None else st.fuse(seg)
    st = st.clean()
    if len(st.Solids()) > 1: print("WARNUNG mehrteiliger Stab", [[round(v, 1) for v in p] for p in pfad])
    return st
LK_FREI = D_LK / 2 + D_STANGE / 2 + 2.5                     # Abstand der Stangen vom Luftknopf
arm_info = []
for n_, y_, a_, h_ in ACHSEN:
    for r_, Xs in a_:
        Xk = KNOPF_X[(n_, r_, Xs)]
        Zr = R_Z[r_]; zyl_ = [s_ for nn_, s_ in teile if nn_ == f"Knopfzylinder_R{r_}_{Xk:.0f}"][0]
        y_end = zyl_.BoundingBox().ymin + 0.6
        gx, gy, zg = Xs, y_, Z_GEL[n_]; sd = RICHT[n_]
        sk_ = stab((gx, gy, Z_ACHSE), (gx, gy, zg - sd * 4.5), D_STANGE).cut(stab((gx - 3, gy, Z_ACHSE), (gx + 3, gy, Z_ACHSE), D_ACHSE))
        mech.append((f"Schenkel_Knopf_{n_}_{r_}{Xk:.0f}", sk_))
        y_s = y_end - 6.0
        Y_D0, Y_D1 = 142.0, 150.0                          # Schraegstueck zur Knopf-X (hinter den Begleiterklappen)
        if sd > 0:                                         # Grundbass: unten in der Gasse nach vorne, hinauf auf Z 11, schraeg zum Knopf
            Z_TB = 14.2 if n_ == "G5" else 11.0           # G5/G6 teilen die letzte Gasse: Schraegstuecke uebereinander
            y_r0 = gy + GK_H + GK_L + 1.5
            pfad = [(gx, gy + 4.6, zg), (gx, y_r0, zg), (gx, y_r0 + 6.0, Z_TB), (gx, Y_D0 + 5.5, Z_TB), (Xk, Y_D1 + 5.5, Z_TB), (Xk, y_s, Zr), (Xk, y_end, Zr)]   # gedrueckt hinter den geoeffneten Begleiterklappen
        else:                                              # Begleiter: oben (Z 7,8) nach vorne, schraeg zum Knopf, vorne hinunter
            y_a = y_s - abs(Zr - Z_GG) * 0.30           # steil, erst nach den Schraegstuecken der Grundbass-Stangen
            if abs(gx - LK_X) < LK_FREI or abs(Xk - LK_X) < LK_FREI:   # am Luftknopf seitlich vorbei
                xd_ = LK_X + 7.0                           # auch gedrueckt (6 mm weiter hinten) frei vom Luftknopf
                pfad = [(gx, gy + 4.6, zg), (gx, Y_D0, Z_GG), (xd_, Y_D0 + 5.0, Z_GG), (xd_, LK_Y + 6.0, Z_GG), (xd_, LK_Y + 10.0, Z_GG + 12.0), (Xk, y_s, Zr), (Xk, y_end, Zr)]
            else:
                pfad = [(gx, gy + 4.6, zg), (gx, Y_D0, Z_GG), (Xk, Y_D1, Z_GG), (Xk, y_a, Z_GG), (Xk, y_s, Zr), (Xk, y_end, Zr)]
        pfad = [p for k_, p in enumerate(pfad) if k_ == 0 or math.dist(p, pfad[k_ - 1]) > 0.05]
        st = pfad_stab(pfad)
        nm_ = f"{n_}_{r_}{Xk:.0f}"
        mech.append((f"Schubstange_{nm_}", st))
        gelenk((gx, gy, zg), sd, sk_, st, nm_)
        arm_info.append((n_, nm_, gx, gy, r_, Xk))
# ---- Klappenhebel: von der Achse senkrecht hinunter, waagrecht unter die Klappenmitte ----
# Auflage unter der Deckelfuge ueber den Begleiter-Gelenkkoepfen ausgenommen
_ausn = [box(gx_ - 4.0, gx_ + 4.0, gy_ - 2.0, gy_ + GK_H + GK_L + 2.0, T_DECKEL_BASS - 0.1, Z_GG + 3) for (n2, nm_, gx_, gy_, r_, Xk_) in arm_info if RICHT[n2] < 0]
teile = [(n_, s_.cut(cq.Compound.makeCompound(_ausn)) if n_ == "Bassdeckel_Auflage_Fuge" else s_) for n_, s_ in teile]
for n_, y_, a_, h_ in ACHSEN:
    for j_, (pax, pk) in enumerate(hebel_pa[n_]):
        pts_ = [(pax, y_, Z_ACHSE), (pax, y_, Z_KH), (pk[0], pk[1], Z_KH)]
        mech.append((f"Klappenhebel_{n_}", pfad_stab(pts_)))
print("Mechanik Teile", len(mech), "| Achsen", {n_: [round(v, 1) for v in achs_x[n_]] for n_, *_ in ACHSEN})
# ---- Pruefung: Mechanik gegen Gehaeuse in Ruhe, dann jede Taste gedrueckt ----
gehaeuse = [("Bassboden_neu", boden)] + [(n_, s_) for n_, s_ in teile if n_ != "Bassboden"]
mech_pr = list(mech)
kol = {}
for n1, s1 in mech_pr:
    b1 = s1.BoundingBox()
    for n2, s2 in gehaeuse + [m_ for m_ in mech_pr if m_[0] != n1]:
        if not _bbt(b1, s2.BoundingBox()): continue
        if (n1.startswith("Achse_") and n2.startswith("Lagerbock")) or (n2.startswith("Achse_") and n1.startswith("Lagerbock")): continue
        if {n1.split("_")[0], n2.split("_")[0]} == {"Achse", "Klappenhebel"} and n1.split("_")[-1] == n2.split("_")[-1]: continue
        if n1.startswith("Schubstange_") and n2.startswith("Knopfzylinder_") and n2.split("_")[-1] == n1.split("_")[-1][1:]: continue
        v = s1.intersect(s2).Volume()
        if v > 0.1: kol.setdefault(n1, []).append((n2, round(v, 2)))
for k, v in sorted(kol.items()): print("KOLLISION", k, v[:6])
mech_d = dict(mech_pr); ged = {}; alle_ged = {}
for n_, y_, a_, h_ in ACHSEN:
    ARMLEN = abs(Z_ACHSE - Z_GEL[n_]); th_ = math.degrees(HUB_K / ARMLEN)
    x0_, x1_ = achs_x[n_]; ax_p, ax_q = cq.Vector(x0_, y_, Z_ACHSE), cq.Vector(x1_, y_, Z_ACHSE)
    pt_ = cq.Vertex.makeVertex(a_[0][1], y_, Z_GEL[n_]).rotate(ax_p, ax_q, 1.0)
    sg_ = -1.0 if pt_.Center().y > y_ else 1.0
    dreh = lambda s_: s_.rotate(ax_p, ax_q, sg_ * th_)
    beweg = {f"Achse_{n_}": dreh(mech_d[f"Achse_{n_}"]), f"Klappenhebel_{n_}": dreh(mech_d[f"Klappenhebel_{n_}"])}
    for (n2, nm_, gx_, gy_, r_, Xk_) in [q for q in arm_info if q[0] == n_]:
        for p_ in ("Schenkel_Knopf_", "Gelenkgabel_", "Gelenkbolzen_"): beweg[p_ + nm_] = dreh(mech_d[p_ + nm_])
        for p_ in ("Gelenkkopf_", "Schubstange_"): beweg[p_ + nm_] = mech_d[p_ + nm_].translate(cq.Vector(0, -HUB_K, 0))
        for nn_, s_ in teile:
            if nn_.startswith((f"Knopf_R{r_}_{Xk_:.0f}", f"Knopfzylinder_R{r_}_{Xk_:.0f}")): beweg[nn_] = s_.translate(cq.Vector(0, -HUB_K, 0))
    for (pax, pk) in hebel_pa[n_]:
        for nn_, s_ in klappen:
            if nn_.startswith(("Klappe_", "Begleiterklappe_")):
                bb_ = s_.BoundingBox()
                if bb_.xmin < pk[0] < bb_.xmax and bb_.ymin < pk[1] < bb_.ymax: beweg[nn_] = dreh(s_)
    # Klappenoeffnung an der Klappenmitte (Pruefung der Richtung)
    _kc = [s_ for nn_, s_ in beweg.items() if nn_.endswith("_Leder")]
    if _kc: print(f"Achse {n_}: Winkel {th_:.1f} Grad, Klappe (Leder) Z {min(s_.BoundingBox().zmin for s_ in _kc):.1f} (Ruhe {Z_BU + TIEF_V - 1.0:.1f})")
    alle_ged[n_] = dict(beweg)
    fest_ = [(nn_, s_) for nn_, s_ in gehaeuse + mech_pr if nn_ not in beweg]
    for n1, s1 in beweg.items():
        b1 = s1.BoundingBox()
        for n2, s2 in fest_:
            if (n1.startswith("Achse_") and n2.startswith("Lagerbock")) or n2.startswith(("Filzeinlage",)): continue
            if n1.startswith(("Knopf_", "Knopfzylinder_")) and n2.startswith(("Front", "Bassschild", "Filz")): continue
            if not _bbt(b1, s2.BoundingBox()): continue
            v_ = s1.intersect(s2).Volume()
            if v_ > 0.1: ged.setdefault(n_, []).append((n1, n2, round(v_, 2)))
for k_, v_ in ged.items(): print("GEDRUECKT", k_, v_[:8])
_bw = {nn_: (n_, s_) for n_, d_ in alle_ged.items() for nn_, s_ in d_.items()}
_fest = [(nn_, s_) for nn_, s_ in gehaeuse + mech_pr + lg_g if nn_ not in _bw and not nn_.startswith(("Luftknopf", "Lufthebel", "Luftklappe")) or nn_.endswith("_gedrueckt")]
_alle = []
_bl = list(_bw.items())
for i_, (n1, (a1, s1)) in enumerate(_bl):
    b1 = s1.BoundingBox()
    for n2, s2 in [(n2, s2) for n2, s2 in _fest] + [(n2, s2) for n2, (a2, s2) in _bl[i_ + 1:] if a2 != a1]:
        if (n1.startswith("Achse_") and n2.startswith("Lagerbock")) or n2.startswith("Filzeinlage"): continue
        if n1.startswith(("Knopf_", "Knopfzylinder_")) and n2.startswith(("Front", "Bassschild", "Filz")): continue
        if not _bbt(b1, s2.BoundingBox()): continue
        v_ = s1.intersect(s2).Volume()
        if v_ > 0.1: _alle.append((n1, n2, round(v_, 2)))
print("ALLE GEDRUECKT (inkl. Luftknopf): bewegte Teile", len(_bl), "| Kollisionen", len(_alle))
for q_ in _alle: print("ALLE GEDRUECKT", q_)
teile = [(n_, boden if n_ == "Bassboden" else s_) for n_, s_ in teile] + mech
FARBEN[:0] = [("Lagerbock", (0.25, 0.75, 0.35)), ("Achse", (0.55, 0.55, 0.60)),
              ("Schenkel_Knopf", (0.20, 0.40, 0.85)), ("Klappenhebel", (0.10, 0.65, 0.30)), ("Schubstange", (0.10, 0.60, 0.60)),
              ("Gelenkgabel", (0.95, 0.45, 0.10)), ("Gelenkkopf", (0.60, 0.20, 0.70)), ("Gelenkbolzen", (0.95, 0.85, 0.20))]
