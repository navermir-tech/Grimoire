"""볼퍼팅어 막(날다람쥐 막 — 옆구리에 붙인 닫힌 껍질 슬롯)에 옆구리 뼈를 달아 걷기 · 쉼에선 걷어 올리고 활공에선 편다.
docs/art/rigging-guide.md 「볼퍼팅어 막 옆구리 뼈」.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_membrane_bones.py -- <세트.glb> <결과.glb>
        [--slot WolpertingerMembrane] [--bones 3] [--tuck-angle -70] [--tuck-scale 0.4] [--glide-angle 0] [--glide-scale 1.0]
        [--tuck-actions idle,walk,walkslow,run,death,membrane_idle] [--spread-action spread] [--fold-action fold] [--glide-action glide]
        [--reach-limbs 0] [--span 0.12] [--root-band 0] [--end-fit 0] [--tuck-front "각,길이"] [--tuck-back "각,길이"] [--tuck-slide "앞 m,뒤 m"]
        [--tuck-lens "길이,길이,…"] [--tuck-angs "각,각,…"]

입력은 blender_patagium_actions.py 가 낸 세트(다리 벌림 · 몸 동작은 그대로 둔다). 막은 생물 3D 판(뿌리 줄을 몸에 6 mm 꽂은 닫힌 껍질,
뿌리 → 바깥 곧은 줄 25 개 · 12 cm)이라 다리와 따로 논다 — 예전 판(막을 다리 무게로 섞음)과 다름.
- 뼈: 쪽마다 --bones 개(`patagium_<n>.L/R`, 앞 → 뒤), 머리 = 뿌리 줄, 꼬리 = 그 자리 뿌리 → 바깥 평균 방향, 부모 = 그 앞뒤 자리의 척추 뼈.
  로컬 X = 몸 앞뒤 축(뿌리 줄) — X 둘레 돌림이 막을 경첩처럼 들고, 로컬 Y 크기가 막을 뿌리 쪽으로 모은다(주름 한 겹으로 걷힘).
- 무게: 막 정점마다 뿌리에서 바깥까지 몫 t(0 ~ 1)만큼 옆구리 뼈(앞뒤로는 이웃 뼈 둘을 선형으로 섞음), 나머지 1 − t 는
  뿌리 자리에서 가장 가까운 몸 정점의 척추 무게(다리 무게는 뺌 — 뿌리가 몸통만 따름, 다리가 움직여도 막 뿌리가 안 찢어짐).
- 동작: 걷어 올림(뼈마다 뿌리 → 바깥이 수평에서 --tuck-angle 도 · 길이 --tuck-scale) = 가만히 · 걷기 · 뛰기 · 죽기 · 막 가만히(숨 ±3°),
  펴기 = 걷음 → 활공 자세(수평에서 --glide-angle 도 · 길이 --glide-scale), 접기 = 활공 → 걷음, 활공 = 활공 자세(떨림 ±3°).
  각은 몸 기준(쉼 메시의 뼈 방향에서 잼) — 막 메시가 좌우 · 앞뒤로 조금씩 달리 늘어져도 같은 각으로 맞춘다.
- --reach-limbs 1(12-03 메인 「날다람쥐 막은 손목 ~ 발목을 잇는다」): 활공 자세를 고정 각 · 길이 대신 프레임마다 다리에 맞춘다 —
  뼈마다 과녁 = 같은 쪽 앞 손목(앞발 뼈 머리) ↔ 뒷발목(뒷발 뼈 머리)을 그 뼈 앞뒤 자리 몫으로 이은 점, 뼈 축(몸 앞뒤) 둘레로 과녁 쪽 각 +
  길이 크기(과녁까지 거리 ÷ 뼈 길이). 바깥 가장자리가 손목 · 발목 선에 놓여 모서리가 들리지 않는다(고정 0° 에선 앞뒤 끝 L 10° · R 6° 들림).
  펴기 · 접기는 걷음 ↔ 이 자세를 섞는다.
- --tuck-front · --tuck-back "각,길이"(12-03 메인 「5 판」): 땅 동작에서 앞 · 뒤 끝 뼈만 따로 접는다 — 끝 지느러미가 앞 · 뒤 보기에서 몸 · 다리
  실루엣 밖으로 삐져나오지 않게. --tuck-slide "앞,뒤"(m)는 그 끝 뼈를 막 가운데 쪽으로 민다(겨드랑이 · 사타구니 모서리를 다리 뒤로).
  셋 다 걷음 몫만큼만 먹는다 — 활공에선 0, 펴기 · 접기에선 섞임. 음수 각을 넘길 땐 앞에 빈칸을 둔다(" -150,0.5" — 옵션으로 읽히지 않게).
- --tuck-lens · --tuck-angs(12-03 메인 「7 판 — 옆 잎 꼴」): 땅 동작의 접는 길이 · 각을 뼈마다 다르게(앞 → 뒤 값 목록 — 수가 뼈 수와 다르면
  막 앞뒤 자리 몫으로 선형 보간). 가운데는 길고 앞뒤 끝은 짧게 주면 옆에서 아래 가장자리가 팔꿈치에서 내려왔다 무릎으로 올라가는 잎 꼴이 된다
  (모두 같은 길이면 네모 판). --tuck-front · --tuck-back 을 같이 주면 끝 뼈는 그 값이 이긴다. 활공에선 0(걷음 몫만큼).
"""
import math
import sys

