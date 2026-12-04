"""밤하늘 텍스처(art/sky/textures/)를 언리얼 없이 카메라로 본 것처럼 그려 보고, 이음매를 잰다. numpy + Pillow 만.

    python -X utf8 art/tools/night_sky_preview.py check          이음매 · 크기 검사(실패하면 종료 코드 1)
    python -X utf8 art/tools/night_sky_preview.py moods moon     문서 그림(docs/public/art/sky/)

재질에 넣을 식(별 밭 세 면 투영 · 은하수 돌리기 · 달 차고 기움 · 오로라 얇은 레이마치 · 안개 가림)을 그대로 적은 시험판이다.
밝기 단위는 cd/m², 노출은 밤 하한 EV100 −2 에 엔진 기본 보정 +1 로 고정(배율 8) — docs/art/night-sky.md 「밝기 맞추기」.
지형 · 구름 · 블룸 · 시간 축 안정화(TSR)는 없다. 게임 화면이 아니다.
"""
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(HERE, '..', 'sky', 'textures')
DOC = os.path.join(HERE, '..', '..', 'docs', 'public', 'art', 'sky')
F = np.float32
EXPOSURE = 8.0      # 0.18 · 2^(보정 1) / (0.25 · 0.18) — UE PostProcessEyeAdaptation.cpp


def load(name):
    return np.asarray(Image.open(os.path.join(TEX, name + '.png'))).astype(F) / 255


def lin(x):
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(F)


def sample(tex, u, v, wrap_v=True):
    """겹선형 보간. u · v 0~1(되감기), wrap_v=False 면 위 · 아래는 끝에서 멈춘다(등장방형)."""
    h, w = tex.shape[:2]
    x, y = u * w - 0.5, v * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0).astype(F), (y - y0).astype(F)
    if tex.ndim == 3:
        fx, fy = fx[..., None], fy[..., None]

    def at(ix, iy):
        iy = iy % h if wrap_v else np.clip(iy, 0, h - 1)
        return tex[iy, ix % w]
    return (at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy) + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def norm(v):
    v = np.asarray(v, F)
    return v / np.linalg.norm(v)


def camera(w, h, fov=85, pitch=20, yaw=0):
    """화면 픽셀의 방향(x 앞 · y 오른쪽 · z 위)."""
    t = np.tan(np.radians(fov / 2))
    sx = ((np.arange(w) + 0.5) / w * 2 - 1) * t
    sy = (1 - (np.arange(h) + 0.5) / h * 2) * t * h / w
    X, Y = np.meshgrid(sx, sy)
    p, a = np.radians(pitch), np.radians(yaw)
    fwd, up = np.cos(p) - Y * np.sin(p), np.sin(p) + Y * np.cos(p)
    d = np.stack([fwd * np.cos(a) - X * np.sin(a), fwd * np.sin(a) + X * np.cos(a), up], -1)
    return (d / np.linalg.norm(d, axis=-1, keepdims=True)).astype(F)


def sky_frame(d, turn, latitude=48):
    """세상 방향 → 하늘 방향. 하늘 축은 북쪽(+x)으로 위도만큼 선다. turn 0~1 = 하루 한 바퀴."""
    c, s = np.cos(np.radians(90 - latitude)), np.sin(np.radians(90 - latitude))
    x, y, z = d[..., 0] * c - d[..., 2] * s, d[..., 1], d[..., 0] * s + d[..., 2] * c
    lon = np.arctan2(y, x) / (2 * np.pi) + turn
    lat = np.arcsin(np.clip(z, -1, 1))
    a = lon * 2 * np.pi
    q = np.stack([np.cos(lat) * np.cos(a), np.cos(lat) * np.sin(a), np.sin(lat)], -1).astype(F)
    return q, lon % 1.0, 0.5 - lat / np.pi


