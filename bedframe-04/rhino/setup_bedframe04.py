#! python3
# Bedframe °04 — Raven Live Script (omgezet vanuit Grasshopper 0409-bedframe-04.gh)
# Draai in een NIEUW Rhino-document:  _-ScriptEditor _Run "<pad>/setup_bedframe04.py"
# Onderdelen komen uit bf04_library.3dm (zelfde map). Regels zijn getoetst aan 11 GH-varianten (afwijking < 1 cm).
import json, os
import scriptcontext as sc
import Rhino

SECTION = "Raven.LiveScripts"
try:
    HERE = os.path.dirname(os.path.abspath(__file__))
except Exception:
    HERE = ""
LIB_PATHS = [os.path.join(HERE, "bf04_library.3dm"),
             "/Users/nieksanders/Documents/Raven/user1/chats/chat-20261127101607-23440327/files/threejs-export/bedframe04/bf04_library.3dm"]

RULES_SOURCE = r'''
# Bedframe 04 - regels (puur Python, werkt in Rhino en in CPython). Eenheden cm, oorsprong midden bed, hoofdeinde -X.
# Zijde: "links" = +Y, "rechts" = -Y (liggend in bed, kijkend naar het voeteneinde).
REF = {  # onderdeel -> (L, W, H) van de GH-variant waaruit het komt
 'frame': (200,160,25), 'headboard': (200,160,40), 'matras01': (200,160,25), 'matras02': (200,160,40),
 'lat': (200,160,25), 'ns_klein': (210,180,50), 'ns_groot': (210,160,30), 'ns_plank': (210,180,30), 'ns_02': (200,160,40),
 'tube_hb': (210,180,50), 'tube_free': (210,180,30), 'moon_hb': (210,160,20), 'moon_free': (210,180,45),
 'moons_hb': (200,160,40), 'moons_free': (200,180,35), 'lade_front': (210,180,50), 'lade_side_right': (200,180,35), 'lade_side_left': (200,160,40)}
DEFAULT_CONFIG = {
 "width": 160, "length": 200, "slat_height": 25, "color": "Black",
 "headboard": False, "lattenbodem": True, "mattress": "01",          # "01" | "02" | "none"
 "lamp": "none", "lamp_side": "both",                                 # none|tubelight|moonlight|moonlight_small ; both|left|right
 "nightstand": "none", "nightstand_left": True, "nightstand_right": True,  # none|klein|groot|plank04|ns02
 "drawers": "none", "drawer_side": "front_left",                      # none|front|side ; front_left|front_right|back_left|back_right
}
NS_PART = {'klein': 'ns_klein', 'groot': 'ns_groot', 'plank04': 'ns_plank', 'ns02': 'ns_02'}
LAMP_PART = {'tubelight': 'tube', 'moonlight': 'moon', 'moonlight_small': 'moons'}

def pw(t, bps):
    if not bps: return t
    if t <= bps[0][0]: return t + bps[0][1] - bps[0][0]
    for (r0, g0), (r1, g1) in zip(bps, bps[1:]):
        if t <= r1: return g0 + (t - r0) * (g1 - g0) / (r1 - r0)
    return t + bps[-1][1] - bps[-1][0]

def deform(verts, spec):
    sx, sy, sz, my = spec.get('x', []), spec.get('y', []), spec.get('z', []), spec.get('mirror_y', False)
    out = []
    for (x, y, z) in verts:
        y2 = pw(y, sy)
        out.append((pw(x, sx), -y2 if my else y2, pw(z, sz)))
    return out

def slat_count(L): return int(round((L - 8) / 12.0))

def layout(cfg):
    """-> lijst (naam_in_doc, bibliotheek-onderdeel, spec, laag)"""
    c = dict(DEFAULT_CONFIG); c.update(cfg or {})
    L, W, H = float(c['length']), float(c['width']), float(c['slat_height'])
    hl, hw = L / 2, W / 2
    P = []
    # frame: hoekmodules vast, liggers rekken, staander rekt in z
    P.append(('frame', 'frame', {'x': [(-63.7, -(hl - 36.3)), (63.7, hl - 36.3)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)],
                                 'z': [(5, 5), (12.2, H - 12.8)]}, 'Frame'))
    if c['headboard']:
        P.append(('headboard', 'headboard', {'x': [(-100, -hl)], 'y': [(-43.7, -(hw - 36.3)), (43.7, hw - 36.3)], 'z': [(40, H)]}, 'Hoofdbord'))
    if c['mattress'] in ('01', '02'):
        Hr = REF['matras' + c['mattress']][2]
        P.append(('matras', 'matras' + c['mattress'], {'x': [(-80, -(hl - 20)), (80, hl - 20)], 'y': [(-60, -(hw - 20)), (60, hw - 20)], 'z': [(Hr, H)]}, 'Matras'))
    if c['lattenbodem']:
        n = slat_count(L); step = (L - 8 - 7) / (n - 1)
        for i in range(n):
            x0 = -(hl - 4) + i * step
            P.append(('lat_%02d_r' % i, 'lat_neg', {'x': [(-96, x0)], 'y': [(-77.88, -(hw - 2.12)), (-0.62, -0.62)], 'z': [(25, H)]}, 'Lattenbodem'))
            P.append(('lat_%02d_l' % i, 'lat_pos', {'x': [(-96, x0)], 'y': [(0.62, 0.62), (77.88, hw - 2.12)], 'z': [(25, H)]}, 'Lattenbodem'))
    sides = {'both': ('pos', 'neg'), 'left': ('pos',), 'right': ('neg',)}
    # nachtkastjes (links = +Y)
    if c['nightstand'] in NS_PART:
        nm = NS_PART[c['nightstand']]; Lr, Wr, Hr = REF[nm]
        for s, on in (('pos', c['nightstand_left']), ('neg', c['nightstand_right'])):
            if not on: continue
            sg = 1 if s == 'pos' else -1
            spec = {'x': [(-Lr / 2.0, -hl)], 'y': [(sg * Wr / 2.0, sg * hw)]}
            if nm in ('ns_plank', 'ns_02'): spec['z'] = [(Hr, H)]
            P.append(('nachtkastje_' + ('links' if s == 'pos' else 'rechts'), nm + '_' + s, spec, 'Nachtkastje'))
    # lampen: met hoofdbord aan het hoofdbord, anders op de zijligger
    if c['lamp'] in LAMP_PART:
        base = LAMP_PART[c['lamp']] + ('_hb' if c['headboard'] else '_free')
        Lr, Wr, Hr = REF[base]
        have = {'moon_hb': ('pos',), 'moons_free': ('neg',)}.get(base, ('pos', 'neg'))
        for s in sides[c['lamp_side']]:
            src = s if s in have else have[0]
            sg = 1 if src == 'pos' else -1
            spec = {'y': [(sg * Wr / 2.0, sg * hw)], 'z': [(Hr, H)], 'mirror_y': src != s}
            if base.endswith('_hb'): spec['x'] = [(-Lr / 2.0, -hl)]
            P.append(('lamp_' + ('links' if s == 'pos' else 'rechts'), base + '_' + src, spec, 'Verlichting'))
            if base.startswith('tube'):  # metalen eindkappen + clips in framekleur
                P.append(('lampkap_' + ('links' if s == 'pos' else 'rechts'), base + '_caps_' + src, spec, 'Frame'))
    # lades
    if c['drawers'] == 'front':
        Lr, Wr, Hr = REF['lade_front']
        P.append(('lade_voeteneinde', 'lade_front', {'x': [(25, 25), (97.1, hl - 7.9)], 'y': [(-40, -40 - (W - Wr) / 4.0), (40, 40 + (W - Wr) / 4.0)],
                                                  'z': [(5, 5), (Hr - 5, H - 5)]}, 'Lades'))
    elif c['drawers'] == 'side':
        fb, lr = c['drawer_side'].split('_')
        if lr == 'right':
            Lr, Wr, Hr = REF['lade_side_right']
            spec = {'x': [(5, 5), (60, hl - 40)], 'y': [(10, 10), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5)]}; part = 'lade_side_right'
        else:
            Lr, Wr, Hr = REF['lade_side_left']
            spec = {'x': [(-60, -(hl - 40)), (-5, -5)], 'y': [(10, 10), (Wr / 2.0 - 10, hw - 10)], 'z': [(5, 5), (Hr - 5, H - 5)]}; part = 'lade_side_left'
        spec['mirror_y'] = (fb == 'back')
        P.append(('lade_' + c['drawer_side'], part, spec, 'Lades'))
    return P

'''