import os

import bpy
import numpy as np
from mathutils import Matrix, Quaternion, Vector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rig_legs  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, DST = argv[0], argv[1]


def opt(n, d):
    return argv[argv.index(n) + 1] if n in argv else d


SLOT = opt("--slot", "WolpertingerMembrane")
NB = int(opt("--bones", "3"))
TUCK_ANG = float(opt("--tuck-angle", "-70"))
TUCK_S = float(opt("--tuck-scale", "0.4"))
GLIDE_ANG = float(opt("--glide-angle", "0"))
GLIDE_S = float(opt("--glide-scale", "1.0"))
REACH = opt("--reach-limbs", "0") == "1"
BAND = float(opt("--root-band", "0"))  # > 0: 뿌리 → 바깥 몫 이만큼에서 뼈 무게 1(0 = 예전 — 몫 t 그대로 선형, 활공에서 끝 모서리가 반만 따라 돌아 아래로 뾰족하게 처짐)
END_FIT = int(opt("--end-fit", "0"))  # > 0: 앞뒤 끝 이 수만큼 칸의 뿌리 · 바깥 · 길이를 가운데 칸 직선으로(끝 마개 — 아래)
SPAN = float(opt("--span", "0.12"))  # 끝 뼈를 막 앞뒤 끝에서 이 몫 안쪽에 — 끝 칸(앞뒤 뾰족한 모서리)은 끝 뼈만 따라 더 처진 쉼 각을 그대로 들고 다님
TUCK_ACTS = opt("--tuck-actions", "idle,walk,walkslow,run,death,membrane_idle").split(",")
A_SPREAD, A_FOLD, A_GLIDE = opt("--spread-action", "spread"), opt("--fold-action", "fold"), opt("--glide-action", "glide")
BINS = int(opt("--bins", "25"))
# 끝 뼈 따로 접기(메인 12-03 5 판 ①): 땅 동작에서 앞 · 뒤 끝 뼈만 "각,길이" 로 — 끝 지느러미가 앞 · 뒤 보기 몸 실루엣 밖으로 나오지 않게
END_TUCK = {k: tuple(float(x) for x in opt(f"--tuck-{k}", "").split(",")) for k in ("front", "back") if opt(f"--tuck-{k}", "")}
TUCK_LENS = [float(x) for x in opt("--tuck-lens", "").split(",") if x.strip()]  # 뼈마다 접는 길이(앞 → 뒤) — 옆 잎 꼴
TUCK_ANGS = [float(x) for x in opt("--tuck-angs", "").split(",") if x.strip()]  # 뼈마다 접는 각(앞 → 뒤)
SLIDE = [float(x) for x in opt("--tuck-slide", "0,0").split(",")]  # 땅 동작에서 앞 · 뒤 끝 뼈를 막 가운데 쪽으로 미는 거리(m) — 겨드랑이 · 사타구니 모서리가 다리 밖으로 삐져나오지 않게(늘어진 가죽이 모임)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
scene = bpy.context.scene
arm = next(o for o in scene.objects if o.type == "ARMATURE")
me = max((o for o in scene.objects if o.type == "MESH"), key=lambda o: len(o.data.vertices))
for a in bpy.data.actions:
    a.use_fake_user = True
