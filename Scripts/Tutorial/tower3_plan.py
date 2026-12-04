# 마법탑 리디자인(안 1-나 · 외관 A 「빛고리 등대탑」 · 비례 다 안 Q368 — 기단 Ø50 · 대홀 18 m) 평면 자료 — 한 곳에만 적고 셋이 같이 읽는다:
#   art/tools/tower_kit/kit_tower3.py(블렌더 뼈대 키트 · 충돌) · Scripts/Tutorial/tower3_apply.py(L_OpenBeta 배치 · 게임 액터) · Scripts/QA/check_tower3_walk.py(걸어서 통과 검사).
# 정본 문서: docs/art/tower-redesign.md(4판 12층 · 3.5판 동선 · Q351), 치수 출처 art/tower-redesign/make_structure.py OPT1 · _opt1b().
# 옛 탑(2 · 3판)은 tower2_plan.py — 되돌리기용으로 남긴다.
#
# 파이썬만(unreal · bpy 없음). 단위 m.
# 좌표: 탑 가운데 원점, **+X = 북(정문) · +Y = 동**(L_OpenBeta 월드 그대로, 탑 Yaw 0). 각 = **나침반 방위**(0 = 북, 90 = 동, 180 = 남 = 바다, 270 = 서).
#   점(r, 방위) = (r cos 방위, r sin 방위). z = 탑 기준 높이 — **0 = 대홀 바닥 = 곶 평지 + 3 m**(월드 Z 4,800 cm, main 승인 2026-12-02).
import math
import os

# ─────────────── 기준 ───────────────
GROUND_Z = -3.0          # 곶 평지(탑 기준) — 대홀 바닥이 3 m 위(Q351)
WORLD_Z0_CM = 4800.0     # 탑 기준 0 의 월드 Z(cm) — 평지 4,500 + 300. apply 는 맵의 Tut_Yard 높이 + 300 으로 다시 잰다

# ─────────────── 덩어리(외형 — Q320 · Q321 결정, make_structure.py 와 같은 값) ───────────────
# 다 안(Q368 답 2026-12-02 「기단을 넓히고 홀을 웅장하게」): 기단 Ø38 → Ø50, 대홀 천장 14 → 18 m(높이 ÷ 지름 0.38 — 14 · 18 · 22 m 견줌은
# docs/art/tower-redesign.md 「다 안 뼈대」). 기단 위 높이는 모두 +4 m(DZ) — **층 id(S14 · S19 …)는 1 단계 높이 이름 그대로 둔다**(코드 · 태그가 id 로 찾는다).
DZ = 4.0
TALUS_R0, TALUS_R1 = 27.0, 25.0      # 밑동 비탈 반지름(땅 → 대홀 바닥 높이) — 비탈 Ø54
BASE_R, BASE_WALL = 25.0, 1.5        # 기단 바깥 반지름 · 벽 두께(안쪽 면 23.5 — 대홀 Ø47)
BASE_TOP = 18.0                      # 기단 지붕 = 테라스 바닥 = 대홀 천장
PARAPET_H, PARAPET_T = 1.2, 0.45     # 흉벽(테라스 · 회랑) — 떨어짐 막이(충돌) 높이
PARAPET_VIS = 1.0                    # 테라스에서 보이는 난간 높이(main 12-03 — 거실에서 바다 수평선이 보이게, 충돌은 그대로)
# 거실층 안(Q375 사용자 12-03 「추천대로」 = 다, docs/art/tower-redesign.md 「18 m 거실층 구조」) — 이 값 하나만 바꾼다(환경 변수 GRIM_S14_PLAN= 로 잠깐 옛 값):
#   None = 12-03 앞의 옛 뼈대 · "ga" = 몸 밑동 Ø25 그대로 + 새 거실 구조 · "da" = Ø28 에서 70 m 까지 곧게 좁아짐 + 새 거실 구조
S14_PLAN = os.environ.get("GRIM_S14_PLAN", "da") or None
SHAFT_R_FOOT, SHAFT_R, SHAFT_WALL = (14.0 if S14_PLAN == "da" else 12.5), 11.0, 1.0   # 몸 바깥 반지름(14 m 에서 12.5 → 24 m 에서 11, 등대 곡선)
FLARE_TOP = (66.0 if S14_PLAN == "da" else 24.0) + DZ
TAPER = "linear" if S14_PLAN == "da" else "flare"                      # "flare" = 밑동만 벌어진 등대 곡선(지금 맵) · "linear" = 밑동 → FLARE_TOP 곧은 빗면(원화 ext-a2, 거실층 구조안)
CORBEL_Z0, CORBEL_Z1 = 66.0 + DZ, 68.0 + DZ    # 까치발 띠
GALLERY_FLOOR = 70.0 + DZ            # 바깥 회랑 바닥(= 등실 바닥)
GALLERY_R = 13.0                     # 바깥 회랑 반지름(지름 26)
LANTERN_Z0, LANTERN_Z1, LANTERN_R = 70.0 + DZ, 77.0 + DZ, 8.0   # 유리 등실
ROOF_Z = 84.0 + DZ                   # 원뿔 지붕 꼭대기
ARMIL_Z, ARMIL_R = 86.0 + DZ, 11.0   # 큰 혼천의 Ø22(꾸밈 비례 — 등실을 감싼다, 꼭대기 약 101 m)
RINGS = [(30.0 + DZ, 19.0, 14.0), (44.0 + DZ, 17.5, -12.0), (56.0 + DZ, 16.0, 10.0)]   # 떠 있는 룬 고리(높이, 반지름, 기울기°) — 충돌 없음. 꾸밈 비례 자리표(몸에서 5 ~ 8 m 떨어져 더 기울게 — main 12-02 「몸에 감긴 비탈처럼」)
RING_BAND = (0.6, 2.6)               # 고리 띠 두께 · 폭(굵은 금빛 고리 띠 — 꾸밈 비례, 몸 폭의 0.11)
BARTIZAN = dict(bearing=150.0, z0=BASE_TOP, z1=34.0 + DZ, roof=41.0 + DZ, r=3.2, level="S14")   # 망루(몸 중간 — 테라스 위에 서서 몸에 붙음), 거실층(18 m)에서 들어간다
SLAB_T = 0.4                         # 층 바닥 두께(윗면 = 층 높이)

