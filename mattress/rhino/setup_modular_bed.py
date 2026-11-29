#! python3
import json
import scriptcontext as sc
import Rhino
import System

SECTION = "Raven.LiveScripts"

# Stable GUIDs for our Live Script nodes
NODE_LAYOUT_ID   = "a1b2c3d4-1111-4000-8000-000000000001"
NODE_JOINTS_ID   = "a1b2c3d4-2222-4000-8000-000000000002"
NODE_TUBES_ID    = "a1b2c3d4-3333-4000-8000-000000000003"
NODE_ADDONS_ID   = "a1b2c3d4-4444-4000-8000-000000000004"
NODE_SLATS_ID    = "a1b2c3d4-5555-4000-8000-000000000005"
NODE_MATTRESS_ID = "a1b2c3d4-6666-4000-8000-000000000006"
NODE_STYLE_ID    = "a1b2c3d4-7777-4000-8000-000000000007"
NODE_DRAWERS_ID  = "a1b2c3d4-8888-4000-8000-000000000008"
NODE_LIGHTING_ID      = "a1b2c3d4-9999-4000-8000-000000000009"
NODE_CURTAINS_ID      = "a1b2c3d4-aaaa-4000-8000-000000000010"
NODE_MATTRESS_SIDE_ID = "a1b2c3d4-bbbb-4000-8000-000000000011"

DEFAULT_CONFIG = {
    "concept": "bunk",           # bunk | loft | cabin | single
    "size": "90x200",            # breedte 80|90|120|140|160|180|200 x lengte 200|210|220 (cm); >=140 breed -> middenligger + middenpoot
    "height": 2000,              # 2000 | 2450
    "lower_bed_height": 350,     # 200..550 mm (default 35 cm)
    "headboard": False,          # optional headboard on single/canopy bed (default off = clean platform)
    "headboard_height": 1050,    # 700..1400 mm floor-to-top (default 105 cm)
    "headboard_material": "wood", # wood | steel (stalen plaat in framekleur)
    "footbench": False,          # enkel bed: voetenbankje (frame loopt door aan voeteneinde + plaat ertussen)
    "footbench_depth": 400,      # 300..600 mm (hart-op-hart)
    "canopy": False,             # optional canopy (hemelbed) frame on single bed
    "tube_shape": "square",      # square | round
    "tube_size": 50,             # 40 | 50 | 60
    "wall_thickness": 3.0,       # mm
    "corner_radius": 5.0,        # mm (for square tubes)
    "node_arm_factor": 1.25,     # compact sleeve length / tube_size (matches reference)
    "node_fillet_radius": 0.0,   # 0 = crisp exact tube intersection; >0 = rolling-ball fillet
    "node_spigot_len": 50.0,     # mm insert sleeve into hollow tube
    "node_tolerance": 0.3,       # mm 3D-print slip-fit clearance per side
    "node_lock_mode": "blind_tap", # blind_tap (M6) | through_bolt (M8) | grub_lock (M6)
    "node_panel_mounts": True,   # integrated hidden M5 panel mounting tabs in inner 90-deg corners
    "node_cable_channel": 10.0,  # mm centraal kabelkanaal door verbinders (0 = massief)
    "node_crush_ribs": True,     # crush ribs op de insteekpen voor spelingsvrije klemming
    "node_explode": 0.0,         # mm visual explode offset to inspect spigots
    "show_node_showcase": True,  # show unique 3D-print nodes beside bed
    "show_tube_showcase": False, # show all cut tubes laid out neatly beside bed
    "show_slat_showcase": False, # show all wooden slats laid out neatly beside bed
    "show_panel_showcase": False,# show active wood panels laid flat beside bed
    "ladder_pos": "front-right", # front-right | front-left | none
    "ladder_width": 440,         # mm
    "guardrail": "front",        # front | both | none
    "guardrail_height": 340,     # mm
    "slat_count": 18,            # 14..28
    "panel_back": False,
    "panel_left": False,
    "panel_right": False,
    "panel_roof": False,
    "floor_end_bars": True,      # bottom crossbars at head & foot ends; if False, legs end on floor with protective foot caps
    "curtain_lower": False,      # fabric curtain on lower cabin/bunk opening
    "curtain_upper": False,      # fabric curtain on upper cabin opening
    "curtain_open": 35,          # 0 (closed) .. 100 (fully open) %
    "curtain_color": "#E6DFD3",  # natural linen | sage | terracotta | taupe
    "drawers": False,
    "drawer_count": 2,           # 2 | 3
    "drawer_material": "steel",  # steel | wood
    "drawers_front": True,       # lades aan de voorkant (y = 0)
    "drawers_back": False,       # 2-persoonsbed (enkel bed >= 140 breed): ook lades aan de achterkant
    "drawer_count_back": 2,      # 2 | 3 lades aan de achterkant
    "nightstands": False,
    "mattress": False,
    "mattress_model": "01",      # "01" (26cm) | "02" (22cm)
    "light_head_low": False,     # reading spot at lower headboard post
    "light_head_high": False,    # reading spot at upper headboard post
    "light_foot_low": False,     # reading spot at lower footboard post
    "light_desk": False,         # reading/task spot at desk
    "light_under_double": False, # dual reading spots for 140x200 double bed under loft
    "light_under_bunk": False,   # downward spots mounted under upper bunk rail
    "ambient_light": False,      # laser-cut diffuse light slots in long vertical posts
    "ambient_under_bunk": False, # laser-cut ambient slot along underside of upper/lower bunk rail
    "ambient_upper_rail": False, # laser-cut ambient slot inside upper back guardrail/roof rail
    "desk_mode": "none",         # none | under | side
    "under_double_bed": False,   # 140x200 tubular double bed placed 90° perpendicular under loft bed
    "double_bed_angle": 90,      # fixed 90 degrees (perpendicular)
    "frame_color": "#343536",
    "node_finish": "match",      # match | metal | brass (default: match frame color)
    "wood_material": "birch"     # birch | oak | walnut | white
}

