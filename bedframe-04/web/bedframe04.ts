// Bedframe °04 — regels voor de webconfigurator. 1-op-1 port van rhino/bf04_rules.py (bron van waarheid).
// Eenheden cm, Z omhoog, oorsprong midden bed. De regels rekenen in GH-coordinaten (hoofdeinde -X); deform() draait 180 graden
// om Z zodat het hoofdeinde net als bij het modulaire bed op +X ligt. spec.explode = verplaatsing (cm, al gedraaid) bij 100%.
// Gebruik: laad models/bf04_parts.glb, bak per mesh de matrixWorld in de geometrie (gequantiseerd), en voor elk item uit
// layout(cfg): kloon geometrie van `part`, pas deform() toe op de posities, (mirrorY -> index-volgorde omdraaien),
// daarna toCreasedNormals(geom, 30°). Schaal de groep naar meters (0.01) en draai Z-omhoog naar Y-omhoog (rotation.x = -PI/2).

export type Bp = [number, number][];
export interface Spec { x?: Bp; y?: Bp; z?: Bp; mirrorY?: boolean; glb?: { width: number; length: number; model: '01' | '02'; file: string };
  /** Opbouwvolgorde (1 = eerst) en binnenkomst: build = vanaf de vloer, drop = van boven, slide = van buiten beeld, magnet = aanvliegen + vastklikken. */
  stage?: number; entry?: 'build' | 'drop' | 'slide' | 'magnet'; scale?: number; translate?: [number, number, number]; explode?: [number, number, number]; _ex?: [number, number, number] }
export const ROTATE_180 = true;
/** Frame = matrasmaat + 2 cm (breedte en lengte). */
export const FRAME_EXTRA = 2;
/** Bovenkant hoofdbord vanaf de grond (cm). */
export const HEADBOARD_TOP = 90;
export type Layer = 'Frame' | 'Hoofdbord' | 'Matras' | 'Lattenbodem' | 'Nachtkastje' | 'Verlichting' | 'Lades';
export interface Item { name: string; part: string; spec: Spec; layer: Layer }

export interface Bedframe04Config {
  /** Matrasmaat (cm); het frame is 2 cm groter. */
  width: 160 | 180; length: 200 | 210;
  /** Basis lattenbodem (onderkant latten) in cm; standaard 24 -> bovenkant frame 38 cm (= basis + 14). */
  slat_height: number;
  color: 'Black' | 'WarmGray' | 'Burgundy';
  headboard: boolean; lattenbodem: boolean; mattress: '01' | '02' | 'none'; // 01 = stapelbed-matras 26 cm; 02 = golf-matras 21 cm (glb.file = mattress_<B>x<L>_golf)
  lamp: 'none' | 'tubelight' | 'moonlight' | 'moonlight_small'; lamp_side: 'both' | 'left' | 'right';
  nightstand: 'none' | 'klein' | 'groot' | 'plank04' | 'ns02'; nightstand_left: boolean; nightstand_right: boolean;
  drawers: 'none' | 'front' | 'side'; drawer_side: 'front_left' | 'front_right' | 'back_left' | 'back_right';
  /** 0..100 % uit elkaar (zoals het stapelbed): verschuif elk onderdeel met spec.explode * explode/100 (cm). */
  explode: number;
}
export const DEFAULT_CONFIG: Bedframe04Config = {
  width: 160, length: 200, slat_height: 24, color: 'Black', headboard: false, lattenbodem: true, mattress: '01',
  lamp: 'none', lamp_side: 'both', nightstand: 'none', nightstand_left: true, nightstand_right: true,
  drawers: 'none', drawer_side: 'front_left', explode: 0,
};
export const FRAME_COLORS: Record<Bedframe04Config['color'], string> = { Black: '#2B2B2B', WarmGray: '#DBD9D3', Burgundy: '#701F29' };
// Materiaal per onderdeel staat in de GLB: B4_Frame (framekleur), B4_Wood (latten), B4_Mattress, B4_Lamp (emissive).

const REF: Record<string, [number, number, number]> = {
  frame: [200, 160, 25], headboard: [200, 160, 40], lat: [200, 160, 25],
  ns_klein: [210, 180, 50], ns_groot: [210, 160, 30], ns_plank: [210, 180, 30], ns_02: [200, 160, 40],
  tube_hb: [210, 180, 50], tube_free: [210, 180, 30], moon_hb: [210, 160, 20], moon_free: [210, 180, 45],
  moons_hb: [200, 160, 40], moons_free: [200, 180, 35], lade_front: [210, 180, 50], lade_side_right: [200, 180, 35], lade_side_left: [200, 160, 40],
};
const NS_PART: Record<string, string> = { klein: 'ns_klein', groot: 'ns_groot', plank04: 'ns_plank', ns02: 'ns_02' };
const LAMP_PART: Record<string, string> = { tubelight: 'tube', moonlight: 'moon', moonlight_small: 'moons' };

