"""마법탑 위 몸 타일 마름돌 굽기(Q325 잠정 — docs/art/tower-architecture.md (d) 4) — 평면 마름돌(8 × 8 m, 왼 · 오 · 위 · 아래 이어짐)을 만들어
노멀 · AO · 높이 · 돌 ID 를 2K 로 굽고, 바탕색 · ORM 을 합성한다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_ashlar_tile.py -- [결과 폴더=art/env/materials] [크기=2048]

결과(언리얼 가져오기 — Scripts/Environment/make_ashlar_tile_material.py):
- T_GrimEnv_AshlarTile_N.png(접선 노멀, OpenGL +Y — 가져올 때 초록 뒤집음) · _ORM.png(R = AO · G = 거칠기 · B = 0) · _BC.png(돌 바탕 × 돌마다 밝기 · 색 변이 × 줄눈)
- 중간 결과 _H.png(높이) · _ID.png(돌 ID) 는 같은 폴더의 raw/ 에
돌 크기 · 켜는 탑 겉켜(kit_stone · 곡면 시험 조각)와 같은 규칙 — 겉켜 메시 띠와 이음이 티 나지 않게.
"""
import math
import os
import random
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tower_kit"))
import kit_common  # noqa: E402
from kit_common import Kit  # noqa: E402
from kit_stone import Surface, ashlar  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.abspath(os.path.join(HERE, "..", "env", "materials"))
SIZE = int(argv[1]) if len(argv) > 1 else 2048
RAW = os.path.join(OUT, "raw")
os.makedirs(RAW, exist_ok=True)
TILE = 8.0
import json  # noqa: E402
TS = json.load(open(os.path.join(HERE, "tower_kit", "tower_style.json"), encoding="utf-8"))["tile"]   # tower_style.json 「tile」
COURSES = TS["courses"]                    # 8 m ÷ 14 = 켜 0.57 m(몸 0.55 ~ 0.6 — 곡면 시험 조각 위쪽 켜와 같은 급)
SEED = 20261203

bpy.ops.wm.read_factory_settings(use_empty=True)
rng = random.Random(SEED)
hs = [rng.uniform(*TS["course_var"]) for _ in range(COURSES)]       # 2a 둘째 판: 켜 높이 폭을 넓혀(0.4 ~ 0.75 m) 벽돌처럼 고르게 읽히지 않게
zs = [0.0]
for h in hs:
    zs.append(zs[-1] + h * TILE / sum(hs))
zs[-1] = TILE
flat = Surface(flat=True)
kit = Kit("AshlarHigh", seed=SEED)
ashlar(kit, flat, 0.0, TILE, zs, rng, length=tuple(TS["length"]), chip_of=lambda a, b, za, zb: TS["chip"], periodic=TILE, long_p=TS["long_p"], long_len=tuple(TS["long_len"]))   # 2a 둘째 판: 길이 폭 · 긴 돌(벽돌처럼 읽히지 않게)
high = kit.build(smooth_angle=30.0)
# 위 · 아래 이음: 맨 아래 켜를 위로 한 벌 더(구울 때 가장자리 돌이 잘리지 않게) — 높이 방향은 켜가 꼭 0 · 8 m 에서 끊겨 줄눈이 이어진다
# 줄눈 바탕(모르타르) 판 — 돌 겉면 뒤 3.5 cm
bpy.ops.mesh.primitive_plane_add(size=1, location=(TILE / 2, 0.035, TILE / 2), rotation=(math.radians(90), 0, 0))
mortar = bpy.context.active_object
mortar.scale = (TILE * 1.5, TILE * 1.5, 1)
bpy.ops.object.transform_apply(scale=True)
# 굽는 낮은 판(UV 0 ~ 1 = 8 × 8 m), 돌 겉면 자리(y = 0)
bpy.ops.mesh.primitive_plane_add(size=TILE, location=(TILE / 2, -0.001, TILE / 2), rotation=(math.radians(90), 0, 0))
low = bpy.context.active_object
low.name = "AshlarLow"
uvl = low.data.uv_layers.active
for loop in low.data.loops:
    co = low.data.vertices[loop.vertex_index].co
    w = low.matrix_world @ co
    uvl.data[loop.index].uv = (w.x / TILE, w.z / TILE)

sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.samples = 16
sc.cycles.device = "CPU"
try:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.get_devices()
    for dt in ("OPTIX", "CUDA", "HIP", "ONEAPI"):
        try:
            prefs.compute_device_type = dt
            if any(d.type == dt for d in prefs.devices):
                for d in prefs.devices:
                    d.use = True
                sc.cycles.device = "GPU"
                break
        except TypeError:
            continue
except Exception:  # noqa: BLE001
    pass


def bake_mat(obj, name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    obj.data.materials.clear()
    obj.data.materials.append(m)
    return m


def emission(obj, builder):
    """obj 의 모든 재질을 builder(nt, out_socket_target) 로 만든 방출로"""
    m = bpy.data.materials.new("E_" + obj.name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    builder(nt, em.inputs["Color"])
    obj.data.materials.clear()
    obj.data.materials.append(m)


def bake(kind, path, colorspace="Non-Color"):
    img = bpy.data.images.new(os.path.basename(path), SIZE, SIZE, float_buffer=False, alpha=False)
    img.colorspace_settings.name = colorspace
    m = low.data.materials[0]
    nt = m.node_tree
    for n in [n for n in nt.nodes if n.type == "TEX_IMAGE"]:
        nt.nodes.remove(n)
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = img
    nt.nodes.active = tex
    bpy.ops.object.select_all(action="DESELECT")
    for o in (high, mortar):
        o.select_set(True)
    low.select_set(True)
    bpy.context.view_layer.objects.active = low
    kw = dict(type=kind, use_selected_to_active=True, cage_extrusion=0.12, max_ray_distance=0.3, margin=0)
    if kind == "NORMAL":
        kw.update(normal_space="TANGENT")
    bpy.ops.object.bake(**kw)
    img.filepath_raw = path
    img.file_format = "PNG"
    img.save()
    print(f"[tile] {kind} → {path}")


bake_mat(low, "LowMat")
# 1) 노멀 · AO — 돌 · 판은 기본 재질(회색)
for o in (high, mortar):
    bake_mat(o, "Plain_" + o.name)
bake("NORMAL", os.path.join(OUT, "T_GrimEnv_AshlarTile_N.png"))
bake("AO", os.path.join(RAW, "T_GrimEnv_AshlarTile_AO.png"))


# 2) 높이: 겉으로 나온 거리(−y) 를 −0.05 ~ 0.03 m → 0 ~ 1
def height_nodes(nt, target):
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Position"], sep.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = 0.05
    mr.inputs["From Max"].default_value = -0.03
    nt.links.new(sep.outputs["Y"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], target)


for o in (high, mortar):
    emission(o, height_nodes)
bake("EMIT", os.path.join(RAW, "T_GrimEnv_AshlarTile_H.png"))


# 3) 돌 ID: 정점 색 B(돌마다 다름), 줄눈 판 = 0
def id_nodes(nt, target):
    a = nt.nodes.new("ShaderNodeVertexColor")
    a.layer_name = "Col"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(a.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Blue"], target)


emission(high, id_nodes)
emission(mortar, lambda nt, target: None)
bake("EMIT", os.path.join(RAW, "T_GrimEnv_AshlarTile_ID.png"))
print("[tile] 굽기 끝")