# ---------------------------------------------------------------------------
# NODE 1: Layout Graph & Live BOM (pure Python, background)
# ---------------------------------------------------------------------------
LAYOUT_SOURCE = r'''
import math

cfg = dict(bed_config or {})

concept = str(cfg.get("concept", "bunk"))
size_str = str(cfg.get("size", "90x200"))
parts = size_str.lower().split("x")
W_mat = float(parts[0]) * 10.0 if len(parts) == 2 else 900.0
L_mat = float(parts[1]) * 10.0 if len(parts) == 2 else 2000.0
S_pre = float(cfg.get("tube_size", 50.0))
# Binnenmaat = matrasmaat; buitenmaat frame = matras + 2x kokermaat (90x200 + 50 mm koker -> 100 x 210 cm, 40 mm -> 98 x 208 cm)
W_in = W_mat
L_in = L_mat

has_headboard = bool(cfg.get("headboard", False)) and (concept == "single")
headboard_h = max(700.0, min(float(cfg.get("headboard_height", 1050.0)), 1400.0))
has_canopy = bool(cfg.get("canopy", False)) and (concept == "single")
headboard_mat = str(cfg.get("headboard_material", "wood"))
if headboard_mat not in ("wood", "steel"):
    headboard_mat = "wood"
has_footbench = bool(cfg.get("footbench", False)) and (concept == "single")
fb_depth = max(300.0, min(float(cfg.get("footbench_depth", 400.0)), 600.0))
# Vanaf 140 cm breed: altijd een middenligger (binnenkoker) onder de lattenbodem + een middenpoot naar de vloer
center_support = W_mat >= 1400.0
# Hoofdeinde = kant van het matras-logo (x = L_c); voeteneinde = x = 0
layout_warnings = []

H_total = float(cfg.get("height", 2000.0))
if H_total < 500.0:
    H_total *= 10.0  # safety: convert cm to mm if ever passed in cm
if concept == "single" and not has_canopy:
    H_total = headboard_h if has_headboard else 850.0

S = float(cfg.get("tube_size", 50.0))
shape = str(cfg.get("tube_shape", "square"))
wall = max(1.0, min(float(cfg.get("wall_thickness", 3.0)), S * 0.25))
r_corner = min(float(cfg.get("corner_radius", 5.0)), S * 0.45)
arm_factor = max(1.05, min(float(cfg.get("node_arm_factor", 1.25)), 2.2))
arm_len = S * arm_factor
fillet_r = max(0.0, min(float(cfg.get("node_fillet_radius", 0.0)), S * 0.35))
spigot_len = max(15.0, min(float(cfg.get("node_spigot_len", 50.0)), 120.0))
tol = max(0.0, min(float(cfg.get("node_tolerance", 0.3)), 1.5))
explode = max(0.0, min(float(cfg.get("node_explode", 0.0)), 150.0))

ladder_pos = str(cfg.get("ladder_pos", "front-right"))
if concept == "single":
    ladder_pos = "none"
ladder_w = max(340.0, min(float(cfg.get("ladder_width", 440.0)), L_in * 0.35))

guardrail = str(cfg.get("guardrail", "front"))
if concept == "single":
    guardrail = "none"
guard_h = max(220.0, min(float(cfg.get("guardrail_height", 340.0)), 500.0))

# Automatic slat count based on 69mm slat width & ~66mm gap (adapts to 200/210cm length!)
slat_w = 69.0
slat_t = 19.0
target_gap = 66.0
slat_span = L_in - 2.0 * target_gap
slat_count = max(8, int(round((slat_span + target_gap) / (slat_w + target_gap))))
actual_gap = round((L_in - slat_count * slat_w) / float(slat_count + 1), 1)
has_drawers = bool(cfg.get("drawers", False)) and concept in ("bunk", "cabin", "single")
drawer_count = max(2, min(int(cfg.get("drawer_count", 2)), 3))
drawer_material = str(cfg.get("drawer_material", "steel"))
drawers_front = bool(cfg.get("drawers_front", True))
drawer_count_back = max(2, min(int(cfg.get("drawer_count_back", 2)), 3))
# Lades aan de achterkant alleen bij een vrijstaand 2-persoonsbed (enkel concept, >= 140 breed: middenpoot)
drawers_back = bool(cfg.get("drawers_back", False)) and concept == "single" and W_mat >= 1400.0
if has_drawers and not (drawers_front or drawers_back):
    drawers_front = True
has_nightstands = bool(cfg.get("nightstands", False))
has_mattress = bool(cfg.get("mattress", False))
mattress_model = str(cfg.get("mattress_model", "01"))
mattress_height = 220.0 if mattress_model == "02" else 260.0
light_head_low = bool(cfg.get("light_head_low", False))
light_head_high = bool(cfg.get("light_head_high", False))
light_foot_low = bool(cfg.get("light_foot_low", False))
light_desk = bool(cfg.get("light_desk", False))
light_under_double = bool(cfg.get("light_under_double", False))
light_under_bunk = bool(cfg.get("light_under_bunk", False))
has_ambient = bool(cfg.get("ambient_light", False))
has_ambient_under = bool(cfg.get("ambient_under_bunk", False))
has_ambient_upper_rail = bool(cfg.get("ambient_upper_rail", False))
desk_mode = str(cfg.get("desk_mode", "none"))
if desk_mode == "under" and concept != "loft":
    desk_mode = "side"
if has_footbench and desk_mode == "side":
    desk_mode = "none"  # voetenbankje en zij-bureau zitten allebei aan het voeteneinde
# Strict mutual exclusion: double bed underneath is ONLY allowed in loft mode (no lower bunk!), always 90° perpendicular
has_under_double = bool(cfg.get("under_double_bed", False)) and (concept == "loft")
double_bed_angle = 90.0

# Panels: auto-on in cabin unless explicitly overridden? Use explicit flags synced in UI,
# but if concept == cabin and all false, we still honor the flags.
p_back = bool(cfg.get("panel_back", False))
p_left = bool(cfg.get("panel_left", False))
p_right = bool(cfg.get("panel_right", False))
p_roof = bool(cfg.get("panel_roof", False))
floor_end_bars = bool(cfg.get("floor_end_bars", True))

curtain_lower = bool(cfg.get("curtain_lower", False)) and concept in ("cabin", "bunk")
curtain_upper = bool(cfg.get("curtain_upper", False)) and (concept == "cabin")
curtain_open = max(0.0, min(float(cfg.get("curtain_open", 35.0)), 100.0))

# Centerline coordinates
# X along bed length, Y along bed width (0 = front, W_c = back), Z up (bottom rests on Z=0)
L_c = L_in + S
W_c = W_in + S

z_foot = (S * 0.5) if floor_end_bars else 0.0
z_low = max(200.0, min(float(cfg.get("lower_bed_height", 350.0)), 550.0))
z_head = (headboard_h - S * 0.5) if has_headboard else None

if concept == "single":
    z_top = (H_total - S * 0.5) if has_canopy else (z_head if has_headboard else z_low)
    z_high = None
    z_guard = None
elif concept == "cabin":
    z_top = H_total - S * 0.5
    # Generous upper cabin headroom (1120mm at 245cm height, ~875mm at 200cm height)
    z_high = min(z_top - 960.0, max(z_low + 820.0, z_low + (z_top - z_low) * 0.46))
    if z_high < z_low + 750.0:
        z_high = z_low + 750.0
    z_guard = z_high + guard_h
elif concept == "loft":
    z_top = H_total - S * 0.5
    z_high = z_top - guard_h
    z_guard = z_top
else:  # bunk
    z_top = H_total - S * 0.5
    z_high = z_top - guard_h
    z_guard = z_top

# Helper to register axis-aligned structural segments
# We collect raw segments as ((x1,y1,z1), (x2,y2,z2), role), then split at all T/cross intersections!
raw_segs = []

def add_seg(p1, p2, role="frame"):
    if abs(p1[0]-p2[0]) + abs(p1[1]-p2[1]) + abs(p1[2]-p2[2]) < 1.0:
        return
    raw_segs.append((
        (round(p1[0], 2), round(p1[1], 2), round(p1[2], 2)),
        (round(p2[0], 2), round(p2[1], 2), round(p2[2], 2)),
        role
    ))

# 1. Four main corner posts
for x in (0.0, L_c):
    for y in (0.0, W_c):
        if concept == "single":
            if has_canopy:
                zt = z_top
            elif has_headboard and x == L_c:
                zt = z_head  # hoofdbord aan het hoofdeinde (x = L_c, kant van het matras-logo)
            else:
                zt = z_low  # clean platform height flush with slats (no footboard!)
        else:
            zt = z_top
        add_seg((x, y, z_foot), (x, y, zt), "post")

# 2. Optional bottom foot runners (left & right ends, resting on floor)
if floor_end_bars:
    add_seg((0.0, 0.0, z_foot), (0.0, W_c, z_foot), "foot")
    add_seg((L_c, 0.0, z_foot), (L_c, W_c, z_foot), "foot")

# 3. Lower level rails
if concept in ("bunk", "cabin", "single"):
    # Full 4-sided lower bed perimeter
    add_seg((0.0, 0.0, z_low), (L_c, 0.0, z_low), "lower_rail")
    add_seg((0.0, W_c, z_low), (L_c, W_c, z_low), "lower_rail")
    add_seg((0.0, 0.0, z_low), (0.0, W_c, z_low), "lower_rail")
    add_seg((L_c, 0.0, z_low), (L_c, W_c, z_low), "lower_rail")
    if concept == "single":
        if has_headboard:
            # Optional headboard top bar at 105cm floor-to-top (works standalone AND inside canopy!)
            add_seg((L_c, 0.0, z_head), (L_c, W_c, z_head), "headboard")
        if has_canopy:
            # Full 4-sided canopy (hemelbed) top perimeter at z_top (200 or 245cm)
            add_seg((0.0, 0.0, z_top), (L_c, 0.0, z_top), "canopy_rail")
            add_seg((0.0, W_c, z_top), (L_c, W_c, z_top), "canopy_rail")
            add_seg((0.0, 0.0, z_top), (0.0, W_c, z_top), "canopy_rail")
            add_seg((L_c, 0.0, z_top), (L_c, W_c, z_top), "canopy_rail")
        if has_footbench:
            # Voetenbankje: zijliggers lopen door aan het voeteneinde (x = 0 -> -fb_depth), plaat ertussen
            xb = -fb_depth
            add_seg((0.0, 0.0, z_low), (xb, 0.0, z_low), "bench_rail")
            add_seg((0.0, W_c, z_low), (xb, W_c, z_low), "bench_rail")
            add_seg((xb, 0.0, z_low), (xb, W_c, z_low), "bench_rail")
            add_seg((xb, 0.0, z_foot), (xb, 0.0, z_low), "bench_post")
            add_seg((xb, W_c, z_foot), (xb, W_c, z_low), "bench_post")
            if floor_end_bars:
                add_seg((xb, 0.0, z_foot), (xb, W_c, z_foot), "foot")
else:
    # Loft bed: lower stability bars on left, back, right (front open!)
    # If diagonal double bed is placed underneath, keep the back & left lower bar clear at z_low so bed slides cleanly under!
    if not has_under_double:
        add_seg((0.0, W_c, z_low), (L_c, W_c, z_low), "brace")
        add_seg((0.0, 0.0, z_low), (0.0, W_c, z_low), "brace")
    add_seg((L_c, 0.0, z_low), (L_c, W_c, z_low), "brace")
    if desk_mode == "under":
        z_desk = 740.0
        add_seg((0.0, 0.0, z_desk), (0.0, W_c, z_desk), "desk_rail")
        add_seg((L_c, 0.0, z_desk), (L_c, W_c, z_desk), "desk_rail")
        add_seg((0.0, W_c, z_desk), (L_c, W_c, z_desk), "desk_rail")

# Modular Side Desk frame (attached to head end x = -680..0, works on ALL concepts!)
if desk_mode == "side":
    z_desk = 740.0
    x_d = -680.0
    # Two outer desk legs + optional floor runner
    add_seg((x_d, 0.0, z_foot), (x_d, 0.0, z_desk), "desk_post")
    add_seg((x_d, W_c, z_foot), (x_d, W_c, z_desk), "desk_post")
    if floor_end_bars:
        add_seg((x_d, 0.0, z_foot), (x_d, W_c, z_foot), "desk_foot")
    # Desk top support perimeter connecting to bed posts at x=0
    add_seg((x_d, 0.0, z_desk), (0.0, 0.0, z_desk), "desk_rail")
    add_seg((x_d, W_c, z_desk), (0.0, W_c, z_desk), "desk_rail")
    add_seg((x_d, 0.0, z_desk), (x_d, W_c, z_desk), "desk_rail")
    add_seg((0.0, 0.0, z_desk), (0.0, W_c, z_desk), "desk_rail")

# 4. Upper bed deck (bunk, loft, cabin)
if z_high is not None:
    add_seg((0.0, 0.0, z_high), (L_c, 0.0, z_high), "upper_rail")
    add_seg((0.0, W_c, z_high), (L_c, W_c, z_high), "upper_rail")
    add_seg((0.0, 0.0, z_high), (0.0, W_c, z_high), "upper_rail")
    add_seg((L_c, 0.0, z_high), (L_c, W_c, z_high), "upper_rail")

# 4b. Middenligger + middenpoot vanaf 140 cm breed (op elk bed-niveau; poot alleen onder het onderste bed)
deck_levels = []
if concept in ("bunk", "cabin", "single"):
    deck_levels.append(z_low)
if z_high is not None:
    deck_levels.append(float(z_high))
if center_support:
    y_mid = round(W_c * 0.5, 2)
    for zd in deck_levels:
        x_start = -fb_depth if (has_footbench and zd == z_low) else 0.0
        add_seg((x_start, y_mid, zd), (L_c, y_mid, zd), "center_rail")
    if concept in ("bunk", "cabin", "single"):
        add_seg((round(L_c * 0.5, 2), y_mid, 0.0), (round(L_c * 0.5, 2), y_mid, z_low), "center_leg")

# 5. Top roof perimeter (for cabin or standard top guardrail ends/back)
if concept == "cabin":
    # Full top roof perimeter at z_top
    add_seg((0.0, 0.0, z_top), (L_c, 0.0, z_top), "roof_rail")
    add_seg((0.0, W_c, z_top), (L_c, W_c, z_top), "roof_rail")
    add_seg((0.0, 0.0, z_top), (0.0, W_c, z_top), "roof_rail")
    add_seg((L_c, 0.0, z_top), (L_c, W_c, z_top), "roof_rail")
elif z_guard is not None:
    # End guardrails and back guardrail at z_guard (= z_top)
    add_seg((0.0, W_c, z_guard), (L_c, W_c, z_guard), "guardrail")
    add_seg((0.0, 0.0, z_guard), (0.0, W_c, z_guard), "guardrail")
    add_seg((L_c, 0.0, z_guard), (L_c, W_c, z_guard), "guardrail")

# 6. Ladder (1 welded unit: stiles + rungs welded directly, connectors ONLY where ladder meets bed frame!)
ladder_x1 = None
ladder_x2 = None
welded_rungs = []
if ladder_pos == "front-right" and z_high is not None:
    ladder_x1 = L_c - ladder_w
    ladder_x2 = L_c
    # Ladder inner stile from bottom (z_foot in loft, z_low in bunk/cabin) to z_high
    z_lad_bot = z_foot if concept == "loft" else z_low
    add_seg((ladder_x1, 0.0, z_lad_bot), (ladder_x1, 0.0, z_high), "ladder_stile")
    # In loft mode, weld bottom tie rung to front-right post at z_low (no extra connectors!)
    if concept == "loft":
        welded_rungs.append(((ladder_x1, 0.0, z_low), (ladder_x2, 0.0, z_low)))
    # Ladder rungs evenly spaced — welded directly between inner stile and corner post (no 3D-print nodes!)
    z_rung_start = z_low + 260.0
    z_rung_end = z_high - 240.0
    n_rungs = max(2, int(round((z_rung_end - z_rung_start) / 280.0)) + 1)
    for i in range(n_rungs):
        t = float(i) / max(1, n_rungs - 1) if n_rungs > 1 else 0.5
        zr = round(z_rung_start + t * (z_rung_end - z_rung_start), 2)
        welded_rungs.append(((ladder_x1, 0.0, zr), (ladder_x2, 0.0, zr)))
elif ladder_pos == "front-left" and z_high is not None:
    ladder_x1 = 0.0
    ladder_x2 = ladder_w
    z_lad_bot = z_foot if concept == "loft" else z_low
    add_seg((ladder_x2, 0.0, z_lad_bot), (ladder_x2, 0.0, z_high), "ladder_stile")
    if concept == "loft":
        welded_rungs.append(((ladder_x1, 0.0, z_low), (ladder_x2, 0.0, z_low)))
    z_rung_start = z_low + 260.0
    z_rung_end = z_high - 240.0
    n_rungs = max(2, int(round((z_rung_end - z_rung_start) / 280.0)) + 1)
    for i in range(n_rungs):
        t = float(i) / max(1, n_rungs - 1) if n_rungs > 1 else 0.5
        zr = round(z_rung_start + t * (z_rung_end - z_rung_start), 2)
        welded_rungs.append(((ladder_x1, 0.0, zr), (ladder_x2, 0.0, zr)))

# 6b. 140x200 Perpendicular (90°) Double Bed under Loft — built with the EXACT same hollow tubes,
# 3D-print metal connectors, center support beam, center leg, and integrated flush slats!
db_info = None
if has_under_double:
    db_W_in = 1400.0
    db_L_in = 2000.0
    db_W_c = db_W_in + S
    db_L_c = db_L_in + S
    z_db = z_low
    bay_x0 = ladder_w if ladder_pos == "front-left" else 0.0
    bay_x1 = (L_c - ladder_w) if ladder_pos == "front-right" else L_c
    cx_db = (bay_x0 + bay_x1) * 0.5
    db_x0 = round(cx_db - db_W_c * 0.5, 2)
    db_x1 = round(cx_db + db_W_c * 0.5, 2)
    db_xm = round(cx_db, 2)
    db_y1 = round(W_c - S - 25.0, 2)        # head end tucked cleanly under loft bed
    db_y0 = round(db_y1 - db_L_c, 2)        # foot end extends perpendicular forward
    db_ym = round((db_y0 + db_y1) * 0.5, 2) # center point for center leg

    # 4 corner legs (z_foot .. z_db)
    for lx in (db_x0, db_x1):
        for ly in (db_y0, db_y1):
            add_seg((lx, ly, z_foot), (lx, ly, z_db), "db_post")
    # 2 side rails along Y (slat pockets cut here!)
    add_seg((db_x0, db_y0, z_db), (db_x0, db_y1, z_db), "db_side_rail")
    add_seg((db_x1, db_y0, z_db), (db_x1, db_y1, z_db), "db_side_rail")
    # 2 end rails along X
    add_seg((db_x0, db_y0, z_db), (db_x1, db_y0, z_db), "db_end_rail")
    add_seg((db_x0, db_y1, z_db), (db_x1, db_y1, z_db), "db_end_rail")
    # Center longitudinal support beam along Y + center support leg to floor!
    add_seg((db_xm, db_y0, z_db), (db_xm, db_y1, z_db), "db_center_rail")
    add_seg((db_xm, db_ym, z_foot), (db_xm, db_ym, z_db), "db_center_leg")

    db_slat_span = db_L_in - 2.0 * target_gap
    db_slat_count = max(8, int(round((db_slat_span + target_gap) / (slat_w + target_gap))))
    db_slat_gap = round((db_L_in - db_slat_count * slat_w) / float(db_slat_count + 1), 1)
    db_info = {
        "x0": db_x0, "x1": db_x1, "xm": db_xm,
        "y0": db_y0, "y1": db_y1, "ym": db_ym,
        "z_db": z_db, "W_in": db_W_in, "L_in": db_L_in,
        "slat_count": db_slat_count, "slat_gap": db_slat_gap
    }

# Front guardrail (leaves opening above ladder)
if z_guard is not None and guardrail in ("front", "both"):
    if ladder_pos == "front-right":
        gx_end = ladder_x1
        add_seg((0.0, 0.0, z_guard), (gx_end, 0.0, z_guard), "guardrail")
        add_seg((gx_end, 0.0, z_high), (gx_end, 0.0, z_guard), "guardrail_post")
    elif ladder_pos == "front-left":
        gx_start = ladder_x2
        add_seg((gx_start, 0.0, z_guard), (L_c, 0.0, z_guard), "guardrail")
        add_seg((gx_start, 0.0, z_high), (gx_start, 0.0, z_guard), "guardrail_post")
    else:
        add_seg((0.0, 0.0, z_guard), (L_c, 0.0, z_guard), "guardrail")

# ---------------------------------------------------------------------------
# Split raw segments at every junction point so graph is clean
# ---------------------------------------------------------------------------
# Collect all endpoints as candidate split vertices
cand_pts = set()
for p1, p2, _ in raw_segs:
    cand_pts.add(p1)
    cand_pts.add(p2)

# Also find any axis-aligned segment intersections (crossings)
def seg_axis(p1, p2):
    if abs(p1[0] - p2[0]) > 0.5:
        return 0
    if abs(p1[1] - p2[1]) > 0.5:
        return 1
    return 2

for i in range(len(raw_segs)):
    a1, a2, _ = raw_segs[i]
    ax_a = seg_axis(a1, a2)
    for j in range(i + 1, len(raw_segs)):
        b1, b2, _ = raw_segs[j]
        ax_b = seg_axis(b1, b2)
        if ax_a == ax_b:
            continue
        ax_c = 3 - ax_a - ax_b
        if abs(a1[ax_c] - b1[ax_c]) > 0.5:
            continue
        # Check if b1[ax_a] lies on a's range and a1[ax_b] lies on b's range
        va = b1[ax_a]
        vb = a1[ax_b]
        if min(a1[ax_a], a2[ax_a]) - 0.5 <= va <= max(a1[ax_a], a2[ax_a]) + 0.5:
            if min(b1[ax_b], b2[ax_b]) - 0.5 <= vb <= max(b1[ax_b], b2[ax_b]) + 0.5:
                pt = [0.0, 0.0, 0.0]
                pt[ax_a] = round(va, 2)
                pt[ax_b] = round(vb, 2)
                pt[ax_c] = round(a1[ax_c], 2)
                cand_pts.add(tuple(pt))

# Split each segment by any candidate point strictly inside it
final_edges = []
seen_edges = set()

for p1, p2, role in raw_segs:
    ax = seg_axis(p1, p2)
    o1 = (ax + 1) % 3
    o2 = (ax + 2) % 3
    lo = min(p1[ax], p2[ax])
    hi = max(p1[ax], p2[ax])
    cuts = [lo, hi]
    for pt in cand_pts:
        if abs(pt[o1] - p1[o1]) < 0.5 and abs(pt[o2] - p1[o2]) < 0.5:
            if lo + 1.0 < pt[ax] < hi - 1.0:
                cuts.append(pt[ax])
    cuts = sorted(set(round(c, 2) for c in cuts))
    for k in range(len(cuts) - 1):
        q1 = list(p1); q1[ax] = cuts[k]
        q2 = list(p1); q2[ax] = cuts[k + 1]
        t1 = tuple(q1); t2 = tuple(q2)
        ekey = (t1, t2) if t1 < t2 else (t2, t1)
        if ekey not in seen_edges:
            seen_edges.add(ekey)
            final_edges.append((t1, t2, role))

# Build node adjacency map
DIR_NAMES = {
    (1, 0, 0): "+X", (-1, 0, 0): "-X",
    (0, 1, 0): "+Y", (0, -1, 0): "-Y",
    (0, 0, 1): "+Z", (0, 0, -1): "-Z",
}

node_dirs = {}
for p1, p2, _ in final_edges:
    dx = p2[0] - p1[0]; dy = p2[1] - p1[1]; dz = p2[2] - p1[2]
    L = math.sqrt(dx*dx + dy*dy + dz*dz)
    if L < 1.0:
        continue
    ux = int(round(dx / L)); uy = int(round(dy / L)); uz = int(round(dz / L))
    d1 = DIR_NAMES[(ux, uy, uz)]
    d2 = DIR_NAMES[(-ux, -uy, -uz)]
    node_dirs.setdefault(p1, set()).add(d1)
    node_dirs.setdefault(p2, set()).add(d2)

# 24 proper 3D rotations of the cube (SO(3) octahedral group)
# Each rotation is a 3x3 integer matrix with det = +1
def _gen_cube_rotations():
    rots = []
    axes = [(1,0,0), (-1,0,0), (0,1,0), (0,-1,0), (0,0,1), (0,0,-1)]
    for rx in axes:
        for ry in axes:
            if rx[0]*ry[0] + rx[1]*ry[1] + rx[2]*ry[2] != 0:
                continue
            rz = (
                rx[1]*ry[2] - rx[2]*ry[1],
                rx[2]*ry[0] - rx[0]*ry[2],
                rx[0]*ry[1] - rx[1]*ry[0],
            )
            rots.append((rx, ry, rz))
    return rots

CUBE_ROTS = _gen_cube_rotations()
NAME_TO_VEC = {v: k for k, v in DIR_NAMES.items()}

def canonicalize_dirs(dirs):
    """Find lexicographically smallest canonical direction set under SO(3) cube rotations,
    and return (canon_dirs, rot_matrix_from_canon_to_world, friendly_label)."""
    vecs = [NAME_TO_VEC[d] for d in dirs]
    best_key = None
    best_rot = None
    for R in CUBE_ROTS:
        # Map world vec v -> canon vec = R^T * v, so world = R * canon
        c_names = []
        for vx, vy, vz in vecs:
            cx = R[0][0]*vx + R[1][0]*vy + R[2][0]*vz
            cy = R[0][1]*vx + R[1][1]*vy + R[2][1]*vz
            cz = R[0][2]*vx + R[1][2]*vy + R[2][2]*vz
            c_names.append(DIR_NAMES[(cx, cy, cz)])
        c_sorted = tuple(sorted(c_names))
        if best_key is None or c_sorted < best_key:
            best_key = c_sorted
            best_rot = R
    n = len(best_key)
    s = set(best_key)
    opp_pairs = sum(1 for a, b in (("+X","-X"),("+Y","-Y"),("+Z","-Z")) if a in s and b in s)
    if n == 2:
        label = "2-weg Recht" if opp_pairs == 1 else "2-weg Hoek (L)"
    elif n == 3:
        label = "3-weg T-stuk" if opp_pairs == 1 else "3-weg Hoek (XYZ)"
    elif n == 4:
        label = "4-weg Kruis" if opp_pairs == 2 else "4-weg Hoek+Stijl"
    elif n == 5:
        label = "5-weg Knoop"
    else:
        label = f"{n}-weg Knoop"
    return list(best_key), best_rot, label

# Only junctions with >= 2 branches get a 3D-printed metal node!
# Single-branch vertical leg ends resting on the floor get protective foot caps!
nodes_list = []
foot_caps = []
foot_cap_set = set()
node_lookup = {}
type_counts = {}
type_labels = {}
type_canon_dirs = {}

for pos, dset in sorted(node_dirs.items()):
    dirs = sorted(dset)
    if len(dirs) >= 2:
        c_dirs, rot_m, label = canonicalize_dirs(dirs)
        tkey = "_".join(c_dirs)
        node_lookup[pos] = True
        nodes_list.append({
            "pos": list(pos),
            "dirs": dirs,
            "canon_dirs": c_dirs,
            "rot": [list(row) for row in rot_m],
            "type_key": tkey,
            "label": label
        })
        type_counts[tkey] = type_counts.get(tkey, 0) + 1
        type_labels[tkey] = label
        type_canon_dirs[tkey] = c_dirs
    else:
        node_lookup[pos] = False
        if len(dirs) == 1 and dirs[0] == "+Z" and pos[2] <= (S * 0.5) + 1.0:
            foot_cap_set.add(pos)
            foot_caps.append([pos[0], pos[1], pos[2]])

# Compute cut tube segments (shortened at each end that meets a node by arm_len + 0.5mm subtle reveal gap,
# or at a free floor leg end by cap_h + 0.5mm for the protective floor cap!)
joint_gap = 0.5
foot_cap_h = 12.0
tubes_list = []
total_tube_mm = 0.0
for p1, p2, role in final_edges:
    dx = p2[0] - p1[0]; dy = p2[1] - p1[1]; dz = p2[2] - p1[2]
    L = math.sqrt(dx*dx + dy*dy + dz*dz)
    if L < 1.0:
        continue
    ux, uy, uz = dx / L, dy / L, dz / L
    trim1 = (arm_len + joint_gap) if node_lookup.get(p1, False) else ((foot_cap_h + joint_gap) if p1 in foot_cap_set else 0.0)
    trim2 = (arm_len + joint_gap) if node_lookup.get(p2, False) else ((foot_cap_h + joint_gap) if p2 in foot_cap_set else 0.0)
    # Safety: if segment is very short, clamp trim so tube still has positive length
    if trim1 + trim2 > L - 10.0:
        scale = max(0.0, (L - 10.0) / max(1.0, trim1 + trim2))
        trim1 *= scale
        trim2 *= scale
    cut_len = max(0.0, L - trim1 - trim2)
    if cut_len < 2.0:
        continue
    s_pt = [p1[0] + ux * trim1, p1[1] + uy * trim1, p1[2] + uz * trim1]
    e_pt = [p2[0] - ux * trim2, p2[1] - uy * trim2, p2[2] - uz * trim2]
    total_tube_mm += cut_len
    tubes_list.append({
        "start": s_pt,
        "end": e_pt,
        "dir": [ux, uy, uz],
        "center_len": round(L, 1),
        "cut_len": round(cut_len, 1),
        "role": role
    })

# Add welded ladder rungs (trimmed only to tube outer wall so they weld cleanly to stiles!)
for p1, p2 in welded_rungs:
    dx = p2[0] - p1[0]; dy = p2[1] - p1[1]; dz = p2[2] - p1[2]
    L = math.sqrt(dx*dx + dy*dy + dz*dz)
    if L < S + 10.0:
        continue
    ux, uy, uz = dx / L, dy / L, dz / L
    # Slight seat into round tube wall (0.82*H) or flush to square wall (H) for watertight weld look
    weld_trim = (S * 0.41) if shape == "round" else (S * 0.5)
    cut_len = max(2.0, L - 2.0 * weld_trim)
    s_pt = [p1[0] + ux * weld_trim, p1[1] + uy * weld_trim, p1[2] + uz * weld_trim]
    e_pt = [p2[0] - ux * weld_trim, p2[1] - uy * weld_trim, p2[2] - uz * weld_trim]
    total_tube_mm += cut_len
    tubes_list.append({
        "start": s_pt,
        "end": e_pt,
        "dir": [ux, uy, uz],
        "center_len": round(L, 1),
        "cut_len": round(cut_len, 1),
        "role": "ladder_rung_welded"
    })

# Slats count (1 deck for loft/single, 2 decks for bunk/cabin + integrated slats on 140x200 under-bed!)
num_decks = 2 if concept in ("bunk", "cabin") else 1
slat_pieces = 2 if center_support else 1   # breed bed: latten in twee helften op de middenligger
total_slats = slat_count * num_decks * slat_pieces + (db_info["slat_count"] if db_info is not None else 0)

# Sheet material area (m2)
sheet_area_m2 = 0.0
if p_back:
    sheet_area_m2 += (L_in * (z_top - z_low)) / 1e6
if p_left:
    sheet_area_m2 += (W_in * (z_top - z_low)) / 1e6
if p_right:
    sheet_area_m2 += (W_in * (z_top - z_low)) / 1e6
if p_roof:
    sheet_area_m2 += (L_in * W_in) / 1e6

# Rough stainless-steel / aluminum 3D-printed node weight estimate (shell ~3mm wall)
# Approx surface area per branch ~ 4 * S * arm_len + 4 * (S-2*wall) * spigot_len
total_branches = sum(len(n["dirs"]) for n in nodes_list)
approx_vol_cm3 = total_branches * (4.0 * S * (arm_len * 0.6 + spigot_len) * 3.0) / 1000.0
est_steel_kg = round(approx_vol_cm3 * 0.0079, 1)  # 316L stainless 7.9 g/cm3

# Compute integrated reading spots (mounted directly on tubes in matching tube profile!)
# and laser-cut ambient diffuse slots ONLY in the long vertical posts of the main/loft frame,
# ALWAYS above a 260mm mattress and NEVER overlapping with reading spots!
MATTRESS_MAX_H = 260.0
z_spot_low = z_low + S * 0.5 + MATTRESS_MAX_H + 100.0  # 100mm above 26cm mattress
z_spot_high = (min(z_top - arm_len - 30.0, float(z_high) + S * 0.5 + MATTRESS_MAX_H + 80.0)) if z_high is not None else None

reading_spots = []
# Panel-aware filtering: never place a spot where a centered panel blocks its mounting face!
# (In cabin mode: upper cabin lights are recessed into the wood roof panel and lower cabin lights into the wood side/back panels!
#  In non-cabin modes: lights mount into the steel tubes, blocked only if a panel covers that tube face.)
is_cabin = (concept == "cabin")
# Hoofdeinde = x = L_c (zijwand R), voeteneinde = x = 0 (zijwand L)
head_blocks_low = p_right and not is_cabin
head_blocks_high = p_right and not is_cabin
foot_blocks_low = p_left and not is_cabin
# Bovenkant matras (altijd rekenen met de hoogste matras, zodat spots/ambient nooit verspringen of achter het matras komen)
z_mat_top = z_low + S * 0.5 + MATTRESS_MAX_H
head_post_top = None
foot_post_top = None
if concept == "single":
    head_post_top = z_top if has_canopy else (z_head if has_headboard else None)
    foot_post_top = z_top if has_canopy else None

SINGLE_AMB_LEN = 230.0      # ambient-sleuf enkel bed: altijd even lang (laag bed met hoofdbord = hemelbed)
SINGLE_AMB_START = 50.0     # start 5 cm boven het (hoogste) matras
SINGLE_SPOT_GAP = 90.0      # leesspot op een staander: 9 cm boven de bovenkant van de ambient-sleuf
SINGLE_SPOT_RAIL_OFF = 45.0 # leesspot op de hoofdbord-buis: net naast de verbinding (arm + 45 mm)

def _single_amb_range(post_top):
    """Ambient-sleuf op een staander van het enkele bed: vaste lengte, start boven het matras,
    eindigt onder de eerstvolgende knoop (bij een hoofdbord: de hoofdbord-knoop, ook bij het hemelbed)."""
    if post_top is None:
        return None
    z0 = z_mat_top + SINGLE_AMB_START
    z1 = min(z0 + SINGLE_AMB_LEN, float(post_top) - arm_len - 45.0)
    return (round(z0, 1), round(z1, 1)) if z1 - z0 >= 120.0 else None

# eerstvolgende knoop boven het matras op de hoofdeinde-staanders: hoofdbord-buis, anders de hemel
head_node_z = z_head if has_headboard else head_post_top
amb_head = _single_amb_range(head_node_z) if concept == "single" else None
amb_foot = _single_amb_range(foot_post_top) if concept == "single" else None

def _single_spot_z(post_top, amb):
    """Leesspot op een staander (alleen zonder hoofdbord-buis): boven de ambient-sleuf, onder de bovenste knoop."""
    if post_top is None:
        return None
    z_s = (amb[1] + SINGLE_SPOT_GAP) if amb is not None else (z_mat_top + 300.0)
    z_s = min(z_s, float(post_top) - arm_len - 40.0)
    return round(z_s, 1) if z_s >= z_mat_top + 60.0 else None

if concept == "single":
    # Enkel bed, hoofdeinde (x = L_c): met hoofdbord zitten de leesspots OP de hoofdbord-buis, net naast de
    # verbindingen (zo hoog mogelijk, nooit op de ambient-sleuf); zonder hoofdbord (alleen hemel) op de staanders, boven de sleuf.
    if light_head_low:
        if has_headboard and z_head is not None:
            y_off = arm_len + SINGLE_SPOT_RAIL_OFF
            for y_p in (y_off, W_c - y_off):
                reading_spots.append({"mount": [L_c, round(y_p, 1), round(float(z_head), 1)], "dir": [-1.0, 0.0, 0.0],
                                      "in_wood": False, "on": "headboard_rail"})
        else:
            z_s = _single_spot_z(head_post_top, amb_head)
            if z_s is not None:
                for y_p in (0.0, W_c):
                    reading_spots.append({"mount": [L_c, y_p, z_s], "dir": [-1.0, 0.0, 0.0], "in_wood": False, "on": "post"})
            else:
                layout_warnings.append("Spots hoofdeinde: hoofdbord of hemelbed nodig om boven het matras te monteren")
    if light_foot_low:
        z_s = _single_spot_z(foot_post_top, amb_foot)
        if z_s is not None:
            for y_p in (0.0, W_c):
                reading_spots.append({"mount": [0.0, y_p, z_s], "dir": [1.0, 0.0, 0.0], "in_wood": False})
        else:
            layout_warnings.append("Spots voeteneinde: alleen mogelijk met hemelbed")
else:
    if light_head_low and concept in ("bunk", "cabin") and not head_blocks_low:
        if is_cabin and p_right:
            reading_spots.append({"mount": [round(L_c - 9.0, 1), round(W_c * 0.52, 1), z_spot_low], "dir": [-1.0, 0.0, 0.0], "in_wood": True})
        else:
            reading_spots.append({"mount": [L_c, W_c, z_spot_low], "dir": [0.0, -1.0, 0.0], "in_wood": False})
    if light_head_high and z_high is not None and z_spot_high is not None and not head_blocks_high:
        if is_cabin and p_roof:
            # Recessed into wood roof panel of upper cabin, shining downward
            reading_spots.append({"mount": [round(L_c - 320.0, 1), round(W_c * 0.5, 1), round(z_top - 9.0, 1)], "dir": [0.0, 0.0, -1.0], "in_wood": True})
        elif is_cabin and p_right:
            reading_spots.append({"mount": [round(L_c - 9.0, 1), round(W_c * 0.52, 1), z_spot_high], "dir": [-1.0, 0.0, 0.0], "in_wood": True})
        else:
            reading_spots.append({"mount": [L_c, W_c, z_spot_high], "dir": [0.0, -1.0, 0.0], "in_wood": False})
    if light_foot_low and concept in ("bunk", "cabin") and not foot_blocks_low:
        if is_cabin and p_left:
            reading_spots.append({"mount": [9.0, round(W_c * 0.52, 1), z_spot_low], "dir": [1.0, 0.0, 0.0], "in_wood": True})
        else:
            reading_spots.append({"mount": [0.0, W_c, z_spot_low], "dir": [0.0, -1.0, 0.0], "in_wood": False})
if light_desk and desk_mode == "side":
    reading_spots.append({"mount": [0.0, W_c, 740.0 + 440.0], "dir": [-1.0, 0.0, 0.0], "in_wood": False})
elif light_desk and desk_mode == "under" and not p_left:
    reading_spots.append({"mount": [0.0, W_c, 740.0 + 440.0], "dir": [0.0, -1.0, 0.0], "in_wood": False})
if light_under_double and db_info is not None:
    if not p_left:
        reading_spots.append({"mount": [0.0, W_c, z_spot_low], "dir": [0.0, -1.0, 0.0], "in_wood": False})
    if not p_right:
        reading_spots.append({"mount": [L_c, W_c, z_spot_low], "dir": [0.0, -1.0, 0.0], "in_wood": False})
if light_under_bunk and z_high is not None and (is_cabin or not p_back):
    if is_cabin and p_back:
        # Two flush recessed spots in lower cabin wood back panel under upper bed
        z_ub = round(float(z_high) - S * 0.5 - 85.0, 1)
        reading_spots.append({"mount": [round(L_c * 0.28, 1), round(W_c - 9.0, 1), z_ub], "dir": [0.0, -1.0, 0.0], "in_wood": True})
        reading_spots.append({"mount": [round(L_c * 0.72, 1), round(W_c - 9.0, 1), z_ub], "dir": [0.0, -1.0, 0.0], "in_wood": True})
    else:
        # Two integrated downward spots mounted directly to the underside of the upper rear rail
        reading_spots.append({"mount": [round(L_c * 0.28, 1), W_c, float(z_high)], "dir": [0.0, 0.0, -1.0], "aim_hint": [0.0, -0.35, -0.94], "in_wood": False})
        reading_spots.append({"mount": [round(L_c * 0.72, 1), W_c, float(z_high)], "dir": [0.0, 0.0, -1.0], "aim_hint": [0.0, -0.35, -0.94], "in_wood": False})

ambient_slots = []
slot_w = max(8.0, min(14.0, S * 0.24))
if has_ambient and is_cabin:
    # Recessed warm ambient light lines in the wood side panels (lower & upper cabin), well above 26cm mattress
    y_w0, y_w1 = round(S * 0.5 + 140.0, 1), round(W_c - S * 0.5 - 140.0, 1)
    z_amb_low = round(float(z_high) - S * 0.5 - 120.0, 1)
    z_amb_up = round(z_top - 120.0, 1)
    if p_left:
        ambient_slots.append({"axis": "Y", "in_wood": True, "x": 9.0, "y0": y_w0, "y1": y_w1, "z": z_amb_low, "dir": [1.0, 0.0, 0.0], "width": 12.0})
        ambient_slots.append({"axis": "Y", "in_wood": True, "x": 9.0, "y0": y_w0, "y1": y_w1, "z": z_amb_up, "dir": [1.0, 0.0, 0.0], "width": 12.0})
    if p_right:
        ambient_slots.append({"axis": "Y", "in_wood": True, "x": round(L_c - 9.0, 1), "y0": y_w0, "y1": y_w1, "z": z_amb_low, "dir": [-1.0, 0.0, 0.0], "width": 12.0})
        ambient_slots.append({"axis": "Y", "in_wood": True, "x": round(L_c - 9.0, 1), "y0": y_w0, "y1": y_w1, "z": z_amb_up, "dir": [-1.0, 0.0, 0.0], "width": 12.0})
elif has_ambient and concept == "single":
    # Enkel bed: ambient-sleuf in BEIDE staanders van het hoofdeinde, aan de BEDKANT (-X, naar het matras toe).
    # Vaste lengte (laag bed met hoofdbord en hemelbed zien er hetzelfde uit), start boven het matras,
    # eindigt onder de hoofdbord-knoop; de leesspot zit nooit op de sleuf.
    if amb_head is not None:
        for y_p in (0.0, W_c):
            ambient_slots.append({"axis": "Z", "post": [L_c, y_p], "z0": amb_head[0], "z1": amb_head[1],
                                  "dir": [-1.0, 0.0, 0.0], "width": slot_w})
    elif head_post_top is not None:
        layout_warnings.append("Ambient: hoofdbord te laag voor een lichtsleuf boven het matras")
    else:
        layout_warnings.append("Ambient enkel bed: kies een hoofdbord of hemelbed")
elif has_ambient and concept in ("bunk", "loft") and not p_back:
    # Only in the long vertical posts of the main/loft frame (between z_low and z_high, and above z_high if room exists).
    # Always start ABOVE the 260mm max mattress height AND clear of any reading spot Z on the same post!
    z_clear_above_mat = z_low + S * 0.5 + MATTRESS_MAX_H + 50.0  # > 26cm mattress
    z_a_top_limit = (float(z_high) - arm_len - 45.0) if z_high is not None else (z_top - arm_len - 45.0)

    def _add_clear_ambient_slot(px, py, dx, dy, z0_pref, z1_lim):
        # Keep >= 85mm vertical clearance from any reading spot mounted on this exact post
        spot_zs = [sp["mount"][2] for sp in reading_spots
                   if abs(sp["mount"][0] - px) < 2.0 and abs(sp["mount"][1] - py) < 2.0]
        z0 = z0_pref
        for sz in sorted(spot_zs):
            if z0 < sz + 85.0 and z1_lim > sz - 85.0:
                z0 = max(z0, sz + 85.0)
        z1 = min(z0 + 380.0, z1_lim)
        if z1 - z0 >= 120.0:
            ambient_slots.append({
                "axis": "Z",
                "post": [px, py],
                "z0": round(z0, 1),
                "z1": round(z1, 1),
                "dir": [dx, dy, 0.0],
                "width": slot_w
            })

    # Main long vertical posts of the loft/bunk/canopy frame: rear-left (+X) & rear-right (-X)
    _add_clear_ambient_slot(0.0, W_c,  1.0, 0.0, z_clear_above_mat, z_a_top_limit)
    _add_clear_ambient_slot(L_c, W_c, -1.0, 0.0, z_clear_above_mat, z_a_top_limit)

    # Upper zone (only if enough room above a 260mm upper mattress, e.g., cabin / 245cm height)
    if z_high is not None:
        z_u0 = float(z_high) + S * 0.5 + MATTRESS_MAX_H + 40.0
        z_u1_lim = z_top - arm_len - 45.0
        _add_clear_ambient_slot(0.0, W_c,  1.0, 0.0, z_u0, z_u1_lim)
        _add_clear_ambient_slot(L_c, W_c, -1.0, 0.0, z_u0, z_u1_lim)

# Horizontal ambient light slot along the UNDERSIDE (-Z) of the upper bunk rear rail (when not blocked by panel_back)
if has_ambient_under:
    x_s0 = round(arm_len + 160.0, 1)
    x_s1 = round(L_c - arm_len - 160.0, 1)
    if x_s1 - x_s0 >= 240.0:
        if is_cabin and p_back and z_high is not None:
            # Recessed warm ambient strip in lower cabin wood back panel, just beneath upper bed
            ambient_slots.append({
                "axis": "X", "in_wood": True,
                "y": round(W_c - 9.0, 1), "z": round(float(z_high) - S * 0.5 - 45.0, 1),
                "x0": x_s0, "x1": x_s1,
                "dir": [0.0, -1.0, 0.0], "width": 12.0
            })
        elif z_high is not None and not p_back:
            # Underside of upper bunk rear rail (stays clear of downward spots if light_under_bunk is on)
            if light_under_bunk:
                # Place centered between the two spots (0.36..0.64 * L_c)
                ambient_slots.append({
                    "axis": "X", "roles": ["upper_rail"],
                    "y": W_c, "z": float(z_high),
                    "x0": round(L_c * 0.36, 1), "x1": round(L_c * 0.64, 1),
                    "dir": [0.0, 0.0, -1.0], "width": slot_w
                })
            else:
                ambient_slots.append({
                    "axis": "X", "roles": ["upper_rail"],
                    "y": W_c, "z": float(z_high),
                    "x0": x_s0, "x1": x_s1,
                    "dir": [0.0, 0.0, -1.0], "width": slot_w
                })
        # Also subtle under-bed floor glow along underside of lower front rail (when lower bed exists & no drawers!)
        if concept in ("bunk", "cabin", "single") and not has_drawers:
            ambient_slots.append({
                "axis": "X", "roles": ["lower_rail"],
                "y": 0.0, "z": z_low,
                "x0": x_s0, "x1": min(x_s1, (ladder_x1 - arm_len - 80.0) if (ladder_pos == "front-right" and ladder_x1) else x_s1),
                "dir": [0.0, 0.0, -1.0], "width": slot_w * 0.85
            })

# Horizontal ambient light slot inside the UPPER BACK GUARDRAIL (or recessed into wood roof panel in cabin!)
if has_ambient_upper_rail and z_guard is not None:
    x_s0 = round(arm_len + 160.0, 1)
    x_s1 = round(L_c - arm_len - 160.0, 1)
    if x_s1 - x_s0 >= 240.0:
        if is_cabin and p_roof:
            ambient_slots.append({
                "axis": "X", "in_wood": True,
                "y": round(W_c - 140.0, 1), "z": round(z_top - 9.0, 1),
                "x0": x_s0, "x1": x_s1,
                "dir": [0.0, 0.0, -1.0], "width": 12.0
            })
        else:
            ambient_slots.append({
                "axis": "X", "roles": ["guardrail", "roof_rail"],
                "y": W_c, "z": float(z_guard),
                "x0": x_s0, "x1": x_s1,
                "dir": [0.0, -1.0, 0.0], "width": slot_w
            })

# Nachtplankje 35 x 30 cm (geklemd op de buitenkant van de ligger) aan het HOOFDEINDE;
# zit de trap daar (stapelbed/hoogslaper/cabine, trap rechtsvoor), dan naar het voeteneinde.
NS_W, NS_D, NS_T, NS_OFF = 350.0, 300.0, 22.0, 105.0
nightstand_list = []
if has_nightstands:
    for zd in deck_levels:
        x_head0, x_head1 = L_c - NS_OFF - NS_W, L_c - NS_OFF
        x_foot0, x_foot1 = NS_OFF, NS_OFF + NS_W
        x0n, x1n, end = x_head0, x_head1, "head"
        if ladder_x1 is not None and ladder_x2 is not None and x1n > ladder_x1 - 20.0 and x0n < ladder_x2 + 20.0:
            x0n, x1n, end = x_foot0, x_foot1, "foot"
        nightstand_list.append({"x0": round(x0n, 1), "x1": round(x1n, 1), "y0": round(-S * 0.5 - NS_D, 1), "y1": round(-S * 0.5, 1),
                                "z": round(zd + S * 0.5, 1), "t": NS_T, "end": end, "side": "front"})
        if concept == "single" and W_mat >= 1400.0:
            nightstand_list.append({"x0": round(x_head0, 1), "x1": round(x_head1, 1), "y0": round(W_c + S * 0.5, 1), "y1": round(W_c + S * 0.5 + NS_D, 1),
                                    "z": round(zd + S * 0.5, 1), "t": NS_T, "end": "head", "side": "back"})

if has_footbench:
    sheet_area_m2 += (fb_depth - S) * W_in / 1e6
if has_headboard and headboard_mat == "wood" and z_head is not None:
    sheet_area_m2 += W_in * max(0.0, (z_head - S * 0.5) - (z_low + S * 0.5)) / 1e6

layout = {
    "concept": concept,
    "W_in": W_in, "L_in": L_in, "W_mat": W_mat, "L_mat": L_mat,
    "W_c": W_c, "L_c": L_c,
    "H_total": H_total,
    "S": S, "shape": shape, "wall": wall, "r_corner": r_corner,
    "arm_len": arm_len, "fillet_r": fillet_r, "spigot_len": spigot_len, "tol": tol, "explode": explode,
    "joint_gap": joint_gap,
    "node_lock_mode": str(cfg.get("node_lock_mode", "blind_tap")),
    "node_panel_mounts": bool(cfg.get("node_panel_mounts", True)),
    "node_cable_channel": max(0.0, min(float(cfg.get("node_cable_channel", 10.0)), 16.0)),
    "node_crush_ribs": bool(cfg.get("node_crush_ribs", True)),
    "show_node_showcase": bool(cfg.get("show_node_showcase", True)),
    "show_tube_showcase": bool(cfg.get("show_tube_showcase", False)),
    "show_slat_showcase": bool(cfg.get("show_slat_showcase", False)),
    "show_panel_showcase": bool(cfg.get("show_panel_showcase", False)),
    "z_foot": z_foot, "z_low": z_low, "z_head": z_head, "z_high": z_high, "z_guard": z_guard, "z_top": z_top,
    "has_headboard": has_headboard, "has_canopy": has_canopy,
    "head_x": L_c, "foot_x": 0.0,
    "headboard_material": headboard_mat,
    "footbench": ({"x0": -fb_depth, "x1": 0.0, "z": z_low, "depth": fb_depth} if has_footbench else None),
    "center_support": center_support,
    "nightstands": nightstand_list,
    "warnings": layout_warnings,
    "ladder_pos": ladder_pos, "ladder_w": ladder_w,
    "slat_count": slat_count,
    "slat_w": slat_w, "slat_t": slat_t, "slat_gap": actual_gap,
    "double_bed": db_info,
    "lighting": {"spots": reading_spots, "ambient_slots": ambient_slots},
    "panels": {"back": p_back, "left": p_left, "right": p_right, "roof": p_roof},
    "curtains": {
        "lower": curtain_lower,
        "upper": curtain_upper,
        "open_pct": curtain_open,
        "ladder_x1": ladder_x1,
        "ladder_x2": ladder_x2
    },
    "addons": {
        "drawers": has_drawers,
        "drawer_count": drawer_count,
        "drawer_material": drawer_material,
        "drawers_front": drawers_front,
        "drawers_back": drawers_back,
        "drawer_count_back": drawer_count_back,
        "nightstands": has_nightstands,
        "mattress": has_mattress,
        "mattress_model": mattress_model,
        "mattress_height": mattress_height,
        "desk_mode": desk_mode,
        "under_double_bed": has_under_double,
        "double_bed_angle": double_bed_angle
    },
    "nodes": nodes_list,
    "foot_caps": foot_caps,
    "tubes": tubes_list
}

bom = {
    "concept": concept,
    "size": size_str,
    "height_cm": int(round(H_total / 10.0)),
    "tube_spec": f"{int(S)}x{int(S)}mm {'Rond' if shape == 'round' else f'Vierkant R{int(r_corner)}'} ({wall:.1f}mm wand)",
    "tube_meters": round(total_tube_mm / 1000.0, 1),
    "tube_pieces": len(tubes_list),
    "node_count": len(nodes_list),
    "unique_node_types": len(type_counts),
    "node_breakdown": {type_labels[k]: v for k, v in type_counts.items()},
    "slat_count": total_slats,
    "slat_spec": f"{total_slats} st ({int(slat_w)}×{int(slat_t)}mm, ~{actual_gap}mm ruimte)",
    "sheet_m2": round(sheet_area_m2, 2),
    "est_print_steel_kg": est_steel_kg
}
'''

