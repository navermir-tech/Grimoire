"""젬냥 동작 이음 검사(메인 12-03 「걷기 ↔ 트롯 ↔ 갤럽, 땅 ↔ 날기의 이음에서 자세(엉덩이 높이 · 꼬리 바탕)가 튀지 않는지」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_join_check.py -- [--json <결과.json>]

1. 한 번 동작의 이음(앞 동작 끝 프레임 → 다음 동작 첫 프레임 — 게임에서 그대로 이어 틂): 몸 정점이 가장 크게 튄 거리 · 99 % 거리(cm),
   엉덩이(spine.004 머리) · 가슴(spine.008 머리) 높이 차, 꼬리 끝(골반 기준) 자리 차. 기준: 가장 큰 튐 ≤ 1 cm.
2. 되풀이 동작의 이음매(끝 프레임 = 첫 프레임이어야): 같은 잣대.
3. 걸음 사이(블렌드 — 게임이 속도에 따라 섞음): 한 주기 평균의 엉덩이 높이 · 가슴 높이 · 등 선 각 · 보이는 꼬리 선(뿌리 → 8 째 마디) − 등 선 ·
   꼬리 끝 높이(골반 기준)의 차. 기준: 엉덩이 · 가슴 높이 차 ≤ 1 cm(바탕 자세가 같아 섞어도 몸이 오르내리지 않음). 꼬리 각 차는 적어 둠
   (트롯 · 갤럽은 꼬리를 속도와 함께 드는 것이 기준서 — 차가 있는 것이 맞다).
"""
import json
import math
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUTJ = argv[argv.index("--json") + 1] if "--json" in argv else ""
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = next(o for o in sc.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers))
pb = arm.pose.bones
TAIL = ["spine.003", "spine.002", "spine.001", "spine", "tail_tip"] + [f"tail_tip.{k:03d}" for k in range(1, 8)]
ONE = [("Idle", "WalkStart"), ("WalkStart", "Walk"), ("Walk", "WalkStop"), ("WalkStop", "Idle"),
       ("Idle", "TurnL"), ("TurnL", "Idle"), ("Idle", "TurnR"), ("TurnR", "Idle"),
       ("Idle", "TakeOff"), ("TakeOff", "Hover"), ("Hover", "Land"), ("Land", "Idle")]
LOOPS = ["Idle", "Walk", "Trot", "Run", "Hover", "FlyForward", "Glide"]
GAITS = [("Walk", "Trot"), ("Trot", "Run"), ("Idle", "Walk"), ("Hover", "FlyForward"), ("FlyForward", "Glide")]
arm.animation_data_create()
for tr in arm.animation_data.nla_tracks:
    tr.mute = True


def use(name):
    act = bpy.data.actions.get(f"Gemew_{name}")
    if act is None:
        return None
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    return act


def W(n, tail=False):
    b = pb[n]
    return arm.matrix_world @ (b.tail if tail else b.head)


def elev_back(v):
    return math.degrees(math.atan2(v.z, v.y))


def state(name, f):
    """동작 name 의 프레임 f: 몸 정점(월드) · 엉덩이 · 가슴 높이 · 등 선 각 · 보이는 꼬리 선 − 등 선 · 꼬리 끝(골반 기준)."""
    if use(name) is None:
        return None
    sc.frame_set(f)
    dg = bpy.context.evaluated_depsgraph_get()
    ev = mesh.evaluated_get(dg)
    me = ev.to_mesh()
    co = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get("co", co)
    ev.to_mesh_clear()
    co = co.reshape(-1, 3) @ np.array(mesh.matrix_world.to_3x3()).T + np.array(mesh.matrix_world.translation)
    hip, chest = W("spine.004"), W("spine.008")
    bl = elev_back(hip - chest)
    return dict(co=co, hip=hip.z, chest=chest.z, back=bl, tail=elev_back(W(TAIL[7]) - W(TAIL[0])) - bl,
                tip=np.array((W(TAIL[-1], True) - hip)[:]))


def jump(a, b):
    d = np.linalg.norm(a["co"] - b["co"], axis=1) * 100
    return dict(max_cm=round(float(d.max()), 2), p99_cm=round(float(np.percentile(d, 99)), 2),
                hip_cm=round((b["hip"] - a["hip"]) * 100, 2), chest_cm=round((b["chest"] - a["chest"]) * 100, 2),
                tail_deg=round(b["tail"] - a["tail"], 1), tip_cm=round(float(np.linalg.norm(b["tip"] - a["tip"])) * 100, 2))


def ends(name):
    act = bpy.data.actions.get(f"Gemew_{name}")
    return (int(act.frame_range[0]), int(act.frame_range[1])) if act else None


out = {"one": {}, "seam": {}, "gait": {}}
for a, b in ONE:
    ea, eb = ends(a), ends(b)
    if not ea or not eb:
        print(f"[join] 동작 없음 {a} → {b}")
        continue
    j = jump(state(a, ea[1] if a not in LOOPS else ea[0]), state(b, eb[0]))
    out["one"][f"{a}>{b}"] = j
    ok = "✅" if j["max_cm"] <= 1.0 else "❌"
    print(f"[join] {a} {'끝' if a not in LOOPS else '첫'} → {b} 첫: 가장 큰 튐 {j['max_cm']} cm · 99 % {j['p99_cm']} · 엉덩이 {j['hip_cm']:+} · 가슴 {j['chest_cm']:+} cm · "
          f"꼬리 선 {j['tail_deg']:+}° · 꼬리 끝 {j['tip_cm']} cm {ok}")
for n in LOOPS:
    e = ends(n)
    if not e:
        continue
    j = jump(state(n, e[1]), state(n, e[0]))
    out["seam"][n] = j
    print(f"[join] 되풀이 {n} 끝 = 첫: 가장 큰 튐 {j['max_cm']} cm {'✅' if j['max_cm'] <= 1.0 else '❌'}")
mean = {}
for n in LOOPS:
    e = ends(n)
    if not e:
        continue
    ss = [state(n, f) for f in range(e[0], e[1])]
    mean[n] = dict(hip=np.mean([s["hip"] for s in ss]), chest=np.mean([s["chest"] for s in ss]), back=np.mean([s["back"] for s in ss]),
                   tail=np.mean([s["tail"] for s in ss]), tipz=np.mean([s["tip"][2] for s in ss]))
for a, b in GAITS:
    if a not in mean or b not in mean:
        continue
    A, B = mean[a], mean[b]
    j = dict(hip_cm=round((B["hip"] - A["hip"]) * 100, 2), chest_cm=round((B["chest"] - A["chest"]) * 100, 2), back_deg=round(B["back"] - A["back"], 1),
             tail_deg=round(B["tail"] - A["tail"], 1), tipz_cm=round((B["tipz"] - A["tipz"]) * 100, 2))
    out["gait"][f"{a}~{b}"] = j
    ok = "✅" if abs(j["hip_cm"]) <= 1.0 and abs(j["chest_cm"]) <= 1.0 else "⚠"
    print(f"[join] 걸음 {a} ~ {b}(한 주기 평균): 엉덩이 {j['hip_cm']:+} · 가슴 {j['chest_cm']:+} cm · 등 선 {j['back_deg']:+}° · 꼬리 선 {j['tail_deg']:+}° · "
          f"꼬리 끝 높이 {j['tipz_cm']:+} cm {ok}")
if OUTJ:
    json.dump(out, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
