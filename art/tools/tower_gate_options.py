"""정문 칸 견줌(사용자 12-03) — 안 하나의 기단 · 대홀을 다시 만들어 같은 카메라 · 같은 빛으로 찍고, 문 아치 가림 픽셀과 걷는 길을 잰다.

    set GRIM_GATE=1a    (tower3_plan.GATES — 없으면 지금 판)
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/tower_gate_options.py -- <결과 폴더> [--measure-only] [--cams=center,south]

나머지 메시(몸 · 꼭대기)는 art/env/tower3-kit/TowerKit_tower3.blend 에서 가져온다. 키트 폴더 · 맵은 건드리지 않는다.
"""
import json
import math
import os
import sys
from collections import deque

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, "tower_kit"))
sys.dont_write_bytecode = True
argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
CAMS = next((a[7:].split(",") for a in argv if a.startswith("--cams=")), None)
os.makedirs(OUT, exist_ok=True)
NAME = os.environ.get("GRIM_GATE", "now")

bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT, "art", "env", "tower3-kit", "TowerKit_tower3.blend"))
for o in [o for o in bpy.data.objects if o.type == "MESH" and any(k in o.name for k in ("_Base", "_Hall"))]:
    bpy.data.objects.remove(o, do_unlink=True)
import kit_tower3 as K  # noqa: E402
P = K.P
K.set_stone_detail(0)
K.build_base()
K.build_hall()
sc = bpy.context.scene


def pol(r, b, z=0.0):
    return K.pol(r, b, z)


def meshes(col):
    return [o for o in sc.objects if o.type == "MESH" and ("Collision" in o.name) == col
            and not any(k in o.name for k in ("LightPillar", "_Disc", "Ground", "LandingGate"))]


def bvh(objs, skip_thin=True):
    vs, fs, src = [], [], []
    for o in objs:
        if skip_thin and "Thin" in o.name:
            continue
        b = len(vs)
        vs += [o.matrix_world @ v.co for v in o.data.vertices]
        for f in o.data.polygons:
            fs.append([b + i for i in f.vertices])
            src.append(o.name)
    return BVHTree.FromPolygons(vs, fs), src


EYES = {"center": (pol(3.0, -90, 1.7), pol(15.0, 0, 7.0), 90),            # 사용자가 본 각도(int_center_N)
        "south": (pol(21.5, 180, 1.7), pol(23.5, 0, 6.0), 62),
        "landing": (pol(17.0, 30.2, P.MEZZ_Z + 1.7), pol(23.5, 0, 6.5), 88),
        "inside": (Vector((26.2, 0, P.DOOR["sill"] - 0.75 + 1.7)), Vector((0, 0, 6.0)), 88),
        "approach": (Vector((30.6, 0, 0.2 + 0.2)), Vector((0, 0, 11.5)), 80),       # 정문 계단 가운데 — 문 아치 · 발코니 밑 · 홀 천장이 겹쳐 열린다
        "front": (Vector((66.0, 8.0, P.GROUND_Z + 1.7)), Vector((0, 0, 11.5)), 58)}
RES = (1200, 800)


def door_shape(x, z):
    """벽 안쪽 면 위 점(x = 바깥면 호 길이, z)이 문 아치(테 포함) 안인가"""
    d = P.DOOR
    f = P.GATE.get("frame", 0.0)
    hw = d["width"] / 2 + f
    sp = d["top"] - d["width"] / 2
    if abs(x) > hw or z < d["sill"]:
        return False
    return z <= sp + math.sqrt(max(0.0, hw * hw - x * x))