arm.animation_data_create()
arm.animation_data.action = None
for b in arm.pose.bones:
    b.matrix_basis = Matrix()
bpy.context.view_layer.update()

# 메시가 바뀌어도(생물 3D 5 판 등) 정점 번호에 기대지 않는다 — 막은 재질 슬롯 이름(가져오기가 붙이는 .001 도 받음)으로, 뿌리 · 바깥은
# 앞뒤 칸마다 모양으로, 몸 무게는 가장 가까운 몸 정점으로 찾는다
mi = [i for i, m in enumerate(me.data.materials) if m and (m.name == SLOT or m.name.startswith(SLOT + "."))]
assert mi, f"막 슬롯 {SLOT} 없음 — {[m.name for m in me.data.materials]}"
mv = set()
for p in me.data.polygons:
    if p.material_index in mi:
        mv.update(p.vertices)
mv = np.array(sorted(mv))
MW = me.matrix_world
CO = np.array([list(MW @ v.co) for v in me.data.vertices])
body = np.setdiff1d(np.arange(len(CO)), mv)
print(f"[membrane] 막 정점 {len(mv)} · 몸 정점 {len(body)}")

# 몸 정점 kd — 뿌리 자리 무게를 빌린다
from mathutils.kdtree import KDTree  # noqa: E402
kd = KDTree(len(body))
for k, i in enumerate(body):
    kd.insert(Vector(CO[i]), k)
kd.balance()

gi = {g.index: g.name for g in me.vertex_groups}
VW = {v.index: {gi[e.group]: e.weight for e in v.groups if e.weight > 0} for v in me.data.vertices}

def torso_bone(y):
    """그 앞뒤 자리(y)를 덮는 몸통 척추 뼈(꼬리 · 목 · 머리 뺌)."""
    best, bd = None, 1e9
    for b in arm.data.bones:
        if not b.name.startswith("spine"):
            continue
        h, t = arm.matrix_world @ b.head_local, arm.matrix_world @ b.tail_local
        if b.name in ("spine", "spine.001", "spine.002", "spine.003", "spine.009", "spine.010", "spine.011"):
            continue  # 꼬리 · 머리
        lo, hi = min(h.y, t.y), max(h.y, t.y)
        d = 0 if lo <= y <= hi else min(abs(y - lo), abs(y - hi))
        if d < bd:
            best, bd = b.name, d
    return best


