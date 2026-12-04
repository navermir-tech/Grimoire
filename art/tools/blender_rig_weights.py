"""리깅 가중치 다시 칠하기(다리 · 엉덩이 · 어깨 부위) — docs/art/rigging-guide.md 「가중치」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_weights.py -- <리깅.glb> <결과.glb>
        [--region legs|all] [--voxel 0.006] [--faces 60000] [--smooth 6] [--max 4]

Tripo 자동 리깅 · Rigify 자동 가중치가 다리에서 틀리는 것(2026-12-02 「전」 검수)을 고친다. --mode heat(기본 — 아래 1 ~ 3) · smooth(있던 무게를 4 ~ 7 만):
종마다 둘 다 만들어 art/tools/rig_check.py 로 재고 나은 쪽을 쓴다(검은 개 = smooth — Tripo 무게가 고르다, 재칼로프 = heat — Tripo 가 허벅지를 건너뛰었다).
  재칼로프 허벅지 가죽이 뿌리 ↔ 정강이로 건너뜀(허벅지 뼈 몫 없음) · 검은 개 뒷발가락 · 어깨 가죽이 척추 ↔ 위팔로 찢어짐.
1. 닫힌 대리 메시: 메시를 복셀로 다시 떠(--voxel m) 줄인다(--faces) — 뼈 열 가중치는 닫힌 메시에서만 고르게 풀린다(Tripo 는 조각 · 이음 정점).
2. 뼈 열용 뼈대 복사본: 다리 · 척추 사슬은 뼈 꼬리를 다음 관절 머리로(glTF 가져오기가 어림한 꼬리 대신 — 뼈 선분 = 실제 마디),
   뿌리(땅에 있는 몸 이동 뼈)는 변형 끔 — 몸 가죽이 뿌리로 가지 않게. 원래 뼈대의 뼈 자리 · 축은 그대로(이름 · 위계 · 쉰 자세 계약).
3. 대리 메시에 뼈 열 → 원래 메시로 가까운 면 보간 옮김.
4. --region legs(기본): 새 무게나 옛 무게에 다리 뼈가 0.05 넘게 있는 정점만 새 무게로(머리 · 뿔 · 귀 · 꼬리는 옛 무게 그대로 —
   암컷 뿔 마스크 · 성별 목털 마스크가 옛 무게를 쓴다). 경계 두 고리는 섞는다.
5. 다리끼리 섞임 끊기: 한 정점에 다리 둘 넘게 무게가 있으면 가장 큰 다리만 남긴다.
6. 매끄럽게(이웃 평균 --smooth 번, 합 유지) → 정점마다 --max 뼈 · 0.01 아래 버림 · 합 1.
"""
import os
import sys

import bmesh
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


REGION = opt("--region", "legs")
RING = int(opt("--ring", "6"))  # 다시 칠한 부위 둘레로 섞는 고리 수
REACH_IN, REACH_OUT = (float(x) for x in opt("--reach", "0.6,1.3" if "--mode" in argv and argv[argv.index("--mode") + 1] == "smooth" else "100,200").split(","))  # 위팔 · 허벅지 무게가 닿는 거리(뼈 길이 배수)
MID_LOW = float(opt("--midline-low", "0"))  # 두 발 새: 정강이 사이 가운데 줄 무게를 몸으로(엉덩이 반폭 배수, 기본 끔)
PLANT = opt("--foot", "") == "plant"  # 발바닥 보행 몸(blender_rigify_quadruped.py · blender_quadruped_actions.py --foot plant 와 같게): 모든 발에 발바닥 고정 — 높이 비로만 가르면 아팡크 · 오초 앞발(손목이 조금 높음)이 빠져 발바닥이 앞정강이 0.6 ~ 0.9 로 땅을 86 ~ 170 mm 팠다
MODE = opt("--mode", "heat")  # heat = 대리 메시 뼈 열로 새로 / smooth = 있던 무게(Tripo)를 다리 기둥 · 섞임 끊기 · 매끄럽게만
VOXEL = float(opt("--voxel", "0"))
FACES = int(opt("--faces", "60000"))
SMOOTH = int(opt("--smooth", "10"))
MAXW = int(opt("--max", "4"))
COL_IN, COL_OUT = (float(x) for x in opt("--column", "2.5,4.5").split(","))  # 다리 기둥 반지름 배수(안 · 밖), 0 이면 끔

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
meshes = [o for o in scene.objects if o.type == "MESH" and len(o.data.polygons) > 200]
for o in list(scene.objects):
    if o.type == "MESH" and o not in meshes:
        bpy.data.objects.remove(o, do_unlink=True)
mesh = max(meshes, key=lambda o: len(o.data.vertices))
prof = rig_legs.profile(arm)
bones = [b.name for b in arm.data.bones]
deform = [b.name for b in arm.data.bones if b.use_deform]
NV = len(mesh.data.vertices)
co = np.array([mesh.matrix_world @ v.co for v in mesh.data.vertices])
H = float(np.ptp(co[:, 2]))
voxel = VOXEL or H / 160
LEG_SETS = {k: set(L["chain"]) for k, L in prof["legs"].items()}
LEG_ALL = set().union(*LEG_SETS.values())


