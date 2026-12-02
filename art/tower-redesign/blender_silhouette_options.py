"""마법탑 실루엣 비례 안(Q368) — 회색 덩어리 그림(블렌더, 화면 없이).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tower-redesign/blender_silhouette_options.py -- <결과 폴더>

안마다 같은 카메라(남서 215° 에서 내려다봄 — 원화 외관 A 와 같은 쪽, 3:2)로 한 장 + 모든 안을 나란히 놓은 정투영 옆모습 한 장.
사람(1.8 m 기둥)을 정문 앞 땅 · 기단 테라스에 세워 크기를 읽게 한다. 치수는 아래 OPTIONS(m, 탑 기준 0 = 대홀 바닥 = 평지 + 3 m).
"""
import math
import os
import sys

import bpy
from mathutils import Matrix, Vector

OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]) if "--" in sys.argv else os.path.abspath("silhouette")
os.makedirs(OUT, exist_ok=True)

# 안: 기단(반지름 · 꼭대기) · 몸(밑 · 위 반지름, 꼭대기) · 회랑 · 등실 · 지붕 · 혼천의(반지름) · 고리(높이, 반지름, 기울기, 띠 폭, 띠 두께) · 망루(높이 0 · 1 · 원뿔 끝) · 큰 창(폭, 위)
BASE = dict(talus=(21.0, 19.0), base_r=19.0, base_top=14.0, body_r0=12.5, body_r1=11.0, flare_top=24.0, body_top=66.0, gallery_r=13.0, gallery_top=70.0,
            lantern_r=8.0, lantern_top=77.0, roof_top=84.0, armil_r=4.0, armil_z=88.0, rings=[(30, 17.0, 8, 0.64, 0.64), (44, 15.5, -6, 0.64, 0.64), (56, 14.5, 5, 0.64, 0.64)],
            bartizan=(58.0, 72.0, 78.0, 2.6), win=(4.2, 12.1), body_win=1.1)
OPTIONS = {
    "now": dict(BASE, label="지금 뼈대"),
    "A": dict(BASE, label="가 · 치수 그대로 + 꾸밈 비례",
              rings=[(30, 17.0, 8, 0.6, 2.6), (44, 15.5, -6, 0.6, 2.6), (56, 14.5, 5, 0.6, 2.6)], armil_r=11.0, armil_z=86.0,
              bartizan=(14.0, 34.0, 41.0, 3.2), win=(7.5, 12.6), body_win=2.4),
    "B": dict(BASE, label="나 · 몸을 굵고 낮게",
              body_r0=14.5, body_r1=13.5, flare_top=22.0, body_top=44.0, gallery_r=15.5, gallery_top=48.0, lantern_r=9.0, lantern_top=55.0, roof_top=62.0,
              armil_r=12.0, armil_z=63.0, rings=[(24, 19.5, 8, 0.6, 2.8), (34, 18.5, -6, 0.6, 2.8)], bartizan=(14.0, 32.0, 39.0, 3.2), win=(7.5, 12.6), body_win=2.4),
    "C": dict(BASE, label="다 · 기단을 넓게(Ø50)",
              talus=(27.0, 25.0), base_r=25.0, rings=[(30, 17.0, 8, 0.6, 2.6), (44, 15.5, -6, 0.6, 2.6), (56, 14.5, 5, 0.6, 2.6)], armil_r=11.0, armil_z=86.0,
              bartizan=(14.0, 34.0, 41.0, 3.2), win=(8.0, 12.6), body_win=2.4),
    "D": dict(BASE, label="라 · 넓은 기단 + 낮은 몸(원화 비례)",
              talus=(27.0, 25.0), base_r=25.0, body_r0=12.5, body_r1=11.5, flare_top=22.0, body_top=49.0, gallery_r=13.5, gallery_top=53.0, lantern_r=8.5,
              lantern_top=60.0, roof_top=66.0, armil_r=12.0, armil_z=67.0, rings=[(26, 17.5, 8, 0.6, 2.6), (38, 16.5, -6, 0.6, 2.6)], bartizan=(14.0, 32.0, 39.0, 3.2),
              win=(8.0, 12.6), body_win=2.4),
}


def lifted(o, dz, label, win_top):
    """기단(대홀 천장)을 dz 만큼 높인 안 — 기단 위 모든 높이가 같이 오른다(몸 층 · 등실 · 지붕 · 혼천의 · 고리 · 망루)"""
    out = dict(o, label=label, win=(7.5, win_top))
    for k in ("base_top", "flare_top", "body_top", "gallery_top", "lantern_top", "roof_top", "armil_z"):
        out[k] = o[k] + dz
    out["rings"] = [(z + dz, *rest) for z, *rest in o["rings"]]
    z0, z1, zc, r = o["bartizan"]
    out["bartizan"] = (z0 + dz, z1 + dz, zc + dz, r)
    return out


