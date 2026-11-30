"""위스프 나방(Q252 — Tripo 대신 블렌더 + FX) 스태틱 메시를 만든다 — 블렌더를 화면 없이 돌린다.

    python -X utf8 art/creatures/wisp_moth_textures.py      # 먼저 텍스처
    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_wisp_moth.py -- art/creatures/wisp-moth

모양: 시트의 등 쪽 그림(T_WispMoth_D, 512 px 기준 좌표)을 위에서 그대로 투영한다.
- 몸: 머리 · 가슴 · 배 타원체 셋(위 투영 UV — 아래쪽도 같은 그림).
- 날개: 좌우 평면 하나씩(앞 · 뒷날개를 한 장에 — 알파로 오려 낸다), 12 × 12 격자(날갯짓 휨용).
- 더듬이: 앞쪽이 25° 들린 평면 한 장(알파로 오린 깃털 더듬이 둘).
- 정점 색 R = 날갯짓 가중치(날개 뿌리 0 → 끝 1), G = 더듬이(1). 언리얼 재질이 R 로 날개를 위아래로 접는다(WPO) —
  뼈대 없는 스태틱 메시라 나이아가라 메시 파티클(떼)로 그대로 쓴다.
크기: 날개 폭 15 cm(docs/spec/creature-roster.md). 기준점 = 가슴 가운데(나는 생물이라 바닥 기준이 아니다).
결과: SM_WispMoth.glb(언리얼 가져오기용) · .blend · _preview.png(검은 바탕 3/4 미리보기).
"""
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
OUT = os.path.abspath(argv[0])
NAME = "SM_WispMoth"
IMG = 512.0                       # 텍스처 좌표의 기준 그림 크기(px)
SPAN_PX = 485.0                   # 그림에서 날개 끝 ~ 끝(px)
K = 0.15 / SPAN_PX                # px → m
CX, CY = 256.0, 228.0             # 가슴 가운데(px) — 기준점


def to_xy(px, py):
    return ((px - CX) * K, (CY - py) * K)


def uv_of(px, py):
    return (px / IMG, 1.0 - py / IMG)


bpy.ops.wm.read_factory_settings(use_empty=True)
mesh = bpy.data.meshes.new(NAME)
bm = bmesh.new()
uv_layer = bm.loops.layers.uv.new("UVMap")
col_layer = bm.loops.layers.float_color.new("Col")


def add_face(verts_px, zs, color):
    """verts_px: [(px, py)], zs: 정점 높이(m)"""
    vs = []
    for (px, py), z in zip(verts_px, zs):
        x, y = to_xy(px, py)
        vs.append(bm.verts.new((x, y, z)))
    f = bm.faces.new(vs)
    for loop, (px, py) in zip(f.loops, verts_px):
        loop[uv_layer].uv = uv_of(px, py)
        loop[col_layer] = color(px, py)
    return f


def grid(x0, x1, y0, y1, n, zf, color, flip=False):
    for i in range(n):
        for j in range(n):
            a = x0 + (x1 - x0) * i / n
            b = x0 + (x1 - x0) * (i + 1) / n
            c = y0 + (y1 - y0) * j / n
            d = y0 + (y1 - y0) * (j + 1) / n
            quad = [(a, c), (b, c), (b, d), (a, d)]
            if flip:
                quad.reverse()
            add_face(quad, [zf(px, py) for px, py in quad], color)


HINGE = 22.0
wing_w = lambda px, py: (min(1.0, max(0.0, (abs(px - CX) - HINGE) / (230.0 - HINGE))), 0.0, 0.0, 1.0)
# 날개: 왼쪽 x 10 ~ 246, 오른쪽 266 ~ 502, y 112 ~ 378(px). 위를 보도록(+Z) 감는다.
grid(10, CX - 6, 112, 378, 12, lambda px, py: 0.0, wing_w, flip=True)
grid(CX + 6, 502, 112, 378, 12, lambda px, py: 0.0, wing_w, flip=True)
# 더듬이: 뿌리(246, 190)에서 끝(160, 102)까지 폭 34 px 띠 — 좌우 거울. 끝으로 갈수록 35° 들림.
# (네모 한 장으로 덮으면 앞날개 윗모서리까지 같이 오려져 날개 조각이 두 번 보였다)
tilt = math.tan(math.radians(35))


sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "creatures"))
import wisp_moth_textures as tx  # 더듬이 띠 · 아틀라스 자리(텍스처와 같은 값)


def strip(base, tip, width, atlas, n=4):
    """더듬이 띠 — 모양은 그림 자리, UV 는 아틀라스로 옮긴 자리(날개 평면이 원래 자리를 덮으므로)"""
    bx, by = base
    dx, dy = tip[0] - bx, tip[1] - by
    ln = math.hypot(dx, dy)
    x0, y0, _, _ = tx.strip_bbox(base, tip, width)
    ox, oy = atlas[0] - x0, atlas[1] - y0
    for i in range(n):
        t0, t1 = i / n, (i + 1) / n
        quad = tx.strip_poly(base, tip, width, t0, t1)
        zs = [0.004 + ln * t * K * tilt for t in (t0, t1, t1, t0)]
        vs = []
        for (px, py), z in zip(quad, zs):
            x, y = to_xy(px, py)
            vs.append(bm.verts.new((x, y, z)))
        f = bm.faces.new(vs)
        for loop, (px, py) in zip(f.loops, quad):
            loop[uv_layer].uv = uv_of(px + ox, py + oy)
            loop[col_layer] = (0.0, 1.0, 0.0, 1.0)
        if f.normal.z < 0:
            f.normal_flip()


