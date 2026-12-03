"""누운 젬냥의 날개 여섯 장을 등 위에 포개 눕히기 — 서로 · 몸을 뚫지 않는 뼈 돌림을 찾는다(메인 12-03 「등 위에 겹겹이 포개 접기」).

    blender -b <SK_Gemew.blend> -P art/mascot/gemew_wing_drape.py -- <결과.json> SleepCurl [--rounds 7000]
    blender -b <SK_Gemew.blend> -P art/mascot/gemew_wing_drape.py -- <결과.json> SleepCurl --check      # 뚫림만 셈

몸 털의 높이 지도를 만들고 날개를 아래 것부터 한 장씩 그 위에 눕힌다. 눕힌 날개는 높이 지도에 더해 다음 날개가 그 위로 간다.
날개마다 먼저 누울 쪽(등을 따라 엉덩이로)을 정하고 거기서 조금만 돌린다 — 쪽 없이 찾으면 앞 · 옆으로 뻗었다(LAY).
값은 gemew_wing_drape.json(동작 → 뼈 → 로컬 돌림 쿼터니언)에 두고 blender_gemew_actions.py 의 wings_drape 가 읽는다.
웅크림 값(CURL_*)을 바꾸면 이것도 다시 돌린다.
"""
import json
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree

argv = sys.argv[sys.argv.index("--") + 1:]
OUT, ACTS = argv[0], argv[1].split(",")
ROUNDS = int(argv[argv.index("--rounds") + 1]) if "--rounds" in argv else 7000
CHECK = "--check" in argv
G = 0.004  # 높이 지도 칸(m)
GAP = 0.004  # 털 · 아래 날개와 띄울 틈(m)
CHEST = "spine.008"  # 날개 뿌리가 붙은 뼈
X0 = np.array([-0.6, -0.7])
# 동작 → [(날개, 쪽, 누울 방향, 날개 면이 볼 쪽, 설정)] 놓는 차례대로(아래 → 위). 방향은 세상 축
LAY = {
    "SleepCurl": [
        (3, "L", (1, 0.1, -0.15), (0, -0.45, 1), {}),
        (3, "R", (1, -0.05, 0), (0, 0.05, 1), {}),
        (2, "L", (1, 0.1, -0.10), (0, -0.30, 1), {}),
        (2, "R", (1, -0.05, 0), (0, 0.05, 1), {}),
        (1, "L", (1, 0.1, -0.05), (0, -0.15, 1), dict(lim=18, fw=0.6)),
        (1, "R", (1, -0.2, 0), (0, 0.05, 1), dict(lim=12, fw=0.25, faces=(1,))),
    ],
    "SleepBelly": [(k, s, (g * 0.08, 1, -0.06 * k), (g * 0.15 * k, 0, 1), {}) for k in (3, 2, 1) for s, g in (("L", 1), ("R", -1))],
}

sc = bpy.context.scene
arm = next(o for o in sc.objects if o.type == "ARMATURE")
mesh = next(o for o in sc.objects if o.type == "MESH")
me = mesh.data
vg = [g.name for g in mesh.vertex_groups]
n = len(me.vertices)
W = np.zeros((n, len(vg)), np.float32)
for v in me.vertices:
    for g in v.groups:
        W[v.index, g.group] = g.weight
W /= np.maximum(W.sum(1, keepdims=True), 1e-9)
rest = np.c_[np.array([v.co[:] for v in me.vertices]), np.ones(n)] @ np.array(mesh.matrix_world).T
EDGES = np.array([e.vertices[:] for e in me.edges])
me.calc_loop_triangles()
TRI = np.array([t.vertices[:] for t in me.loop_triangles])
REST = {b.name: np.array(arm.matrix_world @ b.matrix_local) for b in arm.data.bones}
WING = W[:, [i for i, x in enumerate(vg) if x.startswith("wing")]].sum(1) > 0.5
rng = np.random.default_rng(3)


def pose(act):
    """동작 첫 프레임의 뼈마다 쉰 자세 → 지금 변환."""
    a = bpy.data.actions[f"Gemew_{act}"]
    arm.animation_data_create()
    for tr in arm.animation_data.nla_tracks:
        tr.mute = True
    arm.animation_data.action = a
    if a.slots:
        arm.animation_data.action_slot = a.slots[0]
    sc.frame_set(0)
    bpy.context.view_layer.update()
    return {b.name: np.array(arm.matrix_world @ b.matrix) @ np.linalg.inv(REST[b.name]) for b in arm.pose.bones}


