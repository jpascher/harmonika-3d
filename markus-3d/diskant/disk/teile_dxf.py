# Fertigungszeichnungen (Johann 19.11.2026), aus den Daten des Generators (TEILE_DUMP, KST_STEP):
#  1. je Alu-Hebel eine DXF der Abwicklung (gestreckt): Kontur, Bohrung Ø6 (Messingbuchse), Biegelinien mit Winkel
#     Biegezugabe: Halbrund 5 mm (Innenradius 2,5), neutrale Faser k = 0,4, Blech 2 mm
#  2. je Reihe eine DXF des Holzteils (alle Holzteile einer Reihe gleich) mit Stueckzahl, Ein-/Ausfahrbogen R3 an der
#     laengsten geraden Kante, darunter das Alu-Teil als Referenz mit Bohrung
#  3. Kunststoffteil: STEP als Fraesteil (Rohblock: Abschraegungen werden nicht gefraest, nur Nuten, Taschen,
#     Durchbrueche, Rastmarken) und Fertigteil in Fraeslage; DXF Draufsicht auf die Lagerseite mit Taschen je Tiefe
# Aufruf: python3 teile_dxf.py <teile.pkl> <kunststoff.step> <ausgabeordner>
import sys, os, math, pickle, collections
import ezdxf, cadquery as cq
from shapely.geometry import Polygon, LineString, Point, box as sbox
from shapely.ops import unary_union, linemerge
from shapely import affinity

K_FAKTOR, R_INNEN = 0.4, 2.5        # Johann 19.11.: gebogen ueber Halbrund 5 mm -> Innenradius 2,5

def _ausgleich(theta, t):
    """Laengenkorrektur je Biegung gegenueber der scharfkantigen Mittellinie des Modells"""
    th = abs(theta)
    return th * (R_INNEN + K_FAKTOR * t) - 2 * (R_INNEN + t / 2) * math.tan(th / 2)

def _poly_pts(p): return [(float(a), float(b)) for a, b in p.exterior.coords]

def abwicklung(h, t, kvu, mit_abbildung=False):
    pts = h["pts"]                                   # [(Y, X)] Pfad des Arms ab ya
    seg = []                                         # (Y0, Y1, Steigung kk)
    for (ya_, xa_), (yb_, xb_) in zip(pts, pts[1:]):
        if yb_ - ya_ > 1e-6: seg.append((ya_, yb_, (xb_ - xa_) / (yb_ - ya_)))
    # Biegungen in Laengsrichtung (um senkrechte Achsen): an jedem Richtungswechsel, beginnend mit der Platte (kk = 0)
    knicke = []; k_vor = 0.0
    for y0_, y1_, kk in seg:
        th = math.atan(kk) - math.atan(k_vor)
        if abs(th) > math.radians(0.5): knicke.append((y0_, th))
        k_vor = kk
    def s_von(Y):
        s = Y; korr = 0.0
        for y0_, y1_, kk in seg:
            if Y <= y0_: break
            dy = min(Y, y1_) - y0_
            s += dy * (math.sqrt(1 + kk * kk) - 1)
        for yk, th in knicke:
            if Y > yk: korr += _ausgleich(th, t)
        return s + korr
    # Kroepfung (Reihen mit Knopfversatz): Biegungen um Achsen in Laengsrichtung bei u = U0 und U1
    u0, u1 = kvu; kv = h["kv"]
    g = math.sqrt(1 + (kv / (u1 - u0)) ** 2) if kv else 1.0
    thk = math.atan(kv / (u1 - u0)) if kv else 0.0
    def u_von(u):
        if not kv or u <= u0: return u
        if u <= u1: return u0 + (u - u0) * g + _ausgleich(thk, t)
        return u + (u1 - u0) * (g - 1) + 2 * _ausgleich(thk, t)
    proj = h["proj"]
    if proj.geom_type != "Polygon": proj = max(proj.geoms, key=lambda q: q.area)
    ring = LineString(proj.exterior.coords).segmentize(0.25)
    flach = Polygon([(s_von(Y), u_von(u)) for Y, u in ring.coords]).buffer(0)
    if flach.geom_type != "Polygon": flach = max(flach.geoms, key=lambda q: q.area)     # Splitter (Flaeche ~0) weg
    loch = (s_von(h["Yp"]), u_von(h["up"]))
    linien = []
    for yk, th in knicke:
        sk = s_von(yk - 1e-6) + _ausgleich(th, t) / 2
        L_ = LineString([(sk, -500), (sk, 500)]).intersection(flach)
        if not L_.is_empty: linien.append((L_, math.degrees(th), "laengs"))
    if kv:
        for uu, sg in ((u0, 1), (u1, -1)):
            uk = u_von(uu - 1e-6) + _ausgleich(thk, t) / 2
            L_ = LineString([(-500, uk), (900, uk)]).intersection(flach)
            if not L_.is_empty: linien.append((L_, sg * math.degrees(thk), "kroepf"))
    if mit_abbildung: return flach, loch, linien, s_von, u_von
    return flach, loch, linien

