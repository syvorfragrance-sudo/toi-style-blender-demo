# TOI-style 2D character demo. The character is generated art (9 expression
# variants) mapped onto flat planes; Blender animates camera + expression swaps.
# Run: blender -b -P scene.py -- --samples 16 --resx 960 --resy 540 --start 1 --end 1440
import bpy, sys, math, random, os, traceback

def log(*a): print("[scene]", *a, flush=True)

def get_args():
    a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    d = {"samples":"16","resx":"960","resy":"540","start":"1","end":"1440","stills":"","out":""}
    for i in range(0, len(a)-1, 2):
        d[a[i].lstrip("-")] = a[i+1]
    return d

A = get_args()
SAMPLES = int(A["samples"]); RESX = int(A["resx"]); RESY = int(A["resy"])
FSTART = int(A["start"]); FEND = int(A["end"])
STILLS = [int(x) for x in A["stills"].split(",") if x.strip()]
OUT = A.get("out", "")
HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.join(HERE, "assets")
FPS = 24
TOTAL = 1440
D2R = math.radians

EXPR = ["base", "brow_raised", "brow_angry", "brow_sad", "mouth_half", "mouth_open",
        "eyes_closed"]

# two-character cast: every expression key maps to a keyed art file
CAST = {
    "woman": {k: "char_woman_%s.png" % k for k in EXPR},
    "man": {"base": "char_man_base.png", "brow_raised": "char_man_brow_raised.png",
            "brow_angry": "char_man_brow_angry.png", "brow_sad": "char_man_brow_angry.png",
            "mouth_half": "char_man_mouth_open.png", "mouth_open": "char_man_mouth_open.png",
            "eyes_closed": "char_man_eyes_closed.png"},
}
# shot plan: woman 1-420, man 421-900, woman 901-1440
SHOTS = [(1, 420, "woman"), (421, 900, "man"), (901, TOTAL, "woman")]

def tex_mat(path):
    img = bpy.data.images.load(path)
    img.colorspace_settings.name = 'sRGB'
    m = bpy.data.materials.new(os.path.basename(path))
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    emi = nt.nodes.new("ShaderNodeEmission")
    trn = nt.nodes.new("ShaderNodeBsdfTransparent")
    mix = nt.nodes.new("ShaderNodeMixShader")
    tx = nt.nodes.new("ShaderNodeTexImage")
    tx.image = img
    tx.interpolation = 'Linear'
    tx.extension = 'CLIP'
    nt.links.new(tx.outputs["Color"], emi.inputs["Color"])
    nt.links.new(tx.outputs["Alpha"], mix.inputs["Fac"])
    nt.links.new(trn.outputs[0], mix.inputs[1])
    nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    m.blend_method = 'BLEND' if hasattr(m, "blend_method") else m.blend_method
    return m

def plane(name, w, h, loc, mat, parent=None):
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, 0))
    o = bpy.context.object
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(mat)
    o.parent = parent
    o.location = loc
    o.scale = (w, h, 1.0)
    o.rotation_euler = (D2R(90), 0, 0)
    o.visible_shadow = False
    return o

def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    sc.frame_start = FSTART
    sc.frame_end = FEND

    # background room plane (pre-softened art)
    room = plane("room", 15.0, 8.6, (0, 9.0, 1.35), tex_mat(os.path.join(ART, "room.png")))

    # character: one plane per expression variant, stacked at the same spot
    rig = bpy.data.objects.new("rig", None)
    bpy.context.scene.collection.objects.link(rig)
    rig.location = (0, 0, 0)

    CW, CH = 4.20, 4.20          # plane size (art is square)
    CZ = 0.46                     # vertical centre so the body runs off frame bottom
    planes = {}
    i = 0
    for who, files in CAST.items():
        for k in EXPR:
            p = plane("%s_%s" % (who, k), CW, CH, (0, -0.002 * i, CZ),
                      tex_mat(os.path.join(ART, files[k])), rig)
            planes[(who, k)] = p
            i += 1

    # camera
    focus = bpy.data.objects.new("focus", None)
    bpy.context.scene.collection.objects.link(focus)
    focus.location = (0, 0, 1.42)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50.0
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, -6.6, 1.35)
    tr = cam.constraints.new('TRACK_TO')
    tr.target = focus
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus
    cam_data.dof.aperture_fstop = 1.1

    world = bpy.data.worlds.new("W")
    bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.36, 0.42, 0.40, 1.0)
    bg.inputs[1].default_value = 0.6

    sc.render.engine = 'CYCLES'
    sc.cycles.device = 'CPU'
    sc.cycles.samples = SAMPLES
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True
    try: sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    sc.cycles.max_bounces = 2
    sc.cycles.diffuse_bounces = 1
    sc.cycles.transparent_max_bounces = 8
    sc.render.resolution_x = RESX
    sc.render.resolution_y = RESY
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGB'
    sc.render.film_transparent = False
    sc.view_settings.view_transform = 'Standard'
    sc.render.use_persistent_data = True
    if OUT:
        sc.render.filepath = OUT
    return dict(planes=planes, rig=rig, cam=cam, focus=focus)

