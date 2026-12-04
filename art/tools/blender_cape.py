# 외어깨 망토 — 이미 맞춘 로브(FBX) 겉면을 따라 천 한 장을 두르고, 안감 · 단 무늬 그림까지 만든다(Tripo 를 쓰지 않는다).
#   blender -b --factory-startup -P art/tools/blender_cape.py -- art/characters/cape-maren
# 먼저 fit.json 의 cape.on 폴더를 blender_fit_to_mannequin.py 로 맞춰 parts/ · textures/ 가 있어야 한다.
# 본인 오른쪽(−x) 어깨와 팔 바깥에서 등 가운데까지. 팔을 내린 「가만히」 자세에서 두르고 기준 자세로 되돌린다 — 팔을 벌린 채 두르면 천이 팔 뒤로 떨어진다.
# 가중치는 바로 밑 로브에서 옮기고, 팔 몫은 cape.arm(어깨 · 팔꿈치 · 단)만큼만 남긴다.
import json
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character_fit as cf  # noqa: E402

DIR = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
MANNEQUIN = os.environ.get("GRIM_MANNEQUIN_DIR", "C:/Dev/Grimoire-local/mannequin")
CFG = json.load(open(os.path.join(DIR, "fit.json"), encoding="utf-8"))
C = CFG["cape"]
ON = os.path.join(os.path.dirname(DIR), C["on"])
NAME = CFG["parts"][0]["name"]
ROWS, COLS = 34, 46

bpy.ops.wm.read_factory_settings(use_empty=True)
rig, body = cf.load_mannequin(os.path.join(MANNEQUIN, "SKM_Manny.fbx"))
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=os.path.join(ON, "parts", C["robe"] + ".fbx"), automatic_bone_orientation=False, ignore_leaf_bones=False, use_anim=False)
new = [o for o in bpy.data.objects if o not in before]
robe = next(o for o in new if o.type == "MESH")
bpy.context.view_layer.update()

# ───────── 로브 겉면(팔은 뺀다) ─────────
names = [g.name for g in robe.vertex_groups]
names += [m for m in ("upperarm_r", "spine_03") if m not in names]
mw = robe.matrix_world
verts = [mw @ v.co for v in robe.data.vertices]
rest = np.array(verts)
W = np.zeros((len(rest), len(names)))
for v in robe.data.vertices:
    for g in v.groups:
        W[v.index, g.group] = g.weight
cf.pose_from_fbx(rig, os.path.join(MANNEQUIN, "MM_Idle.fbx"), 0.1)
rw = rig.matrix_world
M = np.array([rw @ rig.pose.bones[m].matrix @ rig.data.bones[m].matrix_local.inverted() @ rw.inverted() if m in rig.pose.bones else np.eye(4) for m in names])


def skin(points, weights, inverse=False):
    """가중치대로 기준 자세 → 가만히(거꾸로면 가만히 → 기준 자세)"""
    m = np.einsum("vb,bij->vij", weights, M)
    if inverse:
        m = np.linalg.inv(m)
    return np.einsum("vij,vj->vi", m, np.concatenate([points, np.ones((len(points), 1))], 1))[:, :3]


W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
P = skin(rest, W)
verts = [Vector(p) for p in P]
region = [cf.region_of_bone(m) for m in names]
arm = W[:, [i for i, m in enumerate(names) if region[i].startswith("arm")]].sum(1)
far = W[:, [i for i, m in enumerate(names) if region[i].startswith("arm") and not m.endswith("_r")] + [i for i, m in enumerate(names) if m.startswith(("hand_", "thumb", "index", "middle", "ring", "pinky"))]].sum(1)
robe.data.calc_loop_triangles()
tris = np.array([t.vertices[:] for t in robe.data.loop_triangles])
keep = tris[far[tris].max(1) < 0.35]  # 왼팔과 손은 뺀다
tree = BVHTree.FromPolygons(verts, keep.tolist(), all_triangles=True)
torso = P[arm < 0.35]


def outer(origin, d):
    """축에서 바깥으로 쏜 선이 마지막으로 만나는 겉면까지의 거리"""
    far = start = 0.0
    while True:
        loc, _, _, dist = tree.ray_cast(origin + d * start, d)
        if loc is None:
            return far
        start += dist + 1e-4
        far = start


ease = lambda t: t * t * (3 - 2 * t)  # noqa: E731
z0, z1 = C["z"]
R = np.zeros((ROWS, COLS))
axis, dirs = [], []
for i in range(ROWS):
    t = i / (ROWS - 1)
    z = z0 + (z1 - z0) * t
    ring = torso[np.abs(torso[:, 2] - z) < 0.03]
    axis.append(Vector((0, float((ring[:, 1].min() + ring[:, 1].max()) / 2), z)))
    a0 = C["front"][0] + (C["front"][1] - C["front"][0]) * ease(min(t / 0.45, 1))
    a1 = C["back"][0] + (C["back"][1] - C["back"][0]) * t
    row = []
    for j in range(COLS):
        a = math.radians(a0 + (a1 - a0) * j / (COLS - 1))
        row.append((a, Vector((-math.cos(a), math.sin(a), 0))))
        R[i, j] = outer(axis[i], row[-1][1])
    dirs.append(row)