def _linien(msp, geo, layer):
    for g in (geo.geoms if hasattr(geo, "geoms") else [geo]):
        if g.geom_type == "LineString": msp.add_line(g.coords[0], g.coords[-1], dxfattribs={"layer": layer})

def _neu():
    d = ezdxf.new(setup=True); d.units = ezdxf.units.MM
    return d, d.modelspace()

def alu_dxf(D, ordner):
    t = D["T_ALU"]; rb = D["D_BUCHSE"] / 2; n = 0
    for h in D["hebel"]:
        flach, loch, linien = abwicklung(h, t, D["KV_U"])
        doc, msp = _neu()
        for lay, c in (("Kontur", 7), ("Bohrung_D6_Messingbuchse", 1), ("Biegelinie", 3), ("Text", 2)): doc.layers.add(lay, color=c)
        msp.add_lwpolyline(_poly_pts(flach), close=True, dxfattribs={"layer": "Kontur"})
        for inner in flach.interiors: msp.add_lwpolyline(list(inner.coords), close=True, dxfattribs={"layer": "Kontur"})
        rl = h.get("loch_d", 2 * rb) / 2                     # 27.11.: traditionell Ø2 (Achse), kugellager Ø5 (Lager)
        if "loch_d" not in h or flach.contains(Point(loch).buffer(rl + 0.3)):   # trad: Alu reicht nicht bis zur Achse -> keine Bohrung
            msp.add_circle(loch, rl, dxfattribs={"layer": "Bohrung_D6_Messingbuchse" if "loch_d" not in h else f"Bohrung_D{2 * rl:g}"})
        b = flach.bounds; ty = b[1] - 6
        msp.add_text(f"{h['G']} Alu {t:g} mm abgewickelt (k={K_FAKTOR:g}, Ri={R_INNEN:g})", height=2.5,
                     dxfattribs={"layer": "Text"}).set_placement((b[0], ty))
        for i, (L_, wink, art) in enumerate(linien):
            _linien(msp, L_, "Biegelinie")
            p = L_.centroid if not L_.is_empty else Point(0, 0)
            seite = ("zur Federseite (+X)" if wink > 0 else "von der Federseite weg (-X)") if art == "laengs" else ("Kroepfung " + ("hin" if wink > 0 else "zurueck"))
            msp.add_text(f"B{i+1}: {abs(wink):.1f} Grad {seite}", height=1.8, dxfattribs={"layer": "Text", "rotation": 90 if art == "laengs" else 0}).set_placement((p.x + 1.0, p.y))
        # 27.11.2026: Biegemarken als Bohrungen und eingravierte Hebelnummer (Reihe-Hebel, z. B. 1-08)
        import gravur, re as _re
        doc.layers.add("Biegemarke_Bohrung_D1", color=4); doc.layers.add("Gravur_Nummer", color=6)
        bl = [L_ for L_, _w, _a in linien if not L_.is_empty]
        marken = gravur.biegemarken(flach, bl, 1.0)
        for mx, my in marken: msp.add_circle((mx, my), 0.5, dxfattribs={"layer": "Biegemarke_Bohrung_D1"})
        m_ = _re.match(r".*R(\d+)_(\d+)$", h["G"]); nummer = f"{m_.group(1)}-{m_.group(2)}" if m_ else h["G"]
        sperr = unary_union([Point(loch).buffer(rl + 1.0)] + [L_.buffer(1.0) for L_ in bl] + [Point(q).buffer(1.2) for q in marken])
        zuege, hg = gravur.platziere(flach, nummer, 2.5, 0.8, sperr)
        if zuege:
            for z_ in zuege: msp.add_lwpolyline(z_, dxfattribs={"layer": "Gravur_Nummer"})
        else: print(f"  Achtung: Nummer {nummer} passt nicht auf {h['G']}")
        doc.saveas(os.path.join(ordner, f"{h['G']}_Alu_abgewickelt.dxf")); n += 1
    return n

def _ein_aus(msp, poly, R=3.0):
    co = list(poly.exterior.coords)
    i = max(range(len(co) - 1), key=lambda j: math.dist(co[j], co[j + 1]))
    (x0, y0), (x1, y1) = co[i], co[i + 1]
    L = math.dist(co[i], co[i + 1]); dx, dy = (x1 - x0) / L, (y1 - y0) / L
    M = ((x0 + x1) / 2, (y0 + y1) / 2)
    n_ = (dy, -dx)                                                     # eine Normale; nach aussen pruefen
    if poly.contains(Point(M[0] + n_[0] * 0.5, M[1] + n_[1] * 0.5)): n_ = (-n_[0], -n_[1])
    C = (M[0] + R * n_[0], M[1] + R * n_[1])
    def ang(v): return math.degrees(math.atan2(v[1], v[0]))
    a_m, a_ein, a_aus = ang((-n_[0], -n_[1])), ang((-dx, -dy)), ang((dx, dy))
    for a0, a1, lay in ((a_ein, a_m, "Einfahren_R3"), (a_m, a_aus, "Ausfahren_R3")):
        # kuerzeren Bogen zwischen a0 und a1 (90 Grad) zeichnen
        if (a1 - a0) % 360 > 180: a0, a1 = a1, a0
        msp.add_arc(C, R, a0, a1, dxfattribs={"layer": lay})
    msp.add_point(M, dxfattribs={"layer": "Einfahren_R3"})

