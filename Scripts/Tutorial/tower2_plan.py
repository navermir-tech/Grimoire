# 마법탑 2판(들어가 사는 큰 탑) 평면 자료 — 한 곳에만 적고 셋이 같이 읽는다:
#   art/tools/tower_kit/kit_tower2.py(블렌더 키트 · 충돌 메시) · Scripts/Tutorial/tower2_apply.py(L_OpenBeta 배치 · 게임 액터)
#   · Scripts/Tutorial/tower2_draw_plans.py(문서 평면도 그림). 설계 문서: docs/art/tower-interior.md
# 파이썬만(unreal · bpy 없음). 단위 m, 탑 기준 좌표: +X = 동쪽(정문 · 앞마당), +Y = 북쪽, z = 1층 바닥 위.
# 각도는 도(+X 에서 반시계, 90 = 북). 방은 고리(r_in ~ 벽 안쪽 면)를 부채꼴로 나눈다.
import math

# ─────────────── 크기 ───────────────
# 3판(2026-11-30, Q238 답 「더 높고 좀 더 크게」): 지름 33 → 38 m, 꼭대기 처마 43.5 → 64 m(혼천의 꼭대기 약 75 m)
R_BASE = 19.0            # 1층 바깥 반지름(지름 38 m)
WALL_F1 = 1.1            # 바깥벽 두께(1층)
WALL_UP = 0.8            # 2층 위
ATRIUM_R = 7.5           # 가운데 홀(아트리움) 빈 곳 반지름 — 1층 바닥에서 관측층 바닥까지 뚫림
GALLERY_R = 10.0         # 층마다 아트리움을 두른 회랑 바깥 = 방 안쪽 벽(두께 INNER_T, 가운데가 이 반지름)
INNER_T = 0.5
PART_T = 0.4             # 방 사이 칸막이
SLAB_T = 0.4             # 층 바닥 두께(위 면 = 층 높이)
STAIR_R0, STAIR_R1 = 6.0, 7.4   # 나선 대계단(아트리움 가장자리를 돈다)
STAIR_SLOPE = 0.5        # 오름/길이(26.6°) — 캐릭터 걷기 각 44° 안, 계단 한 단 0.25 m(MaxStepHeight 0.45 안)
STEP_RISE = 0.25
LANDING_DEG = 25.0

FLOORS = [
    # id, 바닥 높이, 층고(다음 층 바닥까지), 이름
    ("F1", 0.0, 9.0, "1층 — 대홀 · 생활"),
    ("F2", 9.0, 5.0, "2층 — 배움 · 보관"),
    ("F3", 14.0, 5.0, "3층 — 만들기 · 기르기"),
    ("F4", 19.0, 5.0, "4층 — 견습생 방(내 방 · 첫 스폰)"),
    ("F5", 24.0, 5.0, "5층 — 모임 · 기록"),
    ("F6", 29.0, 5.0, "6층 — 스승의 층"),
    ("UP1", 34.0, 6.0, "윗탑 1 — 옥상 테라스"),
    ("UP2", 40.0, 6.0, "윗탑 2"),
    ("UP3", 46.0, 6.0, "윗탑 3"),
    ("UP4", 52.0, 6.0, "윗탑 4"),
    ("OBS", 58.0, 6.0, "관측층"),
]
FLOOR_Z = {f[0]: f[1] for f in FLOORS}
F1_RAISE = 0.08         # 1층 바닥을 땅(랜드스케이프)보다 조금 올린다 — 탑 평지가 몇 cm 울퉁불퉁해 풀 땅이 바닥 위로 비쳤다
FLOOR_H = {f[0]: f[2] for f in FLOORS}
ROOF_Z = 64.0            # 관측층 지붕 처마(그 위 낮은 돔 · 혼천의)
OBS_GLASS_R = 9.0        # 관측층 유리벽 반지름(바깥은 고리 발코니)
OBS_BALCONY_R = 12.2     # 관측층 고리 발코니 난간 — 윗탑(10.5)보다 까치발로 내민다(콘셉트 꼭대기 고리)
TURRET = dict(angle=150.0, r=12.0, radius=2.3, z0=34.0, z1=61.0, cone=9.5)   # 윗탑 옆에 붙은 망루(테라스에 선다) — 콘셉트 왼쪽 원뿔 지붕 망루(꾸밈)


