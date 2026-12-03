"""두 발 새 리그 고치기 — 꽁지 부채(tail_fan.L · R) 뼈 자리 · 무게와 다리 바지 무게(몸 숙임에 발목이 늘어나는 것).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tail_fan_fix.py -- <리깅.glb> <결과.glb>
        [--tail-fan 1] [--tail-axis 1] [--leg-fix 1]
        [--fan-angle 30] [--fan-ramp 0.11,0.50] [--fan-t1 1.0] [--fan-t1-ramp 0.19,0.57]
        [--leg-band 0.04,0.94] [--leg-full 0.02] [--leg-smooth 0] [--write patch|export] [--report <out.json>]

리깅된 glb(art/tools/blender_rig_bird.py 뼈대 · 동작 없는 원본)를 받아 뼈 자리 · 무게만 고친다 — 정점 · 면 · UV · 재질 · 텍스처 · 뼈 이름 · 뼈 수는 그대로.

① 꽁지 부채(--tail-fan 1): blender_rig_bird.py 는 tail_fan.L · R 을 tail.002 와 한 자리(머리 = 꽁지 밑동 다음 마디, 끝 = 꽁지 끝 ± 4 % 옆)에
   겹쳐 놓고 무게도 좌우를 가리지 않아(번개매 TH_fw14: 셋 다 x −0.66 ~ +0.66 에 0.24 씩) 부채 뼈를 돌려도 꽁지 폭이 그대로였다.
   - 뼈: 부채 두 뼈 머리를 꽁지 밑동(tail.001 머리 = 엉덩이 위 꽁지 뿌리)으로 옮긴다 — 깃이 모이는 자리라 이 둘레로 돌려야 부채가 된다
     (tail.002 머리 = 뿌리에서 꽁지를 따라 0.34 m 뒤에서 돌리면 25° 에도 폭 1.4 배를 못 넘는다). 부모 머리와 같은 자리(거리 0)라
     glTF 가져오기(TEMPERANCE)가 tail.001 길이 · 방향을 셀 때 빠진다 → tail.001 · tail.002 의 가져온 뼈 끝이 그대로(꽁지 끝 겨눔에 쓰임).
     방향: 꽁지 면 안에서 제 쪽 반의 가운데를 보고, 로컬 Z = 꽁지 면 법선(Z 둘레로 돌리면 부채가 펴짐).
   - 무게: 꽁지 무게 합(tail.001 + tail.002 + tail_fan.L + R)은 정점마다 그대로 두고 안에서만 나눈다.
     · tail.001 몫: 뿌리 쪽은 그대로, 꽁지를 따라 --fan-t1-ramp(꽁지 길이 비) 구간에서 --fan-t1 만큼 줄여 깃 끝은 부채 뼈가 다 맡는다
       (TH_fw14 는 깃 끝에서도 0.27 이 tail.001 — 돌려도 73 % 만 따라왔다).
     · 남은 몫(자식 몫)은 부채 L · R 이 나눈다: 뿌리에서 본 깃 방향 각 α 가 --fan-angle 도(기본 30) 넘는 바깥은 제 쪽 하나,
       가운데(α = 0)는 반반 — 가운데 깃이 갈라지지 않는다. 뿌리 쪽(--fan-ramp 꽁지 길이 비 앞)은 반반이라 밑동이 꺾이지 않는다.
     · tail.002 는 무게 0(뼈는 그대로 — 꽁지 끝 겨눔 · 동작 키에 쓰임). 그래서 기존 동작의 tail(pitch) 는 꽁지 전체가 뿌리 둘레로 한 몸으로 든다.
   - --tail-axis 1: tail.001 의 쉰 방향(로컬 Y)을 꽁지 면 방향(뿌리 → 깃 끝)으로 굴린다(머리 · 무게 · 동작은 그대로 — 방향만).
     blender_bird_actions.py 의 --wf-tail-fan 은 부채 축을 「X × tail.001 방향」으로 잡는데, TH_fw14 의 tail.001 은 꽁지 면보다 34° 덜 숙어
     축이 면 법선에서 34° 기울었다. 고치면 그 축이 면 법선이 된다.
② 다리 바지(--leg-fix 1): 정강이를 덮은 깃 바지 정점이 몸(spine.001 · spine.002 · chest) 무게를 0.6 ~ 0.9 까지 받아, 몸을 엉덩이 둘레로
   숙이면(선 날갯짓 15°) 바지 끝이 발목뼈(tarsus) 무게 정점과 따로 움직여 발목 둘레 모서리가 두 배 넘게 늘었다(최대 3.4 배 · 30 mm).
   다리 무게가 조금이라도 있는 정점에서 몸 무게를 같은 쪽 정강이(shin)로 옮긴다 — 발목(옮김 100 %) ~ 무릎(0 %) 사이를 부드럽게
   (--leg-band = 발목 → 무릎 높이 비, 기본 0.04 ~ 0.94 — 위 끝을 무릎 위 1.14 로 올리면 죽기에서 사타구니 깃이 찢어졌다).
   꽁지 무게가 있는 정점은 덜 옮긴다. 옮길 몫을 메시 이웃으로 고르게 펴는 --leg-smooth 는 기본 0(펴면 다리 무게 없던 배 정점까지
   정강이를 따라 걷기 1.72 → 2.13 · 죽기 2.5 → 2.95 로 나빠졌다).

무게는 정점마다 영향 ≤ 4 뼈 · 합 1 로 맞춰 쓴다. 같은 자리 정점(이음)은 무게를 같게 한다.
쓰기(--write): patch(기본) = 원본 glb 를 바이트째 두고 바뀐 정점의 JOINTS_0 · WEIGHTS_0 와 꽁지 네 뼈(tail.001 · tail.002 · tail_fan.L · R)의
마디 TRS · 역바인드 행렬만 바꾼다 — 블렌더로 가져와 다시 내보내기만 해도 정점이 갈라져 늘어나서(TH_fw14 27,539 → 27,559 → 다음 굽기 27,563)
세트 정점 수가 달라지기 때문. 고친 뼈 값은 같은 장면을 blender_bird_actions.py 끝과 같은 옵션으로 내보낸 임시 glb 에서 가져온다.
export = 그 블렌더 내보내기를 그대로 낸다(정점 수가 늘 수 있음).
"""
import json
import math
import os
import sys

