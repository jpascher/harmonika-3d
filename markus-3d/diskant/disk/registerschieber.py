# Registerschieber fuer den 3-choerigen Diskant (28.11.2026, Johann)
# Je Stimmstock zwei Schieber (Epoxy 0,5 mm) in einer Tasche unter der Sohle:
#   A (aussen): ein Zahn rechts neben jedem Einzelloch -> schaltet den Mittelchor M
#   B (innen, Steg zwischen den Lochreihen): ein Zahn rechts neben jedem Lochpaar -> waehlt L, R oder beide
# Raststellungen (gleich fuer alle Stimmstoecke, mm ab Zeichnungslage, minus = Richtung kleines X):
#   bei Teilung 26,25: A -0,5 = M offen, -11,1 = M zu;  B -10,4 = L+R, -20,9 = R zu, -31,1 = L zu -> 6 Register
#   (alle Masse folgen aus der Tripelteilung, siehe mass())
# Betaetigung (Johann): B am Ende mit kleinem X, A am Ende mit grossem X, beide Rastschlitze auf der hinteren
# Stimmstockseite (28.11.); Antrieb ueber Leiste mit Nietbolzen und Kulissenblech (registermechanik.py). Alles innerhalb des Rahmens; die Schlitze liegen in allen Rasten
# ausserhalb der Stimmstoecke (Hebel von oben). Die Klappen werden so in das Gehaeuse gesetzt, dass der Einbau
# moeglichst kurz wird (instrument.py: einbau()).
from shapely.geometry import LineString, box as sbox, Polygon
from shapely.ops import unary_union
from shapely.affinity import translate

T_SCH = 0.6                       # Schieberstaerke FR4 0,6 mm inkl. Kupfer (02.12.2026, vorher 0,5)
SW, ST = 3.0, 6.0                 # Rastschlitz Breite/Tiefe (02.12.2026: 3,0 fuer das Kugellager 681 auf dem Passstift; vorher 1,05)
C_GAP = 0.325                     # Luft an den Zahnanschlaegen in den Registern -MR und L-R
TOL = 1.0                         # Fenster um die Rasten
FREI = 1.6 + 1.0                  # halbe Schlitzbreite + Luft zum Stimmstockende (Hebel von oben)
A_BLOCK, A_SCHLITZ = 8.5, 4.25    # A: Endblock rechts (Bruecke) und Lage der Schlitzmitte darin
B_SCHLITZ = 5.0                   # B: Schlitzmitte ab Laschenende


def lochmass(p):
    """Oeffnungsbreite h und Paarabstand d (Mitte) zur Tripelteilung p: groesste Oeffnung (hoechstens 8 mm),
    bei der die Zaehne (h + 2,3 breit) zwischen Paar und naechstem Einzelloch Platz finden und an den
    Anschlaegen noch C_GAP Luft bleibt (26,25 -> 8,0; 24 -> 7,1)."""
    h = min(8.0, (p / 2 - 0.5 - 2.3 - C_GAP) / 1.25)
    h = int(h * 20 + 1e-9) / 20.0
    return h, h / 2 + 1.0


def mass(INSTR):
    p = float(INSTR.get("klappenteilung", 26.25))
    h, d = lochmass(p)
    w = h + 2.3                                   # Zahnbreite
    ca = h / 2 + 1.95 + w / 2                     # A-Zahn-Mitte rechts vom Einzelloch (Zeichnungslage)
    sc = p - 0.2                                  # B-Zahn-Mitte rechts vom Paar (Zeichnungslage)
    RA = (round((p - d) / 2 - ca, 2), round(-ca, 2))
    RB = (round((d + p) / 2 - sc, 2), round(d - sc, 2), round(-d - sc, 2))
    return dict(p=p, h=h, d=d, w=w, ca=ca, sc=sc, RA=RA, RB=RB,
                c_max=round(p + ca - w - sc, 3), stock_ende=p / 3 + 7.5 + 2.5,
                REGISTER={"LMR": (RA[0], RB[0]), "LM-": (RA[0], RB[1]), "-MR": (RA[0], RB[2]),
                          "L-R": (RA[1], RB[0]), "L--": (RA[1], RB[1]), "--R": (RA[1], RB[2])})