def holz_dxf(D, ordner):
    anz = collections.Counter(h["r"] for h in D["hebel"]); n = 0
    for r in sorted(anz):
        hp = D["holz"].get(r)
        if hp is None: continue
        hp = Polygon([(Y, u) for u, Y in hp.exterior.coords]).buffer(0)                   # (u, Y) -> Zeichnung (Y, u)
        h0 = [h for h in D["hebel"] if h["r"] == r][0]
        doc, msp = _neu()
        for lay, c in (("Kontur_Holz", 7), ("Einfahren_R3", 3), ("Ausfahren_R3", 1), ("Alu_Referenz", 8), ("Bohrung_Referenz_D6", 1), ("Text", 2)): doc.layers.add(lay, color=c)
        ap = h0["proj"] if h0["proj"].geom_type == "Polygon" else max(h0["proj"].geoms, key=lambda q: q.area)
        msp.add_lwpolyline(_poly_pts(ap), close=True, dxfattribs={"layer": "Alu_Referenz"})
        msp.add_circle((h0["Yp"], h0["up"]), D["D_BUCHSE"] / 2, dxfattribs={"layer": "Bohrung_Referenz_D6"})
        msp.add_lwpolyline(_poly_pts(hp), close=True, dxfattribs={"layer": "Kontur_Holz"})
        _ein_aus(msp, hp)
        b = hp.bounds
        msp.add_text(f"Holzteil Reihe {r}: {anz[r]} Stueck, Dicke {D['T_HOLZ']:g} mm (Alu darunter nur Referenz)", height=2.5,
                     dxfattribs={"layer": "Text"}).set_placement((b[0], b[1] - 6))
        doc.saveas(os.path.join(ordner, f"Holzteil_Reihe{r}_{anz[r]}Stueck.dxf")); n += 1
    return n

def _schnitt(teil, z):
    sec = teil.intersect(cq.Solid.makeBox(2000, 2000, 0.002, cq.Vector(-1000, -1000, z - 0.001)))
    pg = []
    for f in sec.Faces():
        if abs(f.normalAt().z) < 0.9: continue
        def ring(w):
            try: return [(p.x, p.y) for p in (w.positionAt(k / 300) for k in range(301))]
            except Exception:
                return [(v.X, v.Y) for v in w.Vertices()]           # entartete Kante: nur die Eckpunkte
        try:
            inn = [r for r in (ring(w) for w in f.innerWires()) if len(r) > 2]
            pg.append(Polygon(ring(f.outerWire()), inn).buffer(0))
        except Exception: pass
    return unary_union(pg) if pg else Polygon()

def kugel_bahnen(doc, msp, teil, aus=3.0):
    """Laengsbohrungen Ø2 unter den Lagernuten: Kugelkopffraeser Ø2 mit duennem Hals (Lollipop), Hals laeuft in der
    1,5-mm-Nut, Kugel in Achsmitte ueber die ganze Laenge; je Bahn eine Linie mit Ein-/Ausfahren an den Stirnseiten."""
    bb = teil.BoundingBox(); achsen = []
    for f in teil.Faces():
        if f.geomType() != "CYLINDER": continue
        b = f.BoundingBox()
        if b.xlen < 5 or max(b.ylen, b.zlen) > 2.2: continue
        y, z = (b.ymin + b.ymax) / 2, (b.zmin + b.zmax) / 2
        if b.zmax > -0.01: z = b.zmax - 1.0                      # oben offen (Nut): Mitte = Oberkante Rundung - Radius
        if not any(abs(y - a[0]) < 0.3 and abs(z - a[1]) < 0.3 for a in achsen): achsen.append((y, z))
    for y, z in sorted(achsen):
        lay = f"Kugelfraeser_D2_Laengsbahn_T{-z:.2f}"
        if lay not in doc.layers: doc.layers.add(lay, color=4)
        msp.add_line((bb.xmin - aus, y), (bb.xmax + aus, y), dxfattribs={"layer": lay})
    return achsen

