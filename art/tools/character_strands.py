# 덩어리로 빚은 머리카락에 가닥 결을 그린다(Tripo 머리는 색 · 노멀이 평평하고 거칠기가 0.95 라 찰흙처럼 보인다).
#  1. 메시의 굽은 방향을 재서 덩어리를 따라가는 결을 면마다 얻는다(가로지르는 쪽이 많이 굽고, 따라가는 쪽은 덜 굽는다).
#  2. 잡음을 그 결을 따라 번지게 한다(선 적분) → 가는 가닥 무늬.
#  3. 무늬를 색 · 거칠기 · 노멀에 싣는다. fit.json "strands": {"color": 0.4, "rough": [0.38, 0.62], "bump": 1.2, "length": 26, "valley": 0.6(다발 사이 골을 어둡게)}
import numpy as np


def flow(p, idx, rounds=8):
    """면마다 결의 방향(3D). 굽음 텐서의 제곱을 이웃과 섞어 볼록 · 오목이 지워지지 않게 한다."""
    e = [p[idx[:, (k + 2) % 3]] - p[idx[:, (k + 1) % 3]] for k in range(3)]
    n = np.cross(e[0], e[1])
    area = np.linalg.norm(n, axis=1, keepdims=True)
    n = n / np.maximum(area, 1e-12)
    vn = np.zeros_like(p)
    for k in range(3):
        np.add.at(vn, idx[:, k], n * area)
    vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
    u = e[0] / np.maximum(np.linalg.norm(e[0], axis=1, keepdims=True), 1e-12)
    v = np.cross(n, u)
    rows, right = [], []
    for k in range(3):
        dn = vn[idx[:, (k + 2) % 3]] - vn[idx[:, (k + 1) % 3]]
        eu, ev, zero = (e[k] * u).sum(1), (e[k] * v).sum(1), np.zeros(len(idx))
        rows += [np.stack([eu, ev, zero], -1), np.stack([zero, eu, ev], -1)]
        right += [(dn * u).sum(1), (dn * v).sum(1)]
    a, b = np.stack(rows, 1), np.stack(right, 1)[..., None]
    at = a.transpose(0, 2, 1)
    s = np.linalg.solve(at @ a + np.eye(3) * 1e-12, at @ b)[..., 0]
    m = np.stack([np.stack([s[:, 0], s[:, 1]], -1), np.stack([s[:, 1], s[:, 2]], -1)], 1)
    m = m @ m
    f = np.stack([u, v], -1)
    t = f @ m @ f.transpose(0, 2, 1)
    t /= np.maximum(np.trace(t, axis1=1, axis2=2), 1e-9)[:, None, None] ** 0.5  # 아주 뾰족한 곳만 이기지 않게
    for _ in range(rounds):
        acc, w = np.zeros((len(p), 3, 3)), np.zeros(len(p))
        for k in range(3):
            np.add.at(acc, idx[:, k], t * area[:, :, None])
            np.add.at(w, idx[:, k], area[:, 0])
        t = (acc / np.maximum(w, 1e-12)[:, None, None])[idx].mean(1)
    m = f.transpose(0, 2, 1) @ t @ f
    d = np.linalg.eigh(m)[1][:, :, 0]  # 덜 굽는 쪽
    return u * d[:, :1] + v * d[:, 1:]


def face_map(uv, size):
    """텍셀 → 면 번호(없으면 −1)"""
    out = np.full((size, size), -1, dtype=np.int32)
    tri = uv * size
    lo = np.clip(np.floor(tri.min(1) - 1), 0, size - 1).astype(int)
    hi = np.clip(np.ceil(tri.max(1) + 1), 0, size - 1).astype(int)
    for f in range(len(uv)):
        (x0, y0), (x1, y1) = lo[f], hi[f]
        a, b, c = tri[f]
        d = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
        if abs(d) < 1e-9:
            continue
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
        s = ((xs - a[0]) * (c[1] - a[1]) - (ys - a[1]) * (c[0] - a[0])) / d
        t = ((b[0] - a[0]) * (ys - a[1]) - (b[1] - a[1]) * (xs - a[0])) / d
        pad = 0.8 / max(abs(d) ** 0.5, 0.5)
        hit = (s >= -pad) & (t >= -pad) & (s + t <= 1 + pad)
        out[y0:y1 + 1, x0:x1 + 1][hit] = f
    return out


