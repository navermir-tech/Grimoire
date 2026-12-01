"""생물 꼬리를 블렌더로 직접 다시 만든다 — Tripo 꼬리를 잘라 내고 번개처럼 꺾인 털 꼬리를 붙인다(2026-12-02, 라이쥬).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tail_rebuild.py -- <몸.glb> \
        --cut "ycut,zmin[;ycut,zmin]" --path "y0,z0;y1,z1;…" [--radius 0.08] [--name Raiju] [--scale 1]

- 블렌더 좌표(머리 -Y · 꼬리 +Y · 위 +Z). --cut: y > ycut 이고 z > zmin 인 정점(Tripo 꼬리 — 상자 여럿은 ;)을 지우고 구멍을 막는다.
  라이쥬: "0.29,0.25;0.17,0.49" — 엉덩이 뒤 꼬리 전체 + 엉덩이 위로 솟은 꼬리 밑동.
- --path: 꼬리 중심선 꺾은선(YZ, m) — 꼭짓점 사이가 마디다. 꺾인 모서리는 3 cm 정도만 둥글게(번개 꺾임이 쉬는 자세에서도 보이게).
  라이쥬: 엉덩이 → 위뒤 → 뒤아래 → 위뒤 → 뒤아래 = 꺾임 셋(콘셉트 「번개처럼 세 번 꺾인 몸길이만 한 회색 털 꼬리」). 리깅 때 마디마다 뼈 하나.
- 굵기: 뿌리 radius → 가운데 1.2 배 부풀고 → 끝 뾰족. 단면은 털 뭉치 여덟 결(반지름 흔들림)과 마디를 따라 비틀리는 뭉치.
- 재질 슬롯 하나 더(<이름>Tail) — 텍스처 T_<이름>_Tail_BC · _N · _RM(1024 × 2048, 이 스크립트가 numpy 로 그림):
  회색 털 결(길이 방향으로 늘어진 줄무늬) + **옆에서 본 윤곽(위 · 아래 가장자리)** 을 따라 금빛 띠 + 결을 따라 가는 금빛 털, 끝으로 갈수록 금빛이 넓어진다.
  금빛은 make_creature_materials.py 의 꼬리 MI 가 색으로 골라 발광(맥박)시킨다. UV: u = 단면 둘레(0 = 위 가장자리) · v = 뿌리 0 → 끝 1.
- 결과는 같은 GLB 에 덮어쓰고 .blend 도 저장한다. 언리얼은 그 종 폴더를 지우고 다시 가져온다(슬롯 둘 — 몸 MI · 꼬리 MI).
"""
import math
import os
import random
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = os.path.abspath(argv[0])


def opt(name, default=None, cast=str):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


CUTS = [tuple(float(c) for c in b.split(",")) for b in opt("--cut").split(";")]
YCUT = min(c[0] for c in CUTS)
PATH = [tuple(float(c) for c in p.split(",")) for p in opt("--path").split(";")]
R0 = opt("--radius", 0.08, float)
NAME = opt("--name", "Raiju")
TEXDIR = os.path.join(os.path.dirname(SRC), "tex")
rnd = random.Random(3)
rng = np.random.default_rng(3)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
body = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
# 앞서 이 스크립트로 붙인 꼬리 슬롯이 있으면 지운다(다시 돌려도 같게)
for i, m in reversed(list(enumerate(body.data.materials))):
    if m and m.name.startswith(f"{NAME}Tail"):
        bm0 = bmesh.new()
        bm0.from_mesh(body.data)
        bmesh.ops.delete(bm0, geom=[f for f in bm0.faces if f.material_index == i], context="FACES")
        bm0.to_mesh(body.data)
        bm0.free()
        body.data.materials.pop(index=i)

