"""폭풍 해파리 블렌더 직접 모델링(2026-12-02) — Tripo 없이 절차로 만든다(크레딧 0).

    python art/tools/storm_jelly_textures.py      # 먼저 텍스처 아틀라스
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_storm_jelly.py -- art/creatures/storm-jelly/SM_StormJelly.glb
    → SM_StormJelly.glb · .blend (재질 하나 — T_StormJelly_BC · _RM · _N, 언리얼 import_creature_mesh.py · make_creature_materials.py 가 다른 종과 똑같이 받는다)

모양(docs/art/creature-concepts.md · 시트 art/creatures/raw/storm-jelly-sheet.png):
- 우산 지름 1 m(명단 「중형 — 우산 지름 1 m」) · 높이 0.42 m 돔 + 가장자리 물결 치마, 두께 2.5 cm 껍질(Solidify).
  UV 는 위에서 내려다본 정사영 — 텍스처 우산 칸이 시트 ② 위 칸을 그대로 잘라 붙인 것이라 구름 · 번개 가지가 제자리에 앉는다.
- 촉수 = 넓고 납작한 리본 열(폭 13 cm → 끝 4 cm, 길이 1.8 ~ 2.3 m — 시트 ① 리본 폭이 우산 지름의 1/8, 두께 0.8 cm), 아래로 늘어지며 완만히 물결 · 비틀림.
- 가운데 입 팔 넷(폭 14 cm 주름 막, 길이 0.55 ~ 0.7 m). 우산 가장자리 기포 여덟(시트 ② 위 칸과 같은 45° 간격) + 촉수 위 기포 여섯.
- 원점 = 우산 가장자리 높이의 가운데(떠다니는 생물 — 확인 맵은 경계 상자 바닥으로 세운다). 리깅 없음 — 흔들림은 재질 WPO(뒤에).
"""
import math
import os
import random
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
DST = os.path.abspath(argv[0])
TEX = os.path.join(os.path.dirname(DST), "tex")
R, H = 0.5, 0.42
BELL_PX = 500                     # storm_jelly_textures.py 와 같은 값 — 아틀라스 우산 칸(1024 px)에서 R 이 차지하는 px
rnd = random.Random(5)

bpy.ops.wm.read_factory_settings(use_empty=True)


def new_obj(name, bm):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def solidify(ob, t, offset=0.0):
    mod = ob.modifiers.new("Solid", "SOLIDIFY")
    mod.thickness = t
    mod.offset = offset
    mod.use_even_offset = True
    mod.use_quality_normals = True
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.select_set(False)


def bell_uv(p):
    return ((512 + p.x / R * BELL_PX) / 2048, 1 - (512 - p.y / R * BELL_PX) / 2048)


