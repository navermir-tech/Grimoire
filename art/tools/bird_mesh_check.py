"""새(두 발 새 공용 뼈대) 메시 자세 검사 — 날갯짓이 되는 메시인가(docs/art/rigging-guide.md 「새 자세 · 날갯짓 기준」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/bird_mesh_check.py -- <맞춘 리깅.glb> <결과.json>
        [--type raptor|kingfisher|heron|ground|peryton] [--name 이름]

맞춘 뼈대(blender_rig_bird.py) · 무게(blender_rig_weights.py)가 있는 GLB 를 쉰 자세 그대로 잰다(동작 · 언리얼 없음):
  ① 몸 축 각: 골반(spine.001 머리) → 목 밑동(neck.001 머리) 선이 수평에서 들린 각
  ② 날개 편 폭 ÷ 몸 길이: 날개(wing*) 정점 X 폭 ÷ 날개 아닌 정점 Y 길이(부리 ~ 꽁지 끝)
  ③ 무게중심 ↔ 발: 몸통 정점(spine · chest 무게가 가장 큰) 가운데와 두 발(toe 머리) 가운데의 앞뒤 거리 ÷ 몸 길이
  ④ 꽁지 땅 틈: 꽁지(tail*) 정점 가장 낮은 점 − 땅(발 정점 가장 낮은 점), 몸 길이 비
  ⑤ 붙은 모서리: 날개 ↔ 꽁지 · 날개 ↔ 다리 · 왼 다리 ↔ 오른 다리 · 날개 ↔ 옆구리(몸통) 메시 모서리 수 — 무게가 가장 큰 뼈 묶음이 다른 두 정점
     (한도는 날갯짓이 되는 페리톤 메시 값 근처 — 날개 ↔ 꽁지 50 · 날개 ↔ 다리 40 · 두 다리 0)
  ⑥ 날개 펴짐: 위팔 → 손 끝 방향이 수평에서 든 각(앞에서 봄) · 몸 옆으로 벗어난 정도(손 끝 |x| ÷ 날개 반 폭) ·
     위에서 본 젖힘(손 끝이 어깨보다 뒤로 간 각, ≤ 25°) · 깃 면 기울기(날개 정점 주성분 면이 수평에서 든 각 — 몸 축 ± 20° 면 됨)
  ⑦ 날개 마디: 위에서 본 앞 가장자리의 팔꿈치 · 손목 자리(어깨 ↔ 끝 비율) — 맞춤 뼈 자리
기준(유형별)은 rigging-guide 표와 같다. 넘으면 ❌ — 생물 3D 가 메시를 다시(요구서 bird-mesh-requirements).
"""
import json
import math
import os
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, OUT = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


TYPE = opt("--type", "raptor")
NAME = opt("--name", os.path.splitext(os.path.basename(SRC))[0])
# 유형별 기준: 몸 축 각(도) 범위 · 날개 편 폭 ÷ 몸 길이 범위 — 조사(rigging-guide 「새 자세 · 날갯짓 기준」)
STD = {
    "raptor": dict(axis=(50, 70), span=(2.0, 2.5)),
    "kingfisher": dict(axis=(40, 60), span=(1.4, 1.6)),
    "heron": dict(axis=(20, 40), span=(1.6, 1.9)),
    "ground": dict(axis=(15, 30), span=(1.2, 2.0)),
    "peryton": dict(axis=(10, 35), span=(1.6, 2.2)),
}[TYPE]
COM_MAX, TAIL_MIN, WING_UP = 0.05, 0.03, (-10, 45)
SWEEP_MAX = 25   # 위에서 본 젖힘 한도(도) — 지금 새 여섯은 40 ~ 61°(Tripo 입력에서 날개가 선으로 보여 뒤로 젖혀 그렸다)
TILT_TOL = 20    # 깃 면 기울기 ≈ 몸 축(선 새가 날개를 펴면 시위가 몸 축과 나란 — 어깨 비틀기 몫 ±20°, 추정)
SPREAD = (0.65, 1.0)  # 리깅 메시는 날개를 70 ~ 85 % 편다(요구서) — 쉰 자세 폭 ÷ 몸 길이는 다 편 종 값의 이 배수 안
# 붙은 모서리 한도: Tripo 메시는 모두 한 덩어리라 무게 경계 모서리가 늘 조금 있다 — 날갯짓이 되는 페리톤(날개 ↔ 꽁지 35 · 날개 ↔ 다리 32)을 기준으로
EDGE_MAX = dict(wing_tail=50, wing_leg=40, legL_legR=0)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
arm = next(o for o in bpy.context.scene.objects if o.type == "ARMATURE")
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.find_armature() == arm]
W = arm.matrix_world
bones = arm.data.bones


