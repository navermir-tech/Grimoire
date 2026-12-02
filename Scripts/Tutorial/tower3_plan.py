# 마법탑 리디자인(안 1-나 · 외관 A 「빛고리 등대탑」 · 비례 다 안 Q368 — 기단 Ø50 · 대홀 18 m) 평면 자료 — 한 곳에만 적고 셋이 같이 읽는다:
#   art/tools/tower_kit/kit_tower3.py(블렌더 뼈대 키트 · 충돌) · Scripts/Tutorial/tower3_apply.py(L_OpenBeta 배치 · 게임 액터) · Scripts/QA/check_tower3_walk.py(걸어서 통과 검사).
# 정본 문서: docs/art/tower-redesign.md(4판 12층 · 3.5판 동선 · Q351), 치수 출처 art/tower-redesign/make_structure.py OPT1 · _opt1b().
# 옛 탑(2 · 3판)은 tower2_plan.py — 되돌리기용으로 남긴다.
#
# 파이썬만(unreal · bpy 없음). 단위 m.
# 좌표: 탑 가운데 원점, **+X = 북(정문) · +Y = 동**(L_OpenBeta 월드 그대로, 탑 Yaw 0). 각 = **나침반 방위**(0 = 북, 90 = 동, 180 = 남 = 바다, 270 = 서).
#   점(r, 방위) = (r cos 방위, r sin 방위). z = 탑 기준 높이 — **0 = 대홀 바닥 = 곶 평지 + 3 m**(월드 Z 4,800 cm, main 승인 2026-12-02).
import math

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
PARAPET_H, PARAPET_T = 1.2, 0.45     # 흉벽(테라스 · 회랑)
SHAFT_R_FOOT, SHAFT_R, SHAFT_WALL = 12.5, 11.0, 1.0   # 몸 바깥 반지름(14 m 에서 12.5 → 24 m 에서 11, 등대 곡선)
FLARE_TOP = 24.0 + DZ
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
PILLARS = dict(bearings=[17.0, 50.0, 84.0, 118.0, 151.0, 197.0, 243.0, 289.0, 316.0, 343.0], r=17.8, size=1.6)
# 기둥 고리를 회랑 앞 가장자리 밑으로(main 12-02 「기둥 숲」 → 홀 가운데를 비운다). 기둥 자리는 문턱 단 계단 꼭대기 눈에서 큰 창 셋이 고리를 지나는 방위
# (약 174 · 220 · 266° — 고르게 36° 면 255° 창이 270° 기둥 뒤에 반 가렸다)와 정문 축(0°)을 비켜 놓았다. 아치 꼭대기는 모두 약 17 m(사이가 넓으면 아치가 낮게 시작)
PILLAR_R0, PILLAR_R1 = 17.2, 18.4
ARCADE_CROWN = 17.0                  # 기둥 사이 아치 꼭대기 높이(사이 폭마다 시작 높이가 다르다 — 위는 천장까지 벽)
RIBS = dict(depth=1.0, width=0.6)    # 천장 갈빗대(기둥 머리 → 둥근 구멍 테) · 둥근 구멍 테 · 몸 벽 밑 고리 보 — 홀 가운데 기둥 대신 천장 쪽으로 받친다
WELL_R = 4.5                         # 우물(지름 9) — 대홀 천장 14 m 부터 등실까지
MAGIC_CIRCLE_R = 4.0                 # 대홀 바닥 여섯 속성 마법진(단순한 꼴)
LIGHT_PILLAR_R = 0.7                 # 빛기둥(빛 재질 원통, 지하 1층 룬 기관 → 혼천의)
DOOR = dict(bearing=0.0, width=6.0, top=10.0, sill=1.5)  # 정문(아치 폭 6 · 문턱 +1.5 ~ 꼭대기 10)
ENTRY = dict(r0=15.5, width=8.4, z=1.5, step_run=0.5)   # 정문 안 문턱 단(r 15.5 ~ 23.5, +1.5 m — 기둥 고리 사이를 지나 회랑 가장자리보다 안쪽까지) → 대홀로 내려가는 계단(r 12.5 ~ 15.5)
GRAND_WINDOWS = [175.0, 215.0, 255.0]                   # 큰 아치 창(바다 · 해안 · 서쪽 들) — 정문에서 마주 본다
GRAND_WIN = dict(width=7.5, z0=1.0, spring=12.45)       # 다 안 큰 창 7.5 m — 아치 꼭대기 = spring + 폭/2 = 16.2(천장 18 m 바로 밑)
SIDE_WINDOWS = [330.0, 30.0]                            # 정문 옆 땅 쪽 창(연못 · 부유석 / 풍차 · 밀밭) — 중이층(9 m) 밑
SIDE_WIN = dict(width=3.0, z0=1.0, spring=6.0)
FRONT_STEPS = dict(width=8.0, rise=0.25, run=0.4)       # 정문 앞 계단(땅 −3 → 문턱 +1.5, 18 단 · 7.2 m)

