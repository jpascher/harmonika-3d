# POM_Fraesen (02.12.2026, Stand 18 Uhr: Langseite X, Nullpunkt rechts vorne oben, je Werkzeug getrennte Arbeitsgaenge)
# POM_Fraesen (02.12.2026): Registerschaltung - POM-Teile (Unterteile A/B, Halterungen) aus 5-mm-POM, nur von einer Seite.
# Liest C:\ACAD-DWG\0-Markus-3D\Fraesen\Register_POM\pom_liste.json + STEP-Dateien (Halterungen schon gewendet,
# Fraesseite oben). Legt ein neues Dokument an (wird NICHT gespeichert), je Teil ein Setup:
#   Rohteil 5 mm (Teil unten buendig), 1) Planen 6 mm auf Teilhoehe, 2) Adaptiv 1,5 mm alle Taschen/Nuten,
#   3) Bohren D1,5 mit dem 1,5-mm-Fraeser, 4) Aussenkontur 1,5 mm durch, mit Haltestegen.
# Werkzeugwege werden NICHT berechnet. Werkzeug-/Schnittdaten-Vorlage aus "Stimmstöcke-1-reihe-jakob".
import adsk.core, adsk.fusion, adsk.cam, traceback, json, os
ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Fraesen\\Register_POM\\"
VORBILD = "Stimmstöcke-1-reihe-jakob"
LOG = ORDNER + "pom_fraesen_log.txt"
SETUP_PAR = ["job_stockMode", "job_stockOffsetMode", "job_stockOffsetSides", "job_stockOffsetTop", "job_stockOffsetBottom"]
WZ = {"6": dict(d=6.0, lcf=25.0, body=28.0, oal=60.0, nr=6, txt="6 mm Schaftfraeser"),
      "1.5": dict(d=1.5, lcf=6.0, body=8.0, oal=38.0, nr=15, txt="1,5 mm Schaftfraeser (POM)"),
      "1.1": dict(d=1.1, lcf=6.0, body=8.0, oal=38.0, nr=11, txt="1,1 mm Bohrer (Kernloch M1,4)"),
      "2": dict(d=2.0, lcf=8.0, body=10.0, oal=38.0, nr=2, txt="2 mm Schaftfraeser"),
      "1.5s": dict(d=1.5, lcf=6.0, body=8.0, oal=38.0, nr=15, txt="1,5 mm Schaftfraeser"),
      "2.5": dict(d=2.5, lcf=17.0, body=20.0, oal=50.0, nr=25, txt="2,5 mm Schaftfraeser, 17 mm lang (Stimmstoecke)"),
      "1.2": dict(d=1.2, lcf=8.0, body=10.0, oal=38.0, nr=12, txt="1,2 mm Bohrer (Boden Sackloecher)"),   # 09.12.
      "0.95": dict(d=0.95, lcf=6.0, body=8.0, oal=38.0, nr=95, txt="0,95 mm Bohrer (Leisten D1)")}   # 08.12. (Johann)
ABSTAND = 5.0      # 02.12.: Abstand zwischen den Teilen = 2-mm-Fraeser + 1 mm Reststeg + 2-mm-Fraeser
RAND = 2.0          # 02.12.: Rohteil = Teil + Fraeserdurchmesser (2 mm) je Seite
log = []

def _suche(folder, name, tiefe=0):
    for i in range(folder.dataFiles.count):
        if folder.dataFiles.item(i).name == name: return folder.dataFiles.item(i)
    if tiefe < 4:
        for i in range(folder.dataFolders.count):
            r = _suche(folder.dataFolders.item(i), name, tiefe + 1)
            if r: return r
    return None

def _p(ps, n, e):
    try:
        q = ps.itemByName(n)
        if q is None: return False
        q.expression = e; return True
    except: return False

def _jakob(app):
    df = None
    for j in range(app.data.dataProjects.count):
        df = _suche(app.data.dataProjects.item(j).rootFolder, VORBILD)
        if df: break
    vdoc = app.documents.open(df, True); adsk.doEvents()
    vcam = adsk.cam.CAM.cast(vdoc.products.itemByProductType("CAMProductType")); vs = vcam.setups.item(0)
    spar = {n: vs.parameters.itemByName(n).expression for n in SETUP_PAR}
    wj = vs.allOperations.item(0).tool.toJson()
    vdoc.close(False); adsk.doEvents()
    return spar, wj

def _werkzeug(wj, w):
    t = adsk.cam.Tool.createFromJson(wj)
    for n, e in (("tool_diameter", "%g mm" % w["d"]), ("tool_shaftDiameter", "%g mm" % max(w["d"], 3.0)), ("tool_fluteLength", "%g mm" % w["lcf"]),
                 ("tool_bodyLength", "%g mm" % w["body"]), ("tool_overallLength", "%g mm" % w["oal"]), ("tool_number", str(w["nr"])),
                 ("tool_description", "'%s'" % w["txt"])):
        if not _p(t.parameters, n, e): log.append("Werkzeug %s: %s nicht gesetzt" % (w["txt"], n))
    return t

def _op(setup, strat, name, tool, par):
    oi = setup.operations.createInput(strat); oi.tool = tool; oi.displayName = name
    op = setup.operations.add(oi)
    for n, e in par.items():
        if not _p(op.parameters, n, e): log.append("  %s: Parameter %s nicht gesetzt" % (name, n))
    return op

def _boden(body):
    best = None
    for f in body.faces:
        try:
            pl = adsk.core.Plane.cast(f.geometry)
            if pl is None or abs(pl.normal.z) < 0.99: continue
            z = f.pointOnFace.z
            if best is None or z < best[0] - 1e-4 or (abs(z - best[0]) < 1e-4 and f.area > best[1].area): best = (z, f)
        except: pass
    return best[1] if best else None

def _loecher(koerper, d):
    r = []
    for b in koerper:
        for f in b.faces:
            cyl = adsk.core.Cylinder.cast(f.geometry)
            if cyl and abs(cyl.radius * 20 - d) < 0.05 and abs(cyl.axis.z) > 0.99: r.append(f)
    return r

def _nullpunkt(s, koerper):
    # 02.12.: Boxpunkt "top 2" = Oberkante, groesstes X, kleinstes Y (in der Draufsicht rechts unten) -> X-Wege negativ, Y-Wege positiv
    # 18.12. (Johann): Bezug ist die Rohteilecke (dort wird angetastet), nie die Ecke eines Teils - duenne Teile duerfen nie Bezug sein
    P = s.parameters
    _p(P, "wcs_orientation_mode", "'modelOrientation'")
    if not _p(P, "wcs_origin_mode", "'stockPoint'"):
        log.append("  ACHTUNG: Nullpunkt am Rohteil nicht moeglich, Modellecke verwendet"); _p(P, "wcs_origin_mode", "'modelPoint'")
    if not _p(P, "wcs_origin_boxPoint", "'top 2'"): log.append("  NULLPUNKT NICHT GESETZT")
    else:
        t = s.workCoordinateSystem.translation
        log.append("  Nullpunkt top 2 Rohteil (rechts vorne oben): %.2f %.2f %.2f" % (t.x * 10, t.y * 10, t.z * 10))

STEG = {"breite": 3.0, "hoehe": 0.8, "abstand": 40.0}   # 02.12.: Haltestege 3 mm breit, 0,8 mm hoch, etwa alle 40 mm

def _haltestege(cam):
    for s in cam.setups:
        for i in range(s.operations.count):
            op = s.operations.item(i)
            if "Aussenkontur" not in op.name: continue
            tabp = [p for p in op.parameters if "tab" in p.name.lower()]
            log.append("%s / %s: %s" % (s.name, op.name, ", ".join("%s=%s" % (p.name, p.expression) for p in tabp)))
            for n, e in (("group_tabs", "true"), ("tabShape", "'rectangular'"),
                         ("tabWidth", "%g mm" % STEG["breite"]), ("tabHeight", "%g mm" % STEG["hoehe"]),
                         ("tabPositioning", "'distance'"), ("tabDistance", "%g mm" % STEG["abstand"])):
                if any(p.name == n for p in tabp):
                    log.append("   %s -> %s" % (n, "ok" if _p(op.parameters, n, e) else "FEHLER"))
            log.append("   danach: " + ", ".join("%s=%s" % (p.name, p.expression) for p in op.parameters if "tab" in p.name.lower()))

def _dump(o, tiefe=0):
    r = []
    for n in dir(o):
        if n.startswith("_") or n in ("this", "thisown", "cast", "classType", "objectType"): continue
        try:
            v = getattr(o, n)
            if callable(v): continue
            r.append("%s=%r" % (n, v if isinstance(v, (str, int, float, bool)) else type(v).__name__))
        except: pass
    return ", ".join(r)

NC_ORDNER = ORDNER + "NC"
POST = "mach3mill"          # wie bei den Stimmstoecken (Mach3 Mill, .tap, ein Werkzeug je Datei)

def _postconfig():
    try:
        lib = adsk.cam.CAMManager.get().libraryManager.postLibrary
        q = lib.createQuery(adsk.cam.LibraryLocations.Fusion360LibraryLocation)
        q.capability = adsk.cam.PostCapabilities.Milling
        alle = q.execute()
        for c in alle:
            if "mach3" in (c.description + " " + str(getattr(c, "url", ""))).lower():
                log.append("Postprozessor: %s" % c.description); return c
        log.append("Mach3 nicht gefunden unter: " + ", ".join(c.description for c in alle)[:2000])
    except: log.append("Postbibliothek: " + traceback.format_exc().splitlines()[-1])
    return None

def _diag(app):
    cam = adsk.cam.CAM.cast(app.activeDocument.products.itemByProductType("CAMProductType"))
    for s_ in cam.setups:
        log.append("SETUP %s: " % s_.name + ", ".join("%s=%s" % (q.name, q.expression) for q in s_.parameters if q.name.startswith(("job_stock", "wcs_"))))
        try:
            t = s_.workCoordinateSystem.translation; log.append("   WCS translation %.3f %.3f %.3f" % (t.x, t.y, t.z))
        except: pass
    try:
        lib = adsk.cam.CAMManager.get().libraryManager.postLibrary
        for loc in (adsk.cam.LibraryLocations.Fusion360LibraryLocation, adsk.cam.LibraryLocations.LocalLibraryLocation, adsk.cam.LibraryLocations.CloudLibraryLocation):
            try:
                q = lib.createQuery(loc); q.capability = adsk.cam.PostCapabilities.Milling
                for c in q.execute():
                    if "mach3" in (c.description + c.vendor).lower(): log.append("POST loc %s: %s | vendor %s | %s" % (loc, c.description, c.vendor, _dump(c)))
            except: log.append("loc %s: %s" % (loc, traceback.format_exc().splitlines()[-1]))
    except: log.append("lib: " + traceback.format_exc().splitlines()[-1])
    for i in range(cam.ncPrograms.count):
        p = cam.ncPrograms.item(i)
        log.append("NCP %s:" % p.name)
        for q in p.parameters:
            if q.name.startswith("nc_program"): log.append("   %s = %s" % (q.name, q.expression))
        break
    for s in cam.setups:
        for i in range(s.operations.count):
            op = s.operations.item(i)
            if "Aussenkontur" in op.name:
                log.append("LEAD %s: " % op.name + ", ".join("%s=%s" % (q.name, q.expression) for q in op.parameters if any(k in q.name.lower() for k in ("lead", "entry", "exit", "ramp", "linking"))))
        break

