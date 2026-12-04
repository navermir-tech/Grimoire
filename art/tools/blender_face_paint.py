# 얼굴 다시 칠하기 — 온몸이 텍스처 한 장을 나눠 써서 흐린 얼굴에, 정면에서 그린 또렷한 그림을 투영한다(Tripo 를 쓰지 않는다).
#   1) blender -b --factory-startup -P art/tools/blender_face_paint.py -- art/characters/face-maren shot   → views/face.png(지금 얼굴, 빛 없이)
#   2) 그 그림을 GPT 로 같은 자리에 또렷하게 다시 그려 views/painted.png 로 둔다
#   3) 같은 명령을 bake 로 → parts/ · textures/(왼쪽 반 = 원래 텍스처, 오른쪽 반 = 얼굴)
# 먼저 fit.json 의 face.on 폴더를 blender_fit_to_mannequin.py 로 맞춰 둔다.
import json
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character_fit as cf  # noqa: E402

DIR, STEP = sys.argv[sys.argv.index("--") + 1:][:2]
DIR = os.path.abspath(DIR)
CFG = json.load(open(os.path.join(DIR, "fit.json"), encoding="utf-8"))
F = CFG["face"]
ON = os.path.join(os.path.dirname(DIR), F["on"])
MANNEQUIN = os.environ.get("GRIM_MANNEQUIN_DIR", "C:/Dev/Grimoire-local/mannequin")
SIZE = 1024

bpy.ops.wm.read_factory_settings(use_empty=True)
rig, body = cf.load_mannequin(os.path.join(MANNEQUIN, "SKM_Manny.fbx"))
before = set(bpy.data.objects)
bpy.ops.import_scene.fbx(filepath=os.path.join(ON, "parts", F["part"] + ".fbx"), automatic_bone_orientation=False, ignore_leaf_bones=False, use_anim=False)
new = [o for o in bpy.data.objects if o not in before]
head = next(o for o in new if o.type == "MESH")
bpy.context.view_layer.update()
mesh = head.data
world = head.matrix_world.copy()
head.parent = None
head.modifiers.clear()
head.matrix_world = Matrix()
mesh.transform(world)
mesh.update()
for o in new:
    if o is not head:
        bpy.data.objects.remove(o)

info = json.load(open(os.path.join(ON, "textures", "parts.json"), encoding="utf-8"))


def pixels(kind):
    im = bpy.data.images.load(os.path.join(ON, "textures", f"T_{info['textures']}_{kind}.png"))
    return im, np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)


base, px = pixels("D")
H = px.shape[0]

# ───────── 얼굴 면 고르기: 살색이거나, 눈 · 눈썹 자리에 있으면서 살 겉면에 붙은 면 ─────────
n = len(mesh.polygons)
P = np.array([v.co for v in mesh.vertices])
uv = np.array([d.uv for d in mesh.uv_layers.active.data])
tri = np.array([p.vertices[:] for p in mesh.polygons])
loops = np.array([p.loop_indices[:] for p in mesh.polygons])
C, N = P[tri].mean(1), np.array([p.normal for p in mesh.polygons])
col = 0
for w in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
    at = (uv[loops] * np.array(w)[None, :, None]).sum(1)
    col = col + px[(at[:, 1] % 1 * (H - 1)).astype(int), (at[:, 0] % 1 * (H - 1)).astype(int), :3] / 4
x0 = F["center"][0]
front = -N[:, 1] > F["normal"]
inside = (np.abs(C[:, 0] - x0) < F["skin_x"]) & (C[:, 2] > F["skin_z"][0]) & (C[:, 2] < F["skin_z"][1])
skin = front & inside & (col[:, 0] > 0.5) & (col[:, 0] > col[:, 2] * 1.2)
eyes = (C[:, 2] > F["eyes"][0]) & (C[:, 2] < F["eyes"][1]) & (np.abs(C[:, 0] - x0) < F["eyes"][2]) & (C[:, 1] < 0)
S = C[skin]
for k in np.nonzero(eyes & ~skin)[0]:  # 곁의 살 겉면보다 앞으로 나온 것은 머리카락
    d = np.hypot(S[:, 0] - C[k, 0], S[:, 2] - C[k, 2])
    near = np.argsort(d)[:10]
    if abs(C[k, 1] - np.median(S[near, 1])) < F["depth"] and -N[k, 1] > 0:
        skin[k] = True