# ---------- 1. Tripo 꼬리 잘라 내기 ----------
bm = bmesh.new()
bm.from_mesh(body.data)
mw = body.matrix_world
cut = [v for v in bm.verts if any((mw @ v.co).y > yc and (mw @ v.co).z > zc for yc, zc in CUTS)]
bmesh.ops.delete(bm, geom=cut, context="VERTS")
# 떨어져 남은 조각(꼬리 끝 등) 지우기 — 가장 큰 덩어리만 남김(이음매 묶어 셈)
size = max(body.dimensions)
key = lambda co: (round(co.x / (size * 0.0005)), round(co.y / (size * 0.0005)), round(co.z / (size * 0.0005)))
bm.verts.ensure_lookup_table()
parent = list(range(len(bm.verts)))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


first = {}
for v in bm.verts:
    k = key(v.co)
    if k in first:
        parent[find(v.index)] = find(first[k])
    else:
        first[k] = v.index
for e in bm.edges:
    parent[find(e.verts[0].index)] = find(e.verts[1].index)
groups = {}
for v in bm.verts:
    groups.setdefault(find(v.index), []).append(v)
main = max(groups.values(), key=len)
mainset = set(main)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in mainset], context="VERTS")
# 구멍 막기 — 잘린 둘레(경계 모서리)를 채우고 둘레를 조금 부드럽게
edges = [e for e in bm.edges if e.is_boundary and (mw @ e.verts[0].co).y > YCUT - 0.06]
bmesh.ops.holes_fill(bm, edges=edges, sides=0)
bm.to_mesh(body.data)
bm.free()

# ---------- 2. 꼬리 중심선 — 꺾은선을 1 cm 간격으로, 모서리만 3 cm 둥글게 ----------
pts = []
for (ya, za), (yb, zb) in zip(PATH, PATH[1:]):
    a, b = Vector((0, ya, za)), Vector((0, yb, zb))
    n = max(2, int((b - a).length / 0.01))
    pts += [a.lerp(b, i / n) for i in range(n)]
pts.append(Vector((0, PATH[-1][0], PATH[-1][1])))
for _ in range(3):
    pts = [pts[0]] + [(pts[i - 1] + pts[i] * 2 + pts[i + 1]) / 4 for i in range(1, len(pts) - 1)] + [pts[-1]]
# 옆으로 조금 흔들어 입체감(마디마다 반대쪽)
L = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
acc = [0.0]
for i in range(len(pts) - 1):
    acc.append(acc[-1] + (pts[i + 1] - pts[i]).length)
for i, p in enumerate(pts):
    p.x += 0.025 * math.sin(acc[i] / L * math.pi * 3)

# ---------- 3. 털 관 ----------
AROUND = 36
tb = bmesh.new()
uvl = tb.loops.layers.uv.new("UVMap")
rings = []
side = Vector((1, 0, 0))
for i, c in enumerate(pts):
    t = acc[i] / L
    d = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized()
    up = side.cross(d).normalized()            # 꺾는 평면(YZ) 안의 법선 — u = 0 이 위 가장자리(옆에서 본 윤곽)
    s2 = d.cross(up).normalized()
    if t < 0.08:
        r = R0 * (0.85 + 0.15 * t / 0.08)
    elif t < 0.85:
        r = R0 * (1.0 + 0.2 * math.sin((t - 0.08) / 0.77 * math.pi))
    else:
        r = R0 * max(0.04, (1 - t) / 0.15) ** 0.8
    ring = []
    for k in range(AROUND):
        th = 2 * math.pi * k / AROUND
        clump = 1 + 0.10 * math.sin(8 * th + t * 18) + 0.05 * math.sin(13 * th - t * 31)
        saw = (t * 24 + 0.35 * math.sin(3 * th) + 0.15 * math.sin(7 * th)) % 1.0   # 겹겹 털 뭉치(뒤로 눕는 톱니 — 몸의 뾰족한 털 결과 맞춤)
        clump *= 1 + 0.16 * saw ** 2 * min(1.0, t / 0.05)
        rr = r * clump
        off = up * math.cos(th) * rr + s2 * math.sin(th) * rr * 0.82      # 옆으로 조금 납작
        ring.append(tb.verts.new(c + off))
    rings.append(ring)
