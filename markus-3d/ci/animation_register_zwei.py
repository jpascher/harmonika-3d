# 18.12.2026 (Johann): Animation der Registerschaltung, Variante zwei (Nockenscheiben). Zuerst werden die Stimmstoecke
# ausgebaut (heben ab und verschwinden) und die Seitenteile (Rahmen, Verdeck, Stuetzen) weggenommen, dann schaltet der
# Daumenhebel alle Rasten durch (Wellen drehen, Zapfen schieben die Schieber) und wieder zurueck.
#   SCHIEBER=1 REG_Z_PK=25 REG_HEBEL=knick_c python3 animation_register_zwei.py <Modell.step> <Tastenliste> <ziel.mp4>
# Laeuft in markus-3d/diskant/disk (Generator-Module). Bild 1280x720, 30 fps.
import os, sys, re, math, subprocess, tempfile, shutil
import numpy as np, cadquery as cq, pyvista as pv
sys.path.insert(0, os.getcwd())
import instrument as ins, registermechanik as rm, registermechanik_zwei as rz
pv.OFF_SCREEN = True
modell, liste, ziel = sys.argv[1:4]
B_, H_, FPS = 1280, 720, 30

# ---- Kinematik wie im Generator (setzt rm.KIN, Rasten, Hub)
I = ins.erzeuge(ins.lies(liste)); L = round(I["gehaeuse_x"], 2)
def box(x0, x1, y0, y1, z0, z1): return cq.Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, cq.Vector(x0, y0, z0))
rm.teile(I, L, 5.5 - 1.0, 205.0, box)
TH0, RASTEN = rm.TH0, list(rm.RASTEN)
NAMEN = [{"L": "nur L", "L+R": "L + R (Tremolo)", "L+R+M": "L + R + M", "L+M": "L + M (Oktave)"}.get(rz.NAMEN2[f], rz.NAMEN2[f]) for f in rz.FOLGE2]

# ---- Teile aus dem Modell
def blaetter(a, loc=None):
    loc = (loc * a.loc) if loc is not None else a.loc
    out = []
    if a.obj is not None:
        for o in (a.obj.vals() if isinstance(a.obj, cq.Workplane) else [a.obj]):
            if isinstance(o, cq.Shape): out.append((a.name, o.moved(loc)))
    for c in a.children: out += blaetter(c, loc)
    return out
CACHE = os.environ.get("CACHE", ziel + ".netze.vtm")      # Netze zwischenspeichern (Import des Modells dauert lange)
if os.path.exists(CACHE):
    _mb = pv.read(CACHE); alle = [(_mb.get_block_name(i), _mb[i]) for i in range(_mb.n_blocks)]
    print("Netze aus", CACHE, len(alle))
else:
    alle = blaetter(cq.Assembly.importStep(modell))
    print("Teile im Modell:", len(alle))
STIMM = re.compile(r"^(Schieber_\d|Stimmstock_|Stimmplatte|Platte_|Schraube_Schieber|Schraube_Stimmstock|Stimmstock)", re.I)
SEITE = re.compile(r"^(Rahmen_(links|rechts|vorne)|Rahmenleiste|Verdeck|Schraube_Stuetze|Balg|Eckverzierung|Blume|Ring)", re.I)
WEG = re.compile(r"^(Hebel_R|Griffstock|Knopf|Kunststoff|Dreieck|Schraube_Griffstock|Schraube_Kunststoff|Schraube_Boden)", re.I)  # Diskantmechanik aussen: nicht zeigen
FARBE = {"Holz": "#c49a64", "Stahl": "#9aa3ad", "Messing": "#d4ac3c", "POM": "#f2f2ee", "Epoxy": "#3f7fd0"}
def farbe(n):
    if n.startswith("Registerschieber"): return "#3f7fd0", 1.0
    if n.startswith("Register_Nocken"): return "#7f8a96", 1.0
    if n.startswith("Register_Zwei_Welle") and "Arm" in n: return "#d4ac3c", 1.0
    if n.startswith("Register_Zwei_Leiste"): return "#e0b84a", 1.0
    if n.startswith("Registerhebel"): return "#ff7a1a", 1.0
    if n.startswith("Register_Wellenstuetze") or n.startswith("Register_Stangenlager"): return "#f2f2ee", 1.0
    if n.startswith("Register"): return "#9aa3ad", 1.0
    if n == "Diskantboden": return "#d9b77e", 1.0
    if n == "Bodenleder": return "#8a4b22", 1.0
    if STIMM.match(n): return "#c49a64", 1.0
    if n.startswith("Verdeck"): return "#b8bcc2", 1.0
    return "#b08a5a", 1.0