def skin(sk, vi):
    P = np.zeros((len(vi), 3))
    for i, b in enumerate(vg):
        if b in sk:
            m = np.nonzero(W[vi, i])[0]
            if len(m):
                P[m] += W[vi[m], i][:, None] * (rest[vi[m]] @ sk[b].T)[:, :3]
    return P


def turn(v):
    v = np.asarray(v, float) * np.pi / 180
    t = np.linalg.norm(v)
    if t < 1e-9:
        return np.eye(3)
    k = v / t
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def frame(a, nr):
    a = np.array(a, float) / np.linalg.norm(a)
    nr = np.array(nr, float) - a * (np.array(nr, float) @ a)
    nr /= np.linalg.norm(nr)
    return np.c_[a, nr, np.cross(a, nr)]


def splat(H, P, tri, gap=0.0):
    for a, b in ((1 / 3, 1 / 3), (0, 0), (1, 0), (0, 1), (0.5, 0), (0, 0.5), (0.5, 0.5), (0.6, 0.2), (0.2, 0.6), (0.2, 0.2)):
        q = P[tri]
        q = q[:, 0] * (1 - a - b) + q[:, 1] * a + q[:, 2] * b
        ij = ((q[:, :2] - X0) / G).astype(int)
        ok = ((ij >= 0) & (ij < H.shape[0])).all(1)
        np.maximum.at(H, (ij[ok, 0], ij[ok, 1]), q[ok, 2] + gap)


def grow(H):
    Q = np.pad(H, 1, mode="edge")
    return np.max([Q[i:i + H.shape[0], j:j + H.shape[1]] for i in range(3) for j in range(3)], 0)


class Wing:
    def __init__(self, k, s, sk):
        self.names = [f"wing{k}.{s}", f"wing{k}.{s}.001", f"wing{k}.{s}.002", f"wing{k}_fan.{s}"]
        cols = [vg.index(x) for x in self.names]
        self.vi = np.nonzero(W[:, cols].sum(1) > 0.5)[0]
        self.w = W[self.vi][:, cols]
        R = rest[self.vi, :3]
        d = np.linalg.norm(R - REST[self.names[0]][:3, 3], axis=1)
        self.free = np.clip((d - 0.04) / 0.04, 0, 1)  # 뿌리 4 cm 는 몸에 붙은 자리
        self.along = R[d.argmax()] - REST[self.names[0]][:3, 3]
        self.along /= np.linalg.norm(self.along)
        self.nrm = np.linalg.svd(R - R.mean(0), full_matrices=False)[2][2]
        self.nrm = -self.nrm if self.nrm[1] > 0 else self.nrm
        self.F = frame(self.along, self.nrm)
        self.other = skin({b: m for b, m in sk.items() if b not in self.names}, self.vi)
        self.body = sk[CHEST]
        idx = np.full(n, -1)
        idx[self.vi] = np.arange(len(self.vi))
        e = idx[EDGES]
        e = e[(e >= 0).all(1)]
        self.e = e[rng.choice(len(e), min(2500, len(e)), replace=False)]
        self.l0 = np.linalg.norm(R[self.e[:, 0]] - R[self.e[:, 1]], axis=1)
        t = idx[TRI]
        t = t[(t >= 0).all(1)]
        self.tri = t[(self.free[t] > 0.6).all(1)]

    def rots(self, x):
        r0 = self.r0 @ turn(x[:3])
        side = self.F[:, 2]
        return [r0, turn(side * x[3]) @ turn(self.nrm * x[4]), turn(side * x[5]) @ turn(self.nrm * x[6]),
                r0 @ turn(self.nrm * x[7]) @ turn(self.along * x[8])]

    def points(self, x):
        P, M = self.other.copy(), None
        for i, (nm, r) in enumerate(zip(self.names, self.rots(x))):
            base = self.body if i in (0, 3) else M
            h = REST[nm][:3, 3]
            m = base.copy()
            m[:3, :3] = base[:3, :3] @ r
            m[:3, 3] = base[:3, :3] @ (h - r @ h) + base[:3, 3]
            if i < 3:
                M = m
            P += self.w[:, i][:, None] * (rest[self.vi] @ m.T)[:, :3]
        return P

    def fit(self, H, D, N, fw=1.5, lim=30, faces=(1, -1)):
        best = None
        for f in faces:
            self.r0 = self.body[:3, :3].T @ frame(D, np.array(N, float) * f) @ self.F.T

            def cost(x, full=False):
                P = self.points(x)
                ij = np.clip(((P[:, :2] - X0) / G).astype(int), 0, H.shape[0] - 1)
                g = P[:, 2] - H[ij[:, 0], ij[:, 1]]
                r = np.linalg.norm(P[self.e[:, 0]] - P[self.e[:, 1]], axis=1) / np.maximum(self.l0, 1e-4)
                c = (self.free * np.clip(GAP - g, 0, 0.05) ** 2).mean() * 2.5e6 + fw * (self.free * np.clip(g - 0.03, 0, 0.3) ** 2).mean() * 6e3
                c += 600 * np.mean(np.clip(r - 1.15, 0, 3) ** 2 + np.clip(0.7 - r, 0, 1) ** 2) + 8e-3 * np.sum(np.square(x[:3])) + 1e-3 * np.sum(np.square(x[3:]))
                return (c, g, r) if full else c

            lims = np.array([lim] * 3 + [40, 20, 45, 20, 35, 30.0])
            x, sig = np.zeros(9), 12.0
            c = cost(x)
            for _ in range(ROUNDS):
                y = np.clip(x + rng.normal(0, sig, 9) * (rng.random(9) < 0.45), -lims, lims)
                cy = cost(y)
                if cy < c:
                    x, c, sig = y, cy, min(20.0, sig * 1.2)
                else:
                    sig = max(0.4, sig * 0.99)
            if best is None or c < best[0]:
                best = (c, x, self.r0, cost(x, True))
        c, x, self.r0, (_, g, r) = best
        f = self.free > 0.5
        print(f"[drape] {self.names[0]}: 값 {c:.1f} · 파고듦 {100 * np.mean(g[f] < 0):.0f} %(최대 {max(0, -g[f].min()) * 1000:.0f} mm) · 늘음 p99 {np.quantile(r, 0.99):.2f}", flush=True)
        return x


