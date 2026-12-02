"""마법탑 2a 곡면 시험 조각(Q327 · docs/art/tower-redesign.md 「2a」) — 약 8 m × 12 m, 반지름 19 m 곡면 한 장.

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower3-stone-test stonetest

담는 것(아래 → 위):
- 밑동 비탈(z −1.5 ~ 0, 반지름 20 → 19) — 큰 마름돌 겉켜(켜 0.75 m)
- 손 닿는 띠(0 ~ 7.5 m) — 곡면 마름돌 겉켜 메시(켜 0.62 → 0.55), 대홀 큰 아치 창 하나(폭 4.2 · 1 ~ 6.5 m)의 문설주 · 쐐기돌 아치 · 문지방
- 층 띠(7.5 ~ 7.8 m) — 돌림띠 프로필
- 위 몸(7.8 ~ 12 m) — 속이 꽉 찬 셸 한 면 + 원통 UV(타일 마름돌 재질 MI_GrimEnv_AshlarTile — 굽기 art/tools/blender_ashlar_tile.py), 세로 유리창 한 칸(1.1 × 2.6 m)의 문설주 · 이맛돌, 까치발 셋 켜 + 작은 발코니 받침
- 뒤에 닫힌 방(빛 샘 시험 — 안에 빛을 두면 유리창으로만 빛이 나와야 한다)
메시: SM_StoneTest_Ashlar(겉켜 · 테돌 — 돌 재질), SM_StoneTest_Shell(셸 — 아래는 겉켜 뒤에 숨고 위는 타일 재질), SM_StoneTest_Glass_Thin, SM_StoneTest_Room
"""
import math
import random

import bmesh
from mathutils import Vector

from kit_common import Kit
from kit_stone import Surface, arch_ring, ashlar, block, course_heights, string_course, UV_M

R = 19.0
SPAN = 8.0                 # 둘레 길이(m) — 가운데 0, −4 ~ +4
WALL = 1.5
WIN = dict(s=-0.8, w=4.2, z0=1.0, spring=4.4)          # 대홀 큰 아치 창(시험 조각에 맞게 낮춤 — 아치 꼭대기 6.5 m)
SLIT = dict(s=2.3, w=1.1, z0=8.4, z1=11.0)              # 몸 세로 유리창
STRING_Z = 7.5
CORBEL = dict(s=-2.6, z=10.5)
TOP = 12.0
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


