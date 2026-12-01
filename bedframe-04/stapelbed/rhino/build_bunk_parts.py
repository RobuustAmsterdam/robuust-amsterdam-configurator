# Extra onderdelen voor het °04-stapelbed (zelfde vormtaal): staanders (hoofd/voet), valranden, kop/voet-panelen,
# ladder, platen (zij-/achterpaneel), bureaublad. Schrijft lib_s.pkl / lib_s_normals.pkl / lib_s.json (basis + nieuw).
import pickle, json, numpy as np, trimesh, manifold3d as m
import weighted_normals
L = pickle.load(open('lib.pkl', 'rb')); N = pickle.load(open('lib_normals.pkl', 'rb'))
NEW = {}
def xf(name, M3, flip):
    V = np.asarray(L[name][0], float) @ M3.T; F = np.asarray(L[name][1]); Nn = np.asarray(N[name], float) @ M3.T
    if flip: F = F[:, ::-1]
    return V, F, Nn
MX = np.diag([-1., 1, 1])
# staanders: hoofd = origineel (x ~ -102..-91), voet = gespiegeld in X
for s in ('pos', 'neg'):
    NEW['post_h_' + s] = xf('headboard_staander_' + s, np.eye(3), False)
    NEW['post_v_' + s] = xf('headboard_staander_' + s, MX, True)
NEW['paneel_kop_h'] = xf('headboard_paneel', np.eye(3), False)
NEW['paneel_kop_v'] = xf('headboard_paneel', MX, True)
# valrand langs de lange zijde: hoofdbordpaneel 90 graden gedraaid; buitenvlak gelijk aan het hoofdbord t.o.v. de zijplaat
R_pos = np.array([[0, 1., 0], [-1., 0, 0], [0, 0, 1.]])      # x'=y, y'=-x  -> y' 99.1..102.1
R_neg = np.array([[0, -1., 0], [1., 0, 0], [0, 0, 1.]])      # x'=-y, y'=x -> y' -102.1..-99.1
for s, R, dy in (('pos', R_pos, -20.0), ('neg', R_neg, 20.0)):
    V, F, Nn = xf('headboard_paneel', R, False); V = V + [0, dy, 0]; NEW['valrand_' + s] = (V, F, Nn)

SEG = 48
def rr(w, h, r, cx=0, cy=0):
    return m.CrossSection.square((w - 2 * r, h - 2 * r), center=True).offset(r, m.JoinType.Round, circular_segments=SEG).translate((cx, cy))
def to_tm(man):
    me = man.to_mesh(); return trimesh.Trimesh(np.asarray(me.vert_properties)[:, :3], np.asarray(me.tri_verts), process=True)
def rounded_box(x0, x1, y0, y1, z0, z1, r):
    pts = [m.Manifold.sphere(r, 24).translate((x, y, z)) for x in (x0 + r, x1 - r) for y in (y0 + r, y1 - r) for z in (z0 + r, z1 - r)]
    return m.Manifold.hull(m.Manifold.batch_boolean(pts, m.OpType.Add))
def add(name, man):
    t = to_tm(man); V2, F2, N2 = weighted_normals.compute(np.asarray(t.vertices, float), np.asarray(t.faces)); NEW[name] = (V2, F2, N2)
