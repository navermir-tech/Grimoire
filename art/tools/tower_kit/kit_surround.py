"""마법탑 둘레 꾸밈 키트(Q200, 2026-12-01 — docs/art/tower-surroundings.md): 탑 뜰 · 정원 · 가장자리의 단단한 소품. 모두 나나이트(비-나나이트 드로 콜 예산 밖).

    blender -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower2-kit surround

다른 탑 조각을 다시 내보내지 않으려고 묶음(surround)을 따로 둔다. 재질 슬롯 이름은 kit_common.MATERIALS(언리얼 MI_GrimEnv_<슬롯> — 스캔 결 · 색 묶음 그대로).
콘셉트 tower-yard.jpg · tower-exterior.jpg: 둥근 돌 포장 광장 + 남색 · 놋쇠 모자이크 고리, 가운데 돌 화로 제단(불꽃 문양), 우물 · 벤치 · 이야기 돌 무더기, 화단, 선돌 · 룬 판석(마나 길).
"""
import math

from mathutils import Vector
from mathutils import noise as mnoise

from kit_common import (Kit, T, R, S, box, cylinder, ico, lathe, panel_xz, prism, set_stone_detail, sphere, stone_block, torus)

PLAZA_R = 11.0          # 광장 반지름(m)
MOSAIC = (4.3, 5.5)     # 모자이크 고리 안 · 밖(m)
ALTAR_R = (1.15, 1.75)  # 화로 제단 안 · 밖(m) — 안에 튜토리얼 모닥불(Tut_Campfire)


def build_plaza():
    """둥근 돌 포장 광장: 둥근 줄로 깐 판석(가운데 제단 자리는 비움) + 남색 모자이크 고리(놋쇠 테 둘 · 놋쇠 별 여덟)"""
    kit = Kit("SM_Tower2_Plaza")
    rng = kit.rng
    r = ALTAR_R[1] + 0.25
    while r < PLAZA_R:
        ring_w = 0.55 if MOSAIC[0] <= r < MOSAIC[1] else rng.uniform(0.75, 0.95)
        mid = r + ring_w / 2
        mosaic = MOSAIC[0] <= r < MOSAIC[1]
        seg = 0.42 if mosaic else rng.uniform(0.9, 1.25)
        n = max(8, int(2 * math.pi * mid / seg))
        start = rng.uniform(0, 360)
        for k in range(n):
            a = start + 360 * k / n
            arc = 2 * math.pi * mid / n
            w = ring_w - 0.05
            z = 0.06 - (0.0 if mosaic else rng.uniform(0, 0.025))
            kit.add(stone_block(w, arc - 0.05, 0.12, rng, bevel=0.025), R(a) @ T(mid, 0, z - 0.06) @ R(rng.uniform(-1.2, 1.2)),
                    "Slate" if mosaic and (k % 2 == 0) else ("StoneDark" if mosaic else "Flagstone"))
        r += ring_w
    for rr in MOSAIC:                                                # 놋쇠 테 둘
        kit.add(torus(rr, 0.045, 160, 6), T(0, 0, 0.075) @ S(1, 1, 0.5), "Brass", smooth=True)
    for k in range(8):                                               # 놋쇠 별(여덟 방위) — 마름모 판
        a = 22.5 + 45 * k
        mid = (MOSAIC[0] + MOSAIC[1]) / 2
        pts = [(-0.5, 0.0), (0.0, 0.22), (0.5, 0.0), (0.0, -0.22)]
        kit.add(prism(pts, 0.06, 0.085), R(a) @ T(mid, 0, 0), "Brass")
    return kit.build()