_SK = {}
def _umriss_skizzen(app, s_):
    g = "B" if s_.name.startswith("Links") else "A"
    if g in _SK: return _SK[g]
    U = json.load(open(ORDNER + "pom_umriss.json", encoding="utf-8"))
    des = adsk.fusion.Design.cast(app.activeDocument.products.itemByProductType("DesignProductType")); r = []
    for k_ in range(des.rootComponent.occurrences.count):
        occ = des.rootComponent.occurrences.item(k_); comp = occ.component
        if comp.name not in U or not comp.name.startswith("Register_Fuehrungstraeger_" + g): continue
        vorh = [comp.sketches.item(q) for q in range(comp.sketches.count) if comp.sketches.item(q).name == "Umriss_POM"]
        if vorh:   # 03.12.: vorhandene Skizze nur verwenden (Loeschen/Neuanlegen im CAM-Arbeitsbereich liess Fusion abstuerzen)
            linien = [vorh[0].sketchCurves.sketchLines.item(q) for q in range(vorh[0].sketchCurves.sketchLines.count)]
            r.append((occ, linien)); log.append("  Skizze vorhanden: %s (%d Linien)" % (comp.name, len(linien))); continue
        sk = comp.sketches.add(comp.xYConstructionPlane); sk.name = "Umriss_POM"
        P_ = [adsk.core.Point3D.create(x / 10.0, y / 10.0, 0) for x, y in U[comp.name]]
        linien = []
        for a_ in range(len(P_) - 1):
            linien.append(sk.sketchCurves.sketchLines.addByTwoPoints(linien[-1].endSketchPoint if linien else P_[a_], P_[a_ + 1] if a_ < len(P_) - 2 else linien[0].startSketchPoint))
        r.append((occ, linien))
    _SK[g] = r; return r

def _nut_skizze(app, s_):
    # 03.12.: Bahnen fuer die oberen Nuten (Feder der Halterungen) als Skizze auf Nutgrund-Hoehe im Unterteil
    g = "B" if s_.name.startswith("Links") else "A"; name = "Register_Fuehrungstraeger_" + g
    N = json.load(open(ORDNER + "pom_nuten.json", encoding="utf-8"))[name]
    des = adsk.fusion.Design.cast(app.activeDocument.products.itemByProductType("DesignProductType"))
    occ = next(des.rootComponent.occurrences.item(k) for k in range(des.rootComponent.occurrences.count) if des.rootComponent.occurrences.item(k).component.name == name)
    comp = occ.component
    vorh = [comp.sketches.item(q) for q in range(comp.sketches.count) if comp.sketches.item(q).name == "Nuten_POM"]
    if vorh: sk = vorh[0]
    else:
        pi = comp.constructionPlanes.createInput(); pi.setByOffset(comp.xYConstructionPlane, adsk.core.ValueInput.createByReal(N["z"] / 10.0))
        ebene = comp.constructionPlanes.add(pi); ebene.name = "Nutgrund_POM"
        sk = comp.sketches.add(ebene); sk.name = "Nuten_POM"
        for x0, y0, x1, y1 in N["bahnen"]:
            sk.sketchCurves.sketchLines.addByTwoPoints(sk.modelToSketchSpace(adsk.core.Point3D.create(x0 / 10.0, y0 / 10.0, N["z"] / 10.0)), sk.modelToSketchSpace(adsk.core.Point3D.create(x1 / 10.0, y1 / 10.0, N["z"] / 10.0)))
    return occ, [sk.sketchCurves.sketchLines.item(q) for q in range(sk.sketchCurves.sketchLines.count)]

def _post(app):
    import time
    doc = app.activeDocument
    if not doc or not doc.name.startswith("Register_POM_Fraesen_v7"):   # 03.12.: aktuelles Fraesdokument oeffnen
        for j in range(app.data.dataProjects.count):
            df = _suche(app.data.dataProjects.item(j).rootFolder, "Register_POM_Fraesen_v7_POM4mm")
            if df: doc = app.documents.open(df, True); adsk.doEvents(); break
        doc.activate(); adsk.doEvents(); app.userInterface.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
        log.append("geoeffnet: " + doc.name)
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    for s_ in cam.setups:   # Nullpunkt am Rohteil oben rechts vorne (dort wird angetastet)
        P = s_.parameters
        log.append("  %s Rohteil relativ: %s" % (s_.name, _p(P, "job_stockMode", "'default'")))
        log.append("  %s Nullpunkt Rohteil: %s %s" % (s_.name, _p(P, "wcs_origin_mode", "'stockPoint'"), _p(P, "wcs_origin_boxPoint", "'top 2'")))
    for s_ in cam.setups:
        for i in range(s_.operations.count):
            op = s_.operations.item(i)
            if "Schruppen" in op.name or "Restmaterial" in op.name or "Aussenkontur" in op.name:
                # 03.12.: Begrenzung bzw. Kontur = nur der aeussere Umriss je Teil (Skizze aus pom_umriss.json) - die Schlitze werden
                # beim Schruppen NICHT ausgespart (Material darueber muss weg), ausgeschnitten wird nur mit T2 + Haltestegen
                try:
                    sk_l = _umriss_skizzen(app, s_)
                    kontur = "Aussenkontur" in op.name
                    if not kontur:
                        for n_, e_ in (("boundaryMode", "'selection'"), ("boundaryContainment", "'inside'"), ("boundaryOffset", "0 mm")): log.append("  %s %s: %s" % (op.name, n_, _p(op.parameters, n_, e_)))
                    bv = op.parameters.itemByName("contours" if kontur else "machiningBoundarySel").value
                    sels = bv.getCurveSelections(); sels.clear()
                    for occ, linien in sk_l:
                        ch = sels.createNewChainSelection(); ch.inputGeometry = [l_.createForAssemblyContext(occ) for l_ in linien]
                        if kontur: ch.isReverted = True   # Fraeser aussen am Umriss
                    bv.applyCurveSelections(sels); log.append("  %s: Umriss von %d Teilen" % (op.name, len(sk_l)))
                except: log.append("  Umriss %s: %s" % (op.name, traceback.format_exc()))
            if "Aussenkontur" in op.name:
                for n_, e_ in (("doLeadIn", "false"), ("doLeadOut", "false")): log.append("  %s %s: %s" % (op.name, n_, _p(op.parameters, n_, e_)))
    for s_ in cam.setups:
        ops = [s_.operations.item(i) for i in range(s_.operations.count)]
        t6 = next(o.tool for o in ops if o.name.startswith("T6")); t15 = next(o.tool for o in ops if o.name.startswith("T1,5"))
        if not any("Planen" in o.name for o in ops):
            try: _op(s_, "face", "T6 | 0 Planen Oberseite", t6, {}); log.append("  %s: Planen angelegt" % s_.name)
            except: log.append("  Planen: " + traceback.format_exc().splitlines()[-1])
        if not any("Nuten oben" in o.name for o in ops):
            try:
                occ, linien = _nut_skizze(app, s_)
                op = _op(s_, "trace", "T1,5 | 2.5 Nuten oben (Feder)", t15, {})
                log.append("  Trace-Parameter: " + ", ".join(q.name for q in op.parameters if any(k in q.name.lower() for k in ("curve", "contour", "chain", "axial", "stepdown", "depth"))))
                pn = next((n_ for n_ in ("curves", "contours", "chains") if op.parameters.itemByName(n_) is not None), None)
                bv = op.parameters.itemByName(pn).value; sels = bv.getCurveSelections(); sels.clear()
                for l_ in linien:
                    ch = sels.createNewChainSelection(); ch.inputGeometry = [l_.createForAssemblyContext(occ)]
                bv.applyCurveSelections(sels)
                for n_, e_ in (("doMultipleDepths", "true"), ("maximumStepdown", "0.4 mm"), ("axialOffset", "0 mm")): log.append("    %s: %s" % (n_, _p(op.parameters, n_, e_)))
                log.append("  %s: Nuten oben %d Bahnen" % (s_.name, len(linien)))
            except: log.append("  Nuten oben: " + traceback.format_exc())
    log.append("Dokument %s: Werkzeugwege berechnen ..." % doc.name)
    fut = cam.generateAllToolpaths(False); t0 = time.time()
    while not fut.isGenerationCompleted:
        adsk.doEvents(); time.sleep(0.5)
        if time.time() - t0 > 1800: log.append("ABBRUCH: Berechnung > 30 min"); return
    log.append("berechnet in %.0f s" % (time.time() - t0))
    for s in cam.setups:
        for i in range(s.allOperations.count):
            op = s.allOperations.item(i)
            st = "FEHLER" if op.hasError else ("Warnung" if op.hasWarning else "ok")
            log.append("  %s / %s: %s %s" % (s.name, op.name, st, (op.error if op.hasError else (op.warning if op.hasWarning else "")) or ""))
    if not os.path.isdir(NC_ORDNER): os.makedirs(NC_ORDNER)
    cps = os.path.join(cam.genericPostFolder, POST + ".cps")
    log.append("Postprozessor Mach3Mill (Artsoft): %s %s" % (cps, "vorhanden" if os.path.exists(cps) else "FEHLT"))
    for s in cam.setups:
        seite = "B_links" if s.name.startswith("Links") else "A_rechts"
        gruppen = []
        def _nr(o):
            try: return float(o.name.split("|")[1].split()[0])
            except: return 99.0
        for op in sorted([s.operations.item(i) for i in range(s.operations.count)], key=_nr):
            wz = op.name.split("|")[0].strip()
            if gruppen and gruppen[-1][0] == wz: gruppen[-1][1].append(op)
            else: gruppen.append((wz, [op]))
        for n, (wz, ops) in enumerate(gruppen, 1):
            name = "%s_%d_%s" % (seite, n, wz.replace(",", "-"))
            ziel = os.path.join(NC_ORDNER, name + ".tap")
            try:
                pin = adsk.cam.PostProcessInput.create(name, cps, NC_ORDNER, adsk.cam.PostOutputUnitOptions.MillimetersOutput)
                pin.isOpenInEditor = False
                try:   # wie bei den Stimmstock-Dateien: sichere Rueckzuege auf Sicherheitshoehe, kein G28
                    pp = adsk.core.NamedValues.create(); pp.add("safePositionMethod", adsk.core.ValueInput.createByString("clearanceHeight")); pin.postProperties = pp
                except: log.append("  postProperties: " + traceback.format_exc().splitlines()[-1])
                coll = adsk.core.ObjectCollection.create()
                for o in ops: coll.add(o)
                cam.postProcess(coll, pin)
            except: log.append("NC %s: %s" % (name, traceback.format_exc().splitlines()[-1]))
            log.append("NC %s: %s  [%s]" % (os.path.basename(ziel), "GESCHRIEBEN" if os.path.exists(ziel) else "NICHT DA", ", ".join(o.name for o in ops)))

