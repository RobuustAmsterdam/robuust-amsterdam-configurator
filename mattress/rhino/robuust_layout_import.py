#! python3
# -*- coding: utf-8 -*-
"""
Robuust – Modulair bed: layout.json  ->  Rhino (NURBS, vaste lagen MB_*)
Rhino 8 (ScriptEditor, Python 3). Werkt ook in Rhino 7 met kleine aanpassingen.

Eén bron: de configurator (TypeScript bed-core) rekent het bed uit en exporteert
`robuust-modulair-bed_<hash>.layout.json`. Dit script rekent NIETS zelf uit, maar
bouwt exact wat in het bestand staat:

  buizen (hol, rond of vierkant R)  -> RB_EXPORT::MB_Frame
  verbinders (als blokken per type) -> RB_EXPORT::MB_Nodes
  latten, panelen, lades, bureau    -> RB_EXPORT::MB_Wood / MB_Frame
  matras (zijband + top)            -> RB_EXPORT::MB_Mattress_Side / MB_Mattress
  spots, ambient-sleuven            -> RB_EXPORT::MB_Frame / MB_Glow
  gordijnen                         -> RB_EXPORT::MB_Curtain
  wieltjes                          -> RB_EXPORT::MB_Rubber

Formaatcontract: docs/modular-bed/layout-format.md (version 1, mm, Z omhoog).
Gebruik: Rhino > ScriptEditor > open dit bestand > Run > kies de .layout.json.
"""

import json
import math

import Rhino
import Rhino.Geometry as rg
import rhinoscriptsyntax as rs
import scriptcontext as sc
from System.Collections.Generic import List

PARENT = "RB_EXPORT"
FORMAT = "robuust-modular-bed-layout"
BLOCK_PREFIX = "RB_node_"
DEFAULT_COLORS = {
    "MB_Frame": "#343536", "MB_Nodes": "#343536", "MB_Wood": "#DABC8E",
    "MB_Mattress": "#F4F3EE", "MB_Mattress_Side": "#5C636B", "MB_Glow": "#FFF2D6",
    "MB_Curtain": "#E6DFD3", "MB_Rubber": "#2B2B2B",
}

TOL = sc.doc.ModelAbsoluteTolerance
ATOL = sc.doc.ModelAngleToleranceRadians


# ------------------------------------------------------------------ helpers
def P(v):
    return rg.Point3d(float(v[0]), float(v[1]), float(v[2]))


def V(v):
    return rg.Vector3d(float(v[0]), float(v[1]), float(v[2]))


def hex_rgb(h):
    h = (h or "#808080").lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def axis_plane(origin, d):
    """Vlak met normaal = d (as-gericht), X/Y-assen langs wereldassen zodat een vierkant profiel recht staat."""
    ax = max(range(3), key=lambda i: abs(d[i]))
    s = 1.0 if d[ax] >= 0 else -1.0
    if ax == 2:
        x, y = rg.Vector3d(1, 0, 0), rg.Vector3d(0, 1, 0)
    elif ax == 0:
        x, y = rg.Vector3d(0, 1, 0), rg.Vector3d(0, 0, 1)
    else:
        x, y = rg.Vector3d(0, 0, 1), rg.Vector3d(1, 0, 0)
    if s < 0:
        x = -x  # normaal (x × y) omdraaien
    return rg.Plane(origin, x, y)


def profile(plane, half, radius, round_shape):
    """Gesloten profielcurve: cirkel of vierkant met afgeronde hoeken."""
    if half <= 0:
        return None
    if round_shape:
        return rg.Circle(plane, half).ToNurbsCurve()
    rect = rg.Rectangle3d(plane, rg.Interval(-half, half), rg.Interval(-half, half)).ToNurbsCurve()
    r = min(max(radius, 0.0), half - 0.05)
    if r > 0.05:
        f = rg.Curve.CreateFilletCornersCurve(rect, r, TOL, ATOL)
        if f is not None:
            return f
    return rect


def extrude_region(curves, path_vec):
    """Vlak gebied (buitencurve + eventuele gaten) extruderen langs een vector → gesloten brep."""
    regions = rg.Brep.CreatePlanarBreps(List[rg.Curve](curves), TOL)
    if not regions:
        return None
    face = regions[0].Faces[0]
    path = rg.LineCurve(rg.Point3d.Origin, rg.Point3d(path_vec))
    return face.CreateExtrusion(path, True)


