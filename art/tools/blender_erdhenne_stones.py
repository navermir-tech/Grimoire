"""흙닭 「떠 도는 돌 셋」 — 몸과 따로인 조각(2026-12-02, 흙닭 fix3 2 판 정적 메시 교체).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_erdhenne_stones.py -- <몸 SM_Erdhenne.glb> <결과 SM_ErdhenneStones.glb> [--seed 7] [--glow 2.0]

- 콘셉트 · 마법 층 표: 머리 위를 도는 납작한 흙빛 돌 셋(울 때 빨라짐 · 금빛 금이 은은히 빛남). Tripo 몸에서는 빼고(시트 규칙 — 떠 있는 부위는 따로)
  블렌더로 만든다. **리깅에 걸리지 않게 몸과 다른 파일**이고, 원점은 몸과 같다(확인 맵 `build_creature_check_map.py` 의 PARTS 로 몸과 같은 자리에 놓임).
- 자리: 몸 메시에서 머리(키 85 % 위 · 앞쪽 정점)의 가운데를 찾아, 그 위 키 12 % 높이 · 반지름 키 22 % 고리에 120° 마다 하나(높이 ± 키 3 % 엇갈림).
  게임에서 돌리려면 이 고리 가운데(출력 `[stones] 고리 가운데`)에 피벗을 두는 회전 컴포넌트를 머리 소켓에 붙인다 — 그 일은 게임 · 리깅 몫.
- 돌: 이코구 2 단계를 납작하게(1 : 0.8 : 0.45) · 정점 흔들기, 너비 키의 11 ~ 14 %. 텍스처는 numpy 로 그린 512 px 흙빛 얼룩 + 금빛 금(기본색 + 금만 빛나는 발광 텍스처 · 세기 --glow — glTF 재질 그대로 가져옴).
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
BODY, OUT = os.path.abspath(argv[0]), os.path.abspath(argv[1])
SEED = int(argv[argv.index("--seed") + 1]) if "--seed" in argv else 7
GLOW = float(argv[argv.index("--glow") + 1]) if "--glow" in argv else 2.0
random.seed(SEED)
rng = np.random.default_rng(SEED)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=BODY)
body = next(o for o in bpy.context.scene.objects if o.type == "MESH")
P = np.array([tuple(body.matrix_world @ v.co) for v in body.data.vertices])
H = P[:, 2].max()
head = P[(P[:, 2] > 0.85 * H) & (P[:, 1] < np.median(P[:, 1]))]
hc = head.mean(0)
ring = Vector((float(hc[0]), float(hc[1]), float(head[:, 2].max() + 0.12 * H)))
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o, do_unlink=True)

# 텍스처: 흙빛 얼룩 + 금빛 금
N = 512
x = np.linspace(0, 1, N)
noise = np.zeros((N, N))
for k, amp in ((4, 0.5), (9, 0.3), (23, 0.2)):
    g = rng.random((k + 1, k + 1))
    xi = x * k
    i0 = np.floor(xi).astype(int).clip(0, k - 1)
    t = xi - i0
    a = g[i0][:, i0] * (1 - t)[None, :] + g[i0][:, i0 + 1] * t[None, :]
    b = g[i0 + 1][:, i0] * (1 - t)[None, :] + g[i0 + 1][:, i0 + 1] * t[None, :]
    noise += amp * (a * (1 - t)[:, None] + b * t[:, None])
base = np.array([0.20, 0.13, 0.08]) + noise[..., None] * np.array([0.16, 0.11, 0.07])
img = np.dstack([base, np.ones((N, N))])
crack = np.zeros((N, N), bool)
for _ in range(14):   # 금빛 금 — 꺾인 선
    px, py = rng.random(2) * N
    ang = rng.random() * math.pi * 2
    for s in range(int(N * 0.35)):
        ang += rng.normal(0, 0.25)
        px = (px + math.cos(ang)) % N
        py = (py + math.sin(ang)) % N
        crack[int(py) - 1:int(py) + 1, int(px) - 1:int(px) + 1] = True
img[crack, :3] = np.array([0.85, 0.62, 0.22])
im = bpy.data.images.new("T_ErdhenneStones_BC", N, N)
im.pixels[:] = img.astype(np.float32).ravel()
im.filepath_raw = os.path.splitext(OUT)[0] + "_BC.png"
im.file_format = "PNG"
im.save()

mat = bpy.data.materials.new("M_ErdhenneStones")
mat.use_nodes = True
bsdf = mat.node_tree.nodes["Principled BSDF"]
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = im
mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
bsdf.inputs["Roughness"].default_value = 0.85
# 밤에 금빛 금이 은은히 빛나게(메인 12-02 「콘셉트는 돌 둘레 금빛 고리 · 금 간 빛」) — 금만 금빛인 발광 텍스처, 세기 GLOW.
# 고리 빛 · 울 때 밝아짐 · 회전은 게임 몫(머리 소켓 + 회전 컴포넌트 · 머티리얼 매개 변수).
emi = np.zeros((N, N, 4))
emi[..., 3] = 1.0
emi[crack, :3] = np.array([1.0, 0.72, 0.28])
ei = bpy.data.images.new("T_ErdhenneStones_E", N, N)
ei.pixels[:] = emi.astype(np.float32).ravel()
ei.filepath_raw = os.path.splitext(OUT)[0] + "_E.png"
ei.file_format = "PNG"
ei.save()
etex = mat.node_tree.nodes.new("ShaderNodeTexImage")
etex.image = ei
mat.node_tree.links.new(etex.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = GLOW

objs = []
for k in range(3):
    me = bpy.data.meshes.new(f"Stone{k}")
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.5)
    w = H * random.uniform(0.11, 0.14)
    for v in bm.verts:
        v.co = Vector((v.co.x * w, v.co.y * w * 0.8, v.co.z * w * 0.45)) * random.uniform(0.9, 1.1)
    bm.to_mesh(me)
    bm.free()
    o = bpy.data.objects.new(f"Stone{k}", me)
    bpy.context.scene.collection.objects.link(o)
    a = k * 2 * math.pi / 3 + random.uniform(-0.2, 0.2)
    o.location = ring + Vector((math.cos(a) * 0.22 * H, math.sin(a) * 0.22 * H, (k - 1) * 0.03 * H))
    o.rotation_euler = (random.uniform(-0.4, 0.4), random.uniform(-0.4, 0.4), a)
    me.materials.append(mat)
    objs.append(o)
bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
bpy.ops.object.join()
st = bpy.context.view_layer.objects.active
st.name = st.data.name = "SM_ErdhenneStones"
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.02)
bpy.ops.object.mode_set(mode="OBJECT")
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend")
print(f"[stones] 고리 가운데 ({ring.x:.3f}, {ring.y:.3f}, {ring.z:.3f}) m(블렌더 축 — 머리 −Y) · 반지름 {0.22 * H:.3f} m · 돌 3 · 면 {len(st.data.polygons)} → {OUT}")
