"""젬냥 걸음이 고양이로 읽히는가 — 숫자 넷(Q360 1 단계, docs/art/mascot-3d.md 「리깅」 · rigging-guide 「고양이 걸음」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_gait_metrics.py -- [--actions Gemew_Walk,Gemew_Run] [--json <결과.json>]

동작마다(되풀이 한 주기):
1. 머리 높이 흔들림 — 머리 뼈(spine.011) 머리 높이의 최대 − 최소(cm). 고양이 걷기 기준 ±1 cm 안(= 폭 2 cm 이하).
2. 어깨뼈 구름 — shoulder.<L|R> 뼈가 몸(spine.008) 기준으로 앞뒤로 돈 각의 폭(도). 고양이 걷기 기준 12 ~ 15° 안팎(조사 — 견갑골이 앞다리와 함께 구름).
3. 뒷발이 앞발 자리를 디딤 — 같은 쪽 뒷발이 땅에 닿은 자리와, 바로 앞에 같은 쪽 앞발이 디뎠던 자리 사이 거리(cm, 땅 속도로 옮겨 월드 자리로).
   고양이(직접 디딤 — direct register) 기준 발 볼 길이 안팎.
4. 꼬리 늦음 — 꼬리 밑동 쪽(spine.002 머리)과 끝(꼬리 마지막 뼈 꼬리)의 옆 자리 흔들림의 교차 상관이 가장 큰 늦음(프레임).
   고양이 기준 끝이 밑동보다 몇 프레임 늦게 따라옴(4 f 안팎). 골반(spine.004) 흔들림을 더한 각 — 눈에 보이는 「몸을 따라오는 꼬리」.
"""
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


ACTS = opt("--actions", "Gemew_Walk,Gemew_Run").split(",")
OUTJ = opt("--json", "")
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
pb = arm.pose.bones
sc = bpy.context.scene
TAILB = [b.name for b in arm.data.bones if b.name.startswith("tail_tip")] or ["spine"]
TAIL_END = sorted(TAILB)[-1]
FEET = {"L": ("front_toe.L", "toe.L"), "R": ("front_toe.R", "toe.R")}


def W(n, tail=False):
    b = pb[n]
    return arm.matrix_world @ (b.tail if tail else b.head)


def rel_angle(child, parent, axis):
    """child 뼈 방향(머리 → 꼬리)이 parent 돌림을 뺀 몸 기준에서 쉰 자세 방향과 이루는 각(도) — axis "x" = 옆에서 본 앞뒤(위아래) 각, "z" = 위에서 본 옆 각."""
    Rp = (arm.matrix_world @ pb[parent].matrix).to_3x3().normalized()
    Rp0 = (arm.matrix_world @ arm.data.bones[parent].matrix_local).to_3x3().normalized()
    Q = Rp0 @ Rp.inverted()
    d = Q @ (W(child, tail=True) - W(child))
    b = arm.data.bones[child]
    d0 = arm.matrix_world.to_3x3() @ (b.tail_local - b.head_local)
    if axis == "x":
        a, a0 = math.atan2(d.z, math.hypot(d.x, d.y)), math.atan2(d0.z, math.hypot(d0.x, d0.y))
    else:  # 옆 각 = 옆 성분의 기울기(asin — 말아 올린 꼬리 끝이 거꾸로 서도 감기지 않게)
        a, a0 = math.asin(max(-1.0, min(1.0, d.x / max(d.length, 1e-9)))), math.asin(max(-1.0, min(1.0, d0.x / max(d0.length, 1e-9))))
    return math.degrees(a - a0)


