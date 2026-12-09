import os, sys, json, math
os.environ["REG_HEBEL"]="knick_c"; os.environ["SCHIEBER"]="1"
sys.path.insert(0,".")
import instrument as ins, cadquery as cq
from shapely.affinity import rotate as srot, translate as stra
from shapely.geometry import Polygon, MultiPolygon
I=ins.erzeuge(ins.lies("/tmp/tl_ci.txt")); L=round(I["gehaeuse_x"],2)
def box(x0,x1,y0,y1,z0,z1): return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
import registermechanik as rm
out,sch=rm.teile(I,L,4.5,205.0,box)
T=[(n,s,f) for n,s,f in out]+[("Verstaerkungsleiste_innen",box(4.5,L-4.5,4.5,47,4,rm.Z_VERST),"Holz")]
rm._knick_aussen(T, rm.A_DK, rm.B_DK)
O="/tmp/bleche/"; liste=[]
def kreis(h):
    P=Polygon(h); c=P.centroid; r=[math.hypot(x-c.x,y-c.y) for x,y in h.coords]
    rm_=sum(r)/len(r)
    # 08.12.: nur echte Kreise (Eckpunkte gleich weit UND Flaeche = pi r^2) - Langloch und Doppel-D (Abflachung) bleiben Konturen
    return (c.x,c.y,rm_) if len(h.coords) > 12 and max(r)-min(r) < 0.02*max(r) and abs(P.area/(math.pi*rm_*rm_)-1) < 0.02 else None
def solid(poly, t):
    polys = list(poly.geoms) if isinstance(poly, MultiPolygon) else [poly]
    res=None
    for pg in polys:
        w=cq.Workplane("XY").polyline(list(pg.exterior.coords)[:-1]).close().extrude(t).val()
        for h in pg.interiors:
            k=kreis(h)
            if k: w=w.cut(cq.Solid.makeCylinder(round(k[2]*20)/20.0, t+2, cq.Vector(k[0],k[1],-1)))      # echte Bohrung (Radius auf 0,05 gerundet)
            else: w=w.cut(cq.Workplane("XY").polyline(list(h.coords)[:-1]).close().extrude(t+2).translate((0,0,-1)).val())
        res=w if res is None else res.fuse(w)
    return res
for n,ent in rm.FLACH.items():
    pg,t,mat=ent[:3]; tas=list(ent[3]) if len(ent)>3 else []   # 08.12.: Taschen (Rastnuten) [(Polygon, Tiefe)]
    pg=pg.buffer(0)
    b=pg.bounds
    if b[3]-b[1] > b[2]-b[0]:
        pg=srot(pg,90,origin=(0,0)); tas=[tuple(srot(x,90,origin=(0,0)) if hasattr(x,'geom_type') else x for x in r) for r in tas]
    # beste Lage: kleinste Bounding-Box ueber Drehungen in 1-Grad-Schritten, Langseite X
    best=None
    for a in range(0,180,1):
        q=srot(pg,a,origin=(0,0)); bb=q.bounds; w,h=bb[2]-bb[0],bb[3]-bb[1]
        if h>w: continue
        if best is None or w*h<best[0]: best=(w*h,a)
    pg=srot(pg,best[1],origin=(0,0)); tas=[tuple(srot(x,best[1],origin=(0,0)) if hasattr(x,'geom_type') else x for x in r) for r in tas]
    bb=pg.bounds; pg=stra(pg,-bb[0],-bb[1]); tas=[tuple(stra(x,-bb[0],-bb[1]) if hasattr(x,'geom_type') else x for x in r) for r in tas]
    s=solid(pg,t)
    for r_ in tas:
        q,d=r_[0],r_[1]; s=s.cut(cq.Workplane('XY').polyline(list(q.exterior.coords)[:-1]).close().extrude(d+1).translate((0,0,t-d)).val())   # Tasche von oben
    f=n+".step"; cq.exporters.export(s,O+f)
    holes=[(round(h.centroid.x,3),round(h.centroid.y,3),round(2*math.sqrt(Polygon(h).area/math.pi),2)) for h in (pg.interiors if pg.geom_type=="Polygon" else [])]
    liste.append(dict(name=n,step=f,dicke=round(t,3),material=mat,x=round(pg.bounds[2],2),y=round(pg.bounds[3],2),
                      loecher_rund=[h for h in holes if abs(Polygon([(0,0)]*3).area)<1 and True], taschen=len(tas), taschen_tiefe=(tas[0][1] if tas else 0), nuten=[[round(c,4) for xy in list(r_[2].coords) for c in xy] for r_ in tas if len(r_)>2],
                      innenkonturen=sum(1 for h in (pg.interiors if pg.geom_type=='Polygon' else []) if not (kreis(h) and 2*kreis(h)[2] < 2.1))))   # 08.12.: nur mit dem 2-mm-Fraeser fraesbare Innenkonturen
    print(n,mat,t,"%.1f x %.1f"%(pg.bounds[2],pg.bounds[3]),"Innenkonturen",len(pg.interiors) if pg.geom_type=="Polygon" else "MULTI")
json.dump(dict(teile=liste),open(O+"bleche_liste.json","w"),indent=1)
