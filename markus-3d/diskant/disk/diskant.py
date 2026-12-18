# Diskantteil Markus (ohne Diskantmechanik) aus den CamBam-DXF in 0-Markus/Diskant
# Modell: X = x_boden + 380 (0..380), Y = y_boden (0..205, Y=0 Griffstockseite), Z = 0 Bodenaussenseite,
#         Z > 0 nach innen (Balgseite), Verdeck bei Z < 0.
# Aufruf: python3 diskant.py <variante> <ausgabe.step>     variante = Ordnername unter var/ (z.B. BESASDES)
import sys, os, glob, math, ezdxf, ezdxf.path, cadquery as cq
from ezdxf import bbox

VAR = sys.argv[1] if len(sys.argv) > 1 else "BESASDES"
OUT = sys.argv[2] if len(sys.argv) > 2 else f"Diskantteil_Markus_{VAR}.step"
BXO = 380.0
L, B = 380.0, 205.0
T_BODEN = 4.0             # Diskantboden 4 mm (Angabe Johann)
T_LEDER = 0.0 if os.environ.get("SCHIEBER") == "1" else 1.0   # Bodenleder innen, gelocht (02.12.2026: bei Registerschiebern kein Bodenleder)
Z_ST = T_BODEN + T_LEDER  # Auflage der Stimmstoecke
H_RAHMEN, D_RAHMEN = 51.0, 5.5   # (Johann 16.11.: niedriger, Randleiste oben 61 >= Stimmstock 60,5)  # Rahmen wie Bass (Zinken, Verzierungen als Taschen), 382 x 207 aussen, Boden 1 mm eingelassen
RI = D_RAHMEN - 1.0             # Rahmen-Innenkante ab Bodenkante
T_ZARGE = RI
T_SOLE, T_WAND, H_WAND, NEIG = 3.0, 10.0, 60.0, 4.0   # Sohle 3 mm (CamBam -6 nur zum sicheren Durchfraesen)
T_PLATTE, TASCHE = 2.0, 2.0
R_GEH, R_VD, VD_DY = 2.0, 1.5, -3.0   # Kantenradien Gehaeuse/Verdeck, Verdeck 3 mm Richtung Griffstock
T_VD, H_VD = 3.5, 32.0    # Verdeck-Wandstaerke 3,5 mm (Johann 16.11.), Seitenstreifen 31,5

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, y0, z0)).val()
L_GRUND, DL = 380.0, 0.0      # Grundlaenge des Markus-Gehaeuses; DL = Streckung im Instrument-Modus
def _saubere_x(s_, x_ziel, such=120.0):
    """X-Ebene nahe x_ziel, an der der Koerper prismatisch ist (keine Kante quer zu X in +-1 mm)."""
    sp = []
    for e in s_.Edges():
        b = e.BoundingBox()
        if e.geomType() == "LINE" and abs(e.startPoint().y - e.endPoint().y) < 1e-6 and abs(e.startPoint().z - e.endPoint().z) < 1e-6:
            continue                                             # Kante laengs X
        sp.append((b.xmin - 1.0, b.xmax + 1.0))
    for d in [k * 0.5 for k in range(int(such * 2))]:
        for x in (x_ziel + d, x_ziel - d):
            if all(not (a < x < b) for a, b in sp): return x
    return None
def strecke(s_, d, x_ziel=None, name=""):
    """Koerper an einer sauberen Ebene x_c aufschneiden, rechten Teil um d verschieben, Luecke mit dem Querschnitt fuellen."""
    if abs(d) < 1e-9: return s_
    b = s_.BoundingBox()
    x_ziel = (b.xmin + b.xmax) / 2 if x_ziel is None else x_ziel
    if b.xmax <= x_ziel - 50 or b.xmin >= x_ziel + 50:          # ganz links bzw. ganz rechts: nur verschieben
        return s_ if b.xmax <= x_ziel else s_.translate(cq.Vector(d, 0, 0))
    xc = _saubere_x(s_, min(max(x_ziel, b.xmin + 5), b.xmax - 5))
    if xc is None:
        print(f"   STRECKEN {name}: keine prismatische Stelle gefunden - nur verschoben"); return s_
    W = 1e4
    li = s_.intersect(box(b.xmin - 1, xc, -W, W, -W, W))
    if d > 0:
        re = s_.intersect(box(xc, b.xmax + 1, -W, W, -W, W)).translate(cq.Vector(d, 0, 0))
        fl = [f for f in li.Faces() if abs(f.Center().x - xc) < 1e-4 and abs(abs(f.normalAt().x) - 1) < 1e-6]
        mi = [cq.Solid.extrudeLinear(f, cq.Vector(d, 0, 0)) for f in fl]
        neu = li
        for m_ in mi + [re]: neu = neu.fuse(m_)
    else:
        re = s_.intersect(box(xc - d, b.xmax + 1, -W, W, -W, W)).translate(cq.Vector(d, 0, 0))
        neu = li.fuse(re)
    neu = neu.clean()
    print(f"   gestreckt {name}: bei X {xc:.1f} um {d:+.2f} mm, Volumen {s_.Volume():.0f} -> {neu.Volume():.0f}")
    return neu
def vereinigt(liste):
    c = liste[0]
    for s in liste[1:]: c = c.fuse(s)
    return c
def bohrungen(punkte, d, z0, z1):
    return [cq.Workplane("XY").center(x, y).circle(d/2).extrude(z1-z0).translate((0, 0, z0)).val() for x, y in punkte]
SCHIEBER = os.environ.get("SCHIEBER") == "1"     # 28.11.2026: Registerschieber (Doppelschieber A/B je Stimmstock, Epoxy 0,5)
LO_B, LO_H = 8.0, 9.8                            # eckige Oeffnungen im Boden/Leder/Sohle (Block 3-chor eckig)
def oeffnungen(punkte, z0, z1):
    if not SCHIEBER: return bohrungen(punkte, 10.5, z0, z1)
    return [box(x - LO_B/2, x + LO_B/2, y - LO_H/2, y + LO_H/2, z0, z1) for x, y in punkte]
def schneide(s, werkzeuge):
    if not werkzeuge: return s
    return s.cut(cq.Compound.makeCompound(werkzeuge))

def kreise_der_inserts(m, layer):
    out = []
    for ins in m.query(f'INSERT[layer=="{layer}"]'):
        for e in ins.virtual_entities():
            if e.dxftype() == "CIRCLE":
                out.append((e.dxf.center.x, e.dxf.center.y, e.dxf.radius))
    return out
def dedupe(pts, tol=0.3):
    r = []
    for p in pts:
        if all(abs(p[0]-q[0]) > tol or abs(p[1]-q[1]) > tol for q in r): r.append(p)
    return r

teile = []   # (name, solid, farbe)
# ---------------- Diskantboden ----------------
bm = ezdxf.readfile("boden.dxf").modelspace()
loecher = dedupe(kreise_der_inserts(bm, "2Füllung-Öffnug"))
# Instrument-Modus (INSTRUMENT=tastenliste.txt): Loecher, Klappen und Stimmstock-Kammern aus der Tastenliste (instrument.py)
INSTR = None
if os.environ.get("INSTRUMENT"):
    import instrument as _ins
    INSTR = _ins.erzeuge(_ins.lies(os.environ["INSTRUMENT"]))
    loecher = [(x - BXO, y, 5.25) for R_ in INSTR["reihen"].values() for x, y in R_["loecher"]]
    print("Instrument:", INSTR["name"], "%d-choerig" % INSTR["choerig"], "Gehaeuse X %.2f" % INSTR["gehaeuse_x"])
    if INSTR.get("verdeck_hoehe"):              # 29.11. (Strasser): niedrigerer Griffstock -> Verdeck niedriger
        H_VD = float(INSTR["verdeck_hoehe"]); print(f"   Verdeckhoehe aus der Tastenliste: {H_VD:.1f} mm")
    L = round(INSTR["gehaeuse_x"], 2); DL = L - L_GRUND
    if abs(DL) > 1e-6: print(f"   Gehaeuse gestreckt: {L_GRUND} -> {L} mm (DL {DL:+.2f})")
T_LEI_ZWEI = 0.8 if (SCHIEBER and INSTR is not None and INSTR.get("register_art") == "zwei") else 0.0   # 18.12.: FR4-Leisten 0,8 unter der Sohle (Schieber 0,6 + 0,2 Luft)
X_STRECK = float(INSTR.get("streck_x", L_GRUND / 2)) if INSTR else L_GRUND / 2   # Streckstelle (alte Koordinaten)
boden = box(RI, L - RI, RI, B - RI, 0, T_BODEN)          # Boden liegt innerhalb des Rahmens (zwischen den Rahmenwaenden)
werk = oeffnungen([(x + BXO, y) for x, y, r in loecher], -1, T_BODEN + 1)
ZWEI = INSTR is not None and INSTR["choerig"] == 2
if SCHIEBER and INSTR is not None: LO_B = INSTR.get("loch_breite", LO_B)   # Oeffnungsbreite aus der Tripelteilung
T3 = INSTR.get("klappenteilung", 26.25) if INSTR is not None else 26.25     # Tripelteilung (Markus 26,25)
HF = INSTR["knopfabstand"] / 2 if ZWEI else T3 / 3   # halbe Feldteilung fuer Abstufungsbloecke (Markus 17,5, Marie 19)
_bm2 = ezdxf.readfile(INSTR["boden_dxf"]).modelspace() if INSTR is not None and INSTR.get("boden_dxf") and os.path.exists(INSTR["boden_dxf"]) else None
if ZWEI and _bm2 is None: print("ACHTUNG: 2-choerig ohne boden_dxf - Klappenumriss/Griffstockfuesse aus boden.dxf")
_gh = ([(c, INSTR["verschub"]) for c in _bm2.query('CIRCLE') if "griffstock" in c.dxf.layer.lower()] if _bm2 is not None else
       [(c, BXO) for c in bm.query('CIRCLE') if c.dxf.layer in ("GH-füllung-innenabmessungen", "0Griffstockleiste")])
if os.environ.get("MECHANIK", "1") == "1" and INSTR is not None: _gh = []   # 19.11.: Griffstock-Loecher setzt hebel.py (Schrauben von unten)
for c, _ox in _gh:
    _xb = c.dxf.center.x + _ox
    if _ox != BXO:
        werk += bohrungen([(_xb, c.dxf.center.y)], 2*c.dxf.radius, -1, T_BODEN + 1); continue
    werk += bohrungen([(_xb + (DL if _xb > X_STRECK else 0.0), c.dxf.center.y)], 2*c.dxf.radius, -1, T_BODEN + 1)
boden = schneide(boden, werk)
teile.append(("Diskantboden", boden, "Holz"))
leder = box(T_ZARGE, L - T_ZARGE, T_ZARGE, B - T_ZARGE, T_BODEN, T_BODEN + max(T_LEDER, 1.0))
leder = schneide(leder, oeffnungen([(x + BXO, y) for x, y, r in loecher], T_BODEN - 1, T_BODEN + 2))
# Verstaerkung innen im Griffstockbereich: 5-mm-Leiste auf dem Boden von der Frontwand bis zu den Stimmstocksohlen
Y_VERST = 47.0
leder = leder.cut(box(0, L, 0, Y_VERST, T_BODEN - 1, T_BODEN + 2))
if T_LEDER > 0: teile.append(("Bodenleder", leder, "Leder"))
Z_VERST = T_BODEN + 5.0
if SCHIEBER:                     # 03.12.2026 (Johann): Leiste auf ganzer Laenge bis 0,2 unter die Kulissen (Platz fuer Winkelhebel und Koppelstangen)
    import registermechanik as _rmv
    Z_VERST = _rmv.Z_VERST
verst = box(T_ZARGE, L - T_ZARGE, T_ZARGE, Y_VERST, T_BODEN, Z_VERST)
print("Boden: Ventilloecher", len(loecher), "Bohrungen", len(werk) - len(loecher))

# ---------------- Diskantklappen (aussen auf dem Boden, unter dem Verdeck) ----------------
# Umriss je Klappe aus dem Bodenblock: "Klappen-rand-aussen" = Klappe, "Klappen-rand-3mm" = Filz/Leder-Polster.
T_POLSTER, T_KLAPPE = 3.4, 4.0     # Polster (Filz+Leder) gleich gross wie die Klappe, liegt am Boden auf; Klappe 4 mm (Schnitt)
n_kl = 0
gesehen = []
KL_TEILE = []        # (Mitte, Klappe, Polster) - mit Mechanik kommen sie in die Hebelgruppe
MIT_MECH = os.environ.get("MECHANIK", "1") == "1"
def _klappen_quellen():
    """Liefert je Klappe die Umriss-Polylinien (Weltkoordinaten der Boden-DXF)."""
    if INSTR is None:
        for ins in bm.query('INSERT[layer=="2Füllung-Öffnug"]'):
            p0 = (round(ins.dxf.insert.x, 2), round(ins.dxf.insert.y, 2))
            if p0 in gesehen: continue           # doppelte Inserts in der Zeichnung
            gesehen.append(p0)
            yield list(ins.virtual_entities())
        return
    # Vorlage-Inserts je Lage (*U4 = unten, *U3 = oben) aus boden.dxf; 2-choerig: Block 2chor-klappe (Lage "-")
    vorl = {}
    for ins in (list(_bm2.query('INSERT')) if _bm2 is not None else []) + list(bm.query('INSERT[layer=="2Füllung-Öffnug"]')):
        vorl.setdefault({"*U4": "unten", "*U3": "oben"}.get(ins.dxf.name, "-"), ins)
    for R_ in INSTR["reihen"].values():
        for k_ in R_["klappen"]:
            ins = vorl.get(k_["lage"]) or next(iter(vorl.values()))
            off_ = 8.0 if ins.dxf.name == "*U4" else -8.0 if ins.dxf.name == "*U3" else 0.0
            ziel = (k_["x"] - BXO, k_["y"] + off_)
            d_ = (ziel[0] - ins.dxf.insert.x, ziel[1] - ins.dxf.insert.y)
            yield [v.translate(d_[0], d_[1], 0) for v in ins.virtual_entities()], k_["x"]
KL_PTS = []   # 18.12.: Klappenumrisse (Markierungsnut Variante zwei)
_KL_F = T3 / 26.25 if (INSTR is not None and not ZWEI) else 1.0      # 3-choerig: Klappen mit der Tripelteilung schmaeler
for _q in _klappen_quellen():
    _ves, _kx = _q if isinstance(_q, tuple) else (_q, None)
    for v in _ves:
        if v.dxftype() != "LWPOLYLINE": continue
        pts = [(q.x + BXO, q.y) for q in ezdxf.path.make_path(v).flattening(0.05)]
        if _kx is not None and abs(_KL_F - 1.0) > 1e-9: pts = [(_kx + (x_ - _kx) * _KL_F, y_) for x_, y_ in pts]
        pts = [q for i_, q in enumerate(pts) if i_ == 0 or math.hypot(q[0]-pts[i_-1][0], q[1]-pts[i_-1][1]) > 1e-4]
        if math.hypot(pts[0][0]-pts[-1][0], pts[0][1]-pts[-1][1]) < 1e-4: pts = pts[:-1]
        if v.dxf.layer == "Klappen-rand-aussen":
            kl_ = cq.Workplane("XY").polyline(pts).close().extrude(T_KLAPPE).translate((0, 0, -T_POLSTER - T_KLAPPE)).val()
            po_ = cq.Workplane("XY").polyline(pts).close().extrude(T_POLSTER).translate((0, 0, -T_POLSTER)).val()
            mi_ = (sum(q[0] for q in pts) / len(pts), sum(q[1] for q in pts) / len(pts))
            KL_TEILE.append((mi_, kl_, po_)); KL_PTS.append(list(pts))
            if not MIT_MECH:
                teile.append((f"Klappe_{n_kl+1}", kl_, "Klappe")); teile.append((f"Klappenpolster_{n_kl+1}", po_, "Leder"))
    n_kl += 1
