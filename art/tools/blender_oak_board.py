# 참나무 · 사과나무 검수 그림(2026-12-01 — art/tools/oak_check.py 흠을 자홍으로).
#   blender -b --factory-startup -P art/tools/blender_oak_board.py -- <결과 폴더> [--gen <생성기.py>] [변형 …]
#   → <결과 폴더>/<변형>_<보기>.png : front · side · back · top(잎 포함) · bark_front · bark_side(가지만 + 흠 표시) · fork · fork_bark(첫 갈래 근접)
# 생성기를 그대로 불러 같은 메시를 만든다(--gen 으로 고치기 전 생성기와 견줄 수 있다). 흠 표시:
#   잎 카드 — 가지 겉에서 0.45 m 넘게 뜬 것(b)을 자홍으로 칠한다. 공 — (a) 꺾임 · (c) 끊김 · (d) 굵어짐 자리에 자홍 공.
import importlib.util
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import blender_oak_preview as P  # noqa: E402 — material()
import oak_check  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTDIR = argv.pop(0)
GEN = os.path.join(HERE, "blender_oak.py")
if "--gen" in argv:
    k = argv.index("--gen")
    GEN = argv[k + 1]
    del argv[k:k + 2]
spec = importlib.util.spec_from_file_location("oakgen", GEN)
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
NAMES = argv or [n for n in G.SPECIES if n not in ("A", "B", "C")]
os.makedirs(OUTDIR, exist_ok=True)


def emit_mat(name, color, alpha_from=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = color
    b.inputs["Emission Color"].default_value = color
    b.inputs["Emission Strength"].default_value = 1.5
    if alpha_from:
        img = m.node_tree.nodes.new("ShaderNodeTexImage")
        img.image = bpy.data.images.load(os.path.join(P.TEX, alpha_from))
        m.node_tree.links.new(img.outputs["Alpha"], b.inputs["Alpha"])
    return m


def leaf_mat():
    """잎 카드: 아틀라스 색 × 잎 색조 × 정점 색 R(속 그늘), 알파 — 미리 보기 material() 의 잎은 5.2 에서 네모로 나왔다"""
    m = bpy.data.materials.new("LeafB")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(os.path.join(P.TEX, "T_GrimOak_Leaves.png"))
    vc = nt.nodes.new("ShaderNodeVertexColor")
    vc.layer_name = "Col"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(vc.outputs["Color"], sep.inputs["Color"])
    rng_ = nt.nodes.new("ShaderNodeMapRange")
    rng_.inputs["To Min"].default_value = 0.3
    nt.links.new(sep.outputs["Red"], rng_.inputs["Value"])
    tint = nt.nodes.new("ShaderNodeVectorMath")
    tint.operation = "MULTIPLY"
    tint.inputs[1].default_value = (0.7, 0.8, 0.5)
    nt.links.new(img.outputs["Color"], tint.inputs[0])
    sc_ = nt.nodes.new("ShaderNodeVectorMath")
    sc_.operation = "SCALE"
    nt.links.new(tint.outputs["Vector"], sc_.inputs[0])
    nt.links.new(rng_.outputs["Result"], sc_.inputs["Scale"])
    nt.links.new(sc_.outputs["Vector"], b.inputs["Base Color"])
    nt.links.new(img.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.8
    return m


def scene_setup():
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x = sc.render.resolution_y = 480
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs["Color"].default_value = (0.62, 0.72, 0.84, 1)
    w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
    sc.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), 0, math.radians(35))
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=80)
    gm = bpy.data.materials.new("Ground")
    gm.use_nodes = True
    gm.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.25, 0.3, 0.14, 1)
    bpy.context.object.data.materials.append(gm)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


def look(cam, loc, target):
    cam.location = loc
    cam.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def render(sc, path):
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)