def stoecke(INSTR):
    out = []
    for r, R in sorted(INSTR["reihen"].items()):
        kl = R["klappen"]
        ym = sum(k["y"] + (2.0 if k["lage"] == "unten" else -2.0) for k in kl) / len(kl)
        tri = sorted((k["x"], "hi" if k["lage"] == "unten" else "lo") for k in kl)
        out.append(dict(reihe=r, ylo=ym - 6.5, yhi=ym + 6.5, tri=tri))
    return out


def _band(s, reihe, teil):
    y = s["yhi"] if reihe == "hi" else s["ylo"]
    if teil == "A": return (y - 4.9, y + 5.2) if reihe == "hi" else (y - 5.2, y + 4.9)
    return (y - 4.9, y + 5.2) if reihe == "hi" else (y - 5.05, y + 5.48)


def _erstes(G, s, r):
    x, er = s["tri"][0]
    return x - G["h"] / 2 if er == r else x - G["d"] - G["h"] / 2


def loecher(G, s):
    out, h2, d = [], G["h"] / 2, G["d"]
    for i, (x, er) in enumerate(s["tri"]):
        ye = s["ylo"] if er == "lo" else s["yhi"]; yp = s["yhi"] if er == "lo" else s["ylo"]
        out += [(i, "M", sbox(x - h2, ye - 4.9, x + h2, ye + 4.9)), (i, "L", sbox(-d + x - h2, yp - 4.9, -d + x + h2, yp + 4.9)),
                (i, "R", sbox(d + x - h2, yp - 4.9, d + x + h2, yp + 4.9))]
    return out


def umrisse(INSTR):
    G = mass(INSTR); S = stoecke(INSTR); w, RA, RB = G["w"], G["RA"], G["RB"]
    a0, b0 = G["h"] / 2 + 1.95, G["sc"] - w / 2          # Zahnanfang A bzw. B ab Tripelmitte
    # B-Lasche (alle Stoecke gleiches X): Schlitz in der rechtesten Raste noch links vom Stimmstockende
    xb_l = min(min(s["tri"][0][0] for s in S) - G["stock_ende"] - FREI - B_SCHLITZ - (max(RB) + TOL),
               min(min(_erstes(G, s, "lo") - 0.5 - (max(RB) + TOL), s["tri"][0][0] + b0) for s in S) - 10.3)
    # A-Endblock rechts (alle Stoecke gleiches X): hinter dem letzten B-Zahn beim groessten c
    xr = max(s["tri"][-1][0] for s in S) + b0 + w + G["c_max"] + 0.3
    erg = []
    for s in S:
        ylo, yhi, tri = s["ylo"], s["yhi"], s["tri"]; x0, xl = tri[0][0], tri[-1][0]
        A, B = [], []
        for x, er in tri:
            y0, y1 = _band(s, er, "A"); A.append(sbox(x + a0, y0, x + a0 + w, y1))
            pr = "hi" if er == "lo" else "lo"; y0, y1 = _band(s, pr, "B"); B.append(sbox(x + b0, y0, x + b0 + w, y1))
        A += [sbox(xr, ylo - 7.7, xr + A_BLOCK, yhi + 6.7),                                   # Bruecke/Endblock
              sbox(x0 - 2.0, yhi + 5.2, xr, yhi + 6.7), sbox(x0 - 2.0, ylo - 7.7, xr, ylo - 5.2)]  # Leisten
        # 28.11.: A-Schlitz auf der hinteren Seite (kleines Y) wie bei B, damit die Kulisse A genug Weg nach vorne hat
        Ap = unary_union(A).difference(sbox(xr + A_SCHLITZ - SW / 2, ylo - 8.5, xr + A_SCHLITZ + SW / 2, ylo - 7.7 + ST))
        B += [sbox(xb_l, ylo + 5.43, xl + b0 + w, ylo + 8.1),
              sbox(xb_l, ylo - 5.05, min(_erstes(G, s, "lo") - 0.5 - (max(RB) + TOL), x0 + b0), ylo + 8.1)]
        Bp = unary_union(B).difference(sbox(xb_l + B_SCHLITZ - SW / 2, ylo - 6.0, xb_l + B_SCHLITZ + SW / 2, ylo - 5.05 + ST))
        erg.append((s, Ap, Bp, xr + A_SCHLITZ, xb_l + B_SCHLITZ))
    return erg