def schedule():
    """frame -> expression key"""
    random.seed(20261229)
    who = {f: "woman" for f in range(1, TOTAL + 1)}
    for (s0, e0, w) in SHOTS:
        for f in range(s0, e0 + 1):
            who[f] = w
    sched = {f: "base" for f in range(1, TOTAL + 1)}

    # talking bursts: mouth flips between half and open
    talks = [(30, 300, False), (430, 760, True), (880, 1150, False), (1260, 1560, True), (1650, 1740, False)]
    for (s, e, raised) in talks:
        fr = s
        while fr < min(e, TOTAL):
            k = "mouth_open" if random.random() < 0.5 else "mouth_half"
            if raised and random.random() < 0.30:
                k = "brow_raised"
            for d in range(random.randint(3, 5)):
                if fr + d <= TOTAL:
                    sched[fr + d] = k
            fr += random.randint(3, 5)

    # eyebrow beats (only while the mouth is closed)
    beats = [(90, 150, "brow_raised"), (330, 400, "brow_angry"), (790, 850, "brow_sad"),
             (1180, 1240, "brow_raised"), (1580, 1640, "brow_angry")]
    for (s, e, k) in beats:
        for fr in range(s, min(e, TOTAL) + 1):
            if sched[fr] == "base":
                sched[fr] = k

    # blinks
    fr = 50
    while fr < TOTAL - 10:
        for d in range(3):
            if fr + d <= TOTAL:
                sched[fr + d] = "eyes_closed"
        fr += random.randint(70, 130)
    return {f: (who[f], sched[f] if sched[f] in CAST[who[f]] else "base") for f in sched}

def animate(P):
    planes, rig, cam, focus = P["planes"], P["rig"], P["cam"], P["focus"]
    sched = schedule()

    # visibility keyframes: constant interpolation, one span per change
    for k, ob in planes.items():
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=1)
        prev = None
        for f in range(1, TOTAL + 1):
            vis = (sched[f] == k)
            if vis != prev:
                ob.hide_render = not vis
                ob.keyframe_insert("hide_render", frame=f)
                prev = vis
        ob.hide_render = True

    # gentle idle motion of the whole character rig
    for f in range(1, TOTAL + 1, 12):
        t = (f - 1) / FPS
        rig.location = (0.010 * math.sin(t * 0.5), 0, 0.016 * math.sin(t * 1.05))
        rig.rotation_euler = (0, 0, D2R(0.6 * math.sin(t * 0.42)))
        rig.keyframe_insert("location", frame=f)
        rig.keyframe_insert("rotation_euler", frame=f)

    # camera: slow push-in with a drift
    for f, loc in [(1, (0.00, -6.62, 1.35)), (360, (0.06, -6.38, 1.38)),
                   (720, (-0.08, -6.18, 1.34)), (1080, (0.09, -6.02, 1.39)),
                   (1440, (0.00, -5.88, 1.35))]:
        cam.location = loc
        cam.keyframe_insert("location", frame=f)
    for f, loc in [(1, (0, 0, 1.42)), (720, (0, 0, 1.44)), (1440, (0, 0, 1.41))]:
        focus.location = loc
        focus.keyframe_insert("location", frame=f)

    for ob in (rig, cam, focus):
        ad = ob.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'
    for ob in planes.values():
        ad = ob.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'

def main():
    P = build()
    animate(P)
    sc = bpy.context.scene
    log("built: objects=%d frames=%d-%d res=%dx%d samples=%d" %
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
