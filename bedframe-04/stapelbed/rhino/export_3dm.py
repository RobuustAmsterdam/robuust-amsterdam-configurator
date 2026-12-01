import pickle, numpy as np, rhino3dm as r, json, sys
import bf04s_rules as S, bf04_rules as B
LIB = pickle.load(open('lib_s.pkl', 'rb')); NRM = pickle.load(open('lib_s_normals.pkl', 'rb'))
COL = {'Frame': (40,40,40), 'Staanders': (40,40,40), 'Bovenbed': (40,40,40), 'Valrand': (40,40,40), 'Ladder': (40,40,40), 'Panelen': (60,60,60), 'Bureau': (55,55,55),
       'Lattenbodem': (218,188,142), 'Lattenbodem boven': (218,188,142), 'Lades': (50,50,50), 'Nachtkastje': (50,50,50), 'Verlichting': (255,220,150), 'Matras': (235,233,228)}
def export(cfg, out):
    f = r.File3dm(); f.Settings.ModelUnitSystem = r.UnitSystem.Centimeters; li = {}
    for name, part, spec, layer in S.layout(cfg):
        if layer not in li:
            L = r.Layer(); L.Name = layer; c = COL.get(layer, (128,128,128)); L.Color = (c[0], c[1], c[2], 255); li[layer] = f.Layers.Add(L)
        if part == 'mattress_glb':
            g = spec['glb']; b = np.array(S.MATTRESS_BBOX_S.get(g['file']) or B.MATTRESS_BBOX[g['file']]) * 10; s = spec['scale']; t = spec['translate']
            lo = b[:3] * s + t; hi = b[3:] * s + t; lo[:2], hi[:2] = -hi[:2].copy(), -lo[:2].copy()
            import trimesh; tb = trimesh.creation.box(bounds=[lo, hi]); geo = r.Mesh(); [geo.Vertices.Add(*map(float, p)) for p in tb.vertices]; [geo.Faces.AddFace(*map(int, q)) for q in tb.faces]
        else:
            V0, F = LIB[part]; V = B.deform([tuple(p) for p in V0], spec); Nn = B.deform_normals([tuple(p) for p in V0], [tuple(n) for n in NRM[part]], spec)
            geo = r.Mesh(); [geo.Vertices.Add(*p) for p in V]
            for a, b_, c in np.asarray(F): (geo.Faces.AddFace(int(c), int(b_), int(a)) if spec.get('mirror_y') else geo.Faces.AddFace(int(a), int(b_), int(c)))
            for n in Nn: geo.Normals.Add(*n)
        at = r.ObjectAttributes(); at.LayerIndex = li[layer]; at.Name = name; f.Objects.AddMesh(geo, at)
    f.Write(out, 7)
if __name__ == '__main__':
    export(json.loads(sys.argv[2]), sys.argv[1])