def kunststoff(kst_step, ordner, name):
    """kst_step: Fraesteil in Fraeslage (vom Generator, Lagerseite oben Z = 0, Abschraegungen als Rohblock aufgefuellt);
    daneben <...>_fertig.step = Fertigteil in gleicher Lage."""
    import shutil
    teil = cq.importers.importStep(kst_step).val(); bb = teil.BoundingBox()
    shutil.copy(kst_step, os.path.join(ordner, f"Kunststoffteil_{name}_fraesen.step"))
    shutil.copy(kst_step.replace(".step", "_fertig.step"), os.path.join(ordner, f"Kunststoffteil_{name}_fertig_in_Fraeslage.step"))
    roh = sbox(bb.xmin, bb.ymin, bb.xmax, bb.ymax)
    stufen = []; vor = None; z = -0.1
    while z > bb.zmin + 0.05:
        q = _schnitt(teil, z)
        F = roh.difference(q).buffer(-0.01).buffer(0.01)
        F = unary_union([g for g in (getattr(F, "geoms", None) or [F]) if g.geom_type == "Polygon" and g.area > 0.2])
        neu_ = vor is None or len(getattr(F, "geoms", [F])) != len(getattr(vor[1], "geoms", [vor[1]])) or abs(F.area - vor[1].area) > 0.1 * max(vor[1].area, 1.0)
        if neu_: stufen.append([-z, F]); vor = stufen[-1]
        else: vor[0] = -z; vor[1] = vor[1].union(F)
        z -= 0.25
    doc, msp = _neu()
    doc.layers.add("Rohblock_nicht_fraesen", color=8)
    msp.add_lwpolyline([(bb.xmin, bb.ymin), (bb.xmax, bb.ymin), (bb.xmax, bb.ymax), (bb.xmin, bb.ymax)], close=True, dxfattribs={"layer": "Rohblock_nicht_fraesen"})
    info = []
    for k, (tiefe, F) in enumerate(stufen):
        if F.is_empty: continue
        lay = f"Tasche_{k+1}_bis_T{tiefe:.2f}" + ("_durch" if tiefe > -bb.zmin - 0.5 else "")
        doc.layers.add(lay, color=(k % 6) + 1)
        for g in (getattr(F, "geoms", None) or [F]):
            if g.geom_type == "Polygon": msp.add_lwpolyline(list(g.simplify(0.02).exterior.coords), close=True, dxfattribs={"layer": lay})
        info.append((round(tiefe, 2), len(getattr(F, "geoms", [F]))))
    kugel_bahnen(doc, msp, teil)
    doc.saveas(os.path.join(ordner, f"Kunststoffteil_{name}_fraesen.dxf"))
    return info, (round(bb.xlen, 1), round(bb.ylen, 1), round(-bb.zmin, 1))

