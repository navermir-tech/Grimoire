"""깃 날개 세트의 덮깃 뼈를 날개깃 · 팔 뼈에 합친다 — 게임 스레드 비용이 뼈 수에 비례해서(QA-RIG-076, docs/art/rigging-guide.md 「깃 뼈 줄이기」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_feather_merge.py -- <세트.glb> <결과.glb>
        [--merge lc,gc,mc] [--fs-group 1] [--fp-group 1] [--ft-group 1] [--drop lc,mc,gc] [--decimate 1.0] [--step 1]

- lc(앞 가장자리 덮깃 세 줄 lca · lcb · lcc): 부채 뼈가 아니라(blender_bird_actions.py `_FPAR` 에 없음) 동작에서 제 부모 팔 뼈와 꼭 같이 움직인다 →
  부모 뼈(wing_upper · wing_fore · wing_hand)로. 모습이 바뀌지 않는다.
- gc · mc(큰 · 가운데 덮깃): gcpNN · mcpNN 은 fpNN 과, gcsNN · mcsNN 은 fsNN 과 같은 방향 · 같은 번호라 부채 닫기 돌림(β × 접기)이 같다 →
  그 날개깃 뼈로. 다른 것은 돌림 중심(뼈 머리)이 날개 폭 1 ~ 2 % 뒤라는 것뿐 — 정점 차를 동작 · 프레임마다 재서 찍는다.
- --fp-group · --fs-group N(> 1): 날개깃도 N 장씩 한 뼈에(가운데 깃 뼈로) — 먼 LOD 용(부채가 N 장씩 한 판으로 닫힘).
- --drop: 그 줄의 깃 카드를 지운다(먼 LOD — 덮깃 줄부터 덜기), --decimate r: 몸(깃 카드 빼고)을 r 몫으로 줄임(먼 LOD, 무게는 블렌더가 보간 — 카드를 줄이면 바늘 조각).
  LOD 메시는 언리얼 ImportLOD 로 기본 몸의 LOD 칸에 넣는다(Scripts/Creatures/import_creature_rig.py GRIM_RIG_LODS) — 그 LOD 가 쓰는 뼈만 평가된다.
정점 무게는 합친 뼈의 무게를 목표 뼈에 더하고, 지운 뼈의 동작 채널도 지운다. 동작 · 메시 · 재질 · 텍스처는 그대로 다시 내보낸다.
끝에 동작마다 깃 정점 차(최대 · 99 백분위, cm)를 찍는다 — 「모습이 같다」의 숫자. 깃끼리 뚫음은 feather_check.py --islands 로 원본과 같이 잰다.
"""
import os
import re
import sys

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