# 바깥벽은 곧게 줄지 않고 두 층마다 한 단씩 들어간다(콘셉트의 층층 줄어듦 — 2026-11-30 검수: 「넓은 원통 · 사일로」)
STEPS = [(14.0, 19.0), (24.0, 18.0), (34.0, 17.0)]   # (이 높이 아래, 바깥 반지름)
R_UPPER = 10.5           # 옥상 테라스 위 윗탑(계단 · 회랑만, 30 m) 바깥 반지름 — 콘셉트의 가는 윗몸
WALL_UPPER = 0.7
TERRACE_R = 16.9         # 6층 지붕 = 옥상 테라스 난간 반지름
TERRACE_DOORS = [20.0, 110.0, 200.0, 290.0]   # 윗탑 1 → 테라스 문


def r_out(z):
    """바깥벽 바깥면 반지름"""
    for top, r in STEPS:
        if z < top:
            return r
    return R_UPPER


def wall_t(z):
    if z >= STEPS[-1][0]:
        return WALL_UPPER
    return WALL_F1 if z < FLOOR_Z["F2"] else WALL_UP


def r_in(z):
    """바깥벽 안쪽 면 반지름(방 바깥 끝)"""
    return r_out(z) - wall_t(z)


# ─────────────── 방 ───────────────
# a0 · a1: 부채꼴(도, a0 < a1, 360 넘어도 됨). door: 회랑 쪽 문(방 가운데 각, 폭 m). windows: 바깥 창 각(도).
# balcony: 그 각의 창을 발코니 문으로(밖으로 나갈 수 있다). links: 옆 방과 통하는 문(칸막이 각) — 고리 동선 · 지름길.
# use: 할 일(게임 시스템) · dress: 꾸밈. combat: 전투 가능(수련실만).
ROOMS = [
    # 1층(z 0, 층고 7): 대홀은 아트리움 + 회랑(r < 8.5) 전체 — 스승 · 게시판 · 화단 · 룬 원
    dict(floor="F1", id="Vestibule", ko="현관 통로", a0=-15, a1=15, door=dict(at=0, w=3.2), windows=[], use="정문 ↔ 대홀", dress="문장 깃발 · 놋쇠 등 · 깔개"),
    dict(floor="F1", id="Kitchen", ko="주방 · 식당", a0=15, a1=75, door=dict(at=45, w=1.8), windows=[30, 60], links=[75], use="요리(아궁이 Tut_Stove · 냄비 Tut_CookingPot) · 먹기", dress="아궁이 · 조리대 · 긴 식탁 · 걸린 냄비 · 마른 약초 · 술통"),
    dict(floor="F1", id="StartRoom", ko="촛불 공부방", a0=75, a1=115, door=dict(at=95, w=1.6), windows=[95], use="첫 마법 수업(탁자 양초 Tut_Candle) — 처음 깨어나는 곳은 4층 내 방(Q230)", dress="책상 · 책장 · 깔개 · 창가 빛"),
    dict(floor="F1", id="Dorm", ko="견습생 침실", a0=115, a1=155, door=dict(at=135, w=1.6), windows=[125, 145], use="잠(침대 Tut_Bed × 2)", dress="침대 · 옷궤 · 걸린 망토 · 깔개"),
    dict(floor="F1", id="HallBay", ko="대홀 창가(큰 아치 창)", a0=155, a1=205, door=None, hall=True, windows=[166, 180, 194], grand=True,
         use="대홀의 일부 — 회랑 고리벽을 큰 둥근 아치로 터서 바깥벽까지(정문에서 아트리움 · 대계단 너머로 보인다)", dress="큰 아치 창 셋 · 빛줄기 · 긴 의자 · 깃발 · 화분"),
    dict(floor="F1", id="Library", ko="서고", a0=205, a1=255, door=dict(at=230, w=1.8), windows=[218, 242], use="책 읽기(스킬북 진열 — 공부)", dress="키 큰 책장 고리 · 읽기 탁자 · 사다리 · 촛대"),
    dict(floor="F1", id="TrialRoom", ko="수련실 · 시험의 방", a0=255, a1=345, door=dict(at=300, w=2.4), windows=[265, 285, 315, 335], combat=True, use="과녁(Tut_TrainingTarget) · 승급 시험(Trial2 · Trial3)", dress="과녁 · 받침대 · 룬 바닥 · 그을린 벽"),
    # 2층(z 7)
    dict(floor="F2", id="Lounge", ko="전망 휴게실", a0=-15, a1=15, door=dict(at=0, w=2.0), windows=[-8, 8], use="쉬기 · 현관 지붕 너머 앞마당 내려다보기(창 — 발코니는 현관 지붕과 겹쳐 뺐다)", dress="안락의자 · 낮은 탁자 · 화분"),
    dict(floor="F2", id="Storage", ko="저장고", a0=15, a1=60, door=dict(at=38, w=1.6), windows=[38], use="보관(저장고 상자 × 3)", dress="상자 · 선반 · 자루 · 술통"),
    dict(floor="F2", id="Study", ko="공부방", a0=60, a1=130, door=dict(at=95, w=1.8), windows=[75, 115], balcony=95, links=[130], use="공부(책상 · 칠판 — 스킬북 읽기 자리)", dress="책상 줄 · 칠판 · 지구의 · 책 더미"),
    dict(floor="F2", id="LibraryUpper", ko="서고 위층", a0=130, a1=250, door=dict(at=190, w=1.8), windows=[150, 175, 205, 230], use="책 읽기 · 숨은 구석(책장 사이 보상 자리)", dress="책장 · 읽기 의자 · 사다리 · 쌓인 두루마리"),
    dict(floor="F2", id="CreatureRoom", ko="사육실", a0=250, a1=345, door=dict(at=300, w=2.0), windows=[265, 300, 330], use="생물 보관함(쿠스토디아 상자)", dress="짚 · 물그릇 · 나무 우리 · 먹이 자루"),
    # 3층(z 11.5)
    dict(floor="F3", id="Workshop", ko="공방", a0=-30, a1=90, door=dict(at=70, w=2.0), windows=[-15, 15, 45, 75], use="만들기 · 수리(작업대 × 2)", dress="작업대 · 공구 걸이 · 나무 더미 · 완드 진열"),
    dict(floor="F3", id="Alchemy", ko="연금실", a0=90, a1=200, door=dict(at=110, w=1.8), windows=[110, 145, 180], balcony=145, use="연금 솥(AGrimCauldron — 약초 + 물 마법 + 불 세기 → 물약, Q231)", dress="큰 솥 · 약병 선반 · 증류기 · 약초 건조대"),
    dict(floor="F3", id="Greenhouse", ko="온실", a0=200, a1=330, door=dict(at=265, w=2.4), windows=[215, 235, 255, 275, 295, 315], balcony=265, use="기르기(밭 × 4 — 빛 · 물 마법)", dress="화분 · 덩굴 · 물뿌리개 · 유리창 많이"),
    # 4층: 견습생 방 8 — 서버의 모두가 같이 쓰는 임시 거점(Q230: 플레이어 귀속 · 이름패 없음). Room1 = 「내 방」(첫 스폰), 여럿이면 Room2 … 에 나눠 스폰
    *[dict(floor="F4", id=f"Room{k + 1}", ko=("내 방(첫 스폰)" if k == 0 else f"견습생 방 {k + 1}"), a0=-22.5 + 45 * k, a1=22.5 + 45 * k, door=dict(at=45 * k, w=1.4), windows=[45 * k], balcony=(45 * k if k % 2 == 0 else None),
           use="임시 거점 — 잠(침대) · 보관(상자), 모두가 같이 쓴다. 첫 스폰(PlayerStart 태그 TowerRoom<번호>)", dress="침대 · 상자 · 책상 · 벽걸이 — 방마다 색 하나") for k in range(8)],
    # 5층(z 20.5)
    dict(floor="F5", id="Archive", ko="기록실", a0=-60, a1=60, door=dict(at=330, w=1.8), windows=[-40, -15, 15, 40], links=[60], use="지도 · 기록 보기(꾸밈)", dress="지도 탁자 · 두루마리 함 · 별자리 그림"),
    dict(floor="F5", id="Common", ko="벽난로 거실", a0=60, a1=180, door=dict(at=120, w=2.0), windows=[80, 160], balcony=120, use="모여 쉬기 · 벽난로(불 마법으로 켬)", dress="벽난로 · 소파 · 깔개 · 보드게임 탁자"),
    dict(floor="F5", id="Gallery", ko="옛 스승들의 방", a0=180, a1=300, door=dict(at=240, w=1.8), windows=[200, 240, 280], use="이야기(환경으로 — 옛 스승 초상 · 부러진 지팡이 · 쪽지)", dress="초상화 줄 · 진열장 · 부러진 지팡이"),
    # 6층(z 25)
    dict(floor="F6", id="MasterStudy", ko="스승의 서재", a0=-60, a1=120, door=dict(at=100, w=2.0), windows=[-40, -10, 10, 50, 80, 105], balcony=30, use="스승과 이야기(나중 퀘스트) · 유물 보기", dress="큰 책상 · 유물 진열장 · 책장 · 지구의"),
    dict(floor="F6", id="MasterBed", ko="스승의 방", a0=120, a1=210, door=dict(at=180, w=1.6), windows=[190], use="(꾸밈)", dress="침대 · 옷장 · 기도대 · 그림"),
    dict(floor="F6", id="Relic", ko="봉인실", a0=210, a1=300, door=dict(at=255, w=1.6), windows=[255], use="잠긴 문으로만(퀘스트 없음, Q233)", dress="봉인 사슬 · 빛나는 룬 · 먼지"),
]

