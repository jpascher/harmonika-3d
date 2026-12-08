# Tastenliste aus der Auswahl auf der Webseite zusammensetzen (Johann 26.11.2026)
#   instrument : markus (3-choerig) | marie (2-choerig) | strasser (3-reihig 33, 2-choerig, fest: traditionell, 20 mm)
#                | register (Markus 50 mit Registerschiebern, fest: Standard-Griffstock, 20 mm) - 30.11.2026
#   griffstock : standard | traditionell | kugellager | kolben | kolben12 | winkel | winkel_ital
#   knoepfe    : 44 46 48 50 52 54 (nur Markus; die Reihen kommen aus tastenliste_markus<N>_winkel.txt)
#   abstand    : Knopfabstand 18 | 19 | 20 mm (Hebelteilung 9 / 9,5 / 10) fuer alle Griffstoecke und beide Instrumente
#                (Johann 26.11.2026). Alte Angabe als Hebelteilung 9 / 10 wird noch verstanden (x 2).
#                Bei Marie (2-choerig) ist die Klappenteilung = Knopfabstand, das Gehaeuse waechst/schrumpft mit.
#   laenge     : optional Gehaeuselaenge (fertig, mm) - wie der Bassteil; laenger als noetig = Leerraum je zur Haelfte
#                an den Enden (instrument.py: gehaeuse_min); kuerzer als die Knopfzahl verlangt geht nicht
#   endform    : optional Endform des Griffstocks links/rechts: "" bzw. "gerade" (wie gezeichnet) | "ital" (geschwungen nach
#                ital.df.dxf, wie beim Winkel-Griffstock mit anderer Endform) - 30.11.2026 fuer alle Griffstoecke ausser Strasser
#   platten    : optional eigene Stimmplattenlaengen je Reihe, z. B. "R1: 32 33 34 ...; R3: 27 29 ..."
#                08.12.2026: je Chor eigene Laengen (3-choerig, z. B. Oktavchor): "R1 M: 22 23 ..." (L, M oder R); ohne Buchstabe alle drei
#                (genau so viele Werte wie die Reihe Klappen hat; nicht genannte Reihen bleiben wie gezeichnet)
# Unzulaessige Kombinationen werden sofort mit einer klaren Meldung abgelehnt (pruefe()).
# Grundlage sind die vorhandenen, geprueften Tastenlisten in diskant/disk; neu kombiniert werden nur Kopf (Griffstock,
# Teilung, Knopfversatz) und Reihen (Knopfzahl, Klappen, Platten). Die Knopfpyramide richtet instrument.py selbst mittig aus.
import os, re

DISK = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "diskant", "disk")
GRIFFSTOECKE = ("standard", "traditionell", "kugellager", "kolben", "kolben12", "winkel", "winkel_ital")
ABSTAENDE = (18, 19, 20)
# bereits gerechnet und angesehen (alles andere rechnet, ist aber neu -> Hinweis im Protokoll);
# 26.11.: Markus standard 19 (gleiche Kollisionsliste wie 20) und Markus winkel 19 (nur Bauteil-Beruehrungen) gerechnet
GEPRUEFT = {("markus", g, a) for g in ("standard", "traditionell", "kugellager") for a in (18, 20)} | \
           {("markus", "winkel", 20), ("markus", "winkel_ital", 20), ("marie", "winkel", 20)} | \
           {("markus", "standard", 19), ("markus", "winkel", 19)} | \
           {("marie", g, 19) for g in ("standard", "traditionell", "kugellager", "kolben", "kolben12")}
KNOEPFE_ERLAUBT = {"winkel": (44, 46, 48, 50, 52, 54), "winkel_ital": (44, 46, 48, 50, 52, 54),
                   "standard": (44, 46, 48, 50, 52, 54)}   # sonst nur 50: Kugellager scheitert an den POM-Stuetzen (26.11.)
PLATTE_MIN, PLATTE_MAX = 15.0, 100.0
MARIE = {"standard": "marie", "traditionell": "marie_trad", "kugellager": "marie_kugel", "kolben": "marie_kolben",
         "kolben12": "marie_kolben12", "winkel": "marie_winkel"}