MERGE = [m for m in opt("--merge", "lc,gc,mc").split(",") if m]
FP_G = int(opt("--fp-group", "1"))
FS_G = int(opt("--fs-group", "1"))
FT_G = int(opt("--ft-group", "1"))
DROP = [d for d in opt("--drop", "").split(",") if d]
DECIM = float(opt("--decimate", "1"))
STEP = int(opt("--step", "1"))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = max((o for o in sc.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
me = mesh.data
NB0 = len(arm.data.bones)

RX = re.compile(r"^([a-z]+?)(\d+)\.(L|R)$")
target = {}
for b in arm.data.bones:
    m = RX.match(b.name)
    if not m:
        continue
    pre, idx, sd = m.group(1), int(m.group(2)), m.group(3)
    if pre in ("lca", "lcb", "lcc") and "lc" in MERGE:
        target[b.name] = b.parent.name
    elif pre in ("gcp", "mcp") and pre[:2] in MERGE:
        target[b.name] = f"fp{idx:02d}.{sd}"
    elif pre in ("gcs", "mcs") and pre[:2] in MERGE:
        target[b.name] = f"fs{idx:02d}.{sd}"
for pre, G in (("fp", FP_G), ("fs", FS_G), ("ft", FT_G)):
    if G <= 1:
        continue
    for sd in ("L", "R"):
        ids = sorted(int(RX.match(b.name).group(2)) for b in arm.data.bones if RX.match(b.name) and RX.match(b.name).group(1) == pre and b.name.endswith(sd))
        for k in range(0, len(ids), G):
            grp = ids[k:k + G]
            keep = grp[len(grp) // 2]
            for i in grp:
                if i != keep:
                    target[f"{pre}{i:02d}.{sd}"] = f"{pre}{keep:02d}.{sd}"
# 합칠 곳이 또 합쳐지면 끝까지 따라감(덮깃 → fp03 → fp02)
for k in list(target):
    t = target[k]
    while t in target:
        t = target[t]
    target[k] = t
missing = {t for t in target.values() if t not in arm.data.bones}
if missing:
    raise SystemExit(f"[feather_merge] 목표 뼈 없음 {sorted(missing)[:5]}")

ACTS = [a for a in bpy.data.actions]
gidx = {g.name: g.index for g in mesh.vertex_groups}
fe_g = {gidx[n] for n in gidx if RX.match(n) or n.startswith("wing_")}
FV = np.array([v.index for v in me.vertices if any(e.group in fe_g and e.weight > 0.3 for e in v.groups)])
arm.animation_data_create()


def play(act):
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    return int(act.frame_range[0]), int(act.frame_range[1])


def sample():
    out = {}
    for act in ACTS:
        f0, f1 = play(act)
        fr = []
        for f in range(f0, f1 + 1, STEP):
            sc.frame_set(f)
            ev = mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
            m = ev.to_mesh()
            co = np.empty(len(m.vertices) * 3)
            m.vertices.foreach_get("co", co)
            ev.to_mesh_clear()
            fr.append(co.reshape(-1, 3)[FV])
        out[act.name] = np.array(fr)
    return out


before = sample()

# 줄 지우기(먼 LOD): 무게를 옮기기 전에 그 줄 뼈 무게를 받은 정점을 지움
if DROP:
    import bmesh
    kinds = set()
    for d in DROP:
        kinds |= {"lc": {"lca", "lcb", "lcc"}, "mc": {"mcp", "mcs"}, "gc": {"gcp", "gcs"}}.get(d, {d})
    dg = {g.index for g in mesh.vertex_groups if RX.match(g.name) and RX.match(g.name).group(1) in kinds}
    kill = {v.index for v in me.vertices if sum(e.weight for e in v.groups if e.group in dg) > 0.5}
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in kill], context="VERTS")
    bm.to_mesh(me)
    bm.free()
    print(f"[feather_merge] 지운 카드 줄 {sorted(kinds)} — 정점 {len(kill)}")

# 무게 옮기기
for src, dst in target.items():
    gs = mesh.vertex_groups.get(src)
    if gs is None:
        continue
    gd = mesh.vertex_groups.get(dst) or mesh.vertex_groups.new(name=dst)
    for v in me.vertices:
        for e in v.groups:
            if e.group == gs.index and e.weight > 0:
                gd.add([v.index], e.weight, "ADD")
    mesh.vertex_groups.remove(gs)

# 동작 채널 지우기(층 동작 — 채널 묶음)
pat = [f'pose.bones["{n}"]' for n in target]
nrm = 0
for act in ACTS:
    bags = []
    for ly in getattr(act, "layers", []):
        for st in ly.strips:
            for cb in getattr(st, "channelbags", []):
                bags.append(cb)
    for cb in bags:
        for fc in list(cb.fcurves):
            if any(fc.data_path.startswith(p) for p in pat):
                cb.fcurves.remove(fc)
                nrm += 1
    if not bags and hasattr(act, "fcurves"):
        for fc in list(act.fcurves):
            if any(fc.data_path.startswith(p) for p in pat):
                act.fcurves.remove(fc)
                nrm += 1

# 뼈 지우기
bpy.context.view_layer.objects.active = arm
for o in sc.objects:
    o.select_set(o == arm)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
for n in target:
    b = eb.get(n)
    if b is not None:
        for c in b.children:
            c.parent = eb[target[n]]
        eb.remove(b)
bpy.ops.object.mode_set(mode="OBJECT")
print(f"[feather_merge] 뼈 {NB0} → {len(arm.data.bones)}(합침 {len(target)}: " +
      " · ".join(f"{p} {sum(1 for k in target if RX.match(k).group(1) == p)}" for p in ("lca", "lcb", "lcc", "gcp", "gcs", "mcp", "mcs", "fp", "fs", "ft")) + f") · 채널 지움 {nrm}")

if DECIM < 1.0:
    # 몸(깃 재질 아닌 면)만 줄인다 — 얇은 깃 카드를 줄이면 가는 바늘 조각이 남는다(언리얼 자동 LOD 의 앞 보기 가는 선 — 12-03)
    import bmesh
    fmat = {i for i, m_ in enumerate(me.materials) if m_ and "feather" in m_.name.lower()}
    bpy.context.view_layer.objects.active = mesh
    for o in sc.objects:
        o.select_set(o == mesh)
    bpy.ops.object.mode_set(mode="EDIT")
    bm = bmesh.from_edit_mesh(me)
    for f in bm.faces:
        f.select = f.material_index in fmat
    bmesh.update_edit_mesh(me)
    bpy.ops.mesh.separate(type="SELECTED")
    bpy.ops.object.mode_set(mode="OBJECT")
    cards_o = next(o for o in sc.objects if o.type == "MESH" and o is not mesh and o.select_get())
    # 줄이기 전에 같은 자리 정점을 잇는다 — glTF 가져오기는 UV · 노멀 이음에서 정점을 갈라 두어, 그대로 줄이면 이음 양쪽이 따로 무너져
    # 몸에 틈이 났다(LOD1 ~ 3 용접 뒤 열린 경계 2,883 · 3,215 · 2,127 — 언리얼 게임 카메라 8 m 에서 몸 너머 땅 · 하늘이 비친 흰 점, 12-03).
    # UV · 노멀은 면 모서리(loop)마다라 이어도 남는다. 같은 자리 정점의 무게는 같다(검사 — 다르면 잇지 않음이 낫지만 번개매는 0 짝)
    bm = bmesh.new()
    bm.from_mesh(me)
    n0 = len(bm.verts)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-6)
    bm.to_mesh(me)
    bm.free()
    print(f"[feather_merge] 줄이기 전 이음 용접: 몸 정점 {n0} → {len(me.vertices)}")
    mod = mesh.modifiers.new("dec", "DECIMATE")
    mod.ratio = DECIM
    mod.use_collapse_triangulate = True
    for o in sc.objects:
        o.select_set(o == mesh)
    bpy.context.view_layer.objects.active = mesh
    while mesh.modifiers[0].name != "dec":
        bpy.ops.object.modifier_move_up(modifier="dec")
    bpy.ops.object.modifier_apply(modifier="dec")
    cards_o.select_set(True)
    bpy.ops.object.join()
    me = mesh.data
print(f"[feather_merge] 삼각형 {sum(len(p.vertices) - 2 for p in me.polygons)} · 정점 {len(me.vertices)}")
after = sample() if not DROP and DECIM >= 1.0 else {}
worst = 0.0
for act in (ACTS if after else []):
    d = np.linalg.norm(after[act.name] - before[act.name], axis=-1) * 100
    worst = max(worst, float(d.max()))
    print(f"[feather_merge] {act.name}: 깃 정점 차 최대 {d.max():.2f} cm · p99 {np.percentile(d, 99):.2f} · 중앙 {np.median(d):.3f} (프레임 {d.shape[0]} · 정점 {d.shape[1]})")
if after:
    print(f"[feather_merge] 모든 동작 최대 {worst:.2f} cm")

for tr in arm.animation_data.nla_tracks:
    tr.mute = False
arm.animation_data.action = None
for b in arm.pose.bones:
    b.rotation_quaternion = (1, 0, 0, 0)
    b.location = (0, 0, 0)
has_col = bool(me.color_attributes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL")
print(f"[feather_merge] 저장 {DST}")