def star_tile(q, tile, scale=2.0):
    """가장 큰 축의 면에 편다(정육면체 여섯 면 × 2 × 2 장). 면 경계에서 잘리는 별은 드물어 그냥 둔다."""
    a = np.abs(q)
    ax = np.argmax(a, -1)
    m = np.take_along_axis(q, ax[..., None], -1)[..., 0]
    u = np.where(ax == 0, q[..., 1], q[..., 0]) / np.abs(m)
    v = np.where(ax == 2, q[..., 1], q[..., 2]) / np.abs(m)
    # 탄젠트를 풀어 각도가 고르게
    u, v = np.arctan(u) * 4 / np.pi, np.arctan(v) * 4 / np.pi
    face = ax * 2 + (m > 0)
    return sample(tile, (u * 0.5 + 0.5) * scale + face * 0.37, (v * 0.5 + 0.5) * scale + face * 0.61)


def aurora(d, tex, flow, t, p, steps=20, seed=3):
    """오로라 — 하늘 높이 사이를 몇 걸음만 걷는다(바닥 그림을 위로 끌어올린 커튼)."""
    el = np.maximum(d[..., 2], 0.02)
    rng = np.random.default_rng(seed)
    jit = rng.random(d.shape[:2]).astype(F)
    out = np.zeros(d.shape, F)
    low, top = np.array(p['low'], F), np.array(p['top'], F)
    for i in range(steps):
        k = (i + jit) / steps                      # 0 아랫단 ~ 1 꼭대기
        alt = 1.0 + p['tall'] * k ** 1.5
        px, py = d[..., 0] / el * alt * p['scale'] + p['x'], d[..., 1] / el * alt * p['scale'] + p['y']
        f = sample(flow, py * 1.3 + t * 0.35, px * 1.3 - t * 0.2)
        # 커튼 줄은 동서(y)로 달린다 → 텍스처 U = y, V = x
        a = sample(tex, py + (f[..., 0] - 0.5) * 0.030 + t * 0.05, px + (f[..., 1] - 0.5) * 0.030)
        prof = smooth(0.0, 0.05, k) * np.exp(-k * p['fall'])
        ray = 0.30 + 1.2 * a[..., 2] ** 2
        e = a[..., 0] * (0.12 + 0.88 * a[..., 1]) * prof * ray
        c = smooth(0.10, 0.75, k)[..., None]
        out += e[..., None] * (low * (1 - c) + top * c)
    seen = smooth(0.045, 0.16, d[..., 2])           # 지평선에서는 한없이 멀어지므로 푼다
    return out * (seen * p['power'] * 20 / steps)[..., None]


def moon_disc(d, where, deg, phase, tint=(1, 0.97, 0.90)):
    """달. phase 0 그믐 · 0.25 상현 · 0.5 보름 · 0.75 하현. 돌려주는 값: 색, 덮는 정도."""
    D, N = load('T_Sky_Moon_D'), load('T_Sky_Moon_N')
    right = norm(np.cross([0, 0, 1], where)).astype(F) * -1
    up = np.cross(right, where) * -1
    if up[2] < 0:
        up = -up
    r = np.sin(np.radians(deg / 2)) * 1.02
    x, y = d @ right / r, d @ np.asarray(up, F) / r
    inside = (np.abs(x) < 1) & (np.abs(y) < 1) & (d @ where > 0)
    u, v = np.clip(x * 0.5 + 0.5, 0, 1), np.clip(0.5 - y * 0.5, 0, 1)
    # 화면보다 훨씬 작게 그리므로 밉 대신 미리 줄인 그림을 읽는다
    px = max(int(deg / 85 * d.shape[1] * 1.5), 16)
    size = min(1024, px)

    def small(t):
        return np.dstack([np.asarray(Image.fromarray(t[..., c]).resize((size, size), Image.BOX)) for c in range(t.shape[2])])
    col = sample(small(np.dstack([lin(D[..., :3]), D[..., 3]])), u, v, False)
    n = sample(small(N * 2 - 1), u, v, False)
    a = phase * 2 * np.pi
    light = np.array([np.sin(a), 0.0, -np.cos(a)], F)
    lit = smooth(-0.02, 0.42, n @ light)
    cover = col[..., 3] * inside
    return col[..., :3] * np.array(tint, F) * (lit + 0.012)[..., None], cover


