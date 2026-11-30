// Bedframe °04 — regels voor de webconfigurator. 1-op-1 port van rhino/bf04_rules.py (bron van waarheid).
// Eenheden cm, Z omhoog, oorsprong midden bed, hoofdeinde -X, voeteneinde +X, "links" (liggend in bed) = +Y.
// Gebruik: laad models/bf04_parts.glb, bak per mesh de matrixWorld in de geometrie (gequantiseerd), en voor elk item uit
// layout(cfg): kloon geometrie van `part`, pas deform() toe op de posities, (mirrorY -> index-volgorde omdraaien),
// daarna toCreasedNormals(geom, 30°). Schaal de groep naar meters (0.01) en draai Z-omhoog naar Y-omhoog (rotation.x = -PI/2).

export type Bp = [number, number][];
export interface Spec { x?: Bp; y?: Bp; z?: Bp; mirrorY?: boolean }
export type Layer = 'Frame' | 'Hoofdbord' | 'Matras' | 'Lattenbodem' | 'Nachtkastje' | 'Verlichting' | 'Lades';
export interface Item { name: string; part: string; spec: Spec; layer: Layer }

export interface Bedframe04Config {
  width: 160 | 180; length: 200 | 210; slat_height: 20 | 25 | 30 | 35 | 40 | 45 | 50;
  color: 'Black' | 'WarmGray' | 'Burgundy';
  headboard: boolean; lattenbodem: boolean; mattress: '01' | '02' | 'none';
  lamp: 'none' | 'tubelight' | 'moonlight' | 'moonlight_small'; lamp_side: 'both' | 'left' | 'right';
  nightstand: 'none' | 'klein' | 'groot' | 'plank04' | 'ns02'; nightstand_left: boolean; nightstand_right: boolean;
  drawers: 'none' | 'front' | 'side'; drawer_side: 'front_left' | 'front_right' | 'back_left' | 'back_right';
}
export const DEFAULT_CONFIG: Bedframe04Config = {
  width: 160, length: 200, slat_height: 25, color: 'Black', headboard: false, lattenbodem: true, mattress: '01',
  lamp: 'none', lamp_side: 'both', nightstand: 'none', nightstand_left: true, nightstand_right: true,
  drawers: 'none', drawer_side: 'front_left',
};
export const FRAME_COLORS: Record<Bedframe04Config['color'], string> = { Black: '#2B2B2B', WarmGray: '#DBD9D3', Burgundy: '#701F29' };
// Materiaal per onderdeel staat in de GLB: B4_Frame (framekleur), B4_Wood (latten), B4_Mattress, B4_Lamp (emissive).

