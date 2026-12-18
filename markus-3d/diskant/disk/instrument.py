#!/usr/bin/env python3
"""Instrument-Generator: aus einer Tastenliste (Textdatei) werden je Reihe
Knopf-X, Klappen (Mitte, Lage), Bodenloecher und Stimmstock-Kammern erzeugt.

Aufruf:  python3 instrument.py <tastenliste.txt> [ausgabe.json]

Format der Tastenliste (Kommentare mit #):
    name           = Markus
    choerig        = 3          # 3: Hebel auf Trippel (3 Loecher), 2: zwei Loecher, Kammern gegenueber
    knopfabstand   = 20         # 18 / 19 / 20 ...
    klappenteilung = 26.25      # bei choerig=2 = knopfabstand
    gehaeuse_x     = 380        # Innenlaenge fix, oder "auto"
    gehaeuse_min   = 400        # optional: mindestens so lang (Leerraum je zur Haelfte an den Enden, 27.11.2026)
    rand           = 17.5       # Abstand Klappenrand -> Gehaeuse bei auto
    rand_links / rand_rechts    # optional getrennt (sonst = rand)
    verdeck_muster = keines     # oder verdeck.dxf (Markus) / geschwungen.dxf (Marie, im Ordner muster); Standard: glatt
    boden_dxf      = muster/marie_boden.dxf   # 2-choerig: Klappenumriss und Griffstockfuesse aus dieser Bodenzeichnung
    kammer_breite  = 15 / kammer_tiefe = 9.5  # 2-choerig
    [reihe n]: ton = G, neigung = 0           # optional
    streck_x       = 190        # optional: wo Rahmen/Verdeck verlaengert werden (Koordinate im 380er-Grundmodell)
    [reihe 1]
    knopf_x0   = 64.99          # erster Knopf
    knoepfe    = 14
    klappe_x0  = 32.36          # erste Klappe (Mitte)
    klappe_y   = 169.66         # Reihenmitte der Klappen (Zickzack +-2)
    erste      = unten          # erste Klappe unten/oben (3-choerig: Bodenlage *U4 = unten)
    kammer     = h              # Seite der ersten Kammer (3-choerig)
    platten    = 32 33 34 ...   # eine Plattenlaenge je Klappe (von links) -> Anzahl Klappen; gilt fuer alle drei Choere
    platten_L  = ...            # optional (3-choerig, 08.12.2026): eigene Laengen fuer einen Chor, z. B. Oktavchor kuerzer;
    platten_M  = ...            #   L = Kammer/Loch links (kleines X), M = Mitte (Einzelloch), R = rechts; je Klappe ein Wert,
    platten_R  = ...            #   fehlt die Zeile, gilt "platten"
    knopf_versatz = 10          # optional: Knopf samt Knopfschenkel seitlich (+X) versetzt, Hebel Z-gekroepft
    extra      = 4              # optional: erster Knopf dieser Reihe treibt die erste Klappe von Reihe 4
    knopf_ab   = 2              # optional: erster benutzter Knopfplatz (1 = erster)
Vorne/hinten anfuegen: Wert in "platten" vorne/hinten ergaenzen, bei vorne
klappe_x0 um eine Klappenteilung verkleinern; mit gehaeuse_x = auto wird
das Gehaeuse automatisch angepasst.
"""
import json, re, sys

ZICK = 2.0                 # Klappen-Y Zickzack +-2 mm (3-choerig)
KAMMER_3 = 8.75            # Kammerteilung im Trippel
LOCH_3 = {"unten": [(0, 8), (-6, -4), (6, -4)],    # *U4
          "oben":  [(0, -8), (-6, 4), (6, 4)]}     # *U3
LOCH_2 = [(0, 0), (0, 13)]                         # 2chor-klappe
import os as _os
# 28.11.2026 Registerschieber (SCHIEBER=1): eckige Oeffnungen h x 9,8, Paar +-d, Reihen +-6,5; h und d aus der
# Tripelteilung (registerschieber.lochmass: 26,25 -> 8,0 / +-5; 24 -> 7,1 / +-4,55)
KLAPPE_HALB = {3: 14.77, 2: 9.0}


