"""자세 기반 국소 가중치 완화 — 동작 프레임에서 실제로 늘어나는 자리만 무게 경사를 **미터 단위로** 넓힌다(뼈대 · 동작은 그대로) — docs/art/rigging-guide.md 「가죽 늘음」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_rig_relax.py -- <세트.glb> <결과.glb>
        [--actions run,trot,death] [--kernel 0.06,0.04,0.03,0.025] [--ratio 1.8] [--rounds 6] [--ring 3] [--step 1] [--max 4]
        [--cut hard|soft] [--tear-kernel 0]

왜: 늘음은 「이웃 두 정점의 무게 차 × 두 뼈가 그 자리를 옮기는 거리 차」다. Tripo 메시는 1 ~ 2 mm 모서리가 섞여 있어, 이웃 평균(모서리 몇 개)으로
무게를 펴면 경사가 몇 mm 안에 남아 작은 모서리가 3 ~ 10 배 늘어난다(2026-12-02 여우 달리기 사타구니 — 1.4 mm 모서리 10 배).
그래서 경사를 **쉰 자세 거리(키 × --kernel) 안 가우스 평균**으로 편다 — 메시 밀도와 상관없이 경사 폭이 몇 cm 가 된다.

1. 고른 동작(없으면 모두)의 모든 프레임(--step)에서 모서리 늘음 비를 재고, --ratio 를 넘는 모서리의 정점과 둘레 --ring 고리를 「완화 부위」로.
2. 그 부위만 붙인 위상(같은 자리 정점 = 한 점 — UV 이음이 안 벌어지게)의 점마다 반지름 키 × --kernel 안 가우스 평균(시그마 = 반지름 / 2).
   판마다 --kernel 의 다음 값(넓게 → 좁게). --kernel 0 이면 예전 방식(이웃 평균 --iters 번). 땅에 닿는 발바닥은 발 뼈끼리만.
3. 정점마다 --max 뼈 · 합 1 · 같은 자리 같은 값. 다시 재서 「기준 넘은 만큼 + 찢어짐 수」가 가장 작은 판을 쓴다(둘 연달아 나빠지면 멈춤).
기준값은 rig_check.py(찢어짐 3 배 · 키 2 %, 다리 늘음 p99.9 2.0)와 같은 식으로 잰다. 시험해 버린 것: 관절 보조 뼈(엉덩이 · 어깨 반 돌림 —
더 나빴다), 사타구니 가운데 다리 무게를 골반으로(굳은 경계 — 더 나빴다), 찢어짐 둘레만 넓은 커널(--tear-kernel, 기본 끔).
"""
import os
import sys

import bpy
from mathutils import kdtree
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


ACTS = [a for a in opt("--actions", "").split(",") if a]
RATIO = float(opt("--ratio", "1.8"))
ROUNDS = int(opt("--rounds", "6"))
PLANT = opt("--foot", "") == "plant"  # blender_rig_weights.py --foot plant 와 같게 — 모든 발바닥 고정
ITERS = int(opt("--iters", "8"))
RING = int(opt("--ring", "3"))
STEP = int(opt("--step", "1"))
MAXW = int(opt("--max", "4"))
KERNELS = [float(k) for k in opt("--kernel", "0.06,0.04,0.03,0.025").split(",")]  # > 0: 이웃 평균 대신 쉰 자세 거리(키 × 이 값) 안 가우스 평균 — 메시 밀도와 상관없이 무게 경사를 미터로 넓힌다
CUT = opt("--cut", "hard")  # hard = 큰 넷만 남김 · soft = 다섯째 무게를 빼 이어지게(시험 — 여우 · 검은 개 · 재칼로프 모두 hard 가 통과 수가 같거나 많았다)
TEARK = float(opt("--tear-kernel", "0"))  # > 0: 찢어짐 둘레만 넓은 커널(시험: 여우에서 더 나빴다 — 기본 끔)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = max((o for o in sc.objects if o.type == "MESH" and len(o.data.polygons) > 200), key=lambda o: len(o.data.vertices))
for o in list(sc.objects):
    if o.type == "MESH" and o != mesh:
        bpy.data.objects.remove(o, do_unlink=True)
prof = rig_legs.profile(arm)
me = mesh.data
NV = len(me.vertices)
bones = [b.name for b in arm.data.bones]
col = {n: i for i, n in enumerate(bones)}
gidx = {g.index: g.name for g in mesh.vertex_groups}


def read_w():
    W = np.zeros((NV, len(bones)))
    for v in me.vertices:
        for e in v.groups:
            n = gidx.get(e.group)
            if n in col:
                W[v.index, col[n]] = e.weight
    return W


def write_w(W):
    for g in list(mesh.vertex_groups):
        mesh.vertex_groups.remove(g)
    vg = [mesh.vertex_groups.new(name=n) for n in bones]
    for j, g in enumerate(vg):
        for i in np.where(W[:, j] > 0)[0]:
            g.add([int(i)], float(W[i, j]), "REPLACE")
    gidx.clear()
    gidx.update({g.index: g.name for g in mesh.vertex_groups})


