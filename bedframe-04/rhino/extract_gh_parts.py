#! python3
# Haalt alle geinternaliseerde geometrie uit 0409-bedframe-04.gh en schrijft die naar bf04_parts.3dm
# Objectnaam = "<param-guid>|<nickname>|<index>", laag = nickname. Ook een JSON-overzicht.
import os, json, System
import Rhino, Rhino.Geometry as rg
import Grasshopper as gh

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else \
    "/Users/nieksanders/Documents/Raven/user1/chats/chat-20261127101607-23440327/files/threejs-export/bedframe04"
GH = os.path.join(HERE, "0409-bedframe-04.gh")
OUT = os.path.join(HERE, "bf04_parts.3dm")
io = gh.Kernel.GH_DocumentIO()
ok = io.Open(GH)
doc = io.Document
print("GH open:", ok, doc is not None, doc.ObjectCount if doc else -1)

hd = Rhino.RhinoDoc.CreateHeadless(None)
hd.ModelUnitSystem = Rhino.RhinoDoc.ActiveDoc.ModelUnitSystem if Rhino.RhinoDoc.ActiveDoc else Rhino.UnitSystem.Centimeters
report = []

def params_of(obj):
    if isinstance(obj, gh.Kernel.IGH_Param):
        yield obj
    if isinstance(obj, gh.Kernel.IGH_Component):
        for p in obj.Params.Input: yield p

layers = {}
def layer(name):
    name = (name or "param").replace("|", "_")[:60] or "param"
    if name not in layers:
        idx = hd.Layers.Add(name, System.Drawing.Color.Gray)
        layers[name] = idx if idx >= 0 else hd.Layers.FindName(name).Index
    return layers[name]

n_obj = 0
for obj in doc.Objects:
    for p in params_of(obj):
        pd = getattr(p, "PersistentData", None)
        if pd is None or pd.IsEmpty:
            continue
        entry = {"param_guid": str(p.InstanceGuid), "nick": p.NickName, "owner": obj.Name, "owner_guid": str(obj.InstanceGuid),
                 "count": pd.DataCount, "items": []}
        i = 0
        for goo in pd.AllData(True):
            v = goo.ScriptVariable() if goo is not None else None
            kind = type(v).__name__ if v is not None else "None"
            item = {"i": i, "type": kind}
            geo = None
            if isinstance(v, rg.GeometryBase):
                geo = v
            elif isinstance(v, rg.Point3d):
                geo = rg.Point(v); item["value"] = [v.X, v.Y, v.Z]
            elif isinstance(v, rg.Plane):
                item["value"] = [v.Origin.X, v.Origin.Y, v.Origin.Z, v.XAxis.X, v.XAxis.Y, v.XAxis.Z, v.YAxis.X, v.YAxis.Y, v.YAxis.Z]
            elif isinstance(v, (int, float, bool, str)):
                item["value"] = v
            if geo is not None:
                at = Rhino.DocObjects.ObjectAttributes()
                at.Name = "%s|%s|%d" % (p.InstanceGuid, p.NickName, i)
                at.LayerIndex = layer(p.NickName)
                gid = hd.Objects.Add(geo, at)
                item["rhino_id"] = str(gid); n_obj += 1
                bb = geo.GetBoundingBox(True)
                item["bbox"] = [bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z]
            entry["items"].append(item); i += 1
        if any("rhino_id" in it or "value" in it for it in entry["items"]):
            report.append(entry)

hd.Write3dmFile(OUT, Rhino.FileIO.FileWriteOptions())
with open(os.path.join(HERE, "bf04_parts.json"), "w") as f:
    json.dump({"units": str(hd.ModelUnitSystem), "params": report}, f, indent=1)
print("Klaar: %d objecten, %d params -> %s" % (n_obj, len(report), OUT))
hd.Dispose()
