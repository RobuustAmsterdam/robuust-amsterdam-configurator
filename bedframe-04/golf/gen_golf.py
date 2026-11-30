# Robuust Matras 02 (golf) — nagebouwd naar de productfoto's:
#  - alles witte gebreide stof (top + zijkant), twee lagen met rits in een V-naad halverwege
#  - zachte, bolle randen (afgeronde boven/onderrand, licht bolle zijkant)
#  - top: golvende stiknaden over de breedte, opeenvolgende lijnen in tegenfase -> lens/schub-patroon
#  - zijkant: per laag één golvende stiknaad rondom
# mm, Z omhoog, x = lengte (0 = voeteneinde), y = breedte (0 = voorzijde), hoek op de oorsprong.
import numpy as np, json, trimesh
H = 210.0; R = 45.0; E = 26.0; BULGE = 5.0; GROOVE_IN = 0.45   # rits-groef: tot 45% van E naar binnen
LINE_DX = 150.0; AMP = 34.0; PER = 300.0; DEPTH = 6.5; SIG = 8.0; CROWN = 4.0   # top-quilting
SIDE_PER = 330.0; SIDE_DEPTH = 4.0; SIDE_SIG = 6.0; ZIP_R = 2.6

def build(Wcm, Lcm):
    L, W = Lcm * 10.0, Wcm * 10.0
    ri = R - E                                       # hoekradius van de binnenrechthoek (begin afronding)
    def axis(T):
        e = np.r_[np.arange(E, E + 30, 3.0), np.arange(E + 30, T / 2, 7.0)]
        return np.unique(np.round(np.r_[e, T - e, T / 2], 3))
    xs_, ys_ = axis(L), axis(W); X, Y = np.meshgrid(xs_, ys_, indexing='ij')
    # punten buiten de binnen-hoekboog projecteren op de boog
    cx, cy = np.clip(X, E + ri, L - E - ri), np.clip(Y, E + ri, W - E - ri)
    dx, dy = X - cx, Y - cy; rr = np.hypot(dx, dy); out = rr > ri
    X = np.where(out, cx + dx / np.maximum(rr, 1e-9) * ri, X); Y = np.where(out, cy + dy / np.maximum(rr, 1e-9) * ri, Y)
    lines = np.arange(LINE_DX * 0.5, L, LINE_DX)
    def wave_x(i, y): return lines[i] + AMP * np.sin(2 * np.pi * y / PER + (np.pi if i % 2 else 0.0))
    def inset(x, y):   # afstand tot de binnenrand (rand van de vlakke top)
        cx_, cy_ = np.clip(x, E + ri, L - E - ri), np.clip(y, E + ri, W - E - ri)
        corner = ((x < E + ri) | (x > L - E - ri)) & ((y < E + ri) | (y > W - E - ri))
        return np.where(corner, ri - np.hypot(x - cx_, y - cy_), np.minimum.reduce([x - E, L - E - x, y - E, W - E - y]))
    def ztop(x, y):
        d = np.clip(inset(x, y), 0, None); u = np.clip(d / 70.0, 0, 1); fade = u * u * (3 - 2 * u)
        dmin = np.full(np.shape(x), 1e9)
        for i in range(len(lines)): dmin = np.minimum(dmin, np.abs(x - wave_x(i, y)))
        return H + CROWN * fade - fade * DEPTH * np.exp(-(dmin / SIG) ** 2)
    nx, ny = X.shape; idx = np.arange(nx * ny).reshape(nx, ny)
    quads = np.c_[idx[:-1, :-1].ravel(), idx[1:, :-1].ravel(), idx[1:, 1:].ravel(), idx[:-1, 1:].ravel()]
    tris = np.r_[quads[:, [0, 1, 2]], quads[:, [0, 2, 3]]]
    def grid(z, up):
        g = trimesh.Trimesh(np.c_[X.ravel(), Y.ravel(), z.ravel()], tris if up else tris[:, ::-1], process=True)
        g.update_faces(g.nondegenerate_faces(height=1e-6)); g.remove_unreferenced_vertices(); return g
    top = grid(ztop(X, Y), True)
    bot = grid(np.zeros_like(X), False)
    if np.mean(top.face_normals[:, 2]) < 0: top.invert()
    if np.mean(bot.face_normals[:, 2]) > 0: bot.invert()
    # randlus van de top (geordend) = startlus van de zijkant
    bi = np.r_[idx[:, 0], idx[-1, 1:], idx[-2::-1, -1], idx[0, -2:0:-1]]      # rand van het raster, in volgorde
    loop = np.c_[X.ravel()[bi], Y.ravel()[bi]]
    keep = np.r_[True, np.linalg.norm(np.diff(loop, axis=0), axis=1) > 1e-6]; loop = loop[keep]
    if np.linalg.norm(loop[0] - loop[-1]) < 1e-6: loop = loop[:-1]
    # orientatie tegen de klok in (gezien van boven)
    if np.sum(loop[:, 0] * np.roll(loop[:, 1], -1) - np.roll(loop[:, 0], -1) * loop[:, 1]) < 0: loop = loop[::-1]
    # buitenwaartse normaal per randpunt
    cxl, cyl = np.clip(loop[:, 0], E + ri, L - E - ri), np.clip(loop[:, 1], E + ri, W - E - ri)
    nvec = loop - np.c_[cxl, cyl]; ln = np.linalg.norm(nvec, axis=1, keepdims=True)
    side_n = np.where(np.abs(loop[:, [0]] - E) < 1e-3, [-1, 0], np.where(np.abs(loop[:, [0]] - (L - E)) < 1e-3, [1, 0],
             np.where(np.abs(loop[:, [1]] - E) < 1e-3, [0, -1], [0, 1])))
    nvec = np.where(ln > 1e-6, nvec / np.maximum(ln, 1e-9), side_n)
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([loop, loop[:1]]), axis=0), axis=1))][:-1]   # booglengte
    # profiel (offset o naar buiten, z) van boven naar beneden: rol, bolle zijkant, rits-groef, bolle zijkant, rol
    hh = H / 2.0; prof = []
    for ph in np.linspace(0, np.pi / 2, 9): prof.append((E * np.sin(ph), H - E + E * np.cos(ph), 'top'))
    def band(z_hi, z_lo, tag, n=22):
        for z in np.linspace(z_hi, z_lo, n)[1:]:
            t = (z_hi - z) / (z_hi - z_lo); prof.append((E + BULGE * np.sin(np.pi * t), z, tag))
    band(H - E, hh + 12, 'up')
    for ph in np.linspace(0, np.pi, 9)[1:-1]:                    # V-groef met rits
        z = hh + 12 * np.cos(ph); prof.append((E - (1 - GROOVE_IN) * E * np.sin(ph), z, 'zip'))
    prof.append((E, hh - 12, 'lo'))
    band(hh - 12, E, 'lo')
    for ph in np.linspace(np.pi / 2, 0, 9)[1:]: prof.append((E * np.sin(ph), E - E * np.cos(ph), 'bot'))
    # zij-golfstiknaad per laag
    zc_up, zc_lo = (H - E + hh + 12) / 2, (hh - 12 + E) / 2; amp = (H - E - hh - 12) * 0.36
    rings = []
    for (o_, z, tag) in prof:
        oo = np.full(len(loop), o_)
        if tag in ('up', 'lo'):
            zw = (zc_up if tag == 'up' else zc_lo) + amp * np.sin(2 * np.pi * s / SIDE_PER + (0 if tag == 'up' else np.pi))
            oo = oo - SIDE_DEPTH * np.exp(-((z - zw) / SIDE_SIG) ** 2)
        rings.append(np.c_[loop + nvec * oo[:, None], np.full(len(loop), z)])
    n = len(loop); SV = np.vstack(rings); SF = []
    for k in range(len(rings) - 1):
        a = np.arange(n) + k * n; b = (np.arange(n) + 1) % n + k * n
        SF += np.c_[a, b, b + n].tolist() + np.c_[a, b + n, a + n].tolist()
    side = trimesh.Trimesh(SV, np.array(SF), process=True)
    # zijkant naar buiten gericht
    cen = np.array([L / 2, W / 2])
    if np.mean(np.sum((side.triangles_center[:, :2] - cen) * side.face_normals[:, :2], axis=1)) < 0: side.invert()
    # bovenste en onderste ring vallen samen met de randlus van top/bodem -> lassen
    shell = trimesh.util.concatenate([top, side]); shell.merge_vertices(digits_vertex=3)
    # rits: buis in het diepste punt van de groef
    zp = loop + nvec * (GROOVE_IN * E + ZIP_R * 0.6); zc = np.c_[zp, np.full(n, hh)]
    V = []; F = []; sec = 10
    for i in range(n):
        p = zc[i]; t = zc[(i + 1) % n] - zc[i - 1]; t /= np.linalg.norm(t) + 1e-12
        u = np.cross(t, [0, 0, 1.0]); u /= np.linalg.norm(u) + 1e-12; v = np.cross(t, u)
        for k in range(sec):
            a_ = 2 * np.pi * k / sec; V.append(p + ZIP_R * (np.cos(a_) * u + np.sin(a_) * v))
    for i in range(n):
        j = (i + 1) % n
        for k in range(sec):
            k2 = (k + 1) % sec; F += [[i * sec + k, j * sec + k, j * sec + k2], [i * sec + k, j * sec + k2, i * sec + k2]]
    zipm = trimesh.Trimesh(np.array(V), np.array(F), process=False)
    if np.mean(np.sum((zipm.triangles_center[:, :2] - zp[np.arange(len(F)) // (2 * sec) % n]) * zipm.face_normals[:, :2], axis=1)) < 0: zipm.invert()
    groups = {}
    for name, m in (('MB_Mattress', shell), ('MB_Mattress_Piping', zipm), ('MB_Mattress_Side', bot)):
        groups[name] = {'p': np.round(m.vertices, 2).flatten().tolist(), 'n': np.round(m.vertex_normals, 4).flatten().tolist(), 'i': m.faces.flatten().astype(int).tolist()}
    return {'size': [int(W), int(L)], 'model': 'golf', 'height': H, 'units': 'mm', 'up': 'Z', 'frame': 'x=lengte (0=voeteneinde), y=breedte (0=voorzijde)', 'groups': groups}, (shell, zipm, bot)

if __name__ == '__main__':
    import os; os.makedirs('json', exist_ok=True)
    for Wc in (160, 180):
        for Lc in (200, 210):
            d, ms = build(Wc, Lc)
            json.dump(d, open('json/mattress_%dx%d_golf.json' % (Wc, Lc), 'w'))
            print(Wc, Lc, [len(m.faces) for m in ms], np.round(ms[0].bounds.flatten(), 1), 'watertight-ish', ms[0].is_watertight)
