# Bedframe °04 STAPELBED - regels (puur Python, werkt in Rhino en CPython). Eenheden cm, GH-coordinaten (hoofdeinde -X,
# voorzijde/open zijde = +Y = "links" liggend), deform() draait 180 graden om Z (hoofdeinde +X, voorzijde -Y in de wereld).
# Zelfde verbindingstechniek als °04: gezette plaatstalen hoekpoten met vastgelast hoekprofiel, zijplaten (liggers)
# ertussen; staanders (hoofdbordprofiel) gebout op de hoekpoten dragen het bovenbed (hoekstukken + liggers).
import bf04_rules as B
from bf04_rules import pw, pw_slope, deform, deform_normals, MATTRESS_BBOX, FRAME_EXTRA, MATTRESS_GAP, REF, NS_PART, LAMP_PART

UPPER_TOP = {'gelijk': 150.0, 'onder_breder': 150.0, 'hoogslaper': 175.0}   # bovenkant liggers bovenbed (cm)
GUARD = 32.0           # staander/valrand boven de bovenkant van de liggers (cm) -> >= 16 cm boven de matras (EN 747)
LADDER_W = 44.0        # buitenmaat ladder (cm)
RUNG = 25.0            # sporthoogte (cm)
DESK_Z, DESK_D = 75.0, 55.0   # bureau: bovenkant 75 cm, diepte 55 cm
MATTRESS_BBOX_S = {  # kleine matrassen (stapelbed-matras 01 + golf), cm
 'mattress_80x200_01': (-0.73, -0.9, 0.05, 200.5, 80.9, 26.32), 'mattress_80x210_01': (-0.73, -0.9, 0.06, 210.5, 80.9, 26.31),
 'mattress_90x200_01': (-0.73, -0.89, 0.05, 200.5, 90.89, 26.32), 'mattress_90x210_01': (-0.73, -0.89, 0.06, 210.5, 90.89, 26.31),
 'mattress_120x200_01': (-0.73, -0.91, 0.05, 200.5, 120.91, 26.32), 'mattress_140x200_01': (-0.73, -0.9, 0.05, 200.5, 140.9, 26.32),
 'mattress_80x200_golf': (-0.5, -0.5, 0.0, 200.5, 80.5, 21.4), 'mattress_80x210_golf': (-0.5, -0.5, 0.0, 210.5, 80.5, 21.4),
 'mattress_90x200_golf': (-0.5, -0.5, 0.0, 200.5, 90.5, 21.4), 'mattress_90x210_golf': (-0.5, -0.5, 0.0, 210.5, 90.5, 21.4),
 'mattress_120x200_golf': (-0.5, -0.5, 0.0, 200.5, 120.5, 21.4), 'mattress_120x210_golf': (-0.5, -0.5, 0.0, 210.5, 120.5, 21.4),
 'mattress_140x200_golf': (-0.5, -0.5, 0.0, 200.5, 140.5, 21.4), 'mattress_140x210_golf': (-0.5, -0.5, 0.0, 210.5, 140.5, 21.4)}
NO_01_210 = (120, 140)   # 01-matras bestaat niet in 210 voor deze breedtes -> 200-bestand, passend geschaald

DEFAULT_CONFIG = {
 "opbouw": "gelijk",            # gelijk (2x zelfde maat boven elkaar) | onder_breder (onder breder, boven tegen de muur) | hoogslaper (bureau eronder)
 "width": 90, "width_onder": 140, "length": 200,   # matrasmaten (cm); width = boven (bij gelijk ook onder), width_onder bij onder_breder
 "color": "Black",
 "ladder": "voor_voeteneinde",  # voor_voeteneinde | voor_hoofdeinde | voeteneinde (kopladder) ; onder_breder -> altijd voeteneinde
 "valrand": "rondom",           # rondom (voor + achter + kop/voet) | achter (achter + kop/voet; voorzijde open)
 "slat_level": "standaard",     # onderbed lattenbodem
 "mattress_onder": "none", "mattress_boven": "none",    # none | 01 | 02
 "drawers": "none", "drawer_slots": ["front_left", "front_right"],    # onderbed: none | side
 "nightstand": "none", "nightstand_left": True, "nightstand_right": False,   # onderbed, zoals °04
 "lamp_onder": "none", "lamp_boven": "none",          # none | tubelight | moonlight
 "ambient": False,              # lichtlijn onder de liggers van het bovenbed
 "bureau": True,                # alleen bij hoogslaper
 "panel_back": False, "panel_head": False, "panel_foot": False,   # platen onder het bovenbed (achter / hoofdeinde / voeteneinde)
 "explode": 0,
}