half = F["size"] * 0.48
skin &= (np.abs(P[tri][:, :, 0] - x0).max(1) < half) & (np.abs(P[tri][:, :, 2] - F["center"][1]).max(1) < half)
print("FACE 면", int(skin.sum()), "/", n)

if STEP == "shot":
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not skin[f.index]], context="FACES")
    bm.to_mesh(mesh)
    mat = bpy.data.materials.new("m")
    mat.use_nodes = True
    t = mat.node_tree.nodes.new("ShaderNodeTexImage")
    t.image = base
    mat.node_tree.nodes.active = t
    mesh.materials.clear()
    mesh.materials.append(mat)
    body.hide_render = True
    cam = cf.make_camera(SIZE)
    s = bpy.context.scene
    s.render.resolution_x = s.render.resolution_y = SIZE
    s.display.shading.light = "FLAT"
    s.view_settings.view_transform = "Standard"
    os.makedirs(os.path.join(DIR, "views"), exist_ok=True)
    print("FACE 보임", [(o.name, o.type, [round(v, 2) for v in o.dimensions]) for o in bpy.context.scene.objects if not o.hide_render])
    cf.shoot(cam, os.path.join(DIR, "views", "face.png"), 0, (x0, 0, F["center"][1]), F["size"])
    sys.exit()

# ───────── 얼굴 칸: 그린 그림을 쓰되 가장자리에서는 원래 얼굴로 돌아간다(머리카락 · 목과 이어지게) ─────────


def load(name):
    im = bpy.data.images.load(os.path.join(DIR, "views", name))
    a = np.array(im.pixels[:], dtype=np.float32).reshape(im.size[1], im.size[0], 4)
    y, x = (np.linspace(0, s - 1, H) for s in a.shape[:2])
    yi, xi = np.minimum(y.astype(int), a.shape[0] - 2), np.minimum(x.astype(int), a.shape[1] - 2)
    fy, fx = (y - yi)[:, None, None], (x - xi)[None, :, None]
    rows = a[yi] * (1 - fy) + a[yi + 1] * fy
    return rows[:, xi] * (1 - fx) + rows[:, xi + 1] * fx


old, painted = load("face.png")[:, :, :3], load("painted.png")[:, :, :3]
size = F["size"]
plane = np.stack([(P[:, 0] - x0) / size + 0.5, (P[:, 2] - F["center"][1]) / size + 0.5], 1)


def blur(a, r):
    for axis in (0, 1):
        c = np.cumsum(np.pad(a, [(r + 1, r) if k == axis else (0, 0) for k in range(a.ndim)], mode="edge"), axis)
        lo, hi = np.arange(H), np.arange(H) + 2 * r + 1
        a = (np.take(c, hi, axis) - np.take(c, lo, axis)) / (2 * r + 1)
    return a


cover = old.max(2) > 0.05
real = (painted[:, :, 0] - painted[:, :, 2] > 0.1) | (np.hypot(*(np.mgrid[0:H, 0:H] / (H - 1) - 0.5)) < 0.2)  # 회색 바탕이 아닌 곳(눈 흰자는 가운데라 남는다)
for r in (12, 40, 120, 300):  # 바탕은 가까운 살색으로 메운다
    w = blur(real.astype(np.float64)[..., None], r)
    near = blur((painted * real[..., None]).astype(np.float64), r) / np.maximum(w, 1e-6)
    take = ~real & (w[..., 0] > 0.02)
    painted = np.where(take[..., None], near, painted)
    real |= take