const REF: Record<string, [number, number, number]> = {
  frame: [200, 160, 25], headboard: [200, 160, 40], matras01: [200, 160, 25], matras02: [200, 160, 40], lat: [200, 160, 25],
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
export function deform(pos: Float32Array | number[], spec: Spec): void {
  for (let i = 0; i < pos.length; i += 3) {
    const y2 = pw(pos[i + 1], spec.y);
    pos[i] = pw(pos[i], spec.x); pos[i + 1] = spec.mirrorY ? -y2 : y2; pos[i + 2] = pw(pos[i + 2], spec.z);
  }
}
export const slatCount = (L: number) => Math.round((L - 8) / 12);

export function layout(cfgIn: Partial<Bedframe04Config>): Item[] {
  const c = { ...DEFAULT_CONFIG, ...cfgIn };
  const L = +c.length, W = +c.width, H = +c.slat_height, hl = L / 2, hw = W / 2;
  const P: Item[] = [];
  P.push({ name: 'frame', part: 'frame', layer: 'Frame', spec: { x: [[-63.7, -(hl - 36.3)], [63.7, hl - 36.3]], y: [[-43.7, -(hw - 36.3)], [43.7, hw - 36.3]], z: [[5, 5], [12.2, H - 12.8]] } });
  if (c.headboard) P.push({ name: 'headboard', part: 'headboard', layer: 'Hoofdbord', spec: { x: [[-100, -hl]], y: [[-43.7, -(hw - 36.3)], [43.7, hw - 36.3]], z: [[40, H]] } });
  if (c.mattress === '01' || c.mattress === '02') {
    const Hr = REF['matras' + c.mattress][2];
    P.push({ name: 'matras', part: 'matras' + c.mattress, layer: 'Matras', spec: { x: [[-80, -(hl - 20)], [80, hl - 20]], y: [[-60, -(hw - 20)], [60, hw - 20]], z: [[Hr, H]] } });
  }
  if (c.lattenbodem) {
    const n = slatCount(L), step = (L - 8 - 7) / (n - 1);
    for (let i = 0; i < n; i++) {
      const x0 = -(hl - 4) + i * step, id = String(i).padStart(2, '0');
      P.push({ name: `lat_${id}_r`, part: 'lat_neg', layer: 'Lattenbodem', spec: { x: [[-96, x0]], y: [[-77.88, -(hw - 2.12)], [-0.62, -0.62]], z: [[25, H]] } });
      P.push({ name: `lat_${id}_l`, part: 'lat_pos', layer: 'Lattenbodem', spec: { x: [[-96, x0]], y: [[0.62, 0.62], [77.88, hw - 2.12]], z: [[25, H]] } });
    }
  }
  const sides: Record<string, string[]> = { both: ['pos', 'neg'], left: ['pos'], right: ['neg'] };
  if (c.nightstand in NS_PART) {
    const nm = NS_PART[c.nightstand]; const [Lr, Wr, Hr] = REF[nm];
    for (const [s, on] of [['pos', c.nightstand_left], ['neg', c.nightstand_right]] as [string, boolean][]) {
      if (!on) continue;
      const sg = s === 'pos' ? 1 : -1;
      const spec: Spec = { x: [[-Lr / 2, -hl]], y: [[sg * Wr / 2, sg * hw]] };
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
      const spec: Spec = { y: [[sg * Wr / 2, sg * hw]], z: [[Hr, H]], mirrorY: src !== s };
      if (base.endsWith('_hb')) spec.x = [[-Lr / 2, -hl]];
      const side = s === 'pos' ? 'links' : 'rechts';
      P.push({ name: 'lamp_' + side, part: base + '_' + src, layer: 'Verlichting', spec });
      if (base.startsWith('tube')) P.push({ name: 'lampkap_' + side, part: base + '_caps_' + src, layer: 'Frame', spec });
    }
  }
  if (c.drawers === 'front') {
    const [, Wr, Hr] = REF.lade_front;
    P.push({ name: 'lade_voeteneinde', part: 'lade_front', layer: 'Lades', spec: { x: [[25, 25], [97.1, hl - 7.9]], y: [[-40, -40 - (W - Wr) / 4], [40, 40 + (W - Wr) / 4]], z: [[5, 5], [Hr - 5, H - 5]] } });
  } else if (c.drawers === 'side') {
    const [fb, lr] = c.drawer_side.split('_');
    let spec: Spec, part: string;
    if (lr === 'right') { const [, Wr, Hr] = REF.lade_side_right; part = 'lade_side_right'; spec = { x: [[5, 5], [60, hl - 40]], y: [[10, 10], [Wr / 2 - 10, hw - 10]], z: [[5, 5], [Hr - 5, H - 5]] }; }
    else { const [, Wr, Hr] = REF.lade_side_left; part = 'lade_side_left'; spec = { x: [[-60, -(hl - 40)], [-5, -5]], y: [[10, 10], [Wr / 2 - 10, hw - 10]], z: [[5, 5], [Hr - 5, H - 5]] }; }
    spec.mirrorY = fb === 'back';
    P.push({ name: 'lade_' + c.drawer_side, part, layer: 'Lades', spec });
  }
  return P;
}
