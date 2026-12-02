"""마법탑 2a 곡면 시험 조각(Q327 · docs/art/tower-redesign.md 「2a」) — 다 안(Q368 — 기단 Ø50) 곡률 · 큰 창: 약 12 m × 21 m, 반지름 25 m 곡면 한 장.
첫 · 둘째 판(반지름 19 · 창 4.2 m · 12 m 높이)은 커밋 8b7166ae · fbfb1bdd.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower3-stone-test stonetest

담는 것(아래 → 위):
- 밑동 비탈(z −1.5 ~ 0, 반지름 27 → 25 — 다 안 비탈 Ø54) — 큰 마름돌 겉켜(켜 0.75 m)
- 기단 겉켜(0 ~ 13.6 m) — 곡면 마름돌 겉켜 메시(켜 0.62 → 0.55), 대홀 큰 아치 창 하나(폭 7.5 · 1 ~ 12.6 m — 다 안)의 두 겹 테 · 받침돌 · 붙임 기둥 · 창턱 띠
- 층 띠(13.6 ~ 13.9 m — 기단 꼭대기) — 돌림띠 프로필 + 놋쇠 띠 룬
- 위(13.9 ~ 19.5 m — 타일 방식 시험) — 속이 꽉 찬 셸 한 면 + 원통 UV(타일 마름돌 재질 MI_GrimEnv_AshlarTile — 굽기 art/tools/blender_ashlar_tile.py), 세로 유리창 한 칸(1.1 × 2.6 m)의 문설주 · 이맛돌, 까치발 셋 켜 + 작은 발코니 받침
- 뒤에 닫힌 방(빛 샘 시험 — 안에 빛을 두면 유리창으로만 빛이 나와야 한다)
메시: SM_StoneTest_Ashlar(겉켜 · 테돌 — 돌 재질), SM_StoneTest_Shell(셸 — 아래는 겉켜 뒤에 숨고 위는 타일 재질), SM_StoneTest_Glass_Thin, SM_StoneTest_Room
"""
import math
import random

import bmesh
from mathutils import Matrix, Vector

from kit_common import Kit, cylinder
from kit_stone import PALETTE_BASE, PALETTE_BODY, PALETTE_DRESSED, STYLE, Surface, arch_ring, ashlar, block, course_heights, pick, string_course, UV_M, _uv_by_direction

ST, FR = STYLE["stone"], STYLE["frame"]          # tower_style.json — 돌 · 테돌 · 창살 값

R = 25.0                   # 다 안 기단 Ø50
SPAN = 12.0                # 둘레 길이(m) — 가운데 0, −6 ~ +6
WALL = 1.5
WIN = dict(s=-0.6, w=7.5, z0=1.0, spring=8.85)         # 대홀 큰 아치 창(다 안 — 폭 7.5 m, 1 ~ 12.6 m)
SLIT = dict(s=4.2, w=2.4, z0=15.2, z1=18.6)             # 몸 세로 유리창(다 안 몸 유리창 폭 2.4 m)
STRING_Z = 13.6            # 기단 꼭대기(14 m) 아래 층 띠
CORBEL = dict(s=-4.4, z=17.8)
TOP = 19.5
TILE_M = 10.0             # 위 몸 타일 한 장이 덮는 둘레(m) — MI_GrimEnv_AshlarTile UVScale 0.2(1 UV = 2 m)와 맞춘다
SEED = 20261202