tip = tb.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * 0.015)
for i in range(len(rings) - 1):
    for k in range(AROUND):
        k2 = (k + 1) % AROUND
        f = tb.faces.new((rings[i][k], rings[i][k2], rings[i + 1][k2], rings[i + 1][k]))
        for lp, (kk, ii) in zip(f.loops, ((k, i), (k + 1, i), (k + 1, i + 1), (k, i + 1))):
            lp[uvl].uv = (kk / AROUND, 1 - acc[ii] / L)
for k in range(AROUND):
    k2 = (k + 1) % AROUND
    f = tb.faces.new((rings[-1][k], rings[-1][k2], tip))
    for lp, (u, v) in zip(f.loops, ((k / AROUND, 0.0), ((k + 1) / AROUND, 0.0), ((k + 0.5) / AROUND, 0.0))):
        lp[uvl].uv = (u, v)
cap = tb.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * 0.02)
for k in range(AROUND):
    f = tb.faces.new((rings[0][(k + 1) % AROUND], rings[0][k], cap))
    for lp in f.loops:
        lp[uvl].uv = (0.5, 1.0)
# 바깥을 보게 — 지그재그가 스스로 겹쳐 recalc_face_normals 가 뒤집기도 해서, 면마다 중심선에서 바깥쪽인지로 고른다
from mathutils.kdtree import KDTree
kd = KDTree(len(pts))
for i, p in enumerate(pts):
    kd.insert(p, i)
kd.balance()
tb.normal_update()                                          # faces.new 뒤에는 법선이 0 — 먼저 계산
flip = []
for f in tb.faces:
    c = f.calc_center_median()
    near = kd.find(c)[0]
    if f.normal.dot(c - near) < 0:
        flip.append(f)
bmesh.ops.reverse_faces(tb, faces=flip)
print(f"[tail] 뒤집은 면 {len(flip)} / {len(tb.faces)}")
tme = bpy.data.meshes.new("Tail")
tb.to_mesh(tme)
tb.free()
tail = bpy.data.objects.new("Tail", tme)
bpy.context.scene.collection.objects.link(tail)


# ---------- 4. 텍스처(numpy) ----------
def up_wrap(grid, h, w):
    """가로로 이어지는(둘레) 값 노이즈 — 격자를 가로로 감싸 쌍선형으로 늘린다."""
    gy, gx = grid.shape
    ys = np.linspace(0, gy - 1, h)
    xs = np.linspace(0, gx, w, endpoint=False)
    y0 = np.floor(ys).astype(int)
    y1 = np.minimum(y0 + 1, gy - 1)
    fy = (ys - y0)[:, None]
    x0 = np.floor(xs).astype(int) % gx
    x1 = (x0 + 1) % gx
    fx = (xs - np.floor(xs))[None, :]
    a = grid[y0][:, x0] * (1 - fx) + grid[y0][:, x1] * fx
    b = grid[y1][:, x0] * (1 - fx) + grid[y1][:, x1] * fx
    return a * (1 - fy) + b * fy


W, H = 1024, 2048
fur = np.zeros((H, W))
for gy, gx, a in ((40, 48, 0.35), (120, 128, 0.35), (300, 256, 0.3)):   # 세로(결)로 길쭉한 털 줄
    fur += a * up_wrap(rng.random((gy, gx)), H, W)