for (base, tip), atlas in zip(tx.ANTENNAE, tx.ATLAS):
    strip(base, tip, tx.ANTENNA_W, atlas)


def ellipsoid(cx, cy, rx, ry, rz, z0=0.0, seg=24, rings=12):
    """타원체 — UV 는 위에서 투영(정점의 x · y 를 그림 좌표로)"""
    rows = []
    for r in range(rings + 1):
        th = math.pi * r / rings
        row = []
        for s in range(seg):
            ph = 2 * math.pi * s / seg
            px = cx + rx * math.sin(th) * math.cos(ph)
            py = cy + ry * math.cos(th)
            pz = z0 + rz * K * math.sin(th) * math.sin(ph)
            row.append((px, py, pz))
        rows.append(row)
    for r in range(rings):
        for s in range(seg):
            q = [rows[r][s], rows[r][(s + 1) % seg], rows[r + 1][(s + 1) % seg], rows[r + 1][s]]
            pts = [(p[0], p[1]) for p in q]
            zs = [p[2] for p in q]
            add_face(pts, zs, lambda px, py: (0.0, 0.0, 0.0, 1.0))


ellipsoid(CX, 192, 20, 17, 15, z0=0.002)   # 머리
ellipsoid(CX, 228, 31, 37, 25, z0=0.002)   # 가슴
ellipsoid(CX, 322, 29, 66, 22, z0=0.001)   # 배
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
bmesh.ops.recalc_face_normals(bm, faces=[f for f in bm.faces if len(f.verts) == 4 and abs(f.normal.z) < 0.99])
bm.to_mesh(mesh)
bm.free()
obj = bpy.data.objects.new(NAME, mesh)
bpy.context.scene.collection.objects.link(obj)

# 재질(미리보기 · glTF 용) — 언리얼에서는 M_WispMoth 로 바꾼다
mat = bpy.data.materials.new("M_WispMoth")
mat.use_nodes = True
mat.blend_method = "HASHED" if hasattr(mat, "blend_method") else None
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
tex = nt.nodes.new("ShaderNodeTexImage")
tex.image = bpy.data.images.load(os.path.join(OUT, "T_WispMoth_D.png"))
emi = nt.nodes.new("ShaderNodeTexImage")
emi.image = bpy.data.images.load(os.path.join(OUT, "T_WispMoth_E.png"))
emi.image.colorspace_settings.name = "Non-Color"
nt.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
mult = nt.nodes.new("ShaderNodeMixRGB")
mult.blend_type = "MULTIPLY"
mult.inputs[0].default_value = 1.0
nt.links.new(tex.outputs["Color"], mult.inputs[1])
nt.links.new(emi.outputs["Color"], mult.inputs[2])
nt.links.new(mult.outputs["Color"], bsdf.inputs["Emission Color"])
bsdf.inputs["Emission Strength"].default_value = 4.0
mesh.materials.append(mat)
mesh.shade_smooth() if hasattr(mesh, "shade_smooth") else None

corners = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
size = [max(c[i] for c in corners) - min(c[i] for c in corners) for i in range(3)]
print(f"[moth] 크기 {size[0] * 100:.1f} × {size[1] * 100:.1f} × {size[2] * 100:.1f} cm, 면 {len(mesh.polygons)}")

bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, NAME + ".blend"))
if mesh.color_attributes.get("Col"):
    mesh.color_attributes.active_color = mesh.color_attributes["Col"]
    mesh.color_attributes.render_color_index = mesh.color_attributes.active_color_index
glb = os.path.join(OUT, NAME + ".glb")
try:  # 정점 색(날갯짓 가중치)은 재질이 안 써도 내보낸다
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=False, export_vertex_color="ACTIVE")
except TypeError:
    bpy.ops.export_scene.gltf(filepath=glb, export_format="GLB", use_selection=False, export_colors=True)

# 미리보기: 어두운 바탕 · 3/4 위 카메라 · EEVEE(날개를 살짝 접은 모습은 언리얼에서 — 여기선 편 모습)
scene = bpy.context.scene
world = bpy.data.worlds.new("World")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.03, 0.035, 0.06, 1)
scene.world = world
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy = 2.0
sun.rotation_euler = (math.radians(20), 0, math.radians(30))
scene.collection.objects.link(sun)
cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
cam.location = (0.06, 0.13, 0.21)   # 머리가 +Y — 앞 위에서 내려다봄(낮으면 더듬이가 옆으로 누워 보인다)
cam.rotation_euler = (Vector((0, -0.01, 0)) - cam.location).to_track_quat("-Z", "Y").to_euler()
scene.collection.objects.link(cam)
scene.camera = cam
engines = bpy.types.RenderSettings.bl_rna.properties["engine"].enum_items.keys()
scene.render.engine = "BLENDER_EEVEE_NEXT" if "BLENDER_EEVEE_NEXT" in engines else "BLENDER_EEVEE"
scene.render.resolution_x = 1024
scene.render.resolution_y = 768
scene.render.filepath = os.path.join(OUT, NAME + "_preview.png")
bpy.ops.render.render(write_still=True)
print(f"[moth] 저장 {OUT}/{NAME}.glb · .blend · _preview.png")
