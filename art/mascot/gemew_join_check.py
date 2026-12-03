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
# "이름@프레임" = 그 프레임(되풀이 걷기에 0 아닌 위상으로 들고 남 — 루트 곡선 표 walk_to · walk_from)
sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.abspath(__file__)))
import gemew_root_motion as _rm  # noqa: E402
_WT = _rm.spec("WalkStart").get("walk_to", 0)
ONE = [("Idle", "WalkStart"), ("WalkStart", f"Walk@{_WT}"), ("Walk@0", "WalkStop"), ("WalkStop", "Idle"),
       (f"Walk@{_rm.spec('WalkStopR')['walk_from']}", "WalkStopR"), ("WalkStopR", "Idle"),
       ("Idle", "TurnL"), ("TurnL", "Idle"), ("Idle", "TurnR"), ("TurnR", "Idle"),
       ("Idle", "TurnL60"), ("TurnL60", "Idle"), ("Idle", "TurnR60"), ("TurnR60", "Idle"), ("Idle", "TurnL30"), ("TurnL30", "Idle"), ("Idle", "TurnR30"), ("TurnR30", "Idle"),
       ("Sit", "SitUp"), ("SitUp", "Idle"), ("Idle", "SitDown"), ("SitDown", "Sit"),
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
    a, fa = (a.split("@")[0], int(a.split("@")[1])) if "@" in a else (a, None)
    b, fb = (b.split("@")[0], int(b.split("@")[1])) if "@" in b else (b, None)
    ea, eb = ends(a), ends(b)
    if not ea or not eb:
        print(f"[join] 동작 없음 {a} → {b}")
        continue
    j = jump(state(a, fa if fa is not None else (ea[1] if a not in LOOPS else ea[0])), state(b, fb if fb is not None else eb[0]))
    out["one"][f"{a}>{b}" + (f"@{fb}" if fb is not None else "")] = j
    ok = "✅" if j["max_cm"] <= 1.0 else "❌"
    la = f"f{fa}" if fa is not None else ('끝' if a not in LOOPS else '첫')
    lb = f"f{fb}" if fb is not None else '첫'
    print(f"[join] {a} {la} → {b} {lb}: 가장 큰 튐 {j['max_cm']} cm · 99 % {j['p99_cm']} · 엉덩이 {j['hip_cm']:+} · 가슴 {j['chest_cm']:+} cm · "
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
# 4. 뛰어오르기 · 내려앉기 자세(메인 12-03 내려앉기 제동 검토 — 「공중에 막대처럼 선 고양이」 · 줄처럼 늘어진 꼬리 · 두 프레임에 50° 눕기):
#    등 선 기울기(수평에서, 코가 위 +) ≤ 떠 있기 평균 + 8°(메인 「떠 있기 22° + 8°」 — 22° 는 뿌리 숙임이고 보이는 등 선은 떠 있기에서 이미 30° 안팎이라
#    떠 있기에서 잰 값에 8° 를 더함), 프레임 사이 기울기 변화 ≤ 10°, 머리 ~ 꼬리 끝 직선이 수직에서 35° 안으로 들어오는 프레임 0.
#    내려앉기 공중 프레임(앞발이 땅 위 1 cm 넘음): 보이는 꼬리 선(뿌리 → 8 째 마디) − 등 선 ≥ −25°, 꼬리 휨(끝 1/4 − 보이는 꼬리 선) ≥ 30°(S 자),
#    뒷다리 무릎(허벅지 ↔ 정강이) · 뒷발목(정강이 ↔ 발) 굽힘이 떠 있기 평균보다 10° 넘게 펴지지 않음.
HEAD_B = "spine.011"


def bend(a, b):
    u = (W(a, True) - W(a)).normalized()
    v = (W(b, True) - W(b)).normalized()
    return math.degrees(math.acos(max(-1.0, min(1.0, u.dot(v)))))


def pose_rows(name):
    e = ends(name)
    if not e or use(name) is None:
        return []
    rows = []
    for f in range(e[0], e[1] + 1):
        sc.frame_set(f)
        hip, chest = W("spine.004"), W("spine.008")
        bl = elev_back(hip - chest)
        mid = elev_back(W(TAIL[7]) - W(TAIL[0]))
        tq = elev_back(W(TAIL[-1], True) - W(TAIL[9]))
        ht = W(TAIL[-1], True) - W(HEAD_B, True)
        vert = math.degrees(math.atan2(math.hypot(ht.x, ht.y), abs(ht.z)))
        knee = [bend(f"thigh.{s}", f"shin.{s}") for s in ("L", "R")]
        ankle = [bend(f"shin.{s}", f"foot.{s}") for s in ("L", "R")]
        ftoe = min(W(f"front_toe.{s}", True).z for s in ("L", "R"))
        rows.append(dict(f=f, tilt=-bl, mid=mid - bl, bendt=tq - mid, vert=vert, knee=knee, ankle=ankle, ftoe=ftoe))
    return rows


out["pose"] = {}
hv = pose_rows("Hover")
if hv:
    hv = hv[:-1]
    H_TILT = float(np.mean([r["tilt"] for r in hv]))
    H_KNEE = float(np.mean([np.mean(r["knee"]) for r in hv]))
    H_ANK = float(np.mean([np.mean(r["ankle"]) for r in hv]))
    print(f"[pose] 떠 있기 기준: 등 선 기울기 평균 {H_TILT:.1f}° → 한도 {H_TILT + 8:.1f}° · 무릎 굽힘 {H_KNEE:.1f}° · 뒷발목 {H_ANK:.1f}°")
    for name in ("TakeOff", "Land"):
        rows = pose_rows(name)
        if not rows:
            continue
        bad_tilt = [r["f"] for r in rows if r["tilt"] > H_TILT + 8]
        rate = [abs(b["tilt"] - a["tilt"]) for a, b in zip(rows, rows[1:])]
        bad_rate = [rows[i + 1]["f"] for i, d in enumerate(rate) if d > 10]
        bad_vert = [r["f"] for r in rows if r["vert"] < 35]
        res = dict(tilt_max=round(max(r["tilt"] for r in rows), 1), rate_max=round(max(rate), 1), vert_min=round(min(r["vert"] for r in rows), 1),
                   bad_tilt=bad_tilt, bad_rate=bad_rate, bad_vert=bad_vert)
        line = (f"[pose] {name}: 등 선 기울기 최대 {res['tilt_max']}°(한도 {H_TILT + 8:.1f}) · 프레임당 변화 최대 {res['rate_max']}°(한도 10) · "
                f"머리 ~ 꼬리 끝 직선 수직에서 최소 {res['vert_min']}°(한도 35)")
        ok = not (bad_tilt or bad_rate or bad_vert)
        if name == "Land":
            air = [r for r in rows if r["ftoe"] > 0.01]
            bad_mid = [r["f"] for r in air if r["mid"] < -25]
            bad_bend = [r["f"] for r in air if r["bendt"] < 30]
            bad_knee = [r["f"] for r in air if min(r["knee"]) < H_KNEE - 10 or min(r["ankle"]) < H_ANK - 10]
            res.update(air=len(air), mid_min=round(min(r["mid"] for r in air), 1), bend_min=round(min(r["bendt"] for r in air), 1),
                       knee_min=round(min(min(r["knee"]) for r in air), 1), ankle_min=round(min(min(r["ankle"]) for r in air), 1),
                       bad_mid=bad_mid, bad_bend=bad_bend, bad_knee=bad_knee)
            line += (f"\n[pose]   공중 {len(air)} 프레임: 꼬리 선 − 등 선 최소 {res['mid_min']}°(≥ −25) · 꼬리 휨 최소 {res['bend_min']}°(≥ 30) · "
                     f"무릎 굽힘 최소 {res['knee_min']}°(≥ {H_KNEE - 10:.1f}) · 뒷발목 최소 {res['ankle_min']}°(≥ {H_ANK - 10:.1f})")
            ok = ok and not (bad_mid or bad_bend or bad_knee)
        out["pose"][name] = res
        bads = {k: v for k, v in res.items() if k.startswith("bad_") and v}
        print(line + (" ✅" if ok else f" ❌ {bads}"))
        if "--rows" in argv:
            for r in rows:
                print(f"[pose]   {name} f{r['f']:02d} 기울기 {r['tilt']:6.1f} · 꼬리 선 {r['mid']:6.1f} · 휨 {r['bendt']:6.1f} · 수직에서 {r['vert']:5.1f} · "
                      f"무릎 {min(r['knee']):5.1f} · 발목 {min(r['ankle']):5.1f} · 앞발 {r['ftoe'] * 100:5.1f} cm")
if OUTJ:
    json.dump(out, open(OUTJ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