# 다 안 대홀 천장 높이 세 안(main 12-02 — 「천장 14 m 가 Ø47 홀에서 낮아 보이면 올리는 안」): GRIM_SIL_SET=hall
if os.environ.get("GRIM_SIL_SET") == "hall":
    C = dict(OPTIONS["C"], win=(7.5, 12.6))
    OPTIONS = {"C14": lifted(C, 0.0, "다 · 대홀 14 m(97 m)", 12.6), "C18": lifted(C, 4.0, "다 · 대홀 18 m(101 m)", 16.2),
               "C22": lifted(C, 8.0, "다 · 대홀 22 m(105 m)", 19.8)}
GROUND = -3.0
COL =dict(stone=(0.78, 0.71, 0.58), dark=(0.12, 0.13, 0.17), slate=(0.18, 0.22, 0.42), brass=(0.86, 0.66, 0.28), glass=(0.45, 0.70, 0.80), person=(0.75, 0.15, 0.15), ground=(0.42, 0.52, 0.30))


def mat(name):
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*COL[name], 1)
    b.inputs["Roughness"].default_value = 0.6 if name != "brass" else 0.3
    b.inputs["Metallic"].default_value = 0.8 if name == "brass" else 0.0
    return m


def add(obj, m, coll):
    obj.data.materials.append(mat(m))
    for c in obj.users_collection:
        c.objects.unlink(obj)
    coll.objects.link(obj)
    return obj


def frustum(r0, r1, z0, z1, m, coll, seg=96):
    bpy.ops.mesh.primitive_cone_add(vertices=seg, radius1=r0, radius2=r1, depth=z1 - z0, location=(0, 0, (z0 + z1) / 2))
    return add(bpy.context.active_object, m, coll)


def torus(R, w, t, z, tilt, m, coll):
    """띠 고리(허리띠처럼 선 띠): 반지름 방향 두께 w · 높이 t"""
    bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=0.5, major_segments=128, minor_segments=12, location=(0, 0, z), rotation=(math.radians(tilt), 0, 0))
    o = bpy.context.active_object
    o.scale = (1, 1, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=False)
    me = o.data
    for v in me.vertices:   # 지역 좌표(가운데 0) — 단면 원(반지름 0.5)을 반지름 방향 w × 높이 t 로
        q = Vector(v.co)
        rr = math.hypot(q.x, q.y)
        d = rr - R
        v.co = Vector((q.x, q.y, 0)).normalized() * (R + d * w) + Vector((0, 0, q.z * t))
    return add(o, m, coll)


