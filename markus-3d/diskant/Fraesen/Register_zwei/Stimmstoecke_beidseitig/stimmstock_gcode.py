# Stimmstock beidseitig fraesen (Mach3) - aus den Fraes-DXF von Register zwei und dem Modellrahmen
# Aufruf: python3 stimmstock_gcode.py <reihe 1..4> [ausgabeordner, Standard NC]
#
# Aufspannung (Johann 21.12.2026):
#   Rohteil keilfoermig 24 mm (Sohlenseite) / 20 mm (oben), 4 mm Unterlage nur unter der 20-mm-Seite -> Frasflaeche waagrecht.
#   Sohlenkante (gefuegt, rechtwinklig zur Keilmitte) vorne am Y-Anschlag, linke Stirnseite (rechtwinklig) am X-Anschlag.
#   Nullpunkt links vorne oben an der Anschlagecke (X0 = Anschlag links, Y0 = Anschlag vorne, Z0 = Rohteiloberflaeche).
#   Seite 1 = laengere Stockseite (Keilseite, zur Instrumentmitte), Seite 2 = andere Seite nach Wenden ueber die Stirnseite.
#   Laenge = Gehaeuse innen 371,1 mm (wie der Boden). Seite 1 fraest zuletzt die rechte Stirnkante bei X 371,1.
import sys, os, math, json
import ezdxf
from shapely.geometry import Polygon, LineString, Point, MultiPolygon, box
from shapely.ops import unary_union
from shapely.geometry.polygon import orient

# ---------------- Parameter ----------------
L_INNEN    = 371.1      # Gehaeuse innen (Boden Register zwei)
D_WKZ      = 2.5        # Schaftfraeser 2,5 x 17
STEP_XY    = 1.0        # seitliche Zustellung beim Ausraeumen
ZUST       = 3.0        # Tiefenzustellung Taschen, 2,5-mm-Fraeser in Holz (CamBam)
ZUST_STIRN = 2.0        # Stirnkante (Vollnut) vorsichtiger
F_FRAES, F_TAUCH = 1500, 300   # Taschen mit 2,5-mm-Fraeser (CamBam: 1500)
F_STIRN = 800
Z_SICHER, Z_ANFAHR = 4.5, 2.5      # 21.12. (Johann): Sicherheitshoehe +1,5
TIEFE_STIRN = 16.5      # Stirnkante: so tief der 17-mm-Fraeser reicht, Rest von Hand
ANSCHLAG_H = 10.0       # Hoehe des Y-Anschlags ueber dem Tisch (Beruehrpunkt an der schraegen Sohlenkante)
DICKE_SOHLE = 24.0
Y_STIRN = (-2.0, 75.0)  # Stirnschnitt von Y 75 (Luft hinter dem Rohteil) bis Y -2 (Y-Anschlag darf dort NICHT sein)
HIER = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HIER, "..", "Stimmstoecke")      # Fraes-DXF Register zwei (Kammern, Abstufungen)
TON = {1: "B", 2: "Es", 3: "As", 4: "Des"}

def lade(reihe):
    info = json.load(open(os.path.join(HIER, "stimmstock_rahmen.json")))   # Lage der Stoecke aus dem Modell
    F = [f for f in info["FA"] if f["reihe"] == f"{reihe}.reihe"][0]
    return info, F

def formen(reihe):
    """DXF-Rechtecke -> je Seite Liste (Polygon in Maschinenkoordinaten, Tiefe)"""
    info, F = lade(reihe)
    XW0 = info["XW0"]; dx = F["dx"]; phi = math.radians(F["phi"])
    off = {s: v[1] for s, v in F["off"].items()}
    v_lang = F["off"]["hinten"][0]                       # Sohlenecke der laengeren Seite (hinten = Keilseite in allen Reihen)
    assert v_lang <= F["off"]["vorn"][0] + 1e-9
    K = (DICKE_SOHLE - ANSCHLAG_H) * math.tan(phi)        # Sohlenkante steht schraeg: Ecke an der Frasflaeche liegt K vor dem Anschlag
    # Seite 1 = hinten (laengere Seite). Lange Kammern (grosses Modell-X) rechts genau dann, wenn die Flaeche nach -Y (Modell) zeigt.
    aussen = {s: ay for s, ay, inn in F["seiten"]}
    seiten = {}
    doc = ezdxf.readfile(os.path.join(REF, f"Stimmstock_{reihe}.reihe_{TON[reihe]}_fraesen.dxf"))
    for e in doc.modelspace():
        lay = e.dxf.layer
        if e.dxftype() != "LWPOLYLINE" or not (lay.startswith("Kanzelle_Tiefe_") or lay.startswith("Abstufung_Tiefe_")): continue
        tiefe = float(lay.rsplit("_", 1)[1])
        p = [(x, y) for x, y in e.get_points("xy")]
        s = "vorn" if min(y for x, y in p) > 0 else "hinten"
        q = []
        for x, y in p:
            X = dx - x                                      # Modell-X (x = -(X - dx))
            v = abs(y) - off[s]                             # entlang der Flaeche ab Stockebene Z = 0
            Y = v - v_lang - K                              # ab Y-Anschlag
            rechts = aussen[s] < 0                           # Flaeche zeigt nach -Y -> lange Kammern rechts
            U = (X - XW0) if rechts else (L_INNEN - (X - XW0))
            q.append((U, Y))
        seiten.setdefault(s, []).append((Polygon(q), tiefe))
    return info, F, seiten, K

