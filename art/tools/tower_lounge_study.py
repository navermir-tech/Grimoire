# -*- coding: utf-8 -*-
"""18 m 거실층(S14) 구조안 — 같은 카메라로 지금 뼈대와 안을 견준다(맵 · 키트 파일은 안 건드린다).

blender -b --factory-startup -P art/tools/tower_lounge_study.py -- <결과 폴더> <now|a|b|c|d> [카메라,...|measure]
"""
import json
import math
import os
import sys

import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
sys.dont_write_bytecode = True
for d in (("art", "tools", "tower_kit"), ("Scripts", "Tutorial")):
    sys.path.insert(0, os.path.join(ROOT, *d))
OUT, VAR, WANT = (sys.argv[sys.argv.index("--") + 1:] + ["", ""])[:3]
os.environ["GRIM_S14_PLAN"] = {"now": "", "d": "da"}.get(VAR, "ga")       # now = 12-03 앞의 옛 뼈대 · d = 지금 맵(Q375 다)
import tower3_plan as P  # noqa: E402

os.makedirs(OUT, exist_ok=True)
FOOT = dict(a=12.5, b=14.0, c=15.5, d=14.0)            # d = 곧은 빗면(원화 ext-a2)
if VAR == "now":
    P.LOUNGE = None
else:
    P.SHAFT_R_FOOT = FOOT[VAR]
    P.LOUNGE = dict(P.LOUNGE_DRAFT)
    if VAR == "d":
        P.TAPER, P.FLARE_TOP = "linear", P.CORBEL_Z0
    P.TERRACE_DOORS = [P.LOUNGE["sea"]["b"], *P.LOUNGE["doors"]]
    if os.environ.get("GRIM_SEA"):                     # 바다 문 견줌: 폭,시작,높이(아치)[,칸 꼭대기] — 예 4.4,1.9,2.2
        q = [float(x) for x in os.environ["GRIM_SEA"].split(",")]
        P.LOUNGE["sea"] = dict(P.LOUNGE["sea"], w=q[0], spring=q[1], rise=q[2])
if os.environ.get("GRIM_PARAPET"):
    P.PARAPET_VIS = float(os.environ["GRIM_PARAPET"])
TAG = os.environ.get("GRIM_TAG", VAR)
import kit_tower3 as K  # noqa: E402
from kit_common import set_stone_detail  # noqa: E402

bpy.ops.wm.read_factory_settings(use_empty=True)
set_stone_detail(0)
K.build_base()
from kit_tower3_stone import build_base_stone  # noqa: E402
build_base_stone()
K.build_hall()
for lid, z, _ko, rooms in P.LEVELS:
    K.build_level(lid, z, rooms)
K.build_top()
K.build_rings()
K.build_magic_circle()
K.build_light_pillar()
sc, pol, bt = bpy.context.scene, K.pol, P.BASE_TOP
bpy.context.view_layer.update()


def tris(n):
    o = bpy.data.objects.get(n)
    if not o:
        return 0
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


# ─── 수치 ───
ro, ri = P.r_out(bt), P.r_in(bt)
door = P.LOUNGE["sea"] if P.LOUNGE else dict(b=200.0, w=P.DOOR_W, spring=P.DOOR_H - P.DOOR_W / 2, rise=P.DOOR_W / 2)
vis = [o for o in sc.objects if o.type == "MESH" and "Collision" not in o.name and "LightPillar" not in o.name]
vs, fs = [], []
for o in vis:
    n = len(vs)
    vs += [o.matrix_world @ v.co for v in o.data.vertices]
    fs += [[n + i for i in f.vertices] for f in o.data.polygons]
tree = BVHTree.FromPolygons(vs, fs)


def out_frac(eye, b0, b1, n=60):
    """눈높이에서 바깥이 보이는 비율 — 방위 b0 ~ b1, 위아래 −12 ~ +20°"""
    hit = tot = 0
    for i in range(n):
        a = math.radians(b0 + (b1 - b0) * (i + 0.5) / n)
        for e in range(-12, 21, 2):
            er = math.radians(e)
            d = Vector((math.cos(a) * math.cos(er), -math.sin(a) * math.cos(er), math.sin(er)))
            h = tree.ray_cast(eye, d, 200.0)
            tot += 1
            hit += h[0] is None
    return round(100 * hit / tot)