def _info(app):
    df = None
    for j in range(app.data.dataProjects.count):
        df = _suche(app.data.dataProjects.item(j).rootFolder, VORBILD)
        if df: break
    vdoc = app.documents.open(df, True); adsk.doEvents()
    cam = adsk.cam.CAM.cast(vdoc.products.itemByProductType("CAMProductType"))
    log.append("Vorbild %s: %d Setups, %d NC-Programme" % (VORBILD, cam.setups.count, cam.ncPrograms.count))
    for i in range(cam.ncPrograms.count):
        p = cam.ncPrograms.item(i)
        log.append("NC %d: %s" % (i, _dump(p)))
        try: log.append("   post: " + _dump(p.postConfiguration))
        except: log.append("   post: " + traceback.format_exc().splitlines()[-1])
        try:
            for q in p.parameters: log.append("   %s = %s" % (q.name, q.expression))
        except: log.append("   par: " + traceback.format_exc().splitlines()[-1])
    try: log.append("genericPostFolder=%s personalPostFolder=%s" % (cam.genericPostFolder, cam.personalPostFolder))
    except: pass
    try:
        lib = adsk.cam.CAMManager.get().libraryManager.postLibrary
        log.append("postLibrary: " + _dump(lib))
    except: log.append("postLib: " + traceback.format_exc().splitlines()[-1])
    vdoc.close(False)

# ---------------- 03.12.2026 abends (Johann): Blechteile der Registermechanik, alles mit dem 2-mm-Schaftfraeser ----------------
# Je Werkstoff/Dicke eine Grundplatte (ein Setup, Nullpunkt Rohteil rechts vorne oben), darauf die Teile untereinander;
# jedes Teil hat seine eigenen Arbeitsgaenge und eine eigene NC-Datei (Teile einzeln fraesbar).
BL_ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Fraesen\\Register_Bleche\\"
BL_WZ, BL_DOC = "2", "Register_Bleche_Fraesen_03-12"   # 08.12.: Modus schieber setzt 1,5-mm-Fraeser und eigenes Dokument
BL_BESCHR = "Blechteile Registermechanik (Kulissen, Winkelhebel, Leisten, Hebel, Kurbel, Fuehrungsbuegel), alles T2"
BL_MAXZEIT = 1800                                   # 09.12.: Stimmstoecke (adaptiv) duerfen laenger rechnen
BL_ABSTAND, BL_RAND = 6.0, 3.0                     # Teil-Abstand (2 Fraeser + 2 mm Steg), Rohteilrand
# 18.12. (Johann): Vorschuebe/Zustellungen nach seinen CamBam-Fraesdaten (C:\ACAD-DWG, ca. 7500 Arbeitsgaenge ausgewertet,
#   siehe markus-3d/CAM_Vorgaben_CamBam.md): Holz 800/300, Zustellung ca. 2; Alu 2-mm-Fraeser 180/100, Blech bis 3 mm in einem Durchgang;
#   POM 800/300, Zustellung 1; FR4/Epoxy 800/300, Zustellung 2; Messing 400/300, Zustellung 0,4. Drehzahl stellt Johann an der Spindel ein.
BL_DATEN = {"Holz": dict(n=12000, f=800, fz=300, ap=2.0), "FR4": dict(n=12000, f=800, fz=300, ap=2.0), "Messing": dict(n=12000, f=400, fz=300, ap=0.4), "Alu": dict(n=12000, f=180, fz=100, ap=3.0),
            "Stahl": dict(n=8000, f=60, fz=20, ap=0.1), "POM": dict(n=12000, f=800, fz=300, ap=1.0)}   # Stahl: keine CamBam-Daten, unveraendert
BL_LISTE = "bleche_liste.json"                     # 18.12.: Variante zwei liest auch schieber_liste.json
BL_SPEICHERN = True                                # 18.12.: bei voller 10-Dokumente-Grenze nur NC schreiben, nicht speichern

def _bl_kurz(n):
    return n.replace("Register_", "").replace("Registerhebel", "Hebel")

def _bl_daten(op, mat, dicke):
    d = BL_DATEN[mat]
    for n_, e_ in (("tool_spindleSpeed", "%d rpm" % d["n"]), ("tool_feedCutting", "%d mm/min" % d["f"]), ("tool_feedEntry", "%d mm/min" % d["f"]),
                   ("tool_feedExit", "%d mm/min" % d["f"]), ("tool_feedPlunge", "%d mm/min" % d["fz"]), ("tool_feedRamp", "%d mm/min" % d["fz"])):
        _p(op.parameters, n_, e_)

def _bl_flaeche(body, oben):
    best = None
    for f in body.faces:
        pl = adsk.core.Plane.cast(f.geometry)
        if pl is None or abs(pl.normal.z) < 0.99: continue
        z = f.pointOnFace.z
        if best is None or (z > best[0] + 1e-4 if oben else z < best[0] - 1e-4): best = (z, f)
    return best[1] if best else None

BL_UNTERLAGE = 0.4   # 18.12. (Johann): Bleche im letzten Durchgang 0,4 mm in die Unterlage fraesen - Maschine nicht ganz plan (wie CamBam: Alu 2 mm auf -2,4)
HOLZ_UNTERLAGE = 1.0 # 18.12. (Johann): durchgeschnittene Holzteile 1 mm tiefer in die Unterlage

def _bl_kontur(s, name, tool, body, innen, mat, dicke):
    op = _op(s, "contour2d", name, tool, {"doMultipleDepths": "true", "maximumStepdown": "%g mm" % BL_DATEN[mat]["ap"], "bottomHeight_offset": "-%g mm" % (HOLZ_UNTERLAGE if mat == "Holz" else BL_UNTERLAGE),
                                            "doLeadIn": "false", "doLeadOut": "false"})
    _bl_daten(op, mat, dicke)
    cc = op.parameters.itemByName("contours").value; sels = cc.getCurveSelections(); sels.clear()
    f0 = _bl_flaeche(body, False)
    fc = sels.createNewFaceContourSelection(); fc.inputGeometry = [f0]
    try:
        fc.loopType = adsk.cam.LoopTypes.OnlyInsideLoops if innen else adsk.cam.LoopTypes.OnlyOutsideLoops
        fc.sideType = adsk.cam.SideTypes.AlwaysInsideSideType if innen else adsk.cam.SideTypes.AlwaysOutsideSideType
    except: log.append("  %s: Loop/Seite: %s" % (name, traceback.format_exc().splitlines()[-1]))
    cc.applyCurveSelections(sels)
    if False and not innen:   # 08.12. (Johann): Haltestege entfallen bei den Blechteilen
        for n_, e_ in (("group_tabs", "true"), ("tabShape", "'rectangular'"), ("tabWidth", "2 mm"), ("tabHeight", "%g mm" % (0.4 if dicke < 1.5 else 0.6)),
                       ("tabPositioning", "'distance'"), ("tabDistance", "30 mm")):
            _p(op.parameters, n_, e_)
    return op

