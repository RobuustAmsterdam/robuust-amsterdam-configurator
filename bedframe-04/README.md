# Bedframe °04

Overgezet uit Grasshopper (`0409-bedframe-04.gh`). Bron van waarheid: `rhino/bf04_rules.py` (Rhino Live Script `rhino/setup_bedframe04.py`).
Getoetst tegen 11 Grasshopper-varianten: afwijking < 1 cm (`vergelijk_gh_vs_rhino.png`).

| Map | Inhoud |
|---|---|
| `models/bf04_parts.glb` | 44 referentie-onderdelen in GH-coördinaten (cm, Z omhoog, oorsprong midden bed, hoofdeinde −X); `deform()` draait 180° zodat het hoofdeinde op **+X** ligt, zoals het modulaire bed. Meshopt + quantisatie → **bak `matrixWorld` in de geometrie** na het laden. Materialen `B4_Frame`, `B4_Wood`, `B4_Mattress`, `B4_Lamp`. |
| `web/bedframe04.ts` | `layout(cfg)` → lijst `{name, part, spec, layer}`; `spec.explode` = verplaatsing (cm) bij 100 % uit elkaar; `deform(positions, spec)` rekt een onderdeel stuksgewijs-lineair naar maat/hoogte. 1-op-1 gelijk aan de Python-regels (getest). |
| `rhino/` | Live Script, regels, onderdelenbibliotheek (`bf04_library.3dm`) en de scripts waarmee alles uit Grasshopper is gehaald en getoetst. |

## Maten
| | |
|---|---|
| Frame breedte / lengte | matrasmaat + 2 cm |
| Lattenbodem | standaard 24 cm, of +5 cm ("hoog") op interne steunbalken 3×3 cm |
| Bovenkant frame | altijd 38 cm |
| Matras | geschaald tot 1,5 cm speling rondom binnen de zijplaten |
| Hoofdbord | 90 cm vanaf de grond |

## Opties
Maat 160/180 × 200/210 · lattenbodemhoogte 20–50 cm · kleur Black `#2B2B2B` / WarmGray `#DBD9D3` / Burgundy `#701F29` · hoofdbord · lattenbodem · matras 01/02 · lamp (Tubelight, Moonlight, Moonlight klein; links/rechts/beide) · nachtkastje (Klein, Groot, Plankje °04, °02 hangend; links/rechts) · lades (voeteneinde of zijkant voor/achter × hoofd/voet).

## Opbouw in three.js
1. Laad de GLB (MeshoptDecoder), per mesh: `geometry.applyMatrix4(mesh.matrixWorld)` → referentiegeometrie per naam.
2. Voor elk item uit `layout(cfg)`: kloon geometrie van `part`, `deform(position.array, spec)`; bij `spec.mirrorY` de driehoekvolgorde omdraaien.
3. `toCreasedNormals(geom, 30°)`, materiaal van het onderdeel; `B4_Frame` krijgt de framekleur.
4. Groep: `scale 0.01` (cm → m) en `rotation.x = -Math.PI/2` (Z-omhoog → Y-omhoog).

## Wijzigingen t.o.v. Grasshopper
- Frame in losse onderdelen (hoekpoten, hoekplaten, zij- en kopliggers, middenligger, middenpoot) voor uit-elkaar-weergave.
- Hoofdbordpaneel als één doorlopend vlak (GH had drie stukken met naden).
- Tubelight volgens de GH-brep *Lamp 01*: opaal buis Ø40 × 300 mm, metalen eindflenzen Ø48, twee montagenokken Ø22 (`tube_*` = licht, `tube_*_caps_*` = metaal).
- Ladebakken hebben een bodem.
- Matras 01 = de Robuust-matras van het stapelbed (`mattress/models/mattress_<B>x<L>_01.glb`, 26 cm). Matras 02 = golf-matras (GH "Matras 01", 21 cm) in dezelfde opbouw (top/stitch/piping/side): `bedframe-04/models/mattress/mattress_<B>x<L>_golf.glb`, generator `golf/gen_golf.py`. `spec.glb.file` geeft de bestandsnaam. Item `part: 'mattress_glb'` met `spec.glb`, `spec.scale` (0.1, mm → cm) en `spec.translate` (cm), geen deform. In Rhino: `mattress_meshes/*.json`.
- `spec.stage` (1–10) en `spec.entry` (`build`/`drop`/`slide`/`magnet`) voor opbouw-animatie en het toevoegen van onderdelen.
