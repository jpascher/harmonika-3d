import json, cadquery as cq, numpy as np
from shapely.geometry import Polygon
from shapely.ops import unary_union
L=json.load(open("/tmp/pom/pom_liste.json")); out={}
for T in L["teile"]:
    s=cq.importers.importStep("/tmp/pom/"+T["step"]).val(); bb=s.BoundingBox(); polys=[]
    for z in np.arange(0.03, bb.zlen, 0.1):
        sec=s.intersect(cq.Solid.makeBox(1000,1000,0.01,cq.Vector(-500,-500,z)))
        for f in sec.Faces():
            if abs(f.normalAt().z)>0.9:
                vs,tris=f.tessellate(0.005,0.1)
                polys+= [Polygon([(vs[i].x,vs[i].y) for i in t]) for t in tris]
    u=unary_union([p.buffer(0.0005) for p in polys if p.area>0]).buffer(-0.0005)
    if u.geom_type!="Polygon": u=max(u.geoms,key=lambda g:g.area)
    ext=Polygon(u.exterior).simplify(0.01)
    c=list(ext.exterior.coords)
    out[T["name"]]=[[round(x,4),round(y,4)] for x,y in c]
    print(T["name"], len(c), "Punkte, bbox", [round(v,2) for v in ext.bounds], "Flaeche", round(ext.area,1), "Innenloecher weg:", len(u.interiors))
json.dump(out,open("/mnt/user-data/outputs/pom/pom_umriss.json","w"))
