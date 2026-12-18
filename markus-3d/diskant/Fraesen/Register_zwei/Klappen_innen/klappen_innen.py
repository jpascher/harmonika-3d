# Klappen innere Reihe Register zwei: Fraes- (Holz 4 mm) und Laserdaten (Filz/Leder), 18.12.2026
import math, ezdxf
from shapely.geometry import Polygon
from shapely import affinity
ANZ = 14                     # 12 Klappen innere Reihe (11 Reihe 4 + Des-Klappe) + 2 Reserve
R_RAND = 2.5                 # Dichtrand um die Oeffnungen
HULL = [(-9,1.6),(-4,-11.4),(4,-11.4),(9,1.6),(9,11.4),(-9,11.4)]   # Huelle der drei Oeffnungen 8 x 9,8, CCW
WZ = 2.4; T_HOLZ = 4.0; UNTERLAGE = 1.0; ZUST = 2.0; F, FP = 800, 300; Z_SICHER = 3.0
RAND_ROH = 5.0
def kontur(R, hull=HULL):
    """[(x,y,bulge)] Huelle + R mit Boegen R an den Ecken, CCW"""
    n=len(hull); out=[]
    for i in range(n):
        p=hull[i]; a=hull[i-1]; b=hull[(i+1)%n]
        def no(u,v):
            dx,dy=v[0]-u[0],v[1]-u[1]; L=math.hypot(dx,dy); return (dy/L,-dx/L)
        n1=no(a,p); n2=no(p,b)
        ang=math.atan2(n1[0]*n2[1]-n1[1]*n2[0], n1[0]*n2[0]+n1[1]*n2[1])
        out.append((p[0]+R*n1[0],p[1]+R*n1[1],math.tan(ang/4),p)); out.append((p[0]+R*n2[0],p[1]+R*n2[1],0.0,None))
    return out
def poly(R): 
    return Polygon(kontur(R)[0:1] and [(x,y) for x,y,_,_ in kontur(R)]).buffer(0) if False else Polygon(HULL).buffer(R,64)
def anordnung(abstand):
    """abwechselnd gedreht, ineinander verschachtelt; liefert [(dx,dy,dreh)] mit min. Abstand 'abstand' zwischen den Konturen"""
    P=poly(R_RAND); Q=affinity.rotate(P,180,origin=(0,0))
    # Teilung in X fuer Paar P/Q
    def min_dx(A,B):
        lo,hi=0,40
        for _ in range(40):
            m=(lo+hi)/2
            if A.distance(affinity.translate(B,m,0))>=abstand: hi=m
            else: lo=m
        return hi
    px=min_dx(P,Q)            # P -> Q
    reihe=[(i*px,0,i%2*180) for i in range(7)]
    # zweite Reihe gleich, in Y so dicht wie moeglich
    shapes=[affinity.translate(P if d==0 else Q,x,y) for x,y,d in reihe]
    from shapely.ops import unary_union
    U=unary_union(shapes)
    lo,hi=0,60
    for _ in range(40):
        m=(lo+hi)/2
        if U.distance(affinity.translate(U,0,m))>=abstand: hi=m
        else: lo=m
    pos=reihe+[(x,y+hi,d) for x,y,d in reihe]
    return pos[:ANZ]
def lage(pos, R):
    """Konturen in Rohteilkoordinaten (Nullpunkt Rohteilecke links vorne, alles im Positiven)"""
    allp=[affinity.translate(affinity.rotate(poly(R),d,origin=(0,0)),x,y) for x,y,d in pos]
    x0=min(p.bounds[0] for p in allp); y0=min(p.bounds[1] for p in allp)
    return x0, y0
def punkte(R, x, y, d, ox, oy):
    c,s=math.cos(math.radians(d)),math.sin(math.radians(d))
    return [((c*px-s*py)+x-ox,(s*px+c*py)+y-oy,b,(None if ctr is None else ((c*ctr[0]-s*ctr[1])+x-ox,(s*ctr[0]+c*ctr[1])+y-oy))) for px,py,b,ctr in kontur(R)]
import os, sys
OUT = sys.argv[1] if len(sys.argv)>1 else "."
os.makedirs(OUT, exist_ok=True)
def dxf_lage(name, pos, layer, roh=None, text=""):
    d=ezdxf.new('R2010'); d.units=ezdxf.units.MM; m=d.modelspace()
    d.layers.add(layer,color=1); d.layers.add('Rohteil',color=8); d.layers.add('Text',color=7); d.layers.add('Oeffnungen-Referenz',color=30)
    x0,y0=lage(pos,R_RAND); ox,oy=x0-RAND_ROH,y0-RAND_ROH
    for i,(x,y,dd) in enumerate(pos):
        m.add_lwpolyline([(px,py,0,0,b) for px,py,b,_ in punkte(R_RAND,x,y,dd,ox,oy)],format='xyseb',close=True,dxfattribs={'layer':layer})
    if roh:
        W,H=roh; m.add_lwpolyline([(0,0),(W,0),(W,H),(0,H)],close=True,dxfattribs={'layer':'Rohteil'})
    if text: m.add_text(text,height=2.5,dxfattribs={'layer':'Text'}).set_placement((0,-6))
    d.saveas(os.path.join(OUT,name)); return ox,oy