# ---------------------------------------------------------------------------
# NODE 2: Exact Geometric 3D-Printable Metal Nodes (Analytic Revolved Elbows + Miter Planes + Hollow Spigots)
# ---------------------------------------------------------------------------
JOINTS_SOURCE = r'''
import math
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
shape = str(layout["shape"])
is_round = (shape == "round")
wall = float(layout["wall"])
r_corner = float(layout["r_corner"])
arm_len = float(layout["arm_len"])
fillet_r = float(layout.get("fillet_r", 12.0))
spigot_len = float(layout["spigot_len"])
tol = float(layout["tol"])
joint_gap = float(layout.get("joint_gap", 0.5))
lock_mode = str(layout.get("node_lock_mode", "blind_tap"))
panel_mounts = bool(layout.get("node_panel_mounts", True))
cable_channel = float(layout.get("node_cable_channel", 10.0))
crush_ribs = bool(layout.get("node_crush_ribs", True))
show_showcase = bool(layout["show_node_showcase"])

FACE_FRAMES = {
    "+X": ((0, 1, 0),  (0, 0, 1),  (1, 0, 0)),
    "-X": ((0, -1, 0), (0, 0, 1),  (-1, 0, 0)),
    "+Y": ((-1, 0, 0), (0, 0, 1),  (0, 1, 0)),
    "-Y": ((1, 0, 0),  (0, 0, 1),  (0, -1, 0)),
    "+Z": ((1, 0, 0),  (0, 1, 0),  (0, 0, 1)),
    "-Z": ((1, 0, 0),  (0, -1, 0), (0, 0, -1)),
}
DIR_VEC = {k: rg.Vector3d(*v[2]) for k, v in FACE_FRAMES.items()}

def build_profile_curve(plane, half_size, radius, round_flag):
    if round_flag:
        return rg.Circle(plane, half_size).ToNurbsCurve()
    rect = rg.Rectangle3d(plane, rg.Interval(-half_size, half_size), rg.Interval(-half_size, half_size))
    crv = rect.ToNurbsCurve()
    if radius > 0.2:
        filleted = rg.Curve.CreateFilletCornersCurve(crv, radius, 0.01, 0.01)
        if filleted is not None:
            return filleted
    return crv

def make_open_revolved_elbow(v1, v2, b):
    """Exact analytic 90-deg revolved elbow (exact torus for round, exact revolved R5 square for square)
    connecting v1*b to v2*b."""
    center = rg.Point3d((v1.X + v2.X) * b, (v1.Y + v2.Y) * b, (v1.Z + v2.Z) * b)
    axis_dir = rg.Vector3d.CrossProduct(v2, v1)
    axis_dir.Unitize()
    axis = rg.Line(center, center + axis_dir * 100.0)
    p1 = rg.Point3d(v1.X * b, v1.Y * b, v1.Z * b)
    pl = rg.Plane(p1, v2, axis_dir)
    prof = build_profile_curve(pl, H, r_corner, is_round)
    rev = rg.RevSurface.Create(prof, axis, 0.0, math.pi * 0.5)
    return rev.ToBrep() if rev is not None else None

def make_open_straight_seg(p1, p2, v_dir):
    L = (p2 - p1).Length
    if L < 0.2:
        return None
    if abs(v_dir.Z) < 0.9:
        x_ax = rg.Vector3d.CrossProduct(rg.Vector3d(0, 0, 1), v_dir)
    else:
        x_ax = rg.Vector3d.CrossProduct(rg.Vector3d(1, 0, 0), v_dir)
    x_ax.Unitize()
    y_ax = rg.Vector3d.CrossProduct(v_dir, x_ax)
    pl = rg.Plane(p1, x_ax, y_ax)
    prof = build_profile_curve(pl, H, r_corner, is_round)
    ext = rg.Extrusion.Create(prof, L, False)
    return ext.ToBrep() if ext is not None else None

def trim_keep_pos(breps, normal):
    n = rg.Vector3d(normal)
    n.Unitize()
    pl = rg.Plane(rg.Point3d.Origin, -n)
    out = []
    for br in breps:
        res = br.Trim(pl, 0.01)
        if res and len(res) > 0:
            out.extend(res)
        else:
            bb = br.GetBoundingBox(True)
            c = bb.Center
            if (c.X * n.X + c.Y * n.Y + c.Z * n.Z) >= -0.5:
                out.append(br)
    return out

def build_spigot_brep(d_key):
    """PPA-CF insteekpen (insteekbus) – herzien op sterkte (zie sterkteberekening 29-11):
    - MASSIEF met alleen een centraal kabelkanaal Ø10 (bedrading spots/ambient) i.p.v. een grote boring
      -> weerstandsmoment ~1,65x hoger dan de oude holle pen
    - Wortel-afschuining (1 mm) in de 0,5 mm reveal-naad: lagere spanningsconcentratie bij de overgang naar de arm
    - Crush ribs (2 per vlak) voor een spelingsvrije klemming in de stalen buis: geen 'wiebel' in het frame
    - blind_tap: M6-TAPGATEN (Ø5,0 kerngat, zelf natappen) op alle 4 vlakken x 2 posities, tot in het kabelkanaal
      (draadlengte ±10 mm); grub_lock: messing insert M6 (Ø8,0 x 13,5); through_bolt: doorgaand M8 (Ø8,3)
    - Lasnaad-sleuf (6 x 1,2 mm) op alle 4 vlakken: de inwendige lasnaad van de buis mag aan elke kant zitten
    - 3,5 mm insteek-afschuining aan de punt"""
    u_vec, v_vec, n_vec = FACE_FRAMES[d_key]
    origin = rg.Point3d(n_vec[0]*arm_len, n_vec[1]*arm_len, n_vec[2]*arm_len)
    x_ax = rg.Vector3d(*u_vec)
    y_ax = rg.Vector3d(*v_vec)
    z_ax = rg.Vector3d(*n_vec)

    h_out = max(4.0, H - wall - tol)
    r_out = max(3.0, min(r_corner, h_out * 0.4))  # pen-hoek >= max. binnenradius stalen koker (EN 10219 ~t..1,4t)
    chamfer = min(3.5, spigot_len * 0.14, h_out * 0.25)
    L_straight = max(5.0, spigot_len - chamfer)
    root_flare = min(1.0, max(0.0, wall - 1.0))  # past binnen de buiswand-zone van de reveal-naad

    pl_root = rg.Plane(origin - z_ax * 0.5, x_ax, y_ax)
    pl_base = rg.Plane(origin + z_ax * max(0.05, joint_gap), x_ax, y_ax)
    pl_mid  = rg.Plane(origin + z_ax * L_straight, x_ax, y_ax)
    pl_tip  = rg.Plane(origin + z_ax * spigot_len, x_ax, y_ax)

    c_root = build_profile_curve(pl_root, h_out + root_flare, r_out + root_flare * 0.5, is_round)
    c_base = build_profile_curve(pl_base, h_out, r_out, is_round)
    c_mid  = build_profile_curve(pl_mid,  h_out, r_out, is_round)
    c_tip  = build_profile_curve(pl_tip,  max(6.0, h_out - chamfer * 0.70), max(0.5, r_out - 0.5), is_round)

    loft_out = rg.Brep.CreateFromLoft([c_root, c_base, c_mid, c_tip], rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not loft_out or len(loft_out) == 0:
        return None
    spigot_solid = loft_out[0].CapPlanarHoles(0.01)
    if spigot_solid is None:
        return None
    if spigot_solid.SolidOrientation == rg.BrepSolidOrientation.Inward:
        spigot_solid.Flip()

    cutters = []
    # Centraal kabelkanaal Ø10 over de volle lengte (komt uit in de kern van de verbinder)
    if cable_channel > 0.5:
        pl_c = rg.Plane(origin - z_ax * (arm_len * 0.6), z_ax)
        cyl = rg.Cylinder(rg.Circle(pl_c, cable_channel * 0.5), spigot_len + arm_len * 0.6 + 2.0).ToBrep(True, True)
        if cyl is not None:
            cutters.append(cyl)

    # Gaten voor bevestiging, uit de hoog-belaste wortelzone geschoven
    if lock_mode == "through_bolt":
        d_list = [joint_gap + min(30.0, max(14.0, (spigot_len - joint_gap) * 0.55))]
        r_hole, depth = 4.15, None   # Ø8,3 doorgaand voor M8
    else:
        # blind_tap: M6-tapgat (Ø5,0 kerngat) tot in het kabelkanaal; grub_lock: messing insert M6 (Ø8,0 x 13,5)
        if spigot_len >= 50.0:
            d_list = [joint_gap + 22.0, joint_gap + 40.0]
        elif spigot_len >= 42.0:
            d_list = [joint_gap + 16.0, joint_gap + 34.0]
        else:
            d_list = [joint_gap + max(10.0, (spigot_len - joint_gap) * 0.5)]
        if lock_mode == "grub_lock":
            r_hole, depth = 4.0, 13.5
        else:
            r_hole = 2.5
            depth = max(6.0, h_out - max(0.0, cable_channel * 0.5 - 1.0))
    # Lasnaad-sleuf op alle 4 vlakken
    if lock_mode != "through_bolt":
        g_w, g_d = 6.0, 1.2
        for ax_g, ax_t in ((y_ax, x_ax), (-y_ax, x_ax), (x_ax, y_ax), (-x_ax, y_ax)):
            c_g = origin + z_ax * (joint_gap + 0.5) + ax_g * h_out
            # vlak: x = breedte (ax_t), y = langs de pen (z_ax), normaal = ax_t x z_ax (= +/- ax_g)
            pl_g2 = rg.Plane(c_g, ax_t, z_ax)
            n_g = rg.Vector3d.CrossProduct(ax_t, z_ax)
            z_int = rg.Interval(-g_d, 2.0) if (n_g * ax_g) > 0 else rg.Interval(-2.0, g_d)
            box_g = rg.Box(pl_g2, rg.Interval(-g_w * 0.5, g_w * 0.5), rg.Interval(0.0, spigot_len + 1.0), z_int)
            bb = box_g.ToBrep()
            if bb is not None:
                cutters.append(bb)
    for d_h in d_list:
        if d_h > L_straight - r_hole - 1.5:
            continue
        p_ctr = origin + z_ax * d_h
        if depth is None:
            for ax_h in (x_ax, y_ax):
                pl_h = rg.Plane(p_ctr - ax_h * (h_out + 3.0), ax_h)
                cyl = rg.Cylinder(rg.Circle(pl_h, r_hole), 2.0 * (h_out + 3.0)).ToBrep(True, True)
                if cyl is not None:
                    cutters.append(cyl)
        else:
            for ax_h in (x_ax, -x_ax, y_ax, -y_ax):
                pl_h = rg.Plane(p_ctr + ax_h * (h_out + 2.0), -ax_h)
                cyl = rg.Cylinder(rg.Circle(pl_h, r_hole), depth + 2.0).ToBrep(True, True)
                if cyl is not None:
                    cutters.append(cyl)
    if cutters:
        diff = rg.Brep.CreateBooleanDifference([spigot_solid], cutters, 0.02)
        if diff and len(diff) == 1 and diff[0].IsSolid:
            spigot_solid = diff[0]

    # Crush ribs: 2 per vlak (vierkant) of 6 rondom (rond), 0,4 mm boven de pen -> ~0,1 mm klem in de buis
    if crush_ribs:
        rib_r = 0.8
        rib_proud = tol + 0.1
        z0, z1 = 3.0, max(6.0, L_straight - 3.0)
        ribs = []
        if is_round:
            # precies tussen de gaten (die zitten op 0/90/180/270°): ribbels op 45/135/225/315°
            for k in range(4):
                ang = math.pi / 4.0 + k * math.pi / 2.0
                rad = rg.Vector3d(x_ax * math.cos(ang) + y_ax * math.sin(ang))
                c0 = origin + z_ax * z0 + rad * (h_out + rib_proud - rib_r)
                ribs.append(rg.Cylinder(rg.Circle(rg.Plane(c0, z_ax), rib_r), z1 - z0).ToBrep(True, True))
        else:
            # twee ribbels per vlak, ruim naast het gat in het midden van het vlak (gat r = 4 mm)
            off = max(r_hole + rib_r + 3.0, h_out * 0.55)
            off = min(off, h_out - max(r_out, rib_r) - 1.5)
            for ax_n, ax_t in ((x_ax, y_ax), (-x_ax, y_ax), (y_ax, x_ax), (-y_ax, x_ax)):
                for s in (-1.0, 1.0):
                    c0 = origin + z_ax * z0 + ax_n * (h_out + rib_proud - rib_r) + ax_t * (s * off)
                    ribs.append(rg.Cylinder(rg.Circle(rg.Plane(c0, z_ax), rib_r), z1 - z0).ToBrep(True, True))
        ribs = [r for r in ribs if r is not None]
        if ribs:
            u = rg.Brep.CreateBooleanUnion([spigot_solid] + ribs, 0.02)
            if u and len(u) == 1 and u[0].IsSolid:
                spigot_solid = u[0]
    return spigot_solid

def build_panel_mount_tabs(dirs):
    """Vloeiende paneel-lippen (PPA-CF) in de binnenhoeken van 90°-knopen.
    Het 18 mm paneel heeft een zaagsnede (7 mm) waarin de lip verdwijnt; daarna borgen met M5 in een
    messing heat-set insert (Ø6,4 gat). Vorm: kwartcirkel met grote overgangsradii en afgeronde randen,
    zodat het minder technisch oogt; 6 mm dik (spanning ~10 MPa bij 150 N, zie berekening)."""
    if not panel_mounts or len(dirs) < 2:
        return []
    tabs = []
    tab_t = 6.0
    tab_ext = min(34.0, max(14.0, arm_len - H - 4.0))
    if tab_ext < 12.0:
        return []
    for i in range(len(dirs)):
        for j in range(i + 1, len(dirs)):
            v1 = rg.Vector3d(*FACE_FRAMES[dirs[i]][2])
            v2 = rg.Vector3d(*FACE_FRAMES[dirs[j]][2])
            if abs(rg.Vector3d.Multiply(v1, v2)) > 0.1:
                continue
            n_norm = rg.Vector3d.CrossProduct(v1, v2)
            n_norm.Unitize()
            p_corner = rg.Point3d(0, 0, 0) + v1 * (H - 1.5) + v2 * (H - 1.5)
            pl = rg.Plane(p_corner - n_norm * (tab_t * 0.5), v1, v2)
            # kwartcirkel-blad: rechte zijden langs de armen, gebogen rand naar de binnenhoek
            arc = rg.Arc(pl.PointAt(tab_ext, 0.0, 0.0), pl.PointAt(tab_ext * 0.7071, tab_ext * 0.7071, 0.0),
                         pl.PointAt(0.0, tab_ext, 0.0)).ToNurbsCurve()
            l1 = rg.LineCurve(pl.PointAt(0.0, 0.0, 0.0), pl.PointAt(tab_ext, 0.0, 0.0))
            l2 = rg.LineCurve(pl.PointAt(0.0, tab_ext, 0.0), pl.PointAt(0.0, 0.0, 0.0))
            joined = rg.Curve.JoinCurves([l1, arc, l2], 0.05)
            if not joined:
                continue
            crv_t = joined[0]
            fil = rg.Curve.CreateFilletCornersCurve(crv_t, min(6.0, tab_ext * 0.2), 0.02, 0.02)
            if fil is not None:
                crv_t = fil
            ext_t = rg.Extrusion.Create(crv_t, tab_t, True)
            if ext_t is None:
                continue
            tb = ext_t.ToBrep()
            if tb.SolidOrientation == rg.BrepSolidOrientation.Inward:
                tb.Flip()
            # randen afronden (alleen de vrije, gebogen rand) voor een zachte uitstraling
            try:
                eidx = []
                for e in tb.Edges:
                    mid = e.PointAt(e.Domain.Mid)
                    loc = mid - pl.Origin
                    u_c, v_c = loc * v1, loc * v2
                    if u_c > tab_ext * 0.25 and v_c > tab_ext * 0.25:
                        eidx.append(e.EdgeIndex)
                if eidx:
                    rr = [1.6] * len(eidx)
                    res = rg.Brep.CreateFilletEdges(tb, eidx, rr, rr, rg.BlendType.Fillet, rg.RailType.RollingBall, 0.01)
                    if res and len(res) == 1 and res[0].IsSolid:
                        tb = res[0]
            except Exception:
                pass
            # Ø6,4 gat voor M5 messing heat-set insert, op de diagonaal
            p_hole = pl.PointAt(tab_ext * 0.42, tab_ext * 0.42, -2.0)
            cyl_m5 = rg.Cylinder(rg.Circle(rg.Plane(p_hole, n_norm), 3.2), tab_t + 4.0).ToBrep(True, True)
            if cyl_m5 is not None:
                res = rg.Brep.CreateBooleanDifference([tb], [cyl_m5], 0.02)
                if res and len(res) == 1 and res[0].IsSolid:
                    tb = res[0]
            tabs.append(tb)
    return tabs

def make_solid_branch_bar(p1, p2, v_dir, h_val, r_val):
    L = (p2 - p1).Length
    if L < 0.2:
        return None
    if abs(v_dir.Z) < 0.9:
        x_ax = rg.Vector3d.CrossProduct(rg.Vector3d(0, 0, 1), v_dir)
    else:
        x_ax = rg.Vector3d.CrossProduct(rg.Vector3d(1, 0, 0), v_dir)
    x_ax.Unitize()
    y_ax = rg.Vector3d.CrossProduct(v_dir, x_ax)
    pl = rg.Plane(p1, x_ax, y_ax)
    prof = build_profile_curve(pl, h_val, r_val, is_round)
    ext = rg.Extrusion.Create(prof, L, True)
    if ext is None:
        return None
    br = ext.ToBrep()
    if br.SolidOrientation == rg.BrepSolidOrientation.Inward:
        br.Flip()
    return br

def build_through_fillet_body(dirs):
    """Exact straight intersecting tubes with smooth RollingBall fillet ONLY where tubes meet
    (zero weird mid-tube crease; tubes continue 100% straight into each other!)."""
    ax_map = {0: [], 1: [], 2: []}
    for d in dirs:
        v = DIR_VEC[d]
        if abs(v.X) > 0.5: ax_map[0].append(d)
        elif abs(v.Y) > 0.5: ax_map[1].append(d)
        else: ax_map[2].append(d)

    active_axes = [ax for ax in (2, 0, 1) if len(ax_map[ax]) > 0]
    active_axes.sort(key=lambda a: -len(ax_map[a]))

    bar_parts = []
    for rank, ax in enumerate(active_axes):
        ds = ax_map[ax]
        # 0.05mm axis step breaks 0-deg tangent degeneracy so RollingBall fillet succeeds cleanly!
        eps = 0.05 * rank
        h_ax = H - eps
        r_ax = max(0.5, r_corner - eps)
        if len(ds) == 2:
            v = rg.Vector3d(1 if ax == 0 else 0, 1 if ax == 1 else 0, 1 if ax == 2 else 0)
            p1 = rg.Point3d(-v.X * arm_len, -v.Y * arm_len, -v.Z * arm_len)
            p2 = rg.Point3d( v.X * arm_len,  v.Y * arm_len,  v.Z * arm_len)
            b_bar = make_solid_branch_bar(p1, p2, v, h_ax, r_ax)
            if b_bar is not None: bar_parts.append(b_bar)
        else:
            v = DIR_VEC[ds[0]]
            p1 = rg.Point3d(0.0, 0.0, 0.0)
            p2 = rg.Point3d(v.X * arm_len, v.Y * arm_len, v.Z * arm_len)
            b_bar = make_solid_branch_bar(p1, p2, v, h_ax, r_ax)
            if b_bar is not None: bar_parts.append(b_bar)

    u = rg.Brep.CreateBooleanUnion(bar_parts, 0.01)
    if not u or len(u) != 1:
        return None
    body = u[0]
    body.MergeCoplanarFaces(0.01)

    eidx = []
    for e in body.Edges:
        if e.Valence != rg.EdgeAdjacency.Interior:
            continue
        adj = e.AdjacentFaces()
        if len(adj) != 2 or adj[0] == adj[1]:
            continue
        mid = e.PointAt(e.Domain.Mid)
        if max(abs(mid.X), abs(mid.Y), abs(mid.Z)) >= arm_len - 2.0:
            continue
        if is_round:
            eidx.append(e.EdgeIndex)
        else:
            f0, f1 = body.Faces[adj[0]], body.Faces[adj[1]]
            ok0, u0, v0 = f0.ClosestPoint(mid)
            ok1, u1, v1 = f1.ClosestPoint(mid)
            if ok0 and ok1:
                n0 = f0.NormalAt(u0, v0)
                n1 = f1.NormalAt(u1, v1)
                if f0.OrientationIsReversed: n0.Reverse()
                if f1.OrientationIsReversed: n1.Reverse()
                if (n0 * n1) < 0.94:
                    eidx.append(e.EdgeIndex)

    if len(eidx) > 0:
        for mult in (1.0, 0.75, 0.55, 0.35):
            r_try = max(2.0, fillet_r * mult)
            res = rg.Brep.CreateFilletEdges(body, eidx, [r_try]*len(eidx), [r_try]*len(eidx),
                                            rg.BlendType.Fillet, rg.RailType.RollingBall, 0.01)
            if res and len(res) == 1 and res[0].IsSolid:
                return res[0]
    return body

def to_w(u, v, n, uu, vv, dd):
    return (u[0]*uu + v[0]*vv + n[0]*dd,
            u[1]*uu + v[1]*vv + n[1]*dd,
            u[2]*uu + v[2]*vv + n[2]*dd)

def build_multipipe_round_body(dirs):
    """True MultiPipe-style 1x1x1 quad-cage SubD node for ROUND tubes:
    butter-smooth G2 continuous transition with zero miter seams or creases,
    subdivided 1x with outer sleeve rings snapped to exact tube diameter S!"""
    h_ctrl = H / 0.930
    h_hub = h_ctrl
    # Smooth radius controls how wide & sweeping the organic Y/T/L transition is
    blend_t = max(0.35, min(1.5, fillet_r / 12.0))
    d_blend = min(arm_len - 14.0, max(h_hub + 8.0, h_hub + 20.0 * blend_t))
    d_mid = d_blend + (arm_len - d_blend) * 0.5

    active = set(dirs)
    mesh = rg.Mesh()
    vmap = {}
    def add_v(pt):
        k = (round(pt[0], 3), round(pt[1], 3), round(pt[2], 3))
        if k not in vmap:
            vmap[k] = mesh.Vertices.Add(pt[0], pt[1], pt[2])
        return vmap[k]

    sq = [(-h_hub, -h_hub), (h_hub, -h_hub), (h_hub, h_hub), (-h_hub, h_hub)]
    for d_key, (u, v, n) in FACE_FRAMES.items():
        if d_key in active:
            continue
        vs = [add_v(to_w(u, v, n, uu, vv, h_hub)) for (uu, vv) in sq]
        mesh.Faces.AddFace(vs[0], vs[1], vs[2], vs[3])

    sq_c = [(-h_ctrl, -h_ctrl), (h_ctrl, -h_ctrl), (h_ctrl, h_ctrl), (-h_ctrl, h_ctrl)]
    for d_key in dirs:
        u, v, n = FACE_FRAMES[d_key]
        r0 = [add_v(to_w(u, v, n, uu, vv, h_hub)) for (uu, vv) in sq]
        prev = r0
        for d_val in (d_blend, d_mid, arm_len):
            cur = [add_v(to_w(u, v, n, uu, vv, d_val)) for (uu, vv) in sq_c]
            for k in range(4):
                k2 = (k + 1) % 4
                mesh.Faces.AddFace(prev[k], prev[k2], cur[k2], cur[k])
            prev = cur

    mesh.Normals.ComputeNormals()
    mesh.UnifyNormals()

    subd = rg.SubD.CreateFromMesh(mesh, rg.SubDCreationOptions())
    if subd is None:
        return None
    subd.Subdivide(1)
    R_ctrl_8 = H / 0.9020
    for d_key in dirs:
        u, v, n = FACE_FRAMES[d_key]
        nv = rg.Vector3d(*n)
        uv = rg.Vector3d(*u)
        vv = rg.Vector3d(*v)
        vert = subd.Vertices.First
        while vert is not None:
            p = vert.ControlNetPoint
            d_proj = p.X * nv.X + p.Y * nv.Y + p.Z * nv.Z
            if d_proj > d_blend + (arm_len - d_blend) * 0.35:
                u_c = p.X * uv.X + p.Y * uv.Y + p.Z * uv.Z
                v_c = p.X * vv.X + p.Y * vv.Y + p.Z * vv.Z
                rad = math.sqrt(u_c * u_c + v_c * v_c)
                if rad > 1.0:
                    sc_r = R_ctrl_8 / rad
                    nu_c = u_c * sc_r
                    nv_c = v_c * sc_r
                    nd = arm_len if abs(d_proj - arm_len) < 2.0 else d_proj
                    vert.ControlNetPoint = rg.Point3d(
                        uv.X*nu_c + vv.X*nv_c + nv.X*nd,
                        uv.Y*nu_c + vv.Y*nv_c + nv.Y*nd,
                        uv.Z*nu_c + vv.Z*nv_c + nv.Z*nd
                    )
            vert = vert.Next

    br = subd.ToBrep(rg.SubDToBrepOptions())
    if br is not None:
        cap = br.CapPlanarHoles(0.05)
        if cap is not None:
            br = cap
        if br.SolidOrientation == rg.BrepSolidOrientation.Inward:
            br.Flip()
    return br

def make_rounded_cube_core(h, r):
    """3D rounded cube [-h, h]^3 with edge/corner radius r — exact square-R5 counterpart to Sphere(0, H)."""
    box = rg.Box(rg.Plane.WorldXY, rg.Interval(-h, h), rg.Interval(-h, h), rg.Interval(-h, h)).ToBrep()
    if r < 0.2:
        return box
    r_c = min(r, h - 0.5)
    eidx = [e.EdgeIndex for e in box.Edges]
    res = rg.Brep.CreateFilletEdges(box, eidx, [r_c]*len(eidx), [r_c]*len(eidx),
                                    rg.BlendType.Fillet, rg.RailType.RollingBall, 0.01)
    if res and len(res) == 1 and res[0].IsSolid:
        return res[0]
    return box

def build_smooth_node_prototype(dirs):
    """Unified line-following connector geometry for BOTH Round and Square R5 tubes:
    - Through-axis (2 opposite dirs): straight tube from -arm_len to +arm_len
    - Single branch (1 dir): straight tube from 0.0 to +arm_len
    - Pure corner (no through-axis: 2-way L, 3-way XYZ): exact tangent corner core at (0,0,0)
      (Sphere(H) for Round, 3D RoundedCube(H, r_corner) for Square R5)
    - Optional smooth RollingBall fillet when fillet_r > 0.5mm
    - Plus hollow chamfered insert spigots on every branch."""
    ax_map = {0: [], 1: [], 2: []}
    for d in dirs:
        v = DIR_VEC[d]
        if abs(v.X) > 0.5: ax_map[0].append(d)
        elif abs(v.Y) > 0.5: ax_map[1].append(d)
        else: ax_map[2].append(d)

    active_axes = [ax for ax in (2, 0, 1) if len(ax_map[ax]) > 0]
    active_axes.sort(key=lambda a: -len(ax_map[a]))
    has_through = any(len(ax_map[a]) == 2 for a in active_axes)

    def _make_union(step_eps):
        bar_parts = []
        for rank, ax in enumerate(active_axes):
            ds = ax_map[ax]
            eps = step_eps * rank
            h_ax = H - eps
            r_ax = max(0.5, r_corner - eps)
            if len(ds) == 2:
                v = rg.Vector3d(1 if ax == 0 else 0, 1 if ax == 1 else 0, 1 if ax == 2 else 0)
                p1 = rg.Point3d(-v.X * arm_len, -v.Y * arm_len, -v.Z * arm_len)
                p2 = rg.Point3d( v.X * arm_len,  v.Y * arm_len,  v.Z * arm_len)
                b_bar = make_solid_branch_bar(p1, p2, v, h_ax, r_ax)
                if b_bar is not None: bar_parts.append(b_bar)
            else:
                v = DIR_VEC[ds[0]]
                p1 = rg.Point3d.Origin
                p2 = rg.Point3d(v.X * arm_len, v.Y * arm_len, v.Z * arm_len)
                b_bar = make_solid_branch_bar(p1, p2, v, h_ax, r_ax)
                if b_bar is not None: bar_parts.append(b_bar)
        if not has_through:
            h_core = H + (0.01 if step_eps > 0 else 0.0)
            if is_round:
                bar_parts.append(rg.Sphere(rg.Point3d.Origin, h_core).ToBrep())
            else:
                bar_parts.append(make_rounded_cube_core(h_core, r_corner))
        if len(bar_parts) == 1:
            return bar_parts[0]
        u = rg.Brep.CreateBooleanUnion(bar_parts, 0.01)
        if u and len(u) == 1 and u[0].IsSolid:
            u[0].MergeCoplanarFaces(0.01)
            return u[0]
        return None

    use_fillet = (fillet_r > 0.5)
    body = _make_union(0.03 if use_fillet else 0.0)
    if body is None:
        body = _make_union(0.02)

    if body is not None and use_fillet:
        eidx = []
        for e in body.Edges:
            if e.Valence != rg.EdgeAdjacency.Interior:
                continue
            adj = e.AdjacentFaces()
            if len(adj) != 2 or adj[0] == adj[1]:
                continue
            mid = e.PointAt(e.Domain.Mid)
            if max(abs(mid.X), abs(mid.Y), abs(mid.Z)) >= arm_len - 2.0:
                continue
            if is_round:
                eidx.append(e.EdgeIndex)
            else:
                f0, f1 = body.Faces[adj[0]], body.Faces[adj[1]]
                ok0, u0, v0 = f0.ClosestPoint(mid)
                ok1, u1, v1 = f1.ClosestPoint(mid)
                if ok0 and ok1:
                    n0 = f0.NormalAt(u0, v0)
                    n1 = f1.NormalAt(u1, v1)
                    if f0.OrientationIsReversed: n0.Reverse()
                    if f1.OrientationIsReversed: n1.Reverse()
                    if (n0 * n1) < 0.94:
                        eidx.append(e.EdgeIndex)
        if len(eidx) > 0:
            for mult in (1.0, 0.7, 0.45):
                r_try = max(1.0, fillet_r * mult)
                res = rg.Brep.CreateFilletEdges(body, eidx, [r_try]*len(eidx), [r_try]*len(eidx),
                                                rg.BlendType.Fillet, rg.RailType.RollingBall, 0.01)
                if res and len(res) == 1 and res[0].IsSolid:
                    body = res[0]
                    break

    # Kabelkanaal door de kern: verbindt alle armen (bedrading spots/ambient), Ø = cable_channel
    if body is not None and cable_channel > 0.5:
        ch = []
        for d_key in dirs:
            v = DIR_VEC[d_key]
            pl_ch = rg.Plane(rg.Point3d(-v.X * cable_channel * 0.5, -v.Y * cable_channel * 0.5, -v.Z * cable_channel * 0.5), v)
            cyl = rg.Cylinder(rg.Circle(pl_ch, cable_channel * 0.5), arm_len + cable_channel * 0.5 + 1.0).ToBrep(True, True)
            if cyl is not None:
                ch.append(cyl)
        if ch:
            res = rg.Brep.CreateBooleanDifference([body], ch, 0.02)
            if res and len(res) == 1 and res[0].IsSolid:
                body = res[0]

    parts = []
    if body is not None:
        parts.append(body)

    # Add hollow chamfered spigots with exact lock/tap holes for each branch
    for d_key in dirs:
        sp = build_spigot_brep(d_key)
        if sp is not None:
            parts.append(sp)

    # Add integrated hidden M5 panel mounting tabs in inner 90-deg corners
    parts.extend(build_panel_mount_tabs(dirs))

    return parts

# Build each TRUE unique canonical 3D-printed node type ONCE, then rotate & translate to every junction!
proto_cache = {}
all_node_breps = []

for n_info in layout["nodes"]:
    tkey = n_info["type_key"]
    if tkey not in proto_cache:
        proto_cache[tkey] = build_smooth_node_prototype(n_info["canon_dirs"])
    px, py, pz = n_info["pos"]
    R = n_info["rot"]
    xform = rg.Transform.Identity
    xform.M00, xform.M01, xform.M02, xform.M03 = float(R[0][0]), float(R[0][1]), float(R[0][2]), float(px)
    xform.M10, xform.M11, xform.M12, xform.M13 = float(R[1][0]), float(R[1][1]), float(R[1][2]), float(py)
    xform.M20, xform.M21, xform.M22, xform.M23 = float(R[2][0]), float(R[2][1]), float(R[2][2]), float(pz)
    for b in proto_cache[tkey]:
        dup = b.DuplicateBrep()
        dup.Transform(xform)
        all_node_breps.append(dup)

# ---------------------------------------------------------------------------
# Node Showcase (unique 3D-printable node catalog beside bed)
# ---------------------------------------------------------------------------
showcase_breps = []
if show_showcase and len(proto_cache) > 0:
    base_x = layout["L_c"] + 550.0
    base_y = 0.0
    spacing = max(320.0, (arm_len + spigot_len) * 2.4)
    idx = 0
    for tkey in sorted(proto_cache.keys()):
        col = idx % 3
        row = idx // 3
        cx = base_x + col * spacing
        cy = base_y + row * spacing
        cz = arm_len + spigot_len + 20.0
        xf = rg.Transform.Translation(cx, cy, cz)
        for b in proto_cache[tkey]:
            dup = b.DuplicateBrep()
            dup.Transform(xf)
            showcase_breps.append(dup)
        idx += 1

# Build protective floor foot caps (afdekdoppen) for every free leg end touching the floor!
foot_caps = layout.get("foot_caps", [])
if foot_caps:
    cap_h = 12.0
    cham = 2.5
    cap_proto = []
    c_bot = build_profile_curve(rg.Plane.WorldXY, H - cham, max(1.0, r_corner - cham), is_round)
    c_mid = build_profile_curve(rg.Plane(rg.Point3d(0, 0, cham), rg.Vector3d.ZAxis), H, r_corner, is_round)
    c_top = build_profile_curve(rg.Plane(rg.Point3d(0, 0, cap_h), rg.Vector3d.ZAxis), H, r_corner, is_round)
    lofts = rg.Brep.CreateFromLoft([c_bot, c_mid, c_top], rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if lofts and len(lofts) > 0:
        cap_b = lofts[0].CapPlanarHoles(0.01)
        if cap_b is not None:
            cap_proto.append(cap_b)
    r_in = max(4.0, H - wall - 0.35)
    c_sp = build_profile_curve(rg.Plane(rg.Point3d(0, 0, cap_h), rg.Vector3d.ZAxis), r_in, max(1.0, r_corner - wall), is_round)
    sp_ext = rg.Extrusion.Create(c_sp, 18.0, True)
    if sp_ext is not None:
        cap_proto.append(sp_ext.ToBrep())

    for fp in foot_caps:
        xf_f = rg.Transform.Translation(float(fp[0]), float(fp[1]), float(fp[2]))
        for cb in cap_proto:
            cbc = cb.DuplicateBrep()
            cbc.Transform(xf_f)
            all_node_breps.append(cbc)

node_geometry = all_node_breps
showcase_geometry = showcase_breps
'''

