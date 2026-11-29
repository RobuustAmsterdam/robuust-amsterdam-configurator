#! python3
# -*- coding: utf-8 -*-
"""
Robuust – losse matras-packshot in Rhino (voor KeyShot), naast het bed.

Bouwt het Signature-matras (MATTRESS_SOURCE + MATTRESS_SIDE_SOURCE uit setup_modular_bed.py) als
losstaand object op laag RB_MATTRESS_STUDIO::MB_*, met dezelfde PBR-materialen als het bed.
Matrasmaat/model aanpasbaar hieronder. Elke run vervangt de vorige studio-geometrie.

Gebruik: _-ScriptEditor _Run "<pad>/mattress_studio.py"
"""
import importlib
import json
import os
import re
import sys
import time
import traceback

import Rhino
import System
import scriptcontext as sc

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import robuust_materials as RM
importlib.reload(RM)

SIZE = (900.0, 2000.0)     # breedte, lengte (mm)
MODEL = "01"               # "01" = 26 cm, "02" = 22 cm
OFFSET = (0.0, -1600.0, 0.0)   # voor het bed, op de vloer
PARENT = "RB_MATTRESS_STUDIO"
OUT_LAYERS = {
    "mattress_geometry": "MB_Mattress",
    "mattress_piping_geometry": "MB_Mattress_Piping",
    "mattress_side_geometry": "MB_Mattress_Side",
    "mattress_strap_geometry": "MB_Mattress_Strap",
    "mattress_logo_geometry": "MB_Mattress_Logo",
    "mattress_label_geometry": "MB_Mattress_Label",
    "mattress_side_piping_geometry": "MB_Mattress_Piping",
}


def sources():
    text = open(os.path.join(HERE, "setup_modular_bed.py"), "r", encoding="utf-8").read()
    out = {}
    for n in ("MATTRESS_SOURCE", "MATTRESS_SIDE_SOURCE"):
        m = re.search(n + r" = r'''(.*?)'''", text, re.S)
        out[n] = m.group(1)
    return out


def layers():
    L = sc.doc.Layers
    pi = L.FindByFullPath(PARENT, -1)
    if pi < 0:
        lay = Rhino.DocObjects.Layer(); lay.Name = PARENT; pi = L.Add(lay)
    pid = L[pi].Id
    idx = {}
    for key in sorted(set(OUT_LAYERS.values())):
        full = PARENT + "::" + key
        i = L.FindByFullPath(full, -1)
        if i < 0:
            lay = Rhino.DocObjects.Layer(); lay.Name = key; lay.ParentLayerId = pid; i = L.Add(lay)
        RM.assign_layer_material(i, key)
        objs = sc.doc.Objects.FindByLayer(L[i])
        for o in objs or []:
            sc.doc.Objects.Delete(o, True)
        idx[key] = i
    return idx


def main():
    t0 = time.time()
    W, Lm = SIZE
    S = 50.0
    layout = {
        "S": S, "W_c": W + S, "L_c": Lm + S, "W_mat": W, "L_mat": Lm,
        "z_low": -S * 0.5, "z_high": None, "concept": "single", "double_bed": None,
        "addons": {"mattress": True, "mattress_model": MODEL, "mattress_height": 220.0 if MODEL == "02" else 260.0},
    }
    idx = layers()
    xf = Rhino.Geometry.Transform.Translation(OFFSET[0] - S * 0.5, OFFSET[1] - S * 0.5, OFFSET[2])
    n = 0
    sc.doc.Views.RedrawEnabled = False
    try:
        for name, src in sources().items():
            g = {"__name__": "studio_" + name.lower(), "layout": layout}
            try:
                exec(compile(src, name, "exec"), g)
            except Exception:
                print(name + " FOUT:\n" + traceback.format_exc(limit=3))
                continue
            for out, key in OUT_LAYERS.items():
                for geo in g.get(out, []) or []:
                    geo = geo.DuplicateBrep() if hasattr(geo, "DuplicateBrep") else geo
                    geo.Transform(xf)
                    a = Rhino.DocObjects.ObjectAttributes()
                    a.LayerIndex = idx[key]
                    a.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromLayer
                    a.Name = out
                    gid = sc.doc.Objects.AddBrep(geo, a)
                    o = sc.doc.Objects.FindId(gid)
                    if o is not None:
                        RM.box_map(o, key)
                        n += 1
    finally:
        sc.doc.Views.RedrawEnabled = True
        sc.doc.Views.Redraw()
    print("Matras-studio: %d objecten (%dx%d, model %s) in %.1f s" % (n, W, Lm, MODEL, time.time() - t0))


if __name__ == "__main__":
    main()
