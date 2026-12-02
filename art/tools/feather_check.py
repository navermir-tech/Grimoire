"""깃 날개 검사(docs/art/rigging-guide.md 「날개 접기 — 실제 새」) — 깃끼리 뚫고 지나가는지 · 깃이 휘었는지.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/feather_check.py -- <세트.glb> [--actions rest,idle,foldseq,wingflap,flap] [--step 2]

- 깃 카드(blender_feather_wing.py — 깃마다 뼈 하나, 가중치 1)를 뼈 이름으로 묶어, 프레임마다 카드끼리 삼각형이 서로 뚫는 쌍(BVHTree.overlap)을 센다.
  위 · 아래 면 두 겹이 같은 카드라 제 카드끼리는 세지 않는다. 기준 = 0(구겨진 판 · 뚫고 지나감이 보이면 실패).
- 깃 휨: 카드는 뼈 하나 가중치 1 이라 휠 수 없다 — 카드 정점이 두 뼈 이상 무게를 받으면 센다(기준 0).
- 몸 속으로 든 깃: 접힌 날개가 옆구리를 파고들면 겉에서 깃이 사라지고 몸 판이 뚫려 보인다 — 깃 카드 정점 중 몸 겉면(카드 아닌 면)
  가장 가까운 점의 법선 안쪽으로 1 cm 넘게 든 비율(%)을 동작 마지막 프레임(접힌 자세)에서 센다. 기준 ≤ 3 %.
- 깃 차례(위에서 본 쌓임 — 안쪽이 위)는 쉰 자세 층 간격으로 만들고 깃을 면 안으로만 돌리므로 뚫음 0 이면 지켜진다.
"""
import sys

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = argv[0]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


ACTS = opt("--actions", "idle,foldseq,wingflap,flap").split(",")
STEP = int(opt("--step", "2"))
PRE = ("fp", "fs", "ft", "gcp", "gcs", "mcp", "mcs", "lca", "lcb", "lcc")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = max((o for o in sc.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
me = mesh.data
gname = {g.index: g.name for g in mesh.vertex_groups}
card = {}
multi = 0
for v in me.vertices:
    fg = [(gname[e.group], e.weight) for e in v.groups if gname[e.group].split(".")[0].rstrip("0123456789") in PRE and e.weight > 0.01]
    if fg:
        if len(fg) > 1:
            multi += 1
        card[v.index] = max(fg, key=lambda x: x[1])[0]
faces = {}
for p in me.polygons:
    c = card.get(p.vertices[0])
    if c and all(card.get(i) == c for i in p.vertices):
        faces.setdefault(c, []).append(list(p.vertices))
names = sorted(faces)
print(f"[feather_check] 깃 카드 {len(names)} · 두 뼈 넘게 무게 받은 카드 정점(휨) {multi}")
arm.animation_data_create()
worst = {}
for an in ACTS:
    if an == "rest":  # 쉰 자세(동작 없음 — 생성기 결과를 바로 볼 때)
        arm.animation_data.action = None
        for pb_ in arm.pose.bones:
            pb_.rotation_quaternion = (1, 0, 0, 0)
            pb_.location = (0, 0, 0)
        f0 = f1 = 0
    else:
        act = bpy.data.actions.get(an)
        if act is None:
            continue
        arm.animation_data.action = act
        if act.slots:
            arm.animation_data.action_slot = act.slots[0]
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    mx, where = 0, ""
    for f in list(range(f0, f1 + 1, STEP)):
        sc.frame_set(f)
        ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
        m = ev.to_mesh()
        co = [mesh.matrix_world @ v.co for v in m.vertices]
        ev.to_mesh_clear()
        trees = {n: BVHTree.FromPolygons([co[i] for i in sorted({i for fc in faces[n] for i in fc})],
                                         [[sorted({i for fc in faces[n] for i in fc}).index(i) for i in fc] for fc in faces[n]]) for n in names}
        pairs = 0
        bad = []
        for side in ("L", "R"):
            ns = [n for n in names if n.endswith("." + side)]
            for i in range(len(ns)):
                for j in range(i + 1, len(ns)):
                    ov = trees[ns[i]].overlap(trees[ns[j]])
                    if ov:
                        pairs += 1
                        bad.append(f"{ns[i]}×{ns[j]}({len(ov)})")
        if pairs > mx:
            mx, where = pairs, f"f{f}: " + ", ".join(bad[:6])
    worst[an] = (mx, where)
    # 몸 속으로 든 깃(마지막 프레임)
    sc.frame_set(f1)
    ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    m = ev.to_mesh()
    co = [mesh.matrix_world @ v.co for v in m.vertices]
    ev.to_mesh_clear()
    body_f = [list(p.vertices) for p in me.polygons if not all(card.get(i) for i in p.vertices)]
    btree = BVHTree.FromPolygons(co, body_f)
    cv = [i for i in card]
    inside = 0
    kind_in, kind_all = {}, {}
    for i in cv:
        k = card[i].split(".")[0].rstrip("0123456789")
        kind_all[k] = kind_all.get(k, 0) + 1
        loc, nrm, _, dist = btree.find_nearest(co[i])
        if loc is not None and (co[i] - loc).dot(nrm) < -0.01:
            inside += 1
            kind_in[k] = kind_in.get(k, 0) + 1
    pin = 100.0 * inside / max(1, len(cv))
    print("[feather_check]   몸 속 깃 종류별 " + " · ".join(f"{k} {100.0 * kind_in.get(k, 0) / kind_all[k]:.0f} %" for k in PRE if k in kind_all))
    print(f"[feather_check] {an}: 뚫는 카드 쌍(가장 많은 프레임) {mx}" + (f" — {where}" if mx else "") + f" · 마지막 프레임 몸 속 깃 정점 {pin:.1f} %")
