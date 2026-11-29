#! python3
# -*- coding: utf-8 -*-
"""
Robuust – Modulair bed: zelfstandig bouwen in Rhino 8, ZONDER Raven.

Leest de bouw-logica (alle *_SOURCE-blokken) uit setup_modular_bed.py in dezelfde map,
voert ze één voor één uit en zet het resultaat als echte geometrie in het model op vaste lagen:

  RB_MODEL::MB_Frame / MB_Nodes / MB_Wood / MB_Mattress / MB_Mattress_Side / MB_Glow / MB_Curtain

Configuratie (eerste die bestaat wordt gebruikt):
  1. bed_config.json in deze map (handig: aanpassen zonder Raven)
  2. de laatst gekozen instellingen uit het Raven-paneel (opgeslagen in het .3dm-bestand)
  3. DEFAULT_CONFIG uit setup_modular_bed.py

Gebruik: Rhino-commandoregel ->  _-ScriptEditor _Run "<pad>/build_modular_bed.py"
Elke run vervangt de vorige RB_MODEL-geometrie.
"""
import ast
import json
import os
import re
import time
import traceback

import Rhino
import System
import scriptcontext as sc
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib
import robuust_materials as RM
importlib.reload(RM)

HERE = os.path.dirname(os.path.abspath(__file__))
SETUP = os.path.join(HERE, "setup_modular_bed.py")
CONFIG_JSON = os.path.join(HERE, "bed_config.json")
PARENT = "RB_MODEL"
SECTION = "Raven.LiveScripts"

# volgorde + welke output op welke laag
NODES = [
    ("LAYOUT_SOURCE", ["layout", "bom"], None),
    ("JOINTS_SOURCE", ["node_geometry", "showcase_geometry"], {"node_geometry": "MB_Nodes", "showcase_geometry": "MB_Nodes"}),
    ("TUBES_SOURCE", ["tube_geometry"], {"tube_geometry": "MB_Frame"}),
    ("SLATS_SOURCE", ["slat_geometry"], {"slat_geometry": "MB_Wood"}),
    ("ADDONS_SOURCE", ["panel_geometry", "addon_geometry", "light_geometry"],
     {"panel_geometry": "MB_Wood", "addon_geometry": "MB_Wood", "light_geometry": "MB_Frame"}),
    ("DRAWERS_SOURCE", ["drawer_geometry"], {"drawer_geometry": "DRAWER"}),
    ("LIGHTING_SOURCE", ["glow_geometry"], {"glow_geometry": "MB_Glow"}),
    ("CURTAINS_SOURCE", ["curtain_geometry"], {"curtain_geometry": "MB_Curtain"}),
    ("MATTRESS_SOURCE", ["mattress_geometry", "mattress_piping_geometry"],
     {"mattress_geometry": "MB_Mattress", "mattress_piping_geometry": "MB_Mattress_Piping"}),
    ("MATTRESS_SIDE_SOURCE", ["mattress_side_geometry", "mattress_strap_geometry", "mattress_logo_geometry",
                              "mattress_label_geometry", "mattress_side_piping_geometry"],
     {"mattress_side_geometry": "MB_Mattress_Side", "mattress_strap_geometry": "MB_Mattress_Strap",
      "mattress_logo_geometry": "MB_Mattress_Logo", "mattress_label_geometry": "MB_Mattress_Label",
      "mattress_side_piping_geometry": "MB_Mattress_Piping"}),
]

WOOD = {"birch": "#DABC8E", "oak": "#BA9262", "walnut": "#704E34", "white": "#EEECE8"}
NODE_FINISH = {"metal": "#A5ADB6", "brass": "#C5A25D"}


def read_setup():
    with open(SETUP, "r", encoding="utf-8") as fh:
        text = fh.read()
    sources = {}
    for name, _, _ in NODES:
        m = re.search(name + r" = r'''(.*?)'''", text, re.S)
        if m:
            sources[name] = m.group(1)
    default_cfg = {}
    for node in ast.parse(text).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "DEFAULT_CONFIG" for t in node.targets):
            default_cfg = ast.literal_eval(node.value)
    return sources, default_cfg


def load_config(default_cfg):
    cfg = dict(default_cfg)
    src = "DEFAULT_CONFIG"
    stored = sc.doc.Strings.GetValue(SECTION, "parameter:bed_config")
    if stored:
        try:
            cfg.update(json.loads(stored))
            src = "Raven-paneel (opgeslagen in het model)"
        except Exception:
            pass
    if os.path.exists(CONFIG_JSON):
        with open(CONFIG_JSON, "r", encoding="utf-8") as fh:
            cfg.update(json.load(fh))
        src = "bed_config.json"
    return cfg, src