# ─────────────── 대홀(0 ~ 14 m) ───────────────
HALL_R = BASE_R - BASE_WALL          # 17.5 — 대홀 안쪽 면
# 셋째 홀 배치(main 12-03, 사용자 「기둥이 가운데 있지 않고 벽면을 따라서」 · 「천장이랑 기둥이 곡선으로 이어지는 아치형」 — 원화 int-hall-r3 · int-mezz-r2):
# 홀로 선 기둥 0. 기둥은 모두 바깥벽에서 안으로 내민 벽 기둥(벽과 한 덩이) — 큰 창 셋(175 · 215 · 255°) 사이 · 정문 칸(340 ~ 20°) 양옆, 회랑 칸 45°, 위층 계단 칸 65°.
# 첫 판(r 11.5 ~ 12.5 몸 받침 고리) · 둘째 판(r 17.2 ~ 18.4 회랑 앞 기둥 열)은 지웠다 — docs/art/tower-redesign.md 「셋째 홀 배치」.
PILLARS = dict(bearings=[20.0, 65.0, 110.0, 155.0, 195.0, 235.0, 275.0, 340.0], r=21.75, size=1.8)   # r = 가운데(그림 · 검사용), size = 폭
PILLAR_R0, PILLAR_R1 = 20.0, BASE_R - BASE_WALL     # 벽 기둥 앞면 r 20 → 바깥벽 안쪽 면(3.5 m 내밂)
PIER = dict(shaft_w=1.2, shaft_proud=0.6, corner=0.3, base_h=0.9, base_proud=0.2, cap_h=0.5, cap_proud=0.9, cap_w=2.1,
            passage=dict(r=(20.25, 23.35), z0=0.0, spring=1.6))   # 묶음 기둥 덩어리: 앞 붙임 기둥(폭 1.2 · 0.6 내밂 = 갈빗대 안 켜, main 12-03 「갈빗대를 기둥과 같은 급으로」) · 모서리 붙임 기둥 · 받침 · 머리 / 회랑 높이 아치 통로(회랑 바닥 + 1.6 에서 반원, 꼭대기 12.15 — 캡슐 어깨가 걸리지 않게)
VAULT = dict(spring=12.45, crown=17.0, bay_crown=17.0, web=0.3, rib_depth=1.05)   # 벽 기둥 머리(= 큰 창 아치 시작) → 곡선 갈빗대 → 둥근 구멍 테(r 8, 17 m). 칸 둥근 천장(회랑 위 · 창 칸 위) 꼭대기 17 m
ARCADE_CROWN = 8.4 - 0.5             # 회랑 밑 아치(벽 기둥 사이, 한 칸 한 아치) 꼭대기 — 회랑 바닥 9 m 밑
ARCADE_SPRING = 1.6                  # 회랑 밑 아치 시작 높이(타원 — 45° 칸도 65° 계단 칸도 같은 시작 · 꼭대기)
ARCADE_T = 0.6                       # 회랑 밑 아치 벽 두께(r 20 ~ 20.6)
RIBS = dict(depth=VAULT["rib_depth"], width=PIER["shaft_w"], outer_w=PILLARS["size"], outer_proud=0.3)   # 갈빗대 두 켜: 안 켜 = 앞 붙임 기둥(폭 1.2 · 볼트 면에서 0.6), 바깥 켜 = 벽 기둥 몸 폭(1.8 · 0.3) — 기둥 머리 → 갈빗대 → 둥근 구멍 테가 한 덩어리 줄
BAY_ARCH = dict(front=PILLAR_R0 - PIER["shaft_proud"], back=PILLAR_R0 + 0.45, depth=0.75)   # 칸 사이 가로 아치(벽 기둥 ↔ 벽 기둥, 칸 둥근 천장 앞 가장자리) — 앞면은 붙임 기둥 앞면 줄, 깊이 0.75
STAIR_MASS = dict(soffit=1.1, stringer_t=0.32, stringer_drop=0.25, clear=2.2)   # 큰 계단 · 위층 계단 덩어리(main 12-03 「얇은 판으로 떠 있다」): 디딤 밑 두께 1.1 m 매끈한 밑면 + 양 옆판(0.32, 밑면보다 0.25 더), 밑면이 바닥 위 2.2 m 안인 곳은 바닥까지 채움
BALUSTRADE = dict(plinth_h=0.2, coping_h=0.14, w=0.34, post_w=0.42, pitch=2.6, bar=0.12, bar_pitch=0.3)   # 보이는 난간 비례(원화 int-mezz-r2 난간 — 받침 · 손 얹는 갓돌 · 기둥머리, 사이는 네모 막대 0.12 m · 0.3 m 간격 = 꾸밈 단계에 깎은 난간동자로). 충돌은 통 벽 그대로
WELL_R = 4.5                         # 우물(지름 9) — 대홀 천장 14 m 부터 등실까지
MAGIC_CIRCLE_R = 4.0                 # 대홀 바닥 여섯 속성 마법진(단순한 꼴)
LIGHT_PILLAR_R = 0.7                 # 빛기둥(빛 재질 원통, 지하 1층 룬 기관 → 혼천의)
# 정문 칸 = 작은 문 + 발코니 + 윗창 한 줄(사용자 12-03 「2 ㄱㄱ」 — docs/art/tower-redesign.md 「정문 칸」). 문 아치(테 포함 8.2)는 발코니 밑면(8.6)보다 0.4 m 아래
GATE_WINDOW = dict(width=7.5, z0=10.0, spring=12.45)      # 발코니 위 큰 창 — 폭 · 아치 시작은 남쪽 큰 창과 같다. 문과 윗창을 함께 두르는 바깥 큰 테는 kit_tower3_stone
DOOR = dict(bearing=0.0, width=4.8, top=7.8, sill=1.5, frame=0.4)  # 정문(아치 폭 4.8 · 문턱 +1.5 ~ 꼭대기 7.8, 안팎 테돌 0.4)
ENTRY = dict(r0=15.5, width=8.4, z=1.5, step_run=0.5)   # 정문 안 문턱 단(r 15.5 ~ 23.5, +1.5 m — 기둥 고리 사이를 지나 회랑 가장자리보다 안쪽까지) → 대홀로 내려가는 계단(r 12.5 ~ 15.5)
GRAND_WINDOWS = [175.0, 215.0, 255.0]                   # 큰 아치 창(바다 · 해안 · 서쪽 들) — 정문에서 마주 본다
GRAND_WIN = dict(width=7.5, z0=1.0, spring=12.45)       # 다 안 큰 창 7.5 m — 아치 꼭대기 = spring + 폭/2 = 16.2(천장 18 m 바로 밑)
SIDE_WINDOWS = [330.0, 30.0]                            # 정문 옆 땅 쪽 창(연못 · 부유석 / 풍차 · 밀밭) — 중이층(9 m) 밑
SIDE_WIN = dict(width=5.4, z0=1.0, spring=5.6)          # 사용자 12-03 「연구안 크기로」 — 5.4 × 7.3 m, 머리 8.3(회랑 밑면 8.6)
STONE_BAND = dict(top=17.6, string=12.45, seam=20.0, shell_gap=0.035, side_k=0.8, door_k=0.9)   # 2b 차례 1 — 기단 바깥 돌: 윗끝(테라스 바닥 밑) · 층 띠 윗면(아치 시작 높이) · 이음 방위 · 뼈대 면에서 돌까지(줄눈 깊이) · 옆 창 · 정문 테 크기 배율
FRONT_STEPS = dict(width=8.0, rise=0.25, run=0.4)       # 정문 앞 계단(땅 −3 → 문턱 +1.5, 18 단 · 7.2 m)

