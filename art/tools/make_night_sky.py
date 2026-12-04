"""밤하늘 텍스처 초안 — 별 밭 타일 · 은하수 파노라마 · 달 · 오로라. numpy + Pillow 만 쓴다.

    python -X utf8 art/tools/make_night_sky.py [stars milkyway moon aurora]      (기본 넷 다, 약 2분)
    python -X utf8 art/tools/make_night_sky.py look:dream                       은하수 다른 색(LOOKS) → art/sky/raw/T_Sky_MilkyWay_dream.png

결과는 art/sky/textures/ (PNG, LFS). 같은 씨앗이면 늘 같은 그림이 나온다. 이음매 검사 · 미리보기는 night_sky_preview.py.
쓰는 법(채널 뜻 · 재질 식)은 docs/art/night-sky.md.
"""
import os
import sys
from concurrent.futures import ProcessPoolExecutor

import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sky', 'textures')
F = np.float32

# ---------------------------------------------------------------- 잡음


def _hash(ix, iy, iz, seed):
    """정수 격자 → 0~1 난수(uint32 섞기)."""
    h = (ix.astype(np.uint32) * np.uint32(0x8DA6B343)) ^ (iy.astype(np.uint32) * np.uint32(0xD8163841)) ^ \
        (iz.astype(np.uint32) * np.uint32(0xCB1AB31F)) ^ np.uint32(seed * 2654435761 % 2**32)
    h ^= h >> np.uint32(13)
    h *= np.uint32(0x5BD1E995)
    h ^= h >> np.uint32(15)
    h *= np.uint32(0x2C1B3C6D)
    h ^= h >> np.uint32(16)
    return h.astype(F) * F(1.0 / 4294967295.0)


def _fade(t):
    return t * t * t * (t * (t * F(6) - F(15)) + F(10))


def noise3(x, y, z, seed):
    """3D 값 잡음, -1~1. 구 위 방향 벡터를 넣으면 이음매가 없다."""
    fx, fy, fz = np.floor(x), np.floor(y), np.floor(z)
    ix, iy, iz = fx.astype(np.int32), fy.astype(np.int32), fz.astype(np.int32)
    u, v, w = _fade(x - fx), _fade(y - fy), _fade(z - fz)
    out = 0
    for dz in (0, 1):
        for dy in (0, 1):
            a = _hash(ix, iy + dy, iz + dz, seed)
            b = _hash(ix + 1, iy + dy, iz + dz, seed)
            row = a + (b - a) * u
            out = out + row * (v if dy else 1 - v) * (w if dz else 1 - w)
    return out * 2 - 1


def fbm3(d, freq, octaves, seed, gain=0.5, ridged=False):
    x, y, z = d
    total, amp, norm = 0, 1.0, 0.0
    for o in range(octaves):
        f = F(freq * 2 ** o)
        # 옥타브마다 어긋나게 밀어 격자 축 무늬를 감춘다
        n = noise3(x * f + F(17.3 * o + 100), y * f + F(5.7 * o + 100), z * f + F(31.1 * o + 100), seed + o * 101)
        if ridged:
            n = 1 - 2 * np.abs(n)
        total = total + n * F(amp)
        norm += amp
        amp *= gain
    return total / F(norm)


def noise2t(u, v, pu, pv, seed):
    """타일 2D 값 잡음(-1~1). u · v 는 0~1, 격자 칸 수 pu · pv 로 되감긴다."""
    x, y = u * pu, v * pv
    fx, fy = np.floor(x), np.floor(y)
    ix, iy = fx.astype(np.int64), fy.astype(np.int64)
    a, b = _fade((x - fx).astype(F)), _fade((y - fy).astype(F))
    zero = np.zeros_like(ix)

    def at(dx, dy):
        return _hash((ix + dx) % pu, (iy + dy) % pv, zero, seed)
    top = at(0, 0) * (1 - a) + at(1, 0) * a
    bot = at(0, 1) * (1 - a) + at(1, 1) * a
    return (top * (1 - b) + bot * b) * 2 - 1


