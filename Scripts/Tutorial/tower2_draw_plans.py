# 마법탑 2판 평면도 · 단면도 그림(문서용) — 자료는 tower2_plan.py 하나.
#   python Scripts/Tutorial/tower2_draw_plans.py  → docs/public/art/tower2/plan-<층>.png · section.png · plans.png(모아 보기)
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tower2_plan as P  # noqa: E402

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "docs", "public", "art", "tower2")
S = 26            # px / m
W = H = int(2 * 22 * S)
C = W // 2
BG = (247, 244, 236)
INK = (40, 38, 46)
COL = {
    "F1": (236, 214, 170), "F2": (200, 220, 236), "F3": (206, 232, 196), "F4": (238, 210, 222), "F5": (222, 212, 240), "F6": (240, 226, 200), "UP1": (226, 226, 214), "UP2": (226, 226, 214), "OBS": (210, 228, 236),
}


def font(size):
    for f in ("C:/Windows/Fonts/malgunbd.ttf", "C:/Windows/Fonts/malgun.ttf"):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def xy(r, a_deg):
    a = math.radians(a_deg)
    return (C + r * math.cos(a) * S, C - r * math.sin(a) * S)


def sector(d, r0, r1, a0, a1, fill, outline=INK, width=2):
    pts = [xy(r1, a0 + (a1 - a0) * i / 48) for i in range(49)] + [xy(r0, a1 - (a1 - a0) * i / 48) for i in range(49)]
    d.polygon(pts, fill=fill, outline=outline)
    d.line(pts + [pts[0]], fill=outline, width=width)


def ring(d, r, color=INK, width=3):
    d.ellipse([C - r * S, C - r * S, C + r * S, C + r * S], outline=color, width=width)


