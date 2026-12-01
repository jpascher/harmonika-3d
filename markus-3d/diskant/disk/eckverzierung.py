"""Eckverzierungen und Blechverdeck nach Johanns Strasser-Zeichnung (muster/strasser_verdeck.dxf, Edelstahl 0,5).
Eckverzierung: flach gezeichnet (Fraeskontur 68 bzw. 48 x 46,5), quer durch die Mitte geknickt und um die senkrechte
Kastenecke gelegt: die 68 bzw. 48 laufen die Ecke entlang, je 23,25 liegen auf den beiden Kastenseiten.
Breite (68) fuer den Bassteil, schmale (48) fuer den Diskant."""
import math, ezdxf, ezdxf.path, cadquery as cq
from ezdxf import bbox
from shapely.geometry import Polygon, Point, box as sbox
from shapely.ops import unary_union
from shapely import affinity

ECK_BEREICH = {"breit": (33.4, 101.4, -145.18, -98.7), "schmal": (118.21, 166.21, -145.18, -98.7)}


def _pts(e, tol=0.05):
    p = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(tol)]
    q = [p[0]] + [b for a, b in zip(p[:-1], p[1:]) if math.dist(a, b) > 1e-6]
    if len(q) > 2 and math.dist(q[0], q[-1]) < 1e-6: q = q[:-1]
    return q


def _drin(e, x0, x1, y0, y1):
    b = bbox.extents([e])
    return b.has_data and b.extmin.x >= x0 - 0.1 and b.extmax.x <= x1 + 0.1 and b.extmin.y >= y0 - 0.1 and b.extmax.y <= y1 + 0.1


def _loecher(m, x0, x1, y0, y1):
    lo = [Polygon(_pts(e)).buffer(0) for e in m.query('LWPOLYLINE[layer=="DURCHBRUCHE"]') if e.closed and _drin(e, x0, x1, y0, y1)]
    lo += [Point(c.dxf.center.x, c.dxf.center.y).buffer(c.dxf.radius, 16) for c in m.query('CIRCLE[layer=="DURCHBRUCHE"]') if _drin(c, x0, x1, y0, y1)]
    return unary_union(lo) if lo else None


def eck_2d(datei, art):
    """Umriss mit Durchbruechen; Knicklinie = senkrechte Achse u = 0, v laeuft entlang der Kastenecke."""
    m = ezdxf.readfile(datei).modelspace()
    x0, x1, y0, y1 = ECK_BEREICH[art]
    um = [Polygon(_pts(e)).buffer(0) for e in m.query('LWPOLYLINE[layer=="AUSSCHNEIDEN1"]') if e.closed and _drin(e, x0, x1, y0, y1)][0]
    lo = _loecher(m, x0, x1, y0, y1)
    pg = (um.difference(lo) if lo is not None else um).buffer(0)
    pg = affinity.translate(pg, -(x0 + x1) / 2, -(y0 + y1) / 2)
    return affinity.rotate(pg, 90, origin=(0, 0))          # Knick quer durch die Mitte -> u = 0


def _flach(pg, plane, sgn_v, t):
    out = None
    for g in (getattr(pg, "geoms", None) or [pg]):
        if g.area < 0.05: continue
        s = cq.Workplane(plane).polyline([(u, sgn_v * v) for u, v in list(g.exterior.coords)[:-1]]).close().extrude(t).val()
        for h in g.interiors:
            hp = [(u, sgn_v * v) for u, v in list(h.coords)[:-1]]
            if Polygon(hp).area > 0.02:
                s = s.cut(cq.Workplane(plane).polyline(hp).close().extrude(t + 2).translate(cq.Vector(*plane.zDir.toTuple()) * -1).val())
        out = s if out is None else out.fuse(s)
    return out