def texel_flow(p, idx, uv, d, size):
    """면의 3D 결을 텍스처 그림판 방향으로 옮긴다."""
    e1, e2 = p[idx[:, 1]] - p[idx[:, 0]], p[idx[:, 2]] - p[idx[:, 0]]
    g11, g12, g22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    r1, r2 = (d * e1).sum(1), (d * e2).sum(1)
    det = np.maximum(g11 * g22 - g12 * g12, 1e-20)
    a, b = (r1 * g22 - r2 * g12) / det, (r2 * g11 - r1 * g12) / det
    w = a[:, None] * (uv[:, 1] - uv[:, 0]) + b[:, None] * (uv[:, 2] - uv[:, 0])
    return w / np.maximum(np.linalg.norm(w, axis=1, keepdims=True), 1e-12)


def smear(fm, vec, size, length, grain, seed):
    """잡음을 결을 따라 앞뒤로 번지게 한다."""
    rng = np.random.default_rng(seed)
    n = rng.random((size // grain + 2, size // grain + 2)).astype(np.float32)
    noise = np.kron(n, np.ones((grain, grain), dtype=np.float32))[:size, :size]
    ys, xs = np.nonzero(fm >= 0)
    total = noise[ys, xs].copy()
    count = np.ones(len(ys), dtype=np.float32)
    for sign in (1.0, -1.0):
        x, y = xs + 0.5, ys + 0.5
        d = vec[fm[ys, xs]] * sign
        live = np.ones(len(ys), dtype=bool)
        for _ in range(length * grain):
            x, y = x + d[:, 0], y + d[:, 1]
            xi, yi = np.clip(x.astype(int), 0, size - 1), np.clip(y.astype(int), 0, size - 1)
            f = fm[yi, xi]
            live &= f >= 0
            new = vec[np.maximum(f, 0)]
            turn = (new * d).sum(1)
            d = np.where(turn[:, None] < 0, -new, new)
            live &= np.abs(turn) > 0.5  # 다른 섬으로 넘어갔다
            total += np.where(live, noise[yi, xi], 0)
            count += live
    out = np.full((size, size), 0.5, dtype=np.float32)
    v = total / count
    v = (v - v.mean()) * np.sqrt(count)  # 짧게 끊긴 곳도 같은 세기로
    out[ys, xs] = np.clip(0.5 + v / (v.std() * 5), 0, 1)
    return out


def valley(p, idx, uv, size, reach=0.09):
    """텍셀마다 다발 사이 골의 깊이 0~1 — 크게 다듬은 겉면보다 안으로 들어간 만큼(reach = 머리 높이에 대한 비율로 잰 가장 깊은 골)."""
    key = np.round(p, 5)
    _, first, same = np.unique(key, axis=0, return_index=True, return_inverse=True)  # UV 이음매에서 갈라진 점을 하나로
    same = same.reshape(-1)
    q, tri = p[first], same[idx]
    edges = np.concatenate([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
    count = np.maximum(np.bincount(edges.reshape(-1), minlength=len(q)), 1)[:, None]

    def relax(a, rounds):
        for _ in range(rounds):
            s = np.zeros_like(a)
            np.add.at(s, edges[:, 0], a[edges[:, 1]])
            np.add.at(s, edges[:, 1], a[edges[:, 0]])
            a = s / count
        return a

    n = np.zeros_like(q)
    fn = np.cross(q[tri[:, 1]] - q[tri[:, 0]], q[tri[:, 2]] - q[tri[:, 0]])
    for k in range(3):
        np.add.at(n, tri[:, k], fn)
    n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
    depth = ((relax(q, 45) - q) * n).sum(1)
    depth = relax(depth[:, None], 2)[:, 0] / (np.ptp(q[:, 2]) * reach)
    fm = face_map(uv, size)
    out = np.where(fm >= 0, np.clip(depth, 0, 1)[tri].mean(1)[np.maximum(fm, 0)], 0).astype(np.float32)
    for _ in range(6):
        out = (out + np.roll(out, 1, 0) + np.roll(out, -1, 0) + np.roll(out, 1, 1) + np.roll(out, -1, 1)) / 5
    return out


def make(p, idx, uv, size, length=26):
    vec = texel_flow(p, idx, uv, flow(p, idx), size)
    fm = face_map(uv, size)
    h = 0.6 * smear(fm, vec, size, length, 2, 1) + 0.4 * smear(fm, vec, size, length, 5, 2)
    return h, fm >= 0