def fbm2t(u, v, pu, pv, octaves, seed, gain=0.5):
    total, amp, norm = 0, 1.0, 0.0
    for o in range(octaves):
        total = total + noise2t(u, v, pu << o, pv << o, seed + o * 131) * F(amp)
        norm += amp
        amp *= gain
    return total / F(norm)


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def save(name, arr):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name + '.png')
    Image.fromarray(arr).save(path, optimize=True)
    print(f'{name}.png {arr.shape[1]}x{arr.shape[0]}x{arr.shape[2] if arr.ndim == 3 else 1} '
          f'{os.path.getsize(path) / 1e6:.1f} MB', flush=True)


def to8(x, rng=None):
    """0~1 → 8비트. rng 를 주면 흐린 그러데이션에 층이 안 보이게 ±0.5 흩뿌린다."""
    y = np.clip(x, 0, 1) * 255
    if rng is not None:
        y = y + rng.random(y.shape, dtype=F) - 0.5
    return np.clip(np.rint(y), 0, 255).astype(np.uint8)


def srgb(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.maximum(x, 1e-8), 1 / 2.4) - 0.055)


# ---------------------------------------------------------------- 별 밭 타일

def stars(size=2048, count=5200, seed=7):
    """R 흐린 별 밝기 · G 색 온도(0 푸름 ~ 1 금빛) · B 별 가루(은하수에 곱한다). 사방이 이어지는 타일(한 장 = 하늘 45도)."""
    rng = np.random.default_rng(seed)
    r = np.zeros((size, size), F)
    g = np.full((size, size), 0.5, F)
    owner = np.zeros((size, size), F)           # 그 자리에서 가장 밝은 별이 G 를 정한다
    px, py = rng.random(count) * size, rng.random(count) * size
    # 밝기: 어두운 별이 훨씬 많다(등급 하나에 2.5배씩)
    mag = rng.random(count) ** 0.42
    lum = 0.06 + 0.94 * np.power(10.0, -0.4 * 3.4 * mag)
    for i in range(count):
        sig = 0.95 + 0.55 * lum[i]
        k = 7
        cx, cy = int(px[i]), int(py[i])
        ox = np.arange(cx - k, cx + k + 1)
        oy = np.arange(cy - k, cy + k + 1)
        dx = (ox + 0.5 - px[i])[None, :]
        dy = (oy + 0.5 - py[i])[:, None]
        spot = lum[i] * np.exp(-(dx ** 2 + dy ** 2) / (2 * sig ** 2))
        idx = np.ix_(oy % size, ox % size)
        r[idx] = np.maximum(r[idx], spot)
        win = spot > np.maximum(owner[idx], 1e-4)
        owner[idx] = np.where(win, spot, owner[idx])
        g[idx] = np.where(win, rng.beta(1.6, 2.2), g[idx])
    save('T_Sky_StarTile', np.dstack([to8(r), to8(g), to8(powder(size, seed + 1))]))


def powder(size, seed, count=230000):
    """아주 작은 별이 빽빽한 가루. 평균은 POWDER_MEAN — 재질에서 나눠 쓰면 멀리(밉)서는 은하수 밝기가 그대로다."""
    rng = np.random.default_rng(seed)
    out = np.zeros((size, size), F)
    x, y = rng.random(count) * size, rng.random(count) * size
    lum = (0.10 + 0.90 * rng.random(count) ** 5).astype(F)
    ix, iy = np.floor(x).astype(int), np.floor(y).astype(int)
    for oy in range(-2, 3):
        for ox in range(-2, 3):
            rr = (ix + ox + 0.5 - x) ** 2 + (iy + oy + 0.5 - y) ** 2
            np.add.at(out, ((iy + oy) % size, (ix + ox) % size), lum * np.exp(-rr / (2 * 0.85 ** 2)).astype(F))
    out = np.clip(out * (POWDER_MEAN / out.mean()), 0, 1)
    return out * (POWDER_MEAN / out.mean())


# ---------------------------------------------------------------- 은하수 파노라마

POWDER_MEAN = 0.12
GALAXY_SCALE = 0.62          # 가장 밝은 곳이 8비트에 들어오게
TILT = np.radians(62.0)     # 은하면 ↔ 하늘 적도 기울기. 극(텍스처 위 · 아래 끝)에는 은하수가 닿지 않는다


