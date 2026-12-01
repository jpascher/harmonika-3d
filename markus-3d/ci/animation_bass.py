# Animation eines Bassteils: geoeffnete Bassmechanik (ohne Bassdeckel, Abdeckplatten, Fuesse, Rosetten),
# Kamera faehrt um das Bassteil, ueber die Mechanik und zur Knopfseite (Johann 30.11.2026).
# Mit Teil "diskant": Diskantteil ohne Verdeck, Blick auf Knoepfe, Hebel und Klappen (Verdeckseite = -Z wie beim Bassdeckel).
#   python3 animation_bass.py modell.step animation.mp4 [Titel] [Sekunden] [bass|diskant]
# Modellkoordinaten: X Laenge, Y Tiefe (0 hinten, B vorne = Knopfseite), Z ab Deckel aussen (Deckelseite = -Z).
import sys, os, re, subprocess, tempfile, shutil
os.environ.setdefault("PYVISTA_OFF_SCREEN", "true")
import cadquery as cq, trimesh, numpy as np, pyvista as pv

step, mp4 = sys.argv[1:3]
titel = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(step)[:-5].replace("_", " ")
sek = float(sys.argv[4]) if len(sys.argv) > 4 else 16.0
teil = sys.argv[5] if len(sys.argv) > 5 else "bass"
balg = len(sys.argv) > 6 and sys.argv[6] == "balg"     # 01.12.2026: Kamerafahrt auf der Balgseite (Stimmplatten, Kammern)
FPS = 25

tmp = tempfile.mkdtemp()
glb = os.path.join(tmp, "m.glb")
cq.Assembly.importStep(step).export(glb, tolerance=0.6, angularTolerance=0.5)
szene = trimesh.load(glb, force="scene")
WEG = re.compile(r"^(Bassdeckel|Deckel$|Deckel_|Deckelschieber|Abdeckplatte|Abdeckung|Rosette|Gaze_Rosette|Fuss|Eckverzierung)") if teil == "bass" \
      else re.compile(r"^(Verdeck|Deckplatte|Blume|Schraube_Stuetze|Blech_|Verdeckstuetze)")
if balg: WEG = re.compile(r"^(Balg|Balgrahmen_Leder)")                   # Balgseite: nichts Wesentliches ausblenden
gruppen = {}
for knoten in szene.graph.nodes_geometry:
    T_, g_ = szene.graph[knoten]
    name = re.sub(r"_[0-9a-f]{6}$", "", str(knoten))
    if WEG.search(name.split("/")[-1]): continue
    m0 = szene.geometry[g_]
    if len(m0.faces) == 0: continue
    m = m0.copy(); m.apply_transform(T_)
    if teil == "bass" and not balg and m.bounds[1][1] <= 4.6 and not name.startswith("Luft"): continue   # alles in der Deckelebene (Z 0-4, z. B. Leder unter dem Deckel)
    farbe = (179, 179, 179)
    try:
        f_ = np.asarray(m.visual.material.baseColorFactor[:3], float)
        farbe = tuple(int(round(v)) for v in (f_ if f_.max() > 1 else f_ * 255))
    except Exception:
        try: farbe = tuple(int(v) for v in m.visual.main_color[:3])
        except Exception: pass
    gruppen.setdefault(farbe, []).append(trimesh.Trimesh(m.vertices, m.faces, process=False))

def g(v): return np.array([v[0], v[2], -v[1]], float)          # Modell -> GLB (X, Z, -Y)

pl = pv.Plotter(off_screen=True, window_size=(1280, 720))
pl.set_background("#f4efe7", top="#ffffff")
alle = []
for farbe, teile in gruppen.items():
    netz = trimesh.util.concatenate(teile); alle.append(netz)
    pl.add_mesh(pv.wrap(netz), color=tuple(v / 255 for v in farbe), smooth_shading=False)
pl.add_text(titel, position="upper_left", font_size=12, color="#3e2a17")
pl.add_text("Balgseite: Stimmplatten und Kammern" if balg and teil == "bass" else "Balgseite: Stimmstoecke und Stimmplatten" if balg
            else "Bassmechanik geoeffnet (ohne Deckel)" if teil == "bass" else "Diskant ohne Verdeck", position="lower_left", font_size=9, color="#7a6a58")
lo, hi = np.min([n.bounds[0] for n in alle], axis=0), np.max([n.bounds[1] for n in alle], axis=0)
c0 = (lo + hi) / 2; R = np.linalg.norm(hi - lo) / 2
L = hi[0] - lo[0]
oben = g((0, 0, -1)) if not balg else g((0, 0, 1))              # Deckelseite oben (Bassteil liegt auf der Balgseite); Balgseite umgekehrt

def smooth(t): return t * t * (3 - 2 * t)
def richtung(az, el):                                           # Blick von der Deckelseite: az um die Z-Achse, el ueber der Deckelebene
    a, e = np.radians(az), np.radians(-el if balg else el)
    return g((np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), -np.sin(e)))   # Kameraposition relativ zur Mitte (Einheitsvektor)

# Kamerafahrt: (Anteil der Zeit, Azimut, Elevation, Abstand*R, Blickpunkt-Verschiebung in X als Anteil der Laenge)
KEYS = [(0.00, -35, 35, 2.6, 0.0), (0.30, 215, 45, 2.6, 0.0),  # Rundflug (von vorne links ueber hinten nach vorne rechts)
        (0.42, 180, 80, 1.9, 0.0),                                # senkrecht auf die Mechanik
        (0.55, 180, 68, 1.45, -0.28), (0.72, 180, 68, 1.45, 0.28),  # nah ueber die Mechanik, von links nach rechts
        (0.86, 0, 25, 1.7, 0.0),                                   # zur Knopfseite
        (1.00, -35, 35, 2.6, 0.0)]
def kamera(t):
    for (t0, *k0), (t1, *k1) in zip(KEYS, KEYS[1:]):
        if t <= t1:
            s = smooth((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            return [a + (b - a) * s for a, b in zip(k0, k1)]
    return KEYS[-1][1:]

rahmen = os.path.join(tmp, "f"); os.makedirs(rahmen)
n = int(sek * FPS)
for i in range(n):
    az, el, ab, dx = kamera(i / (n - 1))
    fp = c0 + g((dx * L, 0, 0))
    pl.camera.focal_point = tuple(fp)
    pl.camera.position = tuple(fp + richtung(az, el) * ab * R)
    pl.camera.up = tuple(oben)
    pl.camera.view_angle = 30
    pl.render()
    pl.screenshot(os.path.join(rahmen, f"{i:04d}.png"))
pl.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(rahmen, "%04d.png"),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], check=True)
shutil.rmtree(tmp)
print(f"MP4 {mp4} {os.path.getsize(mp4) / 1e6:.1f} MB, {n} Bilder")
