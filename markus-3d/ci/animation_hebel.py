# Animation der Bassmechanik in Bewegung (Johann 30.11.2026): Bassteil ohne Deckel, jeder Knopf wird nacheinander
# gedrueckt - Knopf, Druckstange und Gelenkkopf schieben, Achse mit Schenkeln, Gelenkgabel und Klappe dreht sich -
# zuletzt die Lufttaste (Lufthebel mit Luftklappe). Erste Fassung fuer die Standardmechanik (Helikon 4/4, 4/5,
# Variante 3: Teilenamen Achse_i, Schenkel_Knopf_i_R.., Gelenkgabel_i_R.., Gelenkkopf_i_R.., Schenkel_Klappe_i).
#   python3 animation_hebel.py modell.step animation.mp4 [Titel] [kinematik.json]
# 01.12.2026: mit kinematik.json (vom Bass-Generator geschrieben: je Achse Drehachse, Winkel, drehende und geschobene Teile)
# fuer alle Bassteile; ohne die Datei Namensregeln der Standardmechanik (Helikon 4/4, 4/5).
# Modellkoordinaten: X Laenge, Y Tiefe (Knoepfe vorne bei grossem Y), Z ab Deckel aussen (Deckelseite = -Z).
import sys, os, re, subprocess, tempfile, shutil, math
os.environ.setdefault("PYVISTA_OFF_SCREEN", "true")
import cadquery as cq, trimesh, numpy as np, pyvista as pv

step, mp4 = sys.argv[1:3]
titel = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else os.path.basename(step)[:-5].replace("_", " ")
KIN = sys.argv[4] if len(sys.argv) > 4 and os.path.exists(sys.argv[4]) else ""
FPS, HUB = int(os.environ.get("FPS", "25")), 5.0                       # Knopfweg in mm
T_KNOPF, T_LUFT = 0.9, 1.6               # Sekunden je Knopf / Lufttaste (druecken, halten, loslassen)

tmp = tempfile.mkdtemp()
glb = os.path.join(tmp, "m.glb")
cq.Assembly.importStep(step).export(glb, tolerance=0.4, angularTolerance=0.4)
szene = trimesh.load(glb, force="scene")
WEG = re.compile(r"^(Bassdeckel|Deckel$|Deckel_|Deckelschieber|Abdeckplatte|Abdeckung|Rosette|Gaze_Rosette|Fuss|Eckverzierung)")
teile = {}                               # Name -> (Vertices in Modellkoordinaten, Faces, Farbe)
for knoten in szene.graph.nodes_geometry:
    T_, g_ = szene.graph[knoten]
    name = re.sub(r"_[0-9a-f]{6}$", "", str(knoten)).split("/")[-1]
    if WEG.search(name): continue
    m0 = szene.geometry[g_]
    if len(m0.faces) == 0: continue
    m = m0.copy(); m.apply_transform(T_)
    v = np.column_stack([m.vertices[:, 0], -m.vertices[:, 2], m.vertices[:, 1]])      # GLB (X, Z, -Y) -> Modell
    if v[:, 2].max() <= 4.6 and not name.startswith("Luft"): continue                 # Deckelebene (Leder unter dem Deckel)
    farbe = (179, 179, 179)
    try:
        f_ = np.asarray(m.visual.material.baseColorFactor[:3], float)
        farbe = tuple(int(round(x)) for x in (f_ if f_.max() > 1 else f_ * 255))
    except Exception:
        try: farbe = tuple(int(x) for x in m.visual.main_color[:3])
        except Exception: pass
    teile.setdefault(name, []).append((v, np.asarray(m.faces), farbe))   # ein Teil kann aus mehreren Netzen bestehen
bb = {}
for n, netze in teile.items():
    vv = np.vstack([v for v, f, c in netze]); bb[n] = (vv.min(axis=0), vv.max(axis=0))
mitte = lambda n: (bb[n][0] + bb[n][1]) / 2

# ---- Gruppen je Achse ----
achsen = sorted({m.group(1) for n in teile for m in [re.match(r"^Achse_(K?\d+)$", n)] if m}, key=lambda s: (s.startswith("K"), int(s.lstrip("K"))))
KLAPPEN = [n for n in teile if re.match(r"^(Bassklappe_\d+|Begleiterklappe_\d+|Kammer\d+_Klappe)$", n)]
def ueberlapp(a, b, rand=1.0):
    return all(bb[a][0][k] - rand <= bb[b][1][k] and bb[b][0][k] - rand <= bb[a][1][k] for k in range(3))
