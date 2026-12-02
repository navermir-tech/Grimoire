"""젬냥 걷기 자세 검사(메인 12-02 2 차 판정 — 「웅크린 자세 · 꼬리 끌림」) — 걷기가 가만히 자세처럼 높이 서서 가는지 숫자로.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_walk_pose_check.py -- [--walk Gemew_Walk] [--idle Gemew_Idle] [--json <결과.json>]

재는 것(걷기 모든 프레임 · 가만히 첫 프레임):
1. 엉덩이 높이 비 = 걷기 평균 엉덩이(허벅지 두 뼈 머리) 높이 ÷ 가만히 엉덩이 높이 — 기준 ≥ 0.97.
   어깨 높이 비(위팔 두 뼈 머리)도 같이.
2. 등 선 기울기 = 등뼈 선(골반 spine.004 머리 ↔ 등 마루 spine.007 머리)의 기울기(도, + = 앞이 높음). 기준은 가만히와의 차 ±3°
   (가만히 자세가 시트의 수평 등). 털 윗선(엉덩이 관절 · 등 마루 단면의 몸 가운데 ±1.5 cm 털 윗선 99 %) 기울기는 허벅지 털이 다리를 따라
   움직여 프레임마다 흔들려 참고(slope_fur)로만.
3. 배 밑 높이(엉덩이 ↔ 어깨 가운데 단면의 가장 낮은 몸 털) — 다리가 털 밑으로 얼마나 보이나(가만히와 견줌).
4. 머리(spine.011 머리) 높이: 가만히와 차 · 걷기 오르내림 폭.
5. 꼬리: 꼬리 털(엉덩이 뒤 몸 메시)의 가장 낮은 높이 — 땅(0)에 끌리면 0 가까이. 기준 ≥ 엉덩이 높이 0.25.
   밑동 들림(첫째 ↔ 셋째 마디 각) · 끝(마지막 마디 꼬리) 높이.
"""
import json
import math
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


WALK = opt("--walk", "Gemew_Walk")
IDLE = opt("--idle", "Gemew_Idle")
OUTJ = opt("--json", "")
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = next(o for o in sc.objects if o.type == "MESH")
pb = arm.pose.bones
TAIL = ["spine.003", "spine.002", "spine.001", "spine", "tail_tip"] + [f"tail_tip.{k:03d}" for k in range(1, 8)]

mat = np.zeros(len(mesh.data.vertices), np.int32)
for p in mesh.data.polygons:
    for vi in p.vertices:
        mat[vi] = p.material_index
rest = np.array([v.co[:] for v in mesh.data.vertices])
TAIL_Y = arm.data.bones["spine.003"].head_local.y + 0.04
BODY = np.where((mat == 0) & (rest[:, 1] < TAIL_Y))[0]
TAILV = np.where((mat == 0) & (rest[:, 1] >= TAIL_Y))[0]


def W(n, tail=False):
    b = pb[n]
    return arm.matrix_world @ (b.tail if tail else b.head)


def points():
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    m = ev.to_mesh()
    co = np.empty(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3).astype(np.float64)
    M = np.array(mesh.matrix_world)
    return co @ M[:3, :3].T + M[:3, 3]