def walk():
    """충돌 메시 위 걷기(0.25 m 격자, 턱 0.45 · 머리 1.9 · 캡슐 반지름 0.35): 우물 계단참에서 번져 어디에 닿나 · 난간을 넘어 떨어지는 칸이 있나"""
    cv, cf = [], []
    for o in sc.objects:
        if o.type == "MESH" and "Collision" in o.name and any(t in o.name for t in ("Hall", "Base", "S14", "S19", "Top")):
            n = len(cv)
            cv.extend(o.matrix_world @ v.co for v in o.data.vertices)
            cf.extend([n + i for i in f.vertices] for f in o.data.polygons)
    tr, st = BVHTree.FromPolygons(cv, cf), 0.25
    dn, up = Vector((0, 0, -1)), Vector((0, 0, 1))
    seen, q, drop = {(0, 0): bt}, [(0, 0, bt)], []
    while q:
        i, j, z = q.pop()
        x, y = 3.9 + i * st, j * st
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            x2, y2, key = x + di * st, y + dj * st, (i + di, j + dj)
            if key in seen or math.hypot(x2, y2) > 27:
                continue
            dv, sd = Vector((di, dj, 0)), Vector((-dj, di, 0)) * 0.3
            if any(tr.ray_cast(Vector((x, y, z + hh)) + o, dv, st + 0.35)[0] is not None for hh in (0.55, 1.5) for o in (-sd, Vector(), sd)):
                continue
            h = tr.ray_cast(Vector((x2, y2, z + 0.5)), dn, 30.0)[0]
            if h is None or h.z < z - 0.5:
                drop.append((round(math.hypot(x2, y2), 1), round(math.degrees(math.atan2(-y2, x2)) % 360), round(z - bt, 1)))
                continue
            if tr.ray_cast(h + up * 0.05, up, 1.85)[0] is not None or abs(h.z - bt) > 1.5:
                continue
            seen[key] = h.z
            q.append((*key, h.z))
    pts = [(math.hypot(3.9 + i * st, j * st), math.degrees(math.atan2(-j * st, 3.9 + i * st)) % 360) for i, j in seen]
    near = lambda r, b, d=0.5: any((pol(a, c) - pol(r, b)).length < d for a, c in pts)
    doors = [float(b) for b in P.TERRACE_DOORS]
    ring = sum(near((P.OCULUS_R + ri) / 2 - 0.2, b) for b in range(0, 360, 5))
    bz = P.BARTIZAN
    return dict(doors={f"{b:.0f}": near(ro + 1.0, b) and near(ri - 1.0, b) for b in doors}, ring=f"{ring}/72", bartizan=near(bz["c"], bz["bearing"], 0.6), terrace=near(20.0, 100), cells=len(pts),
                bridge_w=round(sum(abs(pol(r, b).x - 6.4) < 0.13 and abs(pol(r, b).y) < 2 for r, b in pts) * st, 2), drop=sorted(set(drop))[:6], drops=len(drop))


