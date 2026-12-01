"""생물 몸의 끝(꼬리 등)에서 흘러나오는 리본 카드 메시 — 마법 층의 「따로 만드는 부위」(2026-12-02, 대롱여우 바람 꼬리).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_ribbon_cards.py -- <몸.glb> <리본.glb> [--count 3] [--length 0.45] [--width 0.07] [--tip-frac 0.06] [--dir 0,1,0.45]

- 몸 GLB 와 **같은 원점 · 같은 축**으로 만든다(언리얼에서 같은 변환으로 붙인다 — build_creature_check_map.py 의 PARTS).
- 꼬리 끝: 몸길이 방향(+Y — 블렌더에서 머리는 -Y)으로 가장 먼 tip-frac 몫 정점의 가운데, 방향은 그 앞 띠에서 끝으로.
- 리본마다 마디 12 · 폭 width(끝으로 좁아짐) · 길이 length(m), 꼬리 방향에서 위아래 · 좌우로 조금씩 벌어지고 물결친다(굳은 정적 모양 — 흔들림은 재질 WPO · 패닝).
- UV: u = 폭(0 ~ 1), v = 뿌리 0 → 끝 1 — 재질 M_GrimWindRibbon 이 v 로 끝을 투명하게, 위로 흐르는 바람 결을 판닝한다.
"""
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return float(argv[argv.index(name) + 1]) if name in argv else default


COUNT = int(opt("--count", 3))
LENGTH = opt("--length", 0.45)
WIDTH = opt("--width", 0.07)
TIP = opt("--tip-frac", 0.06)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
body = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
vs = [body.matrix_world @ v.co for v in body.data.vertices]
y0, y1 = min(v.y for v in vs), max(v.y for v in vs)
span = y1 - y0
tip_pts = [v for v in vs if v.y > y1 - span * TIP]
band = [v for v in vs if y1 - span * (TIP * 3) < v.y <= y1 - span * TIP]
tip = sum(tip_pts, Vector()) / len(tip_pts)
prev = sum(band, Vector()) / len(band) if band else tip - Vector((0, 0.05, 0))
fwd = (tip - prev).normalized()
if "--dir" in argv:                                            # 흐르는 방향을 손으로(대롱여우 — 꼬리 끝이 아래로 말려 리본이 땅으로 처졌다 → 뒤 · 조금 위로)
    fwd = Vector(tuple(float(v) for v in argv[argv.index("--dir") + 1].split(","))).normalized()
side = fwd.cross(Vector((0, 0, 1))).normalized()
up = side.cross(fwd).normalized()
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o)

verts, faces, uvs = [], [], []
SEG = 12
for r in range(COUNT):
    a = (r - (COUNT - 1) / 2) / max(COUNT - 1, 1)          # -0.5 ~ 0.5
    spread = side * (a * 0.9) + up * (0.25 - abs(a) * 0.5)
    base = len(verts)
    for i in range(SEG + 1):
        t = i / SEG
        wave = math.sin(t * math.pi * 1.6 + r * 1.7) * 0.18 * t
        d = (fwd + spread * t * 1.2 + up * wave).normalized()
        c = tip - fwd * 0.03 + d * LENGTH * t                 # 뿌리는 꼬리 속에 묻힌다
        w = WIDTH * (1.0 - 0.75 * t) * (0.6 + 0.4 * math.sin(math.pi * min(1.0, t * 3)))
        n = side.cross(d).normalized() if abs(a) < 0.2 else (up * 0.6 + side * a).normalized()
        twist = math.radians(35 * t * (1 if r % 2 else -1))
        across = (n * math.cos(twist) + d.cross(n) * math.sin(twist)).normalized()
        across = d.cross(across).normalized()
        verts.append(c - across * w)
        verts.append(c + across * w)
        uvs.append((0.0, t))
        uvs.append((1.0, t))
    for i in range(SEG):
        a0 = base + i * 2
        faces.append((a0, a0 + 1, a0 + 3, a0 + 2))
me = bpy.data.meshes.new("Ribbon")
me.from_pydata([tuple(v) for v in verts], [], faces)
uvl = me.uv_layers.new(name="UVMap")
for poly in me.polygons:
    for li in poly.loop_indices:
        uvl.data[li].uv = uvs[me.loops[li].vertex_index]
mat = bpy.data.materials.new("WindRibbon")
me.materials.append(mat)
ob = bpy.data.objects.new(os.path.splitext(os.path.basename(DST))[0], me)
bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
print(f"[ribbon] {COUNT} 가닥 · 길이 {LENGTH} m · 끝 {tuple(round(c, 3) for c in tip)} → {DST}")