GEO_SOURCE = r'''
import Rhino, Rhino.Geometry as rg, os
_lib = {}
def _load_lib():
    if _lib: return _lib
    for p in LIB_PATHS:
        if os.path.exists(p):
            f = Rhino.FileIO.File3dm.Read(p)
            for o in f.Objects:
                g = o.Geometry
                if isinstance(g, rg.Mesh): _lib[o.Attributes.Name] = g.Duplicate()
            break
    return _lib
MM = 10.0  # bibliotheek in cm -> document in mm
def make(part, spec):
    src = _load_lib().get(part)
    if src is None: return None
    m = src.DuplicateMesh()
    vs = [(v.X, v.Y, v.Z) for v in src.Vertices]
    for i, (x, y, z) in enumerate(deform(vs, spec)):
        m.Vertices.SetVertex(i, x * MM, y * MM, z * MM)
    if spec.get('mirror_y'): m.Flip(True, True, True)
    m.Normals.ComputeNormals(); m.Unweld(0.5236, True); m.Compact()  # scherpe randen > 30 graden
    return m
_items = layout(dict(bed04_config or {}))
def geo(layers):
    out = []
    for name, part, spec, layer in _items:
        if layer in layers:
            m = make(part, spec)
            if m is not None: out.append(m)
    return out
'''