# 중이층(9 m) — 벽 기둥 사이 칸에 걸린 발코니(셋째 홀 배치): 난간이 벽 기둥 앞면(r 20)과 같은 줄, 바닥은 바깥벽까지(r 20 ~ 23.5).
#   회랑 길은 벽 기둥에 뚫은 아치 통로로 칸끼리 잇는다. 방 벽 · 문은 없다 — 회랑 칸(촛불 공부방 · 상점 · 고치기)은 벽 쪽이 열린 칸(원화 int-mezz-r2).
#   큰 창 셋 칸(WINDOW_BAY)은 회랑 없이 두 층 트임. 정문 칸 위는 바깥벽에 붙은 얇은 다리, 서쪽 칸(275 ~ 340°)은 위층 계단.
MEZZ_Z = 9.0
MEZZ_WALK_R = (PILLAR_R0, 21.8)      # 회랑 길(난간 쪽) — 벽 기둥 통로를 지난다
MEZZ_ROOM_R = (21.8, HALL_R)         # 회랑 칸 벽 쪽(작업대 · 진열대 자리)
WINDOW_BAY = (155.0, 275.0)          # 큰 창 셋 칸(벽 기둥 155 ~ 275°) — 회랑 없음
STAIR_BAY = (275.0, 340.0)           # 위층 계단 칸
ENTRY_BRIDGE = dict(r=(21.8, HALL_R), half=20.0)   # 정문 칸(340 ~ 20°) 위 바깥벽에 붙은 얇은 다리(폭 1.7 m) — 벽 기둥 340 · 20° 통로로 이어진다
MEZZ_ROOMS = [                       # 회랑 칸(문 = 칸 가운데 — 걷기 검사가 회랑 길에서 칸 벽 쪽까지 간다)
    dict(id="CandleRoom", ko="촛불 공부방 칸", a0=20.0, a1=65.0, door=42.5),
    dict(id="Shop", ko="상점 칸", a0=65.0, a1=110.0, door=87.5),
    dict(id="Repair", ko="고치기 칸", a0=110.0, a1=155.0, door=132.5),
]

# 대홀 계단(기둥 고리 안쪽 r 8.5 ~ 11, 폭 2.5): 지하 1층(−6) ← 약 223° ··· 153°(0 m) → 36°(9 m) 계단참 → 22° … 정문 위 … 약 276°(18 m)
HALL_STAIR_R = (8.5, 11.0)           # 지하 1층으로 내려가는 계단만(대홀 바닥 구멍) — 대홀 → 중이층 · 거실 계단은 홀 가장자리(GRAND_STAIR · UPPER_STAIR)
STAIR_SLOPE = 0.5                    # 오름 / 걸음(26.6°) — 캐릭터 걷기 한도 44.8° 안
STEP_RISE = 0.25                     # 디딤 한 단(MaxStepHeight 0.45 안)
HALL_STAIR_START = 120.0
HALL_LANDING_DEG = 14.0              # 9 m 계단참(약 2.4 m)
MEZZ_BRIDGE = (30.0, 42.0)           # 큰 계단 9 m 계단참 → 회랑 난간 틈(계단참이 회랑 앞면에 바로 붙는다)