import numpy as np

TAIL = ("tail.001", "tail.002", "tail_fan.L", "tail_fan.R")
SPINE = ("spine.001", "spine.002", "chest")


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def tail_plane(co, W, col):
    """꽁지 면: 꽁지 무게 > 0.5 정점의 주성분 — 법선 n(위 +Z 쪽), 면 안 방향 v(X 에 수직, 뒤 +Y 쪽)."""
    T = sum(W[:, col[b]] for b in TAIL if b in col)
    dom = T > 0.5
    c = co[dom]
    mu = c.mean(0)
    _, _, vt = np.linalg.svd(c - mu, full_matrices=False)
    n = vt[2] if vt[2][2] > 0 else -vt[2]
    v = np.cross(n, [1.0, 0.0, 0.0])
    v /= np.linalg.norm(v)
    if v[1] < 0:
        v = -v
    n = np.cross([1.0, 0.0, 0.0], v)  # X 와 v 에 수직(면이 X 를 품게)
    if n[2] < 0:
        n = -n
    return T, dom, mu, n, v


def tail_fan_weights(co, W, col, root, o):
    """꽁지 무게 합은 그대로, tail.001 · tail_fan.L · R 로 다시 나눈다(tail.002 = 0). root = 부채 뿌리(tail.001 머리)."""
    T, dom, mu, n, v = tail_plane(co, W, col)
    t1 = W[:, col["tail.001"]]
    u = (co - root) @ v  # 뿌리에서 꽁지를 따라(m)
    L = float(np.percentile(u[dom], 99.5))  # 꽁지 길이
    s1 = np.where(T > 0, t1 / np.maximum(T, 1e-9), 0.0)
    s1n = s1 * (1 - o["fan_t1"] * smoothstep(o["fan_t1_ramp"][0] * L, o["fan_t1_ramp"][1] * L, u))
    K = 1 - s1n
    lat = (co - root) @ np.array([1.0, 0.0, 0.0])
    alpha = np.degrees(np.arctan2(lat, np.maximum(u, 1e-3)))
    sg = np.clip(alpha / o["fan_angle"], -1, 1)
    sg = np.sign(sg) * smoothstep(0.0, 1.0, np.abs(sg)) * smoothstep(o["fan_ramp"][0] * L, o["fan_ramp"][1] * L, u)
    Wn = W.copy()
    Wn[:, col["tail.001"]] = T * s1n
    Wn[:, col["tail.002"]] = 0.0
    Wn[:, col["tail_fan.L"]] = T * K * (0.5 + 0.5 * sg)
    Wn[:, col["tail_fan.R"]] = T * K * (0.5 - 0.5 * sg)
    info = dict(n=n.tolist(), v=v.tolist(), length=L, root=list(map(float, root)), mu=mu.tolist(),
                halfangle_deg=float(np.percentile(np.abs(alpha[dom & (u > 0.3 * L)]), 99)))
    return Wn, info


