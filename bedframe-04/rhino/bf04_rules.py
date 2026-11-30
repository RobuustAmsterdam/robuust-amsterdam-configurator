# Bedframe 04 - regels (puur Python, werkt in Rhino en in CPython). Eenheden cm, oorsprong midden bed, hoofdeinde -X.
# Zijde: "links" = +Y, "rechts" = -Y (liggend in bed, kijkend naar het voeteneinde).
# De regels werken in GH-coordinaten (hoofdeinde -X); deform() draait het resultaat 180 graden om Z, zodat het
# hoofdeinde net als bij het modulaire bed op +X ligt. spec['explode'] = verplaatsing (cm, al gedraaid) bij 100% uit elkaar.
ROTATE_180 = True
FRAME_EXTRA = 2.0      # frame = matrasmaat + 2 cm (breedte en lengte)
HEADBOARD_TOP = 90.0   # bovenkant hoofdbord vanaf de grond (cm)
REF = {  # onderdeel -> (L, W, H) van de GH-variant waaruit het komt
 'frame': (200,160,25), 'headboard': (200,160,40),
 'lat': (200,160,25), 'ns_klein': (210,180,50), 'ns_groot': (210,160,30), 'ns_plank': (210,180,30), 'ns_02': (200,160,40),
 'tube_hb': (210,180,50), 'tube_free': (210,180,30), 'moon_hb': (210,160,20), 'moon_free': (210,180,45),
 'moons_hb': (200,160,40), 'moons_free': (200,180,35), 'lade_front': (210,180,50), 'lade_side_right': (200,180,35), 'lade_side_left': (200,160,40)}
DEFAULT_CONFIG = {
 "width": 160, "length": 200, "slat_height": 24,       # matrasmaat (cm); slat_height = basis lattenbodem (cm) -> frame 38 cm "color": "Black",
 "headboard": False, "lattenbodem": True, "mattress": "01",          # "01" (26 cm, stapelbed-matras) | "02" (21 cm, golf-stiksels) | "none"
 "lamp": "none", "lamp_side": "both",                                 # none|tubelight|moonlight|moonlight_small ; both|left|right
 "nightstand": "none", "nightstand_left": True, "nightstand_right": True,  # none|klein|groot|plank04|ns02
 "drawers": "none", "drawer_side": "front_left",                      # none|front|side ; front_left|front_right|back_left|back_right
 "explode": 0,                                                        # 0..100 % uit elkaar (zoals het stapelbed)
}
NS_PART = {'klein': 'ns_klein', 'groot': 'ns_groot', 'plank04': 'ns_plank', 'ns02': 'ns_02'}
LAMP_PART = {'tubelight': 'tube', 'moonlight': 'moon', 'moonlight_small': 'moons'}

def pw(t, bps):
    if not bps: return t
    if t <= bps[0][0]: return t + bps[0][1] - bps[0][0]
    for (r0, g0), (r1, g1) in zip(bps, bps[1:]):
        if t <= r1: return g0 + (t - r0) * (g1 - g0) / (r1 - r0)
    return t + bps[-1][1] - bps[-1][0]

def deform(verts, spec, rotate=ROTATE_180):
    sx, sy, sz, my = spec.get('x', []), spec.get('y', []), spec.get('z', []), spec.get('mirror_y', False)
    k = -1.0 if rotate else 1.0
    out = []
    for (x, y, z) in verts:
        y2 = pw(y, sy)
        out.append((k * pw(x, sx), k * (-y2 if my else y2), pw(z, sz)))
    return out

FRAME_PARTS = {  # onderdeel -> uit-elkaar-richting (cm, GH-coordinaten: h=hoofd -X, v=voet +X, l=+Y, r=-Y)
 'frame_hoek_hl': (-25, 25, 0), 'frame_hoek_hr': (-25, -25, 0), 'frame_hoek_vl': (25, 25, 0), 'frame_hoek_vr': (25, -25, 0),
 'frame_hoekplaat_hl': (-12, 12, 32), 'frame_hoekplaat_hr': (-12, -12, 32), 'frame_hoekplaat_vl': (12, 12, 32), 'frame_hoekplaat_vr': (12, -12, 32),
 'frame_ligger_zij_l': (0, 32, 10), 'frame_ligger_zij_r': (0, -32, 10), 'frame_ligger_kop_h': (-32, 0, 10), 'frame_ligger_kop_v': (32, 0, 10),
 'frame_middenligger': (0, 0, 18), 'frame_middenpoot': (0, 0, -0.0)}

