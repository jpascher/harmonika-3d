import os, sys, json, math
sys.path.insert(0,".")
import instrument as ins, registerschieber as rs, cadquery as cq
from shapely.affinity import rotate as srot, translate as stra
I=ins.erzeuge(ins.lies("/tmp/tl_ci.txt"))
print("Pruefung gefraest (1,5 mm, Freistiche):", rs.pruefe_gefraest(I) or "ok")
O="/tmp/schieber/"; os.makedirs(O,exist_ok=True); liste=[]
for n,pg in rs.flach(I):
    best=None
    for a in range(0,180,1):
        q=srot(pg,a,origin=(0,0)); bb=q.bounds; w,h=bb[2]-bb[0],bb[3]-bb[1]
        if h>w: continue
        if best is None or w*h<best[0]: best=(w*h,a)
    pg=srot(pg,best[1],origin=(0,0)); bb=pg.bounds; pg=stra(pg,-bb[0],-bb[1])
    pg=pg.simplify(0.002)
    pts=[]
    for c in list(pg.exterior.coords)[:-1]:
        if not pts or math.hypot(c[0]-pts[-1][0],c[1]-pts[-1][1])>1e-3: pts.append(c)
    if math.hypot(pts[0][0]-pts[-1][0],pts[0][1]-pts[-1][1])<1e-3: pts.pop()
    s=cq.Workplane("XY").polyline(pts).close().extrude(rs.T_SCH).val()
    cq.exporters.export(s,O+n+".step")
    liste.append(dict(name=n,step=n+".step",dicke=rs.T_SCH,material="FR4",x=round(pg.bounds[2],2),y=round(pg.bounds[3],2),innenkonturen=0))
    print(n,"%.1f x %.1f"%(pg.bounds[2],pg.bounds[3]))
json.dump(dict(teile=liste),open(O+"bleche_liste.json","w"),indent=1)
