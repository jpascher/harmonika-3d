import json, sys, math
sys.path.insert(0, '.')
import registermechanik_zwei as z, registerschieber as rs
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from shapely.affinity import translate
I = json.load(open(sys.argv[1]))
L = I['gehaeuse_x']; x_in = rs.bedarf_zwei(I)[1]
k, f = z.pruefe(I, x_in, 205.0 - 4.5 - 0.5); g = k['g']
print('Rasten', k['rasten']); print('steil', round(k['steil'],1), 'Steg', round(k['steg'],2), 'Kulisse X', [round(v,2) for v in k['xb']], 'innen', x_in)
print('Fehler', f, 'Kulisse Y', round(k['y_hinten'],1), round(k['y_vorn'],1))
U = rs.umrisse_zwei(I)
fig, axs = plt.subplots(1, 4, figsize=(20, 9), sharey=True)
for ax, (kr, (rr, mm)) in zip(axs, enumerate(z.FOLGE2)):
    w = kr * z.T_RAST / 3; r, m = z.zustand(w); hub = g['hub']
    for s, Ph, Pl, xs in U:
        for P, c, a in ((Ph, '#c0392b', -hub * r), (Pl, '#2471a3', -hub * m)):
            P2 = translate(P, a, 0)
            for poly in getattr(P2, 'geoms', [P2]):
                xx, yy = poly.exterior.xy; ax.fill(xx, yy, color=c, alpha=0.25, lw=0.5, ec=c)
                for h in poly.interiors: xx, yy = h.xy; ax.fill(xx, yy, color='white', lw=0)
        xe = s['tri'][-1][0] + g['G']['stock_ende']
        ax.plot([xe, xe], [s['ylo'] - 7, s['yhi'] + 7], 'k-', lw=2.5)
        ax.text(xe - 8, (s['ylo'] + s['yhi']) / 2, f"Stock {s['reihe']}", ha='center', va='center', fontsize=8)
    # Kulisse in Lage w (Nuten in Kulissenkoordinaten + w)
    from shapely.geometry import box as sb
    from shapely.ops import unary_union
    yb = (min(n.bounds[1] for n in k['nuten']) - 1.45, max(n.bounds[3] for n in k['nuten']) + 1.45)
    kul = sb(g['xs'] - hub - 1.55 - 1.0, 14.0, k['xb'][1], k['nuten'][0].bounds[3] + 1.45).union(
        sb(k['xb'][0], k['nuten'][-1].bounds[1] - 1.0, g['xs'] - hub - 2.5, k['nuten'][-1].bounds[3] + 1.0)).difference(unary_union(k['nuten']))
    kul = translate(kul, 0, w)
    for poly in getattr(kul, 'geoms', [kul]):
        xx, yy = poly.exterior.xy; ax.plot(xx, yy, color='#b7950b', lw=1.2)
        for h in poly.interiors: xx, yy = h.xy; ax.plot(xx, yy, color='#b7950b', lw=0.8)
    # Leisten und Stifte
    xR = g['xs'] - hub * r; xM = g['xs'] - hub * m
    ax.add_patch(plt.Rectangle((xM - 2.8, min(g['yM']) - 4), 5.6, max(g['yM']) - min(g['yM']) + 8, fc='#2471a3', alpha=0.5, ec='k'))
    ax.add_patch(plt.Rectangle((xR - 2.8, min(g['yR']) - 4), 5.6, max(g['yR']) - min(g['yR']) + 8, fc='none', ec='#c0392b', ls='--', lw=1.5))
    ax.add_patch(plt.Rectangle((g['xMa'] - hub * r - 2.5, g['yMa'] - 2.5), xR - g['xMa'] + hub * r + 2.5, 5, fc='none', ec='#c0392b', ls='--', lw=1.5))
    for y in g['yM']: ax.plot(xM, y, 's', color='#2471a3', ms=4)
    ax.plot(xM, g['yMm'], 'o', color='#2471a3', ms=7)
    for y in g['yR']: ax.plot(xR, y, 'o', color='#c0392b', ms=5, mfc='white')
    ax.plot(g['xMa'] - hub * r, g['yMa'], 'o', color='#c0392b', ms=7)
    ax.axhline(200.5, color='k', lw=2)
    ax.axvline(x_in, color='k', lw=2); ax.text(x_in + 0.3, 200, 'Rahmen', rotation=90, fontsize=8)
    ax.set_title(f"Rast {kr+1}: {z.NAMEN2[(rr, mm)]}"); ax.set_aspect('equal'); ax.set_xlim(325, 380); ax.set_ylim(15, 205)
fig.suptitle(f"Variante zwei, Teilung {g['G']['p']:g}: Buegel starr mit den Schiebern: blau = M (oben), rot = R gestrichelt (unten); grosse Punkte = 2 Antriebsstifte, gelb = Kulisse, gelb = Kulisse | Nut max {k['steil']:.0f} Grad, Steg min {k['steg']:.1f} mm")
plt.tight_layout(); plt.savefig(sys.argv[2], dpi=110)