def measure():
    co = points()
    hip = 0.5 * (W("thigh.L") + W("thigh.R"))
    sho = 0.5 * (W("front_thigh.L") + W("front_thigh.R"))
    b = co[BODY]
    cx = 0.5 * (hip.x + sho.x)

    def top(y):
        s = b[(np.abs(b[:, 1] - y) < 0.02) & (np.abs(b[:, 0] - cx) < 0.015)]  # 등 한가운데만(날개 밑동 털 빼고)
        return float(np.percentile(s[:, 2], 99)) if len(s) else float("nan")

    # 등 마루(어깨뼈 위 — spine.007 머리) ↔ 엉덩이 관절: 어깨 관절 자리는 목털 · 결정 목걸이가 솟아 등 선이 아니다
    wy = W("spine.007").y
    th, ts = top(hip.y), top(wy)
    slope_fur = math.degrees(math.atan2(ts - th, hip.y - wy))  # 앞 = −Y — 털 윗선(허벅지 털이 다리를 따라 움직여 흔들림: 참고만)
    p0, p1 = W("spine.004"), W("spine.007")
    slope = math.degrees(math.atan2(p1.z - p0.z, p0.y - p1.y))  # 등뼈 선(골반 ↔ 등 마루) — 기준은 이것의 가만히와의 차
    ym = 0.5 * (hip.y + sho.y)
    mid = b[(np.abs(b[:, 1] - ym) < 0.025) & (np.abs(b[:, 0] - cx) < 0.02)]  # 몸 가운데만(다리 털이 들지 않게)
    belly = float(np.percentile(mid[:, 2], 1)) if len(mid) else float("nan")
    t = co[TAILV]
    t0, t2 = W(TAIL[0]), W(TAIL[2])
    lift = math.degrees(math.atan2(t2.z - t0.z, t2.y - t0.y))
    t6 = W(TAIL[6])
    elev = math.degrees(math.atan2(t6.z - t0.z, t6.y - t0.y))  # 꼬리 들림 각: 밑동 → 가운데 마디 선이 몸 뒤 수평 위로 든 각(90 = 수직)
    legs = {}
    for s in "LR":
        shin = (W(f"front_shin.{s}", True) - W(f"front_shin.{s}")).normalized()
        foot = (W(f"front_foot.{s}", True) - W(f"front_foot.{s}")).normalized()
        legs[f"wrist_{s}"] = math.degrees(shin.angle(foot))  # 앞발목 각(아래팔 ↔ 앞발 뼈)
        for k, n in (("ft", "front_toe"), ("ht", "toe")):
            p = W(f"{n}.{s}", True)
            legs[f"{k}{s}x"], legs[f"{k}{s}y"], legs[f"{k}{s}z"] = p.x, p.y, p.z
    return dict(hip=hip.z, sho=sho.z, top_hip=th, top_sho=ts, slope=slope, slope_fur=slope_fur, belly=belly, head=W("spine.011").z,
                tail_low=float(t[:, 2].min()), tail_lift=lift, tail_elev=elev, tail_base_z=t2.z, tail_tip=W(TAIL[-1], True).z, **legs)


def run(act_name, frames=None):
    act = bpy.data.actions[act_name]
    arm.animation_data_create()
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    rows = []
    for f in (frames if frames is not None else range(f0, f1)):
        sc.frame_set(f)
        rows.append(measure())
    return rows


idle = run(IDLE, [0])[0]
walk = run(WALK)
arr = {k: np.array([r[k] for r in walk]) for k in walk[0]}
res = {
    "idle": {k: round(v * 100, 2) if k not in ("slope", "slope_fur", "tail_lift", "tail_elev") else round(v, 1) for k, v in idle.items()},
    "hip_ratio": round(float(arr["hip"].mean() / idle["hip"]), 3),
    "sho_ratio": round(float(arr["sho"].mean() / idle["sho"]), 3),
    "hip_range_cm": round(float(np.ptp(arr["hip"]) * 100), 2),
    "sho_range_cm": round(float(np.ptp(arr["sho"]) * 100), 2),
    "slope_deg": [round(float(arr["slope"].min()), 1), round(float(arr["slope"].max()), 1), round(float(arr["slope"].mean()), 1)],
    "slope_vs_idle_deg": [round(float(arr["slope"].min() - idle["slope"]), 1), round(float(arr["slope"].max() - idle["slope"]), 1)],
    "belly_cm": round(float(arr["belly"].mean() * 100), 2),
    "head_dz_cm": round(float((arr["head"].mean() - idle["head"]) * 100), 2),
    "head_range_cm": round(float(np.ptp(arr["head"]) * 100), 2),
    "tail_low_cm": round(float(arr["tail_low"].min() * 100), 2),
    "tail_low_ratio": round(float(arr["tail_low"].min() / idle["hip"]), 2),
    "tail_lift_deg": [round(float(arr["tail_lift"].min()), 1), round(float(arr["tail_lift"].max()), 1)],
    "tail_tip_cm": [round(float(arr["tail_tip"].min() * 100), 1), round(float(arr["tail_tip"].max() * 100), 1)],
    "per_frame": {k: [round(float(x) * (1 if k in ("slope", "slope_fur", "tail_lift") else 100), 1) for x in arr[k]] for k in ("hip", "sho", "slope", "slope_fur", "head", "tail_low")},
}
# 다리(기준서 6 절): 앞발목 접힘(휘두름 중 가장 큰 각 − 가만히 각) · 앞발 좌우 간격(두 앞발이 모두 디딘 프레임) · 발 들기
for k in list(res["idle"]):
    if k.startswith(("wrist", "ft", "ht", "tail_base_z")):
        res["idle"].pop(k)