# ladder (referentie: voorzijde +Y, zijplaat buitenvlak y = 80; ladder buiten de valrand-opening)
# boom: gezette strip 6 x 3 cm (R1), z 0..100 ; haak: plaat over de ligger (bovenkant ligger z = 100) met lip aan de binnenkant
add('ladder_boom_x', rr(6, 3, 1.0, 0, 82.5).extrude(100))                      # langs voorzijde (ladder in XZ-vlak)
add('ladder_haak_x', rounded_box(-3, 3, 76.4, 84.0, 100, 100.6, 0.25) + rounded_box(-3, 3, 76.4, 77.0, 96.5, 100.6, 0.25))
add('ladder_sport_x', m.Manifold.cylinder(40, 1.5, 1.5, SEG).transform(np.array([[0, 0, 1., -20], [0, 1., 0, 82.5], [-1., 0, 0, 0]])))
# kopladder (ladder in YZ-vlak aan het voeteneinde, buitenvlak x = 100)
add('ladder_boom_y', rr(3, 6, 1.0, 102.5, 0).extrude(100))
add('ladder_haak_y', rounded_box(96.4, 104.0, -3, 3, 100, 100.6, 0.25) + rounded_box(96.4, 97.0, -3, 3, 96.5, 100.6, 0.25))
add('ladder_sport_y', m.Manifold.cylinder(40, 1.5, 1.5, SEG).transform(np.array([[0, 0, 1., 102.5], [1., 0, 0, -20], [0, 1., 0, 0]])[[0, 1, 2]] @ np.diag([1, 1, 1, 1.]) if False else np.array([[1., 0, 0, 102.5], [0, 0, 1., -20], [0, -1., 0, 0]])))
# platen: dunne plaat 0,3 cm met R2-hoeken; XZ (normaal y) en YZ (normaal x); referentie -50..50 x 0..100
add('plaat_xz', rr(100, 100, 2.0, 0, 50).extrude(0.3).transform(np.array([[1., 0, 0, 0], [0, 0, 1., 0], [0, 1., 0, 0]])))   # x, y=0..0.3, z=0..100
add('plaat_yz', rr(100, 100, 2.0, 0, 50).extrude(0.3).transform(np.array([[0, 0, 1., 0], [1., 0, 0, 0], [0, 1., 0, 0]])))   # x=0..0.3, y, z
# bureaublad: gezette plaat 3 cm dik, alle randen R1 ; x -50..50, y 0..60, z 0..3
add('bureau_blad', rounded_box(-50, 50, 0, 60, 0, 3, 1.0))
# hoekpoot van °04 opgesplitst: plaat (gezette hoek, 3 delen 0-5 / 5-12,2 / 12,2-38,4) en koppeling
# (vastgelast hoekprofiel = lattensteun + eindbeugels + bouten), zodat de hoek als hoge staander kan doorlopen
LO = pickle.load(open('lib_orig.pkl', 'rb')); fr = trimesh.Trimesh(*LO['frame'], process=True)
grp = {}
for p in fr.split(only_watertight=False):
    (x0, y0, z0), (x1, y1, z1) = p.bounds; c = p.bounds.mean(0)
    if abs(c[0]) < 60 or abs(c[1]) < 40: continue
    if len(p.faces) <= 2: continue                      # losse naaddriehoekjes op z=5 (binnen de plaat)
    k = ('v' if c[0] > 0 else 'h') + ('l' if c[1] > 0 else 'r')
    plaat = (x1 - x0) > 30 and (y1 - y0) > 30 and len(p.faces) < 600      # 460 / 48 / 212
    grp.setdefault(('hoek_plaat_' if plaat else 'hoek_koppeling_') + k, []).append(p)
    if not plaat and len(p.faces) != 1834:                                   # beugel + bouten (zonder lattensteun): 2e verbindingspunt
        kant = 'kop' if (x1 - x0) < (y1 - y0) else 'zij'                     # beugel/bouten op de kopvleugel (smal in x) of zijvleugel
        grp.setdefault('hoek_beugel_%s_%s' % (kant, k), []).append(p)
for rail in ('zij_l', 'zij_r', 'kop_h', 'kop_v'):      # afgeronde bovenrand van de valbeveiliging (ref: bovenkant rail z 38,4)
    Vr, Fr = L['frame_ligger_' + rail]; Vr = np.asarray(Vr, float); top = Vr[:, 2] >= 37.9
    x0, y0 = Vr[top].min(0)[:2]; x1, y1 = Vr[top].max(0)[:2]
    add('zetting_' + rail, rounded_box(x0, x1, y0, y1, 37.9, 38.4, 0.25))
    # omgezette rand: de bovenrand vouwt ca. 3 cm naar binnen terug (aan de bedzijde van de plaat)
    cen = (y0 + y1) / 2 if rail.startswith('zij') else (x0 + x1) / 2
    if rail.startswith('zij'):
        lo, hi = (y0 - 0.4, y0) if cen > 0 else (y1, y1 + 0.4)
        add('hem_' + rail, rounded_box(x0, x1, lo, hi, 37.5, 38.4, 0.2))
    else:
        lo, hi = (x0 - 0.4, x0) if cen > 0 else (x1, x1 + 0.4)
        add('hem_' + rail, rounded_box(lo, hi, y0, y1, 37.5, 38.4, 0.2))
# 3) 2e beugel (zij) voor de voorste voetpost: spiegel van de beugel van de tegenoverliggende hoek (y-symmetrie)
for k, ps in sorted(grp.items()):
    m2 = trimesh.util.concatenate(ps); V2, F2, N2 = weighted_normals.compute(np.asarray(m2.vertices, float), np.asarray(m2.faces)); NEW[k] = (V2, F2, N2)
for k in ('hl', 'hr', 'vl', 'vr'):
    if ('hoek_beugel_zij_' + k) not in NEW:
        src = 'hoek_beugel_zij_' + ('vr' if k[0] == 'v' else 'hr')
        if src in NEW:
            V, F, Nn = NEW[src]; V2 = np.asarray(V, float) * [1, -1, 1]; NEW['hoek_beugel_zij_' + k] = (V2, np.asarray(F)[:, ::-1], np.asarray(Nn, float) * [1, -1, 1])
for k, (V, F, Nn) in NEW.items():
    print('%-16s %6d' % (k, len(F)), np.round(np.r_[np.min(V, 0), np.max(V, 0)], 2))
LS = dict(L); NS = dict(N)
for k, (V, F, Nn) in NEW.items(): LS[k] = (V, F); NS[k] = Nn
pickle.dump(LS, open('lib_s.pkl', 'wb')); pickle.dump(NS, open('lib_s_normals.pkl', 'wb'))
json.dump({k: {'p': np.round(np.asarray(V, float), 3).flatten().tolist(), 'n': np.round(np.asarray(NS[k], float), 4).flatten().tolist(),
               'i': np.asarray(F).flatten().astype(int).tolist()} for k, (V, F) in LS.items()}, open('lib_s.json', 'w'))
