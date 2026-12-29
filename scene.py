# TOI-Histoire-style character demo, built procedurally in Blender.
# Run: blender -b -P scene.py -- --samples 24 --resx 1280 --resy 720 --start 1 --end 1728
import bpy, sys, math, random, os, traceback

def log(*a):
    print("[scene]", *a, flush=True)

def get_args():
    a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    d = {"samples":"24","resx":"1280","resy":"720","start":"1","end":"1728","stills":"","out":""}
    for i in range(0, len(a)-1, 2):
        d[a[i].lstrip("-")] = a[i+1]
    return d

A = get_args()
SAMPLES = int(A["samples"]); RESX = int(A["resx"]); RESY = int(A["resy"])
FSTART = int(A["start"]); FEND = int(A["end"])
STILLS = [int(x) for x in A["stills"].split(",") if x.strip()]
OUT = A.get("out", "")

FPS = 24
TOTAL = 1440          # 60 seconds
D2R = math.radians

# ---------------- palette (linear RGB) ----------------
OUTLINE = (0.105, 0.048, 0.235)   # deep purple line work
WHITE   = (0.950, 0.940, 0.925)   # face / hands
HAIR    = (0.360, 0.300, 0.330)   # muted mauve
HAIR2   = (0.470, 0.400, 0.430)   # lighter strand
SCARF   = (0.820, 0.520, 0.130)   # mustard scarf
GLASS   = (0.190, 0.100, 0.055)   # glasses frame
CREAM   = (0.900, 0.820, 0.640)   # sweater body
SLEEVE  = (0.400, 0.165, 0.285)   # mauve sleeves
WALL    = (0.430, 0.520, 0.430)   # sage wallpaper
WALL2   = (0.520, 0.600, 0.500)
FLOOR   = (0.640, 0.560, 0.470)
SOFA    = (0.620, 0.270, 0.170)
SOFA2   = (0.700, 0.360, 0.240)
FRAME   = (0.700, 0.600, 0.430)
LEAF    = (0.250, 0.380, 0.235)
LAMPC   = (1.000, 0.870, 0.640)

_MATS = {}
def mat(name, color, rough=0.92, emit=0.0, emit_color=None):
    key = (name, color, rough, emit)
    if key in _MATS:
        return _MATS[key]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf is None:
        bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
        nt.links.new(bsdf.outputs[0], nt.nodes["Material Output"].inputs[0])
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = rough
    for k in ("Specular IOR Level", "Specular"):
        if k in bsdf.inputs:
            try: bsdf.inputs[k].default_value = 0.08
            except Exception: pass
    if "Metallic" in bsdf.inputs:
        bsdf.inputs["Metallic"].default_value = 0.0
    if emit > 0:
        ec = emit_color or color
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*ec, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*ec, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
    m.diffuse_color = (*color, 1.0)
    _MATS[key] = m
    return m

# ---------------- geometry helpers ----------------
def empty(name, loc=(0,0,0), parent=None, rot=(0,0,0)):
    e = bpy.data.objects.new(name, None)
    bpy.context.scene.collection.objects.link(e)
    e.empty_display_size = 0.15
    e.parent = parent
    e.location = loc
    e.rotation_euler = rot
    return e

def _prep(o, parent, loc, rot, scale, m):
    o.parent = parent
    o.location = loc
    o.rotation_euler = rot
    o.scale = scale
    o.data.materials.clear()
    o.data.materials.append(m)
    return o

def _outline_copy(o, ol, m_out, shift=0.006):
    if ol <= 0:
        return None
    c = o.copy()
    c.data = o.data.copy()
    c.name = o.name + "_ol"
    bpy.context.scene.collection.objects.link(c)
    c.parent = o.parent
    c.location = (o.location.x, o.location.y + shift, o.location.z)
    c.rotation_euler = o.rotation_euler
    sx, sy, sz = o.scale
    c.scale = (sx + ol, sy, sz + ol)
    c.data.materials.clear()
    c.data.materials.append(m_out)
    return c