new_groups = {}
plan = {}
FRAC = {}  # 뼈 → 막 앞뒤 자리 몫(0 = 앞 끝, 1 = 뒤 끝)
PROBE = {}  # 뼈 → 겨눔 탐침(쉼 월드 자리)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
AW_INV = arm.matrix_world.inverted()
CX = float(np.median(CO[body, 0]))  # 몸 가운데 x(메시가 원점에서 조금 비켜 있어도 좌우를 바로 가름)
for side, sgn in (("L", 1), ("R", -1)):
    ids = mv[(CO[mv, 0] - CX) * sgn > 0]
    assert len(ids) > 10, f"막 {side} 정점 {len(ids)} — 막이 한쪽에만 있나?"
    P = CO[ids]
    y0, y1 = P[:, 1].min(), P[:, 1].max()
    edges = np.linspace(y0, y1 + 1e-6, BINS + 1)
    yc = (edges[:-1] + edges[1:]) / 2
    roots, outs, lens = np.zeros((BINS, 3)), np.zeros((BINS, 3)), np.zeros(BINS)
    full = np.zeros(BINS, bool)
    for j in range(BINS):
        s = (P[:, 1] >= edges[j]) & (P[:, 1] < edges[j + 1])
        q = P[s]
        if len(q) < 2:
            continue  # 빈 칸(막 줄이 듬성한 메시) — 아래에서 이웃 칸으로 메움
        r = q[np.argmin(np.abs(q[:, 0] - CX))]  # 뿌리 = 가장 안쪽(몸에 꽂힌 줄)
        d = np.linalg.norm(q - r, axis=1)
        roots[j], outs[j], lens[j], full[j] = r, q[np.argmax(d)], d.max(), True
    if not full.all():
        print(f"[membrane] {side} 빈 칸 {int((~full).sum())}/{BINS} — 이웃 칸 사이 직선으로 메움")
        for arr in (roots, outs):
            for c in range(3):
                arr[~full, c] = np.interp(yc[~full], yc[full], arr[full, c])
        lens[~full] = np.interp(yc[~full], yc[full], lens[full])
    if END_FIT > 0 and BINS > 2 * END_FIT + 2:
        # 앞뒤 끝 칸은 막 끝 마개(뿌리에서 아래로 늘어진 둥근 끝)라 「가장 안쪽 정점」이 뿌리가 아니다 — 끝 마개 아래 정점이 t ≈ 0(몸통 무게만)으로
        # 남아 활공에서 앞 · 뒤 모서리에 아래로 뾰족한 가시가 섰다(12-03). 가운데 칸 뿌리 · 바깥 · 길이를 y 에 대한 직선으로 맞춰 끝 칸에 씀
        mid = slice(END_FIT, BINS - END_FIT)
        for arr in (roots, outs):
            for c in (0, 2):
                k1, k0 = np.polyfit(yc[mid], arr[mid, c], 1)
                arr[:END_FIT, c] = k1 * yc[:END_FIT] + k0
                arr[-END_FIT:, c] = k1 * yc[-END_FIT:] + k0
        k1, k0 = np.polyfit(yc[mid], lens[mid], 1)
        lens[:END_FIT] = k1 * yc[:END_FIT] + k0
        lens[-END_FIT:] = k1 * yc[-END_FIT:] + k0
        roots[:END_FIT, 1] = yc[:END_FIT]
        roots[-END_FIT:, 1] = yc[-END_FIT:]
    # 정점마다 뿌리 → 바깥 몫 t, 앞뒤 자리
    T = np.zeros(len(ids))
    for k, p in enumerate(P):
        j = min(BINS - 1, max(0, int(np.searchsorted(edges, p[1]) - 1)))
        T[k] = min(1.0, np.linalg.norm((p - roots[j])[[0, 2]]) / max(lens[j], 1e-4))  # 앞뒤(y)는 빼고 옆 · 높이 거리
    fr = [SPAN + (1 - 2 * SPAN) * (k / (NB - 1)) for k in range(NB)] if NB > 1 else [0.5]  # 앞뒤 끝 뼈 자리(막 길이 몫)
    BY = [y0 + f * (y1 - y0) for f in fr]
    names = []
    for k, by in enumerate(BY):
        j = int(np.argmin(np.abs(yc - by)))
        js = slice(max(0, j - 2), min(BINS, j + 3))
        h = roots[js].mean(0)
        dv = (outs[js] - roots[js]).mean(0)
        L = float(lens[js].mean())
        dv = dv / np.linalg.norm(dv) * L
        nm = f"patagium_{k + 1}.{side}"
        # 겨눔 탐침(--reach-limbs): 이 뼈 앞뒤 칸 막 정점 중 뼈 방향으로 가장 먼 정점 — 활공에서 이 점을 손목 ↔ 발목 선에 둔다
        # (뼈 끝을 두면 끝 칸의 둥근 모서리가 쉼 모양대로 선 위로 말려 올라갔다 — 앞 끝 +2.7 · 뒤 끝 +5.3 cm, 12-03)
        win = (P[:, 1] >= edges[js.start]) & (P[:, 1] < edges[js.stop])
        PROBE[nm] = Vector(P[win][int(np.argmax((P[win] - h) @ (dv / L)))]) if win.any() else Vector(h + dv)
        b = eb.new(nm)
        b.head = AW_INV @ Vector(h)
        b.tail = AW_INV @ Vector(h + dv)
        # 로컬 X = 몸 앞뒤 축(뿌리 줄) — 뿌리 줄 방향에 가장 가깝게 굴림
        axis = Vector((0, 1, 0))
        best = None
        for roll in np.radians(np.arange(-180, 180, 1.0)):
            b.roll = roll
            x = (arm.matrix_world.to_3x3() @ b.x_axis).normalized()
            sc = abs(x.dot(axis))
            if best is None or sc > best[0]:
                best = (sc, roll)
        b.roll = best[1]
        par = torso_bone(by)
        b.parent = eb[par]
        b.use_deform = True
        names.append(nm)
        print(f"[membrane] {nm} 머리 {tuple(np.round(h, 3))} 길이 {L:.3f} m · 방향 {tuple(np.round(dv / L, 2))} · 부모 {par}")
    # 앞뒤 섞음(이웃 둘 선형)
    W = np.zeros((len(ids), NB))
    for k, p in enumerate(P):
        y = p[1]
        if NB == 1 or y <= BY[0]:
            W[k, 0] = 1
        elif y >= BY[-1]:
            W[k, -1] = 1
        else:
            m = int(np.searchsorted(BY, y)) - 1
            u = (y - BY[m]) / (BY[m + 1] - BY[m])
            W[k, m], W[k, m + 1] = 1 - u, u
    plan[side] = (ids, T, W, names, roots, edges)
    FRAC.update({nm: f for nm, f in zip(names, fr)})