def occlusion(tree, eye, tgt, fov):
    """문 아치(테 포함)에 드는 픽셀 가운데 정문 칸 발코니 · 난간이 먼저 걸리는 수"""
    w, h = 1536, 1024
    fwd = (tgt - eye).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd)
    t = math.tan(math.radians(fov) / 2)
    total = hid = other = 0
    for j in range(h):
        for i in range(w):
            d = (fwd + right * ((i + 0.5) / w * 2 - 1) * t + up * (1 - (j + 0.5) / h * 2) * t * h / w).normalized()
            if d.x <= 0.05:
                continue
            # 안쪽 벽면(r HALL_R) 과 만나는 점
            a = d.x * d.x + d.y * d.y
            b = eye.x * d.x + eye.y * d.y
            c = eye.x ** 2 + eye.y ** 2 - P.HALL_R ** 2
            s = (-b + math.sqrt(b * b - a * c)) / a
            q = eye + d * s
            if abs(q.y) > 5 or not door_shape(math.atan2(-q.y, q.x) * P.BASE_R, q.z):
                continue
            total += 1
            hit, _n, _i, dist = tree.ray_cast(eye, d, s - 0.3)
            if hit is not None:
                r = math.hypot(hit.x, hit.y)
                if hit.z > P.MEZZ_Z - P.SLAB_T - 0.05 and r > 19.0:
                    hid += 1
                else:
                    other += 1
    return dict(door_px=total, balcony_px=hid, other_px=other)


def routes(tree):
    """충돌 메시 위를 걷는 길: 대홀 바닥에서 시작해 0.3 m 격자로 번진다(턱 0.45 · 머리 1.9 m · 무릎/가슴 높이 막힘). 층마다 닿은 칸 수"""
    step = 0.3
    down, upv = Vector((0, 0, -1)), Vector((0, 0, 1))

    def floor_at(x, y, z):
        hit, n, _i, _d = tree.ray_cast(Vector((x, y, z + 0.5)), down, 1.05)
        if hit is None or n.z < 0.6 and n.z > -0.6:
            return None
        if tree.ray_cast(Vector((x, y, hit.z + 0.05)), upv, 1.85)[0] is not None:
            return None
        return hit.z

    sx, sy = 5.0, 0.0
    z0 = floor_at(sx, sy, 0.0)
    seen = {(0, 0, round(z0 / 1.5)): z0}
    q = deque([(0, 0, z0)])
    while q:
        i, j, z = q.popleft()
        x, y = sx + i * step, sy + j * step
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x2, y2 = x + di * step, y + dj * step
            if math.hypot(x2, y2) > 24.8:
                continue
            z2 = floor_at(x2, y2, z)
            if z2 is None or abs(z2 - z) > 0.45:
                continue
            key = (i + di, j + dj, round(z2 / 1.5))
            if key in seen:
                continue
            dv = Vector((di, dj, 0))
            sd = Vector((-dj, di, 0)) * 0.3                # 캡슐 폭 ± 0.3
            if any(tree.ray_cast(Vector((x, y, max(z, z2) + hh)) + o, dv, step + 0.1)[0] is not None for hh in (0.55, 1.5) for o in (-sd, Vector(), sd)):
                continue
            seen[key] = z2
            q.append((i + di, j + dj, z2))
    res = {}
    pts = [(sx + k[0] * step, sy + k[1] * step, z) for k, z in seen.items()]

    def count(z_lo, z_hi, b0, b1, r0=20.0, r1=23.5):
        n = 0
        for x, y, z in pts:
            b = math.degrees(math.atan2(-y, x)) % 360
            if z_lo <= z <= z_hi and r0 <= math.hypot(x, y) <= r1 and (b0 <= b <= b1 or b0 <= b + 360 <= b1 or b0 <= b - 360 <= b1):
                n += 1
        return n
    mz = P.MEZZ_Z
    res["east_gallery"] = count(mz - 0.1, mz + 0.1, 25, 150)
    res["gate_bridge"] = count(mz - 0.1, mz + 0.1, 345, 375)
    res["west_gallery"] = count(mz - 0.1, mz + 0.1, 277, 336)
    res["roof_terrace"] = count(P.BASE_TOP - 0.1, P.BASE_TOP + 0.1, 0, 360, 12.5, 24.5)
    res["cells"] = len(pts)
    return res


vis, _ = bvh(meshes(False))
col, _ = bvh(meshes(True))
d = P.DOOR
m = dict(gate=NAME, door_w=d["width"], door_h=d["top"] - d["sill"], arch_top=d["top"], frame_top=d["top"] + P.GATE.get("frame", 0.0),
         balcony_under=None if P.GATE.get("cut") else P.MEZZ_Z - P.SLAB_T,
         occ={k: occlusion(vis, *EYES[k]) for k in ("center", "south", "landing")}, routes=routes(col))