def disc(name, parent, size, loc=(0,0,0), color=WHITE, ol=0.045, segs=72, rot=(0,0,0), rough=0.92):
    """size = (rx, depth, rz); cylinder whose axis points along +Y (towards the wall)."""
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=1.0, depth=1.0, location=(0,0,0))
    o = bpy.context.object
    o.name = name
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    o.rotation_euler = (D2R(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    m = mat(name + "_m", color, rough)
    _prep(o, parent, loc, rot, size, m)
    _outline_copy(o, ol, mat("outline_m", OUTLINE, 0.95), shift=0.006)
    return o

def blob(name, parent, size, loc=(0,0,0), color=WHITE, ol=0.045, rot=(0,0,0), rough=0.92, segs=48):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=segs//2, radius=1.0, location=(0,0,0))
    o = bpy.context.object
    o.name = name
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    bpy.ops.object.shade_smooth()
    m = mat(name + "_m", color, rough)
    _prep(o, parent, loc, rot, size, m)
    _outline_copy(o, ol, mat("outline_m", OUTLINE, 0.95), shift=ol + 0.008)
    return o

def box(name, parent, size, loc=(0,0,0), color=WHITE, rot=(0,0,0), bevel=0.0, rough=0.92):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0,0,0))
    o = bpy.context.object
    o.name = name
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    if bevel > 0:
        md = o.modifiers.new("bev", 'BEVEL')
        md.width = bevel
        md.segments = 4
    m = mat(name + "_m", color, rough)
    _prep(o, parent, loc, rot, size, m)
    return o