def galactic(d):
    """하늘 방향 → 은하 좌표 방향."""
    x, y, z = d
    c, s = F(np.cos(TILT)), F(np.sin(TILT))
    return x, y * c + z * s, -y * s + z * c


def direction(v_rows, size):
    """등장방형 줄들의 방향 벡터(x · y 적도면, z 하늘 북극)."""
    w, h = size
    lon = ((np.arange(w) + 0.5) / w * 2 * np.pi).astype(F)[None, :]
    lat = (np.pi / 2 - (v_rows + 0.5) / h * np.pi).astype(F)[:, None]
    cl = np.cos(lat)
    return cl * np.cos(lon), cl * np.sin(lon), np.broadcast_to(np.sin(lat), (len(v_rows), w)).astype(F)


# 은하수 색 네 단(어두운 곳 → 밝은 곳)과 성운. 값은 선형
LOOKS = {
    'gold': dict(deep=(0.055, 0.10, 0.42), mid=(0.36, 0.22, 0.62), hot=(1.0, 0.56, 0.22), cream=(1.0, 0.84, 0.60),
                 neb=(0.75, 0.16, 0.42), neb_k=0.12, teal_k=0.0),
    'dream': dict(deep=(0.07, 0.10, 0.58), mid=(0.58, 0.18, 0.80), hot=(1.0, 0.46, 0.34), cream=(1.0, 0.82, 0.66),
                  neb=(1.0, 0.14, 0.55), neb_k=0.32, teal_k=0.16),
}


def galaxy(d, look):
    """은하수 색(선형). 별 구름 × 먼지 가림. 먼지는 푸른빛을 더 먹어 테두리가 저절로 붉다."""
    g = galactic(d)
    gx, gy, gz = g
    core = np.clip(0.5 + 0.5 * gx / np.maximum(np.sqrt(gx * gx + gy * gy), 1e-4), 0, 1)
    w1, w2, w3 = fbm3(g, 1.7, 4, 11), fbm3(g, 2.3, 4, 13), fbm3(g, 6.0, 4, 17)
    lat = gz + 0.035 * w1 + 0.012 * w3
    # 은하면을 따라 길게 늘이고 흔든 자리
    p = (gx + 0.10 * w1 + 0.03 * w3, gy + 0.10 * w2 - 0.03 * w3, (gz + 0.04 * w2) * 1.7)
    width = 0.070 + 0.065 * core ** 2
    disc = np.exp(-(np.abs(lat) / width) ** 1.35)
    wide = np.exp(-(np.abs(gz + 0.02 * w1) / (0.17 + 0.07 * core)) ** 1.5)
    big = 0.5 + 0.5 * fbm3(p, 2.2, 3, 21)
    cloud = 0.5 + 0.5 * fbm3(p, 9.0, 6, 23, 0.60)
    knot = 0.5 + 0.5 * fbm3(p, 34.0, 4, 29, 0.66)
    calm = disc * (0.38 + 0.85 * smooth(0.30, 0.74, cloud)) * (0.62 + 0.75 * smooth(0.28, 0.72, big)) * (0.50 + 0.85 * core ** 1.5)
    lum = calm * (0.62 + 0.85 * smooth(0.28, 0.76, knot) ** 1.2)
    # 먼지: 가운데를 가르는 굵은 줄기 + 바깥으로 뻗는 가는 가지
    rid = 0.5 + 0.5 * fbm3(p, 4.2, 7, 41, 0.60, ridged=True)
    rid2 = 0.5 + 0.5 * fbm3((p[0] + 0.05 * w3, p[1] - 0.05 * w3, p[2]), 12.0, 6, 43, 0.64, ridged=True)
    lane = np.exp(-((lat + 0.010 + 0.02 * w2) / (0.024 + 0.024 * core)) ** 2)
    tau = 2.6 * lane * smooth(0.34, 0.70, rid) * (0.5 + 0.9 * rid2)
    tau += 1.7 * np.exp(-(lat / (width * 0.9)) ** 2) * smooth(0.54, 0.80, rid2) * smooth(0.35, 0.65, rid)
    through = np.stack([np.exp(-tau * k) for k in (0.80, 1.0, 1.18)], -1)
    # 색은 잔 뭉치를 뺀 밝기(calm)를 따라 — 그래야 색 경계가 얼룩지지 않는다
    hue = 0.5 + 0.5 * fbm3(g, 3.1, 4, 59)
    x = ((calm * 0.8 + lum * 0.2) * (0.62 + 0.80 * hue))[..., None]
    deep, mid, hot, cream = (np.array(look[k], F) for k in ('deep', 'mid', 'hot', 'cream'))
    c = deep + (mid - deep) * smooth(0.03, 0.40, x)
    c = c + (hot - c) * smooth(0.30, 0.92, x)
    c = c + (cream - c) * smooth(0.95, 1.8, x)
    rgb = c * lum[..., None] * through
    rgb += deep * (wide * (0.13 + 0.17 * hue))[..., None] * (0.45 + 0.55 * through)
    neb = smooth(0.58, 0.80, 0.5 + 0.5 * fbm3(p, 5.2, 5, 71)) * disc
    rgb += np.array(look['neb'], F) * (neb * look['neb_k'])[..., None] * through
    if look['teal_k']:
        t = smooth(0.58, 0.82, 0.5 + 0.5 * fbm3(p, 4.1, 5, 83)) * np.exp(-(np.abs(lat) / (width * 1.5)) ** 2)
        rgb += np.array((0.05, 0.50, 0.62), F) * (t * look['teal_k'])[..., None] * through
    return rgb