def eckblech(pg, xc, yc, sx, sy, zc, t=0.5):
    """Ecke (xc, yc), sx/sy = Richtung nach aussen (-1/+1); zc = Mitte entlang der Kante (Z)."""
    vorne = pg.intersection(sbox(0, -200, 200, 200)).buffer(0)
    seite = affinity.scale(pg.intersection(sbox(-200, -200, 0, 200)).buffer(0), -1, 1, origin=(0, 0))
    pv = cq.Plane(origin=(xc, yc, zc), xDir=(-sx, 0, 0), normal=(0, sy, 0))
    ps = cq.Plane(origin=(xc, yc, zc), xDir=(0, -sy, 0), normal=(sx, 0, 0))
    s1 = _flach(vorne, pv, sx * sy, t); s2 = _flach(seite, ps, -sx * sy, t)
    kn = pg.intersection(sbox(-0.3, -200, 0.3, 200))
    vv = [b for g in (getattr(kn, "geoms", None) or [kn]) for b in (g.bounds[1], g.bounds[3])]
    ecke = cq.Solid.makeBox(t, t, max(vv) - min(vv), cq.Vector(min(xc, xc + sx * t), min(yc, yc + sy * t), zc + min(vv)))
    return s1.fuse(s2).fuse(ecke).clean()


def eckverzierungen(datei, art, x0, x1, y0, y1, zc, t=0.5):
    pg = eck_2d(datei, art)
    return [(f"Eckverzierung_{k+1}", eckblech(pg, xc, yc, sx, sy, zc, t))
            for k, (xc, yc, sx, sy) in enumerate(((x0, y1, -1, 1), (x1, y1, 1, 1), (x0, y0, -1, -1), (x1, y0, 1, -1)))], pg


# ---------------- Blechverdeck (Strasser): grosse Flaeche + zwei Seitenteile, vorne mit Radius ----------------
# Zeichnung (strasser_verdeck.dxf): Hauptstueck 251,5 breit (abgewickelt 135,7 hoch: unten 42 gerade = vorne senkrecht + Radius,
# darueber 93,6 = Deckflaeche, die sich nach hinten auf 233 verjuengt, hinten zwei 5-mm-Lappen); Seitenteile = Querschnitt
# (Grundkante 114 mit Lasche + Loch, hinten 24,8 hoch, oben bis 28,2, vorne Viertelkreis R ca. 22, unten 6,2 senkrecht).
# Die drei Unterkanten (Hauptstueck vorne, beide Seitenteile) liegen auf dem Deckel; hinten zum Griffstock offen.
# Modell: Z < 0 = aussen (Verdeck), Y0 = hinteres Ende (am Griffstock), Mitte in X = xm. Lasche flach nach aussen auf den Deckel.
SEITE_L = dict(bbox=(-330.0, -276.0, -205.0, -85.0), P0=(-303.889, -88.259), Pb=(-319.218, -201.302))
PLATTE = dict(bbox=(-276.0, -24.0, -226.0, -89.0), x_mitte=-150.0, y_unten=-225.28, s_gerade=42.06)


def _profil(m):
    """Seitenteil links: Umriss als Polygon in (a, h): a entlang der Grundkante ab P0 (hinten), h senkrecht darauf (nach oben)."""
    x0, x1, y0, y1 = SEITE_L["bbox"]
    e = [e for e in m.query('LWPOLYLINE[layer=="AUSSCHNEIDEN1"]') if _drin(e, x0, x1, y0, y1)][0]
    p = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.03)]
    P0, Pb = SEITE_L["P0"], SEITE_L["Pb"]
    dl = math.dist(P0, Pb); d = ((Pb[0] - P0[0]) / dl, (Pb[1] - P0[1]) / dl); n = (-d[1], d[0])
    if sum(((q[0] - P0[0]) * n[0] + (q[1] - P0[1]) * n[1]) for q in p) < 0: n = (d[1], -d[0])
    T = lambda q: ((q[0] - P0[0]) * d[0] + (q[1] - P0[1]) * d[1], (q[0] - P0[0]) * n[0] + (q[1] - P0[1]) * n[1])
    pg = Polygon([T(q) for q in p]).buffer(0)
    if hasattr(pg, "geoms"): pg = max(pg.geoms, key=lambda g: g.area)        # offene Polylinie: kleine Zipfel am Schluss weg
    lo = _loecher(m, x0, x1, y0, y1)
    if lo is not None: pg = pg.difference(Polygon([T(q) for q in lo.exterior.coords])).buffer(0)
    return pg, dl