def build_all():
    rng = random.Random(SEED)
    surf = Surface(R=R, b_center=0.0)
    talus = Surface(b_center=0.0, R_of_z=lambda z: R + max(0.0, -z) / 1.5 * 1.0)
    s0, s1 = -SPAN / 2, SPAN / 2
    ash = Kit("SM_StoneTest_Ashlar", seed=SEED)
    tile = Kit("SM_StoneTest_Shell", seed=SEED + 1)
    w, sc, zs_ = WIN["w"], WIN["s"], WIN["spring"]
    ring = 0.55
    # ── 밑동 비탈 겉켜(큰 돌) ──
    zt = course_heights(-1.5, 0.0, 0.75, 0.75, rng)
    ashlar(ash, talus, s0, s1, zt, rng, length=(1.3, 2.2), chip_of=lambda a, b, za, zb: 0.45, depth=0.3)
    # ── 손 닿는 띠(0 ~ 7.5) — 아치 창 둘레는 테돌 자리를 비운다 ──
    zc = course_heights(0.0, STRING_Z, 0.62, 0.55, rng)
    # 문설주 길이(켜마다 번갈아 긴 · 짧은) — 마름돌은 그 켜의 문설주 끝까지 바로 붙는다(첫 판: 짧은 켜에 0.2 m 빈 틈 — 셸이 보였다)
    jlen = {i: (0.55 if i % 2 == 0 else 0.35) for i in range(len(zc) - 1)}
    holes = []
    for i in range(len(zc) - 1):
        za, zb = zc[i], zc[i + 1]
        if zb <= WIN["z0"] - 0.28 or za >= zs_:
            continue
        holes.append((sc - w / 2 - jlen[i] + 0.004, sc + w / 2 + jlen[i] - 0.004, za + 0.02, zb - 0.02))
    # 아치: 쐐기돌 바깥 반지름보다 0.2 m 안까지 마름돌이 들어가 쐐기돌 뒤로 숨는다(첫 판: 계단꼴 틈)
    rr1 = w / 2 + ring - 0.2
    z = zs_
    while z < zs_ + rr1:
        hw = math.sqrt(max(0.0, rr1 * rr1 - (z + 0.1 - zs_) ** 2)) if z + 0.1 - zs_ < rr1 else 0.0
        holes.append((sc - max(hw, 0.01), sc + max(hw, 0.01), z, z + 0.1))
        z += 0.1
    jamb = 0.55

    def chip_band(a, b, za, zb):
        near = min(abs(a - (sc - w / 2 - jamb)), abs(b - (sc + w / 2 + jamb)), abs(a - s0), abs(b - s1))
        return 0.08 + (0.25 if za < 1.2 else 0.0) + (0.15 if near < 0.6 else 0.0)

    n = ashlar(ash, surf, s0, s1, zc, rng, holes=holes, length=(0.85, 1.6), chip_of=chip_band)
    # 문설주(번갈아 긴 · 짧은) · 문지방 · 쐐기돌 아치 — 겉켜(1 cm)보다 2 cm 더 나와 겉켜 배부름이 뚫고 나오지 않게
    for i in range(len(zc) - 1):
        za, zb = zc[i], zc[i + 1]
        if zb <= WIN["z0"] - 0.3 or za >= zs_:
            continue
        za2, zb2 = max(za, WIN["z0"]), min(zb, zs_)
        if zb2 - za2 < 0.1:
            continue
        ln = jlen[i]
        for side in (-1, 1):
            e = sc + side * w / 2
            a, b = (e - ln, e) if side < 0 else (e, e + ln)
            block(ash, surf, a + 0.006, b - 0.006, za2 + 0.006, zb2 - 0.006, -0.45, 0.03, rng)
    block(ash, surf, sc - w / 2 - 0.3, sc + w / 2 + 0.3, WIN["z0"] - 0.28, WIN["z0"], -0.5, 0.08, rng)
    arch_ring(ash, surf, sc, zs_, w, rng, ring=ring, n=13, proud=0.035)
    # ── 층 띠 ──
    string_course(ash, surf, s0, s1, STRING_Z, rng)
    # ── 위 몸: 세로 유리창의 문설주 · 이맛돌 · 문지방(셸 겉면 위로 조금 나온 테돌) ──
    ws, ww = SLIT["s"], SLIT["w"]
    zz = SLIT["z0"]
    alt = 0
    while zz < SLIT["z1"] - 1e-6:
        h = min(0.52, SLIT["z1"] - zz)
        ln = 0.42 if alt % 2 == 0 else 0.28
        for side in (-1, 1):
            e = ws + side * ww / 2
            a, b = (e - ln, e) if side < 0 else (e, e + ln)
            block(ash, surf, a + 0.006, b - 0.006, zz + 0.006, zz + h - 0.006, -0.3, 0.02, rng)
        zz += h
        alt += 1
    block(ash, surf, ws - ww / 2 - 0.42, ws + ww / 2 + 0.42, SLIT["z1"], SLIT["z1"] + 0.36, -0.3, 0.03, rng)
    block(ash, surf, ws - ww / 2 - 0.2, ws + ww / 2 + 0.2, SLIT["z0"] - 0.18, SLIT["z0"], -0.3, 0.07, rng)
    # 까치발 셋 켜(아래가 가장 짧다) + 발코니 받침 판
    cs, cz = CORBEL["s"], CORBEL["z"]
    for t, (proj, hw) in enumerate(((0.22, 0.3), (0.42, 0.34), (0.62, 0.38))):
        block(ash, surf, cs - hw, cs + hw, cz - 1.0 + t * 0.33, cz - 1.0 + (t + 1) * 0.33 - 0.01, -0.3, proj, rng)
    block(ash, surf, cs - 0.75, cs + 0.75, cz, cz + 0.2, -0.3, 0.85, rng)
    # ── 셸(아래는 겉켜 뒤 R − 0.24, 위는 바깥 면 = 타일 재질) ──
    win_hole = [(sc - w / 2, sc + w / 2, WIN["z0"], zs_)]
    rh = w / 2 + 0.25                        # 아치 부분 셸 구멍은 0.25 m 크게(계단꼴 가장자리가 아래 매끈한 아치 안쪽 띠 뒤로 숨는다)
    zh = zs_
    while zh < zs_ + rh - 1e-6:
        hw = math.sqrt(max(0.0, rh * rh - (zh - zs_) ** 2))
        win_hole.append((sc - hw, sc + hw, zh, min(zh + 0.1, zs_ + rh)))
        zh += 0.1
    # 아치 안쪽(수직 두께 면) — 쐐기돌 뒤에서 벽 속까지 매끈한 반원 띠(첫 판: 셸 구멍 띠가 계단꼴로 보였다)
    arch_ring(ash, surf, sc, zs_, w, rng, ring=0.3, n=24, depth=WALL - 0.4, proud=-0.4, key_extra=0.0)
    slit_hole = [(ws - ww / 2, ws + ww / 2, SLIT["z0"], SLIT["z1"])]
    # 줄눈 바탕(모르타르) = 셸 겉면 — 돌 겉면 뒤 3.5 cm(타일 굽기의 줄눈 판과 같은 깊이 — 첫 판 24 cm 는 줄눈이 깊은 그늘로 보였다)
    shell(tile, surf, s0, s1, 0.0, STRING_Z, -0.035, -WALL, win_hole, "StoneIn")
    shell(tile, talus, s0, s1, -1.5, 0.0, -0.04, -WALL, [], "StoneIn")
    shell(tile, surf, s0, s1, STRING_Z, TOP, 0.0, -WALL, slit_hole, "AshlarTile")
    # 아치 창 셸 구멍은 네모(테돌이 아치를 덮는다) — 아치 위 네모 모서리는 쐐기돌 뒤로 숨는다
    # ── 유리(빛 샘 시험) · 뒤 닫힌 방 ──
    gl = Kit("SM_StoneTest_Glass_Thin", seed=SEED + 2)
    glass = [(sc - w / 2, sc + w / 2, WIN["z0"], zs_)]
    zh = zs_
    while zh < zs_ + w / 2 - 1e-6:
        hw = math.sqrt(max(0.0, (w / 2) ** 2 - (zh + 0.05 - zs_) ** 2))
        glass.append((sc - hw, sc + hw, zh, min(zh + 0.05, zs_ + w / 2)))
        zh += 0.05
    for (a, b, z0, z1) in glass + slit_hole:
        shell(gl, surf, a, b, z0, z1, -0.75, -0.77, [], "GlassClear")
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
    shell(body, bsurf, -circ / 2, circ / 2, 0.0, 40.0, 0.0, -1.0, [], "AshlarTile", u_scale=round(circ / 8.0) * 8.0 / circ)
    print(f"[stonetest] 겉켜 마름돌 {n}")
    out = [ash.build(smooth_angle=30.0), tile.build(), gl.build(), room.build(), body.build()]
    return out