def weights_of(obj):
    idx = {g.index: g.name for g in obj.vertex_groups}
    Wm = np.zeros((len(obj.data.vertices), len(bones)))
    col = {n: i for i, n in enumerate(bones)}
    for v in obj.data.vertices:
        for e in v.groups:
            n = idx.get(e.group)
            if n in col:
                Wm[v.index, col[n]] = e.weight
    return Wm


W_old = weights_of(mesh)
print(f"[weights] 메시 {mesh.name} 정점 {NV} · 키 {H:.2f} m · 뼈 {len(bones)} · 뼈대 {prof['kind']} · 복셀 {voxel * 1000:.1f} mm")

if MODE == "heat":
    # 1. 대리 메시
    proxy = mesh.copy()
    proxy.data = mesh.data.copy()
    proxy.name = "proxy"
    scene.collection.objects.link(proxy)
    for m in list(proxy.modifiers):
        proxy.modifiers.remove(m)
    proxy.vertex_groups.clear()
    proxy.parent = None
    proxy.matrix_world = mesh.matrix_world.copy()
    bpy.context.view_layer.objects.active = proxy
    for o in scene.objects:
        o.select_set(o == proxy)
    proxy_src = proxy.data.copy()


    def make_proxy(vox, faces):
        proxy.data = proxy_src.copy()
        rm = proxy.modifiers.new("remesh", "REMESH")
        rm.mode, rm.voxel_size = "VOXEL", vox
        bpy.ops.object.modifier_apply(modifier=rm.name)
        if len(proxy.data.polygons) > faces:
            dec = proxy.modifiers.new("dec", "DECIMATE")
            dec.ratio = faces / len(proxy.data.polygons)
            bpy.ops.object.modifier_apply(modifier=dec.name)
        print(f"[weights] 대리 메시 복셀 {vox * 1000:.1f} mm · 면 {len(proxy.data.polygons)}")


    make_proxy(voxel, FACES)
    # 2. 뼈 열용 뼈대 복사본
    arm2 = arm.copy()
    arm2.data = arm.data.copy()
    arm2.name = "heat_arm"
    scene.collection.objects.link(arm2)
    arm2.animation_data_clear()
    bpy.context.view_layer.objects.active = arm2
    for o in scene.objects:
        o.select_set(o == arm2)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm2.data.edit_bones
    chains = [L["chain"] for L in prof["legs"].values()] + [prof["spine"] + prof["head"], prof["tail"]]
    if prof["kind"] == "biped":  # 두 발 사람 꼴: 팔 · 잎 사슬도 뼈 꼬리를 다음 마디 머리로(다른 뼈대는 예전 그대로)
        chains += list(prof["arms"].values()) + list(prof["leaves"])
    for ch in chains:
        for a, b in zip(ch, ch[1:]):
            if a in eb and b in eb and (eb[b].head - eb[a].head).length > 1e-4:
                eb[a].tail = eb[b].head.copy()
    for L in prof["legs"].values():  # 사슬 끝 발가락: 앞 마디 방향으로 그 길이만큼
        c = L["chain"]
        if len(c) >= 2 and c[-1] in eb and c[-2] in eb:
            d = eb[c[-1]].head - eb[c[-2]].head
            eb[c[-1]].tail = eb[c[-1]].head + d.normalized() * max(d.length * 0.6, 1e-3)
    bpy.ops.object.mode_set(mode="OBJECT")
    for b in arm2.data.bones:
        b.use_deform = b.name in deform and b.name != prof["root"]

    # 3. 뼈 열 → 옮김
    for o in scene.objects:
        o.select_set(o in (proxy, arm2))
    bpy.context.view_layer.objects.active = arm2
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    empty = sum(1 for v in proxy.data.vertices if not v.groups)
    print(f"[weights] 뼈 열: 그룹 {len(proxy.vertex_groups)} · 빈 정점 {empty}/{len(proxy.data.vertices)}")
    # 뼈 열이 풀리지 않으면(빈 정점이 많으면) 복셀 · 면 수를 바꿔 다시 — 검은 개 7.2 mm · 7만 면은 전부 비었다
    for vox, faces in ((voxel * 1.6, 40000), (voxel * 2.5, 25000), (voxel * 0.7, 90000)):
        if empty < 0.01 * len(proxy.data.vertices):
            break
        for o in scene.objects:
            o.select_set(o == proxy)
        bpy.context.view_layer.objects.active = proxy
        bpy.ops.object.parent_clear(type="CLEAR")
        for m in list(proxy.modifiers):
            proxy.modifiers.remove(m)
        proxy.vertex_groups.clear()
        make_proxy(vox, faces)
        for o in scene.objects:
            o.select_set(o in (proxy, arm2))
        bpy.context.view_layer.objects.active = arm2
        bpy.ops.object.parent_set(type="ARMATURE_AUTO")
        empty = sum(1 for v in proxy.data.vertices if not v.groups)
        print(f"[weights] 다시 뼈 열: 빈 정점 {empty}/{len(proxy.data.vertices)}")
    if empty >= 0.05 * len(proxy.data.vertices):
        # 그래도 안 풀리면: 대리 메시의 떨어진 조각(갈기 · 꼬리털 가닥이 복셀로 뜨면서 몸에서 끊긴 덩이 — 켈피)을 버리고 가장 큰 덩어리만으로 다시.
        # 뼈 열은 뼈가 하나도 안 보이는 덩이가 있으면 통째로 실패한다. 버린 가닥의 무게는 아래 옮김(가까운 면 보간)이 몸에서 받아 온다
        for vox, faces in ((voxel, FACES), (voxel * 1.6, 40000), (voxel * 2.5, 25000)):
            for o in scene.objects:
                o.select_set(o == proxy)
            bpy.context.view_layer.objects.active = proxy
            bpy.ops.object.parent_clear(type="CLEAR")
            for m in list(proxy.modifiers):
                proxy.modifiers.remove(m)
            proxy.vertex_groups.clear()
            make_proxy(vox, faces)
            bm = bmesh.new()
            bm.from_mesh(proxy.data)
            bm.verts.ensure_lookup_table()
            seen, isl = set(), []
            for v0 in bm.verts:
                if v0.index in seen:
                    continue
                seen.add(v0.index)
                stack, grp = [v0], []
                while stack:
                    q = stack.pop()
                    grp.append(q)
                    for e in q.link_edges:
                        w = e.other_vert(q)
                        if w.index not in seen:
                            seen.add(w.index)
                            stack.append(w)
                isl.append(grp)
            isl.sort(key=len, reverse=True)
            drop = [v for g in isl[1:] for v in g]
            print(f"[weights] 대리 메시 덩어리 {len(isl)} — 가장 큰 것({len(isl[0])} 정점)만 남기고 {len(drop)} 정점 버림")
            bmesh.ops.delete(bm, geom=drop, context="VERTS")
            bm.to_mesh(proxy.data)
            bm.free()
            for o in scene.objects:
                o.select_set(o in (proxy, arm2))
            bpy.context.view_layer.objects.active = arm2
            bpy.ops.object.parent_set(type="ARMATURE_AUTO")
            empty = sum(1 for v in proxy.data.vertices if not v.groups)
            print(f"[weights] 큰 덩어리만 뼈 열: 빈 정점 {empty}/{len(proxy.data.vertices)}")
            if empty < 0.01 * len(proxy.data.vertices):
                break
    if empty >= 0.05 * len(proxy.data.vertices):
        raise SystemExit("[weights] 뼈 열 가중치가 풀리지 않았다 — 메시를 확인할 것")
    tmp = mesh.copy()
    tmp.data = mesh.data.copy()
    tmp.name = "tmp"
    scene.collection.objects.link(tmp)
    for m in list(tmp.modifiers):
        tmp.modifiers.remove(m)
    tmp.vertex_groups.clear()
    for n in bones:
        tmp.vertex_groups.new(name=n)
    bpy.context.view_layer.objects.active = tmp
    for o in scene.objects:
        o.select_set(o == tmp)
    dt = tmp.modifiers.new("dt", "DATA_TRANSFER")
    dt.object = proxy
    dt.use_vert_data = True
    dt.data_types_verts = {"VGROUP_WEIGHTS"}
    dt.vert_mapping = "POLYINTERP_NEAREST"
    dt.layers_vgroup_select_src = "ALL"
    dt.layers_vgroup_select_dst = "NAME"
    bpy.ops.object.modifier_apply(modifier=dt.name)
    W_new = weights_of(tmp)
    s = W_new.sum(1, keepdims=True)
    W_new = np.where(s > 1e-6, W_new / np.maximum(s, 1e-9), W_old)