# --- Fraesen: Abstand zwischen den Konturen = Werkzeug + 1,6 ---
pos_f=anordnung(WZ+1.6)
x0,y0=lage(pos_f,R_RAND)
allp=[affinity.translate(affinity.rotate(poly(R_RAND),d,origin=(0,0)),x,y) for x,y,d in pos_f]
W=max(p.bounds[2] for p in allp)-x0+2*RAND_ROH; H=max(p.bounds[3] for p in allp)-y0+2*RAND_ROH
ox,oy=dxf_lage("Klappen_innen_Fraesen_Holz4.dxf",pos_f,"Kontur_aussen_Fraeser2,4",roh=(W,H),
               text="Klappen innere Reihe Register zwei, %d Stk (12 + 2 Reserve), Holz 4 mm, Rohteil %.0f x %.0f, Nullpunkt Rohteilecke links vorne, Z0 Oberkante"%(ANZ,W,H))
# --- NC (Mach3, wie CamBam): je Klappe komplett, entfernteste zuerst (Bezug bleibt die Rohteilecke) ---
tiefen=[]; z=0.0; zend=-(T_HOLZ+UNTERLAGE)
while z>zend+1e-9: z=max(z-ZUST,zend); tiefen.append(z)
def bahn(x,y,dd):
    """Werkzeugmitte: Kontur + WZ/2, gegenlaeufig = im Uhrzeigersinn (aussen, M3)"""
    pts=punkte(R_RAND+WZ/2,x,y,dd,ox,oy)        # CCW
    return pts
L=["( Klappen innere Reihe Register zwei - %d Stk, Holz 4 mm )"%ANZ,"( Rohteil %.1f x %.1f, Nullpunkt Rohteilecke links vorne, Z0 Oberkante Holz )"%(W,H),
   "( T0 : %.1f  Profil aussen gegenlaeufig, F%d / Eintauchen F%d, Zustellung %.1f, Endtiefe %.1f = %.1f + %.1f Unterlage, keine Haltestege )"%(WZ,F,FP,ZUST,zend,T_HOLZ,UNTERLAGE),
   "G21 G90 G64 G40","G0 Z%.1f"%Z_SICHER,"T0 M6","G17","M3 S1000"]
reihen=sorted(range(len(pos_f)),key=lambda i:-(pos_f[i][1]*1000+pos_f[i][0]))   # hinten/rechts zuerst, zur Rohteilecke hin
for k,i in enumerate(reihen):
    x,y,dd=pos_f[i]; P=bahn(x,y,dd)
    # im Uhrzeigersinn: Punktfolge umkehren; Boegen: Mittelpunkt = Hull-Ecke
    seq=[]   # (x,y, arc_center or None) Segment endet in (x,y)
    n=len(P)
    rev=list(reversed(P))
    # P: Paare (Bogenanfang mit Mittelpunkt, Bogenende). CCW: Bogen von P[2i] nach P[2i+1] um ctr; Linie von P[2i+1] nach P[2i+2]
    start=P[1][:2]  # Bogenende -> wir starten hier und fahren rueckwaerts (CW)
    L.append("( Klappe %d / %d )"%(k+1,len(pos_f)))
    L.append("G0 X%.4f Y%.4f"%start); L.append("G0 Z%.1f"%(Z_SICHER-1))
    for zt in tiefen:
        L.append("G1 F%d Z%.4f"%(FP,zt)); first=True
        # CW-Weg: von P[1] Bogen zurueck nach P[0] (G2 um ctr), dann Linie nach P[-1], Bogen P[-1]->P[-2]? 
        j=1
        for step in range(n//2):
            a_end=P[(j-1)%n]; ctr=P[(j-1)%n][3]          # Bogen von P[j] (Ende) nach P[j-1] (Anfang) um ctr, CW
            cur=P[j%n]
            L.append("G2 F%d X%.4f Y%.4f I%.4f J%.4f"%(F,a_end[0],a_end[1],ctr[0]-cur[0],ctr[1]-cur[1]) if first else "G2 X%.4f Y%.4f I%.4f J%.4f"%(a_end[0],a_end[1],ctr[0]-cur[0],ctr[1]-cur[1]))
            first=False
            nxt=P[(j-2)%n]                                # Linie zum vorigen Bogenende
            L.append("G1 X%.4f Y%.4f"%(nxt[0],nxt[1]))
            j-=2
    L.append("G0 Z%.1f"%Z_SICHER)
L+=["M5","M30",""]
open(os.path.join(OUT,"Klappen_innen_Holz4_T24.nc"),"w",newline="\r\n").write("\n".join(L))
# --- Laser: Filz und Leder, gleiche Groesse wie die Klappe (wie im Modell), 1,5 mm Abstand ---
pos_l=anordnung(1.5)
for mat in ("Filz","Leder"):
    dxf_lage("Klappen_innen_Laser_%s.dxf"%mat,pos_l,"Laser_schneiden",text="Klappen innere Reihe Register zwei - %s, %d Stk, Kontur = Klappe (23,0 x 27,8)"%(mat,ANZ))
print("Rohteil Fraesen %.1f x %.1f, Tiefen %s"%(W,H,tiefen))
xl,yl=lage(pos_l,R_RAND); pl=[affinity.translate(affinity.rotate(poly(R_RAND),d,origin=(0,0)),x,y) for x,y,d in pos_l]
print("Laserlage %.1f x %.1f"%(max(p.bounds[2] for p in pl)-xl,max(p.bounds[3] for p in pl)-yl))