def _x(hl):  return [(-63.7, -(hl - 36.3)), (63.7, hl - 36.3)]
def _y(hw, yc=0.0): return [(-43.7, yc - (hw - 36.3)), (43.7, yc + hw - 36.3)]
def _shift(bps, d): return [(a, b + d) for a, b in bps]

STAGES = {'Frame': 1, 'Lattenbodem': 5, 'Staanders': 6, 'Bovenbed': 7, 'Lattenbodem boven': 8, 'Valrand': 9, 'Ladder': 10,
          'Panelen': 10.5, 'Bureau': 10.7, 'Lades': 11, 'Nachtkastje': 12, 'Verlichting': 13, 'Matras': 14}
ENTRY = {'Staanders': 'drop', 'Bovenbed': 'drop', 'Lattenbodem boven': 'drop', 'Valrand': 'drop', 'Ladder': 'slide', 'Panelen': 'slide',
         'Bureau': 'slide', 'Lades': 'slide', 'Nachtkastje': 'slide', 'Verlichting': 'magnet', 'Matras': 'drop'}

def stage_of(name, layer):
    if layer in ('Frame', 'Lattenbodem', 'Hoofdbord'):
        if name.startswith('lampkap_'): return 13, 'magnet'
        if name.startswith('hoek_'): return 1, 'build'      # hoge hoek (+ vastgelaste koppelingen)
        return B.stage_of(name, layer)
    st = STAGES.get(layer, 5)
    if layer == 'Bovenbed':
        st = 7 if name.startswith('boven_hoek_') else (7.3 if name.startswith('boven_ligger_') else 7.6)
    if layer == 'Matras': st = 14 if name.endswith('_onder') else 14.5
    if layer == 'Valrand' and name.startswith('valrand_kop'): st = 9
    elif layer == 'Valrand': st = 9.3
    return st, ENTRY.get(layer, 'build')

def _finish(P):
    k = -1.0 if B.ROTATE_180 else 1.0
    for name, part, spec, layer in P:
        if 'explode' not in spec or '_ex' in spec:
            ex, ey, ez = spec.pop('_ex', (0, 0, 0)); spec['explode'] = [k * ex, k * ey, ez]
        spec['stage'], spec['entry'] = stage_of(name, layer)
    return P

def _mattress(name, W, L, model, Lf, Wf, zs, yc, ex):
    Lfile = 200 if (model == '01' and W in NO_01_210 and L == 210) else L
    f = 'mattress_%dx%d_%s' % (W, Lfile, '01' if model == '01' else 'golf')
    spec = {'glb': {'width': int(W), 'length': int(L), 'model': model, 'file': f}, 'scale': 0.1, 'translate': [-L / 2, yc - W / 2, zs + 1.4], '_ex': ex}
    b = MATTRESS_BBOX_S.get(f) or MATTRESS_BBOX.get(f)
    if b:
        sx = (Lf - 1.2 - 2 * MATTRESS_GAP) / (b[3] - b[0]); sy = (Wf - 1.2 - 2 * MATTRESS_GAP) / (b[4] - b[1])
        spec['scale'] = [0.1 * sx, 0.1 * sy, 0.1]
        spec['translate'] = [-(b[0] + b[3]) / 2 * sx, yc - (b[1] + b[4]) / 2 * sy, zs + 1.4 - b[2]]
    return (name, 'mattress_glb', spec, 'Matras')