print("Klappen:", n_kl)
if T_LEI_ZWEI > 0 and KL_PTS:
    # 18.12.2026 (Johann): Variante zwei - Klappen-Aussenmasse als Fraesnut im Boden (aussen, 1 mm tief, 1,5-mm-Fraeser,
    # Nut 1,6 breit ausserhalb des Klappenumrisses) - Boden wird von aussen gefraest
    from shapely.geometry import Polygon as _KP
    from shapely.ops import unary_union as _kuu
    _ku = [_KP(q_).buffer(0) for q_ in KL_PTS if len(q_) > 2]
    _kn = _kuu([q.buffer(1.6, join_style=2).difference(q) for q in _ku]).difference(_kuu(_ku))
    _nut = None
    for _g in getattr(_kn, "geoms", [_kn]):
        if _g.area < 0.5: continue
        _g = _g.simplify(0.01)
        _sg = cq.Workplane("XY").polyline(list(_g.exterior.coords)[:-1]).close().extrude(1.0 + 1.0).translate((0, 0, -1.0)).val()
        for _h in _g.interiors:
            _sg = _sg.cut(cq.Workplane("XY").polyline(list(_h.coords)[:-1]).close().extrude(4.0).translate((0, 0, -2.0)).val())
        _nut = _sg if _nut is None else _nut.fuse(_sg)
    if _nut is not None:
        teile = [(n_, s_.cut(_nut) if n_ == "Diskantboden" else s_, f_) for n_, s_, f_ in teile]
        print(f"   Variante zwei: Klappen-Markierungsnut aussen im Boden ({len(_ku)} Klappen, 1 mm tief, 1,6 breit)")

# ---------------- Rahmen (aus Dr_front/rueck/seite.step, erzeugt mit rahmen_d.py wie die Bass-Rahmenteile) ----------------
imp = lambda f: cq.importers.importStep(f).val()
O_, XA, ZA = cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), cq.Vector(0, 0, 1)
st = lambda s_: s_.rotate(O_, XA, 90)
LR, BR = L_GRUND + 2.0, B + 2.0      # Rahmen aus den STEP-Teilen in Grundlaenge, danach gestreckt
rah = [("Rahmen_hinten", st(imp("Dr_rueck_51.step")).translate(cq.Vector(0, D_RAHMEN, 0))),
       ("Rahmen_vorne", st(imp("Dr_front_51.step")).rotate(O_, ZA, 180).translate(cq.Vector(LR, BR - D_RAHMEN, 0))),
       ("Rahmen_links", st(imp("Dr_seite_51.step")).rotate(O_, ZA, -90).translate(cq.Vector(D_RAHMEN, BR, 0))),
       ("Rahmen_rechts", st(imp("Dr_seite_51.step")).rotate(O_, ZA, 90).translate(cq.Vector(LR - D_RAHMEN, 0, 0)))]
falz = box(1.0, LR - 1.0, 1.0, BR - 1.0, -1, T_BODEN)          # Falz fuer den eingelassenen Boden
for n_, s_ in rah:
    s_ = s_.rotate(cq.Vector(LR/2, BR/2, 0), cq.Vector(LR/2, BR/2, 1), 180)   # Front zur Griffstockseite (Y = 0)
    s_ = s_.translate(cq.Vector(-1, -1, 0))
    # Aussenkanten R 0,5 wie das Verdeck: senkrechte Gehaeuseecken und untere Aussenkanten (Bodenseite),
    # nicht zum Balg hin und nicht die Kante, die mit dem Griffstock buendig ist (Y = -1)
    _x0, _x1, _y0, _y1 = -1.0, LR - 1.0, -1.0, BR - 1.0
    def _rund(e):
        p0, p1 = e.startPoint(), e.endPoint()
        ecke = lambda p: (abs(p.x - _x0) < 0.05 or abs(p.x - _x1) < 0.05) and (abs(p.y - _y0) < 0.05 or abs(p.y - _y1) < 0.05)
        if ecke(p0) and ecke(p1) and abs(p0.x - p1.x) < 0.05 and abs(p0.y - p1.y) < 0.05: return True
        if abs(p0.z) < 0.05 and abs(p1.z) < 0.05:
            return (abs(p0.x - p1.x) < 0.05 and abs(p0.x - _x0) < 0.05 or abs(p0.x - p1.x) < 0.05 and abs(p0.x - _x1) < 0.05
                    or abs(p0.y - p1.y) < 0.05 and abs(p0.y - _y1) < 0.05)
        return False
    _ed = [e for e in s_.Edges() if e.geomType() == "LINE" and _rund(e)]
    for _r in (R_GEH, 1.5, 1.0, 0.5):
        try:
            if _ed: s_ = s_.fillet(_r, _ed)
            print(n_, f"Aussenkanten R{_r}:", len(_ed)); break
        except Exception as ex_:
            print(n_, f"Abrundung R{_r} nicht moeglich:", ex_)
    s_ = s_.mirror("YZ", cq.Vector(L_GRUND / 2, 0, 0))         # seitenverkehrt wie der ganze Diskantteil
    s_ = strecke(s_, DL, X_STRECK, n_)
    teile.append((n_.replace("hinten", "X").replace("vorne", "hinten").replace("X", "vorne"), s_, "Holz"))
# Umlaufende Leiste innen zum Balg: 3 mm dick, 5 mm im Rahmen, 10 mm vorstehend, Ecken auf Gehrung,
# untere Innenkante abgeschraegt (2 mm), uebrige Kanten leicht gebrochen (0,3 mm)
T_LE, Z_LE0, Z_LE1 = 3.0, H_RAHMEN - 5.0, H_RAHMEN + 10.0
_xi0, _xi1, _yi0, _yi1 = RI, L - RI, RI, B - RI
_leisten = {"Rahmenleiste_vorne": [(_xi0, _yi0), (_xi1, _yi0), (_xi1 - T_LE, _yi0 + T_LE), (_xi0 + T_LE, _yi0 + T_LE)],
            "Rahmenleiste_hinten": [(_xi0, _yi1), (_xi0 + T_LE, _yi1 - T_LE), (_xi1 - T_LE, _yi1 - T_LE), (_xi1, _yi1)],
            "Rahmenleiste_links": [(_xi0, _yi0), (_xi0 + T_LE, _yi0 + T_LE), (_xi0 + T_LE, _yi1 - T_LE), (_xi0, _yi1)],
            "Rahmenleiste_rechts": [(_xi1, _yi0), (_xi1, _yi1), (_xi1 - T_LE, _yi1 - T_LE), (_xi1 - T_LE, _yi0 + T_LE)]}
for n_, pts_ in _leisten.items():
    le = cq.Workplane("XY").polyline(pts_).close().extrude(Z_LE1 - Z_LE0).translate((0, 0, Z_LE0)).val()
    try:
        cx, cy = (_xi0 + _xi1) / 2, (_yi0 + _yi1) / 2
        innen = [e for e in le.Edges() if abs(e.Center().z - Z_LE0) < 0.01 and
                 math.hypot(e.Center().x - cx, e.Center().y - cy) < max(math.hypot(q[0] - cx, q[1] - cy) for q in pts_) - 1.0
                 and (abs(e.startPoint().x - e.endPoint().x) < 0.01 or abs(e.startPoint().y - e.endPoint().y) < 0.01)]
        innen = [e for e in innen if not (abs(e.Center().x - _xi0) < 0.01 or abs(e.Center().x - _xi1) < 0.01 or abs(e.Center().y - _yi0) < 0.01 or abs(e.Center().y - _yi1) < 0.01)]
        le = le.chamfer(2.0, None, innen)
        oben = [e for e in le.Edges() if abs(e.Center().z - Z_LE1) < 0.01]
        le = le.chamfer(0.3, None, oben)
    except Exception as ex_:
        print(n_, "Fase nicht moeglich:", ex_)
    teile.append((n_, le, "Holz"))

# ---------------- Stimmstoecke ----------------
bl = [(x + BXO, y) for x, y, r in loecher]
if SCHIEBER and INSTR is not None and INSTR["choerig"] == 3:
    # Lage der Stimmstock-Zeichnungen weiter nach dem urspruenglichen Lochbild (rund, Paar +-6, Reihen +-6) suchen;
    # die eckigen Schieber-Oeffnungen weichen davon bis 1 mm ab und wuerden die Passung verfaelschen
    _L3 = {"unten": [(0, 8), (-6, -4), (6, -4)], "oben": [(0, -8), (-6, 4), (6, 4)]}
    bl = []
    for R_ in INSTR["reihen"].values():                   # in der Teilung der Zeichnungen (26,25) ab der ersten Klappe
        _ks = sorted(R_["klappen"], key=lambda k: k["x"])
        bl += [(_ks[0]["x"] + 26.25 * i_ + a_, k["y"] + b_) for i_, k in enumerate(_ks) for a_, b_ in _L3[k["lage"]]]
# Stimmstock-Parameter (Plattenlaengen je Tripel und Regeln nach Jakob) aus stimmstock_parameter.txt
# (Johann 18.11.2026: Plattenlaengen muessen per Variable festlegbar bleiben). Datei per STPARAM=... ueberschreibbar.
def lies_stparam(pfad):
    P = {}
    for z in open(pfad, encoding="utf-8"):
        z = z.split("#", 1)[0].strip()
        if not z or "=" not in z: continue
        k, v = [t.strip() for t in z.split("=", 1)]
        P[k] = v
    out = {"k": {r: [float(x) for x in P["k_" + r].split()] for r in ("1.reihe", "2.reihe", "3.reihe", "4.reihe")}}
    for n in ("steg_schmal", "steg_breit", "steg_breit_bis", "tiefe_durch", "tiefe_durch_ab", "tiefe_mittel", "tiefe_mittel_ab", "tiefe_kurz"):
        out[n] = float(P[n])
    out["abstufung"] = sorted((float(a.split(":")[0]), float(a.split(":")[1])) for a in P["abstufung"].split())
    out["teilung"] = 17.5
    out["mittelsteg"] = float(P.get("mittelsteg", "1"))
    return out
STPARAM = os.environ.get("STPARAM", os.path.join(os.path.dirname(os.path.abspath(__file__)), "stimmstock_parameter.txt"))
SP = lies_stparam(STPARAM)
if not ZWEI: SP["teilung"] = 2 * T3 / 3      # Kammerteilung je Seite (26,25 -> 17,5; 24 -> 16 = Platten 16 ohne Fuge)
JAKOB_K = SP["k"]
print("Stimmstock-Parameter:", STPARAM)
def jakob_regel(L):
    """Regeln nach Jakob, nur von der Plattenlaenge L abhaengig, fuer alle Reihen gleich:
    Kanzellenbreite (Teilung 17,5 bleibt), Kanzellentiefe von aussen, Absenkung der Oberflaeche."""
    steg = SP["steg_breit"] if L <= SP["steg_breit_bis"] + 1e-6 else SP["steg_schmal"]
    breite = SP["teilung"] - steg
    tiefe = SP["tiefe_durch"] if L >= SP["tiefe_durch_ab"] - 1e-6 else (SP["tiefe_mittel"] if L >= SP["tiefe_mittel_ab"] - 1e-6 else SP["tiefe_kurz"])
    ab = 0.0
    for grenze, wert in SP["abstufung"]:          # aufsteigend: kleinster passender Eintrag gewinnt
        if L <= grenze + 1e-6: ab = wert; break
    return breite, tiefe, ab
