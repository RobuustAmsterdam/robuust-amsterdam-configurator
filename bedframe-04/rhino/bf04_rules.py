# Bedframe 04 - regels (puur Python, werkt in Rhino en in CPython). Eenheden cm, oorsprong midden bed, hoofdeinde -X.
# Zijde: "links" = +Y, "rechts" = -Y (liggend in bed, kijkend naar het voeteneinde).
# De regels werken in GH-coordinaten (hoofdeinde -X); deform() draait het resultaat 180 graden om Z, zodat het
# hoofdeinde net als bij het modulaire bed op +X ligt. spec['explode'] = verplaatsing (cm, al gedraaid) bij 100% uit elkaar.
ROTATE_180 = True
FRAME_EXTRA = 2.0      # frame = matrasmaat + 2 cm (breedte en lengte)
HEADBOARD_TOP = 90.0   # bovenkant hoofdbord vanaf de grond (cm)
SLAT_BASE = 24.0       # onderkant latten bij "standaard" (cm); frame = 38 cm
SLAT_HIGH = 5.0        # "hoog" = 5 cm hoger
MATTRESS_GAP = 1.5     # speling rondom de matras binnen de zijplaten (cm)
BALK = 3.0             # interne steunbalk 3 x 3 cm (bij "hoog")
DRAWER_GAP = 1.0       # speling lade t.o.v. poten (cm)
DRAWER_TOP_DROP = 0.9  # lade 1 cm onder de onderkant van de ligger
DRAWER_SLOTS = ('front_left', 'front_right', 'back_left', 'back_right')   # links = hoofdhelft, rechts = voethelft
# buitenmaten van de matras-GLB's (cm, lokaal: minX, minY, minZ, maxX, maxY, maxZ) incl. bies
MATTRESS_BBOX = {
 'mattress_160x200_01': (-0.73, -0.9, 0.06, 200.5, 160.9, 26.33), 'mattress_160x210_01': (-0.73, -0.9, 0.05, 210.5, 160.9, 26.32),
 'mattress_180x200_01': (-0.73, -0.91, 0.06, 200.5, 180.91, 26.33), 'mattress_180x210_01': (-0.73, -0.91, 0.05, 210.5, 180.91, 26.32),
 'mattress_160x200_golf': (-0.5, -0.5, 0.0, 200.5, 160.5, 21.4), 'mattress_160x210_golf': (-0.5, -0.5, 0.0, 210.5, 160.5, 21.4),
 'mattress_180x200_golf': (-0.5, -0.5, 0.0, 200.5, 180.5, 21.4), 'mattress_180x210_golf': (-0.5, -0.5, 0.0, 210.5, 180.5, 21.4)}
REF = {  # onderdeel -> (L, W, H) van de GH-variant waaruit het komt
 'frame': (200,160,25), 'headboard': (200,160,40),
 'lat': (200,160,25), 'ns_klein': (210,180,50), 'ns_groot': (210,160,30), 'ns_plank': (210,180,30), 'ns_02': (200,160,40),
 'tube_hb': (210,180,50), 'tube_free': (210,180,30), 'moon_hb': (210,160,20), 'moon_free': (210,180,45),
 'moons_hb': (200,160,40), 'moons_free': (200,180,35), 'lade_front': (210,180,50), 'lade_side_right': (200,180,35), 'lade_side_left': (200,160,40)}