def _slats(prefix, Lf, hw, zs, yc, layer, ex_z):
    P = []; hl = Lf / 2; n = B.slat_count(Lf); step = (Lf - 8 - 7) / (n - 1)
    for i in range(n):
        x0 = -(hl - 4) + i * step
        P.append(('%s%02d_r' % (prefix, i), 'lat_neg', {'x': [(-96, x0)], 'y': [(-77.88, yc - (hw - 2.12)), (-0.62, yc - 0.62)], 'z': [(25, zs)], '_ex': (0, -6, ex_z)}, layer))
        P.append(('%s%02d_l' % (prefix, i), 'lat_pos', {'x': [(-96, x0)], 'y': [(0.62, yc + 0.62), (77.88, yc + hw - 2.12)], 'z': [(25, zs)], '_ex': (0, 6, ex_z)}, layer))
    return P

def _lamp(prefix, kind, hl, hw, yc, zH, sides, ex_z):
    """tubelight / moonlight aan de staanders van het hoofdeinde (zoals °04 met hoofdbord), zH = 'H' van dat niveau."""
    P = []
    if kind not in ('tubelight', 'moonlight'): return P
    base = LAMP_PART[kind] + '_hb'; Lr, Wr, Hr = REF[base]
    have = {'moon_hb': ('pos',)}.get(base, ('pos', 'neg'))
    for s in sides:
        src = s if s in have else have[0]; sg = 1 if src == 'pos' else -1; ss = 1 if s == 'pos' else -1
        spec = {'x': [(-Lr / 2.0, -hl)], 'y': [(sg * Wr / 2.0, yc + sg * hw)], 'z': [(Hr, zH)], 'mirror_y': src != s, '_ex': (-20, ss * 12, ex_z)}
        if src != s: spec['y'] = [(sg * Wr / 2.0, -(yc + ss * hw))]   # spiegelen gebeurt na de y-afbeelding
        nm = prefix + ('links' if s == 'pos' else 'rechts')
        P.append(('lamp_' + nm, base + '_' + src, spec, 'Verlichting'))
        if base.startswith('tube'): P.append(('lampkap_' + nm, base + '_caps_' + src, dict(spec), 'Frame'))
    return P

