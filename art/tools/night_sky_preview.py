"""밤하늘 텍스처(art/sky/textures/)를 언리얼 없이 카메라로 본 것처럼 그려 보고, 이음매를 잰다. numpy + Pillow 만.

    python -X utf8 art/tools/night_sky_preview.py check          이음매 · 크기 검사(실패하면 종료 코드 1)
    python -X utf8 art/tools/night_sky_preview.py sheet moons blue nights   문서 그림(docs/public/art/sky/). blue 는 art/sky/raw/ 가 있어야 한다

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
BEND = 0.12         # 커튼이 굽이치는 정도
FOOT = 0.18         # 오로라 아래 끝이 켜지는 길이(0.05 면 칼같이 끝나고 0.40 이면 띠의 굽이가 흐려진다)
POWDER_MEAN = 0.12  # make_night_sky.py 와 같은 값
POWDER = 0.28       # 은하수가 얼마나 알갱이로 보이나(0 매끈함 ~ 1 가루뿐)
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


SKY_TILT, SKY_OFFSET = 25, -0.07     # 해 궤도와 같은 기울기(OrbitTiltDegrees) · 은하수 가운데가 큰 달보다 25° 앞서 간다


def game_frame(d, phi, offset=None, side=-1):
    """게임의 하늘 방향. 별이 해 · 달과 같은 축으로 돈다. phi = 밤의 진행(0° 해넘이 ~ 180° 해돋이) = 해 각도 − 180.
    d 는 언리얼 월드 축(x 앞 · y 오른쪽 · z 위), 해는 +y 에서 뜬다(SunriseYawDegrees 90)."""
    t = np.radians(SKY_TILT)
    east, top = np.array([0, 1, 0], F), np.array([np.sin(t), 0, np.cos(t)], F)
    pole = np.array([-np.cos(t), 0, np.sin(t)], F) * side
    x, y, z = d @ east, d @ top, np.clip(d @ pole, -1, 1)
    lon = (np.arctan2(y, x) / (2 * np.pi) - phi / 360 + (SKY_OFFSET if offset is None else offset)) % 1.0
    lat = np.arcsin(z)
    a = lon * 2 * np.pi
    return np.stack([np.cos(lat) * np.cos(a), np.cos(lat) * np.sin(a), z], -1).astype(F), lon, 0.5 - lat / np.pi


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
    dx, dy = -d[..., 1], d[..., 0]                  # 띠가 남북으로 굽이치며 멀어진다(재질의 AuroraYaw −90)
    rng = np.random.default_rng(seed)
    jit = rng.random(d.shape[:2]).astype(F)
    out = np.zeros(d.shape, F)
    hue = np.array(p['hues'], F)                    # 아래 → 꼭대기 네 색
    for i in range(steps):
        k = (i + jit) / steps                      # 0 아랫단 ~ 1 꼭대기
        alt = 1.0 + p['tall'] * k ** 1.5
        px, py = dx / el * alt * p['scale'] + p['x'], dy / el * alt * p['scale'] + p['y']
        f = sample(flow, py * 1.3 + t * 0.35, px * 1.3 - t * 0.2)
        # 커튼 줄은 텍스처 가로(U)로 달린다
        a = sample(tex, py + (f[..., 0] - 0.5) * 0.030 + t * 0.05, px + (f[..., 1] - 0.5) * BEND + (f[..., 2] - 0.5) * BEND)
        # 아래 끝: 자리마다 다른 높이에서 천천히 켜진다(한 높이에서 켜면 칼로 자른 듯 끝난다)
        foot = 0.02 + 0.40 * a[..., 2] * f[..., 2]
        prof = smooth(foot - 0.05, foot + FOOT, k) * np.exp(-k * p['fall']) * (1 - smooth(0.7, 1.0, k))   # 위 끝도 푼다
        ray = 0.28 + 1.3 * a[..., 2] ** 1.5
        e = a[..., 0] * (0.35 + 0.65 * a[..., 1]) * prof * ray
        c = np.clip(k * 1.1, 0, 0.999) * 3
        j = c.astype(int)
        c = smooth(0, 1, c - j)[..., None]
        out += e[..., None] * (hue[j] * (1 - c) + hue[j + 1] * c)
        if i == 0:                                  # 커튼 둘레에 번지는 빛 — 첫 걸음의 값으로 한 번만
            veil = (0.25 + a[..., 1] * f[..., 2] * 1.5)[..., None] * (hue[0] * 0.55 + hue[2] * 0.45) * p['glow']
    seen = smooth(0.045, 0.16, d[..., 2])           # 지평선에서는 한없이 멀어지므로 푼다
    seen = seen * (0.22 + 0.78 * smooth(0.16, 0.42, d[..., 2]))   # 먼 커튼은 눌러 가까운 큰 띠가 주인공이 되게
    return (out * p['power'] * 20 / steps + veil) * seen[..., None]


def moon_disc(d, where, deg, phase, tint=(1, 0.97, 0.90)):
    """달. phase 0 그믐 · 0.25 상현 · 0.5 보름 · 0.75 하현. 돌려주는 값: 색, 덮는 정도, 빛 받는 정도."""
    D, N = load('T_Sky_Moon_D'), load('T_Sky_Moon_N')
    right = norm(np.cross([0, 0, 1], where)).astype(F)        # 언리얼 축(x 앞 · y 오른쪽)에서 화면 오른쪽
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
    # 굴곡 노멀만 쓰면 그늘 쪽 분화구가 홀로 빛난다 — 공 전체의 방향을 곱한다
    ball = np.dstack([x * 1.02, y * 1.02, np.sqrt(np.clip(1 - (x * x + y * y) * 1.04, 0, 1))]).astype(F)
    lit = smooth(-0.02, 0.42, n @ light) * smooth(-0.08, 0.16, ball @ light)
    cover = col[..., 3] * inside
    return col[..., :3] * np.array(tint, F) * (lit + 0.012)[..., None], cover, lit


MOON_HUE, RED_HUE = (1.0, 0.92, 0.74), (0.85, 0.20, 0.07)


# 확정 값(cd/m²). sky 는 미리보기 바탕 — 게임에서는 엔진 하늘빛이 대신한다. 오로라 밤에는 NIGHT2 로 바꾼다(Q416)
SKY = dict(sky=(0.0014, 0.0022, 0.0052), star=0.45, bright=0.60, milky=0.24, moonL=0.20, halo=0.90)
NIGHT2 = dict(star=0.24, bright=0.40, milky=0.006)
AURORA = dict(power=0.30, tall=2.2, fall=2.8, scale=0.085, x=0.30, y=0.20, glow=0.010,
              hues=((0.04, 1.0, 0.36), (0.03, 0.78, 0.80), (0.38, 0.20, 1.0), (1.0, 0.20, 0.62)))


def fog_through(sin_el, density=0.032, falloff=0.16, cap=0.85):
    """높이 안개를 하늘 끝까지 지날 때 남는 빛의 몫(HeightFogCommon.ush 의 선적분, 카메라 = 안개 높이)."""
    t = 2.0 ** (-(density / falloff) / np.maximum(sin_el, 1e-3))
    return np.maximum(t, 1 - cap)


def tonemap(x):
    x = np.maximum(x * EXPOSURE, 0) * 0.6
    y = np.clip(x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14), 0, 1)
    return np.where(y <= 0.0031308, y * 12.92, 1.055 * np.maximum(y, 1e-8) ** (1 / 2.4) - 0.055)


def render(w=960, h=540, phi=90, yaw=275, pitch=30, aur=False, moons=(), galaxy='T_Sky_MilkyWay', over=None, t=0.0, ss=2):
    """phi = 밤의 진행. moons = (각지름, 방향, 모양, 색, 달무리 몫) 들."""
    m = {**SKY, **(NIGHT2 if aur else {}), **(over or {})}
    d = camera(w * ss, h * ss, pitch=pitch, yaw=yaw)
    q, lon, colat = game_frame(d, phi)
    milky = load(galaxy)
    st = star_tile(q, load('T_Sky_StarTile'))
    mw = sample(np.dstack([lin(milky[..., :3]), milky[..., 3]]), lon, colat, False)
    warm = st[..., 1:2]
    tint = np.array([0.62, 0.78, 1.0], F) * (1 - warm) + np.array([0.95, 0.93, 1.0], F) * warm
    # 은하수는 별 가루를 곱해 알갱이로 보인다. 은하수 안에서는 작은 별도 더 밝다
    gal = mw[..., :3] * (1 - POWDER + POWDER * st[..., 2:3] / POWDER_MEAN)
    haze = mw[..., :3] * m['milky']
    # 큰 별 색: 채널이 없어 자리로 정한다(몇 도마다 푸름 ↔ 연보라 흰색)
    k = smooth(-0.35, 0.35, np.sin(lon * 151) * np.sin(colat * 83))[..., None]
    big = np.array([0.36, 0.60, 1.0], F) * (1 - k) + np.array([0.80, 0.76, 1.0], F) * k
    out = tint * st[..., 0:1] * m['star'] * (1 + 1.5 * mw[..., :3].mean(-1, keepdims=True)) + big * mw[..., 3:4] * m['bright'] + gal * m['milky']
    for deg, at, ph, hue, glare in moons:
        where = norm(at)
        c, cover, lit = moon_disc(d, where, deg, ph, hue)
        # 그늘 쪽은 별만 가리고 은하수의 부드러운 빛은 남긴다 — 안 그러면 하늘보다 검은 테두리가 생긴다
        out = out * (1 - cover)[..., None] + c * (cover * m['moonL'])[..., None] + haze * (cover * (1 - lit) * 0.8)[..., None]
        ang = np.degrees(np.arccos(np.clip(d @ where, -1, 1))) / deg
        glow = np.exp(-np.maximum(ang - 0.5, 0) * 2.6) * 0.020 + 0.004 * np.exp(-ang * 0.7)
        full = 0.5 - 0.5 * np.cos(ph * 2 * np.pi)
        out = out + np.array([0.75, 0.86, 1.0] if hue is MOON_HUE else hue, F) * (glow * m['halo'] * glare * full * (1 - cover))[..., None]
    out = out + np.array(m['sky'], F) * (1 + 1.3 * np.exp(-np.maximum(d[..., 2:3], 0) * 4))
    if aur:
        out = out + aurora(d, load('T_Sky_Aurora'), load('T_Sky_AuroraFlow'), t, AURORA)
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
    bad += moons_check() + aurora_check()
    print('실패', bad)
    return bad


def put_moon(img, cx, cy, px, phase=0.5, tint=(1.0, 0.95, 0.82), halo=1.0, dark=0.0015):
    """그림 위에 우리 달을 얹는다(px = 지름). 그림이 이미 화면 색이라 밝기만 맞춘다."""
    ss = 4
    n = max(int(px * ss), 8)
    D = np.asarray(Image.open(os.path.join(TEX, 'T_Sky_Moon_D.png')).resize((n, n), Image.BOX)).astype(F) / 255
    N = np.asarray(Image.open(os.path.join(TEX, 'T_Sky_Moon_N.png')).resize((n, n), Image.BOX)).astype(F) / 127.5 - 1
    a = phase * 2 * np.pi
    light = np.array([np.sin(a), 0, -np.cos(a)], F)
    g = (((np.arange(n) + 0.5) / n * 2 - 1) * 1.02).astype(F)
    gx, gy = np.meshgrid(g, -g)
    ball = np.dstack([gx, gy, np.sqrt(np.clip(1 - gx * gx - gy * gy, 0, 1))])
    lit = smooth(-0.02, 0.42, N @ light) * smooth(-0.08, 0.16, ball @ light)
    disc = np.dstack([np.clip(lin(D[..., :3]) * 1.35 * np.array(tint, F) * (lit + dark)[..., None], 0, 1) ** (1 / 2.2), D[..., 3]])
    disc = Image.fromarray((disc * 255).astype(np.uint8), 'RGBA').resize((max(round(px), 2),) * 2, Image.LANCZOS)
    arr = np.asarray(img).astype(F) / 255
    h, w = arr.shape[:2]
    Y, X = np.mgrid[0:h, 0:w]
    r = np.hypot(X - cx, Y - cy) / (px / 2)
    full = 0.5 - 0.5 * np.cos(phase * 2 * np.pi)
    size = min(px / 60, 2.5) ** 0.5
    glow = (0.30 * np.exp(-np.maximum(r - 1, 0) * 1.9) + 0.10 * np.exp(-np.maximum(r - 1, 0) * 0.55)) * halo * full * size
    arr = 1 - (1 - arr) * (1 - np.clip(glow, 0, 0.6)[..., None] * np.array([0.55, 0.66, 0.85], F))
    # 달 앞에도 하늘(대기)이 있다 — 그늘 쪽은 검은 원판이 아니라 별만 가려진 하늘색으로 묻힌다
    x0, y0, n = round(cx - px / 2), round(cy - px / 2), disc.size[0]
    d = np.asarray(disc).astype(F) / 255
    here = arr[y0:y0 + n, x0:x0 + n]
    air = np.median(here.reshape(-1, 3), 0) * 0.92
    a = d[..., 3:4]
    arr[y0:y0 + n, x0:x0 + n] = here * (1 - a) + a * (1 - (1 - air) * (1 - d[..., :3]))
    return Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))


def grid(cells, cols, gap=10):
    w, h = cells[0].size
    rows = -(-len(cells) // cols)
    out = Image.new('RGB', (cols * w + (cols - 1) * gap, rows * h + (rows - 1) * gap), (255, 255, 255))
    for i, c in enumerate(cells):
        out.paste(c, ((i % cols) * (w + gap), (i // cols) * (h + gap)))
    return out


def sheet():
    """텍스처 한눈에."""
    def tex(n, size, ch=None, gain=1.0):
        im = Image.open(os.path.join(TEX, n + '.png'))
        if n == 'T_Sky_Moon_D':
            bg = Image.new('RGB', im.size)
            bg.paste(im.convert('RGB'), mask=im.getchannel('A'))
            im = bg
        im = im.getchannel(ch).convert('RGB') if ch else im.convert('RGB')
        a = np.clip(np.asarray(im.resize(size, Image.LANCZOS)).astype(F) * gain, 0, 255).astype(np.uint8)
        return Image.fromarray(a)
    out = Image.new('RGB', (1640, 1246), (255, 255, 255))
    out.paste(label(tex('T_Sky_MilkyWay', (1640, 820), gain=1.35), '은하수'), (0, 0))
    star = Image.open(os.path.join(TEX, 'T_Sky_StarTile.png')).getchannel('R').crop((0, 0, 808, 808)).convert('RGB').resize((404, 404), Image.LANCZOS)
    star = Image.fromarray(np.clip(np.asarray(star).astype(F) * 2, 0, 255).astype(np.uint8))
    for i, (im, t) in enumerate(((star, '별 밭'), (tex('T_Sky_Moon_D', (404, 404)), '달'), (tex('T_Sky_Aurora', (404, 404)), '오로라 커튼 자리'), (tex('T_Sky_AuroraFlow', (404, 404)), '오로라 흐름'))):
        out.paste(label(im, t), (i * 412, 836))
    jpg(out, 'tex-sheet')


# ---------------------------------------------------------------- 둘째 달 궤도 · 답을 받은 뒤의 그림

def orbit(phi, tilt):
    """밤의 진행(0° 해넘이 ~ 180° 해돋이)에 따른 달 방향. AGrimSkyController 의 해 궤도를 뒤집은 것."""
    t, p = np.radians(tilt), np.radians(phi)
    return np.array([np.sin(t) * np.sin(p), np.cos(p), np.cos(t) * np.sin(p)])


def first_moon(phi):
    v = orbit(phi, 25)
    lo = np.sin(np.radians(30))
    if v[2] >= lo:
        return v
    h = v * [1, 1, 0] / np.hypot(v[0], v[1])
    return h * np.sqrt(1 - lo * lo) + [0, 0, lo]


def second_moon(day, phi):
    """첫째 달을 23 ~ 47° 뒤에서 따라오는 더 기운 길. 빛은 내지 않는다."""
    return orbit(phi - (35 + 12 * np.sin(2 * np.pi * day / 11)), 40)


def phases(day):
    return (day / 8) % 1.0, (day / 5 + 0.1) % 1.0


def aurora_night(night, chance):
    """그 밤에 오로라가 뜨나. 황금비로 고르게 흩어져 오래 안 뜨는 일이 없고, 확률이 낮은 곳에 뜬 밤에는 높은 곳에도 뜬다."""
    return (night * 0.6180339887 + 0.80) % 1.0 < chance


def aurora_check():
    ok = True
    for where, chance, least in (('북부 고지', 1 / 3, 3), ('다른 곳', 1 / 5, 5)):
        a = [n for n in range(1, 1001) if aurora_night(n, chance)]
        gap = max(np.diff(a))
        ok &= abs(1000 / len(a) - least) < 0.1 and gap <= 8
        print(f'{"통과" if ok else "실패"}  오로라 {where}: 평균 {1000 / len(a):.2f} 밤에 한 번 · 가장 오래 쉼 {gap} 밤 · 처음 {a[:6]}')
    return not ok


def moons_check():
    sep, up, n = 999, 0, 0
    for day in range(440):
        for phi in range(2, 180, 4):
            a, b = first_moon(phi), second_moon(day, phi)
            n += 1
            if b[2] > 0:
                up += 1
                sep = min(sep, np.degrees(np.arccos(np.clip(a @ b, -1, 1))))
    both = [d for d in range(120) if all(abs(p - 0.5) < 1e-6 for p in phases(d))]
    ok = sep > 10 and len(both) == 3
    print(f'{"통과" if ok else "실패"}  달 둘: 가장 가까울 때 {sep:.1f}° · 둘째 달이 떠 있는 밤 시간 {up / n:.0%} · 함께 보름인 밤 {both}')
    return not ok


def sky_moons(night, phi):
    p1, p2 = phases(night)
    return [(2.1, first_moon(phi), p1, MOON_HUE, 1.0), (1.4, second_moon(night, phi), p2, RED_HUE, 0.5)]


def two_moons():
    """8 달 둘의 열 밤."""
    W, H, deg = 340, 300, 7.0
    nights = []
    for night in range(1, 11):
        im = Image.new('RGB', (W, H), (9, 13, 32))
        a, b = first_moon(90), second_moon(night, 90)
        r = norm(np.cross(a, [0, 0, 1]))
        u = np.cross(r, a)
        p1, p2 = phases(night)
        cx, cy = 235, 150
        im = put_moon(im, cx, cy, 2.1 * deg * 4, p1)
        im = put_moon(im, cx - abs(np.degrees(b @ r)) * deg * 0.55, cy - np.degrees(b @ u) * deg * 0.55, 1.4 * deg * 4, p2, (0.80, 0.20, 0.08), 0.3)
        nights.append(label(im, f'{night} 번째 밤', 20))
    jpg(grid(nights, 5), '8-two-moons', 88)


def blue():
    """9 푸른색 + 보라색 은하수 세 안(art/sky/raw/ 의 look: 텍스처가 있어야 한다)."""
    look = dict(phi=118, yaw=275)
    cells = [label(render(**look, galaxy='../raw/T_Sky_MilkyWay_' + g), t, 28) for g, t in (
        ('gold', '버린 금빛'), ('blue', '가 — 푸른빛 위주'), ('nebula', '나 — 보랏빛 구름이 뚜렷'), ('both', '다 — 푸른빛과 보랏빛 반반'))]
    c = Image.open(os.path.join(HERE, '..', 'sky', 'raw', 'mood-b.png')).convert('RGB').resize((1536, 1024), Image.LANCZOS).crop((0, 0, 1536, 864))
    cells.insert(1, label(c.resize((960, 540), Image.LANCZOS), '처음 고른 콘셉트 그림(금빛)', 28))
    cells.append(label(render(phi=60, yaw=0, pitch=28, aur=True), '오로라가 뜬 밤 — 세 안 모두 이렇게', 28))
    jpg(grid(cells, 2), '9-milkyway-blue', 86)


def nights():
    """10 여느 밤과 오로라 밤 · 11 하룻밤."""
    n = 3
    jpg(grid([label(render(1400, 788, phi=p, yaw=y, pitch=28, aur=a, moons=sky_moons(n, p)), t, 34) for p, y, a, t in (
        (118, 275, False, '여느 밤 — 은하수가 주인공'), (60, 0, True, '오로라가 뜬 밤 — 오로라만 화려하게'))], 1), '10-aurora-night', 86)
    jpg(grid([label(render(phi=p, yaw=y, pitch=27, moons=sky_moons(n, p)), t, 28) for p, y, t in (
        (25, 45, '초저녁 · 북동쪽'), (70, 60, '밤 · 동쪽'), (118, 275, '한밤이 지나서 · 서쪽'), (152, 265, '새벽 · 서쪽'))], 2), '11-night-course', 86)


if __name__ == '__main__':
    args = sys.argv[1:] or ['check']
    if 'check' in args:
        sys.exit(1 if check() else 0)
    for name, make in dict(sheet=sheet, moons=two_moons, blue=blue, nights=nights).items():
        if name in args:
            make()
