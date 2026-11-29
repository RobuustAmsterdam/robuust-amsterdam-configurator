#! python3
# -*- coding: utf-8 -*-
"""
Robuust – matras-varianten exporteren als mesh-JSON (voor de web-configurator, wordt daarna GLB).

Bouwt het matras exact met MATTRESS_SOURCE + MATTRESS_SIDE_SOURCE uit setup_modular_bed.py, per maat en model,
lokaal: x = lengte (0 = voeteneinde), y = breedte (0 = voorzijde), z = 0 onderkant, mm.
Schrijft per variant mattress_<B>x<L>_<model>.json in ./mattress_meshes met per materiaal posities/normalen/indices.
Er wordt niets aan het Rhino-document toegevoegd.

Gebruik: _-ScriptEditor _Run "<pad>/export_mattress_meshes.py"
"""
import json
import os
import re
import time
import traceback

import Rhino
import Rhino.Geometry as rg

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "mattress_meshes")
ALL_SIZES = [(w * 10, l * 10) for w in (80, 90, 120, 140, 160, 180, 200) for l in (200, 210, 220)]
DONE = [(800, 2000), (800, 2100), (900, 2000), (900, 2100), (1200, 2000), (1400, 2000)]   # al als GLB in de configurator
SIZES = [sz for sz in ALL_SIZES if sz not in DONE] if not os.environ.get("MATTRESS_ALL") else ALL_SIZES
MODELS = {"01": 260.0, "02": 220.0}
OUTPUTS = {"mattress_geometry": "MB_Mattress", "mattress_side_geometry": "MB_Mattress_Side"}


def classify(b, mat, L, W, h):
    """Witte delen opsplitsen: stiksels (koordjes r 2,4 op het topvlak), piping (randkoord + greepstrips) en de rest."""
    if mat != "MB_Mattress":
        return mat
    bb = b.GetBoundingBox(True)
    dx, dy, dz = bb.Max.X - bb.Min.X, bb.Max.Y - bb.Min.Y, bb.Max.Z - bb.Min.Z
    if 4.0 <= dz <= 6.0 and bb.Min.Z > h - 15.0:
        return "MB_Mattress_Stitch"
    if 9.5 <= dz <= 12.5 and dx > 0.5 * L:
        return "MB_Mattress_Piping"
    if dz > 60.0 and (5.0 <= dx <= 7.0 or 5.0 <= dy <= 7.0):
        return "MB_Mattress_Piping"
    return mat


def sources():
    text = open(os.path.join(HERE, "setup_modular_bed.py"), "r", encoding="utf-8").read()
    return {n: re.search(n + r" = r'''(.*?)'''", text, re.S).group(1) for n in ("MATTRESS_SOURCE", "MATTRESS_SIDE_SOURCE")}


def mesh_params():
    mp = rg.MeshingParameters.QualityRenderMesh
    mp.MaximumEdgeLength = 40.0
    mp.MinimumEdgeLength = 0.5
    mp.Tolerance = 0.15
    mp.RelativeTolerance = 0.0
    mp.GridAngle = 0.0
    mp.RefineAngle = 0.35
    mp.JaggedSeams = False
    return mp


def main():
    t0 = time.time()
    if not os.path.isdir(OUT):
        os.makedirs(OUT)
    src = sources()
    mp = mesh_params()
    report = []
    for W, L in SIZES:
        for model, mh in MODELS.items():
            S = 50.0
            layout = {"S": S, "W_c": W + S, "L_c": L + S, "W_mat": W, "L_mat": L,
                      "z_low": -S * 0.5, "z_high": None, "concept": "single", "double_bed": None,
                      "addons": {"mattress": True, "mattress_model": model, "mattress_height": mh}}
            groups = {}
            for name, code in src.items():
                g = {"__name__": "mx_" + name.lower(), "layout": layout}
                try:
                    exec(compile(code, name, "exec"), g)
                except Exception:
                    report.append("%dx%d %s %s FOUT %s" % (W, L, model, name, traceback.format_exc(limit=2)))
                    continue
                for out, mat0 in OUTPUTS.items():
                    for b in g.get(out, []) or []:
                        b = b.DuplicateBrep() if hasattr(b, "DuplicateBrep") else b
                        b.Translate(rg.Vector3d(-S * 0.5, -S * 0.5, 0.0))  # matras-hoek op de oorsprong
                        mat = classify(b, mat0, float(L), float(W), mh)
                        ms = rg.Mesh.CreateFromBrep(b, mp)
                        if not ms:
                            continue
                        m = rg.Mesh()
                        for x in ms:
                            m.Append(x)
                        m.Faces.ConvertQuadsToTriangles()
                        m.Normals.ComputeNormals()
                        m.Compact()
                        grp = groups.setdefault(mat, {"p": [], "n": [], "i": []})
                        base = len(grp["p"]) // 3
                        for v in m.Vertices:
                            grp["p"] += [round(v.X, 2), round(v.Y, 2), round(v.Z, 2)]
                        for nv in m.Normals:
                            grp["n"] += [round(nv.X, 4), round(nv.Y, 4), round(nv.Z, 4)]
                        for f in m.Faces:
                            grp["i"] += [base + f.A, base + f.B, base + f.C]
            fn = os.path.join(OUT, "mattress_%dx%d_%s.json" % (W // 10, L // 10, model))
            with open(fn, "w") as fh:
                json.dump({"size": [W, L], "model": model, "height": mh, "units": "mm", "up": "Z",
                           "frame": "x=lengte (0=voeteneinde), y=breedte (0=voorzijde)", "groups": groups}, fh,
                          separators=(",", ":"))
            report.append("%-14s %s  %s" % (os.path.basename(fn), " ".join(
                "%s:%dv" % (k, len(v["p"]) // 3) for k, v in groups.items()), "%.0f kB" % (os.path.getsize(fn) / 1024.0)))
    for r in report:
        print(r)
    print("Matras-export klaar in %.1f s -> %s" % (time.time() - t0, OUT))


if __name__ == "__main__":
    main()
