# 09.12.2026 (Johann): Fraesdaten fuer Diskantboden und Stimmstocksohlen des Registermodells
# Aufruf: python3 sohlen_boden_export.py <Modell.step> <Ausgabeordner>
#  - Diskantboden: aus dem Modell geloest (XCAF), auf den Nullpunkt gelegt, Innenseite oben (Taschen von oben)
#  - Sohlen: nur Oeffnungen und Aussenkontur (Johann: keine Vertiefung), glatte 3-mm-Platte
# Danach in Fusion POM_Fraesen mit modus.txt = "boden" bzw. "sohlen".
import sys, os, json, re
import cadquery as cq, ezdxf
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDF import TDF_LabelSequence, TDF_Label
from OCP.TDataStd import TDataStd_Name
from OCP.TopLoc import TopLoc_Location

src, out = sys.argv[1], sys.argv[2]
TON = {"1": "cis", "2": "fis", "3": "H", "4": "E"}

def teile(muster):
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

def rect(w):
    b = w.BoundingBox(); return [(b.xmin, b.ymin), (b.xmax, b.ymin), (b.xmax, b.ymax), (b.xmin, b.ymax)]

# ---- Diskantboden ----
ob = os.path.join(out, "Boden"); os.makedirs(ob, exist_ok=True)
b = teile(r"Diskantboden")["Diskantboden"]; bb = b.BoundingBox()
b = b.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin)); bb = b.BoundingBox()
# 18.12.2026 mittags (Johann): Boden von der anderen Seite fraesen - Aussenseite oben (um X gewendet); Langloecher gehen
# durch, die Klappen-Markierungsnut (1 mm) ist aussen. Sackloecher von innen sind von aussen nicht fraesbar: im Fraesteil
# zugefuellt und unter "hand" aufgefuehrt (von innen von Hand bohren).
b = b.rotate(cq.Vector(0, 0, 0), cq.Vector(1, 0, 0), 180); bb = b.BoundingBox()
b = b.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin)); bb = b.BoundingBox()
from OCP.BRepAdaptor import BRepAdaptor_Surface
hand = []
for f in b.Faces():
    if f.geomType() != "CYLINDER": continue
    cy = BRepAdaptor_Surface(f.wrapped).Cylinder(); ax = cy.Axis().Direction()
    if abs(ax.Z()) < 0.99 or cy.Radius() > 3.0: continue
    fb = f.BoundingBox()
    if fb.zmax < bb.zmax - 0.05:                         # oben geschlossen -> Sackloch von innen
        lo = cy.Axis().Location(); x_, y_ = lo.X(), lo.Y()
        hand.append("Sackloch D%.1f bei X %.1f Y %.1f (von innen, %.1f tief)" % (2 * cy.Radius(), x_, y_, fb.zmax - fb.zmin))
        b = b.fuse(cq.Solid.makeCylinder(cy.Radius() + 0.01, fb.zmax - fb.zmin + 0.02, cq.Vector(x_, y_, fb.zmin - 0.01))).clean()
cq.exporters.export(b, os.path.join(ob, "Diskantboden_Register_fraesen.step"))
oben = [f for f in b.Faces() if f.geomType() == "PLANE" and f.normalAt().z > 0.999 and f.Center().z < bb.zmax - 0.05 and f.Area() > 2]
json.dump(dict(teil="Diskantboden_Register_fraesen", step="Diskantboden_Register_fraesen.step", material="Holz", dicke=round(bb.zlen, 2),
               x=round(bb.xlen, 2), y=round(bb.ylen, 2), oben="Aussenseite (von aussen gefraest, Johann 18.12.)",
               taschen_max_tiefe=round(max([bb.zmax - f.Center().z for f in oben] or [0.0]), 2), hand=hand),
          open(os.path.join(ob, "boden_liste.json"), "w"), indent=1, ensure_ascii=False)
print("Diskantboden von aussen:", len(hand), "Sackloecher von Hand", *hand, sep="\n  ")

# ---- Sohlen: glatte Platte mit den Durchbruechen ----
os_ = os.path.join(out, "Sohlen"); os.makedirs(os_, exist_ok=True); L = []
for n, s in sorted(teile(r"Stimmstock_\d\.reihe_.*_Sohle").items()):
    r = n.split("_")[1][0]; nm = "Sohle_R%s_%s" % (r, TON[r])
    unten = sorted([f for f in s.Faces() if f.geomType() == "PLANE" and abs(f.normalAt().z) > 0.999],
                   key=lambda f: -len(f.innerWires()))[0]          # Flaeche mit allen Durchbruechen
    ob_ = unten.outerWire().BoundingBox(); d = s.BoundingBox().zlen
    p = cq.Workplane("XY").box(ob_.xlen, ob_.ylen, d, centered=False)
    for iw in unten.innerWires():
        ib = iw.BoundingBox()
        p = p.cut(cq.Workplane("XY").box(ib.xlen, ib.ylen, d + 2, centered=False).translate((ib.xmin - ob_.xmin, ib.ymin - ob_.ymin, -1)))
    p = p.val(); cq.exporters.export(p, os.path.join(os_, nm + ".step"))
    dx = ezdxf.new(); m = dx.modelspace()
    for ly, c in (("Aussenkontur", 7), ("Durchbrueche", 1)): dx.layers.add(ly, color=c)
    f0 = [f for f in p.Faces() if f.geomType() == "PLANE" and f.normalAt().z < -0.999][0]
    m.add_lwpolyline(rect(f0.outerWire()), close=True, dxfattribs={"layer": "Aussenkontur"})
    for w in f0.innerWires(): m.add_lwpolyline(rect(w), close=True, dxfattribs={"layer": "Durchbrueche"})
    dx.saveas(os.path.join(os_, nm + ".dxf"))
    L.append(dict(name=nm, step=nm + ".step", reihe=int(r), ton=TON[r], x=round(ob_.xlen, 2), y=round(ob_.ylen, 2), dicke=round(d, 2),
                  durchbrueche=len(f0.innerWires())))
    print(nm, "%.0f x %.0f" % (ob_.xlen, ob_.ylen), len(f0.innerWires()), "Durchbrueche")
json.dump(dict(teile=L, material="Holz", hinweis="Sohle 3 mm: nur Durchbrueche und Aussenkontur fraesen (Johann 09.12.)"),
          open(os.path.join(os_, "sohlen_liste.json"), "w"), indent=1)

# ---- 18.12.2026 (Johann): FR4-Leisten unter den Sohlen (seitliche Schieberfuehrung, aufgeklebt) ----
LL = []
for n, s in sorted(teile(r"Stimmstock_\d\.reihe_.*_Leiste_\d").items()):
    b = s.BoundingBox(); r = n.split("_")[1][0]; k = n.split("_")[-1]
    nm = "Leiste_R%s_%s_%s" % (r, TON[r], k)
    p = cq.Workplane("XY").box(round(b.xlen, 2), round(b.ylen, 2), round(b.zlen, 2), centered=False).val()
    cq.exporters.export(p, os.path.join(os_, nm + ".step"))
    LL.append(dict(name=nm, step=nm + ".step", dicke=round(b.zlen, 2), material="FR4", x=round(b.xlen, 2), y=round(b.ylen, 2), innenkonturen=0, nuten=[]))
    print(nm, "%.1f x %.2f x %.2f" % (b.xlen, b.ylen, b.zlen))
json.dump(dict(teile=LL, hand=[], nicht_gefraest=[]), open(os.path.join(os_, "leisten_liste.json"), "w"), indent=1)