fold = {s: float(arr[f"wrist_{s}"].max() - idle[f"wrist_{s}"]) for s in "LR"}
gap, lift = [], {}
on = {}
for k in ("ftL", "ftR", "htL", "htR"):
    z = arr[k + "z"]
    on[k] = z <= z.min() + 0.004
    lift[k] = float(np.ptp(z) * 100)
both = on["ftL"] & on["ftR"]
gap = np.abs(arr["ftLx"] - arr["ftRx"])[both] if both.any() else np.abs(arr["ftLx"] - arr["ftRx"])
gap_h = np.abs(arr["htLx"] - arr["htRx"])[on["htL"] & on["htR"]] if (on["htL"] & on["htR"]).any() else np.abs(arr["htLx"] - arr["htRx"])
L_LEG = idle["hip"]
res.update({
    "wrist_fold_deg": {s: round(v, 1) for s, v in fold.items()},
    "front_gap_cm": round(float(gap.mean() * 100), 2), "front_gap_L": round(float(gap.mean() / L_LEG), 3),
    "hind_gap_cm": round(float(gap_h.mean() * 100), 2), "hind_gap_L": round(float(gap_h.mean() / L_LEG), 3),
    "foot_lift_cm": {k: round(v, 2) for k, v in lift.items()},
})
print(f"[pose] 다리: 앞발목 접힘 L {res['wrist_fold_deg']['L']}° · R {res['wrist_fold_deg']['R']}° (≥ 90) · 앞발 간격 {res['front_gap_cm']} cm = {res['front_gap_L']} 다리 (≤ 0.15) · "
      f"뒷발 간격 {res['hind_gap_cm']} cm = {res['hind_gap_L']} · 발 들기 {res['foot_lift_cm']} cm(앞 1.6 ~ 2.2 · 뒤 1.8 ~ 2.7)")
# 꼬리 들림 · 위아래 늦음(기준서 2 절 — 갤럽 · 빠른 걸음 꼬리는 뒤 45° 넘게 들고 끝이 늦게 출렁)
nfr = len(arr["tail_tip"])
_lag = int(np.argmax([np.dot(arr["tail_base_z"] - arr["tail_base_z"].mean(), np.roll(arr["tail_tip"] - arr["tail_tip"].mean(), -k)) for k in range(nfr)]))
res.update({"tail_elev_deg": [round(float(arr["tail_elev"].min()), 1), round(float(arr["tail_elev"].max()), 1), round(float(arr["tail_elev"].mean()), 1)],
            "tail_elev_idle_deg": round(float(idle["tail_elev"]), 1), "tail_tip_z_lag_f": _lag if _lag <= nfr // 2 else _lag - nfr,
            "tail_tip_z_range_cm": round(float(np.ptp(arr["tail_tip"]) * 100), 1)})
print(f"[pose] 꼬리: 들림 각 {res['tail_elev_deg']}°(가만히 {res['tail_elev_idle_deg']}°) · 끝 높이 폭 {res['tail_tip_z_range_cm']} cm · 끝 위아래가 밑동보다 {res['tail_tip_z_lag_f']} f 늦음")
ok = res["hip_ratio"] >= 0.97 and abs(res["slope_vs_idle_deg"][0]) <= 3 and abs(res["slope_vs_idle_deg"][1]) <= 3 and res["tail_low_ratio"] >= 0.25
print(f"[pose] 가만히: 엉덩이 {res['idle']['hip']} · 어깨 {res['idle']['sho']} cm · 등 {res['idle']['slope']}° · 배 밑 {res['idle']['belly']} · 머리 {res['idle']['head']} cm · 꼬리 가장 낮음 {res['idle']['tail_low']} cm")
print(f"[pose] 걷기: 엉덩이 비 {res['hip_ratio']} (≥ 0.97) · 어깨 비 {res['sho_ratio']} · 엉덩이 폭 {res['hip_range_cm']} · 어깨 폭 {res['sho_range_cm']} cm · "
      f"등 기울기 {res['slope_deg']}° (±3, 가만히와 차 {res['slope_vs_idle_deg']}) · 배 밑 {res['belly_cm']} cm · 머리 차 {res['head_dz_cm']} · 폭 {res['head_range_cm']} cm · "
      f"꼬리 가장 낮음 {res['tail_low_cm']} cm({res['tail_low_ratio']} 엉덩이 — ≥ 0.25) · 밑동 들림 {res['tail_lift_deg']}° · 끝 높이 {res['tail_tip_cm']} cm — {'통과' if ok else '불통'}")
if OUTJ:
    json.dump(res, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