for nm in NAMES:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sp = G.SPECIES[nm]
    mesh, _ = G.build(nm, sp)
    stem = f"SM_Grim{nm}" if nm.startswith("Apple") else f"SM_GrimOak_{nm}"
    summary, out = oak_check.check(dict(chains=mesh.chains, leaves=[(tuple(p), k) for p, k in mesh.leaves], faces=len(mesh.f)))
    print(f"[board] {nm} {summary}")
    sc, cam = scene_setup()
    bark = P.material("BarkP", "T_GrimOak_Bark.png", normal="T_GrimOak_Bark_N.png")
    leaf = leaf_mat()
    bad_leaf = emit_mat("LeafBad", (1.0, 0.0, 0.85, 1.0), "T_GrimOak_Leaves.png")
    bad = emit_mat("Bad", (1.0, 0.0, 0.85, 1.0))
    obj = G.to_object(stem, mesh)
    obj.data.materials[0] = bark                         # clear() 는 면 재질 번호를 0 으로 되돌린다 — 자리를 바꿔 끼운다
    obj.data.materials[1] = leaf
    obj.data.materials.append(bad_leaf)
    leaf_faces = [fi for fi, mt in enumerate(mesh.mat) if mt == 1]
    for d in out["b"]:
        obj.data.polygons[leaf_faces[d["i"]]].material_index = 2
    # 가지만 보는 몸(잎 면을 뺀 복사)
    bark_mesh = G.Mesh()
    keep = [fi for fi, mt in enumerate(mesh.mat) if mt == 0]
    remap = {}
    for fi in keep:
        f = mesh.f[fi]
        nf = []
        for vi in f:
            if vi not in remap:
                remap[vi] = len(bark_mesh.v)
                bark_mesh.v.append(mesh.v[vi])
                bark_mesh.nrm.append(mesh.nrm[vi])
            nf.append(remap[vi])
        bark_mesh.f.append(tuple(nf))
        bark_mesh.uv.append(mesh.uv[fi])
        bark_mesh.col.append(mesh.col[fi])
        bark_mesh.mat.append(0)
    bobj = G.to_object(stem + "_bark", bark_mesh)
    bobj.data.materials[0] = bark
    fobj = G.to_object(stem + "_fruit", mesh.fruit, ("AppleP",)) if getattr(mesh, "fruit", None) else None
    if fobj:
        fobj.data.materials[0] = emit_mat("AppleRed", (0.5, 0.05, 0.03, 1.0))
    # 흠 공
    H = max(v.z for v in mesh.v)
    markers = []
    for key in ("a", "c", "d"):
        for d in out[key]:
            bpy.ops.mesh.primitive_uv_sphere_add(radius=max(0.1, H * 0.012), location=d["p"], segments=12, ring_count=8)
            mk = bpy.context.object
            mk.data.materials.append(bad)
            markers.append(mk)
    xs = [v.x for v in mesh.v]
    ys = [v.y for v in mesh.v]
    zs = [v.z for v in mesh.v]
    cx, cy = (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2
    span = max(max(xs) - min(xs), max(ys) - min(ys), max(zs) + 0.3)
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = span * 1.08
    zc = max(zs) / 2
    far = span * 3

    def show(full):
        obj.hide_render = not full
        bobj.hide_render = full
        if fobj:
            fobj.hide_render = not full
        for mk in markers:
            mk.hide_render = full

    show(True)
    for view, loc in (("front", (cx, cy - far, zc)), ("side", (cx + far, cy, zc)), ("back", (cx, cy + far, zc))):
        look(cam, loc, (cx, cy, zc))
        render(sc, os.path.join(OUTDIR, f"{nm}_{view}.png"))
    look(cam, (cx, cy + 0.001, far), (cx, cy, 0))
    render(sc, os.path.join(OUTDIR, f"{nm}_top.png"))
    show(False)
    for view, loc in (("bark_front", (cx, cy - far, zc)), ("bark_side", (cx + far, cy, zc))):
        look(cam, loc, (cx, cy, zc))
        render(sc, os.path.join(OUTDIR, f"{nm}_{view}.png"))
    # 첫 갈래 근접(사람 눈높이보다 조금 위, 갈래를 비스듬히 올려다본다)
    fork_z = mesh.info["fork_z"]
    r0 = sp["trunk_r"]
    cam.data.type = "PERSP"
    cam.data.lens = 22
    dist = 3.5 * r0 + 2.2
    tgt = (0, 0, fork_z + 0.3)
    loc = (dist * 0.8, -dist, max(1.6, fork_z - 0.4))
    show(True)
    look(cam, loc, tgt)
    render(sc, os.path.join(OUTDIR, f"{nm}_fork.png"))
    show(False)
    render(sc, os.path.join(OUTDIR, f"{nm}_fork_bark.png"))
    import json
    json.dump(summary, open(os.path.join(OUTDIR, f"{nm}_summary.json"), "w"))
