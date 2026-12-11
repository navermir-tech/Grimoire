# 재칼로프 굴 둔덕(탑 문턱 흥미지점 4, docs/dev/tower-poi.md) — 한 덩이 흙 둔덕 + 앞면에 파인 굴(속이 깊은 진짜 구멍).
#   "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup -P art/tools/blender_burrow_mound.py -- art/env/burrow-mound
# 출력: SM_BurrowMound_A.glb · _B.glb(1 m = 100 언리얼 단위, 원점 = 바닥 가운데, 굴 입은 +X 쪽) + 미리보기 그림.
# 재질 칸 둘: 0 = Soil(흙 — 언리얼 MI_GrimEnv_SoilDark), 1 = Hole(굴 속 — MI_GrimEnv_HoleDark).
# 왜(12-11, 14차까지): 타원체 셋을 겹친 블록아웃은 몸 · 앞 비탈이 두 겹으로 보였고, 원판 구멍은 깊이가 없었다. 메타볼로 한 덩이로 녹이고
# 굴은 불리언으로 둔덕 속까지 판다. 판매자 파일 · 생성 도구는 쓰지 않는다(art-direction — 우리 모양).
import math
import os
import random
import sys

import bpy
from mathutils import Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(os.getcwd(), "art", "env", "burrow-mound"))
os.makedirs(OUT, exist_ok=True)


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.metaballs, bpy.data.textures, bpy.data.objects):
        for item in list(block):
            block.remove(item)


def material(name, color):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.diffuse_color = color
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = color
        bsdf.inputs["Roughness"].default_value = 0.95
    return m