else:
    s0 = W_old.sum(1, keepdims=True)
    W_new = W_old / np.maximum(s0, 1e-9)

# 4. 다리 기둥: 아랫다리부터 발끝 뼈는 위에서 본 다리 기둥(반지름 --column 안 배수까지 그대로, 밖 배수에서 0) 안에서만, 위팔 · 허벅지 · 어깨뼈는
#    몸 가운데 줄 곁(배 · 가슴 털 — 좌우 다리 사이)에서 줄인다. 덜어 낸 무게는 앞뒤로 가장 가까운 척추 뼈로.
col = {n: i for i, n in enumerate(bones)}
heads = {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}
spine_cols = [col[n] for n in prof["spine"] if n in col]
spine_y = np.array([heads[n][1] for n in prof["spine"] if n in col])
top = W_new.argmax(1)


def seg_dist_xy(p, a, b):
    a, b = a[:2], b[:2]
    ab = b - a
    t = np.clip(((p[:, :2] - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p[:, :2] - (a + np.outer(t, ab)), axis=1)


moved = np.zeros(NV)
for k, L in prof["legs"].items():
    c = L["chain"]
    pts = [heads[n] for n in c] + [heads[c[-1]] + (heads[c[-1]] - heads[c[-2]])]
    lower = c[L["low"]:]
    lc = [col[n] for n in lower if n in col]
    d = np.min(np.stack([seg_dist_xy(co, pts[i], pts[i + 1]) for i in range(L["low"], len(c))], 1), 1)
    own = np.isin(top, lc)
    r = float(np.median(d[own])) if own.sum() > 20 else H * 0.03
    f_low = 1 - np.clip((d - COL_IN * r) / ((COL_OUT - COL_IN) * r), 0, 1) if COL_IN > 0 else np.ones(NV)
    # 발목 아래(발 · 발가락)는 기둥 규칙을 쓰지 않는다 — 새 발가락은 옆 · 뒤로 넓게 퍼져(뒤발가락은 사슬 밖) 기둥 밖으로 나가
    # 발 정점이 골반 무게를 받았다(4 판 늪새: 낮은 정점 124 개 → 걸을 때 발끝 13 배)
    f_low = np.where(co[:, 2] < heads[c[L["foot"]]][2], 1.0, f_low)
    upper = [c[i] for i in range(0, L["low"])]
    uc = [col[n] for n in upper if n in col]
    xl = abs(heads[c[L["up"]]][0])
    below = co[:, 2] < heads[c[L["up"]]][2]
    f_up = np.where(below, np.clip((np.abs(co[:, 0]) - 0.15 * xl) / (0.45 * xl), 0, 1), 1.0)
    f_up = f_up * f_up * (3 - 2 * f_up)
    if MID_LOW > 0:
        # 아랫다리도 가운데 줄이면 몸으로(발목 ~ 엉덩이 높이, |x| < MID_LOW × 엉덩이 반폭에서 0 → 2 배에서 1) — 두 정강이 사이 깃 · 배 가죽이
        # 양쪽 다리 무게라 걸을 때 4 ~ 5 배 늘었다(4 판 번개매 · 천둥새: 왼 ↔ 오 다리 모서리 28 · 25)
        band = (co[:, 2] > heads[c[L["foot"]]][2]) & (co[:, 2] < heads[c[L["up"]]][2])
        g = np.clip((np.abs(co[:, 0]) - MID_LOW * xl) / (MID_LOW * xl), 0, 1)
        f_low = np.where(band, f_low * g * g * (3 - 2 * g), f_low)
    for cols, f in ((lc, f_low), (uc, f_up)):
        for j in cols:
            before = W_new[:, j].copy()
            W_new[:, j] *= f
            moved += before - W_new[:, j]
if spine_cols:
    near = np.argmin(np.abs(co[:, 1:2] - spine_y[None, :]), 1)
    if prof["kind"] == "biped":
        # 선 몸(두 발 사람 꼴)은 척추가 위아래로 놓여 앞뒤(y)로는 가장 가까운 척추 뼈를 못 가린다 — 높이(z)로 고른다(뼈 가운데 높이)
        _sz = np.array([(heads[n][2] + float((arm.matrix_world @ arm.data.bones[n].tail_local)[2])) / 2 for n in prof["spine"] if n in col])
        near = np.argmin(np.abs(co[:, 2:3] - _sz[None, :]), 1)
    for i in np.where(moved > 1e-6)[0]:
        W_new[i, spine_cols[near[i]]] += moved[i]
print(f"[weights] 다리 기둥 · 가운데 줄로 척추에 옮긴 무게 합 {moved.sum():.0f}(정점 {(moved > 0.01).sum()})")

# 5. 부위
leg_cols = [col[n] for n in LEG_ALL if n in col]
if REGION == "legs":
    reg = (W_new[:, leg_cols].sum(1) > 0.05) | (W_old[:, leg_cols].sum(1) > 0.05)
else:
    reg = np.ones(NV, bool)
# 이웃(이음 정점 붙여 — 같은 자리 정점끼리도 이웃)
me = mesh.data
ed = np.array([e.vertices[:] for e in me.edges])
key = np.round(co / 1e-5).astype(np.int64)
_, inv = np.unique(key, axis=0, return_inverse=True)
inv = inv.ravel()
nbr = [[] for _ in range(NV)]
for a, b in ed:
    nbr[a].append(b)
    nbr[b].append(a)
groups = {}
for i, g in enumerate(inv):
    groups.setdefault(g, []).append(i)
for g in groups.values():
    if len(g) > 1:
        for i in g:
            nbr[i].extend(j for j in g if j != i)
ring = reg.copy()
for _ in range(RING):  # 경계 고리
    grow = ring.copy()
    for i in np.where(ring)[0]:
        grow[nbr[i]] = True
    ring = grow
blend = ring & ~reg
W = W_old.copy()
W[reg] = W_new[reg]
W[blend] = 0.5 * W_old[blend] + 0.5 * W_new[blend]

# 6. 다리끼리 섞임 끊기
leg_idx = {k: [col[n] for n in v if n in col] for k, v in LEG_SETS.items()}
legw = np.stack([W[:, c].sum(1) for c in leg_idx.values()], 1)
best = legw.argmax(1)
cut = 0
for j, (k, c) in enumerate(leg_idx.items()):
    m = (legw[:, j] > 0) & (best != j) & ((legw > 0.02).sum(1) >= 2)
    W[np.ix_(m, c)] = 0
    cut += int(m.sum())
print(f"[weights] 부위 정점 {int(reg.sum())} · 경계 {int(blend.sum())} · 다리 섞임 끊음 {cut}")

# 위팔 · 허벅지 · 어깨뼈 무게는 그 뼈 선분에서 뼈 길이 0.35 배까지 그대로, 0.7 배 밖은 0 — 옆구리 · 배로 번지면
# 다리를 흔들 때 몸통 가죽이 끌려간다(검은 개 갤럽: 엉덩이 20 cm 앞 옆구리에 허벅지 0.23 → 3 배 늘어남)
def seg_dist(p, a, b):
    ab = b - a
    t = np.clip(((p - a) @ ab) / max(ab @ ab, 1e-12), 0, 1)
    return np.linalg.norm(p - (a + np.outer(t, ab)), axis=1)


REACH = []
for k, L in prof["legs"].items():
    c = L["chain"]
    for i in range(0, L["low"]):
        a, b = heads[c[i]], heads[c[i + 1]]
        ln = float(np.linalg.norm(b - a))
        dd = seg_dist(co, a, b)
        REACH.append((col[c[i]], 1 - np.clip((dd - REACH_IN * ln) / ((REACH_OUT - REACH_IN) * ln), 0, 1)))
# 아랫다리(정강이 · 발 · 발가락) 무게도 제 마디에서 다리 길이 × --distal-reach(안, 밖)까지만 — 뼈 열이 다리 사이 틈을 건너
# 턱 · 가슴에 발가락 무게를 칠했다(2026-12-02 아팡크: 낮은 턱이 앞발가락을 따라 땅을 61 mm 팜). 넘는 몫은 가까운 척추로.
D_IN, D_OUT = (float(x) for x in opt("--distal-reach", "0,0").split(","))  # 기본 끔 — 0.18 은 코끼리발 발바닥을 잘랐고, 0.35 도 턱 · 발이 한 겉면으로 붙은 메시(아팡크)에선 경계만 옮겨 더 늘었다
for k, L in (prof["legs"].items() if D_OUT > 0 else []):
    c = L["chain"]
    pts = [heads[n] for n in c] + [np.array(arm.matrix_world @ arm.data.bones[c[-1]].tail_local)]
    leg_len = float(sum(np.linalg.norm(pts[i + 1] - pts[i]) for i in range(L["up"], len(c))))
    for i in range(L["low"], len(c)):
        dd = seg_dist(co, pts[i], pts[i + 1])
        REACH.append((col[c[i]], 1 - np.clip((dd - D_IN * leg_len) / ((D_OUT - D_IN) * leg_len), 0, 1)))


# 관절 천장(--joint-cap k, 기본 끔): 아랫마디(정강이 · 아래팔) 무게는 윗관절(무릎 · 팔꿈치)에서 윗마디 쪽으로 윗마디 길이 × k 까지만 —
# 넘는 몫은 윗마디로. 두 발 새는 허벅지가 몸 속에 숨어 맞춤 무게가 배 아래까지 정강이로 칠해졌다(2026-12-02 페리톤 걷기: 무릎 위 배 가죽 정강이 0.5 → 2 배 늘어남)
JOINT_CAP = float(opt("--joint-cap", "0"))
CAP = []
if JOINT_CAP > 0:
    for k, L in prof["legs"].items():
        c = L["chain"]
        knee, hip = heads[c[L["low"]]], heads[c[L["up"]]]
        ln = float(np.linalg.norm(hip - knee))
        u = (hip - knee) / max(ln, 1e-9)
        s = (co - knee) @ u  # 무릎에서 엉덩이 쪽으로 간 거리
        f = 1 - np.clip((s - 0.5 * JOINT_CAP * ln) / (0.5 * JOINT_CAP * ln), 0, 1)
        CAP.append((col[c[L["low"]]], col[c[L["up"]]], f))


BODY_COLS, BODY_SEGS = [], []
# 거둔 무게를 받을 뼈: 몸(척추 · 목 · 머리) + 다리 아랫마디(정강이 · 발 · 발가락) — 몸만 받으면 다리 긴 새(늪새)의 발 정점이 골반 무게를 받아
# 걸을 때 발끝이 골반에 끌려 13 배 늘었다(4 판). 위팔 · 허벅지(거두는 쪽)는 받지 않는다
_recv = list(prof["spine"]) + list(prof["head"])
for _k, _L in prof["legs"].items():
    _recv += _L["chain"][_L["low"]:]
for n in _recv:
    if n in col:
        BODY_COLS.append(col[n])
        BODY_SEGS.append((heads[n], np.array(arm.matrix_world @ arm.data.bones[n].tail_local)))


# 덧 발가락(새 뒤발가락)은 땅 가까이만: 발 볼 높이 + 발목까지 높이 × 0.3 ~ 0.5 에서 줄어 그 위는 0 — 넘는 몫은 그 정점의 다리 밖 무게(꼬리 · 몸)
# 비율대로, 없으면 가장 가까운 뼈(그 다리 부척골 · 척추 · 꼬리)로 — 늘 척추로 보내면 천둥새 부척골 뒤 가죽이 날 때 3 배, 늘 부척골로 보내면
# 번개매 걷기가 2.3 → 2.9 로 늘었다. 맞춤 무게(뼈 열)가 뒤발가락 뼈 위로 늘어진 꽁지 깃 치마를 뒤발가락에 칠해(번개매 1130 정점,
# 땅에서 0.43 m) 날 때 다리를 접으면 꼬리와 찢어졌다(4 판 — 15 → 1). 띠를 발 볼 ~ 0.25 로 낮추면 진짜 발가락까지 잘려 찢어짐 98
XTOE = []
_xrecv = [n for n in list(prof["spine"]) + list(prof["tail"]) if n in col]
_xd = np.stack([seg_dist(co, heads[n], np.array(arm.matrix_world @ arm.data.bones[n].tail_local)) for n in _xrecv], 1) if _xrecv else np.full((NV, 1), np.inf)
for k, L in prof["legs"].items():
    c = L["chain"]
    zb, za = heads[c[L["toe"]]][2], heads[c[L["foot"]]][2]
    for n in L.get("extra_toes", []):
        if n in col:
            lo, hi = zb + 0.3 * (za - zb), zb + 0.5 * (za - zb)
            nf = c[L["foot"]]
            dfoot = seg_dist(co, heads[nf], np.array(arm.matrix_world @ arm.data.bones[nf].tail_local))
            near = np.where(dfoot <= _xd.min(1), col[nf], np.array([col[x] for x in _xrecv] or [col[nf]])[np.argmin(_xd, 1)])
            XTOE.append((col[n], near, 1 - np.clip((co[:, 2] - lo) / max(hi - lo, 1e-9), 0, 1)))
_xoff = [col[n] for n in bones if n not in LEG_ALL and not any(n in L.get("extra_toes", []) for L in prof["legs"].values())]


# 새 부위 끊기(--region-cut, 새 뼈대는 기본 켬): 꽁지(tail*) 무게가 0.4 넘는 정점은 다리 · 날개 무게를, 날개(wing*) 무게가 0.4 넘는 정점은
# 꽁지 · 다리 무게를 0 으로(남은 무게 비율대로 나눔). 맞춤 무게가 다리 옆에 늘어진 꽁지 깃에 정강이 · 부척골(번개매 0.5), 날개 뒤 깃에 꽁지 부채를
# 칠해 날 때 다리를 접으면 꽁지 깃이 3 배 찢어졌다(4 판 새 메시 — 번개매 · 천둥새)
CUT_MODE = opt("--region-cut", "legs")  # legs(기본) = 꽁지 · 날개에서 다리 무게만 떼기 · 1 = 꽁지 ↔ 날개도(날개 끝이 꽁지 위에 얹힌 메시는 날개 ↔ 꽁지를 딱 자르면 날갯짓에 갈라짐)
CUT_REG = prof["kind"] == "bird" and CUT_MODE in ("1", "legs")
_tail_c = [col[n] for n in bones if n.startswith("tail")]
_wing_c = [col[n] for n in bones if n.startswith("wing")]
_leg_c = [col[n] for n in bones if n in LEG_ALL or any(n in L.get("extra_toes", []) for L in prof["legs"].values())]


def region_cut(W):
    if not CUT_REG:
        return
    pairs = ((_tail_c, _wing_c + _leg_c), (_wing_c, _tail_c + _leg_c)) if CUT_MODE == "1" else ((_tail_c, _leg_c), (_wing_c, _leg_c))
    for own, others in pairs:
        if not own or not others:
            continue
        m = W[:, own].sum(1) >= 0.4
        if not m.any():
            continue
        take = W[np.ix_(m, others)].sum(1)
        W[np.ix_(m, others)] = 0
        keep = W[m].sum(1)
        W[m] = W[m] * ((keep + take) / np.maximum(keep, 1e-9))[:, None]


# 날개 뿌리 한정(--wing-root k, 새 뼈대 기본 0.6 — 5 판 2 차): 몸통 정점(척추 · 가슴 무게 0.4 넘음)은 어깨(wing_upper 머리)에서 위팔 길이 × k
# 안에서만 날개 무게를 받는다. 날개를 어깨 아래에서 뗀 메시도 맞춤 무게가 아래 등 · 옆구리 가죽에 날개 위팔을 칠해, 쉼(겨눔 접기 1.0)에서
# 날개 위팔 ↔ spine.001 이 3 ~ 4 배 찢어졌다(번개매 66 · 할시온 15)
WING_ROOT = float(opt("--wing-root", "0.6" if prof["kind"] == "bird" else "0"))
_torso_c = [col[n] for n in bones if n.startswith(("spine", "chest"))]


def wing_root(W):
    if WING_ROOT <= 0 or not _wing_c or not _torso_c:
        return
    far = np.zeros(len(co), bool)
    for s_ in ("L", "R"):
        n = f"wing_upper.{s_}"
        if n not in arm.data.bones:
            continue
        sh = np.array(arm.matrix_world @ arm.data.bones[n].head_local)
        ul = np.linalg.norm(np.array(arm.matrix_world @ arm.data.bones[n].tail_local) - sh)
        side = (co[:, 0] > 0) == (sh[0] > 0)
        far |= side & (np.linalg.norm(co - sh, axis=1) > WING_ROOT * ul)
    m = far & (W[:, _torso_c].sum(1) >= 0.4)
    if not m.any():
        return
    take = W[np.ix_(m, _wing_c)].sum(1)
    W[np.ix_(m, _wing_c)] = 0
    keep = W[m].sum(1)
    W[m] = W[m] * ((keep + take) / np.maximum(keep, 1e-9))[:, None]
    print(f"[weights] 날개 뿌리 한정: 몸통 정점 {int(m.sum())} 에서 날개 무게 뗌(위팔 × {WING_ROOT})")


def limit_reach(W):
    for j, ju, f in CAP:
        take = W[:, j] * (1 - f)
        W[:, j] -= take
        W[:, ju] += take
    for j, jf, f in XTOE:
        take = W[:, j] * (1 - f)
        W[:, j] -= take
        rest = W[:, _xoff]
        rs = rest.sum(1)
        has = rs > 1e-6
        W[np.ix_(has, _xoff)] += rest[has] / rs[has, None] * take[has, None]
        np.add.at(W, (np.where(~has)[0], jf[~has]), take[~has])
    gone = np.zeros(NV)
    for j, f in REACH:
        before = W[:, j].copy()
        W[:, j] *= f
        gone += before - W[:, j]
    if BODY_COLS:
        idx = np.where(gone > 1e-6)[0]
        if len(idx):  # 가장 가까운 몸 뼈(척추 · 목 · 머리 선분)로 — 턱 정점이 척추로 가면 고개를 돌릴 때 남는다
            dd = np.stack([seg_dist(co[idx], a, b) for a, b in BODY_SEGS], 1)
            near = np.argmin(dd, 1)
            for i, nb in zip(idx, near):
                W[i, BODY_COLS[nb]] += gone[i]
    region_cut(W)
    wing_root(W)
    return gone


g0 = limit_reach(W)
print(f"[weights] 위팔 · 허벅지 무게 번짐 거둠 {g0.sum():.0f}(정점 {(g0 > 0.01).sum()})")

# 발바닥 · 발가락: 발 뼈(발허리 · 발가락)만 — 정강이 무게가 섞이면 디딘 발바닥이 정강이를 따라 미끄러진다
paw = {}
for k, L in prof["legs"].items():
    c = L["chain"]
    pc = [col[n] for n in c[L["foot"]:] if n in col]
    oc = [col[n] for n in bones if n not in c[L["foot"]:]]
    zb = heads[c[L["toe"]]][2]                           # 발 볼 높이
    za = heads[c[L["foot"]]][2]                          # 발목 높이
    top = zb + 0.35 * (za - zb)
    sel = W[:, pc].sum(1) >= 0.5
    flat = PLANT or (za - zb) < 0.12 * (heads[c[L["up"]]][2] - zb)
    if flat:  # 발바닥 보행(뒤꿈치가 땅 가까이 — 곰 · 거북): 발바닥 전체를 발 뼈로
        top = za + 0.25 * (za - zb)
        # 발바닥 높이 · 발 선(발목 → 발끝) 둘레의 정점은 지금 무게와 상관없이 — 오초 발바닥은 정강이 0.73 이라 고정에서 빠져 디딤 처음에 땅을 팠다
        tip = np.array(arm.matrix_world @ arm.data.bones[c[-1]].tail_local)
        leg_len = float(np.linalg.norm(heads[c[L["up"]]] - heads[c[L["foot"]]]))
        sel = sel | ((seg_dist(co, heads[c[L["foot"]]], tip) < 0.25 * leg_len) & (W[:, [col[n] for n in c if n in col]].sum(1) > 0.3))
        if PLANT:
            # --foot plant: 발 선에서 먼 발바닥도 — 굵은 기둥 다리(아팡크 · 오초)는 발 볼 · 손목이 발 앞 끝에 서서 발바닥 뒤(0.9 ~ 1.0 m)가
            # 앞정강이 0.6 ~ 0.9 로 남아 걸을 때 땅을 86 ~ 170 mm 팠다(4 판). 그 다리 무게가 반 넘는 땅 높이 정점은 모두 고정
            sel = sel | (W[:, [col[n] for n in c if n in col]].sum(1) > 0.5)
    m = sel & (co[:, 2] < top)
    if flat:
        m = sel & (co[:, 2] < zb + 0.6 * (za - zb))  # 발바닥 보행은 고정을 뒤꿈치 아래까지만 — 위로는 매끄럽게 이어지게(딱 자르면 손목이 4 배 늘었다)  # 땅에 닿는 발바닥 · 발가락만 고정(그 위는 매끄럽게 이어짐)
    W[np.ix_(m, oc)] = 0
    if flat and L["toe"] < len(c) and m.any():
        # 발바닥 보행: 고정한 발바닥의 발 · 발가락 몫을 자리로 다시 — 발 볼 뒤 = 발 뼈, 앞 = 발가락 뼈(발 볼 둘레 발 길이 30 % 에서 섞임).
        # 발 볼 앞인데 발 뼈 100 % 인 정점은 뒤꿈치를 들 때(발 뼈가 발 볼 둘레로 돎) 땅을 94 mm 팠다(4 판 아팡크 뒷발)
        hf = heads[c[L["foot"]]]
        ball = heads[c[L["toe"]]]
        tip2 = np.array(arm.matrix_world @ arm.data.bones[c[-1]].tail_local)
        ax = tip2 - hf
        lf2 = float(np.linalg.norm(ax))
        ax = ax / max(lf2, 1e-9)
        t = (co[m] - hf) @ ax
        tb = float((ball - hf) @ ax)
        x = np.clip((t - (tb - 0.15 * lf2)) / (0.3 * lf2), 0, 1)
        wt = x * x * (3 - 2 * x)
        tot = W[np.ix_(m, pc)].sum(1)
        fi, ti = col[c[L["foot"]]], col[c[L["toe"]]]
        W[np.ix_(m, pc)] = 0
        W[np.where(m)[0], fi] = (1 - wt) * tot
        W[np.where(m)[0], ti] = wt * tot
    paw[k] = (m, pc)
pawmask = np.any(np.stack([m for m, _ in paw.values()], 1), 1)

# 7. 매끄럽게(부위 + 경계만) · 한도 · 합 1
# 붙인 위상에서 매끄럽게: 같은 자리 정점 무리(UV 이음에서 갈라진 정점)를 한 점으로 — 무리 이웃 = 구성원 이웃의 합집합, 값은 무리 모두 같게.
# (정점마다 따로 하면 이음 양쪽 무게가 갈라져 움직일 때 이음이 벌어진다 — 12-02 언리얼 털 흰 줄. 나중에 평균만 내면 이음 옆 모서리가 늘어났다)
NG = int(inv.max()) + 1
gnbr = [set() for _ in range(NG)]
for i in range(NV):
    gi = inv[i]
    for j in nbr[i]:
        if inv[j] != gi:
            gnbr[gi].add(int(inv[j]))
gnbr = [np.array(sorted(x), np.int64) for x in gnbr]
gcount = np.bincount(inv, minlength=NG)[:, None]
gact = np.unique(inv[np.where(ring)[0]])


def to_groups(W):
    G = np.zeros((NG, W.shape[1]))
    np.add.at(G, inv, W)
    return G / np.maximum(gcount, 1)


for _ in range(SMOOTH):
    G = to_groups(W)
    Gn = G.copy()
    for gi in gact:
        nb = gnbr[gi]
        if len(nb):
            Gn[gi] = 0.5 * G[gi] + 0.5 * G[nb].mean(0)
    W = Gn[inv]
    limit_reach(W)
    for m, pc in paw.values():  # 발바닥은 발 뼈끼리만 섞인다(정강이 몫은 다시 0 · 합은 그대로)
        sub = W[np.ix_(m, pc)]
        tot = W[m].sum(1, keepdims=True)
        W[m] = 0
        W[np.ix_(m, pc)] = sub / np.maximum(sub.sum(1, keepdims=True), 1e-9) * tot
    # 매끄럽게 하면서 다시 생긴 다른 다리 무게도 끊는다
    legw = np.stack([W[:, c].sum(1) for c in leg_idx.values()], 1)
    best = legw.argmax(1)
    for j, (k, c) in enumerate(leg_idx.items()):
        m = (best != j) & (legw[:, j] > 0)
        m[~ring] = False
        W[np.ix_(m, c)] = 0
order = np.argsort(-W, 1)
mask = np.zeros_like(W, bool)
np.put_along_axis(mask, order[:, :MAXW], True, 1)
W = np.where(mask & (W >= 0.01), W, 0)
s = W.sum(1, keepdims=True)
W = np.where(s > 0, W / np.maximum(s, 1e-9), W_old)
# 같은 자리 정점(UV 이음에서 갈라진 정점)은 무게를 하나로 — 다르면 움직일 때 이음이 벌어져 뒤가 비친다(12-02 언리얼에서 털에 흰 줄)
seam = 0
for g in groups.values():
    if len(g) > 1:
        m = W[g].mean(0)
        if np.abs(W[g] - m).max() > 1e-6:
            seam += 1
        W[g] = m
order2 = np.argsort(-W, 1)
mask2 = np.zeros_like(W, bool)
np.put_along_axis(mask2, order2[:, :MAXW], True, 1)
W = np.where(mask2, W, 0)
W = W / np.maximum(W.sum(1, keepdims=True), 1e-9)
print(f"[weights] 이음 정점 무게 맞춤 {seam} 무리")
# 원래 메시에 쓰기
for g in list(mesh.vertex_groups):
    mesh.vertex_groups.remove(g)
vg = [mesh.vertex_groups.new(name=n) for n in bones]
for j, g in enumerate(vg):
    nz = np.where(W[:, j] > 0)[0]
    for i in nz:
        g.add([int(i)], float(W[i, j]), "REPLACE")
cnt = (W > 0).sum(1)
print(f"[weights] 최대 영향 {cnt.max()} · 빈 정점 {(cnt == 0).sum()}")
for o in [o for o in scene.objects if o.name in ("proxy", "heat_arm", "tmp")]:
    bpy.data.objects.remove(o, do_unlink=True)
bpy.context.view_layer.objects.active = arm
for o in scene.objects:
    o.select_set(False)
has_col = bool(mesh.data.color_attributes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL")
print(f"[weights] 저장 {DST}")