# 관측층(z 58): 유리벽(OBS_GLASS_R) 안은 한 방 — 망원경 · 별 지도 · 가운데 유리 창(아트리움 위), 밖은 고리 발코니
OBSERVATORY = dict(id="Observatory", ko="관측실", use="꾸밈 방 · 고리 발코니 전망(망원경 상호작용 · 별자리 시스템 없음, Q232)", dress="큰 망원경 · 별 지도 탁자 · 혼천의 모형 · 쿠션")

# 스승의 연구실(Q235 — 스승마다 콘셉트에 맞는 방 하나). 지금 스승은 마렌 하나, 나머지는 자리만 정해 둔다(누구를 둘지는 새 미결)
MASTER_ROOMS = [
    # (스승 자리, 방 id, 쓰임)
    ("마렌(탑의 스승, 지금 있음)", "MasterStudy", "일과: 아침 대홀 · 낮 6층 서재 · 밤 관측실(Q235)"),
    ("마법약 스승", "Alchemy", "연금 솥 · 약병 선반"),
    ("약초 스승", "Greenhouse", "밭 넷 · 화분"),
    ("별 스승", "Observatory", "망원경 · 별 지도(꾸밈)"),
    ("마도구 · 완드 스승", "Workshop", "작업대 둘 · 완드 진열"),
    ("결투 · 수련 스승", "TrialRoom", "과녁 · 승급 시험"),
    ("생물 스승", "CreatureRoom", "생물 보관함 · 우리"),
    ("고대 룬 · 역사 스승", "Archive", "지도 · 두루마리 · 기록"),
]