export function pw(t: number, bps?: Bp): number {
  if (!bps || !bps.length) return t;
  if (t <= bps[0][0]) return t + bps[0][1] - bps[0][0];
  for (let i = 0; i < bps.length - 1; i++) {
    const [r0, g0] = bps[i], [r1, g1] = bps[i + 1];
    if (t <= r1) return g0 + (t - r0) * (g1 - g0) / (r1 - r0);
  }
  const l = bps[bps.length - 1]; return t + l[1] - l[0];
}
/** Vervormt een Float32Array met xyz-posities (cm) in place. */
export function deform(pos: Float32Array | number[], spec: Spec, rotate = ROTATE_180): void {
  const k = rotate ? -1 : 1;
  for (let i = 0; i < pos.length; i += 3) {
    const y2 = pw(pos[i + 1], spec.y);
    pos[i] = k * pw(pos[i], spec.x); pos[i + 1] = k * (spec.mirrorY ? -y2 : y2); pos[i + 2] = pw(pos[i + 2], spec.z);
  }
}
/** Onderdelen van het frame met hun uit-elkaar-richting (cm, GH-coordinaten: h=hoofd, v=voet, l=+Y, r=-Y). */
export const FRAME_PARTS: Record<string, [number, number, number]> = {
  frame_hoek_hl: [-25, 25, 0], frame_hoek_hr: [-25, -25, 0], frame_hoek_vl: [25, 25, 0], frame_hoek_vr: [25, -25, 0],
  frame_hoekplaat_hl: [-12, 12, 32], frame_hoekplaat_hr: [-12, -12, 32], frame_hoekplaat_vl: [12, 12, 32], frame_hoekplaat_vr: [12, -12, 32],
  frame_ligger_zij_l: [0, 32, 10], frame_ligger_zij_r: [0, -32, 10], frame_ligger_kop_h: [-32, 0, 10], frame_ligger_kop_v: [32, 0, 10],
  frame_middenligger: [0, 0, 18], frame_middenpoot: [0, 0, 0],
};
export function stageOf(name: string, layer: Layer): [number, NonNullable<Spec['entry']>] {
  if (name.startsWith('frame_hoek_')) return [1, 'build'];
  if (name.startsWith('frame_ligger_')) return [2, 'build'];
  if (name === 'frame_middenligger' || name === 'frame_middenpoot') return [3, 'build'];
  if (name.startsWith('frame_hoekplaat_')) return [4, 'build'];
  if (layer === 'Lattenbodem') return [5, 'build'];
  if (layer === 'Hoofdbord') return [6, 'drop'];
  if (layer === 'Lades') return [7, 'slide'];
  if (layer === 'Nachtkastje') return [8, 'slide'];
  if (layer === 'Verlichting' || name.startsWith('lampkap_')) return [9, 'magnet'];
  if (layer === 'Matras') return [10, 'drop'];
  return [5, 'build'];
}
function finish(P: Item[]): Item[] {
  const k = ROTATE_180 ? -1 : 1;
  for (const it of P) {
    const [ex, ey, ez] = it.spec._ex ?? [0, 0, 0]; delete it.spec._ex; it.spec.explode = [k * ex, k * ey, ez];
    [it.spec.stage, it.spec.entry] = stageOf(it.name, it.layer);
  }
  return P;
}
export const slatCount = (L: number) => Math.round((L - 8) / 12);

