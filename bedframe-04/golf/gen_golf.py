# Robuust-matras "golf" (GH Matras 01) in dezelfde opbouw als de stapelbed-matras:
# MB_Mattress (gebreide top incl. afgeronde rand), MB_Mattress_Stitch (golvende stiknaden in de top),
# MB_Mattress_Piping (biezen + golvende sierstiksels op de zijkant), MB_Mattress_Side (3D-knit zijband).
# mm, Z omhoog, x = lengte (0 = voeteneinde), y = breedte (0 = voorzijde), hoek op de oorsprong.
import numpy as np, json, sys, trimesh
H = 210.0; R = 45.0; E = 28.0          # hoogte, hoekradius in plattegrond, afronding bovenrand
LINE_DX = 125.0; AMP = 22.0; PER = 260.0; DEPTH = 7.0; SIG = 11.0   # stiknaden top (golf over de breedte)
STITCH_R = 1.6; PIPE_R = 5.0; SIDE_WAVE_R = 2.4; SIDE_PER = 300.0

def rr_ring(L, W, d, segs):
    """punten op afgeronde rechthoek, offset d naar binnen; vaste puntverdeling per segment."""
    a, b = L / 2 - d, W / 2 - d; r = max(R - d, 0.0); cx, cy = L / 2, W / 2
    nA, nS1, nS2 = segs  # punten per boog, langs lengte, langs breedte
    pts = []
    corners = [(a - r, b - r, 0), (-(a - r), b - r, 90), (-(a - r), -(b - r), 180), (a - r, -(b - r), 270)]
    # start rechtsonder-ish: rechte zijde x=+a omhoog, boog, bovenzijde naar links, ...
    def side(p0, p1, n):
        return [p0 + (p1 - p0) * t for t in np.linspace(0, 1, n, endpoint=False)]
    out = []
    for k, (ccx, ccy, ang0) in enumerate(corners):
        for t in np.linspace(0, 90, nA, endpoint=False):
            th = np.radians(ang0 + t); out.append(np.array([ccx + r * np.cos(th), ccy + r * np.sin(th)]))
        th = np.radians(ang0 + 90); pa = np.array([ccx + r * np.cos(th), ccy + r * np.sin(th)])
        nxt = corners[(k + 1) % 4]; thn = np.radians(nxt[2]); pb = np.array([nxt[0] + r * np.cos(thn), nxt[1] + r * np.sin(thn)])
        out += side(pa, pb, nS2 if k % 2 == 0 else nS1)
    return np.array(out) + [cx, cy]

def ring_strip(r0, r1, flip=False):
    n = len(r0); f = []
    for i in range(n):
        j = (i + 1) % n
        f += [[i, j, n + j], [i, n + j, n + i]] if not flip else [[i, n + j, j], [i, n + i, n + j]]
    return f

def tube(path, rad, closed, sec=10):
    path = np.asarray(path, float); n = len(path); V = []; F = []
    for i in range(n):
        p = path[i]; t = path[(i + 1) % n] - path[i - 1] if closed else path[min(i + 1, n - 1)] - path[max(i - 1, 0)]
        t /= np.linalg.norm(t) + 1e-12
        up = np.array([0, 0, 1.0]) if abs(t[2]) < 0.9 else np.array([1.0, 0, 0])
        u = np.cross(t, up); u /= np.linalg.norm(u); v = np.cross(t, u)
        for k in range(sec):
            a = 2 * np.pi * k / sec; V.append(p + rad * (np.cos(a) * u + np.sin(a) * v))
    m = n if closed else n - 1
    for i in range(m):
        j = (i + 1) % n
        for k in range(sec):
            k2 = (k + 1) % sec
            F += [[i * sec + k, j * sec + k, j * sec + k2], [i * sec + k, j * sec + k2, i * sec + k2]]
    if not closed:  # kapjes
        for end, rev in ((0, True), (n - 1, False)):
            c = len(V); V.append(path[end])
            for k in range(sec):
                a, b = end * sec + k, end * sec + (k + 1) % sec
                F.append([c, b, a] if rev else [c, a, b])
    return np.array(V), np.array(F)