arm.animation_data_create()
for tr in list(arm.animation_data.nla_tracks):
    tr.mute = True
acts = [a for a in bpy.data.actions if not ACTS or a.name in ACTS]
arm.animation_data.action = None
for b in arm.pose.bones:
    b.rotation_mode = "QUATERNION"
    b.rotation_quaternion = (1, 0, 0, 0)
    b.location = (0, 0, 0)
REST = rig_legs.mesh_points(mesh)
H = float(np.ptp(REST[:, 2]))
ed = np.array([e.vertices[:] for e in me.edges])
L0 = np.linalg.norm(REST[ed[:, 0]] - REST[ed[:, 1]], axis=1)
ok = L0 > 1e-5
ed, L0 = ed[ok], L0[ok]
# 붙인 위상(같은 자리 정점 무리)
key = np.round(REST / 1e-5).astype(np.int64)
_, inv = np.unique(key, axis=0, return_inverse=True)
inv = inv.ravel()
NG = int(inv.max()) + 1
gnbr = [set() for _ in range(NG)]
for a, b in ed:
    ga, gb = inv[a], inv[b]
    if ga != gb:
        gnbr[ga].add(int(gb))
        gnbr[gb].add(int(ga))
gnbr = [np.array(sorted(x), np.int64) for x in gnbr]
gcount = np.bincount(inv, minlength=NG)[:, None]
GP = np.zeros((NG, 3))
np.add.at(GP, inv, REST)
GP /= np.maximum(gcount, 1)
KD = kdtree.KDTree(NG)
for gi in range(NG):
    KD.insert(GP[gi], gi)
KD.balance()
# 발바닥 고정
paw = []
heads = {b.name: np.array(arm.matrix_world @ b.head_local) for b in arm.data.bones}
for L in prof["legs"].values():
    c = L["chain"]
    pc = [col[n] for n in c[L["foot"]:] if n in col]
    toe_p = heads[c[L["toe"]]] if L["toe"] < len(c) else np.array(arm.matrix_world @ arm.data.bones[c[-1]].tail_local)  # 게: 발끝 = 끝 마디 꼬리
    zb, za = toe_p[2], heads[c[L["foot"]]][2]
    top = zb + 0.35 * (za - zb)
    if PLANT or (za - zb) < 0.12 * (heads[c[L["up"]]][2] - zb):  # 발바닥 보행: 발바닥 전체(blender_rig_weights.py 와 같은 규칙)
        top = zb + 0.6 * (za - zb)  # 뒤꿈치 아래까지만(blender_rig_weights.py 와 같음)
    paw.append((pc, top))
leg_bones = [col[n] for L in prof["legs"].values() for n in L["chain"] if n in col] + [col[n] for c in prof.get("chains", []) for n in c if n in col]


def measure(W):
    """동작 모든 프레임: 모서리마다 가장 큰 늘음 비, 다리 늘음 p99.9 가장 큰 값, 찢어짐 수(가장 큰 프레임)."""
    write_w(W)
    rmax = np.ones(len(ed))
    p999, tears = 0.0, 0
    legw = W[:, leg_bones].sum(1)
    leg_e = (legw[ed[:, 0]] + legw[ed[:, 1]]) > 0.6
    for act in acts:
        arm.animation_data.action = act
        f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
        for f in range(f0, f1 + 1, STEP):
            sc.frame_set(f)
            co = rig_legs.mesh_points(mesh)
            L = np.linalg.norm(co[ed[:, 0]] - co[ed[:, 1]], axis=1)
            r = L / L0
            rmax = np.maximum(rmax, r)
            if leg_e.any():
                p999 = max(p999, float(np.percentile(r[leg_e], 99.9)))
            tears = max(tears, int(((r > 3.0) & (L - L0 > 0.02 * H)).sum()))
    arm.animation_data.action = None
    return rmax, p999, tears


def soft_cut(W):
    """정점마다 --max 뼈로 줄인다. --cut soft 는 다섯째 무게를 모두에서 빼 이웃 정점의 넷째 · 다섯째 뼈 순서가 바뀌는 자리에서도
    무게가 이어지게 한다(검은 개 달리기 가장 늘어난 모서리가 이 끊김 — 위 세 뼈는 같고 넷째가 달랐다). 시험에서 통과 수는 hard 와 같거나 적어 기본은 hard.
    언리얼 5.8 glTF 가져오기는 JOINTS_0(4 뼈)만 읽는다(GLTFMesh.cpp GetJointInfluences) — 그래서 --max 기본 4, 8 은 블렌더에서만 맞는 숫자."""
    srt = -np.sort(-W, 1)
    if W.shape[1] > MAXW:
        if CUT == "soft":
            W = np.maximum(W - srt[:, MAXW][:, None], 0)
        else:
            W = np.where(W >= srt[:, MAXW - 1][:, None], W, 0)
    W = np.where(W >= 0.01, W, 0)
    return W / np.maximum(W.sum(1, keepdims=True), 1e-9)


