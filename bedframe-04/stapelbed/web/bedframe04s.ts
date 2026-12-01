// Bedframe °04 STAPELBED — regels voor de webconfigurator. 1-op-1 port van rhino/bf04s_rules.py (bron van waarheid).
// Zelfde systeem als bedframe04.ts (cm, Z omhoog, GH-coordinaten met hoofdeinde -X; deform() draait 180° om Z):
// voorzijde (open zijde, ladder) = +Y in GH = -Y in de wereld; achterzijde (muur) = -Y in GH.
// Onderdelen: models/bedframe-04/bf04s_parts.glb (= alle °04-onderdelen + post_*, paneel_kop_*, valrand_*, ladder_*, plaat_*, bureau_blad).
import { pw, deform, deformNormals, pwSlope, stageOf as stageOfBase, layout as layoutBase, slatCount, FRAME_EXTRA, MATTRESS_GAP,
  MATTRESS_BBOX, FRAME_PARTS, SLAT_BASE, SLAT_HIGH, ROTATE_180, DRAWER_SLOTS } from './bedframe04';
import type { Bp, Spec, Item as BaseItem, DrawerSlot } from './bedframe04';
export { pw, deform, deformNormals, pwSlope, DRAWER_SLOTS };
export type { Bp, Spec, DrawerSlot };

/** Bovenkant liggers bovenbed (cm) per opbouw. */
export const UPPER_TOP = { gelijk: 150, onder_breder: 150, hoogslaper: 175 } as const;
/** Staander/valrand boven de bovenkant van de liggers (cm): >= 16 cm boven de matras (EN 747). */
export const GUARD = 32;
export const LADDER_W = 44;
export const RUNG = 25;
export const DESK_Z = 75, DESK_D = 55;
/** Kleine matrassen (cm, lokaal: minX, minY, minZ, maxX, maxY, maxZ). 01 = stapelbed-matras, golf = Matras 02. */
export const MATTRESS_BBOX_S: Record<string, [number, number, number, number, number, number]> = {
  mattress_80x200_01: [-0.73, -0.9, 0.05, 200.5, 80.9, 26.32], mattress_80x210_01: [-0.73, -0.9, 0.06, 210.5, 80.9, 26.31],
  mattress_90x200_01: [-0.73, -0.89, 0.05, 200.5, 90.89, 26.32], mattress_90x210_01: [-0.73, -0.89, 0.06, 210.5, 90.89, 26.31],
  mattress_120x200_01: [-0.73, -0.91, 0.05, 200.5, 120.91, 26.32], mattress_140x200_01: [-0.73, -0.9, 0.05, 200.5, 140.9, 26.32],
  mattress_80x200_golf: [-0.5, -0.5, 0.0, 200.5, 80.5, 21.4], mattress_80x210_golf: [-0.5, -0.5, 0.0, 210.5, 80.5, 21.4],
  mattress_90x200_golf: [-0.5, -0.5, 0.0, 200.5, 90.5, 21.4], mattress_90x210_golf: [-0.5, -0.5, 0.0, 210.5, 90.5, 21.4],
  mattress_120x200_golf: [-0.5, -0.5, 0.0, 200.5, 120.5, 21.4], mattress_120x210_golf: [-0.5, -0.5, 0.0, 210.5, 120.5, 21.4],
  mattress_140x200_golf: [-0.5, -0.5, 0.0, 200.5, 140.5, 21.4], mattress_140x210_golf: [-0.5, -0.5, 0.0, 210.5, 140.5, 21.4],
};
/** 01-matras bestaat niet in 210 voor deze breedtes -> 200-bestand, passend geschaald. */
export const NO_01_210 = [120, 140];

export type LayerS = BaseItem['layer'] | 'Staanders' | 'Bovenbed' | 'Lattenbodem boven' | 'Valrand' | 'Ladder' | 'Panelen' | 'Bureau';
export interface Item { name: string; part: string; spec: Spec; layer: LayerS }

