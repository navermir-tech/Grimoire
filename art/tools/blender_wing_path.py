"""새 날개 길 뽑기 — 동작의 프레임마다 어깨 · 팔꿈치 · 손목 · 날개 끝 · 뒤 가장자리 자리(월드 m)와 몸 축을 npz 로.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_wing_path.py -- <세트.glb> <out.npz> [--actions wingflap,flap,glide,death]

- 세트는 앞이 -Y, 위가 +Z. 동작에 루트 이동이 있어도 어깨 기준으로 견주므로 그대로 둔다.
- 날개 끝 = 쉼(편 메시)에서 어깨에서 가장 먼 손 쪽 정점 하나(모든 프레임 같은 정점). 뒤 가장자리 = 아래팔 쪽에서 어깨 → 손목 줄에서 가장 먼 정점.
- 표 · 그림은 wing_path_report.py 가 만든다(블렌더 없이).
- 넓이(<동작>_area, 프레임 × 왼 · 오른 × 3): 날개(위팔 · 아래팔 · 손 + 그 깃) 면의 넓이 벡터 절댓값 합 — x = 옆 카메라, y = 앞 카메라, z = 위 카메라에 비친 넓이(m², 가림은 안 뺌).
  손 면 법선(<동작>_handn, 프레임 × 왼 · 오른 × 3): 손 + 첫째깃 정점의 가장 얇은 방향(단위 벡터) — 선 날갯짓 검사 13(wingflap_checks.py).
- 점 차례(프레임마다 16): 왼 어깨 · 팔꿈치 · 손목 · 끝 · 뒤 가장자리, 오른 다섯, spine.001 · neck.001 · head, 가장 낮은 z, 왼 · 오른 발 볼(toe).
"""
import sys
import bpy
import numpy as np
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = a[0], a[1]
ACTS = (a[a.index("--actions") + 1] if "--actions" in a else "wingflap,flap,glide,death,idle,walk").split(",")

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
me = max((o for o in sc.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
arm.animation_data_create()
gi = {g.index: g.name for g in me.vertex_groups}
bones = arm.data.bones


def points(idx=None):
    dg = bpy.context.evaluated_depsgraph_get()
    oe = me.evaluated_get(dg)
    m = oe.to_mesh()
    co = np.empty(len(m.vertices) * 3)
    m.vertices.foreach_get("co", co)
    co = co.reshape(-1, 3) @ np.array(oe.matrix_world)[:3, :3].T + np.array(oe.matrix_world)[:3, 3]
    oe.to_mesh_clear()
    return co if idx is None else co[idx]


def side_bone(n, depth=0):
    """깃 뼈도 제 팔 뼈 이름으로(부모를 거슬러 wing_upper · fore · hand 까지)."""
    b = bones.get(n)
    while b and b.name.split(".")[0] not in ("wing_upper", "wing_fore", "wing_hand"):
        b = b.parent
    return b.name if b else ""


arm.data.pose_position = "REST"
bpy.context.view_layer.update()
R = points()
own = [side_bone(gi.get(max(v.groups, key=lambda e: e.weight).group, "")) if v.groups else "" for v in me.data.vertices]
own = np.array(own)
PICK = {}
for s in ("L", "R"):
    sh = np.array(arm.matrix_world @ bones[f"wing_upper.{s}"].head_local)
    wr = np.array(arm.matrix_world @ bones[f"wing_hand.{s}"].head_local)
    h = np.nonzero(own == f"wing_hand.{s}")[0]
    tip = h[np.argmax(np.linalg.norm(R[h] - sh, axis=1))]
    f = np.nonzero(own == f"wing_fore.{s}")[0]
    u = (wr - sh) / np.linalg.norm(wr - sh)
    d = R[f] - sh
    te = f[np.argmax(np.linalg.norm(d - np.outer(d @ u, u), axis=1))]
    PICK[s] = (tip, te)
    PICK[s + "hand"] = h
    print(f"[wing_path] {s} 끝 정점 {tip} {np.round(R[tip], 2)} · 뒤 가장자리 {te} {np.round(R[te], 2)} · 어깨 {np.round(sh, 2)}")
me.data.calc_loop_triangles()
TRI = np.empty(len(me.data.loop_triangles) * 3, dtype=np.int64)
me.data.loop_triangles.foreach_get("vertices", TRI)
TRI = TRI.reshape(-1, 3)
WTRI = {s: TRI[np.all(np.isin(own[TRI], [f"wing_upper.{s}", f"wing_fore.{s}", f"wing_hand.{s}"]), axis=1)] for s in ("L", "R")}  # 세 꼭짓점이 다 그 날개인 세모


def wing_area(P, s):
    t = WTRI[s]
    return np.abs(0.5 * np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])).sum(0)


def hand_normal(P, s):
    q = P[PICK[s + "hand"]]
    return np.linalg.svd(q - q.mean(0), full_matrices=False)[2][2]


arm.data.pose_position = "POSE"
out = {}
for act in bpy.data.actions:
    nm = act.name.split("|")[-1].lower()
    base = next((n for n in ACTS if nm == n), None)
    if not base:
        continue
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = (int(round(x)) for x in act.frame_range)
    rows, areas, hns = [], [], []
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        bpy.context.view_layer.update()
        P = points()
        W = arm.matrix_world

        def hd(n):
            return list(W @ arm.pose.bones[n].head)
        row = []
        for s in ("L", "R"):
            row += [hd(f"wing_upper.{s}"), hd(f"wing_fore.{s}"), hd(f"wing_hand.{s}"), list(P[PICK[s][0]]), list(P[PICK[s][1]])]
        row += [hd("spine.001"), hd("neck.001"), hd("head"), [0, 0, float(P[:, 2].min())]]
        row += [hd(n) if n in arm.pose.bones else [0, 0, 0] for n in ("toe.L", "toe.R")]  # 발 볼(선 날갯짓 발 고정 검사 — wingflap_checks.py)
        rows.append(row)
        areas.append([wing_area(P, s) for s in ("L", "R")])
        hns.append([hand_normal(P, s) for s in ("L", "R")])
    out[base] = np.array(rows)
    out[base + "_area"] = np.array(areas)
    out[base + "_handn"] = np.array(hns)
    print(f"[wing_path] {base}: {len(rows)} 프레임")
out["fps"] = np.array(sc.render.fps / sc.render.fps_base)
np.savez(OUT, **out)