def schablone_dxf(D, ordner, d_fr=None):
    """01.12.2026 (Johann): je Reihe eine Fraesschablone fuer das Holzteil auf dem flachen Alu-Hebel.
    Ablauf an der Maschine: 1) Achsloch D2 in die Schablonenplatte bohren (Passstift durch die Buchse des Hebels);
    2) Tasche fuer den abgewickelten 2-mm-Alu-Hebel fraesen und den Hebel mit bereits aufgeklebtem Holzteil (Uebermass)
    einlegen; 3) Holzkontur exakt fraesen. Der Fraeser darf das Alu nie beruehren - geprueft wird die Fraeserbahn
    (Kontur aussen um den Fraeserradius) gegen den Alu-Umriss; Ein- und Ausfahrt liegen an der Stelle mit dem groessten
    Abstand zum Alu. Nullpunkt = Achsloch. Alle Hebel einer Reihe passen in dieselbe Tasche (Vereinigung der Umrisse)."""
    d_fr = float(d_fr or os.environ.get("HOLZ_FRAESER", "2.0")); rf = d_fr / 2; SP = 0.1   # Spiel der Alu-Tasche
    t = D["T_ALU"]; anz = collections.Counter(h["r"] for h in D["hebel"]); n = 0; bericht = []
    for r in sorted(anz):
        hp = D["holz"].get(r)
        if hp is None: continue
        hp = Polygon([(Y, u) for u, Y in hp.exterior.coords]).buffer(0)                   # (u, Y) wie die Alu-Projektion
        alus, holze = [], []
        for h in [h for h in D["hebel"] if h["r"] == r]:
            flach, loch, linien, s_von, u_von = abwicklung(h, t, D["KV_U"], mit_abbildung=True)
            ring = LineString(hp.exterior.coords).segmentize(0.25)
            hz = Polygon([(s_von(Y) - loch[0], u_von(u) - loch[1]) for Y, u in ring.coords]).buffer(0)
            alus.append(affinity.translate(flach, -loch[0], -loch[1])); holze.append(hz)
        seite = D.get("alu_seite", {}).get(r, 1)
        if seite < 0:                     # 01.12.2026: Alu auf der anderen Seite in die Holzfalz eingelassen -> Hebel liegt mit der
            alus = [affinity.scale(a_, -1, 1, origin=(0, 0)) for a_ in alus]       # Alu-Seite nach unten, Zeichnung gespiegelt
            holze = [affinity.scale(z_, -1, 1, origin=(0, 0)) for z_ in holze]
        holz = holze[0]
        abw = max(holz.symmetric_difference(z).area for z in holze)                       # Holzteil gleich auf allen Hebeln?
        alu = unary_union(alus).buffer(0)
        # Alu-Tasche: Umriss + Spiel, an spitzen Ecken Freistich (Kreis mit Fraeserradius), damit die Ecken des Blechs passen
        tasche = alu.buffer(SP, join_style=2)
        ecken = []
        for g_ in (alu.geoms if hasattr(alu, "geoms") else [alu]):
            co = list(g_.exterior.coords)[:-1]; m_ = len(co)
            for i in range(m_):
                a, b, c = co[i - 1], co[i], co[(i + 1) % m_]
                v1, v2 = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
                l1, l2 = math.hypot(*v1), math.hypot(*v2)
                if l1 < 0.2 or l2 < 0.2: continue
                w = math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))))
                if w < 150 and g_.buffer(-0.05).contains(Point(b[0] + (v1[0] / l1 + v2[0] / l2) * 0.3, b[1] + (v1[1] / l1 + v2[1] / l2) * 0.3)):
                    ecken.append(b)
        tasche = unary_union([tasche] + [Point(e).buffer(rf) for e in ecken]).buffer(0)
        # Fraeserbahn (Fraesermitte, aussen um das Holz), ueberall Holzdicke tief (Unterkante Holz = Oberkante Alu =
        # Schablonenoberflaeche), auch an der Stirnseite, wo das Alu vorsteht oder buendig ist (Johann 01.12.2026).
        # Ausgespart wird nur der Uebergang Holz -> Alu-Arm Richtung Lagerpunkt (Achsloch): dort beginnt die Bahn mit der
        # Einfahrt und endet mit der Ausfahrt (Viertelkreis R, nach aussen vom Holz weg); die Luecke ist so gross, dass
        # die Boegen den Arm nicht beruehren.
        th = D.get("T_HOLZ_R", {}).get(r, D["T_HOLZ"]); R = max(3.0, d_fr)
        mitte = LineString(holz.buffer(rf, join_style=1).exterior.coords)
        rest = alu.difference(holz.buffer(0.02))
        teile_ = list(rest.geoms) if hasattr(rest, "geoms") else [rest]
        arm = min(teile_, key=lambda g_: g_.distance(Point(0, 0)))                          # Arm zum Lagerpunkt
        if D.get("trad"):                 # Holzhebel mit Alu in der Falz, Alu-Seite unten: Alu steht 2 mm hoch auf der Schablone ->
            arme = [g_ for g_ in teile_ if g_.distance(holz) < 0.5 and g_.area > 0.2]   # jede Austrittsstelle aussparen,
            pruef = alu                                                                  # Fraeser darf nirgends aufs Alu
        else:
            arme, pruef = [arm], arm
        arm_nah = unary_union([g_.intersection(holz.buffer(rf + R + 2)) for g_ in arme])
        def boegen_fuer(bahn):
            co = list(bahn.coords); erg = []
            for lay, p1, p0, vor in (("3_Einfahren", co[0], co[1], False), ("3_Ausfahren", co[-1], co[-2], True)):
                t_ = (p1[0] - p0[0], p1[1] - p0[1]); lt = math.hypot(*t_) or 1.0; t_ = (t_[0] / lt, t_[1] / lt)   # zeigt aus der Bahn hinaus
                n_ = (t_[1], -t_[0])
                if holz.distance(Point(p1[0] + n_[0], p1[1] + n_[1])) < holz.distance(Point(p1[0] - n_[0], p1[1] - n_[1])): n_ = (-n_[0], -n_[1])
                C = (p1[0] + R * n_[0], p1[1] + R * n_[1])
                pts = [(C[0] - R * n_[0] * math.cos(w) + R * t_[0] * math.sin(w), C[1] - R * n_[1] * math.cos(w) + R * t_[1] * math.sin(w))
                       for w in [math.pi / 2 * k / 12 for k in range(13)]]
                erg.append((lay, pts if vor else pts[::-1]))
            return erg
        voll_l = boegen = None
        if D.get("trad"):                 # je Austrittsstelle eigene Luecke, jedes Ende nur so weit zurueck, bis sein Bogen frei ist
            Lm = mitte.length; ds = 0.1; ns = int(Lm / ds)
            def pt_(s_): q_ = mitte.interpolate(s_ % Lm); return (q_.x, q_.y)
            def bogen_(s_, vorwaerts):    # vorwaerts: Ausfahrt am Ende eines Stuecks (Richtung +s), sonst Einfahrt (Richtung -s)
                p1 = pt_(s_); p0 = pt_(s_ - 0.3 if vorwaerts else s_ + 0.3)
                t_ = (p1[0] - p0[0], p1[1] - p0[1]); lt = math.hypot(*t_) or 1.0; t_ = (t_[0] / lt, t_[1] / lt)
                n_ = (t_[1], -t_[0])
                if holz.distance(Point(p1[0] + n_[0], p1[1] + n_[1])) < holz.distance(Point(p1[0] - n_[0], p1[1] - n_[1])): n_ = (-n_[0], -n_[1])
                C = (p1[0] + R * n_[0], p1[1] + R * n_[1])
                pts = [(C[0] - R * n_[0] * math.cos(w) + R * t_[0] * math.sin(w), C[1] - R * n_[1] * math.cos(w) + R * t_[1] * math.sin(w))
                       for w in [math.pi / 2 * k / 12 for k in range(13)]]
                return pts if vorwaerts else pts[::-1]
            frei_ = lambda pts: LineString(pts).buffer(rf).intersection(pruef.buffer(-0.01)).area < 1e-3
            schlecht = [pruef.distance(Point(pt_(i_ * ds))) < rf + 0.3 for i_ in range(ns)]
            if any(schlecht) and not all(schlecht):
                i0 = schlecht.index(False)                                     # Start an einer freien Stelle
                lauf = schlecht[i0:] + schlecht[:i0]; luecken = []; i_ = 0
                while i_ < ns:
                    if lauf[i_]:
                        j_ = i_
                        while j_ < ns and lauf[j_]: j_ += 1
                        luecken.append([(i0 + i_) * ds, (i0 + j_) * ds]); i_ = j_
                    else: i_ += 1
                for lu in luecken:
                    for _k in range(200):                                     # Ausfahrt vor der Luecke
                        if frei_(bogen_(lu[0], True)): break
                        lu[0] -= 0.25
                    for _k in range(200):                                     # Einfahrt nach der Luecke
                        if frei_(bogen_(lu[1], False)): break
                        lu[1] += 0.25
                voll_l, boegen = [], []
                for k_, lu in enumerate(luecken):
                    a_, b_ = lu[1], luecken[(k_ + 1) % len(luecken)][0] + (Lm if k_ + 1 == len(luecken) else 0.0)
                    if b_ - a_ < 0.5: continue
                    pts_ = [pt_(a_ + (b_ - a_) * q_ / max(2, int((b_ - a_) / 0.25))) for q_ in range(max(2, int((b_ - a_) / 0.25)) + 1)]
                    voll_l.append(LineString(pts_)); boegen += [("3_Einfahren", bogen_(a_, False)), ("3_Ausfahren", bogen_(b_, True))]
                if not voll_l: voll_l = None
        for zu in ([] if voll_l else [0.3 + 0.5 * k for k in range(30)]):
            luecke = arm_nah.buffer(rf + zu)
            d_ = mitte.difference(luecke)
            stk = (linemerge(d_) if d_.geom_type == "MultiLineString" else d_) if not arm_nah.is_empty else mitte
            stk = [x for x in (stk.geoms if hasattr(stk, "geoms") else [stk]) if x.length > 0.3]
            if not stk or any(x.is_ring for x in stk): continue
            bg_ = [b_ for x in stk for b_ in boegen_fuer(x)]
            voll_l, boegen = stk, bg_
            if unary_union([LineString(b_).buffer(rf) for _l, b_ in bg_] + [x.buffer(rf) for x in stk]).intersection(pruef.buffer(-0.01)).area < 1e-3: break
        if voll_l is None: voll_l, boegen = [mitte], []
        bahn = voll_l[0]
        g_ = mitte.difference(unary_union([x.buffer(0.01) for x in voll_l]))
        flach_l = [x for x in (g_.geoms if hasattr(g_, "geoms") else [g_]) if x.length > 0.3]
        start = bahn.coords[0]
        trifft = unary_union([LineString(b_).buffer(rf) for _l, b_ in boegen] + [x.buffer(rf) for x in voll_l]).intersection(pruef.buffer(-0.01))
        RT = 0.0
        doc, msp = _neu()
        tv = "3_Fraeserbahn_D%g_volle_Tiefe_%g" % (d_fr, th); tr = "4_Aussparung_Uebergang_Lagerseite_nicht_fraesen"
        for lay, c in (("1_Achsloch_D2_bohren", 1), ("2_Alu_Tasche_T%g" % t, 5), ("Holzkontur_fertig", 7), (tv, 3), (tr, 6),
                       ("3_Einfahren", 3), ("3_Ausfahren", 1), ("Alu_Hebel_Referenz", 9), ("KONFLIKT_Fraeser_trifft_Alu", 1), ("Text", 2)):
            doc.layers.add(lay, color=c)
        msp.add_circle((0, 0), 1.0, dxfattribs={"layer": "1_Achsloch_D2_bohren"})
        for g_ in (tasche.geoms if hasattr(tasche, "geoms") else [tasche]):
            msp.add_lwpolyline(_poly_pts(g_), close=True, dxfattribs={"layer": "2_Alu_Tasche_T%g" % t})
        for a_ in alus: msp.add_lwpolyline(_poly_pts(a_), close=True, dxfattribs={"layer": "Alu_Hebel_Referenz"})
        msp.add_lwpolyline(_poly_pts(holz), close=True, dxfattribs={"layer": "Holzkontur_fertig"})
        for L_ in voll_l: msp.add_lwpolyline(list(L_.coords), dxfattribs={"layer": tv})
        for L_ in flach_l: msp.add_lwpolyline(list(L_.coords), dxfattribs={"layer": tr})
        for lay_, b_ in boegen: msp.add_lwpolyline(b_, dxfattribs={"layer": lay_})
        msp.add_point(start, dxfattribs={"layer": "3_Einfahren"})
        for g_ in (trifft.geoms if hasattr(trifft, "geoms") else [trifft]):
            if g_.geom_type == "Polygon" and g_.area > 0.001:
                msp.add_lwpolyline(_poly_pts(g_), close=True, dxfattribs={"layer": "KONFLIKT_Fraeser_trifft_Alu"})
        b = tasche.bounds
        ok = trifft.area < 0.001
        lv, lr = sum(L_.length for L_ in voll_l), sum(L_.length for L_ in flach_l)
        zeilen = [f"Schablone Holzteil Reihe {r} ({anz[r]} Hebel), Nullpunkt = Achsloch, Bahnen = Fraesermitte (Fraeser D{d_fr:g})",
                  f"1) Achsloch D2 bohren (Passstift)  2) Alu-Tasche {t:g} mm tief, Spiel {SP:g} mm, Freistiche an {len(ecken)} Ecken",
                  ("Alu-Seite nach unten: Alu in der Holzfalz " + ("rechts" if seite > 0 else "links, Zeichnung gespiegelt") if D.get("trad") else "Holzteil auf dem Alu"),
                  (f"3) Holzkontur Tiefe {th:g} mm (ganz durch), {len(voll_l)} Bahnstueck(e), jedes mit Ein- und Ausfahrt R{R:g}, Alu-Austritte ausgespart ({lv:.0f} mm Bahn)" if D.get("trad") else
                   f"3) Holzkontur Tiefe {th:g} mm (bis Oberkante Alu), auch an der Stirnseite; Einfahrt bei X{start[0]:.1f} Y{start[1]:.1f}, Ausfahrt am Bahnende, je R{R:g} ({lv:.0f} mm Bahn)"),
                  f"4) ausgespart: Uebergang Holz -> Alu Richtung Lagerpunkt ({lr:.0f} mm, nicht fraesen, von Hand versaeubern)",
                  "Pruefung: Fraeser beruehrt den Alu-Arm zum Lager " + ("nie - in Ordnung" if ok else f"! {trifft.area:.2f} mm2 (Layer KONFLIKT)")]
        for i_, z_ in enumerate(zeilen):
            msp.add_text(z_, height=2.2, dxfattribs={"layer": "Text"}).set_placement((b[0], b[1] - 6 - i_ * 3.5))
        doc.saveas(os.path.join(ordner, f"Schablone_Holzteil_Reihe{r}.dxf")); n += 1
        bericht.append(f"Reihe {r}: " + ("ok, Fraeser trifft das Alu nie" if ok else "KONFLIKT") + f"; Bahn {lv:.0f} mm Tiefe {th:g} mm, Aussparung Lagerseite {lr:.0f} mm; "
                       f"Holz auf allen Hebeln gleich (Abweichung {abw:.2f} mm2); Tasche {b[2] - b[0]:.0f} x {b[3] - b[1]:.0f} mm")
        print("  Schablone", bericht[-1])
    if bericht: open(os.path.join(ordner, "Schablonen_Pruefung.txt"), "w").write("\n".join(bericht) + "\n")
    return n