def fraes_aufgeklappt(reihe, ton, koerper, seiten_info, yc, A, zb, phi, dx, ordner):
    """Fraesversion wie bei Jakob: Vorder- und Rueckwand (je 10 mm) flach aufgeklappt, Scharnier an der Unterkante (Y = 0),
    Rueckseite Y < 0, Vorderseite Y > 0, Aussenflaeche oben (Z = 0), Taschen nach unten (Z < 0).
    X in Fraeskoordinaten der CamBam-Zeichnung (x = -(X - dx)). Dazu DXF mit Layern je Frästiefe; der Keil (Aufdoppelung zur Sohle) haengt an der tieferen Seite."""
    import ezdxf as _ez
    MS = SP["mittelsteg"]
    os.makedirs(ordner, exist_ok=True)
    lok = koerper.translate(cq.Vector(0, -yc, -zb)).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), A)   # zurueck ins Stocksystem
    bretter = []
    doc = _ez.new(); msp = doc.modelspace()
    for seite, aussen_y, innen, felder in seiten_info:
        haelfte = lok.intersect(box(-50, 450, 0 if aussen_y > 0 else -60, 60 if aussen_y > 0 else 0, -50, 200))
        b = haelfte.translate(cq.Vector(0, -aussen_y, 0)).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), innen * phi)
        if innen == 1: b = b.mirror("XZ")
        b = b.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90)          # jetzt (u, v, w): w = Tiefe von aussen
        # 17.12.2026 (Johann): der Keil (Aufdoppelung Richtung Sohle, auf der tieferen Seite durch das Schraegstellen) gehoert
        # an die Stockseite angefuegt und wird mit ihr gefraest, die Kanzellen laufen durch ihn durch -> unter v = 0 nicht abschneiden
        b = b.intersect(box(-50, 450, -30, 200, 0, 10.0))
        vmin_ = b.BoundingBox().ymin
        off_ = MS / 2 - vmin_                                                  # Unterkante (Sohlenseite) genau an den Mittelsteg
        # Aussenkontur aus der ungekappten 10-mm-Schicht (oben ueberlappen sich die Waende, Stock oben nur 19 breit)
        bu = lok.translate(cq.Vector(0, -aussen_y, 0)).rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), innen * phi)
        if innen == 1: bu = bu.mirror("XZ")
        bu = bu.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -90).intersect(box(-50, 450, -1, 200, 9.7, 9.9))
        bu = bu.mirror("XY").mirror("YZ").translate(cq.Vector(dx, 0, 0))
        if seite == "hinten": bu = bu.mirror("XZ")
        bu = bu.translate(cq.Vector(0, (-1 if seite == "hinten" else 1) * off_, 0))
        flach = b.mirror("XY").mirror("YZ").translate(cq.Vector(dx, 0, 0))   # Z = -w, x = -(u - dx)
        lay = "Rueckseite" if seite == "hinten" else "Vorderseite"
        if seite == "hinten": flach = flach.mirror("XZ")
        sy = -1 if seite == "hinten" else 1
        flach = flach.translate(cq.Vector(0, sy * off_, 0))                   # Mittelsteg: Material zwischen den Seiten
        bretter.append((lay, flach))
        bb = flach.BoundingBox()
        # Kontur: Unterseite (Z = -10) des Bretts
        def kontur_von(face, layer):
            seg = [((round(e.startPoint().x, 3), round(e.startPoint().y, 3)), (round(e.endPoint().x, 3), round(e.endPoint().y, 3)))
                   for e in face.outerWire().Edges()]
            pkt = [seg[0][0], seg[0][1]]; seg = seg[1:]
            while seg:
                i_ = min(range(len(seg)), key=lambda j: min(math.dist(seg[j][0], pkt[-1]), math.dist(seg[j][1], pkt[-1])))
                a_, b_ = seg.pop(i_)
                pkt.append(b_ if math.dist(a_, pkt[-1]) <= math.dist(b_, pkt[-1]) else a_)
            msp.add_lwpolyline(pkt[:-1], close=True, dxfattribs={"layer": layer})
        fu = sorted([f for f in bu.Faces() if f.normalAt().z > 0.9], key=lambda f: -f.Area())
        if fu: kontur_von(fu[0], f"Kontur_{lay}")
        fl = [f for f in flach.Faces() if abs(f.Center().z + 10.0) < 0.01 and f.normalAt().z < -0.9]
        if fl:
            kontur_von(sorted(fl, key=lambda f: -f.Area())[0], f"Innenseite_volle_10mm_{lay}")
        vmax = max(abs(bb.ymin), abs(bb.ymax)) + 1
        for Xm, h, kb, kt, ab, v0 in felder:
            xa, xb = -(Xm + kb/2 - dx), -(Xm - kb/2 - dx)
            y0_, y1_ = sy * MS / 2, sy * (off_ + v0 + h)
            msp.add_lwpolyline([(xa, y0_), (xb, y0_), (xb, y1_), (xa, y1_)], close=True,
                               dxfattribs={"layer": f"Kanzelle_Tiefe_{kt:g}"})
        bl = []
        for Xm, h, kb, kt, ab, v0 in sorted(felder):
            if ab <= 0: continue
            if bl and abs(bl[-1][2] - ab) < 1e-6 and abs(Xm - HF - bl[-1][1]) < 0.2: bl[-1][1] = Xm + HF
            else: bl.append([Xm - HF, Xm + HF, ab])
        for u0, u1, ab in bl:
            xa, xb = -(u1 - dx), -(u0 - dx)
            msp.add_lwpolyline([(xa, sy * MS / 2), (xb, sy * MS / 2), (xb, vmax*sy), (xa, vmax*sy)], close=True,
                               dxfattribs={"layer": f"Abstufung_Tiefe_{ab:g}"})
    for lay, fl_ in bretter:
        bb = fl_.BoundingBox()
        print(f"   Fraesen {reihe} {lay}: X {bb.xmin:.1f}..{bb.xmax:.1f} Y {bb.ymin:.1f}..{bb.ymax:.1f} Z {bb.zmin:.1f}..{bb.zmax:.1f} gueltig {fl_.isValid()}")
    # 17.12.2026 (Johann): Keil (Aufdoppelung) ist jetzt Teil der tieferen Stockseite (siehe oben), kein eigenes Teil mehr
    keil_ = lok.intersect(box(-50, 450, -60, 60, -30, 0))
    if keil_.Volume() <= 1.0: keil_ = None
    if MS > 0:
        xs_ = [fl_.BoundingBox() for _, fl_ in bretter]
        x0_, x1_ = min(b_.xmin for b_ in xs_), max(b_.xmax for b_ in xs_)
        steg_ = box(x0_, x1_, -MS / 2, MS / 2, -10.0, 0.0)
        bretter.append(("Mittelsteg", steg_))
        msp.add_lwpolyline([(x0_, -MS / 2), (x1_, -MS / 2), (x1_, MS / 2), (x0_, MS / 2)], close=True, dxfattribs={"layer": "Mittelsteg"})
    a_ = cq.Assembly(name=f"Stimmstock_{reihe}_{ton}_fraesen")
    for lay, fl_ in bretter:
        a_.add(cq.Workplane().add(fl_), name=f"{lay}_{reihe}", color=cq.Color(0.85, 0.65, 0.45))
    a_.export(os.path.join(ordner, f"Stimmstock_{reihe}_{ton}_fraesen.step"))
    doc.saveas(os.path.join(ordner, f"Stimmstock_{reihe}_{ton}_fraesen.dxf"))
    print(f"   Keil {reihe}: " + (f"Aufdoppelung {keil_.Volume():.0f} mm3, Hoehe aussen {keil_.BoundingBox().zlen:.2f}, an die Stockseite angefuegt" if keil_ is not None else "keiner (Neigung 0)"))

def kammern(m):
    """Plattenfelder nach Layer: Vorder* -> vorne, R*ck* -> hinten; Rechtecke ~15 breit, Hoehe = Plattenlaenge."""
    vorn, hint = {}, {}
    for p in m.query("LWPOLYLINE"):
        lay = p.dxf.layer.lower()
        ziel = vorn if lay.startswith("vorder") else hint if (lay.startswith("rück") or lay.startswith("rueck")) else None
        if ziel is None: continue
        pts = [(a, b) for a, b, *_ in p.get_points()]
        if len(pts) < 4: continue
        xs = [a for a, _ in pts]; ys = [b for _, b in pts]
        w, h = max(xs) - min(xs), max(ys) - min(ys)
        if not (13 < w < 17 and 15 < h < 60): continue
        xm = round((max(xs) + min(xs)) / 2, 1)
        ziel[xm] = max(ziel.get(xm, 0), h)
    return vorn, hint
def sohle(m):
    best = None
    for p in m.query("LWPOLYLINE"):
        if p.dxf.layer != "Sole": continue
        xs = [a for a, b, *_ in p.get_points()]; ys = [b for a, b, *_ in p.get_points()]
        r = (min(xs), max(xs), min(ys), max(ys))
        if (r[1]-r[0]) < 100 or (r[3]-r[2]) < 20: continue
        if best is None or (r[1]-r[0])*(r[3]-r[2]) > (best[1]-best[0])*(best[3]-best[2]): best = r
    return best or (-372.0, 0.0, 0.0, 35.0)     # Sohle nur als offene Linien gezeichnet -> Standard 372 x 35

def passung(sl, tr):
    n = 0
    for x, y in sl:
        X, Y = tr(x, y)
        if any(abs(X - a) < 0.6 and abs(Y - b) < 0.6 for a, b in bl): n += 1
    return n

# Neigung je Stimmstock laut Seitenansicht Diskant in der Mechanik-DXF (Schnitt Aussen): Waende parallel,
# Gesamtbreite 24 (Wand 10 + Spalt 4 + Wand 10), Grad positiv = Oberkante Richtung hinten (+Y).
# Reihenfolge von hinten (1. Reihe) nach vorne (4. Reihe, Griffstockseite).
NEIGUNG = {"1.reihe": math.degrees(math.atan(5/55)), "2.reihe": 0.0,
           "3.reihe": -math.degrees(math.atan(6/55)), "4.reihe": -math.degrees(math.atan(12/55))}
XW0, XW1 = RI, L - RI          # Rahmen-Innenwaende in X
B_LEISTE, T_TW, H_NASE = 10.0, 2.5, 20.0
B_RASTE_U, B_RASTE_O = 6.0, 4.0   # Rastleiste fuer die Nasen an der Wand der tiefen Seite: unten breiter als oben   # Schraubleiste an der hohen Seite, Trennwand, Nasenhoehe ueber Sohle
SEITE_TIEF, Z_ENDE_HOCH, STOCK_INFO = [], [], []
B_STOCK, B_OBEN = 24.0, 19.0     # Stimmstock unten 24, oben 19 breit (Angabe Johann)
dateien = sorted(glob.glob(f"var/{VAR}/*.reihe/*.dxf"))
assert dateien, "Variante nicht gefunden"
holz2 = []
if ZWEI:      # 2-choerig: Stimmstoecke ganz aus der Tastenliste (Kammern vorn/hinten gegenueber)
    dateien = [f"__instrument__/{r_}.reihe/{R_['ton']}.dxf" for r_, R_ in sorted(INSTR["reihen"].items())]