export interface Bedframe04SConfig {
  /** gelijk = 2x dezelfde maat boven elkaar; onder_breder = onder breder, boven tegen de muur (achterzijde); hoogslaper = bureau eronder. */
  opbouw: 'gelijk' | 'onder_breder' | 'hoogslaper';
  /** Matrasmaat boven (bij gelijk ook onder) en onder (alleen bij onder_breder). */
  width: 80 | 90 | 120 | 140; width_onder: 120 | 140 | 160; length: 200 | 210;
  color: 'Black' | 'WarmGray' | 'Burgundy';
  /** Ladder: voorzijde bij het voeteneinde / hoofdeinde, of kopladder aan het voeteneinde. onder_breder -> altijd 'voeteneinde'. */
  ladder: 'voor_voeteneinde' | 'voor_hoofdeinde' | 'voeteneinde';
  /** rondom = voor + achter + kop/voet; achter = voorzijde open. */
  valrand: 'rondom' | 'achter';
  slat_level: 'standaard' | 'hoog';
  mattress_onder: '01' | '02' | 'none'; mattress_boven: '01' | '02' | 'none';
  drawers: 'none' | 'side'; drawer_slots: DrawerSlot[];
  nightstand: 'none' | 'klein' | 'groot' | 'plank04' | 'ns02'; nightstand_left: boolean; nightstand_right: boolean;
  lamp_onder: 'none' | 'tubelight' | 'moonlight'; lamp_boven: 'none' | 'tubelight' | 'moonlight';
  /** Lichtlijn onder de liggers van het bovenbed (glow-materiaal). */
  ambient: boolean;
  /** Alleen bij hoogslaper. */
  bureau: boolean;
  panel_back: boolean; panel_head: boolean; panel_foot: boolean;
  explode: number;
}
export const DEFAULT_CONFIG: Bedframe04SConfig = {
  opbouw: 'gelijk', width: 90, width_onder: 140, length: 200, color: 'Black', ladder: 'voor_voeteneinde', valrand: 'rondom',
  slat_level: 'standaard', mattress_onder: 'none', mattress_boven: 'none', drawers: 'none', drawer_slots: ['front_left', 'front_right'],
  nightstand: 'none', nightstand_left: true, nightstand_right: false, lamp_onder: 'none', lamp_boven: 'none', ambient: false,
  bureau: true, panel_back: false, panel_head: false, panel_foot: false, explode: 0,
};
const REF_LAMP: Record<string, [number, number, number]> = { tube_hb: [210, 180, 50], moon_hb: [210, 160, 20] };
const LAMP_PART: Record<string, string> = { tubelight: 'tube', moonlight: 'moon' };

const xb = (hl: number): Bp => [[-63.7, -(hl - 36.3)], [63.7, hl - 36.3]];
const yb = (hw: number, yc = 0): Bp => [[-43.7, yc - (hw - 36.3)], [43.7, yc + hw - 36.3]];

const STAGES: Record<string, number> = { Frame: 1, Lattenbodem: 5, Staanders: 6, Bovenbed: 7, 'Lattenbodem boven': 8, Valrand: 9, Ladder: 10,
  Panelen: 10.5, Bureau: 10.7, Lades: 11, Nachtkastje: 12, Verlichting: 13, Matras: 14 };
const ENTRY: Record<string, NonNullable<Spec['entry']>> = { Staanders: 'drop', Bovenbed: 'drop', 'Lattenbodem boven': 'drop', Valrand: 'drop',
  Ladder: 'slide', Panelen: 'slide', Bureau: 'slide', Lades: 'slide', Nachtkastje: 'slide', Verlichting: 'magnet', Matras: 'drop' };