def shell(kit, surf, s0, s1, z0, z1, d_out, d_in, holes, mat, u_scale=1.0):
    """곡면 셸 띠(겉 d_out · 속 d_in, 겉면에서 잰 거리) — 구멍(s0, s1, z0, z1) 은 비우고, 겉 · 속은 원통 UV(1 UV = 2 m), 구멍 옆면은 반지름 × 높이"""
    step = 0.25
    n = int(math.ceil((s1 - s0) / step))
    ss = sorted({round(s0 + (s1 - s0) * i / n, 5) for i in range(n + 1)} | {h for hh in holes for h in hh[:2] if s0 < h < s1})
    for a, b in zip(ss[:-1], ss[1:]):
        mid = (a + b) / 2
        iv = [(z0, z1)]
        for h0, h1, hz0, hz1 in holes:
            if h0 < mid < h1:
                nxt = []
                for p, q in iv:
                    if hz1 <= p or hz0 >= q:
                        nxt.append((p, q))
                        continue
                    if hz0 > p:
                        nxt.append((p, hz0))
                    if hz1 < q:
                        nxt.append((hz1, q))
                iv = nxt
        for za, zb in iv:
            bm = bmesh.new()
            uvl = bm.loops.layers.uv.new("UVMap")
            col = bm.loops.layers.color.new("Col")
            P = {}
            for kz, z in (("b", za), ("t", zb)):
                for ks, s in (("l", a), ("r", b)):
                    for kd, d in (("o", d_out), ("i", d_in)):
                        P[kz + ks + kd] = bm.verts.new(surf.point(s, z, d))
            quads = [("blo", "bro", "tro", "tlo"), ("bri", "bli", "tli", "tri"), ("blo", "bli", "bri", "bro"), ("tlo", "tro", "tri", "tli"),
                     ("blo", "tlo", "tli", "bli"), ("bro", "bri", "tri", "tro")]
            for q in quads:
                bm.faces.new([P[k] for k in q])
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            for f in bm.faces:
                nrm = f.normal
                o = surf.outward((a + b) / 2, (za + zb) / 2)
                for loop in f.loops:
                    p = loop.vert.co
                    rr = math.hypot(p.x, p.y)
                    if surf.flat:
                        s = p.x
                    else:                       # 조각 가운데 방위 둘레로 펴서(±π 이음에서 U 가 튀지 않게)
                        mid = (a + b) / 2 / surf.radius(p.z)
                        s = (mid + (math.atan2(-p.y, p.x) - mid + math.pi) % (2 * math.pi) - math.pi) * surf.radius(p.z)
                    s *= u_scale
                    if abs(nrm.dot(o)) > 0.7:
                        loop[uvl].uv = (s / UV_M, p.z / UV_M)
                    elif abs(nrm.z) > 0.7:
                        loop[uvl].uv = (s / UV_M, rr / UV_M)
                    else:
                        loop[uvl].uv = (rr / UV_M, p.z / UV_M)
                    loop[col] = (0.5, 0.5, 0.0, 1.0)
            kit.add(bm, mat=mat, keep_uv=True, raw_color=True)


def rune_glyph(kit, surf, s, z, rng, h=0.036, mat="RuneInlay"):
    """놋쇠 띠에 새긴 작은 룬(획 셋 — 줄기 + 가지 둘, 글자꼴은 돌마다 다르게). 첫 촬영의 네모는 흰 점처럼 튀어 오류로 보였다"""
    kind = rng.randrange(4)
    lines = [(0.0, -h / 2, 0.0, h / 2)]
    if kind == 0:
        lines += [(0.0, 0.0, 0.016, h / 2), (0.0, 0.0, -0.016, h / 2)]
    elif kind == 1:
        lines += [(0.0, h / 2, 0.016, h / 4), (0.0, 0.0, 0.016, -h / 4)]
    elif kind == 2:
        lines += [(-0.016, h / 4, 0.016, -h / 4), (-0.016, -h / 4, 0.016, h / 4)]
    else:
        lines += [(0.0, h / 4, 0.016, h / 2), (0.0, -h / 4, -0.016, -h / 2)]
    for a, b, c, d in lines:
        bar(kit, surf, s + a, z + b, s + c, z + d, 0.009, 0.108, 0.119, rng, mat=mat)


