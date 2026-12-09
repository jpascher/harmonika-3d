
# ---------------- 03.12.2026 abends (Johann): Blechteile der Registermechanik, alles mit dem 2-mm-Schaftfraeser ----------------
# Je Werkstoff/Dicke eine Grundplatte (ein Setup, Nullpunkt Rohteil rechts vorne oben), darauf die Teile untereinander;
# jedes Teil hat seine eigenen Arbeitsgaenge und eine eigene NC-Datei (Teile einzeln fraesbar).
BL_ORDNER = "C:\\ACAD-DWG\\0-Markus-3D\\Fraesen\\Register_Bleche\\"
BL_ABSTAND, BL_RAND = 6.0, 3.0                     # Teil-Abstand (2 Fraeser + 2 mm Steg), Rohteilrand
BL_DATEN = {"Messing": dict(n=12000, f=200, fz=60, ap=0.3), "Alu": dict(n=12000, f=250, fz=80, ap=0.4),
            "Stahl": dict(n=8000, f=60, fz=20, ap=0.1)}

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

def _bl_kontur(s, name, tool, body, innen, mat, dicke):
    op = _op(s, "contour2d", name, tool, {"doMultipleDepths": "true", "maximumStepdown": "%g mm" % BL_DATEN[mat]["ap"], "bottomHeight_offset": "-0.2 mm",
                                            "doLeadIn": "false", "doLeadOut": "false"})
    _bl_daten(op, mat, dicke)
    cc = op.parameters.itemByName("contours").value; sels = cc.getCurveSelections(); sels.clear()
    f0 = _bl_flaeche(body, False)
    fc = sels.createNewFaceContourSelection(f0)
    try:
        fc.loopType = adsk.cam.LoopTypes.OnlyInsideLoops if innen else adsk.cam.LoopTypes.OnlyOutsideLoops
        fc.sideType = adsk.cam.SideTypes.AlwaysInsideSideType if innen else adsk.cam.SideTypes.AlwaysOutsideSideType
    except: log.append("  %s: Loop/Seite: %s" % (name, traceback.format_exc().splitlines()[-1]))
    cc.applyCurveSelections(sels)
    if not innen:
        for n_, e_ in (("group_tabs", "true"), ("tabShape", "'rectangular'"), ("tabWidth", "2 mm"), ("tabHeight", "%g mm" % (0.4 if dicke < 1.5 else 0.6)),
                       ("tabPositioning", "'distance'"), ("tabDistance", "30 mm")):
            _p(op.parameters, n_, e_)
    return op

def _bl_neu(app, ui):
    L = json.load(open(BL_ORDNER + "bleche_liste.json", encoding="utf-8"))
    spar, wj = _jakob(app)
    doc = app.documents.add(adsk.core.DocumentTypes.FusionDesignDocumentType); doc.activate(); adsk.doEvents()
    des = adsk.fusion.Design.cast(doc.products.itemByProductType("DesignProductType")); root = des.rootComponent; im = app.importManager
    platten = {}
    for T in L["teile"]: platten.setdefault("%s %g mm" % (T["material"], T["dicke"]), []).append(T)
    x0 = 0.0; teile = {}
    for pn, TT in platten.items():
        y = 0.0
        for T in TT:
            occ = root.occurrences.addNewComponent(adsk.core.Matrix3D.create()); occ.component.name = T["name"]
            im.importToTarget(im.createSTEPImportOptions(BL_ORDNER + T["step"]), occ.component)
            m = adsk.core.Matrix3D.create(); m.translation = adsk.core.Vector3D.create(x0 / 10.0, y / 10.0, 0); occ.transform2 = m
            if des.designType == adsk.fusion.DesignTypes.ParametricDesignType and des.snapshots.hasPendingSnapshot: des.snapshots.add()
            y += T["y"] + BL_ABSTAND; teile.setdefault(pn, []).append((T, occ))
        x0 += max(T["x"] for T in TT) + 40.0
    app.activeViewport.fit()
    ui.workspaces.itemById("CAMEnvironment").activate(); adsk.doEvents()
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
    t2 = _werkzeug(wj, WZ["2"])
    for pn, TO in teile.items():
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
        for T, occ in TO:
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
                    op = _op(s, "drill", "%s | 2 Anbohren D1 (%d) - von Hand D1 nachbohren" % (k, len(lo1)), t2, {"bottomHeight_mode": "'from top'", "bottomHeight_offset": "-0.3 mm"})
                    _bl_daten(op, mat, dk); op.parameters.itemByName("holeFaces").value.value = lo1
                except: log.append("  %s Anbohren: %s" % (k, traceback.format_exc().splitlines()[-1]))
            try: _bl_kontur(s, "%s | 3 Innenkonturen" % k, t2, body, True, mat, dk)
            except: log.append("  %s Innen: %s" % (k, traceback.format_exc().splitlines()[-1]))
            try: _bl_kontur(s, "%s | 4 Aussenkontur, Haltestege" % k, t2, body, False, mat, dk)
            except: log.append("  %s Aussen: %s" % (k, traceback.format_exc().splitlines()[-1]))
    log.append("Bleche: %d Platten angelegt" % cam.setups.count)
    return doc

def _bl_post(app, doc):
    import time
    cam = adsk.cam.CAM.cast(doc.products.itemByProductType("CAMProductType"))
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
    nc = BL_ORDNER + "NC"
    if not os.path.isdir(nc): os.makedirs(nc)
    cps = os.path.join(cam.genericPostFolder, POST + ".cps")
    for s in cam.setups:
        pl = s.name.replace("Platte ", "").replace(" ", "").replace(",", "-")
        teile = {}
        for i in range(s.operations.count):
            op = s.operations.item(i); teile.setdefault(op.name.split("|")[0].strip(), []).append(op)
        for k, ops in teile.items():
            name = "%s_%s_T2" % (pl, k)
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
    try:
        df = None
        for j in range(app.data.dataProjects.count):
            df = _suche(app.data.dataProjects.item(j).rootFolder, "Register_POM_Fraesen_v7_POM4mm")
            if df: break
        fo = df.parentFolder if df else app.data.activeProject.rootFolder
        doc.saveAs("Register_Bleche_Fraesen_03-12", fo, "Blechteile Registermechanik (Kulissen, Winkelhebel, Leisten, Hebel, Kurbel), alles T2", "")
        log.append("gespeichert: Register_Bleche_Fraesen_03-12 in %s" % fo.name)
    except: log.append("Speichern: " + traceback.format_exc().splitlines()[-1])