gruppen = []
for i in achsen:
    ax = f"Achse_{i}"
    lo, hi = bb[ax]; achse_y, achse_z = (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2
    drehen = [ax] + [n for n in teile if re.match(rf"^(Schenkel_Knopf|Gelenkgabel)_{i}_", n)]
    sk = f"Schenkel_Klappe_{i}"
    if sk in teile:
        drehen.append(sk)
        for k in KLAPPEN:
            if ueberlapp(sk, k):
                drehen += [n for n in teile if n == k or n.startswith(k + "_")]
    knoepfe = sorted({re.match(rf"^Schenkel_Knopf_{i}_(R\d+_\d+)", n).group(1) for n in teile if re.match(rf"^Schenkel_Knopf_{i}_R\d+_\d+", n)})
    for kn in knoepfe:
        schieben = [n for n in teile if re.match(rf"^(Knopf|Knopfzylinder|Filzeinlage|Druckstange)_{kn}$", n)] + \
                   [n for n in teile if re.match(rf"^Gelenkkopf_{i}_{kn}$", n)]
        gg = [n for n in teile if re.match(rf"^Gelenkgabel_{i}_{kn}$", n)]
        gk = [n for n in teile if re.match(rf"^Gelenkkopf_{i}_{kn}$", n)]
        if not gg or not gk: continue
        pin_y, pin_z = mitte(gg[0])[1], mitte(gk[0])[2]
        dz = pin_z - achse_z
        if abs(dz) < 3: continue
        phi = HUB / dz                    # Drehung um +X: Gelenkpunkt wandert um -HUB in Y
        gruppen.append({"knopf": kn, "achse": i, "x": mitte(f"Knopf_{kn}")[0] if f"Knopf_{kn}" in teile else 0,
                        "drehen": drehen, "schieben": schieben, "ay": achse_y, "az": achse_z, "phi": phi})
def rot_achse(p, q, w_grad):                 # Drehung um die Gerade p->q (Rodrigues), 4x4
    p = np.asarray(p, float); u = np.asarray(q, float) - p; u /= np.linalg.norm(u)
    w = math.radians(w_grad); c, s_ = math.cos(w), math.sin(w)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    Rm = np.eye(3) + s_ * K + (1 - c) * K @ K
    M = np.eye(4); M[:3, :3] = Rm; M[:3, 3] = p - Rm @ p
    return M
if KIN:                                       # Bewegungsdaten des Generators (Koordinaten vor der X-Spiegelung)
    import json
    kd = json.load(open(KIN)); sx = kd.get("spiegel_x")
    gruppen = []
    for e in kd["eintraege"]:
        p_, q_, w_ = list(e["p"]), list(e["q"]), e["winkel"]
        if sx: p_[0], q_[0], w_ = sx - p_[0], sx - q_[0], -w_
        kn_ = sorted({n.split("_", 1)[1] for n in e["schieben"] if n.startswith("Knopf_")}) or [e["achse"]]
        drehen = [n for n in e["drehen"] if n in teile] + [n for n in teile if any(n.startswith(k + "_") for k in e["drehen"] if k.startswith(("Klappe_", "Begleiterklappe_", "Bassklappe_")))]
        gruppen.append({"knopf": ",".join(kn_), "achse": e["achse"], "x": min(mitte(f"Knopf_{k}")[0] for k in kn_) if all(f"Knopf_{k}" in teile for k in kn_) else 0,
                        "drehen": sorted(set(drehen)), "schieben": [n for n in e["schieben"] if n in teile], "M": rot_achse(p_, q_, w_), "hub": e["hub"]})
    print("Kinematik aus", os.path.basename(KIN), ":", len(gruppen), "Achsen, fehlende Teile:",
          sorted({n for e in kd["eintraege"] for n in e["drehen"] + e["schieben"] if n not in teile})[:10])
gruppen.sort(key=lambda g: (g["knopf"].split("_")[0], g["x"]))
[print("  ", g["knopf"], g["achse"], round(math.degrees(g["phi"]),1), [n for n in g["drehen"] if "lappe" in n]) for g in gruppen] if os.environ.get("DEBUG") else None
print("Knoepfe mit Mechanik:", len(gruppen), [g["knopf"] + "->" + g["achse"] for g in gruppen])

# Lufttaste: Taste und Schubstange schieben in +Z, Lufthebel mit Luftklappe dreht um den Bolzen (Achse in Y)
luft = None
if "Lufttaste" in teile and "Lufthebel" in teile and "Lufthebel_Bolzen" in teile:
    b = mitte("Lufthebel_Bolzen"); st = mitte("Lufttaste_Schubstange") if "Lufttaste_Schubstange" in teile else mitte("Lufttaste")
    dx = st[0] - b[0]
    luft = {"schieben": [n for n in teile if n.startswith(("Lufttaste", "Lufttaste_"))],
            "drehen": [n for n in teile if n == "Lufthebel" or n.startswith("Luftklappe")],
            "bx": b[0], "bz": b[2], "psi": -HUB / dx if abs(dx) > 3 else 0.0}

def rot_x(phi, y0, z0):
    c, s = math.cos(phi), math.sin(phi)
    M = np.eye(4); M[1, 1], M[1, 2], M[2, 1], M[2, 2] = c, -s, s, c
    M[1, 3] = y0 - c * y0 + s * z0; M[2, 3] = z0 - s * y0 - c * z0
    return M
def rot_y(psi, x0, z0):
    c, s = math.cos(psi), math.sin(psi)
    M = np.eye(4); M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
    M[0, 3] = x0 - c * x0 - s * z0; M[2, 3] = z0 + s * x0 - c * z0
    return M
def teil_drehung(M, s):                   # Bruchteil s einer Drehung M (Achse und Punkt bleiben)
    Rm = M[:3, :3]; ang = math.acos(max(-1.0, min(1.0, (np.trace(Rm) - 1) / 2)))
    if ang < 1e-9: return np.eye(4)
    u = np.array([Rm[2, 1] - Rm[1, 2], Rm[0, 2] - Rm[2, 0], Rm[1, 0] - Rm[0, 1]]) / (2 * math.sin(ang))
    a = ang * s; c, s_ = math.cos(a), math.sin(a)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]]); R2 = np.eye(3) + s_ * K + (1 - c) * K @ K
    # Fixpunkt: Punkt auf der Achse aus M (I - R) p = t
    t = M[:3, 3]; p = np.linalg.lstsq(np.eye(3) - Rm, t, rcond=None)[0]
    N = np.eye(4); N[:3, :3] = R2; N[:3, 3] = p - R2 @ p
    return N