def mesh(s):
    vs, fs = s.tessellate(float(os.environ.get("TOL", "0.05")), float(os.environ.get("ATOL", "0.3")))
    if not fs: return None
    return pv.PolyData(np.array([v.toTuple() for v in vs]), np.hstack([[3, *t] for t in fs])).compute_normals(split_vertices=True, feature_angle=35)

probe = cq.Compound.makeCompound([cq.Vertex.makeVertex(0, 0, 0), cq.Vertex.makeVertex(1, 0, 0), cq.Vertex.makeVertex(0, 1, 0), cq.Vertex.makeVertex(0, 0, 1)])
def matrix(n, th):
    if n.startswith("Registerschieber"):
        r, m = rz.zustand_th(rm, th); r0, m0 = rz.zustand_th(rm, TH0); hub = rm.KIN["zwei"]["hub"]
        M = np.eye(4); M[0, 3] = -hub * ((r - r0) if "_R_" in n else (m - m0)); return M
    p = rm._lage(n, probe, th)
    if p is None: return None
    v = [np.array(x.toTuple()) for x in p.Vertices()]
    o = v[0]; M = np.eye(4); M[:3, 0] = v[1] - o; M[:3, 1] = v[2] - o; M[:3, 2] = v[3] - o; M[:3, 3] = o
    return M

pl = pv.Plotter(off_screen=True, window_size=(B_, H_)); pl.set_background("#f4f1ea", top="#dfe6ee")
pl.enable_anti_aliasing("msaa", multi_samples=8)
akt = []   # (name, actor, gruppe)
netze = []
for n, s in alle:
    if WEG.match(n) or n.startswith("Rahmen_hinten"): continue
    if isinstance(s, pv.DataSet): mh = s
    else:
        if s.BoundingBox().zmin < -3 and not n.startswith("Register"): continue        # Klappen, Polster, Hebel unter dem Boden
        mh = mesh(s)
    if mh is None: continue
    netze.append((n, mh))
    if len(netze) % 25 == 0: print("  Netze:", len(netze), n, flush=True)
    c, op = farbe(n)
    gr = "stimm" if STIMM.match(n) else ("seite" if SEITE.match(n) else ("reg" if (n.startswith("Register") or n.startswith("Registerschieber")) else "fest"))
    a = pl.add_mesh(mh, color=c, opacity=op, smooth_shading=True, specular=0.25, specular_power=20)
    akt.append((n, a, gr))
if not os.path.exists(CACHE):
    _mb = pv.MultiBlock()
    for n, mh in netze: _mb.append(mh, n)
    _mb.save(CACHE); print("Netze gespeichert:", CACHE)
if os.environ.get("NUR_NETZE"): sys.exit(0)
print("gezeigt:", len(akt), {g: sum(1 for _, _, g_ in akt if g_ == g) for g in ("stimm", "seite", "reg", "fest")})
pl.add_light(pv.Light(position=(L / 2, -300, 500), focal_point=(L / 2, 100, 0), intensity=0.55))