def hall_stair_rmid():
    return sum(HALL_STAIR_R) / 2


def span_deg(rise, r_mid, slope=STAIR_SLOPE):
    """오름 rise(m)를 경사 slope 로 오르는 데 드는 각(도) — 반지름 r_mid 에서"""
    return math.degrees(rise / slope / r_mid)


MEZZ_LANDING = (28.0, 45.0)          # 큰 계단 9 m 계단참
GRAND_STAIR = dict(r=(16.6, 19.35), top=45.0)   # 대홀 → 9 m 회랑: 벽 기둥 앞면(붙임 기둥 r 19.4)을 따라 휘어 오르는 큰 계단(동쪽, 폭 2.75) — 원화 int-hall-r3 의 벽 따라 오르는 계단. 밑은 기둥 없이 두꺼운 덩어리 · 낮은 곳은 바닥까지 채움(STAIR_MASS)
UPPER_STAIR = dict(r=(20.6, 23.1), bottom=334.0)   # 9 → 18 m: 서쪽 칸(275 ~ 340°) 바깥벽을 따라 남쪽으로 — 정문 위 다리에서 바로 오른다. 꼭대기(약 287°)는 기단 지붕 테라스(테라스 문 315° → 거실)
B1_STAIR = dict(top=152.8, bottom=223.3)            # 지하 1층 계단(대홀 바닥 구멍 r 8.5 ~ 11)
HALL_HUB_DEG = 11.0                  # 0 m 갈림(1층 줄 아래 끝 ~ 지하 1층 줄 위 끝, 대홀 바닥 높이 약 2 m)


def hall_flights():
    """[(이름, 아래 끝 방위, 위 끝 방위, 아래 z, 위 z, (r0, r1))] — 지하 1층 줄(바닥 구멍) · 큰 계단(대홀 → 9 m, 기둥 고리 안쪽) · 위층 계단(9 → 18 m, 서쪽 회랑 방)"""
    g = GRAND_STAIR
    g_bot = g["top"] + span_deg(MEZZ_Z, sum(g["r"]) / 2)
    u = UPPER_STAIR
    u_top = u["bottom"] - span_deg(BASE_TOP - MEZZ_Z, sum(u["r"]) / 2)     # 셋째 배치: 남쪽(방위가 줄어드는 쪽)으로 오른다
    return [("B1", B1_STAIR["bottom"], B1_STAIR["top"], B1_Z, 0.0, HALL_STAIR_R),
            ("F1", g_bot, g["top"], 0.0, MEZZ_Z, g["r"]),
            ("M1", u["bottom"], u_top, MEZZ_Z, BASE_TOP, u["r"])]


# ─────────────── 지하 1층(−6 ~ 0 m) ───────────────
B1_Z = -6.0
B1_ROOM_R = (11.5, 17.5)             # 방 고리 — 다 안에서도 깊이 그대로(바깥 r 17.5 ~ 23.5 는 기초 · 벽) — 안쪽(r < 11.5)은 계단 홀 · 룬 기관 둘레(대홀 계단이 이어 내려온다)
RUNE_ENGINE_R = 4.0                  # 마법진 밑 룬 기관(낮은 둘레 벽 · 빛기둥 뿌리)
B1_ROOMS = [
    dict(id="Kitchen", ko="주방 · 식당", a0=-40.0, a1=50.0, door=5.0),
    dict(id="Storage", ko="저장고", a0=50.0, a1=120.0, door=85.0),
    dict(id="CreatureRoom", ko="사육실", a0=120.0, a1=200.0, door=160.0),
    dict(id="TrialRoom", ko="수련실 · 시험의 방", a0=200.0, a1=320.0, door=260.0, combat=True),
]

# ─────────────── 몸(14 ~ 70 m) — 한 층 = 우물 · 우물 안 나선 계단 · 회랑 고리 · 방 고리 ───────────────
WELL_STAIR_R = (3.2, WELL_R)         # 우물 안쪽 가장자리 계단(폭 1.3)
GALLERY_RING_R = (WELL_R, 6.0)       # 회랑 고리(폭 1.5, 우물 쪽 난간)
ROOM_R0 = 6.0                        # 방 안쪽 벽(회랑 쪽)
FLOOR_H = 5.0
WELL_FLIGHT_DEG = 149.0              # 한 층 계단(10 m, 경사 0.5) — 3.5판 동선도
WELL_LANDING_DEG = 31.0              # 계단참(2 m)
DOOR_W, DOOR_H = 1.6, 2.6
WIN_W, WIN_Z0, WIN_Z1 = 2.4, 1.0, 3.6   # 몸 세로 창(방마다) — 다 안 몸 유리창 줄 폭 2.4 m
OCULUS_R = 8.0                       # 대홀 천장(= 거실층 바닥)의 둥근 구멍 Ø16 — 우물(Ø9)보다 크게, 거실은 그 둘레 발코니(r 8 ~ 11.5)