# ---------------------------------------------------------------------------
# NODE 3: Hollow Tubes (exact 40/50/60mm Round or R5 Square, 3mm wall) & Slats
# ---------------------------------------------------------------------------
TUBES_SOURCE = r'''
import math
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
shape = str(layout["shape"])
wall = float(layout["wall"])
r_corner = float(layout["r_corner"])
explode = float(layout["explode"])
spigot_len = float(layout.get("spigot_len", 50.0))
joint_gap = float(layout.get("joint_gap", 0.5))
lock_mode = str(layout.get("node_lock_mode", "blind_tap"))
is_round = (shape == "round")

def make_tube_lock_cutters(p1, p2, dvec, role, L_c_val):
    """Build exact laser-cut lock hole cutters at both node-mating ends of a hollow tube.
    Matches the 3D-printed spigot tap/through-bolt positions to 0.00mm!
    - Horizontal tubes: holes on underside (-Z) -> 100% hidden & clear of slats/mattress/panels
    - Vertical posts: holes on bed-inward X face -> 100% hidden & clear of side panels
    - Skips free floor leg ends (with foot caps) and welded ladder rungs."""
    if role in ("ladder_rung", "ladder_stile") or explode > 0.5:
        return []
    pt1 = rg.Point3d(*p1)
    pt2 = rg.Point3d(*p2)
    vec = pt2 - pt1
    L = vec.Length
    if L < 35.0:
        return []
    z_ax = rg.Vector3d(vec)
    z_ax.Unitize()

    is_vert = abs(dvec[2]) > 0.9
    if is_vert:
        # Face inward along X toward bed center (never outward, never blocked by side panels)
        in_x = 1.0 if pt1.X < L_c_val * 0.5 else -1.0
        hole_dir = rg.Vector3d(in_x, 0.0, 0.0)
    else:
        # Always on underside (-Z) of horizontal tubes -> invisible & clear of slats/panels!
        hole_dir = rg.Vector3d(0.0, 0.0, -1.0)

    # Posities gelijk aan de PPA-CF insteekpen (uit de hoog-belaste wortelzone geschoven)
    if spigot_len >= 50.0:
        d_pair = [22.0, 40.0]
    elif spigot_len >= 42.0:
        d_pair = [16.0, 34.0]
    else:
        d_pair = [max(10.0, (spigot_len - joint_gap) * 0.5)]
    if lock_mode == "through_bolt":
        d_list = [min(30.0, max(14.0, (spigot_len - joint_gap) * 0.55))]
        r_hole = 4.15  # Ø8.3mm for M8 through-bolt / sleeve nut
    elif lock_mode == "grub_lock":
        d_list = d_pair
        r_hole = 3.20  # Ø6.4mm: M6 stelschroef in messing insert
    else:
        # blind_tap: Ø6,6 doorlaat (middel) voor M6-bout in het zelf getapte gat van de PPA-CF pen
        d_list = d_pair
        r_hole = 3.30

    cutters = []
    # Check both tube ends: skip bottom end of a free-standing floor post (Z < 20mm)
    ends = []
    if not (role == "post" and pt1.Z < 20.0):
        ends.append((pt1, z_ax))
    if not (role == "post" and pt2.Z < 20.0):
        ends.append((pt2, -z_ax))

    for p_end, dir_in in ends:
        for d_off in d_list:
            if d_off > L * 0.45:
                continue
            p_ctr = p_end + dir_in * d_off
            if lock_mode == "through_bolt":
                # Cut through BOTH opposite walls of the tube
                pl_c = rg.Plane(p_ctr - hole_dir * (H + 4.0), hole_dir)
                cyl = rg.Cylinder(rg.Circle(pl_c, r_hole), 2.0 * (H + 4.0)).ToBrep(True, True)
                if cyl is not None:
                    cutters.append(cyl)
            else:
                # Cut ONLY the single hidden/underside wall (H - wall - 2 .. H + 4)
                pl_c = rg.Plane(p_ctr + hole_dir * (H - wall - 2.0), hole_dir)
                cyl = rg.Cylinder(rg.Circle(pl_c, r_hole), wall + 6.0).ToBrep(True, True)
                if cyl is not None:
                    cutters.append(cyl)
    return cutters

def make_profile(plane, half_size, radius):
    if is_round:
        return rg.Circle(plane, half_size).ToNurbsCurve()
    rect = rg.Rectangle3d(plane, rg.Interval(-half_size, half_size), rg.Interval(-half_size, half_size))
    crv = rect.ToNurbsCurve()
    if radius > 0.2:
        f = rg.Curve.CreateFilletCornersCurve(crv, radius, 0.01, 0.01)
        if f is not None:
            return f
    return crv

def make_hollow_tube(p1, p2, allow_explode=True):
    pt1 = rg.Point3d(*p1)
    pt2 = rg.Point3d(*p2)
    vec = pt2 - pt1
    L = vec.Length
    if L < 2.0:
        return None
    z_ax = rg.Vector3d(vec)
    z_ax.Unitize()

    if allow_explode and explode > 0.5:
        retract = min(explode, L * 0.28)
        pt1 = pt1 + z_ax * retract
        pt2 = pt2 - z_ax * retract
        L = (pt2 - pt1).Length
        if L < 2.0:
            return None

    # Stable perpendicular frame
    if abs(z_ax.Z) < 0.9:
        x_ax = rg.Vector3d.CrossProduct(rg.Vector3d(0, 0, 1), z_ax)
    else:
        x_ax = rg.Vector3d.CrossProduct(rg.Vector3d(1, 0, 0), z_ax)
    x_ax.Unitize()
    y_ax = rg.Vector3d.CrossProduct(z_ax, x_ax)

    pl1 = rg.Plane(pt1, x_ax, y_ax)
    pl2 = rg.Plane(pt2, x_ax, y_ax)

    c_out1 = make_profile(pl1, H, r_corner)
    c_out2 = make_profile(pl2, H, r_corner)

    h_in = max(2.0, H - wall)
    r_in = max(0.5, r_corner - wall)
    c_in1 = make_profile(pl1, h_in, r_in)
    c_in2 = make_profile(pl2, h_in, r_in)

    lo_out = rg.Brep.CreateFromLoft([c_out1, c_out2], rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    lo_in  = rg.Brep.CreateFromLoft([c_in1,  c_in2],  rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Straight, False)
    if not lo_out or not lo_in:
        return None
    b_out = lo_out[0]
    b_in  = lo_in[0]
    b_in.Flip()

    cap1 = rg.Brep.CreatePlanarBreps([c_out1, c_in1], 0.01)
    cap2 = rg.Brep.CreatePlanarBreps([c_out2, c_in2], 0.01)
    pieces = [b_out, b_in]
    if cap1: pieces.extend(cap1)
    if cap2: pieces.extend(cap2)
    joined = rg.Brep.JoinBreps(pieces, 0.05)
    if joined and len(joined) == 1:
        b = joined[0]
        if b.SolidOrientation == rg.BrepSolidOrientation.Inward:
            b.Flip()
        return b
    return b_out.CapPlanarHoles(0.01)

# Precompute slat X intervals for laser-cut top pockets in horizontal bed rails (IMG_7943!)
W_c = float(layout["W_c"])
L_in = float(layout["L_in"])
slat_count = int(layout["slat_count"])
slat_w = float(layout.get("slat_w", 69.0))
slat_t = float(layout.get("slat_t", 19.0))
slat_gap = (L_in - slat_count * slat_w) / float(slat_count + 1)
pocket_depth = min(S * 0.45, 22.0)

slat_xs = [H + slat_gap + i * (slat_w + slat_gap) for i in range(slat_count)]

db_info = layout.get("double_bed", None)
db_slat_ys = []
if db_info is not None:
    db_sc = int(db_info["slat_count"])
    db_sg = (float(db_info["L_in"]) - db_sc * slat_w) / float(db_sc + 1)
    db_y0 = float(db_info["y0"])
    db_slat_ys = [db_y0 + H + db_sg + i * (slat_w + db_sg) for i in range(db_sc)]

lighting = layout.get("lighting", {})
ambient_slots = [sl for sl in lighting.get("ambient_slots", []) if not sl.get("in_wood", False)]
reading_spots = [sp for sp in lighting.get("spots", []) if not sp.get("in_wood", False)]

def make_pill_slot_brep(sl, d_start, d_end, w_shrink=0.0, l_shrink=0.0):
    """Build a stadium/pill-shaped solid for either a vertical (axis='Z') or horizontal (axis='X') ambient slot."""
    axis = sl.get("axis", "Z")
    width = max(4.0, float(sl["width"]) - w_shrink)
    d = sl["dir"]
    n_vec = rg.Vector3d(float(d[0]), float(d[1]), float(d[2]) if len(d) > 2 else 0.0)
    n_vec.Unitize()
    if axis == "X":
        x0, x1 = float(sl["x0"]) + l_shrink, float(sl["x1"]) - l_shrink
        length = x1 - x0
        if length < width + 2.0:
            return None
        u_vec = rg.Vector3d(1.0, 0.0, 0.0)
        v_vec = rg.Vector3d.CrossProduct(n_vec, u_vec)
        v_vec.Unitize()
        cx = (x0 + x1) * 0.5
        cy, cz = float(sl["y"]), float(sl["z"])
        p_orig = rg.Point3d(cx + n_vec.X * d_start, cy + n_vec.Y * d_start, cz + n_vec.Z * d_start)
        pl = rg.Plane(p_orig, u_vec, v_vec)
        rect = rg.Rectangle3d(pl, rg.Interval(-length * 0.5, length * 0.5), rg.Interval(-width * 0.5, width * 0.5)).ToNurbsCurve()
    else:
        z0, z1 = float(sl["z0"]) + l_shrink, float(sl["z1"]) - l_shrink
        length = z1 - z0
        if length < width + 2.0:
            return None
        u_vec = rg.Vector3d(-n_vec.Y, n_vec.X, 0.0)
        v_vec = rg.Vector3d(0.0, 0.0, 1.0)
        px, py = float(sl["post"][0]), float(sl["post"][1])
        zc = (z0 + z1) * 0.5
        p_orig = rg.Point3d(px + n_vec.X * d_start, py + n_vec.Y * d_start, zc)
        pl = rg.Plane(p_orig, u_vec, v_vec)
        rect = rg.Rectangle3d(pl, rg.Interval(-width * 0.5, width * 0.5), rg.Interval(-length * 0.5, length * 0.5)).ToNurbsCurve()
    crv = rg.Curve.CreateFilletCornersCurve(rect, width * 0.49, 0.01, 0.01)
    if crv is None:
        crv = rect
    ext = rg.Extrusion.Create(crv, d_end - d_start, True)
    return ext.ToBrep() if ext is not None else None

def cut_pockets_from_tube(tube_brep, cutters):
    """Laser-cut pockets out of a hollow tube with batch attempt + sequential fallback so NO rail is ever left uncut."""
    if not cutters:
        return [tube_brep]
    diff = rg.Brep.CreateBooleanDifference([tube_brep], cutters, 0.01)
    if diff and len(diff) >= 1:
        return list(diff)
    cur = [tube_brep]
    for c in cutters:
        nxt = rg.Brep.CreateBooleanDifference(cur, [c], 0.01)
        if nxt and len(nxt) >= 1:
            cur = list(nxt)
    return cur

tube_breps = []
for t in layout["tubes"]:
    role = t.get("role", "")
    b = make_hollow_tube(t["start"], t["end"], allow_explode=(role != "ladder_rung_welded"))
    if b is None:
        continue
    # Cut laser-cut ambient light slots into vertical corner posts!
    dvec = t["dir"]
    lock_cutters = make_tube_lock_cutters(t["start"], t["end"], dvec, role, float(layout["L_c"]))
    if role == "post" and abs(dvec[2]) > 0.9 and len(ambient_slots) > 0:
        px = t["start"][0]
        py = t["start"][1]
        z_lo = min(t["start"][2], t["end"][2])
        z_hi = max(t["start"][2], t["end"][2])
        slot_cutters = list(lock_cutters)
        for sl in ambient_slots:
            if sl.get("axis", "Z") == "Z" and abs(sl["post"][0] - px) < 2.0 and abs(sl["post"][1] - py) < 2.0:
                if sl["z0"] > z_lo + 4.0 and sl["z1"] < z_hi - 4.0:
                    cb = make_pill_slot_brep(sl, 0.0, H + 6.0)
                    if cb is not None:
                        slot_cutters.append(cb)
        if len(slot_cutters) > 0:
            tube_breps.extend(cut_pockets_from_tube(b, slot_cutters))
            continue
    # Cut laser-cut horizontal ambient slots into X-axis rails (upper/lower underside & upper back guardrail!)
    x_ambient_cutters = []
    if abs(dvec[0]) > 0.9 and len(ambient_slots) > 0:
        x_lo = min(t["start"][0], t["end"][0])
        x_hi = max(t["start"][0], t["end"][0])
        y_r, z_r = t["start"][1], t["start"][2]
        for sl in ambient_slots:
            if sl.get("axis") == "X" and role in sl.get("roles", []):
                if abs(float(sl["y"]) - y_r) < 2.0 and abs(float(sl["z"]) - z_r) < 2.0:
                    if sl["x0"] > x_lo + 4.0 and sl["x1"] < x_hi - 4.0:
                        cb = make_pill_slot_brep(sl, 0.0, H + 6.0)
                        if cb is not None:
                            x_ambient_cutters.append(cb)
    # Middenligger (vanaf 140 cm breed): latten-helften rusten in sleuven over de volle breedte van de koker
    if role == "center_rail" and abs(dvec[0]) > 0.9 and explode < 1.0:
        x_lo = min(t["start"][0], t["end"][0])
        x_hi = max(t["start"][0], t["end"][0])
        y_c = t["start"][1]
        z_rail = t["start"][2]
        y_int = rg.Interval(y_c - H - 5.0, y_c + H + 5.0)
        z_int = rg.Interval(z_rail + H - slat_t - 1.0, z_rail + H + 5.0)
        cutters = list(lock_cutters)
        for xs in slat_xs:
            if (xs + slat_w) > x_lo + 0.5 and xs < x_hi - 0.5:
                cutters.append(rg.Box(rg.Plane.WorldXY, rg.Interval(xs - 1.0, xs + slat_w + 1.0), y_int, z_int).ToBrep())
        tube_breps.extend(cut_pockets_from_tube(b, cutters))
        continue
    # Cut clean laser-cut top slat pockets into horizontal bed rails (matching IMG_7943!)
    if role in ("lower_rail", "upper_rail") and abs(dvec[0]) > 0.9 and explode < 1.0:
        x_lo = min(t["start"][0], t["end"][0])
        x_hi = max(t["start"][0], t["end"][0])
        y_rail = t["start"][1]
        z_rail = t["start"][2]
        if y_rail < W_c * 0.5:
            y_int = rg.Interval(H - pocket_depth - 0.5, H + 5.0)
        else:
            y_int = rg.Interval(W_c - H - 5.0, W_c - H + pocket_depth + 0.5)
        z_int = rg.Interval(z_rail + H - slat_t - 1.0, z_rail + H + 5.0)
        cutters = list(lock_cutters) + list(x_ambient_cutters)
        for xs in slat_xs:
            # Cut EVERY slat that overlaps this rail segment (even near rail ends!)
            if (xs + slat_w) > x_lo + 0.5 and xs < x_hi - 0.5:
                cutters.append(rg.Box(rg.Plane.WorldXY,
                                      rg.Interval(xs - 1.0, xs + slat_w + 1.0),
                                      y_int, z_int).ToBrep())
        if len(cutters) > 0:
            tube_breps.extend(cut_pockets_from_tube(b, cutters))
            continue
    elif len(x_ambient_cutters) > 0:
        tube_breps.extend(cut_pockets_from_tube(b, list(lock_cutters) + list(x_ambient_cutters)))
        continue
    elif role in ("db_side_rail", "db_center_rail") and db_info is not None and abs(dvec[1]) > 0.9 and explode < 1.0:
        y_lo = min(t["start"][1], t["end"][1])
        y_hi = max(t["start"][1], t["end"][1])
        x_rail = t["start"][0]
        z_rail = t["start"][2]
        if role == "db_center_rail":
            x_int = rg.Interval(x_rail - H - 5.0, x_rail + H + 5.0)
        elif x_rail < float(db_info["xm"]):
            x_int = rg.Interval(x_rail + H - pocket_depth - 0.5, x_rail + H + 5.0)
        else:
            x_int = rg.Interval(x_rail - H - 5.0, x_rail - H + pocket_depth + 0.5)
        z_int = rg.Interval(z_rail + H - slat_t - 1.0, z_rail + H + 5.0)
        cutters = list(lock_cutters)
        for ys in db_slat_ys:
            if (ys + slat_w) > y_lo + 0.5 and ys < y_hi - 0.5:
                cutters.append(rg.Box(rg.Plane.WorldXY,
                                      x_int,
                                      rg.Interval(ys - 1.0, ys + slat_w + 1.0),
                                      z_int).ToBrep())
        if len(cutters) > 0:
            tube_breps.extend(cut_pockets_from_tube(b, cutters))
            continue
    elif len(lock_cutters) > 0:
        tube_breps.extend(cut_pockets_from_tube(b, lock_cutters))
        continue
    tube_breps.append(b)

# Build reading spot housings in the EXACT SAME tube profile & frame material, mounted directly onto the tubes!
for sp in reading_spots:
    mx, my, mz = sp["mount"]
    dx, dy, dz = sp["dir"]
    d_vec = rg.Vector3d(dx, dy, dz)
    d_vec.Unitize()
    if abs(d_vec.Z) > 0.8:
        # Downward ceiling/under-bunk spot mounted to underside of horizontal rail
        u_ax = rg.Vector3d(1.0, 0.0, 0.0)
        v_ax = rg.Vector3d.CrossProduct(d_vec, u_ax)
        v_ax.Unitize()
        ah = sp.get("aim_hint", [0.0, -0.35, -0.94])
        aim = rg.Vector3d(float(ah[0]), float(ah[1]), float(ah[2]))
        aim.Unitize()
    else:
        u_ax = rg.Vector3d(-d_vec.Y, d_vec.X, 0.0)
        v_ax = rg.Vector3d(0.0, 0.0, 1.0)
        aim = rg.Vector3d(d_vec.X * 0.848, d_vec.Y * 0.848, -0.530)
        aim.Unitize()
    # 1. Short collar arm directly flush against the tube wall
    arm_h = max(12.0, H * 0.56)
    arm_r = max(2.0, r_corner * 0.6)
    p_wall = rg.Point3d(mx + d_vec.X * (H - 2.0), my + d_vec.Y * (H - 2.0), mz + d_vec.Z * (H - 2.0))
    pl_arm = rg.Plane(p_wall, u_ax, v_ax)
    c_arm = make_profile(pl_arm, arm_h, arm_r)
    ext_arm = rg.Extrusion.Create(c_arm, 26.0, True)
    if ext_arm is not None:
        tube_breps.append(ext_arm.ToBrep())
    # 2. Angled tubular spot head (same Round / Square R5 profile!)
    head_h = max(16.0, H * 0.72)
    head_r = max(2.5, r_corner * 0.75)
    v_head = rg.Vector3d.CrossProduct(aim, u_ax)
    v_head.Unitize()
    p_head = rg.Point3d(mx + d_vec.X * (H + 20.0), my + d_vec.Y * (H + 20.0), mz + d_vec.Z * (H + 20.0))
    pl_head = rg.Plane(p_head, u_ax, v_head)
    c_head = make_profile(pl_head, head_h, head_r)
    ext_head = rg.Extrusion.Create(c_head, 68.0, True)
    if ext_head is not None:
        tube_breps.append(ext_head.ToBrep())

# Stalen hoofdbord: 3 mm plaat in framekleur, midden tussen de kokers van het hoofdeinde (x = L_c)
if layout.get("has_headboard", False) and str(layout.get("headboard_material", "wood")) == "steel" and layout.get("z_head") is not None:
    L_c_hb = float(layout["L_c"])
    zh0 = float(layout["z_low"]) + H
    zh1 = float(layout["z_head"]) - H
    if zh1 > zh0 + 40.0:
        tube_breps.append(rg.Box(rg.Plane.WorldXY, rg.Interval(L_c_hb - 1.5, L_c_hb + 1.5),
                                 rg.Interval(H, W_c - H), rg.Interval(zh0, zh1)).ToBrep())

# ---------------------------------------------------------------------------
# Tube Parts Showcase (all cut tubes laid out neatly beside bed, sorted long -> short)
# ---------------------------------------------------------------------------
if bool(layout.get("show_tube_showcase", False)):
    base_x = float(layout["L_c"]) + 550.0
    base_y = 1150.0
    pitch_y = S + 45.0
    sorted_tubes = sorted(layout.get("tubes", []), key=lambda t: -float(t.get("cut_len", 0.0)))
    for idx, t in enumerate(sorted_tubes):
        clen = float(t.get("cut_len", 0.0))
        if clen < 2.0:
            continue
        p1 = rg.Point3d(base_x, base_y + idx * pitch_y, H)
        p2 = rg.Point3d(base_x + clen, base_y + idx * pitch_y, H)
        tb = make_hollow_tube(p1, p2, allow_explode=False)
        if tb is not None:
            tube_breps.append(tb)

tube_geometry = tube_breps
'''