def build_fire_altar():
    """화로 제단(콘셉트 가운데): 팔각 돌 고리 · 귀퉁이 기둥 여덟 · 바깥 면 놋쇠 불꽃 문양 · 안쪽 재 바닥"""
    kit = Kit("SM_Tower2_FireAltar")
    rng = kit.rng
    r0, r1 = ALTAR_R
    mid = (r0 + r1) / 2
    side = 2 * mid * math.tan(math.pi / 8)
    for k in range(8):
        a = 45 * k
        kit.add(stone_block(r1 - r0, side - 0.05, 0.55, rng, bevel=0.04), R(a) @ T(mid, 0, 0.275), "Stone")
        kit.add(stone_block(r1 - r0 + 0.12, side + 0.08, 0.14, rng, bevel=0.03), R(a) @ T(mid + 0.02, 0, 0.62), "StoneDark")
        c = a + 22.5                                                 # 귀퉁이 기둥(조금 높게)
        kit.add(stone_block(0.42, 0.42, 0.95, rng, bevel=0.05), R(c) @ T(r1 / math.cos(math.pi / 8) - 0.12, 0, 0.475), "Stone")
        kit.add(box(0.5, 0.5, 0.08, bevel=0.02), R(c) @ T(r1 / math.cos(math.pi / 8) - 0.12, 0, 0.99), "StoneDark")
        # 놋쇠 불꽃 문양(바깥 면)
        flame = [(-0.16, 0.0), (0.16, 0.0), (0.2, 0.14), (0.08, 0.3), (0.12, 0.42), (0.0, 0.52), (-0.1, 0.4), (-0.06, 0.28), (-0.2, 0.14)]
        kit.add(panel_xz(flame, -0.012, 0.012), R(a) @ T(r1 + 0.005, 0, 0.12) @ R(90), "Brass")
    kit.add(cylinder(r0 + 0.02, 0.06, 32), T(0, 0, 0.0), "Soil")                 # 재 · 흙 바닥
    return kit.build()


def build_well():
    """우물: 돌 둥근 벽(반지름 0.95, 높이 0.85) · 나무 기둥 둘 · 슬레이트 박공 지붕 · 감개 · 두레박"""
    kit = Kit("SM_Tower2_Well")
    rng = kit.rng
    for row in range(3):
        n = 11
        for k in range(n):
            a = 360 * (k + 0.5 * (row % 2)) / n
            kit.add(stone_block(0.32, 2 * math.pi * 0.95 / n - 0.04, 0.27, rng, bevel=0.03), R(a) @ T(0.95, 0, 0.135 + row * 0.28), "Stone")
    kit.add(torus(0.95, 0.12, 40, 8), T(0, 0, 0.9) @ S(1, 1, 0.6), "StoneDark", smooth=True)
    kit.add(cylinder(0.8, 0.05, 32), T(0, 0, 0.35), "Glass")                    # 어두운 물
    for y in (-1.05, 1.05):
        kit.add(box(0.16, 0.16, 2.3, center_z=False), T(0, y, 0.2), "Wood")
    kit.add(cylinder(0.11, 2.3, 12, center_z=True), T(0, 0, 1.55) @ R(0, 90), "Wood")        # 감개
    kit.add(cylinder(0.02, 1.1, 6, center_z=True), T(0.05, 0, 1.0), "Iron")                  # 줄
    kit.add(cylinder(0.16, 0.26, 12, radius_top=0.19), T(0.05, 0, 0.42), "Wood")              # 두레박
    kit.add(torus(0.185, 0.015, 16, 4), T(0.05, 0, 0.66), "Iron")
    # 박공 지붕: 세모 기둥(XZ 세모를 Y 로 민다) + 처마 판 + 용마루
    kit.add(prism([(-1.05, 0.0), (1.05, 0.0), (0.0, 0.72)], -1.4, 1.4), T(0, 0, 2.45) @ R(0, 90), "Slate")
    kit.add(box(0.14, 2.9, 0.14), T(0, 0, 3.18), "Wood")
    return kit.build()


def build_bench():
    """벤치: 돌 다리 둘 + 두꺼운 나무 판(2 m)"""
    kit = Kit("SM_Tower2_Bench")
    for x in (-0.75, 0.75):
        kit.add(stone_block(0.26, 0.42, 0.42, kit.rng, bevel=0.04), T(x, 0, 0.21), "Stone")
    kit.add(box(2.0, 0.46, 0.09, bevel=0.02), T(0, 0, 0.465), "Wood")
    return kit.build()


