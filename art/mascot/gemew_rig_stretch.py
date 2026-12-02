"""젬냥 리깅 찢어짐 재기 — 동작마다 몇 프레임을 돌려 모서리 길이가 쉰 자세보다 얼마나 늘었는지(늘음 비)를 잰다.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b art/mascot/gemew/rig/SK_Gemew.blend -P art/mascot/gemew_rig_stretch.py [-- --step 4]

- 몸 · 막 모서리마다 늘음 비 = 동작 프레임 길이 ÷ 쉰 자세 길이. 찢어짐(가중치가 뼈 사이에서 갈라짐) · 가시(멀리 끌려간 정점)는 비가 크게 튄다.
  아주 짧은 모서리(UV 이음 곁 0.1 mm 아래)는 비만 크고 눈에 안 보여, 「찢어짐」은 비 LIMIT 넘고 MIN_MM 넘게 늘어난 모서리로 센다.
- 동작마다 99.9 백분위 비 · 가장 크게 늘어난 길이(mm) · 찢어짐 모서리 수와 그 자리에 가장 크게 무게를 준 뼈를 적는다.
- 기준(QA-CRE): 찢어짐 모서리가 0 이 아니면 그 자리를 그림으로 본다. 얼굴 눈꺼풀 · 입은 일부러 모으고 늘리므로 따로 센다.
"""
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
STEP = int(argv[argv.index("--step") + 1]) if "--step" in argv else 4
LIMIT = 2.5
MIN_MM = 3.0
BIG = (3.0, 15.0)  # 눈에 보이는 벌어짐: 비 3 배 넘고 15 mm 넘게 늘어남
FACE = ("lid.", "eye.", "jaw", "lips.", "cheek.")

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
# 정점마다 가장 큰 무게의 뼈 · 얼굴 뼈 무게 합
gname = {g.index: g.name for g in mesh.vertex_groups}
top = np.empty(n, object)
face_w = np.zeros(n)
for v in me.vertices:
    best, bw = "-", 0.0
    for g in v.groups:
        nm = gname[g.group]
        if g.weight > bw:
            best, bw = nm, g.weight
        if nm.startswith(FACE):
            face_w[v.index] += g.weight
    top[v.index] = best
face_e = (face_w[ed[:, 0]] + face_w[ed[:, 1]]) > 0.2

arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    arm.animation_data.nla_tracks.remove(tr)
rows = []
worst_all = 0.0
for act in sorted(bpy.data.actions, key=lambda a: a.name):
    if not act.name.startswith("Gemew_"):
        continue
    arm.animation_data.action = act
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    worst, p999, over, over_face, where, big = 0.0, 0.0, 0, 0, "", 0
    for f in sorted(set(list(range(f0, f1 + 1, STEP)) + [f1])):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        ev = mesh.evaluated_get(dg)
        m = ev.to_mesh()
        co = np.empty(n * 3, np.float32)
        m.vertices.foreach_get("co", co)
        ev.to_mesh_clear()
        co = co.reshape(-1, 3)
        L = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
        r = L / L0
        grow = (L - L0) * 1000
        tear = (r > LIMIT) & (grow > MIN_MM)
        p999 = max(p999, float(np.percentile(r[~face_e], 99.9)))
        over = max(over, int((tear & ~face_e).sum()))
        over_face = max(over_face, int((tear & face_e).sum()))
        big = max(big, int(((r > BIG[0]) & (grow > BIG[1])).sum()))
        i = int(np.argmax(np.where(face_e, 0, grow)))
        if grow[i] > worst:
            worst = float(grow[i])
            where = f"f{f} {top[ed[i, 0]]} · {top[ed[i, 1]]} ({r[i]:.1f} 배)"
    worst_all = max(worst_all, worst)
    rows.append((act.name.replace("Gemew_", ""), p999, worst, over, over_face, big, where))
print(f"[stretch] 동작 | 99.9 % 늘음 비 | 가장 크게 늘어난 길이 mm | 찢어짐 몸 모서리(비 > {LIMIT} · > {MIN_MM} mm) | 찢어짐 얼굴 모서리 | 벌어짐(비 > {BIG[0]} · > {BIG[1]} mm) | 가장 크게 늘어난 자리(프레임 · 뼈)")
for r in rows:
    print(f"[stretch] {r[0]} | {r[1]:.2f} | {r[2]:.1f} | {r[3]} | {r[4]} | {r[5]} | {r[6]}")
print(f"[stretch] 모서리 {len(ed)} · 프레임 간격 {STEP} · 가장 크게 늘어난 길이 {worst_all:.1f} mm")