SLATS_SOURCE = r'''
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
W_in = float(layout["W_in"])
L_in = float(layout["L_in"])
slat_count = int(layout["slat_count"])
slat_w = float(layout.get("slat_w", 69.0))
slat_t = float(layout.get("slat_t", 19.0))
concept = str(layout["concept"])

# Exact ~66mm gap between 69mm-wide, 19mm-thick slats;
# Top of slats is 100% FLUSH with top of horizontal tubes (z_deck + H),
# recessed into the inner top pockets of front & back rail tubes (IMG_7943)!
slat_gap = (L_in - slat_count * slat_w) / float(slat_count + 1)
pocket_depth = min(S * 0.45, 22.0)

decks = []
if concept in ("bunk", "cabin", "single"):
    decks.append(float(layout["z_low"]))
if layout["z_high"] is not None:
    decks.append(float(layout["z_high"]))

# Vanaf 140 cm breed: latten in twee helften, die elkaar halverwege in de middenligger raken (2 mm naad)
center_support = bool(layout.get("center_support", False))
y_spans = [(H - pocket_depth + 1.0, H + W_in + pocket_depth - 1.0)]
if center_support:
    y_mid = (W_in + S) * 0.5
    y_spans = [(H - pocket_depth + 1.0, y_mid - 1.0), (y_mid + 1.0, H + W_in + pocket_depth - 1.0)]
slat_breps = []
for z_deck in decks:
    z_top = z_deck + H
    z_bot = z_top - slat_t
    for i in range(slat_count):
        xs = H + slat_gap + i * (slat_w + slat_gap)
        for (ya, yb) in y_spans:
            box = rg.Box(
                rg.Plane.WorldXY,
                rg.Interval(xs, xs + slat_w),
                rg.Interval(ya, yb),
                rg.Interval(z_bot, z_top)
            )
            slat_breps.append(box.ToBrep())

# Integrated flush slats for the 90° perpendicular 140x200 double bed under loft!
db_info = layout.get("double_bed", None)
if db_info is not None:
    db_sc = int(db_info["slat_count"])
    db_sg = (float(db_info["L_in"]) - db_sc * slat_w) / float(db_sc + 1)
    db_x0 = float(db_info["x0"])
    db_x1 = float(db_info["x1"])
    db_y0 = float(db_info["y0"])
    z_top = float(db_info["z_db"]) + H
    z_bot = z_top - slat_t
    for i in range(db_sc):
        ys = db_y0 + H + db_sg + i * (slat_w + db_sg)
        box = rg.Box(
            rg.Plane.WorldXY,
            rg.Interval(db_x0 + H - pocket_depth + 1.0, db_x1 - H + pocket_depth - 1.0),
            rg.Interval(ys, ys + slat_w),
            rg.Interval(z_bot, z_top)
        )
        slat_breps.append(box.ToBrep())

# ---------------------------------------------------------------------------
# Slat Parts Showcase (all wooden slats laid flat & neatly spaced beside bed)
# ---------------------------------------------------------------------------
if bool(layout.get("show_slat_showcase", False)):
    base_x = float(layout["L_c"]) + 1750.0
    base_y = 0.0
    pitch_x = slat_w + 26.0
    slat_len_main = (y_spans[0][1] - y_spans[0][0])
    idx_s = 0
    for _ in decks:
        for _i in range(slat_count * len(y_spans)):
            xs = base_x + idx_s * pitch_x
            box = rg.Box(
                rg.Plane.WorldXY,
                rg.Interval(xs, xs + slat_w),
                rg.Interval(base_y, base_y + slat_len_main),
                rg.Interval(0.0, slat_t)
            )
            slat_breps.append(box.ToBrep())
            idx_s += 1
    if db_info is not None:
        db_sc = int(db_info["slat_count"])
        db_w_len = float(db_info["W_in"]) + 2.0 * (pocket_depth - 1.0)
        for _i in range(db_sc):
            xs = base_x + idx_s * pitch_x
            box = rg.Box(
                rg.Plane.WorldXY,
                rg.Interval(xs, xs + slat_w),
                rg.Interval(base_y, base_y + db_w_len),
                rg.Interval(0.0, slat_t)
            )
            slat_breps.append(box.ToBrep())
            idx_s += 1

slat_geometry = slat_breps
'''

# ---------------------------------------------------------------------------
# NODE 4: Modular Panels & Add-ons (Enclosure, Drawers, Nightstands, Mattress, Lights, Desk)
# ---------------------------------------------------------------------------
ADDONS_SOURCE = r'''
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
W_c = float(layout["W_c"])
L_c = float(layout["L_c"])
W_in = float(layout["W_in"])
L_in = float(layout["L_in"])
z_foot = float(layout["z_foot"])
z_low = float(layout["z_low"])
z_high = layout["z_high"]
z_top = float(layout["z_top"])
concept = str(layout["concept"])
panels = layout["panels"]
addons = layout["addons"]

panel_breps = []
addon_breps = []
mattress_breps = []
light_breps = []

pt = 18.0  # 18mm panels centered BETWEEN the tubes (on tube centerlines!)
pt_h = pt * 0.5

# 1. Enclosure Panels — PER VAK: elk paneel zit tussen de kokers die het vak omsluiten
#    (bv. stapelbed achterwand = onder-vak + boven-vak + reling-vak), nooit één reuzenplaat over een ligger heen.
tubes_all = layout.get("tubes", [])

def _plane_grid(fixed_ax, fixed_val, run_ax, run_lo, run_hi, z_lo, z_hi):
    """Vakken in een verticaal vlak (fixed_ax = 0 voor x-vlak, 1 voor y-vlak).
    Horizontale kokers in het vlak -> z-niveaus; verticale kokers in het vlak -> verdeling langs run_ax.
    Geeft [(r0, r1, z0, z1)] op hartlijnen."""
    levels = set()
    verts = []
    for t in tubes_all:
        s0, e0 = t["start"], t["end"]
        if abs(s0[fixed_ax] - fixed_val) > 1.0 or abs(e0[fixed_ax] - fixed_val) > 1.0:
            continue
        if abs(s0[2] - e0[2]) < 1.0 and abs(s0[run_ax] - e0[run_ax]) > 1.0:
            zl = round(s0[2], 1)
            if z_lo - 1.0 <= zl <= z_hi + 1.0:
                levels.add(zl)
        elif abs(s0[2] - e0[2]) > 1.0 and abs(s0[run_ax] - e0[run_ax]) < 1.0:
            verts.append((round(s0[run_ax], 1), min(s0[2], e0[2]), max(s0[2], e0[2])))
    zs = sorted(levels)
    cells = []
    for za, zb in zip(zs[:-1], zs[1:]):
        if zb - za < S + 40.0:
            continue
        zm = (za + zb) * 0.5
        cuts = {round(run_lo, 1), round(run_hi, 1)}
        for rv, v0, v1 in verts:
            if run_lo + 1.0 < rv < run_hi - 1.0 and v0 - arm_tol <= zm <= v1 + arm_tol:
                cuts.add(rv)
        cs = sorted(cuts)
        for ra, rb in zip(cs[:-1], cs[1:]):
            if rb - ra > S + 40.0:
                cells.append((ra, rb, za, zb))
    return cells

arm_tol = float(layout.get("arm_len", S * 1.25)) + 2.0
panel_cells = {"back": [], "left": [], "right": []}
if panels.get("back", False):
    panel_cells["back"] = _plane_grid(1, W_c, 0, 0.0, L_c, z_low, z_top)
if panels.get("left", False):
    panel_cells["left"] = _plane_grid(0, 0.0, 1, 0.0, W_c, z_low, z_top)
if panels.get("right", False):
    panel_cells["right"] = _plane_grid(0, L_c, 1, 0.0, W_c, z_low, z_top)
for (ra, rb, za, zb) in panel_cells["back"]:
    panel_breps.append(rg.Box(rg.Plane.WorldXY, rg.Interval(ra + H, rb - H), rg.Interval(W_c - pt_h, W_c + pt_h),
                              rg.Interval(za + H, zb - H)).ToBrep())
for key, xv in (("left", 0.0), ("right", L_c)):
    for (ra, rb, za, zb) in panel_cells[key]:
        panel_breps.append(rg.Box(rg.Plane.WorldXY, rg.Interval(xv - pt_h, xv + pt_h), rg.Interval(ra + H, rb - H),
                                  rg.Interval(za + H, zb - H)).ToBrep())
z_p_bot = z_low + H
z_p_top = z_top - H
if panels.get("roof", False) and (concept != "single" or layout.get("has_canopy", False)):
    b = rg.Box(rg.Plane.WorldXY,
               rg.Interval(H, L_c - H),
               rg.Interval(H, W_c - H),
               rg.Interval(z_top - pt_h, z_top + pt_h)).ToBrep()
    panel_breps.append(b)

# 1b. Hoofdbord (enkel bed / hemelbed) aan het HOOFDEINDE x = L_c — hout hier; staal wordt in de frame-node gebouwd
z_head = layout.get("z_head", None)
hb_mat = str(layout.get("headboard_material", "wood"))
hb_cells = []
if layout.get("has_headboard", False) and z_head is not None:
    zh_bot = z_low + H
    zh_top = float(z_head) - H
    if zh_top > zh_bot + 40.0:
        hb_cells.append((H, W_c - H, zh_bot, zh_top))
        if hb_mat == "wood":
            panel_breps.append(rg.Box(rg.Plane.WorldXY,
                                      rg.Interval(L_c - pt_h, L_c + pt_h),
                                      rg.Interval(H, W_c - H),
                                      rg.Interval(zh_bot, zh_top)).ToBrep())

# 1c. Voetenbankje: plaat tussen de doorlopende liggers, bovenkant gelijk met de kokers (zoals de latten)
fb = layout.get("footbench", None)
fb_cells = []
if fb:
    fx0, fx1 = float(fb["x0"]), float(fb["x1"])
    zf = float(fb["z"])
    y_cuts = [0.0, W_c]
    if layout.get("center_support", False):
        y_cuts = [0.0, W_c * 0.5, W_c]
    for ya, yb in zip(y_cuts[:-1], y_cuts[1:]):
        fb_cells.append((fx0 + H, fx1 - H, ya + H, yb - H))
        panel_breps.append(rg.Box(rg.Plane.WorldXY,
                                  rg.Interval(fx0 + H, fx1 - H),
                                  rg.Interval(ya + H, yb - H),
                                  rg.Interval(zf + H - pt, zf + H)).ToBrep())

# (Under-bed drawers are now built in dedicated NODE_DRAWERS_ID for live Steel/Wood material switching!)

# 3. Nachtplankjes 35 x 30 cm (posities uit de layout: hoofdeinde, of voeteneinde als de trap in de weg zit)
for ns in layout.get("nightstands", []) or []:
    z0n = float(ns["z"])
    tray = rg.Box(rg.Plane.WorldXY,
                  rg.Interval(float(ns["x0"]), float(ns["x1"])),
                  rg.Interval(float(ns["y0"]), float(ns["y1"])),
                  rg.Interval(z0n, z0n + float(ns.get("t", 22.0)))).ToBrep()
    addon_breps.append(tray)

# 4. Modular Desk (under loft bed OR side-mounted module at x < 0, voeteneinde)
desk_mode = str(addons.get("desk_mode", "none"))
if desk_mode == "under":
    z_desk = 740.0 + H
    desk_d = min(680.0, W_in * 0.72)
    desk = rg.Box(rg.Plane.WorldXY,
                  rg.Interval(H, L_c - H),
                  rg.Interval(W_c - H - desk_d, W_c - H),
                  rg.Interval(z_desk, z_desk + 28.0)).ToBrep()
    addon_breps.append(desk)
elif desk_mode == "side":
    z_desk = 740.0 + H
    desk = rg.Box(rg.Plane.WorldXY,
                  rg.Interval(-680.0 - H, H),
                  rg.Interval(-H, W_c + H),
                  rg.Interval(z_desk, z_desk + 28.0)).ToBrep()
    addon_breps.append(desk)

# (140x200 under-loft double bed is now built natively in LAYOUT/JOINTS/TUBES/SLATS/MATTRESS!)

# (Reading spots & integrated ambient lighting are now built in TUBES_SOURCE + NODE_LIGHTING_ID!)

# ---------------------------------------------------------------------------
# Panel Parts Showcase (active 18mm wood panels laid flat beside bed)
# ---------------------------------------------------------------------------
if bool(layout.get("show_panel_showcase", False)):
    px_cur = float(layout["L_c"]) + 550.0
    py_base = -220.0
    gap_p = 90.0
    flat_panels = []
    for key in ("back", "left", "right"):
        for (ra, rb, za, zb) in panel_cells[key]:
            flat_panels.append((rb - ra - S, zb - za - S))
    if panels.get("roof", False) and (concept != "single" or layout.get("has_canopy", False)):
        flat_panels.append((L_c - S, W_c - S))
    if hb_mat == "wood":
        for (y0h, y1h, z0h, z1h) in hb_cells:
            flat_panels.append((y1h - y0h, z1h - z0h))
    for (x0f, x1f, y0f, y1f) in fb_cells:
        flat_panels.append((y1f - y0f, x1f - x0f))
    for pw, pd in flat_panels:
        b = rg.Box(rg.Plane.WorldXY,
                   rg.Interval(px_cur, px_cur + pw),
                   rg.Interval(py_base - pd, py_base),
                   rg.Interval(0.0, pt)).ToBrep()
        panel_breps.append(b)
        px_cur += pw + gap_p

panel_geometry = panel_breps
addon_geometry = addon_breps
light_geometry = light_breps
'''