def bedarf(INSTR):
    """Ueberstrichener Bereich in X (alle Rasten samt Fenster): (xmin, xmax)."""
    G = mass(INSTR); RA, RB = G["RA"], G["RB"]
    xs0, xs1 = [], []
    for s, Ap, Bp, sa, sb in umrisse(INSTR):
        xs0 += [Ap.bounds[0] + min(RA) - TOL, Bp.bounds[0] + min(RB) - TOL]
        xs1 += [Ap.bounds[2] + max(RA) + TOL, Bp.bounds[2] + max(RB) + TOL]
    return min(xs0), max(xs1)


def pruefe(INSTR, schritt=0.5):
    """Alle 6 Register in jedem Stimmstock sauber offen/zu, Wege zwischen den Rasten ohne Anstossen."""
    fehler = []; G = mass(INSTR); RA, RB, REGISTER = G["RA"], G["RB"], G["REGISTER"]
    for s, Ap, Bp, sa, sb in umrisse(INSTR):
        H = loecher(G, s)
        def zust(a, b):
            Aa, Bb = translate(Ap, a), translate(Bp, b)
            if Aa.intersection(Bb).area > 1e-6: return None
            U = unary_union([Aa, Bb]); return [h.intersection(U).area / h.area for _, _, h in H]
        for m, (a, b) in REGISTER.items():
            z = zust(a, b)
            if z is None or not all((v <= 0.001) if c in m else (v >= 0.999) for v, (_, c, _) in zip(z, H)):
                fehler.append(f"Reihe {s['reihe']} Register {m}")
        n = int(round((max(RB) - min(RB)) / schritt))
        for a in RA:
            for k in range(n + 1):
                if zust(a, min(RB) + k * schritt) is None: fehler.append(f"Reihe {s['reihe']} Weg B bei A {a}"); break
        n = int(round((max(RA) - min(RA)) / schritt))
        for b in RB:
            for k in range(n + 1):
                if zust(min(RA) + k * schritt, b) is None: fehler.append(f"Reihe {s['reihe']} Weg A bei B {b}"); break
    return fehler


def teile(INSTR, z0, xw0, xw1, _box=None):
    import cadquery as cq
    out = []; G = mass(INSTR); RA, RB = G["RA"], G["RB"]
    print(f"   Registerschieber: Tripelteilung {G['p']:g}, Oeffnungen {G['h']:g} x 9,8 (Paar +-{G['d']:g}), Zaehne {G['w']:g}; "
          f"Rasten A {RA[0]:+.2f} (M offen) / {RA[1]:+.2f} (M zu), B {RB[0]:+.2f} / {RB[1]:+.2f} / {RB[2]:+.2f}")
    for s, Ap, Bp, sa, sb in umrisse(INSTR):
        for nm, P, d in (("A", Ap, RA[0]), ("B", Bp, RB[0])):
            P = translate(P.simplify(0.001), d, 0)
            assert isinstance(P, Polygon) and not P.interiors, f"Registerschieber {nm}: Umriss nicht einfach"
            sol = cq.Workplane("XY").polyline(list(P.exterior.coords)[:-1]).close().extrude(T_SCH).translate((0, 0, z0)).val()
            out.append((f"Registerschieber_{nm}_{s['reihe']}.reihe", sol))
        x0, xl = s["tri"][0][0], s["tri"][-1][0]
        print(f"   Registerschieber Reihe {s['reihe']}: {len(s['tri'])} Tripel; Stimmstock X {x0 - G['stock_ende']:.1f}..{xl + G['stock_ende']:.1f}; "
              f"Schlitz B (unten) X {sb + min(RB):.1f}..{sb + max(RB):.1f}, Schlitz A (oben) X {sa + min(RA):.1f}..{sa + max(RA):.1f}")
    x0_, x1_ = bedarf(INSTR)
    print(f"   Registerschieber: Weg X {x0_:.1f}..{x1_:.1f}, Rahmen innen {xw0:.1f}..{xw1:.1f}")
    if x0_ < xw0 - 0.01 or x1_ > xw1 + 0.01: print("   ACHTUNG Registerschieber reichen in die Rahmenwand")
    f = pruefe(INSTR)
    print("   Registerschieber Pruefung:", "alle 6 Register in allen Stimmstoecken sauber, Wege frei" if not f else "FEHLER " + "; ".join(f))
    return out

R_FR = 0.75                       # 08.12. (Johann): Fraeser 1,5 mm -> Freistiche in den Innenecken