# 18 m 거실층 구조안(main 12-03 「대홀과 같은 수준으로 구조부터」) — S14_PLAN 으로 켠다. 그 전까지 키트 · 맵은 옛 뼈대.
#   벽 기둥 열둘(15 + 30k°) → 갈빗대 → 우물 테. 칸 열둘: 바다 쪽 큰 아치 문(210°) · 문 셋(0 · 90 · 270°) · 망루(150°) · 벽난로(240°) · 창 여섯. 높이는 바닥에서
LOUNGE_DRAFT = dict(
    piers=[15.0 + 30.0 * k for k in range(12)],
    pier=dict(w=1.0, proud=0.4, shaft_w=0.6, shaft=0.22, base_h=0.55, cap_h=0.35),
    vault=dict(spring=2.5, bay=4.42, crown=4.5, ring_r=5.0),
    sea=dict(b=210.0, w=5.0, spring=1.9, rise=2.2),
    doors=[0.0, 90.0, 270.0], door=dict(w=2.2, spring=2.0, rise=1.1),
    windows=[30.0, 60.0, 120.0, 180.0, 300.0, 330.0], window=dict(w=2.6, z0=0.9, spring=2.3, rise=1.2),
    fire=dict(b=240.0, w=3.2, d=0.9, h=2.0, hole=1.7),
    bridge=dict(w=2.4, drop=0.75),
)
LOUNGE = LOUNGE_DRAFT if S14_PLAN else None
# 거실층 노출(main 12-03 「벽난로 앞에서 아치 너머 바다가 보이게」): 밝은 쪽(화면에서 밝기 85 ~ 98 %)에 맞춰 재고, 어두운 실내는 국소 노출로 끌어올린다.
# 하한 · 상한을 묶지 않아 낮 · 해질녘 · 밤에 같은 값이 통한다. 놓는 곳은 tower3_apply.room_look
LOUNGE_LOOK = {"auto_exposure_min_brightness": -1.0, "auto_exposure_low_percent": 85.0, "auto_exposure_high_percent": 98.0,
               "local_exposure_highlight_contrast_scale": 0.6, "local_exposure_shadow_contrast_scale": 0.5}
# 대홀 빛(2026-12-03): 등불이 10 이던 때는 자동 노출이 어둠에 맞춰 하한까지 올라가, 창 밖 밤하늘이 낮처럼 파랗고 낮 창은 하얗게 날아갔다. 등불을 바깥 밤하늘보다 밝게 두고 노출 하한을 올린다
HALL_LAMPS = dict(window=120.0, center=45.0, center_at=(8.0, (93.5, 213.5, 333.5), 850),     # 가운데 등 셋(반지름 m, 방위, 높이 cm) — 하나가 한가운데 있으면 9 m 회랑 원판에 선 사람이 하얗게 탄다
                  fills={0.0: 9.0, 42.0: 45.0, 88.0: 45.0, 132.0: 45.0, 308.0: 45.0}, fill_r=16.5, fill_radius=900.0)     # 창 셋 안쪽 · 가운데(그림자 켬 — 벽 · 천장 너머로 새지 않게), 회랑 밑 채움 다섯(벽에 못 미치는 반경)
LOUNGE_LAMP = 60.0         # 거실 채움 빛(6 이던 때는 대홀과 같은 까닭으로 바다 문 밖 밤하늘이 낮처럼 보였다) — 그림자 켬
DORM_LAMP = 30.0           # 기숙사 채움 빛 여섯(긴 방 둘씩 · 작은 방 하나씩, 그림자 켬) — 거실과 같은 까닭으로 밤하늘보다 밝게
HALL_LOOK = {"auto_exposure_min_brightness": -0.3, "local_exposure_shadow_contrast_scale": 0.75}
FIRE_AT = (0.45, LOUNGE["fire"]["b"]) if LOUNGE else (0.9, 60.0)      # 벽난로 불 자리(바깥벽에서 안으로 m, 방위) — 새 구조면 화덕 구멍 속


def r_out(z):
    """몸 바깥 반지름 — 14 m 에서 12.5, 24 m 에서 11(등대 곡선, 사인 이징)"""
    if z <= BASE_TOP:
        return SHAFT_R_FOOT
    if z >= FLARE_TOP:
        return SHAFT_R
    t = (z - BASE_TOP) / (FLARE_TOP - BASE_TOP)
    if TAPER == "linear":
        return SHAFT_R_FOOT + (SHAFT_R - SHAFT_R_FOOT) * t
    return SHAFT_R + (SHAFT_R_FOOT - SHAFT_R) * (0.5 + 0.5 * math.cos(math.pi * t))


def r_in(z):
    return r_out(z) - SHAFT_WALL


# 몸에 딸린 것은 몸 반지름을 따라간다: 망루 가운데(윗끝에서 몸 벽에 0.6 m 묻힘) · 떠 있는 고리(몸에서 떨어진 거리 그대로)
BARTIZAN["c"] = r_out(BARTIZAN["z1"]) + BARTIZAN["r"] - 0.6
RINGS = [(z, round(r + r_out(z) - SHAFT_R, 2), tilt) for z, r, tilt in RINGS]


# id, 바닥 높이, 이름, 방(a0, a1, id, 한글, 문 방위 또는 None)
LEVELS = [
    ("S14", 14.0 + DZ, "견습생 거실 · 테라스층", [(0.0, 360.0, "Lounge", "견습생 거실 · 전망 휴게실", None)]),
    ("S19", 19.0 + DZ, "기숙사", [(20.0, 160.0, "Dorm1", "기숙사 1", 90.0), (160.0, 200.0, "Wash", "씻는 곳", 180.0),
                             (200.0, 340.0, "Dorm2", "기숙사 2", 270.0), (340.0, 380.0, "Locker", "공용 보관함", 0.0)]),
    ("S24", 24.0 + DZ, "연금실", [(0.0, 360.0, "Alchemy", "연금실", None)]),
    ("S29", 29.0 + DZ, "온실", [(0.0, 360.0, "Greenhouse", "온실", None)]),
    ("S34", 34.0 + DZ, "공부방 · 기록실", [(0.0, 180.0, "Study", "공부방", 90.0), (180.0, 360.0, "Archive", "기록실", 270.0)]),
    ("S39", 39.0 + DZ, "빈 층(나중 스승 연구실, Q235)", [(0.0, 360.0, "Spare", "빈 층", None)]),
    ("S44", 44.0 + DZ, "옛 스승들의 방", [(0.0, 360.0, "Gallery", "옛 스승들의 방", None)]),
    ("S49", 49.0 + DZ, "서고 위층", [(0.0, 360.0, "LibraryUpper", "서고 위층", None)]),
    ("S54", 54.0 + DZ, "스승(마렌)의 서재", [(0.0, 360.0, "MasterStudy", "스승의 서재", None)]),
    ("S59", 59.0 + DZ, "스승의 방 · 봉인실(망루 입구)", [(0.0, 200.0, "MasterBed", "스승의 방", 100.0), (200.0, 360.0, "Relic", "봉인실", 280.0)]),
    ("S64", 64.0 + DZ, "공방(꾸밈 자리)", [(0.0, 360.0, "Workshop", "공방", None)]),
]
LEVEL_Z = {lid: z for lid, z, _, _ in LEVELS}