def smooth_field(f, ed, iters):
    """정점 값을 메시 이웃 평균으로 고르게(야코비 반반) — 정점마다 따로 정한 몫이 이웃끼리 뛰면 그 모서리가 늘어난다."""
    if iters <= 0 or ed is None or not len(ed):
        return f
    deg = np.bincount(ed.ravel(), minlength=len(f)).astype(float)
    for _ in range(iters):
        acc = np.zeros(len(f))
        np.add.at(acc, ed[:, 0], f[ed[:, 1]])
        np.add.at(acc, ed[:, 1], f[ed[:, 0]])
        f = np.where(deg > 0, 0.5 * f + 0.5 * acc / np.maximum(deg, 1), f)
    return f


def leg_weights(co, W, col, legs, o, ed=None):
    """다리 무게가 있는 정점의 몸 무게(spine.001 · spine.002 · chest)를 같은 쪽 shin 으로 — 발목에서 100 %, 무릎 위에서 0 %.
    legs = {"L": (발목 z, 무릎 z), "R": …}. 옮길 몫은 메시 이웃으로 고르게 편다(--leg-smooth 번)."""
    Wn = W.copy()
    sp = [col[b] for b in SPINE if b in col]
    T = sum(W[:, col[b]] for b in TAIL if b in col)
    keep_tail = 1 - smoothstep(0.1, 0.4, T)
    moved_tot = np.zeros(len(co))
    for s, (za, zk) in legs.items():
        lb = [col[f"{p}.{s}"] for p in ("thigh", "shin", "tarsus", "toe", "toe_back") if f"{p}.{s}" in col]
        lw = W[:, lb].sum(1)
        z0 = za + o["leg_band"][0] * (zk - za)
        z1 = za + o["leg_band"][1] * (zk - za)
        f = (1 - smoothstep(z0, z1, co[:, 2])) * smoothstep(0.0, o["leg_full"], lw) * keep_tail
        f = smooth_field(f, ed, int(o["leg_smooth"]))
        f *= (co[:, 0] * (1 if s == "L" else -1)) > 0  # 제 쪽만
        moved = Wn[:, sp].sum(1) * f
        Wn[:, sp] *= (1 - f)[:, None]
        Wn[:, col[f"shin.{s}"]] += moved
        moved_tot += moved
    return Wn, dict(moved_verts=int((moved_tot > 1e-4).sum()), moved_sum=float(moved_tot.sum()))


def unify_seams(co, W, tol=1e-5):
    """같은 자리 정점(UV 이음 · 재질 경계에서 갈라진 정점)은 무게를 무리 평균으로 — 다르면 움직일 때 이음이 벌어진다(rig_check 「이음 벌어짐」)."""
    _, inv, cnt = np.unique(np.round(co / tol).astype(np.int64), axis=0, return_inverse=True, return_counts=True)
    inv = inv.ravel()
    acc = np.zeros((len(cnt), W.shape[1]))
    np.add.at(acc, inv, W)
    return acc[inv] / cnt[inv][:, None]