# 중이층(9 m) — 바깥벽을 따른 회랑(r 18 ~ 19.7, 홀 쪽 난간) + 방(19.7 ~ 23.5). r 18 안은 바닥부터 천장 18 m 까지 트였다(기둥 고리만).
#   큰 창 셋 앞(WINDOW_BAY)은 회랑 · 방 없음 — 창이 바닥 가까이에서 천장 가까이까지 보인다. 안쪽 계단참 → 회랑은 공중 다리(MEZZ_BRIDGE)
MEZZ_Z = 9.0
MEZZ_WALK_R = (18.4, 20.1)           # 기둥 고리 바로 뒤
MEZZ_ROOM_R = (20.1, HALL_R)
WINDOW_BAY = (164.0, 268.0)          # 큰 창 셋 앞(회랑이 끊긴다)
ENTRY_BRIDGE = dict(r=(21.8, HALL_R), half=15.0)   # 정문 위는 회랑 길을 끊고 바깥벽에 붙은 얇은 다리(폭 1.7 m)로 서쪽 회랑과 잇는다 — 문턱 단 머리 위를 비운다
MEZZ_ROOMS = [
    dict(id="CandleRoom", ko="촛불 공부방", a0=20.0, a1=62.0, door=41.0),
    dict(id="Shop", ko="상점 자리", a0=62.0, a1=113.0, door=88.0),
    dict(id="Repair", ko="고치기 자리", a0=113.0, a1=164.0, door=138.0),
    dict(id="UpperStair", ko="위층 계단(9 → 18 m 테라스)", a0=268.0, a1=340.0, door=278.0),
]

# 대홀 계단(기둥 고리 안쪽 r 8.5 ~ 11, 폭 2.5): 지하 1층(−6) ← 약 223° ··· 153°(0 m) → 36°(9 m) 계단참 → 22° … 정문 위 … 약 276°(18 m)
HALL_STAIR_R = (8.5, 11.0)           # 지하 1층으로 내려가는 계단만(대홀 바닥 구멍) — 대홀 → 중이층 · 거실 계단은 홀 가장자리(GRAND_STAIR · UPPER_STAIR)
STAIR_SLOPE = 0.5                    # 오름 / 걸음(26.6°) — 캐릭터 걷기 한도 44.8° 안
STEP_RISE = 0.25                     # 디딤 한 단(MaxStepHeight 0.45 안)
HALL_STAIR_START = 120.0
HALL_LANDING_DEG = 14.0              # 9 m 계단참(약 2.4 m)
MEZZ_BRIDGE = (30.0, 42.0)           # 큰 계단 꼭대기 계단참 → 기둥 사이(18 · 54° 기둥 사이) → 회랑


def hall_stair_rmid():
    return sum(HALL_STAIR_R) / 2


def span_deg(rise, r_mid, slope=STAIR_SLOPE):
    """오름 rise(m)를 경사 slope 로 오르는 데 드는 각(도) — 반지름 r_mid 에서"""
    return math.degrees(rise / slope / r_mid)


MEZZ_LANDING = (28.0, 45.0)          # 큰 계단 9 m 계단참
GRAND_STAIR = dict(r=(14.4, 17.0), top=45.0)   # 대홀 → 9 m 회랑: 기둥 고리 안쪽을 따라 휘어 오르는 큰 계단(동쪽, 폭 2.6) — 원화 int-hall-r3 의 벽 따라 오르는 계단
UPPER_STAIR = dict(r=(20.6, 23.1), bottom=284.0)   # 9 → 18 m: 서쪽 회랑 방 자리(바깥벽을 따라) — 꼭대기는 기단 지붕 테라스로 나온다(테라스 문 315° → 거실)
B1_STAIR = dict(top=152.8, bottom=223.3)            # 지하 1층 계단(대홀 바닥 구멍 r 8.5 ~ 11)
HALL_HUB_DEG = 11.0                  # 0 m 갈림(1층 줄 아래 끝 ~ 지하 1층 줄 위 끝, 대홀 바닥 높이 약 2 m)


def hall_flights():
    """[(이름, 아래 끝 방위, 위 끝 방위, 아래 z, 위 z, (r0, r1))] — 지하 1층 줄(바닥 구멍) · 큰 계단(대홀 → 9 m, 기둥 고리 안쪽) · 위층 계단(9 → 18 m, 서쪽 회랑 방)"""
    g = GRAND_STAIR
    g_bot = g["top"] + span_deg(MEZZ_Z, sum(g["r"]) / 2)
    u = UPPER_STAIR
    u_top = u["bottom"] + span_deg(BASE_TOP - MEZZ_Z, sum(u["r"]) / 2)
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


def r_out(z):
    """몸 바깥 반지름 — 14 m 에서 12.5, 24 m 에서 11(등대 곡선, 사인 이징)"""
    if z <= BASE_TOP:
        return SHAFT_R_FOOT
    if z >= FLARE_TOP:
        return SHAFT_R
    t = (z - BASE_TOP) / (FLARE_TOP - BASE_TOP)
    return SHAFT_R + (SHAFT_R_FOOT - SHAFT_R) * (0.5 + 0.5 * math.cos(math.pi * t))


