# 18.12.2026 (Johann): Schweissschablone fuer die beiden Registerwellen der Variante zwei (Welle D2,4 mit den Zapfen
# D1,5, die von oben in die Rastschlitze der Schieber greifen). Die Zapfen liegen in der Schablone um 5 mm laenger
# und werden nach dem Schweissen auf das richtige Mass gekuerzt.
# Aufruf: python3 wellen_lehre.py <Modell.step> <Ausgabeordner>
#   Schweisslehre_Registerwellen.dxf  Layer Nut_Welle (Tasche), Nut_Zapfen (Taschen), Nut_Mitte, Kuerzen (Strich = Sollende
#                                     der Zapfen), Gravur, Platte, Text
#   Schweisslehre_Registerwellen.step Platte mit den Nuten (fuer Fusion CAM)
#   Schweisslehre_Registerwellen.json Masse je Welle (Laenge, Zapfenlagen, Zapfenlaengen, Winkel Arm zu Zapfen)
# Die Welle liegt ganz in ihrer Nut (Achse 1,2 unter der Oberflaeche), die Zapfennuten sind so tief, dass die
# Zapfenachse auf Hoehe der Wellenachse liegt. Die Wellennut ist an beiden Enden geschlossen (Anschlag), so sitzen die
# Zapfen ohne Messen an der richtigen Stelle.
import sys, os, re, math, json
import cadquery as cq, ezdxf
from OCP.BRepAdaptor import BRepAdaptor_Surface
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "disk"))
import gravur

src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
D_W, D_Z, SPIEL = 2.4, 1.5, 0.2           # Welle, Zapfen, Spiel in der Nut
UEBER = 5.0                               # Zapfen in der Schablone 5 mm laenger (Johann)
H_ACHSE = D_W / 2                         # Wellenachse unter der Oberflaeche (Welle liegt ganz in der Nut)
T_PLATTE, RAND, ABST = 6.0, 10.0, 25.0

from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location

def teile(muster):
    """benannte Teile aus dem Modell-STEP (wie sohlen_boden_export.py)"""
    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(src); r.Transfer(doc)
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main()); found = {}
    def name(l):
        a = TDataStd_Name()
        return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else ""
    def walk(l, loc):
        n = name(l)
        if st.IsReference_s(l):
            ref = TDF_Label(); st.GetReferredShape_s(l, ref); walk(ref, loc.Multiplied(st.GetLocation_s(l))); return
        if re.fullmatch(muster, n) and n not in found: found[n] = cq.Shape.cast(st.GetShape_s(l).Moved(loc)); return
        ch = TDF_LabelSequence(); st.GetComponents_s(l, ch)
        for i in range(1, ch.Length() + 1): walk(ch.Value(i), loc)
    fr = TDF_LabelSequence(); st.GetFreeShapes(fr)
    for i in range(1, fr.Length() + 1): walk(fr.Value(i), TopLoc_Location())
    return found

def achse(s):
    """Achse eines Zylinderkoerpers: Punkt, Richtung, Laenge (aus der Mantelflaeche)"""
    f = max((f for f in s.Faces() if f.geomType() == "CYLINDER"), key=lambda f: f.Area())
    cy = BRepAdaptor_Surface(f.wrapped).Cylinder(); a = cy.Axis()
    O = cq.Vector(a.Location().X(), a.Location().Y(), a.Location().Z()); D = cq.Vector(a.Direction().X(), a.Direction().Y(), a.Direction().Z())
    ts = [(cq.Vector(*v.toTuple()) - O).dot(D) for v in s.Vertices()]
    bb = s.BoundingBox()
    for p in ((bb.xmin, bb.ymin, bb.zmin), (bb.xmax, bb.ymax, bb.zmax)): ts.append((cq.Vector(*p) - O).dot(D))
    return O, D, cy.Radius()

T = teile(r"Register_Zwei_Welle_[RM](_Zapfen_\d+|_Arm)?")
W = {}
for art in "RM":
    w = T[f"Register_Zwei_Welle_{art}"]; O, D, r = achse(w)
    if D.y < 0: D = D * -1
    bb = w.BoundingBox(); y0, y1 = bb.ymin, bb.ymax
    zap = []
    for n, s in sorted(T.items()):
        m = re.fullmatch(rf"Register_Zwei_Welle_{art}_Zapfen_(\d+)", n)
        if not m: continue
        Oz, Dz, rz = achse(s)
        # Zapfen beginnt in der Wellenachse und zeigt nach unten: Laenge = groesster Abstand eines Punkts von der Achse
        ts = [(cq.Vector(*v.toTuple()) - Oz).dot(Dz) for v in s.Vertices()]
        bbz = s.BoundingBox()
        if not ts: ts = [(cq.Vector(bbz.xmin, bbz.ymin, bbz.zmin) - Oz).dot(Dz), (cq.Vector(bbz.xmax, bbz.ymax, bbz.zmax) - Oz).dot(Dz)]
        ta, tb = min(ts), max(ts)
        pa, pb = Oz + Dz * ta, Oz + Dz * tb
        da, db = (pa - O).cross(D).Length, (pb - O).cross(D).Length     # Abstand der Enden von der Wellenachse
        if db < da: Dz = Dz * -1
        l_ = max(da, db)
        zap.append(dict(nr=int(m.group(1)), y=round((bbz.ymin + bbz.ymax) / 2 - y0, 2), laenge=round(l_, 2), richtung=(round(Dz.x, 4), round(Dz.z, 4))))
    arm = T.get(f"Register_Zwei_Welle_{art}_Arm"); winkel = None
    if arm is not None and zap:
        ab = arm.BoundingBox(); c = cq.Vector((ab.xmin + ab.xmax) / 2, 0, (ab.zmin + ab.zmax) / 2)
        va = (c.x - O.x, c.z - O.z); vz = zap[0]["richtung"]
        winkel = round(math.degrees(math.atan2(va[0] * vz[1] - va[1] * vz[0], va[0] * vz[0] + va[1] * vz[1])), 1)
        arm_y = round((ab.ymin + ab.ymax) / 2 - y0, 2)
    W[art] = dict(laenge=round(y1 - y0, 2), zapfen=sorted(zap, key=lambda z: z["y"]), arm_winkel_zu_zapfen=winkel,
                  arm_y=arm_y if arm is not None else None)
    print(f"Welle {art}: Laenge {y1 - y0:.2f}, Zapfen " + ", ".join(f"Y {z['y']:.2f} L {z['laenge']:.2f}" for z in W[art]["zapfen"])
          + (f", Arm bei Y {arm_y:.2f}, {winkel:+.1f} Grad zum Zapfen" if winkel is not None else ""))