def stage_of(name, layer):
    """Opbouwvolgorde (1 = eerst) en hoe een onderdeel binnenkomt bij toevoegen/opbouwen:
    'build' = vanaf de vloer op zijn plek, 'drop' = van boven in beeld zakken, 'slide' = van buiten beeld inschuiven,
    'magnet' = van buiten beeld aanvliegen en vastklikken."""
    if name.startswith('frame_hoek_'): return 1, 'build'
    if name.startswith('frame_ligger_'): return 2, 'build'
    if name in ('frame_middenligger', 'frame_middenpoot'): return 3, 'build'
    if name.startswith('frame_hoekplaat_'): return 4, 'build'
    if layer == 'Lattenbodem': return 5, 'build'
    if layer == 'Hoofdbord': return 6, 'drop'
    if layer == 'Lades': return 7, 'slide'
    if layer == 'Nachtkastje': return 8, 'slide'
    if layer == 'Verlichting' or name.startswith('lampkap_'): return 9, 'magnet'
    if layer == 'Matras': return 10, 'drop'
    return 5, 'build'

def _finish(P):
    k = -1.0 if ROTATE_180 else 1.0
    for name, part, spec, layer in P:
        ex, ey, ez = spec.pop('_ex', (0, 0, 0))
        spec['explode'] = [k * ex, k * ey, ez]
        spec['stage'], spec['entry'] = stage_of(name, layer)
    return P

def slat_count(L): return int(round((L - 8) / 12.0))