def r_in(z):
    return r_out(z) - SHAFT_WALL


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
TOP_LEVEL = ("S70", LANTERN_Z0, "꼭대기 유리 등실(관측)")
STUDY_BALCONY = dict(level="S54", bearing=200.0, depth=1.6, width=2.4)   # Q323 — 뼈대엔 54 m 서재 발코니 하나(문 구멍 + 받침 판)
TERRACE_DOORS = [20.0, 110.0, 200.0, 315.0]                              # 다 안: 290° 는 대홀 계단 끝 구멍(약 276 ~ 295°) 위라 315° 로                              # 14 m 거실 → 기단 지붕 테라스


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


def disc_stops():
    """[(z, 빛 다리 방위 또는 None)] — 대홀(마법진 가운데, 다리 없음) · 몸 층마다 · 등실"""
    out = [(0.0, None)]
    for _, z, _, _ in LEVELS:
        out.append((z, well_landing(z)[0]))
    out.append((LANTERN_Z0, lantern_landing()[0]))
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
    "QuestBoard": (*pxy(HALL_R - 0.6, 340), 100, face_in(340)),     # 다 안: 바깥벽 곁(정문 문턱 단 옆)
    "Tut_Crop_0": (*pxy(20.0, 140), 30, 0),
    "Tut_Crop_1": (*pxy(20.0, 150), 30, 0),
    "Tut_Crop_2": (*pxy(20.0, 160), 30, 0),
    # 중이층(7 m)
    "Tut_Candle": (*pxy(MEZZ_MID, 30), round(MEZZ_Z * 100) + 80, 0),                    # 촛불 공부방 — 문(41°) 길을 비켜
    "Npc_Librarian": (*pxy(MEZZ_MID + 0.6, 74), round(MEZZ_Z * 100) + 92, face_in(74)),          # 서고지기(Q317) → 상점 자리(Q349) — 진열대 앞, 문(88°) 길을 비켜
}
TRIAL3_MOVE = 250.0      # 움직이는 표적 진폭(cm) — 방 원호를 따라(접선)
TRIAL3_ANGLE = 285.0
GAMEPLAY_PEDESTALS = ["Trial2_Candle_0", "Trial2_Candle_1", "Trial2_Candle_2", "Trial3_WetCandle", "Tut_Candle"]


def tangent(a_deg):
    a = math.radians(a_deg)
    return (-math.sin(a), math.cos(a))


# 기숙사(19 m): 침대 여덟 — 굽은 바깥벽에 머리, 발치는 방 안쪽(4판 int-dorm-r2). 1 ~ 4 = 기숙사 1(20 ~ 160°), 5 ~ 8 = 기숙사 2(200 ~ 340°)
DORM_Z = LEVEL_Z["S19"]
BED_BEARINGS = [37.5, 72.5, 107.5, 142.5, 217.5, 252.5, 287.5, 322.5]
SPAWN_TAG_PREFIX = "TowerDorm"


def bed_r():
    return r_in(DORM_Z + 0.5) - 1.15          # 침대 가운데(길이 2.1 m — 머리를 벽에)


SPAWNS = [(f"{SPAWN_TAG_PREFIX}{k + 1}", *pxy(bed_r() - 1.6, a), round(DORM_Z * 100) + 100, face_in(a)) for k, a in enumerate(BED_BEARINGS)]
TUT_BEDS = {"Tut_Bed_0": 0, "Tut_Bed_1": 1}   # 튜토리얼 「잠」 = 기숙사 1 의 침대 1 · 2

# 생활 · 활동 시설: (클래스, 라벨, x, y, z(cm, 탑 기준), yaw)
STATIONS = [
    *[("/Script/Grimoire.GrimStorageChest", f"T3_Storage_{k}", *pxy(16.6, a), -600, face_in(a)) for k, a in enumerate((70, 85, 100))],
    ("/Script/Grimoire.GrimCreatureBox", "T3_CreatureBox", *pxy(16.4, 160), -600, face_in(160)),
    *[("/Script/Grimoire.GrimWorkbench", f"T3_Workbench_{k}", *pxy(MEZZ_MID + 0.7, a), round(MEZZ_Z * 100), face_in(a)) for k, a in enumerate((125, 150))],   # 중이층 고치기 자리(main 12-02)
    ("/Script/Grimoire.GrimCampfire", "T3_Fireplace", *pxy(r_in(LEVEL_Z["S14"] + 0.5) - 0.9, 60), round(LEVEL_Z["S14"] * 100), face_in(60)),   # 거실 벽난로
    *[("/Script/Grimoire.GrimFarmPlot", f"T3_FarmPlot_{k}", *pxy(8.4, a), round(LEVEL_Z["S29"] * 100), a + 90) for k, a in enumerate((60, 120, 240, 300))],   # 온실
    *[("/Script/Grimoire.GrimBed", f"T3_Bed_Dorm{k + 1}", *pxy(bed_r(), a), round(DORM_Z * 100), a) for k, a in enumerate(BED_BEARINGS)],
    *[("/Script/Grimoire.GrimStorageChest", f"T3_Chest_Dorm{k + 1}", *pxy(bed_r() - 0.2, a + 11), round(DORM_Z * 100), face_in(a + 11)) for k, a in enumerate(BED_BEARINGS)],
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
