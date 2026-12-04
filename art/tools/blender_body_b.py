# 체형 B: 체형 A 로 다 만든 조각(몸 · 얼굴 · 머리 모양 · 옷)을 한꺼번에 변형해 어깨가 좁은 몸으로 옮긴다 — 새 모델 · 새 그림 없이.
#
#   blender -b --factory-startup -P art/tools/blender_body_b.py -- art/characters/body-b [--no-export] [--no-render] [--twins(체형 A 도 함께 찍기)] [--bare(옷 없이 찍기)]
#
# 읽는 것: <폴더>/fit.json(변형 값), 체형 A 조각 FBX(art/characters/*/parts), 마네킹 FBX 둘(저장소 밖 — blender_fit_to_mannequin.py 와 같다)
# 쓰는 것: <폴더>/parts/*.fbx(재질 이름은 A 그대로 — 언리얼에서 A 의 재질을 같이 쓴다) · <폴더>/render/*.png
#
# 방법: ① 마네킹 A 자세에서 몸통 폭 · 팔다리 굵기를 자리의 함수로 줄인다 — 겹친 옷이 모두 같은 함수로 움직이니 안팎이 뒤집히지 않는다.
#       ② 뼈마다 A 의 기준 자세 → B 의 기준 자세로 옮기는 변환을 가중치로 섞는다.
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character_fit as cf  # noqa: E402

DIR = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
FLAGS = sys.argv[sys.argv.index("--") + 2:]
ROOT = os.path.dirname(DIR)
MANNEQUIN = os.environ.get("GRIM_MANNEQUIN_DIR", "C:/Dev/Grimoire-local/mannequin")
CFG = json.load(open(os.path.join(DIR, "fit.json"), encoding="utf-8"))


def load_part(path):
    """(세계 좌표 메시, 점 × 뼈 가중치, 뼈 이름)"""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False, ignore_leaf_bones=False, use_anim=False)
    new = [o for o in bpy.data.objects if o not in before]
    mesh = next(o for o in new if o.type == "MESH")
    world = mesh.matrix_world.copy()
    mesh.parent = None
    mesh.modifiers.clear()
    mesh.data.transform(world)
    mesh.matrix_world = Matrix.Identity(4)
    for o in new:
        if o is not mesh:
            bpy.data.objects.remove(o)
    names = [g.name for g in mesh.vertex_groups]
    w = np.zeros((len(mesh.data.vertices), len(names)))
    for v in mesh.data.vertices:
        for g in v.groups:
            w[v.index, g.group] = g.weight
    return mesh, w / np.maximum(w.sum(1, keepdims=True), 1e-6), names


def rest(rig):
    return {b.name: np.array(rig.matrix_world @ b.matrix_local) for b in rig.data.bones}


def slim_limb(p, joints, factor):
    """팔다리: 가장 가까운 뼈 선 쪽으로 당긴다"""
    best, near = None, None
    for a, b in zip(joints, joints[1:]):
        ab = b - a
        t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
        q = a + t[:, None] * ab
        d = np.linalg.norm(p - q, axis=1)
        if best is None:
            best, near = d, q
        else:
            near = np.where((d < best)[:, None], q, near)
            best = np.minimum(best, d)
    return near + (p - near) * factor


def reshape(p, w, names, at):
    region = np.array([cf.REGIONS.index(cf.region_of_bone(n)) for n in names])
    share = np.stack([w[:, region == r].sum(1) for r in range(len(cf.REGIONS))], 1)
    t = CFG["trunk"]
    z = p[:, 2]
    f = {k: np.interp(z, t["z"], t[k]) for k in ("width", "depth", "axis")}
    trunk = p.copy()
    trunk[:, 0] *= f["width"]
    trunk[:, 1] = f["axis"] + (p[:, 1] - f["axis"]) * f["depth"]
    c = CFG["chest"]
    d = (np.abs(p[:, 0]) - c["center"][0]) ** 2 + (z - c["center"][2]) ** 2
    trunk[:, 1] -= c["out"] * np.exp(-d / c["radius"] ** 2) * np.clip(-p[:, 1] / 0.08, 0, 1)
    out = trunk * share[:, :1]
    for side in "lr":
        arm = slim_limb(p, [at[f"{b}_{side}"] for b in ("upperarm", "lowerarm", "hand")], CFG["arm"])
        hand = w[:, [i for i, n in enumerate(names) if n.startswith(("hand", "thumb", "index", "middle", "ring", "pinky")) and n.endswith(side)]].sum(1)
        hand = np.clip(hand / np.maximum(share[:, cf.REGIONS.index(f"arm_{side}")], 1e-6), 0, 1)[:, None]
        wrist = at[f"hand_{side}"]
        arm = arm * (1 - hand) + (wrist + (p - wrist) * CFG["hand"]) * hand
        leg = slim_limb(p, [at[f"{b}_{side}"] for b in ("thigh", "calf", "foot")], CFG["leg"])
        feet = np.clip((0.16 - z) / 0.08, 0, 1)[:, None]
        ankle = at[f"foot_{side}"] * np.array([1, 1, 0])  # 발바닥은 바닥에 둔다
        leg = leg * (1 - feet) + (ankle + (p - ankle) * np.array([CFG["foot"], CFG["foot"], 1])) * feet
        out += arm * share[:, [cf.REGIONS.index(f"arm_{side}")]] + leg * share[:, [cf.REGIONS.index(f"leg_{side}")]]
    return out