def ringe(geo):
    if geo.is_empty: return []
    gs = list(geo.geoms) if hasattr(geo, "geoms") else [geo]
    return [g for g in gs if g.area > 1e-6]

def bahnen(formen_, r, ab=0.0):
    """21.12. (Johann): Tasche fuer Tasche fertig fraesen, jede mit gleichmaessigen Schritten (je hoechstens ZUST) bis zur
    Endtiefe, z. B. Kammer 9,5 -> -2,375 / -4,75 / -7,125 / -9,5. Flache Formen (Abstufungen) zuerst; eine Kammer, die ganz
    in einer schon gefraesten Abstufung liegt, beginnt bei deren Tiefe. Reihenfolge der Taschen von links nach rechts.
    Liefert Liste (z, [Ringe], Bereich) in Fraesreihenfolge."""
    erg = []
    tiefen = sorted({t for _, t in formen_})
    fertig = []                                              # (Flaeche, Tiefe) schon gefraest
    for t in tiefen:
        if t <= ab + 1e-6:
            fertig.append((unary_union([p for p, tt in formen_ if tt == t]), t)); continue
        gruppe = unary_union([p for p, tt in formen_ if tt == t])
        for teil in sorted(ringe(gruppe), key=lambda g: g.bounds[0]):
            s0 = ab
            for fl, tf in fertig:                            # liegt die Tasche ganz in einer flacheren, schon gefraesten Form?
                if tf > s0 and teil.difference(fl.buffer(0.01)).area < 1e-3: s0 = tf
            n = max(1, math.ceil((t - s0) / ZUST - 1e-9))
            comps = ringe(teil.buffer(-r, join_style=2))     # einmal erzeugen (gleiche Objekte fuer alle Tiefen)
            for comp in comps:
              for k in range(1, n + 1):
                zt = round(s0 + (t - s0) * k / n, 3)
                if True:
                    schichten, g, j = [], comp, 0
                    while not g.is_empty and j < 200:
                        for pg in ringe(g):
                            pg = orient(pg, 1.0)            # aussen gegen den Uhrzeiger = Gegenlauf (Spindel rechts)
                            schichten.append(list(pg.exterior.coords))
                            for h in pg.interiors: schichten.append(list(h.coords)[::-1])
                        g = g.buffer(-STEP_XY, join_style=2); j += 1
                    erg.append((zt, schichten[::-1], comp))   # innerster Ring zuerst
        fertig.append((gruppe, t))
    return erg