# ─────────────── 대계단(나선) ───────────────
# 1층 서쪽(180°)에서 시작해 반시계로 돈다 — 정문으로 들어서면 맞은편에서 오르기 시작하는 계단이 보인다.
STAIR_START = 180.0


def stair_flights():
    """[(층 id 아래, 층 id 위, 각 시작, 각 끝, z 아래, z 위)] — 각은 연속(360 넘음)"""
    ids = [f[0] for f in FLOORS]
    out, a = [], STAIR_START
    rmid = (STAIR_R0 + STAIR_R1) / 2
    for lo, hi in zip(ids[:-1], ids[1:]):
        rise = FLOOR_Z[hi] - FLOOR_Z[lo]
        span = math.degrees((rise / STAIR_SLOPE) / rmid)
        out.append((lo, hi, a, a + span, FLOOR_Z[lo], FLOOR_Z[hi]))
        a += span + LANDING_DEG
    return out


def landings():
    """층마다 계단이 회랑에 닿는 곳(각 범위) — 아트리움 난간을 이 자리에서 끊는다"""
    out = {}
    for lo, hi, a0, a1, z0, z1 in stair_flights():
        out[hi] = (a1, a1 + LANDING_DEG)
        out.setdefault(lo, (a0 - LANDING_DEG, a0))
    return out