def build(o, coll, dx=0.0):
    objs = []
    t0, t1 = o["talus"]
    objs.append(frustum(t0, t1, GROUND, 0.0, "stone", coll))
    objs.append(frustum(o["base_r"], o["base_r"], 0.0, o["base_top"], "stone", coll))
    objs.append(frustum(o["base_r"], o["base_r"], o["base_top"], o["base_top"] + 1.2, "stone", coll))
    objs.append(frustum(o["base_r"] - 0.5, o["base_r"] - 0.5, o["base_top"], o["base_top"] + 1.25, "stone", coll))
    objs.append(frustum(o["body_r0"], o["body_r1"], o["base_top"], o["flare_top"], "stone", coll))
    objs.append(frustum(o["body_r1"], o["body_r1"], o["flare_top"], o["body_top"] - 2, "stone", coll))
    objs.append(frustum(o["body_r1"], o["gallery_r"], o["body_top"] - 2, o["body_top"], "stone", coll))
    objs.append(frustum(o["gallery_r"], o["gallery_r"], o["body_top"], o["gallery_top"], "stone", coll))
    objs.append(frustum(o["lantern_r"], o["lantern_r"], o["gallery_top"], o["lantern_top"], "glass", coll))
    objs.append(frustum(o["lantern_r"] + 1.0, 0.2, o["lantern_top"], o["roof_top"], "slate", coll))
    # 혼천의(고리 셋)
    for k, (rx, rz) in enumerate(((0, 0), (90, 0), (60, 45))):
        bpy.ops.mesh.primitive_torus_add(major_radius=o["armil_r"] * (1 - 0.08 * k), minor_radius=max(0.12, o["armil_r"] * 0.025), major_segments=128, minor_segments=8,
                                         location=(0, 0, o["armil_z"]), rotation=(math.radians(rx), 0, math.radians(rz)))
        objs.append(add(bpy.context.active_object, "brass", coll))
    for z, R, tilt, w, t in o["rings"]:
        objs.append(torus(R, w, t, z, tilt, "brass", coll))
    # 망루(150°)
    z0, z1, zc, r = o["bartizan"]
    b = math.radians(150)
    rad = (o["body_r1"] if z0 > o["flare_top"] else o["body_r0"]) + r - 0.6
    cx, cy = rad * math.cos(b), -rad * math.sin(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r, depth=z1 - z0, location=(cx, cy, (z0 + z1) / 2))
    objs.append(add(bpy.context.active_object, "stone", coll))
    bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r + 0.4, radius2=0.1, depth=zc - z1, location=(cx, cy, (z1 + zc) / 2))
    objs.append(add(bpy.context.active_object, "slate", coll))
    # 큰 아치 창(175 · 215 · 255°) · 정문(0°) — 어두운 판을 기단 겉에 붙인다
    w, top = o["win"]
    for bb, ww, z0w, zt in [(175, w, 1.0, top), (215, w, 1.0, top), (255, w, 1.0, top), (0, 4.6, 0.0, 6.2)]:
        a = math.radians(bb)
        r_ = o["base_r"] + 0.05
        bpy.ops.mesh.primitive_cube_add(size=1, location=(r_ * math.cos(a), -r_ * math.sin(a), (z0w + zt) / 2), rotation=(0, 0, -a))
        cu = bpy.context.active_object
        cu.scale = (0.2, ww, zt - z0w)
        objs.append(add(cu, "dark", coll))
    # 몸 세로 창 줄(몸 앞 215° 쪽과 둘레 넷)
    for bb in (35, 125, 215, 305):
        a = math.radians(bb)
        r_ = o["body_r1"] + 0.05
        bpy.ops.mesh.primitive_cube_add(size=1, location=(r_ * math.cos(a), -r_ * math.sin(a), (o["flare_top"] + o["body_top"] - 4) / 2), rotation=(0, 0, -a))
        cu = bpy.context.active_object
        cu.scale = (0.2, o["body_win"], o["body_top"] - 4 - o["flare_top"])
        objs.append(add(cu, "dark", coll))
    # 사람(1.8 m) — 정문 앞 땅 · 테라스
    for (rr, bb, zz) in ((o["talus"][0] + 3.0, 10, GROUND), (o["base_r"] - 2.0, 200, o["base_top"]), (o["base_r"] - 2.0, 230, o["base_top"])):
        a = math.radians(bb)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.28, depth=1.8, location=(rr * math.cos(a), -rr * math.sin(a), zz + 0.9))
        objs.append(add(bpy.context.active_object, "person", coll))
    for ob in objs:
        ob.location.x += dx
    return objs


def scene_setup():
    sc = bpy.context.scene
    engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
    sc.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (0.62, 0.74, 0.90, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.9
    sc.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.5
    sun.rotation_euler = (math.radians(50), math.radians(10), math.radians(140))
    sc.collection.objects.link(sun)
    bpy.ops.mesh.primitive_plane_add(size=600, location=(0, 0, GROUND - 0.01))
    g = bpy.context.active_object
    g.data.materials.append(mat("ground"))
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    sc.collection.objects.link(cam)
    sc.camera = cam
    return sc, cam


bpy.ops.wm.read_factory_settings(use_empty=True)
sc, cam = scene_setup()
colls = {}
for key, o in OPTIONS.items():
    c = bpy.data.collections.new(key)
    sc.collection.children.link(c)
    build(o, c)
    colls[key] = c

# 원근(남서 215° 에서 내려다봄, 3:2) — 같은 카메라, 안마다 한 장
b = math.radians(215)
pos = Vector((185 * math.cos(b), -185 * math.sin(b), 72))
tgt = Vector((0, 0, 44))
cam.location = pos
cam.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler()
cam.data.lens = 36
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
for key in OPTIONS:
    for k2, c in colls.items():
        c.hide_render = k2 != key
    sc.render.filepath = os.path.join(OUT, f"persp_{key}.png")
    bpy.ops.render.render(write_still=True)

# 정투영 옆모습(남서에서) — 안을 나란히(간격 60 m)
for c in colls.values():
    bpy.data.collections.remove(c)
keys = list(OPTIONS)
for i, key in enumerate(keys):
    c = bpy.data.collections.new("o" + key)
    sc.collection.children.link(c)
    build(OPTIONS[key], c, dx=(i - (len(keys) - 1) / 2) * 62.0)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 330
cam.location = Vector((0, -400, 42))
cam.rotation_euler = (math.radians(90), 0, 0)
sc.render.resolution_x, sc.render.resolution_y = 2400, 800
sc.render.filepath = os.path.join(OUT, "ortho_row.png")
bpy.ops.render.render(write_still=True)
print("[silhouette] done", OUT)