# 23 m 기숙사층 구조안(main 12-03 「다음 층」, 원화 int-dorm-r2) — Q385 답 「나」(12-03). GRIM_S19_PLAN 을 빈 값으로 주면 옛 뼈대.
#   "ga" = 거실 벽 기둥 줄(30° 열둘)에 맞춘 넓은 침대 칸 · "na" = 원화처럼 촘촘한 침대 칸(18° 스물, 폭 약 4 m). 높이는 바닥에서
#   ribs = 갈빗대 · 침대 칸막이 자리(off + step k), rooms = 방 경계 · 문 방위, beds = 침대 칸 가운데(기숙사 1 · 2 순서)
S19_PLAN = os.environ.get("GRIM_S19_PLAN", "na") or None
_DORM = dict(spring=2.95, crown=4.42, ring_r=ROOM_R0 + 0.3, rib_w=0.36, rib=0.2, corbel=0.55, cornice=0.18,
             door=dict(w=1.8, spring=1.9, rise=0.9), post=2.75, post_h=2.55, rail_h=2.42)
DORM_DRAFTS = dict(
    ga=dict(_DORM, step=30.0, off=15.0, rooms=dict(Dorm1=(15.0, 165.0, 142.0), Wash=(165.0, 195.0, 180.0), Dorm2=(195.0, 345.0, 218.0), Locker=(345.0, 375.0, 0.0)),
            beds=[120.0, 90.0, 60.0, 30.0, 240.0, 270.0, 300.0, 330.0], win=dict(w=1.5, z0=1.15, spring=1.72, rise=0.75)),
    na=dict(_DORM, step=18.0, off=9.0, rooms=dict(Dorm1=(27.0, 153.0, 135.0), Wash=(153.0, 207.0, 180.0), Dorm2=(207.0, 333.0, 225.0), Locker=(333.0, 387.0, 0.0)),
            beds=[108.0, 90.0, 72.0, 54.0, 252.0, 270.0, 288.0, 306.0], win=dict(w=1.0, z0=1.15, spring=1.97, rise=0.5)),
)
DORM = DORM_DRAFTS.get(S19_PLAN)
if DORM:
    LEVELS = [lv if lv[0] != "S19" else (*lv[:3], [(*DORM["rooms"][rid][:2], rid, ko, DORM["rooms"][rid][2]) for _a0, _a1, rid, ko, _d in lv[3]]) for lv in LEVELS]


def dorm_window_bearings():
    """침대 칸 가운데마다 창 하나 — 망루가 붙은 곳은 뺀다(키트 · 층 지도가 같이 쓴다)"""
    half = math.degrees((BARTIZAN["r"] + DORM["win"]["w"] / 2 + 0.2) / BARTIZAN["c"])
    out = [(DORM["off"] + DORM["step"] * (k + 0.5)) % 360.0 for k in range(round(360.0 / DORM["step"]))]
    return [a for a in out if abs((a - BARTIZAN["bearing"] + 180.0) % 360.0 - 180.0) > half]


TOP_LEVEL = ("S70", LANTERN_Z0, "꼭대기 유리 등실(관측)")
STUDY_BALCONY = dict(level="S54", bearing=200.0, depth=1.6, width=2.4)   # Q323 — 뼈대엔 54 m 서재 발코니 하나(문 구멍 + 받침 판)
TERRACE_DOORS = [20.0, 110.0, 200.0, 315.0] if not S14_PLAN else [0.0, 90.0, 210.0, 270.0]                              # 다 안: 290° 는 대홀 계단 끝 구멍(약 276 ~ 295°) 위라 315° 로                              # 14 m 거실 → 기단 지붕 테라스


def windows(lid):
    """몸 층의 세로 창 방위 — 방마다 바깥벽 가운데 · 넓은 방은 여럿. 망루 · 테라스 문 · 발코니 자리는 비운다"""
    z = LEVEL_Z[lid]
    out = []
    for a0, a1, rid, _ko, _d in next(lv[3] for lv in LEVELS if lv[0] == lid):
        span = a1 - a0
        n = max(1, int(round(span / 45.0)))
        for k in range(n):
            out.append((a0 + span * (k + 0.5) / n) % 360.0)
    blocked = []
    if lid == "S14":
        blocked += TERRACE_DOORS
    if lid == STUDY_BALCONY["level"]:
        blocked.append(STUDY_BALCONY["bearing"])
    if BARTIZAN["z0"] - 1 <= z <= BARTIZAN["z1"]:
        blocked.append(BARTIZAN["bearing"])
    return [a for a in out if all(abs(((a - b) + 180) % 360 - 180) > 9 for b in blocked)]