for f in dateien:
    reihe = f.split("/")[-2]; ton = f.split("/")[-1][:-4]
    if f.startswith("__instrument__"):
        R2_ = INSTR["reihen"][int(reihe.split(".")[0])]
        SX, sy, dx, dy, m = 1, 1, 0.0, 0.0, None
        tr = lambda x, y: (x, y)
        sl = [tuple(q) for q in R2_["loecher"]]; n = len(sl)
        vorn = {round(k_["x"], 2): k_["L"] for k_ in R2_["kammern"] if k_["seite"] == "v"}
        hint = {round(k_["x"], 2): k_["L"] for k_ in R2_["kammern"] if k_["seite"] == "h"}
        _ysl = [y_ for x_, y_ in sl]
        _ym = lambda R__: sum(y_ for x_, y_ in R__["loecher"]) / len(R__["loecher"])
        _ab = min([abs(_ym(R__) - _ym(R2_)) for R__ in INSTR["reihen"].values() if R__ is not R2_] + [35.0])
        _hs = min(17.5, _ab / 2 - 0.1)                       # Sohlen benachbarter Reihen beruehren sich nicht
        _sohle = (4.0, L - 4.0, (min(_ysl) + max(_ysl)) / 2 - _hs, (min(_ysl) + max(_ysl)) / 2 + _hs)
    else:
        _sohle = None
    if _sohle is None:
        m = ezdxf.readfile(f).modelspace()
        sl = [(x, y) for x, y, r in dedupe(kreise_der_inserts(m, "2Füllung-Öffnugen-ori"))]
        # beste Lage auf dem Boden suchen: Spiegelung in y, Verschiebung aus Lochdifferenzen
        best = None
        Y_BAND = {'1.reihe': (152.8, 187.8), '2.reihe': (117.8, 152.8), '3.reihe': (82.8, 117.8), '4.reihe': (47.2, 82.2)}
        SX = -1      # Stimmstock-Zeichnung ist fuer das Fraesen aufgeklappt: beim Einbau gewendet -> in X gespiegelt
        for sy in (1, -1):
            for a, b in bl:
                x0, y0 = sl[0]
                dx = a - SX*x0; dy = b - sy*y0
                if not (Y_BAND[reihe][0] - 3 <= sy*y0 + dy <= Y_BAND[reihe][1] + 3): continue
                tr = lambda x, y, dx=dx, dy=dy, sy=sy: (SX*x + dx, sy*y + dy)
                n = passung(sl, tr)
                if best is None or n > best[0]: best = (n, sy, dx, dy)
        n, sy, dx, dy = best
        tr = lambda x, y: (SX*x + dx, sy*y + dy)
    if _sohle is None: vorn, hint = kammern(m)
    if INSTR is not None and _sohle is None:
        # erzeugte Werte in die Koordinaten der Stimmstock-Zeichnung zuruecktransformieren (tr ist affin, SX = -1)
        R_ = INSTR["reihen"][int(reihe.split(".")[0])]
        sl = [((X_ - dx) / SX, (Y_ - dy) / sy) for X_, Y_ in R_["loecher"]]
        vorn = {round((k_["x"] - dx) / SX, 2): k_["L"] for k_ in R_["kammern"] if k_["seite"] == "v"}
        hint = {round((k_["x"] - dx) / SX, 2): k_["L"] for k_ in R_["kammern"] if k_["seite"] == "h"}
        n = len(sl)
        print(f"   Instrument {reihe}: {len(R_['klappen'])} Klappen, Kammern vorn {len(vorn)} hinten {len(hint)}")
    # Jakob-Hoehen zuweisen: beide Seiten nach X ordnen, von der tiefen (langen) Seite her je 3 Felder ein k
    _pos = [(tr(xm, 0)[0], "v", xm, h) for xm, h in vorn.items()] + [(tr(xm, 0)[0], "h", xm, h) for xm, h in hint.items()]
    _xmid = sum(p_[0] for p_ in _pos) / len(_pos)
    _tl = sum(p_[3] for p_ in _pos if p_[0] < _xmid) > sum(p_[3] for p_ in _pos if p_[0] >= _xmid)
    _pos.sort(key=lambda p_: p_[0], reverse=not _tl)
    _k = JAKOB_K[reihe] if INSTR is None else []
    if INSTR is None and len(_pos) != 3 * len(_k): print(f"   ACHTUNG {reihe}: {len(_pos)} Felder, Jakob-k fuer {3*len(_k)}")
    for i_, (X_, sd_, xm_, h_) in enumerate(_pos):
        if INSTR is not None: break                # Plattenlaengen kommen direkt aus der Tastenliste
        hn_ = float(_k[min(i_ // 3, len(_k) - 1)])
        (vorn if sd_ == "v" else hint)[xm_] = hn_
    print(f"   Jakob-Hoehen {reihe}:", " ".join("%g" % (vorn if sd_ == "v" else hint)[xm_] for X_, sd_, xm_, h_ in _pos))
    sx0, sx1, sy0, sy1 = sohle(m) if _sohle is None else _sohle
    xa, ya = tr(sx0, sy0); xb, yb = tr(sx1, sy1)
    X0, X1, Y0, Y1 = max(min(xa, xb), 4.0), min(max(xa, xb), L - 4.0), min(ya, yb), max(ya, yb)
    print(f"{reihe} {ton}: Loecher {n}/{len(sl)}  Sohle X {X0:.1f}-{X1:.1f} Y {Y0:.1f}-{Y1:.1f}  Kammern vorn {len(vorn)} hinten {len(hint)}")
    zs = Z_ST + T_LEI_ZWEI   # 18.12. (Johann): Variante zwei - Sohle liegt auf aufgeklebten FR4-Leisten (Schieberfuehrung)
    # Laengsaufteilung: tiefe Seite (lange Platten) -> Stock endet nach der letzten Trennwand, Nase 20 hoch bis zur Wand;
    # hohe Seite -> alle Stoecke gleich lang, davor eine Schraubleiste an der Wand.
    felder_x = [(tr(xm, 0)[0], h) for xm, h in list(vorn.items()) + list(hint.items())]
    # Kein zusaetzlicher Hoehenversatz (Johann 18.11.: der Versatz der Reihen ergibt sich aus der Neigung; der Seitenversatz aus den Bodenbohrungen)
    xmid = (X0 + X1) / 2
    lo = [h for x, h in felder_x if x < xmid]; hi = [h for x, h in felder_x if x >= xmid]
    tief_links = sum(lo) / max(len(lo), 1) > sum(hi) / max(len(hi), 1)
    if tief_links:
        X0, X1 = XW0 + B_RASTE_O, XW1 - B_LEISTE
        x_tw = min(x for x, h in felder_x) - 7.5 - T_TW          # Ende nach der letzten Trennwand
    else:
        X0, X1 = XW0 + B_LEISTE, XW1 - B_RASTE_O
        x_tw = max(x for x, h in felder_x) + 7.5 + T_TW
    if SCHIEBER:      # ohne Stimmstockbefestigung: beide Seiten enden gleich nach der letzten Kammer (keine Nase), Platz fuer die
        # Schieberbetaetigung: die Koppelstangen greifen an beiden Enden von oben in die Rastschlitze (28.11.)
        X1 = max(x for x, h in felder_x) + 7.5 + T_TW
        X0 = min(x for x, h in felder_x) - 7.5 - T_TW
    SEITE_TIEF.append(tief_links)
    _kx0, _kx1 = min(x for x, h in felder_x) - 7.5, max(x for x, h in felder_x) + 7.5
    if _kx0 < X0 + 1.0 or _kx1 > X1 - 1.0:
        _fehl = max(X0 + 1.0 - _kx0, _kx1 - (X1 - 1.0))
        raise SystemExit(f"ABBRUCH {reihe}: Kammern X {_kx0:.1f}-{_kx1:.1f} passen nicht zwischen {X0:.1f} und {X1:.1f} "
                         f"(Gehaeuse um mind. {_fehl:.1f} mm zu kurz - Gehaeuse strecken oder Klappen verschieben)")
    sole = box(XW0 + B_RASTE_U if tief_links else X0, X1 if tief_links else XW1 - B_RASTE_U, Y0, Y1, zs, zs + T_SOLE)
    if SCHIEBER: sole = box(X0, X1, Y0, Y1, zs, zs + T_SOLE)
    sole = schneide(sole, oeffnungen([tr(x, y) for x, y in sl], zs - 1, zs + T_SOLE + 1))
    if SCHIEBER and T_LEI_ZWEI > 0:   # 18.12. (Johann): keine Tasche in der Sohle - zwei FR4-Leisten seitlich (aufgeklebt) begrenzen die Schieber
        _ys = sorted({round(tr(x, y)[1], 2) for x, y in sl}); _yl, _yh = _ys[0], _ys[-1]
        _y0s, _y1s = _yl - 4.9 - 1.5 - 0.3, _yh + 4.9 + 1.5 + 0.3      # Schieber (Lochreihe +- 4,9 + Rand 1,5) + 0,3 Luft
        for _k, (_ya, _yb) in enumerate(((Y0, _y0s), (_y1s, Y1))):
            if _yb - _ya > 1.0: teile.append((f"Stimmstock_{reihe}_{ton}_Leiste_{_k+1}", box(X0, X1, _ya, _yb, Z_ST, zs), "Epoxy"))
            else: print(f"   ACHTUNG {reihe}: Leiste {_k+1} nur {_yb - _ya:.2f} breit")
    elif SCHIEBER:      # Tasche unten in der Sohle fuer die Registerschieber (T_SCH 0,6 + 0,1 Luft), ueber die ganze Laenge
        _ys = sorted({round(tr(x, y)[1], 2) for x, y in sl}); _yl, _yh = _ys[0], _ys[-1]
        sole = sole.cut(box(XW0 - 1, XW1 + 1, _yl - 8.0, _yh + 7.0, zs - 1, zs + 0.7))
    teile.append((f"Stimmstock_{reihe}_{ton}_Sohle", sole, "Holz"))
    # Vorderwand an der Sohlenkante, unter der die Loecher der vorderen Kammern liegen
    yv = [min(sl, key=lambda q: abs(q[0] - xm))[1] for xm in vorn] or [sy1]
    ym = sum(yv) / len(yv)
    kv = sy1 if abs(ym - sy1) < abs(ym - sy0) else sy0
    kh = sy0 if kv == sy1 else sy1
    A = NEIGUNG.get(reihe, 0.0) if _sohle is None else INSTR["reihen"][int(reihe.split(".")[0])]["neigung"]
    yc = sum(tr(x, y)[1] for x, y in sl) / len(sl)            # Stockmitte = Mitte der Lochreihen
    kv_y = tr(0, kv)[1]
    # Stimmstock = ein keilfoermiger Vollkoerper: unten 24, oben 19 breit, Hoehe H_WAND;
    # Vorder- und Rueckseite je leicht gegeneinander geneigt, Kammern 15 x h, 9,5 mm tief (CamBam), Stimmplatten liegen aussen auf.
    phi = math.degrees(math.atan((B_STOCK - B_OBEN) / 2 / H_WAND))
    def gesamt(s_):
        return s_.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -A).translate(cq.Vector(0, yc, zs + T_SOLE))
    _t = math.tan(math.radians(phi)); _u = 20.0                # nach unten verlaengert, spaeter waagrecht auf der Sohle abgeschnitten
    koerper = (cq.Workplane("YZ").polyline([(-B_STOCK/2 - _u*_t, -_u), (B_STOCK/2 + _u*_t, -_u), (B_OBEN/2, H_WAND), (-B_OBEN/2, H_WAND)])
               .close().extrude(X1 - X0).translate((X0, 0, 0)).val())
    cuts_all, platten_all, stufen, seiten_info = [], [], [], []
    for seite, felder in (("vorn", vorn), ("hinten", hint)):
        vorne_hoch = kv_y > yc
        auf_plus = vorne_hoch if seite == "vorn" else not vorne_hoch
        aussen_y = B_STOCK/2 if auf_plus else -B_STOCK/2
        innen = -1 if auf_plus else 1
        def stelle(s_, aussen_y=aussen_y, innen=innen):
            s_ = s_.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 90)            # v -> Z, w -> -Y
            if innen == 1: s_ = s_.mirror("XZ")                                 # w -> +Y
            s_ = s_.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), -innen * phi)  # Seitenflaeche geneigt
            return s_.translate(cq.Vector(0, aussen_y, 0))
        seiten_info.append((seite, aussen_y, innen, []))
        for xm, h in felder.items():
            Xm = tr(xm, 0)[0]
            kb, kt, ab = jakob_regel(h)          # 19.11.: auch 2-choerig (Marie) Breite/Tiefe/Abstufung nach Jakob aus der Plattenlaenge
            v0 = 1.0                                                                          # Kanzellenoberkante bei 1 + h ueber der Sohle
            seiten_info[-1][3].append((Xm, h, kb, kt, ab, v0))
            cuts_all.append(stelle(box(Xm - kb/2, Xm + kb/2, -25, v0 + h, -1, kt)))           # Kammer kb x h, Tiefe kt von aussen, unten zur Sohle offen
            if ab > 0: stufen.append((Xm, ab, stelle))                                         # Oberflaeche abgestuft: Feld um ab tiefer
            pl = box(Xm - 8.0, Xm + 8.0, -25.0, 2.0 + h, -T_PLATTE + ab, ab)                   # Stimmplatte liegt aussen (auf der abgesenkten Flaeche) auf
            for s2 in (-2.2, 2.2):
                pl = pl.cut(box(Xm + s2 - 1.0, Xm + s2 + 1.0, 4.0, h - 3.0, -5, 5))   # Stimmschlitze durch
            platten_all.append((seite, stelle(pl)))
    koerper = schneide(koerper, cuts_all)
    # Abstufungen einzeln nacheinander schneiden (ueberlappende Werkzeuge in einem Compound fuehren zu kaputten Booleschen Ergebnissen);
    # benachbarte Felder gleicher Tiefe auf einer Seite zu einem Block zusammengefasst
    _bl = []
    for Xm, ab, st_ in sorted(stufen, key=lambda q: (id(q[2]), q[0])):
        if _bl and _bl[-1][3] is st_ and abs(_bl[-1][2] - ab) < 1e-6 and abs(Xm - HF - _bl[-1][1]) < 0.2:
            _bl[-1][1] = Xm + HF
        else:
            _bl.append([Xm - HF, Xm + HF, ab, st_])
    for x0_, x1_, ab, st_ in _bl:
        koerper = koerper.cut(st_(box(x0_, x1_, -25, 100, -1, ab)))
    koerper = gesamt(koerper)
    print(f"   Abstufungen: {len(_bl)} Bloecke, gueltig: {koerper.isValid()}")
    unten = box(-50, 450, yc - 60, yc + 60, -50, zs + T_SOLE)     # alles unter der Sohlenoberkante weg: Stock, Kammern, Platten buendig
    koerper = koerper.cut(unten)
    # Oberkante: parallel zum Boden, gleichmaessig verlaufend = obere Huelle ueber alle Plattenoberkanten (+2 mm)
    zb = zs + T_SOLE
    kw = math.cos(math.radians(max(0.0, abs(A) - phi)))
    pts = sorted(set((round(x + d, 2), zb + (h + 3.0) * kw) for x, h in felder_x for d in (-7.5, 7.5)))
    huelle = []
    for q in pts:                                                  # obere konvexe Huelle (monotone chain)
        while len(huelle) >= 2 and ((huelle[-1][0]-huelle[-2][0])*(q[1]-huelle[-2][1]) - (huelle[-1][1]-huelle[-2][1])*(q[0]-huelle[-2][0])) >= 0:
            huelle.pop()
        huelle.append(q)
    prof = [(X0 - 1, huelle[0][1])] + huelle + [(X1 + 1, huelle[-1][1])]
    prof = [q for i, q in enumerate(prof) if i == 0 or abs(q[0] - prof[i-1][0]) > 1e-6]
    # am hohen Ende auf Schieberlaenge (40 mm) eben, damit der Riegel plan aufliegt
    def z_at(x):
        for (xa, za), (xb, zb2) in zip(prof, prof[1:]):
            if xa <= x <= xb: return za + (zb2 - za) * (x - xa) / (xb - xa)
        return prof[-1][1] if x > prof[-1][0] else prof[0][1]
    if tief_links:
        xf = X1 - 40.0; zf = max(z_at(xf), z_at(X1))
        if SCHIEBER: zf = max(zf, Z_LE0 - 2.0 - 0.1)          # 29.11.: Riegel (2 mm) greift unter die Balgleiste
        prof = [q for q in prof if q[0] < xf] + [(xf, zf), (X1 + 1, zf)]
    else:
        xf = X0 + 40.0; zf = max(z_at(xf), z_at(X0))
        if SCHIEBER: zf = max(zf, Z_LE0 - 2.0 - 0.1)
        prof = [(X0 - 1, zf), (xf, zf)] + [q for q in prof if q[0] > xf]
    ztop = 200.0
    deckel = (cq.Workplane("XZ").polyline(prof + [(X1 + 1, ztop), (X0 - 1, ztop)]).close()
              .extrude(-80).translate((0, yc - 40, 0)).val())
    koerper = koerper.cut(deckel)
    # Nase an der tiefen Seite: ab der letzten Trennwand bis zur Wand nur 20 mm hoch
    nx0, nx1 = (X0 - 1, x_tw) if tief_links else (x_tw, X1 + 1)
    koerper = koerper.cut(box(nx0, nx1, yc - 40, yc + 40, zb + H_NASE - T_SOLE, ztop))
    # Nasenstirn passend zur schraegen Rastleiste (unten 6, oben 4 breit) abschraegen
    xr_u, xr_o = (XW0 + B_RASTE_U, XW0 + B_RASTE_O) if tief_links else (XW1 - B_RASTE_U, XW1 - B_RASTE_O)
    zr0, zr1 = Z_ST, Z_ST + T_LEI_ZWEI + T_SOLE + H_NASE
    keil = cq.Workplane("XZ").polyline([(xr_u, zr0 - 1), (xr_o - (xr_u - xr_o) * 0.05, zr1 + 1),
                                        ((XW0 - 5) if tief_links else (XW1 + 5), zr1 + 1),
                                        ((XW0 - 5) if tief_links else (XW1 + 5), zr0 - 1)]).close().extrude(-80).translate((0, yc - 40, 0)).val()
    koerper = koerper.cut(keil)
    if os.environ.get("FRAES"):
        fraes_aufgeklappt(reihe, ton, koerper, seiten_info, yc, A, zs + T_SOLE, phi, dx, os.environ["FRAES"])
    zz = [q[1] for q in prof]
    Z_ENDE_HOCH.append(prof[-1][1] if tief_links else prof[0][1])
    STOCK_INFO.append((reihe, yc, A, zb, Z_ENDE_HOCH[-1], X1 if tief_links else X0, tief_links))
    print(f"   Oberkante Z {min(zz):.1f} .. {max(zz):.1f}")
    teile.append((f"Stimmstock_{reihe}_{ton}", koerper, "Holz"))
    for i, (seite, pl) in enumerate(platten_all):
        teile.append((f"Stimmplatte_{reihe}_{ton}_{seite}_{i+1}", gesamt(pl).cut(unten), "Alu"))
    print(f"   Neigung {A:+.1f} Grad, Mitte Y {yc:.1f}, Seiten je {phi:.1f} Grad gegeneinander")

# Rastleiste fuer die Nasen an der Wand der tiefen Seite (Trapez: unten 6, oben 4 breit, Hoehe = Sohle + Nase)
if SCHIEBER: print("Registerschieber: Stimmstockbefestigung (Rastleiste, Schraubleiste, Verriegelung) vorerst weggelassen")
_x0 = XW0 if all(SEITE_TIEF) else XW1
_d = 1 if all(SEITE_TIEF) else -1
_h = T_SOLE + H_NASE
raste = (cq.Workplane("XZ").polyline([(_x0, Z_ST), (_x0 + _d * B_RASTE_U, Z_ST), (_x0 + _d * B_RASTE_O, Z_ST + _h), (_x0, Z_ST + _h)])
         .close().extrude(-(B - 2 * RI)).translate((0, RI, 0)).val())
if not SCHIEBER: teile.append(("Rastleiste_Nasen", raste, "Holz"))
# Schraubleiste an der Wand der hohen Seite, etwas niedriger als die Stimmstock-Enden
zl = min(Z_ENDE_HOCH) - 5.0
xl0, xl1 = (XW1 - B_LEISTE, XW1) if all(SEITE_TIEF) else (XW0, XW0 + B_LEISTE)
if not SCHIEBER: teile.append(("Schraubleiste_Stimmstoecke", box(xl0, xl1, RI, B - RI, Z_ST, zl), "Holz"))
print(f"Schraubleiste X {xl0:.1f}-{xl1:.1f}, Oberkante Z {zl:.1f} (Stockenden min {min(Z_ENDE_HOCH):.1f}); tiefe Seite links: {SEITE_TIEF}")

# Verriegelungsschieber nach Rigel.dxf (0-Eduard/Diskant/Stimmstoecke/Halter, 2 mm Blech, 45 x 9):
# offener Schlitz an einem Ende (rastet unter der langen Schraube in der Schraubleiste), zwei Langloecher 10 x 3
# fuer die beiden Schrauben im Stock; hinteres Ende an der Einschnuerung (u = -7,5) 90 Grad nach oben gebogen.
T_SB, U_BIEG, U_SCHLITZ = 2.0, -7.5, -38.5
rg = ezdxf.readfile("rigel_j.dxf").modelspace()
def rg_kontur(e):
    pts = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.05)]
    out = []
    for q in pts:
        if not out or math.hypot(q[0] - out[-1][0], q[1] - out[-1][1]) > 1e-4: out.append(q)
    if math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < 1e-4: out.pop()
    return out
rg_pl = sorted(rg.query("LWPOLYLINE"), key=lambda e: -bbox.extents([e]).size.x)
rg_aussen, rg_loecher = rg_kontur(rg_pl[0]), [rg_kontur(e) for e in rg_pl[1:]]
blech = cq.Workplane("XY").polyline(rg_aussen).close().extrude(T_SB).val()
blech = schneide(blech, [cq.Workplane("XY").polyline(l).close().extrude(T_SB + 2).translate((0, 0, -1)).val() for l in rg_loecher])
flach = blech.cut(box(U_BIEG, 5, -10, 10, -1, 5))
schenkel = blech.cut(box(-50, U_BIEG, -10, 10, -1, 5)).rotate(cq.Vector(U_BIEG, 0, 0), cq.Vector(U_BIEG, 1, 0), -90)
def zyl_z(x, y, z0, z1, d):
    return cq.Workplane("XY").center(x, y).circle(d / 2).extrude(z1 - z0).translate((0, 0, z0)).val()
def schraube(x, y, z_auf, laenge, d_k, d_s=3.0, h_k=1.8):
    """Linsenkopf mit Kreuzschlitz, steht senkrecht auf z_auf (lokal), Schaft nach unten."""
    k = cq.Workplane("XY").center(x, y).circle(d_k / 2).extrude(h_k).translate((0, 0, z_auf)).edges(">Z").fillet(h_k * 0.6).val()
    for dx, dy in ((d_k, 0.7), (0.7, d_k)):
        k = k.cut(box(x - dx / 2, x + dx / 2, y - dy / 2, y + dy / 2, z_auf + h_k - 1.0, z_auf + h_k + 1))
    return k.fuse(zyl_z(x, y, z_auf - laenge, z_auf, d_s))