# 얼굴 타원 안쪽만: 가운데(눈 · 코 · 입 · 뺨)는 다 덮고 이마 선 · 귀 앞 · 턱 밑에서 사라진다
yy, xx = np.mgrid[0:H, 0:H] / (H - 1)
ex, ez, rx, rz = F["oval"]
d = np.hypot((xx - 0.5 - (ex - x0) / size) * size / rx, (yy - 0.5 - (ez - F["center"][1]) / size) * size / rz)
mask = np.clip((1 - d) / F["fade"], 0, 1)
mask = (mask * mask * (3 - 2 * mask))[..., None]
low = blur(np.where(cover[..., None], old, painted).astype(np.float64), 60)
tone = low / np.maximum(blur(painted.astype(np.float64), 60), 0.05)
tone = 1 + (np.clip(tone, 0.8, 1.2) - 1) * F.get("tone", 0.6)  # 색의 큰 흐름은 원래 목 · 귀에 맞춘다
face = np.where(cover[..., None], old, painted) * (1 - mask) + np.clip(painted * tone, 0, 1) * mask

rough = np.full((H, H), 0.6)
for x, z, w, h, r in F["gloss"]:  # 눈 · 입술은 조금 젖어 보인다
    q = np.hypot((xx - 0.5 - (x - x0) / size) * size / w, (yy - 0.5 - (z - F["center"][1]) / size) * size / h)
    rough = np.where(q < 1, r + (rough - r) * np.clip((q - 0.7) / 0.3, 0, 1), rough)

left = px[:, :, :3].copy()
_, rm = pixels("RM")
_, nm = pixels("N")
rm, nm = rm[:, :, :3].copy(), nm[:, :, :3].copy()
if "strands" in CFG:  # 머리카락 결
    import character_strands
    hair = ~skin & (col.max(1) < 0.45)
    h, on = character_strands.make(P, tri[hair], uv[loops[hair]], H, CFG["strands"]["length"])
    v = (h - 0.5)[..., None] * on[..., None]
    left = np.clip(left * (1 + 2 * CFG["strands"]["color"] * v), 0, 1)
    lo_, hi_ = CFG["strands"]["rough"]
    rm[:, :, 1] = np.where(on, hi_ + (lo_ - hi_) * h, rm[:, :, 1])
os.makedirs(os.path.join(DIR, "textures"), exist_ok=True)


def save(kind, a, b):
    im = bpy.data.images.new(f"T_{CFG['asset']}_{kind}", H * 2, H)
    both = np.concatenate([a, b], 1)
    im.pixels = np.concatenate([np.clip(both, 0, 1), np.ones((H, H * 2, 1))], 2).astype(np.float32).ravel()
    im.filepath_raw = os.path.join(DIR, "textures", im.name + ".png")
    im.file_format = "PNG"
    im.save()
    return im


image = save("D", left, face)
save("N", nm, np.broadcast_to(np.array([0.5, 0.5, 1.0]), (H, H, 3)))
save("RM", rm, np.stack([np.ones((H, H)), rough, np.zeros((H, H))], 2))
json.dump({"textures": CFG["asset"], "parts": {F["part"]: {}}}, open(os.path.join(DIR, "textures", "parts.json"), "w", encoding="utf-8"), indent=1)

out = uv * [0.5, 1]
at = loops[skin].ravel()
out[at] = plane[tri[skin].ravel()] * [0.5, 1] + [0.5, 0]
for i, c in enumerate(out):
    mesh.uv_layers.active.data[i].uv = c
mat = bpy.data.materials.new(f"MI_{F['part']}")
mat.use_nodes = True
t = mat.node_tree.nodes.new("ShaderNodeTexImage")
t.image = image
mat.node_tree.links.new(t.outputs[0], mat.node_tree.nodes["Principled BSDF"].inputs["Base Color"])
mat.node_tree.nodes.active = t
mesh.materials.clear()
mesh.materials.append(mat)
cf.bind([head], rig)
cf.export_parts([head], rig, os.path.join(DIR, "parts"))
cam = cf.make_camera(SIZE)
bpy.context.scene.render.resolution_x = SIZE
body.hide_render = True
os.makedirs(os.path.join(DIR, "render"), exist_ok=True)
for a in (0, 35, -35, 80):
    cf.shoot(cam, os.path.join(DIR, "render", f"face_{a}.png"), a, (0, 0, 1.69), 0.36)
print("FACE_DONE", len(mesh.polygons))