# ---------- 우산 ----------
def make_bell():
    SEG, RINGS, SKIRT = 72, 26, 6
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    rows = []
    apex = bm.verts.new((0, 0, H))
    for i in range(1, RINGS + 1):
        a = (i / RINGS) * (math.pi / 2)
        r = R * math.sin(a)
        z = H * math.cos(a) ** 0.9                            # 조금 납작한 돔(시트 ① · ④)
        rows.append([bm.verts.new((r * math.cos(2 * math.pi * k / SEG), r * math.sin(2 * math.pi * k / SEG), z)) for k in range(SEG)])
    for j in range(1, SKIRT + 1):                             # 가장자리 물결 치마 — 안으로 조금 말리며 내려온다
        s = j / SKIRT
        row = []
        for k in range(SEG):
            th = 2 * math.pi * k / SEG
            wav = math.sin(th * 18)
            r = R * (1 - 0.06 * s) + 0.012 * wav * s
            z = -0.07 * s + 0.012 * wav * s
            row.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rows.append(row)
    for k in range(SEG):
        bm.faces.new((apex, rows[0][k], rows[0][(k + 1) % SEG]))
    for i in range(len(rows) - 1):
        for k in range(SEG):
            k2 = (k + 1) % SEG
            bm.faces.new((rows[i][k], rows[i + 1][k], rows[i + 1][k2], rows[i][k2]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if sum((f.normal.dot(f.calc_center_median())) for f in bm.faces) < 0:   # 바깥을 보게
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    for f in bm.faces:
        for lp in f.loops:
            lp[uv].uv = bell_uv(lp.vert.co)
    ob = new_obj("Bell", bm)
    solidify(ob, 0.025, -1.0)                                   # 안쪽으로 두께
    return ob


# ---------- 리본(촉수 · 입 팔) ----------
def make_ribbon(name, root, out_dir, length, w0, w1, seg, across_n, phase, uv_rect, sway, ruffle=0.0, drift=0.15):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    down = Vector((0, 0, -1))
    tang = Vector((-out_dir.y, out_dir.x, 0)).normalized()
    centers = []
    for i in range(seg + 1):
        t = i / seg
        lat = sway * math.sin(2 * math.pi * 1.3 * t + phase) * (0.25 + t)
        rad = drift * t + 0.05 * math.sin(2 * math.pi * 0.9 * t + phase * 1.7) * t
        centers.append(root + down * (length * t) + out_dir * rad + tang * lat)
    grid = []
    for i, c in enumerate(centers):
        t = i / seg
        d = (centers[min(i + 1, seg)] - centers[max(i - 1, 0)]).normalized()
        psi = 0.55 * math.sin(2 * math.pi * 1.1 * t + phase)                 # 비틀림
        across = (tang * math.cos(psi) + out_dir * math.sin(psi))
        across = (across - d * across.dot(d)).normalized()
        nrm = d.cross(across).normalized()
        w = w0 + (w1 - w0) * t
        if t > 0.92:                                                          # 끝은 뾰족하게
            w *= max(0.05, (1 - t) / 0.08)
        row = []
        for a in range(across_n):
            f = a / (across_n - 1) * 2 - 1
            off = nrm * (ruffle * math.sin(t * 34 + phase) * abs(f) ** 1.5) if ruffle else Vector()
            row.append(bm.verts.new(c + across * (f * w / 2) + off))
        grid.append(row)
    u0, v0, u1, v1 = uv_rect
    for i in range(seg):
        for a in range(across_n - 1):
            f = bm.faces.new((grid[i][a], grid[i][a + 1], grid[i + 1][a + 1], grid[i + 1][a]))
            for lp in f.loops:
                ii = i + (1 if lp.vert in (grid[i + 1][a], grid[i + 1][a + 1]) else 0)
                aa = a + (1 if lp.vert in (grid[i][a + 1], grid[i + 1][a + 1]) else 0)
                lp[uv].uv = (u0 + (u1 - u0) * aa / (across_n - 1), v1 - (v1 - v0) * ii / seg)   # 뿌리 v1 → 끝 v0
    ob = new_obj(name, bm)
    solidify(ob, 0.008, 0.0)
    return ob, centers


def make_sphere(name, c, r):
    bm = bmesh.new()
    uv = bm.loops.layers.uv.new("UVMap")
    bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=r)
    for f in bm.faces:
        for lp in f.loops:
            n = lp.vert.co.normalized()
            lp[uv].uv = (0.02 + 0.46 * (n.x * 0.5 + 0.5), 0.01 + 0.23 * (n.z * 0.5 + 0.5))   # 기포 칸
    bmesh.ops.translate(bm, verts=bm.verts, vec=c)
    return new_obj(name, bm)


parts = [make_bell()]
tips = []
NT = 10
for k in range(NT):
    th = 2 * math.pi * (k + 0.5) / NT
    od = Vector((math.cos(th), math.sin(th), 0))
    L = rnd.uniform(1.8, 2.3)
    ob, cs = make_ribbon(f"Tentacle{k}", od * 0.34 + Vector((0, 0, -0.02)), od, L, 0.13, 0.04, 44, 4, rnd.uniform(0, 6.28),
                         (0.52, 0.0, 0.98, 1.0), sway=0.22, ruffle=0.008, drift=0.32)
    parts.append(ob)
    tips.append(cs)
for k in range(4):
    th = math.pi / 4 + k * math.pi / 2
    od = Vector((math.cos(th), math.sin(th), 0))
    ob, _ = make_ribbon(f"MouthArm{k}", od * 0.07 + Vector((0, 0, 0.0)), od, rnd.uniform(0.55, 0.7), 0.14, 0.06, 30, 6, rnd.uniform(0, 6.28),
                        (0.02, 0.26, 0.48, 0.49), sway=0.05, ruffle=0.03, drift=0.08)
    parts.append(ob)
for k in range(8):                                                  # 가장자리 기포 — 시트 ② 위 칸처럼 45° 간격
    th = math.pi / 2 + k * math.pi / 4
    parts.append(make_sphere(f"RimBubble{k}", Vector((math.cos(th) * (R + 0.015), math.sin(th) * (R + 0.015), -0.045)), rnd.uniform(0.028, 0.04)))
for k, i in enumerate(rnd.sample(range(NT), 6)):                    # 촉수 위 기포(콘셉트)
    cs = tips[i]
    c = cs[int(len(cs) * rnd.uniform(0.25, 0.7))]
    parts.append(make_sphere(f"TentBubble{k}", c + Vector((0, 0, 0)), rnd.uniform(0.02, 0.032)))

# ---------- 재질 ----------
mat = bpy.data.materials.new("StormJelly")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]


def img_node(fname, non_color):
    im = bpy.data.images.load(os.path.join(TEX, fname))
    im.name = os.path.splitext(fname)[0]
    if non_color:
        im.colorspace_settings.name = "Non-Color"
    n = nt.nodes.new("ShaderNodeTexImage")
    n.image = im
    return n


bc = img_node("T_StormJelly_BC.png", False)
rm = img_node("T_StormJelly_RM.png", True)
nm = img_node("T_StormJelly_N.png", True)
sep = nt.nodes.new("ShaderNodeSeparateColor")
nmap = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(bc.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(rm.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
nt.links.new(nm.outputs["Color"], nmap.inputs["Color"])
nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

for ob in parts:
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    for p in ob.data.polygons:
        p.use_smooth = True
bpy.ops.object.select_all(action="DESELECT")
for ob in parts:
    ob.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
body = bpy.context.view_layer.objects.active
body.name = os.path.splitext(os.path.basename(DST))[0]
body.data.name = body.name
os.makedirs(os.path.dirname(DST), exist_ok=True)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(DST)[0] + ".blend")
vs = [body.matrix_world @ v.co for v in body.data.vertices]
lo = Vector((min(v.x for v in vs), min(v.y for v in vs), min(v.z for v in vs)))
hi = Vector((max(v.x for v in vs), max(v.y for v in vs), max(v.z for v in vs)))
print(f"[jelly] 정점 {len(vs)} · 면 {len(body.data.polygons)} · 크기 {[round(c * 100, 1) for c in (hi - lo)]} cm → {DST}")