def head(n):
    return np.array(W @ bones[n].head_local)


def tail_(n):
    return np.array(W @ bones[n].tail_local)


def group(n):
    if n is None:
        return "none"
    if n.startswith("wing"):
        return "wing" + n[-2:] if n.endswith((".L", ".R")) else "wing"
    if n.startswith("tail"):
        return "tail"
    if n.startswith(("thigh", "shin", "tarsus", "toe")):
        return "leg" + n[-2:]
    if n.startswith(("spine", "chest")):
        return "torso"
    if n.startswith(("neck", "head")):
        return "head"
    return "other"


co_all, grp_all, edges_all = [], [], []
off = 0
for o in meshes:
    gi = {g.index: g.name for g in o.vertex_groups}
    M = np.array(o.matrix_world)
    co = np.array([v.co for v in o.data.vertices]) @ M[:3, :3].T + M[:3, 3]
    gr = []
    for v in o.data.vertices:
        best = max(v.groups, key=lambda e: e.weight, default=None)
        gr.append(group(gi.get(best.group) if best else None))
    co_all.append(co)
    grp_all += gr
    e = np.array([ed.vertices[:] for ed in o.data.edges], np.int64).reshape(-1, 2) + off
    edges_all.append(e)
    off += len(co)
co = np.concatenate(co_all)
grp = np.array(grp_all)
E = np.concatenate(edges_all)
isw = np.char.startswith(grp.astype(str), "wing")
isleg = np.char.startswith(grp.astype(str), "leg")
ground = float(co[isleg, 2].min()) if isleg.any() else float(co[:, 2].min())
H = float(co[:, 2].max() - ground)
L = float(co[~isw, 1].max() - co[~isw, 1].min())
r = dict(name=NAME, type=TYPE, height=H, body_length=L)

# ① 몸 축 각
p, n = head("spine.001"), head("neck.001")
d = n - p
r["axis_deg"] = math.degrees(math.atan2(d[2], math.hypot(d[0], d[1])))
# ①′ 몸 축(메시): 몸통 정점(spine · chest 무게가 가장 큰)의 옆에서 본(y · z) 주성분 방향 — 긴 꽁지가 골반 뼈 자리를 끌어도 흔들리지 않게(천둥새 뼈 25° · 옆 정투영 52°)
_t = co[grp == "torso"][:, 1:3] if (grp == "torso").any() else None
if _t is not None and len(_t) > 20:
    _v = np.linalg.svd(_t - _t.mean(0), full_matrices=False)[2][0]
    r["axis_mesh_deg"] = abs(math.degrees(math.atan2(abs(_v[1]), abs(_v[0]))))
else:
    r["axis_mesh_deg"] = None
# ② 날개 편 폭
r["span"] = float(co[isw, 0].max() - co[isw, 0].min()) if isw.any() else 0.0
r["span_ratio"] = r["span"] / L
# 꽁지를 뺀 몸 길이(부리 ~ 꽁지 밑동) — 긴 꽁지(할시온 · 천둥새 · 페리톤)가 몸 길이를 키워 폭 비를 낮게 보이게 하지 않게(5 판, 메인)
core = (~isw) & (grp != "tail")
L_core = float(co[core, 1].max() - co[core, 1].min()) if core.any() else L
r["body_length_core"] = L_core
r["span_ratio_core"] = r["span"] / L_core
# 좌우 다리 무게 번짐: 왼 다리 · 오른 다리 뼈 무게가 함께 0.1 넘는 정점 수(두 굽 · 발이 가까운 몸 — 페리톤 굽 사이 8 cm)
mix = 0
for o in meshes:
    gi_ = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        wl = sum(e.weight for e in v.groups if group(gi_.get(e.group)) == "leg.L")
        wr = sum(e.weight for e in v.groups if group(gi_.get(e.group)) == "leg.R")
        mix += (wl > 0.1 and wr > 0.1)
