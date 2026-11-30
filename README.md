# Robuust Amsterdam – configurator assets

## mattress/
Signature-matras, rechtstreeks uit Rhino (`mattress/rhino/setup_modular_bed.py` → MATTRESS_SOURCE + MATTRESS_SIDE_SOURCE).

| Map | Inhoud |
|---|---|
| `models/` | 12 GLB's: `mattress_<B>x<L>_<model>.glb` (80/90/120/140 × 200/210, model 01 = 26 cm, 02 = 22 cm). mm, Z-omhoog, lokaal x = lengte (0 = voeteneinde), y = breedte (0 = voorzijde), hoek op de oorsprong. Meshopt-gecomprimeerd + gequantiseerd (EXT_meshopt_compression, KHR_mesh_quantization). Materialen: `MB_Mattress` (wit), `MB_Mattress_Side` (grijs). UV = box-projectie in mm. |
| `textures/` | Tegelbare stoftexturen (1024 px): `mb_top_knit` (tegel 24 mm), `mb_side_3dknit` (45 mm), `mb_piping_twist` (8 mm); `_color.webp` (sRGB) en `_normal.webp` (OpenGL). Generator: `gen_mattress_textures.py`. |
| `rhino/` | Rhino 8-scripts (bron van de geometrie, PBR-materialen, export). |

Opnieuw genereren: in Rhino `export_mattress_meshes.py` draaien → JSON → GLB (gltf-transform: weld, simplify 0,45, quantize, meshopt).

## bedframe-04/
Bedframe °04 (uit Grasshopper): onderdelen-GLB + regels (`web/bedframe04.ts`) + Rhino Live Script. Zie `bedframe-04/README.md`.
