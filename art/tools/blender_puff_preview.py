"""성별 부풀림(Q254 정점 마스크) 미리 보기 — 재질 M_GrimCreature 의 WPO(정점 색 R × SexPuff cm × 법선)를 블렌더에서 같은 식으로 밀어 앞 · 옆을 찍는다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_puff_preview.py -- <리깅.glb(정점 색 Col)> <결과.png> 0,4,8

결과: 부풀림 값마다 앞(위) · 옆(아래) 두 칸, 가로로 값 순서. 마스크 자리는 붉게 칠하지 않고 텍스처 그대로(정점 색은 내보내기 전에 끈다).
"""
import math
import sys

import bpy
from mathutils import Euler, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]
PUFFS = [float(x) for x in (argv[2] if len(argv) > 2 else "0,4,8").split(",")]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
mesh = next(o for o in scene.objects if o.type == "MESH" and o.data.color_attributes)
arm = next(o for o in scene.objects if o.type == "ARMATURE")
if arm.animation_data:
    arm.animation_data.action = None  # 쉰 자세
# glTF 가져오기는 COLOR_0 을 기본색에 곱한다 — 미리 보기에선 끊는다(언리얼 재질은 WPO 에만 쓴다)
for mat in mesh.data.materials:
    if mat and mat.use_nodes:
        for n in list(mat.node_tree.nodes):
            if n.type in ("VERTEX_COLOR", "ATTRIBUTE") or (n.type == "MIX" and any(l.from_node.type in ("VERTEX_COLOR", "ATTRIBUTE") for i in n.inputs for l in i.links)):
                for out in n.outputs:
                    for l in list(out.links):
                        mat.node_tree.links.remove(l)
col = mesh.data.color_attributes[0]  # 가져오면 이름이 Col 이 아닐 수 있다(COLOR_0 · Color)
base = [v.co.copy() for v in mesh.data.vertices]
nrm = [v.normal.copy() for v in mesh.data.vertices]
# 가져온 정점 색은 면 모서리마다(CORNER)일 수 있다 — 정점마다 가장 큰 값
mask = [0.0] * len(mesh.data.vertices)
if col.domain == "CORNER":
    for loop in mesh.data.loops:
        mask[loop.vertex_index] = max(mask[loop.vertex_index], col.data[loop.index].color[0])
else:
    mask = [col.data[i].color[0] for i in range(len(mesh.data.vertices))]
bpy.context.view_layer.update()
vs = [mesh.matrix_world @ v.co for v in mesh.data.vertices]
mn = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
mx = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
c = (mn + mx) / 2
# 목(마스크 무게 가운데)을 본다
wsum = sum(mask) or 1.0
neck = sum((vs[i] * mask[i] for i in range(len(vs))), Vector()) / wsum

cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
scene.collection.objects.link(cam)
cam.data.type = "ORTHO"
scene.camera = cam
sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
sun.data.energy = 3.5
sun.rotation_euler = Euler((math.radians(55), 0, math.radians(140)))
scene.collection.objects.link(sun)
scene.world = bpy.data.worlds.new("w")
scene.world.color = (0.42, 0.42, 0.45)
engines = {e.identifier for e in bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items}
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x = 420
scene.render.resolution_y = 420
VIEWS = {"front": (Vector((0, -1, 0)), Euler((math.radians(90), 0, 0))), "side": (Vector((1, 0, 0)), Euler((math.radians(90), 0, math.radians(90))))}

shots = []
for p in PUFFS:
    for i, v in enumerate(mesh.data.vertices):
        v.co = base[i] + nrm[i] * (mask[i] * p / 100.0)
    mesh.data.update()
    for name, (d, rot) in VIEWS.items():
        cam.data.ortho_scale = (mx.z - mn.z) * 0.75
        cam.location = neck + d * 5
        cam.rotation_euler = rot
        path = DST.replace(".png", f"_{name}_{p:g}.png")
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        shots.append((p, name, path))

cols = len(PUFFS)
w = h = 420
out = bpy.data.images.new("board", w * cols, h * 2)
px = [0.0] * (w * cols * h * 2 * 4)
for k, (p, name, path) in enumerate(shots):
    im = bpy.data.images.load(path)
    src = list(im.pixels)
    col_i = PUFFS.index(p)
    row = 1 if name == "front" else 0  # 이미지 좌표는 아래부터 — 앞이 위 줄
    for y in range(h):
        start = ((row * h + y) * w * cols + col_i * w) * 4
        px[start:start + w * 4] = src[y * w * 4:(y + 1) * w * 4]
out.pixels = px
out.filepath_raw = DST
out.file_format = "PNG"
out.save()
print(f"[puff] 저장 {DST} — 부풀림 {PUFFS} cm, 마스크 정점 {sum(1 for m in mask if m > 0.05)}/{len(mask)}")