def freistiche(P, r=R_FR):
    """Freistiche (Dogbones) in allen Innenecken, damit der 1,5-mm-Fraeser die Ecken frei schneidet und sich
    A- und B-Schieber an den Zahnwurzeln nicht beruehren (ohne Freistiche kollidieren sie in -MR, L-R und auf den Wegen)."""
    import math
    from shapely.geometry import LineString
    from shapely.geometry.polygon import orient
    P = orient(P.simplify(0.001), 1.0); c = list(P.exterior.coords)[:-1]; n = len(c); cuts = []
    for i in range(n):
        p0, p1, p2 = c[i - 1], c[i], c[(i + 1) % n]
        if (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0]) < -1e-9:   # Innenecke
            u1 = (p0[0] - p1[0], p0[1] - p1[1]); u2 = (p2[0] - p1[0], p2[1] - p1[1])
            l1, l2 = math.hypot(*u1), math.hypot(*u2); u1 = (u1[0] / l1, u1[1] / l1); u2 = (u2[0] / l2, u2[1] / l2)
            b = (u1[0] + u2[0], u1[1] + u2[1]); lb = math.hypot(*b); b = (b[0] / lb, b[1] / lb)
            half = math.acos(max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))) / 2
            cuts.append(LineString([(p1[0] + b[0] * r, p1[1] + b[1] * r),
                                    (p1[0] + b[0] * r / math.sin(half), p1[1] + b[1] * r / math.sin(half))]).buffer(r))
    return P.difference(unary_union(cuts))


def flach(INSTR):
    """08.12.: Flachteile fuer die Fraesdaten (FR4 0,6): [(Name, Polygon mit Freistichen)] in Zeichnungslage."""
    return [(f"Registerschieber_{nm}_{s['reihe']}", freistiche(P)) for s, Ap, Bp, sa, sb in umrisse(INSTR) for nm, P in (("A", Ap), ("B", Bp))]


def pruefe_gefraest(INSTR, r=R_FR):
    """Pruefung wie pruefe(), aber mit den gefraesten Umrissen (Freistiche, Innenecken mit Fraeserradius)."""
    global umrisse
    alt = umrisse
    def gef(P): return freistiche(P, r).buffer(r, join_style=1).buffer(-r, join_style=1)
    umrisse = lambda I_: [(s, gef(Ap), gef(Bp), sa, sb) for s, Ap, Bp, sa, sb in alt(I_)]
    try: return pruefe(INSTR)
    finally: umrisse = alt


# ---------------------------------------------------------------------------------------------------------------
# 17.12.2026 (Johann): Variante "zwei" - zwei einfache Schieber je Stimmstock, einer je Lochreihe (Stockhaelfte).
# Lochbild und Tripel bleiben wie gehabt; nur die Zuordnung der Choere zu den Loechern wechselt von Tripel zu Tripel:
#   L sitzt immer im rechten Paarloch und bleibt immer offen; das linke Paarloch und das Einzelloch tragen R bzw. M,
#   abwechselnd so, dass in der oberen Reihe ("hi") nur R und in der unteren Reihe ("lo") nur M geschaltet wird.
#   Klappe unten (Einzelloch oben):  links = M, Mitte = R      Klappe oben (Einzelloch unten): links = R, Mitte = M
# Schieber = Streifen mit Fenstern (Standardschieber), zwei Rasten (zu / auf, auf = um den Hub nach -X), dazwischen
# eine feste Fuehrung von 1 mm. Betaetigung nur an einem Ende: am Ende mit den langen (hohen) Stimmplatten, grosses X;
# beide Streifen haben dort eine Lasche mit Rastschlitz auf gleichem X (Kulisse mit 8 Nuten, Rastfolge L, L+R, L+R+M, L+M).
# Register: L, L+R, L+M, L+R+M ("Oktave allein" entfaellt; R allein = L allein, M+R = L+M klingen gleich).
LUFT_2 = 0.3                      # Mindestabstand Fensterkante - fremdes Loch
STEG_2 = 0.2                      # 18.12. (Johann): keine feste Fuehrung zwischen den Schiebern noetig, nur 0,2 Luft (war 1 mm)
RAND_2 = 1.5                      # Streifen ueber die Lochreihe hinaus (aussen)
FENSTER_2 = 0.2                   # Fenster je Seite groesser als das Loch
RAND_SL_2 = 1.0                   # 18.12.: Steg aussen am geschlossenen Langloch
LASCHE_2 = 1.5                    # Material hinter dem Rastschlitz
HUB_RESERVE_2 = 0.8               # Hub ueber dem kleinsten noetigen (Rasttoleranz; 17.12. abends wieder 0,8 -> Hub 9,5, Spiel der Zugstangen)
FREI_2 = FREI + 0.5               # 17.12.: Kulisse (Nut + 1 mm Steg) und M-Leiste in Stellung auf 0,5 mm vor dem Stockende