def well_landing(z):
    """그 층 계단참의 방위(가운데, 반폭) — 내려오는 계단이 끝나는 곳부터 31°. 14 · 24 · … 는 북쪽, 19 · 29 · … 는 남쪽 언저리(3.5판),
    한 층 계단이 꼭 149° 가 아니라(10 m ÷ r 3.85) 위로 갈수록 몇 도씩 돈다. 14 m 는 북(0°). 등실(70)은 마지막 6 m 계단 끝"""
    if abs(z - BASE_TOP) < 1e-6:
        return 0.0, WELL_LANDING_DEG / 2
    for lo, hi, a0, a1 in well_flights():
        if abs(hi - z) < 1e-6:
            return (a1 + WELL_LANDING_DEG / 2) % 360.0, WELL_LANDING_DEG / 2
    return None


def well_flights():
    """[(z 아래, z 위, 방위 시작, 방위 끝)] — 방위는 늘어난다(위에서 보아 시계 방향). 마지막은 64 → 70(6 m)"""
    out = []
    zs = [z for _, z, _, _ in LEVELS] + [LANTERN_Z0]
    a = WELL_LANDING_DEG / 2
    rm = sum(WELL_STAIR_R) / 2
    for lo, hi in zip(zs[:-1], zs[1:]):
        span = span_deg(hi - lo, rm)
        out.append((lo, hi, a, a + span))
        a = a + span + WELL_LANDING_DEG
    return out


def lantern_landing():
    return well_landing(LANTERN_Z0)


# ─────────────── 떠오르는 원판(Q347) ───────────────
DISC = dict(radius=2.6, thickness=0.3, speed=6.0, bridge=0.6)    # 지름 5.2 m · 초당 6 m · 빛 다리 0.6 m(원판 가장자리 → 계단참 r 3.2)


DISC_HOLE_R = 2.65                   # 대홀 바닥 구멍(원판이 지하 1층으로 내려간다 — 평소에는 원판이나 덮개가 막는다, Q387)
DISC_GALLERY_B = 33.5                # 9 m 회랑: 큰 계단 계단참 안쪽 난간 틈(긴 빛 다리)
DISC_GALLERY_GAP = (30.9, 36.1)      # 그 난간 틈 1.5 m


def disc_stops():
    """[(z, 빛 다리 방위 또는 None, 계단참 안쪽 반지름)] — 낮은 곳부터: 지하 1층(룬 기관) · 대홀(마법진) · 9 m 회랑 · 몸 층마다 · 등실"""
    r = WELL_STAIR_R[0]
    out = [(B1_Z + DISC["thickness"] + 0.02, None, r), (0.0, None, r), (MEZZ_Z, DISC_GALLERY_B, GRAND_STAIR["r"][0])]
    for _, z, _, _ in LEVELS:
        out.append((z, well_landing(z)[0], r))
    out.append((LANTERN_Z0, lantern_landing()[0], r))
    return out


# ─────────────── 게임 액터(탑 기준 cm — 배치 스크립트가 쓴다) ───────────────
def polar_cm(r_m, a_deg, z_m=0.0):
    a = math.radians(a_deg)
    return (round(r_m * math.cos(a) * 100), round(r_m * math.sin(a) * 100), round(z_m * 100))


def pxy(r_m, a_deg):
    """(x, y) cm"""
    return polar_cm(r_m, a_deg)[:2]


def face_in(a_deg):
    """방위 a 자리에서 탑 가운데를 보는 yaw"""
    return (a_deg + 180.0) % 360.0


B1_MID = sum(B1_ROOM_R) / 2          # 14.5
MEZZ_MID = sum(MEZZ_ROOM_R) / 2      # 15.6

# label → (x, y, z, yaw) — 퀘스트 표 태그 · 라벨 그대로(바꾸면 안 된다). z = 탑 기준(cm, 그 층 바닥 + 높이)
GAMEPLAY = {
    # 지하 1층 — 주방 · 수련실(Q348 · 4판 int-b1)
    "Tut_Kitchen": (*pxy(B1_MID, 5), -600, 0),
    "Tut_Stove": (*pxy(16.6, 20), -600 + 50, face_in(20)),
    "Tut_CookingPot": (*pxy(16.6, 20), -600 + 105, face_in(20)),
    "Tut_TrainingTarget": (*pxy(16.4, 260), -600 + 120, face_in(260)),
    "Trial_Room": (*pxy(B1_MID, 260), -600, 0),
    "Trial2_Candle_0": (*pxy(13.0, 225), -600 + 80, 0),
    "Trial2_Candle_1": (*pxy(13.0, 238), -600 + 80, 0),
    "Trial2_Candle_2": (*pxy(13.0, 251), -600 + 80, 0),
    "Trial3_WetCandle": (*pxy(13.0, 300), -600 + 80, 0),
    "Trial3_Target": (*pxy(15.5, 285), -600 + 150, 0),
    # 대홀
    "Npc_Master": (*pxy(6.5, 20), 92, face_in(20)),
    "QuestBoard": (*pxy(HALL_R - 0.6, 320), 100, face_in(320)),     # 셋째 배치: 340° 는 벽 기둥 → 서쪽 칸 바깥벽(330° 는 정문 옆 창이라 320°)
    "Tut_Crop_0": (*pxy(21.8, 125), 30, 0),     # 셋째 배치: 110 ~ 155° 회랑 밑 칸(벽 기둥 155° 를 비켜)
    "Tut_Crop_1": (*pxy(21.8, 133), 30, 0),
    "Tut_Crop_2": (*pxy(21.8, 141), 30, 0),
    # 중이층(7 m)
    "Tut_Candle": (*pxy(MEZZ_MID, 30), round(MEZZ_Z * 100) + 80, 0),                    # 촛불 공부방 — 문(41°) 길을 비켜
    "Npc_Librarian": (*pxy(MEZZ_MID - 0.3, 80), round(MEZZ_Z * 100) + 92, face_in(80)),          # 서고지기(Q317) → 상점 자리(Q349) — 진열대 앞, 문(88°) 길을 비켜
}
TRIAL3_MOVE = 250.0      # 움직이는 표적 진폭(cm) — 방 원호를 따라(접선)
TRIAL3_ANGLE = 285.0
GAMEPLAY_PEDESTALS = ["Trial2_Candle_0", "Trial2_Candle_1", "Trial2_Candle_2", "Trial3_WetCandle", "Tut_Candle"]