def draw_floor(fid):
    im = Image.new("RGB", (W, H + 70), BG)
    d = ImageDraw.Draw(im)
    z = P.FLOOR_Z[fid]
    ro, ri = P.r_out(z + 1), P.r_in(z + 1)
    f_title, f_room, f_small = font(30), font(17), font(14)
    name = next(f[3] for f in P.FLOORS if f[0] == fid)
    d.text((20, H + 14), f"{name}   바닥 {z:g} m · 층고 {P.FLOOR_H[fid]:g} m · 바깥 지름 {2 * ro:.1f} m", font=f_title, fill=INK)
    # 바깥벽
    d.ellipse([C - ro * S, C - ro * S, C + ro * S, C + ro * S], fill=(150, 140, 128))
    d.ellipse([C - ri * S, C - ri * S, C + ri * S, C + ri * S], fill=(255, 252, 246))
    if fid == "UP1":
        d.ellipse([C - P.TERRACE_R * S, C - P.TERRACE_R * S, C + P.TERRACE_R * S, C + P.TERRACE_R * S], outline=(90, 90, 120), width=4)
        d.text(xy((P.TERRACE_R + P.R_UPPER) / 2, 60), "옥상 테라스", font=f_room, fill=INK)
        for a in P.TERRACE_DOORS:
            d.line([xy(P.R_UPPER - 0.8, a), xy(P.R_UPPER + 0.3, a)], fill=(40, 110, 60), width=9)
    if fid == "OBS":
        ring(d, P.OBS_BALCONY_R, (90, 90, 120), 3)
        d.ellipse([C - P.OBS_BALCONY_R * S, C - P.OBS_BALCONY_R * S, C + P.OBS_BALCONY_R * S, C + P.OBS_BALCONY_R * S], outline=(90, 90, 120), width=3)
        d.ellipse([C - P.OBS_GLASS_R * S, C - P.OBS_GLASS_R * S, C + P.OBS_GLASS_R * S, C + P.OBS_GLASS_R * S], fill=COL["OBS"], outline=(60, 120, 170), width=5)
        d.ellipse([C - 3 * S, C - 3 * S, C + 3 * S, C + 3 * S], fill=(190, 225, 245), outline=(60, 120, 170), width=3)
        d.text((C - 60, C - 4 * S - 40), "관측실", font=f_title, fill=INK)
        d.text((C - 70, C + 3.3 * S), "유리 천창(아래 아트리움)", font=f_small, fill=INK)
        d.text(xy(14.4, 60), "고리 발코니", font=f_small, fill=INK)
    # 방
    for r in [r for r in P.ROOMS if r["floor"] == fid]:
        sector(d, P.GALLERY_R + P.INNER_T / 2, ri, r["a0"], r["a1"], COL[fid])
        mid = (r["a0"] + r["a1"]) / 2
        tx, ty = xy((P.GALLERY_R + ri) / 2, mid)
        label = r["ko"]
        tw = d.textlength(label, font=f_room)
        d.text((tx - tw / 2, ty - 12), label, font=f_room, fill=INK)
        if r.get("combat"):
            d.text((tx - 28, ty + 8), "전투 가능", font=f_small, fill=(170, 40, 40))
        # 회랑 문(대홀 창가는 큰 아치 — 고리벽이 방 폭의 85 % 트임)
        if r.get("hall"):
            a, half = mid, (r["a1"] - r["a0"]) / 2 * 0.85
        else:
            a = r["door"]["at"]
            half = math.degrees(r["door"]["w"] / 2 / P.GALLERY_R)
        d.line([xy(P.GALLERY_R, a - half + i * half / 4) for i in range(9)], fill=(255, 252, 246), width=9)
        # 창 · 발코니
        for wa in r.get("windows", []):
            d.line([xy(ri, wa - 2.0), xy(ro, wa - 2.0)], fill=(90, 160, 220), width=4)
            d.line([xy(ri, wa + 2.0), xy(ro, wa + 2.0)], fill=(90, 160, 220), width=4)
        b = r.get("balcony")
        if b is not None:
            bx, by = xy(ro + 1.1, b)
            d.ellipse([bx - 1.2 * S, by - 1.2 * S, bx + 1.2 * S, by + 1.2 * S], outline=(40, 110, 60), width=4)
            d.text((bx - 18, by - 9), "발코니", font=f_small, fill=(40, 110, 60))
        for la in r.get("links", []):
            d.line([xy(P.GALLERY_R + 2.5, la), xy(P.GALLERY_R + 4.1, la)], fill=(200, 90, 30), width=7)
    # 회랑 · 아트리움
    if fid != "OBS":
        ring(d, P.GALLERY_R, INK, 3)
        if fid == "F1":
            d.ellipse([C - P.GALLERY_R * S, C - P.GALLERY_R * S, C + P.GALLERY_R * S, C + P.GALLERY_R * S], fill=(242, 232, 210), outline=INK, width=3)
            d.ellipse([C - 3 * S, C - 3 * S, C + 3 * S, C + 3 * S], outline=(184, 140, 60), width=4)
            d.text((C - 40, C - 10), "대홀", font=f_title, fill=INK)
            d.text((C - 44, C + 26), "룬 원 · 스승", font=f_small, fill=INK)
        else:
            d.ellipse([C - P.ATRIUM_R * S, C - P.ATRIUM_R * S, C + P.ATRIUM_R * S, C + P.ATRIUM_R * S], fill=(205, 205, 212), outline=INK, width=3)
            d.text((C - 70, C - 10), "아트리움(뚫림)", font=f_room, fill=INK)
            d.text(xy(7.5, 200), "회랑", font=f_small, fill=INK)
    # 계단
    for lo, hi, a0, a1, z0, z1 in P.stair_flights():
        if fid in (lo, hi) or (P.FLOOR_Z[lo] < z < P.FLOOR_Z[hi]):
            col = (190, 120, 40) if fid == lo else (120, 120, 120)
            sector(d, P.STAIR_R0, P.STAIR_R1, a0 if fid == lo else a1 - 60, a1 if fid == hi else a0 + 60, (236, 200, 150) if fid == lo else (220, 220, 220), outline=col, width=2)
            if fid == lo:
                d.text(xy(5.7, a0 + 8), "↑", font=f_room, fill=(150, 80, 20))
    # 정문 · 현관
    if fid == "F1":
        d.rectangle([C + (ro - 0.3) * S, C - 3.6 * S, C + (ro + 4.6) * S, C + 3.6 * S], outline=INK, width=3, fill=(220, 210, 190))
        d.text((C + (ro + 0.6) * S, C - 12), "현관", font=f_room, fill=INK)
        d.text((C + (ro + 0.2) * S, C + 3.8 * S), "정문(동) → 앞마당", font=f_small, fill=INK)
    if fid == "F4":                        # 첫 스폰(Q230): 방마다 PlayerStart — 1 = 내 방
        for tag, x_cm, y_cm, _, _ in P.SPAWNS:
            tx, ty = C + x_cm / 100 * S, C - y_cm / 100 * S
            first = tag.endswith("1")
            d.polygon([(tx, ty - 10), (tx - 8, ty + 6), (tx + 8, ty + 6)], fill=(200, 40, 40) if first else (230, 140, 130))
            if first:
                d.text((tx + 10, ty - 8), "첫 스폰(내 방)", font=f_small, fill=(200, 40, 40))
    if fid.startswith("UP") or fid == "OBS":
        tx, ty = xy(P.TURRET["r"], P.TURRET["angle"])
        if True:
            d.ellipse([tx - P.TURRET["radius"] * S, ty - P.TURRET["radius"] * S, tx + P.TURRET["radius"] * S, ty + P.TURRET["radius"] * S], outline=(80, 80, 140), width=3)
            d.text((tx - 16, ty - 8), "망루", font=f_small, fill=(80, 80, 140))
    # 나침반 · 축척
    d.text((W - 90, 20), "북 ↑", font=f_room, fill=INK)
    d.line([(30, 40), (30 + 5 * S, 40)], fill=INK, width=4)
    d.text((30, 46), "5 m", font=f_small, fill=INK)
    return im