# ---- Schablone: Wellen laengs X, Zapfen quer (+Y), beide Wellen untereinander
lz_max = max(z["laenge"] for w in W.values() for z in w["zapfen"]) + UEBER
bx = max(w["laenge"] for w in W.values()) + 2 * RAND
by = RAND + 2 * (lz_max + ABST) + RAND
doc = ezdxf.new(); m = doc.modelspace()
for ln, c in (("Nut_Welle", 7), ("Nut_Zapfen", 1), ("Nut_Mitte", 5), ("Kuerzen", 3), ("Gravur", 6), ("Platte", 8), ("Text", 2)): doc.layers.add(ln, color=c)
m.add_lwpolyline([(0, 0), (bx, 0), (bx, by), (0, by)], close=True, dxfattribs={"layer": "Platte"})
platte = cq.Workplane("XY").box(bx, by, T_PLATTE, centered=False).translate((0, 0, -T_PLATTE)).val()
bw, bz = D_W + SPIEL, D_Z + SPIEL
t_w, t_z = H_ACHSE + D_W / 2, H_ACHSE + D_Z / 2          # Nuttiefen: Welle ganz drin, Zapfenachse = Wellenachse
def rechteck(x0, y0, x1, y1, lay):
    m.add_lwpolyline([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], close=True, dxfattribs={"layer": lay})
def tasche(x0, y0, x1, y1, t):
    global platte
    platte = platte.cut(cq.Solid.makeBox(x1 - x0, y1 - y0, t + 0.01, cq.Vector(x0, y0, -t)))
for i, art in enumerate("RM"):
    w = W[art]; yw = RAND + i * (lz_max + ABST); x0 = RAND
    rechteck(x0 - SPIEL / 2, yw - bw / 2, x0 + w["laenge"] + SPIEL / 2, yw + bw / 2, "Nut_Welle")
    tasche(x0 - SPIEL / 2, yw - bw / 2, x0 + w["laenge"] + SPIEL / 2, yw + bw / 2, t_w)
    m.add_line((x0, yw), (x0 + w["laenge"], yw), dxfattribs={"layer": "Nut_Mitte"})
    for z in w["zapfen"]:
        xz = x0 + z["y"]; l_ = z["laenge"] + UEBER
        rechteck(xz - bz / 2, yw, xz + bz / 2, yw + l_, "Nut_Zapfen"); tasche(xz - bz / 2, yw, xz + bz / 2, yw + l_, t_z)
        m.add_line((xz, yw), (xz, yw + l_), dxfattribs={"layer": "Nut_Mitte"})
        m.add_line((xz - 2.5, yw + z["laenge"]), (xz + 2.5, yw + z["laenge"]), dxfattribs={"layer": "Kuerzen"})
    zuege, h = gravur.text_linien(f"{art}", 5.0)
    for zz in zuege: m.add_lwpolyline([(x0 + w["laenge"] + 4 + a, yw + 4 + b) for a, b in zz], dxfattribs={"layer": "Gravur"})
    m.add_text(f"Welle {art}: L {w['laenge']:g}, Zapfen +{UEBER:g} (Strich = Sollende)"
               + (f", Arm bei {w['arm_y']:g} unter {w['arm_winkel_zu_zapfen']:+g} Grad zum Zapfen" if w["arm_y"] is not None else ""),
               height=2.5, dxfattribs={"layer": "Text"}).set_placement((x0, yw - 6))
m.add_text(f"Schweisslehre Registerwellen zwei: Wellennut {bw:g} breit {t_w:g} tief, Zapfennut {bz:g} breit {t_z:g} tief, Platte {bx:g} x {by:g} x {T_PLATTE:g}",
           height=3.0, dxfattribs={"layer": "Text"}).set_placement((0, by + 4))
doc.saveas(os.path.join(out, "Schweisslehre_Registerwellen.dxf"))
cq.exporters.export(platte, os.path.join(out, "Schweisslehre_Registerwellen.step"))
json.dump(dict(wellen=W, zapfen_ueberlaenge=UEBER, nut_welle=dict(breite=bw, tiefe=t_w), nut_zapfen=dict(breite=bz, tiefe=t_z),
               platte=[bx, by, T_PLATTE]), open(os.path.join(out, "Schweisslehre_Registerwellen.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
print(f"Schablone {bx:.1f} x {by:.1f} x {T_PLATTE:g}: Wellennut {bw:g}/{t_w:g} tief, Zapfennut {bz:g}/{t_z:g} tief -> {out}")
