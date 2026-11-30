# Bedframe °04

Overgezet uit Grasshopper (`0409-bedframe-04.gh`). Bron van waarheid: `rhino/bf04_rules.py` (Rhino Live Script `rhino/setup_bedframe04.py`).
Getoetst tegen 11 Grasshopper-varianten: afwijking < 1 cm (`vergelijk_gh_vs_rhino.png`).

| Map | Inhoud |
|---|---|
| `models/bf04_parts.glb` | 31 referentie-onderdelen (cm, Z omhoog, oorsprong midden bed, hoofdeinde −X, links liggend = +Y). Meshopt + quantisatie → **bak `matrixWorld` in de geometrie** na het laden. Materialen `B4_Frame`, `B4_Wood`, `B4_Mattress`, `B4_Lamp`. |
| `web/bedframe04.ts` | `layout(cfg)` → lijst `{name, part, spec, layer}`; `deform(positions, spec)` rekt een onderdeel stuksgewijs-lineair naar maat/hoogte. 1-op-1 gelijk aan de Python-regels (getest). |
| `rhino/` | Live Script, regels, onderdelenbibliotheek (`bf04_library.3dm`) en de scripts waarmee alles uit Grasshopper is gehaald en getoetst. |

## Opties
Maat 160/180 × 200/210 · lattenbodemhoogte 20–50 cm · kleur Black `#2B2B2B` / WarmGray `#DBD9D3` / Burgundy `#701F29` · hoofdbord · lattenbodem · matras 01/02 · lamp (Tubelight, Moonlight, Moonlight klein; links/rechts/beide) · nachtkastje (Klein, Groot, Plankje °04, °02 hangend; links/rechts) · lades (voeteneinde of zijkant voor/achter × hoofd/voet).

## Opbouw in three.js
1. Laad de GLB (MeshoptDecoder), per mesh: `geometry.applyMatrix4(mesh.matrixWorld)` → referentiegeometrie per naam.
2. Voor elk item uit `layout(cfg)`: kloon geometrie van `part`, `deform(position.array, spec)`; bij `spec.mirrorY` de driehoekvolgorde omdraaien.
3. `toCreasedNormals(geom, 30°)`, materiaal van het onderdeel; `B4_Frame` krijgt de framekleur.
4. Groep: `scale 0.01` (cm → m) en `rotation.x = -Math.PI/2` (Z-omhoog → Y-omhoog).