r["leg_lr_mix"] = mix
# ③ 무게중심 ↔ 발(앞뒤)
torso = grp == "torso"
feet = np.mean([head(f"toe.{s}") for s in "LR" if f"toe.{s}" in bones], axis=0)
r["com_dy"] = float((co[torso, 1].mean() - feet[1]) / L) if torso.any() else None
# ④ 꽁지 땅 틈
tl = grp == "tail"
r["tail_clear"] = float((co[tl, 2].min() - ground) / L) if tl.any() else None
# ⑤ 붙은 모서리
ga, gb = grp[E[:, 0]], grp[E[:, 1]]


def joined(a, b):
    return int(np.sum(((np.char.startswith(ga.astype(str), a)) & (np.char.startswith(gb.astype(str), b))) |
                      ((np.char.startswith(ga.astype(str), b)) & (np.char.startswith(gb.astype(str), a)))))


r["edges"] = dict(wing_tail=joined("wing", "tail"), wing_leg=joined("wing", "leg"), legL_legR=joined("leg.L", "leg.R"),
                  wing_torso=joined("wing", "torso"))
# 날개 ↔ 몸통 이음이 어깨 한 곳인가: 날개-몸통 모서리 정점들이 어깨(wing_upper 머리)에서 위팔 길이 안인가
wt = [(i, j) for i, j in E if (isw[i] and grp[j] == "torso") or (isw[j] and grp[i] == "torso")]
far = 0
for s in "LR":
    if f"wing_upper.{s}" not in bones:
        continue
    sh = head(f"wing_upper.{s}")
    ul = np.linalg.norm(tail_(f"wing_upper.{s}") - sh)
    for i, j in wt:
        k = i if isw[i] else j
        if grp[k].endswith(s) and np.linalg.norm(co[k] - sh) > 1.5 * ul:
            far += 1
r["wing_torso_far"] = far  # 어깨에서 위팔 1.5 배 넘게 떨어진 날개 ↔ 몸통 모서리 — 날개가 옆구리 · 등에 붙음
# ⑥ 날개 펴짐 · ⑦ 마디
r["wing"] = {}
for s, sg in (("L", 1), ("R", -1)):
    if f"wing_upper.{s}" not in bones:
        continue
    sh, el, wr = head(f"wing_upper.{s}"), head(f"wing_fore.{s}"), head(f"wing_hand.{s}")
    tip = tail_(f"wing_hand.{s}")
    side = co[isw & (np.sign(co[:, 0] - p[0]) == sg)]
    tipv = side[np.argmax(np.abs(side[:, 0] - p[0]))] if len(side) else tip
    v = tipv - sh
    total = np.linalg.norm(el - sh) + np.linalg.norm(wr - el) + np.linalg.norm(tip - wr)
    # 위에서 본 젖힘(+ = 날개 끝이 어깨보다 뒤 — 꼬리 쪽 +Y) · 깃 면 기울기(날개 정점 주성분의 가장 작은 축 = 면 법선이 수직에서 기운 각 = 면이 수평에서 기운 각)
    sweep = math.degrees(math.atan2(v[1], abs(v[0])))
    cen = side - side.mean(0)
    nrm = np.linalg.svd(cen, full_matrices=False)[2][-1] if len(side) > 3 else np.array([0, 0, 1.0])
    tilt = math.degrees(math.acos(min(1.0, abs(float(nrm[2])))))
    r["wing"][s] = dict(up_deg=math.degrees(math.atan2(v[2], abs(v[0]))), out=float(abs(v[0]) / max(1e-6, np.linalg.norm(v))),
                        sweep_deg=sweep, plane_tilt_deg=tilt,
                        elbow=float(np.linalg.norm(el - sh) / total), wrist=float((np.linalg.norm(el - sh) + np.linalg.norm(wr - el)) / total))