def bar(start, d, length, half, radius, round_shape, inner_half=None):
    """(Holle) staaf vanaf start langs eenheidsvector d."""
    if length <= 0.01:
        return None
    pl = axis_plane(start, d)
    outer = profile(pl, half, radius, round_shape)
    curves = [outer]
    if inner_half and inner_half > 0.2:
        curves.append(profile(pl, inner_half, max(radius - (half - inner_half), 0.0), round_shape))
    return extrude_region(curves, rg.Vector3d(d) * length)


def box(mn, mx):
    bb = rg.BoundingBox(P(mn), P(mx))
    if not bb.IsValid or bb.Diagonal.X <= 0 or bb.Diagonal.Y <= 0 or bb.Diagonal.Z <= 0:
        return None
    return rg.Box(bb).ToBrep()


def frame_xform(f):
    """Lokaal (x,y,z) → wereld: o + X·x + Y·y + Z·z."""
    xf = rg.Transform(1.0)
    for r in range(3):
        setattr(xf, "M%d0" % r, float(f["X"][r]))
        setattr(xf, "M%d1" % r, float(f["Y"][r]))
        setattr(xf, "M%d2" % r, float(f["Z"][r]))
        setattr(xf, "M%d3" % r, float(f["o"][r]))
    return xf


# ------------------------------------------------------------------ lagen & materialen
def ensure_layers(materials):
    if not rs.IsLayer(PARENT):
        rs.AddLayer(PARENT, (120, 120, 120))
    keys = set(DEFAULT_COLORS) | set(materials or {})
    idx = {}
    for key in sorted(keys):
        name = "%s::%s" % (PARENT, key)
        m = (materials or {}).get(key, {})
        rgb = hex_rgb(m.get("color", DEFAULT_COLORS.get(key)))
        if not rs.IsLayer(name):
            rs.AddLayer(key, rgb, parent=PARENT)
        rs.LayerColor(name, rgb)
        rs.LayerVisible(name, True)
        rs.LayerLocked(name, False)
        mi = rs.LayerMaterialIndex(name)
        if mi is None or mi < 0:
            mi = rs.AddMaterialToLayer(name)
        rs.MaterialName(mi, key)
        rs.MaterialColor(mi, rgb)
        idx[key] = sc.doc.Layers.FindByFullPath(name, -1)
    return idx


def clear_previous():
    rs.EnableRedraw(False)
    for lay in rs.LayerChildren(PARENT) or []:
        objs = rs.ObjectsByLayer(lay)
        if objs:
            rs.DeleteObjects(objs)
    for name in rs.BlockNames() or []:
        if name.startswith(BLOCK_PREFIX):
            rs.DeleteBlock(name)
    rs.EnableRedraw(True)


class Writer(object):
    def __init__(self, layer_idx, group_name):
        self.layer_idx = layer_idx
        self.group = sc.doc.Groups.Add(group_name)
        self.count = 0

    def attrs(self, key, name=None):
        a = Rhino.DocObjects.ObjectAttributes()
        a.LayerIndex = self.layer_idx.get(key, self.layer_idx.get("MB_Frame"))
        a.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromLayer
        if name:
            a.Name = name
        a.AddToGroup(self.group)
        return a

    def add(self, geo, key, name=None, xform=None):
        if geo is None:
            return
        if xform is not None:
            geo.Transform(xform)
        sc.doc.Objects.Add(geo, self.attrs(key, name))
        self.count += 1


# ------------------------------------------------------------------ onderdelen
def build_tubes(lay, w, d):
    H, wall, R = d["H"], d["wall_thickness"], d["corner_radius"]
    rnd = d["tube_shape"] == "round"
    for t in lay.get("tubes", []):
        a, b = P(t["start"]), P(t["end"])
        vec = b - a
        L = vec.Length
        if L <= 0.01:
            continue
        vec.Unitize()
        w.add(bar(a, vec, L, H, R, rnd, H - wall), "MB_Frame", "tube_%s" % t.get("role", ""))


