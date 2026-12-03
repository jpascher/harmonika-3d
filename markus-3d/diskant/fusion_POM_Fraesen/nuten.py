import json, cadquery as cq
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.gp import gp_Pnt
from OCP.TopAbs import TopAbs_IN
R=0.75; out={}
for n in ['Register_Fuehrungstraeger_B','Register_Fuehrungstraeger_A']:
    s=cq.importers.importStep(f'/tmp/pom/{n}.step').val(); zt=s.BoundingBox().zmax; zb=zt-1.1
    cl=BRepClass3d_SolidClassifier(s.wrapped)
    def fest(x,y,z): cl.Perform(gp_Pnt(x,y,z),1e-6); return cl.State()==TopAbs_IN
    segs=[]
    for f in s.Faces():
        if f.geomType()!='PLANE' or abs(f.normalAt().z)<0.99: continue
        b=f.BoundingBox()
        if abs(b.zmin-zb)>0.05: continue
        lx = b.xlen>=b.ylen; w=min(b.xlen,b.ylen)
        zc=(zb+zt)/2
        if lx:
            xm=(b.xmin+b.xmax)/2; lo=fest(xm,b.ymin-0.1,zc); hi=fest(xm,b.ymax+0.1,zc)
            if lo and hi: yc=(b.ymin+b.ymax)/2
            elif lo: yc=b.ymin+R
            elif hi: yc=b.ymax-R
            else: yc=(b.ymin+b.ymax)/2
            ends=[b.xmin+R if fest(b.xmin-0.1,yc,zc) else b.xmin-R-0.2, b.xmax-R if fest(b.xmax+0.1,yc,zc) else b.xmax+R+0.2]
            seg=[ends[0],yc,ends[1],yc]
        else:
            ym=(b.ymin+b.ymax)/2; lo=fest(b.xmin-0.1,ym,zc); hi=fest(b.xmax+0.1,ym,zc)
            xc=(b.xmin+b.xmax)/2 if (lo and hi) or not (lo or hi) else (b.xmin+R if lo else b.xmax-R)
            ends=[b.ymin+R if fest(xc,b.ymin-0.1,zc) else b.ymin-R-0.2, b.ymax-R if fest(xc,b.ymax+0.1,zc) else b.ymax+R+0.2]
            seg=[xc,ends[0],xc,ends[1]]
        segs.append([round(v,4) for v in seg])
        print(n, "Nut", "breit %.2f"%w, "Seiten fest", (lo,hi), "Bahn", [round(v,2) for v in seg])
    out[n]={"z":round(zb,4),"bahnen":segs}
json.dump(out,open("/mnt/user-data/outputs/pom/pom_nuten.json","w"))
