"""젬냥 날기 꼬리 · 뒷다리 검사(기준서 4-2 ① ② ⑦ ⑧ — 메인 12-03 「날기 꼬리 + 뒷다리」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_fly_check.py -- [--actions Gemew_FlyForward,Gemew_Glide] [--beats 3,1] [--json <결과.json>]

재는 것(동작의 모든 프레임):
1. 등 선: 골반(spine.004 머리) ↔ 가슴(spine.008 머리)을 뒤로 이은 방향. 각은 수평에서 위(+) · 아래(−), 뒤를 보는 쪽으로.
2. 꼬리 밑동: 꼬리 첫 마디 머리 ↔ 다섯째 마디 머리 방향의 각 − 등 선 각. 밑동 네 마디는 쉰 자세에서 −66° 로 처져 털 속에 묻혀 있어
   보이는 꼬리 선과 다르다 — ① 「등 선을 이어 뒤로」는 「보이는 꼬리 선」(뿌리 → 끝 · 뿌리 → 가운데)으로 본다.
   꼬리 끝 1/4: 열째 마디 머리 ↔ 끝 마디 꼬리 방향의 각 − 등 선 각(① 「끝 1/4 만 살짝 위」).
3. 날갯짓 출렁(②): 밑동 각 · 끝 높이(골반 기준)를 날갯짓 박자의 첫째 고조파로 맞춰 폭 · 가장 위 위상(박자 몫, 0 = 위 날개 내리치기 시작)을 낸다.
   끝 1/4 방향도 같이 맞춰, 끝이 밑동보다 늦은 몫(박자) — 기준 ≈ 0.25. 내리치기 가운데는 0.2.
4. 뒷다리(⑦): 엉덩이(허벅지 머리) → 발가락 끝 방향이 수직 아래에서 뒤로 몇 도(기준 ≥ 45°), 허벅지만의 각(기준 30 ~ 35°).
5. 1 초 넘게 같은 모양 없음(⑧): 꼬리 끝(골반 기준)이 연속 1 초 동안 1 cm 안에 머무는 구간이 있으면 표시.
"""
import json
import math
import sys

import bpy
import numpy as np
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


ACTS = opt("--actions", "Gemew_FlyForward,Gemew_Glide").split(",")
BEATS = [float(x) for x in opt("--beats", "3,1").split(",")]
OUTJ = opt("--json", "")
sc = bpy.context.scene
FPS = sc.render.fps / sc.render.fps_base
arm = next(o for o in sc.objects if o.type == "ARMATURE")
pb = arm.pose.bones
TAIL = ["spine.003", "spine.002", "spine.001", "spine", "tail_tip"] + [f"tail_tip.{k:03d}" for k in range(1, 8)]


def W(n, tail=False):
    b = pb[n]
    return arm.matrix_world @ (b.tail if tail else b.head)


def elev_back(v):
    """뒤(+Y)를 보는 방향의 수평에서 위 각(도)."""
    return math.degrees(math.atan2(v.z, v.y))


def harmonic(vals, beats):
    """되풀이 값의 날갯짓 박자 첫째 고조파: (폭, 가장 위 위상 — 박자 몫)."""
    n = len(vals)
    t = np.arange(n) / n
    w = 2 * math.pi * beats * t
    a = 2 * np.mean(vals * np.cos(w))
    b = 2 * np.mean(vals * np.sin(w))
    amp = math.hypot(a, b)
    ph = (math.atan2(b, a) / (2 * math.pi)) % 1.0
    return amp, ph


arm.animation_data_create()
for tr in arm.animation_data.nla_tracks:
    tr.mute = True