def solve(act):
    sk = pose(act)
    P = skin(sk, np.arange(n))
    H = np.zeros((330, 330))
    splat(H, P, TRI[~WING[TRI].any(1)])
    H = grow(H)
    out = {}
    for k, s, D, N, kw in LAY[act]:
        w = Wing(k, s, sk)
        x = w.fit(H, D, N, **kw)
        T = np.full_like(H, -1.0)
        splat(T, w.points(x), w.tri, 0.003)
        H = np.maximum(H, grow(grow(T)))  # 막 가장자리를 두 칸 넓혀 다음 날개가 비껴 뚫지 않게
        for nm, r in zip(w.names, w.rots(x)):
            R = REST[nm][:3, :3] / np.linalg.norm(REST[nm][:3, :3], axis=0)
            out[nm] = [round(a, 5) for a in Matrix((R.T @ r @ R).tolist()).to_quaternion()]
    return out


def check(act):
    """뿌리(4 ~ 6 cm)를 뺀 날개 면이 몸 · 다른 날개와 만나는 면 짝 수."""
    sk = pose(act)
    P = [Vector(p) for p in skin(sk, np.arange(n))]
    body = BVHTree.FromPolygons(P, [tuple(map(int, t)) for t in TRI[~WING[TRI].any(1)]])
    trees = {}
    for k in (3, 2, 1):
        for s in "LR":
            w = Wing(k, s, sk)
            trees[f"wing{k}.{s}"] = BVHTree.FromPolygons(P, [tuple(map(int, w.vi[t])) for t in w.tri])
    for a, t in trees.items():
        print(f"[drape] {act} {a}: 몸과 만난 면 짝 {len(t.overlap(body))} · 다른 날개와 " + (", ".join(f"{b} {len(t.overlap(u))}" for b, u in trees.items() if b != a and t.overlap(u)) or "0"), flush=True)


if CHECK:
    for a in ACTS:
        check(a)
else:
    data = {}
    try:
        data = json.load(open(OUT, encoding="utf-8"))
    except (OSError, ValueError):
        pass
    for a in ACTS:
        data[a] = solve(a)
    json.dump(data, open(OUT, "w", encoding="utf-8", newline="\n"), indent=0)
    print("[drape] 저장", OUT)