export function layout(cfgIn: Partial<Bedframe04Config>): Item[] {
  const c = { ...DEFAULT_CONFIG, ...cfgIn };
  const L = +c.length, W = +c.width, Lf = L + FRAME_EXTRA, Wf = W + FRAME_EXTRA;
  const H = +c.slat_height + 0.6; // interne GH-referentiehoogte (latten liggen op H - 0,6)
  const hl = Lf / 2, hw = Wf / 2;
  const P: Item[] = [];
  for (const fp of Object.keys(FRAME_PARTS).sort())
    P.push({ name: fp, part: fp, layer: 'Frame', spec: { x: [[-63.7, -(hl - 36.3)], [63.7, hl - 36.3]], y: [[-43.7, -(hw - 36.3)], [43.7, hw - 36.3]], z: [[5, 5], [12.2, H - 12.8]], _ex: FRAME_PARTS[fp] } });
  if (c.headboard) P.push({ name: 'headboard', part: 'headboard', layer: 'Hoofdbord', spec: { x: [[-100, -hl]], y: [[-43.7, -(hw - 36.3)], [43.7, hw - 36.3]], z: [[50, H + 10], [100, HEADBOARD_TOP - 5.4]], _ex: [-45, 0, 25] } });
  if (c.mattress === '01' || c.mattress === '02') {
    // Robuust-matras (mm, x = lengte vanaf voeteneinde, hoek op oorsprong): 01 = stapelbed-GLB, 02 = golf-GLB (spec.glb.file).
    // Geen deform: schaal 0.1 (mm -> cm) en verschuif met spec.translate (cm); ligt op de latten (H + 1,4).
    P.push({ name: 'matras', part: 'mattress_glb', layer: 'Matras', spec: { glb: { width: W, length: L, model: c.mattress, file: `mattress_${W}x${L}_${c.mattress === '01' ? '01' : 'golf'}` }, scale: 0.1, translate: [-L / 2, -W / 2, H + 1.4], _ex: [0, 0, 95] } });
  }
  if (c.lattenbodem) {
    const n = slatCount(Lf), step = (Lf - 8 - 7) / (n - 1);
    for (let i = 0; i < n; i++) {
      const x0 = -(hl - 4) + i * step, id = String(i).padStart(2, '0');
      P.push({ name: `lat_${id}_r`, part: 'lat_neg', layer: 'Lattenbodem', spec: { x: [[-96, x0]], y: [[-77.88, -(hw - 2.12)], [-0.62, -0.62]], z: [[25, H]], _ex: [0, -6, 55] } });
      P.push({ name: `lat_${id}_l`, part: 'lat_pos', layer: 'Lattenbodem', spec: { x: [[-96, x0]], y: [[0.62, 0.62], [77.88, hw - 2.12]], z: [[25, H]], _ex: [0, 6, 55] } });
    }
  }
  const sides: Record<string, string[]> = { both: ['pos', 'neg'], left: ['pos'], right: ['neg'] };
  if (c.nightstand in NS_PART) {
    const nm = NS_PART[c.nightstand]; const [Lr, Wr, Hr] = REF[nm];
    for (const [s, on] of [['pos', c.nightstand_left], ['neg', c.nightstand_right]] as [string, boolean][]) {
      if (!on) continue;
      const sg = s === 'pos' ? 1 : -1;
      const spec: Spec = { x: [[-Lr / 2, -hl]], y: [[sg * Wr / 2, sg * hw]], _ex: [-10, sg * 40, 0] };
      if (nm === 'ns_plank' || nm === 'ns_02') spec.z = [[Hr, H]];
      P.push({ name: 'nachtkastje_' + (s === 'pos' ? 'links' : 'rechts'), part: nm + '_' + s, layer: 'Nachtkastje', spec });
    }
  }
  if (c.lamp in LAMP_PART) {
    const base = LAMP_PART[c.lamp] + (c.headboard ? '_hb' : '_free');
    const [Lr, Wr, Hr] = REF[base];
    const have = ({ moon_hb: ['pos'], moons_free: ['neg'] } as Record<string, string[]>)[base] ?? ['pos', 'neg'];
    for (const s of sides[c.lamp_side]) {
      const src = have.includes(s) ? s : have[0]; const sg = src === 'pos' ? 1 : -1;
      const ss = s === 'pos' ? 1 : -1;
      const spec: Spec = { y: [[sg * Wr / 2, sg * hw]], z: [[Hr, H]], mirrorY: src !== s, _ex: c.headboard ? [-20, ss * 12, 30] : [0, ss * 28, 12] };
      if (base.endsWith('_hb')) spec.x = [[-Lr / 2, -hl]];
      const side = s === 'pos' ? 'links' : 'rechts';
      P.push({ name: 'lamp_' + side, part: base + '_' + src, layer: 'Verlichting', spec });
      if (base.startsWith('tube')) P.push({ name: 'lampkap_' + side, part: base + '_caps_' + src, layer: 'Frame', spec: { ...spec } });
    }
  }
  if (c.drawers === 'front') {
    const [, Wr, Hr] = REF.lade_front;
    P.push({ name: 'lade_voeteneinde', part: 'lade_front', layer: 'Lades', spec: { x: [[25, 25], [97.1, hl - 7.9]], y: [[-40, -40 - (Wf - Wr) / 4], [40, 40 + (Wf - Wr) / 4]], z: [[5, 5], [Hr - 5, H - 5]], _ex: [50, 0, 0] } });
  } else if (c.drawers === 'side') {
    const [fb, lr] = c.drawer_side.split('_');
    let spec: Spec, part: string;
    if (lr === 'right') { const [, Wr, Hr] = REF.lade_side_right; part = 'lade_side_right'; spec = { x: [[5, 5], [60, hl - 40]], y: [[10, 10], [Wr / 2 - 10, hw - 10]], z: [[5, 5], [Hr - 5, H - 5]] }; }
    else { const [, Wr, Hr] = REF.lade_side_left; part = 'lade_side_left'; spec = { x: [[-60, -(hl - 40)], [-5, -5]], y: [[10, 10], [Wr / 2 - 10, hw - 10]], z: [[5, 5], [Hr - 5, H - 5]] }; }
    spec.mirrorY = fb === 'back';
    spec._ex = [0, fb === 'back' ? -50 : 50, 0];
    P.push({ name: 'lade_' + c.drawer_side, part, layer: 'Lades', spec });
  }
  return finish(P);
}
