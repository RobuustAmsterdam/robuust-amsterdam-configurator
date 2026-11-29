#! python3
# -*- coding: utf-8 -*-
"""
Robuust – render-materialen (Rhino 8 PBR) voor de MB_*-lagen, met tegelbare texturen uit ./textures.

Gebruikt door build_modular_bed.py en mattress_studio.py. Dezelfde materiaalnamen gebruikt KeyShot
(LiveLinking / Material Template) en de web-configurator (Three.js), zodat alles op één plek klopt.
Texturen: <naam>_color.png (kleur), _bump.png (hoogte), _normal.png (normal map, OpenGL / Y+).
"""
import os
import Rhino
import System
import scriptcontext as sc

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, "textures")

# naam: kleur, ruwheid, sheen, textuur, tegelmaat (mm) — tegelmaat = box-mapping in Rhino én schaal in KeyShot
SPEC = {
    "MB_Mattress":        {"color": "#F2F0EA", "rough": 0.92, "sheen": 0.65, "tex": "mb_top_knit",     "tile": 40.0},
    "MB_Mattress_Piping": {"color": "#F5F3EE", "rough": 0.70, "sheen": 0.40, "tex": "mb_piping_twist", "tile": 8.0},
    "MB_Mattress_Side":   {"color": "#4F5A6E", "rough": 0.95, "sheen": 0.55, "tex": "mb_side_3dknit",  "tile": 60.0},
    "MB_Mattress_Strap":  {"color": "#5A5F67", "rough": 0.80, "sheen": 0.45, "tex": "mb_strap_twill",  "tile": 12.0},
    "MB_Mattress_Logo":   {"color": "#9AA0A8", "rough": 0.90, "sheen": 0.55, "tex": None, "bump": "mb_side_3dknit", "tile": 60.0},
    "MB_Mattress_Label":  {"color": "#C9A08C", "rough": 0.75, "sheen": 0.30, "tex": "mb_label_weave",  "tile": 6.0},
}


def _col(h):
    h = h.lstrip("#")
    return System.Drawing.Color.FromArgb(int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def _tex(path):
    t = Rhino.DocObjects.Texture()
    t.FileName = path
    t.Enabled = True
    return t


def ensure_material(name):
    """Maak of werk het PBR-materiaal 'name' bij; geeft de materiaal-index terug (-1 als er geen spec is)."""
    spec = SPEC.get(name)
    if spec is None:
        return -1
    doc = sc.doc
    idx = -1
    for m in doc.Materials:
        if not m.IsDeleted and m.Name == name:
            idx = m.Index
            break
    mat = Rhino.DocObjects.Material() if idx < 0 else doc.Materials[idx]
    mat.Name = name
    mat.DiffuseColor = _col(spec["color"])
    try:
        mat.ToPhysicallyBased()
        pb = mat.PhysicallyBased
        pb.BaseColor = Rhino.Display.Color4f(_col(spec["color"]))
        pb.Metallic = 0.0
        pb.Roughness = spec["rough"]
        pb.Sheen = spec["sheen"]
        pb.SheenTint = 0.3
        pb.Specular = 0.35
    except Exception as e:
        print("PBR niet beschikbaar voor %s: %s" % (name, e))
    tex_name = spec.get("tex")
    if tex_name:
        p = os.path.join(TEX, tex_name + "_color.png")
        if os.path.exists(p):
            try:
                mat.SetTexture(_tex(p), Rhino.DocObjects.TextureType.PBR_BaseColor)
            except Exception:
                mat.SetBitmapTexture(p)
    bump_name = spec.get("bump") or tex_name
    if bump_name:
        p = os.path.join(TEX, bump_name + "_bump.png")
        if os.path.exists(p):
            try:
                mat.SetTexture(_tex(p), Rhino.DocObjects.TextureType.Bump)
            except Exception:
                pass
    if idx < 0:
        return doc.Materials.Add(mat)
    doc.Materials.Modify(mat, idx, True)
    return idx


def assign_layer_material(layer_index, name):
    mi = ensure_material(name)
    if mi < 0:
        return
    lay = sc.doc.Layers[layer_index]
    lay.RenderMaterialIndex = mi
    lay.Color = _col(SPEC[name]["color"])
    if hasattr(lay, "CommitChanges"):
        lay.CommitChanges()


def box_map(obj, name):
    """Box-mapping op kanaal 1 met de tegelmaat van het materiaal (geen uitgerekte textuur op lofts/pipes)."""
    spec = SPEC.get(name)
    if spec is None:
        return
    s = spec["tile"]
    tm = Rhino.Render.TextureMapping.CreateBoxMapping(
        Rhino.Geometry.Plane.WorldXY, Rhino.Geometry.Interval(0, s), Rhino.Geometry.Interval(0, s),
        Rhino.Geometry.Interval(0, s), True)
    try:
        obj.SetTextureMapping(1, tm)
    except Exception:
        pass
