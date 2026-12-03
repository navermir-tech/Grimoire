# -*- coding: utf-8 -*-
"""23 m 기숙사층(S19) 구조안 — 같은 카메라로 지금 뼈대와 안을 견준다(맵 · 키트 파일은 안 건드린다).

blender -b --factory-startup -P art/tools/tower_dorm_study.py -- <결과 폴더> <now|ga|na> [카메라,...|measure|export]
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
os.environ["GRIM_S19_PLAN"] = "" if VAR == "now" else VAR
import tower3_plan as P  # noqa: E402
import kit_tower3 as K  # noqa: E402
from kit_common import export_glb, set_stone_detail  # noqa: E402

os.makedirs(OUT, exist_ok=True)
TAG = os.environ.get("GRIM_TAG", VAR)
bpy.ops.wm.read_factory_settings(use_empty=True)
set_stone_detail(0)
OUTSIDE = WANT in ("sea", "front") or any(w in WANT.split(",") for w in ("sea", "front"))
if OUTSIDE:
    K.build_base()
    from kit_tower3_stone import build_base_stone
    build_base_stone()
    K.build_top()
K.build_hall()
for lid, z, _ko, rooms in P.LEVELS:
    if OUTSIDE or lid in ("S14", "S19", "S24", "S29", "S34"):
        K.build_level(lid, z, rooms)
K.build_light_pillar()
sc, pol, Z = bpy.context.scene, K.pol, P.LEVEL_Z["S19"]
bpy.context.view_layer.update()
if WANT == "export":
    for o in list(sc.objects):
        if o.type == "MESH" and "S19" in o.name:
            export_glb(o, os.path.join(OUT, o.name + ".glb"))
    raise SystemExit


def tris(n):
    o = bpy.data.objects.get(n)
    if not o:
        return 0
    o.data.calc_loop_triangles()
    return len(o.data.loop_triangles)


def walk():
    """충돌 메시 위 걷기(0.2 m 격자, 캡슐 반지름 0.35): 계단참에서 번져 방 · 침대 곁 · 시작 자리에 닿나. 침대 · 상자도 막는 것으로 넣는다"""
    cv, cf = [], []
    for o in sc.objects:
        if o.type == "MESH" and "Collision" in o.name and any(t in o.name for t in ("S14", "S19", "S24")):
            n = len(cv)
            cv.extend(o.matrix_world @ v.co for v in o.data.vertices)
            cf.extend([n + i for i in f.vertices] for f in o.data.polygons)

    def cube(x, y, yaw, sx, sy, h):
        n = len(cv)
        c, s = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        for zz in (0.0, h):
            for px, py in ((-sx, -sy), (sx, -sy), (sx, sy), (-sx, sy)):
                cv.append(Vector((x + px * c - py * s, -(y + px * s + py * c), Z + zz)))
        cf.extend([n + i for i in q] for q in ((0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)))
    for cls, lab, x, y, z, yaw in P.STATIONS:
        if "_Dorm" in lab:
            cube(x / 100, y / 100, yaw, *((1.0, 0.5, 0.6) if "Bed" in lab else (0.3, 0.45, 0.6)))
    tr, st = BVHTree.FromPolygons(cv, cf), 0.2
    lb = P.well_landing(Z)[0]
    s0 = pol(5.2, lb, Z)
    seen, q = {(0, 0)}, [(0, 0)]
    while q:
        i, j = q.pop()
        p0 = s0 + Vector((i * st, j * st, 0))
        for di, dj in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            key = (i + di, j + dj)
            if key in seen:
                continue
            dv, sd = Vector((di, dj, 0)), Vector((-dj, di, 0)) * 0.3
            if any(tr.ray_cast(p0 + o + Vector((0, 0, hh)), dv, st + 0.35)[0] is not None for hh in (0.4, 1.4) for o in (-sd, Vector(), sd)):
                continue
            h = tr.ray_cast(p0 + dv * st + Vector((0, 0, 0.5)), Vector((0, 0, -1)), 3.0)[0]
            if h is None or abs(h.z - Z) > 0.4:
                continue
            seen.add(key)
            q.append(key)
    pts = [s0 + Vector((i * st, j * st, 0)) for i, j in seen]
    near = lambda x, y, d=0.35: any(math.hypot(v.x - x, v.y + y) < d for v in pts)
    res = dict(cells=len(pts), spawns=[near(x / 100, y / 100) for _t, x, y, _z, _yaw in P.SPAWNS])
    res["beds"] = [any(near(*(lambda v: (v.x, -v.y))(pol(P.bed_r(), b) + (lambda u: Vector((-u.y, u.x, 0)) * s * 0.95)(pol(1, b))), 0.3) for s in (-1, 1)) for b in P.BED_BEARINGS]
    res["wash"], res["locker"] = near(-9.0, 0.0), near(9.0, 0.0)
    return res


ri = P.r_in(Z + 0.5)
nwin = len(__import__("kit_tower3_dorm").windows()) if P.DORM else len(P.windows("S19"))
info = dict(var=VAR, r_in=round(ri, 2), depth=round(ri - P.ROOM_R0 - 0.3, 2), windows=nwin, tris=dict(S19=tris("SM_Tower3_Level_S19"), thin=tris("SM_Tower3_Level_S19_Thin"), col=tris("SM_Tower3_Collision_Level_S19")),
            bay_w=round(math.radians(P.DORM["step"]) * ri, 2) if P.DORM else None, walk=walk())
for a0, a1, rid, *_ in next(lv[3] for lv in P.LEVELS if lv[0] == "S19"):
    info[rid] = round(math.radians(a1 - a0) / 2 * (ri ** 2 - (P.ROOM_R0 + 0.3) ** 2))
json.dump(info, open(os.path.join(OUT, f"m_{TAG}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("DORM", json.dumps(info, ensure_ascii=False))
if WANT == "measure":
    raise SystemExit

# ─── 그림 ───
for o in sc.objects:
    if o.type == "MESH":
        o.hide_render = "Collision" in o.name
beds = []
for c in ("Blue", "Red", "Green", "Gold"):                            # 맵에 놓이는 침대 메시
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(ROOT, "art", "env", "tower2-kit", f"SM_Tower2_Bed_{c}.glb"))
    new = [o for o in bpy.data.objects if o not in before and o.type == "MESH"]
    beds.append(new[0])
    new[0].parent = None
    new[0].hide_render = True
for k, b in enumerate(P.BED_BEARINGS):
    o = beds[k % 4].copy()
    o.hide_render = False
    o.rotation_mode, o.location, o.rotation_euler = "XYZ", pol(P.bed_r(), b, Z), (0, 0, math.radians(-b))
    sc.collection.objects.link(o)
wood = bpy.data.materials.get("Wood")
for cls, lab, x, y, z, yaw in P.STATIONS:                             # 개인 상자 자리
    if lab.startswith("T3_Chest_Dorm"):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(x / 100, -y / 100, Z + 0.27), rotation=(0, 0, math.radians(-yaw)))
        bpy.context.active_object.scale = (0.5, 0.9, 0.54)
        bpy.context.active_object.data.materials.append(wood)
COL = dict(Stone=(0.46, 0.41, 0.33), StoneIn=(0.40, 0.36, 0.30), StoneTint=(0.46, 0.41, 0.33), Flagstone=(0.30, 0.27, 0.23), Wood=(0.17, 0.08, 0.035), Slate=(0.05, 0.07, 0.13),
           Brass=(0.55, 0.36, 0.12), Banner=(0.05, 0.06, 0.17), Rug=(0.06, 0.07, 0.19))
CUT = WANT in ("sec", "plan")
for m in bpy.data.materials:
    m.use_nodes = True
    nt, n = m.node_tree, m.node_tree.nodes.get("Principled BSDF")
    if not n:
        continue
    key = m.name.split(".")[0]
    if key in COL:
        n.inputs["Base Color"].default_value = (*COL[key], 1)
    n.inputs["Roughness"].default_value = 0.8
    if key in ("LightShaft", "Rune"):
        n.inputs["Emission Color"].default_value = (0.25, 0.75, 1.0, 1)
        n.inputs["Emission Strength"].default_value = 2.5
    if key == "GlassClear":
        n.inputs["Alpha"].default_value = 0.12
    if CUT and key != "LightShaft":                    # 자른 속을 붉게(뒷면)
        geo, mix, em = nt.nodes.new("ShaderNodeNewGeometry"), nt.nodes.new("ShaderNodeMixShader"), nt.nodes.new("ShaderNodeEmission")
        em.inputs[0].default_value = (0.35, 0.06, 0.04, 1)
        out = nt.nodes["Material Output"]
        nt.links.new(geo.outputs["Backfacing"], mix.inputs[0])
        nt.links.new(n.outputs[0], mix.inputs[1])
        nt.links.new(em.outputs[0], mix.inputs[2])
        nt.links.new(mix.outputs[0], out.inputs[0])
for nm, c, size, loc in (("G", (0.16, 0.26, 0.08), 600, (330, 0, P.GROUND_Z - 0.05)), ("S", (0.05, 0.28, 0.38), 6000, (0, 0, -45))):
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


def person(r, b):
    """크기 기준 사람 1.75 m"""
    mt = bpy.data.materials.get("Who") or bpy.data.materials.new("Who")
    mt.use_nodes = True
    mt.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.06, 0.08, 0.2, 1)
    for zz, rr, h in ((0.0, 0.24, 1.45), (1.5, 0.12, 0.25)):
        bpy.ops.mesh.primitive_cylinder_add(radius=rr, depth=h, location=pol(r, b, Z + zz + h / 2))
        bpy.context.active_object.data.materials.append(mt)


def lamp(loc, e, size, col=(1.0, 0.74, 0.46)):
    l = bpy.data.objects.new("P", bpy.data.lights.new("P", "POINT"))
    l.data.energy, l.data.shadow_soft_size, l.data.color = e, size, col
    l.location = loc
    l.visible_camera = False
    sc.collection.objects.link(l)


person(8.4, P.BED_BEARINGS[2])
for b in (45, 75, 105, 135, 180, 225, 255, 285, 315, 0):
    lamp(pol(8.6, b, Z + 3.3), 70, 0.35)
for b in range(0, 360, 60):
    lamp(pol(5.3, b, Z + 3.2), 25, 0.3)
lamp(Vector((0, 0, Z + 1)), 500, 0.8, (0.35, 0.8, 1.0))
e, b1 = Z + 1.65, P.BED_BEARINGS[0]
dd = (P.DORM["rooms"]["Dorm1"][2] if P.DORM else 90.0)
V = dict(concept=(pol(10.2, 150, e), pol(9.2, 92, Z + 1.75), 95), row=(pol(7.1, 112, e), pol(12.4, 78, Z + 1.5), 82), bed=(pol(9.3, b1, e), pol(13.0, b1, Z + 1.45), 80),
         wake=(pol(10.6, b1, Z + 1.2), pol(5.5, dd + 4, Z + 1.5), 85), door=(pol(8.8, dd, e), pol(0.0, 0, Z + 1.6), 75), far=(pol(8.5, 35, e), pol(10.5, 100, Z + 1.7), 88), gallery=(pol(5.2, dd + 32, e), pol(7.5, dd - 6, Z + 1.5), 85),
         sea=(pol(125, 205, 16), Vector((0, 0, 48)), 62), front=(pol(60, 95, 22), pol(0, 0, 28), 45), plan=(Vector((0, 0, 90)), Vector((0, 0, 0)), 0), sec=(Vector((0, -80, 25)), Vector((0, 0, 25)), 0))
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
sc.cycles.samples, sc.cycles.use_denoising, sc.cycles.max_bounces, sc.cycles.diffuse_bounces = 96, True, 8, 5
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.resolution_x, sc.render.resolution_y = 1200, 800
cd = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cd)
sc.collection.objects.link(cam)
sc.camera = cam
cd.clip_start, cd.clip_end = 0.05, 8000
for k in (WANT or "concept,row,bed,door,far").split(","):
    ey, tg, f = V[k]
    cam.location = ey
    cam.rotation_euler = (tg - ey).to_track_quat("-Z", "Y").to_euler()
    if k == "sec":
        cd.type, cd.ortho_scale, cd.clip_start = "ORTHO", 30.0, 80.0
        sc.render.resolution_y = 560
        for o in sc.objects:
            o.hide_render = o.hide_render or o.name.startswith("GROUND")
    elif k == "plan":
        cd.type, cd.ortho_scale, cd.clip_start = "ORTHO", 30.0, 90.0 - (Z + 1.6)
        cam.rotation_euler = (0, 0, math.radians(-90))
        sc.render.resolution_x = 800
        for o in sc.objects:
            o.hide_render = o.hide_render or "LightPillar" in o.name
    else:
        cd.angle = math.radians(f)
    out = k in ("sea", "front")
    bg[0].default_value = (0.50, 0.68, 0.95, 1)
    bg[1].default_value = 0.8 if out else 1.6
    sun.data.energy, sun.data.color = 4.6, (1.0, 0.82, 0.6)
    sd = Vector((0.25, -0.75, 0.42)) if not out else Vector((-0.62, 0.5, 0.42))      # 아침: 동쪽 해가 기숙사 1 창으로
    sc.view_settings.exposure = -0.5 if out else 0.75
    sun.rotation_euler = (-sd).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = os.path.join(OUT, f"{k}_{TAG}.png")
    bpy.ops.render.render(write_still=True)
print("DORM DONE")