def build_flower_bed():
    """화단(3.6 × 1.4 m): 낮은 돌 테 + 흙 — 꽃은 폴리지로(M_GrimFlower)"""
    kit = Kit("SM_Tower2_FlowerBed")
    rng = kit.rng
    L, W = 3.6, 1.4
    for x0 in [i * 0.6 - L / 2 + 0.3 for i in range(6)]:
        for y in (-W / 2, W / 2):
            kit.add(stone_block(0.56, 0.22, 0.3, rng, bevel=0.04), T(x0, y, 0.15) @ R(rng.uniform(-3, 3)), "Stone")
    for x in (-L / 2, L / 2):
        for y0 in (-0.35, 0.35):
            kit.add(stone_block(0.22, 0.5, 0.3, rng, bevel=0.04), T(x, y0, 0.15), "Stone")
    kit.add(box(L - 0.1, W - 0.12, 0.1), T(0, 0, 0.2), "Soil")
    return kit.build()


def _menhir_r(t):
    """선돌 옆모습 반지름(0 밑 → 1 위): 밑은 땅에 묻혀 넓고, 위로 조금 좁아지다 둥근 머리"""
    top = 1.0 if t < 0.82 else math.sqrt(max(0.0, 1.0 - ((t - 0.82) / 0.18) ** 2))
    return (1.0 - 0.28 * t) * max(top, 0.08)


def _menhir(rng, sx, sy, h):
    """둥근 선돌 몸: 옆모습(_menhir_r)을 돌린 뒤 납작하게(sx × sy) · 노이즈로 울퉁불퉁하게(상자처럼 읽히지 않게)"""
    prof = [(_menhir_r(i / 14), h * i / 14) for i in range(15)] + [(0.0, h)]
    bm = lathe(prof, 20)
    seed = Vector((rng.uniform(0, 50), rng.uniform(0, 50), rng.uniform(0, 50)))
    for v in bm.verts:
        n = mnoise.noise(v.co * 1.4 + seed) * 0.1 + mnoise.noise(v.co * 4.0 + seed) * 0.035
        v.co = Vector((v.co.x * sx / 2 * (1 + n), v.co.y * sy / 2 * (1 + n), v.co.z + n * 0.12))
    return bm


def build_standing_stone(seed):
    """선돌(룬 빛): 높이 3 m 남짓 둥글고 거친 돌 + 앞면 룬 홈(푸른 빛) — 선돌 원 · 길목"""
    kit = Kit(f"SM_Tower2_StandingStone_{seed}", seed=f"stand{seed}")
    rng = kit.rng
    h = rng.uniform(2.6, 3.4)
    sx, sy = rng.uniform(0.9, 1.1), rng.uniform(0.55, 0.7)
    kit.add(_menhir(rng, sx, sy, h), T(0, 0, -0.25) @ R(rng.uniform(-8, 8), rng.uniform(-3, 3), rng.uniform(-3, 3)), "StoneDark", smooth=True)
    for k in range(4):                                     # 룬 홈(가로 · 세로 짧은 획) — 앞면에서 조금 나오게
        z = 0.6 + k * (h - 1.3) / 4
        face = sx / 2 * _menhir_r((z + 0.25) / h) * 0.97
        w = rng.uniform(0.16, 0.34)
        kit.add(box(0.05, w, 0.05), T(face, rng.uniform(-0.08, 0.08), z), "RuneBlue")
        kit.add(box(0.05, 0.05, rng.uniform(0.14, 0.26)), T(face, rng.uniform(-0.1, 0.1), z + 0.1), "RuneBlue")
    return kit.build()


def build_ley_stone():
    """마나 길 판석(1.2 × 0.8 m): 땅에 박힌 판 + 가운데 푸른 빛 홈 — 줄로 이어 탑 쪽으로 모인다"""
    kit = Kit("SM_Tower2_LeyStone")
    kit.add(stone_block(1.2, 0.8, 0.16, kit.rng, bevel=0.03), T(0, 0, 0.0), "StoneDark")
    kit.add(box(1.0, 0.05, 0.02), T(0, 0, 0.085), "RuneBlue")
    kit.add(box(0.05, 0.3, 0.02), T(0.3, 0, 0.085) @ R(45), "RuneBlue")
    kit.add(box(0.05, 0.3, 0.02), T(-0.3, 0, 0.085) @ R(-45), "RuneBlue")
    return kit.build()