def lies(name):
    return open(os.path.join(DISK, f"tastenliste_{name}.txt"), encoding="utf-8").read().splitlines()

def teile(zeilen):
    """Kopfzeilen und Reihenbloecke {nr: [zeilen]}"""
    kopf, reihen, akt = [], {}, None
    for z in zeilen:
        m = re.match(r"\s*\[reihe\s+(\d+)\]", z)
        if m: akt = int(m.group(1)); reihen[akt] = [z]; continue
        (reihen[akt] if akt else kopf).append(z)
    return kopf, reihen

def setze(zeilen, schluessel, wert, oben=False):
    """Wert setzen (oder entfernen mit wert=None); neu eingefuegt nach 'choerig'/'knopfabstand' bzw. (oben) nach der Blockzeile"""
    rx = re.compile(rf"^\s*{schluessel}\s*=")
    neu = [z for z in zeilen if not rx.match(z)]
    if wert is None: return neu
    pos = 1 if oben else next((i + 1 for i, z in enumerate(neu) if re.match(r"^\s*(choerig|knopfabstand)\s*=", z)), len(neu))
    neu.insert(pos, f"{schluessel:<14} = {wert}")
    return neu

def wert(zeilen, schluessel):
    for z in zeilen:
        m = re.match(rf"^\s*{schluessel}\s*=\s*([^#]*)", z)
        if m: return m.group(1).strip()
    return None

# 08.12.2026 (Johann): Registermodell - Reihen cis / fis / H / E (vorher B / Es / As / Des), Werte von links (hohe Toene) nach rechts;
# L und R (Tremolo, gleiche Tonhoehe) gleich lang = "platten", M (Einzelloch, Schieber A) = Oktave, kuerzer = "platten_M"
REGISTER_PLATTEN = {
    (1, ""):  [29, 31, 32, 35, 37, 39, 43, 45, 47, 49, 49, 37, 37],   (1, "M"): [20, 23, 26, 27, 29, 31, 35, 37, 39, 43, 45, 29, 29],
    (2, ""):  [43, 49, 48, 47, 43, 40, 39, 36, 34, 32, 29, 27, 26][::-1],
    (2, "M"): [35, 43, 40, 39, 35, 32, 31, 27, 26, 26, 22, 20, 19][::-1],
    (3, ""):  [26, 26, 29, 31, 32, 35, 37, 40, 44, 45, 48, 49],       (3, "M"): [19, 19, 21, 22, 26, 27, 29, 32, 35, 37, 40, 43],
    (4, ""):  [29, 23, 26, 27, 29, 32, 35, 37, 40, 43, 44, 47],       (4, "M"): [20, 19, 19, 22, 22, 26, 26, 29, 32, 35, 37, 39]}
REGISTER_TOENE = {1: "cis", 2: "fis", 3: "H", 4: "E"}

def lies_platten(text):
    """'R1: 32 33; R3: 27 29; R1 M: 22 23' -> {(1, ''): [32.0, 33.0], (3, ''): [27.0, 29.0], (1, 'M'): [22.0, 23.0]}"""
    erg = {}
    for teil in re.split(r"[;\n]", text or ""):
        teil = teil.strip()
        if not teil: continue
        m = re.match(r"^[Rr](?:eihe)?\s*(\d)\s*([LMRlmr]?)\s*[:=]\s*(.+)$", teil)
        if not m: raise SystemExit(f"Plattenlaengen: '{teil}' nicht verstanden - Form 'R1: 32 33 34 ...; R2: ...' bzw. je Chor 'R1 M: ...'")
        try: werte = [float(v.replace(",", ".")) for v in m.group(3).split()]
        except ValueError: raise SystemExit(f"Plattenlaengen Reihe {m.group(1)}: nur Zahlen in mm, getrennt durch Leerzeichen")
        erg[(int(m.group(1)), m.group(2).upper())] = werte
    return erg

def abstand_mm(wert_):
    """Knopfabstand in mm; alte Angabe als Hebelteilung (<= 10) wird verdoppelt"""
    a_ = float(str(wert_).replace(",", "."))
    if a_ <= 10: a_ *= 2
    if a_ not in ABSTAENDE:
        raise SystemExit(f"Knopfabstand {a_:g} mm geht nicht - moeglich: {', '.join(map(str, ABSTAENDE))} mm")
    return int(a_)