def _bl_neu(app, ui):
    L = json.load(open(BL_ORDNER + BL_LISTE, encoding="utf-8"))
    spar, wj = _jakob(app)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent; im = app.importManager
    platten = {}
    for T in L["teile"]: platten.setdefault("%s %g mm" % (T["material"], T["dicke"]), []).append(T)
    # 18.12. (Johann): Reihenfolge bei mehreren Teilen aus einem Stueck - das breiteste (steifste) Teil liegt vorne an der
    # Bezugskante (Y = 0, Nullpunkt rechts vorne), schmalere dahinter; gefraest wird von hinten nach vorne, so dass jedes Teil
    # zuletzt noch am vollen Material zur Bezugskante hin haengt und die vordere Kante bis zum Schluss stehen bleibt
    for pn in platten: platten[pn].sort(key=lambda T: -T["y"])
    x0 = 0.0; teile = {}
    for pn, TT in platten.items():
        y = 0.0
        for T in TT:
            occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = T["name"]
            im.importToTarget(im.createSTEPImportOptions(BL_ORDNER + T["step"]), occ.component)
            m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(x0 / 10.0, y / 10.0, 0); occ.transform2 = m
            if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
            if T.get("nuten"):   # 08.12.: Fraeserbahnen der Rastnuten als Skizzenlinien (Teilkoordinaten, Z = Unterseite)
                sk = occ.component.sketches.add(occ.component.xYConstructionPlane); sk.name = "Rastnuten"
                T["_linien"] = [sk.sketchCurves.sketchLines.addByTwoPoints(adsk.core.Point3D.create(a / 10.0, b / 10.0, 0), adsk.core.Point3D.create(c / 10.0, d / 10.0, 0))
                                for a, b, c, d in T["nuten"]]
            y += T["y"] + BL_ABSTAND; teile.setdefault(pn, []).append((T, occ))
        x0 += max(T["x"] for T in TT) + 40.0
    app.activeViewport.fit()
    ui.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    t2_std = _werkzeug(wj, WZ[BL_WZ]); t095 = _werkzeug(wj, WZ["0.95"]); t25_ = None; t15_ = None
    for pn, TO in teile.items():
        t2 = t2_std   # 18.12.: dicke Platten (> 7 mm) mit dem langen 2,5er, FR4 mit dem 1,5er
        if max(T["dicke"] for T, o in TO) > 7.0:
            t25_ = t25_ or _werkzeug(wj, WZ["2.5"]); t2 = t25_
        elif all(T["material"] == "FR4" for T, o in TO) and BL_WZ != "1.5s":
            t15_ = t15_ or _werkzeug(wj, WZ["1.5s"]); t2 = t15_
        koerper = []
        def _sammle(o):
            for b in o.bRepBodies: koerper.append(b)
            for c in o.childOccurrences: _sammle(c)
        for T, occ in TO: _sammle(occ)
        si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = koerper; si.name = "Platte %s" % pn
        s = cam.setups.add(si)
        for n, e in spar.items(): _p(s.parameters, n, e)
        _p(s.parameters, "job_stockMode", "'default'"); _p(s.parameters, "job_stockOffsetSides", "%g mm" % BL_RAND)
        _p(s.parameters, "job_stockOffsetBottom", "0 mm"); _p(s.parameters, "job_stockOffsetTop", "0 mm")
        _nullpunkt(s, koerper)
        log.append("%s: %s" % (s.name, ", ".join("%s (%.1f x %.1f)" % (_bl_kurz(T["name"]), T["x"], T["y"]) for T, o in TO)))
        for T, occ in reversed(TO):   # 18.12.: von hinten (weg von der Bezugskante) nach vorne
            k = _bl_kurz(T["name"]); mat = T["material"]; dk = T["dicke"]
            bodies = []
            def _sb(o):
                for b in o.bRepBodies: bodies.append(b)
                for c in o.childOccurrences: _sb(c)
            _sb(occ); body = bodies[0]
            lo2 = _loecher(bodies, 2.0)
            if lo2:
                try:
                    op = _op(s, "drill", "%s | 1 Bohren D2 (%d)" % (k, len(lo2)), t2, {"drillTipThroughBottom": "true", "breakThroughDepth": "0.3 mm"})
                    _bl_daten(op, mat, dk); op.parameters.itemByName("holeFaces").value.value = lo2
                except: log.append("  %s Bohren: %s" % (k, traceback.format_exc().splitlines()[-1]))
            lo1 = _loecher(bodies, 1.0)
            if lo1:
                try:
                    # 08.12. (Johann): eigener Arbeitsgang mit 0,95-mm-Bohrer, durch, mit Spanbruch
                    op = _op(s, "drill", "%s | 2 Bohren D0,95 (%d)" % (k, len(lo1)), t095, {"drillTipThroughBottom": "true", "breakThroughDepth": "0.3 mm",
                             "cycleType": "'deep-drilling'", "incrementalDepth": "0.5 mm"})
                    _bl_daten(op, mat, dk)
                    for n_, e_ in (("tool_spindleSpeed", "10000 rpm"), ("tool_feedPlunge", "40 mm/min")): _p(op.parameters, n_, e_)
                    op.parameters.itemByName("holeFaces").value.value = lo1
                except: log.append("  %s Bohren D0,95: %s" % (k, traceback.format_exc().splitlines()[-1]))
            if T.get("_linien"):   # 08.12. (Johann): Rastnuten durchgehend, Fraeserbahn je 2 mm ueber den Rand -> Trace auf der Mittellinie
                try:
                    op = _op(s, "trace", "%s | 2b Rastnuten (%d) %.2f tief" % (k, len(T["_linien"]), T.get("taschen_tiefe", 0)), t2, {})
                    _bl_daten(op, mat, dk)
                    pn_ = [op.parameters.item(i).name for i in range(op.parameters.count)]
                    log.append("  Trace-Parameter: " + ", ".join(n_ for n_ in pn_ if any(w in n_.lower() for w in ("curve", "contour", "offset", "chain", "depth", "height"))))
                    cp = op.parameters.itemByName("curves") or op.parameters.itemByName("contours")
                    sels = cp.value.getCurveSelections(); sels.clear()
                    for l_ in T["_linien"]:
                        ch = sels.createNewChainSelection(); ch.inputGeometry = [l_]
                    cp.value.applyCurveSelections(sels)
                    if not _p(op.parameters, "axialOffset", "%g mm" % (dk - T.get("taschen_tiefe", 0))): log.append("  Rastnuten: axialOffset nicht gesetzt")
                except: log.append("  %s Rastnuten: %s" % (k, traceback.format_exc().splitlines()[-1]))
            if T.get("innenkonturen", 1):   # 08.12.: Teile ohne fraesbare Innenkontur (Leisten: nur D1 anbohren) ohne leeren Arbeitsgang
              ti_ = t2
              if T.get("wz_innen"): ti_ = _werkzeug(wj, WZ[T["wz_innen"]])   # 18.12.: schmale Durchgaenge (< 2,3 mm) mit dem 1,5er
              try: _bl_kontur(s, "%s | 3 Innenkonturen" % k, ti_, body, True, mat, dk)
              except: log.append("  %s Innen: %s" % (k, traceback.format_exc().splitlines()[-1]))
            try: _bl_kontur(s, "%s | 4 Aussenkontur" % k, (_werkzeug(wj, WZ[T["wz_aussen"]]) if T.get("wz_aussen") else t2), body, False, mat, dk)
            except: log.append("  %s Aussen: %s" % (k, traceback.format_exc().splitlines()[-1]))
    log.append("Bleche: %d Platten angelegt" % cam.setups.count)
    return doc

def _st_neu(app, ui):
    # 09.12.2026 13:42 (Johann): Stimmstoecke wie bisher aufgeklappt (Vorder-/Rueckseite flach, Aussenflaeche oben),
    # Aussenkontur NICHT fraesen, 2,5-mm-Fraeser. Arbeitsgaenge und Schnittdaten wie Jakobs Vorlage (je Seite 2x adaptiv,
    # Grenze = Aussenkontur der Bodenflaeche, Werkzeug ausserhalb, Rohteil seitlich 0). Je Stock und Seite ein Setup und eine NC-Datei.
    import glob as _gl
    TON = {"1": "cis", "2": "fis", "3": "H", "4": "E"}
    df = None
    for j in range(app.data.dataProjects.count):
        df = _suche(app.data.dataProjects.item(j).rootFolder, VORBILD)
        if df: break
    vdoc = app.documents.open(df, True); adsk.doEvents()
    vcam = adsk.cam.CAM.cast(vdoc.products.itemByProductType("CAMProductType")); vs = vcam.setups.item(0)
    spar = {n: vs.parameters.itemByName(n).expression for n in SETUP_PAR}
    SKIP = ("stock", "surface", "connectionMove", "milling_connection", "machiningBoundary", "restMaterial", "view_",
            "tool_", "holder_", "operation_", "boundary", "useSilhouette", "silhouette", "minimumSilhouette")
    opar = []
    for i in range(vs.allOperations.count):
        o = vs.allOperations.item(i); d = {}
        for k in range(o.parameters.count):
            q = o.parameters.item(k)
            if q.name.startswith(SKIP): continue
            try:
                if q.isEditable: d[q.name] = q.expression
            except: pass
        opar.append((o.strategy, d))
    o0 = vs.allOperations.item(0); wj = o0.tool.toJson()
    feeds = {n: o0.parameters.itemByName(n).expression for n in ("tool_spindleSpeed", "tool_feedCutting", "tool_feedPlunge", "tool_feedEntry", "tool_feedExit", "tool_feedRamp")}
    vdoc.close(False); adsk.doEvents()
    log.append("Vorlage %s: %s" % (VORBILD, ", ".join(st_ for st_, d_ in opar)))
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent; im = app.importManager
    teile = []
    for i, pf in enumerate(sorted(_gl.glob(BL_ORDNER + "Stimmstock_*_fraesen.step"))):
        r = os.path.basename(pf).split("_")[1][0]; kurz = "R%s_%s" % (r, TON.get(r, r))
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = "Stimmstock_" + kurz
        im.importToTarget(im.createSTEPImportOptions(pf), occ.component)
        m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(0, -12.0 * i, 0); occ.transform2 = m
        if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
        teile.append((kurz, occ)); log.append("geladen: %s -> %s" % (os.path.basename(pf), kurz))
    app.activeViewport.fit()
    ui.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    t25 = _werkzeug(wj, WZ["2.5"])
    def _alle(o):
        r_ = [(b, o.component.name, o.name) for b in o.bRepBodies]
        for c in o.childOccurrences: r_ += _alle(c)
        return r_
    for kurz, occ in teile:
        koerper = {}
        for b, cn, on in _alle(occ):
            for nm in (b.name, cn, on):
                if nm.startswith("Vorderseite"): koerper.setdefault("Vorderseite", b)
                if nm.startswith("Rueckseite"): koerper.setdefault("Rueckseite", b)
        for seite in ("Vorderseite", "Rueckseite"):
            b = koerper.get(seite)
            if b is None: log.append("%s: %s fehlt" % (kurz, seite)); continue
            si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = [b]
            si.name = "Stimmstock %s %s" % (kurz, seite); s = cam.setups.add(si)
            for n, e in spar.items(): _p(s.parameters, n, e)
            for n, e in (("job_stockMode", "'default'"), ("job_stockOffsetMode", "'simple'"), ("job_stockOffsetSides", "0 mm"),
                         ("job_programName", "'%s-%s'" % (kurz, seite))): _p(s.parameters, n, e)
            try:
                _p(s.parameters, "wcs_origin_mode", "'point'")
                s.parameters.itemByName("wcs_origin_point").value.value = [occ.component.originConstructionPoint.createForAssemblyContext(occ)]
            except:
                _p(s.parameters, "wcs_origin_mode", "'modelOrigin'"); log.append("  %s: Nullpunkt = Modellursprung" % s.name)
            boden = _boden(b)
            rand = [boden.loops.item(i).edges.item(0) for i in range(boden.loops.count) if boden.loops.item(i).isOuter]
            for k, (strat, par) in enumerate(opar):
                try:
                    op = _op(s, strat, "%s_%s | Ausraeumen %d" % (kurz, seite, k + 1), t25, {})
                    for n, e in par.items(): _p(op.parameters, n, e)
                    for n, e in feeds.items(): _p(op.parameters, n, e)
                    _p(op.parameters, "boundaryMode", "'selection'"); _p(op.parameters, "boundaryContainment", "'outside'"); _p(op.parameters, "boundaryOffset", "0 mm")
                    cc = op.parameters.itemByName("machiningBoundarySel").value; sels = cc.getCurveSelections(); sels.clear()
                    ch = sels.createNewChainSelection(); ch.inputGeometry = rand; cc.applyCurveSelections(sels)
                except: log.append("  %s %s Op %d: %s" % (kurz, seite, k + 1, traceback.format_exc().splitlines()[-1]))
    # 17.12.2026 (Johann): Keil nicht einzeln fraesen - er haengt im Fraes-STEP an der tieferen Stockseite und wird mit ihr gefraest
    log.append("Stimmstoecke: %d Setups angelegt" % cam.setups.count)
    return doc