NODES = [
    ("b4f00001-0001-4000-8000-000000000001", "Bedframe 04 — Frame, hoofdbord, nachtkastjes, lades", "frame_geometry", ["Frame", "Hoofdbord", "Nachtkastje", "Lades"]),
    ("b4f00001-0002-4000-8000-000000000002", "Bedframe 04 — Lattenbodem", "slat_geometry", ["Lattenbodem"]),
    ("b4f00001-0003-4000-8000-000000000003", "Bedframe 04 — Matras", "mattress_geometry", ["Matras"]),
    ("b4f00001-0004-4000-8000-000000000004", "Bedframe 04 — Verlichting", "lamp_geometry", ["Verlichting"]),
]
NODE_STYLE_ID = "b4f00001-0005-4000-8000-000000000005"

STYLE_SOURCE = r'''
import clr
clr.AddReference("RavenPingu.Core")
from RavenPingu.LiveScript import RhinoLiveScriptOrchestrator
import Rhino, System.Drawing as SD
cfg = dict(bed04_config or {})
FRAME = {"Black": (43, 43, 43), "WarmGray": (219, 217, 211), "Burgundy": (112, 31, 41)}
fr = SD.Color.FromArgb(*FRAME.get(cfg.get("color", "Black"), FRAME["Black"]))
NODE_COLORS = {
    "b4f00001-0001-4000-8000-000000000001": ("B4_Frame", fr, 0.25, 0.45),
    "b4f00001-0002-4000-8000-000000000002": ("B4_Wood", SD.Color.FromArgb(218, 188, 142), 0.0, 0.65),
    "b4f00001-0003-4000-8000-000000000003": ("B4_Mattress", SD.Color.FromArgb(244, 243, 238), 0.0, 0.86),
    "b4f00001-0004-4000-8000-000000000004": ("B4_Lamp", SD.Color.FromArgb(252, 232, 182), 0.0, 0.2),
}
def _mat(doc, name, col, metal, rough):
    idx = -1
    for m in doc.Materials:
        if not m.IsDeleted and m.Name == name: idx = m.Index; break
    mat = doc.Materials[idx] if idx >= 0 else Rhino.DocObjects.Material()
    mat.Name = name; mat.DiffuseColor = col; mat.Shine = (1.0 - rough) * 200.0
    mat.EmissionColor = SD.Color.FromArgb(255, 232, 185) if name == "B4_Lamp" else SD.Color.FromArgb(0, 0, 0)
    mat.Reflectivity = 0.4 if metal > 0.2 else 0.05
    if idx >= 0: doc.Materials.Modify(mat, idx, True); return idx
    return doc.Materials.Add(mat)
_st = {"t": 0, "a": 0}
def _apply(sender, e):
    _st["t"] += 1
    doc = Rhino.RhinoDoc.ActiveDoc
    if _st["t"] > 120 or doc is None:
        try: Rhino.RhinoApp.Idle -= _apply
        except Exception: pass
        return
    if RhinoLiveScriptOrchestrator.IsRunPending(doc): return
    mi = {}
    for nid, (mn, col, met, rg_) in NODE_COLORS.items():
        if mn not in mi: mi[mn] = _mat(doc, mn, col, met, rg_)
    ch = False
    for obj in doc.Objects:
        nid = obj.Attributes.GetUserString("Raven.LiveScriptPreviewNodeId")
        if nid in NODE_COLORS:
            mn, col, _, _ = NODE_COLORS[nid]
            if obj.Attributes.ObjectColor != col or obj.Attributes.MaterialIndex != mi[mn]:
                a = obj.Attributes.Duplicate()
                a.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject; a.ObjectColor = col
                a.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromObject; a.MaterialIndex = mi[mn]
                doc.Objects.ModifyAttributes(obj, a, True); ch = True
    if ch: doc.Views.Redraw()
    _st["a"] += 1
    if _st["a"] >= 2:
        try: Rhino.RhinoApp.Idle -= _apply
        except Exception: pass
Rhino.RhinoApp.Idle += _apply
style_applied = str(cfg.get("color", "Black"))
'''