for reihe, yc_, A_, zb_, zt, xe, tl in ([] if SCHIEBER else STOCK_INFO):
    d = 1 if tl else -1                                   # Richtung zur Wand der hohen Seite
    yt = yc_ + (zt - zb_) * math.tan(math.radians(A_))    # Mitte der Stockoberkante
    xs_ = XW1 - 7.5 if tl else XW0 + 7.5                  # lange Rastschraube in der Schraubleiste
    welt = lambda u: xs_ - d * (u - U_SCHLITZ)            # Rigel-Koordinate u -> Modell-X
    def platz(s_):
        s_ = s_.mirror("YZ") if d == 1 else s_
        return s_.translate(cq.Vector(welt(0), yt, zt))
    # Neigung wie der Stimmstock: Schenkel und Schrauben um die X-Achse durch die Auflage geneigt
    neig = lambda s_: s_.rotate(cq.Vector(0, yt, zt), cq.Vector(1, yt, zt), -A_)
    teile.append((f"Schieber_{reihe}", platz(flach).fuse(neig(platz(schenkel))), "Stahl"))
    for i, u in enumerate((-30.0 + 3.5, -15.0 + 3.5)):    # verriegelt: Schrauben am hinteren Ende der Langloecher
        teile.append((f"Schraube_Schieber_{reihe}_{i+1}", neig(schraube(welt(u), yt, zt + T_SB, 12.0, 5.5)), "Schraube"))
    teile.append((f"Rastschraube_{reihe}", neig(schraube(xs_, yt, zt + T_SB + 0.2, zt + T_SB + 0.2 - zl + 12, 6.0)), "Schraube"))
print("Schieber:", 0 if SCHIEBER else len(STOCK_INFO))
if SCHIEBER and INSTR is not None and INSTR["choerig"] == 3:
    import registerschieber as _rs
    # 17.12.2026 (Johann): Variante zwei - zwei einfache Schieber je Stock (R oben, M unten, L immer offen),
    # einseitige Mechanik am grossen X (registermechanik_zwei.py, ueber registermechanik.teile)
    for _n, _s in (_rs.teile_zwei if INSTR.get("register_art") == "zwei" else _rs.teile)(INSTR, Z_ST, XW0, XW1, box):
        teile.append((_n, _s, "Epoxy"))
    # Betaetigung mit einem Daumenhebel: Welle durch die Rueckwand (Rahmen_hinten), Kegelrad 1:5, Walze mit zwei
    # Kurvennuten, Schubstangen und Koppelstangen (registermechanik.py)
    import registermechanik as _rm
    _mt, _ms = _rm.teile(INSTR, L, RI, B, box)
    for _n, _s in _ms:
        teile = [(n_, s_.cut(_s) if n_ == _n else s_, f_) for n_, s_, f_ in teile]
        print(f"   Registerhebel: Bohrung in {_n}")
    teile += [(n_, s_, f_) for n_, s_, f_ in _mt]
    REGMECH = _rm
    # 29.11. (Johann): Stimmstoecke ueber der Mechanik (Sicherheitsabstand) bis an die Balgleiste verlaengern;
    # niedrige Seite: Verriegelungsschieber wie ueblich, greift statt unter die Rastschraube unter die Balgleiste
    # (bzw. in eine Ausnehmung der Leiste); tiefe Seite: Nase greift unter die eingeklebte Balgleiste
    LUFT_MECH, H_NASE_L = 1.5, 4.0
    _env = []
    for _n, _s, _f in teile:
        if not _n.startswith("Register") or _n.startswith("Registerschieber"): continue
        for _t in (_rm.TH_MIN, _rm.TH0, _rm.TH_MAX):
            _l = _rm._lage(_n, _s, _t) if _rm._lage(_n, _s, _rm.TH0) is not None else _s
            _env.append((_l, _l.BoundingBox()))
            if _rm._lage(_n, _s, _rm.TH0) is None: break
    def _z_mech(x0_, x1_, y0_, y1_):
        z_ = Z_ST + T_LEI_ZWEI + T_SOLE
        for s_, b_ in _env:
            if b_.xmax > x0_ and b_.xmin < x1_ and b_.ymax > y0_ and b_.ymin < y1_ and b_.zmax > z_:
                try:
                    c_ = s_.intersect(box(x0_, x1_, y0_, y1_, -10, 200))
                    if c_.Volume() > 1e-4: z_ = max(z_, c_.BoundingBox().zmax)
                except Exception:
                    z_ = max(z_, b_.zmax)
        return z_
    _leiste = {n_: i_ for i_, (n_, s_, f_) in enumerate(teile) if n_ in ("Rahmenleiste_links", "Rahmenleiste_rechts")}
    _ext_info = []
    for reihe, yc_, A_, zb_, zt, xe, tl in STOCK_INFO:
        i_st = [i_ for i_, (n_, s_, f_) in enumerate(teile) if n_.startswith(f"Stimmstock_{reihe}_") and not n_.endswith("_Sohle")][0]
        n_st, s_st, f_st = teile[i_st]
        bb_ = s_st.BoundingBox()
        for x_end, d_ in ((bb_.xmin, -1), (bb_.xmax, 1)):
            nied = (d_ == 1) == tl                              # niedrige Seite (Riegel): rechts, wenn die tiefe Seite links ist
            x_w = XW1 if d_ == 1 else XW0                        # Rahmen-Innenwand
            x_le = x_w - d_ * (T_LE + 0.3)                       # vor der Balgleiste
            lo_, hi_ = sorted((x_end, x_le))
            z0_ = _z_mech(lo_ - 1, hi_ + 1, bb_.ymin, bb_.ymax) + LUFT_MECH
            fl_ = [f for f in s_st.Faces() if abs(f.normalAt().x) > 0.99 and abs(f.Center().x - x_end) < 0.05]
            ext_ = None
            for f in fl_:
                c_ = f.intersect(box(x_end - 1, x_end + 1, bb_.ymin - 1, bb_.ymax + 1, z0_, 300))
                for g in c_.Faces():
                    e_ = cq.Solid.extrudeLinear(g, cq.Vector(x_le - x_end, 0, 0))
                    ext_ = e_ if ext_ is None else ext_.fuse(e_)
                    if not nied:                                 # Nase unter die Balgleiste
                        gn = g.translate(cq.Vector(x_le - x_end, 0, 0)).intersect(box(x_le - 1, x_le + 1, bb_.ymin - 1, bb_.ymax + 1, Z_LE0 - H_NASE_L, Z_LE0 - 0.2))
                        for h in gn.Faces():
                            ext_ = ext_.fuse(cq.Solid.extrudeLinear(h, cq.Vector(d_ * (T_LE + 0.3 - 0.5), 0, 0)))
            if ext_ is not None:
                s_st = s_st.fuse(ext_)
                _ext_info.append((reihe, "niedrig" if nied else "tief", round(z0_, 1)))
        teile[i_st] = (n_st, s_st, f_st)
        # Verriegelungsschieber an der niedrigen Seite: Zunge (Schlitzende) 2,2 mm unter der Balgleiste
        d = 1 if tl else -1
        x_w = XW1 if tl else XW0
        yt = yc_ + (zt - zb_) * math.tan(math.radians(A_))
        u_min = min(q[0] for q in rg_aussen)
        welt = lambda u, d=d, x_w=x_w: (x_w - d * 0.8) - d * (u - u_min)
        def platz(s_, d=d, x_w=x_w, yt=yt, zt=zt):
            s_ = s_.mirror("YZ") if d == 1 else s_
            return s_.translate(cq.Vector((x_w - d * 0.8) - d * (0 - u_min), yt, zt))
        neig = lambda s_, yt=yt, zt=zt, A_=A_: s_.rotate(cq.Vector(0, yt, zt), cq.Vector(1, yt, zt), -A_)
        teile.append((f"Schieber_{reihe}", platz(flach).fuse(platz(schenkel)), "Stahl"))      # Stockoberkante ist waagrecht, nichts kippen
        for i, u in enumerate((-30.0 + 3.2, -15.0 + 3.2)):      # 0,3 mm vor dem Langlochende
            sr_ = schraube(welt(u), yt, zt + T_SB, 12.0, 5.5)
            teile.append((f"Schraube_Schieber_{reihe}_{i+1}", sr_, "Schraube"))
            n_st2, s_st2, f_st2 = teile[i_st]; teile[i_st] = (n_st2, s_st2.cut(sr_), f_st2)       # vorgebohrt
        if zt + T_SB > Z_LE0 - 0.1:                              # Riegel liegt hoeher als die Leistenunterkante: Ausnehmung in der Leiste
            n_le = "Rahmenleiste_rechts" if d == 1 else "Rahmenleiste_links"
            if n_le in _leiste:
                j_ = _leiste[n_le]; nl_, sl_, fl2_ = teile[j_]
                xa_, xb_ = sorted((x_w - d * (T_LE + 0.5), x_w - d * 0.5))
                teile[j_] = (nl_, sl_.cut(box(xa_, xb_, yt - 6.0, yt + 6.0, zt - 0.2, zt + T_SB + 0.4)), fl2_)
    print("Stimmstock-Verlaengerung (Reihe, Seite, Unterkante Z):", _ext_info)

# ---------------- Verdeck (aussen, Z < 0) ----------------
vm = ezdxf.readfile("verdeck.dxf").modelspace()
VX, VY = 369.55, 28.0          # Deckel x -359.1..0 -> X 10.45..369.55 ; y 0..168 -> Y 28..196 (hinten ca. 1 cm zurueck, Lage bestimmt spaeter die Mechanik)
def kontur(e):
    if e.dxftype() == "CIRCLE":
        c = e.dxf.center; r = e.dxf.radius
        return [(c.x + r*math.cos(2*math.pi*k/48), c.y + r*math.sin(2*math.pi*k/48)) for k in range(48)]
    return [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.05)][:-1]
ornamente = [kontur(e) for e in vm.query('LWPOLYLINE CIRCLE') if e.dxf.layer == "LAYER2"]
ornamente = [o for o in ornamente if len(o) >= 3]
# Verdeckmuster (Johann 18.11.: vorerst unwichtig, verschiedene in Verwendung): im Instrument-Modus nur mit
# "verdeck_muster = verdeck.dxf" in der Tastenliste, sonst glattes Verdeck; Marie bekommt spaeter ein eigenes Muster
VD_MUSTER = (INSTR.get("verdeck_muster", "keines") if INSTR else "verdeck.dxf")
VD_EXT = None
if VD_MUSTER != "verdeck.dxf":
    ornamente = []
    if VD_MUSTER == "keines":
        print("Verdeck: ohne Muster")
    else:                                   # eigenes Muster (z. B. Marie: muster/geschwungen.dxf), auf dem Deckel zentriert
        import verdeck_muster as _vmu
        _pf = next((q for q in (VD_MUSTER, os.path.join("muster", VD_MUSTER), os.path.join("muster", VD_MUSTER + ".dxf")) if os.path.exists(q)), None)
        if _pf is None:
            print(f"Verdeck: Muster {VD_MUSTER} nicht gefunden - ohne Muster")
        else:
            VD_EXT, _inf = _vmu.lade(_pf)
            print(f"Verdeck: Muster {_pf}:", {k: len(v) for k, v in VD_EXT.items()})
def prisma(pts2d, z0, z1):
    return cq.Workplane("XY").polyline(pts2d).close().extrude(z1 - z0).translate((0, 0, z0)).val()
# Deckplatte
# Instrument-Modus: Verdeck um DL laenger, Durchbrueche rechts der Streckstelle um DL verschoben
def _vx(o): return VX + (DL if sum(a for a, _ in o) / len(o) + VX > X_STRECK else 0.0)
def _bleibt(o):                 # beim Kuerzen fallen Durchbrueche im herausgenommenen Streifen weg
    if DL >= 0: return True
    x0_, x1_ = min(a for a, _ in o) + VX, max(a for a, _ in o) + VX
    return x1_ < X_STRECK - 1.0 or x0_ > X_STRECK - DL + 1.0
# 18.12.2026 (Johann): Variante zwei - Verdeck je Ende um VD_E laenger (Klappen an den Stuetzen), Gehaeuse bleibt
VD_E = float((INSTR or {}).get("verdeck_verl", 0.0))
if VD_E > 0: print(f"   Verdeck je Ende {VD_E:.2f} mm laenger, Stuetzen mit nach aussen")
dk = box((10.45 - VD_E), 369.55 + DL + VD_E, VY, VY + 168.0, -H_VD, -H_VD + T_VD)
werk = [prisma([(x + _vx(o), y + VY) for x, y in o], -H_VD - 1, -H_VD + T_VD + 1)
        for o in ornamente if _bleibt(o) and -359.1 < min(a for a, _ in o) and max(a for a, _ in o) < 0 and min(b for _, b in o) > 0]
teile.append(("Verdeck_Deckplatte", schneide(dk, werk), "Verdeck"))
nd = len(werk)
# Seitenwaende (Abwicklung: Abstand d von der Deckelkante -> Z = -H_VD + d)
def wand_x(xk, richt, X):     # xk Kante in der Zeichnung, richt +1 rechts/-1 links
    sel = [o for o in ornamente if (min(a for a, _ in o) > xk if richt > 0 else max(a for a, _ in o) < xk)
           and abs(min(a for a, _ in o) - xk) < 40]
    s = box(X, X + T_VD, VY + T_VD, VY + 168.0, -H_VD + T_VD, 0)   # bis zur Deckelkante (Stirnseite ausgefuellt)
    ws = []
    for o in sel:
        pts = [(VY + y, -H_VD + abs(x - xk)) for x, y in o]      # (Y, Z)
        ws.append(cq.Workplane("YZ").polyline(pts).close().extrude(T_VD + 2).translate((X - 1, 0, 0)).val())
    return schneide(s, ws), len(ws)
sl_, nl = wand_x(-360.2, -1, (10.45 - VD_E))
sr_, nr = wand_x(1.1, 1, 369.55 + DL + VD_E - T_VD)
teile += [("Verdeck_Seite_links", sl_, "Verdeck"), ("Verdeck_Seite_rechts", sr_, "Verdeck")]
fs = box((10.45 - VD_E), 369.55 + DL + VD_E, VY, VY + T_VD, -H_VD + T_VD, 0)
sel = [o for o in ornamente if max(b for _, b in o) < -1.1]
ws = [cq.Workplane("XZ").polyline([(x + _vx(o), -H_VD + (-1.1 - y)) for x, y in o]).close().extrude(-(T_VD + 2)).translate((0, VY - 1, 0)).val()
      for o in sel if _bleibt(o)]
teile.append(("Verdeck_Front", schneide(fs, ws), "Verdeck"))
if VD_EXT:
    def _mit_inseln(g, mach):                 # Durchbruch mit stehen bleibenden Inseln
        w_ = mach(list(g.exterior.coords)[:-1])
        for h_ in g.interiors: w_ = w_.cut(mach(list(h_.coords)[:-1]))
        return w_
    _dx = VX + DL / 2                         # Muster auf dem (gestreckten) Deckel zentriert
    _wz = {"Verdeck_Deckplatte": [_mit_inseln(g, lambda q: prisma([(x + _dx, y + VY) for x, y in q], -H_VD - 1, -H_VD + T_VD + 1)) for g in VD_EXT["deckel"]],
           "Verdeck_Front": [_mit_inseln(g, lambda q: cq.Workplane("XZ").polyline([(x + _dx, -H_VD + (-1.1 - y)) for x, y in q]).close()
                                          .extrude(-(T_VD + 2)).translate((0, VY - 1, 0)).val()) for g in VD_EXT["front"]],
           "Verdeck_Seite_links": [_mit_inseln(g, lambda q: cq.Workplane("YZ").polyline([(VY + y, -H_VD + abs(x + 360.2)) for x, y in q]).close()
                                                .extrude(T_VD + 2).translate(((10.45 - VD_E) - 1, 0, 0)).val()) for g in VD_EXT["links"]],
           "Verdeck_Seite_rechts": [_mit_inseln(g, lambda q: cq.Workplane("YZ").polyline([(VY + y, -H_VD + abs(x - 1.1)) for x, y in q]).close()
                                                 .extrude(T_VD + 2).translate((369.55 + DL + VD_E - T_VD - 1, 0, 0)).val()) for g in VD_EXT["rechts"]]}
    teile = [(n_, schneide(s_, _wz[n_]) if n_ in _wz and _wz[n_] else s_, f_) for n_, s_, f_ in teile]
    nd, nl, nr, ws = len(_wz["Verdeck_Deckplatte"]), len(_wz["Verdeck_Seite_links"]), len(_wz["Verdeck_Seite_rechts"]), _wz["Verdeck_Front"]
