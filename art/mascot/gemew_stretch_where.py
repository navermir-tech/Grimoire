"""젬냥 늘음 자리 짚기(2 단계 무게 손질 — 메인 12-03): 한도를 넘는 모서리를 「두 끝의 주 무게 뼈 짝」으로 묶어
어느 뼈 사이 털이 늘어나는지 · 몇 개 · 가장 큰 비 · 쉰 자세 자리(가운데)를 적는다. 막(날개 · 귀 막 · 꼬리 지느러미)은 뺀다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b <SK_Gemew.blend> -P art/mascot/gemew_stretch_where.py --
        [--actions Gemew_Walk,Gemew_Trot] [--limit 2.0] [--top 12] [--json <결과.json>] [--vgroups <저장.npz>]

--vgroups: 한도 넘은 모서리 정점 번호 · 그 모서리의 비를 npz 로(무게 손질 도구가 그 자리만 고치게).
"""
import json
import sys
from collections import defaultdict

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


ACTS = opt("--actions", "Gemew_Walk,Gemew_Trot,Gemew_Run").split(",")
LIMIT = float(opt("--limit", "2.0"))
TOP = int(opt("--top", "12"))
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = next(o for o in sc.objects if o.type == "MESH")
me = mesh.data
n = len(me.vertices)
rest = np.empty(n * 3, np.float32)
me.vertices.foreach_get("co", rest)
rest = rest.reshape(-1, 3).astype(np.float64)
ed = np.empty(len(me.edges) * 2, np.int64)
me.edges.foreach_get("vertices", ed)
ed = ed.reshape(-1, 2)
L0 = np.linalg.norm(rest[ed[:, 0]] - rest[ed[:, 1]], axis=1)
keep = L0 > 1e-5
mat = np.zeros(n, np.int32)
for p in me.polygons:
    for vi in p.vertices:
        mat[vi] = p.material_index
keep &= (mat[ed[:, 0]] == 0) & (mat[ed[:, 1]] == 0)  # 몸 재질만
ed, L0 = ed[keep], L0[keep]
gname = {g.index: g.name for g in mesh.vertex_groups}
dom = np.empty(n, object)
for v in me.vertices:
    best, bw = "-", 0.0
    for g in v.groups:
        if g.weight > bw:
            best, bw = gname[g.group], g.weight
    dom[v.index] = best
arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    tr.mute = True
out = {}
save_e, save_r = [], []
for an in ACTS:
    act = bpy.data.actions.get(an)
    if act is None:
        print(f"[where] 동작 없음 {an}")
        continue
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    rmax = np.zeros(len(ed))
    fmax = np.zeros(len(ed), np.int32)
    per_f = {}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        co = np.empty(n * 3, np.float32)
        m.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        co = co.reshape(-1, 3)
        r = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1) / L0
        per_f[f] = (int((r > LIMIT).sum()), float(np.percentile(r, 99.9)))
        up = r > rmax
        rmax[up], fmax[up] = r[up], f
    bad = np.where(rmax > LIMIT)[0]
    groups = defaultdict(list)
    for e in bad:
        a, b = sorted((dom[ed[e, 0]], dom[ed[e, 1]]))
        groups[(a, b)].append(e)
    rows = sorted(groups.items(), key=lambda kv: -len(kv[1]))
    p999 = float(np.percentile(rmax, 99.9))
    worst = max(per_f, key=lambda k: per_f[k][0])
    print(f"[where] {an}: 몸 모서리 {len(ed)} · 한도 {LIMIT} 넘음 {len(bad)} · 모든 프레임 최대 99.9 % {p999:.2f} · 가장 늘어난 프레임 f{worst}(넘음 {per_f[worst][0]} · 99.9 % {per_f[worst][1]:.2f})")
    res = []
    for (a, b), es in rows[:TOP]:
        es = np.array(es)
        c = rest[ed[es].ravel()].mean(0)
        k = es[np.argmax(rmax[es])]
        res.append(dict(pair=[a, b], n=len(es), max=round(float(rmax[es].max()), 2), at_cm=[round(float(x) * 100, 1) for x in c], frame=int(fmax[k])))
        print(f"[where]   {a} ↔ {b}: {len(es)} 모서리 · 가장 큰 비 {rmax[es].max():.2f}(f{fmax[k]}) · 쉰 자리 가운데 {tuple(round(float(x) * 100, 1) for x in c)} cm")
    out[an] = dict(over=int(len(bad)), p999=round(p999, 2), worst_frame=int(worst), groups=res)
    save_e.append(ed[bad])
    save_r.append(rmax[bad])
if "--json" in argv:
    json.dump(out, open(opt("--json", ""), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if "--vgroups" in argv and save_e:
    np.savez(opt("--vgroups", ""), edges=np.concatenate(save_e), ratio=np.concatenate(save_r))