def _rows(job):
    y0, y1, w, h, look = job
    return galaxy(direction(np.arange(y0, y1), (w, h)), LOOKS[look])


def milkyway(w=4096, h=2048, seed=19, look='gold', name='T_Sky_MilkyWay'):
    """RGB 은하수 색(sRGB) · A 밝은 별(선형). 텍스처 극 = 하늘이 도는 축 → U 만 밀면 하늘이 돈다."""
    rng = np.random.default_rng(seed)
    step = 64
    with ProcessPoolExecutor(min(os.cpu_count() or 4, 8)) as pool:
        img = np.concatenate(list(pool.map(_rows, [(y, min(y + step, h), w, h, look) for y in range(0, h, step)])))
    dens = np.clip(img.mean(-1) * 2, 0, 1.6)
    img = img * GALAXY_SCALE
    # 밝은 별(A): 되풀이되지 않는 1,100 개. 은하수 쪽에 조금 더
    bright = np.zeros((h, w), F)
    made = 0
    while made < 1100:
        sz = rng.uniform(-1, 1)
        la = np.arcsin(sz)
        cy, cx = (np.pi / 2 - la) / np.pi * h, rng.random() * w
        iy = min(int(cy), h - 1)
        if rng.random() > 0.55 + 0.45 * min(dens[iy, int(cx)], 1):
            continue
        made += 1
        lum = 0.10 + 0.90 * 10 ** (-0.4 * 3.6 * rng.random() ** 0.5)
        sig = 0.62 + 0.50 * lum
        st = 1 / max(np.cos(la), 0.02)
        ky, kx = 5, int(min(5 * st + 1, w // 2 - 1))
        oy = np.arange(max(iy - ky, 0), min(iy + ky + 1, h))
        ox = np.arange(int(cx) - kx, int(cx) + kx + 1)
        dy = (oy + 0.5 - cy)[:, None]
        dx = ((ox + 0.5 - cx) / st)[None, :]
        rr = dx ** 2 + dy ** 2
        spot = lum * (np.exp(-rr / (2 * sig ** 2)) + 0.05 * np.exp(-rr / (2 * (sig * 2.6) ** 2)))
        if lum > 0.35:      # 큰 별만 짧은 십자 빛
            spot = spot + 0.22 * lum * (np.exp(-np.abs(dx) / 1.7 - dy ** 2 / 0.35) + np.exp(-np.abs(dy) / 1.7 - dx ** 2 / 0.35))
        idx = np.ix_(oy, ox % w)
        bright[idx] = np.maximum(bright[idx], spot)
    rgb8 = to8(srgb(img), rng)
    save(name, np.dstack([rgb8, to8(bright)]))


# ---------------------------------------------------------------- 달

def moon(size=1024, seed=5):
    """D: RGB 표면색(sRGB) · A 원반 마스크. N: 원반 좌표 노멀(오른쪽 +X · 위 +Y · 보는 쪽 +Z — 유니티가 아니라 식에 바로 쓰는 값)."""
    rng = np.random.default_rng(seed)
    ss = 2
    n = size * ss
    ax = ((np.arange(n) + 0.5) / n * 2 - 1).astype(F) * F(1.02)
    x, y = ax[None, :], -ax[:, None]
    rr = x * x + y * y
    z = np.sqrt(np.clip(1 - rr, 0, 1)).astype(F)
    X, Y = np.broadcast_to(x, (n, n)), np.broadcast_to(y, (n, n))
    d = (X, Y, z)
    height = fbm3(d, 3.0, 6, 201, 0.5) * 0.010
    # 바다(어두운 들판) — 큰 덩어리 몇 개가 이어진다
    w1, w2 = fbm3(d, 2.6, 4, 205), fbm3(d, 2.6, 4, 209)
    q = (0.62 * X + 0.58 * Y + 0.53 * z + 0.42 * w1, -0.71 * X + 0.70 * Y + 0.06 * z + 0.42 * w2, -0.34 * X - 0.41 * Y + 0.85 * z)
    m = fbm3(q, 1.7, 6, 223, 0.52) + 0.12 * Y + 0.03 - 0.10 * X
    mare = smooth(-0.06, 0.20, m) * (0.75 + 0.25 * fbm3(d, 5.0, 4, 227))
    albedo = 0.66 - 0.40 * mare + 0.16 * fbm3(d, 9.0, 6, 221, 0.6)
    # 분화구: 구 위 점 + 반지름. 큰 것 몇 · 작은 것 많이
    for i in range(900):
        v = rng.normal(size=3)
        v[2] = abs(v[2])
        v /= np.linalg.norm(v)
        rad = 0.007 + 0.095 * rng.random() ** 11
        worn = 0.12 + 0.88 * rng.random() ** 2.5          # 오래된 것은 닳아 얕다
        cx, cy = int((v[0] / 1.02 + 1) / 2 * n), int((-v[1] / 1.02 + 1) / 2 * n)
        k = int(rad * 3.2 * n / 2) + 3
        y0, y1, x0, x1 = max(cy - k, 0), min(cy + k, n), max(cx - k, 0), min(cx + k, n)
        if y1 <= y0 or x1 <= x0:
            continue
        sx, sy, sz = X[y0:y1, x0:x1], Y[y0:y1, x0:x1], z[y0:y1, x0:x1]
        dist = np.sqrt((sx - v[0]) ** 2 + (sy - v[1]) ** 2 + (sz - v[2]) ** 2) / rad
        dist = dist * (1 + 0.10 * fbm3((sx, sy, sz), 0.9 / rad, 2, 900 + i))
        bowl = np.where(dist < 1, (dist ** 2 - 1) * 0.10, 0) + 0.045 * np.exp(-((dist - 1.05) / 0.16) ** 2)
        soft = worn * (1.0 if rad > 0.02 else 0.8)
        height[y0:y1, x0:x1] += (bowl * rad * soft).astype(F)
        albedo[y0:y1, x0:x1] += (0.035 * np.exp(-((dist - 1.0) / 0.5) ** 2) - 0.02 * np.exp(-dist ** 2 * 2)).astype(F)
    # 밝은 방사 줄기 셋
    for cx, cy, s in ((-0.18, -0.62, 0.17), (0.34, 0.20, 0.09), (-0.42, 0.10, 0.07)):
        dx, dy = X - cx, Y - cy
        dist = np.sqrt(dx ** 2 + dy ** 2)
        ang = np.arctan2(dy, dx)
        ca, sa = np.cos(ang).astype(F), np.sin(ang).astype(F)
        rays = smooth(0.05, 0.75, fbm3((ca, sa, (dist * 0.25).astype(F)), 4.5, 3, 301 + int(cx * 100)))
        albedo += (s * 1.5 * (rays * np.exp(-dist * 3.2) + np.exp(-(dist / 0.045) ** 2))).astype(F)
    gy, gx = np.gradient(height * F(2.4), F(2 * 1.02 / n))
    nx, ny, nz = X - gx, Y + gy, np.maximum(z, 0.02)
    ln = np.sqrt(nx * nx + ny * ny + nz * nz)
    mask = smooth(1.0, 0.988, np.sqrt(rr))

    def down(a):
        return a.reshape(size, ss, size, ss).mean((1, 3))
    tint = np.stack([down(albedo) * c for c in (1.00, 0.975, 0.93)], -1)
    tint = tint * (1 - 0.10 * down(mare)[..., None] * np.array([1.0, 0.5, 0.0], F))
    save('T_Sky_Moon_D', np.dstack([to8(srgb(np.clip(tint, 0, 1)), rng), to8(down(mask))]))
    nrm = np.stack([down(nx / ln), down(ny / ln), down(nz / ln)], -1)
    nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
    save('T_Sky_Moon_N', to8(nrm * 0.5 + 0.5))


# ---------------------------------------------------------------- 오로라

def aurora(size=1024, seed=301):
    """위에서 내려다본 커튼 자리(타일). R 커튼 선 · G 크게 켜지고 꺼지는 얼룩 · B 세로 빛살 무늬.
    둘째 장: RG 흐름(0.5 = 0) · B 느린 물결 — 선을 밀어 너울거리게 한다."""
    g = ((np.arange(size) + 0.5) / size).astype(F)
    u, v = np.meshgrid(g, g)
    wave = 0.34 * fbm2t(u, v, 2, 2, 3, seed) + 0.055 * fbm2t(u, v, 7, 5, 3, seed + 9)
    phase = 2.0 * (v + wave)                       # 세로로 선 두 줄 — 되감기려면 정수
    f = np.abs(((phase + 0.25) % 1.0) - 0.5)       # 0 = 선 위
    gy = np.gradient(phase, axis=0)
    gx = np.gradient(phase, axis=1)
    # 되감기는 자리의 기울기는 이웃과 이어 붙여 다시 잰다
    gy[0], gy[-1] = (phase[1] - (phase[-1] - 2)) / 2, ((phase[0] + 2) - phase[-2]) / 2
    gx[:, 0] = (phase[:, 1] - phase[:, -1]) / 2
    gx[:, -1] = (phase[:, 0] - phase[:, -2]) / 2
    dist = f / np.maximum(np.sqrt(gx ** 2 + gy ** 2) * size, 0.6)   # 타일 길이 단위 거리
    line = np.exp(-(dist / 0.0065) ** 2) + 0.28 * np.exp(-(dist / 0.028) ** 2)
    patch = smooth(-0.20, 0.42, fbm2t(u, v, 2, 3, 3, seed + 21))
    rays = 0.5 + 0.5 * (0.30 * noise2t(u + 0.02 * wave, v, 60, 4, seed + 33) + 0.45 * noise2t(u, v, 170, 5, seed + 34) + 0.35 * noise2t(u, v, 330, 7, seed + 35))
    rays = smooth(0.18, 0.86, rays)
    save('T_Sky_Aurora', np.dstack([to8(line / 1.28), to8(patch), to8(rays)]))
    s2 = 512
    g = ((np.arange(s2) + 0.5) / s2).astype(F)
    u, v = np.meshgrid(g, g)
    pot = fbm2t(u, v, 4, 4, 2, seed + 51, 0.35)
    fx = (np.roll(pot, -1, 0) - np.roll(pot, 1, 0))
    fy = -(np.roll(pot, -1, 1) - np.roll(pot, 1, 1))
    k = 0.5 / max(np.percentile(np.abs(fx), 99.5), np.percentile(np.abs(fy), 99.5))
    slow = 0.5 + 0.5 * fbm2t(u, v, 3, 3, 4, seed + 61)
    save('T_Sky_AuroraFlow', np.dstack([to8(fx * k + 0.5), to8(fy * k + 0.5), to8(slow)]))


if __name__ == '__main__':
    jobs = {'stars': stars, 'milkyway': milkyway, 'moon': moon, 'aurora': aurora}
    for name in (sys.argv[1:] or list(jobs)):
        if name.startswith('look:'):
            k = name[5:]
            milkyway(look=k, name='../raw/T_Sky_MilkyWay_' + k)
        else:
            jobs[name]()
