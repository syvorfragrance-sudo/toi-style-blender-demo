# TOI-style scripted video: flat 2D art on planes, shot list, lie counters.
# Run: blender -b -P scene_script.py -- --samples 10 --resx 1280 --resy 720 --start 1 --end 1440
import bpy, sys, math, random, os, json, traceback

def log(*a): print("[scene]", *a, flush=True)

def get_args():
    a = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
    d = {"samples":"16","resx":"960","resy":"540","start":"1","end":"1440","stills":"","out":"","shots":"shots.json"}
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
SART = os.path.join(ART, "script")
FPS = 24
D2R = math.radians

# ---------------------------------------------------------------- shot list
# loaded from shots.json so timing can follow the voice-over
with open(os.path.join(HERE, A["shots"])) as fh:
    SHOTDATA = json.load(fh)
TOTAL = int(round(SHOTDATA["duration"] * FPS))
SEGS = SHOTDATA["segments"]

EXPR = ["base", "brow_raised", "brow_angry", "brow_sad", "mouth_half", "mouth_open", "eyes_closed"]
CAST = {
    "woman": {k: "char_woman_%s.png" % k for k in EXPR},
    "man": {"base": "char_man_base.png", "brow_raised": "char_man_brow_raised.png",
            "brow_angry": "char_man_brow_angry.png", "brow_sad": "char_man_brow_angry.png",
            "mouth_half": "char_man_mouth_open.png", "mouth_open": "char_man_mouth_open.png",
            "eyes_closed": "char_man_eyes_closed.png"},
    "wrestler": {"base": "char_wrestler_base.png", "brow_raised": "char_wrestler_brow_angry.png",
                 "brow_angry": "char_wrestler_brow_angry.png", "brow_sad": "char_wrestler_brow_angry.png",
                 "mouth_half": "char_wrestler_mouth_open.png", "mouth_open": "char_wrestler_mouth_open.png",
                 "eyes_closed": "char_wrestler_eyes_closed.png"},
    "man31": {"base": "char_man31_base.png", "brow_raised": "char_man31_base.png",
              "brow_angry": "char_man31_base.png", "brow_sad": "char_man31_base.png",
              "mouth_half": "char_man31_mouth_open.png", "mouth_open": "char_man31_mouth_open.png",
              "eyes_closed": "char_man31_base.png"},
    "man40": {"base": "char_man40_base.png", "brow_raised": "char_man40_base.png",
              "brow_angry": "char_man40_base.png", "brow_sad": "char_man40_base.png",
              "mouth_half": "char_man40_mouth_open.png", "mouth_open": "char_man40_mouth_open.png",
              "eyes_closed": "char_man40_base.png"},
    "man74": {"base": "char_man74_base.png", "brow_raised": "char_man74_base.png",
              "brow_angry": "char_man74_base.png", "brow_sad": "char_man74_base.png",
              "mouth_half": "char_man74_mouth_open.png", "mouth_open": "char_man74_mouth_open.png",
              "eyes_closed": "char_man74_base.png"},
    "boss": {"base": "char_boss_base.png", "brow_raised": "char_boss_brow_raised.png",
             "brow_angry": "char_boss_brow_raised.png", "brow_sad": "char_boss_brow_raised.png",
             "mouth_half": "char_boss_mouth_open.png", "mouth_open": "char_boss_mouth_open.png",
             "eyes_closed": "char_boss_base.png"},
}
BGS = {"hall": "bg_hall_soft.png", "class": "bg_class_soft.png", "gym": "bg_gym_soft.png", "office": "bg_office_soft.png",
       "wrestle": "bg_wrestle_soft.png", "stadium": "bg_stadium_soft.png", "gym2": "bg_gym2_soft.png",
       "bedroom": "bg_bedroom_soft.png", "kitchen": "bg_kitchen_soft.png", "court": "bg_court_soft.png",
       "bath": "bg_bath_soft.png", "street": "bg_street_soft.png", "covered": "bg_covered_soft.png",
       "gate": "bg_gate_soft.png", "grad": "bg_grad_soft.png",
       "freeze": "bg_freeze_soft.png", "freeze2": "bg_freeze2_soft.png",
       "shop": "bg_shop_soft.png", "house": "bg_house_soft.png", "funeral": "bg_funeral_soft.png"}

CW, CH = 4.20, 4.20
CZ = 0.46
CAM_Y = -7.90
CAM_Z = 1.75
FOCUS_Z = 1.75
COUNTER_Z = 2.90
MIRROR_S = 0.55
CHAR_A_X = -1.30
MIRROR_X = 1.30
Z_A = 0.90
COUNTER_W, COUNTER_H = 0.86, 0.39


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
    return m