def _klappen_umrisse():
    """Klappenumriss je Lage relativ zur Klappenmitte (aus boden.dxf: *U4 = unten, *U3 = oben); 2-choerig Rechteck."""
    import os, ezdxf
    from shapely.geometry import Polygon, box as sbox
    u = {"-": sbox(-9.0, -9.0, 9.0, 22.0)}
    f = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boden.dxf")
    if not os.path.exists(f): return u
    doc = ezdxf.readfile(f)
    for name, lage, dy in (("*U4", "unten", 8.0), ("*U3", "oben", -8.0)):
        if name not in doc.blocks: continue
        for e in doc.blocks[name]:
            if e.dxf.layer == "Klappen-rand-aussen":
                p = [(q.x, q.y + dy) for q in ezdxf.path.make_path(e).flattening(0.05)]
                u[lage] = Polygon(p).buffer(0)
    return u


def lies(pfad):
    inst, reihe = {"reihen": {}}, None
    for z in open(pfad, encoding="utf-8"):
        z = z.split("#")[0].strip()
        if not z:
            continue
        m = re.match(r"\[\s*reihe\s+(\d+)\s*\]", z, re.I)
        if m:
            reihe = int(m.group(1)); inst["reihen"][reihe] = {}; continue
        k, v = [s.strip() for s in z.split("=", 1)]
        ziel = inst if reihe is None else inst["reihen"][reihe]
        if k == "platten" or re.fullmatch(r"platten_[LMRlmr]", k):   # 08.12.: auch je Chor
            ziel[k if k == "platten" else "platten_" + k[-1].upper()] = [float(x) for x in v.replace(",", " ").split()]
        else:
            try: ziel[k] = float(v)
            except ValueError: ziel[k] = v
    inst["choerig"] = int(inst.get("choerig", 3))
    if "klappenteilung" not in inst:
        inst["klappenteilung"] = inst["knopfabstand"] if inst["choerig"] == 2 else 26.25
    return inst