def node_body(dirs, d):
    """Canoniek verbinderlichaam op de oorsprong (spec §3.3): armen + kern + insteekpennen."""
    H, R, wall = d["H"], d["corner_radius"], d["wall_thickness"]
    rnd = d["tube_shape"] == "round"
    arm = d["arm_len"]
    spig = d["node_spigot_len"]
    tol = d["node_tolerance"]
    vec = {"+X": (1, 0, 0), "-X": (-1, 0, 0), "+Y": (0, 1, 0), "-Y": (0, -1, 0), "+Z": (0, 0, 1), "-Z": (0, 0, -1)}
    geos = []
    through = False
    for ax in "XYZ":
        has_p, has_n = ("+" + ax) in dirs, ("-" + ax) in dirs
        u = rg.Vector3d(*vec["+" + ax])
        if has_p and has_n:
            through = True
            geos.append(bar(rg.Point3d(-u.X * arm, -u.Y * arm, -u.Z * arm), u, 2 * arm, H, R, rnd))
        else:
            for sgn in ("+", "-"):
                if (sgn + ax) in dirs:
                    v = rg.Vector3d(*vec[sgn + ax])
                    geos.append(bar(rg.Point3d.Origin, v, arm, H, R, rnd))
    if not through:
        if rnd:
            geos.append(rg.Sphere(rg.Point3d.Origin, H).ToBrep())
        else:
            core = rg.Box(rg.BoundingBox(rg.Point3d(-H, -H, -H), rg.Point3d(H, H, H))).ToBrep()
            try:
                edges = List[int](range(core.Edges.Count))
                radii = List[float]([min(R, H - 0.1)] * core.Edges.Count)
                f = rg.Brep.CreateFilletEdges(core, edges, radii, radii, rg.BlendType.Fillet,
                                              rg.RailType.RollingBall, TOL)
                core = f[0] if f else core
            except Exception:
                pass
            geos.append(core)
    # insteekpennen (hol), van arm tot arm + spigot
    h_out = H - wall - tol
    h_in = h_out - min(wall, 0.45 * h_out)
    for dname in dirs:
        v = rg.Vector3d(*vec[dname])
        start = rg.Point3d(v.X * arm, v.Y * arm, v.Z * arm)
        geos.append(bar(start, v, spig, h_out, max(R - (H - h_out), 0.0), rnd, h_in))
    return [g for g in geos if g is not None]


def build_nodes(lay, w, d):
    defs = {}
    for n in lay.get("nodes", []):
        key = n["type_key"]
        if key not in defs:
            geos = node_body(n["canonical_dirs"], d)
            name = BLOCK_PREFIX + key.replace(" ", "_").replace("+", "p").replace("-", "m")
            gl = List[rg.GeometryBase]()
            al = List[Rhino.DocObjects.ObjectAttributes]()
            for g in geos:
                gl.Add(g)
                a = Rhino.DocObjects.ObjectAttributes()
                a.LayerIndex = w.layer_idx["MB_Nodes"]
                a.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromLayer
                al.Add(a)
            existing = sc.doc.InstanceDefinitions.Find(name)
            if existing is not None:
                sc.doc.InstanceDefinitions.ModifyGeometry(existing.Index, gl, al)
                defs[key] = existing.Index
            else:
                defs[key] = sc.doc.InstanceDefinitions.Add(name, "Robuust verbinder " + key, rg.Point3d.Origin, gl, al)
        R = n["R"]
        xf = rg.Transform(1.0)
        for r in range(3):
            for c in range(3):
                setattr(xf, "M%d%d" % (r, c), float(R[r][c]))
            setattr(xf, "M%d3" % r, float(n["pos"][r]))
        sc.doc.Objects.AddInstanceObject(defs[key], xf, w.attrs("MB_Nodes", "node " + key))
        w.count += 1
    return len(defs)


def build_caps(lay, w, d):
    H, R = d["H"], d["corner_radius"]
    rnd = d["tube_shape"] == "round"
    h = lay.get("constants", {}).get("CAP", {}).get("h", 12.0)
    for k in lay.get("caps", []):
        w.add(bar(P(k["pos"]), rg.Vector3d(0, 0, 1), h, H, R, rnd), "MB_Nodes", "voetdop")


def build_boxes(lay, w):
    for b in lay.get("slats", []):
        w.add(box(b["min"], b["max"]), b.get("material", "MB_Wood"), b.get("role"))
    for b in lay.get("boxes", []):
        w.add(box(b["min"], b["max"]), b.get("material", "MB_Wood"), b.get("role"))