bpy.ops.object.mode_set(mode="OBJECT")

# 무게: 막 정점을 모든 무리에서 빼고 다시
for side, (ids, T, W, names, roots, edges) in plan.items():
    for nm in names:
        new_groups[nm] = me.vertex_groups.get(nm) or me.vertex_groups.new(name=nm)
for g in me.vertex_groups:
    g.remove([int(i) for i in mv])
for side, (ids, T, W, names, roots, edges) in plan.items():
    for k, i in enumerate(ids):
        t = float(T[k]) if BAND <= 0 else min(1.0, float(T[k]) / BAND)  # --root-band: 뿌리 띠 안에서만 몸 ↔ 뼈 섞음(바깥은 뼈 1 — 판째 돎)
        for n, nm in enumerate(names):
            if W[k, n] * t > 1e-4:
                new_groups[nm].add([int(i)], float(W[k, n] * t), "REPLACE")
        j = min(BINS - 1, max(0, int(np.searchsorted(edges, CO[i, 1]) - 1)))
        _, bk, _ = kd.find(Vector(roots[j]))
        src = {g: w for g, w in VW[int(body[bk])].items() if g.startswith("spine")}  # 몸통만 — 다리 무게를 빌리면 걸을 때 뿌리가 다리 따라 찢어짐(앞 뼈 ↔ 앞 정강이)
        if not src:
            src = {torso_bone(float(CO[i, 1])): 1.0}
        tot = sum(src.values()) or 1.0
        for gname, w in src.items():
            if (1 - t) * w / tot > 1e-4:
                me.vertex_groups[gname].add([int(i)], float((1 - t) * w / tot), "ADD")
print(f"[membrane] 무게 — 막 정점 {len(mv)}: 옆구리 뼈 t, 나머지 1 − t 는 뿌리 자리 몸 척추 무게")