def build(Wcm, Lcm):
    L, W = Lcm * 10.0, Wcm * 10.0
    nA = 10; nS1 = int(round((L - 2 * R) / 10)); nS2 = int(round((W - 2 * R) / 10)); segs = (nA, nS1, nS2)
    lines = np.arange(LINE_DX * 0.75, L - LINE_DX * 0.5, LINE_DX)
    def wave_x(i, y): return lines[i] + AMP * np.sin(2 * np.pi * y / PER + i * 0.9)
    def relief(x, y):
        # afstand tot dichtstbijzijnde golflijn (in x), diepte als gauss
        dmin = np.full(np.shape(x), 1e9)
        for i in range(len(lines)): dmin = np.minimum(dmin, np.abs(x - wave_x(i, y)))
        return -DEPTH * np.exp(-(dmin / SIG) ** 2)
    # --- top: rasterhoogteveld (fijn bij de randen), punten buiten de hoekboog op de boog geprojecteerd
    def axis(T):
        e = np.r_[np.arange(0, 48, 3.0), np.arange(48, T / 2, 9.0)]
        return np.unique(np.r_[e, T - e, T / 2])
    xs_, ys_ = axis(L), axis(W); X, Y = np.meshgrid(xs_, ys_, indexing='ij')
    cxs = np.clip(X, R, L - R); cys = np.clip(Y, R, W - R)
    dx, dy = X - cxs, Y - cys; rr = np.hypot(dx, dy); out = rr > R
    X = np.where(out, cxs + dx / np.maximum(rr, 1e-9) * R, X); Y = np.where(out, cys + dy / np.maximum(rr, 1e-9) * R, Y)
    def depth(x, y):  # afstand tot de buitenrand (binnen = positief)
        cx_, cy_ = np.clip(x, R, L - R), np.clip(y, R, W - R)
        corner = (x < R) | (x > L - R)
        corner &= (y < R) | (y > W - R)
        dc = R - np.hypot(x - cx_, y - cy_)
        ds = np.minimum.reduce([x, L - x, y, W - y])
        return np.where(corner, dc, ds)
    def zsurf(x, y):
        d = depth(x, y)
        roll = H - E + np.sqrt(np.clip(E * E - (E - np.clip(d, 0, E)) ** 2, 0, None))
        fade = np.clip((d - E) / 25.0, 0, 1); crown = 3.0 * np.clip((d - E) / 120.0, 0, 1)
        return np.where(d <= E, roll, H + crown + fade * relief(x, y))
    Z = zsurf(X, Y)
    nx, ny = X.shape; idx = np.arange(nx * ny).reshape(nx, ny)
    TV = np.c_[X.ravel(), Y.ravel(), Z.ravel()]
    a0 = idx[:-1, :-1].ravel(); a1 = idx[1:, :-1].ravel(); a2 = idx[1:, 1:].ravel(); a3 = idx[:-1, 1:].ravel()
    TF = np.r_[np.c_[a0, a1, a2], np.c_[a0, a2, a3]]
    top = trimesh.Trimesh(TV, TF, process=True)
    top.update_faces(top.nondegenerate_faces(height=1e-6)); top.remove_unreferenced_vertices()
    if np.mean(top.face_normals[:, 2]) < 0: top.invert()
    # --- zijband (verticaal) van z=0 tot H-E, ringen op d=0
    p0 = rr_ring(L, W, 0, segs); zlev = np.linspace(0, H - E, 24)
    SV = np.vstack([np.c_[p0, np.full(len(p0), z)] for z in zlev]); SF = []
    for k in range(len(zlev) - 1): SF += (np.array(ring_strip(p0, p0, flip=True)) + k * len(p0)).tolist()
    # bodem
    bc = len(SV); SV = np.vstack([SV, [L / 2, W / 2, 0]]); SF += [[i, bc, (i + 1) % len(p0)] for i in range(len(p0))]
    side = trimesh.Trimesh(SV, np.array(SF), process=True)
    if np.mean((side.triangles_center[:, :2] - [L / 2, W / 2]) * side.face_normals[:, :2]).sum() < 0: side.invert()
    # --- stiknaden top: golflijnen over de breedte, op het oppervlak
    st = []
    for i in range(len(lines)):
        ys = np.arange(E + 30, W - E - 30, 5.0); xs = wave_x(i, ys)
        ok = depth(xs, ys) > E + 30; ys, xs = ys[ok], xs[ok]
        if len(ys) < 3: continue
        zs_ = zsurf(xs, ys) + 0.4
        v, f = tube(np.c_[xs, ys, zs_], STITCH_R, False, 8); st.append(trimesh.Trimesh(v, f, process=False))
    stitch = trimesh.util.concatenate(st)
    # --- biezen + golvende sierstiksels op de zijkant
    pp = rr_ring(L, W, -1.5, segs)
    pip = []
    for z in (H - E, H / 2, 10.0):
        v, f = tube(np.c_[pp, np.full(len(pp), z)], PIPE_R, True, 12); pip.append(trimesh.Trimesh(v, f, process=False))
    seg = np.r_[0, np.cumsum(np.linalg.norm(np.diff(np.vstack([pp, pp[:1]]), axis=0), axis=1))][:-1]
    po = rr_ring(L, W, -2.0, segs)
    for zc, amp in (((H - E + H / 2) / 2, (H / 2 - E) * 0.32), ((H / 2 + 10) / 2, (H / 2 - 10) * 0.32)):
        z = zc + amp * np.sin(2 * np.pi * seg / SIDE_PER)
        v, f = tube(np.c_[po, z], SIDE_WAVE_R, True, 8); pip.append(trimesh.Trimesh(v, f, process=False))
    piping = trimesh.util.concatenate(pip)
    groups = {}
    for name, m in (('MB_Mattress', top), ('MB_Mattress_Stitch', stitch), ('MB_Mattress_Piping', piping), ('MB_Mattress_Side', side)):
        nrm = m.vertex_normals
        groups[name] = {'p': np.round(m.vertices, 2).flatten().tolist(), 'n': np.round(nrm, 4).flatten().tolist(), 'i': m.faces.flatten().astype(int).tolist()}
    return {'size': [int(W), int(L)], 'model': 'golf', 'height': H, 'units': 'mm', 'up': 'Z', 'frame': 'x=lengte (0=voeteneinde), y=breedte (0=voorzijde)', 'groups': groups}, (top, stitch, piping, side)

if __name__ == '__main__':
    import os; os.makedirs('json', exist_ok=True)
    for Wc in (160, 180):
        for Lc in (200, 210):
            d, ms = build(Wc, Lc)
            json.dump(d, open('json/mattress_%dx%d_golf.json' % (Wc, Lc), 'w'))
            print(Wc, Lc, [len(m.faces) for m in ms], [np.round(m.bounds.flatten(), 0).tolist() for m in ms[:1]])
