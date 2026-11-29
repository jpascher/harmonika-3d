import os, math, numpy as np, cadquery as cq, pyvista as pv
import registermechanik as rm, registerschieber as rs, instrument as ins
pv.OFF_SCREEN = True
INSTR=ins.erzeuge(ins.lies("/home/claude/tl.txt"))
def box(x0,x1,y0,y1,z0,z1): return cq.Solid.makeBox(x1-x0,y1-y0,z1-z0,cq.Vector(x0,y0,z0))
out,sch=rm.teile(INSTR,383.3,4.5,205.0,box)
b=0.1945; a=5.13
dk=cq.Workplane("YZ").polyline([(a+b*-110,-110),(a,0),(a+3,0),(a+3+b*-110,-110)]).close().extrude(291).translate((46,0,0)).val()
rah=box(-1,384.3,-1,4.5,0,51)
T=[(o[0],o[1],o[2]) for o in out]+[("Griffstock_Abdeckung",dk,"H"),("Verstaerkungsleiste_innen",box(4.5,378.8,4.5,47,4,9),"H"),
   ("Rahmen_hinten",rah,"H"),("Diskantboden",box(4.5,378.8,4.5,200.5,0,4),"H"),("Bodenleder",box(4.5,378.8,47,200.5,4,5),"H")]
def _cut(n_, s_):
    for nn, w_ in sch:
        if nn == n_: s_ = s_.cut(w_)
    return s_
T=[(n_, _cut(n_, s_), f_) for n_, s_, f_ in T]
T=rm.aussen(T,box)
fix=[(n,s,"Epoxy") for n,s in rs.teile(INSTR,5.0,4.5,378.8)]
G=rm.KIN["G"]
farbe={"Stahl":"#9aa3ad","Messing":"#d4ac3c","POM":"#f2f2ee","Holz":"#c49a64","Kunststoff":"#3d6fb6","Epoxy":"#4f86c6","H":"#c49a64"}
probe=cq.Compound.makeCompound([cq.Vertex.makeVertex(0,0,0),cq.Vertex.makeVertex(1,0,0),cq.Vertex.makeVertex(0,1,0),cq.Vertex.makeVertex(0,0,1)])
def matrix(n_, th):
    p=rm._lage(n_, probe, th)
    if p is None: return None
    v=[np.array(x.toTuple()) for x in p.Vertices()]
    # Reihenfolge der Vertices bleibt erhalten
    o=v[0]; M=np.eye(4); M[:3,0]=v[1]-o; M[:3,1]=v[2]-o; M[:3,2]=v[3]-o; M[:3,3]=o
    return M
def mesh(s):
    vs,fs=s.tessellate(0.08,0.3)
    pts=np.array([x.toTuple() for x in vs]); f=np.hstack([[3,*t] for t in fs])
    return pv.PolyData(pts,f)
echt={n:cq.Shape.importBrep(f"/tmp/z36/{n}.brep") for n in ("Diskantboden","Bodenleder","Griffstock_Abdeckung")}
T=[(n_, echt.get(n_, s_), f_) for n_,s_,f_ in T]
HEBEL=("Registerhebel","Registerhebel_Knopf","Registerhebel_Knopfschraube","Registerhebel_Mutter_aussen","Registerhebel_Fuehrungsbuegel","Registerhebel_Rastfeder","Registerhebel_Buegel_Schraube_1","Registerhebel_Buegel_Schraube_2")
teile=[]
for n_,s_,f_ in T+fix:
    if n_ in ("Rahmen_hinten","Verstaerkungsleiste_innen","Bodenleder"): continue
    if n_.startswith("Schraube_"): continue
    op=1.0; c_=farbe.get(f_,"#aaaaaa")
    if n_=="Griffstock_Abdeckung": op, c_ = 0.06, "#8a6a45"
    if n_=="Diskantboden": op, c_ = 0.3, "#d9b77e"
    if n_=="Bodenleder": op, c_ = 0.25, "#8a4b22"
    if n_.startswith("Registerschieber"): c_="#3f7fd0"
    if n_.startswith(HEBEL): c_ = "#ffd23f" if "Buegel" in n_ else "#ff7a1a"
    teile.append((n_, mesh(s_), c_, op))
print("Teile", len(teile))
th0=rm.TH0
def lage_schieber(n_, th):
    if not n_.startswith("Registerschieber"): return None
    a_,b_=rm.verlauf(G,th); a0,b0=rm.verlauf(G,th0)
    M=np.eye(4); M[0,3]=(a_-a0) if "_A_" in n_ else (b_-b0); return M
namen={v:k for k,v in G["REGISTER"].items()}
# Ablauf: Rast 1 -> 6 -> 1, an jeder Rast kurz halten
R=rm.RASTEN; seq=[]
def fahrt(t0,t1,n):
    for i in range(n): seq.append(t0+(t1-t0)*(0.5-0.5*math.cos(math.pi*i/n)))
for k in range(len(R)):
    seq += [R[k]]*12
    if k<len(R)-1: fahrt(R[k],R[k+1],18)
for k in range(len(R)-1,0,-1): fahrt(R[k],R[k-1],10)
seq += [R[0]]*10
print("Bilder", len(seq))
def register_bei(th):
    best=min(range(len(R)), key=lambda k: abs(R[k]-th))
    if abs(R[best]-th)>0.3: return ""
    ia,ib=rm.FOLGE[best]; return f"Rast {best+1}: {namen[(G['RA'][ia],G['RB'][ib])]}"
os.makedirs("/tmp/frames",exist_ok=True)
pl=pv.Plotter(off_screen=True, window_size=(1600,900)); pl.set_background("#20242a")
akt=[]
for n_,m,c,op in teile:
    akt.append((n_, pl.add_mesh(m,color=c,opacity=op,smooth_shading=False)))
pl.camera_position=[(191.7,250,420),(191.7,95,0),(0,0,1)]
pl.camera.zoom(1.0)
txt=pl.add_text("",position="upper_left",font_size=16,color="white")
pl.add_text("Registermechanik Markus (knick_c, Kugelgelenkstangen)",position="upper_right",font_size=11,color="#bbbbbb")
M0c={}
import sys
if len(sys.argv)>1: seq=[seq[int(j)] for j in sys.argv[1].split(",")]
for i,th in enumerate(seq):
    for n_,actor in akt:
        if n_.startswith("Registerschieber"): M=lage_schieber(n_,th); M0=np.eye(4)
        else:
            M=matrix(n_,th)
            if M is None: continue
            if n_ not in M0c: M0c[n_]=matrix(n_,th0)
            M0=M0c[n_]
        actor.user_matrix = M @ np.linalg.inv(M0)
    txt.SetText(2, f"Hebel {th:+5.1f} Grad   {register_bei(th)}")
    pl.render()
    pl.screenshot(f"/tmp/frames/f{i:04d}.png")
print("fertig")