W = read_w()
rmax, p999, tears = measure(W)
print(f"[relax] 처음: 다리 늘음 p99.9 {p999:.2f} · 찢어짐 {tears} · 늘음 > {RATIO} 모서리 {(rmax > RATIO).sum()}")
def score_of(p, t):
    """기준(다리 늘음 ≤ 2.0 · 찢어짐 0)을 먼저: 기준 넘은 만큼 + 찢어짐 수, 같으면 늘음이 작은 판."""
    return 10 * max(0.0, p - 2.0) + t + 0.01 * p


best = (score_of(p999, tears), W.copy(), p999, tears)
worse = 0
for rd in range(ROUNDS):
    bad = np.zeros(NG, bool)
    bad[inv[ed[rmax > RATIO].ravel()]] = True
    for _ in range(RING):
        grow = bad.copy()
        for gi in np.where(bad)[0]:
            grow[gnbr[gi]] = True
        bad = grow
    act = np.where(bad)[0]
    if not len(act):
        break
    G = np.zeros((NG, W.shape[1]))
    np.add.at(G, inv, W)
    G /= np.maximum(gcount, 1)
    KERNEL = KERNELS[min(rd, len(KERNELS) - 1)]
    if KERNEL > 0:
        # 찢어짐 둘레(늘음 2.5 배 · 키 1.5 % 넘게 늘어난 긴 모서리에서 --tear-kernel × 키 안)는 넓은 커널 — 긴 모서리는 좁은 경사로 못 편다
        tear_e = (rmax > 2.5) & ((rmax - 1) * L0 > 0.015 * H) & (TEARK > 0)
        tz = set()
        for gi in np.unique(inv[ed[tear_e].ravel()]):
            tz.update(h[1] for h in KD.find_range(GP[gi], TEARK * H))
        act = np.union1d(act, np.array(sorted(tz), np.int64))
        Gn = G.copy()
        for gi in act:
            rad = (TEARK if gi in tz else KERNEL) * H
            hits = KD.find_range(GP[gi], rad)
            idx = np.array([h[1] for h in hits], np.int64)
            dd = np.array([h[2] for h in hits])
            w = np.exp(-0.5 * (dd / (0.5 * rad)) ** 2)
            Gn[gi] = (G[idx] * w[:, None]).sum(0) / w.sum()
        G = Gn
    else:
        for _ in range(ITERS):
            Gn = G.copy()
            for gi in act:
                nb = gnbr[gi]
                if len(nb):
                    Gn[gi] = 0.5 * G[gi] + 0.5 * G[nb].mean(0)
            G = Gn
    Wn = G[inv]
    for pc, ztop in paw:  # 발바닥은 발 뼈끼리만
        m = (Wn[:, pc].sum(1) >= 0.5) & (REST[:, 2] < ztop)
        sub = Wn[np.ix_(m, pc)]
        tot = Wn[m].sum(1, keepdims=True)
        Wn[m] = 0
        Wn[np.ix_(m, pc)] = sub / np.maximum(sub.sum(1, keepdims=True), 1e-9) * tot
    Wn = soft_cut(Wn)
    G2 = np.zeros((NG, Wn.shape[1]))  # 같은 자리 정점 같은 값(한도 · 버림 뒤에도)
    np.add.at(G2, inv, Wn)
    Wn = (G2 / np.maximum(gcount, 1))[inv]
    rmax2, p2, t2 = measure(Wn)
    score = score_of(p2, t2)
    print(f"[relax] {rd + 1} 판(커널 {KERNEL}): 완화 정점 무리 {len(act)} → 다리 늘음 p99.9 {p2:.2f} · 찢어짐 {t2} · 늘음 > {RATIO} 모서리 {(rmax2 > RATIO).sum()}")
    W, rmax = Wn, rmax2  # 나빠져도 한 판은 더 가 본다(다음 판 커널이 다를 수 있음) — 둘 연달아 나빠지면 멈춤
    if score < best[0]:
        best = (score, Wn.copy(), p2, t2)
        worse = 0
    else:
        worse += 1
        if worse >= 2:
            break
write_w(best[1])
print(f"[relax] 고른 판: 다리 늘음 p99.9 {best[2]:.2f} · 찢어짐 {best[3]}")
for tr in arm.animation_data.nla_tracks:
    tr.mute = False
arm.animation_data.action = None
for b in arm.pose.bones:
    b.rotation_quaternion = (1, 0, 0, 0)
    b.location = (0, 0, 0)
has_col = bool(me.color_attributes)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_vertex_color="ACTIVE" if has_col else "MATERIAL", export_influence_nb=MAXW)
print(f"[relax] 저장 {DST}")