def art(INSTR):
    return str(INSTR.get("register_art", "doppel"))


def chor_zwei(lage):
    """Chor je Kammer (links, Mitte, rechts) des Tripels in der Variante zwei."""
    return ("M", "R", "L") if lage == "unten" else ("R", "M", "L")


def mass_zwei(INSTR):
    G = mass(INSTR); p, h, d, f = G["p"], G["h"], G["d"], FENSTER_2
    lo_min = h + 2 * f + LUFT_2                           # Fenster neben dem eigenen Loch (Stellung zu)
    hi_max = p - d - h - f - LUFT_2                       # Fenster vor dem naechsten geschalteten Loch der Reihe
    hub = round(min(lo_min + HUB_RESERVE_2, (lo_min + hi_max) / 2), 2)     # kurzer Hub spart Gehaeuselaenge (380)
    G.update(hub=hub, hub_min=round(lo_min, 2), hub_max=round(hi_max, 2), R2=(0.0, -hub),
             REGISTER2={"L": (0.0, 0.0), "LR": (-hub, 0.0), "LM": (0.0, -hub), "LRM": (-hub, -hub)})
    return G


def loecher_zwei(G, s):
    """[(Tripel, Chor, Reihe, schaltbar, Polygon)] in Zeichnungslage."""
    out, h2, d = [], G["h"] / 2, G["d"]
    for i, (x, er) in enumerate(s["tri"]):
        pr = "lo" if er == "hi" else "hi"
        ye = s["yhi"] if er == "hi" else s["ylo"]; yp = s["yhi"] if pr == "hi" else s["ylo"]
        c_m = "R" if er == "hi" else "M"; c_l = "R" if pr == "hi" else "M"
        out += [(i, c_l, pr, True, sbox(-d + x - h2, yp - 4.9, -d + x + h2, yp + 4.9)),
                (i, c_m, er, True, sbox(x - h2, ye - 4.9, x + h2, ye + 4.9)),
                (i, "L", pr, False, sbox(d + x - h2, yp - 4.9, d + x + h2, yp + 4.9))]
    return out


def schlitz_zwei(INSTR):
    """Rastschlitzmitte (Stellung zu) fuer alle Stoecke gleich: in Stellung auf noch FREI hinter dem laengsten Stock."""
    G = mass_zwei(INSTR)
    return max(s["tri"][-1][0] for s in stoecke(INSTR)) + G["stock_ende"] + FREI_2 + G["hub"]


def umrisse_zwei(INSTR):
    """Standardschieber = Streifen mit Fenstern, einer je Lochreihe, dazwischen 1 mm feste Fuehrung.
    [(Stock, Streifen oben (R), Streifen unten (M), Schlitzmitte X)] in Stellung zu; auf = um G['hub'] nach -X.
    Fenster: ueber jedem geschalteten Loch um den Hub nach +X versetzt (deckt sich erst in Stellung auf),
    ueber dem L-Loch nach +X um den Hub verlaengert (in beiden Stellungen ganz offen).
    Am grossen X eine Lasche bis hinter den Rastschlitz (Breite SW, Tiefe ST von der Aussenkante)."""
    G = mass_zwei(INSTR); hub, f = G["hub"], FENSTER_2; xs = schlitz_zwei(INSTR)
    erg = []
    for s in stoecke(INSTR):
        ym = (s["ylo"] + s["yhi"]) / 2
        H = loecher_zwei(G, s); P = {}
        for band, y in (("hi", s["yhi"]), ("lo", s["ylo"])):
            y0, y1 = (ym + STEG_2 / 2, y + 4.9 + RAND_2) if band == "hi" else (y - 4.9 - RAND_2, ym - STEG_2 / 2)
            hs = [(c, sch, p_) for i, c, r, sch, p_ in H if r == band]
            xa = min(p_.bounds[0] for c, sch, p_ in hs) - 3.0
            xb = xs + SW / 2 + LASCHE_2
            fen = []
            for c, sch, p_ in hs:
                bx0, by0, bx1, by1 = p_.bounds
                if sch: fen.append(sbox(bx0 + hub - f, by0 - f, bx1 + hub + f, by1 + f))
                else:   fen.append(sbox(bx0 - f, by0 - f, bx1 + hub + f, by1 + f))
            # 18.12. (Johann): geschlossenes Langloch statt aussen offenem Schlitz (Rand 1 mm bleibt stehen)
            sl = (LineString([(xs, y1 - ST + SW / 2), (xs, y1 - RAND_SL_2 - SW / 2)]) if band == "hi" else
                  LineString([(xs, y0 + RAND_SL_2 + SW / 2), (xs, y0 + ST - SW / 2)])).buffer(SW / 2, quad_segs=12)
            P[band] = sbox(xa, y0, xb, y1).difference(unary_union(fen + [sl]))
        erg.append((s, P["hi"], P["lo"], xs))
    return erg