def torus(name, parent, big, small, loc=(0,0,0), color=GLASS, rot=(0,0,0), segs=48):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.mesh.primitive_torus_add(major_radius=big, minor_radius=small,
                                     major_segments=segs, minor_segments=8, location=(0,0,0))
    o = bpy.context.object
    o.name = name
    bpy.context.view_layer.objects.active = o
    o.select_set(True)
    o.rotation_euler = (D2R(90), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    bpy.ops.object.shade_smooth()
    m = mat(name + "_m", color, 0.55)
    _prep(o, parent, loc, rot, (1, 1, 1), m)
    return o

# ---------------- scene ----------------
def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = FSTART
    sc.frame_end = FEND

    # ===== background room =====
    bg = empty("bg", (0, 0, 0))
    box("wall", None, (9.0, 0.2, 4.0), (0, 7.2, 3.2), WALL)
    box("wall_low", bg, (9.0, 0.2, 1.3), (0, 7.15, 0.4), WALL2)
    box("floor", bg, (9.0, 7.0, 0.1), (0, 3.2, -0.05), FLOOR)

    # sofa (soft blocks)
    box("sofa_base", bg, (2.5, 1.1, 0.55), (-1.95, 3.9, 0.32), SOFA, bevel=0.12)
    box("sofa_back", bg, (2.5, 0.35, 0.85), (-1.95, 4.4, 0.75), SOFA, bevel=0.12)
    box("sofa_arm", bg, (0.32, 1.1, 0.7), (-3.1, 3.9, 0.42), SOFA2, bevel=0.1)
    box("sofa_arm2", bg, (0.32, 1.1, 0.7), (-0.8, 3.9, 0.42), SOFA2, bevel=0.1)
    box("cushion", bg, (0.55, 0.28, 0.5), (-2.35, 4.15, 0.72), CREAM, bevel=0.1, rot=(D2R(-10), 0, D2R(6)))

    # picture frame on the wall
    box("frame", bg, (0.9, 0.06, 1.05), (-2.30, 7.02, 2.60), FRAME, bevel=0.02)
    blob("frame_art", bg, (0.26, 0.03, 0.30), (-2.30, 6.95, 2.60), LEAF, ol=0.0, segs=24)
    for i in range(4):
        a = D2R(i * 90 + 20)
        blob("frame_petal%d" % i, bg, (0.09, 0.02, 0.19),
             (-2.30 + 0.17*math.sin(a), 6.95, 2.60 + 0.20*math.cos(a)), LEAF, ol=0.0, segs=20,
             rot=(0, a, 0))

    # floor lamp
    box("lamp_pole", bg, (0.06, 0.06, 1.7), (1.95, 3.4, 0.85), FRAME)
    blob("lamp_shade", bg, (0.30, 0.30, 0.26), (1.95, 3.4, 2.05), LAMPC, ol=0.0, segs=32)
    lamp_light = bpy.data.lights.new("lamp_bulb", 'POINT')
    lamp_light.energy = 25
    lamp_light.color = (1.0, 0.83, 0.60)
    lamp_light.shadow_soft_size = 0.35
    lo = bpy.data.objects.new("lamp_bulb", lamp_light)
    bpy.context.scene.collection.objects.link(lo)
    lo.location = (1.95, 3.4, 1.9)
    lo.parent = bg

    # plant in the corner
    box("pot", bg, (0.42, 0.42, 0.5), (2.85, 5.6, 0.25), SOFA2, bevel=0.06)
    for i, (dx, dz, sc_) in enumerate([(-0.18, 0.42, 1.0), (0.16, 0.5, 0.85), (0.02, 0.62, 0.7)]):
        blob("leaf%d" % i, bg, (0.16*sc_, 0.1, 0.34*sc_), (2.85+dx, 5.6, 0.55+dz), LEAF,
             ol=0.0, rot=(0, D2R(18 if dx > 0 else -22), 0), segs=24)

    bg.scale = (1.8, 1.8, 1.8)

    # ===== character =====
    root = empty("char_root", (0, 0, 0))

    body = empty("body", (0, 0, 0.98), root)
    blob("torso", body, (0.560, 0.36, 0.420), (0, 0, -0.01), CREAM, ol=0.044)
    blob("shoulder_l", body, (-0.500, 0.02, 0.24), (0.190, 0.175, 0.155), CREAM, ol=0.040)
    blob("shoulder_r", body, (0.500, 0.02, 0.24), (0.190, 0.175, 0.155), CREAM, ol=0.040)
    disc("scarf", body, (0.225, 0.30, 0.070), (0, -0.05, 0.375), SCARF, ol=0.028, segs=48)
    arm_l = empty("arm_l", (-0.265, -0.255, -0.02), body, rot=(0, D2R(-46), 0))
    blob("arm_l_m", arm_l, (0.130, 0.145, 0.330), (0, 0, -0.02), SLEEVE, ol=0.036)
    arm_r = empty("arm_r", (0.265, -0.255, -0.02), body, rot=(0, D2R(46), 0))
    blob("arm_r_m", arm_r, (0.130, 0.145, 0.330), (0, 0, -0.02), SLEEVE, ol=0.036)

    hand_l = empty("hand_l", (-0.105, -0.315, -0.20), body)
    disc("hand_l_palm", hand_l, (0.105, 0.075, 0.125), (0, 0, 0), WHITE, ol=0.030, segs=40)
    disc("hand_l_l1", hand_l, (0.075, 0.02, 0.009), (0, -0.055, 0.045), OUTLINE, ol=0.0, segs=24)
    disc("hand_l_l2", hand_l, (0.070, 0.02, 0.009), (0, -0.055, -0.015), OUTLINE, ol=0.0, segs=24)
    hand_r = empty("hand_r", (0.105, -0.315, -0.20), body)
    disc("hand_r_palm", hand_r, (0.105, 0.075, 0.125), (0, 0, 0), WHITE, ol=0.030, segs=40)
    disc("hand_r_l1", hand_r, (0.075, 0.02, 0.009), (0, -0.055, 0.045), OUTLINE, ol=0.0, segs=24)
    disc("hand_r_l2", hand_r, (0.070, 0.02, 0.009), (0, -0.055, -0.015), OUTLINE, ol=0.0, segs=24)

    neck = empty("neck", (0, 0, 1.34), root)
    disc("neck_m", neck, (0.120, 0.13, 0.095), (0, 0, 0), WHITE, ol=0.032, segs=32)

    head = empty("head", (0, 0, 1.88), root)
    disc("hair_back", head, (0.665, 0.30, 0.400), (0, 0.09, 0.265), HAIR, ol=0.040, segs=96)
    blob("lock_l", head, (0.085, 0.11, 0.235), (-0.590, -0.01, -0.05), HAIR, ol=0.030, rot=(0, D2R(6), 0), segs=28)
    blob("lock_r", head, (0.085, 0.11, 0.235), (0.590, -0.01, -0.05), HAIR, ol=0.030, rot=(0, D2R(-6), 0), segs=28)
    blob("bun", head, (0.155, 0.140, 0.145), (0, 0.12, 0.660), HAIR, ol=0.032, segs=32)
    disc("face", head, (0.615, 0.32, 0.560), (0, -0.03, 0.0), WHITE, ol=0.050, segs=96)
    disc("fringe", head, (0.450, 0.10, 0.150), (0, -0.155, 0.400), HAIR, ol=0.028, segs=80)
    for i, (hx, hz, hr, ang) in enumerate([(-0.18, 0.420, 0.120, 14), (0.05, 0.440, 0.130, -10)]):
        blob("strand%d" % i, head, (hr, 0.045, 0.024), (hx, -0.215, hz), HAIR2, ol=0.0,
             rot=(0, D2R(ang), 0), segs=24)

    brow_l = empty("brow_l", (-0.175, -0.235, 0.230), head)
    blob("brow_l_m", brow_l, (0.185, 0.050, 0.056), (0, 0, 0), OUTLINE, ol=0.0, segs=28)
    brow_r = empty("brow_r", (0.175, -0.235, 0.230), head)
    blob("brow_r_m", brow_r, (0.185, 0.050, 0.056), (0, 0, 0), OUTLINE, ol=0.0, segs=28)

    eye_l = empty("eye_l", (-0.215, -0.255, 0.030), head)
    blob("eye_l_m", eye_l, (0.050, 0.045, 0.058), (0, 0, 0), OUTLINE, ol=0.0, segs=24)
    disc("eye_l_hi", eye_l, (0.014, 0.02, 0.014), (-0.018, -0.050, 0.022), WHITE, ol=0.0, segs=16)
    disc("lid_l", eye_l, (0.062, 0.03, 0.013), (0, -0.01, 0.062), OUTLINE, ol=0.0, segs=24)
    eye_r = empty("eye_r", (0.215, -0.255, 0.030), head)
    blob("eye_r_m", eye_r, (0.050, 0.045, 0.058), (0, 0, 0), OUTLINE, ol=0.0, segs=24)
    disc("eye_r_hi", eye_r, (0.014, 0.02, 0.014), (-0.018, -0.050, 0.022), WHITE, ol=0.0, segs=16)
    disc("lid_r", eye_r, (0.062, 0.03, 0.013), (0, -0.01, 0.062), OUTLINE, ol=0.0, segs=24)

    torus("glass_l", head, 0.150, 0.013, (-0.215, -0.300, 0.030))
    torus("glass_r", head, 0.150, 0.013, (0.215, -0.300, 0.030))
    disc("glass_bridge", head, (0.055, 0.02, 0.011), (0, -0.300, 0.055), GLASS, ol=0.0, segs=24)
    disc("glass_arm_l", head, (0.085, 0.02, 0.011), (-0.395, -0.240, 0.055), GLASS, ol=0.0, segs=16, rot=(0, D2R(28), 0))
    disc("glass_arm_r", head, (0.085, 0.02, 0.011), (0.395, -0.240, 0.055), GLASS, ol=0.0, segs=16, rot=(0, D2R(-28), 0))

    disc("nose", head, (0.020, 0.02, 0.030), (0, -0.290, -0.095), OUTLINE, ol=0.0, segs=16)
    mouth = empty("mouth", (0, -0.290, -0.255), head)
    disc("mouth_m", mouth, (0.090, 0.05, 0.014), (0, 0, 0), OUTLINE, ol=0.0, segs=40)

    # ===== lights =====
    def area(name, loc, rot, size, energy, color):
        ld = bpy.data.lights.new(name, 'AREA')
        ld.energy = energy
        ld.color = color
        ld.shape = 'SQUARE'
        ld.size = size
        ob = bpy.data.objects.new(name, ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = loc
        ob.rotation_euler = rot
        return ob

    area("key", (-2.6, -3.2, 3.6), (D2R(58), 0, D2R(-38)), 4.0, 130, (1.0, 0.96, 0.90))
    area("fill", (3.2, -2.4, 2.1), (D2R(75), 0, D2R(52)), 4.5, 55, (0.86, 0.92, 1.0))
    area("rim", (0.8, 2.6, 3.2), (D2R(120), 0, D2R(8)), 2.5, 70, (1.0, 0.92, 0.85))

    world = bpy.data.worlds.new("W")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.42, 0.50, 0.50, 1.0)
    bg.inputs[1].default_value = 0.25

    # ===== camera =====
    target = empty("cam_target", (0, 0, 1.60))
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50.0
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, -6.9, 1.90)
    tr = cam.constraints.new('TRACK_TO')
    tr.target = target
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = head
    cam_data.dof.aperture_fstop = 1.2

    # ===== render settings =====
    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try:
        sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception:
        pass
    sc.cycles.max_bounces = 3
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 2
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 4
    sc.render.resolution_x = RESX
    sc.render.resolution_y = RESY
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.view_settings.exposure = 0.0
    sc.view_settings.look = 'None'
    sc.render.use_persistent_data = True
    if OUT:
        sc.render.filepath = OUT
        log("output path:", OUT)
    return dict(root=root, body=body, head=head, brow_l=brow_l, brow_r=brow_r,
                eye_l=eye_l, eye_r=eye_r, mouth=mouth, arm_l=arm_l, arm_r=arm_r,
                hand_l=hand_l, hand_r=hand_r, cam=cam, target=target)