# ─────────────── 게임 액터(탑 기준 cm — 배치 스크립트가 쓴다) ───────────────
def polar_cm(r_m, a_deg, z_m=0.0):
    a = math.radians(a_deg)
    return (round(r_m * math.cos(a) * 100), round(r_m * math.sin(a) * 100), round(z_m * 100))


# 2판(지름 33 m)에서 정한 자리 반지름을 지금 크기로 — 회랑 벽 ~ 바깥벽 사이 비율(방 안 자리)이나 회랑 반지름 비율(대홀)을 지킨다.
# 자리 숫자를 층마다 다시 재지 않으려고(3판 Q238 로 지름 · 층고가 바뀜). 새로 정하는 자리는 지금 반지름을 Abs(…)로 감싼다.
OLD_GALLERY_R = 8.5
OLD_R_IN = {"F1": 15.5, "F2": 15.7, "F3": 14.8, "F4": 14.8, "F5": 13.9, "F6": 13.9}


class Abs(float):
    """rr 이 바꾸지 않는 지금 크기 반지름(m)"""


def rr(fid, r_old):
    if isinstance(r_old, Abs):
        return float(r_old)
    if fid not in OLD_R_IN:
        return r_old
    if r_old < OLD_GALLERY_R:
        return r_old * GALLERY_R / OLD_GALLERY_R
    ri = r_in(FLOOR_Z[fid] + 0.5)
    return GALLERY_R + (r_old - OLD_GALLERY_R) * (ri - GALLERY_R) / (OLD_R_IN[fid] - OLD_GALLERY_R)


def at(fid, r_old, a_deg):
    """층 fid 의 (2판 반지름 → 지금) 자리(cm)"""
    return polar_cm(rr(fid, r_old), a_deg)[:2]


# label → (x, y, z, yaw) — 퀘스트 표 태그 그대로(바꾸면 안 된다). z 는 그 층 바닥 위(cm) — 층은 GAMEPLAY_FLOOR(없으면 F1)
GAMEPLAY = {
    "PlayerStart": (*at("F4", 11.6, -4), 100, 176),          # 4층 내 방(Room1) — 태그 TowerRoom1(Q230 첫 스폰)
    "Tut_Candle": (*at("F1", 13.6, 103), 80, 0),
    "Tut_Bed_0": (*at("F1", 13.2, 122), 0, 122 + 90),
    "Tut_Bed_1": (*at("F1", 13.2, 148), 0, 148 + 90),
    "Tut_Kitchen": (*at("F1", 11.5, 45), 0, 0),
    "Tut_Stove": (*at("F1", 14.6, 40), 50, 40 + 180),
    "Tut_CookingPot": (*at("F1", 14.6, 40), 105, 40 + 180),
    "Npc_Master": (294, -176, 92, 160),
    "Npc_Librarian": (*at("F1", 9.6, 214), 92, 214 + 180),     # 서고지기(Q317) — 1층 서고 문 쪽, 읽기 탁자(±10°)를 비켜 · 대홀 쪽을 본다. 놓기 Scripts/Factions/place_librarian.py(리디자인 뒤 중이층 상점 자리 Q349 로 이 줄만 바꿔 다시)
    "QuestBoard": (*at("F1", 7.9, 22), 100, 22 + 180),
    "Tut_Crop_0": (*at("F1", 3.6, 60), 30, 0),
    "Tut_Crop_1": (*at("F1", 3.6, 80), 30, 0),
    "Tut_Crop_2": (*at("F1", 3.6, 100), 30, 0),
    "Tut_TrainingTarget": (*at("F1", 14.6, 300), 120, 300 + 180),
    "Trial_Room": (*at("F1", 11.5, 300), 0, 0),
    "Trial2_Candle_0": (*at("F1", 12.0, 270), 80, 0),
    "Trial2_Candle_1": (*at("F1", 12.0, 283), 80, 0),
    "Trial2_Candle_2": (*at("F1", 12.0, 296), 80, 0),
    "Trial3_WetCandle": (*at("F1", 13.0, 338), 80, 0),
    "Trial3_Target": (*at("F1", 13.5, 320), 150, 0),
}
GAMEPLAY_FLOOR = {"PlayerStart": "F4"}