def pruefe(instrument, griffstock, knoepfe, abstand=20):
    """unzulaessige Auswahl sofort ablehnen"""
    if instrument == "strasser":                             # 30.11.2026: nur Plattenlaengen waehlbar
        if griffstock != "traditionell" or int(knoepfe) not in (33, 36) or abstand_mm(abstand) != 20:
            raise SystemExit("Strasser dreireihig gibt es nur mit traditionellem Griffstock, 33 oder 36 Knoepfen und 20 mm Knopfabstand")
        return
    if instrument == "register":
        if (griffstock, int(knoepfe), abstand_mm(abstand)) != ("standard", 50, 20):
            raise SystemExit("Die Registervariante gibt es nur mit Standard-Griffstock, 50 Knoepfen und 20 mm Knopfabstand")
        return
    if instrument not in ("markus", "marie"): raise SystemExit("Instrument muss markus, marie, strasser oder register sein")
    if griffstock not in GRIFFSTOECKE: raise SystemExit(f"unbekannter Griffstock {griffstock}")
    abstand_mm(abstand)
    if instrument == "marie":
        if griffstock not in MARIE: raise SystemExit(f"Marie gibt es nicht mit Griffstock {griffstock} (moeglich: {', '.join(MARIE)})")
        return
    erlaubt = KNOEPFE_ERLAUBT.get(griffstock, (50,))
    if knoepfe not in erlaubt:
        raise SystemExit(f"Griffstock {griffstock}: {knoepfe} Knoepfe gehen derzeit nicht - moeglich: {', '.join(map(str, erlaubt))}. "
                         "Andere Knopfzahlen gibt es bisher nur mit Winkel- und Standard-Griffstock.")

def skaliere(zeilen, a):
    """Knopfabstand auf a setzen: Reihenabstaende der Pyramide (knopf_x0 relativ zu Reihe 1) und Knopfversatz
    wachsen mit der Teilung mit; die absolute Lage richtet instrument.py mittig aus"""
    kopf, reihen = teile(zeilen)
    alt = float(wert(kopf, "knopfabstand"))
    if abs(alt - a) < 1e-9: return zeilen
    f = a / alt
    kopf = [(f"knopfabstand   = {a:g}   # Auswahl Webseite (gezeichnet {alt:g} mm)" if re.match(r"^\s*knopfabstand\s*=", z) else z) for z in kopf]
    x01 = float(wert(reihen[min(reihen)], "knopf_x0"))
    for nr, blk in reihen.items():
        neu = []
        for z in blk:
            m = re.match(r"^\s*(knopf_x0|knopf_versatz)\s*=\s*([-0-9.]+)", z)
            if m:
                v = float(m.group(2))
                v = x01 + (v - x01) * f if m.group(1) == "knopf_x0" else v * f
                z = f"{m.group(1):<9} = {v:.2f}   # auf {a:g} mm Knopfabstand umgerechnet"
            neu.append(z)
        reihen[nr] = neu
    return kopf + [z for nr in sorted(reihen) for z in reihen[nr]]

def gehaeuse_laenge(pfad):
    """Gehaeuselaenge, die instrument.py fuer eine Tastenliste ergibt (ohne gehaeuse_min)"""
    import sys, io, contextlib
    sys.path.insert(0, DISK); import instrument as _ins
    inst = _ins.lies(pfad); inst.pop("gehaeuse_min", None)
    with contextlib.redirect_stdout(io.StringIO()): g = _ins.erzeuge(inst)
    return round(g["gehaeuse_x"], 1)