# 위로 드는 돌림 부호(쪽마다): +X 둘레 돌림이 꼬리를 올리면 +1
SIGN, ALPHA = {}, {}
for side, (ids, T, W, names, roots, edges) in plan.items():
    for nm in names:
        b = arm.data.bones[nm]
        M = arm.matrix_world @ b.matrix_local
        d0 = (M.to_3x3() @ Vector((0, 1, 0)))
        d1 = (M.to_3x3() @ (Quaternion((1, 0, 0), math.radians(10)) @ Vector((0, 1, 0))))
        SIGN[nm] = 1 if d1.z > d0.z else -1
        ALPHA[nm] = math.degrees(math.atan2(d0.z, math.hypot(d0.x, 0)))  # 쉼에서 뿌리 → 바깥이 수평에서 몇 도(+ 위)
        print(f"[membrane] {nm} 쉼 각 {ALPHA[nm]:.0f}° → 걷음 {TUCK_ANG:.0f}° · 활공 {GLIDE_ANG:.0f}°")
PAT = [nm for side in plan for nm in plan[side][3]]


def pose(nm, ang, s):
    """ang = 뿌리 → 바깥 목표 각(수평에서, + 위). 쉼 각과의 차만큼 뿌리 줄 둘레로 돌린다."""
    pb = arm.pose.bones[nm]
    pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians((ang - ALPHA[nm]) * SIGN[nm]))
    pb.scale = (1.0, s, 1.0)


def end_of(nm):
    side = nm.split(".")[-1]
    names = plan[side][3]
    return "front" if nm == names[0] else ("back" if nm == names[-1] else None)


def _per_bone(vals, nm, base):
    """앞 → 뒤 값 목록에서 이 뼈의 값(막 앞뒤 자리 몫으로 선형 보간). 목록이 없으면 base."""
    if not vals:
        return base
    if len(vals) == 1:
        return vals[0]
    return float(np.interp(FRAC[nm], np.linspace(0.0, 1.0, len(vals)), vals))


def key(act, f, ang, s, reach=0.0, tw=None):
    """reach > 0(--reach-limbs): 활공 자세를 손목 · 발목 과녁으로 — 걷음(ang · s) ↔ 과녁 자세를 reach 몫으로 섞음.
    tw = 걷음 몫(1 = 다 접음, 0 = 활공) — --tuck-front/back 끝 뼈를 이 몫만큼 따로 접음. None 이면 1 − reach."""
    tgt = reach_pose() if reach > 0 else {}
    tw = (1.0 - reach) if tw is None else tw
    for nm in PAT:
        a_, s_ = ang, s
        if TUCK_LENS or TUCK_ANGS:  # 뼈마다 다른 접기 — 걷음 몫만큼(활공에선 0)
            a_ = ang + (_per_bone(TUCK_ANGS, nm, TUCK_ANG) - TUCK_ANG) * tw
            s_ = s + (_per_bone(TUCK_LENS, nm, TUCK_S) - TUCK_S) * tw
        e = END_TUCK.get(end_of(nm))
        if e:
            a_, s_ = ang + (e[0] - TUCK_ANG) * tw, s + (e[1] - TUCK_S) * tw
        pose(nm, a_, s_)
        pb = arm.pose.bones[nm]
        if any(SLIDE):
            e_ = end_of(nm)
            d_ = {"front": SLIDE[0], "back": -SLIDE[1]}.get(e_, 0.0)  # 세계 +Y = 뒤
            ax_ = (arm.matrix_world.to_3x3() @ arm.data.bones[nm].matrix_local.to_3x3()).col[0]
            pb.location = (d_ * tw * (1 if ax_.y > 0 else -1), 0, 0)
            pb.keyframe_insert("location", frame=f, group=nm)
        if nm in tgt:
            th0 = (a_ - ALPHA[nm]) * SIGN[nm]
            th, sc = tgt[nm]
            pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(th0 + (th - th0) * reach))
            pb.scale = (1.0, s_ + (sc - s_) * reach, 1.0)
        pb.keyframe_insert("rotation_quaternion", frame=f, group=nm)
        pb.keyframe_insert("scale", frame=f, group=nm)


LEGP = rig_legs.profile(arm)["legs"] if REACH else {}