def layout(cfg):
    """-> lijst (naam_in_doc, bibliotheek-onderdeel, spec, laag)"""
    c = dict(DEFAULT_CONFIG); c.update(cfg or {})
    # Maten (Robuust): matras B x L; frame = matras + 2 cm; basis lattenbodem (onderkant latten) = slat_height (standaard 24 cm)
    # -> bovenkant frame = basis + 14 (24 -> 38 cm); hoofdbord altijd 90 cm vanaf de grond.
    L, W = float(c['length']), float(c['width'])
    Lf, Wf = L + FRAME_EXTRA, W + FRAME_EXTRA
    H = float(c['slat_height']) + 0.6            # interne GH-referentiehoogte (latten liggen op H - 0,6)
    hl, hw = Lf / 2, Wf / 2
    P = []
    # frame: hoekmodules vast, liggers rekken, staander rekt in z
    for fp in sorted(FRAME_PARTS):
        P.append((fp, fp, {'x': [(-63.7, -(hl - 36.3)), (63.7, hl - 36.3)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)],
                           'z': [(5, 5), (12.2, H - 12.8)], '_ex': FRAME_PARTS[fp]}, 'Frame'))
    if c['headboard']:
        P.append(('headboard', 'headboard', {'x': [(-100, -hl)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)],
                                             'z': [(50, H + 10), (100, HEADBOARD_TOP - 5.4)], '_ex': (-45, 0, 25)}, 'Hoofdbord'))
    if c['mattress'] in ('01', '02'):
        # Zelfde Robuust-matras als het stapelbed (Rhino MATTRESS_SOURCE; 01 = 26 cm, 02 = 22 cm): mm, x = lengte vanaf
        # voeteneinde, y = breedte, hoek op de oorsprong. Plaatsen: x0.1 (mm -> cm) en verschuiven; ligt op de latten (H + 1,4).
        # 01 = stapelbed-matras (26 cm); 02 = golf-matras (GH "Matras 01", 21 cm) in dezelfde opbouw: bestand mattress_<B>x<L>_golf
        P.append(('matras', 'mattress_glb', {'glb': {'width': int(W), 'length': int(L), 'model': c['mattress'],
                                                     'file': 'mattress_%dx%d_%s' % (W, L, '01' if c['mattress'] == '01' else 'golf')},
                                             'scale': 0.1, 'translate': [-L / 2, -W / 2, H + 1.4], '_ex': (0, 0, 95)}, 'Matras'))
    if c['lattenbodem']:
        n = slat_count(Lf); step = (Lf - 8 - 7) / (n - 1)
        for i in range(n):
            x0 = -(hl - 4) + i * step
            P.append(('lat_%02d_r' % i, 'lat_neg', {'x': [(-96, x0)], 'y': [(-77.88, -(hw - 2.12)), (-0.62, -0.62)], 'z': [(25, H)], '_ex': (0, -6, 55)}, 'Lattenbodem'))
            P.append(('lat_%02d_l' % i, 'lat_pos', {'x': [(-96, x0)], 'y': [(0.62, 0.62), (77.88, hw - 2.12)], 'z': [(25, H)], '_ex': (0, 6, 55)}, 'Lattenbodem'))
    sides = {'both': ('pos', 'neg'), 'left': ('pos',), 'right': ('neg',)}
    # nachtkastjes (links = +Y)
    if c['nightstand'] in NS_PART:
        nm = NS_PART[c['nightstand']]; Lr, Wr, Hr = REF[nm]
        for s, on in (('pos', c['nightstand_left']), ('neg', c['nightstand_right'])):
            if not on: continue
            sg = 1 if s == 'pos' else -1
            spec = {'x': [(-Lr / 2.0, -hl)], 'y': [(sg * Wr / 2.0, sg * hw)], '_ex': (-10, sg * 40, 0)}
            if nm in ('ns_plank', 'ns_02'): spec['z'] = [(Hr, H)]
            P.append(('nachtkastje_' + ('links' if s == 'pos' else 'rechts'), nm + '_' + s, spec, 'Nachtkastje'))
    # lampen: met hoofdbord aan het hoofdbord, anders op de zijligger
    if c['lamp'] in LAMP_PART:
        base = LAMP_PART[c['lamp']] + ('_hb' if c['headboard'] else '_free')
        Lr, Wr, Hr = REF[base]
        have = {'moon_hb': ('pos',), 'moons_free': ('neg',)}.get(base, ('pos', 'neg'))
        for s in sides[c['lamp_side']]:
            src = s if s in have else have[0]
            sg = 1 if src == 'pos' else -1
            ss = 1 if s == 'pos' else -1
            spec = {'y': [(sg * Wr / 2.0, sg * hw)], 'z': [(Hr, H)], 'mirror_y': src != s,
                    '_ex': (-20, ss * 12, 30) if c['headboard'] else (0, ss * 28, 12)}
            if base.endswith('_hb'): spec['x'] = [(-Lr / 2.0, -hl)]
            P.append(('lamp_' + ('links' if s == 'pos' else 'rechts'), base + '_' + src, spec, 'Verlichting'))
            if base.startswith('tube'):  # metalen eindkappen + clips in framekleur
                P.append(('lampkap_' + ('links' if s == 'pos' else 'rechts'), base + '_caps_' + src, dict(spec), 'Frame'))
    # lades
    if c['drawers'] == 'front':
        Lr, Wr, Hr = REF['lade_front']
        P.append(('lade_voeteneinde', 'lade_front', {'x': [(25, 25), (97.1, hl - 7.9)], 'y': [(-40, -40 - (Wf - Wr) / 4.0), (40, 40 + (Wf - Wr) / 4.0)],
                                                  'z': [(5, 5), (Hr - 5, H - 5)], '_ex': (50, 0, 0)}, 'Lades'))
    elif c['drawers'] == 'side':
        fb, lr = c['drawer_side'].split('_')
        if lr == 'right':
            Lr, Wr, Hr = REF['lade_side_right']
            spec = {'x': [(5, 5), (60, hl - 40)], 'y': [(10, 10), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5)]}; part = 'lade_side_right'
        else:
            Lr, Wr, Hr = REF['lade_side_left']
            spec = {'x': [(-60, -(hl - 40)), (-5, -5)], 'y': [(10, 10), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5)]}; part = 'lade_side_left'
        spec['mirror_y'] = (fb == 'back')
        spec['_ex'] = (0, -50 if fb == 'back' else 50, 0)
        P.append(('lade_' + c['drawer_side'], part, spec, 'Lades'))
    return _finish(P)