def build_prisms(lay, w):
    for p in lay.get("prisms", []):
        x0, x1 = float(p["x0"]), float(p["x1"])
        pts = [rg.Point3d(x0, float(y), float(z)) for y, z in p["profile"]]
        pts.append(pts[0])
        crv = rg.PolylineCurve(pts)
        w.add(extrude_region([crv], rg.Vector3d(x1 - x0, 0, 0)), p.get("material", "MB_Frame"), p.get("role"))


def build_wheels(lay, w):
    dr = lay.get("constants", {}).get("DRAWER", {})
    r, ww = dr.get("wheelR", 10.0), dr.get("wheelW", 12.0)
    for c in lay.get("wheels", []):
        base = rg.Point3d(c[0] - ww / 2.0, c[1], c[2])
        cyl = rg.Cylinder(rg.Circle(rg.Plane(base, rg.Vector3d.XAxis), r), ww)
        w.add(cyl.ToBrep(True, True), "MB_Rubber", "wiel")


def build_mattresses(lay, w):
    for m in lay.get("mattresses", []):
        mn, mx = m["min"], m["max"]
        h = mx[2] - mn[2]
        top_t = 20.0
        pl = rg.Plane(rg.Point3d(mn[0], mn[1], mn[2]), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
        rect = rg.Rectangle3d(pl, rg.Interval(0, mx[0] - mn[0]), rg.Interval(0, mx[1] - mn[1])).ToNurbsCurve()
        r = min(float(m.get("radius", 52.0)), (mx[0] - mn[0]) / 2 - 1, (mx[1] - mn[1]) / 2 - 1)
        crv = rg.Curve.CreateFilletCornersCurve(rect, r, TOL, ATOL) or rect
        w.add(extrude_region([crv], rg.Vector3d(0, 0, h - top_t)), "MB_Mattress_Side", "matras %s zijband" % m.get("model"))
        top = crv.DuplicateCurve()
        top.Translate(rg.Vector3d(0, 0, h - top_t))
        w.add(extrude_region([top], rg.Vector3d(0, 0, top_t)), "MB_Mattress", "matras %s top" % m.get("model"))


def build_spots(lay, w, d):
    H, R = d["H"], d["corner_radius"]
    rnd = d["tube_shape"] == "round"
    c = lay.get("constants", {})
    S = c.get("SPOT", {"collarR": 0.56, "collarLen": 30, "headR": 0.72, "headLen": 74, "lens": 4})
    WS = c.get("WOOD_SPOT", {"ringR": 24, "lensR": 19, "ringH": 1.5, "depth": 12})
    Z = rg.Vector3d(0, 0, 1)
    for sp in lay.get("spots", []):
        xf = frame_xform(sp["frame"])
        if sp.get("mount") == "wood":
            ring = rg.Cylinder(rg.Circle(rg.Plane.WorldXY, WS["ringR"]), WS["ringH"]).ToBrep(True, True)
            lens = rg.Cylinder(rg.Circle(rg.Plane(rg.Point3d(0, 0, -1.0), Z), WS["lensR"]), WS["ringH"] + 1.2).ToBrep(True, True)
            w.add(ring, "MB_Frame", "inbouwspot", xf)
            w.add(lens, "MB_Glow", "inbouwspot lens", xf)
            continue
        cr, hr = S["collarR"] * H, S["headR"] * H
        rc = min(R, cr - 0.5)
        rh = min(R, hr - 0.5)
        collar = bar(rg.Point3d(0, 0, H), Z, S["collarLen"], cr, rc, rnd)
        z0 = H + S["collarLen"]
        head = bar(rg.Point3d(0, 0, z0), Z, S["headLen"], hr, rh, rnd)
        lens = bar(rg.Point3d(0, 0, z0 + S["headLen"] - S["lens"]), Z, S["lens"] + 0.5, hr - 2, max(rh - 2, 0.5), rnd)
        tilt = math.radians(float(sp.get("tiltDeg", 0.0)))
        rot = rg.Transform.Rotation(tilt, rg.Vector3d.XAxis, rg.Point3d(0, 0, z0))
        for g in (head, lens):
            if g is not None:
                g.Transform(rot)
        w.add(collar, "MB_Frame", "spot kraag", xf)
        w.add(head, "MB_Frame", "spot kop", xf)
        w.add(lens, "MB_Glow", "spot lens", xf)


def build_slots(lay, w):
    for sl in lay.get("slots", []):
        xf = frame_xform(sl["frame"])
        so = float(sl.get("surface_offset", 0.0))
        wd, ln = float(sl["w"]), float(sl["len"])
        pl = rg.Plane(rg.Point3d(0, 0, so - 1.2 - 0.8), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
        rect = rg.Rectangle3d(pl, rg.Interval(-wd / 2, wd / 2), rg.Interval(-ln / 2, ln / 2)).ToNurbsCurve()
        if sl.get("mount") != "wood":
            rect = rg.Curve.CreateFilletCornersCurve(rect, wd / 2 - 0.05, TOL, ATOL) or rect
        w.add(extrude_region([rect], rg.Vector3d(0, 0, 0.8)), "MB_Glow", "ambient %s" % sl.get("kind", ""), xf)


def build_curtains(lay, w):
    thick = lay.get("constants", {}).get("CURTAIN", {}).get("thick", 4.5)
    N = 160
    for ct in lay.get("curtains", []):
        for p in ct.get("panels", []):
            x0, x1, y, z0, z1 = p["x0"], p["x1"], p["y"], p["z0"], p["z1"]
            amp, k = p["amp"], p["pleats"] * 2 * math.pi
            wdt = x1 - x0
            front, back = [], []
            for i in range(N + 1):
                u = float(i) / N
                x = x0 + u * wdt if p["side"] == "left" else x1 - u * wdt
                yy = y + amp * math.sin(u * k)
                front.append(rg.Point3d(x, yy - thick / 2, z0))
                back.append(rg.Point3d(x, yy + thick / 2, z0))
            pts = front + list(reversed(back)) + [front[0]]
            w.add(extrude_region([rg.PolylineCurve(pts)], rg.Vector3d(0, 0, z1 - z0)), "MB_Curtain", "gordijn %s" % p["side"])


# ------------------------------------------------------------------ main
def main():
    path = rs.OpenFileName("Robuust layout.json kiezen", "Robuust layout (*.json)|*.json||")
    if not path:
        return
    with open(path, "r", encoding="utf-8") as fh:
        lay = json.load(fh)
    if lay.get("format") != FORMAT or int(lay.get("version", 0)) != 1:
        rs.MessageBox("Dit is geen Robuust layout v1-bestand.", 16, "Robuust import")
        return
    if rs.UnitSystem() != 2:
        if rs.MessageBox("Document staat niet in millimeters. Toch doorgaan?", 4 | 48, "Robuust import") != 6:
            return

    if rs.IsLayer(PARENT) and rs.MessageBox("Bestaande RB_EXPORT-geometrie eerst verwijderen?", 4 | 32, "Robuust import") == 6:
        clear_previous()

    d = dict(lay["derived"])
    d["arm_len"] = float(d["arm_len"])
    layer_idx = ensure_layers(lay.get("materials"))
    w = Writer(layer_idx, "Robuust bed %s" % lay.get("config_hash", ""))

    rs.EnableRedraw(False)
    try:
        build_tubes(lay, w, d)
        n_types = build_nodes(lay, w, d)
        build_caps(lay, w, d)
        build_boxes(lay, w)
        build_prisms(lay, w)
        build_wheels(lay, w)
        build_mattresses(lay, w)
        build_spots(lay, w, d)
        build_slots(lay, w)
        build_curtains(lay, w)
    finally:
        rs.EnableRedraw(True)

    rs.SetDocumentUserText("robuust_layout_hash", str(lay.get("config_hash", "")))
    rs.SetDocumentUserText("robuust_layout_config", json.dumps(lay.get("config", {})))
    bom = lay.get("bom", {})
    sc.doc.Views.Redraw()
    rs.ZoomExtents(all=True)
    print("Robuust import klaar: %d objecten, %d verbindertypes (blokken)." % (w.count, n_types))
    print("BOM: %.2f m buis, %s buisdelen, %s verbinders, %s latten, %s voetdoppen" % (
        bom.get("tube_meters", 0), bom.get("tube_pieces", "?"), bom.get("node_count", "?"),
        bom.get("slat_count", "?"), bom.get("cap_count", "?")))


if __name__ == "__main__":
    main()