def gcode(reihe, seite_nr, s, formen_, K, info, F, stirn, ab=0.0):
    r = D_WKZ / 2
    seite_txt = {"hinten": "laengere Seite - Keilseite zur Instrumentmitte", "vorn": "kuerzere Seite aussen"}[s]
    lang = "rechts" if seite_nr == 1 else "links"
    o = []
    o += [f"(Stimmstock Reihe {reihe} {TON[reihe]} - Seite {seite_nr}: {seite_txt})",
          f"(Werkzeug T0 Schaftfraeser D{D_WKZ} x 17, Holz Taschen F{F_FRAES} Zustellung {ZUST}, Eintauchen F{F_TAUCH}, Stirnkante F{F_STIRN} Zustellung {ZUST_STIRN})",
          "(Rohteil Keil 24/20, 4 mm Unterlage unter der 20-mm-Seite, Frasflaeche waagrecht)",
          "(Nullpunkt links vorne oben: X0 Anschlag links, Y0 Anschlag vorne an der Sohlenkante, Z0 Oberflaeche)",
          f"(Y-Anschlag {ANSCHLAG_H:g} mm hoch angenommen, Korrektur {K:.2f} mm eingerechnet)",
          f"(lange Kammern {lang})"]
    if seite_nr == 1:
        o += [f"(zuletzt rechte Stirnkante bei X {L_INNEN} bis Z -{TIEFE_STIRN}, Y-Anschlag darf rechts nicht bis X {L_INNEN-10:.0f} reichen)",
              "(danach ausspannen, Rest rechts absaegen, ueber die Stirnseite wenden, gefraeste Stirnkante an den X-Anschlag)"]
    else:
        o += ["(gefraeste Stirnkante am X-Anschlag, Sohlenkante wieder vorne am Y-Anschlag, Unterlage wieder unter der 20-mm-Seite)"]
    for i_, z_ in enumerate(o):
        if z_.startswith("("):
            innen_ = z_[1:-1].replace("(", "").replace(")", "")
            o[i_] = "(" + innen_ + ")"
    o += ["G21 G90 G64 G40 G17", "T0", "S12000 M3", f"G0 Z{Z_SICHER:.1f}"]
    f = lambda v: f"{v:.3f}".rstrip("0").rstrip(".")
    pos = [None]
    def hin(x, y, z, schnell=False):
        o.append(("G0 " if schnell else "G1 ") + f"X{f(x)} Y{f(y)}" + (f" Z{f(z)}" if z is not None else ""))
    zalt = 0.0
    for zt, schichten, comp in bahnen(formen_, r, ab):
        z = -zt
        dom = comp.buffer(1e-3)
        for i, ring in enumerate(schichten):
            x0, y0 = ring[0]
            if pos[0] is not None and LineString([pos[0][:2], (x0, y0)]).within(dom) and pos[0][2] == z:
                o.append(f"G1 X{f(x0)} Y{f(y0)} F{F_FRAES}")
            elif pos[0] is not None and pos[0][3] is comp and pos[0][2] > z and LineString([pos[0][:2], (x0, y0)]).within(dom):
                o.append(f"G1 X{f(x0)} Y{f(y0)} F{F_FRAES}")      # naechste Tiefe derselben Tasche: hinfahren, dann eintauchen
                o.append(f"G1 Z{f(z)} F{F_TAUCH}"); o.append(f"F{F_FRAES}")
            else:
                o.append(f"G0 Z{Z_ANFAHR:.1f}"); o.append(f"G0 X{f(x0)} Y{f(y0)}")
                o.append(f"G1 Z{f(z)} F{F_TAUCH}"); o.append(f"F{F_FRAES}")
            for x, y in ring[1:]: o.append(f"G1 X{f(x)} Y{f(y)}")
            pos[0] = (ring[-1][0], ring[-1][1], z, comp)
        nxt = None
    o.append(f"G0 Z{Z_ANFAHR:.1f}")
    if stirn:
        xs = L_INNEN + r
        o.append("(rechte Stirnkante)")
        z = 0.0
        while z > -TIEFE_STIRN + 1e-9:
            z = max(z - ZUST_STIRN, -TIEFE_STIRN)
            o += [f"G0 Z{Z_SICHER:.1f}", f"G0 X{f(xs)} Y{f(Y_STIRN[1])}", f"G0 Z{Z_ANFAHR:.1f}",
                  f"G1 Z{f(z)} F{F_TAUCH}", f"G1 Y{f(Y_STIRN[0])} F{F_STIRN}"]
    o += [f"G0 Z{Z_SICHER:.1f}", "M5", "G0 X0 Y80", "M30"]
    return o

def main():
    # python3 stimmstock_gcode.py <reihe> [ordner] [--seite 1|2] [--ab 4]   (--ab: Wiederaufnahme ab dieser Tiefe, gleiche Aufspannung)
    arg = sys.argv[1:]; opt = {}
    for k_ in ("--seite", "--ab"):
        if k_ in arg: i_ = arg.index(k_); opt[k_] = arg[i_ + 1]; del arg[i_:i_ + 2]
    reihe = int(arg[0]); aus = arg[1] if len(arg) > 1 else os.path.join(HIER, "NC"); os.makedirs(aus, exist_ok=True)
    ab = float(opt.get("--ab", 0))
    info, F, seiten, K = formen(reihe)
    dateien = []
    for nr, s in ((1, "hinten"), (2, "vorn")):
        if "--seite" in opt and int(opt["--seite"]) != nr: continue
        name = f"Stimmstock_R{reihe}_{TON[reihe]}_Seite{nr}_{'Keilseite' if s == 'hinten' else 'Gegenseite'}" + (f"_ab_Z-{ab:g}" if ab else "") + "_T0.tap"
        txt = gcode(reihe, nr, s, seiten[s], K, info, F, stirn=(nr == 1), ab=ab)
        txt = [z_ for z_ in txt if not z_.startswith("(")]      # 21.12.: Mach3 meldet "nested comment" -> keine Kommentare in der Datei
        open(os.path.join(aus, name), "w", newline="\r\n").write("\n".join(txt) + "\n")
        dateien.append(name)
    print(dateien, "K=%.3f" % K)

if __name__ == "__main__":
    main()