CONFIG_UI = r'''
const cfg = Object.assign({}, value || {});
const G = [
 ["Maat", [["width","Breedte",[[160,"160"],[180,"180"]]], ["length","Lengte",[[200,"200"],[210,"210"]]]]],
 ["Hoogte lattenbodem (cm)", [["slat_height","",[[20,"20"],[25,"25"],[30,"30"],[35,"35"],[40,"40"],[45,"45"],[50,"50"]]]]],
 ["Kleur", [["color","",[["Black","Zwart"],["WarmGray","Warm grijs"],["Burgundy","Bordeaux"]]]]],
 ["Hoofdbord & bodem", [["headboard","Hoofdbord",[[false,"Nee"],[true,"Ja"]]], ["lattenbodem","Lattenbodem",[[true,"Ja"],[false,"Nee"]]], ["mattress","Matras",[["none","Geen"],["01","Matras 01"],["02","Matras 02"]]]]],
 ["Verlichting", [["lamp","Lamp",[["none","Geen"],["tubelight","Tubelight"],["moonlight","Moonlight"],["moonlight_small","Moonlight klein"]]], ["lamp_side","Zijde",[["both","Beide"],["left","Links"],["right","Rechts"]]]]],
 ["Nachtkastje", [["nightstand","Type",[["none","Geen"],["klein","Klein"],["groot","Groot"],["plank04","Plankje °04"],["ns02","°02 hangend"]]], ["nightstand_left","Links",[[true,"Ja"],[false,"Nee"]]], ["nightstand_right","Rechts",[[true,"Ja"],[false,"Nee"]]]]],
 ["Lades", [["drawers","Positie",[["none","Geen"],["front","Voeteneinde"],["side","Zijkant"]]], ["drawer_side","Zijkant",[["front_left","Voor · hoofd"],["front_right","Voor · voet"],["back_left","Achter · hoofd"],["back_right","Achter · voet"]]]]],
];
root.innerHTML = `<style>
 .b4 {font-family:-apple-system,BlinkMacSystemFont,sans-serif;font-size:12px;color:#e5e7eb;display:flex;flex-direction:column;gap:10px}
 .b4c {background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.1);border-radius:8px;padding:10px;display:flex;flex-direction:column;gap:6px}
 .b4t {font-size:11px;font-weight:700;text-transform:uppercase;letter-spacing:.06em;color:#9ca3af}
 .b4r {display:flex;align-items:center;gap:8px} .b4r label{flex:0 0 70px;color:#d1d5db}
 .b4s {display:grid;grid-template-columns:repeat(auto-fit,minmax(58px,1fr));gap:4px;flex:1}
 .b4b {background:rgba(255,255,255,.06);border:1px solid rgba(255,255,255,.12);color:#d1d5db;padding:6px;border-radius:6px;cursor:pointer;font-size:11px;text-align:center}
 .b4b.on {background:#3b82f6;border-color:#60a5fa;color:#fff;font-weight:600}
</style><div class="b4">` + G.map(([t, rows]) => `<div class="b4c"><div class="b4t">${t}</div>` + rows.map(([k, lab, opts]) =>
 `<div class="b4r" data-row="${k}">${lab ? `<label>${lab}</label>` : ""}<div class="b4s">` + opts.map(([v, l]) =>
 `<div class="b4b" data-k="${k}" data-v='${JSON.stringify(v)}'>${l}</div>`).join("") + `</div></div>`).join("") + `</div>`).join("") + `</div>`;
function paint() {
  root.querySelectorAll('.b4b').forEach(b => b.classList.toggle('on', JSON.stringify(cfg[b.dataset.k]) === b.dataset.v));
  const show = (k, on) => { const r = root.querySelector(`[data-row="${k}"]`); if (r) r.style.display = on ? '' : 'none'; };
  show('lamp_side', cfg.lamp !== 'none'); show('nightstand_left', cfg.nightstand !== 'none'); show('nightstand_right', cfg.nightstand !== 'none');
  show('drawer_side', cfg.drawers === 'side');
}
root.querySelectorAll('.b4b').forEach(b => b.addEventListener('click', () => { cfg[b.dataset.k] = JSON.parse(b.dataset.v); paint(); Promise.resolve(set(Object.assign({}, cfg))).catch(e => console.error(e)); }));
paint();
'''

