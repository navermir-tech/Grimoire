# blender_asset_shots.py — 리깅 에셋(.blend · .fbx · .glb)의 동작 프레임을 여러 각도로 찍고, 고른 뼈의 세계 좌표를 적는다(고치지 않는다).
#   blender -b --factory-startup --disable-autoexec -P art/tools/blender_asset_shots.py -- <에셋> <out_dir> --poses "동작:프레임,동작:프레임"
#       [--views "front:0:5,side:270:5,back:180:5,top:0:89,q:315:25"] [--size 480] [--bones "뼈,뼈"] [--hide "오브젝트,오브젝트"] [--tag 이름] [--flat]
# 보기 = 이름:방위각:올려본각(도). 방위각 0 = −Y 쪽에서 봄(우리 새 · Tripo 결과의 정면), 270 = +X 쪽에서 봄.
# 남의 에셋 렌더는 저장소 · 문서 사이트에 올리지 않는다(공유 노트 폴더에만).
import json
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
POSES = [(p.rsplit(":", 1)[0], float(p.rsplit(":", 1)[1])) for p in opt("--poses", "").split(",") if p]
VIEWS = [(v.split(":")[0], float(v.split(":")[1]), float(v.split(":")[2])) for v in opt("--views", "front:0:5,side:270:5,back:180:5,top:0:89,q:315:25").split(",")]
SIZE = int(opt("--size", "480"))
BONES = [b for b in opt("--bones", "").split(",") if b]
HIDE = [b for b in opt("--hide", "").split(",") if b]
TAG = opt("--tag", os.path.splitext(os.path.basename(SRC))[0].replace(" ", "_"))
FLAT = "--flat" in argv
os.makedirs(OUT, exist_ok=True)

ext = os.path.splitext(SRC)[1].lower()
if ext == ".blend":
    bpy.ops.wm.open_mainfile(filepath=SRC, use_scripts=False)
else:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    (bpy.ops.import_scene.fbx if ext == ".fbx" else bpy.ops.import_scene.gltf)(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
for o in scene.objects:
    if o.name in HIDE or o.type in ("CAMERA", "LIGHT"):
        o.hide_render = True
meshes = [o for o in scene.objects if o.type == "MESH" and not o.hide_render and any(m.type == "ARMATURE" for m in o.modifiers)]


def set_action(name, frame):
    act = bpy.data.actions.get(name) or next((a for a in bpy.data.actions if a.name.endswith(name)), None)
    if act is None:
        raise SystemExit(f"동작 없음: {name} — 있는 것 {[a.name for a in bpy.data.actions]}")
    ad = arm.animation_data or arm.animation_data_create()
    for tr in ad.nla_tracks:
        tr.mute = True
    ad.action = act
    if getattr(act, "slots", None) and len(act.slots):
        ad.action_slot = act.slots[0]
    scene.frame_set(int(frame), subframe=frame - int(frame))
    bpy.context.view_layer.update()
    return act


def bounds():
    dg = bpy.context.evaluated_depsgraph_get()
    lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
    for o in meshes:
        ev = o.evaluated_get(dg)
        me = ev.to_mesh()
        for i in range(0, len(me.vertices), 7):
            w = ev.matrix_world @ me.vertices[i].co
            lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
        ev.to_mesh_clear()
    return lo, hi


# 빛 · 카메라 · 렌더
scene.render.engine = "BLENDER_EEVEE"
scene.render.resolution_x = scene.render.resolution_y = SIZE
scene.render.film_transparent = False
scene.render.image_settings.file_format = "PNG"
scene.view_settings.view_transform = "Standard"
world = bpy.data.worlds.new("shots")
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs[0].default_value = (0.55, 0.57, 0.6, 1)
bg.inputs[1].default_value = 1.0
scene.world = world
sun = bpy.data.objects.new("shots_sun", bpy.data.lights.new("shots_sun", "SUN"))
sun.data.energy = 2.5
sun.rotation_euler = (math.radians(50), 0, math.radians(30))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("shots_cam", bpy.data.cameras.new("shots_cam"))
cam.data.type = "ORTHO"
scene.collection.objects.link(cam)
scene.camera = cam
if FLAT:
    for o in meshes:
        m = bpy.data.materials.new("flat")
        m.diffuse_color = (0.55, 0.5, 0.42, 1)
        o.data.materials.clear()
        o.data.materials.append(m)

# 모든 자세를 한 틀(같은 축척)에 넣는다
lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
for name, fr in POSES:
    set_action(name, fr)
    a, b = bounds()
    lo, hi = Vector(map(min, lo, a)), Vector(map(max, hi, b))
mid = (lo + hi) / 2
span = max(hi - lo) * 1.12
cam.data.ortho_scale = span
cam.data.clip_start, cam.data.clip_end = span * 0.01, span * 20
if opt("--ground", ""):  # 땅 판(선택): --ground <높이 m> — 그 높이에 넓은 판을 깔아 뜨거나 묻힌 곳이 보이게(틀 · 축척은 판 없이 잰 그대로)
    bpy.ops.mesh.primitive_plane_add(size=span * 40, location=(mid.x, mid.y, float(opt("--ground", "0"))))
    _gm = bpy.data.materials.new("shots_ground")
    _gm.diffuse_color = (0.30, 0.33, 0.28, 1)
    bpy.context.object.data.materials.append(_gm)
report = {"file": os.path.basename(SRC), "center": list(mid), "scale": span, "size": SIZE, "poses": []}
print(f"[shots] 틀 가운데 {[round(x, 4) for x in mid]} · 축척 {span:.4f} m · 자세 {len(POSES)} · 보기 {[v[0] for v in VIEWS]}")
for name, fr in POSES:
    act = set_action(name, fr)
    row = {"action": act.name, "frame": fr, "bones": {}}
    for b in BONES:
        pb = arm.pose.bones.get(b)
        if pb:
            row["bones"][b] = [round(x, 5) for x in (arm.matrix_world @ pb.head)] + [round(x, 5) for x in (arm.matrix_world @ pb.tail)]
    a, b2 = bounds()
    row["min"], row["max"] = [round(x, 4) for x in a], [round(x, 4) for x in b2]
    report["poses"].append(row)
    short = name.split("|")[-1]
    for vn, az, el in VIEWS:
        azr, elr = math.radians(az), math.radians(el)
        d = Vector((math.sin(azr) * math.cos(elr), -math.cos(azr) * math.cos(elr), math.sin(elr)))
        cam.location = mid + d * span * 5
        cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(OUT, f"{TAG}_{short}_f{int(fr):03d}_{vn}.png")
        bpy.ops.render.render(write_still=True)
    print(f"[shots] {short} f{fr:g} 크기 {[round(y - x, 4) for x, y in zip(a, b2)]} m" + (f" · 뼈 {row['bones']}" if BONES else ""))
with open(os.path.join(OUT, f"{TAG}_shots.json"), "w", encoding="utf-8") as f:
    json.dump(report, f, ensure_ascii=False, indent=1)