out = {}
for an in ACTS:
    act = bpy.data.actions.get(an)
    if act is None:
        print(f"[gait] 동작 없음 {an}")
        continue
    arm.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    frames = list(range(f0, f1))  # 되풀이 — 끝 프레임 = 첫 프레임
    head_z, sh = [], {"L": [], "R": []}
    base_yaw, tip_yaw = [], []
    toes = {n: [] for s in FEET for n in FEET[s]}
    for f in frames:
        sc.frame_set(f)
        head_z.append(W("spine.011").z)
        for s in "LR":
            sh[s].append(rel_angle(f"shoulder.{s}", "spine.008", "x"))
        base_yaw.append(W("spine.002").x)  # 꼬리 둘째 마디 머리의 옆 자리 — 눈에 보이는 꼬리 흔들림(각은 말아 올린 끝에서 뜻이 흐려짐)
        tip_yaw.append(W(TAIL_END, tail=True).x)
        for n in toes:
            p = W(n, tail=True)
            toes[n].append((p.x, p.y, p.z))
    n = len(frames)
    fps = sc.render.fps
    # 땅 속도: 디딘(가장 낮은 40 %) 발이 뒤로 가는 빠르기의 가운데 값(제자리 동작)
    vs = []
    for nm, tr in toes.items():
        tr = np.array(tr)
        low = tr[:, 2] <= np.percentile(tr[:, 2], 40)
        for i in range(n):
            j = (i + 1) % n
            if low[i] and low[j]:
                vs.append((tr[j, 1] - tr[i, 1]) * fps)
    v = float(np.median(vs)) if vs else 0.0  # +Y(뒤)로 가는 빠르기 = 몸이 앞(−Y)으로 가는 빠르기
    # 디딤 시작(땅 높이 + 0.4 cm 안으로 내려온 첫 프레임) 자리를 월드로(몸이 앞으로 v·t 만큼 감 — 발 자리 y − v·t)
    def touchdowns(nm):
        tr = np.array(toes[nm])
        g = tr[:, 2].min() + 0.004
        on = tr[:, 2] <= g
        tds = []
        for k in range(2 * n):  # 두 주기를 펼쳐 이어지는 디딤을 잡음
            i, j = k % n, (k - 1) % n
            if on[i] and not on[j]:
                tds.append((k, tr[i, 1] - v * k / fps, tr[i, 0]))
        return tds
    reg = []
    for s, (fr, hd) in FEET.items():
        ft, ht = touchdowns(fr), touchdowns(hd)
        for k, y, x in ht:
            prev = [(kk, yy, xx) for kk, yy, xx in ft if kk <= k]
            if prev:
                kk, yy, xx = prev[-1]
                reg.append(math.hypot(y - yy, x - xx) * 100)
    by, ty = np.array(base_yaw), np.array(tip_yaw)
    by, ty = by - by.mean(), ty - ty.mean()
    lag = 0
    if by.std() > 1e-3 and ty.std() > 1e-3:
        cc = [float(np.dot(by, np.roll(ty, -L))) for L in range(n)]
        lag = int(np.argmax(cc))
        lag = lag if lag <= n // 2 else lag - n
    r = {"frames": n, "ground_cm_s": abs(v) * 100,
         "head_range_cm": float(np.ptp(head_z) * 100),
         "head_z_cm": [round(float((z - np.mean(head_z)) * 100), 2) for z in head_z],  # 머리 높이 궤적(평균 기준, 프레임마다)
         "scapula_deg": {s: float(np.ptp(sh[s])) for s in "LR"},
         "hind_in_fore_cm": [round(x, 1) for x in reg],
         "tail_lag_f": lag, "tail_tip_sway_cm": float(np.ptp(tip_yaw) * 100), "tail_base_sway_cm": float(np.ptp(base_yaw) * 100)}
    out[an] = r
    print(f"[gait] {an}: {n} f · 땅 속도 {r['ground_cm_s']:.0f} cm/s · 머리 높이 폭 {r['head_range_cm']:.1f} cm · 어깨뼈 구름 L {r['scapula_deg']['L']:.1f}° R {r['scapula_deg']['R']:.1f}°"
          f" · 뒷발 ↔ 앞발 자리 {r['hind_in_fore_cm']} cm · 꼬리 끝 늦음 {lag} f(옆 흔들림 밑동 {r['tail_base_sway_cm']:.1f} · 끝 {r['tail_tip_sway_cm']:.1f} cm)")
if OUTJ:
    json.dump(out, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