def _boden_neu(app, ui):
    # 09.12.2026 (Johann): Diskantboden des Registermodells, 4 mm Holz, Innenseite oben (Taschen von oben), ein Setup
    L = json.load(open(BL_ORDNER + "boden_liste.json", encoding="utf-8"))
    spar, wj = _jakob(app)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent; im = app.importManager
    occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = L["teil"]
    im.importToTarget(im.createSTEPImportOptions(BL_ORDNER + L["step"]), occ.component)
    if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
    app.activeViewport.fit()
    ui.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    t25 = _werkzeug(wj, WZ["2.5"]); t15 = _werkzeug(wj, WZ["1.5s"]); t12 = _werkzeug(wj, WZ["1.2"])
    bodies = []
    def _sb(o):
        for b in o.bRepBodies: bodies.append(b)
        for c in o.childOccurrences: _sb(c)
    _sb(occ); body = bodies[0]
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = bodies
    si.name = "Platte Diskantboden Holz 4 mm"
    s = cam.setups.add(si)
    for n, e in spar.items(): _p(s.parameters, n, e)
    _p(s.parameters, "job_stockMode", "'default'"); _p(s.parameters, "job_stockOffsetSides", "%g mm" % BL_RAND)
    _p(s.parameters, "job_stockOffsetBottom", "0 mm"); _p(s.parameters, "job_stockOffsetTop", "0 mm")
    _nullpunkt(s, bodies)
    log.append("%s: %.1f x %.1f, Taschen bis %.2f tief" % (s.name, L["x"], L["y"], L["taschen_max_tiefe"]))
    k = "Boden"
    # 1: Taschen von oben als 2D-Taschen, je Tiefe ein Arbeitsgang (09.12. Mittag: 3D adaptiv rechnet viel zu lange)
    def _oben(f):
        if not adsk.core.Plane.cast(f.geometry): return False
        ok, nv = f.evaluator.getNormalAtPoint(f.pointOnFace)
        return ok and nv.z > 0.999
    ob = [f for f in body.faces if _oben(f)]; zt = max(f.pointOnFace.z for f in ob)
    tiefen = {}
    for f in ob:
        t_ = round((zt - f.pointOnFace.z) * 10.0, 2)     # cm -> mm
        if t_ > 0.05 and f.area > 0.02: tiefen.setdefault(t_, []).append(f)   # Boeden der D1,2-Sackloecher (1,1 mm2) macht der Bohrer
    for t_, ff in sorted(tiefen.items()):
        # schmal (Nuten 3 mm, Sackloch D3) -> 1,5er; nur die grossen Ausnehmungen mit dem 2,5er
        kl = min(min(f.boundingBox.maxPoint.x - f.boundingBox.minPoint.x, f.boundingBox.maxPoint.y - f.boundingBox.minPoint.y) for f in ff) * 10.0 < 5.0
        # 18.12. (Johann): schmale Nuten (Klappen-Markierung 1,6 breit) auch bei grosser Ausdehnung mit dem 1,5er: Breite ~ 2*Flaeche/Umfang
        kl = kl or min(2.0 * f.area / max(1e-9, sum(e_.length for e_ in f.edges)) for f in ff) * 10.0 < 3.0
        par = {"doMultipleDepths": "true", "maximumStepdown": "%g mm" % BL_DATEN["Holz"]["ap"],
               "useStockToLeave": "false", "radialStockToLeave": "0 mm", "axialStockToLeave": "0 mm"}   # 09.12.: sonst 0,5 mm Aufmass am Boden
        if kl: par["rampType"] = "'plunge'"                                                        # D3 zu klein fuer die Helix
        try:
            op = _op(s, "pocket2d", "%s | 1 Tasche %.2f tief (%d)" % (k, t_, len(ff)), t15 if kl else t25, par)
            if t_ == sorted(tiefen)[0]:
                log.append("  Taschen-Parameter: " + ", ".join("%s=%s" % (op.parameters.item(i).name, op.parameters.item(i).expression) for i in range(op.parameters.count)
                                                              if any(w in op.parameters.item(i).name.lower() for w in ("stock", "ramp", "bottom"))))
            _bl_daten(op, "Holz", 4.0)
            cc = op.parameters.itemByName("pockets").value; sels = cc.getCurveSelections(); sels.clear()
            for f in ff:
                ps = sels.createNewPocketSelection(); ps.inputGeometry = [f]
            cc.applyCurveSelections(sels)
        except: log.append("  Tasche %.2f: %s" % (t_, traceback.format_exc().splitlines()[-1]))
    lo12 = _loecher(bodies, 1.2)
    if lo12:
        try:   # 2: Sackloecher D1,2 (bis 0,5 ueber der Unterseite)
            op = _op(s, "drill", "%s | 2 Bohren D1,2 Sackloch (%d)" % (k, len(lo12)), t12, {"cycleType": "'deep-drilling'", "incrementalDepth": "0.5 mm"})
            _bl_daten(op, "Holz", 4.0)
            for n_, e_ in (("tool_spindleSpeed", "10000 rpm"), ("tool_feedPlunge", "60 mm/min")): _p(op.parameters, n_, e_)
            op.parameters.itemByName("holeFaces").value.value = lo12
        except: log.append("  Bohren D1,2: " + traceback.format_exc().splitlines()[-1])
    lo10 = _loecher(bodies, 1.0)
    if lo10:
        try:   # 18.12. (Johann): Bohrmarken D1 fuer die Laschenschrauben der Wellenstuetze (1 mm tief)
            t095_ = _werkzeug(wj, WZ["0.95"])
            op = _op(s, "drill", "%s | 3 Bohrmarken D1 (%d)" % (k, len(lo10)), t095_, {"cycleType": "'chip-breaking'", "incrementalDepth": "0.3 mm"})
            _bl_daten(op, "Holz", 4.0)
            for n_, e_ in (("tool_spindleSpeed", "10000 rpm"), ("tool_feedPlunge", "40 mm/min")): _p(op.parameters, n_, e_)
            op.parameters.itemByName("holeFaces").value.value = lo10
        except: log.append("  Bohrmarken D1: " + traceback.format_exc().splitlines()[-1])
    try: _bl_kontur(s, "%s | 4 Durchbrueche (Ventiloeffnungen, Bohrungen)" % k, t15, body, True, "Holz", 4.0)
    except: log.append("  Durchbrueche: " + traceback.format_exc().splitlines()[-1])
    try: _bl_kontur(s, "%s | 5 Aussenkontur" % k, t15, body, False, "Holz", 4.0)
    except: log.append("  Aussen: " + traceback.format_exc().splitlines()[-1])
    return doc

def _sohlen_neu(app, ui):
    # 09.12.2026 (Johann): Stimmstocksohlen des Registermodells, Holz 3 mm, alle vier in einem Setup, nur Oeffnungen und Aussenkontur
    L = json.load(open(BL_ORDNER + "sohlen_liste.json", encoding="utf-8"))
    spar, wj = _jakob(app)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent; im = app.importManager
    teile = []; y = 0.0
    for T in L["teile"]:
        occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = T["name"]
        im.importToTarget(im.createSTEPImportOptions(BL_ORDNER + T["step"]), occ.component)
        m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(0, y / 10.0, 0); occ.transform2 = m
        if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
        y += T["y"] + BL_ABSTAND; teile.append((T, occ))
    app.activeViewport.fit()
    ui.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    t15 = _werkzeug(wj, WZ["1.5s"])
    koerper = []
    def _sb(o, lst):
        for b in o.bRepBodies: lst.append(b)
        for c in o.childOccurrences: _sb(c, lst)
    for T, occ in teile: _sb(occ, koerper)
    si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = koerper; si.name = "Platte Sohlen Holz 3 mm"
    s = cam.setups.add(si)
    for n, e in spar.items(): _p(s.parameters, n, e)
    _p(s.parameters, "job_stockMode", "'default'"); _p(s.parameters, "job_stockOffsetSides", "%g mm" % BL_RAND)
    _p(s.parameters, "job_stockOffsetBottom", "0 mm"); _p(s.parameters, "job_stockOffsetTop", "0 mm")
    _nullpunkt(s, koerper)
    log.append("%s: %s" % (s.name, ", ".join("%s (%.0f x %.0f, %d Durchbrueche)" % (T["name"], T["x"], T["y"], T["durchbrueche"]) for T, o in teile)))
    for T, occ in reversed(teile):   # 18.12. (Johann): von hinten nach vorne, die vordere (Bezugs-)Kante bleibt bis zuletzt
        k = T["name"]; bodies = []; _sb(occ, bodies); body = bodies[0]
        # 09.12. 12:04 (Johann): bei den Sohlen nur Oeffnungen und Aussenkontur, keine Vertiefung
        try: _bl_kontur(s, "%s | 1 Durchbrueche" % k, t15, body, True, "Holz", T["dicke"])
        except: log.append("  %s Durchbrueche: %s" % (k, traceback.format_exc().splitlines()[-1]))
        try: _bl_kontur(s, "%s | 2 Aussenkontur" % k, t15, body, False, "Holz", T["dicke"])
        except: log.append("  %s Aussen: %s" % (k, traceback.format_exc().splitlines()[-1]))
    if BL_SPEICHERN:
     try:   # Johann 09.12.: die Schraeglage-Fraesdaten der ganzen Stimmstoecke sind unbrauchbar -> Fusion-Dokument loeschen
         for d_ in [app.documents.item(i) for i in range(app.documents.count)]:
             if d_ != doc and d_.name.startswith("Stimmstoecke_Register_Fraesen_09-12"): d_.close(False)
         for j in range(app.data.dataProjects.count):
             df = _suche(app.data.dataProjects.item(j).rootFolder, "Stimmstoecke_Register_Fraesen_09-12")
             if df: df.deleteMe(); log.append("geloescht: Stimmstoecke_Register_Fraesen_09-12")
     except: log.append("Loeschen Stimmstock-Dokument: " + traceback.format_exc().splitlines()[-1])
    return doc