export function stageOf(name: string, layer: LayerS): [number, NonNullable<Spec['entry']>] {
  if (layer === 'Frame' || layer === 'Lattenbodem' || layer === 'Hoofdbord') {
    if (name.startsWith('lampkap_')) return [13, 'magnet'];
    if (name.startsWith('hoek_')) return [1, 'build']; // hoge hoek (+ vastgelaste koppelingen)
    return stageOfBase(name, layer);
  }
  let st = STAGES[layer] ?? 5;
  if (layer === 'Bovenbed') st = name.startsWith('boven_hoek_') ? 7 : name.startsWith('boven_ligger_') ? 7.3 : 7.6;
  if (layer === 'Matras') st = name.endsWith('_onder') ? 14 : 14.5;
  if (layer === 'Valrand' && name.startsWith('valrand_kop')) st = 9; else if (layer === 'Valrand') st = 9.3;
  return [st, ENTRY[layer] ?? 'build'];
}
function finish(P: Item[]): Item[] {
  const k = ROTATE_180 ? -1 : 1;
  for (const it of P) {
    if (!it.spec.explode || it.spec._ex) { const [ex, ey, ez] = it.spec._ex ?? [0, 0, 0]; delete it.spec._ex; it.spec.explode = [k * ex, k * ey, ez]; }
    [it.spec.stage, it.spec.entry] = stageOf(it.name, it.layer);
  }
  return P;
}
function mattress(name: string, W: number, L: number, model: '01' | '02', Lf: number, Wf: number, zs: number, yc: number, ex: [number, number, number]): Item {
  const Lfile = model === '01' && NO_01_210.includes(W) && L === 210 ? 200 : L;
  const file = `mattress_${W}x${Lfile}_${model === '01' ? '01' : 'golf'}`;
  const spec: Spec = { glb: { width: W, length: L, model, file }, scale: 0.1 as any, translate: [-L / 2, yc - W / 2, zs + 1.4], _ex: ex };
  const b = MATTRESS_BBOX_S[file] ?? MATTRESS_BBOX[file];
  if (b) {
    const sx = (Lf - 1.2 - 2 * MATTRESS_GAP) / (b[3] - b[0]), sy = (Wf - 1.2 - 2 * MATTRESS_GAP) / (b[4] - b[1]);
    spec.scale = [0.1 * sx, 0.1 * sy, 0.1];
    spec.translate = [-(b[0] + b[3]) / 2 * sx, yc - (b[1] + b[4]) / 2 * sy, zs + 1.4 - b[2]];
  }
  return { name, part: 'mattress_glb', spec, layer: 'Matras' };
}
function slats(prefix: string, Lf: number, hw: number, zs: number, yc: number, layer: LayerS, exZ: number): Item[] {
  const P: Item[] = []; const hl = Lf / 2, n = slatCount(Lf), step = (Lf - 8 - 7) / (n - 1);
  for (let i = 0; i < n; i++) {
    const x0 = -(hl - 4) + i * step, ii = String(i).padStart(2, '0');
    P.push({ name: `${prefix}${ii}_r`, part: 'lat_neg', spec: { x: [[-96, x0]], y: [[-77.88, yc - (hw - 2.12)], [-0.62, yc - 0.62]], z: [[25, zs]], _ex: [0, -6, exZ] }, layer });
    P.push({ name: `${prefix}${ii}_l`, part: 'lat_pos', spec: { x: [[-96, x0]], y: [[0.62, yc + 0.62], [77.88, yc + hw - 2.12]], z: [[25, zs]], _ex: [0, 6, exZ] }, layer });
  }
  return P;
}
function lamp(prefix: string, kind: string, hl: number, hw: number, yc: number, zH: number, sides: ('pos' | 'neg')[], exZ: number): Item[] {
  const P: Item[] = [];
  if (kind !== 'tubelight' && kind !== 'moonlight') return P;
  const base = LAMP_PART[kind] + '_hb'; const [Lr, Wr, Hr] = REF_LAMP[base];
  const have: string[] = base === 'moon_hb' ? ['pos'] : ['pos', 'neg'];
  for (const s of sides) {
    const src = have.includes(s) ? s : have[0]; const sg = src === 'pos' ? 1 : -1, ss = s === 'pos' ? 1 : -1;
    const spec: Spec = { x: [[-Lr / 2, -hl]], y: [[sg * Wr / 2, yc + sg * hw]], z: [[Hr, zH]], mirrorY: src !== s, _ex: [-20, ss * 12, exZ] };
    if (src !== s) spec.y = [[sg * Wr / 2, -(yc + ss * hw)]];
    const nm = prefix + (s === 'pos' ? 'links' : 'rechts');
    P.push({ name: 'lamp_' + nm, part: `${base}_${src}`, spec, layer: 'Verlichting' });
    if (base.startsWith('tube')) P.push({ name: 'lampkap_' + nm, part: `${base}_caps_${src}`, spec: { ...spec }, layer: 'Frame' });
  }
  return P;
}
const strip = (it: BaseItem): Item => { const spec = { ...it.spec }; delete spec.stage; delete spec.entry; return { name: it.name, part: it.part, spec, layer: it.layer }; };