PAGE_UI = r'''
root.innerHTML = `<div style="padding:10px;box-sizing:border-box">
  <div style="font-family:-apple-system,sans-serif;margin-bottom:10px">
    <div style="font-size:15px;font-weight:700;color:#f9fafb">Bedframe °04</div>
    <div style="font-size:11px;color:#9ca3af">Overgezet uit Grasshopper · 160/180 × 200/210 · lattenbodem 20–50 cm</div>
  </div><div data-mount-bed></div></div>`;
Raven.mount('bed04_config', root.querySelector('[data-mount-bed]'));
'''

DOC = Rhino.RhinoDoc.ActiveDoc  # niet sc.doc: die kan naar een headless document wijzen
DEFAULT_CONFIG = None
exec(RULES_SOURCE)  # levert DEFAULT_CONFIG, layout, deform

# Oude live-script nodes (bv. modulair bed) in dit document uitschakelen, zodat alleen Bedframe 04 draait
for k in list(DOC.Strings.GetEntryNames(SECTION) or []):
    if k.startswith("node:") and not k[5:].startswith("b4f00001"):
        try:
            d = json.loads(DOC.Strings.GetValue(SECTION, k)); d["enabled"] = False
            DOC.Strings.SetString(SECTION, k, json.dumps(d))
        except Exception:
            pass

merged = dict(DEFAULT_CONFIG)
cfg_file = os.path.join(HERE, "bf04_config.json")
old = DOC.Strings.GetValue(SECTION, "parameter:bed04_config")
if old:
    try: merged.update(json.loads(old))
    except Exception: pass
if os.path.exists(cfg_file):
    merged.update(json.load(open(cfg_file)))
DOC.Strings.SetString(SECTION, "parameter:bed04_config", json.dumps(merged))
DOC.Strings.SetString(SECTION, "parameter-ui:bed04_config", CONFIG_UI)
DOC.Strings.SetString(SECTION, "parameter-ui:$page", PAGE_UI)

prefix = "LIB_PATHS = %r\n" % LIB_PATHS
for nid, name, out, layers in NODES:
    src = RULES_SOURCE + prefix + GEO_SOURCE + "\n%s = geo(%r)\n" % (out, layers)
    DOC.Strings.SetString(SECTION, "node:" + nid, json.dumps({
        "name": name, "language": "python", "execution": "background", "source": src,
        "enabled": True, "inputs": ["bed04_config"], "outputs": [out]}))
DOC.Strings.SetString(SECTION, "node:" + NODE_STYLE_ID, json.dumps({
    "name": "Bedframe 04 — Kleuren & materialen", "language": "python", "execution": "rhino", "source": STYLE_SOURCE,
    "enabled": True, "inputs": ["bed04_config"], "outputs": ["style_applied"]}))
print("Bedframe 04 Live Script geregistreerd. Bibliotheek:", [p for p in LIB_PATHS if os.path.exists(p)][:1])