def _bl_post(app, doc):
    import time
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    fut = cam.generateAllToolpaths(False); t0 = time.time()
    while not fut.isGenerationCompleted:
        adsk.doEvents(); time.sleep(0.5)
        if time.time() - t0 > BL_MAXZEIT: log.append("ABBRUCH: Berechnung > %d min" % (BL_MAXZEIT // 60)); return
    log.append("berechnet in %.0f s" % (time.time() - t0))
    for s in cam.setups:
        for i in range(s.allOperations.count):
            op = s.allOperations.item(i)
            st = "FEHLER" if op.hasError else ("Warnung" if op.hasWarning else "ok")
            log.append("  %s / %s: %s %s" % (s.name, op.name, st, (op.error if op.hasError else (op.warning if op.hasWarning else "")) or ""))
    nc = BL_ORDNER + "NC"
    if not os.path.isdir(nc): os.makedirs(nc)
    cps = os.path.join(cam.genericPostFolder, POST + ".cps")
    for s in cam.setups:
        pl = s.name.replace("Platte ", "").replace(" ", "").replace(",", "-")
        # 08.12.: je Teil und Werkzeug eine NC-Datei. 18.12. (Johann): in Arbeitsgang-Reihenfolge - wechselt bei einem Teil das
        # Werkzeug und kommt das erste wieder (z. B. T2 Bohren, T15 innen, T2 aussen), gibt es eine eigene Datei, damit die
        # Aussenkontur nie vor den Innenkonturen laeuft; Nummer im Namen = Fraesreihenfolge im Rohteil (01 zuerst)
        laeufe = []
        for i in range(s.operations.count):
            op = s.operations.item(i)
            try: tn = int(op.tool.parameters.itemByName("tool_number").value.value)
            except: tn = 2
            k_ = op.name.split("|")[0].strip()
            if laeufe and laeufe[-1][0] == k_ and laeufe[-1][1] == tn: laeufe[-1][2].append(op)
            else: laeufe.append((k_, tn, [op]))
        for nr_, (k, tn, ops) in enumerate(laeufe, 1):
            name = ("%s_%02d_%s_T%d" % (pl, nr_, k, tn)) if len(laeufe) > 1 else ("%s_%s_T%d" % (pl, k, tn))
            try:
                pin = adsk.cam.PostProcessInput.create(name, cps, nc, adsk.cam.PostOutputUnitOptions.MillimetersOutput); pin.isOpenInEditor = False
                try:
                    pp = adsk.core.NamedValues.create(); pp.add("safePositionMethod", adsk.core.ValueInput.createByString("clearanceHeight")); pin.postProperties = pp
                except: pass
                coll = adsk.core.ObjectCollection.create()
                for o in ops: coll.add(o)
                cam.postProcess(coll, pin)
            except: log.append("NC %s: %s" % (name, traceback.format_exc().splitlines()[-1]))
            log.append("NC %s.tap: %s  [%s]" % (name, "GESCHRIEBEN" if os.path.exists(os.path.join(nc, name + ".tap")) else "NICHT DA", ", ".join(o.name for o in ops)))
    if not BL_SPEICHERN:
        log.append("nicht gespeichert (Dokumentgrenze) - Dokument bleibt offen: %s" % BL_DOC); return
    try:
        df = None
        for j in range(app.data.dataProjects.count):
            df = _suche(app.data.dataProjects.item(j).rootFolder, "Register_POM_Fraesen_v7_POM4mm")
            if df: break
        fo = df.parentFolder if df else app.data.activeProject.rootFolder
        for d_ in [app.documents.item(i) for i in range(app.documents.count)]:   # fehlerhaften ersten Versuch (08.12. frueh) schliessen und loeschen
            if d_ != doc and d_.name.startswith(BL_DOC): d_.close(False)
        alt = _suche(fo, BL_DOC)
        if alt:
            try: alt.deleteMe(); log.append("alter Versuch geloescht")
            except: log.append("alter Versuch nicht geloescht: " + traceback.format_exc().splitlines()[-1])
        doc.saveAs(BL_DOC, fo, BL_BESCHR, "")
        log.append("gespeichert: %s in %s" % (BL_DOC, fo.name))
    except: log.append("Speichern: " + traceback.format_exc().splitlines()[-1])

def _gruppe(name):
    return "B" if name.startswith("Register_Fuehrungstraeger_B") else "A"

def run(context):
    # 02.12.2026 18 Uhr (Johann): zwei Rohteile - links B (Unterteil + 2 Halterungen), rechts A; je Rohteil EIN Setup mit
    # gemeinsamem Nullpunkt rechts vorne oben; Teile 5 mm auseinander; Arbeitsgaenge nach Werkzeug getrennt
    ui = None
    try:
        app = adsk.core.Application.get(); ui = app.userInterface
        import datetime; open(LOG + ".start", "w").write(str(datetime.datetime.now()))
        L = json.load(open(ORDNER + "pom_liste.json", encoding="utf-8"))
        modus = open(ORDNER + "modus.txt", encoding="utf-8").read().strip() if os.path.exists(ORDNER + "modus.txt") else ""
        if modus == "info":
            _info(app); open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Info fertig: " + LOG); return
        if modus == "stimmstock_cam":   # 09.12. 13:42 (Johann): Stimmstoecke aufgeklappt wie Jakob, T2,5, Aussenkontur nicht fraesen
            global BL_ORDNER, BL_WZ, BL_DOC, BL_BESCHR, BL_MAXZEIT, BL_LISTE, BL_SPEICHERN
            BL_ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Registerschieber\\Stimmstoecke_09-12\\"; BL_WZ = "2.5"; BL_MAXZEIT = 7200
            BL_DOC = "Stimmstoecke_Register_Fraesen_09-12"; BL_BESCHR = "Stimmstoecke cis/fis/H/E aufgeklappt, Keil an der tieferen Seite, je Seite ein Setup wie Jakob, T2,5, Aussenkontur nicht gefraest"
            doc = _st_neu(app, ui); _bl_post(app, doc)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Stimmstoecke fertig: " + LOG); return
        if modus == "aufraeumen":   # 09.12. 13:10 (Johann): aeltere Fraesdokumente weg, damit Fusion (max. 10 bearbeitbar) wieder speichern laesst
            alle = []
            def _alle(fo, pr, t=0):
                for i in range(fo.dataFiles.count): alle.append((fo.dataFiles.item(i), pr, fo.name))
                if t < 4:
                    for i in range(fo.dataFolders.count): _alle(fo.dataFolders.item(i), pr, t + 1)
            for j in range(app.data.dataProjects.count):
                pr = app.data.dataProjects.item(j); _alle(pr.rootFolder, pr.name)
            weg = []
            for df, pr, fo in alle:   # Schraeglage-Stimmstoecke: alle Kopien (Johann: unbrauchbar)
                if df.name.startswith("Stimmstoecke_Register_Fraesen_09-12"): weg.append((df, pr, fo))
            for nm in ("Diskantboden_Register_Fraesen_09-12", "Sohlen_Register_Fraesen_09-12"):   # nur die neueste Fassung bleibt
                kopien = sorted([x for x in alle if x[0].name == nm], key=lambda x: x[0].dateModified, reverse=True)
                weg += kopien[1:]
            offen = [app.documents.item(i) for i in range(app.documents.count)]
            for df, pr, fo in weg:
                try:
                    for d_ in offen:
                        try:
                            if d_.dataFile and d_.dataFile.id == df.id: d_.close(False)
                        except: pass
                    df.deleteMe(); log.append("geloescht: %s (%s/%s)" % (df.name, pr, fo))
                except: log.append("NICHT geloescht %s: %s" % (df.name, traceback.format_exc().splitlines()[-1]))
            for df, pr, fo in alle:
                if df not in [w[0] for w in weg]: log.append("bleibt: %s (%s/%s)" % (df.name, pr, fo))
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Aufraeumen fertig: " + LOG); return
        if modus == "sohlen":   # 09.12. (Johann): Stimmstocksohlen Registermodell, Holz 3 mm, Schieberkanal oben
            BL_ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Registerschieber\\Sohlen_09-12\\"
            BL_DOC = "Sohlen_Register_Fraesen_09-12"; BL_BESCHR = "Stimmstocksohlen cis/fis/H/E, Holz 3 mm: T15 Durchbrueche und Aussenkontur"
            doc = _sohlen_neu(app, ui); _bl_post(app, doc)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Sohlen fertig: " + LOG); return
        if modus == "boden":   # 09.12. (Johann): Diskantboden Registermodell, Holz 4 mm, Innenseite oben
            BL_ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Registerschieber\\Boden_09-12\\"
            BL_DOC = "Diskantboden_Register_Fraesen_09-12"; BL_BESCHR = "Diskantboden Registermodell, Holz 4 mm, Innenseite oben: T25/T15 Taschen, T12 Sackloecher, T15 Durchbrueche und Aussenkontur"
            doc = _boden_neu(app, ui); _bl_post(app, doc)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Boden fertig: " + LOG); return
        if modus == "schieber":   # 08.12. (Johann): Registerschieber FR4 0,6 mit dem 1,5-mm-Schaftfraeser, ohne Haltestege
            BL_ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Fraesen\\Register_Schieber\\"; BL_WZ = "1.5s"
            BL_DOC = "Register_Schieber_Fraesen_08-12"; BL_BESCHR = "Registerschieber A/B, FR4 0,6 mm, 1,5-mm-Schaftfraeser, ohne Haltestege"
            doc = _bl_neu(app, ui); _bl_post(app, doc)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Schieber fertig: " + LOG); return
        if modus == "bleche":   # 03.12.: Blechteile der Registermechanik, alles mit T2, je Teil eine NC-Datei
            doc = _bl_neu(app, ui); _bl_post(app, doc)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Bleche fertig: " + LOG); return
        if modus == "speichern":   # 03.12. abends: aktives Dokument (Registermechanik 682) neben dem POM-Fraesdokument speichern
            doc = app.activeDocument; df = None
            for j in range(app.data.dataProjects.count):
                df = _suche(app.data.dataProjects.item(j).rootFolder, "Register_POM_Fraesen_v7_POM4mm")
                if df: break
            fo = df.parentFolder if df else app.data.activeProject.rootFolder
            nm_, bs_ = "Registermechanik_682_03-12", "Registermechanik knick_c: Umlenkhebel flach Z 9-11 (18,6/33), Lager 682, Lager Z 11"
            _sf = os.path.join(os.path.dirname(LOG), "speichern.txt")   # 17.12.: Name (Zeile 1) und Beschreibung (Zeile 2) aus speichern.txt
            if os.path.exists(_sf):
                z_ = [z.strip() for z in open(_sf, encoding="utf-8").read().splitlines()]
                if z_ and z_[0]: nm_ = z_[0]
                if len(z_) > 1 and z_[1]: bs_ = z_[1]
            ok = doc.saveAs(nm_, fo, bs_, "")
            adsk.doEvents()
            log.append("gespeichert: %s in %s (%s)" % (doc.name, fo.name, ok)); open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); return
        if modus == "stimmstoecke":   # 09.12.: neue Stimmstoecke (Registermodell, Oktavchor kuerzer) als ein Dokument laden
            import glob as _gl
            od = "C:\\ACAD-DWG\\0-Markus-3D\\Registerschieber\\Stimmstoecke_09-12\\"
            doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
            des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent; im = app.importManager
            y = 0.0
            for pf in sorted(_gl.glob(od + "*.step")):
                occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = os.path.basename(pf)[:-5]
                im.importToTarget(im.createSTEPImportOptions(pf), occ.component)
                m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(0, y / 10.0, 0); occ.transform2 = m
                if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
                y += 130.0; log.append("geladen: " + pf)
            try: app.activeViewport.fit()
            except: pass
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); return
        if modus == "nc_ansicht":   # 18.12.2026 19 Uhr (Johann): fremde NC-Bahnen (ohne Fusion erzeugt) zur Ansicht ueber das Modell legen
            _nf = os.path.join(os.path.dirname(LOG), "nc_ansicht.txt")      # Zeile 1: STEP des Teils, Zeile 2: Bahnen-JSON
            _z = [l.strip() for l in open(_nf, encoding="utf-8").read().splitlines() if l.strip()]
            app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(_z[0])); adsk.doEvents()
            des = adsk.fusion.Design.cast(app.activeProduct); root = des.rootComponent
            _b = json.load(open(_z[1], encoding="utf-8"))
            _grp = {}
            for zz, pts in _b["bahnen"]: _grp.setdefault(zz, []).append(pts)
            n_ = 0
            for zz in sorted(_grp, reverse=True):
                sk = root.sketches.add(root.xYConstructionPlane); sk.name = "NC Z%.1f" % zz; sk.isComputeDeferred = True
                ln = sk.sketchCurves.sketchLines
                for pts in _grp[zz]:
                    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                        ln.addByTwoPoints(adsk.core.Point3D.create(x1 / 10.0, y1 / 10.0, zz / 10.0), adsk.core.Point3D.create(x2 / 10.0, y2 / 10.0, zz / 10.0)); n_ += 1
                sk.isComputeDeferred = False; adsk.doEvents()
            try: app.activeViewport.fit()
            except: pass
            log.append("NC-Ansicht: %s, %d Linien in %d Skizzen ueber %s" % (_b.get("nc", ""), n_, len(_grp), os.path.basename(_z[0])))
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); return
        if modus == "laden":   # 03.12.: aktuelles Register-Modell (CI-Lauf 02.12. 19:30) als neues Dokument laden
            pf = "C:\\ACAD-DWG\\0-Markus-3D\\Registerschieber\\Registermechanik_682_03-12.step"
            _lf = os.path.join(os.path.dirname(LOG), "laden.txt")   # 17.12.: Pfad aus laden.txt
            if os.path.exists(_lf): pf = open(_lf, encoding="utf-8").read().strip() or pf
            app.importManager.importToNewDocument(app.importManager.createSTEPImportOptions(pf)); adsk.doEvents()
            try: app.activeViewport.fit()
            except: pass
            log.append("geladen: " + pf); open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); return
        if modus.startswith("zwei"):   # 18.12.2026 (Johann): ALLE Teile der Registervariante zwei im CAM, NC je Teil und Werkzeug
            Z = "C:\\ACAD-DWG\\0-Markus-3D\\Fraesen\\Register_zwei\\"
            BL_SPEICHERN = False
            teile_ = modus.split(":")[1].split(",") if ":" in modus else ["teile", "schieber", "boden", "sohlen", "leisten", "stimmstoecke"]
            for t_ in teile_:
                t_ = t_.strip(); log.append("==== " + t_)
                try:
                    if t_ == "teile":
                        BL_ORDNER, BL_WZ, BL_LISTE, BL_MAXZEIT = Z + "Teile\\", "2", "bleche_liste.json", 3600
                        BL_DOC, BL_BESCHR = "Register_zwei_Teile_Fraesen", "Variante zwei: Nocken, Distanz (Stahl 2), Arme, Schubstangen, Deckel (Messing 1), POM-Teile"
                        try: log.append("von Hand: " + "; ".join(json.load(open(BL_ORDNER + BL_LISTE, encoding="utf-8")).get("hand", [])))
                        except: pass
                        doc = _bl_neu(app, ui); _bl_post(app, doc)
                    elif t_ == "schieber":
                        BL_ORDNER, BL_WZ, BL_LISTE, BL_MAXZEIT = Z + "Teile\\", "1.5s", "schieber_liste.json", 3600
                        BL_DOC, BL_BESCHR = "Register_zwei_Schieber_Fraesen", "Variante zwei: 8 Schieberstreifen FR4 0,6, 1,5-mm-Fraeser"
                        doc = _bl_neu(app, ui); _bl_post(app, doc)
                    elif t_ == "boden":
                        BL_ORDNER, BL_WZ, BL_MAXZEIT = Z + "Boden\\", "2", 3600
                        BL_DOC, BL_BESCHR = "Register_zwei_Boden_Fraesen", "Variante zwei: Diskantboden"
                        doc = _boden_neu(app, ui); _bl_post(app, doc)
                    elif t_ == "sohlen":
                        BL_ORDNER, BL_WZ, BL_MAXZEIT = Z + "Sohlen\\", "2", 3600
                        BL_DOC, BL_BESCHR = "Register_zwei_Sohlen_Fraesen", "Variante zwei: Stimmstocksohlen"
                        doc = _sohlen_neu(app, ui); _bl_post(app, doc)
                    elif t_ == "leisten":   # 18.12. (Johann): FR4-Leisten unter den Sohlen (Schieberfuehrung, aufgeklebt)
                        BL_ORDNER, BL_WZ, BL_LISTE, BL_MAXZEIT = Z + "Sohlen\\", "2", "leisten_liste.json", 3600
                        BL_DOC, BL_BESCHR = "Register_zwei_Leisten_Fraesen", "Variante zwei: FR4-Leisten 0,8 unter den Sohlen"
                        doc = _bl_neu(app, ui); _bl_post(app, doc)
                    elif t_ == "stimmstoecke":
                        BL_ORDNER, BL_WZ, BL_MAXZEIT = Z + "Stimmstoecke\\", "2.5", 7200
                        BL_DOC, BL_BESCHR = "Register_zwei_Stimmstoecke_Fraesen", "Variante zwei: Stimmstoecke aufgeklappt, Keil angefuegt, T2,5"
                        doc = _st_neu(app, ui); _bl_post(app, doc)
                except: log.append("%s: %s" % (t_, traceback.format_exc()))
                open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n")
            ui.messageBox("Variante zwei CAM fertig: " + LOG); return
        if modus.startswith("offen"):   # 18.12. morgens: offene Dokumente auflisten; "offen:schliessen" schliesst alle ausser den neuesten CAM-Dokumenten der Variante zwei
            docs = [app.documents.item(i) for i in range(app.documents.count)]
            info = []
            for i, d_ in enumerate(docs):
                st_ = []
                try:
                    cam_ = adsk.cam.CAM.cast(d_.products.itemByProductType("CAMProductType"))
                    if cam_:
                        for k in range(cam_.setups.count): st_.append(cam_.setups.item(k).name)
                except: pass
                info.append((i, d_, st_))
                log.append("%d | %s | gespeichert=%s | Setups: %s" % (i, d_.name, d_.isSaved, ", ".join(st_)))
            if ":speichern" in modus:   # 18.12. morgens: die offenen CAM-Dokumente der Variante zwei unter festen Namen speichern
                NAMEN_ = {"teile": ("Register_zwei_Teile_Fraesen_18-12", "Variante zwei: Nocken, Distanz (Stahl 2), Schenkel, Schubstangen, Deckel (Messing 1), POM-Teile"),
                          "schieber": ("Register_zwei_Schieber_Fraesen_18-12", "Variante zwei: 8 Schieberstreifen FR4 0,6, geschlossene Langloecher"),
                          "boden": ("Register_zwei_Boden_Fraesen_18-12", "Variante zwei: Diskantboden Holz 4"),
                          "sohlen": ("Register_zwei_Sohlen_Fraesen_18-12", "Variante zwei: Stimmstocksohlen Holz 3"),
                          "stimmstoecke": ("Register_zwei_Stimmstoecke_Fraesen_18-12", "Variante zwei: Stimmstoecke aufgeklappt, Keil angefuegt, T2,5"),
                          "leisten": ("Register_zwei_Leisten_Fraesen_18-12", "Variante zwei: FR4-Leisten 0,8 unter den Sohlen (Schieberfuehrung, aufgeklebt)")}
                zus_ = modus.split(":")[2] if modus.count(":") >= 2 else ""      # z. B. offen:speichern:v2 -> Namen mit _v2
                def art2(st_):
                    j = " ".join(st_)
                    if "Stimmstock" in j: return "stimmstoecke"
                    if "Sohlen" in j: return "sohlen"
                    if "Diskantboden" in j: return "boden"
                    if "FR4 0.8" in j: return "leisten"
                    if "FR4" in j: return "schieber"
                    if "Stahl 2" in j and "POM 5 mm" in j: return "teile"
                    return None
                df = None
                for j in range(app.data.dataProjects.count):
                    df = _suche(app.data.dataProjects.item(j).rootFolder, "Register_POM_Fraesen_v7_POM4mm")
                    if df: break
                fo = df.parentFolder if df else app.data.activeProject.rootFolder
                for i, d_, st_ in info:
                    a_ = art2(st_) if not d_.isSaved else None
                    if not a_: continue
                    nm_, bs_ = NAMEN_[a_]
                    if zus_: nm_ += "_" + zus_
                    try:
                        d_.activate(); adsk.doEvents()
                        ok = d_.saveAs(nm_, fo, bs_, ""); adsk.doEvents()
                        log.append("gespeichert: %s in %s (%s)" % (nm_, fo.name, ok))
                    except: log.append("NICHT gespeichert %s: %s" % (nm_, traceback.format_exc().splitlines()[-1]))
            if modus.endswith("schliessen"):
                # neueste Fassung je Art behalten: Teile (POM 5 mm + Stangenlager), Schieber (FR4), Boden, Sohlen, Stimmstoecke
                def art(st_):
                    j = " ".join(st_)
                    if "Stimmstock" in j or "Vorderseite" in j: return "stimmstoecke"
                    if "Sohlen" in j: return "sohlen"
                    if "Diskantboden" in j: return "boden"
                    if "FR4" in j: return "schieber"
                    if "Stahl 2" in j and "POM 5 mm" in j and "POM 4.79" not in j: return "teile"
                    return None
                behalten = {}
                for i, d_, st_ in info:
                    a_ = art(st_) if not d_.isSaved else None   # nur die neuen, ungespeicherten CAM-Dokumente
                    if a_: behalten[a_] = d_          # spaeter geoeffnet = neuer
                keep = set(id(d_) for d_ in behalten.values())
                for i, d_, st_ in info:
                    if id(d_) in keep: log.append("behalten: %s (%s)" % (d_.name, [k for k, v in behalten.items() if v is d_][0])); continue
                    try: d_.name
                    except: continue
                    nm_ = d_.name
                    try: d_.close(False); log.append("geschlossen: %s %s" % (nm_, st_))
                    except: log.append("NICHT geschlossen %s: %s" % (nm_, traceback.format_exc().splitlines()[-1]))
                fehlt = [k for k in ("teile", "schieber", "boden", "sohlen", "stimmstoecke") if k not in behalten]
                log.append("fehlt: %s" % (", ".join(fehlt) or "nichts"))
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Offene Dokumente: " + LOG); return
        if modus == "loesche_aktiv":   # 18.12. (Johann: Platz frei machen): aktives Dokument schliessen und loeschen, nur wenn der Name in loeschen.txt steht
            weg = [z.strip() for z in open(os.path.join(os.path.dirname(LOG), "loeschen.txt"), encoding="utf-8") if z.strip()]
            d_ = app.activeDocument; df = d_.dataFile
            nm = df.name if df else d_.name
            if nm in weg:
                d_.close(False); adsk.doEvents()
                try: df.deleteMe(); log.append("geloescht: " + nm)
                except: log.append("NICHT geloescht %s: %s" % (nm, traceback.format_exc().splitlines()[-1]))
            else: log.append("aktives Dokument %s steht nicht in loeschen.txt - nichts geloescht" % nm)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Loeschen: " + "; ".join(log)); return
        if modus == "liste":   # 17.12. spaet: alle Datendateien aller Projekte mit Ordner und Schreibschutz auflisten
            def _li(fo, pr, t=0):
                for i in range(fo.dataFiles.count):
                    df = fo.dataFiles.item(i)
                    try: ro = df.isReadOnly
                    except: ro = "?"
                    log.append("%s | %s/%s | %s | ro=%s" % (df.name, pr, fo.name, df.dateModified, ro))
                if t < 5:
                    for i in range(fo.dataFolders.count): _li(fo.dataFolders.item(i), pr, t + 1)
            log.append("AKTIVER HUB " + app.data.activeHub.name)
            for h in range(app.data.dataHubs.count):
                hb = app.data.dataHubs.item(h); log.append("HUB " + hb.name)
                for j in range(hb.dataProjects.count):
                    pr = hb.dataProjects.item(j); log.append("PROJEKT " + pr.name)
                    if pr.name == "Stimmstock": _li(pr.rootFolder, pr.name)
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Liste: " + LOG); return
        if modus == "loeschen":   # 03.12.: alte POM-Fraesdokumente schliessen und loeschen (auf Johanns Wunsch)
            weg = ["Register_POM_Fraesen_Schieber06", "Register_POM_Fraesen_v2", "Register_POM_Fraesen_v3", "Register_POM_Fraesen_v4", "Register_POM_Fraesen_v5", "Register_POM_Fraesen_v6"]
            _lf = os.path.join(os.path.dirname(LOG), "loeschen.txt")   # 17.12.: Namen aus loeschen.txt (eine Zeile je Dokument)
            if os.path.exists(_lf): weg = [z.strip() for z in open(_lf, encoding="utf-8") if z.strip()]
            for d_ in [app.documents.item(i) for i in range(app.documents.count)]:
                if d_.name.split(" ")[0].rstrip("*") in weg or any(d_.name.startswith(w + " ") or d_.name == w for w in weg):
                    log.append("geschlossen: " + d_.name); d_.close(False)
            adsk.doEvents()
            for j in range(app.data.dataProjects.count):
                pr = app.data.dataProjects.item(j)
                for w in weg:
                    df = _suche(pr.rootFolder, w)
                    if df:
                        try: df.deleteMe(); log.append("geloescht: %s (Projekt %s)" % (w, pr.name))
                        except: log.append("NICHT geloescht %s: %s" % (w, traceback.format_exc().splitlines()[-1]))
            open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Loeschen: " + LOG); return
        if modus == "diag":
            _diag(app); open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Diag: " + LOG); return
        if modus == "post":
            _post(app); open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n"); ui.messageBox("Fraesdateien: " + LOG); return
        ad = app.activeDocument
        cam0 = adsk.cam.CAM.cast(ad.products.itemByProductType("CAMProductType")) if ad else None
        if modus != "neu" and cam0 and cam0.setups.count and cam0.setups.item(0).name.startswith(("Links", "Rechts")):
            _haltestege(cam0); open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n")
            ui.messageBox("Haltestege gesetzt - Protokoll: " + LOG); return
        spar, wj = _jakob(app)
        doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
        des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent
        im = app.importManager; gruppen = {"B": [], "A": []}; x0 = {"B": 0.0}
        x0["A"] = max(T["x"] for T in L["teile"] if _gruppe(T["name"]) == "B") + 30.0
        ypos = {"B": 0.0, "A": 0.0}
        for T in L["teile"]:
            g = _gruppe(T["name"])
            occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = T["name"]
            im.importToTarget(im.createSTEPImportOptions(ORDNER + T["step"]), occ.component)
            m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(x0[g] / 10.0, ypos[g] / 10.0, 0); occ.transform2 = m
            if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
            ypos[g] += T["y"] + ABSTAND
            gruppen[g].append((T, occ))
        app.activeViewport.fit()
        ui.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
        cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
        W = {k: _werkzeug(wj, v) for k, v in WZ.items()}
        dicke = L["rohteil_dicke"]
        for g, titel in (("B", "Links B"), ("A", "Rechts A")):
            koerper = []
            def _sammle(o):
                for b in o.bRepBodies: koerper.append(b)
                for c in o.childOccurrences: _sammle(c)
            for T, occ in gruppen[g]: _sammle(occ)
            hmax = max(T["hoehe"] for T, o in gruppen[g])
            si = cam.setups.createInput(adsk.cam.OperationTypes.MillingOperation); si.models = koerper
            si.name = "%s: Unterteil + %d Halterungen" % (titel, len(gruppen[g]) - 1)
            s = cam.setups.add(si)
            for n, e in spar.items(): _p(s.parameters, n, e)
            _p(s.parameters, "job_stockMode", "'default'")   # relatives Rohteil (Vorlage hatte 'fixedbox' auf 10 mm gerundet!)
            _p(s.parameters, "job_stockOffsetSides", "%g mm" % RAND); _p(s.parameters, "job_stockOffsetBottom", "0 mm")
            _p(s.parameters, "job_stockOffsetTop", "%.3f mm" % (dicke - hmax))
            bx = max(T["x"] for T, o in gruppen[g]) + 2 * RAND; by = ypos[g] - ABSTAND + 2 * RAND
            log.append("%s: Rohteil %.1f x %.1f x %.1f mm, Teile %s" % (s.name, bx, by, dicke, ", ".join("%s (%.2f hoch)" % (T["name"], T["hoehe"]) for T, o in gruppen[g])))
            _nullpunkt(s, koerper)
            # Halterungen (3,05 hoch) werden beim Schruppen mit dem 6-mm-Fraeser auf Hoehe gebracht
            # 02.12. abends: Ausraeumen NUR innerhalb des Teilumrisses (Silhouette, Werkzeug innen) - ausgeschnitten wird nur mit T2 + Haltestegen
            for nm_, wz_, par_ in (("T6 | 1 Schruppen", "6", {"machineCavities": "true"}),
                                   ("T1,5 | 2 Nuten und Restmaterial", "1.5", {"useStockToLeave": "false", "machineCavities": "true", "useRestMachining": "true"})):
                try:
                    op = _op(s, "adaptive", nm_, W[wz_], par_)
                    if g == "B" and wz_ == "6": log.append("  Begrenzungs-Parameter: " + ", ".join("%s=%s" % (q.name, q.expression) for q in op.parameters if any(k in q.name.lower() for k in ("bound", "contain", "silhou"))))
                    for n_, e_ in (("boundaryMode", "'silhouette'"), ("boundaryContainment", "'inside'"), ("boundaryOffset", "0 mm")):
                        if op.parameters.itemByName(n_) is not None: log.append("  %s %s=%s: %s" % (nm_, n_, e_, _p(op.parameters, n_, e_)))
                except: log.append("  %s: " % nm_ + traceback.format_exc().splitlines()[-1])
            for d_, wz_, txt_ in ((1.5, "1.5", "T1,5 | 3 Bohren D1,5 (Halterungen)"), (1.1, "1.1", "T1,1 | 4 Kernloecher M1,4 (D1,1)"), (2.0, "2", "T2 | 5 Bohren D2 (Holzschrauben)")):
                lo = _loecher(koerper, d_)
                if not lo: continue
                try:
                    op = _op(s, "drill", "%s (%d)" % (txt_, len(lo)), W[wz_], {})
                    try: op.parameters.itemByName("holeFaces").value.value = lo
                    except: log.append("  %s: Bohrungen nicht zugewiesen" % txt_)
                except: log.append("  %s: " % txt_ + traceback.format_exc().splitlines()[-1])
            try:
                op = _op(s, "contour2d", "T2 | 6 Aussenkonturen durch, Haltestege", W["2"], {"doMultipleDepths": "true", "maximumStepdown": "0.8 mm"})
                cc = op.parameters.itemByName("contours").value; sels = cc.getCurveSelections(); sels.clear()
                for b in koerper:
                    f0 = _boden(b)
                    if f0 is None: continue
                    ch = sels.createNewChainSelection(); ch.inputGeometry = [e for lp in f0.loops if lp.isOuter for e in lp.edges]
                cc.applyCurveSelections(sels)
            except: log.append("  Kontur: " + traceback.format_exc().splitlines()[-1])
        _haltestege(cam)
        open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n")
        ui.messageBox("POM-Teile: 2 Rohteile (links B, rechts A), %d Setups angelegt (Werkzeugwege nicht berechnet, Dokument nicht gespeichert).\nProtokoll: %s" % (cam.setups.count, LOG))
    except:
        open(LOG, "w", encoding="utf-8").write("\n".join(log) + "\n" + traceback.format_exc())
        if ui: ui.messageBox(traceback.format_exc())
