import cadquery as cq, math, registermechanik as rm, registerschieber as rs, instrument as ins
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
fix=[(n,s,"E") for n,s in rs.teile(INSTR,5.0,4.5,378.8)]
T=rm.aussen(T,box)
k=[]
for i,(a_,sa,_) in enumerate(T):
    if not a_.startswith("Regist"): continue
    for j,(b2,sb,_) in enumerate(T+fix):
        if j==i or (j<len(T) and b2.startswith("Regist") and j<i): continue
        try: v=sa.intersect(sb).Volume()
        except Exception: v=-1
        if v>0.05 or v<0: k.append((a_,b2,round(v,2)))
print("statisch", k)
print("wege", rm.wege(INSTR,383.3,T+fix))