def picture(mesh, figure):
    """확인 그림용 — 그 모델의 바탕색 그림을 끼운다"""
    tex = os.path.join(ROOT, figure, "textures")
    img = bpy.data.images.load(os.path.join(tex, next(f for f in os.listdir(tex) if f.endswith("_D.png"))), check_existing=True)
    for slot in mesh.material_slots:
        slot.material.use_nodes = True
        tree = slot.material.node_tree
        node = tree.nodes.new("ShaderNodeTexImage")
        node.image = img
        tree.nodes.active = node


bpy.ops.wm.read_factory_settings(use_empty=True)
rig_a, body_a = cf.load_mannequin(os.path.join(MANNEQUIN, "SKM_Manny.fbx"))
rig_a.name = "mannequin_a"  # 이름 「root」를 비운다 — 내보낼 뼈대의 이름이 곧 root 뼈 이름이다
a = rest(rig_a)
at = {n: m[:3, 3] for n, m in a.items()}
rig, body = cf.load_mannequin(os.path.join(MANNEQUIN, CFG["mannequin"] + ".fbx"))
b = rest(rig)
parts, twins = [], []
for figure, meshes in CFG["from"].items():
    for name in meshes:
        mesh, w, names = load_part(os.path.join(ROOT, figure, "parts", name + ".fbx"))
        picture(mesh, figure)
        if "--twins" in FLAGS:
            twins.append(mesh.copy())
            twins[-1].data = mesh.data.copy()
            bpy.context.scene.collection.objects.link(twins[-1])
        p = reshape(cf.coords(mesh), w, names, at)
        h = np.concatenate([p, np.ones((len(p), 1))], 1)
        out = np.zeros_like(p)
        for i, n in enumerate(names):
            if w[:, i].any():
                out += (h @ (b[n] @ np.linalg.inv(a[n])).T)[:, :3] * w[:, i:i + 1]
        mesh.data.vertices.foreach_set("co", out.astype(np.float32).ravel())
        mesh.data.update()
        mesh.name = mesh.data.name = CFG["rename"].get(name, name + CFG["suffix"])
        parts.append(mesh)
        print("PART_B", mesh.name, len(mesh.data.polygons), "평균 이동 cm", round(float(np.linalg.norm(out - cf.coords(twins[-1]), axis=1).mean() * 100), 2) if twins else "", [s.material.name for s in mesh.material_slots])
cf.bind(parts, rig)
if twins:
    cf.bind(twins, rig_a)
if "--no-export" not in FLAGS:
    cf.export_parts(parts, rig, os.path.join(DIR, "parts"))
if "--no-render" not in FLAGS:
    hair = [o for o in parts + twins if o.name.startswith(("Hair_Tied", "Hair_Wavy"))]  # 머리는 하나만
    hidden = [o for o in parts + twins if o.name.startswith("Body_")] + [body, body_a] + hair
    if "--bare" in FLAGS:
        hidden = [o for o in parts + twins if not o.name.startswith(("Body_", "Face_"))] + [body, body_a]
    for o in twins:
        o.hide_render = True
    out = os.path.join(DIR, "render", "bare" if "--bare" in FLAGS else "")
    cf.render_checks(rig, MANNEQUIN, out, hide=hidden)
    if twins:
        for o in parts:
            o.hide_render = True
        for o in twins:
            o.hide_render = o in hidden
        cf.render_checks(rig_a, MANNEQUIN, out + "/a", hide=hidden)
print("BODY_B_DONE", len(parts))