def tangent(a_deg):
    a = math.radians(a_deg)
    return (-math.sin(a), math.cos(a))


# 기숙사(19 m): 침대 여덟 — 굽은 바깥벽에 머리, 발치는 방 안쪽(4판 int-dorm-r2). 1 ~ 4 = 기숙사 1(20 ~ 160°), 5 ~ 8 = 기숙사 2(200 ~ 340°)
DORM_Z = LEVEL_Z["S19"]
BED_BEARINGS = DORM["beds"] if DORM else [37.5, 72.5, 107.5, 142.5, 217.5, 252.5, 287.5, 322.5]
SPAWN_TAG_PREFIX = "TowerDorm"


def bed_r():
    return r_in(DORM_Z + 0.5) - 1.15          # 침대 가운데(길이 2.1 m — 머리를 벽에)


CHEST_AT = (bed_r() - 1.42, 0.0) if DORM else (bed_r() - 0.2, 11.0)       # 개인 상자(반지름, 침대 방위에서 벗어난 각) — 새 안은 원화처럼 침대 발치
SPAWNS = [(f"{SPAWN_TAG_PREFIX}{k + 1}", *pxy(bed_r() - (2.35 if DORM else 1.6), a), round(DORM_Z * 100) + 100, face_in(a)) for k, a in enumerate(BED_BEARINGS)]
TUT_BEDS = {"Tut_Bed_0": 0, "Tut_Bed_1": 1}   # 튜토리얼 「잠」 = 기숙사 1 의 침대 1 · 2

# 생활 · 활동 시설: (클래스, 라벨, x, y, z(cm, 탑 기준), yaw)
STATIONS = [
    *[("/Script/Grimoire.GrimStorageChest", f"T3_Storage_{k}", *pxy(16.6, a), -600, face_in(a)) for k, a in enumerate((70, 85, 100))],
    ("/Script/Grimoire.GrimCreatureBox", "T3_CreatureBox", *pxy(16.4, 160), -600, face_in(160)),
    *[("/Script/Grimoire.GrimWorkbench", f"T3_Workbench_{k}", *pxy(HALL_R - 0.8, a), round(MEZZ_Z * 100), face_in(a)) for k, a in enumerate((125, 142))],   # 중이층 고치기 자리(main 12-02)
    ("/Script/Grimoire.GrimCampfire", "T3_Fireplace", *pxy(r_in(LEVEL_Z["S14"] + 0.5) - FIRE_AT[0], FIRE_AT[1]), round(LEVEL_Z["S14"] * 100), face_in(FIRE_AT[1])),   # 거실 벽난로
    *[("/Script/Grimoire.GrimFarmPlot", f"T3_FarmPlot_{k}", *pxy(8.4, a), round(LEVEL_Z["S29"] * 100), a + 90) for k, a in enumerate((60, 120, 240, 300))],   # 온실
    *[("/Script/Grimoire.GrimBed", f"T3_Bed_Dorm{k + 1}", *pxy(bed_r(), a), round(DORM_Z * 100), a) for k, a in enumerate(BED_BEARINGS)],
    *[("/Script/Grimoire.GrimStorageChest", f"T3_Chest_Dorm{k + 1}", *pxy(CHEST_AT[0], a + CHEST_AT[1]), round(DORM_Z * 100), face_in(a + CHEST_AT[1])) for k, a in enumerate(BED_BEARINGS)],
]

# 전투 금지(GrimNoCombatVolume 상자) — 탑 전체, 지하 1층 수련실(200 ~ 320°)만 뺀다. (라벨, 가운데 cm(탑 기준), 반 크기 cm)
NO_COMBAT = [
    ("T3_NoCombat_Above", (0, 0, 4800), (2800, 2800, 4900)),            # 대홀 바닥 ~ 97 m(다 안 — 기단 Ø50)
    ("T3_NoCombat_B1East", (0, 950, -300), (1800, 950, 300)),           # 지하 1층 동쪽 반(0 ~ 180°)
    ("T3_NoCombat_B1Core", (0, 0, -300), (800, 800, 300)),              # 계단 홀 · 룬 기관
    ("T3_NoCombat_B1North", (1450, -350, -300), (350, 350, 300)),       # 지하 1층 북(320 ~ 360° 바깥쪽 — 주방)
    ("T3_NoCombat_B1South", (-1450, -250, -300), (350, 250, 300)),      # 지하 1층 남(180 ~ 200° — 사육실)
]


if __name__ == "__main__":
    print("대홀 계단:", [(n, round(a0, 1), round(a1, 1), z0, z1, rr) for n, a0, a1, z0, z1, rr in hall_flights()])
    for lo, hi, a0, a1 in well_flights():
        print(f"우물 계단 {lo:>4} → {hi:>4}: {a0 % 360:6.1f}° → {a1 % 360:6.1f}°")
    print("등실 계단참", lantern_landing())
    print("원판 서는 곳", disc_stops())
    for lid, z, ko, rooms in LEVELS:
        area = sum(math.radians(a1 - a0) / 2 * (r_in(z + 1) ** 2 - ROOM_R0 ** 2) for a0, a1, *_ in rooms)
        print(f"{lid} {z:>5} {ko:<24} 바깥 r {r_out(z + 0.5):.2f} 방 넓이 {area:.0f} m² 창 {[round(a) for a in windows(lid)]}")
    print("침대 r", round(bed_r(), 2), "스폰", SPAWNS[0])