MOODS = {
    # sky 하늘 바탕 · star/bright/milky 세기 · sat 은하수 채도 · moon 각지름(도) · aurora 세기
    'a': dict(sky=(0.0016, 0.0021, 0.0036), star=0.11, bright=0.30, milky=0.040, sat=0.35, moon=0.9, moonL=0.30, halo=0.10,
              aur=dict(power=0.0065, low=(0.25, 1.0, 0.45), top=(0.22, 0.55, 0.45), tall=0.9, fall=4.5, scale=0.085, x=-0.11, y=0.10)),
    'b': dict(sky=(0.0014, 0.0022, 0.0052), star=0.18, bright=0.60, milky=0.115, sat=0.90, moon=3.0, moonL=0.26, halo=0.30,
              aur=dict(power=0.020, low=(0.10, 1.0, 0.62), top=(0.42, 0.24, 1.0), tall=1.5, fall=3.2, scale=0.085, x=-0.11, y=0.10)),
    'c': dict(sky=(0.0013, 0.0022, 0.0075), star=0.30, bright=1.10, milky=0.23, sat=1.35, moon=9.0, moonL=0.22, halo=0.60,
              aur=dict(power=0.042, low=(0.06, 1.0, 0.66), top=(0.62, 0.18, 1.0), tall=2.2, fall=2.5, scale=0.085, x=-0.11, y=0.10)),
}


def fog_through(sin_el, density=0.032, falloff=0.16, cap=0.85):
    """높이 안개를 하늘 끝까지 지날 때 남는 빛의 몫(HeightFogCommon.ush 의 선적분, 카메라 = 안개 높이)."""
    t = 2.0 ** (-(density / falloff) / np.maximum(sin_el, 1e-3))
    return np.maximum(t, 1 - cap)


def tonemap(x):
    x = np.maximum(x * EXPOSURE, 0) * 0.6
    y = np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-8) ** (1 / 2.4) - 0.055)


def render(mood, w=1280, h=720, turn=0.345, moon_at=(0.80, 0.42, 0.52), phase=0.42, t=0.0, aur=True, moons=None, pitch=21, yaw=0, over=None, fog=True, ss=2):
    m = dict(MOODS[mood], **(over or {}))
    d = camera(w * ss, h * ss, pitch=pitch, yaw=yaw)
    q, lon, colat = sky_frame(d, turn)
    milky, tile = load('T_Sky_MilkyWay'), load('T_Sky_StarTile')
    st = star_tile(q, tile)
    mw = sample(np.dstack([lin(milky[..., :3]), milky[..., 3]]), lon, colat, False)
    warm = st[..., 1:2]
    tint = np.array([0.62, 0.78, 1.0], F) * (1 - warm) + np.array([1.0, 0.80, 0.52], F) * warm
    grey = mw[..., :3].mean(-1, keepdims=True)
    gal = np.maximum(grey + (mw[..., :3] - grey) * m['sat'], 0)
    col = np.array(m['sky'], F) * (1 + 1.3 * np.exp(-np.maximum(d[..., 2:3], 0) * 4))
    space = tint * (st[..., 0:1] * m['star'] + mw[..., 3:4] * m['bright']) + gal * m['milky']
    out = space
    for deg, at, ph in (moons or [(m['moon'], moon_at, phase)]):
        where = norm(at)
        c, cover = moon_disc(d, where, deg, ph)
        out = out * (1 - cover)[..., None] + c * (cover * m['moonL'])[..., None]
        ang = np.degrees(np.arccos(np.clip(d @ where, -1, 1))) / deg
        glow = np.exp(-np.maximum(ang - 0.5, 0) * 2.6) * 0.020 + 0.004 * np.exp(-ang * 0.7)
        full = 0.5 - 0.5 * np.cos(ph * 2 * np.pi)
        out = out + np.array([0.75, 0.86, 1.0], F) * (glow * m['halo'] * full * (1 - cover))[..., None]
    out = out + col
    if aur:
        out = out + aurora(d, lin(load('T_Sky_Aurora')) * 0 + load('T_Sky_Aurora'), load('T_Sky_AuroraFlow'), t, m['aur'])
    if fog:
        keep = fog_through(d[..., 2])[..., None]
        out = out * keep + np.array([0.0022, 0.0034, 0.0062], F) * (1 - keep)
    # 땅 실루엣
    az = np.arctan2(d[..., 1], d[..., 0])
    ridge = 0.035 + 0.018 * np.sin(az * 5 + 1) + 0.010 * np.sin(az * 13 + 2) + 0.004 * np.sin(az * 41)
    land = smooth(0.0015, -0.0015, d[..., 2] - ridge)[..., None]
    out = out * (1 - land) + np.array([0.0009, 0.0014, 0.0021], F) * land
    out = out.reshape(h, ss, w, ss, 3).mean((1, 3))
    return Image.fromarray((tonemap(out) * 255 + 0.5).astype(np.uint8))