# Verdeck 180 Grad drehen (vorne/hinten vertauscht), gleicher Platz Y 28..196
_m = ((10.45 - VD_E) + 369.55 + DL + VD_E) / 2, VY + 84.0
teile = [(n_, s_.rotate(cq.Vector(_m[0], _m[1], 0), cq.Vector(_m[0], _m[1], 1), 180) if f_ == "Verdeck" else s_, f_) for n_, s_, f_ in teile]
# ganzer Diskantteil seitenverkehrt (links <-> rechts): Verdeck in X gespiegelt
teile = [(n_, s_.mirror("YZ", cq.Vector(L / 2, 0, 0)).translate(cq.Vector(0, VD_DY, 0)) if f_ == "Verdeck" else s_, f_) for n_, s_, f_ in teile]
print("Verdeck: Durchbrueche Deckel", nd, "Seiten", nl, nr, "Front", len(ws))

# ---------------- Griffstock + Diskantmechanik (hebel.py, nach griffstock-alternativ1-schnitt.dxf) ----------------
if ZWEI and os.environ.get("MECHANIK", "1") == "1":
    print("Mechanik: 2-choerig mit dem Markus-Griffstock/Hebelaufbau (Johann 18.11.: Variante 2), Knoepfe aus der Tastenliste")
if os.environ.get("MECHANIK", "1") == "1":
    exec(open("hebel.py").read())
    # 21.11. (Johann): Kugellager - Verdeck hinten (Griffstockseite) hoeher setzen, bis kein Hebel anstoesst: das ganze
    # Verdeck wird um die untere Kante der Stirnwand gekippt, die Seitenteile werden unten um den Keil verlaengert
    VD_HOCH = 0.0
    if globals().get("KUGEL_HEBEL_UY"):
        from shapely.geometry import Point as _VPt
        from shapely.ops import unary_union as _vuu
        _vd_d = {n_: s_ for n_, s_, f_ in teile if f_ == "Verdeck"}
        _bbD, _bbF = _vd_d["Verdeck_Deckplatte"].BoundingBox(), _vd_d["Verdeck_Front"].BoundingBox()
        _YF = _bbF.ymax if abs(_bbF.ymax - _bbD.ymax) < abs(_bbF.ymin - _bbD.ymin) else _bbF.ymin   # Stirnwand (Drehkante)
        _YB = _bbD.ymin if _YF > (_bbD.ymin + _bbD.ymax) / 2 else _bbD.ymax                           # Griffstockseite
        _HG1, _HG0 = HUELLE_G.buffer(1.0), HUELLE_G
        _U_IN = H_VD - T_VD                                   # Unterseite Deckplatte (u)
        for pg_ in KUGEL_HEBEL_UY:
            for u_, Y_ in list(pg_.exterior.coords):
                w_ = (_YF - Y_) / (_YF - _YB)
                if w_ <= 0.05 or w_ >= 1.0: continue           # nur ueber der Deckplatte (Griffstockseite bis Stirnwand)
                if u_ > H_VD + 12.0: continue                 # Hebelkoepfe unter den Knoepfen liegen ueber dem Verdeck
                _p = _VPt(u_, Y_)
                if not _HG1.contains(_p): VD_HOCH = max(VD_HOCH, (u_ + 0.5 - _U_IN) / w_)       # unter der Deckplatte
                elif not _HG0.contains(_p): VD_HOCH = max(VD_HOCH, (u_ + 0.3 - H_VD) / w_)      # unter der Verdeckleiste
        VD_HOCH = math.ceil(max(0.0, VD_HOCH) * 2.0) / 2.0
        if VD_HOCH > 0:
            _ang = math.degrees(math.atan2(VD_HOCH, abs(_YF - _YB))) * (1.0 if _YF > _YB else -1.0)
            _ax0, _ax1 = cq.Vector(0, _YF, 0), cq.Vector(1, _YF, 0)
            _neu = []
            for n_, s_, f_ in teile:
                if f_ == "Verdeck":
                    s_ = s_.rotate(_ax0, _ax1, _ang)
                    if n_.startswith("Verdeck_Seite"):        # Keil unter der Seitenwand bis auf die Deckelflaeche
                        _bb = s_.BoundingBox()
                        _keil = (cq.Workplane("YZ").polyline([(_YB, 0.0), (_YF, 0.0), (_YB, -VD_HOCH - 0.05)]).close()
                                 .extrude(_bb.xmax - _bb.xmin).translate((_bb.xmin, 0, 0)).val())
                        s_ = s_.fuse(_keil.intersect(cq.Solid.makeBox(_bb.xmax - _bb.xmin, abs(_YF - _YB), VD_HOCH + 0.05,
                                                                       cq.Vector(_bb.xmin, min(_YF, _YB), -VD_HOCH - 0.05))))
                _neu.append((n_, s_, f_))
            teile = _neu
            print(f"Verdeck: hinten (Griffstockseite) um {VD_HOCH:.1f} mm hoeher gesetzt - um die Stirnkante Y {_YF:.1f} "
                  f"um {abs(_ang):.2f} Grad gekippt, Seitenteile unten mit Keil bis auf die Deckelflaeche")
    # Verdeck an Griffstock, Abdeckung, Kunststoffteil und Keil anpassen (keine Ueberschneidung),
    # umlaufende Aussenkante der Deckplatte an den freien Seiten R 0,5
    _gsf = [s_ for n_, s_, f_ in teile if n_ in ("Griffstock_Koerper", "Griffstock_Teil2", "Griffstock_Abdeckung", "Kunststoffteil_Lagerblock", "Dreieckleiste")]
    _gsf.append(prisma_uy(_pts(_gr(HUELLE_G.buffer(1.0))), L / 2, L + 20.0))   # ganzer Griffstockbereich inkl. Holzhebel + 1 mm Luft
    if (INSTR or {}).get("verdeck_hoehe"):     # 29.11. Strasser: Verdeck reicht bis unter die Knoepfe -> um jeden Knopf 1,5 mm frei
        for n_, s_, f_ in teile:
            if n_.endswith("/Knopf"):
                b_ = s_.BoundingBox()
                _gsf.append(cq.Solid.makeBox(b_.xlen + 3.0, b_.ylen + 6.0, b_.zlen + 3.0, cq.Vector(b_.xmin - 1.5, b_.ymin - 1.5, b_.zmin - 1.5)))
    _neu = []
    for n_, s_, f_ in teile:
        if f_ == "Verdeck":
            v0 = s_.Volume()
            for g_ in _gsf:
                if s_.intersect(g_).Volume() > 1e-3: s_ = s_.cut(g_)
            if n_ == "Verdeck_Deckplatte":
                _bb = s_.BoundingBox()
                _ed = [e for e in s_.Edges() if abs(e.Center().z - _bb.zmin) < 0.05 and
                       (abs(e.Center().x - _bb.xmin) < 0.3 or abs(e.Center().x - _bb.xmax) < 0.3 or abs(e.Center().y - _bb.ymax) < 0.3)]
                for _r in (R_VD, 1.0, 0.5):
                    try:
                        s_ = s_.fillet(_r, _ed); print(f"Verdeck: Kante R{_r} an", len(_ed), "Kanten"); break
                    except Exception as ex_: print(f"Verdeck: Abrundung R{_r} nicht moeglich", ex_)
                _sec = s_.intersect(cq.Solid.makeBox(0.2, 300, 1.0, cq.Vector((KST_X0 + KST_X1) / 2 - 0.1, -50, -H_VD - VD_HOCH)))
                Y_VD_KANTE = _sec.BoundingBox().ymin
            if abs(s_.Volume() - v0) > 1e-3: print(f"Verdeck {n_}: angepasst, {v0 - s_.Volume():.0f} mm3 weggenommen")
        _neu.append((n_, s_, f_))
    teile = _neu
    # Leiste in der Ecke Verdeck/Griffstock (X wie die Ausnehmung KST_X0..KST_X1): flache Seite auf dem Verdeck,
    # flache Seite buendig am Griffstock, Vorderseite und beide Enden gerundet
    W_L, H_L, R_L = 6.0, 5.0, 3.0
    from shapely.geometry import Polygon as _LP, Point as _LPt
    _u0, _yk = H_VD + VD_HOCH, Y_VD_KANTE
    _pr = _LP([(_u0, _yk - 15), (_u0 + H_L, _yk - 15), (_u0 + H_L, _yk + W_L - R_L), (_u0, _yk + W_L - R_L)]).union(
          _LP([(_u0, _yk - 15), (_u0 + H_L - R_L, _yk - 15), (_u0 + H_L - R_L, _yk + W_L), (_u0, _yk + W_L)])).union(
          _LPt(_u0 + H_L - R_L, _yk + W_L - R_L).buffer(R_L, 64)).difference(HUELLE_G)
    _pr = [g for g in (_pr.geoms if hasattr(_pr, "geoms") else [_pr]) if g.contains(_LPt(_u0 + 0.5, _yk + 1.0))][0]
    def _y_hull(u_):                 # Griffstockflaeche (kleinstes Y der Leiste) in Hoehe u_
        s_ = _pr.intersection(_LP([(u_ - 0.01, -100), (u_ + 0.01, -100), (u_ + 0.01, 200), (u_ - 0.01, 200)]))
        return s_.bounds[1]
    _ya, _yb = _y_hull(_u0 + 0.02), _y_hull(_u0 + H_L - 0.02)
    _wp = (cq.Workplane("YZ").moveTo(_ya, -_u0).lineTo(_yk + W_L, -_u0).lineTo(_yk + W_L, -(_u0 + H_L - R_L))
           .threePointArc((_yk + W_L - R_L + R_L * 0.7071, -(_u0 + H_L - R_L + R_L * 0.7071)), (_yk + W_L - R_L, -(_u0 + H_L)))
           .lineTo(_yb, -(_u0 + H_L)).close())
    hl = _wp.extrude(KST_X1 - KST_X0).translate((KST_X0, 0, 0)).val()
    def _ist_end(e): return all(min(abs(p_.x - xe) for xe in (KST_X0, KST_X1)) < 1e-3 for p_ in (e.startPoint(), e.endPoint()))
    def _auf_deck(e): return all(abs(p_.z + _u0) < 1e-3 for p_ in (e.startPoint(), e.endPoint(), e.positionAt(0.5)))
    def _am_gs(e):
        m = e.positionAt(0.5); u_ = -m.z
        return abs(m.y - (_ya + (_yb - _ya) * (u_ - _u0) / H_L)) < 1e-3
    _ek = [e for e in hl.Edges() if _ist_end(e) and not _auf_deck(e) and not _am_gs(e)]
    for _r in (2.0, 1.5, 1.0):
        try:
            hl = hl.fillet(_r, _ek); print(f"Verdeckleiste: Enden R{_r} ({len(_ek)} Kanten)"); break
        except Exception as ex_: print(f"Verdeckleiste: Enden R{_r} nicht moeglich ({len(_ek)} Kanten)", ex_)
    for n_g, g_ in [(n_, s_) for n_, s_, f_ in teile if n_ in ("Griffstock_Koerper", "Griffstock_Teil2", "Griffstock_Abdeckung", "Kunststoffteil_Lagerblock", "Dreieckleiste")]:
        v_ = hl.intersect(g_).Volume()
        if v_ > 1e-3: hl = hl.cut(g_); print(f"Verdeckleiste: an {n_g} {v_:.2f} mm3 beschnitten")
    if str((INSTR or {}).get("verdeck_leiste", "ja")).lower() not in ("nein", "0", "keine"): teile.append(("Verdeck_Leiste", hl, "Verdeck"))
    else: print("Verdeckleiste: laut Tastenliste keine")
    print(f"Verdeckleiste {W_L}x{H_L} R{R_L}: X {KST_X0:.0f}-{KST_X1:.0f}, Kante Y {Y_VD_KANTE:.1f}, Volumen {hl.Volume():.0f}")

# ---- Verdeckstuetzen (Johann 16.11.): 3-mm-Platte nach Verdeck-Stuetzen.dxf, 25 hoch, innen an den Seitenteilen des Verdecks,
# in der Mitte der Seitenteile. Je Fuss eine M2,4x8 Sechskantschraube von aussen durch den Fuss in den Boden;
# das Verdeck wird von der Seite verschraubt: Raendelschraube M2,4 waagrecht durch die Seitenwand in die Stuetze.
_st_dxf = [(0, 10), (0, 0), (-3, 0), (-3, 5), (-25, 10), (-25, 30), (-3, 35), (-3, 40), (0, 40), (0, 30), (-8, 26), (-8, 14)]
def _raendel_x(x_aussen, y, z, richtung, dk, hk, d, l):     # Kopf aussen an der Wand, Schaft in Richtung +-X
    x0 = x_aussen - richtung * hk
    kopf = cq.Solid.makeCylinder(dk / 2, hk, cq.Vector(x0, y, z), cq.Vector(richtung, 0, 0))
    for i in range(24):
        a = 2 * math.pi * i / 24
        kopf = kopf.cut(cq.Solid.makeCylinder(0.25, hk + 0.2, cq.Vector(x0 - richtung * 0.1, y + dk / 2 * math.cos(a), z + dk / 2 * math.sin(a)), cq.Vector(richtung, 0, 0)))
    return kopf.fuse(cq.Solid.makeCylinder(d / 2, l, cq.Vector(x_aussen, y, z), cq.Vector(richtung, 0, 0)))