def erzeuge(inst):
    ch, T = inst["choerig"], inst["klappenteilung"]
    out = {"name": inst.get("name", ""), "choerig": ch, "reihen": {}, "knopfabstand": float(inst["knopfabstand"])}
    out["klappenteilung"] = float(T)
    loch3, kammer3 = LOCH_3, KAMMER_3 * float(T) / 26.25          # Kammerteilung im Tripel = Teilung / 3
    out["register_art"] = str(inst.get("register_art", "doppel"))   # 17.12.: doppel (6 Register) oder zwei (4 Register)
    zwei = _os.environ.get("SCHIEBER") == "1" and ch == 3 and out["register_art"] == "zwei"
    if _os.environ.get("SCHIEBER") == "1" and ch == 3:
        import registerschieber as _rs
        _h, _d = _rs.lochmass(float(T))
        loch3 = {"unten": [(0, 8.5), (-_d, -4.5), (_d, -4.5)], "oben": [(0, -8.5), (-_d, 4.5), (_d, 4.5)]}
        out["loch_breite"] = _h
    if "streck_x" in inst: out["streck_x"] = float(inst["streck_x"])
    out["verdeck_muster"] = str(inst.get("verdeck_muster", "keines"))
    for k_ in ("boden_dxf",):
        if k_ in inst: out[k_] = str(inst[k_])
    out["griffstock"] = str(inst.get("griffstock", ""))   # 20.11.: "traditionell" = Holzhebel auf zwei durchgehenden Achsen
    for k_ in ("verdeck_hoehe", "verdeck_leiste", "griffstock_achsen", "front_engel", "verdeck_blech", "eckverzierung", "griffstock_hoehe", "griffstock_ende_dxf", "griffstock_schnitt_u", "griffstock_ausnehmung", "verdeck_blech_hinten", "griffstock_ausschnitt_rand", "bezug_x"):
        if k_ in inst: out[k_] = str(inst[k_])
    out["griffstock_schnitt"] = str(inst.get("griffstock_schnitt", ""))   # 29.11.: eigener Griffstock-Schnitt (Strasser: muster/strasser_griffstock.dxf)
    out["griffstock_ende"] = str(inst.get("griffstock_ende", ""))   # 22.11.: "ital" = Endform links/rechts nach ital.df.dxf (LAYER8)
    out["feder"] = str(inst.get("feder", ""))        # Drehfedern an den Achsen: "" = keine, "alle", oder Hebelname z. B. Hebel_R1_07
    out["kammer_breite"] = float(inst.get("kammer_breite", 15.0))     # nur 2-choerig (3-choerig: Regeln nach Jakob)
    out["kammer_tiefe"] = float(inst.get("kammer_tiefe", 9.5))
    for r, R in sorted(inst["reihen"].items()):
        n = len(R["platten"])
        unten = str(R.get("erste", "unten")) == "unten"
        seite = str(R.get("kammer", "h"))
        kl, lo, ka = [], [], []
        chor_L = {c: R.get("platten_" + c, R["platten"]) for c in "LMR"}   # 08.12.: Plattenlaenge je Chor (Standard alle gleich)
        for c, w in chor_L.items():
            if len(w) != n: raise ValueError(f"Reihe {r}: platten_{c} hat {len(w)} Werte, die Reihe hat {n} Klappen")
        for i in range(n):
            x = R["klappe_x0"] + i * T
            L = R["platten"][i]
            if ch == 3:
                lage = "unten" if (i % 2 == 0) == unten else "oben"
                y = R["klappe_y"] + (-ZICK if lage == "unten" else ZICK)
                kl.append({"x": x, "y": y, "lage": lage, "L": max(chor_L[c][i] for c in "LMR")})
                lo += [(x + a, y + b) for a, b in loch3[lage]]
                choere = "LMR"
                if zwei:                                                  # 17.12.: Variante zwei - Zuordnung wechselt je Tripel
                    import registerschieber as _rs
                    choere = "".join(_rs.chor_zwei(lage))
                for j, d in enumerate((-kammer3, 0.0, kammer3)):
                    s = seite if (3 * i + j) % 2 == 0 else ("v" if seite == "h" else "h")
                    ka.append({"x": x + d, "seite": s, "L": chor_L[choere[j]][i], "klappe": i, "chor": choere[j]})
            else:
                y = R["klappe_y"]
                kl.append({"x": x, "y": y, "lage": "-", "L": L})
                lo += [(x + a, y + b) for a, b in LOCH_2]
                ka += [{"x": x, "seite": "v", "L": L, "klappe": i},
                       {"x": x, "seite": "h", "L": L, "klappe": i}]
        kn = [R["knopf_x0"] + j * inst["knopfabstand"] for j in range(int(R.get("knoepfe", n)))]
        out["reihen"][r] = {"klappen": kl, "loecher": lo, "kammern": ka, "knoepfe": kn,
                            "extra": int(R.get("extra", 0)), "knopf_ab": int(R.get("knopf_ab", 1)),
                            "ton": str(R.get("ton", "R%d" % r)), "neigung": float(R.get("neigung", 0.0)),
                            "knopf_versatz": float(R.get("knopf_versatz", 0.0))}
    # Gehaeuse
    h = KLAPPE_HALB[ch] * (float(T) / 26.25 if ch == 3 else 1.0)   # 3-choerig: Klappen mit der Teilung schmaeler
    xmin = min(k["x"] for R in out["reihen"].values() for k in R["klappen"]) - h
    xmax = max(k["x"] for R in out["reihen"].values() for k in R["klappen"]) + h
    # Verdeckstuetzen innen an den Seitenwaenden (Mitte 16,55 vom Rand, Platte 3 mm, Fussplatten bei Y 90,8-101,8 und
    # 119,8-130,8 bis Z -8 = Hoehe der Klappen, Sechskantkoepfe der Fussschrauben bei Y 93,3 / 128,3): Klappenumriss
    # (aus boden.dxf) gegen diese Hindernisse pruefen und den Rand so weit vergroessern, dass 0,5 mm Luft bleibt.
    ST_X, LUFT = 16.55, 0.5
    st_l = st_r = None
    try:
        from shapely.geometry import Polygon, box as sbox, Point
        from shapely.ops import unary_union
        from shapely import affinity
        hind = unary_union([sbox(-1.5, 90.8, 1.5, 101.8), sbox(-1.5, 119.8, 1.5, 130.8),
                            Point(0, 93.31).buffer(2.9), Point(0, 128.31).buffer(2.9)]).buffer(LUFT)
        umr = _klappen_umrisse()
        kp = [affinity.translate(umr.get(k["lage"], umr.get("-")), k["x"], k["y"])
              for R in out["reihen"].values() for k in R["klappen"]]
        kp = unary_union([q for q in kp if q is not None])
        def frei(t): return not kp.intersects(affinity.translate(hind, t, 0))
        def suche(a, b):                  # kleinstes/groesstes t zwischen a (frei) und b (belegt)
            for _ in range(40):
                m = (a + b) / 2
                if frei(m): a = m
                else: b = m
            return a
        xs = [k["x"] for R in out["reihen"].values() for k in R["klappen"]]
        xr, xl = max(xs) + 60, min(xs) - 60
        if not frei(xr) or not frei(xl): raise ValueError("Suchbereich")
        st_r = suche(xr, max(xs) - 60) if not frei(max(xs) - 60) else None    # Stuetzenmitte rechts mindestens hier
        st_l = suche(xl, min(xs) + 60) if not frei(min(xs) + 60) else None    # Stuetzenmitte links hoechstens hier
    except Exception as ex_:
        print("Hinweis: Stuetzenpruefung nicht moeglich:", ex_)
    rand = float(inst.get("rand", 17.5))
    rl = float(inst.get("rand_links", rand)); rr = float(inst.get("rand_rechts", rand))
    if str(inst.get("gehaeuse_x", "auto")) == "auto":
        verschub = rl - xmin
        if st_l is not None: verschub = max(verschub, ST_X - st_l)            # linke Stuetze liegt bei X 16,55
        if st_r is not None: rr = max(rr, st_r + ST_X - xmax)                 # rechte Stuetze bei L - 16,55
        rl = verschub + xmin
        for R in out["reihen"].values():
            for k in R["klappen"]: k["x"] += verschub
            for k in R["kammern"]: k["x"] += verschub
            R["loecher"] = [(x + verschub, y) for x, y in R["loecher"]]
            R["knoepfe"] = [x + verschub for x in R["knoepfe"]]
        out["gehaeuse_x"] = xmax - xmin + rl + rr
        out["verschub"] = verschub
    else:
        out["gehaeuse_x"] = float(inst["gehaeuse_x"])
        out["verschub"] = 0.0
        out["rand_links"], out["rand_rechts"] = xmin, out["gehaeuse_x"] - xmax
        if xmin < 0 or xmax > out["gehaeuse_x"]:
            print("WARNUNG: Klappen ragen ueber das Gehaeuse", xmin, xmax)
        if st_l is not None and st_l < ST_X: print("WARNUNG: Klappe links an der Verdeckstuetze")
        if st_r is not None and st_r > out["gehaeuse_x"] - ST_X: print("WARNUNG: Klappe rechts an der Verdeckstuetze")
    # 28.11.2026 (Johann): Registerschieber - Klappen nicht mittig, sondern so, dass der Einbau moeglichst kurz wird:
    # links (kleines X) die B-Laschen samt Weg, rechts die Endbloecke von A samt Weg, je 0,5 mm Luft zur Rahmen-Innenwand
    if _os.environ.get("SCHIEBER") == "1" and ch == 3:
        import registerschieber as _rs
        RI_, LUFT_ = 4.5, 0.5                     # Rahmen-Innenkante ab Bodenkante (D_RAHMEN 5,5 - 1)
        _x0, _x1 = _rs.bedarf_zwei(out) if _rs.art(out) == "zwei" else _rs.bedarf(out)
        _d = RI_ + LUFT_ - _x0
        for R in out["reihen"].values():
            for k in R["klappen"]: k["x"] += _d
            for k in R["kammern"]: k["x"] += _d
            R["loecher"] = [(x + _d, y) for x, y in R["loecher"]]
            R["knoepfe"] = [x + _d for x in R["knoepfe"]]
        out["verschub"] = out.get("verschub", 0.0) + _d
        out["gehaeuse_x"] = round(_x1 + _d + LUFT_ + RI_ + 0.049, 1)
        print("   Registerschieber: Klappen um %+.2f mm verschoben, Gehaeuse %.1f mm (kuerzester Einbau)" % (_d, out["gehaeuse_x"]))
        # 18.12.2026 (Johann): stossen Klappen an eine Verdeckstuetze, wird nur das Verdeck symmetrisch verlaengert (beide
        # Enden gleich viel) und die Stuetzen wandern mit den Seitenwaenden nach aussen - das Gehaeuse bleibt
        try:
            kp_ = unary_union([q for q in (affinity.translate(umr.get(k["lage"], umr.get("-")), k["x"], k["y"])
                                           for R in out["reihen"].values() for k in R["klappen"]) if q is not None])
            def _bed(xst, sg):
                t_ = 0.0
                while kp_.intersects(affinity.translate(hind, xst + sg * t_, 0)) and t_ < 40: t_ += 0.05   # hind hat schon 0,5 Luft
                return t_
            _eh = max(_bed(ST_X, -1), _bed(out["gehaeuse_x"] - ST_X, 1))
            if _eh > 0:
                import math as _m; _eh = _m.ceil(_eh * 20) / 20.0
                out["verdeck_verl"] = _eh
                print("   Registerschieber: Klappen an der Verdeckstuetze - Verdeck je Ende %.2f mm laenger, Stuetzen mit nach aussen (Gehaeuse bleibt %.1f mm)" % (_eh, out["gehaeuse_x"]))
        except Exception as ex_:
            print("   ACHTUNG: Stuetzenpruefung Registerschieber nicht moeglich:", ex_)
    # 27.11.2026 (Johann): gemeinsames Aussenmass mit dem Bassteil - laengeres Gehaeuse durch Leerraum zwischen
    # Aussenwand und Einbau, je zur Haelfte an beiden Enden (gehaeuse_min = gewuenschte Laenge, fertig)
    _gmin = inst.get("gehaeuse_min")
    if _gmin not in (None, "", "auto") and float(_gmin) > out["gehaeuse_x"] + 1e-6:
        _e = float(_gmin) - out["gehaeuse_x"]
        for R in out["reihen"].values():
            for k in R["klappen"]: k["x"] += _e / 2
            for k in R["kammern"]: k["x"] += _e / 2
            R["loecher"] = [(x + _e / 2, y) for x, y in R["loecher"]]
            R["knoepfe"] = [x + _e / 2 for x in R["knoepfe"]]
        out["verschub"] = out.get("verschub", 0.0) + _e / 2
        for _s in ("rand_links", "rand_rechts"):
            if _s in out: out[_s] += _e / 2
        print("   Gehaeuse auf %.1f mm verlaengert (je %.1f mm Leerraum an den Enden)" % (float(_gmin), _e / 2))
        out["gehaeuse_x"] = float(_gmin)
    # 22.11.2026 (Johann): Griffstock/Knopfpyramide immer mittig am Korpus, abhaengig von der konfigurierten Knopfanzahl
    # (wirksame Knopf-X inkl. Knopfversatz; Klappen bleiben, wo sie sind)
    _kx = [x + R["knopf_versatz"] for R in out["reihen"].values() for x in R["knoepfe"][R["knopf_ab"] - 1:]]   # nur benutzte Plaetze
    _dm = out["gehaeuse_x"] / 2 - (min(_kx) + max(_kx)) / 2
    if abs(_dm) > 0.01:
        for R in out["reihen"].values(): R["knoepfe"] = [x + _dm for x in R["knoepfe"]]
        print("   Knopfpyramide mittig am Korpus: um %+.2f mm verschoben" % _dm)
    return out


if __name__ == "__main__":
    inst = lies(sys.argv[1])
    g = erzeuge(inst)
    print(g["name"], "%d-choerig" % g["choerig"], "Gehaeuse X %.2f" % g["gehaeuse_x"])
    for r, R in g["reihen"].items():
        print(" Reihe %d: %d Knoepfe, %d Klappen, %d Loecher, %d Kammern"
              % (r, len(R["knoepfe"]), len(R["klappen"]), len(R["loecher"]), len(R["kammern"])))
    if len(sys.argv) > 2:
        json.dump(g, open(sys.argv[2], "w"), indent=1)