def build(name, seed):
    clear()
    rng = random.Random(seed)
    soil = material("Soil", (0.16, 0.11, 0.07, 1.0))
    hole = material("Hole", (0.01, 0.008, 0.006, 1.0))

    # ── 한 덩이 몸: 메타볼(몸 · 솟은 등 · 앞 비탈 · 파낸 흙더미 · 작은 혹) ──
    mb = bpy.data.metaballs.new(name + "_mb")
    mb.resolution = 0.07
    mb.render_resolution = 0.07
    mb.threshold = 0.6
    side = 1 if seed % 2 == 0 else -1

    def ball(x, y, z, rx, ry, rz, stiff=2.0):
        e = mb.elements.new(type="ELLIPSOID")
        e.co = (x, y, z)
        e.size_x, e.size_y, e.size_z = rx, ry, rz
        e.radius = 1.0
        e.stiffness = stiff

    ball(0.0, 0.0, -0.25, 1.9, 1.5, 0.95)                                       # 몸
    ball(-0.45, 0.35 * side, -0.05, 1.25, 1.05, 0.95)                          # 솟은 등(뒤 · 한쪽)
    ball(0.95, 0.0, -0.35, 1.0, 1.15, 0.7)                                     # 앞 비탈(굴이 서는 면)
    ball(1.55, -0.95 * side, -0.35, 0.65, 0.55, 0.42, 1.6)                    # 파낸 흙더미(굴 곁)
    for _ in range(6):                                                          # 겉의 작은 혹 — 반죽 같은 매끈함을 깬다
        a = rng.uniform(0, math.tau)
        r = rng.uniform(0.4, 1.3)
        ball(math.cos(a) * r * 0.9 - 0.2, math.sin(a) * r * 0.8, rng.uniform(0.05, 0.3), rng.uniform(0.35, 0.6), rng.uniform(0.3, 0.55), rng.uniform(0.25, 0.4), 1.4)
    mobj = bpy.data.objects.new(name + "_mbobj", mb)
    bpy.context.collection.objects.link(mobj)
    bpy.context.view_layer.objects.active = mobj
    mobj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    obj = bpy.context.view_layer.objects.active
    obj.name = name

    # ── 바닥을 자르고 닫는다(땅에 묻히는 아랫단 — 원점 = 바닥) ──
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.mesh.bisect(plane_co=(0, 0, -0.12), plane_no=(0, 0, 1), clear_inner=True, use_fill=True)
    bpy.ops.object.mode_set(mode="OBJECT")
    # 메타볼은 문턱 값만큼 줄어든다 → 목표 크기(약 4.0 × 2.9 × 1.1 m)로 늘린다(블록아웃 둔덕과 같은 자리 · 크기)
    for v in obj.data.vertices:
        v.co.z += 0.12
    dims = obj.dimensions
    sx, sy, sz = 4.0 / dims.x, 2.9 / dims.y, 1.1 / dims.z
    for v in obj.data.vertices:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz

    # ── 겉 결: 큰 물결 + 잔 결(구름 무늬 변위) ──
    for size, strength in ((0.9, 0.12), (0.25, 0.035)):
        tex = bpy.data.textures.new(f"{name}_n{size}", type="CLOUDS")
        tex.noise_scale = size
        tex.noise_depth = 2
        mod = obj.modifiers.new("disp", "DISPLACE")
        mod.texture = tex
        mod.strength = strength
        mod.mid_level = 0.5
        bpy.ops.object.modifier_apply(modifier=mod.name)
    for v in obj.data.vertices:                                                 # 바닥은 평평하게 되돌린다
        if v.co.z < 0.05:
            v.co.z = min(v.co.z, 0.0) if v.co.z < 0.0 else v.co.z * 0.3

    obj.data.materials.append(soil)
    obj.data.materials.append(hole)

    # ── 굴: 앞 비탈 아래쪽에서 둔덕 속으로 비스듬히 내려가는 굴(불리언 빼기 — 잘린 면은 Hole 재질) ──
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
    cutter = bpy.context.view_layer.objects.active
    cutter.name = name + "_tunnel"
    cutter.scale = (1.1, 0.30, 0.24)                                            # 길이 · 너비 · 높이(반) — 재칼로프 몸 크기의 입
    cutter.rotation_euler = (0.0, math.radians(-14), 0.0)                       # 안쪽(−X) 끝이 아래로 — 굴은 땅속으로 내려간다
    # 앞 비탈 겉을 찾는다: +X 쪽에서 광선을 쏴 높이 0.26 m 에서 겉이 있는 곳
    depsgraph = bpy.context.evaluated_depsgraph_get()
    hit, loc, _n, _i = obj.ray_cast(Vector((6.0, 0.0, 0.26)), Vector((-1.0, 0.0, 0.0)), depsgraph=depsgraph)
    face_x = loc.x if hit else 1.6
    cutter.location = (face_x - 0.75, 0.0, 0.10)                               # 입 아랫단이 땅 가까이, 윗단은 비탈 겉에서 끝난다
    cutter.data.materials.append(hole)
    bpy.context.view_layer.objects.active = obj
    mod = obj.modifiers.new("tunnel", "BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.object = cutter
    mod.solver = "EXACT"
    if hasattr(mod, "material_mode"):
        mod.material_mode = "TRANSFER"
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter, do_unlink=True)

    # ── 정리: 줄이기 · 매끈 · UV · 원점 ──
    mod = obj.modifiers.new("dec", "DECIMATE")
    mod.ratio = 1.0
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    if tris > 9000:
        mod.ratio = 9000 / tris
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.ops.object.shade_smooth()
    bpy.ops.object.mode_set(mode="EDIT")
    bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(66), island_margin=0.01)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.scene.cursor.location = (0, 0, 0)
    bpy.ops.object.origin_set(type="ORIGIN_CURSOR")

    dims = obj.dimensions
    holes = sum(1 for p in obj.data.polygons if p.material_index == 1)
    tris = sum(len(p.vertices) - 2 for p in obj.data.polygons)
    print(f"[burrow_mound] {name}: {dims.x:.2f} × {dims.y:.2f} × {dims.z:.2f} m, 삼각형 {tris}, 굴 면 {holes}, 굴 입 x {face_x:.2f}")
    path = os.path.join(OUT, name + ".glb")
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=path, use_selection=True, export_format="GLB", export_apply=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, name + ".blend"))
    preview(obj, os.path.join(OUT, name + "_preview.png"))


def preview(obj, path):
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.shading.light = "STUDIO"
    scene.display.shading.color_type = "MATERIAL"
    scene.render.resolution_x, scene.render.resolution_y = 1280, 720
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    bpy.context.collection.objects.link(cam)
    cam.location = (7.5, -4.2, 2.0)                                            # 앞(굴 입) 비스듬히, 사람 눈높이쯤
    direction = Vector((0.6, 0.0, 0.4)) - cam.location
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


for name, seed in (("SM_BurrowMound_A", 20261212), ("SM_BurrowMound_B", 20261213)):
    build(name, seed)