DEFAULT_CONFIG = {
 "width": 160, "length": 200,                           # matrasmaat (cm); frame = +2 cm, altijd 38 cm hoog
 "slat_level": "standaard",                             # lattenbodem "standaard" (24 cm) | "hoog" (+5 cm, op interne steunbalken) "color": "Black",
 "headboard": False, "lattenbodem": True, "mattress": "none",          # "01" (26 cm, stapelbed-matras) | "02" (21 cm, golf-stiksels) | "none"
 "lamp": "none", "lamp_side": "both",                                 # none|tubelight|moonlight|moonlight_small ; both|left|right
 "nightstand": "none", "nightstand_left": True, "nightstand_right": True,  # none|klein|groot|plank04|ns02
 "drawers": "none", "drawer_slots": ["front_left", "front_right"],   # none|front|side ; bij side: front_left|front_right|back_left|back_right (meerdere)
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

def pw_slope(t, bps):
    if not bps or len(bps) < 2: return 1.0
    if t <= bps[0][0] or t >= bps[-1][0]: return 1.0
    for (r0, g0), (r1, g1) in zip(bps, bps[1:]):
        if t <= r1: return (g1 - g0) / (r1 - r0)
    return 1.0

def deform_normals(verts, normals, spec, rotate=ROTATE_180):
    """Normalen mee laten veranderen met deform(): inverse-transponent van de lokale rek per as, spiegeling en rotatie."""
    sx, sy, sz, my = spec.get('x', []), spec.get('y', []), spec.get('z', []), spec.get('mirror_y', False)
    k = -1.0 if rotate else 1.0
    out = []
    for (x, y, z), (nx, ny, nz) in zip(verts, normals):
        a, b, c = nx / pw_slope(x, sx), ny / pw_slope(y, sy), nz / pw_slope(z, sz)
        if my: b = -b
        l = (a * a + b * b + c * c) ** 0.5 or 1.0
        out.append((k * a / l, k * b / l, c / l))
    return out

FRAME_PARTS = {  # onderdeel -> uit-elkaar-richting (hoekpoot incl. vastgelast hoekprofiel) (cm, GH-coordinaten: h=hoofd -X, v=voet +X, l=+Y, r=-Y)
 'frame_hoek_hl': (-25, 25, 0), 'frame_hoek_hr': (-25, -25, 0), 'frame_hoek_vl': (25, 25, 0), 'frame_hoek_vr': (25, -25, 0),
 'frame_ligger_zij_l': (0, 32, 10), 'frame_ligger_zij_r': (0, -32, 10), 'frame_ligger_kop_h': (-32, 0, 10), 'frame_ligger_kop_v': (32, 0, 10),
 'frame_middenligger': (0, 0, 18), 'frame_middenpoot': (0, 0, -0.0)}

def stage_of(name, layer):
    """Opbouwvolgorde (1 = eerst) en hoe een onderdeel binnenkomt bij toevoegen/opbouwen:
    'build' = vanaf de vloer op zijn plek, 'drop' = van boven in beeld zakken, 'slide' = van buiten beeld inschuiven,
    'magnet' = van buiten beeld aanvliegen en vastklikken."""
    if name.startswith('frame_hoek_'): return 1, 'build'
    if name.startswith('frame_ligger_') or name.startswith('frame_steunbalk_'): return 2, 'build'
    if name in ('frame_middenligger', 'frame_middenpoot'): return 3, 'build'
    if name.startswith('frame_hoekplaat_'): return 4, 'build'
    if layer == 'Lattenbodem': return 5, 'build'
    if layer == 'Hoofdbord': return (6.5 if name == 'headboard_paneel' else 6), 'drop'   # eerst staanders, dan paneel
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
    H = SLAT_BASE + 0.6                          # frame (poten, liggers, hoofdbord): vast, bovenkant 38 cm
    Hs = H + (SLAT_HIGH if c.get('slat_level') == 'hoog' else 0.0)   # lattenbodem-niveau (latten liggen op Hs - 0,6)
    hl, hw = Lf / 2, Wf / 2
    P = []
    # frame: hoekmodules vast, liggers rekken, staander rekt in z
    for fp in sorted(FRAME_PARTS):
        Hp = Hs if fp in ('frame_middenligger', 'frame_middenpoot') else H   # hoekprofiel zit vast in de poot (H)
        P.append((fp, fp, {'x': [(-63.7, -(hl - 36.3)), (63.7, hl - 36.3)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)],
                           'z': [(5, 5), (12.2, Hp - 12.8)], '_ex': FRAME_PARTS[fp]}, 'Frame'))
    if Hs > H:  # interne steunbalken langs de binnenkant van de zijliggers; latten vallen erop (middenligger gaat mee omhoog)
        zb = Hs - 0.6
        for side, sg in (('l', 1), ('r', -1)):
            y0, y1 = sorted((sg * (hw - 0.6), sg * (hw - 0.6 - BALK)))
            P.append(('frame_steunbalk_' + side, 'balk', {'x': [(0, -(hl - 0.6)), (1, hl - 0.6)], 'y': [(0, y0), (1, y1)],
                                                         'z': [(0, zb - BALK), (1, zb)], '_ex': (0, sg * 22, 14)}, 'Frame'))
    if c['headboard']:
        # staanders (links/rechts) en paneel zijn losse onderdelen
        for nm, part, ex in (('headboard_staander_l', 'headboard_staander_pos', (-40, 18, 20)), ('headboard_staander_r', 'headboard_staander_neg', (-40, -18, 20)),
                             ('headboard_paneel', 'headboard_paneel', (-55, 0, 45))):
            P.append((nm, part, {'x': [(-100, -hl)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)],
                                 'z': [(50, H + 10), (100, HEADBOARD_TOP - 5.4)], '_ex': ex}, 'Hoofdbord'))
    if c['mattress'] in ('01', '02'):
        # Zelfde Robuust-matras als het stapelbed (Rhino MATTRESS_SOURCE; 01 = 26 cm, 02 = 22 cm): mm, x = lengte vanaf
        # voeteneinde, y = breedte, hoek op de oorsprong. Plaatsen: x0.1 (mm -> cm) en verschuiven; ligt op de latten (H + 1,4).
        # 01 = stapelbed-matras (26 cm); 02 = golf-matras (GH "Matras 01", 21 cm) in dezelfde opbouw: bestand mattress_<B>x<L>_golf
        P.append(('matras', 'mattress_glb', {'glb': {'width': int(W), 'length': int(L), 'model': c['mattress'],
                                                     'file': 'mattress_%dx%d_%s' % (W, L, '01' if c['mattress'] == '01' else 'golf')},
                                             'scale': 0.1, 'translate': [-L / 2, -W / 2, Hs + 1.4], '_ex': (0, 0, 95)}, 'Matras'))
        # passend maken: 1,5 cm speling rondom binnen de zijplaten (binnenmaat = frame - 2 x 0,6)
        f = P[-1][2]['glb']['file']; b = MATTRESS_BBOX.get(f)
        if b:
            sx = (Lf - 1.2 - 2 * MATTRESS_GAP) / (b[3] - b[0]); sy = (Wf - 1.2 - 2 * MATTRESS_GAP) / (b[4] - b[1])
            P[-1][2]['scale'] = [0.1 * sx, 0.1 * sy, 0.1]
            P[-1][2]['translate'] = [-(b[0] + b[3]) / 2 * sx, -(b[1] + b[4]) / 2 * sy, Hs + 1.4 - b[2]]
    if c['lattenbodem']:
        n = slat_count(Lf); step = (Lf - 8 - 7) / (n - 1)
        for i in range(n):
            x0 = -(hl - 4) + i * step
            P.append(('lat_%02d_r' % i, 'lat_neg', {'x': [(-96, x0)], 'y': [(-77.88, -(hw - 2.12)), (-0.62, -0.62)], 'z': [(25, Hs)], '_ex': (0, -6, 55)}, 'Lattenbodem'))
            P.append(('lat_%02d_l' % i, 'lat_pos', {'x': [(-96, x0)], 'y': [(0.62, 0.62), (77.88, hw - 2.12)], 'z': [(25, Hs)], '_ex': (0, 6, 55)}, 'Lattenbodem'))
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
        # tussen de hoekpoten, 1 cm vrij van de poten en 1 cm onder de ligger
        Lr, Wr, Hr = REF['lade_front']; d = (hw - 36.3 - DRAWER_GAP) - 54.8
        P.append(('lade_voeteneinde', 'lade_front', {'x': [(25, 25), (97.1, hl - 7.9)], 'y': [(-40, -40 - d), (40, 40 + d)],
                                                  'z': [(5, 5), (Hr - 5, H - 5 - DRAWER_TOP_DROP)], '_ex': (50, 0, 0)}, 'Lades'))
    elif c['drawers'] == 'side':
        # per zijde (voor/achter) tot 2 lades: hoofd- en voethelft; 1 cm vrij van poot, middenpoot en ligger
        slots = [s for s in DRAWER_SLOTS if s in (c.get('drawer_slots') or [])]
        for slot in slots:
            fb, lr = slot.split('_')
            if lr == 'right':
                Lr, Wr, Hr = REF['lade_side_right']; part = 'lade_side_right'
                spec = {'x': [(5, 5 - 0.6), (60, hl - 41.3)], 'y': [(10, 11.05), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5 - DRAWER_TOP_DROP)]}
            else:
                Lr, Wr, Hr = REF['lade_side_left']; part = 'lade_side_left'
                spec = {'x': [(-60, -(hl - 39.3)), (-5, -5 - 1.4)], 'y': [(10, 11.05), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5 - DRAWER_TOP_DROP)]}
            spec['mirror_y'] = (fb == 'back')
            spec['_ex'] = (0, -50 if fb == 'back' else 50, 0)
            P.append(('lade_' + slot, part, spec, 'Lades'))
    return _finish(P)