def _wp_flaeche(plane, pg, t):
    out = None
    for g in (getattr(pg, "geoms", None) or [pg]):
        if g.area < 0.02: continue
        wp = cq.Workplane(plane).polyline(list(g.exterior.coords)[:-1]).close()
        for h in g.interiors:
            if Polygon(h).area > 0.01: wp = wp.polyline(list(h.coords)[:-1]).close()
        try: s = wp.extrude(t).val()
        except Exception:
            s = cq.Workplane(plane).polyline(list(g.exterior.coords)[:-1]).close().extrude(t).val()
            for h in g.interiors:
                if Polygon(h).area > 0.01:
                    s = s.cut(cq.Workplane(plane).polyline(list(h.coords)[:-1]).close().extrude(t * 3).translate(cq.Vector(*plane.zDir.toTuple()) * (-t)).val())
        out = s if out is None else out.fuse(s)
    return out


def blechverdeck(datei, Y0, xm, t=0.5, n_bogen=14, x_ext=0.0, y_ext=0.0):
    """x_ext: Verdeck an beiden Enden um x_ext laenger (Umriss aussen, Muster bleibt); y_ext: Deckflaeche und Seitenteile
    hinten um y_ext zum Griffstock verlaengert (danach in diskant.py am Griffstock beschnitten). Lage vorne bleibt."""
    m = ezdxf.readfile(datei).modelspace()
    sp, dl = _profil(m)
    # Profilpunkte aus dem Umriss: hinten oben, vorne oben (Bogenanfang), Bogenende, vorne unten
    a_v = max(a for a, h in sp.exterior.coords if h > -0.1)                     # vordere Grundecke
    obere = sorted([(a, h) for a, h in sp.exterior.coords if h > 1.0], key=lambda q: q[0])
    a_h, h_h = obere[0]                                                          # hinten oben
    ecke = max(obere, key=lambda q: q[1])                                        # hoechster Punkt = Ende der Oberkante = Bogenanfang
    wand = [(a, h) for a, h in obere if a > a_v - 1.0]; h_w = min(h for a, h in wand) if wand else 6.19
    bogen = sorted([(a, h) for a, h in obere if ecke[0] <= a <= a_v - 0.01 and h <= ecke[1] + 1e-6], key=lambda q: -q[1])
    # Profil als Linienzug von vorne unten nach hinten oben (Innenkontur des Hauptstuecks)
    a_h0, h_h0 = a_h, h_h
    if y_ext:                                                                    # hinten verlaengert: Oberkante gerade weiter
        lt_ = math.dist(ecke, (a_h, h_h)); k_ = (lt_ + y_ext) / lt_
        a_h, h_h = ecke[0] + (a_h - ecke[0]) * k_, ecke[1] + (h_h - ecke[1]) * k_
        da_, dh_ = a_h - a_h0, h_h - h_h0
        # Seitenteil: hintere Kante (Grundpunkt a=0 und hinterer oberer Punkt) mit nach hinten verschieben
        sp = Polygon([((a + da_, h + (dh_ * h / h_h0 if h > 0 else 0.0)) if a < 1.0 and h > -0.5 else (a, h))
                      for a, h in list(sp.exterior.coords)[:-1]], [list(r_.coords)[:-1] for r_ in sp.interiors]).buffer(0)
    prof = [(a_v, 0.0), (a_v, h_w)] + [q for q in bogen[::-1] if h_w < q[1] < ecke[1]] + [ecke, (a_h, h_h)]
    seg = [math.dist(p, q) for p, q in zip(prof[:-1], prof[1:])]
    i_top = len(prof) - 2                                                        # letztes Segment = Deckflaeche
    s_ger = PLATTE["s_gerade"]
    # Abwicklung: s 0..s_ger auf Wand + Bogen, s_ger..Ende auf die Deckflaeche (jeweils gleichmaessig gestreckt)
    xp0, xp1, yp0, yp1 = PLATTE["bbox"]
    um = [Polygon(_pts(e)).buffer(0) for e in m.query('LWPOLYLINE[layer=="AUSSCHNEIDEN1"]') if e.closed and _drin(e, xp0, xp1, yp0, yp1)][0]
    lo = _loecher(m, xp0, xp1, yp0, yp1)
    pl = (um.difference(lo) if lo is not None else um).buffer(0)
    pl = affinity.translate(pl, xm - PLATTE["x_mitte"], -PLATTE["y_unten"])     # x -> X, y -> s
    if x_ext:                                                                    # 01.12.2026: an beiden Enden verlaengern
        def _xe(g_):                                                             # (Umriss nach aussen, Muster-Loecher bleiben)
            ex_ = [(x_ - x_ext if x_ < xm else x_ + x_ext, y_) for x_, y_ in list(g_.exterior.coords)[:-1]]
            return Polygon(ex_, [list(r_.coords)[:-1] for r_ in g_.interiors]).buffer(0)
        pl = _xe(pl) if not hasattr(pl, "geoms") else unary_union([_xe(g_) for g_ in pl.geoms])
    s_end = pl.bounds[3]
    if y_ext:                                                                    # Abwicklung hinten verlaengern (Kante + Lappen)
        f_o0 = (s_end - s_ger) / math.dist(ecke, (a_h0, h_h0)); ds_ = y_ext * f_o0
        def _ve(g_):
            ex_ = [(x_, y_ + ds_ if y_ > s_end - 5.6 else y_) for x_, y_ in list(g_.exterior.coords)[:-1]]
            return Polygon(ex_, [list(r_.coords)[:-1] for r_ in g_.interiors]).buffer(0)
        pl = _ve(pl) if not hasattr(pl, "geoms") else unary_union([_ve(g_) for g_ in pl.geoms])
        s_end = pl.bounds[3]
    L_unten = sum(seg[:i_top]); f_u = s_ger / L_unten; f_o = (s_end - s_ger) / seg[i_top]
    s_k = [0.0]
    for k, l_ in enumerate(seg): s_k.append(s_k[-1] + l_ * (f_u if k < i_top else f_o))
    Yb = Y0 - a_h0                                                               # Y = Yb + a  (hinterster Punkt der Zeichnung = Y0)
    P3 = lambda q: (Yb + q[0], -q[1])
    teile = []
    innen = (Yb + 50.0, -10.0)
    for k in range(len(prof) - 1):
        q0, q1 = P3(prof[k]), P3(prof[k + 1])
        band = pl.intersection(sbox(-1000, s_k[k], 1000, s_k[k + 1])).buffer(0)
        if band.is_empty: continue
        ly = math.dist(q0, q1); fy = ly / (s_k[k + 1] - s_k[k])
        band = affinity.scale(affinity.translate(band, 0, -s_k[k]), 1.0, fy, origin=(0, 0))
        yd = ((q1[0] - q0[0]) / ly, (q1[1] - q0[1]) / ly)
        nrm = (yd[1], -yd[0])                                                     # senkrecht in der YZ-Ebene
        if (innen[0] - q0[0]) * nrm[0] + (innen[1] - q0[1]) * nrm[1] > 0: nrm = (-nrm[0], -nrm[1])   # nach aussen
        pln = cq.Plane(origin=(0, q0[0], q0[1]), xDir=(1, 0, 0), normal=(0, -yd[1], yd[0]))
        sgn = 1.0 if (pln.zDir.y * nrm[0] + pln.zDir.z * nrm[1]) > 0 else -1.0
        s = _wp_flaeche(pln, band, sgn * t)
        if s is not None: teile.append(s)
    haupt = teile[0]
    for s in teile[1:]: haupt = haupt.fuse(s)
    haupt = haupt.clean()
    # Seitenteile: Ebene senkrecht, folgt der Plattenkante (verjuengt nach hinten); Lasche (h < 0) flach nach aussen
    bx = pl.bounds[0]                                                            # linke Plattenkante vorne (X)
    xr_top = min(x for x, s in pl.exterior.coords if abs(s - s_end) < 0.2 or s > s_end - 5.5)
    tanp = (xr_top - bx) / max(1e-6, (s_end - s_ger))
    def seite(sx):
        a_ref = ecke[0]
        Xl = lambda a: bx + (a_ref - a) * tanp
        xd = (-sx * tanp, 1.0, 0.0); ln = math.hypot(xd[0], xd[1]); xd = (xd[0] / ln, xd[1] / ln, 0.0)
        X0 = Xl(0.0) if sx > 0 else 2 * xm - Xl(0.0)
        if sx < 0: xd = (-xd[0], xd[1], 0.0)
        wand_ = sp.intersection(sbox(-500, 0, 500, 500)).buffer(0)
        lasche = sp.intersection(sbox(-500, -500, 500, 0)).buffer(0)
        aussen = (-xd[1], xd[0], 0.0) if sx > 0 else (xd[1], -xd[0], 0.0)        # horizontal nach aussen
        if aussen[0] * (-1 if sx > 0 else 1) < 0: aussen = (-aussen[0], -aussen[1], 0.0)
        pw = cq.Plane(origin=(X0, Yb, 0.0), xDir=xd, normal=(xd[1] * -1 * 0 + aussen[0], aussen[1], 0.0))
        # lokales y soll -Z sein: normal = xDir x yDir mit yDir = (0,0,-1)
        nw = (xd[1] * -1 - 0.0, 0.0 - xd[0] * -1, 0.0)
        pw = cq.Plane(origin=(X0, Yb, 0.0), xDir=xd, normal=nw)
        sg = 1.0 if (pw.zDir.x * aussen[0] + pw.zDir.y * aussen[1]) < 0 else -1.0     # Dicke nach innen
        sw = _wp_flaeche(pw, wand_, sg * t)
        # Lasche: lokales y = h (negativ) -> nach aussen, also yDir = nach innen; Dicke Z 0..-0.5
        yin = (-aussen[0], -aussen[1], 0.0)
        nl = (xd[1] * yin[2] - xd[2] * yin[1], xd[2] * yin[0] - xd[0] * yin[2], xd[0] * yin[1] - xd[1] * yin[0])
        pls = cq.Plane(origin=(X0, Yb, 0.0), xDir=xd, normal=nl)
        sl = _wp_flaeche(pls, lasche, t * (1.0 if pls.zDir.z < 0 else -1.0)) if not lasche.is_empty else None
        return sw.fuse(sl).clean() if sl is not None else sw
    info = dict(tiefe=a_v - a_h, h_hinten=h_h, h_vorne=ecke[1], h_wand=h_w, radius=round(a_v - ecke[0], 1), breite_vorne=pl.bounds[2] - pl.bounds[0],
                Y0=Y0, Y_vorne=Yb + a_v, loecher=len(getattr(lo, "geoms", [lo])) if lo is not None else 0)
    sl_ = seite(1)
    return [("Verdeck_Blech_Hauptteil", haupt), ("Verdeck_Blech_Seite_links", sl_), ("Verdeck_Blech_Seite_rechts", sl_.mirror("YZ", (xm, 0, 0)))], info