LIGHTING_SOURCE = r'''
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
shape = str(layout["shape"])
wall = float(layout["wall"])
r_corner = float(layout["r_corner"])
is_round = (shape == "round")
lighting = layout.get("lighting", {})
ambient_slots = lighting.get("ambient_slots", [])
reading_spots = lighting.get("spots", [])

def make_profile(plane, half_size, radius):
    if is_round:
        return rg.Circle(plane, half_size).ToNurbsCurve()
    rect = rg.Rectangle3d(plane, rg.Interval(-half_size, half_size), rg.Interval(-half_size, half_size)).ToNurbsCurve()
    if radius > 0.2:
        f = rg.Curve.CreateFilletCornersCurve(rect, radius, 0.01, 0.01)
        if f is not None:
            return f
    return rect

glow_breps = []

# 1. Recessed opal diffuse inlays inside every laser-cut ambient slot (vertical posts AND horizontal rails!)
d_in = max(2.0, H - wall - 3.0)
d_out = H - 1.2  # subtly recessed 1.2mm inside the laser-cut steel wall!
for sl in ambient_slots:
    axis = sl.get("axis", "Z")
    in_wood = bool(sl.get("in_wood", False))
    w = max(4.0, float(sl["width"]) - (0.0 if in_wood else 0.6))
    d = sl["dir"]
    n_vec = rg.Vector3d(float(d[0]), float(d[1]), float(d[2]) if len(d) > 2 else 0.0)
    n_vec.Unitize()
    if in_wood:
        # Flush recessed warm LED inlay inside 18mm wood panel (roof, back, or side panels)
        depth_w = 5.0
        if axis == "X":
            x0, x1 = float(sl["x0"]), float(sl["x1"])
            length = x1 - x0
            u_vec = rg.Vector3d(1.0, 0.0, 0.0)
            v_vec = rg.Vector3d.CrossProduct(n_vec, u_vec); v_vec.Unitize()
            p_orig = rg.Point3d((x0 + x1) * 0.5 - n_vec.X * 2.0, float(sl["y"]) - n_vec.Y * 2.0, float(sl["z"]) - n_vec.Z * 2.0)
            pl = rg.Plane(p_orig, u_vec, v_vec)
            rect = rg.Rectangle3d(pl, rg.Interval(-length * 0.5, length * 0.5), rg.Interval(-w * 0.5, w * 0.5)).ToNurbsCurve()
        else:
            # axis == "Y" on wood side panels
            y0, y1 = float(sl["y0"]), float(sl["y1"])
            length = y1 - y0
            u_vec = rg.Vector3d(0.0, 1.0, 0.0)
            v_vec = rg.Vector3d.CrossProduct(n_vec, u_vec); v_vec.Unitize()
            p_orig = rg.Point3d(float(sl["x"]) - n_vec.X * 2.0, (y0 + y1) * 0.5 - n_vec.Y * 2.0, float(sl["z"]) - n_vec.Z * 2.0)
            pl = rg.Plane(p_orig, u_vec, v_vec)
            rect = rg.Rectangle3d(pl, rg.Interval(-length * 0.5, length * 0.5), rg.Interval(-w * 0.5, w * 0.5)).ToNurbsCurve()
        crv = rg.Curve.CreateFilletCornersCurve(rect, w * 0.49, 0.01, 0.01)
        ext = rg.Extrusion.Create(crv if crv is not None else rect, depth_w, True)
        if ext is not None:
            glow_breps.append(ext.ToBrep())
        continue
    if axis == "X":
        x0, x1 = float(sl["x0"]) + 0.3, float(sl["x1"]) - 0.3
        length = x1 - x0
        if length < w + 2.0:
            continue
        u_vec = rg.Vector3d(1.0, 0.0, 0.0)
        v_vec = rg.Vector3d.CrossProduct(n_vec, u_vec)
        v_vec.Unitize()
        cx = (x0 + x1) * 0.5
        cy, cz = float(sl["y"]), float(sl["z"])
        p_orig = rg.Point3d(cx + n_vec.X * d_in, cy + n_vec.Y * d_in, cz + n_vec.Z * d_in)
        pl = rg.Plane(p_orig, u_vec, v_vec)
        rect = rg.Rectangle3d(pl, rg.Interval(-length * 0.5, length * 0.5), rg.Interval(-w * 0.5, w * 0.5)).ToNurbsCurve()
    else:
        z0, z1 = float(sl["z0"]) + 0.3, float(sl["z1"]) - 0.3
        length = z1 - z0
        if length < w + 2.0:
            continue
        u_vec = rg.Vector3d(-n_vec.Y, n_vec.X, 0.0)
        v_vec = rg.Vector3d(0.0, 0.0, 1.0)
        px, py = float(sl["post"][0]), float(sl["post"][1])
        zc = (z0 + z1) * 0.5
        p_orig = rg.Point3d(px + n_vec.X * d_in, py + n_vec.Y * d_in, zc)
        pl = rg.Plane(p_orig, u_vec, v_vec)
        rect = rg.Rectangle3d(pl, rg.Interval(-w * 0.5, w * 0.5), rg.Interval(-length * 0.5, length * 0.5)).ToNurbsCurve()
    crv = rg.Curve.CreateFilletCornersCurve(rect, w * 0.49, 0.01, 0.01)
    ext = rg.Extrusion.Create(crv if crv is not None else rect, d_out - d_in, True)
    if ext is not None:
        glow_breps.append(ext.ToBrep())

# 2. Warm diffuse lenses at the tip of every reading spot (or recessed wood-panel downlight/wall spot in cabin!)
for sp in reading_spots:
    mx, my, mz = sp["mount"]
    dx, dy, dz = sp["dir"]
    d_vec = rg.Vector3d(dx, dy, dz)
    d_vec.Unitize()
    if sp.get("in_wood", False):
        # Sleek flush-recessed round wood spot (Ø44mm warm opal lens sitting 3mm proud on panel inner face)
        if abs(d_vec.Z) > 0.8:
            u_w = rg.Vector3d(1.0, 0.0, 0.0)
        else:
            u_w = rg.Vector3d(-d_vec.Y, d_vec.X, 0.0)
        u_w.Unitize()
        v_w = rg.Vector3d.CrossProduct(d_vec, u_w); v_w.Unitize()
        p_w = rg.Point3d(mx - d_vec.X * 2.0, my - d_vec.Y * 2.0, mz - d_vec.Z * 2.0)
        pl_w = rg.Plane(p_w, u_w, v_w)
        c_w = rg.Circle(pl_w, 22.0).ToNurbsCurve()
        ext_w = rg.Extrusion.Create(c_w, 5.5, True)
        if ext_w is not None:
            glow_breps.append(ext_w.ToBrep())
        continue
    if abs(d_vec.Z) > 0.8:
        u_ax = rg.Vector3d(1.0, 0.0, 0.0)
        ah = sp.get("aim_hint", [0.0, -0.35, -0.94])
        aim = rg.Vector3d(float(ah[0]), float(ah[1]), float(ah[2]))
        aim.Unitize()
    else:
        u_ax = rg.Vector3d(-d_vec.Y, d_vec.X, 0.0)
        aim = rg.Vector3d(d_vec.X * 0.848, d_vec.Y * 0.848, -0.530)
        aim.Unitize()
    v_head = rg.Vector3d.CrossProduct(aim, u_ax)
    v_head.Unitize()
    lens_h = max(13.0, H * 0.72 - 2.5)
    lens_r = max(2.0, r_corner * 0.75 - 1.0)
    p_lens = rg.Point3d(mx + d_vec.X * (H + 20.0) + aim.X * 66.0,
                        my + d_vec.Y * (H + 20.0) + aim.Y * 66.0,
                        mz + d_vec.Z * (H + 20.0) + aim.Z * 66.0)
    pl_lens = rg.Plane(p_lens, u_ax, v_head)
    c_lens = make_profile(pl_lens, lens_h, lens_r)
    ext_lens = rg.Extrusion.Create(c_lens, 4.0, True)
    if ext_lens is not None:
        glow_breps.append(ext_lens.ToBrep())

glow_geometry = glow_breps
'''

CURTAINS_SOURCE = r'''
import math
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
L_c = float(layout["L_c"])
z_low = float(layout["z_low"])
z_high = layout["z_high"]
z_top = float(layout["z_top"])
ladder_pos = str(layout["ladder_pos"])
curt = layout.get("curtains", {})

has_low = bool(curt.get("lower", False))
has_up = bool(curt.get("upper", False))
open_frac = max(0.0, min(float(curt.get("open_pct", 35.0)) / 100.0, 1.0))
lad_x1 = curt.get("ladder_x1", None)
lad_x2 = curt.get("ladder_x2", None)

def build_curtain_pair(x_start, x_end, y_plane, z_bot, z_top_c, open_t, amp_min=6.0, amp_max=16.0):
    """Build left & right pleated fabric curtains that slide smoothly from closed (0) to open (1),
    plus a subtle slim curtain track rail mounted cleanly at z_top_c."""
    breps = []
    span = x_end - x_start
    h_c = z_top_c - z_bot
    if span < 180.0 or h_c < 150.0:
        return breps

    # Slim hidden track rail at top
    rail = rg.Box(rg.Plane.WorldXY,
                  rg.Interval(x_start, x_end),
                  rg.Interval(y_plane - 5.0, y_plane + 5.0),
                  rg.Interval(z_top_c - 10.0, z_top_c)).ToBrep()
    breps.append(rail)

    # Half-span width shrinks from 50% (closed, touching at center) to 16% (fully open, gathered at sides)
    half_full = span * 0.5 - 3.0
    half_min = max(75.0, span * 0.16)
    panel_w = half_full - open_t * (half_full - half_min)

    # Pleat amplitude deepens naturally as the curtain gathers open, staying clear of rails & mattresses
    amp = amp_min + (amp_max - amp_min) * open_t
    n_pleats = max(4, int(round(half_full / 95.0)))
    n_pts = n_pleats * 6 + 1
    thick = 4.5

    def _make_panel(xa, xb):
        pts_f = []
        pts_b = []
        for i in range(n_pts):
            u = float(i) / float(n_pts - 1)
            x = xa + u * (xb - xa)
            dy = amp * math.sin(u * n_pleats * 2.0 * math.pi)
            pts_f.append(rg.Point3d(x, y_plane + dy - thick * 0.5, z_bot))
            pts_b.append(rg.Point3d(x, y_plane + dy + thick * 0.5, z_bot))
        c_f = rg.Curve.CreateInterpolatedCurve(pts_f, 3)
        c_b = rg.Curve.CreateInterpolatedCurve(pts_b, 3)
        if c_f is None or c_b is None:
            return None
        c_b.Reverse()
        l1 = rg.LineCurve(pts_f[-1], pts_b[-1])
        l2 = rg.LineCurve(pts_b[0], pts_f[0])
        joined = rg.Curve.JoinCurves([c_f, l1, c_b, l2], 0.05)
        if not joined or len(joined) == 0 or not joined[0].IsClosed:
            return None
        ext = rg.Extrusion.Create(joined[0], h_c - 12.0, True)
        return ext.ToBrep() if ext is not None else None

    p_left = _make_panel(x_start, x_start + panel_w)
    p_right = _make_panel(x_end - panel_w, x_end)
    if p_left is not None:
        breps.append(p_left)
    if p_right is not None:
        breps.append(p_right)
    return breps

curtain_breps = []

if has_low and z_high is not None:
    # Lower cabin opening stays clear of ladder bay; centered in front frame plane (no guardrail here)
    xl0 = (float(lad_x2) + H + 4.0) if (ladder_pos == "front-left" and lad_x2 is not None) else (H + 4.0)
    xl1 = (float(lad_x1) - H - 4.0) if (ladder_pos == "front-right" and lad_x1 is not None) else (L_c - H - 4.0)
    curtain_breps.extend(build_curtain_pair(xl0, xl1, 0.0, z_low + H + 6.0, float(z_high) - H - 4.0, open_frac, 6.0, 15.0))

if has_up and z_high is not None:
    # Upper cabin curtain mounts directly to underside of roof panel, BEHIND the front guardrail (Y > +H)!
    xu0 = H + 4.0
    xu1 = L_c - H - 4.0
    y_up = H + 12.0  # cleanly behind front guardrail (which occupies Y in [-H, +H])
    z_roof_under = z_top - 10.0  # underside of 18mm centered roof panel
    curtain_breps.extend(build_curtain_pair(xu0, xu1, y_up, float(z_high) + H + 6.0, z_roof_under, open_frac, 4.5, 9.0))

curtain_geometry = curtain_breps
'''

DRAWERS_SOURCE = r'''
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
W_in = float(layout["W_in"])
L_in = float(layout["L_in"])
z_low = float(layout["z_low"])
addons = layout["addons"]

drawer_breps = []
if addons.get("drawers", False):
    drawer_mat = str(addons.get("drawer_material", "steel"))
    side_gap = 20.0     # exact 2cm clearance left & right to vertical corner posts
    top_gap = 20.0      # exact 2cm clearance to underside of lower bed rail
    between_gap = 14.0  # clean reveal between adjacent drawers
    z0 = 14.0 if drawer_mat == "steel" else 24.0  # low hidden caster clearance above floor

    total_w = L_in - 2.0 * side_gap
    dr_d = W_in - 24.0
    if bool(layout.get("center_support", False)):
        # middenpoot staat in het midden van het bed: lades lopen tot 2 cm voor de poot
        dr_d = min(dr_d, (W_in + S) * 0.5 - H - 20.0 - (-H + 6.0))
    z_top_dr = z_low - H - top_gap
    dr_h = max(140.0, z_top_dr - z0)
    y_front = -H + 6.0
    y_back = y_front + dr_d

    def _build_side(n_dr):
        """Lades aan de voorkant (y = 0). De achterkant wordt hieruit gespiegeld rond het midden van het bed."""
        side_breps = []
        dr_w = (total_w - (n_dr - 1) * between_gap) / float(n_dr)
        for i in range(n_dr):
            x0 = H + side_gap + i * (dr_w + between_gap)
            x1 = x0 + dr_w
            if drawer_mat == "steel":
                # Folded sheet-steel open drawer box (packshot style: 3mm walls, full-width bent top lip handle, 4 low casters!)
                t = 3.0
                # Bottom plate
                side_breps.append(rg.Box(rg.Plane.WorldXY,
                    rg.Interval(x0, x1), rg.Interval(y_front, y_back), rg.Interval(z0, z0 + t)).ToBrep())
                # Left & right full-height side walls
                side_breps.append(rg.Box(rg.Plane.WorldXY,
                    rg.Interval(x0, x0 + t), rg.Interval(y_front + 14.0, y_back), rg.Interval(z0, z_top_dr)).ToBrep())
                side_breps.append(rg.Box(rg.Plane.WorldXY,
                    rg.Interval(x0, x0 + t), rg.Interval(y_front, y_front + 14.0), rg.Interval(z0, z_top_dr - 22.0)).ToBrep())
                side_breps.append(rg.Box(rg.Plane.WorldXY,
                    rg.Interval(x1 - t, x1), rg.Interval(y_front + 14.0, y_back), rg.Interval(z0, z_top_dr)).ToBrep())
                side_breps.append(rg.Box(rg.Plane.WorldXY,
                    rg.Interval(x1 - t, x1), rg.Interval(y_front, y_front + 14.0), rg.Interval(z0, z_top_dr - 22.0)).ToBrep())
                # Back wall
                side_breps.append(rg.Box(rg.Plane.WorldXY,
                    rg.Interval(x0 + t, x1 - t), rg.Interval(y_back - t, y_back), rg.Interval(z0 + t, z_top_dr)).ToBrep())

                # Iconic folded sheet-steel front panel with 45-deg shadow reveal & full-width protruding top grip lip!
                z_bend1 = z_top_dr - 26.0
                z_bend2 = z_top_dr - 12.0
                z_lip_bot = z_top_dr - 6.0
                y_rec = y_front + 13.0
                y_lip = y_front - 3.0
                pts = [
                    rg.Point3d(x0, y_front,      z0),
                    rg.Point3d(x0, y_front,      z_bend1),
                    rg.Point3d(x0, y_rec,        z_bend2),
                    rg.Point3d(x0, y_rec,        z_lip_bot),
                    rg.Point3d(x0, y_lip,        z_lip_bot),
                    rg.Point3d(x0, y_lip,        z_top_dr),
                    rg.Point3d(x0, y_rec + t,    z_top_dr),
                    rg.Point3d(x0, y_rec + t,    z_bend2 - 1.2),
                    rg.Point3d(x0, y_front + t,  z_bend1 - 1.2),
                    rg.Point3d(x0, y_front + t,  z0),
                    rg.Point3d(x0, y_front,      z0),
                ]
                pl_crv = rg.PolylineCurve(pts)
                srf_f = rg.Surface.CreateExtrusion(pl_crv, rg.Vector3d(x1 - x0, 0.0, 0.0))
                if srf_f is not None:
                    b_f = srf_f.ToBrep()
                    if b_f is not None:
                        b_cap = b_f.CapPlanarHoles(0.01)
                        side_breps.append(b_cap if b_cap is not None else b_f)

                # 4 subtle low casters under the four corners (slightly peeking out at bottom like packshot)
                w_r = 10.0
                w_t = 12.0
                for wx in (x0 + 38.0, x1 - 38.0):
                    for wy in (y_front + 42.0, y_back - 42.0):
                        c_pl = rg.Plane(rg.Point3d(wx - w_t * 0.5, wy, w_r), rg.Vector3d.YAxis, rg.Vector3d.ZAxis)
                        cyl = rg.Cylinder(rg.Circle(c_pl, w_r), w_t).ToBrep(True, True)
                        if cyl is not None:
                            side_breps.append(cyl)
            else:
                # Wooden drawer carcass + flush front plate with recessed finger-pull notch
                bx = rg.Box(rg.Plane.WorldXY,
                            rg.Interval(x0, x1),
                            rg.Interval(H + 14.0, H + 14.0 + dr_d - 20.0),
                            rg.Interval(z0, z0 + dr_h - 14.0)).ToBrep()
                side_breps.append(bx)
                fp = rg.Box(rg.Plane.WorldXY,
                            rg.Interval(x0, x1),
                            rg.Interval(-H + 6.0, H + 14.0),
                            rg.Interval(z0, z0 + dr_h)).ToBrep()
                slot_w = min(140.0, dr_w * 0.25)
                cx_dr = (x0 + x1) * 0.5
                slot = rg.Box(rg.Plane.WorldXY,
                              rg.Interval(cx_dr - slot_w * 0.5, cx_dr + slot_w * 0.5),
                              rg.Interval(-H, H + 18.0),
                              rg.Interval(z0 + dr_h - 28.0, z0 + dr_h + 4.0)).ToBrep()
                diff = rg.Brep.CreateBooleanDifference(fp, slot, 0.05)
                if diff and len(diff) >= 1:
                    side_breps.extend(diff)
                else:
                    side_breps.append(fp)

        return side_breps

    # Lades per zijde: voorkant altijd (als lades aan staan), achterkant optioneel bij een 2-persoonsbed (middenpoot)
    n_front = int(addons.get("drawer_count", 2)) if addons.get("drawers_front", True) else 0
    n_back = int(addons.get("drawer_count_back", 0)) if addons.get("drawers_back", False) else 0
    if n_front > 0:
        drawer_breps.extend(_build_side(n_front))
    if n_back > 0:
        W_c_dr = W_in + S
        mir = rg.Transform.Mirror(rg.Plane(rg.Point3d(0.0, W_c_dr * 0.5, 0.0), rg.Vector3d.YAxis))
        for bb in _build_side(n_back):
            bb.Transform(mir)
            drawer_breps.append(bb)

drawer_geometry = drawer_breps
'''

