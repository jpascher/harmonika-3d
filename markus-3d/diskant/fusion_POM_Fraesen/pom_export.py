exec(open("/tmp/rm_tst.py").read().split("import pickle")[0])
import json, os
ziel="/tmp/pom"; os.makedirs(ziel, exist_ok=True)
liste=[]
for n,s,f in out:
    if not n.startswith("Register_Fuehrungstraeger"): continue
    halt = "Halterung" in n
    if not halt:                                             # Senkungen fuer die Holzschrauben macht Johann von Hand
        import registermechanik as RM_
        for k_ in RM_.SENKUNGEN.get(n.split("_")[-1], []): c_ = k_.Center(); s = s.fuse(cq.Solid.makeCylinder(RM_.DK_HOLZ / 2 + 0.15, 1.0, cq.Vector(c_.x, c_.y, RM_.Z_TR1 - 1.0)).cut(cq.Solid.makeCylinder(RM_.D_HOLZ_LOCH / 2, 10, cq.Vector(c_.x, c_.y, -1))))
        s = s.clean() if hasattr(s, "clean") else s
    if halt: s = s.rotate(cq.Vector(0,0,0), cq.Vector(1,0,0), 180)    # Unterseite nach oben (Fraesseite)
    if s.BoundingBox().ylen > s.BoundingBox().xlen: s = s.rotate(cq.Vector(0,0,0), cq.Vector(0,0,1), 90)   # Langseite in X
    bb=s.BoundingBox(); s=s.translate(cq.Vector(-bb.xmin,-bb.ymin,-bb.zmin)); bb=s.BoundingBox()
    cq.exporters.export(cq.Workplane().add(s), f"{ziel}/{n}.step")
    liste.append({"name":n,"step":n+".step","hoehe":round(bb.zlen,3),"x":round(bb.xlen,2),"y":round(bb.ylen,2),"gewendet":halt})
    print(n, round(bb.xlen,1), round(bb.ylen,1), round(bb.zlen,2), "gewendet" if halt else "")
json.dump({"material":"POM 4 mm","rohteil_dicke":4.0,"teile":liste}, open(f"{ziel}/pom_liste.json","w"), indent=1, ensure_ascii=False)