T = np.linspace(0, 1, ROWS)[:, None]
U = np.linspace(0, 1, COLS)[None]
tuck = C["tuck"] + C["tuck_back"] * ease(np.clip((U - 0.5) / 0.4, 0, 1))  # 이만큼은 어깨 케이프 속에 숨는다(등 쪽은 케이프가 더 길다)
pad = np.pad(R, 1, mode="edge")  # 격자점 사이의 소매 · 단추까지 덮는다
wide = np.max([pad[1 + a:ROWS + 1 + a, 1 + b:COLS + 1 + b] for a in (-1, 0, 1) for b in (-1, 0, 1)], 0)
out = ease(np.clip((T - tuck * 0.6) / (tuck * 0.8), 0, 1))
R += (wide - R) * ease(np.clip((T - tuck) / 0.14, 0, 1))
first = (tuck * ROWS).astype(int)
hang = R.copy()
for i in range(1, ROWS):  # 천은 넓은 곳에 걸려 그 아래로 곧게 떨어진다
    hang[i] = np.where(i > first[0], np.maximum(R[i], hang[i - 1] - 0.004), R[i])
for _ in range(3):
    hang[:, 1:-1] = (hang[:, :-2] + 2 * hang[:, 1:-1] + hang[:, 2:]) / 4
    hang[1:-1] = (hang[:-2] + 2 * hang[1:-1] + hang[2:]) / 4
A = np.array([[a for a, _ in row] for row in dirs])
bulge = np.exp(-((np.degrees(A) - 38) / 34) ** 2)  # 팔 뒤쪽이 가장 부푼다
pleat = (0.5 + 0.5 * np.sin(U * C["pleats"] * 2 * math.pi + 0.9 * np.sin(U * 9))) * np.clip(T - 0.08, 0, 1) ** 0.8
radius = np.maximum(hang, R) + out * C["gap"] - (1 - out) * 0.022 + C["flare"] * bulge * np.clip(T - 0.12, 0, 1) ** 1.2 + 0.034 * pleat
points = np.array([[axis[i] + dirs[i][j][1] * radius[i, j] for j in range(COLS)] for i in range(ROWS)])
points[:, :, 2] += 0.035 * np.clip(T - 0.7, 0, 1) / 0.3 * (0.5 - 0.5 * np.cos(U * 2 * math.pi))  # 단이 살짝 들린다
n_ = np.cross(np.gradient(points, axis=1), np.gradient(points, axis=0))
n_ /= np.linalg.norm(n_, axis=2, keepdims=True)
n_ *= np.sign((n_ * np.array([[d for _, d in row] for row in dirs])).sum(2, keepdims=True))
inner = points - n_ * 0.002  # 안감은 2 mm 안쪽 — 더 벌리면 팔을 들 때 두 층이 엇갈리고, 똑같은 자리면 스치는 빛에 그림자 얼룩이 는다

# ───────── 메시: 겉 · 안 ─────────
co = np.concatenate([points.reshape(-1, 3), inner.reshape(-1, 3)])
n = ROWS * COLS
at = lambda i, j, side: i * COLS + j + side * n  # noqa: E731
faces, uvs = [], []


def uv(i, j, side):
    return (0.01 + 0.48 * j / (COLS - 1) + 0.5 * side, 1 - 0.01 - 0.98 * i / (ROWS - 1))


def quad(a, b, c, d):
    faces.append([at(*q) for q in (a, b, c, d)])
    uvs.append([uv(*q) for q in (a, b, c, d)])


for i in range(ROWS - 1):
    for j in range(COLS - 1):
        quad((i, j, 0), (i + 1, j, 0), (i + 1, j + 1, 0), (i, j + 1, 0))
        quad((i, j, 1), (i, j + 1, 1), (i + 1, j + 1, 1), (i + 1, j, 1))
mesh = bpy.data.meshes.new(NAME)
mesh.from_pydata(co.tolist(), [], faces)
layer = mesh.uv_layers.new(name="UVMap")
for poly, u in zip(mesh.polygons, uvs):
    poly.use_smooth = True
    for li, c in zip(poly.loop_indices, u):
        layer.data[li].uv = c