def schub(dx=0, dy=0, dz=0):
    M = np.eye(4); M[:3, 3] = (dx, dy, dz); return M

# ---- Szene ----
bewegt = set()
for g in gruppen: bewegt |= set(g["drehen"]) | set(g["schieben"])
if luft: bewegt |= set(luft["drehen"]) | set(luft["schieben"])
pl = pv.Plotter(off_screen=True, window_size=(1280, 720))
pl.set_background("#f4efe7", top="#ffffff")
statisch = {}
for n, netze in teile.items():
    if n not in bewegt:
        for v, f, c in netze: statisch.setdefault(c, []).append(trimesh.Trimesh(v, f, process=False))
for c, ms in statisch.items():
    pl.add_mesh(pv.wrap(trimesh.util.concatenate(ms)), color=tuple(x / 255 for x in c))
aktoren = {}
for n in bewegt:
    aktoren[n] = [pl.add_mesh(pv.wrap(trimesh.Trimesh(v, f, process=False)), color=tuple(x / 255 for x in c)) for v, f, c in teile[n]]
def setze(n, M):
    for a in aktoren[n]: a.user_matrix = M
pl.add_text(titel, position="upper_left", font_size=12, color="#3e2a17")
info = pl.add_text("", position="lower_left", font_size=10, color="#7a6a58")
alle_v = np.vstack([v for netze in teile.values() for v, f, c in netze])
lo, hi = alle_v.min(axis=0), alle_v.max(axis=0); c0 = (lo + hi) / 2; R = np.linalg.norm(hi - lo) / 2
def kamera(az, el, ab, fx=None):
    a, e = math.radians(az), math.radians(el)
    fp = c0.copy()
    if fx is not None: fp[0] = fx; fp[1] = c0[1] + 0.12 * (hi[1] - lo[1])   # etwas zur Knopfseite
    pl.camera.focal_point = tuple(fp)
    pl.camera.position = tuple(fp + np.array((math.cos(e) * math.sin(a), math.cos(e) * math.cos(a), -math.sin(e))) * ab * R)
    pl.camera.up = (0, 0, -1); pl.camera.view_angle = 30

