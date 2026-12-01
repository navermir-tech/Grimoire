"""마법탑 곶 → 바닷가 걸어서 오가는 길 검사(Q351 답 「바닷가로 내려갈 수 있는 길이 있어야해」).

지형 스냅숏(맵을 건드리지 않고 생성기만 돌림)을 읽는다:
  $env:GRIM_SNAP_LABEL = "beachpath"; UnrealEditor-Cmd … -run=pythonscript -script=Scripts/Terrain/terrain_snapshot.py -nullrhi
  python -X utf8 art/tower-redesign/beach_path.py [라벨]
→ 표준 출력에 경사 한도별로 탑 평지에서 바닷가에 닿는지 · 가장 완만한 길 · 방위별 곧은 비탈 경사,
  docs/public/art/tower-redesign/beach-path.jpg(경사 지도 · 걸어서 닿는 곳 · 길)

바닷가 = 해수면(0 m) 위 0 ~ 2 m 땅이 바다(0 m 아래)와 맞닿은 칸, 탑 남쪽 반(v < 탑).
걷기 = 맞닿은 칸 경사 ≤ 한도(또는 턱 ≤ 45 cm) — Scripts/Terrain/terrain_stats.py 의 reach() 와 같은 규칙.
캐릭터 한도 = WalkableFloorZ 0.71 = 44.76°. 큰길 설계 경사 = 10°(PathGradeDeg), 검사 상한 15°.
"""
import heapq
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Terrain"))
import terrain_stats as ts  # noqa: E402

TOWER = (1000, 380)
U0, U1, V0, V1 = 620, 1480, 120, 640       # 볼 구역(지도 m)
STEP = 0.45
FONT = "C:/Windows/Fonts/malgun.ttf"


def beach_mask(h):
    land = h > 0.0
    low = land & (h < 2.0)
    sea = h <= 0.0
    near_sea = np.zeros_like(sea)
    near_sea[1:, :] |= sea[:-1, :]
    near_sea[:-1, :] |= sea[1:, :]
    near_sea[:, 1:] |= sea[:, :-1]
    near_sea[:, :-1] |= sea[:, 1:]
    m = low & near_sea
    m[TOWER[1]:, :] = False          # 탑 남쪽 반만(큰 강 · 북쪽 물가 빼기)
    return m


def gentlest_path(h, start, goals):
    """가장 큰 한 칸 경사를 가장 작게(같으면 짧게) — 병목 다익스트라. 반환: 경로 [(v, u)], 최대 경사(°)"""
    rows, cols = h.shape
    sv, su = start
    best = {}
    heap = [(0.0, 0.0, sv, su, None)]
    parent = {}
    dirs = [(dv, du, math.hypot(dv, du)) for dv in (-1, 0, 1) for du in (-1, 0, 1) if dv or du]
    while heap:
        mx, dist, v, u, par = heapq.heappop(heap)
        if (v, u) in best:
            continue
        best[(v, u)] = (mx, dist)
        parent[(v, u)] = par
        if goals[v, u]:
            path = [(v, u)]
            while parent[path[-1]] is not None:
                path.append(parent[path[-1]])
            return path[::-1], mx, dist
        for dv, du, d in dirs:
            tv, tu = v + dv, u + du
            if not (V0 <= tv < V1 and U0 <= tu < U1) or (tv, tu) in best or h[tv, tu] <= 0.0:
                continue
            dz = abs(h[tv, tu] - h[v, u])
            deg = 0.0 if dz <= STEP and dz / d < 0.2 else math.degrees(math.atan(dz / d))
            heapq.heappush(heap, (max(mx, deg), dist + d, tv, tu, (v, u)))
    return None, None, None