def font(size):
    for p in ('C:/Windows/Fonts/malgunbd.ttf', 'C:/Windows/Fonts/malgun.ttf'):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def label(img, text, size=26):
    dr = ImageDraw.Draw(img, 'RGBA')
    f = font(size)
    bx = dr.textbbox((0, 0), text, font=f)
    dr.rectangle((0, 0, bx[2] + 24, bx[3] + 16), fill=(0, 0, 0, 170))
    dr.text((12, 6), text, font=f, fill=(255, 255, 255, 255))
    return img


def jpg(img, name, q=88):
    os.makedirs(DOC, exist_ok=True)
    p = os.path.join(DOC, name + '.jpg')
    img.save(p, quality=q, optimize=True)
    print(name, img.size, f'{os.path.getsize(p) / 1024:.0f} KB', flush=True)


# ---------------------------------------------------------------- 검사

def check():
    bad = 0

    def seam(name, a, b, inner_a, inner_b, limit=1.6):
        """경계 두 줄의 차가 그림 안 이웃 줄 차보다 얼마나 큰가."""
        nonlocal bad
        e = np.abs(a.astype(float) - b).mean()
        n = np.abs(inner_a.astype(float) - inner_b).mean()
        ok = e <= max(n * limit, 0.6)
        bad += not ok
        print(f'{"통과" if ok else "실패"}  {name}: 경계 차 {e:.2f} · 안쪽 이웃 차 {n:.2f} (255 중)')
    for f in ('T_Sky_StarTile', 'T_Sky_Aurora', 'T_Sky_AuroraFlow'):
        t = np.asarray(Image.open(os.path.join(TEX, f + '.png')))
        seam(f + ' 좌우', t[:, 0], t[:, -1], t[:, 1:], t[:, :-1])
        seam(f + ' 위아래', t[0], t[-1], t[1:], t[:-1])
    m = np.asarray(Image.open(os.path.join(TEX, 'T_Sky_MilkyWay.png')))
    # 좌우 끝이 은하 중심(가장 어른거리는 곳)이라 그 둘레 여덟 줄과 견준다
    seam('T_Sky_MilkyWay 좌우', m[:, 0], m[:, -1], m[:, 1:9], m[:, :8])
    for nm, row in (('북극', 0), ('남극', -1)):
        r = m[row, :, :3].astype(float)
        sd = r.std(0).max()
        ok = sd <= 12
        bad += not ok
        print(f'{"통과" if ok else "실패"}  T_Sky_MilkyWay {nm} 줄: 한 점이어야 하는 줄의 흩어짐 {sd:.2f} (255 중, 12 이하)')
    n = np.asarray(Image.open(os.path.join(TEX, 'T_Sky_Moon_N.png'))).astype(float) / 127.5 - 1
    ln = np.linalg.norm(n, axis=-1)
    ok = abs(ln - 1).max() < 0.03
    bad += not ok
    print(f'{"통과" if ok else "실패"}  T_Sky_Moon_N 길이 {ln.min():.3f} ~ {ln.max():.3f}')
    for f in sorted(os.listdir(TEX)):
        im = Image.open(os.path.join(TEX, f))
        ok = all(x & (x - 1) == 0 for x in im.size)
        bad += not ok
        print(f'{"통과" if ok else "실패"}  {f} {im.size[0]}×{im.size[1]} {im.mode} {os.path.getsize(os.path.join(TEX, f)) / 1e6:.1f} MB')
    print('실패', bad)
    return bad


def moods():
    for k, name in (('a', '가 — 사실적인 밤'), ('b', '나 — 그 사이'), ('c', '다 — 과장된 밤')):
        jpg(label(render(k), name), f'tex-mood-{k}')


if __name__ == '__main__':
    args = sys.argv[1:] or ['check']
    if 'check' in args:
        sys.exit(1 if check() else 0)
    if 'moods' in args:
        moods()