def holzhebel_dxf(D, ordner, d_fr=None):
    """01.12.2026 (Johann): Holzhebel traditionell/kugellager - der ganze Hebel wird aus dem Holz geschnitten (ohne Alu),
    also ohne Ein-/Auslauf-Aussparungen. Je Reihe: Achsbohrung (markiert), Tasche fuer das Alu (Vertiefung, Seite mit der
    Vertiefung immer oben -> Reihen mit der Falz auf +X werden gespiegelt), Aussenkontur durch. Nullpunkt = Achsmitte."""
    d_fr = float(d_fr or os.environ.get("HOLZ_FRAESER", "2.0")); rf = d_fr / 2; n = 0; bericht = []
    for r, H in sorted(D["holzhebel_2d"].items()):
        au, aY = H["achse"]
        def lage(g_):                                 # (u, Y) -> (Y, u) mit Nullpunkt Achse; Ansicht von -X, Falz +X -> spiegeln
            g_ = affinity.translate(Polygon([(Y, u) for u, Y in g_.exterior.coords]) if g_.geom_type == "Polygon" else
                                    unary_union([Polygon([(Y, u) for u, Y in q_.exterior.coords]) for q_ in g_.geoms]), -aY, -au)
            return affinity.scale(g_, -1, 1, origin=(0, 0)) if H["falz_plus_x"] else g_
        holz = lage(H["holz"]).buffer(0)
        tas = lage(H["tasche"]).buffer(0) if not H["tasche"].is_empty else Polygon()
        # Freistiche an den Innenecken der Tasche (Alu-Ecken), damit das Blech ganz hineinpasst
        ecken = []
        for g_ in (tas.geoms if hasattr(tas, "geoms") else ([tas] if not tas.is_empty else [])):
            co = list(g_.exterior.coords)[:-1]; m_ = len(co)
            for i in range(m_):
                a, b, c = co[i - 1], co[i], co[(i + 1) % m_]
                v1, v2 = (a[0] - b[0], a[1] - b[1]), (c[0] - b[0], c[1] - b[1])
                l1, l2 = math.hypot(*v1), math.hypot(*v2)
                if l1 < 0.2 or l2 < 0.2: continue
                w = math.degrees(math.acos(max(-1, min(1, (v1[0] * v2[0] + v1[1] * v2[1]) / (l1 * l2)))))
                mitte_ = Point(b[0] + (v1[0] / l1 + v2[0] / l2) * 0.3, b[1] + (v1[1] / l1 + v2[1] / l2) * 0.3)
                if w < 150 and g_.buffer(-0.05).contains(mitte_) and holz.buffer(-0.3).contains(Point(b)):
                    ecken.append(b)
        if ecken: tas = unary_union([tas] + [Point(e).buffer(rf).intersection(holz) for e in ecken]).buffer(0)
        th, tt, dl = H["dicke"], H["tasche_t"], H["loch_d"]
        doc, msp = _neu()
        lb = "1_Achsbohrung_D%g_durch" % dl; lt = "2_Tasche_Vertiefung_T%g_oben" % round(tt, 2); lk = "3_Kontur_aussen_durch_T%g" % th
        for lay, c in ((lb, 1), ("1_Achse_Markierung", 1), (lt, 5), (lk, 7), ("Text", 2)): doc.layers.add(lay, color=c)
        msp.add_circle((0, 0), dl / 2, dxfattribs={"layer": lb})
        for a_, b_ in (((-dl, 0), (dl, 0)), ((0, -dl), (0, dl))): msp.add_line(a_, b_, dxfattribs={"layer": "1_Achse_Markierung"})
        for g_ in (tas.geoms if hasattr(tas, "geoms") else ([tas] if not tas.is_empty else [])):
            if g_.area > 0.05: msp.add_lwpolyline(_poly_pts(g_), close=True, dxfattribs={"layer": lt})
        msp.add_lwpolyline(_poly_pts(holz), close=True, dxfattribs={"layer": lk})
        b = holz.bounds
        zeilen = [f"Holzhebel Reihe {r}: {H['anz']} Stueck, Holz {th:g} mm, Nullpunkt = Achsmitte, Fraeser D{d_fr:g}",
                  "SEITE MIT DER VERTIEFUNG OBEN" + (" (Zeichnung gespiegelt)" if H["falz_plus_x"] else ""),
                  f"1) Achsbohrung D{dl:g} durch (Mitte markiert)  2) Tasche fuer das Alu {tt:g} mm tief, Freistiche an {len(ecken)} Ecken",
                  f"3) Aussenkontur durch ({th:g} mm), ganzer Hebel aus dem Holz - keine Ein-/Auslauf-Aussparung"]
        if H.get("anz_andere"): zeilen.append(f"Achtung: {H['anz_andere']} Hebel dieser Reihe mit Knopf in einer anderen Reihe haben eine eigene Form")
        for i_, z_ in enumerate(zeilen):
            msp.add_text(z_, height=2.0, dxfattribs={"layer": "Text"}).set_placement((b[0], b[1] - 5 - i_ * 3.2))
        doc.saveas(os.path.join(ordner, f"Holzhebel_Reihe{r}_{H['anz']}Stueck.dxf")); n += 1
        bericht.append(f"Reihe {r}: {H['anz']} Stueck, {b[2] - b[0]:.1f} x {b[3] - b[1]:.1f} mm, Tasche {tas.area:.0f} mm2 T{tt:g}, "
                       f"Achsbohrung D{dl:g}, Vertiefung oben" + (" (gespiegelt)" if H["falz_plus_x"] else ""))
        print("  Holzhebel", bericht[-1])
    if bericht: open(os.path.join(ordner, "Holzhebel_Uebersicht.txt"), "w").write("\n".join(bericht) + "\n")
    return n

