#! python3
# Laat de Grasshopper-definitie Bedframe 04 een reeks varianten oplossen en schrijft per variant de uitvoer
# (wat naar de ShapeDiver glTF-displays gaat) naar bf04_gh_<naam>.3dm + een JSON met maten (ground truth).
import os, json, System
import Rhino, Rhino.Geometry as rg
import Grasshopper as gh
HERE = "/Users/nieksanders/Documents/Raven/user1/chats/chat-20261127101607-23440327/files/threejs-export/bedframe04"
io = gh.Kernel.GH_DocumentIO(); io.Open(os.path.join(HERE, "0409-bedframe-04.gh")); doc = io.Document
doc.Enabled = True
VL = {o.NickName: o for o in doc.Objects if isinstance(o, gh.Kernel.Special.GH_ValueList)}
TG = {o.NickName: o for o in doc.Objects if isinstance(o, gh.Kernel.Special.GH_BooleanToggle)}
DISP = [o for o in doc.Objects if "glTF 2.0 Display" in o.Name]
print("valuelists", sorted(VL.keys())); print("toggles", sorted(TG.keys())); print("displays", len(DISP))

def setv(name, label):
    vl = VL[name]
    for i, it in enumerate(vl.ListItems):
        if it.Name == label:
            vl.SelectItem(i); vl.ExpireSolution(False); return
    raise Exception("geen item %s in %s" % (label, name))
def sett(name, val):
    t = TG[name]; t.Value = bool(val); t.ExpireSolution(False)

VARIANTS = {
 "v6": {"Bedframe 03:": "180x210cm", "Height slats [cm]:": "30", "Headboard:": "No headboard", "Lamp:": "Tubelight", "LampPosition:": "Beide kanten",
        "Nightstand:": "Nachtplankje°04", "Lades°04 position:": "Front", "Matras On/Off:": "Matrassen", "Matras:": "Matras 01", "Lattenbodem": "Include",
        "_t": {"Nightstand_Left": True, "Nightstand_Right": True}},
 "v7": {"Bedframe 03:": "160x200cm", "Height slats [cm]:": "45", "Headboard:": "No headboard", "Lamp:": "Moonlight", "LampPosition:": "Links",
        "Nightstand:": "Nachtkastje°02|Bed°04", "Lades°04 position:": "Side", "Lades°04 Side:": "Drawers BackRight", "Matras On/Off:": "Matrassen",
        "Matras:": "Matras 02", "Lattenbodem": "Include", "_t": {"Nightstand_Left": True, "Nightstand_Right": True}},
 "v8": {"Bedframe 03:": "180x200cm", "Height slats [cm]:": "20", "Headboard:": "Include Headboard", "Lamp:": "Tubelight", "LampPosition:": "Rechts",
        "Nightstand:": "Nachtkastje Klein", "Lades°04 position:": "Front", "Matras On/Off:": "Matrassen", "Matras:": "Matras 01", "Lattenbodem": "Include",
        "_t": {"Nightstand_Left": True, "Nightstand_Right": False}},
 "v9": {"Bedframe 03:": "160x210cm", "Height slats [cm]:": "30", "Headboard:": "Include Headboard", "Lamp:": "Moonlight Smaller", "LampPosition:": "Links",
        "Nightstand:": "Nachtkastje Groot", "Lades°04 position:": "Side", "Lades°04 Side:": "Drawers FrontRight", "Matras On/Off:": "No Matrassen",
        "Lattenbodem": "No lattenbodem", "_t": {"Nightstand_Left": True, "Nightstand_Right": True}},
 "v10": {"Bedframe 03:": "180x210cm", "Height slats [cm]:": "45", "Headboard:": "No headboard", "Lamp:": "Moonlight", "LampPosition:": "Beide kanten",
        "Nightstand:": "Nachtplankje°04", "Lades°04 position:": "Side", "Lades°04 Side:": "Drawers BackRight", "Matras On/Off:": "Matrassen",
        "Matras:": "Matras 01", "Lattenbodem": "Include", "_t": {"Nightstand_Left": False, "Nightstand_Right": True}},
 "v11": {"Bedframe 03:": "160x200cm", "Height slats [cm]:": "25", "Headboard:": "No headboard", "Lamp:": "Tubelight", "LampPosition:": "Links",
        "Nightstand:": "Nachtkastje Klein", "Lades°04 position:": "Front", "Matras On/Off:": "No Matrassen", "Lattenbodem": "Include",
        "_t": {"Nightstand_Left": False, "Nightstand_Right": True}},
}
summary = {}
for vname, cfg in VARIANTS.items():
    for k, v in cfg.items():
        if k == "_t":
            for tk, tv in v.items(): sett(tk, tv)
        else: setv(k, v)
    doc.NewSolution(True, gh.Kernel.GH_SolutionMode.Silent)
    hd = Rhino.RhinoDoc.CreateHeadless(None)
    rep = []
    for di, d in enumerate(DISP):
        gp = d.Params.Input[0]
        mat_col = None
        n = 0; bb = rg.BoundingBox.Empty
        li = hd.Layers.Add("disp%02d_%s" % (di, d.InstanceGuid.ToString()[:8]), System.Drawing.Color.Gray)
        for goo in gp.VolatileData.AllData(True):
            g = goo.ScriptVariable() if goo else None
            if isinstance(g, rg.GeometryBase):
                at = Rhino.DocObjects.ObjectAttributes(); at.LayerIndex = li
                hd.Objects.Add(g, at); n += 1; bb.Union(g.GetBoundingBox(True))
        rep.append({"disp": di, "guid": str(d.InstanceGuid), "n": n,
                    "bbox": [bb.Min.X, bb.Min.Y, bb.Min.Z, bb.Max.X, bb.Max.Y, bb.Max.Z] if bb.IsValid else None})
    hd.Write3dmFile(os.path.join(HERE, "bf04_gh_%s.3dm" % vname), Rhino.FileIO.FileWriteOptions()); hd.Dispose()
    msgs = [str(m) for o in doc.Objects if hasattr(o, "RuntimeMessages") for m in o.RuntimeMessages(gh.Kernel.GH_RuntimeMessageLevel.Error)]
    summary[vname] = {"cfg": cfg, "displays": rep, "errors": msgs[:20]}
    print(vname, [r["n"] for r in rep], "errors", len(msgs))
json.dump(summary, open(os.path.join(HERE, "bf04_gh_variants2.json"), "w"), indent=1)
print("Klaar")