def build_woodpile():
    """장작 더미 + 통 둘(주방 쪽 벽) — 길이 2.2 m"""
    kit = Kit("SM_Tower2_Woodpile")
    rng = kit.rng
    for row in range(4):
        n = 7 - row
        for k in range(n):
            y = (k - (n - 1) / 2) * 0.27
            kit.add(cylinder(0.12 + rng.uniform(-0.02, 0.02), 1.0, 10, center_z=True), T(0, y, 0.12 + row * 0.22) @ R(rng.uniform(-6, 6)) @ R(0, 90), "Wood", smooth=True)
    for k, y in enumerate((1.35, 2.05)):
        prof = [(0.0, 0.0), (0.3, 0.0), (0.36, 0.45), (0.3, 0.9), (0.0, 0.9)]
        kit.add(lathe(prof, 16), T(0.1, y, 0), "Wood", smooth=True)
        for z in (0.12, 0.78):
            kit.add(torus(0.33, 0.018, 20, 4), T(0.1, y, z), "Iron")
    return kit.build()


def build_story_cairn():
    """이야기 돌 무더기(콘셉트 앞): 이끼 낀 둥근 돌 쌓기 + 말아 둔 남색 깃발 천 + 지도 한 장"""
    kit = Kit("SM_Tower2_Cairn")
    rng = kit.rng
    for k, (x, y, z, s) in enumerate([(0, 0, 0.18, 0.42), (0.45, 0.1, 0.15, 0.36), (-0.4, 0.2, 0.14, 0.33), (0.05, 0.05, 0.52, 0.32), (0.25, -0.1, 0.82, 0.24), (-0.1, 0.15, 1.02, 0.2)]):
        kit.add(ico(1.0, 2), T(x, y, z) @ R(rng.uniform(0, 360)) @ S(s * 1.25, s, s * 0.7), "Stone", smooth=True)
    kit.add(cylinder(0.07, 0.9, 12, center_z=True), T(-0.15, -0.38, 0.4) @ R(25) @ R(0, 90), "Banner", smooth=True)
    kit.add(box(0.42, 0.3, 0.008), T(0.1, -0.3, 0.62) @ R(15, -12, 8), "Cloth", color=(0.86, 0.78, 0.6))
    return kit.build()


def build_float_rune():
    """떠 있는 작은 룬 돌(높이 0.9 m) — 탑 둘레 · 길목 하늘에 떠 있다(정지, 나나이트)"""
    kit = Kit("SM_Tower2_FloatRune")
    rng = kit.rng
    kit.add(stone_block(0.55, 0.42, 0.9, rng, bevel=0.08), T(0, 0, 0), "Stone")
    kit.add(prism([(-0.3, 0.0), (0.3, 0.0), (0.0, -0.35)], -0.2, 0.2), T(0, 0, -0.45) @ R(0, 90) @ R(90), "Stone")
    # 룬: 네 면을 감는 굵은 빛 띠(아트 톤 2차 — 4 cm 막대 셋은 멀리서 안 보여 회색 덩이였다) + 면마다 룬 글자 획
    for z in (-0.3, 0.32):
        for face in range(4):
            w = 0.42 if face % 2 == 0 else 0.55
            d = 0.28 if face % 2 == 0 else 0.215
            kit.add(box(0.03, w * 0.92, 0.07), R(90 * face) @ T(d, 0, z), "RuneBlue")
    for face in range(4):
        d = 0.28 if face % 2 == 0 else 0.215
        for k in range(3):
            kit.add(box(0.03, 0.06, rng.uniform(0.18, 0.32)), R(90 * face) @ T(d, rng.uniform(-0.14, 0.14), rng.uniform(-0.12, 0.14)) @ R(0, rng.uniform(-35, 35)), "RuneBlue")
    return kit.build()


def build_all():
    prev = set_stone_detail(2)
    out = [build_plaza(), build_fire_altar(), build_well(), build_bench(), build_flower_bed(),
           build_standing_stone("A"), build_standing_stone("B"), build_ley_stone(), build_woodpile(), build_story_cairn(), build_float_rune()]
    set_stone_detail(prev)
    return out