MATTRESS_SOURCE = r'''
import math as _m
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
W_c = float(layout["W_c"])
L_c = float(layout["L_c"])
z_low = float(layout["z_low"])
z_high = layout["z_high"]
concept = str(layout["concept"])
addons = layout["addons"]

def _pill_curve(plane, length_u, width_v):
    lu = max(width_v + 2.0, length_u)
    rect = rg.Rectangle3d(plane, rg.Interval(-lu * 0.5, lu * 0.5), rg.Interval(-width_v * 0.5, width_v * 0.5)).ToNurbsCurve()
    crv = rg.Curve.CreateFilletCornersCurve(rect, width_v * 0.49, 0.05, 0.05)
    return crv if crv is not None else rect

def _add_cushion_pad(out_list, cx, cy, z_base, len_y, wid_x, h_pad=3.5):
    """Subtle quilted tijk relief inside the stitched capsule outline — matches the favicon stitching style."""
    pl0 = rg.Plane(rg.Point3d(cx, cy, z_base), rg.Vector3d.YAxis, rg.Vector3d.XAxis)
    pl1 = rg.Plane(rg.Point3d(cx, cy, z_base + h_pad * 0.55), rg.Vector3d.YAxis, rg.Vector3d.XAxis)
    pl2 = rg.Plane(rg.Point3d(cx, cy, z_base + h_pad), rg.Vector3d.YAxis, rg.Vector3d.XAxis)
    c0 = _pill_curve(pl0, len_y, wid_x)
    c1 = _pill_curve(pl1, max(20.0, len_y - 10.0), max(16.0, wid_x - 10.0))
    c2 = _pill_curve(pl2, max(14.0, len_y - 26.0), max(10.0, wid_x - 26.0))
    lofts = rg.Brep.CreateFromLoft([c0, c1, c2], rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Normal, False)
    if lofts and len(lofts) > 0:
        cap = lofts[0].CapPlanarHoles(0.05)
        out_list.append(cap if cap is not None else lofts[0])

def _build_robuust_favicon(cx, cy, z_base, diameter=175.0, height=5.0, rot_deg=90.0):
    """Exact Robuust favicon emblem traced directly from robuust-favicon.svg (viewBox 881.19 x 875.7)
    as a quilted 3D relief on the mattress head end!"""
    # Exact SVG path segments (absolute coordinates in 881.19 x 875.7 space)
    cmds = [
        ("M", (0.0, 423.45)),
        ("C", (29.51, -94.89, 761.23, -161.82, 872.18, 359.08)),
        ("C", (874.21, 368.63, 877.85, 375.91, 878.41, 378.24)),
        ("C", (885.89, 409.35, 876.68, 498.02, 869.39, 529.37)),
        ("C", (836.56, 670.62, 744.29, 784.09, 611.02, 841.87)),
        ("L", (440.62, 507.97)),
        ("L", (440.62, 417.91)),
        ("C", (487.07, 423.26, 518.01, 391.05, 504.22, 344.61)),
        ("C", (498.79, 326.32, 477.38, 309.83, 458.63, 309.83)),
        ("L", (392.12, 309.83)),
        ("L", (387.96, 313.99)),
        ("L", (387.96, 653.46)),
        ("L", (281.27, 653.46)),
        ("L", (277.11, 649.30)),
        ("L", (277.11, 221.15)),
        ("L", (478.02, 221.15)),
        ("C", (500.00, 221.15, 543.34, 235.58, 562.32, 247.70)),
        ("C", (646.22, 301.28, 633.58, 438.07, 543.18, 477.45)),
        ("L", (652.53, 683.88)),
        ("C", (817.86, 542.47, 799.14, 278.91, 614.97, 161.80)),
        ("C", (389.08, 18.17, 98.28, 192.95, 113.50, 458.21)),
        ("C", (123.49, 632.16, 278.08, 771.57, 451.85, 762.85)),
        ("L", (502.81, 861.46)),
        ("L", (504.36, 872.38)),
        ("C", (421.24, 881.37, 340.98, 872.67, 264.16, 839.63)),
        ("C", (110.67, 773.59, 5.48, 618.02, 0.0, 451.16)),
        ("L", (0.0, 423.45)),
    ]
    sc = diameter / 881.19
    rad = _m.radians(rot_deg)
    cr, sr = _m.cos(rad), _m.sin(rad)

    def _xf(u, v):
        # Center SVG (440.6, 437.85), flip SVG Y -> Rhino Y, rotate so 'R' reads naturally toward foot/front
        ux = (u - 440.6) * sc
        vy = (437.85 - v) * sc
        rx = ux * cr - vy * sr
        ry = ux * sr + vy * cr
        return rg.Point3d(cx + rx, cy + ry, z_base)

    pts = []
    cur = (0.0, 423.45)
    for op, vals in cmds:
        if op == "M":
            cur = vals
            pts.append(_xf(cur[0], cur[1]))
        elif op == "L":
            cur = vals
            pts.append(_xf(cur[0], cur[1]))
        elif op == "C":
            x0, y0 = cur
            x1, y1, x2, y2, x3, y3 = vals
            for k in range(1, 13):
                t = float(k) / 12.0
                mt = 1.0 - t
                px = mt*mt*mt*x0 + 3*mt*mt*t*x1 + 3*mt*t*t*x2 + t*t*t*x3
                py = mt*mt*mt*y0 + 3*mt*mt*t*y1 + 3*mt*t*t*y2 + t*t*t*y3
                pts.append(_xf(px, py))
            cur = (x3, y3)

    if len(pts) < 4:
        return []
    if pts[0].DistanceTo(pts[-1]) > 0.01:
        pts.append(pts[0])
    poly = rg.PolylineCurve(pts)
    res = []
    # Stitched quilting outline along the exact SVG path (clearly reads as stitched mattress ticking!)
    pipes = rg.Brep.CreatePipe(poly, 2.4, False, rg.PipeCapMode.Round, False, 0.05, 0.05)
    if pipes:
        res.extend(pipes)
    # Softly quilted raised tijk relief inside the stitched SVG contour
    ext = rg.Extrusion.Create(poly, max(2.2, height * 0.45), True)
    if ext is not None:
        res.append(ext.ToBrep())
    return res

def _build_robuust_logo(plane, total_w, depth=2.6):
    """Stitched white 'robuust' geometric wordmark matching Logo Robuust 2026 Zwart.png
    (with signature open-bottom 'o' and open-left 'b'), extruded along plane.ZAxis."""
    sc = total_w / 4.45
    st = 0.145 * sc
    out = []

    def _bar(x0, y0, x1, y1):
        p0 = plane.PointAt(x0 * sc - total_w * 0.5, y0 * sc, 0.0)
        p1 = plane.PointAt(x1 * sc - total_w * 0.5, y1 * sc, 0.0)
        v = p1 - p0
        L = v.Length
        if L < 0.5:
            return
        v.Unitize()
        n = rg.Vector3d.CrossProduct(plane.ZAxis, v); n.Unitize()
        pl = rg.Plane((p0 + p1) * 0.5, v, n)
        rect = rg.Rectangle3d(pl, rg.Interval(-L * 0.5, L * 0.5), rg.Interval(-st * 0.5, st * 0.5)).ToNurbsCurve()
        srf = rg.Surface.CreateExtrusion(rect, plane.ZAxis * depth)
        if srf:
            b = srf.ToBrep()
            if b:
                bc = b.CapPlanarHoles(0.02)
                out.append(bc if bc else b)

    def _arc_band(cx, cy, r_mid, a0_deg, a1_deg, steps=14):
        pts_o = []
        pts_i = []
        ro = r_mid * sc + st * 0.5
        ri = max(0.5, r_mid * sc - st * 0.5)
        for k in range(steps + 1):
            a = _m.radians(a0_deg + (a1_deg - a0_deg) * (float(k) / float(steps)))
            ca, sa = _m.cos(a), _m.sin(a)
            pts_o.append(plane.PointAt(cx * sc - total_w * 0.5 + ro * ca, cy * sc + ro * sa, 0.0))
            pts_i.append(plane.PointAt(cx * sc - total_w * 0.5 + ri * ca, cy * sc + ri * sa, 0.0))
        pts_i.reverse()
        poly = rg.PolylineCurve(pts_o + pts_i + [pts_o[0]])
        srf = rg.Surface.CreateExtrusion(poly, plane.ZAxis * depth)
        if srf:
            b = srf.ToBrep()
            if b:
                bc = b.CapPlanarHoles(0.02)
                out.append(bc if bc else b)

    # 'r'
    _bar(0.08, 0.0, 0.08, 0.72)
    _arc_band(0.36, 0.43, 0.27, 85.0, 175.0, 10)
    # 'o' (signature open gap at bottom)
    _arc_band(0.84, 0.36, 0.29, -72.0, 252.0, 22)
    # 'b' (tall stem + open-left bowl)
    _bar(1.36, 0.0, 1.36, 1.00)
    _arc_band(1.62, 0.36, 0.29, -110.0, 110.0, 18)
    # 'u' #1
    _bar(2.14, 0.34, 2.14, 0.72)
    _bar(2.60, 0.0, 2.60, 0.72)
    _arc_band(2.37, 0.32, 0.23, 180.0, 360.0, 14)
    # 'u' #2
    _bar(2.86, 0.34, 2.86, 0.72)
    _bar(3.32, 0.0, 3.32, 0.72)
    _arc_band(3.09, 0.32, 0.23, 180.0, 360.0, 14)
    # 's'
    _arc_band(3.75, 0.51, 0.165, 20.0, 265.0, 14)
    _arc_band(3.75, 0.21, 0.165, -160.0, 85.0, 14)
    # 't'
    _bar(4.20, 0.16, 4.20, 0.96)
    _bar(4.02, 0.66, 4.40, 0.66)
    _arc_band(4.36, 0.21, 0.16, 180.0, 275.0, 10)
    return out

def build_robuust_mattress_white(x0, x1, y0, y1, zm, m_h=260.0, is_double=False):
    out = []
    L_m = x1 - x0
    W_m = y1 - y0
    r_c = 52.0
    top_crown_h = 26.0
    border_w = 46.0  # Perimeter quilted border frame width (matches reference photo!)

    def _rrect(inset, z_lvl):
        r_use = max(14.0, r_c - inset * 0.55)
        pl = rg.Plane(rg.Point3d(0, 0, z_lvl), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
        rc = rg.Rectangle3d(pl, rg.Interval(x0 + inset, x1 - inset), rg.Interval(y0 + inset, y1 - inset)).ToNurbsCurve()
        f = rg.Curve.CreateFilletCornersCurve(rc, r_use, 0.05, 0.05)
        return f if f is not None else rc

    # 1. Plush white bottom & top perimeter piping (Ø11mm pinched softly into the border seam!)
    z_seam = zm + m_h - top_crown_h
    for zp in (zm + 6.0, z_seam):
        c_p = _rrect(2.0, zp)
        pipes = rg.Brep.CreatePipe(c_p, 5.5, False, rg.PipeCapMode.Round, False, 0.05, 0.05)
        if pipes:
            out.extend(pipes)

    # 2. Softly rounded outer ticking border + recessed perimeter stitch groove + domed inner field!
    # Multi-section loft traces: piping seam -> soft outer border puff -> recessed stitch groove at 46mm -> raised inner sleep deck!
    z_groove = zm + m_h - 6.0
    z_deck   = zm + m_h
    sec_top = [
        _rrect(2.5,             z_seam),
        _rrect(0.0,             z_seam + top_crown_h * 0.42),
        _rrect(12.0,            zm + m_h - 1.5),          # outer border pillow crest
        _rrect(border_w - 8.0,  zm + m_h - 2.0),          # inner edge of outer border
        _rrect(border_w,        z_groove),                # crisp perimeter stitch groove (kader!)
        _rrect(border_w + 8.0,  z_deck - 1.0),            # rise into inner quilted deck
        _rrect(border_w + 26.0, z_deck),                  # flat/softly crowned central deck
    ]
    lofts = rg.Brep.CreateFromLoft(sec_top, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Normal, False)
    if lofts and len(lofts) > 0:
        cap = lofts[0].CapPlanarHoles(0.05)
        out.append(cap if cap is not None else lofts[0])

    # Fine stitched seam cord right inside the perimeter border groove (same r=2.4mm stitch style as favicon & pads!)
    c_stitch = _rrect(border_w, z_groove + 1.2)
    st_pipes = rg.Brep.CreatePipe(c_stitch, 2.4, False, rg.PipeCapMode.Round, False, 0.05, 0.05)
    if st_pipes:
        out.extend(st_pipes)

    # 3. 6 stitched capsule comfort zones (same r=2.4mm stitch + subtle 3.2mm quilted relief as favicon!) + upright favicon!
    z_top_m = z_deck
    cy_mid = (y0 + y1) * 0.5
    inner_W = max(300.0, W_m - 2.0 * border_w)
    inner_L = max(800.0, L_m - 2.0 * border_w)
    ix0 = x0 + border_w
    if not is_double:
        # Proportions matching reference photo: compact foot capsule + 5 wide, full, generously rounded capsules
        pad_fracs = [0.115, 0.235, 0.355, 0.475, 0.595, 0.715]
        pad_lens  = [0.42,  0.74,  0.80,  0.82,  0.80,  0.72]
        pad_w = max(140.0, min(195.0, inner_L * 0.098))
        for fx, fl in zip(pad_fracs, pad_lens):
            px = ix0 + inner_L * fx
            py_len = inner_W * fl
            # Stitched contour pipe matching the Robuust favicon quilting style (r=2.4mm)
            pl_st = rg.Plane(rg.Point3d(px, cy_mid, z_top_m + 0.4), rg.Vector3d.YAxis, rg.Vector3d.XAxis)
            c_pad_st = _pill_curve(pl_st, py_len, pad_w)
            p_st = rg.Brep.CreatePipe(c_pad_st, 2.4, False, rg.PipeCapMode.Round, False, 0.05, 0.05)
            if p_st:
                out.extend(p_st)
            _add_cushion_pad(out, px, cy_mid, z_top_m, py_len - 4.0, pad_w - 4.0, 3.2)
        # Upright stitched Robuust favicon at head end (rot_deg = -90.0: upright when viewed from foot end!)
        fav_parts = _build_robuust_favicon(ix0 + inner_L * 0.875, cy_mid, z_top_m + 0.4, min(220.0, inner_W * 0.28), 5.0, -90.0)
        if fav_parts:
            out.extend(fav_parts)
    else:
        cx_mid = (x0 + x1) * 0.5
        iy0 = y0 + border_w
        pad_fracs = [0.125, 0.245, 0.365, 0.485, 0.605, 0.725]
        pad_lens  = [0.44,  0.72,  0.78,  0.80,  0.78,  0.70]
        pad_w = max(140.0, min(190.0, inner_W * 0.095))
        for fy, fl in zip(pad_fracs, pad_lens):
            py = iy0 + inner_W * fy
            px_len = inner_L * fl
            pl0 = rg.Plane(rg.Point3d(cx_mid, py, z_top_m + 0.4), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
            c0 = _pill_curve(pl0, px_len, pad_w)
            p_st = rg.Brep.CreatePipe(c0, 2.4, False, rg.PipeCapMode.Round, False, 0.05, 0.05)
            if p_st:
                out.extend(p_st)
            ext_p = rg.Extrusion.Create(c0, 2.8, True)
            if ext_p:
                out.append(ext_p.ToBrep())
        fav_parts = _build_robuust_favicon(cx_mid, iy0 + inner_W * 0.88, z_top_m + 0.4, 220.0, 5.0, 0.0)
        if fav_parts:
            out.extend(fav_parts)

    # 4. White vertical piping strips flanking the 4 side handles (following the gentle side bulge!)
    z_h0 = zm + 12.0
    z_h1 = zm + m_h - top_crown_h - 4.0
    side_bulge = 5.0
    for fx in (0.32, 0.68):
        hx = x0 + L_m * fx
        for dx_p in (-28.0, 28.0):
            out.append(rg.Box(rg.Plane.WorldXY,
                rg.Interval(hx + dx_p - 3.0, hx + dx_p + 3.0),
                rg.Interval(y0 - side_bulge - 4.0, y0 + 2.0),
                rg.Interval(z_h0, z_h1)).ToBrep())
            out.append(rg.Box(rg.Plane.WorldXY,
                rg.Interval(hx + dx_p - 3.0, hx + dx_p + 3.0),
                rg.Interval(y1 - 2.0, y1 + side_bulge + 4.0),
                rg.Interval(z_h0, z_h1)).ToBrep())

    # 5. Stitched white 'robuust' wordmark on BOTH front long side (centered) AND foot short side!
    z_logo = zm + (m_h - top_crown_h) * 0.42
    pl_front = rg.Plane(rg.Point3d((x0 + x1) * 0.5, y0 - side_bulge + 0.5, z_logo), rg.Vector3d.XAxis, rg.Vector3d.ZAxis)
    out.extend(_build_robuust_logo(pl_front, min(260.0, L_m * 0.145), 2.8))
    pl_foot = rg.Plane(rg.Point3d(x0 - side_bulge + 0.5, (y0 + y1) * 0.5, z_logo), rg.Vector3d(0, -1, 0), rg.Vector3d.ZAxis)
    out.extend(_build_robuust_logo(pl_foot, min(230.0, W_m * 0.29), 2.8))
    return out

mattress_breps = []
if addons.get("mattress", False):
    m_h = float(addons.get("mattress_height", 260.0))
    W_mat = float(layout.get("W_mat", W_c - S))
    L_mat = float(layout.get("L_mat", L_c - S))
    mx0 = (L_c - L_mat) * 0.5
    mx1 = mx0 + L_mat
    my0 = (W_c - W_mat) * 0.5
    my1 = my0 + W_mat
    m_decks = []
    if concept in ("bunk", "cabin", "single"):
        m_decks.append(z_low + H)
    if z_high is not None:
        m_decks.append(float(z_high) + H)
    for zm in m_decks:
        mattress_breps.extend(build_robuust_mattress_white(mx0, mx1, my0, my1, zm, m_h, False))

    db_info = layout.get("double_bed", None)
    if db_info is not None:
        z_db_top = float(db_info["z_db"]) + H
        mattress_breps.extend(build_robuust_mattress_white(
            float(db_info["x0"]) + H + 8.0, float(db_info["x1"]) - H - 8.0,
            float(db_info["y0"]) + H + 8.0, float(db_info["y1"]) - H - 8.0,
            z_db_top, m_h, True))

mattress_geometry = mattress_breps
'''

MATTRESS_SIDE_SOURCE = r'''
import Rhino.Geometry as rg

S = float(layout["S"])
H = S * 0.5
W_c = float(layout["W_c"])
L_c = float(layout["L_c"])
z_low = float(layout["z_low"])
z_high = layout["z_high"]
concept = str(layout["concept"])
addons = layout["addons"]

def build_robuust_mattress_sides(x0, x1, y0, y1, zm, m_h=260.0):
    out = []
    L_m = x1 - x0
    r_c = 54.0
    top_crown_h = 28.0
    z_b = zm + 6.0
    z_t = zm + m_h - top_crown_h
    h_side = max(40.0, z_t - z_b)
    side_bulge = 5.0

    def _rrect(inset, z_lvl):
        r_use = max(16.0, r_c - inset * 0.5)
        pl = rg.Plane(rg.Point3d(0, 0, z_lvl), rg.Vector3d.XAxis, rg.Vector3d.YAxis)
        rc = rg.Rectangle3d(pl, rg.Interval(x0 + inset, x1 - inset), rg.Interval(y0 + inset, y1 - inset)).ToNurbsCurve()
        f = rg.Curve.CreateFilletCornersCurve(rc, r_use, 0.05, 0.05)
        return f if f is not None else rc

    # 5-section softly pillowed side band: subtly pinched at piping seams, gently bulging +5mm in the middle!
    sec_crvs = [
        _rrect(2.0,              z_b),
        _rrect(-side_bulge * 0.7, z_b + h_side * 0.22),
        _rrect(-side_bulge,       z_b + h_side * 0.50),
        _rrect(-side_bulge * 0.7, z_b + h_side * 0.78),
        _rrect(2.0,              z_t),
    ]
    lofts = rg.Brep.CreateFromLoft(sec_crvs, rg.Point3d.Unset, rg.Point3d.Unset, rg.LoftType.Normal, False)
    if lofts and len(lofts) > 0:
        cap = lofts[0].CapPlanarHoles(0.05)
        out.append(cap if cap is not None else lofts[0])

    # 4 vertical fabric carry handles (front & back at 32% & 68%)
    z_h0 = zm + 12.0
    z_h1 = z_t - 4.0
    for fx in (0.32, 0.68):
        hx = x0 + L_m * fx
        out.append(rg.Box(rg.Plane.WorldXY,
            rg.Interval(hx - 25.0, hx + 25.0),
            rg.Interval(y0 - side_bulge - 3.5, y0 + 2.0),
            rg.Interval(z_h0, z_h1)).ToBrep())
        out.append(rg.Box(rg.Plane.WorldXY,
            rg.Interval(hx - 25.0, hx + 25.0),
            rg.Interval(y1 - 2.0, y1 + side_bulge + 3.5),
            rg.Interval(z_h0, z_h1)).ToBrep())
    return out

mattress_side_breps = []
if addons.get("mattress", False):
    m_h = float(addons.get("mattress_height", 260.0))
    W_mat = float(layout.get("W_mat", W_c - S))
    L_mat = float(layout.get("L_mat", L_c - S))
    mx0 = (L_c - L_mat) * 0.5
    mx1 = mx0 + L_mat
    my0 = (W_c - W_mat) * 0.5
    my1 = my0 + W_mat
    m_decks = []
    if concept in ("bunk", "cabin", "single"):
        m_decks.append(z_low + H)
    if z_high is not None:
        m_decks.append(float(z_high) + H)
    for zm in m_decks:
        mattress_side_breps.extend(build_robuust_mattress_sides(mx0, mx1, my0, my1, zm, m_h))

    db_info = layout.get("double_bed", None)
    if db_info is not None:
        z_db_top = float(db_info["z_db"]) + H
        mattress_side_breps.extend(build_robuust_mattress_sides(
            float(db_info["x0"]) + H + 8.0, float(db_info["x1"]) - H - 8.0,
            float(db_info["y0"]) + H + 8.0, float(db_info["y1"]) - H - 8.0,
            z_db_top, m_h))

mattress_side_geometry = mattress_side_breps
'''

STYLE_SOURCE = r'''
import clr
clr.AddReference("RavenPingu.Core")
from RavenPingu.LiveScript import RhinoLiveScriptOrchestrator
import Rhino
import System.Drawing as SD
import scriptcontext as sc

cfg = dict(bed_config or {})
hex_str = str(cfg.get("frame_color", "#343536")).lstrip("#")
if len(hex_str) == 6:
    fr_r, fr_g, fr_b = int(hex_str[0:2], 16), int(hex_str[2:4], 16), int(hex_str[4:6], 16)
else:
    fr_r, fr_g, fr_b = 52, 53, 54

node_finish = str(cfg.get("node_finish", "match"))
if node_finish == "match":
    nd_col = SD.Color.FromArgb(fr_r, fr_g, fr_b)
    nd_metal = 0.25
elif node_finish == "brass":
    nd_col = SD.Color.FromArgb(197, 162, 93)
    nd_metal = 0.85
else:
    nd_col = SD.Color.FromArgb(165, 173, 182)
    nd_metal = 0.85

wood_mat = str(cfg.get("wood_material", "birch"))
WOOD_COLS = {
    "birch":  SD.Color.FromArgb(218, 188, 142),
    "oak":    SD.Color.FromArgb(186, 146, 98),
    "walnut": SD.Color.FromArgb(112, 78, 52),
    "white":  SD.Color.FromArgb(238, 236, 232),
}
wd_col = WOOD_COLS.get(wood_mat, WOOD_COLS["birch"])
fr_col = SD.Color.FromArgb(fr_r, fr_g, fr_b)
mt_col = SD.Color.FromArgb(244, 243, 238)
ms_col = SD.Color.FromArgb(92, 99, 107)

gl_col = SD.Color.FromArgb(255, 242, 214)

curt_hex = str(cfg.get("curtain_color", "#E6DFD3")).lstrip("#")
if len(curt_hex) == 6:
    cu_col = SD.Color.FromArgb(int(curt_hex[0:2], 16), int(curt_hex[2:4], 16), int(curt_hex[4:6], 16))
else:
    cu_col = SD.Color.FromArgb(230, 223, 211)

drawer_mat = str(cfg.get("drawer_material", "steel"))
dr_mat_spec = ("MB_Frame", fr_col, 0.25, 0.45) if drawer_mat == "steel" else ("MB_Wood", wd_col, 0.0, 0.65)

NODE_COLORS = {
    "a1b2c3d4-2222-4000-8000-000000000002": ("MB_Nodes",    nd_col, nd_metal, 0.28),
    "a1b2c3d4-3333-4000-8000-000000000003": ("MB_Frame",    fr_col, 0.25,     0.45),
    "a1b2c3d4-4444-4000-8000-000000000004": ("MB_Wood",     wd_col, 0.0,      0.65),
    "a1b2c3d4-5555-4000-8000-000000000005": ("MB_Wood",     wd_col, 0.0,      0.65),
    "a1b2c3d4-6666-4000-8000-000000000006": ("MB_Mattress",      mt_col, 0.0,      0.86),
    "a1b2c3d4-bbbb-4000-8000-000000000011": ("MB_Mattress_Side", ms_col, 0.0,      0.92),
    "a1b2c3d4-8888-4000-8000-000000000008": dr_mat_spec,
    "a1b2c3d4-9999-4000-8000-000000000009": ("MB_Glow",     gl_col, 0.0,      0.20),
    "a1b2c3d4-aaaa-4000-8000-000000000010": ("MB_Curtain",  cu_col, 0.0,      0.92),
}

def _get_or_update_mat(doc, name, color, metallic, roughness):
    idx = -1
    for m in doc.Materials:
        if not m.IsDeleted and m.Name == name:
            idx = m.Index
            break
    mat = doc.Materials[idx] if idx >= 0 else Rhino.DocObjects.Material()
    mat.Name = name
    mat.DiffuseColor = color
    mat.Shine = (1.0 - roughness) * 200.0
    if name == "MB_Glow":
        mat.EmissionColor = SD.Color.FromArgb(255, 232, 185)
        mat.Reflectivity = 0.0
    elif metallic > 0.5:
        mat.EmissionColor = SD.Color.FromArgb(0, 0, 0)
        mat.Reflectivity = 0.55
        mat.SpecularColor = SD.Color.FromArgb(240, 240, 240)
    else:
        mat.EmissionColor = SD.Color.FromArgb(0, 0, 0)
        mat.Reflectivity = 0.05
    if idx >= 0:
        doc.Materials.Modify(mat, idx, True)
        return idx
    return doc.Materials.Add(mat)

_state = {"ticks": 0, "applied": 0}

def _apply_live_colors(sender, e):
    _state["ticks"] += 1
    if _state["ticks"] > 120:
        try: Rhino.RhinoApp.Idle -= _apply_live_colors
        except Exception: pass
        return
    doc = Rhino.RhinoDoc.ActiveDoc
    if doc is None:
        try: Rhino.RhinoApp.Idle -= _apply_live_colors
        except Exception: pass
        return
    if RhinoLiveScriptOrchestrator.IsRunPending(doc):
        return
    # Wait at least 2 idle ticks after run finishes so publication has committed all objects
    if _state["applied"] < 2:
        mat_idx = {}
        for nid, (mname, col, met, rgh) in NODE_COLORS.items():
            if mname not in mat_idx:
                mat_idx[mname] = _get_or_update_mat(doc, mname, col, met, rgh)
        changed = False
        for obj in doc.Objects:
            nid = obj.Attributes.GetUserString("Raven.LiveScriptPreviewNodeId")
            if nid in NODE_COLORS:
                mname, col, _, _ = NODE_COLORS[nid]
                if obj.Attributes.ObjectColor != col or obj.Attributes.MaterialIndex != mat_idx[mname]:
                    attrs = obj.Attributes.Duplicate()
                    attrs.ColorSource = Rhino.DocObjects.ObjectColorSource.ColorFromObject
                    attrs.ObjectColor = col
                    attrs.MaterialSource = Rhino.DocObjects.ObjectMaterialSource.MaterialFromObject
                    attrs.MaterialIndex = mat_idx[mname]
                    doc.Objects.ModifyAttributes(obj, attrs, True)
                    changed = True
        if changed:
            doc.Views.Redraw()
        _state["applied"] += 1
        if _state["applied"] >= 2:
            try: Rhino.RhinoApp.Idle -= _apply_live_colors
            except Exception: pass

Rhino.RhinoApp.Idle += _apply_live_colors
style_applied = f"{hex_str}_{node_finish}_{wood_mat}"
'''

