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
      "2": dict(d=2.0, lcf=8.0, body=10.0, oal=38.0, nr=2, txt="2 mm Schaftfraeser")}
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
    P = s.parameters
    _p(P, "wcs_orientation_mode", "'modelOrientation'"); _p(P, "wcs_origin_mode", "'modelPoint'")
    if not _p(P, "wcs_origin_boxPoint", "'top 2'"): log.append("  NULLPUNKT NICHT GESETZT")
    else:
        t = s.workCoordinateSystem.translation
        log.append("  Nullpunkt top 2 (rechts vorne oben): %.2f %.2f %.2f" % (t.x * 10, t.y * 10, t.z * 10))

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
        if modus == "loeschen":   # 03.12.: alte POM-Fraesdokumente schliessen und loeschen (auf Johanns Wunsch)
            weg = ["Register_POM_Fraesen_Schieber06", "Register_POM_Fraesen_v2", "Register_POM_Fraesen_v3", "Register_POM_Fraesen_v4", "Register_POM_Fraesen_v5", "Register_POM_Fraesen_v6"]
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