def huckel(t):                            # 0..1 -> Hub 0..1..0 (druecken 35 %, halten 30 %, loslassen 35 %)
    if t < 0.35: s = t / 0.35
    elif t < 0.65: s = 1.0
    else: s = max(0.0, 1 - (t - 0.65) / 0.35)
    return s * s * (3 - 2 * s)
ablauf = [("knopf", g) for g in gruppen] + ([("luft", luft)] if luft else [])
dauer = [T_KNOPF if a == "knopf" else T_LUFT for a, _ in ablauf]
n_ges = int(sum(dauer) * FPS) + FPS     # eine Sekunde Ruhe am Ende
# Kamera-Mitte in X: gleitet zum jeweils gedrueckten Knopf (bzw. zur Lufttaste), begrenzt auf den Mittelbereich
_ziele, _t = [], 0.0
for (art, g), d in zip(ablauf, dauer):
    x_ = g["x"] if art == "knopf" else mitte("Lufttaste")[0]
    _ziele.append((_t + d / 2, min(max(x_, lo[0] + 0.3 * (hi[0] - lo[0])), hi[0] - 0.3 * (hi[0] - lo[0])))); _t += d
def kamera_x(t):
    if t <= _ziele[0][0]: return _ziele[0][1]
    for (t0, x0), (t1, x1) in zip(_ziele, _ziele[1:]):
        if t <= t1: u = (t - t0) / (t1 - t0); u = u * u * (3 - 2 * u); return x0 + (x1 - x0) * u
    return _ziele[-1][1]
if os.environ.get("PRUEF"):                     # Pruefbild: ein Knopf in Ruhe und gedrueckt, feste Kamera
    g = [g for g in gruppen if g["knopf"] == os.environ["PRUEF"]][0]
    kamera(-20, 62, 1.7)
    for s_, f_ in ((0, "ruhe"), (1, "gedrueckt")):
        for n in g["drehen"]: setze(n, teil_drehung(g["M"], s_) if "M" in g else rot_x(g["phi"] * s_, g["ay"], g["az"]))
        for n in g["schieben"]: setze(n, schub(dy=-g.get("hub", HUB) * s_))
        pl.render(); pl.screenshot(f"/tmp/pruef_{f_}.png")
    sys.exit(0)
rahmen = os.path.join(tmp, "f"); os.makedirs(rahmen)
if os.environ.get("NUR_GRUPPEN"): print(sorted(n for n in teile if "lappe" in n and not n.startswith("Schenkel"))); sys.exit(0)
for i in range(n_ges):
    t = i / FPS
    for n in aktoren: setze(n, np.eye(4))
    t0, text = 0.0, ""
    for (art, g), d in zip(ablauf, dauer):
        if t0 <= t < t0 + d:
            s = huckel((t - t0) / d)
            if art == "knopf":
                if "M" in g:                       # Bewegungsdaten: Drehung als Bruchteil des vollen Winkels
                    Mv = g["M"]; ang = math.acos(max(-1, min(1, (np.trace(Mv[:3, :3]) - 1) / 2)))
                    for n in g["drehen"]: setze(n, teil_drehung(Mv, s))
                    for n in g["schieben"]: setze(n, schub(dy=-g["hub"] * s))
                else:
                    for n in g["drehen"]: setze(n, rot_x(g["phi"] * s, g["ay"], g["az"]))
                    for n in g["schieben"]: setze(n, schub(dy=-HUB * s))
                kz = g["knopf"].split(",")[0].split("_")
                text = (f"Reihe {kz[0].lstrip('R')}, Knopf bei {kz[1]} mm" if len(kz) == 2 else f"Knopf {g['knopf']}") + f"  ->  Achse {g['achse']}"
            else:
                for n in g["drehen"]: setze(n, rot_y(g["psi"] * s, g["bx"], g["bz"]))
                for n in g["schieben"]: setze(n, schub(dz=HUB * s))
                text = "Lufttaste"
        t0 += d
    info.SetText(0, text)
    fort = t / (n_ges / FPS)
    kamera(-20 + 20 * fort, 58, 1.45, fx=kamera_x(t))   # Kamera folgt dem gedrueckten Knopf
    pl.render()
    pl.screenshot(os.path.join(rahmen, f"{i:04d}.png"))
pl.close()
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(rahmen, "%04d.png"),
                "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], check=True)
shutil.rmtree(tmp)
print(f"MP4 {mp4} {os.path.getsize(mp4) / 1e6:.1f} MB, {n_ges} Bilder, {len(gruppen)} Knoepfe{' + Lufttaste' if luft else ''}")