def layout(cfg):
    c = dict(DEFAULT_CONFIG); c.update(cfg or {})
    mode = c['opbouw']; L = float(c['length']); Wu = float(c['width'])
    Wl = float(c['width_onder']) if mode == 'onder_breder' else Wu
    Lf = L + FRAME_EXTRA; hl = Lf / 2
    Wuf, Wlf = Wu + FRAME_EXTRA, Wl + FRAME_EXTRA; hwu, hwl = Wuf / 2, Wlf / 2
    ycu = -(hwl - hwu)                      # bovenbed tegen de achterzijde (muur, -Y)
    Zt = UPPER_TOP[mode]; Hu = Zt - 13.4    # 'H' van het bovenbed (latten op Hu)
    Ptop = Zt + GUARD; Zg = Zt + 1.5        # bovenkant staander, onderkant valrand
    ladder = 'voeteneinde' if mode == 'onder_breder' else c['ladder']
    # hoge hoeken: dezelfde gezette hoekplaat als de °04-poot, doorlopend tot de bovenkant van de valrand
    tall = ['hl', 'hr', 'vl', 'vr'] if mode != 'onder_breder' else ['hr', 'vr']     # onder breder: alleen de achterhoeken (muurzijde)
    if mode != 'onder_breder' and ladder == 'voeteneinde' and 2 * hwu - 72.6 < LADDER_W + 2: ladder = 'voor_voeteneinde'   # kopladder past niet tussen de hoeken
    P = []
    # ---- onderbed: exact het °04-frame (de hoekpoten worden hoge hoeken)
    if mode != 'hoogslaper':
        low = B.layout({'width': Wl, 'length': L, 'slat_level': c['slat_level'], 'headboard': False, 'lattenbodem': True,
                        'mattress': 'none', 'lamp': 'none', 'nightstand': c['nightstand'], 'nightstand_left': c['nightstand_left'],
                        'nightstand_right': c['nightstand_right'], 'drawers': 'side' if c['drawers'] == 'side' else 'none',
                        'drawer_slots': c['drawer_slots']})
        H = B.SLAT_BASE + 0.6; Hs = H + (B.SLAT_HIGH if c['slat_level'] == 'hoog' else 0.0)
        for n, p, s, l in low:
            if n[len('frame_hoek_'):] in tall and n.startswith('frame_hoek_'): continue
            s = dict(s); s.pop('stage', None); s.pop('entry', None)
            P.append((n, p, s, l))
        if c['mattress_onder'] in ('01', '02'):
            P.append(_mattress('matras_onder', int(Wl), int(L), c['mattress_onder'], Lf, Wlf, Hs, 0.0, (0, 0, 95)))
        if mode == 'onder_breder':   # voorste hoek is een gewone poot: lamp op de zijligger, zoals °04 zonder hoofdbord
            if c['lamp_onder'] in ('tubelight', 'moonlight'):
                for n, p, s, l in B.layout({'width': Wl, 'length': L, 'headboard': False, 'lattenbodem': False, 'lamp': c['lamp_onder'], 'lamp_side': 'left'}):
                    if l == 'Verlichting' or n.startswith('lampkap_'):
                        s = dict(s); s.pop('stage', None); s.pop('entry', None); P.append((n.replace('lamp_', 'lamp_onder_').replace('lampkap_', 'lampkap_onder_'), p, s, l))
        else:
            P += _lamp('onder_', c['lamp_onder'], hl, hwl, 0.0, H, ('pos', 'neg'), 30)
    for k in tall:
        ex = B.FRAME_PARTS['frame_hoek_' + k]
        P.append(('hoek_' + k, 'hoek_plaat_' + k, {'x': _x(hl), 'y': _y(hwu, ycu), 'z': [(5, 5), (12.2, Ptop - 26.2)], '_ex': ex}, 'Frame'))
        if mode != 'hoogslaper':
            P.append(('hoek_%s_koppeling_onder' % k, 'hoek_koppeling_' + k, {'x': _x(hl), 'y': _y(hwu, ycu), 'z': [(5, 5), (12.2, B.SLAT_BASE + 0.6 - 12.8)], '_ex': ex}, 'Frame'))
        P.append(('hoek_%s_koppeling_boven' % k, 'hoek_koppeling_' + k, {'x': _x(hl), 'y': _y(hwu, ycu), 'z': [(24.0, Zt - 14.4)], '_ex': ex}, 'Frame'))
    # ---- onder breder: voorste hoeken van het bovenbed op slanke staanders buiten de kopplaten van het onderbed
    zpost = [(37.6, 0.0), (55.0, 17.4), (66.0, Zg - 1.4), (100.0, Ptop - 5.4)]
    if mode == 'onder_breder':
        for e, sx in (('h', -1), ('v', 1)):
            P.append(('staander_%s_l' % e, 'post_%s_pos' % e, {'x': [(sx * 100, sx * (hl + 8.9))], 'y': _y(hwu, ycu), 'z': list(zpost), '_ex': (sx * 30, 25, 40)}, 'Staanders'))
    # ---- bovenbed: zijplaten (+ koppelingen hierboven); bij onder breder voor de voorste hoeken een ingekorte hoekpoot
    zup = [(0.0, Zt - 14.3 - 0.3), (24.0, Zt - 14.4), (38.4, Zt)]   # hoekpoot ingekort: onderkant gelijk met de ligger
    zrail = [(24.1, Zt - 14.3), (38.4, Zt)]
    for fp, ex in sorted(B.FRAME_PARTS.items()):
        if fp in ('frame_middenpoot',): continue
        nm = fp.replace('frame_', 'boven_')
        if fp == 'frame_middenligger':
            P.append((nm, fp, {'x': _x(hl), 'y': _y(hwu, ycu), 'z': [(20.3, Hu - 4.3), (24.3, Hu - 0.3)], '_ex': (0, 0, 60)}, 'Bovenbed'))
            continue
        if fp.startswith('frame_hoek_') and fp[len('frame_hoek_'):] in tall: continue
        z = zup if fp.startswith('frame_hoek_') else zrail
        P.append((nm, fp, {'x': _x(hl), 'y': _y(hwu, ycu), 'z': z, '_ex': (ex[0], ex[1], 70 + ex[2])}, 'Bovenbed'))
    P += _slats('boven_lat_', Lf, hwu, Hu, ycu, 'Lattenbodem boven', 120)
    if c['mattress_boven'] in ('01', '02'):
        P.append(_mattress('matras_boven', int(Wu), int(L), c['mattress_boven'], Lf, Wuf, Hu, ycu, (0, 0, 160)))
    # ---- valrand tussen de hoeken, vlak met de buitenkant (hoofdbordpaneel-stijl)
    zg = [(66.0, Zg - 1.4), (100.0, Ptop - 5.4)]
    xi = hl - 36.3 - 0.5                                   # binnenkant hoek langs de lange zijde (0,5 cm speling)
    y_back = ycu - (hwu - 36.3) + 0.5                      # binnenkant achterhoek langs de kop
    y_front = ycu + hwu - 4.45 if mode == 'onder_breder' else ycu + hwu - 36.3 - 0.5
    def seg(a, b): return [(-70, a + 5.55), (70, b - 5.55)]
    P.append(('valrand_kop_h', 'paneel_kop_h', {'x': [(-100, -hl + 2.4)], 'y': seg(y_back, y_front), 'z': list(zg), '_ex': (-40, 0, 60)}, 'Valrand'))
    if ladder != 'voeteneinde':
        P.append(('valrand_kop_v', 'paneel_kop_v', {'x': [(100, hl - 2.4)], 'y': seg(y_back, y_front), 'z': list(zg), '_ex': (40, 0, 60)}, 'Valrand'))
    P.append(('valrand_achter', 'valrand_neg', {'x': seg(-xi, xi), 'y': [(-43.7, ycu - (hwu - 36.3) + 2.4)], 'z': list(zg), '_ex': (0, -40, 60)}, 'Valrand'))
    if c['valrand'] == 'rondom':
        yv = [(43.7, ycu + hwu - 36.3 - 2.4)]
        xf = hl - 4.45 if mode == 'onder_breder' else xi
        if ladder in ('voor_voeteneinde', 'voor_hoofdeinde'):
            sgn = 1 if ladder == 'voor_voeteneinde' else -1
            xa = sgn * (hl - 36.3 - 1.0 - LADDER_W - 1.0)  # opening: ladder + 1 cm
            a, b = (-xf, xa) if sgn == 1 else (xa, xf)
            P.append(('valrand_voor', 'valrand_pos', {'x': seg(a, b), 'y': yv, 'z': list(zg), '_ex': (0, 40, 60)}, 'Valrand'))
        else:
            P.append(('valrand_voor', 'valrand_pos', {'x': seg(-xf, xf), 'y': yv, 'z': list(zg), '_ex': (0, 40, 60)}, 'Valrand'))
    # ---- ladder
    rung_z = []
    z = RUNG
    while z < Zt - 8: rung_z.append(z); z += RUNG
    if ladder in ('voor_voeteneinde', 'voor_hoofdeinde'):
        sgn = 1 if ladder == 'voor_voeteneinde' else -1
        xc = sgn * (hl - 36.3 - 1.0 - LADDER_W / 2)
        yl = [(80.0, ycu + hwu)]
        for nm, x0 in (('a', xc - LADDER_W / 2 + 3), ('b', xc + LADDER_W / 2 - 3)):
            P.append(('ladder_boom_' + nm, 'ladder_boom_x', {'x': [(0, x0)], 'y': yl, 'z': [(0, 0), (100, Zt)], '_ex': (0, 70, 0)}, 'Ladder'))
            P.append(('ladder_haak_' + nm, 'ladder_haak_x', {'x': [(0, x0)], 'y': yl, 'z': [(100, Zt)], '_ex': (0, 70, 0)}, 'Ladder'))
        for i, zr in enumerate(rung_z):
            P.append(('ladder_sport_%02d' % i, 'ladder_sport_x', {'x': [(-20, xc - LADDER_W / 2 + 6), (20, xc + LADDER_W / 2 - 6)], 'y': yl, 'z': [(0, zr)], '_ex': (0, 70, 0)}, 'Ladder'))
    elif ladder == 'voeteneinde':
        yc = (ycu - hwu + 36.3 + ycu + hwu - 9.4) / 2 if mode == 'onder_breder' else ycu
        xl = [(100.0, hl)]
        for nm, y0 in (('a', yc - LADDER_W / 2 + 3), ('b', yc + LADDER_W / 2 - 3)):
            P.append(('ladder_boom_' + nm, 'ladder_boom_y', {'x': xl, 'y': [(0, y0)], 'z': [(0, 0), (100, Zt)], '_ex': (70, 0, 0)}, 'Ladder'))
            P.append(('ladder_haak_' + nm, 'ladder_haak_y', {'x': xl, 'y': [(0, y0)], 'z': [(100, Zt)], '_ex': (70, 0, 0)}, 'Ladder'))
        for i, zr in enumerate(rung_z):
            P.append(('ladder_sport_%02d' % i, 'ladder_sport_y', {'x': xl, 'y': [(-20, yc - LADDER_W / 2 + 6), (20, yc + LADDER_W / 2 - 6)], 'z': [(0, zr)], '_ex': (70, 0, 0)}, 'Ladder'))
    # ---- bovenbed: lamp aan de staanders, lichtlijn onder de liggers
    P += _lamp('boven_', c['lamp_boven'], hl, hwu, ycu, Ptop - 65.4,   # lamp-top 2,6 cm onder de staander (zoals °04 met hoofdbord)
                 ('neg',) if mode == 'onder_breder' else ('pos', 'neg'), 90)
    if c['ambient']:
        zl = Zt - 14.3
        for s, sg in (('voor', 1), ('achter', -1)):
            y0 = ycu + sg * (hwu - 3.6); y1 = y0 + sg * 1.2
            P.append(('ambient_' + s, 'balk', {'x': [(0, -(hl - 36.3)), (1, hl - 36.3)], 'y': [(0, min(y0, y1)), (1, max(y0, y1))],
                                              'z': [(0, zl - 0.6), (1, zl)], '_ex': (0, sg * 20, 40)}, 'Verlichting'))
    # ---- platen onder het bovenbed (tussen de hoeken, vlak met de buitenkant), bureau bij hoogslaper
    zp0 = 6.0 if mode == 'hoogslaper' else 40.0; zp1 = Zt - 14.3 - 1.0
    zpl = [(2, zp0 + 2), (98, zp1 - 2)]
    yb_front = ycu + hwu - 9.5 if mode == 'onder_breder' else ycu + hwu - 36.3 - 0.5
    if c['panel_back']:
        P.append(('paneel_achter', 'plaat_xz', {'x': [(-48, -xi + 2), (48, xi - 2)], 'y': [(0, ycu - hwu)], 'z': zpl, '_ex': (0, -50, 0)}, 'Panelen'))
    for key, e, sx in (('panel_head', 'h', -1), ('panel_foot', 'v', 1)):
        if c[key]:
            P.append(('paneel_' + ('hoofd' if e == 'h' else 'voet'), 'plaat_yz', {'x': [(0, -hl if sx < 0 else hl - 0.3)],
                      'y': [(-48, y_back + 2), (48, yb_front - 2)], 'z': zpl, '_ex': (sx * 50, 0, 0)}, 'Panelen'))
    if mode == 'hoogslaper' and c['bureau']:
        P.append(('bureau', 'bureau_blad', {'x': [(-48, -(hl - 1.0) + 2), (48, hl - 1.0 - 2)], 'y': [(1, ycu - hwu + 1.0), (59, ycu - hwu + DESK_D - 1)],
                                            'z': [(0, DESK_Z - 3.0)], '_ex': (0, 40, 0)}, 'Bureau'))
    return _finish(P)
