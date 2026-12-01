import pickle, numpy as np, trimesh, sys, json
import bf04s_rules as S, bf04_rules as B
LIB = pickle.load(open('lib_s.pkl', 'rb')); NRM = pickle.load(open('lib_s_normals.pkl', 'rb'))
FRAME = {'Black': (0.035, 0.035, 0.035), 'WarmGray': (0.70, 0.69, 0.66), 'Burgundy': (0.36, 0.06, 0.08)}
def mat(name, rgb, metal=0.3, rough=0.55):
    return trimesh.visual.material.PBRMaterial(name=name, baseColorFactor=list(rgb) + [1], metallicFactor=metal, roughnessFactor=rough)
def export(cfg, out):
    sc = trimesh.Scene(); fc = FRAME.get(cfg.get('color', 'Black'))
    M = {'frame': mat('frame', fc), 'wood': mat('wood', (0.86, 0.76, 0.6), 0, 0.75), 'mat': mat('mattress', (0.93, 0.92, 0.9), 0, 0.9),
         'side': mat('mside', (0.45, 0.5, 0.6), 0, 0.9), 'glow': mat('glow', (1, 0.9, 0.7), 0, 0.3)}
    for name, part, spec, layer in S.layout(cfg):
        ex = np.array(spec['explode']) * cfg.get('explode', 0) / 100.0
        if part == 'mattress_glb':
            g = spec['glb']; b = np.array(S.MATTRESS_BBOX_S.get(g['file']) or B.MATTRESS_BBOX[g['file']]) * 10; s = spec['scale']; t = spec['translate']
            lo = b[:3] * s + t; hi = b[3:] * s + t
            m = trimesh.creation.box(bounds=[lo, hi]); m.vertices[:, :2] *= -1; m.vertices += ex
            m.visual = trimesh.visual.TextureVisuals(material=M['mat']); sc.add_geometry(m, node_name=name); continue
        V0, F = LIB[part]; V = np.array(B.deform([tuple(p) for p in V0], spec)) + ex
        Nn = np.array(B.deform_normals([tuple(p) for p in V0], [tuple(n) for n in NRM[part]], spec)); F = np.asarray(F)
        if spec.get('mirror_y'): F = F[:, ::-1]
        m = trimesh.Trimesh(V, F, vertex_normals=Nn, process=False)
        key = 'wood' if part.startswith('lat_') else ('glow' if (layer == 'Verlichting' and not name.startswith('lampkap')) else 'frame')
        m.visual = trimesh.visual.TextureVisuals(material=M[key]); sc.add_geometry(m, node_name=name)
    sc.export(out)
if __name__ == '__main__':
    export(json.loads(sys.argv[2]), sys.argv[1])
