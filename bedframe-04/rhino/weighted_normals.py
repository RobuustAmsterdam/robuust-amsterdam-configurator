# Gewogen normalen (hard-surface): per hoekpunt het gemiddelde van de aangrenzende vlakken binnen SPLIT graden,
# gewogen met oppervlak x hoek. Grote vlakke delen blijven exact vlak, afrondingen lopen vloeiend, randen > SPLIT scherp.
import numpy as np, trimesh
SPLIT = 60.0
def compute(V, F, split=SPLIT):
    m = trimesh.Trimesh(V, F, process=False)
    fn = m.face_normals; area = m.area_faces; ang = m.face_angles          # (nf,3)
    nf = len(F); cos_t = np.cos(np.radians(split))
    # vertex -> faces
    order = np.argsort(F.ravel(), kind='stable'); fv = F.ravel()[order]; ff = order // 3; fk = order % 3
    starts = np.searchsorted(fv, np.arange(len(V))); ends = np.searchsorted(fv, np.arange(len(V)), side='right')
    corner_n = np.zeros((nf, 3, 3))
    for v in range(len(V)):
        s, e = starts[v], ends[v]
        if s == e: continue
        faces = ff[s:e]; ks = fk[s:e]
        N = fn[faces]; w = (area[faces] * ang[faces, ks])[:, None] * N
        sim = N @ N.T >= cos_t                                            # (k,k)
        acc = sim.astype(float) @ w                                       # per vlak: som van gelijkgerichte buren
        for j in range(len(faces)): corner_n[faces[j], ks[j]] = acc[j]
    corner_n /= np.maximum(np.linalg.norm(corner_n, axis=2, keepdims=True), 1e-12)
    # unieke (vertex, normaal) combinaties
    key = np.c_[F.ravel(), np.round(corner_n.reshape(-1, 3), 3)]
    uniq, inv = np.unique(key, axis=0, return_inverse=True)
    V2 = V[uniq[:, 0].astype(int)]
    N2 = np.zeros((len(uniq), 3)); np.add.at(N2, inv.ravel(), corner_n.reshape(-1, 3))
    N2 /= np.maximum(np.linalg.norm(N2, axis=1, keepdims=True), 1e-12)
    return V2, inv.reshape(-1, 3), N2