cape = bpy.data.objects.new(NAME, mesh)
bpy.context.scene.collection.objects.link(cape)
mesh.flip_normals()
row, col = ROWS // 2, COLS // 2  # 겉면이 바깥을 보는지 — 어깨 속에 숨는 첫 줄은 기울어서 못 쓴다
assert mesh.polygons[(row * (COLS - 1) + col) * 2].normal.dot(dirs[row][col][1]) > 0.5

# ───────── 가중치: 밑에 있는 로브 ─────────
w = np.zeros((n, len(names)))
for k, p in enumerate(points.reshape(-1, 3)):
    loc, _, f, _ = tree.find_nearest(Vector(p))
    tri = keep[f]
    b = cf.barycentric(np.array(loc), *(P[q] for q in tri))
    w[k] = (b[:, None] * W[tri]).sum(0)
w /= w.sum(1, keepdims=True)
limbs = [i for i in range(len(names)) if region[i].startswith("arm")]
z = points.reshape(-1, 3)[:, 2]
share = np.interp(z, [z1, *C["arm_z"][::-1]], C["arm"][::-1])[:, None]  # 어깨 · 팔꿈치 높이 · 단
body_bone = names.index("spine_03")
kept = w[:, limbs] * share
w[:, body_bone] += (w[:, limbs] - kept).sum(1)
w[:, limbs] = kept
w[:, names.index("upperarm_r")] = w[:, limbs].sum(1)  # 팔은 위팔 뼈 하나만 — 천이 손목을 따라 비틀리지 않게
w[:, [i for i in limbs if names[i] != "upperarm_r"]] = 0
grid = w.reshape(ROWS, COLS, -1)
for _ in range(14):
    g = np.pad(grid, ((1, 1), (1, 1), (0, 0)), mode="edge")
    grid = (g[:-2, 1:-1] + g[2:, 1:-1] + g[1:-1, :-2] + g[1:-1, 2:]) / 4
w = grid.reshape(n, -1)
w[np.arange(n)[:, None], np.argsort(-w, 1)[:, 8:]] = 0
w[w < 0.004] = 0
w /= w.sum(1, keepdims=True)
back = np.concatenate([skin(points.reshape(-1, 3), w, True), skin(inner.reshape(-1, 3), w, True)])
for v, p in zip(mesh.vertices, back):
    v.co = p
for pb in rig.pose.bones:
    pb.matrix_basis.identity()
bpy.context.view_layer.update()
for q, m in enumerate(names):
    ids = np.nonzero(w[:, q])[0]
    if len(ids):
        group = cape.vertex_groups.new(name=m)
        for k in ids:
            group.add([int(k), int(k) + n], float(w[k, q]), "REPLACE")

# ───────── 그림: 왼쪽 절반 = 겉, 오른쪽 절반 = 안감 ─────────
S = 1024
rng = np.random.default_rng(7)


def noise(cells, octaves=3):
    total = np.zeros((S, S))
    for o in range(octaves):
        k = cells * 2 ** o
        g = rng.random((k + 1, k + 1))
        x = np.linspace(0, k, S, endpoint=False)
        i0 = x.astype(int)
        f = ease(x - i0)
        top = g[i0][:, i0] * (1 - f) + g[i0][:, i0 + 1] * f
        low = g[i0 + 1][:, i0] * (1 - f) + g[i0 + 1][:, i0 + 1] * f
        total += (top * (1 - f[:, None]) + low * f[:, None]) / 2 ** o
    return total / total.mean()


info = json.load(open(os.path.join(ON, "textures", "parts.json"), encoding="utf-8"))
src = bpy.data.images.load(os.path.join(ON, "textures", f"T_{info['textures']}_D.png"))
px = np.array(src.pixels[:]).reshape(-1, 4)[:, :3]
robe_px = px[(px[:, 2] > px[:, 0] * 1.12) & (px.max(1) > 0.12) & (px.max(1) < 0.45)]
lining_px = px[(px[:, 0] > 0.45) & (px[:, 0] > px[:, 2] * 3) & (px[:, 1] > px[:, 0] * 0.35) & (px[:, 1] < px[:, 0] * 0.65)]
cloth, lining = np.median(robe_px, 0), np.median(lining_px, 0)
gold = np.array([0.50, 0.34, 0.16])
print("CAPE 색", cloth.round(3), lining.round(3), len(robe_px), len(lining_px))
x, y = np.meshgrid(np.linspace(0, 1, S, endpoint=False), np.linspace(0, 1, S, endpoint=False))  # y 0 = 아래(단)
weave = 1 + 0.05 * np.sin(x * S * math.pi / 2) * np.sin(y * S * math.pi / 2)
shade = (0.72 + 0.28 * noise(5)) * (0.9 + 0.1 * noise(60, 2)) * weave
color = np.where((x < 0.5)[..., None], cloth, lining) * shade[..., None]
color *= (0.86 + 0.14 * np.clip(y * 5, 0, 1))[..., None]  # 단에 묻은 때
u = (x % 0.5) / 0.5
band = (x < 0.5) & (u < C.get("band", 0.12))  # 앞 가장자리는 안감을 접어 보인다
color[band] = (lining * shade[..., None])[band]
ink = np.zeros((S, S))
for line in (0.012, 0.088):
    ink = np.maximum(ink, np.clip(1.6 - np.abs(y - line) * S / 1.6, 0, 1))