def pruefe_zwei(INSTR):
    """Alle 4 Register in jedem Stimmstock: geschaltete Loecher ganz zu bzw. ganz offen, L immer ganz offen."""
    fehler = []; G = mass_zwei(INSTR)
    for s, Ph, Pl, xs in umrisse_zwei(INSTR):
        H = loecher_zwei(G, s)
        for name, (a, b) in G["REGISTER2"].items():
            U = unary_union([translate(Ph, a, 0), translate(Pl, b, 0)])
            for i, c, reihe, schalt, poly in H:
                f = poly.intersection(U).area / poly.area
                soll_zu = schalt and c not in name
                if (soll_zu and f < 0.999) or (not soll_zu and f > 0.001):
                    fehler.append(f"Reihe {s['reihe']} Register {name} Tripel {i + 1} Chor {c}: {f:.2f} bedeckt")
    return fehler


def bedarf_zwei(INSTR):
    """Ueberstrichener Bereich in X: Stimmstoecke (beide Enden) bzw. Streifen, am grossen X Lasche samt Kulissennut."""
    import registermechanik as _rm
    G = mass_zwei(INSTR); xs = schlitz_zwei(INSTR)
    x0 = min(min(s["tri"][0][0] for s in stoecke(INSTR)) - G["stock_ende"],
             min(min(P.bounds[0] for P in (Ph, Pl)) for s, Ph, Pl, x_ in umrisse_zwei(INSTR)))
    x1 = max(xs + SW / 2 + LASCHE_2, xs + _rm.R_LAGER + _rm.RAND_KUL)
    return x0 - TOL, x1 + TOL


def teile_zwei(INSTR, z0, xw0, xw1, _box=None):
    import cadquery as cq
    out = []; G = mass_zwei(INSTR)
    print(f"   Registerschieber (zwei je Stock): Tripelteilung {G['p']:g}, Oeffnungen {G['h']:g} x 9,8, "
          f"Hub {G['hub']:g} nach -X (moeglich {G['hub_min']:g}..{G['hub_max']:g}); Streifen mit Fenstern, 1 mm Fuehrung dazwischen; oben schaltet R, unten M, L immer offen; Rastschlitze bei X {schlitz_zwei(INSTR):.1f}")
    for s, Ph, Pl, xs in umrisse_zwei(INSTR):
        for nm, P in (("R", Ph), ("M", Pl)):
            P = P.simplify(0.001)
            assert isinstance(P, Polygon), f"Registerschieber {nm}: Umriss nicht zusammenhaengend"
            def _w(c_): return cq.Wire.makePolygon([cq.Vector(x_, y_, 0) for x_, y_ in list(c_.coords)[:-1]], close=True)
            fl_ = cq.Face.makeFromWires(_w(P.exterior), [_w(r_) for r_ in P.interiors])
            sol = cq.Solid.extrudeLinear(fl_, cq.Vector(0, 0, T_SCH)).translate(cq.Vector(0, 0, z0))
            out.append((f"Registerschieber_{nm}_{s['reihe']}.reihe", sol))
    f = pruefe_zwei(INSTR)
    print("   Registerschieber Pruefung:", "alle 4 Register in allen Stimmstoecken sauber" if not f else "FEHLER " + "; ".join(f))
    return out


def flach_zwei(INSTR):
    return [(f"Registerschieber_{nm}_{s['reihe']}", freistiche(P)) for s, Ph, Pl, xs in umrisse_zwei(INSTR) for nm, P in (("R", Ph), ("M", Pl))]