def limit(W, k=4):
    """정점마다 가장 큰 k 개만 남기고 합 1."""
    W = np.where(W < 1e-5, 0.0, W)
    if W.shape[1] > k:
        part = np.argpartition(-W, k, axis=1)[:, k:]
        np.put_along_axis(W, part, 0.0, axis=1)
    s = W.sum(1, keepdims=True)
    return np.where(s > 0, W / np.maximum(s, 1e-12), W)


def read_glb(path):
    import struct
    b = open(path, "rb").read()
    n = struct.unpack("<I", b[12:16])[0]
    js = json.loads(b[20:20 + n])
    m = struct.unpack("<I", b[20 + n:24 + n])[0]
    return js, bytearray(b[28 + n:28 + n + m])


def write_glb(path, js, bin_):
    import struct
    j = json.dumps(js, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    j += b" " * (-len(j) % 4)
    bin_ = bytes(bin_) + b"\0" * (-len(bin_) % 4)
    total = 12 + 8 + len(j) + 8 + len(bin_)
    with open(path, "wb") as fh:
        fh.write(struct.pack("<III", 0x46546C67, 2, total))
        fh.write(struct.pack("<II", len(j), 0x4E4F534A) + j)
        fh.write(struct.pack("<II", len(bin_), 0x004E4942) + bin_)


def _acc(js, bin_, i):
    """접근자 i 의 (배열 보기, 바이트 자리, 바이트 간격)."""
    a = js["accessors"][i]
    bv = js["bufferViews"][a["bufferView"]]
    dt = {5121: np.uint8, 5123: np.uint16, 5126: np.float32}[a["componentType"]]
    k = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    stride = bv.get("byteStride", 0) or np.dtype(dt).itemsize * k
    if stride != np.dtype(dt).itemsize * k:
        raise SystemExit("[tail_fan_fix] 끼워 넣은(interleaved) 접근자는 못 고친다 — --write export 를 쓴다")
    return np.frombuffer(bin_, dt, a["count"] * k, off).reshape(a["count"], k), off, dt


def patch_glb(src, tmp, dst, co_local, W, groups, bone_names):
    """원본 glb 를 바이트째 두고 (가) 정점 무게(JOINTS_0 · WEIGHTS_0 — 바뀐 정점만) (나) 고친 뼈의 마디 TRS · 역바인드 행렬만 바꿔 쓴다.
    블렌더 내보내기를 다시 거치면 정점이 갈라져 늘어난다(TH_fw14 27,539 → 27,559 → 27,563 — 고치지 않고 가져오기 · 내보내기만 해도).
    고친 뼈 값은 블렌더가 같은 장면을 내보낸 tmp glb 에서 이름으로 가져온다(좌표 · 축 바꿈이 블렌더 내보내기와 같게)."""
    js, bin_ = read_glb(src)
    tj, tb = read_glb(tmp)
    sk, tsk = js["skins"][0], tj["skins"][0]
    jn = [js["nodes"][i]["name"] for i in sk["joints"]]
    tjn = [tj["nodes"][i]["name"] for i in tsk["joints"]]
    jidx = {nm: i for i, nm in enumerate(jn)}
    gj = np.array([jidx.get(g, -1) for g in groups])
    # 정점 차례 확인: 블렌더 정점 = 프리미티브 차례로 이은 glTF 정점(가져오기가 합치지 않음)
    prims = [pr for m_ in js["meshes"] for pr in m_["primitives"]]
    P = np.concatenate([_acc(js, bin_, pr["attributes"]["POSITION"])[0] for pr in prims]).astype(float)
    P = np.c_[P[:, 0], -P[:, 2], P[:, 1]]  # glTF Y 위 → 블렌더 Z 위
    if len(P) != len(co_local) or np.abs(P - co_local).max() > 1e-4:
        raise SystemExit(f"[tail_fan_fix] 정점 차례가 원본 glb 와 다름({len(P)} · {len(co_local)}) — --write export 를 쓴다")
    base, nchg = 0, 0
    for pr in prims:
        J, joff, jdt = _acc(js, bin_, pr["attributes"]["JOINTS_0"])
        Wt, woff, _ = _acc(js, bin_, pr["attributes"]["WEIGHTS_0"])
        cnt = len(J)
        old = np.zeros((cnt, len(groups)))
        Jn, Wn_ = J.copy(), Wt.copy()
        for c in range(4):
            gi = {j: k for k, j in enumerate(gj) if j >= 0}
            cols = np.array([gi.get(int(x), -1) for x in J[:, c]])
            ok = (cols >= 0) & (Wt[:, c] > 0)
            old[np.nonzero(ok)[0], cols[ok]] += Wt[ok, c]
        new = W[base:base + cnt]
        chg = np.abs(new - old).max(1) > 1e-5
        for i in np.nonzero(chg)[0]:
            order = np.argsort(-new[i])[:4]
            ww = new[i, order]
            ww = np.where(ww > 0, ww, 0.0)
            ww = ww / ww.sum()
            Jn[i] = [gj[k] if ww[c] > 0 else 0 for c, k in enumerate(order)]
            Wn_[i] = ww
        if (Jn[chg] < 0).any():
            raise SystemExit("[tail_fan_fix] 뼈 아닌 정점 그룹에 무게가 감")
        bin_[joff:joff + Jn.nbytes] = Jn.astype(jdt).tobytes()
        bin_[woff:woff + Wn_.nbytes] = Wn_.astype(np.float32).tobytes()
        nchg += int(chg.sum())
        base += cnt
    # 마디 TRS · 역바인드 행렬
    tnode = {nd.get("name"): nd for nd in tj["nodes"]}
    IB, ioff, _ = _acc(js, bin_, sk["inverseBindMatrices"])
    TIB = _acc(tj, tb, tsk["inverseBindMatrices"])[0]
    IB = IB.copy()
    for nm in bone_names:
        nd = js["nodes"][sk["joints"][jidx[nm]]]
        for k in ("translation", "rotation", "scale"):
            if k in tnode[nm]:
                nd[k] = tnode[nm][k]
            else:
                nd.pop(k, None)
        IB[jidx[nm]] = TIB[tjn.index(nm)]
    bin_[ioff:ioff + IB.nbytes] = IB.astype(np.float32).tobytes()
    # 나머지 뼈가 tmp 와 같은지(블렌더 내보내기가 다른 뼈를 바꾸지 않았나)
    worst = 0.0
    for i, nm in enumerate(jn):
        if nm in bone_names:
            continue
        worst = max(worst, float(np.abs(IB[i] - TIB[tjn.index(nm)]).max()))
    write_glb(dst, js, bin_)
    return dict(patched_verts=nchg, other_ibm_maxdiff=worst, verts=int(len(P)))


def _opt(argv, name, default):
    return argv[argv.index(name) + 1] if name in argv else default


def options(argv):
    f2 = lambda s: [float(x) for x in s.split(",")]  # noqa: E731
    return dict(tail_fan=_opt(argv, "--tail-fan", "1") == "1", tail_axis=_opt(argv, "--tail-axis", "1") == "1",
                leg_fix=_opt(argv, "--leg-fix", "1") == "1", fan_angle=float(_opt(argv, "--fan-angle", "30")),
                fan_ramp=f2(_opt(argv, "--fan-ramp", "0.11,0.50")), fan_t1=float(_opt(argv, "--fan-t1", "1.0")),
                fan_t1_ramp=f2(_opt(argv, "--fan-t1-ramp", "0.19,0.57")), leg_band=f2(_opt(argv, "--leg-band", "0.04,0.94")),
                leg_full=float(_opt(argv, "--leg-full", "0.02")), leg_smooth=int(_opt(argv, "--leg-smooth", "0")),
                report=_opt(argv, "--report", ""), write=_opt(argv, "--write", "patch"))


def main():
    import bpy
    from mathutils import Vector

    argv = sys.argv[sys.argv.index("--") + 1:]
    SRC, DST = argv[0], argv[1]
    o = options(argv)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=SRC)
    scene = bpy.context.scene
    arm = next(ob for ob in scene.objects if ob.type == "ARMATURE")
    meshes = [ob for ob in scene.objects if ob.type == "MESH" and len(ob.data.polygons) > 200]
    for ob in list(scene.objects):  # 가져오기가 만든 뼈 모양(Icosphere) — blender_bird_actions.py 와 같게 지운다
        if ob.type == "MESH" and ob not in meshes:
            bpy.data.objects.remove(ob, do_unlink=True)
    mesh = max(meshes, key=lambda ob: len(ob.data.vertices))
    bones = arm.data.bones
    need = list(TAIL) + [f"{p}.{s}" for s in "LR" for p in ("shin", "tarsus")]
    miss = [b for b in need if b not in bones]
    if miss:
        raise SystemExit(f"[tail_fan_fix] 두 발 새 뼈대가 아님 — 없는 뼈 {miss}")
    mw = arm.matrix_world
    head = {b.name: np.array(mw @ b.head_local) for b in bones}
    tailp = {b.name: np.array(mw @ b.tail_local) for b in bones}

    # 정점 무게 표(정점 × 정점 그룹)
    me = mesh.data
    NV = len(me.vertices)
    groups = [g.name for g in mesh.vertex_groups]
    col = {nm: i for i, nm in enumerate(groups)}
    for b in TAIL + ("shin.L", "shin.R"):
        if b not in col:
            mesh.vertex_groups.new(name=b)
            groups.append(b)
            col[b] = len(groups) - 1
    W = np.zeros((NV, len(groups)))
    for v in me.vertices:
        for g in v.groups:
            W[v.index, g.group] = g.weight
    M = np.array(mesh.matrix_world)
    co_local = np.array([tuple(v.co) for v in me.vertices])
    co = co_local @ M[:3, :3].T + M[:3, 3]
    W0 = W.copy()
    rep = dict(src=SRC, dst=DST, options={k: v for k, v in o.items() if k != "report"}, verts=NV, bones=len(bones))

    if o["tail_fan"]:
        root = head["tail.001"]
        W, info = tail_fan_weights(co, W, col, root, o)
        rep["tail"] = info
    if o["leg_fix"]:
        legs = {s: (float(head[f"tarsus.{s}"][2]), float(head[f"shin.{s}"][2])) for s in "LR"}
        ed = np.empty(len(me.edges) * 2, np.int64)
        me.edges.foreach_get("vertices", ed)
        W, info = leg_weights(co, W, col, legs, o, ed.reshape(-1, 2))
        rep["legs"] = dict(info, joints=legs)
    W = limit(unify_seams(co, W), 4)
    changed = np.abs(W - W0).max(1) > 1e-4
    rep["changed_verts"] = int(changed.sum())

    # 뼈 자리 · 방향
    bpy.context.view_layer.objects.active = arm
    for ob in scene.objects:
        ob.select_set(ob == arm)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    inv = mw.inverted()
    before = {nm: (head[nm].tolist(), tailp[nm].tolist()) for nm in TAIL}
    if o["tail_fan"] or o["tail_axis"]:
        n = np.array(rep["tail"]["n"]) if "tail" in rep else tail_plane(co, W0, col)[3]
        v = np.array(rep["tail"]["v"]) if "tail" in rep else tail_plane(co, W0, col)[4]
        for c in eb["tail.001"].children:
            c.use_connect = False
    if o["tail_axis"]:
        b = eb["tail.001"]
        ln = b.length
        b.tail = b.head + (inv.to_3x3() @ Vector(v)).normalized() * ln
        b.align_roll(inv.to_3x3() @ Vector(n))  # 로컬 Z = 꽁지 면 법선 · 로컬 X = 몸 옆(+X)
    if o["tail_fan"]:
        half = math.radians(min(35.0, 0.5 * rep["tail"]["halfangle_deg"] + 5.0))
        rh = inv @ Vector(head["tail.001"])
        ln = float(np.linalg.norm(head["tail.002"] - head["tail.001"]))
        for s, sg in (("L", 1.0), ("R", -1.0)):
            d = v * math.cos(half) + np.array([sg * math.sin(half), 0.0, 0.0])  # 꽁지 면 안에서 제 쪽 반 가운데
            b = eb[f"tail_fan.{s}"]
            b.use_connect = False
            b.head = rh
            b.tail = rh + (inv.to_3x3() @ Vector(d)).normalized() * ln
            b.align_roll(inv.to_3x3() @ Vector(n))
    bpy.ops.object.mode_set(mode="OBJECT")
    after = {nm: ((mw @ bones[nm].head_local)[:], (mw @ bones[nm].tail_local)[:]) for nm in TAIL}
    rep["bones_before"] = before
    rep["bones_after"] = {k: (list(a), list(b)) for k, (a, b) in after.items()}

    # 무게 쓰기(정점 그룹 — 0 은 뺀다)
    for gi, nm in enumerate(groups):
        vg = mesh.vertex_groups[nm]
        old = np.nonzero(W0[:, gi] > 0)[0]
        if len(old):
            vg.remove([int(i) for i in old])
        idx = np.nonzero(W[:, gi] > 0)[0]
        for i in idx:
            vg.add([int(i)], float(W[i, gi]), "REPLACE")
    nz = (W > 0).sum(1)
    rep["check"] = dict(max_influences=int(nz.max()), sum_min=float(W.sum(1)[nz > 0].min()), sum_max=float(W.sum(1).max()),
                        empty=int((nz == 0).sum()))
    print(f"[tail_fan_fix] 바뀐 정점 {rep['changed_verts']} / {NV} · 영향 최대 {rep['check']['max_influences']} · "
          f"합 {rep['check']['sum_min']:.4f} ~ {rep['check']['sum_max']:.4f} · 빈 정점 {rep['check']['empty']}")
    if "tail" in rep:
        t = rep["tail"]
        print(f"[tail_fan_fix] 꽁지 면 법선 {np.round(t['n'], 3).tolist()} · 방향 {np.round(t['v'], 3).tolist()} · 길이 {t['length']:.2f} m · "
              f"뿌리 {np.round(t['root'], 3).tolist()} · 반각 {t['halfangle_deg']:.0f}°")
    if "legs" in rep:
        print(f"[tail_fan_fix] 다리 바지: 몸 → 정강이 옮긴 정점 {rep['legs']['moved_verts']} · 옮긴 무게 합 {rep['legs']['moved_sum']:.1f}")
    for nm in TAIL:
        print(f"[tail_fan_fix] {nm}: 머리 {np.round(before[nm][0], 3).tolist()} → {np.round(after[nm][0], 3).tolist()} · "
              f"끝 {np.round(before[nm][1], 3).tolist()} → {np.round(after[nm][1], 3).tolist()}")
    out = DST if o["write"] == "export" else DST + ".tmp.glb"
    bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", export_animations=True, export_animation_mode="ACTIONS")
    if o["write"] != "export":
        moved = [nm for nm in TAIL if (o["tail_fan"] or o["tail_axis"])]
        rep["patch"] = patch_glb(SRC, out, DST, co_local, W, groups, moved)
        os.remove(out)
        print(f"[tail_fan_fix] 원본 glb 고쳐 쓰기: 정점 {rep['patch']['verts']}(그대로) · 무게 바꾼 정점 {rep['patch']['patched_verts']} · "
              f"뼈 {moved} 마디 · 역바인드만 · 나머지 뼈 역바인드 차 {rep['patch']['other_ibm_maxdiff']:.1e}")
    if o["report"]:
        with open(o["report"], "w", encoding="utf-8") as fh:
            json.dump(rep, fh, ensure_ascii=False, indent=1)
    print(f"[tail_fan_fix] 저장 {DST}")


if __name__ == "__main__":
    main()
