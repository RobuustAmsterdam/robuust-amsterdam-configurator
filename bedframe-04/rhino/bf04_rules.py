# Bedframe 04 - regels (puur Python, werkt in Rhino en in CPython). Eenheden cm, oorsprong midden bed, hoofdeinde -X.
# Zijde: "links" = +Y, "rechts" = -Y (liggend in bed, kijkend naar het voeteneinde).
REF = {  # onderdeel -> (L, W, H) van de GH-variant waaruit het komt
 'frame': (200,160,25), 'headboard': (200,160,40), 'matras01': (200,160,25), 'matras02': (200,160,40),
 'lat': (200,160,25), 'ns_klein': (210,180,50), 'ns_groot': (210,160,30), 'ns_plank': (210,180,30), 'ns_02': (200,160,40),
 'tube_hb': (210,180,50), 'tube_free': (210,180,30), 'moon_hb': (210,160,20), 'moon_free': (210,180,45),
 'moons_hb': (200,160,40), 'moons_free': (200,180,35), 'lade_front': (210,180,50), 'lade_side_right': (200,180,35), 'lade_side_left': (200,160,40)}
DEFAULT_CONFIG = {
 "width": 160, "length": 200, "slat_height": 25, "color": "Black",
 "headboard": False, "lattenbodem": True, "mattress": "01",          # "01" | "02" | "none"
 "lamp": "none", "lamp_side": "both",                                 # none|tubelight|moonlight|moonlight_small ; both|left|right
 "nightstand": "none", "nightstand_left": True, "nightstand_right": True,  # none|klein|groot|plank04|ns02
 "drawers": "none", "drawer_side": "front_left",                      # none|front|side ; front_left|front_right|back_left|back_right
}
NS_PART = {'klein': 'ns_klein', 'groot': 'ns_groot', 'plank04': 'ns_plank', 'ns02': 'ns_02'}
LAMP_PART = {'tubelight': 'tube', 'moonlight': 'moon', 'moonlight_small': 'moons'}

def pw(t, bps):
    if not bps: return t
    if t <= bps[0][0]: return t + bps[0][1] - bps[0][0]
    for (r0, g0), (r1, g1) in zip(bps, bps[1:]):
        if t <= r1: return g0 + (t - r0) * (g1 - g0) / (r1 - r0)
    return t + bps[-1][1] - bps[-1][0]

def deform(verts, spec):
    sx, sy, sz, my = spec.get('x', []), spec.get('y', []), spec.get('z', []), spec.get('mirror_y', False)
    out = []
    for (x, y, z) in verts:
        y2 = pw(y, sy)
        out.append((pw(x, sx), -y2 if my else y2, pw(z, sz)))
    return out

def slat_count(L): return int(round((L - 8) / 12.0))

def layout(cfg):
    """-> lijst (naam_in_doc, bibliotheek-onderdeel, spec, laag)"""
    c = dict(DEFAULT_CONFIG); c.update(cfg or {})
    L, W, H = float(c['length']), float(c['width']), float(c['slat_height'])
    hl, hw = L / 2, W / 2
    P = []
    # frame: hoekmodules vast, liggers rekken, staander rekt in z
    P.append(('frame', 'frame', {'x': [(-63.7, -(hl - 36.3)), (63.7, hl - 36.3)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)],
                                 'z': [(5, 5), (12.2, H - 12.8)]}, 'Frame'))
    if c['headboard']:
        P.append(('headboard', 'headboard', {'x': [(-100, -hl)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)], 'z': [(40, H)]}, 'Hoofdbord'))
    if c['mattress'] in ('01', '02'):
        Hr = REF['matras' + c['mattress']][2]
        P.append(('matras', 'matras' + c['mattress'], {'x': [(-80, -(hl - 20)), (80, hl - 20)], 'y': [(-60, -(hw - 20)), (60, hw - 20)], 'z': [(Hr, H)]}, 'Matras'))
    if c['lattenbodem']:
        n = slat_count(L); step = (L - 8 - 7) / (n - 1)
        for i in range(n):
            x0 = -(hl - 4) + i * step
            P.append(('lat_%02d_r' % i, 'lat_neg', {'x': [(-96, x0)], 'y': [(-77.88, -(hw - 2.12)), (-0.62, -0.62)], 'z': [(25, H)]}, 'Lattenbodem'))
            P.append(('lat_%02d_l' % i, 'lat_pos', {'x': [(-96, x0)], 'y': [(0.62, 0.62), (77.88, hw - 2.12)], 'z': [(25, H)]}, 'Lattenbodem'))
    sides = {'both': ('pos', 'neg'), 'left': ('pos',), 'right': ('neg',)}
    # nachtkastjes (links = +Y)
    if c['nightstand'] in NS_PART:
        nm = NS_PART[c['nightstand']]; Lr, Wr, Hr = REF[nm]
        for s, on in (('pos', c['nightstand_left']), ('neg', c['nightstand_right'])):
            if not on: continue
            sg = 1 if s == 'pos' else -1
            spec = {'x': [(-Lr / 2.0, -hl)], 'y': [(sg * Wr / 2.0, sg * hw)]}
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
            spec = {'y': [(sg * Wr / 2.0, sg * hw)], 'z': [(Hr, H)], 'mirror_y': src != s}
            if base.endswith('_hb'): spec['x'] = [(-Lr / 2.0, -hl)]
            P.append(('lamp_' + ('links' if s == 'pos' else 'rechts'), base + '_' + src, spec, 'Verlichting'))
            if base.startswith('tube'):  # metalen eindkappen + clips in framekleur
                P.append(('lampkap_' + ('links' if s == 'pos' else 'rechts'), base + '_caps_' + src, spec, 'Frame'))
    # lades
    if c['drawers'] == 'front':
        Lr, Wr, Hr = REF['lade_front']
        P.append(('lade_voeteneinde', 'lade_front', {'x': [(25, 25), (97.1, hl - 7.9)], 'y': [(-40, -40 - (W - Wr) / 4.0), (40, 40 + (W - Wr) / 4.0)],
                                                  'z': [(5, 5), (Hr - 5, H - 5)]}, 'Lades'))
    elif c['drawers'] == 'side':
        fb, lr = c['drawer_side'].split('_')
        if lr == 'right':
            Lr, Wr, Hr = REF['lade_side_right']
            spec = {'x': [(5, 5), (60, hl - 40)], 'y': [(10, 10), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5)]}; part = 'lade_side_right'
        else:
            Lr, Wr, Hr = REF['lade_side_left']
            spec = {'x': [(-60, -(hl - 40)), (-5, -5)], 'y': [(10, 10), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5)]}; part = 'lade_side_left'
        spec['mirror_y'] = (fb == 'back')
        P.append(('lade_' + c['drawer_side'], part, spec, 'Lades'))
    return P
