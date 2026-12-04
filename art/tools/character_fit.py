# blender_fit_to_mannequin.py 의 일손 — 마네킹 읽기 · 부위 가중치 · 자세 옮기기 · 가중치 옮기기 · 조각 나누기 · 내보내기.
import json
import math
import os

import bmesh
import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

SEGMENTS = [  # 작은 뼈대: 이름, 시작 관절, 끝 관절, 부위
    ("pelvis", "pelvis", "waist", "trunk"), ("spine", "waist", "neck", "trunk"), ("neckb", "neck", "head", "trunk"), ("skull", "head", "top", "trunk"),
    ("clav_l", "chest_l", "shoulder_l", "trunk"), ("uarm_l", "shoulder_l", "elbow_l", "arm_l"), ("larm_l", "elbow_l", "wrist_l", "arm_l"), ("hand_l", "wrist_l", "fingers_l", "arm_l"),
    ("thigh_l", "hip_l", "knee_l", "leg_l"), ("calf_l", "knee_l", "ankle_l", "leg_l"), ("foot_l", "ankle_l", "toe_l", "leg_l"),
    ("clav_r", "chest_r", "shoulder_r", "trunk"), ("uarm_r", "shoulder_r", "elbow_r", "arm_r"), ("larm_r", "elbow_r", "wrist_r", "arm_r"), ("hand_r", "wrist_r", "fingers_r", "arm_r"),
    ("thigh_r", "hip_r", "knee_r", "leg_r"), ("calf_r", "knee_r", "ankle_r", "leg_r"), ("foot_r", "ankle_r", "toe_r", "leg_r"),
]
REGIONS = ["trunk", "arm_l", "arm_r", "leg_l", "leg_r"]


def region_of_bone(name):
    side = name[-2:] if name[-2:] in ("_l", "_r") else ""
    if name.startswith(("upperarm", "lowerarm", "hand", "thumb", "index", "middle", "ring", "pinky")):
        return "arm" + side
    if name.startswith(("thigh", "calf", "foot", "ball")):
        return "leg" + side
    return "trunk"


# ───────── 읽기 ─────────