def baue(instrument, griffstock, knoepfe, abstand, ziel, platten="", laenge="", endform=""):
    """schreibt die Tastenliste nach ziel und gibt (pfad, name, hinweise) zurueck"""
    hinweise = []
    knoepfe, a = int(knoepfe), abstand_mm(abstand)
    pruefe(instrument, griffstock, knoepfe, a)
    eigene = lies_platten(platten)
    register = instrument == "register"
    if register:                                              # 08.12.2026 (Johann): Stimmung cis/fis/H/E, L+R Tremolo gleich lang, M = Oktave (kuerzer)
        eigene = {**REGISTER_PLATTEN, **eigene}               # eigene Eingabe ueberschreibt je Reihe/Chor
    if instrument == "register": instrument = "markus"       # Registerschieber setzt erzeuge_ci.py (SCHIEBER=1) dazu
    if instrument == "strasser":
        k_ = 36 if int(knoepfe) == 36 else 33                  # 30.11.2026: auch 36 Knoepfe (Gehaeuse 320)
        name = f"Strasser{k_}_traditionell"; zeilen = setze(lies(f"strasser{k_}_trad"), "name", name)
    elif instrument == "marie":
        if griffstock not in MARIE: raise SystemExit(f"Marie gibt es nicht mit Griffstock {griffstock}")
        if knoepfe != 50: hinweise.append("Knopfzahl gilt nur fuer Markus; Marie mit ihrer gezeichneten Knopfzahl gerechnet.")
        zeilen = lies(MARIE[griffstock]); name = f"Marie_{griffstock}_{a}mm"
        zeilen = setze(skaliere(zeilen, a), "name", name)
    elif instrument == "markus":
        if griffstock.startswith("winkel"):
            quelle = "markus_winkel_ital" if griffstock == "winkel_ital" else "markus_winkel"
        else:
            basis = {"standard": "std", "traditionell": "trad", "kugellager": "kugel", "kolben": "std", "kolben12": "std"}[griffstock]
            quelle = f"markus_{basis}_10mm"                   # Grundlage 20 mm, skaliert auf den gewaehlten Abstand
        kopf, reihen = teile(lies(quelle))
        if griffstock in ("kolben", "kolben12"):
            kopf = setze(kopf, "griffstock", griffstock)
            hinweise.append(f"Markus mit {griffstock}-Griffstock ist eine neue Kombination (bisher nur Marie gerechnet) - Protokoll pruefen.")
        if knoepfe != 50:
            _, reihen_n = teile(lies(f"markus{knoepfe}_winkel"))
            for nr, blk in reihen_n.items():                  # Knopfversatz der Griffstockvariante uebernehmen
                kv = wert(reihen.get(nr, []), "knopf_versatz")
                reihen_n[nr] = setze(blk, "knopf_versatz", kv, oben=True) if kv else setze(blk, "knopf_versatz", None)
            reihen = reihen_n
            if griffstock == "standard": hinweise.append(f"{knoepfe} Knoepfe mit Standard-Griffstock: rechnet (Probe 46 Knoepfe am 26.11.), aber noch nicht angesehen - Protokoll pruefen.")
            kopf = setze(kopf, "gehaeuse_x", "auto")
            if not eigene: hinweise.append("Klappen der Knopfvariante mit Platzhalter-Plattenlaengen - eigene Laengen im Feld 'Plattenlaengen' eintragen.")
        name = f"Markus{knoepfe}_{griffstock}_{a}mm"
        kopf = setze(kopf, "name", name)
        zeilen = skaliere(kopf + [z for nr in sorted(reihen) for z in reihen[nr]], a)
    else:
        raise SystemExit("instrument muss markus oder marie sein")
    if instrument != "strasser" and (instrument, griffstock, a) not in GEPRUEFT:
        hinweise.append(f"{instrument.capitalize()} {griffstock} mit {a} mm Knopfabstand ist neu (noch nicht angesehen) - Protokoll und Bild pruefen.")
    if eigene:                                                # eigene Plattenlaengen einsetzen
        kopf_, reihen_ = teile(zeilen)
        for (nr, chor), werte in sorted(eigene.items()):
            if chor and instrument not in ("markus",): raise SystemExit("Plattenlaengen je Chor (L/M/R) gibt es nur beim 3-choerigen Diskant")
            if nr not in reihen_: raise SystemExit(f"Plattenlaengen: Reihe {nr} gibt es bei {name} nicht (Reihen {', '.join(map(str, sorted(reihen_)))})")
            alt = (wert(reihen_[nr], "platten") or "").split()
            if len(werte) != len(alt):
                raise SystemExit(f"Plattenlaengen Reihe {nr}: {len(werte)} Werte angegeben, die Reihe hat aber {len(alt)} Klappen "
                                 f"(gezeichnet: {' '.join(alt)})")
            schlecht = [v for v in werte if not PLATTE_MIN <= v <= PLATTE_MAX]
            if schlecht: raise SystemExit(f"Plattenlaengen Reihe {nr}: {schlecht} ausserhalb {PLATTE_MIN:g}-{PLATTE_MAX:g} mm")
            if chor:                                           # 08.12.: eigene Zeile platten_L/M/R nach der platten-Zeile
                neu_ = []
                for z in reihen_[nr]:
                    if re.match(rf"^\s*platten_{chor}\s*=", z, re.I): continue
                    neu_.append(z)
                    if re.match(r"^\s*platten\s*=", z): neu_.append(f"platten_{chor} = {' '.join(f'{v:g}' for v in werte)}   # eigene Eingabe Chor {chor}")
                reihen_[nr] = neu_
            else:
                reihen_[nr] = [(f"platten   = {' '.join(f'{v:g}' for v in werte)}   # eigene Eingabe" if re.match(r"^\s*platten\s*=", z) else z)
                               for z in reihen_[nr]]
            hinweise.append(f"Reihe {nr}{' Chor ' + chor if chor else ''}: eigene Plattenlaengen {' '.join(f'{v:g}' for v in werte)}")
        zeilen = kopf_ + [z for nr in sorted(reihen_) for z in reihen_[nr]]
    endform = (endform or "").strip().lower()
    if endform not in ("", "gerade", "ital"): raise SystemExit(f"Endform '{endform}' unbekannt (gerade oder ital)")
    if endform == "ital" and instrument == "strasser": raise SystemExit("Strasser hat seine eigene, feste Endform")
    if endform == "ital" and griffstock != "winkel_ital":   # 30.11.2026: andere (geschwungene) Endform fuer jeden Griffstock
        kopf_, reihen_ = teile(zeilen)
        kopf_ = setze(kopf_, "griffstock_ende", "ital   # Endform links/rechts nach ital.df.dxf (Auswahl Webseite)")
        name = f"{name}_Endform_ital"; kopf_ = setze(kopf_, "name", name)
        zeilen = kopf_ + [z for nr in sorted(reihen_) for z in reihen_[nr]]
        hinweise.append("Griffstock mit anderer (geschwungener) Endform - neu, Protokoll und Bild pruefen.")
    os.makedirs(os.path.dirname(os.path.abspath(ziel)), exist_ok=True)
    open(ziel, "w", encoding="utf-8").write("\n".join(zeilen) + "\n")
    if str(laenge or "").strip():                             # gemeinsames Aussenmass mit dem Bassteil
        l_ = float(str(laenge).replace(",", ".")); n_ = gehaeuse_laenge(ziel)
        if l_ < n_ - 0.05:
            raise SystemExit(f"Gehaeuselaenge {l_:g} mm: {name} braucht mindestens {n_:g} mm (Knopfzahl/Knopfabstand)")
        if l_ > n_ + 0.05:
            kopf_, reihen_ = teile(zeilen); kopf_ = setze(kopf_, "gehaeuse_min", f"{l_:g}   # gemeinsames Aussenmass (gebraucht {n_:g})")
            name = f"{name}_L{l_:g}"; kopf_ = setze(kopf_, "name", name)
            zeilen = kopf_ + [z for nr in sorted(reihen_) for z in reihen_[nr]]
            open(ziel, "w", encoding="utf-8").write("\n".join(zeilen) + "\n")
            hinweise.append(f"Gehaeuse {l_:g} mm statt {n_:g} mm: je {(l_ - n_) / 2:g} mm Leerraum an den Enden")
    return ziel, name, hinweise

if __name__ == "__main__":
    import sys
    p, n, h = baue(*sys.argv[1:5], sys.argv[5], sys.argv[6] if len(sys.argv) > 6 else "")
    print(p, n); [print("Hinweis:", x) for x in h]