# ---------------- animation ----------------
def kf(ob, path, frame, value):
    if path == "location":
        ob.location = value
    elif path == "scale":
        ob.scale = value
    elif path == "rotation_euler":
        ob.rotation_euler = value
    ob.keyframe_insert(data_path=path, frame=frame)

def animate(P):
    random.seed(20261229)

    root, body, head = P["root"], P["body"], P["head"]
    brow_l, brow_r = P["brow_l"], P["brow_r"]
    eye_l, eye_r, mouth = P["eye_l"], P["eye_r"], P["mouth"]
    arm_l, arm_r, hand_l, hand_r = P["arm_l"], P["arm_r"], P["hand_l"], P["hand_r"]
    cam, target = P["cam"], P["target"]

    # --- camera: slow push-in with a gentle drift ---
    cam_path = [
        (1,    (0.00, -6.95, 1.90)),
        (300,  (0.07, -6.75, 1.94)),
        (600,  (-0.10, -6.55, 1.90)),
        (900,  (0.12, -6.40, 1.96)),
        (1200, (-0.08, -6.25, 1.91)),
        (1500, (0.07, -6.15, 1.95)),
        (1728, (0.00, -6.05, 1.92)),
    ]
    for f, loc in cam_path:
        kf(cam, "location", f, loc)
    for f, loc in [(1, (0, 0, 1.62)), (600, (0, 0, 1.64)), (1200, (0, 0, 1.59)), (1728, (0, 0, 1.62))]:
        kf(target, "location", f, loc)

    # --- idle body sway + bob ---
    f = 1
    while f <= TOTAL:
        t = (f - 1) / FPS
        kf(root, "location", f, (0.035 * math.sin(t * 0.55), 0, 0.018 * math.sin(t * 1.15)))
        kf(body, "rotation_euler", f, (0, D2R(1.6 * math.sin(t * 0.5)), 0))
        kf(head, "rotation_euler", f, (D2R(1.2 * math.sin(t * 0.85 + 1.0)),
                                      D2R(2.6 * math.sin(t * 0.42)),
                                      D2R(1.5 * math.sin(t * 0.6 + 2.0))))
        f += 12

    # --- eyebrows: expression beats ---
    # (frame, dz, tilt_deg_l, tilt_deg_r)
    beats = [
        (1,   0.00,  0,   0),
        (60,  0.00,  0,   0),
        (100, 0.055, -10, 10),   # raise (surprise)
        (170, 0.055, -10, 10),
        (200, 0.00,  0,   0),
        (430, -0.012, 16, -16),  # frown (concern)
        (520, -0.012, 16, -16),
        (560, 0.00,  0,   0),
        (700, 0.030, -6,  6),    # interested
        (820, 0.030, -6,  6),
        (860, 0.00,  0,   0),
        (1030, -0.008, 12, -12),
        (1120, -0.008, 12, -12),
        (1160, 0.00,  0,   0),
        (1290, 0.060, -14, 14),
        (1400, 0.060, -14, 14),
        (1440, 0.00,  0,   0),
        (1600, 0.018, -4,  4),
        (1700, 0.00,  0,   0),
    ]
    for fr, dz, tl, trr in beats:
        kf(brow_l, "location", fr, (-0.175, -0.235, 0.230 + dz))
        kf(brow_r, "location", fr, (0.175, -0.235, 0.230 + dz))
        kf(brow_l, "rotation_euler", fr, (0, D2R(tl), 0))
        kf(brow_r, "rotation_euler", fr, (0, D2R(trr), 0))

    # --- blinking ---
    blinks = []
    f = 40
    while f < TOTAL - 20:
        blinks.append(f)
        f += random.randint(52, 118)
    for b in blinks:
        kf(eye_l, "scale", b - 3, (1, 1, 1))
        kf(eye_l, "scale", b, (1, 1, 0.10))
        kf(eye_l, "scale", b + 3, (1, 1, 1))
        kf(eye_r, "scale", b - 3, (1, 1, 1))
        kf(eye_r, "scale", b, (1, 1, 0.10))
        kf(eye_r, "scale", b + 3, (1, 1, 1))

    # --- talking: bursts of mouth movement ---
    talk_windows = [(30, 300), (430, 760), (880, 1150), (1260, 1560), (1650, 1710)]
    kf(mouth, "scale", 1, (1, 1, 1.0))
    for (s, e) in talk_windows:
        kf(mouth, "scale", s - 4, (1, 1, 1.0))
        fr = s
        while fr < e:
            amp = random.uniform(0.9, 5.2)
            w = 1.0 + random.uniform(-0.10, 0.16)
            kf(mouth, "scale", fr, (w, 1, amp))
            fr += random.randint(2, 4)
        kf(mouth, "scale", e + 6, (1, 1, 0.9))

    # --- arms / hands: small gestures ---
    kf(arm_l, "rotation_euler", 1, (0, D2R(-32), 0))
    kf(arm_l, "rotation_euler", 430, (0, D2R(-40), D2R(6)))
    kf(arm_l, "rotation_euler", 700, (0, D2R(-28), 0))
    kf(arm_l, "rotation_euler", 1290, (0, D2R(-42), D2R(-4)))
    kf(arm_l, "rotation_euler", 1500, (0, D2R(-30), 0))
    kf(arm_r, "rotation_euler", 1, (0, D2R(32), 0))
    kf(arm_r, "rotation_euler", 560, (0, D2R(38), D2R(-6)))
    kf(arm_r, "rotation_euler", 880, (0, D2R(26), 0))
    kf(arm_r, "rotation_euler", 1400, (0, D2R(42), D2R(5)))
    kf(arm_r, "rotation_euler", 1600, (0, D2R(30), 0))

    # right hand lifts in a small wave between frames 900-1180
    kf(hand_r, "location", 1, (0.105, -0.315, -0.20))
    kf(hand_r, "location", 880, (0.105, -0.315, -0.20))
    kf(hand_r, "location", 960, (0.40, -0.30, 0.12))
    kf(hand_r, "rotation_euler", 960, (0, 0, D2R(10)))
    kf(hand_r, "location", 1020, (0.46, -0.30, 0.24))
    kf(hand_r, "rotation_euler", 1020, (0, 0, D2R(-12)))
    kf(hand_r, "location", 1080, (0.40, -0.30, 0.12))
    kf(hand_r, "rotation_euler", 1080, (0, 0, D2R(10)))
    kf(hand_r, "location", 1150, (0.105, -0.315, -0.20))
    kf(hand_r, "rotation_euler", 1150, (0, 0, 0))

    # smooth all curves
    for ob in bpy.data.objects:
        ad = ob.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'

def main():
    P = build()
    animate(P)
    sc = bpy.context.scene
    log("built scene: objects=%d frames=%d-%d res=%dx%d samples=%d" %
        (len(bpy.data.objects), FSTART, FEND, RESX, RESY, SAMPLES))
    if STILLS:
        os.makedirs("/tmp/stills", exist_ok=True)
        for fr in STILLS:
            sc.frame_set(fr)
            sc.render.filepath = "/tmp/stills/still_%04d.png" % fr
            bpy.ops.render.render(write_still=True)
            log("still done", fr)
    else:
        bpy.ops.render.render(animation=True)
        log("animation done")

try:
    main()
except Exception:
    traceback.print_exc()
    sys.exit(1)