_vd = {n_: s_ for n_, s_, f_ in teile if n_.startswith("Verdeck_Seite")}
_wb = [(n_, s_.BoundingBox()) for n_, s_ in _vd.items()]
_boden_l = []; _wand_l = {}; STUETZEN = []
_Z_SCHR = -(H_VD - T_VD) / 2                                   # Mitte der Seitenwand (Hoehe)
for n_w, b_ in _wb:
    links = b_.xmin < L / 2
    s_n = "links" if links else "rechts"
    xi = b_.xmax if links else b_.xmin                          # Innenseite der Wand
    xa = b_.xmin if links else b_.xmax                          # Aussenseite
    ri = 1.0 if links else -1.0                                 # nach innen
    xs_ = xi + ri * 2.6; ym_ = (b_.ymin + b_.ymax) / 2          # 1,1 mm Abstand zur Wand (Sechskantkoepfe der Fussschrauben)
    STUETZEN.append((round(xs_, 2), round(ym_, 2)))
    pts_ = [(ym_ - 20 + yy, float(xx)) for xx, yy in _st_dxf]   # (Y, Z): Fuesse am Boden (Z=0), oben Z=-25
    stz = cq.Workplane("YZ").polyline(pts_).close().extrude(3.0).translate((xs_ - 1.5, 0, 0)).val()
    for yf in (2.5, 37.5):
        _z_auf = -3.0
        _kopf = cq.Workplane("XY").polygon(6, 5.0 / math.cos(math.pi / 6)).extrude(1.7).val().rotate(cq.Vector(0, 0, 0), cq.Vector(0, 0, 1), 30).translate(cq.Vector(xs_, ym_ - 20 + yf, _z_auf - 1.7))
        _ls = 5.8 if SCHIEBER else 8.0                          # Registerschieber: Spitze unter der Traegertasche (Z 3) bleiben
        teile.append((f"Schraube_Stuetze_{s_n}_{int(yf)}", _kopf.fuse(cq.Solid.makeCylinder(1.2, _ls, cq.Vector(xs_, ym_ - 20 + yf, _z_auf), cq.Vector(0, 0, 1))), "Schraube"))
        _boden_l.append(cq.Solid.makeCylinder(1.2, _ls + 0.7, cq.Vector(xs_, ym_ - 20 + yf, _z_auf - 0.5), cq.Vector(0, 0, 1)))
        stz = stz.cut(cq.Solid.makeCylinder(1.3, 4.0, cq.Vector(xs_, ym_ - 20 + yf, _z_auf - 0.5), cq.Vector(0, 0, 1)))
    _l_schr = abs(xi - xa) + 1.1 + 3.0                          # durch Wand, Luft und Stuetze
    stz = stz.cut(cq.Solid.makeCylinder(1.2, 6.0, cq.Vector(xi, ym_, _Z_SCHR), cq.Vector(ri, 0, 0)))     # Gewinde M2,4
    _wand_l[n_w] = cq.Solid.makeCylinder(1.3, abs(xi - xa) + 1.0, cq.Vector(xa - ri * 0.5, ym_, _Z_SCHR), cq.Vector(ri, 0, 0))
    teile.append((f"Verdeckstuetze_{s_n}", stz, "Holz"))
    teile.append((f"Verdeck_Raendelschraube_{s_n}", _raendel_x(xa, ym_, _Z_SCHR, ri, 8.0, 3.0, 2.4, _l_schr), "Schraube"))
teile = [(n_, schneide(s_, _boden_l) if n_ in ("Diskantboden", "Register_Fuehrungstraeger_A") else (s_.cut(_wand_l[n_]) if n_ in _wand_l else s_), f_) for n_, s_, f_ in teile]   # 17.12.: Stuetzenschrauben auch durch die POM-Platte
print("Verdeckstuetzen (X, Y Mitte):", STUETZEN, "Schraube seitlich bei Z", _Z_SCHR)

# ---- Verdeck-Front: in der Mitte fehlte eine Blume -> Rosette aus Blume1.dxf in die Luecke (durchgebrochen wie die anderen)
if ornamente:
    _vf = [s_ for n_, s_, f_ in teile if n_ == "Verdeck_Front"][0]
    _bv = _vf.BoundingBox(); _ymv = (_bv.ymin + _bv.ymax) / 2
    _ff = max([f for f in _vf.Faces() if abs(abs(f.normalAt().y) - 1) < 2e-3], key=lambda f: f.Area())   # 21.11.: Verdeck evtl. leicht gekippt
    _ros = []
    for w_ in _ff.innerWires():
        fa_ = cq.Face.makeFromWires(w_); a_ = fa_.Area()
        if 13.0 < a_ < 16.0: c_ = fa_.Center(); _ros.append((round(c_.x, 2), round(c_.z, 2)))
    _ros = sorted(set(_ros))
    print("Rosetten-Mitten Verdeck-Front:", _ros)
    _gp = max(zip(_ros, _ros[1:]), key=lambda q: q[1][0] - q[0][0])
    _xc, _zc = (_gp[0][0] + _gp[1][0]) / 2, _gp[0][1]
    _b1 = ezdxf.readfile("blume1.dxf").modelspace(); _rx, _ry = -765.9, 3.3
    _rw = []
    for e in _b1:
        if e.dxf.layer != "LAYER2": continue
        if e.dxftype() == "CIRCLE" and math.hypot(e.dxf.center.x - _rx, e.dxf.center.y - _ry) < 0.2:
            _rw.append(cq.Solid.makeCylinder(e.dxf.radius, 20, cq.Vector(_xc, _bv.ymin - 5, _zc), cq.Vector(0, 1, 0)))
        elif e.dxftype() == "LWPOLYLINE" and e.closed:
            p_ = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.03)][:-1]
            if max(math.hypot(x_ - _rx, y_ - _ry) for x_, y_ in p_) < 9.5:
                _rw.append(cq.Workplane("XZ").polyline([(_xc + (x_ - _rx), _zc + (y_ - _ry)) for x_, y_ in p_]).close().extrude(-20).translate((0, _bv.ymin - 5, 0)).val())
    teile = [(n_, schneide(s_, _rw) if n_ == "Verdeck_Front" else s_, f_) for n_, s_, f_ in teile]
    print(f"Verdeck-Front: Rosette in der Mitte X {_xc:.1f} Z {_zc:.1f} ({len(_rw)} Teile)")

# ---- Rahmen vorne: Einlage mittig = Venus-Blume (Front-einlage, Fron-venus2.dxf): Ring (R16,5-17,5) und Blumenmuster
# schwarz eingelegt, 1,5 mm tief, buendig, auf der Front zentriert. 30.11. (Strasser): mit front_engel in der Tastenliste
# statt dessen der Engel (Engel-mit-Gravur.dxf) als 1-mm-Messingblech vorne in der Mitte aufgesetzt
FRONT_ENGEL = str((INSTR or {}).get("front_engel", "")) if globals().get("INSTR") is not None else ""
T_EINL, R_RING_I = 1.5, 16.5
if FRONT_ENGEL:
    # Lage: von aussen gesehen, Koepfe zum Verdeck (Instrument steht auf dem Bass, Diskant oben) -> X = x, Z = -y
    _em = ezdxf.readfile(FRONT_ENGEL).modelspace()
    def _epts(e):                                         # Kontur (mit Bogen) - in der Zeichnung leicht selbstueberschneidend -> bereinigen
        from shapely.geometry import Polygon as _SPg
        p_ = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.03)]
        pg_ = _SPg(p_).buffer(0)
        if pg_.geom_type != "Polygon": pg_ = max(pg_.geoms, key=lambda g_: g_.area)
        return list(pg_.exterior.coords)[:-1]
    _ep = sorted([e for e in _em.query("POLYLINE LWPOLYLINE") if e.dxf.layer.lower().startswith("ausschneiden")], key=lambda e: -bbox.extents([e]).size.x)
    _eb = bbox.extents([_ep[0]]); _ecx, _ecy = (_eb.extmin.x + _eb.extmax.x) / 2, (_eb.extmin.y + _eb.extmax.y) / 2
    _rv = [s_ for n_, s_, f_ in teile if n_ == "Rahmen_vorne"][0]; _br = _rv.BoundingBox()
    _yv, _xm, _zm = _br.ymax, (_br.xmin + _br.xmax) / 2, H_RAHMEN / 2
    _eplatte = lambda p_, y0, t: cq.Workplane("XZ").polyline([(_xm + (x_ - _ecx), _zm - (y_ - _ecy)) for x_, y_ in p_]).close().extrude(-t).translate((0, y0, 0)).val()
    _engel = _eplatte(_epts(_ep[0]), _yv, 1.0)
    for e in _ep[1:]: _engel = _engel.cut(_eplatte(_epts(e), _yv - 1, 3.0))
    for c in _em.query("CIRCLE"):
        if c.dxf.layer.lower().startswith("ausschneiden"):
            _engel = _engel.cut(cq.Solid.makeCylinder(c.dxf.radius, 3, cq.Vector(_xm + (c.dxf.center.x - _ecx), _yv - 1, _zm - (c.dxf.center.y - _ecy)), cq.Vector(0, 1, 0)))
    print(f"   Engel-Blech {_engel.Volume():.0f} mm3")
    teile.append(("Front_Engel", _engel, "Messing"))
    print(f"Rahmen vorne: Engel {_eb.size.x:.1f} x {_eb.size.y:.1f} mm aufgesetzt, Mitte X {_xm:.1f} Z {_zm:.1f}")
if not FRONT_ENGEL:
    _vm = ezdxf.readfile("venus.dxf").modelspace()
    _kr = list(_vm.query('CIRCLE[layer=="Layer9"]'))[0]
    _cx, _cy, _r_out = _kr.dxf.center.x, _kr.dxf.center.y, _kr.dxf.radius
    _rv = [s_ for n_, s_, f_ in teile if n_ == "Rahmen_vorne"][0]; _br = _rv.BoundingBox()
    _yv, _xm, _zm = _br.ymax, (_br.xmin + _br.xmax) / 2, H_RAHMEN / 2
    _ring = cq.Solid.makeCylinder(_r_out, T_EINL, cq.Vector(_xm, _yv - T_EINL, _zm), cq.Vector(0, 1, 0)).cut(
            cq.Solid.makeCylinder(R_RING_I, T_EINL + 1, cq.Vector(_xm, _yv - T_EINL - 0.5, _zm), cq.Vector(0, 1, 0)))
    _muster = []
    for e in _vm.query('LWPOLYLINE[layer=="Layer10"]'):
        if not e.closed: continue
        p_ = [(v.x, v.y) for v in ezdxf.path.make_path(e).flattening(0.03)][:-1]
        _muster.append(cq.Workplane("XZ").polyline([(_xm - (x_ - _cx), _zm + (y_ - _cy)) for x_, y_ in p_]).close().extrude(-T_EINL).translate((0, _yv - T_EINL, 0)).val())
    _rv = schneide(_rv, [_ring] + _muster)
    teile = [(n_, _rv if n_ == "Rahmen_vorne" else s_, f_) for n_, s_, f_ in teile]
    teile.append(("Rahmeneinlage/Ring", _ring, "Einlage"))
    for i_, s_ in enumerate(_muster): teile.append((f"Rahmeneinlage/Blume_{i_ + 1:02d}", s_, "Einlage"))
    print(f"Rahmen vorne: Venus-Blume Ring R{R_RING_I}-{_r_out} + {len(_muster)} Musterteile schwarz, Mitte X {_xm:.1f} Z {_zm:.1f}")

# 23.11.: Kugellager - die Verdeckleiste reicht nach dem Hoehersetzen noch bis 1,6 mm in die Holzhebel (im Griffstockbereich):
# nur die Leiste an den Schwenkbereichen der Hebel (Ruhe bis gedrueckt, 0,3 Luft) ausnehmen
if globals().get("KUGEL_FREI"):
    _neu_l = []
    for n_, s_, f_ in teile:
        if n_ == "Verdeck_Leiste":
            v0_ = s_.Volume()
            for gw_ in KUGEL_FREI: s_ = schneide(s_, gw_)
            print(f"Kugellager: Verdeckleiste an den Hebeln ausgenommen {v0_ - s_.Volume():.1f} mm3")
        _neu_l.append((n_, s_, f_))
    teile = _neu_l
# 21.11. Kugellager-Griffstock: Verdeck nicht mehr freischneiden - es wird hinten hoeher gesetzt (VD_HOCH, oben)
if globals().get("KUGEL_FREI") and os.environ.get("VERDECK_FREISCHNEIDEN"):
    _neu_v = []
    for n_, s_, f_ in teile:
        if n_.startswith("Verdeck"):
            v0_ = s_.Volume()
            for gw_ in KUGEL_FREI: s_ = schneide(s_, gw_)
            if v0_ - s_.Volume() > 0.01: print(f"Kugellager: {n_} fuer die Hebel freigeschnitten {v0_ - s_.Volume():.1f} mm3")
        _neu_v.append((n_, s_, f_))
    teile = _neu_v
if globals().get("REGMECH"):     # 29.11.: Registerhebel aussen an der Griffstock-Abdeckung, Schraubloecher Verstaerkungsleiste
    teile = REGMECH.aussen(teile, box)
import re
# ---- 30.11. (Strasser, Johann): Griffstock auf die Hoehe der Strasser-Zeichnung (84) absenken. Der Marie-Griffstock ist fuer
# vier Reihen gebaut (105 hoch); oberhalb der Verdeck-Oberkante wird ein Band herausgenommen und alles darueber entlang der
# Griffstockwand (Neigung der Waende) nach unten geschoben: Holzhebel zwischen Achse und Knopf werden kuerzer, Achsen,
# Alu-Arme, Klappen und Federn unten bleiben. Danach die geschwungenen Enden nach der Strasser-Zeichnung neu schneiden.
GS_HOEHE = float((INSTR or {}).get("griffstock_hoehe", 0) or 0)
if GS_HOEHE:
    _gsn = {n_: i_ for i_, (n_, s_, f_) in enumerate(teile)}
    _bbk = teile[_gsn["Griffstock_Koerper"]][1].BoundingBox()
    _u_top = -_bbk.zmin; _D = round(_u_top - GS_HOEHE, 2)
    _wy, _wz, _wa = 0.0, 0.0, 0.0                         # Wandrichtung (Y, Z) aus den grossen ebenen Waenden
    for _n in ("Griffstock_Koerper", "Griffstock_Teil2"):
        for f_ in teile[_gsn[_n]][1].Faces():
            if f_.geomType() != "PLANE" or f_.Area() < 1500: continue
            n_ = f_.normalAt()
            if abs(n_.x) > 0.02 or abs(n_.y) < 0.85: continue
            dy_, dz_ = -n_.z, n_.y
            if dz_ > 0: dy_, dz_ = -dy_, -dz_
            _wy += dy_ * f_.Area(); _wz += dz_ * f_.Area(); _wa += f_.Area()
    _t = _wy / -_wz                                       # Y-Aenderung je mm u entlang der Wand
    _uc = float((INSTR or {}).get("griffstock_schnitt_u", 29.0))
    _sh = cq.Vector(0, -_D * _t, _D)
    _lo = box(-1e3, 1e3, -1e3, 1e3, -_uc, 1e3); _hi = box(-1e3, 1e3, -1e3, 1e3, -1e3, -(_uc + _D))
    _neu, _gek, _versch, _rest = [], [], 0, []
    for n_, s_, f_ in teile:
        if f_ == "Edelstahl" or n_.startswith(("Verdeck", "Front_Engel", "Eckverzierung")): _neu.append((n_, s_, f_)); continue
        b_ = s_.BoundingBox(); umin, umax = -b_.zmax, -b_.zmin
        if umax <= _uc + 0.01: pass
        elif umin >= _uc + _D - 0.01: s_ = s_.translate(_sh); _versch += 1
        elif umax < _uc + _D: _rest.append(n_)
        else:
            _up = s_.intersect(_hi).translate(_sh)
            s_ = s_.intersect(_lo).fuse(_up).clean() if umin < _uc else _up
            _gek.append(n_)
        _neu.append((n_, s_, f_))
    teile = _neu
    _kg = [s_ for n_, s_, f_ in teile if n_ in ("Griffstock_Koerper", "Griffstock_Teil2")]
    teile = [(n_, (s_.cut(_kg[0]).cut(_kg[1]) if n_ in _rest and n_.endswith("/Feder") else s_), f_) for n_, s_, f_ in teile]   # Federschenkel an der kuerzeren Kammer kappen
    print(f"Griffstock abgesenkt: {_u_top:.1f} -> {GS_HOEHE:.1f} (Band u {_uc:.1f}-{_uc + _D:.1f}, entlang der Wand dY {-_D * _t:+.2f}), "
          f"{len(_gek)} Teile gekuerzt, {_versch} verschoben, unveraendert mit Oberkante im Band: {sorted(set(re.sub(r'^[0-9]+/', '', r_) for r_ in _rest))}")
    GS_ENDE = str((INSTR or {}).get("griffstock_ende_dxf", ""))
    if GS_ENDE:                                           # geschwungene Enden (Ansicht von der Knopfseite: x = X, y = u)
        from shapely.geometry import Polygon as _EP
        _ep = [e for e in ezdxf.readfile(GS_ENDE).modelspace().query("LWPOLYLINE") if e.closed][0]
        _epg = _EP([(p_[0], p_[1]) for p_ in _ep.get_points()]).buffer(0)
        _bx = float((INSTR or {}).get("bezug_x", 0) or 0)     # 30.11.: Zeichnung fuer anderes Gehaeuse (Strasser36: 300 -> 320)
        if _bx and abs(L - _bx) > 0.01:                       # Enden je (L-bezug)/2 nach aussen, Mitte auf L/2
            _dd = (L - _bx) / 2; _xc = (_epg.bounds[0] + _epg.bounds[2]) / 2
            _epg = _EP([(x_ + (_dd if x_ > _xc else -_dd) + (L / 2 - _xc), y_) for x_, y_ in list(_epg.exterior.coords)[:-1]]).buffer(0)
        def _endprisma(pg, du=0.0):                       # nur die Seiten schneiden: unten und oben gerade verlaengert
            b0 = pg.bounds
            xb = [x_ for x_, y_ in pg.exterior.coords if y_ < b0[1] + 0.05]; xt = [x_ for x_, y_ in pg.exterior.coords if y_ > b0[3] - 0.05]
            ext = pg.union(_EP([(min(xb), b0[1] - 40), (max(xb), b0[1] - 40), (max(xb), b0[1] + 0.02), (min(xb), b0[1] + 0.02)]))
            ext = ext.union(_EP([(min(xt), b0[3] - 0.02), (max(xt), b0[3] - 0.02), (max(xt), b0[3] + 120), (min(xt), b0[3] + 120)])).buffer(0)
            if du: ext = ext.buffer(-du, join_style=2)
            return cq.Workplane("XZ").polyline([(x_, -y_) for x_, y_ in list(ext.exterior.coords)[:-1]]).close().extrude(-300.0).translate((0, -100.0, 0)).val()
        _pr0, _pr1 = _endprisma(_epg), _endprisma(_epg, 1.0)
        _neu = []
        for n_, s_, f_ in teile:
            if n_ in ("Griffstock_Koerper", "Griffstock_Teil2", "Griffstock_Abdeckung", "Kunststoffteil_Lagerblock", "Dreieckleiste") or n_.startswith("Daumenleiste"):
                v0_ = s_.Volume(); s_ = s_.intersect(_pr0); print(f"   Griffstock-Ende {n_}: {v0_ - s_.Volume():.0f} mm3 weg")
            elif n_.startswith(("Achse_durchgehend", "Schraube_Griffstock")):
                s_ = s_.intersect(_pr1)
            _neu.append((n_, s_, f_))
        teile = _neu
        print(f"Griffstock-Enden nach {GS_ENDE}: unten X {_epg.bounds[0]:.1f}-{_epg.bounds[2]:.1f}, Hoehe {_epg.bounds[3]:.1f}")