json.dump(m, open(os.path.join(OUT, f"gate_{NAME}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("GATE", json.dumps(m, ensure_ascii=False))
if "--measure-only" in argv:
    raise SystemExit

# ─────────────── 그림(같은 카메라 · 같은 빛) ───────────────
for o in sc.objects:
    if o.type == "MESH":
        o.hide_render = any(k in o.name for k in ("Collision", "LightPillar", "Thin", "_Disc", "LandingGate"))
bpy.ops.mesh.primitive_plane_add(size=900, location=(0, 0, P.GROUND_Z - 0.02))
g = bpy.context.active_object
g.name = "Ground"
gm = bpy.data.materials.new("GroundMat")
gm.diffuse_color = (0.30, 0.38, 0.20, 1)
g.data.materials.append(gm)
for mat in bpy.data.materials:
    mat.use_nodes = True
    n = mat.node_tree.nodes.get("Principled BSDF")
    if n:
        c = mat.diffuse_color
        n.inputs["Base Color"].default_value = c
        n.inputs["Roughness"].default_value = 0.8
w = bpy.data.worlds.new("Sky")
w.use_nodes = True
w.node_tree.nodes["Background"].inputs[0].default_value = (0.50, 0.68, 0.95, 1)
w.node_tree.nodes["Background"].inputs[1].default_value = 1.3
sc.world = w
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 4.0
sun.data.angle = 0.02
sun.data.color = (1.0, 0.92, 0.78)
sun.rotation_euler = Vector((-0.45, 0.35, -0.75)).to_track_quat("-Z", "Y").to_euler()      # 북동쪽 위에서 — 정문 바깥 정면도 밝다
sc.collection.objects.link(sun)
lamp = bpy.data.objects.new("Fill", bpy.data.lights.new("Fill", "AREA"))                    # 홀 속 채움빛(둥근 구멍 아래)
lamp.data.shape = "DISK"
lamp.data.size = 14.0
lamp.data.energy = 2600
lamp.data.color = (1.0, 0.9, 0.75)
lamp.location = (0, 0, 16.8)
lamp.visible_camera = False
sc.collection.objects.link(lamp)
up = lamp.copy()
up.data = lamp.data.copy()
up.data.energy = 500
up.location = (0, 0, 0.6)
up.rotation_euler = (math.pi, 0, 0)
sc.collection.objects.link(up)
sc.render.engine = "CYCLES"
try:
    pr = bpy.context.preferences.addons["cycles"].preferences
    for t in ("OPTIX", "CUDA", "HIP"):
        try:
            pr.compute_device_type = t
            pr.get_devices()
            if any(x.type == t for x in pr.devices):
                for x in pr.devices:
                    x.use = x.type == t
                sc.cycles.device = "GPU"
                break
        except TypeError:
            continue
except Exception as e:  # noqa: BLE001
    print("GPU 없음", e)
sc.cycles.samples = 96
sc.cycles.use_denoising = True
sc.cycles.max_bounces = 8
sc.cycles.diffuse_bounces = 6
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.view_settings.exposure = 0.6
sc.render.resolution_x, sc.render.resolution_y = RES
cam_d = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_d)
sc.collection.objects.link(cam)
sc.camera = cam
cam_d.clip_start, cam_d.clip_end = 0.05, 2000
for k, (e, t, fov) in EYES.items():
    if CAMS and k not in CAMS:
        continue
    cam.location = e
    cam.rotation_euler = (t - e).to_track_quat("-Z", "Y").to_euler()
    cam_d.angle = math.radians(fov)
    sc.view_settings.exposure = {"front": -0.9, "approach": 0.2}.get(k, 0.9)
    sc.render.filepath = os.path.join(OUT, f"{k}_{NAME}.png")
    bpy.ops.render.render(write_still=True)
print("GATE DONE", NAME)