def draw_section():
    w, h = 1200, 1320
    im = Image.new("RGB", (w, h), BG)
    d = ImageDraw.Draw(im)
    s = 17
    cx, gz = w // 2, h - 90
    f = font(16)

    def p(x, z):
        return (cx + x * s, gz - z * s)

    def rect(a, b, **kw):
        d.rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])], **kw)
    # 바깥벽
    for side in (-1, 1):
        zs = []
        zb = 0.0
        for top, r in P.STEPS + [(P.FLOOR_Z["OBS"], P.R_UPPER)]:
            zs += [(zb, r), (top, r)]
            zb = top
        pts = [p(side * r, z) for z, r in zs] + [p(side * (r - P.wall_t(z - 0.01 if z > 0 else 0.0)), z) for z, r in reversed(zs)]
        d.polygon(pts, fill=(150, 140, 128))
    for fid, z, hh, name in P.FLOORS:
        ri = P.r_in(z + 0.5)
        if fid == "OBS":
            rect(p(-P.OBS_BALCONY_R, z), p(P.OBS_BALCONY_R, z - P.SLAB_T), fill=(120, 100, 80))
            d.line([p(-P.OBS_GLASS_R, z), p(-P.OBS_GLASS_R, z + 5)], fill=(60, 120, 170), width=5)
            d.line([p(P.OBS_GLASS_R, z), p(P.OBS_GLASS_R, z + 5)], fill=(60, 120, 170), width=5)
            d.polygon([p(-P.OBS_GLASS_R - 1, P.ROOF_Z), p(P.OBS_GLASS_R + 1, P.ROOF_Z), p(P.OBS_GLASS_R, P.ROOF_Z - 0.6), p(-P.OBS_GLASS_R, P.ROOF_Z - 0.6)], fill=(60, 70, 130))
            d.ellipse([p(-5, P.ROOF_Z + 10), p(5, P.ROOF_Z)], outline=(184, 140, 60), width=4)
            d.text(p(5.5, P.ROOF_Z + 5), "혼천의", font=f, fill=INK)
        elif fid == "F1":
            rect(p(-ri, 0), p(ri, -0.4), fill=(120, 100, 80))
        else:
            for side in (-1, 1):
                rect(p(side * P.ATRIUM_R, z), p(side * ri, z - P.SLAB_T), fill=(120, 100, 80))
            for side in (-1, 1):
                d.line([p(side * P.GALLERY_R, z), p(side * P.GALLERY_R, z + hh - 0.4)], fill=(110, 100, 90), width=5)
        d.text(p(P.r_out(z) + 1.0, z + 0.3), f"{name}  {z:g} m", font=f, fill=INK)
    t = P.TURRET
    rect(p(-t["r"] - t["radius"], t["z0"]), p(-t["r"] + t["radius"], t["z1"]), outline=(80, 80, 140), width=3)
    d.polygon([p(-t["r"] - t["radius"] - 0.5, t["z1"]), p(-t["r"] + t["radius"] + 0.5, t["z1"]), p(-t["r"], t["z1"] + t["cone"])], fill=(60, 70, 130))
    d.text(p(-t["r"] - 2, t["z1"] + t["cone"] + 1.5), "망루", font=f, fill=INK)
    for lo, hi, a0, a1, z0, z1 in P.stair_flights():
        n = 24
        pts = []
        for i in range(n + 1):
            a = math.radians(a0 + (a1 - a0) * i / n)
            pts.append(p(5.7 * math.cos(a), z0 + (z1 - z0) * i / n))
        d.line(pts, fill=(190, 120, 40), width=4)
    d.text(p(-4.5, 1.2), "나선 대계단(아트리움 가장자리)", font=f, fill=(150, 80, 20))
    d.line([p(-22, 0), p(22, 0)], fill=(80, 120, 60), width=4)
    d.text((20, h - 40), f"단면(동서) — 아트리움이 1층 바닥에서 관측층 바닥({P.FLOOR_Z['OBS']:g} m)까지 뚫려 층마다 회랑이 내려다본다 · 두 층마다 단이 들어가고 6층 위는 옥상 테라스 + 윗탑", font=font(18), fill=INK)
    return im


def main():
    os.makedirs(OUT, exist_ok=True)
    tiles = []
    for fid, *_ in P.FLOORS:
        im = draw_floor(fid)
        im.save(os.path.join(OUT, f"plan-{fid}.png"))
        tiles.append(im.resize((im.width // 2, im.height // 2), Image.LANCZOS))
    sec = draw_section()
    sec.save(os.path.join(OUT, "section.png"))
    tw, th = tiles[0].size
    sheet = Image.new("RGB", (tw * 5, th * 2), BG)
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 5) * tw, (i // 5) * th))
    sheet.save(os.path.join(OUT, "plans.png"))
    print("저장", OUT)


if __name__ == "__main__":
    main()