fail = []
_ax = r["axis_mesh_deg"] if r.get("axis_mesh_deg") is not None else r["axis_deg"]
if not (STD["axis"][0] <= r["axis_deg"] <= STD["axis"][1] or STD["axis"][0] <= _ax <= STD["axis"][1]):  # 뼈 · 메시 둘 중 하나가 기준 안이면
    fail.append(f"몸 축 {r['axis_deg']:.0f}° (기준 {STD['axis'][0]} ~ {STD['axis'][1]})")
lo, hi = STD["span"][0] * SPREAD[0], STD["span"][1] * SPREAD[1]
if not (lo <= r["span_ratio"] <= hi or lo <= r["span_ratio_core"] * 0.85 <= hi):  # 꽁지가 긴 몸은 밑동 기준 폭 비(× 0.85 — 꽁지 몫 어림)로 들어도 통과
    fail.append(f"날개 폭 비 {r['span_ratio']:.2f} (기준 {lo:.2f} ~ {hi:.2f} — 다 편 {STD['span'][0]} ~ {STD['span'][1]} × 0.65 ~ 1)")
if r["com_dy"] is not None and abs(r["com_dy"]) > COM_MAX:
    fail.append(f"무게중심 ↔ 발 {r['com_dy'] * 100:+.0f} % (±{COM_MAX * 100:.0f})")
if r["tail_clear"] is not None and r["tail_clear"] < TAIL_MIN:
    fail.append(f"꽁지 땅 틈 {r['tail_clear'] * 100:.1f} % (≥ {TAIL_MIN * 100:.0f})")
for k, v in r["edges"].items():
    if k in EDGE_MAX and v > EDGE_MAX[k]:
        fail.append(f"붙은 모서리 {k} {v} (≤ {EDGE_MAX[k]})")
if far:
    fail.append(f"날개가 어깨 밖에서 몸통에 붙음 {far}")
if mix > 20:
    fail.append(f"좌우 다리 무게 번짐 정점 {mix}")
for s, w in r["wing"].items():
    if not WING_UP[0] <= w["up_deg"] <= WING_UP[1] or w["out"] < 0.7:
        fail.append(f"날개 {s} 안 펴짐(든 각 {w['up_deg']:.0f}° · 옆으로 {w['out']:.2f})")
    if w["sweep_deg"] > SWEEP_MAX:
        fail.append(f"날개 {s} 뒤로 젖힘 {w['sweep_deg']:.0f}° (≤ {SWEEP_MAX})")
    if abs(w["plane_tilt_deg"] - r["axis_deg"]) > TILT_TOL and w["plane_tilt_deg"] > 45:
        fail.append(f"날개 {s} 깃 면 {w['plane_tilt_deg']:.0f}° — 몸 축 {r['axis_deg']:.0f}° ± {TILT_TOL} 밖으로 섬")
r["fail"] = fail
os.makedirs(os.path.dirname(os.path.abspath(OUT)), exist_ok=True)
json.dump(r, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"[bird_mesh_check] {NAME}({TYPE}): 몸 축 뼈 {r['axis_deg']:.0f}° · 메시 {r['axis_mesh_deg'] or 0:.0f}° · 날개 폭 비 {r['span_ratio']:.2f}(꽁지 밑동까지 {r['span_ratio_core']:.2f}) · 좌우 다리 번짐 {r['leg_lr_mix']} · 무게중심 ↔ 발 "
      f"{(r['com_dy'] or 0) * 100:+.0f} % · 꽁지 틈 {(r['tail_clear'] or 0) * 100:.1f} % · 모서리 {r['edges']} · 어깨 밖 {far} · "
      + " · ".join(f"날개 {s} 든 {w['up_deg']:.0f}° 젖힘 {w['sweep_deg']:.0f}° 면 {w['plane_tilt_deg']:.0f}° 옆 {w['out']:.2f} 팔꿈치 {w['elbow']:.2f} 손목 {w['wrist']:.2f}" for s, w in r['wing'].items())
      + f" → {' · '.join(fail) or '통과'}")