fur = (fur - fur.min()) / (fur.max() - fur.min())
v = np.linspace(1, 0, H)[:, None]                      # 그림 위 = UV v 1 = 뿌리
u = np.linspace(0, 1, W, endpoint=False)[None, :]
edge_d = np.minimum(np.abs(u - 0.0), np.minimum(np.abs(u - 1.0), np.abs(u - 0.5)))   # 위(0) · 아래(0.5) 가장자리까지 둘레 거리
band_w = 0.035 + 0.06 * v ** 1.5                          # 끝으로 갈수록 넓게
wob = 0.012 * np.sin(v * 90 + u * 0) + 0.01 * (up_wrap(rng.random((60, 8)), H, W) - 0.5)
band = np.clip(1 - (edge_d + wob) / band_w, 0, 1) ** 0.7
strands = (up_wrap(rng.random((90, 160)), H, W) > 0.83).astype(float) * (0.25 + 0.75 * v)   # 결 따라 가는 금빛 털
gold = np.clip(np.maximum(band, strands * 0.9) * (0.45 + 0.55 * fur), 0, 1)
grey = np.stack([0.34 + 0.36 * fur, 0.34 + 0.36 * fur, 0.36 + 0.37 * fur], -1)      # 회색 털(콘셉트 은회색)
GOLD = np.array([0.98, 0.76, 0.18])
bc = grey * (1 - gold[..., None]) + GOLD * gold[..., None] * (0.8 + 0.2 * fur[..., None])
hgt = fur * 0.7 + gold * 0.3
dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 2.0
dy = (np.roll(hgt, -1, 0) - np.roll(hgt, 1, 0)) * 2.0
nrm = np.stack([-dx, dy, np.ones_like(hgt)], -1)
nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
rm = np.stack([np.ones_like(fur), 0.75 - 0.25 * gold, np.zeros_like(fur)], -1)


def save_img(name, arr, non_color):
    os.makedirs(TEXDIR, exist_ok=True)
    img = bpy.data.images.new(name, W, H, alpha=False)
    if non_color:                                        # 색 공간을 먼저 — 픽셀을 쓴 뒤 바꾸면 버퍼가 0 으로 비워진다(N · RM 이 검게 저장됐다)
        img.colorspace_settings.name = "Non-Color"
    px = np.ones((H, W, 4), np.float32)
    px[..., :3] = arr[::-1]                              # 블렌더 그림은 아래 줄부터
    img.pixels.foreach_set(px.ravel())
    img.filepath_raw = os.path.join(TEXDIR, name + ".png")
    img.file_format = "PNG"
    img.save()
    return img


img_bc = save_img(f"T_{NAME}_Tail_BC", bc, False)
img_n = save_img(f"T_{NAME}_Tail_N", nrm * 0.5 + 0.5, True)
img_rm = save_img(f"T_{NAME}_Tail_RM", rm, True)

mat = bpy.data.materials.new(f"{NAME}Tail")
mat.use_nodes = True
nt = mat.node_tree
bsdf = nt.nodes["Principled BSDF"]
nbc, nn, nrmn = (nt.nodes.new("ShaderNodeTexImage") for _ in range(3))
nbc.image, nn.image, nrmn.image = img_bc, img_n, img_rm
sep = nt.nodes.new("ShaderNodeSeparateColor")
nmap = nt.nodes.new("ShaderNodeNormalMap")
nt.links.new(nbc.outputs["Color"], bsdf.inputs["Base Color"])
nt.links.new(nrmn.outputs["Color"], sep.inputs["Color"])
nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
nt.links.new(nn.outputs["Color"], nmap.inputs["Color"])
nt.links.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])
tail.data.materials.append(mat)
for p in tail.data.polygons:
    p.use_smooth = True

# ---------- 5. 합치기 · 내보내기 ----------
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
tail.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.object.join()
bpy.ops.export_scene.gltf(filepath=SRC, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(SRC)[0] + ".blend")
vs = [body.matrix_world @ v.co for v in body.data.vertices]
print(f"[tail] 꼬리 길이 {L * 100:.0f} cm · 꺾임 {len(PATH) - 2} · 몸 {[round((max(getattr(v, a) for v in vs) - min(getattr(v, a) for v in vs)) * 100, 1) for a in 'xyz']} cm · 재질 {[m.name for m in body.data.materials]}")