def kamera(a):
    """a = 0: ganzer Diskant schraeg von oben; a = 1: nah an der Registermechanik (grosses X)"""
    g = lambda u, v: u + (v - u) * a
    xr = rm.KIN["zwei"]["xs"] if "zwei" in rm.KIN else L - 40
    f0, p0 = (L / 2, 100, 10), (L / 2 - 60, -260, 330)
    f1, p1 = (L * 0.72, 60, 12), (L * 0.52, -175, 200)
    pl.camera.focal_point = tuple(g(u, v) for u, v in zip(f0, f1)); pl.camera.position = tuple(g(u, v) for u, v in zip(p0, p1))
    pl.camera.up = (0, 0, 1)

def ein(x): return 0.5 - 0.5 * math.cos(math.pi * max(0.0, min(1.0, x)))
def setze(th, t_stimm, t_seite):
    for n, a, gr in akt:
        M = np.eye(4)
        if gr == "reg":
            M_ = matrix(n, th)
            if M_ is not None: M = M_
        if gr == "stimm":
            M[2, 3] = 140 * ein(t_stimm); a.GetProperty().SetOpacity(1.0 - ein((t_stimm - 0.45) / 0.55))
            a.SetVisibility(t_stimm < 0.999)
        if gr == "seite":
            n_ = n.lower(); d = (-1 if "links" in n_ else 1 if "rechts" in n_ else 0, 1 if ("vorne" in n_ or n_.startswith(("blume", "ring"))) else 0, 1 if n_.startswith("verdeck") else 0)
            M[0, 3], M[1, 3], M[2, 3] = 120 * ein(t_seite) * d[0], 120 * ein(t_seite) * d[1], 80 * ein(t_seite) * d[2]
            a.GetProperty().SetOpacity(1.0 - ein((t_seite - 0.4) / 0.6)); a.SetVisibility(t_seite < 0.999)
        a.user_matrix = M

# ---- Ablauf
bilder = []      # (th, t_stimm, t_seite, kamera, text)
def halte(n, *z): bilder.extend([z] * n)
halte(30, TH0, 0, 0, 0, "Diskant mit Registerschaltung (Variante zwei)")
for i in range(60): bilder.append((TH0, i / 59, 0, 0, "Stimmstoecke ausbauen"))
for i in range(45): bilder.append((TH0, 1, i / 44, 0, "Seitenteile weg"))
for i in range(45): bilder.append((TH0, 1, 1, ein(i / 44), "Registermechanik"))
seq = list(range(len(RASTEN))) + list(range(len(RASTEN) - 2, -1, -1))
for j, k in enumerate(seq):
    halte(36, RASTEN[k], 1, 1, 1, f"Rast {k + 1}: {NAMEN[k]}")
    if j < len(seq) - 1:
        k2 = seq[j + 1]
        for i in range(30): bilder.append((RASTEN[k] + (RASTEN[k2] - RASTEN[k]) * ein(i / 29), 1, 1, 1, f"Rast {k + 1} -> {k2 + 1}"))
print("Bilder:", len(bilder), "=", round(len(bilder) / FPS, 1), "s")

tmp = ziel + ".tmp.mp4"
ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{B_}x{H_}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
nur = os.environ.get("NUR_BILDER")           # z. B. "0,100,200": nur diese Bilder als PNG (Probe)
for i, (th, ts, tw, ka, t) in enumerate(bilder):
    if nur and str(i) not in nur.split(","): continue
    setze(th, ts, tw); kamera(ka); pl.add_text(t, position=(30, H_ - 60), font_size=16, color="#222222", name="titel"); pl.render()
    img = pl.screenshot(return_img=True)
    if nur: import imageio; imageio.imwrite(f"{ziel}_{i:04d}.png", img); continue
    ff.stdin.write(np.ascontiguousarray(img[:, :, :3]).tobytes())
ff.stdin.close(); r = ff.wait()
if not nur and r == 0: os.replace(tmp, ziel); print("geschrieben:", ziel)
