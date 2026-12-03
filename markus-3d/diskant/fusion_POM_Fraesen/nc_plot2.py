import re, json, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from shapely.geometry import Polygon
from shapely.affinity import translate
D="/mnt/user-data/uploads/ACAD-DWG/0-Markus-3D/Fraesen/Register_POM/NC"
U=json.load(open("/mnt/user-data/outputs/pom/pom_umriss.json")); L=json.load(open("/tmp/pom/pom_liste.json"))
def wege(f):
    x=yy=z=None; seg=[]; cur=[]
    for l in open(f):
        if l.startswith("("): continue
        m=re.findall(r"([XYZ])(-?[\d.]+)",l)
        if not m: continue
        for k,v in m:
            if k=="X": x=float(v)
            if k=="Y": yy=float(v)
            if k=="Z": z=float(v)
        if x is None or yy is None or z is None: continue
        if z<-0.05: cur.append((x,yy,z))
        elif cur: seg.append(cur); cur=[]
    if cur: seg.append(cur)
    return seg
fig,axs=plt.subplots(2,1,figsize=(16,11)); res={}
for ax,(g,pref) in zip(axs,(("B","B_links"),("A","A_rechts"))):
    teile=[T for T in L["teile"] if T["name"].startswith("Register_Fuehrungstraeger_"+g)]
    maxlen=max(T["x"] for T in teile); y=0; polys=[]
    for T in teile:
        p=translate(Polygon(U[T["name"]]), -(maxlen+2), y+2); polys.append(p); y+=T["y"]+5
        ax.fill(*p.exterior.xy, color="#ddd", ec="g", lw=0.8)
    for f,c,lw in (("_1_T6","tab:orange",0.4),("_2_T1-5","tab:blue",0.2),("_4_T2","k",0.9)):
        for s in wege(f"{D}/{pref}{f}.tap"):
            xs,ys,zs=zip(*s); ax.plot(xs,ys,color=c,lw=lw)
    ax.set_aspect("equal"); ax.set_title(pref+": grau/gruen Teilumriss, unter Z0: orange T6, blau T1,5, schwarz T2"); ax.grid(alpha=0.3)
plt.tight_layout(); plt.savefig("/mnt/user-data/outputs/NC_Wege_POM.png",dpi=130)

from shapely.geometry import Point
from shapely.ops import unary_union
import collections
for g,pref in (("B","B_links"),("A","A_rechts")):
    teile=[T for T in L["teile"] if T["name"].startswith("Register_Fuehrungstraeger_"+g)]
    maxlen=max(T["x"] for T in teile); y=0; P=[]
    for T in teile:
        P.append(translate(Polygon(U[T["name"]]), -(maxlen+2), y+2)); y+=T["y"]+5
    fp=unary_union(P)
    for f in ("_1_T6","_2_T1-5","_4_T2"):
        h=collections.Counter(); n=0
        for s in wege(f"{D}/{pref}{f}.tap"):
            for x,yy,z in s:
                d=fp.distance(Point(x,yy)); inside=fp.contains(Point(x,yy))
                key=("innen" if inside else "aussen %.1f"%round(d*2)/2 if False else ("innen" if inside else "aussen")) 
                if not inside: h[round(z,1)]+=1
                n+=1
        print(pref+f, "Punkte", n, "ausserhalb der Teile nach Z:", sorted(h.items())[:12])

print("--- T2 Abstand Fraesermitte zum Umriss (soll 1,0 aussen) ---")
for g,pref in (("B","B_links"),("A","A_rechts")):
    teile=[T for T in L["teile"] if T["name"].startswith("Register_Fuehrungstraeger_"+g)]
    maxlen=max(T["x"] for T in teile); y=0; P=[]
    for T in teile:
        P.append(translate(Polygon(U[T["name"]]), -(maxlen+2), y+2)); y+=T["y"]+5
    fp=unary_union(P); innen=0; ds=[]
    for s in wege(f"{D}/{pref}_4_T2.tap"):
        for x,yy,z in s:
            p=Point(x,yy)
            if fp.contains(p): innen+=1
            else: ds.append(fp.distance(p))
    import numpy as np; ds=np.array(ds)
    print(pref, "innerhalb:", innen, "Abstand min %.2f median %.2f max %.2f"%(ds.min(),np.median(ds),ds.max()))