out = {}
for an, beats in zip(ACTS, BEATS + [BEATS[-1]] * len(ACTS)):
    act = bpy.data.actions.get(an)
    if act is None:
        print(f"[fly] 동작 없음 {an}")
        continue
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    frames = list(range(f0, f1))  # 되풀이 — 끝 프레임 = 첫 프레임
    back, base, tipq, tip_h, legs, thigh, tip_rel, chord, mid = [], [], [], [], [], [], [], [], []
    for f in frames:
        sc.frame_set(f)
        hip, chest = W("spine.004"), W("spine.008")
        bl = elev_back(hip - chest)
        back.append(bl)
        base.append(elev_back(W(TAIL[4]) - W(TAIL[0])) - bl)
        tipq.append(elev_back(W(TAIL[-1], True) - W(TAIL[9])) - bl)
        chord.append(elev_back(W(TAIL[-1], True) - W(TAIL[0])) - bl)
        mid.append(elev_back(W(TAIL[7]) - W(TAIL[0])) - bl)
        tp = W(TAIL[-1], True) - hip
        tip_h.append(tp.z)
        tip_rel.append(tp[:])
        la = []
        ta = []
        for s in ("L", "R"):
            v = W(f"toe.{s}", True) - W(f"thigh.{s}")
            la.append(math.degrees(math.atan2(v.y, -v.z)))
            u = W(f"thigh.{s}", True) - W(f"thigh.{s}")
            ta.append(math.degrees(math.atan2(u.y, -u.z)))
        legs.append(la)
        thigh.append(ta)
    base, tipq, tip_h = np.array(base), np.array(tipq), np.array(tip_h)
    legs, thigh = np.array(legs), np.array(thigh)
    ba, bph = harmonic(base - base.mean(), beats)
    ha, hph = harmonic(tip_h - tip_h.mean(), beats)
    qa, qph = harmonic(tipq - tipq.mean(), beats)
    lag = (qph - bph) % 1.0  # 끝 1/4 방향의 가장 위 − 밑동 가장 위(끝 높이는 밑동 돎을 바로 받아 늦음이 묻힘)
    # ⑧: 1 초 넘게 끝이 1 cm 안에 머무는 구간(되풀이로 두 바퀴 이어 봄)
    pts = np.array(tip_rel)
    n = len(pts)
    win = int(round(FPS))
    still = False
    if n >= 2:
        pp = np.concatenate([pts, pts, pts])
        for i in range(n):
            seg_ = pp[i:i + win + 1]
            if len(seg_) > win and np.max(np.linalg.norm(seg_ - seg_.mean(0), axis=1)) < 0.01:
                still = True
                break
    r = dict(frames=n, back=[round(float(min(back)), 1), round(float(max(back)), 1)],
             base_rel=[round(float(base.min()), 1), round(float(base.max()), 1), round(float(base.mean()), 1)],
             tipq_rel=[round(float(tipq.min()), 1), round(float(tipq.max()), 1), round(float(tipq.mean()), 1)],
             base_amp=round(ba, 1), base_peak=round(bph, 2), tip_h_amp_cm=round(ha * 100, 1), tip_amp=round(qa, 1), tip_peak=round(qph, 2), tip_lag=round(lag, 2),
             hind_toe=[round(float(legs.min()), 1), round(float(legs.max()), 1)], hind_thigh=[round(float(thigh.min()), 1), round(float(thigh.max()), 1)],
             still_1s=still, chord_rel=[round(float(min(chord)), 1), round(float(max(chord)), 1), round(float(np.mean(chord)), 1)],
             mid_rel=[round(float(min(mid)), 1), round(float(max(mid)), 1), round(float(np.mean(mid)), 1)])
    out[an] = r
    print(f"[fly] {an}: {n} f · 박자 {beats:g} · 등 선 {r['back'][0]} ~ {r['back'][1]}° · 꼬리 밑동 − 등 선 {r['base_rel'][0]} ~ {r['base_rel'][1]}°(평균 {r['base_rel'][2]}, 기준 −5 ~ +5) · "
          f"끝 1/4 − 등 선 {r['tipq_rel'][0]} ~ {r['tipq_rel'][1]}°(평균 {r['tipq_rel'][2]})")
    print(f"[fly]   보이는 꼬리 선: 뿌리 → 끝 − 등 선 {r['chord_rel'][0]} ~ {r['chord_rel'][1]}°(평균 {r['chord_rel'][2]}) · 뿌리 → 가운데(8 째 마디) {r['mid_rel'][0]} ~ {r['mid_rel'][1]}°(평균 {r['mid_rel'][2]})")
    print(f"[fly]   날갯짓 출렁: 밑동 ±{r['base_amp']}°(기준 5 ~ 10) · 가장 위 박자 {r['base_peak']}(내리치기 가운데 0.2) · "
          f"끝 1/4 ±{r['tip_amp']}°(기준 10 ~ 20) · 가장 위 {r['tip_peak']} · 끝 높이 ±{r['tip_h_amp_cm']} cm · 끝 늦음 {r['tip_lag']} 박자(기준 ≈ 0.25) · 1 초 같은 모양 {'있음 ❌' if still else '없음'}")
    print(f"[fly]   뒷다리: 엉덩이 → 발끝 수직에서 뒤로 {r['hind_toe'][0]} ~ {r['hind_toe'][1]}°(기준 ≥ 45) · 허벅지 {r['hind_thigh'][0]} ~ {r['hind_thigh'][1]}°(30 ~ 35)")
if OUTJ:
    json.dump(out, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