# 첫 스폰(Q230): 4층 방마다 PlayerStart 하나, PlayerStartTag = TowerRoom<번호>(1 = 내 방, 우선). 게임 모드가 이 접두로 고른다.
# 1번은 원래 PlayerStart 를 옮겨 쓰고(GAMEPLAY), 2 ~ 8 은 새로 놓는다. (태그, x, y, 바닥 위 z, yaw)
SPAWN_TAG_PREFIX = "TowerRoom"
SPAWNS = [(f"{SPAWN_TAG_PREFIX}{k + 1}", *at("F4", 11.6, 45 * k - 4), 100, 45 * k - 4 + 180) for k in range(8)]
GAMEPLAY_PEDESTALS = ["Trial2_Candle_0", "Trial2_Candle_1", "Trial2_Candle_2", "Trial3_WetCandle", "Tut_Candle"]
TRIAL3_MOVE = 300.0      # 움직이는 표적 진폭(cm) — 방 원호를 따라(접선 방향)
TRIAL3_ANGLE = 320.0


def tangent(a_deg):
    a = math.radians(a_deg)
    return (-math.sin(a), math.cos(a))


# 새 게임 액터(생활 · 활동): (클래스, 방 id, 반지름 m(2판 — rr 로 바뀐다), 각 도, yaw 더함, 라벨)
STATIONS = [
    ("/Script/Grimoire.GrimStorageChest", "Storage", 14.2, 25, 180, "T2_Storage_0"),
    ("/Script/Grimoire.GrimStorageChest", "Storage", 14.2, 38, 180, "T2_Storage_1"),
    ("/Script/Grimoire.GrimStorageChest", "Storage", 14.2, 51, 180, "T2_Storage_2"),
    ("/Script/Grimoire.GrimCreatureBox", "CreatureRoom", 13.6, 300, 180, "T2_CreatureBox"),
    ("/Script/Grimoire.GrimWorkbench", "Workshop", 13.0, 10, 180, "T2_Workbench_0"),
    ("/Script/Grimoire.GrimWorkbench", "Workshop", 13.0, 55, 180, "T2_Workbench_1"),
    *[("/Script/Grimoire.GrimFarmPlot", "Greenhouse", 12.4, a, 90, f"T2_FarmPlot_{k}") for k, a in enumerate([225, 250, 280, 305])],
    *[("/Script/Grimoire.GrimBed", f"Room{k + 1}", 12.2, 45 * k + 12, 90, f"T2_Bed_Room{k + 1}") for k in range(8)],
    *[("/Script/Grimoire.GrimStorageChest", f"Room{k + 1}", 10.0, 45 * k - 14, 0, f"T2_Chest_Room{k + 1}") for k in range(8)],
    ("/Script/Grimoire.GrimCampfire", "Common", 12.6, 120, 180, "T2_Fireplace"),
]


def room(rid):
    return next(r for r in ROOMS if r["id"] == rid)


def room_at(floor, a_deg):
    for r in ROOMS:
        if r["floor"] != floor:
            continue
        a = (a_deg - r["a0"]) % 360
        if a <= (r["a1"] - r["a0"]):
            return r
    return None


if __name__ == "__main__":
    print("높이: 처마", ROOF_Z, "m, 망루 꼭대기", TURRET["z1"] + TURRET["cone"], "m")
    for f in FLOORS:
        rooms = [r for r in ROOMS if r["floor"] == f[0]]
        area = sum(math.radians(r["a1"] - r["a0"]) / 2 * (r_in(f[1] + 1) ** 2 - GALLERY_R ** 2) for r in rooms)
        print(f"{f[0]} z {f[1]:>5} 층고 {f[2]} 바깥 r {r_out(f[1]):.2f} 안 r {r_in(f[1] + 1):.2f} 방 {len(rooms)} 방 넓이 {area:.0f} m²")
    for fl in stair_flights():
        print("계단", fl[0], "→", fl[1], f"{fl[2]:.0f}° → {fl[3]:.0f}°", f"z {fl[4]} → {fl[5]}")