# ---- 30.11. (Strasser): Blechverdeck nach Johanns Zeichnung statt des Holzverdecks, Eckverzierungen an den Kastenecken
# verdeck_blech = muster/strasser_verdeck.dxf: grosse Flaeche + zwei angeloetete Seitenteile (Edelstahl 0,5), vorne mit Radius,
# die drei Unterkanten auf dem Deckel, hinten am Griffstock offen; Laschen der Seitenteile flach auf den Deckel geschraubt.
# eckverzierung = schmal|breit: Eckbleche aus derselben Zeichnung, quer durch die Mitte geknickt, um die vier senkrechten Ecken.
VD_BLECH = str((INSTR or {}).get("verdeck_blech", ""))
if VD_BLECH:
    import eckverzierung as _eckv
    _alt = [n_ for n_, s_, f_ in teile if f_ == "Verdeck" or n_.startswith(("Verdeckstuetze", "Schraube_Stuetze", "Verdeck_Raendelschraube"))]
    teile = [t_ for t_ in teile if t_[0] not in _alt]
    _gsb = [s_ for n_, s_, f_ in teile if n_ in ("Griffstock_Koerper", "Griffstock_Teil2", "Griffstock_Abdeckung", "Kunststoffteil_Lagerblock", "Dreieckleiste")]
    _sl = box(30.0, L - 30.0, -50.0, 120.0, -30.0, -0.05)
    _Y0 = max(s_.intersect(_sl).BoundingBox().ymax for s_ in _gsb if s_.intersect(_sl).Volume() > 1e-3) + 0.3
    _yx = float((INSTR or {}).get("verdeck_blech_hinten", 10.0))       # hinten zum Griffstock verlaengert, dann an der Griffstock-Huelle beschnitten
    _xsh = [x_ for r_, x_, k_, kr_ in zuordnung] if globals().get("zuordnung") else [L / 2]
    _xmv = (min(_xsh) + max(_xsh)) / 2 if str((INSTR or {}).get("verdeck_blech_mitte", "hebel")) == "hebel" else L / 2   # mittig ueber dem Hebelbereich (Ausschnitt)
    _bxv = float((INSTR or {}).get("bezug_x", 0) or 0)   # 30.11.: Verdeck fuer laengeres Gehaeuse an beiden Enden verlaengern
    _vb, _vi = _eckv.blechverdeck(VD_BLECH, _Y0, _xmv, y_ext=_yx, x_ext=max(0.0, (L - _bxv) / 2) if _bxv else 0.0)
    print(f"Blechverdeck: Mitte X {_xmv:.1f} (Hebel X {min(_xsh):.1f}-{max(_xsh):.1f})")
    _hg = prisma_uy(_pts(_gr(HUELLE_G.buffer(0.3))), L / 2, L + 20.0)
    _vb = [(n_, s_.cut(_hg)) for n_, s_ in _vb]
    teile += [(n_, s_, "Edelstahl") for n_, s_ in _vb]
    print(f"Blechverdeck {VD_BLECH}: ersetzt {len(_alt)} Teile (Holzverdeck, Stuetzen), hinten am Griffstock Y {_Y0:.1f}, vorne Y {_vi['Y_vorne']:.1f}, "
          f"Hoehe hinten {_vi['h_hinten']:.1f} vorne {_vi['h_vorne']:.1f}, Radius {_vi['radius']}, Breite vorne {_vi['breite_vorne']:.1f}, Durchbrueche {_vi['loecher']}")
    for n_, s_, f_ in teile:
        if re.search(r"Klappe|Hebel_Alu|Gummi|Holzhebel|Knopf|Griffstock", n_):
            for nv_, sv_ in _vb:
                try: v_ = s_.intersect(sv_).Volume()
                except Exception: v_ = -1
                if abs(v_) > 0.01: print(f"   Blechverdeck BERUEHRT {nv_} - {n_}: {v_:.2f} mm3")
ECK_ART_D = str((INSTR or {}).get("eckverzierung", ""))
if ECK_ART_D:
    import eckverzierung as _eckv
    _rb = {n_: s_.BoundingBox() for n_, s_, f_ in teile if n_ in ("Rahmen_vorne", "Rahmen_hinten", "Rahmen_links", "Rahmen_rechts")}
    _x0, _x1 = _rb["Rahmen_links"].xmin, _rb["Rahmen_rechts"].xmax
    _y0, _y1 = _rb["Rahmen_hinten"].ymin, _rb["Rahmen_vorne"].ymax
    _zc = (_rb["Rahmen_vorne"].zmin + _rb["Rahmen_vorne"].zmax) / 2
    _ek, _epg = _eckv.eckverzierungen(os.path.join("muster", "strasser_verdeck.dxf"), ECK_ART_D, _x0, _x1, _y0, _y1, _zc)
    teile += [(n_, s_, "Edelstahl") for n_, s_ in _ek]
    print(f"Eckverzierungen {ECK_ART_D}: 4 Stueck, {(_epg.bounds[3] - _epg.bounds[1]):.0f} entlang der Ecke, Mitte Z {_zc:.1f}, Kasten X {_x0:.1f}-{_x1:.1f} Y {_y0:.1f}-{_y1:.1f}")
# ---- Kollisionspruefung (KOLLISION=1): Teile, die von der Tastenliste abhaengen, gegen alle anderen ----
if os.environ.get("KOLLISION") == "1":
    import re as _rek, json as _jk
    _dyn = _rek.compile(os.environ.get("KOLL_MUSTER", r"Stimmstock|Stimmplatte|Klappe|Hebel|Holzteil|Knopf|Achse|Schieber|Register"))
    _bbs = [(n_, s_, s_.BoundingBox()) for n_, s_, f_ in teile]
    _koll = []
    for i_, (na, sa, ba) in enumerate(_bbs):
        if not _dyn.search(na): continue
        for j_, (nb, sb, bb) in enumerate(_bbs):
            if j_ == i_ or (_dyn.search(nb) and j_ < i_): continue
            if ba.xmax < bb.xmin or bb.xmax < ba.xmin or ba.ymax < bb.ymin or bb.ymax < ba.ymin or ba.zmax < bb.zmin or bb.zmax < ba.zmin: continue
            try: v_ = sa.intersect(sb).Volume()
            except Exception: v_ = -1.0
            if v_ > 0.5 or v_ < 0: _koll.append((na, nb, round(v_, 1)))
    if globals().get("REGMECH"):      # Registermechanik: Bewegungswege (alle Rasten und Zwischenlagen) gegen die festen Teile
        _koll += REGMECH.wege(INSTR, L, teile)
    print(f"Kollisionen (> 0,5 mm3): {len(_koll)}")
    for k_ in _koll: print("   KOLL", k_)
    _jk.dump(_koll, open(OUT + ".kollision.json", "w"), indent=0)

# ---------------- Ausgabe ----------------
farben = {"Einlage": cq.Color(0.12, 0.07, 0.04), "Holz": cq.Color(0.80, 0.62, 0.40), "Alu": cq.Color(0.78, 0.80, 0.83), "Verdeck": cq.Color(0.15, 0.15, 0.15),
          "Leder": cq.Color(0.55, 0.30, 0.15), "Epoxy": cq.Color(0.20, 0.45, 0.70), "Stahl": cq.Color(0.55, 0.57, 0.60), "Messing": cq.Color(0.85, 0.68, 0.25), "Edelstahl": cq.Color(0.82, 0.83, 0.85), "Schraube": cq.Color(0.80, 0.65, 0.20), "Klappe": cq.Color(0.30, 0.20, 0.12), "Hebelholz": cq.Color(0.70, 0.45, 0.25), "Kunststoff": cq.Color(0.92, 0.92, 0.88), "POM": cq.Color(0.96, 0.96, 0.94), "FR2": cq.Color(0.55, 0.62, 0.35), "Knopf": cq.Color(0.95, 0.93, 0.85), "Griffstock": cq.Color(0.45, 0.28, 0.15),
          # Hebel je Knopfreihe eigene Farbe (Alu kraeftig, Holzteil heller)
          "Alu_R1": cq.Color(0.85, 0.15, 0.15), "Holz_R1": cq.Color(0.95, 0.55, 0.55),
          "Alu_R2": cq.Color(0.15, 0.35, 0.90), "Holz_R2": cq.Color(0.55, 0.70, 0.98),
          "Alu_R3": cq.Color(0.10, 0.65, 0.20), "Holz_R3": cq.Color(0.55, 0.88, 0.55),
          "Alu_R4": cq.Color(0.95, 0.60, 0.05), "Holz_R4": cq.Color(0.99, 0.85, 0.45),
          "Seil": cq.Color(0.10, 0.10, 0.12)}
import os
asm = cq.Assembly(name=(f"Diskantteil_{INSTR['name']}" if INSTR else f"Diskantteil_Markus_{VAR}"))   # Name der obersten Komponente in Fusion
import re as _re
if os.environ.get("GS_STEP"):          # 19.11.: Griffstock Teil 1/2 + Abdeckung fuer die Fraesdateien (gs_fraes.py) mit ausgeben
    _gs = [s_ for n_, s_, f_ in teile if n_ in ("Griffstock_Koerper", "Griffstock_Teil2")]
    cq.exporters.export(cq.Compound.makeCompound(_gs), os.environ["GS_STEP"])
    # 27.11.: Fraeslage aus der hinteren Abdeckung (Normale der groessten Flaeche) - auch wenn das Modell keine
    # Abdeckung hat (traditionell/kugellager: hinten offen), damit gs_fraes.py nicht an der Teilezahl scheitert
    _abd = next((s_ for n_, s_, f_ in teile if n_ == "Griffstock_Abdeckung"), globals().get("GS_ABD_LAGE"))
    if _abd is not None:
        _nv = sorted(_abd.Faces(), key=lambda f_: -f_.Area())[0].normalAt()
        import json as _js
        _js.dump({"deckel_normale": [_nv.x, _nv.y, _nv.z], "teile": [n_ for n_, s_, f_ in teile if n_ in ("Griffstock_Koerper", "Griffstock_Teil2")]},
                 open(os.environ["GS_STEP"] + ".json", "w"))
    print("Griffstock fuer Fraesdateien:", len(_gs), "Teile ->", os.environ["GS_STEP"])
_filt = os.environ.get("NUR")          # z.B. NUR="Diskantboden|Klappe|Griffstock|Rahmen_vorne" fuer leichte Ansicht
if _filt: teile = [t_ for t_ in teile if _re.search(_filt, t_[0])]
_grp = {}
for name, s, f in teile:
    if name.startswith("Verdeck_"): name = "Verdeck/" + name[len("Verdeck_"):]     # Verdeck als eine Einheit (Gruppe)
    if "/" in name:
        g_, n2 = name.split("/", 1)
        if g_ not in _grp:
            _grp[g_] = cq.Assembly(name=g_)
        _grp[g_].add(cq.Workplane().add(s), name=n2, color=farben[f])
    else:
        asm.add(cq.Workplane().add(s), name=name, color=farben[f])
for g_, ga_ in _grp.items():            # Untergruppen erst fuellen, dann einhaengen (add kopiert die Gruppe)
    asm.add(ga_, name=g_)
asm.save(OUT)
print("Teile", len(teile), "->", OUT)
# Netze je Teil fuer Animationen (ANIMDIR=Ordner)
if os.environ.get("ANIMDIR"):
    import numpy as _np, pickle as _pk
    _out = {}
    for n, s, f in teile:
        try:
            v, t = s.tessellate(0.15, 0.4)
            _out[n] = (f, _np.array([(p.x, p.y, p.z) for p in v], dtype=_np.float32), _np.array(t, dtype=_np.int32))
        except Exception as ex: print("Netz fehlt", n, ex)
    _pk.dump({"teile": _out, "farben": {k: tuple(c.toTuple()[:3]) for k, c in farben.items()}, "drehpunkte": DREHPUNKTE if "DREHPUNKTE" in globals() else {}},
             open(os.path.join(os.environ["ANIMDIR"], "netze.pkl"), "wb"))
    print("Netze:", len(_out))
# Vorschau-STL je Farbe
import os
if os.environ.get("STL"):
    for f in farben:
        cs = [s for n, s, ff in teile if ff == f]
        cq.exporters.export(cq.Compound.makeCompound(cs), f"vor_{f}.stl", tolerance=0.1, angularTolerance=0.3)
