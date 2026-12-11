"""탑 앞마당 원판 북쪽 테 — 큰길이 닿는 돌계단 · 뜬 테 밑 축대(12-11 17차, docs/dev/tower-poi.md 「원판 북쪽 테」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_court_rim.py -- [결과 폴더=art/env/court-rim]

왜: 원판(SM_Tower_Court, kit_yard.court — 판석 r 9.0 · 연석 r 9.0 ~ 9.42, 연석 윗면 +0.10 · 밑면 −0.12)이 큰길 쪽(방위 −40° ~ +40°)에서
땅 골 위에 떠 테 밑에 60 ~ 92 cm 그림자 틈이 보이고, 걷기 충돌을 넣자 넘을 수 없는 턱이 됐다(16차). 땅을 올리지 않고(지형 빌드 몫)
맵 액터로 메운다 — 지형을 다시 지어도 남는다.

메시(모두 원점 = 원판 가운데 · z 0 = 원판 액터 바닥, 언리얼에서 원판과 같은 자리에 놓고 요로 돌린다. 모양은 +X 축에 좌우 대칭):
- SM_Tower_CourtSteps   돌계단 — 연석 앞에 디딤 넷(단 높이 0.225 · 너비 0.40, 정문 계단 0.25 / 0.40 과 같은 결), ±HS_DEG.
                        각 단은 땅 밑 −1.3 까지 찬 돌. 걷기 충돌은 메시가 아니라 단 코 선 숨긴 경사판(yard_floor_fix.py).
- SM_Tower_CourtWall    연석 밑 굽은 축대 — 겉면 r 9.40(연석 겉 9.42 바로 안) 에서 밑으로 갈수록 나오는 비탈(−1.3 에서 +0.12), ±WALL_DEG.
- SM_Tower_BedWall      화단(SM_Tower_FlowerBed, 원판 둘레 r 9.42 ~ 10.72) 바깥 밑 축대 — 겉면 r 10.70, ±BEDWALL_DEG.
- SM_Tower_BedEndWall   화단 끝(방위 경계) 밑 반지름 방향 막음벽 — r 9.40 ~ 10.74, 두께 0.3.
돌은 탑 기단과 같은 kit_stone(마름돌 · 정점 색 StoneTint · 기단 바탕색 PALETTE_BASE, 계단은 다듬은 돌 PALETTE_DRESSED).
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tower_kit"))
import bpy  # noqa: E402

import kit_common  # noqa: E402
from kit_common import Kit  # noqa: E402
from kit_stone import PALETTE_BASE, PALETTE_DRESSED, Surface, ashlar, block, course_heights, pick  # noqa: E402

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = os.path.abspath(argv[0]) if argv else os.path.abspath(os.path.join(HERE, "..", "env", "court-rim"))
os.makedirs(OUT, exist_ok=True)
SEED = 20261211

CURB_R, CURB_TOP, CURB_BOT = 9.42, 0.10, -0.12       # kit_yard.court 의 바깥 연석(ring_band 9.0 ~ 9.42, −0.12 ~ 0.10)
BED_OUT, BED_BOT = 10.72, -0.03                      # kit_yard.flower_bed(r_in 9.42 + depth 1.3, 돌 테 밑 −0.03)
DEEP = -1.30                                         # 땅 밑까지(골 바닥 −0.82 보다 아래)
RISE, RUN, N_TREAD = 0.225, 0.40, 4                  # 연석 윗면 0.10 → 디딤 −0.125 · −0.35 · −0.575 · −0.80 → 땅 −0.98 ~ −1.06(맨땅 probe — 셋이면 마지막 단 45 cm)
HS_DEG = 18.0                                        # 계단 반폭(방위) — 큰길 폭 4 m + 화단 끝까지
WALL_DEG = 15.0                                      # 축대 한 조각 반폭(30° 조각)
BEDWALL_DEG = 7.5
BATTER = 0.12                                        # 축대 비탈 — DEEP 에서 겉면이 이만큼 나온다


def clear():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete()


def steps():
    kit = Kit("SM_Tower_CourtSteps", seed=SEED)
    rng = random.Random(SEED)
    surf = Surface(R=CURB_R, b_center=0.0)
    half = math.radians(HS_DEG) * CURB_R
    for k in range(1, N_TREAD + 1):
        top = CURB_TOP - k * RISE
        d0, d1 = (k - 1) * RUN + 0.004, k * RUN - 0.004
        # 단마다 돌 길이를 엇갈려 줄눈이 한 줄로 서지 않게
        s = -half
        cuts = [s]
        while s < half - 1e-6:
            ln = rng.uniform(0.8, 1.35)
            if half - (s + ln) < 0.45:
                ln = half - s
            s += ln
            cuts.append(s)
        if k % 2 == 0 and len(cuts) > 2:
            sh = rng.uniform(0.25, 0.45)
            cuts = [cuts[0]] + [c + sh for c in cuts[1:-1] if c + sh < half - 0.3] + [cuts[-1]]
        for a, b in zip(cuts, cuts[1:]):
            # 디딤돌(윗켜 0.225) + 밑 찬 돌(땅 밑) — 윗켜만 다듬은 돌 색, 밑은 기단 색(묻혀 거의 안 보임)
            block(kit, surf, a + 0.008, b - 0.008, top - RISE + 0.006, top, d0, d1, rng, mat="StoneTint", tint=pick(PALETTE_DRESSED, rng), bevel=0.025)
            block(kit, surf, a + 0.008, b - 0.008, DEEP, top - RISE - 0.006, d0, d1, rng, mat="StoneTint", tint=pick(PALETTE_BASE, rng), bevel=0.02)
    return kit.build()


def battered(name, r_face, top, half_deg, seed):
    kit = Kit(name, seed=seed)
    rng = random.Random(seed)
    surf = Surface(b_center=0.0, R_of_z=lambda z: r_face + BATTER * max(0.0, (top - z) / (top - DEEP)))
    half = math.radians(half_deg) * r_face
    zs = course_heights(DEEP, top, 0.42, 0.34, rng)
    ashlar(kit, surf, -half, half, zs, rng, length=(0.7, 1.3), chip_of=lambda a, b, za, zb: 0.45, depth=0.3, mat="StoneTint", palette=PALETTE_BASE)
    return kit.build()


def end_wall():
    kit = Kit("SM_Tower_BedEndWall", seed=SEED + 7)
    rng = random.Random(SEED + 7)
    flat = Surface(flat=True)
    zs = course_heights(DEEP, BED_BOT + 0.01, 0.42, 0.34, rng)
    for za, zb in zip(zs, zs[1:]):
        s = 9.40
        while s < 10.74 - 1e-6:
            ln = min(rng.uniform(0.5, 0.9), 10.74 - s)
            if 10.74 - (s + ln) < 0.25:
                ln = 10.74 - s
            block(kit, flat, s + 0.006, s + ln - 0.006, za + 0.006, zb - 0.006, -0.15, 0.15, rng, mat="StoneTint", tint=pick(PALETTE_BASE, rng), bevel=0.02)
            s += ln
    return kit.build()


clear()
objs = [steps(),
        battered("SM_Tower_CourtWall", CURB_R - 0.02, CURB_BOT + 0.02, WALL_DEG, SEED + 3),
        battered("SM_Tower_BedWall", BED_OUT - 0.02, BED_BOT, BEDWALL_DEG, SEED + 5),
        end_wall()]
for obj in objs:
    kit_common.export_glb(obj, os.path.join(OUT, obj.name + ".glb"))
    print(f"[court_rim] {obj.name} → {os.path.join(OUT, obj.name + '.glb')} 면 {len(obj.data.polygons)}")
