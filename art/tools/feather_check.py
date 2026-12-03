"""깃 날개 검사(docs/art/rigging-guide.md 「날개 접기 — 실제 새」) — 깃끼리 뚫고 지나가는지 · 깃이 휘었는지.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/feather_check.py -- <세트.glb> [--actions rest,idle,foldseq,wingflap,flap] [--step 2]

- 깃 카드(blender_feather_wing.py — 깃마다 뼈 하나, 가중치 1)를 뼈 이름으로 묶어, 프레임마다 카드끼리 삼각형이 서로 뚫는 쌍(BVHTree.overlap)을 센다.
  위 · 아래 면 두 겹이 같은 카드라 제 카드끼리는 세지 않는다. 기준 = 0(구겨진 판 · 뚫고 지나감이 보이면 실패).
- 깃 휨: 카드는 뼈 하나 가중치 1 이라 휠 수 없다 — 카드 정점이 두 뼈 이상 무게를 받으면 센다(기준 0).
- 몸 속으로 든 깃: 접힌 날개가 옆구리를 파고들면 겉에서 깃이 사라지고 몸 판이 뚫려 보인다 — 깃 카드 정점 중 몸 겉면(카드 아닌 면)
  가장 가까운 점의 법선 안쪽으로 1 cm 넘게 든 비율(%)을 동작 마지막 프레임(접힌 자세)에서 센다. 기준 ≤ 3 %.
- --islands: 카드를 뼈 이름 대신 메시 섬(깃 재질 면이 이어진 덩이)으로 묶는다 — 덮깃 뼈를 날개깃 · 팔 뼈에 합친 세트
  (blender_feather_merge.py)는 한 뼈에 카드가 여럿이라 뼈 이름으로는 서로 못 잰다. 견줄 때는 원본도 --islands 로 잰다(팔 관 조각도 섬이 됨).
- --per-frame: 동작마다 프레임별 뚫는 카드 쌍 수를 한 줄로 찍는다(0 인 프레임은 뺌) — 어느 프레임에서 걸리는지 볼 때.
  가장 많은 프레임은 깃 종류 짝별 수(fs×ft 12 …)와 그 뼈가 달린 팔 마디도 찍는다.
- --inside-at "14,15": 그 프레임들의 몸 속 깃 정점 비율도 찍는다(동작 가운데 프레임 — 바닥에서 날개가 몸 앞을 파고드는지 볼 때).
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
if "--islands" in argv:  # 메시 섬 = 카드(뼈를 합친 세트)
    fmat = {i for i, m_ in enumerate(me.materials) if m_ and "feather" in m_.name.lower()}
    par = {}

    def _f(a):
        while par.setdefault(a, a) != a:
            par[a] = par[par[a]]
            a = par[a]
        return a
    for p in me.polygons:
        if p.material_index in fmat:
            vs = list(p.vertices)
            for i in vs[1:]:
                ra, rb = _f(vs[0]), _f(i)
                if ra != rb:
                    par[ra] = rb
    # 같은 자리 정점(UV 이음 · 위 · 아래 면)도 한 카드
    key = {}
    for i in list(par):
        k = tuple(round(c, 5) for c in me.vertices[i].co)
        if k in key:
            ra, rb = _f(i), _f(key[k])
            if ra != rb:
                par[ra] = rb
        else:
            key[k] = i
    roots = {}
    card = {}
    for i in par:
        roots.setdefault(_f(i), (len(roots),))
    # 섬의 쪽 = 섬 정점 다수결(x > 0 = 왼쪽)
    cnt = {}
    for i in par:
        n_ = roots[_f(i)][0]
        cnt.setdefault(n_, [0, 0])[0 if me.vertices[i].co.x > 0 else 1] += 1
    for i in par:
        n_ = roots[_f(i)][0]
        card[i] = f"i{n_:04d}." + ("L" if cnt[n_][0] >= cnt[n_][1] else "R")
    faces = {}
    for p in me.polygons:
        c = card.get(p.vertices[0])
        if c and all(card.get(i) == c for i in p.vertices):
            faces.setdefault(c, []).append(list(p.vertices))
    # 팔 관(쐐기 마디 조각 — 카드 밑동이 그 속에 묻힘)은 뺀다(뼈 이름 판에서도 깃 카드만 잰다). 카드는 모두 같은 면 수(번개매 88 정점)라
    # 가장 흔한 면 수가 아닌 섬 = 팔 관(위팔 · 아래팔 174 ~ 200 · 손 82 정점)
    from collections import Counter
    mode = Counter(len(v) for v in faces.values()).most_common(1)[0][0]
    big = [k for k, v in faces.items() if len(v) != mode]
    for k in big:
        del faces[k]
    for i in [i for i, c in card.items() if c in big]:
        del card[i]
    print(f"[feather_check] --islands: 카드 섬 {len(faces)}(팔 관 섬 {len(big)} 뺌)")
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
    mx, where, per = 0, "", []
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
        if pairs:
            per.append(f"f{f}:{pairs}")
        if pairs > mx:
            mx, where = pairs, f"f{f}: " + ", ".join(bad[:6])
            badw = bad
    if "--per-frame" in argv:
        print(f"[feather_check] {an}: 프레임별 뚫는 쌍 " + (" ".join(per) if per else "모두 0"))
        if mx:
            kd = {}
            for b_ in badw:
                k_ = "×".join(x_.split(".")[0].rstrip("0123456789") for x_ in b_.split("(")[0].split("×"))
                kd[k_] = kd.get(k_, 0) + 1
            par = {}
            for n_ in names:
                pa_ = arm.data.bones[n_].parent if n_ in arm.data.bones else None
                par.setdefault(n_.split(".")[0].rstrip("0123456789"), set()).add(pa_.name.split(".")[0] if pa_ else "-")
            print(f"[feather_check] {an}: 가장 많은 프레임의 종류 짝 " + " · ".join(f"{k_} {v_}" for k_, v_ in sorted(kd.items(), key=lambda x_: -x_[1])))
            print(f"[feather_check] 깃 종류 → 부모 뼈 " + " · ".join(f"{k_}:{chr(43).join(sorted(v_))}" for k_, v_ in sorted(par.items())))
    worst[an] = (mx, where)
    if "--inside-at" in argv and an != "rest":
        outs = []
        for f_ in [int(x_) for x_ in opt("--inside-at", "").split(",") if x_]:
            sc.frame_set(f_)
            ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
            m = ev.to_mesh()
            co = [mesh.matrix_world @ v.co for v in m.vertices]
            ev.to_mesh_clear()
            bt_ = BVHTree.FromPolygons(co, [list(p.vertices) for p in me.polygons if not all(card.get(i) for i in p.vertices)])
            n_in = 0
            for i in card:
                loc, nrm, _, dist = bt_.find_nearest(co[i])
                if loc is not None and (co[i] - loc).dot(nrm) < -0.01:
                    n_in += 1
            outs.append(f"f{f_}:{100.0 * n_in / max(1, len(card)):.1f}")
        print(f"[feather_check] {an}: 몸 속 깃 정점 %(프레임별) " + " ".join(outs))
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
        k = card[i].split(".")[0].rstrip("0123456789")  # --islands 면 「i」 한 종류
        kind_all[k] = kind_all.get(k, 0) + 1
        loc, nrm, _, dist = btree.find_nearest(co[i])
        if loc is not None and (co[i] - loc).dot(nrm) < -0.01:
            inside += 1
            kind_in[k] = kind_in.get(k, 0) + 1
    pin = 100.0 * inside / max(1, len(cv))
    print("[feather_check]   몸 속 깃 종류별 " + " · ".join(f"{k} {100.0 * kind_in.get(k, 0) / kind_all[k]:.0f} %" for k in PRE if k in kind_all))
    print(f"[feather_check] {an}: 뚫는 카드 쌍(가장 많은 프레임) {mx}" + (f" — {where}" if mx else "") + f" · 마지막 프레임 몸 속 깃 정점 {pin:.1f} %")