ink = np.maximum(ink, np.clip(1.6 - np.abs(u - C.get("band", 0.12) - 0.01) * S / 3.2, 0, 1) * (np.sin(y * 260) > -0.4))
for k in range(9):  # 단의 별 무늬(설정화)
    dx, dy = (u - (0.18 + k * 0.095)) * 0.5, y - 0.05
    r, a = np.hypot(dx, dy), np.arctan2(dy, dx)
    star = (np.abs(np.sin(a * 4)) * r < 0.0012) & (r < 0.013 + 0.012 * (np.abs(np.cos(a * 2)) > 0.9))
    ink = np.maximum(ink, star * 0.9)
ink *= (x < 0.5) & ~band
ink *= 0.35 + 0.5 * np.clip(noise(40, 2) - 0.6, 0, 1)
color = color * (1 - ink[..., None]) + gold * ink[..., None]
rough = np.full((S, S), 0.86) - 0.18 * ink
os.makedirs(os.path.join(DIR, "textures"), exist_ok=True)


def save(kind, rgb):
    im = bpy.data.images.new(f"T_{CFG['asset']}_{kind}", S, S)
    im.pixels = np.concatenate([np.clip(rgb, 0, 1), np.ones((S, S, 1))], 2).astype(np.float32).ravel()
    im.filepath_raw = os.path.join(DIR, "textures", im.name + ".png")
    im.file_format = "PNG"
    im.save()
    return im


base = save("D", color)
save("RM", np.stack([np.ones((S, S)), rough, np.zeros((S, S))], 2))
json.dump({"textures": CFG["asset"], "parts": {NAME: {}}}, open(os.path.join(DIR, "textures", "parts.json"), "w", encoding="utf-8"), indent=1)
mat = bpy.data.materials.new(f"MI_{NAME}")
mat.use_nodes = True
tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
tex.image = base
mat.node_tree.links.new(tex.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
mat.node_tree.nodes.active = tex
mesh.materials.append(mat)

cf.bind([cape], rig)
cf.export_parts([cape], rig, os.path.join(DIR, "parts"))
if "--no-render" not in sys.argv:
    shown = []
    for o in new:
        if o.type == "ARMATURE":
            bpy.data.objects.remove(o)
    bpy.ops.object.select_all(action="DESELECT")
    tex_of = {}
    for part in [p["name"] for p in json.load(open(os.path.join(ON, "fit.json"), encoding="utf-8"))["parts"]]:
        if part == C["robe"]:
            o = robe
        else:
            had = set(bpy.data.objects)
            bpy.ops.import_scene.fbx(filepath=os.path.join(ON, "parts", part + ".fbx"), automatic_bone_orientation=False, ignore_leaf_bones=False, use_anim=False)
            extra = [q for q in bpy.data.objects if q not in had]
            o = next(q for q in extra if q.type == "MESH")
            o["arm"] = 0
            bpy.context.view_layer.update()
            for q in extra:
                if q.type == "ARMATURE":
                    shown.append(q)
        m = bpy.data.materials.new("look")
        m.use_nodes = True
        node = m.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = src
        m.node_tree.links.new(node.outputs[0], m.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
        m.node_tree.nodes.active = node
        o.data.materials.clear()
        o.data.materials.append(m)
        o.modifiers.clear()
        o.parent = rig
        o.matrix_parent_inverse.identity()
        o.matrix_basis.identity()
        o.modifiers.new("Armature", "ARMATURE").object = rig
    for q in shown:
        bpy.data.objects.remove(q)
    cam = cf.make_camera()
    bpy.context.scene.display.shading.show_backface_culling = True  # 게임 재질처럼 한쪽 면만
    body.hide_render = True
    os.makedirs(os.path.join(DIR, "render"), exist_ok=True)
    for pose, anim, frac in (("idle", "MM_Idle", 0.1), ("run1", "MF_Unarmed_Jog_Fwd", 0.1), ("cast", "MM_Attack_01", 0.4)):
        cf.pose_from_fbx(rig, os.path.join(MANNEQUIN, anim + ".fbx"), frac)
        for angle in (0, -45, -90, -140, 180):  # 망토가 있는 본인 오른쪽
            cf.shoot(cam, os.path.join(DIR, "render", f"{pose}_{-angle}.png"), angle)
print("CAPE_DONE", NAME, len(mesh.polygons) * 2, "삼각형")
