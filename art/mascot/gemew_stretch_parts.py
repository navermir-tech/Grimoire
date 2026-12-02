"""젬냥 늘음 부위 나눔 — 99.9 % 늘음 비가 기준(2.0)을 넘는 모서리가 어느 부위인지(막 · 다리 가죽 · 몸통 · 꼬리 · 귀 · 수염 · 얼굴)
(Q360 1 단계 — 메인 「몸에 빨강이 없고 막만 노랑이면 어디가 넘는지」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_stretch_parts.py -- [--actions Gemew_Walk,Gemew_Run] [--limit 2.0] [--step 1]

모서리마다 두 정점에서 가장 큰 무게의 뼈로 부위를 정한다. 「보이는」 = 비가 한도를 넘고 3 mm 넘게 늘어난 모서리.
부위마다(모든 프레임 중 가장 많은 프레임에서) 한도 넘은 모서리 수 · 보이는 수 · 그 부위 99.9 % 비를 적는다.
"""
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


ACTS = opt("--actions", "Gemew_Walk,Gemew_Run,Gemew_FetchCarry").split(",")
LIMIT = float(opt("--limit", "2.0"))
STEP = int(opt("--step", "1"))
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
mesh = next(o for o in scene.objects if o.type == "MESH")
me = mesh.data
n = len(me.vertices)
rest = np.empty(n * 3, np.float32)
me.vertices.foreach_get("co", rest)
rest = rest.reshape(-1, 3).astype(np.float64)
ed = np.empty(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", ed)
ed = ed.reshape(-1, 2)
L0 = np.linalg.norm(rest[ed[:, 0]] - rest[ed[:, 1]], axis=1)
ok = L0 > 1e-5
ed, L0 = ed[ok], L0[ok]
gname = {g.index: g.name for g in mesh.vertex_groups}


def part(nm):
    if nm.startswith("wing") or "membrane" in nm or nm.startswith("tail_fin"):
        return "막(날개 · 귀 막 · 꼬리 지느러미)"
    if nm.startswith(("whisker", "brow_whisker")):
        return "수염"
    if nm.startswith(("lid.", "eye.", "jaw", "lips.", "cheek.")):
        return "얼굴"
    if nm.startswith(("shoulder", "front_thigh", "front_shin", "front_foot", "front_toe", "thigh", "shin", "foot", "toe")):
        return "다리"
    if nm.startswith("ear"):
        return "귀"
    if nm.startswith("tail_tip") or nm in ("spine", "spine.001", "spine.002", "spine.003"):
        return "꼬리"
    return "몸통 · 목 · 머리"


vpart = np.empty(n, object)
for v in me.vertices:
    best, bw = "-", 0.0
    for g in v.groups:
        if g.weight > bw:
            best, bw = gname[g.group], g.weight
    vpart[v.index] = part(best)
# 모서리 부위: 두 끝 중 막이 하나라도 있으면 막(막 · 몸 이음은 막이 늘어나는 몫), 아니면 첫 정점
ep = np.where((vpart[ed[:, 0]] == "막(날개 · 귀 막 · 꼬리 지느러미)") | (vpart[ed[:, 1]] == "막(날개 · 귀 막 · 꼬리 지느러미)"),
              "막(날개 · 귀 막 · 꼬리 지느러미)", vpart[ed[:, 0]])
parts = sorted(set(ep))
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
for an in ACTS:
    act = bpy.data.actions.get(an)
    if act is None:
        continue
    arm.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    res = {p: [0, 0, 0.0] for p in parts}
    allr = []
    for f in range(f0, f1 + 1, STEP):
        scene.frame_set(f)
        ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        co = np.empty(n * 3, np.float32)
        m.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        co = co.reshape(-1, 3)
        L = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
        r = L / L0
        grow = (L - L0) * 1000
        allr.append(r)
        for p in parts:
            mk = ep == p
            o = (r > LIMIT) & mk
            res[p][0] = max(res[p][0], int(o.sum()))
            res[p][1] = max(res[p][1], int((o & (grow > 3.0)).sum()))
            res[p][2] = max(res[p][2], float(np.percentile(r[mk], 99.9)) if mk.any() else 0.0)
    R = np.concatenate(allr)
    noM = np.concatenate([r[ep != "막(날개 · 귀 막 · 꼬리 지느러미)"] for r in allr])
    print(f"[parts] {an}: 전체 99.9 % {np.percentile(R, 99.9):.2f} · 막 뺀 99.9 % {np.percentile(noM, 99.9):.2f} (한도 {LIMIT})")
    for p in parts:
        a, b, c = res[p]
        print(f"[parts]   {p}: 한도 넘음 {a} · 보이는(>3 mm) {b} · 99.9 % {c:.2f}")