def main():
    label = sys.argv[1] if len(sys.argv) > 1 else "beachpath"
    meta, raw, h = ts.load(label)
    print(f"높이 지도 {h.shape}, 탑 자리 높이 {h[TOWER[1], TOWER[0]]:.1f} m")
    beach = beach_mask(h)
    print(f"남쪽 바닷가 칸 {int(beach.sum())}")
    # 방위별 곧은 비탈(탑 평지 45 m 가장자리에서 바다까지)
    print("\n| 방위 | 바다까지 | 가장 가파른 1 m | 평균 경사 |\n|---|---|---|---|")
    for b in range(120, 271, 15):
        prof = []
        for d in range(0, 400):
            u = TOWER[0] + d * math.sin(math.radians(b))
            v = TOWER[1] + d * math.cos(math.radians(b))
            z = ts.bilinear(h, u, v)
            prof.append(z)
            if z <= 0:
                break
        dsea = len(prof) - 1
        steep = max(math.degrees(math.atan(abs(prof[i + 1] - prof[i]))) for i in range(45, len(prof) - 1)) if dsea > 46 else float("nan")
        avg = math.degrees(math.atan((prof[45] - prof[-1]) / max(1, dsea - 45)))
        print(f"| {b}° | {dsea} m | {steep:.0f}° | {avg:.0f}° |")
    # 캐릭터 한도로 걸어서 닿는가(번짐) — 낮은 한도는 한 칸 턱 45 cm 규칙(≈ 24°)에 가려 의미가 없어 방향별 병목 길로 잰다
    sub = h.copy()
    sub[:V0, :] = -99
    sub[V1:, :] = -99
    sub[:, :U0] = -99
    sub[:, U1:] = -99
    reached44 = ts.reach(np.where(sub > 0, sub, 1e6), TOWER[1], TOWER[0])
    inside = np.zeros_like(beach)
    inside[V0:V1, U0:U1] = True
    print(f"\n캐릭터 한도 {ts.WALK_DEG:.1f}° 로 닿는 바닷가 칸(볼 구역 안): {int((reached44 & beach).sum())} / {int((beach & inside).sum())}")
    vv, uu = np.nonzero(beach)
    bear = (np.degrees(np.arctan2(uu - TOWER[0], vv - TOWER[1])) % 360)
    print("\n| 바닷가 쪽 | 끝 자리(u, v) | 걷는 길이 | 가장 가파른 10 m 평균 | 가장 가파른 칸 |\n|---|---|---|---|---|")
    for lo, hi, name in ((100, 150, "남동"), (150, 200, "남(곶 끝)"), (200, 240, "남서"), (240, 280, "서남서 · 서")):
        g = np.zeros_like(beach)
        sel = (bear >= lo) & (bear < hi)
        g[vv[sel], uu[sel]] = True
        pth, m, dd = gentlest_path(h, (TOWER[1], TOWER[0]), g)
        if not pth:
            print(f"| {name} {lo}~{hi}° | 없음 | | | |")
            continue
        zs = [h[v, u] for v, u in pth]
        seg, acc, last = [], 0.0, 0
        for i in range(1, len(pth)):
            acc += math.hypot(pth[i][0] - pth[i - 1][0], pth[i][1] - pth[i - 1][1])
            if acc >= 10 or i == len(pth) - 1:
                seg.append(math.degrees(math.atan(abs(zs[i] - zs[last]) / max(acc, 1e-6))))
                acc, last = 0.0, i
        cell = max(math.degrees(math.atan(abs(zs[i + 1] - zs[i]) / math.hypot(pth[i + 1][0] - pth[i][0], pth[i + 1][1] - pth[i][1]))) for i in range(len(pth) - 1))
        print(f"| {name} {lo}~{hi}° | ({pth[-1][1]}, {pth[-1][0]}) | {dd:.0f} m | {max(seg):.1f}° | {cell:.1f}° |")
    path, mx, dist = gentlest_path(h, (TOWER[1], TOWER[0]), beach)
    if path:
        ev, eu = path[-1]
        bear = math.degrees(math.atan2(eu - TOWER[0], ev - TOWER[1])) % 360
        print(f"\n가장 완만한 길: 끝 (u {eu}, v {ev}) 방위 {bear:.0f}°, 걷는 길이 {dist:.0f} m, 가장 가파른 칸 {mx:.1f}°")
        # 길 구간별 경사(10 m 평균)
        zs = [h[v, u] for v, u in path]
        segs = []
        acc = 0.0
        last = 0
        for i in range(1, len(path)):
            acc += math.hypot(path[i][0] - path[i - 1][0], path[i][1] - path[i - 1][1])
            if acc >= 10 or i == len(path) - 1:
                segs.append(math.degrees(math.atan(abs(zs[i] - zs[last]) / max(acc, 1e-6))))
                acc, last = 0.0, i
        print(f"10 m 평균 경사: 가장 가파른 {max(segs):.1f}°, 15° 넘는 구간 {sum(1 for x in segs if x > 15)} / {len(segs)}, 25° 넘는 구간 {sum(1 for x in segs if x > 25)}")
    # 그림
    sl = ts.slope_deg(h)[V0:V1, U0:U1]
    hh = h[V0:V1, U0:U1]
    rgb = np.zeros(sl.shape + (3,), dtype=np.uint8)
    rgb[...] = (120, 170, 110)
    rgb[sl > 15] = (200, 200, 110)
    rgb[sl > 25] = (230, 160, 70)
    rgb[sl > 35] = (220, 90, 50)
    rgb[sl > ts.WALK_DEG] = (150, 30, 30)
    rgb[hh <= 0] = (100, 150, 200)
    rgb[beach[V0:V1, U0:U1]] = (240, 225, 160)
    img = Image.fromarray(rgb[::-1].copy()).resize(((U1 - U0) * 2, (V1 - V0) * 2), Image.NEAREST)
    d = ImageDraw.Draw(img)
    px = lambda u, v: ((u - U0) * 2, (V1 - 1 - v) * 2)
    if reached44 is not None:
        edge = reached44[V0:V1, U0:U1]
        ys, xs = np.nonzero(edge ^ np.roll(edge, 1, axis=0) | edge ^ np.roll(edge, 1, axis=1))
        for y, x in zip(ys[::3], xs[::3]):
            X, Y = px(U0 + x, V0 + y)
            d.point((X, Y), fill=(40, 40, 160))
    if path:
        d.line([px(u, v) for v, u in path], fill=(170, 20, 160), width=5)
    tx, ty = px(*TOWER)
    d.ellipse([tx - 10, ty - 10, tx + 10, ty + 10], outline=(20, 20, 20), width=4)
    f = ImageFont.truetype(FONT, 22)
    d.rectangle([0, 0, img.width, 120], fill=(251, 248, 241))
    d.text((10, 6), "탑 곶 → 바닷가 걸어서 오가는 길(지금 지형 · 생성기 스냅숏, 위 = 북)", font=ImageFont.truetype(FONT, 24), fill=(43, 47, 58))
    leg = [((120, 170, 110), "≤15°"), ((200, 200, 110), "15~25°"), ((230, 160, 70), "25~35°"), ((220, 90, 50), "35~44.8°"),
           ((150, 30, 30), "못 걷는 경사"), ((240, 225, 160), "바닷가(0~2 m)"), ((100, 150, 200), "바다"), ((170, 20, 160), "가장 완만한 길")]
    for k, (c, t) in enumerate(leg):
        x = 10 + (k % 4) * 300
        y = 46 + (k // 4) * 34
        d.rectangle([x, y, x + 24, y + 22], fill=c)
        d.text((x + 32, y - 1), t, font=f, fill=(43, 47, 58))
    out = os.path.join(ROOT, "docs/public/art/tower-redesign/beach-path.jpg")
    img.convert("RGB").save(out, quality=86)
    print("wrote", os.path.basename(out), img.size)


if __name__ == "__main__":
    main()