def reach_pose():
    """지금 프레임(다리 · 척추 자세)에서 뼈마다 과녁 각(뼈 X 둘레, 도) · 길이 크기 — 과녁 = 손목 ↔ 발목을 뼈 자리 몫으로 이은 점."""
    for nm in PAT:  # 막 뼈는 쉼(돌림 없음)으로 놓고 그 프레임의 머리 · 축을 잰다
        arm.pose.bones[nm].rotation_quaternion = Quaternion()
        arm.pose.bones[nm].scale = (1, 1, 1)
    bpy.context.view_layer.update()
    W3 = arm.matrix_world
    out = {}
    for nm in PAT:
        sd = nm[-1]
        wr = W3 @ arm.pose.bones[LEGP["F" + sd]["chain"][LEGP["F" + sd]["foot"]]].head
        an = W3 @ arm.pose.bones[LEGP["B" + sd]["chain"][LEGP["B" + sd]["foot"]]].head
        tg = wr + (an - wr) * FRAC[nm]
        M = W3 @ arm.pose.bones[nm].matrix
        h = M.to_translation()
        X = (M.to_3x3() @ Vector((1, 0, 0))).normalized()
        Y = (M.to_3x3() @ Vector((0, 1, 0))).normalized()
        Z = (M.to_3x3() @ Vector((0, 0, 1))).normalized()
        d = tg - h
        dy, dz = d.dot(Y), d.dot(Z)
        # 탐침의 뼈 로컬 자리(쉼) — 크기는 Y 로만: 돌린 뒤 (s·py, pz) 가 과녁 방향 · 거리에 오게
        q = (arm.matrix_world @ arm.data.bones[nm].matrix_local).inverted() @ PROBE[nm]
        py, pz = max(q.y, 1e-4), q.z
        dl = math.hypot(dy, dz)
        sc = math.sqrt(max(dl * dl - pz * pz, 1e-8)) / py
        th = math.degrees(math.atan2(dz, dy) - math.atan2(pz, sc * py))
        out[nm] = (th, sc)
    return out


def smooth(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


done = []
for act in list(bpy.data.actions):
    nm = act.name.split("|")[-1].lower()
    cands = [A_SPREAD, A_FOLD, A_GLIDE] + TUCK_ACTS
    base = nm if nm in cands else max((n for n in cands if nm.endswith(n)), key=len, default=None)  # membrane_idle 이 idle 로 읽히지 않게
    if not base:
        continue
    arm.animation_data.action = act
    if act.slots:
        arm.animation_data.action_slot = act.slots[0]
    f0, f1 = int(act.frame_range[0]), int(act.frame_range[1])
    n = max(1, f1 - f0)
    for f in range(f0, f1 + 1):
        u = (f - f0) / n
        if REACH and base in (A_SPREAD, A_FOLD, A_GLIDE):
            scene.frame_set(f)  # 다리 · 척추 자세(그 동작 키)
            a = smooth(u) if base == A_SPREAD else (1 - smooth(u) if base == A_FOLD else 1.0)
            key(act, f, TUCK_ANG, TUCK_S, reach=a)
        elif base == A_SPREAD or base == A_FOLD:
            a = smooth(u) if base == A_SPREAD else 1 - smooth(u)
            key(act, f, TUCK_ANG + (GLIDE_ANG - TUCK_ANG) * a, TUCK_S + (GLIDE_S - TUCK_S) * a, tw=1 - a)
        elif base == A_GLIDE:
            key(act, f, GLIDE_ANG + 3 * math.sin(2 * math.pi * u), GLIDE_S, tw=0.0)
        elif base == "membrane_idle":
            key(act, f, TUCK_ANG + 3 * math.sin(2 * math.pi * u), TUCK_S)
        else:
            if f in (f0, f1) or (f - f0) % 6 == 0:
                key(act, f, TUCK_ANG, TUCK_S)
    done.append(base)
arm.animation_data.action = None
print(f"[membrane] 키 — {done}")
# 저장(동작 모두 — NLA 없이 내보내기)
bpy.ops.export_scene.gltf(filepath=DST, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS",
                          export_skins=True)
print(f"[membrane] 저장 {DST}")