def main(dump, kst_step, ordner):
    os.makedirs(ordner, exist_ok=True)
    D = pickle.load(open(dump, "rb"))
    ad = os.path.join(ordner, "Alu_Hebel_abgewickelt"); os.makedirs(ad, exist_ok=True)
    hd = os.path.join(ordner, "Holzteile"); os.makedirs(hd, exist_ok=True)
    if os.environ.get("ALU_ZUKAUF"):                           # 27.11.2026: Ital-Mechanik mit 3-mm-Achse - Hebel zugekauft
        os.rmdir(ad)
        open(os.path.join(ordner, "Alu-Hebel_zugekauft.txt"), "w").write(
            "Winkel-/Ital-Griffstock mit 3-mm-Achse: die Alu-Hebel werden zugekauft, daher keine Fraesdaten.\n")
        print("Alu-Abwicklungen: keine (Hebel zugekauft)")
    else:
        print("Alu-Abwicklungen:", alu_dxf(D, ad))
        import alu_verschachteln                               # 27.11.2026: alle Alu-Hebel auf Fraestafeln 300 x 600
        alu_verschachteln.main(ad, os.path.join(ordner, "Alu_Hebel_alle_verschachtelt.dxf"),
                               float(os.environ.get("ALU_PLATTE_BREITE", "300")), 2.0, 2.0,
                               float(os.environ.get("ALU_PLATTE_HOEHE", "600")))
    if D.get("holzhebel_2d"):                                  # 01.12.2026: traditionell/kugellager - Holzhebel ganz aus Holz
        print("Holzhebel:", holzhebel_dxf(D, hd))
    else:
        print("Holzteile:", holz_dxf(D, hd))
        print("Schablonen Holzteil auf Alu:", schablone_dxf(D, hd))
    if os.path.exists(kst_step): print("Kunststoffteil:", kunststoff(kst_step, ordner, D["instrument"]))
    else: print("Kunststoffteil: keines (Winkel- bzw. Holzgriffstock)")   # 26.11.2026

if __name__ == "__main__":
    main(*sys.argv[1:4])