def load_mannequin(path):
    """(뼈대, 몸 메시). FBX 의 root 뼈는 블렌더에서 뼈대 오브젝트 「root」가 된다 — 내보낼 때 그대로 root 뼈로 돌아간다."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False, ignore_leaf_bones=False, use_anim=False)
    new = [o for o in bpy.data.objects if o not in before]
    rig = next(o for o in new if o.type == "ARMATURE")
    body = next(o for o in new if o.type == "MESH")
    bpy.context.view_layer.update()
    return rig, body


def load_figure(path, triangles=None):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=path)
    new = [o for o in bpy.data.objects if o not in before]
    mesh = next(o for o in new if o.type == "MESH")
    world = mesh.matrix_world.copy()
    mesh.parent = None
    mesh.data.transform(world)
    mesh.matrix_world = Matrix.Identity(4)
    for o in new:
        if o is not mesh:
            bpy.data.objects.remove(o)
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1e-6)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.to_mesh(mesh.data)
    bm.free()
    if mesh.data.has_custom_normals:
        bpy.context.view_layer.objects.active = mesh
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    if triangles and len(mesh.data.polygons) > triangles:  # 나누기 전에 줄여야 조각 이음매가 맞는다
        bpy.context.view_layer.objects.active = mesh
        mod = mesh.modifiers.new("dec", "DECIMATE")
        mod.ratio = triangles / len(mesh.data.polygons)
        bpy.ops.object.modifier_apply(modifier="dec")
        bm = bmesh.new()
        bm.from_mesh(mesh.data)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.to_mesh(mesh.data)
        bm.free()
    mesh.data.shade_smooth()
    print(f"FIGURE verts {len(mesh.data.vertices)} tris {len(mesh.data.polygons)}")
    return mesh


def node_image(mesh, want):
    """재질의 그림: base · normal · rm"""
    tree = mesh.data.materials[0].node_tree
    bsdf = next(n for n in tree.nodes if n.type == "BSDF_PRINCIPLED")
    socket = {"base": "Base Color", "normal": "Normal", "rm": "Roughness"}[want]
    stack, seen = [bsdf.inputs[socket]], set()
    while stack:
        s = stack.pop()
        for link in s.links:
            n = link.from_node
            if n.type == "TEX_IMAGE":
                return n.image
            if n not in seen:
                seen.add(n)
                stack += list(n.inputs)
    return None


def base_color_image(mesh):
    img = node_image(mesh, "base")
    w, h = img.size
    a = np.empty(w * h * 4, dtype=np.float32)
    img.pixels.foreach_get(a)
    return a.reshape(h, w, 4)[:, :, :3]  # 행 0 = 아래(블렌더 UV 와 같은 방향), 0~1 sRGB


# ───────── 관절 ─────────

def full_joints(j):
    """왼쪽만 적은 관절 표에서 오른쪽 · 가운데 관절을 채운다."""
    out = {}
    for k, v in j.items():
        if k.endswith("_l"):
            out[k] = Vector(v)
            out[k[:-2] + "_r"] = Vector((-v[0], v[1], v[2]))
    for k, v in j.items():  # 손으로 적은 오른쪽이 있으면 그대로
        if not k.endswith("_l"):
            out[k] = Vector(v)
    return derive(out)


def derive(p):
    p.setdefault("pelvis", (p["hip_l"] + p["hip_r"]) / 2)
    p.setdefault("waist", p["pelvis"].lerp(p["neck"], 0.35))
    for s in "lr":
        c = p["pelvis"].lerp(p["neck"], 0.88)
        p.setdefault(f"chest_{s}", c.lerp(p[f"shoulder_{s}"], 0.12))
    return p


def mannequin_joints(rig):
    def b(name):
        return rig.matrix_world @ rig.data.bones[name].head_local
    p = {"neck": b("neck_01"), "head": b("head"), "top": b("head") + Vector((0, 0.012, 0.178))}
    for s in "lr":
        p[f"shoulder_{s}"] = b(f"upperarm_{s}")
        p[f"elbow_{s}"] = b(f"lowerarm_{s}")
        p[f"wrist_{s}"] = b(f"hand_{s}")
        p[f"fingers_{s}"] = b(f"middle_03_{s}").lerp(b(f"ring_03_{s}"), 0.4) + Vector((0, 0, -0.018))
        p[f"thumb_{s}"] = b(f"thumb_03_{s}")
        p[f"hip_{s}"] = b(f"thigh_{s}")
        p[f"knee_{s}"] = b(f"calf_{s}")
        p[f"ankle_{s}"] = b(f"foot_{s}")
        p[f"toe_{s}"] = b(f"ball_{s}")
    return derive(p)


# ───────── 부위 가중치 ─────────

def neighbors(mesh):
    """점 이웃(에지) 배열 — 매끈하게 하기용"""
    e = np.empty(len(mesh.data.edges) * 2, dtype=np.int64)
    mesh.data.edges.foreach_get("vertices", e)
    return e.reshape(-1, 2)


def smooth(values, edges, rounds, keep=0.5):
    n = len(values)
    deg = np.bincount(edges.ravel(), minlength=n).astype(np.float64)
    deg[deg == 0] = 1
    for _ in range(rounds):
        acc = np.zeros_like(values)
        np.add.at(acc, edges[:, 0], values[edges[:, 1]])
        np.add.at(acc, edges[:, 1], values[edges[:, 0]])
        values = values * keep + acc / deg[:, None] * (1 - keep)
    return values


def coords(mesh):
    a = np.empty(len(mesh.data.vertices) * 3, dtype=np.float32)
    mesh.data.vertices.foreach_get("co", a)
    return a.reshape(-1, 3).astype(np.float64)


def region_weights(mesh, joints, cfg):
    """점 × 작은 뼈 가중치(뼈 열). 모델 자세에서 한 번만 계산한다."""
    arm = bpy.data.armatures.new("src")
    obj = bpy.data.objects.new("src", arm)
    bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.objects.active = obj
    obj.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    for name, a, b, _ in SEGMENTS:
        bone = arm.edit_bones.new(name)
        bone.head, bone.tail = joints[a], joints[b]
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.ops.object.select_all(action="DESELECT")
    # 뼈 열은 큰 축척에서 안정적이다 → 잠깐 10배
    mesh.scale = obj.scale = (10, 10, 10)
    mesh.select_set(True)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    names = [s[0] for s in SEGMENTS]
    w = np.zeros((len(mesh.data.vertices), len(names)))
    index = {g.index: names.index(g.name) for g in mesh.vertex_groups}
    for v in mesh.data.vertices:
        for g in v.groups:
            w[v.index, index[g.group]] = g.weight
    mesh.parent = None
    mesh.modifiers.clear()
    mesh.vertex_groups.clear()
    mesh.data.transform(Matrix.Scale(0.1, 4))
    mesh.matrix_world = Matrix.Identity(4)
    bpy.data.objects.remove(obj)
    empty = w.sum(1) < 1e-4
    print(f"HEAT 가중치 없는 점 {int(empty.sum())} / {len(w)}")
    if empty.any():  # 떨어진 조각 · 실패한 점 → 가장 가까운 뼈
        p = coords(mesh)[empty]
        d = np.stack([seg_distance(p, np.array(joints[a]), np.array(joints[b])) for _, a, b, _ in SEGMENTS], 1)
        best = np.zeros_like(d)
        best[np.arange(len(d)), d.argmin(1)] = 1
        w[empty] = best
    w /= w.sum(1, keepdims=True)
    w = smooth(w, neighbors(mesh), cfg.get("region_smooth", 6))
    if "skirt" in cfg:  # 긴 치마: 좌우 다리를 부드럽게 섞어 통째로 옮긴다(가랑이에서 찢어지지 않게)
        p = coords(mesh)
        a, left = skirt_share(p, cfg["skirt"])
        knee = np.clip((joints["knee_l"].z + 0.06 - p[:, 2]) / 0.12, 0, 1)
        cloth = np.zeros_like(w)
        for side, share in (("l", left), ("r", 1 - left)):
            cloth[:, names.index(f"thigh_{side}")] = share * (1 - knee)
            cloth[:, names.index(f"calf_{side}")] = share * knee
        w = w * (1 - a[:, None]) + cloth * a[:, None]
    return w


def where_env(p):
    """fit.json 의 자리 식에서 쓰는 이름: x = |x|, sx = 부호 있는 x, y, z"""
    return {"x": np.abs(p[:, 0]), "sx": p[:, 0], "y": p[:, 1], "z": p[:, 2], "abs": np.abs}


def iron(mesh, rules):
    """옷의 접힌 자리 · 구멍처럼 보이는 턱을 둘레에 맞춰 편다(모델 자세에서). rules = [{"where": 자리 식, "rounds": 횟수}]"""
    p = coords(mesh)
    edges = neighbors(mesh)
    for rule in rules:
        inside = eval(rule["where"], {"__builtins__": {}}, where_env(p)).astype(bool)
        for _ in range(rule.get("rounds", 200)):
            p[inside] = smooth(p, edges, 1, 0.2)[inside]
        print(f"IRON 점 {int(inside.sum())}")
    mesh.data.vertices.foreach_set("co", p.astype(np.float32).ravel())
    mesh.data.update()


def hang_share(p, rule):
    """넓은 소매 끝이 팔을 따라 몸속으로 돌지 않고 아래로 늘어지게, 몸통이 붙드는 몫. line = 팔 가운데 선(x0, z0, 기울기), drop = [시작, 끝] 선 아래 거리"""
    env = where_env(p)
    below = rule["line"][1] - (env["x"] - rule["line"][0]) * rule["line"][2] - p[:, 2]
    inside = eval(rule["where"], {"__builtins__": {}}, env).astype(np.float64)
    a, b = rule["drop"]
    return inside * np.clip((below - a) / (b - a), 0, 1) * rule["share"]


def skirt_share(p, rule):
    """(치마인 정도, 왼다리 몫). fit.json 의 skirt: where = 자리 식(x 는 |x|, sx 는 부호 있는 x), z = [시작, 다 치마가 되는 높이], width = 좌우를 섞는 반너비"""
    inside = eval(rule["where"], {"__builtins__": {}}, where_env(p)).astype(np.float64)
    top, full = rule["z"]
    t = np.clip((p[:, 0] / rule["width"] + 1) / 2, 0, 1)
    return inside * np.clip((top - p[:, 2]) / (top - full), 0, 1), t * t * (3 - 2 * t)


def seg_distance(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * ab), axis=1)


# ───────── 자세 옮기기 ─────────

def frame(direction, hint):
    z = direction.normalized()
    x = hint - z * hint.dot(z)
    x.normalize()
    y = z.cross(x)
    return Matrix((x, y, z)).transposed()


def warp(mesh, src, dst, w, cfg):
    """뼈마다 관절 → 관절 변환(회전 · 길이 · 굵기)을 섞어 마네킹 기준 자세로."""
    girth = cfg.get("girth", {})
    base = girth.get("base") or (dst["neck"] - dst["pelvis"]).length / (src["neck"] - src["pelvis"]).length
    p = coords(mesh)
    out = np.zeros_like(p)
    for i, (name, a, b, _) in enumerate(SEGMENTS):
        sd, dd = src[b] - src[a], dst[b] - dst[a]
        side = name[-2:]
        hint_s = hint_d = Vector((0, -1, 0))
        if name.startswith("hand") and f"thumb{side}" in src:
            hint_s, hint_d = src[f"thumb{side}"] - src[a], dst[f"thumb{side}"] - dst[a]
        if name.startswith("foot"):
            hint_s = hint_d = Vector((0, 0, 1))
        if name in ("pelvis", "spine", "neckb", "skull") or name.startswith("clav"):
            rot = np.eye(3)  # 몸통은 돌리지 않는다(세로 · 가로 길이만)
            g = girth.get(name.split("_")[0], 1.0) * base
            if name.startswith("clav"):
                scale = np.diag([abs(dd.x / sd.x), g, g])
            else:
                scale = np.diag([g, g, dd.z / sd.z])
            m = rot @ scale
        else:
            g = girth.get(name.split("_")[0], 1.0) * base
            fs, fd = np.array(frame(sd, hint_s)), np.array(frame(dd, hint_d))
            axial = dd.length / sd.length
            if name.startswith(("foot", "hand")):
                axial = g  # 손 · 발은 늘이지 않는다
            m = fd @ np.diag([g, g, axial]) @ fs.T
        q = (p - np.array(src[a])) @ m.T + np.array(dst[a])
        out += q * w[:, i:i + 1]
    mesh.data.vertices.foreach_set("co", out.astype(np.float32).ravel())
    mesh.data.update()
    print(f"WARP 배율 {base:.3f} 범위 {out.min(0).round(3)} {out.max(0).round(3)}")


def place(mesh, cfg, root):
    """크기 · 자리만 맞추기. "on" 이 있으면 그 모델(head-a) 자리에 얹은 뒤 그 모델의 place 를 잇는다."""
    p = coords(mesh)
    over = cfg["place"].get("on")
    reach = cfg["place"].get("reach")  # 이마 앞으로 이만큼 넘게 뜬 앞머리는 당겨 붙인다(머리 모델 단위)
    while cfg:
        c = cfg["place"]
        tube = c.get("neck")  # 목 아래로 퍼지는 어깨를 목 굵기로 오므린다(깃 안으로 들어가게)
        if tube:
            low = np.clip((tube["z"] - p[:, 2]) / 0.06, 0, 1)
            d = p[:, :2] - np.array(tube["center"])
            r = np.linalg.norm(d / np.array(tube["radius"]), axis=1)
            k = np.where(r > 1, 1 / np.maximum(r, 1e-6), 1.0)
            p[:, :2] = np.array(tube["center"]) + d * (1 + (k - 1) * low)[:, None]
        a = math.radians(c.get("pitch", 0))
        rot = np.array([[1, 0, 0], [0, math.cos(a), -math.sin(a)], [0, math.sin(a), math.cos(a)]])
        p = (p @ rot.T) * np.array(c["scale"]) + np.array(c["offset"])
        cfg = json.load(open(os.path.join(root, c["on"], "fit.json"), encoding="utf-8")) if "on" in c else None
        if over and cfg:
            p = push_out(mesh, p, os.path.join(root, over, "tripo", f"{over}_raw.glb"), c.get("gap", 0.012), cfg.get("skull"), reach)
            over = None
    mesh.data.vertices.foreach_set("co", p.astype(np.float32).ravel())
    mesh.data.update()
    print("PLACE", p.min(0).round(3), p.max(0).round(3))


def push_out(mesh, p, head_path, gap, skull, reach=None):
    """머리카락 점이 머리통 안에 있으면 머리 가운데에서 바깥으로 민다(귀는 빼고 잰다). 이웃 점도 함께 밀어 결을 지킨다."""
    head = load_figure(head_path, 12000)
    q = coords(head)
    ear = (np.abs(q[:, 0]) > skull["ear"][0]) & (q[:, 2] < skull["ear"][1]) & (q[:, 1] > -0.05)
    faces = [f.vertices[:] for f in head.data.polygons if not any(ear[v] for v in f.vertices)]
    tree = BVHTree.FromPolygons([Vector(v) for v in q], faces, all_triangles=True)
    bpy.data.objects.remove(head)
    center = np.array(skull["center"])
    d = p - center
    r = np.linalg.norm(d, axis=1)
    u = d / np.maximum(r, 1e-6)[:, None]
    need, pull = np.zeros(len(p)), np.zeros(len(p))
    for i in np.nonzero(p[:, 2] > skull["nape"])[0]:
        hit = tree.ray_cast(Vector(center), Vector(u[i]))
        if hit[0] is not None:
            need[i] = max(0.0, hit[3] + gap - r[i])
            if reach and u[i][1] < -0.45 and r[i] > hit[3] + reach:
                pull[i] = (r[i] - hit[3] - reach) * 0.8
    edges = neighbors(mesh)
    push = need[:, None]
    for _ in range(12):
        push = np.maximum(need[:, None], smooth(push, edges, 1))
    print(f"PUSH_OUT {int((need > 0).sum())} 점, 최대 {need.max():.3f}")
    pull = smooth(pull[:, None], edges, 4)
    print(f"PULL_IN {int((pull > 0.002).sum())} 점, 최대 {pull.max():.3f}")
    return p + u * (push - pull)


def head_weights(mesh, body, cfg):
    """머리 뼈 하나, 또는 목 높이에서 머리 → 목 → 등뼈로 이어지는 가중치(cfg neck_bones: [[뼈, 높이] …] 위에서 아래로)"""
    mesh.vertex_groups.clear()
    stops = cfg.get("neck_bones", [["head", 0.0]])
    groups = [mesh.vertex_groups.new(name=n) for n, _ in stops]
    z = coords(mesh)[:, 2]
    for i, h in enumerate(z):
        k = next((j for j, (_, t) in enumerate(stops) if h >= t), len(stops) - 1)
        if k == 0 or h < stops[-1][1]:
            groups[k].add([i], 1.0, "REPLACE")
            continue
        top, low = stops[k - 1][1], stops[k][1]
        t = (h - low) / (top - low)
        t = t * t * (3 - 2 * t)
        groups[k - 1].add([i], float(t), "REPLACE")
        groups[k].add([i], float(1 - t), "REPLACE")


# ───────── 가중치 옮기기 ─────────

def transfer_weights(mesh, body, w, cfg, skirt=None, hang=None):
    names = [g.name for g in body.vertex_groups]
    nv = len(body.data.vertices)
    bw = np.zeros((nv, len(names)))
    for v in body.data.vertices:
        for g in v.groups:
            bw[v.index, g.group] = g.weight
    bw /= np.maximum(bw.sum(1, keepdims=True), 1e-6)
    region = np.array([REGIONS.index(region_of_bone(n)) for n in names])
    mw = body.matrix_world
    verts = [mw @ v.co for v in body.data.vertices]
    body.data.calc_loop_triangles()
    tris = np.array([t.vertices[:] for t in body.data.loop_triangles])
    share = np.stack([bw[:, region == r].sum(1) for r in range(len(REGIONS))], 1)
    seg_region = np.array([REGIONS.index(s[3]) for s in SEGMENTS])
    mine = np.stack([w[:, seg_region == r].sum(1) for r in range(len(REGIONS))], 1)
    sharp = cfg.get("region_sharpness", 1.6)  # 섞이는 띠를 좁힌다
    mine = mine ** sharp
    mine /= mine.sum(1, keepdims=True)
    for rule in cfg.get("region_limits", []):  # 예: 자락이 한쪽 다리를 너무 따라가지 않게
        pass
    p = coords(mesh)
    out = np.zeros((len(p), len(names)))
    for r in range(len(REGIONS)):
        faces = tris[share[tris, r].mean(1) > 0.45]
        tree = BVHTree.FromPolygons(verts, faces.tolist(), all_triangles=True)
        for i in np.nonzero(mine[:, r] > 0.004)[0]:
            loc, _, f, _ = tree.find_nearest(Vector(p[i]))
            t = faces[f]
            bary = barycentric(np.array(loc), *(np.array(verts[k]) for k in t))
            out[i] += (bary[:, None] * bw[t]).sum(0) * mine[i, r]
    out /= out.sum(1, keepdims=True)
    edges = neighbors(mesh)
    out = smooth(out, edges, cfg.get("weight_smooth", 4))
    if hang is not None:
        pelvis = np.zeros_like(out)
        pelvis[:, names.index("pelvis")] = 1
        out = out * (1 - hang[:, None]) + pelvis * hang[:, None]
    if skirt is not None:  # 치마: 골반이 붙들고 두 다리가 조금씩 민다
        a, left, z = skirt
        rule = cfg["skirt"]
        down = np.clip((rule["z"][1] - z) / rule["z"][1], 0, 1)
        legs = rule.get("legs", 0.55) * np.clip(down * 2.2, 0, 1)
        calf = rule.get("calf", 0.35) * np.clip(down * 2 - 0.8, 0, 1)
        for bone in ("thigh_l", "thigh_r", "calf_l", "calf_r"):  # 마네킹 몸은 비틀기 뼈에만 실려 있어 본뼈 칸이 없다
            if bone not in names:
                names.append(bone)
        out = np.pad(out, ((0, 0), (0, len(names) - out.shape[1])))
        cloth = np.zeros_like(out)
        cloth[:, names.index("pelvis")] = 1 - legs
        for side, share in (("l", left), ("r", 1 - left)):
            cloth[:, names.index(f"thigh_{side}")] = legs * share * (1 - calf)
            cloth[:, names.index(f"calf_{side}")] = legs * share * calf
        out = out * (1 - a[:, None]) + cloth * a[:, None]
    order = np.argsort(-out, axis=1)
    out[np.arange(len(out))[:, None], order[:, 8:]] = 0  # 점마다 뼈 8개까지
    out[out < 0.004] = 0
    out /= out.sum(1, keepdims=True)
    mesh.vertex_groups.clear()
    groups = [mesh.vertex_groups.new(name=n) for n in names]
    for i, j in zip(*np.nonzero(out)):
        groups[j].add([int(i)], float(out[i, j]), "REPLACE")
    print("WEIGHTS", out.shape)


def barycentric(p, a, b, c):
    v0, v1, v2 = b - a, c - a, p - a
    d00, d01, d11, d20, d21 = v0 @ v0, v0 @ v1, v1 @ v1, v2 @ v0, v2 @ v1
    d = d00 * d11 - d01 * d01
    if abs(d) < 1e-14:
        return np.array([1.0, 0, 0])
    v, u = (d11 * d20 - d01 * d21) / d, (d00 * d21 - d01 * d20) / d
    r = np.clip(np.array([1 - v - u, v, u]), 0, 1)
    return r / r.sum()


# ───────── 조각 나누기 ─────────

def face_table(mesh, original, image):
    """면마다 이름 붙은 값: 원래 자세 자리 x y z · 텍스처 색 r g b · 부위 — 규칙 식에서 쓴다."""
    n = len(mesh.data.polygons)
    idx = np.empty(n * 3, dtype=np.int64)
    mesh.data.polygons.foreach_get("vertices", idx)
    idx = idx.reshape(-1, 3)
    c = original[idx].mean(1)
    uv = np.empty(n * 6, dtype=np.float32)
    mesh.data.uv_layers.active.data.foreach_get("uv", uv)
    uv = uv.reshape(n, 3, 2)
    h, w, _ = image.shape
    s = np.concatenate([uv.mean(1, keepdims=True), uv * 0.6 + uv.mean(1, keepdims=True) * 0.4], 1)
    px = np.clip((s[..., 0] % 1.0 * w).astype(int), 0, w - 1)
    py = np.clip((s[..., 1] % 1.0 * h).astype(int), 0, h - 1)
    col = np.median(image[py, px], axis=1)
    v = col.max(1)
    return {"x": np.abs(c[:, 0]), "sx": c[:, 0], "y": c[:, 1], "z": c[:, 2], "r": col[:, 0], "g": col[:, 1], "b": col[:, 2],
            "v": v, "s": (v - col.min(1)) / np.maximum(v, 1e-4), "np": np}, idx, uv


def flatten(mesh, image, rules):
    """옷에 구워진 물건(벨트에 매단 책)을 옷 표면까지 납작하게 편다. 면마다 어느 조각 천이 되는지(이름, 없으면 None)를 돌려준다.
    물건 = 상자(center · angle 쪽에서 본 u · z 범위) 안에서 color 식에 맞는 면과 그 이웃. 둘레의 천에 매인 막처럼 편다(이웃 평균 — 조화 함수)."""
    forced = np.full(len(mesh.data.polygons), None, dtype=object)
    for rule in rules:
        p = coords(mesh)
        table, idx, _ = face_table(mesh, p, image)
        a = math.radians(rule["angle"])
        d = p - np.array(rule["center"])
        u = d[:, 0] * math.cos(a) + d[:, 1] * math.sin(a)
        out = d[:, 0] * math.sin(a) - d[:, 1] * math.cos(a)
        box = (u > rule["u"][0]) & (u < rule["u"][1]) & (p[:, 2] > rule["z"][0]) & (p[:, 2] < rule["z"][1]) & (out > rule.get("depth", 0.0))
        hit = np.broadcast_to(eval(rule["color"], {"np": np}, table), len(idx))  # noqa: S307 — 우리 저장소의 설정
        item = np.zeros(len(p), dtype=bool)
        item[idx[hit]] = True
        rest = item & ~box  # 상자 밖의 같은 물건(고리 · 벨트) — 막을 잡아당기지 않게 이음을 끊는다
        item &= box
        edges = neighbors(mesh)
        for _ in range(rule.get("grow", 2)):
            near = np.zeros(len(p), dtype=bool)
            near[edges[item[edges[:, 0]], 1]] = True
            near[edges[item[edges[:, 1]], 0]] = True
            item |= near & box & ~rest
        ids = np.nonzero(item)[0]
        at = np.full(len(p), -1)
        at[ids] = np.arange(len(ids))
        m, b = np.zeros((len(ids), len(ids))), np.zeros((len(ids), 3))
        # 끊은 가장자리는 둘레 천의 굽은 면(u · z 의 이차식)에 붙잡아 둔다 — 안 그러면 막이 오그라들어 구멍이 난다
        ring = np.zeros(len(p), dtype=bool)
        ring[edges[item[edges[:, 0]], 1]] = True
        ring[edges[item[edges[:, 1]], 0]] = True
        ring &= ~item & ~rest
        basis = lambda s, z: np.stack([np.ones_like(s), s, z, s * s, s * z, z * z], -1)  # noqa: E731
        zc = p[:, 2] - rule["center"][2]
        fit = np.linalg.lstsq(basis(u[ring], zc[ring]), out[ring], rcond=1e-4)[0]
        lift = zc + rule.get("tuck", 0.0)
        depth = basis(u, lift) @ fit
        side, face = np.array([math.cos(a), math.sin(a), 0.0]), np.array([math.sin(a), -math.cos(a), 0.0])
        ghost = np.array(rule["center"]) + u[:, None] * side + depth[:, None] * face + lift[:, None] * np.array([0.0, 0.0, 1.0])
        for v, w in np.concatenate([edges, edges[:, ::-1]]):
            if item[v]:
                m[at[v], at[v]] += 1
                if item[w]:
                    m[at[v], at[w]] -= 1
                else:
                    b[at[v]] += ghost[w] if rest[w] else p[w]
        m += np.eye(len(ids)) * 1e-9
        p[ids] = np.linalg.solve(m, b)
        mesh.data.vertices.foreach_set("co", p.astype(np.float32).ravel())
        mesh.data.update()
        inside = item[idx].all(1) | (item[idx].any(1) & ~rest[idx].any(1) & hit)
        c = p[idx].mean(1) - np.array(rule["center"])
        fu = c[:, 0] * math.cos(a) + c[:, 1] * math.sin(a)
        forced[inside] = rule["parts"][1]
        forced[inside & (fu < rule["split"])] = rule["parts"][0]
        forced[item[idx].any(1) & rest[idx].any(1)] = "-"  # 물건과 고리를 잇던 면은 버린다
        cut = int((forced == "-").sum())
        forced, filled = fill_holes(mesh, forced, {n: np.nonzero(inside & (forced == n))[0] for n in rule["parts"]}, lambda q: rule["parts"][int((q - np.array(rule["center"])) @ side >= rule["split"])])  # noqa: B023
        print(f"FLATTEN 점 {len(ids)} 면 {int(inside.sum())} 끊음 {cut} 메움 {filled}")
    return forced


def fill_holes(mesh, forced, sample, part):
    """버릴 면(「-」)을 지우고 남은 구멍을 메운다. 새 면의 그림은 같은 조각의 납작하게 편 천(sample 면)에서 빌린다."""
    bm = bmesh.new()
    bm.from_mesh(mesh.data)
    bm.faces.ensure_lookup_table()
    tag = bm.faces.layers.int.new("from")
    for f in bm.faces:
        f[tag] = f.index + 1
    uv = bm.loops.layers.uv.active
    spot = {n: [l[uv].uv.copy() for l in bm.faces[int(ids[len(ids) // 2])].loops] for n, ids in sample.items()}
    drop = [f for f in bm.faces if forced[f.index] == "-"]
    rim = {v for f in drop for v in f.verts}
    bmesh.ops.delete(bm, geom=drop, context="FACES_ONLY")
    open_edges = [e for e in bm.edges if e.is_boundary and e.verts[0] in rim and e.verts[1] in rim]
    made = bmesh.ops.holes_fill(bm, edges=open_edges, sides=0)["faces"]
    made = bmesh.ops.triangulate(bm, faces=made)["faces"] if made else []
    out = np.full(len(bm.faces), None, dtype=object)
    bm.faces.index_update()
    fresh = set(made)
    for f in bm.faces:
        if f in fresh:
            name = part(np.array(f.calc_center_median()))
            for l, at in zip(f.loops, spot[name]):
                l[uv].uv = at
            out[f.index] = name
        else:
            out[f.index] = forced[f[tag] - 1]
    left = sum(e.is_boundary for e in bm.edges)
    bm.faces.layers.int.remove(tag)
    bm.to_mesh(mesh.data)
    bm.free()
    mesh.data.update()
    return out, f"{len(made)}(구멍에 {len(open_edges)} 변, 남은 열린 변 {left})"


def majority(label, idx, rounds, count):
    """이웃 면의 다수결로 튀는 면을 지운다."""
    nv = int(idx.max()) + 1
    for _ in range(rounds):
        hist = np.zeros((nv, count))
        for k in range(3):
            np.add.at(hist, (idx[:, k], label), 1.0)
        score = hist[idx].sum(1)
        score[np.arange(len(label)), label] += 1.5
        label = score.argmax(1)
    return label


def drop_islands(label, mesh, idx, minimum, count):
    """작은 섬(면 수 < minimum)을 둘레의 조각에 붙인다."""
    parent = np.arange(len(label))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    edges = {}
    for f, (a, b, c) in enumerate(idx):
        for e in ((a, b), (b, c), (c, a)):
            edges.setdefault((min(e), max(e)), []).append(f)
    pairs = [fs for fs in edges.values() if len(fs) > 1]
    for fs in pairs:
        for g in fs[1:]:
            if label[fs[0]] == label[g]:
                ra, rb = find(fs[0]), find(g)
                if ra != rb:
                    parent[ra] = rb
    root = np.array([find(i) for i in range(len(label))])
    size = np.bincount(root, minlength=len(label))
    votes = {}
    for fs in pairs:
        for f in fs:
            if size[root[f]] < minimum:
                for g in fs:
                    if root[g] != root[f]:
                        votes.setdefault(root[f], []).append(label[g])
    changed = 0
    for r, v in votes.items():
        new = np.bincount(v, minlength=count).argmax()
        label[root == r] = new
        changed += 1
    print(f"ISLANDS 붙임 {changed}")
    return label


def split_parts(mesh, original, image, cfg, forced=None):
    """규칙(fit.json 의 parts)대로 면 이름표를 붙이고 조각 오브젝트로 나눈다. 이름표가 「-」인 면은 버린다."""
    table, idx, uv = face_table(mesh, original, image)
    names = ["-"] + [p["name"] for p in cfg["parts"]]
    label = np.zeros(len(idx), dtype=np.int64)
    for name, rule in cfg["rules"]:
        mask = np.broadcast_to(eval(rule, {"np": np}, table), label.shape)  # noqa: S307 — 우리 저장소의 설정
        label[mask] = names.index(name)
    label = majority(label, idx, cfg.get("label_smooth", 3), len(names))
    label = drop_islands(label, mesh, idx, cfg.get("island", 60), len(names))
    for i, name in enumerate(forced if forced is not None else []):
        if name is not None:
            label[i] = names.index(name)
    if cfg.get("join"):  # 몸: 한 메시 · 조각마다 재질 칸(옷이 가리면 칸째 숨긴다)
        obj = mesh.copy()
        obj.data = mesh.data.copy()
        obj.name = obj.data.name = cfg["join"]
        bpy.context.scene.collection.objects.link(obj)
        base = obj.data.materials[0]
        obj.data.materials.clear()
        for part in cfg["parts"]:
            m = base.copy()
            m.name = f"MI_{cfg['join']}_{part['name']}"
            obj.data.materials.append(m)
        obj.data.polygons.foreach_set("material_index", np.maximum(label - 1, 0).astype(np.int32))
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if label[f.index] == 0], context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
        print("PART", cfg["join"], np.bincount(label, minlength=len(names)).tolist(), names)
        return [obj], label, names, uv
    parts = []
    for i, part in enumerate(cfg["parts"], 1):
        keep = label == i
        obj = mesh.copy()
        obj.data = mesh.data.copy()
        obj.name = obj.data.name = part["name"]
        bpy.context.scene.collection.objects.link(obj)
        obj.data.materials[0] = obj.data.materials[0].copy()
        obj.data.materials[0].name = f"MI_{part['name']}"  # 언리얼 가져오기가 이 이름의 재질을 찾는다
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        bm.faces.ensure_lookup_table()
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if not keep[f.index]], context="FACES")
        bm.to_mesh(obj.data)
        bm.free()
        parts.append(obj)
        print(f"PART {part['name']} {int(keep.sum())} 면")
    return parts, label, names, uv


# ───────── 내보내기 · 확인 렌더 ─────────

def bind(parts, rig):
    for obj in parts:
        obj.modifiers.clear()
        # 뼈대 공간(cm)의 자식으로 — 뼈대가 0.01 배라 메시도 cm 로
        obj.data.transform(rig.matrix_world.inverted())
        obj.parent = rig
        obj.matrix_parent_inverse = Matrix.Identity(4)
        obj.matrix_basis = Matrix.Identity(4)
        obj.modifiers.new("Armature", "ARMATURE").object = rig


def export_parts(parts, rig, out):
    os.makedirs(out, exist_ok=True)
    for obj in parts:
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        rig.select_set(True)
        bpy.context.view_layer.objects.active = rig
        bpy.ops.export_scene.fbx(
            filepath=os.path.join(out, obj.name + ".fbx"), use_selection=True, object_types={"ARMATURE", "MESH"},
            axis_forward="Y", axis_up="Z", apply_unit_scale=True, apply_scale_options="FBX_SCALE_NONE", global_scale=1.0,
            add_leaf_bones=False, primary_bone_axis="Y", secondary_bone_axis="X", use_armature_deform_only=False,
            bake_anim=False, mesh_smooth_type="FACE", use_tspace=False, path_mode="STRIP")


def make_camera(size=1000):
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "TEXTURE"
    sc.render.resolution_x, sc.render.resolution_y = int(size * 0.7), size
    sc.render.film_transparent = False
    cam = bpy.data.cameras.new("cam")
    cam.type = "ORTHO"
    obj = bpy.data.objects.new("cam", cam)
    sc.collection.objects.link(obj)
    sc.camera = obj
    return obj


def shoot(cam, path, angle, center=(0, 0, 0.92), scale=1.95):
    a = math.radians(angle)
    d = Vector((math.sin(a), -math.cos(a), 0.0))
    cam.location = Vector(center) + d * 6
    cam.rotation_euler = (math.pi / 2, 0, a)
    cam.data.ortho_scale = scale
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def pose_from_fbx(rig, path, frac):
    """애님 FBX 의 한 순간을 뼈대에 옮긴다(뼈 이름 · 기준 자세가 같다)."""
    before = set(bpy.data.objects)
    actions = set(bpy.data.actions)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False, ignore_leaf_bones=False)
    new = [o for o in bpy.data.objects if o not in before]
    other = next(o for o in new if o.type == "ARMATURE")
    start, end = other.animation_data.action.frame_range
    bpy.context.scene.frame_set(int(start + (end - start) * frac))
    bpy.context.view_layer.update()
    for pb in rig.pose.bones:
        src = other.pose.bones.get(pb.name)
        if src:
            pb.matrix_basis = src.matrix_basis.copy()
    for o in new:
        bpy.data.objects.remove(o)
    for a in set(bpy.data.actions) - actions:
        bpy.data.actions.remove(a)
    bpy.context.view_layer.update()


def render_labels(parts, out, hide=()):
    """조각마다 다른 색 — 나누기가 맞는지"""
    os.makedirs(out, exist_ok=True)
    for o in hide:
        o.hide_render = True
    cam = make_camera(1400)
    bpy.context.scene.display.shading.color_type = "OBJECT"
    colors = [(0.15, 0.2, 0.6), (0.9, 0.8, 0.5), (0.8, 0.3, 0.1), (0.2, 0.6, 0.3), (0.6, 0.2, 0.6), (0.9, 0.2, 0.3), (0.2, 0.7, 0.8), (0.5, 0.5, 0.5)]
    for i, p in enumerate(parts):
        p.color = (*colors[i % len(colors)], 1)
    for view, angle in (("front", 0), ("q", 40), ("side", 90), ("back", 180)):
        shoot(cam, os.path.join(out, f"labels_{view}.png"), angle)


def render_checks(rig, anim_dir, out, hide=()):
    os.makedirs(out, exist_ok=True)
    for o in hide:
        o.hide_render = True
    cam = make_camera()
    poses = [("bind", None, 0), ("idle", "MM_Idle", 0.1), ("run1", "MF_Unarmed_Jog_Fwd", 0.1), ("run2", "MF_Unarmed_Jog_Fwd", 0.32), ("cast", "MM_Attack_01", 0.4)]
    for name, anim, frac in poses:
        if anim:
            pose_from_fbx(rig, os.path.join(anim_dir, anim + ".fbx"), frac)
        for view, angle in (("front", 0), ("q", 40), ("side", 90), ("back", 180)):
            shoot(cam, os.path.join(out, f"{name}_{view}.png"), angle)
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