export function layout(cfgIn: Partial<Bedframe04SConfig>): Item[] {
  const c = { ...DEFAULT_CONFIG, ...cfgIn };
  const mode = c.opbouw, L = +c.length, Wu = +c.width, Wl = mode === 'onder_breder' ? +c.width_onder : Wu;
  const Lf = L + FRAME_EXTRA, hl = Lf / 2, Wuf = Wu + FRAME_EXTRA, Wlf = Wl + FRAME_EXTRA, hwu = Wuf / 2, hwl = Wlf / 2;
  const ycu = -(hwl - hwu);
  const Zt = UPPER_TOP[mode], Hu = Zt - 13.4, Ptop = Zt + GUARD, Zg = Zt + 1.5;
  let ladder: Bedframe04SConfig['ladder'] = mode === 'onder_breder' ? 'voeteneinde' : c.ladder;
  // hoge hoeken: dezelfde gezette hoekplaat als de °04-poot, doorlopend tot de bovenkant van de valrand
  const tall = mode !== 'onder_breder' ? ['hl', 'hr', 'vl', 'vr'] : ['hr', 'vr']; // onder breder: alleen de achterhoeken (muurzijde)
  if (mode !== 'onder_breder' && ladder === 'voeteneinde' && 2 * hwu - 72.6 < LADDER_W + 2) ladder = 'voor_voeteneinde'; // kopladder past niet tussen de hoeken
  let P: Item[] = [];
  if (mode !== 'hoogslaper') {
    const low = layoutBase({ width: Wl as any, length: L as any, slat_level: c.slat_level, headboard: false, lattenbodem: true, mattress: 'none', lamp: 'none',
      nightstand: c.nightstand, nightstand_left: c.nightstand_left, nightstand_right: c.nightstand_right, drawers: c.drawers === 'side' ? 'side' : 'none',
      drawer_slots: c.drawer_slots });
    const H = SLAT_BASE + 0.6, Hs = H + (c.slat_level === 'hoog' ? SLAT_HIGH : 0);
    for (const it of low) { if (it.name.startsWith('frame_hoek_') && tall.includes(it.name.slice('frame_hoek_'.length))) continue; P.push(strip(it)); }
    if (c.mattress_onder === '01' || c.mattress_onder === '02') P.push(mattress('matras_onder', Wl, L, c.mattress_onder, Lf, Wlf, Hs, 0, [0, 0, 95]));
    if (mode === 'onder_breder') {
      if (c.lamp_onder === 'tubelight' || c.lamp_onder === 'moonlight') {
        for (const it of layoutBase({ width: Wl as any, length: L as any, headboard: false, lattenbodem: false, lamp: c.lamp_onder, lamp_side: 'left' }))
          if (it.layer === 'Verlichting' || it.name.startsWith('lampkap_')) { const s = strip(it); s.name = s.name.replace('lamp_', 'lamp_onder_').replace('lampkap_', 'lampkap_onder_'); P.push(s); }
      }
    } else P = P.concat(lamp('onder_', c.lamp_onder, hl, hwl, 0, H, ['pos', 'neg'], 30));
  }
  for (const k of tall) {
    const ex = FRAME_PARTS['frame_hoek_' + k];
    P.push({ name: 'hoek_' + k, part: 'hoek_plaat_' + k, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[5, 5], [12.2, Ptop - 26.2]], _ex: [...ex] as [number, number, number] }, layer: 'Frame' });
    if (mode !== 'hoogslaper') P.push({ name: `hoek_${k}_koppeling_onder`, part: 'hoek_koppeling_' + k, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[5, 5], [12.2, SLAT_BASE + 0.6 - 12.8]], _ex: [...ex] as [number, number, number] }, layer: 'Frame' });
    P.push({ name: `hoek_${k}_koppeling_boven`, part: 'hoek_koppeling_' + k, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[24, Zt - 14.4]], _ex: [...ex] as [number, number, number] }, layer: 'Frame' });
  }
  // onder breder: voorste hoeken van het bovenbed op slanke staanders buiten de kopplaten van het onderbed
  const zpost: Bp = [[37.6, 0], [55, 17.4], [66, Zg - 1.4], [100, Ptop - 5.4]];
  if (mode === 'onder_breder')
    for (const [e, sx] of [['h', -1], ['v', 1]] as const)
      P.push({ name: `staander_${e}_l`, part: `post_${e}_pos`, spec: { x: [[sx * 100, sx * (hl + 8.9)]], y: yb(hwu, ycu), z: zpost.map(p => [...p] as [number, number]), _ex: [sx * 30, 25, 40] }, layer: 'Staanders' });
  // bovenbed
  const zup: Bp = [[0, Zt - 14.3 - 0.3], [24, Zt - 14.4], [38.4, Zt]], zrail: Bp = [[24.1, Zt - 14.3], [38.4, Zt]];
  // dragers van het bovenbed lopen door tot de bovenkant van de hoeken (= valbeveiliging); 2 verbindingspunten per hoek
  const ztall: Bp = [[24.1, Zt - 14.3], [24.7, Zt - 13.7], [38.4, Ptop]];
  const frontLadder = (ladder === 'voor_voeteneinde' || ladder === 'voor_hoofdeinde') && mode !== 'onder_breder';
  const sgnL = ladder === 'voor_voeteneinde' ? 1 : -1;
  const railTall = (rail: string, end: string): boolean => {
    if (rail === 'zij_r' || rail === 'kop_h') return true;
    if (rail === 'kop_v') return ladder !== 'voeteneinde';
    if (c.valrand !== 'rondom') return false;
    if (frontLadder) return (end === 'h') === (sgnL === 1);
    return true;
  };
  for (const fp of Object.keys(FRAME_PARTS).sort()) {
    if (fp === 'frame_middenpoot') continue;
    const ex = FRAME_PARTS[fp], nm = fp.replace('frame_', 'boven_');
    if (fp === 'frame_middenligger') { P.push({ name: nm, part: fp, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[20.3, Hu - 4.3], [24.3, Hu - 0.3]], _ex: [0, 0, 60] }, layer: 'Bovenbed' }); continue; }
    if (fp.startsWith('frame_hoek_')) {
      if (tall.includes(fp.slice('frame_hoek_'.length))) continue;
      P.push({ name: nm, part: fp, spec: { x: xb(hl), y: yb(hwu, ycu), z: zup, _ex: [ex[0], ex[1], 70 + ex[2]] }, layer: 'Bovenbed' }); continue;
    }
    const rail = fp.slice('frame_ligger_'.length), exv: [number, number, number] = [ex[0], ex[1], 70 + ex[2]];
    if (rail === 'zij_l' && frontLadder && c.valrand === 'rondom') {
      const xa = sgnL * (hl - 36.3 - 1 - LADDER_W - 1);
      let [a, b] = sgnL === 1 ? [-(hl - 36.3), xa] : [xa, hl - 36.3];
      P.push({ name: nm, part: fp, spec: { x: [[-63.7, a], [63.7, b]], y: yb(hwu, ycu), z: ztall, _ex: exv }, layer: 'Bovenbed' });
      [a, b] = sgnL === 1 ? [xa, hl - 36.3] : [-(hl - 36.3), xa];
      P.push({ name: nm + '_laag', part: fp, spec: { x: [[-63.7, a], [63.7, b]], y: yb(hwu, ycu), z: zrail, _ex: [...exv] as [number, number, number] }, layer: 'Bovenbed' });
      continue;
    }
    P.push({ name: nm, part: fp, spec: { x: xb(hl), y: yb(hwu, ycu), z: railTall(rail, 'h') ? ztall : zrail, _ex: exv }, layer: 'Bovenbed' });
  }
  for (const k of tall) {
    const ex = FRAME_PARTS['frame_hoek_' + k], e = k[0], s = k[1];
    for (const [kant, rail] of [['kop', 'kop_' + e], ['zij', 'zij_' + s]])
      if (railTall(rail, e)) P.push({ name: `hoek_${k}_beugel_${kant}`, part: `hoek_beugel_${kant}_${k}`, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[24, Ptop - 14.4]], _ex: [...ex] as [number, number, number] }, layer: 'Frame' });
      else if (kant === 'zij' && c.valrand === 'rondom') P.push({ name: `hoek_${k}_beugel_zij`, part: `hoek_beugel_zij_${k}`, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[24, Zt - 14.4]], _ex: [...ex] as [number, number, number] }, layer: 'Frame' });
  }
  P = P.concat(slats('boven_lat_', Lf, hwu, Hu, ycu, 'Lattenbodem boven', 120));
  if (c.mattress_boven === '01' || c.mattress_boven === '02') P.push(mattress('matras_boven', Wu, L, c.mattress_boven, Lf, Wuf, Hu, ycu, [0, 0, 160]));
  const xi = hl - 36.3 - 0.5, yBack = ycu - (hwu - 36.3) + 0.5;
  // ladder
  const rungZ: number[] = []; for (let z = RUNG; z < Zt - 8; z += RUNG) rungZ.push(z);
  if (ladder === 'voor_voeteneinde' || ladder === 'voor_hoofdeinde') {
    const sgn = ladder === 'voor_voeteneinde' ? 1 : -1, xc = sgn * (hl - 36.3 - 1 - LADDER_W / 2), yl: Bp = [[80, ycu + hwu]];
    for (const [nm, x0] of [['a', xc - LADDER_W / 2 + 3], ['b', xc + LADDER_W / 2 - 3]] as const) {
      P.push({ name: 'ladder_boom_' + nm, part: 'ladder_boom_x', spec: { x: [[0, x0]], y: yl, z: [[0, 0], [100, Zt]], _ex: [0, 70, 0] }, layer: 'Ladder' });
      P.push({ name: 'ladder_haak_' + nm, part: 'ladder_haak_x', spec: { x: [[0, x0]], y: yl, z: [[100, Zt]], _ex: [0, 70, 0] }, layer: 'Ladder' });
    }
    rungZ.forEach((zr, i) => P.push({ name: `ladder_sport_${String(i).padStart(2, '0')}`, part: 'ladder_sport_x',
      spec: { x: [[-20, xc - LADDER_W / 2 + 6], [20, xc + LADDER_W / 2 - 6]], y: yl, z: [[0, zr]], _ex: [0, 70, 0] }, layer: 'Ladder' }));
  } else if (ladder === 'voeteneinde') {
    const yc = mode === 'onder_breder' ? (ycu - hwu + 36.3 + ycu + hwu - 9.4) / 2 : ycu, xl: Bp = [[100, hl]];
    for (const [nm, y0] of [['a', yc - LADDER_W / 2 + 3], ['b', yc + LADDER_W / 2 - 3]] as const) {
      P.push({ name: 'ladder_boom_' + nm, part: 'ladder_boom_y', spec: { x: xl, y: [[0, y0]], z: [[0, 0], [100, Zt]], _ex: [70, 0, 0] }, layer: 'Ladder' });
      P.push({ name: 'ladder_haak_' + nm, part: 'ladder_haak_y', spec: { x: xl, y: [[0, y0]], z: [[100, Zt]], _ex: [70, 0, 0] }, layer: 'Ladder' });
    }
    rungZ.forEach((zr, i) => P.push({ name: `ladder_sport_${String(i).padStart(2, '0')}`, part: 'ladder_sport_y',
      spec: { x: xl, y: [[-20, yc - LADDER_W / 2 + 6], [20, yc + LADDER_W / 2 - 6]], z: [[0, zr]], _ex: [70, 0, 0] }, layer: 'Ladder' }));
  }
  P = P.concat(lamp('boven_', c.lamp_boven, hl, hwu, ycu, Ptop - 65.4, mode === 'onder_breder' ? ['neg'] : ['pos', 'neg'], 90));
  if (c.ambient) {
    const zl = Zt - 14.3;
    for (const [s, sg] of [['voor', 1], ['achter', -1]] as const) {
      const y0 = ycu + sg * (hwu - 3.6), y1 = y0 + sg * 1.2;
      P.push({ name: 'ambient_' + s, part: 'balk', spec: { x: [[0, -(hl - 36.3)], [1, hl - 36.3]], y: [[0, Math.min(y0, y1)], [1, Math.max(y0, y1)]],
        z: [[0, zl - 0.6], [1, zl]], _ex: [0, sg * 20, 40] }, layer: 'Verlichting' });
    }
  }
  const zp0 = mode === 'hoogslaper' ? 6 : 40, zp1 = Zt - 14.3 - 1, zpl = (): Bp => [[2, zp0 + 2], [98, zp1 - 2]];
  const ybFront = mode === 'onder_breder' ? ycu + hwu - 9.5 : ycu + hwu - 36.3 - 0.5;
  const beugels = (pname: string, kant: string, corners: string[], ex: [number, number, number]) => {
    for (const k of corners) {
      if (!tall.includes(k)) continue;
      for (const [pos, z0] of [['onder', zp0 + 2], ['boven', zp1 - 2 - 14.3]] as const)
        P.push({ name: `${pname}_beugel_${k}_${pos}`, part: `hoek_beugel_${kant}_${k}`, spec: { x: xb(hl), y: yb(hwu, ycu), z: [[24.1, z0]], _ex: [...ex] as [number, number, number] }, layer: 'Panelen' });
    }
  };
  if (c.panel_back) {
    P.push({ name: 'paneel_achter', part: 'plaat_xz', spec: { x: [[-48, -xi + 2], [48, xi - 2]], y: [[0, ycu - hwu]], z: zpl(), _ex: [0, -50, 0] }, layer: 'Panelen' });
    beugels('paneel_achter', 'zij', ['hr', 'vr'], [0, -50, 0]);
  }
  for (const [key, e, sx] of [['panel_head', 'h', -1], ['panel_foot', 'v', 1]] as const)
    if (c[key]) {
      const pn = 'paneel_' + (e === 'h' ? 'hoofd' : 'voet');
      P.push({ name: pn, part: 'plaat_yz', spec: { x: [[0, sx < 0 ? -hl : hl - 0.3]], y: [[-48, yBack + 2], [48, ybFront - 2]], z: zpl(), _ex: [sx * 50, 0, 0] }, layer: 'Panelen' });
      beugels(pn, 'kop', [e + 'l', e + 'r'], [sx * 50, 0, 0]);
    }
  if (mode === 'hoogslaper' && c.bureau)
    P.push({ name: 'bureau', part: 'bureau_blad', spec: { x: [[-48, -(hl - 1) + 2], [48, hl - 1 - 2]], y: [[1, ycu - hwu + 1], [59, ycu - hwu + DESK_D - 1]],
      z: [[0, DESK_Z - 3]], _ex: [0, 40, 0] }, layer: 'Bureau' });
  for (const q of [...P]) if (q.layer === 'Bovenbed' && q.part.startsWith('frame_ligger_'))
    P.push({ name: q.name + '_zet', part: 'zetting_' + q.part.slice('frame_ligger_'.length), spec: { ...q.spec }, layer: 'Bovenbed' });
  for (const q of [...P]) if (q.name.endsWith('_zet') && q.spec.z[q.spec.z.length - 1][1] === Ptop)
    P.push({ name: q.name.replace(/_zet$/, '_hem'), part: 'hem_' + q.part.slice('zetting_'.length), spec: { ...q.spec }, layer: 'Bovenbed' });
  return finish(P);
}