# ---------------------------------------------------------------------------
# Custom Live Script UI (parameter-ui:bed_config + parameter-ui:$page)
# ---------------------------------------------------------------------------
BED_CONFIG_UI = r'''
const cfg = Object.assign({}, value || {});

root.innerHTML = `
<style>
  .mb-wrap { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; font-size: 12px; color: #e5e7eb; display: flex; flex-direction: column; gap: 10px; padding-bottom: 44px; }
  .mb-card { background: rgba(255,255,255,0.04); border: 1px solid rgba(255,255,255,0.1); border-radius: 8px; padding: 10px; display: flex; flex-direction: column; gap: 8px; }
  .mb-title { font-size: 11px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.06em; color: #9ca3af; }
  .mb-seg { display: grid; grid-template-columns: repeat(auto-fit, minmax(64px, 1fr)); gap: 4px; }
  .mb-btn { background: rgba(255,255,255,0.06); border: 1px solid rgba(255,255,255,0.12); color: #d1d5db; padding: 6px 6px; border-radius: 6px; cursor: pointer; font-size: 11px; text-align: center; transition: all 0.12s; }
  .mb-btn:hover { background: rgba(255,255,255,0.12); }
  .mb-btn.active { background: #3b82f6; border-color: #60a5fa; color: #fff; font-weight: 600; }
  .mb-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
  .mb-row label { color: #d1d5db; flex: 0 0 128px; white-space: nowrap; }
  .mb-slider { flex: 1; min-width: 60px; accent-color: #3b82f6; }
  .mb-val { font-variant-numeric: tabular-nums; color: #93c5fd; font-weight: 600; flex: 0 0 48px; text-align: right; white-space: nowrap; }
  .mb-toggles { display: grid; grid-template-columns: repeat(auto-fit, minmax(110px, 1fr)); gap: 6px; }
  .mb-chk { display: flex; align-items: center; gap: 6px; background: rgba(255,255,255,0.03); border: 1px solid rgba(255,255,255,0.08); padding: 5px 8px; border-radius: 6px; cursor: pointer; }
  .mb-chk input { accent-color: #3b82f6; margin: 0; }
  .mb-swatches { display: flex; gap: 8px; flex-wrap: wrap; }
  .mb-sw { width: 24px; height: 24px; border-radius: 50%; border: 2px solid transparent; cursor: pointer; }
  .mb-sw.active { border-color: #60a5fa; transform: scale(1.1); }
  .mb-bom { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 6px; font-size: 11px; }
  .mb-stat { background: rgba(0,0,0,0.22); border-radius: 6px; padding: 6px 8px; }
  .mb-stat b { display: block; font-size: 13px; color: #f9fafb; }
  .mb-err { color: #f87171; font-size: 11px; }
  .mb-sub { font-size: 10px; opacity: 0.6; margin: 6px 0 3px; }
  .mb-btn[disabled] { opacity: 0.3; pointer-events: none; }
</style>
<div class="mb-wrap">
  <div class="mb-card">
    <div class="mb-title">Concept &amp; Formaat</div>
    <div class="mb-seg" data-group="concept">
      <button class="mb-btn" data-val="bunk">Stapelbed</button>
      <button class="mb-btn" data-val="loft">Hoogslaper</button>
      <button class="mb-btn" data-val="cabin">Cabine</button>
      <button class="mb-btn" data-val="single">Enkel</button>
    </div>
    <div class="mb-sub">Matrasbreedte (cm)</div>
    <div class="mb-seg" data-group="size_w">
      <button class="mb-btn" data-val="80">80</button>
      <button class="mb-btn" data-val="90">90</button>
      <button class="mb-btn" data-val="120">120</button>
      <button class="mb-btn" data-val="140">140</button>
      <button class="mb-btn" data-val="160" data-single="1">160</button>
      <button class="mb-btn" data-val="180" data-single="1">180</button>
      <button class="mb-btn" data-val="200" data-single="1">200</button>
    </div>
    <div class="mb-sub">Matraslengte (cm)</div>
    <div class="mb-seg" data-group="size_l">
      <button class="mb-btn" data-val="200">200</button>
      <button class="mb-btn" data-val="210">210</button>
      <button class="mb-btn" data-val="220">220</button>
    </div>
    <div class="mb-seg" data-group="height">
      <button class="mb-btn" data-val="2000">Hoogte 200 cm</button>
      <button class="mb-btn" data-val="2450">Hoogte 245 cm</button>
    </div>
    <div class="mb-row">
      <label>Hoogte onderbed</label>
      <input class="mb-slider" type="range" data-num="lower_bed_height" min="200" max="550" step="10">
      <span class="mb-val" data-out="lower_bed_height"></span>
    </div>
    <div class="mb-toggles" style="margin-top:6px">
      <label class="mb-chk"><input type="checkbox" data-bool="headboard"> Hoofdbord</label>
      <label class="mb-chk"><input type="checkbox" data-bool="canopy"> Hemelbed (basisbed)</label>
      <label class="mb-chk"><input type="checkbox" data-bool="footbench"> Voetenbankje</label>
    </div>
    <div class="mb-seg" data-group="headboard_material" style="margin-top:6px">
      <button class="mb-btn" data-val="wood">Hoofdbord hout</button>
      <button class="mb-btn" data-val="steel">Hoofdbord staal</button>
    </div>
    <div class="mb-row">
      <label>Diepte voetenbank</label>
      <input class="mb-slider" type="range" data-num="footbench_depth" min="300" max="600" step="10">
      <span class="mb-val" data-out="footbench_depth"></span>
    </div>
    <div class="mb-row">
      <label>Hoogte hoofdbord</label>
      <input class="mb-slider" type="range" data-num="headboard_height" min="700" max="1400" step="10">
      <span class="mb-val" data-out="headboard_height"></span>
    </div>
  </div>

  <div class="mb-card">
    <div class="mb-title">Kokerprofiel (Wanddikte 3mm)</div>
    <div class="mb-seg" data-group="tube_shape">
      <button class="mb-btn" data-val="square">Vierkant (R5)</button>
      <button class="mb-btn" data-val="round">Rond</button>
    </div>
    <div class="mb-seg" data-group="tube_size">
      <button class="mb-btn" data-val="40">40×40 mm</button>
      <button class="mb-btn" data-val="50">50×50 mm</button>
      <button class="mb-btn" data-val="60">60×60 mm</button>
    </div>
    <div class="mb-row">
      <label>Wanddikte</label>
      <input class="mb-slider" type="range" data-num="wall_thickness" min="2" max="5" step="0.5">
      <span class="mb-val" data-out="wall_thickness"></span>
    </div>
    <div class="mb-row">
      <label>Buisradius (vierkant)</label>
      <input class="mb-slider" type="range" data-num="corner_radius" min="2" max="12" step="0.5">
      <span class="mb-val" data-out="corner_radius"></span>
    </div>
  </div>

  <div class="mb-card">
    <div class="mb-title">3D-Print Metalen Knoopverbinding</div>
    <div class="mb-row">
      <label>Smooth radius</label>
      <input class="mb-slider" type="range" data-num="node_fillet_radius" min="0" max="12" step="1">
      <span class="mb-val" data-out="node_fillet_radius"></span>
    </div>
    <div class="mb-row">
      <label>Arm lengte</label>
      <input class="mb-slider" type="range" data-num="node_arm_factor" min="1.05" max="2.0" step="0.05">
      <span class="mb-val" data-out="node_arm_factor"></span>
    </div>
    <div class="mb-row">
      <label>Insteekbus lengte</label>
      <input class="mb-slider" type="range" data-num="node_spigot_len" min="25" max="90" step="5">
      <span class="mb-val" data-out="node_spigot_len"></span>
    </div>
    <div class="mb-row">
      <label>Print-passing</label>
      <input class="mb-slider" type="range" data-num="node_tolerance" min="0.1" max="0.8" step="0.05">
      <span class="mb-val" data-out="node_tolerance"></span>
    </div>
    <div class="mb-row">
      <label>Explode inspectie</label>
      <input class="mb-slider" type="range" data-num="node_explode" min="0" max="100" step="5">
      <span class="mb-val" data-out="node_explode"></span>
    </div>
    <div class="mb-seg" data-group="node_lock_mode">
      <button class="mb-btn" data-val="blind_tap">M6 tapgat</button>
      <button class="mb-btn" data-val="through_bolt">Kruisbout M8</button>
      <button class="mb-btn" data-val="grub_lock">Stelschroef M6</button>
    </div>
    <div class="mb-toggles">
      <label class="mb-chk"><input type="checkbox" data-bool="node_panel_mounts"> Paneel-lippen (M5)</label>
      <label class="mb-chk"><input type="checkbox" data-bool="show_node_showcase"> Koppelstukken</label>
      <label class="mb-chk"><input type="checkbox" data-bool="show_tube_showcase"> Buizen overzicht</label>
      <label class="mb-chk"><input type="checkbox" data-bool="show_slat_showcase"> Latten overzicht</label>
      <label class="mb-chk"><input type="checkbox" data-bool="show_panel_showcase"> Panelen overzicht</label>
    </div>
  </div>

  <div class="mb-card">
    <div class="mb-title">Modulaire Opties &amp; Add-ons</div>
    <div class="mb-seg" data-group="ladder_pos">
      <button class="mb-btn" data-val="front-right">Ladder Rechts</button>
      <button class="mb-btn" data-val="front-left">Ladder Links</button>
      <button class="mb-btn" data-val="none">Geen Ladder</button>
    </div>
    <div class="mb-seg" data-group="desk_mode">
      <button class="mb-btn" data-val="none">Geen Bureau</button>
      <button class="mb-btn" data-val="side">Zijbureau</button>
      <button class="mb-btn" data-val="under">Bureau Onder</button>
    </div>
    <div class="mb-row">
      <label>Latten per bed</label>
      <input class="mb-slider" type="range" data-num="slat_count" min="14" max="28" step="1">
      <span class="mb-val" data-out="slat_count"></span>
    </div>
    <div class="mb-toggles">
      <label class="mb-chk"><input type="checkbox" data-bool="drawers"> Lades (onder stapelbed)</label>
      <label class="mb-chk"><input type="checkbox" data-bool="under_double_bed"> 2-Pers. bed onder (140×200, 90°)</label>
      <label class="mb-chk"><input type="checkbox" data-bool="nightstands"> Nachtplankje (35×30)</label>
      <label class="mb-chk"><input type="checkbox" data-bool="mattress"> Matras</label>
      <label class="mb-chk"><input type="checkbox" data-bool="panel_back"> Achterwand</label>
      <label class="mb-chk"><input type="checkbox" data-bool="panel_left"> Zijwand L</label>
      <label class="mb-chk"><input type="checkbox" data-bool="panel_right"> Zijwand R</label>
      <label class="mb-chk"><input type="checkbox" data-bool="panel_roof"> Dakpaneel</label>
      <label class="mb-chk"><input type="checkbox" data-bool="floor_end_bars"> Vloerkokers kop/voet</label>
    </div>
    <div class="mb-seg" data-group="mattress_model" style="margin-top:6px">
      <button class="mb-btn" data-val="01">Matras 01 (26cm)</button>
      <button class="mb-btn" data-val="02">Matras 02 (22cm)</button>
    </div>
    <div class="mb-title" style="margin-top:8px">Bedhuis Gordijnen (Open / Dicht)</div>
    <div class="mb-toggles">
      <label class="mb-chk"><input type="checkbox" data-bool="curtain_lower"> Gordijn Onder</label>
      <label class="mb-chk"><input type="checkbox" data-bool="curtain_upper"> Gordijn Boven</label>
    </div>
    <div class="mb-row">
      <label>Gordijn open</label>
      <input class="mb-slider" type="range" data-num="curtain_open" min="0" max="100" step="5">
      <span class="mb-val" data-out="curtain_open"></span>
    </div>
    <div class="mb-swatches" data-swatches="curtain_color">
      <div class="mb-sw" data-val="#E6DFD3" style="background:#E6DFD3" title="Naturel Linnen"></div>
      <div class="mb-sw" data-val="#8C9486" style="background:#8C9486" title="Salie Groen"></div>
      <div class="mb-sw" data-val="#B67B65" style="background:#B67B65" title="Warm Terracotta"></div>
      <div class="mb-sw" data-val="#C2B5A3" style="background:#C2B5A3" title="Zand Taupe"></div>
    </div>
    <div class="mb-title" style="margin-top:8px">Geïntegreerde Verlichting (Koker-spots &amp; Ambient)</div>
    <div class="mb-toggles">
      <label class="mb-chk"><input type="checkbox" data-bool="ambient_light"> Ambient staanders</label>
      <label class="mb-chk"><input type="checkbox" data-bool="ambient_under_bunk"> Ambient onderkant bed</label>
      <label class="mb-chk"><input type="checkbox" data-bool="ambient_upper_rail"> Ambient achterreling boven</label>
      <label class="mb-chk"><input type="checkbox" data-bool="light_under_bunk"> Spots onderkant bovenbed</label>
      <label class="mb-chk"><input type="checkbox" data-bool="light_head_low"> Spot Hoofdeinde Onder</label>
      <label class="mb-chk"><input type="checkbox" data-bool="light_head_high"> Spot Hoofdeinde Boven</label>
      <label class="mb-chk"><input type="checkbox" data-bool="light_foot_low"> Spot Voeteneinde Onder</label>
      <label class="mb-chk"><input type="checkbox" data-bool="light_desk"> Spot Bureau</label>
      <label class="mb-chk"><input type="checkbox" data-bool="light_under_double"> Spots 2-Pers. bed onder</label>
    </div>
    <div class="mb-seg" data-group="drawer_count">
      <button class="mb-btn" data-val="2">2 Lades</button>
      <button class="mb-btn" data-val="3">3 Lades</button>
    </div>
    <div class="mb-sub" data-dbl-only="1">2-persoonsbed: lades per zijde</div>
    <div class="mb-seg" data-group="drawers_front" data-dbl-only="1">
      <button class="mb-btn" data-val="true">Voorkant: lades</button>
      <button class="mb-btn" data-val="false">Voorkant: geen</button>
    </div>
    <div class="mb-seg" data-group="drawers_back_mode" data-dbl-only="1">
      <button class="mb-btn" data-val="0">Achterkant: geen</button>
      <button class="mb-btn" data-val="2">Achterkant: 2 lades</button>
      <button class="mb-btn" data-val="3">Achterkant: 3 lades</button>
    </div>
    <div class="mb-seg" data-group="drawer_material">
      <button class="mb-btn" data-val="steel">Lades: Staal</button>
      <button class="mb-btn" data-val="wood">Lades: Hout</button>
    </div>
  </div>

  <div class="mb-card">
    <div class="mb-title">Kleur, Materiaal &amp; Stuklijst (Live BOM)</div>
    <div class="mb-swatches" data-swatches="frame_color">
      <div class="mb-sw" data-val="#343536" style="background:#343536" title="Charcoal"></div>
      <div class="mb-sw" data-val="#D7D1C5" style="background:#D7D1C5" title="Sand"></div>
      <div class="mb-sw" data-val="#B1A295" style="background:#B1A295" title="Warm Taupe"></div>
      <div class="mb-sw" data-val="#7D8278" style="background:#7D8278" title="Sage Green"></div>
    </div>
    <div class="mb-seg" data-group="node_finish">
      <button class="mb-btn" data-val="metal">Knoop: Metaal</button>
      <button class="mb-btn" data-val="match">Knoop: Framekleur</button>
      <button class="mb-btn" data-val="brass">Knoop: Messing</button>
    </div>
    <div class="mb-seg" data-group="wood_material">
      <button class="mb-btn" data-val="birch">Berken</button>
      <button class="mb-btn" data-val="oak">Eiken</button>
      <button class="mb-btn" data-val="walnut">Noten</button>
      <button class="mb-btn" data-val="white">Wit</button>
    </div>
    <div class="mb-bom" data-bom></div>
  </div>
  <div class="mb-err" role="alert"></div>
</div>
`;

const errEl = root.querySelector('[role="alert"]');
let state = Object.assign({}, value || {});

function getBlockedLights(s) {
  const isCab = s.concept === 'cabin';
  const pb = !!s.panel_back;
  const pl = !!s.panel_left;
  const pr = !!s.panel_right;
  const single = s.concept === 'single';
  const hb = single && !!s.headboard;
  const cano = single && !!s.canopy;
  const hasHigh = s.concept !== 'single';
  const hasLow = s.concept !== 'loft';
  if (isCab) {
    // In cabin mode, lights are cleanly recessed into the wood roof/side/back panels — never blocked by panels!
    return {
      ambient_light:      false,
      ambient_under_bunk: false,
      ambient_upper_rail: false,
      light_under_bunk:   false,
      light_head_low:     false,
      light_head_high:    false,
      light_foot_low:     false,
      light_desk:         s.desk_mode === 'none',
      light_under_double: true,
    };
  }
  return {
    // Hoofdeinde = rechterkant (x = L_c, kant van het matras-logo); voeteneinde = links
    ambient_light:      single ? !(hb || cano) : pb,
    ambient_under_bunk: (hasHigh && pb) && (!hasLow || !!s.drawers),
    ambient_upper_rail: !hasHigh,
    light_under_bunk:   !hasHigh || pb,
    light_head_low:     single ? !(hb || cano) : (!hasLow || pr),
    light_head_high:    !hasHigh || pr,
    light_foot_low:     single ? !cano : (!hasLow || pl),
    light_desk:         s.desk_mode === 'none' || (s.desk_mode === 'under' && pl),
    light_under_double: !s.under_double_bed || (pl && pr),
  };
}

function renderState(s) {
  state = Object.assign({}, s || {});
  const blocked = getBlockedLights(state);
  const sz = String(state.size || '90x200').toLowerCase().split('x');
  const virt = { size_w: sz[0], size_l: sz[1], drawers_back_mode: state.drawers_back ? String(state.drawer_count_back || 2) : '0',
                  drawers_front: String(state.drawers_front !== false) };
  root.querySelectorAll('[data-group]').forEach(grp => {
    const key = grp.dataset.group;
    grp.querySelectorAll('.mb-btn').forEach(btn => {
      const cur = (key in virt) ? virt[key] : state[key];
      btn.classList.toggle('active', String(cur) === String(btn.dataset.val));
      if (btn.dataset.single) btn.disabled = state.concept !== 'single';
    });
  });
  const hbm = root.querySelector('[data-group="headboard_material"]');
  if (hbm) hbm.style.display = (state.concept === 'single' && state.headboard) ? '' : 'none';
  const dbl = state.concept === 'single' && !!state.drawers && Number(sz[0]) >= 140;
  root.querySelectorAll('[data-dbl-only]').forEach(el => { el.style.display = dbl ? '' : 'none'; });
  root.querySelectorAll('[data-swatches]').forEach(grp => {
    const key = grp.dataset.swatches;
    grp.querySelectorAll('.mb-sw').forEach(sw => {
      sw.classList.toggle('active', String(state[key]) === String(sw.dataset.val));
    });
  });
  root.querySelectorAll('[data-num]').forEach(inp => {
    const key = inp.dataset.num;
    if (state[key] !== undefined) inp.value = state[key];
    const out = root.querySelector(`[data-out="${key}"]`);
    if (out) {
      const v = state[key];
      out.textContent = key === 'node_arm_factor' ? `${v}×` : (key === 'slat_count' ? `${v}` : (key === 'curtain_open' ? `${v}%` : `${v} mm`));
    }
  });
  root.querySelectorAll('[data-bool]').forEach(chk => {
    const key = chk.dataset.bool;
    const isBlk = !!blocked[key];
    chk.disabled = isBlk;
    chk.checked = !isBlk && !!state[key];
    const lbl = chk.closest('label');
    if (lbl) {
      lbl.style.opacity = isBlk ? '0.35' : '1';
      lbl.title = isBlk ? 'Geblokkeerd door paneel of niet beschikbaar voor dit concept' : '';
    }
  });
}

function renderBom() {
  const box = root.querySelector('[data-bom]');
  if (!box) return;
  try {
    const bom = Raven.getOutput('bom');
    if (!bom) { box.innerHTML = '<div class="mb-stat">Berekenen…</div>'; return; }
    box.innerHTML = `
      <div class="mb-stat"><span>Kokerlengte</span><b>${bom.tube_meters} m (${bom.tube_pieces} st)</b></div>
      <div class="mb-stat"><span>3D-Print Knopen</span><b>${bom.node_count} st (${bom.unique_node_types} types)</b></div>
      <div class="mb-stat"><span>Lattenbodem</span><b>${bom.slat_spec || (bom.slat_count + ' latten')}</b></div>
      <div class="mb-stat"><span>Plaatmateriaal</span><b>${bom.sheet_m2} m²</b></div>
      <div class="mb-stat" style="grid-column:1/-1"><span>Profiel &amp; RVS print-schatting</span><b>${bom.tube_spec} · ~${bom.est_print_steel_kg} kg</b></div>
    `;
  } catch (e) {
    box.innerHTML = '';
  }
}

async function patch(updates) {
  updates = Object.assign({}, updates);
  if ('drawers_back_mode' in updates) {
    const n = Number(updates.drawers_back_mode);
    delete updates.drawers_back_mode;
    updates.drawers_back = n > 0;
    if (n > 0) updates.drawer_count_back = n;
  }
  if ('drawers_front' in updates) updates.drawers_front = String(updates.drawers_front) === 'true';
  if ('size_w' in updates || 'size_l' in updates) {
    const cur = String(state.size || '90x200').toLowerCase().split('x');
    const w = updates.size_w !== undefined ? updates.size_w : cur[0];
    const l = updates.size_l !== undefined ? updates.size_l : cur[1];
    delete updates.size_w; delete updates.size_l;
    updates.size = `${w}x${l}`;
  }
  const next = Object.assign({}, state, updates);
  // Breedtes 160/180/200 alleen voor het enkele bed; bij wisselen van concept terug naar max. 140
  if (next.concept !== 'single') {
    const p = String(next.size || '90x200').split('x');
    if (Number(p[0]) > 140) next.size = `140x${p[1]}`;
    next.footbench = false;
  }
  if (updates.footbench === true) {
    next.concept = 'single';
    if (next.desk_mode === 'side') next.desk_mode = 'none';
  }
  if (updates.desk_mode === 'side') next.footbench = false;
  // Strict mutual exclusion & smart defaults:
  // Any concept with a lower bed (bunk/cabin/single) CANNOT also have under_double_bed!
  if (updates.concept) {
    if (updates.concept === 'cabin') {
      next.panel_back = true; next.panel_left = true; next.panel_right = true; next.panel_roof = true;
    } else if (state.concept === 'cabin') {
      next.panel_back = false; next.panel_left = false; next.panel_right = false; next.panel_roof = false;
    }
    if (updates.concept !== 'loft') {
      next.under_double_bed = false;
      if (next.desk_mode === 'under') next.desk_mode = 'side';
    } else {
      next.drawers = false;
    }
  }
  if (updates.under_double_bed === true) {
    next.concept = 'loft';
    next.drawers = false;
    next.panel_back = false; next.panel_left = false; next.panel_right = false; next.panel_roof = false;
    if (next.desk_mode === 'under') next.desk_mode = 'side';
  }
  if (updates.drawers === true) {
    next.under_double_bed = false;
    if (next.concept === 'loft') next.concept = 'bunk';
  }
  if (updates.concept === 'cabin') {
    next.height = 2450;
    next.panel_back = true; next.panel_left = true; next.panel_right = true; next.panel_roof = true;
    next.under_double_bed = false;
  }
  if (updates.curtain_upper === true) {
    next.concept = 'cabin';
    next.height = 2450;
    next.panel_back = true; next.panel_left = true; next.panel_right = true; next.panel_roof = true;
    next.under_double_bed = false;
  }
  if (updates.curtain_lower === true && next.concept !== 'cabin' && next.concept !== 'bunk') {
    next.concept = 'cabin';
    next.panel_back = true; next.panel_left = true; next.panel_right = true; next.panel_roof = true;
    next.under_double_bed = false;
  }
  if (updates.headboard === true || updates.canopy === true) {
    next.concept = 'single';
    next.under_double_bed = false;
  }
  if (updates.desk_mode === 'under') {
    next.concept = 'loft';
    next.under_double_bed = false;
    next.drawers = false;
  }
  // Auto-disable any light blocked by active panels or concept
  const blockedNow = getBlockedLights(next);
  Object.keys(blockedNow).forEach(k => { if (blockedNow[k]) next[k] = false; });
  renderState(next);
  try {
    await set(next);
    errEl.textContent = '';
  } catch (e) {
    errEl.textContent = e.message || String(e);
  }
}

root.querySelectorAll('[data-group]').forEach(grp => {
  const key = grp.dataset.group;
  grp.querySelectorAll('.mb-btn').forEach(btn => {
    btn.onclick = () => {
      const raw = btn.dataset.val;
      const val = (key === 'height' || key === 'tube_size' || key === 'double_bed_angle' || key === 'drawer_count') ? Number(raw) : raw;
      patch({ [key]: val });
    };
  });
});

root.querySelectorAll('[data-swatches]').forEach(grp => {
  const key = grp.dataset.swatches;
  grp.querySelectorAll('.mb-sw').forEach(sw => {
    sw.onclick = () => patch({ [key]: sw.dataset.val });
  });
});

root.querySelectorAll('[data-num]').forEach(inp => {
  const key = inp.dataset.num;
  inp.oninput = () => patch({ [key]: Number(inp.value) });
});

root.querySelectorAll('[data-bool]').forEach(chk => {
  const key = chk.dataset.bool;
  chk.onchange = () => patch({ [key]: chk.checked });
});

renderState(value);
renderBom();
parameter.subscribe(v => renderState(v));
if (typeof Raven !== 'undefined' && Raven.subscribe) {
  Raven.subscribe(() => renderBom());
}
'''

PAGE_UI = r'''
root.innerHTML = `
  <div style="padding:10px;min-width:0;box-sizing:border-box">
    <div style="font-family:-apple-system,BlinkMacSystemFont,sans-serif;margin-bottom:10px">
      <div style="font-size:15px;font-weight:700;color:#f9fafb">Modulair Bedframe — Concept 01</div>
      <div style="font-size:11px;color:#9ca3af">Smooth 3D-print PPA-CF knopen · 40/50/60mm Rond &amp; Vierkant R5</div>
    </div>
    <div data-mount-bed></div>
  </div>
`;
Raven.mount('bed_config', root.querySelector('[data-mount-bed]'));
'''

# Write parameters, UI, and nodes to active Rhino document
_existing_cfg = sc.doc.Strings.GetValue(SECTION, "parameter:bed_config")
_merged_cfg = dict(DEFAULT_CONFIG)
if _existing_cfg:
    try:
        _merged_cfg.update(json.loads(_existing_cfg))  # huidige keuzes behouden, alleen nieuwe velden toevoegen
    except Exception:
        pass
sc.doc.Strings.SetString(SECTION, "parameter:bed_config", json.dumps(_merged_cfg))
sc.doc.Strings.SetString(SECTION, "parameter-ui:bed_config", BED_CONFIG_UI)
sc.doc.Strings.SetString(SECTION, "parameter-ui:$page", PAGE_UI)

sc.doc.Strings.SetString(SECTION, "node:" + NODE_LAYOUT_ID, json.dumps({
    "name": "Frame Layout & BOM",
    "language": "python",
    "execution": "background",
    "source": LAYOUT_SOURCE,
    "enabled": True,
    "inputs": ["bed_config"],
    "outputs": ["layout", "bom"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_JOINTS_ID, json.dumps({
    "name": "3D-Print Metal Nodes",
    "language": "python",
    "execution": "background",
    "source": JOINTS_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["node_geometry", "showcase_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_TUBES_ID, json.dumps({
    "name": "Hollow Tubes",
    "language": "python",
    "execution": "background",
    "source": TUBES_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["tube_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_SLATS_ID, json.dumps({
    "name": "Wooden Slats",
    "language": "python",
    "execution": "background",
    "source": SLATS_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["slat_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_ADDONS_ID, json.dumps({
    "name": "Panels & Add-ons",
    "language": "python",
    "execution": "background",
    "source": ADDONS_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["panel_geometry", "addon_geometry", "light_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_MATTRESS_ID, json.dumps({
    "name": "Mattresses (Quilted Top, Piping & Robuust Logo)",
    "language": "python",
    "execution": "background",
    "source": MATTRESS_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["mattress_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_MATTRESS_SIDE_ID, json.dumps({
    "name": "Mattress Grey Sides & Handles",
    "language": "python",
    "execution": "background",
    "source": MATTRESS_SIDE_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["mattress_side_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_DRAWERS_ID, json.dumps({
    "name": "Under-bed Drawers",
    "language": "python",
    "execution": "background",
    "source": DRAWERS_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["drawer_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_LIGHTING_ID, json.dumps({
    "name": "Integrated Lighting & Ambient Glow",
    "language": "python",
    "execution": "background",
    "source": LIGHTING_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["glow_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_CURTAINS_ID, json.dumps({
    "name": "Cabin Curtains",
    "language": "python",
    "execution": "background",
    "source": CURTAINS_SOURCE,
    "enabled": True,
    "inputs": ["layout"],
    "outputs": ["curtain_geometry"]
}))

sc.doc.Strings.SetString(SECTION, "node:" + NODE_STYLE_ID, json.dumps({
    "name": "Live Colors & Materials",
    "language": "python",
    "execution": "rhino",
    "source": STYLE_SOURCE,
    "enabled": True,
    "inputs": ["bed_config", "layout"],
    "outputs": ["style_applied"]
}))

print("Modular Bedframe Live Script registered successfully.")