def hex_rgb(h):
    h = (h or "#808080").lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def ensure_layers(cfg):
    frame = cfg.get("frame_color", "#343536")
    colors = {
        "MB_Frame": frame,
        "MB_Nodes": NODE_FINISH.get(cfg.get("node_finish", "match"), frame),
        "MB_Wood": WOOD.get(cfg.get("wood_material", "birch"), "#DABC8E"),
        "MB_Mattress": "#F2F0EA", "MB_Mattress_Side": "#5E646E", "MB_Mattress_Piping": "#F5F3EE",
        "MB_Mattress_Strap": "#5A5F67", "MB_Mattress_Logo": "#9AA0A8", "MB_Mattress_Label": "#C9A08C",
        "MB_Glow": "#FFF2D6", "MB_Curtain": cfg.get("curtain_color", "#E6DFD3"),
    }
    layers = sc.doc.Layers
    parent_idx = layers.FindByFullPath(PARENT, -1)
    if parent_idx < 0:
        lay = Rhino.DocObjects.Layer()
        lay.Name = PARENT
        parent_idx = layers.Add(lay)
    parent_id = layers[parent_idx].Id
    idx = {}
    for key, col in colors.items():
        full = PARENT + "::" + key
        i = layers.FindByFullPath(full, -1)
        if i < 0:
            lay = Rhino.DocObjects.Layer()
            lay.Name = key
            lay.ParentLayerId = parent_id
            i = layers.Add(lay)
        lay = layers[i]
        r, g, b = hex_rgb(col)
        lay.Color = System.Drawing.Color.FromArgb(r, g, b)
        lay.IsVisible = True
        lay.IsLocked = False
        # render-materiaal met dezelfde naam (KeyShot/Material Template)
        mi = lay.RenderMaterialIndex
        if mi < 0:
            mat = Rhino.DocObjects.Material()
            mat.Name = key
            mi = sc.doc.Materials.Add(mat)
            lay.RenderMaterialIndex = mi
        m = sc.doc.Materials[mi]
        m.Name = key
        m.DiffuseColor = lay.Color
        m.CommitChanges()
        if hasattr(lay, "CommitChanges"):
            lay.CommitChanges()
        if key in RM.SPEC:
            RM.assign_layer_material(i, key)  # PBR + texturen (matras)
        idx[key] = i
    return idx


def clear_previous(layer_idx):
    for i in layer_idx.values():
        objs = sc.doc.Objects.FindByLayer(sc.doc.Layers[i])
        if objs:
            for o in objs:
                sc.doc.Objects.Delete(o, True)


def flatten(x):
    if x is None:
        return []
    if isinstance(x, (list, tuple)):
        out = []
        for y in x:
            out.extend(flatten(y))
        return out
    try:
        if hasattr(x, "__iter__") and not isinstance(x, (str, Rhino.Geometry.GeometryBase)):
            return flatten(list(x))
    except Exception:
        pass
    return [x]


def bake(objs, layer_i, name, mat_key=None):
    n = 0
    ids = []
    attrs = Rhino.DocObjects.ObjectAttributes()
    attrs.LayerIndex = layer_i
    attrs.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromLayer
    attrs.Name = name
    for g in flatten(objs):
        gid = System.Guid.Empty
        if isinstance(g, Rhino.Geometry.Brep):
            gid = sc.doc.Objects.AddBrep(g, attrs)
        elif isinstance(g, Rhino.Geometry.Extrusion):
            gid = sc.doc.Objects.AddExtrusion(g, attrs)
        elif isinstance(g, Rhino.Geometry.Mesh):
            gid = sc.doc.Objects.AddMesh(g, attrs)
        elif isinstance(g, Rhino.Geometry.GeometryBase):
            gid = sc.doc.Objects.Add(g, attrs)
        if gid != System.Guid.Empty:
            n += 1
            if mat_key in RM.SPEC:
                o = sc.doc.Objects.FindId(gid)
                if o is not None:
                    RM.box_map(o, mat_key)
    return n


def main():
    t0 = time.time()
    sources, default_cfg = read_setup()
    cfg, cfg_src = load_config(default_cfg)
    layer_idx = ensure_layers(cfg)
    clear_previous(layer_idx)

    env = {"bed_config": cfg}
    report = []
    total = 0
    sc.doc.Views.RedrawEnabled = False
    try:
        for name, outputs, layer_map in NODES:
            src = sources.get(name)
            if not src:
                report.append("%-22s  niet gevonden in setup_modular_bed.py" % name)
                continue
            g = {"__name__": "robuust_" + name.lower()}
            g.update({k: env[k] for k in ("bed_config", "layout") if k in env})
            t1 = time.time()
            try:
                exec(compile(src, name, "exec"), g)
            except Exception:
                report.append("%-22s  FOUT:\n%s" % (name, traceback.format_exc(limit=3)))
                if name == "LAYOUT_SOURCE":
                    break
                continue
            for out in outputs:
                if out in ("layout", "bom"):
                    env[out] = g.get(out)
                    continue
                key = layer_map[out]
                if key == "DRAWER":
                    key = "MB_Wood" if cfg.get("drawer_material") == "wood" else "MB_Frame"
                n = bake(g.get(out), layer_idx[key], out, key)
                total += n
                report.append("%-22s  %-24s %4d objecten  (%.1fs)" % (name, out, n, time.time() - t1))
    finally:
        sc.doc.Views.RedrawEnabled = True
        sc.doc.Views.Redraw()

    bom = env.get("bom") or {}
    print("=== Robuust modulair bed gebouwd (zonder Raven) ===")
    print("Config uit: " + cfg_src)
    for line in report:
        print(line)
    print("Totaal: %d objecten in %.1f s" % (total, time.time() - t0))
    if bom:
        print("BOM: " + json.dumps(bom, ensure_ascii=False)[:600])


if __name__ == "__main__":
    main()