def glass_sheet(kit, surf, s0, s1, z0, z_top, d, rng, mat="StainedGlass", step=0.12, ss=None):
    """창 유리 한 장: 둘레 s0 ~ s1 을 step 마다 세로 띠로 — 밑 z0, 위 z_top(s)(아치면 원호). 앞면 하나뿐(재질 양면), UV 는 셸과 같은 1 = 2 m"""
    if ss is None:
        n = max(1, int(math.ceil((s1 - s0) / step)))
        ss = [s0 + (s1 - s0) * i / n for i in range(n + 1)]
    n = len(ss) - 1
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    colr = bm.loops.layers.color.new("Col")
    bot = [bm.verts.new(surf.point(s, z0, d)) for s in ss]
    topv = [bm.verts.new(surf.point(s, max(z0 + 0.01, z_top(s)), d)) for s in ss]
    for i in range(n):
        bm.faces.new((bot[i], bot[i + 1], topv[i + 1], topv[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _uv_by_direction(bm, surf, uvl, colr, rng, None)
    kit.add(bm, mat=mat, keep_uv=True, raw_color=True)


def bar(kit, surf, sa, za, sb, zb, width, d0, d1, rng, mat="Brass"):
    """(sa, za) → (sb, zb) 로 곧게 가는 살(놋쇠 창살) — 기울어진 살도 폭이 같다(곧은 block 은 기울면 뚱뚱한 네모가 된다)"""
    ds, dz = sb - sa, zb - za
    ln = math.hypot(ds, dz) or 1e-6
    ps, pz = -dz / ln * width / 2, ds / ln * width / 2
    n = max(1, int(math.ceil(abs(ds) / 0.25)))     # 둘레 방향으로 0.25 m 마다 끊어 곡면을 따른다(곧은 현이면 4 m 살 가운데가 12 cm 들어가 유리 뒤로 숨는다)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    colr = bm.loops.layers.color.new("Col")
    rings = []
    for i in range(n + 1):
        t = i / n
        s, z = sa + ds * t, za + dz * t
        rings.append([bm.verts.new(surf.point(s + ps, z + pz, d1)), bm.verts.new(surf.point(s - ps, z - pz, d1)),
                      bm.verts.new(surf.point(s - ps, z - pz, d0)), bm.verts.new(surf.point(s + ps, z + pz, d0))])
    for i in range(n):
        for k in range(4):
            kk = (k + 1) % 4
            bm.faces.new((rings[i][k], rings[i][kk], rings[i + 1][kk], rings[i + 1][k]))
    bm.faces.new(rings[0])
    bm.faces.new(list(reversed(rings[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    _uv_by_direction(bm, surf, uvl, colr, rng, None)
    kit.add(bm, mat=mat, keep_uv=True, raw_color=True)


def build_all():
    """2a 둘째 판(main 12-02 — 「밋밋하다」): 두 겹 아치 테 · 홍예 받침돌 · 붙임 기둥 · 창턱 띠 · 놋쇠 상감 룬 띠 · 놋쇠 창살 + 색유리 ·
    돌마다 색(StoneTint 정점 색) · 긴 돌 · 밑동은 어둡고 거친 큰 돌. 첫 판은 git 커밋 8b7166ae"""
    rng = random.Random(SEED)
    surf = Surface(R=R, b_center=0.0)
    talus = Surface(b_center=0.0, R_of_z=lambda z: R + max(0.0, -z) / 1.5 * 2.0)     # 비탈 Ø54 → Ø50
    s0, s1 = -SPAN / 2, SPAN / 2
    ash = Kit("SM_StoneTest_Ashlar", seed=SEED)
    tile = Kit("SM_StoneTest_Shell", seed=SEED + 1)
    brass = Kit("SM_StoneTest_Brass", seed=SEED + 5)
    w, sc, zs_ = WIN["w"], WIN["s"], WIN["spring"]
    ring_in, ring_out = FR["ring_in"], FR["ring_out"]
    dressed = lambda: pick(PALETTE_DRESSED, rng)  # noqa: E731
    # ── 밑동 비탈 겉켜(어둡고 거친 큰 돌) ──
    zt = course_heights(-1.5, 0.0, ST["base_course"], ST["base_course"], rng)
    ashlar(ash, talus, s0, s1, zt, rng, length=tuple(ST["base_length"]), chip_of=lambda a, b, za, zb: ST["base_chip"], depth=0.3, mat="StoneTint", palette=PALETTE_BASE)
    # ── 손 닿는 띠(0 ~ 7.5) ──
    zc = course_heights(0.0, STRING_Z, *ST["band_course_bottom_top"], rng)
    jlen = {i: ST["jamb_lengths"][i % 2] for i in range(len(zc) - 1)}
    sill_z = WIN["z0"] - 0.29                      # 창턱 띠(몰딩) — 조각 폭 전체, 윗면 = 창 밑(겉켜 앞에 붙는다 — 뒤 0.2 m 는 돌 속에 묻힘)
    pil, pil_out = FR["pilaster"]                   # 붙임 기둥은 창 가장자리에서 pil ~ pil_out m
    holes = []
    for i in range(len(zc) - 1):
        za, zb = zc[i], zc[i + 1]
        if zb <= WIN["z0"] or za >= zs_:
            continue
        holes.append((sc - w / 2 - jlen[i] + 0.004, sc + w / 2 + jlen[i] - 0.004, za + 0.02, zb - 0.02))
    rr1 = w / 2 + ring_in + ring_out + 0.03 - 0.2   # 바깥 테 뒤로 0.2 m 들어감
    z = zs_
    while z < zs_ + rr1:
        hw = math.sqrt(max(0.0, rr1 * rr1 - (z + 0.1 - zs_) ** 2)) if z + 0.1 - zs_ < rr1 else 0.0
        holes.append((sc - max(hw, 0.01), sc + max(hw, 0.01), z, z + 0.1))
        z += 0.1

    def chip_band(a, b, za, zb):
        near = min(abs(a - (sc - w / 2 - pil_out)), abs(b - (sc + w / 2 + pil_out)), abs(a - s0), abs(b - s1))
        return 0.1 + (0.3 if za < 1.2 else 0.0) + (0.15 if near < 0.6 else 0.0)

    n = ashlar(ash, surf, s0, s1, zc, rng, holes=holes, length=tuple(ST["band_length"]), chip_of=chip_band, mat="StoneTint", palette=PALETTE_BODY, long_p=ST["long_p"], long_len=tuple(ST["long_len"]))
    # 문설주(고운 밝은 테돌)
    for i in range(len(zc) - 1):
        za, zb = zc[i], zc[i + 1]
        if zb <= WIN["z0"] or za >= zs_:
            continue
        za2, zb2 = max(za, WIN["z0"]), min(zb, zs_ - 0.3)
        if zb2 - za2 < 0.1:
            continue
        for side in (-1, 1):
            e = sc + side * w / 2
            a, b = (e - jlen[i], e) if side < 0 else (e, e + jlen[i])
            block(ash, surf, a + 0.006, b - 0.006, za2 + 0.006, zb2 - 0.006, -0.45, 0.03, rng, mat="StoneTint", tint=dressed())
    # 창턱 띠(몰딩) — 조각 폭 전체, 창 밑에서 0.3 m
    string_course(ash, surf, s0, s1, sill_z, rng, profile=tuple(tuple(v) for v in FR["sill_profile"]),
                  mat="StoneTint", palette=PALETTE_DRESSED, seg_len=1.4)
    # 창 밑 문지방(창이 걸친 켜의 밑 ~ 창 밑, 그 켜 구멍 폭) — 앞은 창턱 띠가 덮고 윗면이 창 안쪽 턱
    i1 = next(i for i in range(len(zc) - 1) if zc[i] < WIN["z0"] < zc[i + 1])
    block(ash, surf, sc - w / 2 - jlen[i1] + 0.01, sc + w / 2 + jlen[i1] - 0.01, zc[i1] + 0.006, WIN["z0"], -0.75, 0.0, rng, mat="StoneTint", tint=dressed(), bevel=0.02)
    # 두 겹 아치 테(안 쐐기돌 19 · 바깥 테 25 — 바깥이 더 나온다)
    arch_ring(ash, surf, sc, zs_, w, rng, ring=ring_in, n=FR["ring_in_count"], proud=FR["ring_in_proud"], key_extra=FR["keystone_extra"], mat="StoneTint", palette=PALETTE_DRESSED)
    arch_ring(ash, surf, sc, zs_, w + 2 * (ring_in + 0.015), rng, ring=ring_out, n=FR["ring_out_count"], proud=FR["ring_out_proud"], key_extra=0.0, mat="StoneTint", palette=PALETTE_DRESSED)
    for side in (-1, 1):
        e = sc + side * w / 2
        a, b = (e - pil_out - 0.12, e + 0.02) if side < 0 else (e - 0.02, e + pil_out + 0.12)
        block(ash, surf, a, b, zs_ - FR["impost_height"], zs_, -0.45, FR["impost_proud"], rng, mat="StoneTint", tint=dressed(), bevel=0.03)          # 홍예 받침돌
        # 붙임 기둥(받침 · 몸 · 머리) — 문설주 바깥, 창턱 띠 위 ~ 받침돌 밑
        pa, pb = (e - pil_out, e - pil) if side < 0 else (e + pil, e + pil_out)
        block(ash, surf, pa - 0.09, pb + 0.09, sill_z + 0.29, sill_z + 0.65, -0.2, 0.19, rng, mat="StoneTint", tint=dressed(), bevel=0.03)
        zp, z_cap = sill_z + 0.65, zs_ - 0.72
        nd = max(1, round((z_cap - zp) / FR["pilaster_drum"]))           # 기둥 몸은 북 돌(약 1.3 m)로 쌓는다 — 8 m 한 덩이면 돌로 안 읽힌다
        for k in range(nd):
            block(ash, surf, pa, pb, zp + (z_cap - zp) * k / nd + 0.006, zp + (z_cap - zp) * (k + 1) / nd - 0.006, -0.2, FR["pilaster_proud"], rng, mat="StoneTint", tint=dressed(), bevel=0.04)
        block(ash, surf, pa - 0.09, pb + 0.09, z_cap, zs_ - 0.4, -0.2, 0.19, rng, mat="StoneTint", tint=dressed(), bevel=0.03)
    # ── 층 띠 + 놋쇠 상감 · 룬(과하지 않게 — 0.9 m 마다 작은 룬) ──
    string_course(ash, surf, s0, s1, STRING_Z, rng, mat="StoneTint", palette=PALETTE_DRESSED)
    block(brass, surf, s0 + 0.01, s1 - 0.01, STRING_Z + 0.13, STRING_Z + 0.17, 0.07, 0.112, rng, mat="Brass", bevel=0.004)
    sr = s0 + 0.45
    while sr < s1 - 0.2:
        rune_glyph(brass, surf, sr, STRING_Z + 0.15, rng)
        sr += FR["rune_spacing"]
    # ── 위 몸: 세로 유리창 테돌 · 까치발 ──
    ws, ww = SLIT["s"], SLIT["w"]
    zz = SLIT["z0"]
    alt = 0
    while zz < SLIT["z1"] - 1e-6:
        h = min(0.52, SLIT["z1"] - zz)
        ln = 0.42 if alt % 2 == 0 else 0.28
        for side in (-1, 1):
            e = ws + side * ww / 2
            a, b = (e - ln, e) if side < 0 else (e, e + ln)
            block(ash, surf, a + 0.006, b - 0.006, zz + 0.006, zz + h - 0.006, -0.3, 0.03, rng, mat="StoneTint", tint=dressed())
        zz += h
        alt += 1
    block(ash, surf, ws - ww / 2 - 0.45, ws + ww / 2 + 0.45, SLIT["z1"], SLIT["z1"] + 0.4, -0.3, 0.06, rng, mat="StoneTint", tint=dressed(), bevel=0.03)
    block(ash, surf, ws - ww / 2 - 0.25, ws + ww / 2 + 0.25, SLIT["z0"] - 0.2, SLIT["z0"], -0.3, 0.1, rng, mat="StoneTint", tint=dressed(), bevel=0.03)
    cs, cz = CORBEL["s"], CORBEL["z"]
    for k, (proj, hw) in enumerate(((0.22, 0.3), (0.42, 0.34), (0.62, 0.38))):
        block(ash, surf, cs - hw, cs + hw, cz - 1.0 + k * 0.33, cz - 1.0 + (k + 1) * 0.33 - 0.01, -0.3, proj, rng, mat="StoneTint", tint=dressed(), bevel=0.03)
    block(ash, surf, cs - 0.75, cs + 0.75, cz, cz + 0.2, -0.3, 0.85, rng, mat="StoneTint", tint=dressed(), bevel=0.03)
    # ── 셸 ──
    win_hole = [(sc - w / 2, sc + w / 2, WIN["z0"], zs_)]
    rh = w / 2 + 0.25
    zh = zs_
    while zh < zs_ + rh - 1e-6:
        hw = math.sqrt(max(0.0, rh * rh - (zh - zs_) ** 2))
        win_hole.append((sc - hw, sc + hw, zh, min(zh + 0.1, zs_ + rh)))
        zh += 0.1
    arch_ring(ash, surf, sc, zs_, w, rng, ring=0.3, n=24, depth=WALL - 0.4, proud=-0.4, key_extra=0.0, mat="StoneTint", palette=PALETTE_DRESSED)
    slit_hole = [(ws - ww / 2, ws + ww / 2, SLIT["z0"], SLIT["z1"])]
    shell(tile, surf, s0, s1, 0.0, STRING_Z, -0.035, -WALL, win_hole, "StoneIn")
    shell(tile, talus, s0, s1, -1.5, 0.0, -0.04, -WALL, [], "StoneIn")
    shell(tile, surf, s0, s1, STRING_Z, TOP, 0.0, -WALL, slit_hole, "AshlarTile")
    # ── 색유리(반투명 · 따뜻한 속빛, Q345) — 셸과 같은 UV(1 = 2 m)에 되풀이 납틀 무늬 텍스처, 장미 · 별 꼴은 놋쇠 창살이 만든다 ──
    # 한 장(앞면만 — 재질이 양면). 첫 둘째 판은 5 cm 띠 상자를 쌓아 반투명에서 띠 윗 · 밑면이 가로줄로 보였다
    gl = Kit("SM_StoneTest_Glass_Thin", seed=SEED + 2)
    glass_sheet(gl, surf, sc - w / 2, sc + w / 2, WIN["z0"], lambda s: zs_ + math.sqrt(max(0.0, (w / 2) ** 2 - (s - sc) ** 2)), -0.76, rng,
                ss=[sc - w / 2 * math.cos(math.pi * k / 48) for k in range(49)])          # 각으로 나눠 아치 끝(가파른 곳)에서도 원호를 따른다
    glass_sheet(gl, surf, ws - ww / 2, ws + ww / 2, SLIT["z0"], lambda s: SLIT["z1"], -0.66, rng)
    # ── 놋쇠 창살(원화처럼 굵은 금빛 고딕 창살): 세로 살 셋 · 가로 살 둘 · 아치 테두리 · 반쪽 아치 둘(두 칸씩 묶음) · 위 장미(고리 + 여덟 살 + 별 꼭지 + 별 알) ──
    #   첫 촬영(살 4.5 cm · 장미가 가운데 낮게)은 원화 옆에서 가늘고 단조로웠다 → 7 cm · 반쪽 아치 · 장미를 아치 꼭대기 쪽으로
    bw, d0, d1 = FR["bar_width"], -0.745, -0.68
    sub_r = w / 4
    for k in (-1, 0, 1):
        sk = sc + k * w / 4
        bar(brass, surf, sk, WIN["z0"], sk, zs_ + (sub_r - 0.03 if k else 0.0), bw, d0, d1, rng)
    bar(brass, surf, sc - w / 2, zs_, sc + w / 2, zs_, bw, d0, d1, rng)
    for zt_ in [WIN["z0"] + FR["transom_step"] * k for k in range(1, 10) if WIN["z0"] + FR["transom_step"] * k < zs_ - 1.0]:   # 가로 살(transom_step 마다)
        bar(brass, surf, sc - w / 2, zt_, sc + w / 2, zt_, bw, d0, d1, rng)
    r_ = w / 2 - 0.035
    for k in range(32):
        t0, t1 = math.pi * k / 32, math.pi * (k + 1) / 32
        bar(brass, surf, sc + r_ * math.cos(t0), zs_ + r_ * math.sin(t0), sc + r_ * math.cos(t1), zs_ + r_ * math.sin(t1), bw, d0, d1, rng)
    for cx in (sc - w / 4, sc + w / 4):                # 반쪽 아치(두 칸 위)
        for k in range(16):
            t0, t1 = math.pi * k / 16, math.pi * (k + 1) / 16
            bar(brass, surf, cx + sub_r * math.cos(t0), zs_ + sub_r * math.sin(t0), cx + sub_r * math.cos(t1), zs_ + sub_r * math.sin(t1), bw * 0.85, d0, d1, rng)
    rr = FR["rosette_ratio"] * w
    rc, rz = sc, zs_ + sub_r + 0.1 + rr
    for k in range(24):
        t0, t1 = 2 * math.pi * k / 24, 2 * math.pi * (k + 1) / 24
        bar(brass, surf, rc + rr * math.cos(t0), rz + rr * math.sin(t0), rc + rr * math.cos(t1), rz + rr * math.sin(t1), bw, d0 - 0.01, d1 + 0.005, rng)
    for k in range(8):                                # 여덟 살(별) — 가운데 알에서 고리까지
        a = math.pi / 8 + math.pi / 4 * k
        bar(brass, surf, rc + 0.18 * rr * math.cos(a), rz + 0.18 * rr * math.sin(a), rc + rr * math.cos(a), rz + rr * math.sin(a), bw * 0.6, d0 - 0.01, d1, rng)
    for k in range(8):                                # 별 꼭지(고리 안 작은 마름모 꼴)
        a = math.pi / 4 * k
        bar(brass, surf, rc + 0.22 * rr * math.cos(a + 0.35), rz + 0.22 * rr * math.sin(a + 0.35), rc + 0.72 * rr * math.cos(a), rz + 0.72 * rr * math.sin(a), bw * 0.5, d0 - 0.01, d1, rng)
        bar(brass, surf, rc + 0.22 * rr * math.cos(a - 0.35), rz + 0.22 * rr * math.sin(a - 0.35), rc + 0.72 * rr * math.cos(a), rz + 0.72 * rr * math.sin(a), bw * 0.5, d0 - 0.01, d1, rng)
    block(brass, surf, rc - 0.15, rc + 0.15, rz - 0.15, rz + 0.15, d0 - 0.02, d1 + 0.02, rng, mat="Rune", bevel=0.012)           # 가운데 별 알
    bar(brass, surf, ws, SLIT["z0"], ws, SLIT["z1"], bw, -0.645, -0.60, rng)                                                       # 세로 창 살
    for zk in (SLIT["z0"] + 0.65, SLIT["z0"] + 1.3, SLIT["z0"] + 1.95):
        bar(brass, surf, ws - ww / 2, zk, ws + ww / 2, zk, bw, -0.645, -0.60, rng)
    room = Kit("SM_StoneTest_Room", seed=SEED + 3)
    shell(room, surf, s0, s1, -1.5, TOP + 0.5, -WALL - 6.0, -WALL - 6.4, [], "StoneIn")          # 뒷벽
    shell(room, surf, s0 - 0.4, s0, -1.5, TOP + 0.5, -0.24, -WALL - 6.4, [], "StoneIn")            # 옆벽 둘
    shell(room, surf, s1, s1 + 0.4, -1.5, TOP + 0.5, -0.24, -WALL - 6.4, [], "StoneIn")
    for zb_, zt_ in ((-1.9, -1.5), (TOP, TOP + 0.5)):                                               # 바닥 · 천장
        shell(room, surf, s0 - 0.4, s1 + 0.4, zb_, zt_, 0.05, -WALL - 6.4, [], "StoneIn")
    # 몸 크기 기둥(반지름 11 m · 높이 40 m — 타일 되풀이 · 곡면에서 줄눈이 곧은지 먼 장에서): 셸 겉면 원통 UV · 타일 재질
    body = Kit("SM_StoneTest_BodyColumn", seed=SEED + 4)
    bsurf = Surface(R=11.0, b_center=0.0)
    circ = 2 * math.pi * 11.0
    # 한 바퀴 = 타일(8 m)의 정수배가 되게 U 를 조금 늘인다(69.1 m → 9 장 = 72 m, 4 %) — 아니면 뒤 이음에서 무늬가 끊긴다. 탑 몸도 층마다 같은 규칙
    shell(body, bsurf, -circ / 2, circ / 2, 0.0, 40.0, 0.0, -1.0, [], "AshlarTile", u_scale=round(circ / TILE_M) * TILE_M / circ)
    print(f"[stonetest] 겉켜 마름돌 {n}")
    out = [ash.build(smooth_angle=30.0), tile.build(), gl.build(), room.build(), body.build(), brass.build(), build_ivy(talus, sill_z)]
    return out


def build_ivy(talus, sill_z):
    """밑동 담쟁이 몇 줄(main 「밑동 덩굴 몇 줄」) — 비탈 발치에서 오르는 줄기 + 잎(kit_tower2 담쟁이 잎). 창턱 띠 높이에서는 띠 밖으로 돌아 나간다"""
    from kit_common import R as Rot, T, polar
    from kit_tower2 import LEAF_GREENS, leaf_mesh
    kit = Kit("SM_StoneTest_Ivy_Thin", seed=SEED + 6)
    rng = kit.rng

    def frame(s, z, d):
        r = talus.radius(z)
        return polar(r + d, -(talus.b0 * math.pi / 180 + s / r), z)

    def off(z):
        return 0.07 + (0.12 if sill_z - 0.08 < z < sill_z + 0.36 else 0.0) + max(0.0, -z) * 0.02

    for s_base, top, wave in ((5.0, 3.6, 0.18), (4.55, 1.8, 0.12), (-5.7, 0.6, 0.1), (-0.3, -0.3, 0.15), (2.0, -0.6, 0.1), (-2.6, -0.5, 0.12)):
        z = -1.4
        prev = None
        while z < top:
            s = s_base + wave * math.sin(z * 1.7) + rng.uniform(-0.03, 0.03)
            p = frame(s, z, off(z)).to_translation()
            if prev is not None:
                dv = p - prev
                M = Matrix.Translation((p + prev) / 2) @ dv.to_track_quat("Z", "X").to_matrix().to_4x4()
                kit.add(cylinder(0.022, dv.length + 0.02, 5, center_z=True), M, "Leaf", color=(0.22, 0.16, 0.08))
            for _ in range(4):
                ss, zz = s + rng.uniform(-0.28, 0.28), z + rng.uniform(-0.12, 0.12)
                c = rng.choice(LEAF_GREENS)
                sz = 0.16 * rng.uniform(0.8, 1.3)
                M = frame(ss, zz, off(zz) + 0.02) @ Rot(rng.uniform(-40, 40), rng.uniform(-30, 30), rng.uniform(-35, 35)) @ T(0, 0, -sz * 0.3)
                kit.add(leaf_mesh(sz, ivy=True), M, "Leaf", color=c)
            prev = p
            z += 0.22
    return kit.build()