def glass_mat():
    m = bpy.data.materials.new("glass")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    trn = nt.nodes.new("ShaderNodeBsdfTransparent")
    emi = nt.nodes.new("ShaderNodeEmission")
    emi.inputs[0].default_value = (0.86, 0.93, 0.99, 1.0)
    mix = nt.nodes.new("ShaderNodeMixShader")
    mix.inputs["Fac"].default_value = 0.045
    nt.links.new(trn.outputs[0], mix.inputs[1])
    nt.links.new(emi.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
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

    objs = {}
    # backgrounds
    for k, f in BGS.items():
        objs[("bg", k)] = plane("bg_" + k, 17.0, 9.6, (0, 9.0, 1.35), tex_mat(os.path.join(SART, f)))
    # plain light card background for the end card
    card = bpy.data.materials.new("cardmat")
    card.use_nodes = True
    nt = card.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    o = nt.nodes.new("ShaderNodeOutputMaterial")
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = (0.96, 0.94, 0.89, 1.0)
    nt.links.new(e.outputs[0], o.inputs["Surface"])
    objs[("bg", "card")] = plane("bg_card", 17.0, 9.6, (0, 9.0, 1.35), card)

    # characters
    rig = bpy.data.objects.new("rig", None)
    bpy.context.scene.collection.objects.link(rig)
    rig.location = (0, 0, 0)
    i = 0
    for who, files in CAST.items():
        for k in EXPR:
            objs[("char", who, k)] = plane("%s_%s" % (who, k), CW, CH, (0, -0.002 * i, CZ),
                                           tex_mat(os.path.join(ART, files[k])), rig)
            i += 1

    # mirror-scene cast: real subject (left) and reflection (right, flipped)
    for who, files in CAST.items():
        for k in EXPR:
            objs[("charA", who, k)] = plane("A_%s_%s" % (who, k), CW * MIRROR_S, CH * MIRROR_S,
                                            (CHAR_A_X, -0.40 - 0.001 * i, Z_A),
                                            tex_mat(os.path.join(ART, files[k])))
            objs[("mirror", who, k)] = plane("M_%s_%s" % (who, k), -CW * MIRROR_S, CH * MIRROR_S,
                                             (MIRROR_X, -0.42, Z_A),
                                             tex_mat(os.path.join(ART, files[k])))
            i += 1
    objs[("mframe", "A")] = plane("mframeA", 3.10, 3.50, (MIRROR_X, -0.50, 1.40),
                                  tex_mat(os.path.join(SART, "mirror_frame.png")))
    objs[("glass", "A")] = plane("glassA", 2.90, 3.30, (MIRROR_X, -0.46, 1.40), glass_mat())
    objs[("mframe", "B")] = plane("mframeB", 4.80, 2.90, (0, -0.12, 1.60),
                                  tex_mat(os.path.join(SART, "mirror_frame_big.png")))
    objs[("glass", "B")] = plane("glassB", 4.60, 2.70, (0, -0.10, 1.60), glass_mat())

    # counters above the head
    counters = sorted({seg["counter"] for seg in SEGS if seg.get("counter")})
    log("counters:", counters)
    for n in counters:
        objs[("cnt", n)] = plane("cnt_" + n, COUNTER_W, COUNTER_H,
                                 (0, -0.20, COUNTER_Z), tex_mat(os.path.join(SART, "counter_%s.png" % n)))

    # camera
    focus = bpy.data.objects.new("focus", None)
    bpy.context.scene.collection.objects.link(focus)
    focus.location = (0, 0, FOCUS_Z)
    cam_data = bpy.data.cameras.new("cam")
    cam_data.lens = 50.0
    cam_data.sensor_width = 36.0
    cam = bpy.data.objects.new("cam", cam_data)
    bpy.context.scene.collection.objects.link(cam)
    cam.location = (0, CAM_Y, CAM_Z)
    tr = cam.constraints.new('TRACK_TO')
    tr.target = focus
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    bpy.context.scene.camera = cam
    cam_data.dof.use_dof = True
    cam_data.dof.focus_object = focus
    cam_data.dof.aperture_fstop = 0.9

    world = bpy.data.worlds.new("W")
    bpy.context.scene.world = world
    world.use_nodes = True
    bgn = world.node_tree.nodes.get("Background")
    bgn.inputs[0].default_value = (0.36, 0.42, 0.40, 1.0)
    bgn.inputs[1].default_value = 0.6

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
    return dict(objs=objs, rig=rig, cam=cam, focus=focus)


def seg_at(frame):
    for s in SEGS:
        f0 = int(round(s["t0"] * FPS)) + 1
        f1 = int(round(s["t1"] * FPS))
        if f0 <= frame <= f1:
            return s, f0, f1
    return SEGS[-1], 1, TOTAL


def expression_schedule():
    """frame -> expression key, per character segment (talking, brows, blinks)."""
    random.seed(20261229)
    ex = {}
    for s in SEGS:
        if not s.get("char"):
            continue
        f0 = int(round(s["t0"] * FPS)) + 1
        f1 = int(round(s["t1"] * FPS))
        for f in range(f0, f1 + 1):
            ex[f] = "base"
        # talking bursts fill most of the segment
        fr = f0 + random.randint(2, 8)
        while fr < f1 - 6:
            k = "mouth_open" if random.random() < 0.55 else "mouth_half"
            for d in range(random.randint(3, 5)):
                if fr + d <= f1:
                    ex[fr + d] = k
            fr += random.randint(4, 7)
        # an eyebrow beat early in the segment
        bstart = f0 + int((f1 - f0) * 0.15)
        for f in range(bstart, min(bstart + 40, f1) + 1):
            if ex.get(f) == "base":
                ex[f] = s.get("brow", "brow_raised")
        # blinks
        fr = f0 + random.randint(20, 40)
        while fr < f1 - 3:
            for d in range(3):
                if fr + d <= f1:
                    ex[fr + d] = "eyes_closed"
            fr += random.randint(75, 120)
    return ex


def animate(P):
    objs, rig, cam, focus = P["objs"], P["rig"], P["cam"], P["focus"]
    ex = expression_schedule()

    def visible(obj_key, frame):
        s, f0, f1 = seg_at(frame)
        kind = obj_key[0]
        if kind == "bg":
            return s.get("bg") == obj_key[1]
        if kind == "char":
            if s.get("char") != obj_key[1] or s.get("mirror") == "A":
                return False
            return ex.get(frame, "base") == obj_key[2]
        if kind == "charA":
            if s.get("char") != obj_key[1] or s.get("mirror") != "A":
                return False
            return ex.get(frame, "base") == obj_key[2]
        if kind == "mirror":
            if s.get("mirror") != "A":
                return False
            return s.get("mirror_who") == obj_key[1] and s.get("mirror_expr", "mouth_open") == obj_key[2]
        if kind == "mframe":
            return s.get("mirror") == obj_key[1]
        if kind == "glass":
            return s.get("mirror") == obj_key[1]
        if kind == "cnt":
            return s.get("counter") == obj_key[1]
        return False

    # per-segment card size / height (thought bubbles need to be bigger)
    for s_ in SEGS:
        f0 = int(round(s_["t0"] * FPS)) + 1
        sc = s_.get("card_scale", 1.0)
        cz = s_.get("card_z", COUNTER_Z)
        for key, ob in objs.items():
            if key[0] != "cnt":
                continue
            ob.scale = (COUNTER_W * sc, COUNTER_H * sc, 1.0)
            ob.location = (ob.location.x, ob.location.y, cz)
            ob.keyframe_insert("scale", frame=f0)
            ob.keyframe_insert("location", frame=f0)

    for key, ob in objs.items():
        ob.hide_render = True
        ob.keyframe_insert("hide_render", frame=1)
        prev = None
        for f in range(1, TOTAL + 1):
            vis = visible(key, f)
            if vis != prev:
                ob.hide_render = not vis
                ob.keyframe_insert("hide_render", frame=f)
                prev = vis
        ob.hide_render = True

    # idle motion of the character rig
    for f in range(1, TOTAL + 1, 12):
        t = (f - 1) / FPS
        rig.location = (0.010 * math.sin(t * 0.5), 0, 0.016 * math.sin(t * 1.05))
        rig.rotation_euler = (0, 0, D2R(0.6 * math.sin(t * 0.42)))
        rig.keyframe_insert("location", frame=f)
        rig.keyframe_insert("rotation_euler", frame=f)

    # camera: small drift inside each segment, gentle push across the film
    for s in SEGS:
        f0 = int(round(s["t0"] * FPS)) + 1
        f1 = int(round(s["t1"] * FPS))
        span = (s["t1"] - s["t0"])
        base = s.get("cam_y", CAM_Y)
        for (frac, dx, dy) in ((0.0, -0.05, 0.10), (0.5, 0.06, 0.0), (1.0, -0.02, -0.08)):
            f = int(f0 + (f1 - f0) * frac)
            cam.location = (dx, base + dy, CAM_Z)
            cam.keyframe_insert("location", frame=max(1, f))
        fz = s.get("focus_z", FOCUS_Z)
        for (frac, dz) in ((0.0, -0.02), (1.0, 0.02)):
            f = int(f0 + (f1 - f0) * frac)
            focus.location = (0, 0, fz + dz)
            focus.keyframe_insert("location", frame=max(1, f))

    for ob in (rig, cam, focus):
        ad = ob.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'
                    kp.handle_left_type = 'AUTO_CLAMPED'
                    kp.handle_right_type = 'AUTO_CLAMPED'
    for ob in objs.values():
        ad = ob.animation_data
        if ad and ad.action:
            for fc in ad.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'CONSTANT'


def main():
    P = build()
    animate(P)
    sc = bpy.context.scene
    log("built: objects=%d frames=%d-%d res=%dx%d samples=%d segs=%d" %
        (len(bpy.data.objects), FSTART, FEND, RESX, RESY, SAMPLES, len(SEGS)))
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