def horizon():
    """벽난로 앞(r 10.6, 238°) 눈에서 바다 문 너머: 난간 윗선과 수평선(바다 판 끝)의 올려본각(도). 바다 판은 지도 남쪽 끝 + 2 km, 바다 높이 = 탑 기준 −48 m"""
    sea_south = 380.0 + 2000.0
    res = {}
    for nm, h in (("stand", 1.7), ("sit", 1.2)):
        ey, rows = pol(10.6, 238, bt + h), []
        for a in [150 + 2 * i for i in range(60)]:
            d = Vector((math.cos(math.radians(a)), -math.sin(math.radians(a)), 0))
            mid = tree.ray_cast(ey, d + Vector((0, 0, math.tan(math.radians(12)))), 60.0)[0]
            if mid is not None:
                continue                              # 문 밖이 아니다(벽 · 기둥)
            el = -6.0
            top = None
            while el < 6.0:                           # 아래에서 위로: 마지막으로 막힌 각 = 난간 윗선
                if tree.ray_cast(ey, d + Vector((0, 0, math.tan(math.radians(el)))), 60.0)[0] is not None:
                    top = el
                el += 0.05
            dist = sea_south / max(0.05, -d.x)
            rows.append((a, top, -math.degrees(math.atan((48.0 + bt + h) / dist))))
        if rows:
            m = rows[len(rows) // 2]
            res[nm] = dict(az=[rows[0][0], rows[-1][0]], rail_top=round(m[1], 2), horizon=round(m[2], 2), above=round(m[2] - m[1], 2))
    return res


info = dict(var=VAR, horizon=horizon() if P.LOUNGE else None, walk=walk(), foot_d=round(2 * P.SHAFT_R_FOOT, 1), depth=round(ri - P.OCULUS_R, 2), area=round(math.pi * (ri ** 2 - P.OCULUS_R ** 2)), terrace=round(P.BASE_R - P.PARAPET_T - ro, 2),
            sea_door=[door["w"], round(door["spring"] + door["rise"], 2)], ceil=[round((tree.ray_cast(pol(r, 195, bt + 1.5), Vector((0, 0, 1)))[0] or Vector((0, 0, 0))).z - bt, 2) for r in (8.5, ri - 1.0)],
            dorm_r_in=round(P.r_in(P.LEVEL_Z["S19"] + 0.5), 2), tris=dict(S14=tris("SM_Tower3_Level_S14"), S14col=tris("SM_Tower3_Collision_Level_S14"), hall=tris("SM_Tower3_Hall")),
            see_out=dict(landing_south=out_frac(pol(4.0, 8, bt + 1.7), 150, 210), ring_west=out_frac(pol(9.6, 265, bt + 1.7), 120, 260)))
json.dump(info, open(os.path.join(OUT, f"m_{TAG}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("LOUNGE", json.dumps(info, ensure_ascii=False))
if WANT == "measure":
    raise SystemExit
if WANT == "export":                                  # 겹친 면 · 질감 늘어남 검사(tower_zfight_check · tower_uv_check)에 넣을 GLB
    from kit_common import export_glb
    for o in list(sc.objects):
        if o.type == "MESH":
            export_glb(o, os.path.join(OUT, o.name + ".glb"))
    raise SystemExit

# ─── 그림 ───
for o in sc.objects:
    if o.type == "MESH":
        o.hide_render = "Collision" in o.name
COL = dict(Stone=(0.46, 0.41, 0.33), StoneIn=(0.40, 0.36, 0.30), StoneTint=(0.46, 0.41, 0.33), Flagstone=(0.30, 0.27, 0.23), Wood=(0.16, 0.09, 0.05), Slate=(0.05, 0.07, 0.13), Brass=(0.55, 0.36, 0.12))
CUT = WANT in ("sec", "plan")
for m in bpy.data.materials:
    m.use_nodes = True
    nt, n = m.node_tree, m.node_tree.nodes.get("Principled BSDF")
    if not n:
        continue
    n.inputs["Base Color"].default_value = (*COL.get(m.name, m.diffuse_color[:3]), 1)
    n.inputs["Roughness"].default_value = 0.8
    if m.name in ("LightShaft", "Rune"):
        n.inputs["Emission Color"].default_value = (0.25, 0.75, 1.0, 1)
        n.inputs["Emission Strength"].default_value = 2.5
    if m.name == "GlassClear":
        n.inputs["Alpha"].default_value = 0.12
    if CUT and m.name != "LightShaft":                 # 자른 속을 붉게(뒷면)
        geo, mix, em = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (0.35, 0.06, 0.04, 1)
        out = nt.nodes["Material Output"]
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(n.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
# 땅 · 바다(남 = −X)
for nm, c, size, loc in (("G", (0.16, 0.26, 0.08), 600, (330, 0, P.GROUND_Z - 0.05)), ("S", (0.05, 0.28, 0.38), 6000, (0, 0, -45)), ("G2", (0.16, 0.26, 0.08), 90, (0, 0, P.GROUND_Z - 0.08))):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    mt = bpy.data.materials.new(nm)
    mt.use_nodes = True
    mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*c, 1)
    bpy.context.active_object.data.materials.append(mt)
    bpy.context.active_object.name = "GROUND_" + nm
w = bpy.data.worlds.new("Sky")
w.use_nodes = True
sc.world = w
bg = w.node_tree.nodes["Background"].inputs
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.angle = 0.01
sc.collection.objects.link(sun)


def person(r, b, z):
    """크기 기준 사람 1.75 m"""
    for zz, rr, h in ((0.0, 0.24, 1.45), (1.5, 0.12, 0.25)):
        bpy.ops.mesh.primitive_cylinder_add(radius=rr, depth=h, location=pol(r, b, z + zz + h / 2))
        mt = bpy.data.materials.get("Who") or bpy.data.materials.new("Who")
        mt.use_nodes = True
        mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.08, 0.2, 1)
        bpy.context.active_object.data.materials.append(mt)


sb = door["b"]
person(ro + 6.5, sb - 3, bt)
person(ro + 6.5, sb + 1, bt)
person(ri - 1.0, 150 if not P.LOUNGE else 252, bt)
for b in range(15, 360, 30):                            # 방 안 채움 빛(등 자리)
    l = bpy.data.objects.new("P", bpy.data.lights.new("P", "POINT"))
    l.data.energy, l.data.shadow_soft_size, l.data.color = 45, 0.4, (1.0, 0.72, 0.42)
    l.location = pol(9.3, b, bt + 2.9)
    l.visible_camera = False
    sc.collection.objects.link(l)
l = bpy.data.objects.new("H", bpy.data.lights.new("H", "AREA"))
l.data.energy, l.data.size, l.data.color = 2500, 14.0, (1.0, 0.85, 0.65)
l.location = (0, 0, 16.5)
l.visible_camera = False
sc.collection.objects.link(l)
e = bt + 1.7
V = dict(concept=(pol(8.8, sb + 62, e), pol(ri, sb + 22, bt + 1.8), 88), arrive=(pol(4.1, 3, e), pol(12, 180, bt + 1.9), 82), bridge=(pol(5.2, 1, e), pol(14, 12, bt + 1.5), 85),
         door_in=(pol(ro + 1.5, 270 if P.LOUNGE else 315, e), pol(0, 0, bt + 1.5), 80), down=(pol(8.15, 120, bt + 1.7), pol(2.5, 300, 0.0), 88),
         terrace=(pol(23.0, sb + 12, e), pol(ro - 1, sb - 6, bt + 2.6), 78), window=(pol(8.9, 300, e), pol(ri, 335, bt + 1.9), 85),
         hall_up=(pol(5.0, 20, 1.7), pol(5.0, 200, 24.0), 85), sea=(pol(125, 205, 16), Vector((0, 0, 48)), 62), front=(pol(130, 335, 2), Vector((0, 0, 48)), 62), foot=(pol(62, 215, 34), pol(0, 0, 25), 45),
         front_in=(pol(8.5, sb + 4, e), pol(ro + 1.0, sb - 1, bt + 1.95), 92), fire_eye=(pol(10.6, 238, e), pol(ro + 3.0, 208, bt + 1.5), 70), fire_sit=(pol(10.6, 238, bt + 1.2), pol(ro + 3.0, 208, bt + 1.2), 70), plan=(Vector((0, 0, 90)), Vector((0, 0, 0)), 0), sec=(Vector((0, -80, 20)), Vector((0, 0, 20)), 0))
sc.render.engine = "CYCLES"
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
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 80, True, 8, 5
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
cd = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.clip_start, cd.clip_end = 0.05, 8000
for k in (WANT or "concept,arrive,bridge,door_in,down,terrace,window,fire,sea").split(","):
    ey, tg, f = V[k]
    cam.location = ey
    cam.rotation_euler = (tg - ey).to_track_quat("-Z", "Y").to_euler()
    if k == "sec":                                     # 남북 단면: 동쪽 반을 잘라 서쪽을 본다(블렌더 +y = 서)
        cd.type, cd.ortho_scale, cd.clip_start = "ORTHO", 32.0, 80.0
        for o in sc.objects:
            o.hide_render = o.hide_render or o.name.startswith("GROUND")
    elif k == "plan":                                  # 바닥에서 1.6 m 높이로 자른 평면(위 = 북)
        cd.type, cd.ortho_scale, cd.clip_start = "ORTHO", 52.0, 90.0 - (bt + 1.6)
        cam.rotation_euler = (0, 0, math.radians(-90))
        sc.render.resolution_x = 800
        for o in sc.objects:
            o.hide_render = o.hide_render or "LightPillar" in o.name
    else:
        cd.angle = math.radians(f)
    out = k in ("sea", "front", "foot", "terrace")
    bg[0].default_value = (0.50, 0.68, 0.95, 1)
    bg[1].default_value = 0.8 if out else 1.2
    sun.data.energy, sun.data.color = 4.2, (1.0, 0.82, 0.6)
    sd = Vector((-0.62, 0.5, 0.42))                   # 늦은 오후: 남서쪽 해
    sc.view_settings.exposure = -0.5 if out else 0.55
    sun.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"{k}_{TAG}.png")
    bpy.ops.render.render(write_still=True)
print("LOUNGE DONE")
