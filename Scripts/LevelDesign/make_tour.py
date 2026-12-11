# 탑 문턱 묶음 한 바퀴 각본 만들기 — Grim.Play.Run 용(Source/Grimoire/Core/GrimPlaytestDebug.cpp: walk X Y [닿음] · look 요 피치 · key 키 [초] · wait 초 · shot 파일).
#   python Scripts/LevelDesign/make_tour.py            → Scripts/LevelDesign/play/tower_poi_tour.txt
# 자리는 Saved/TowerPoi/report.json(tower_poi_place.py 가 놓은 실제 자리, 월드 cm)에서 읽는다. 걷기는 길(Path_Main · Path_PondLoop)을 따라 15 m 마다 점 —
# Grim.Play.Run 의 walk 는 한 줄에 12 초를 넘으면 「막힘」으로 넘어간다.
# 시전: 1 = 플라미스(불) · 2 = 아쿠엘(물) — 시작 마법(-GrimStartingSpells, DefaultGame.ini StartingSpells 순서)이 슬롯 1 · 2 · 3 에 든다고 본다. 조준은 락온에 맡긴다.
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
REPORT = os.path.join(ROOT, "Saved", "TowerPoi", "report.json")
OUT = os.path.join(HERE, "play", "tower_poi_tour.txt")
SHOT = "Saved/TowerPoi/play/{}.png"
ORIGIN = (1000.0, 380.0)
STEP_CM = 1500.0

placed = {p["label"].replace("TowerPoi_", ""): p for p in json.load(open(REPORT, encoding="utf-8"))["placed"]}
# 젬냥 이름 창(Q356)은 처음에 「나중에」로 닫는다 — 키 · 마우스 줄이 오기 전 그림을 가렸다(12-10 메인 검토)
lines = ["# 만든 것: Scripts/LevelDesign/make_tour.py — 손으로 고치지 않는다", "name later", "wait 2", "say 시작"]
pos = None


def w(u, v):
    return ((v - ORIGIN[1]) * 100.0, (u - ORIGIN[0]) * 100.0)


def at(label):
    p = placed[label]
    return (p["x"], p["y"], p["z"])


heading = None   # 마지막 걸음 · 시선 방향(°)


def turn_toward(x, y):
    """크게 꺾이는 걸음 앞에서 제자리로 돌아선다 — 영상 판(-benchmark -fps=20)은 틱마다 25 cm 가고 마우스 돌기가 틱마다 막혀,
    가까운 목표를 비스듬히 잡으면 그 둘레를 맴돈다(12-10 5차: 제단 선돌 틈에서 막힘 4, 영상 없는 판은 0)"""
    global heading
    if pos is None:
        return
    yaw = math.degrees(math.atan2(y - pos[1], x - pos[0]))
    if heading is None or abs((yaw - heading + 180.0) % 360.0 - 180.0) > 10.0:   # 30° 로는 28° 비낀 4.5 m 목표를 맴돎(12-10 6차)
        lines.append(f"look {yaw:.0f} -4")
    heading = yaw


def walk_to(x, y, reach=60):
    global pos
    if pos is not None:
        turn_toward(x, y)
        d = math.hypot(x - pos[0], y - pos[1])
        n = max(1, int(math.ceil(d / STEP_CM)))
        for k in range(1, n):
            t = k / n
            lines.append(f"walk {pos[0] + (x - pos[0]) * t:.0f} {pos[1] + (y - pos[1]) * t:.0f} 120")
    lines.append(f"walk {x:.0f} {y:.0f} {reach}")
    pos = (x, y)


def walk_map(points):
    for u, v in points:
        walk_to(*w(u, v), reach=150)


# 어깨 너머 카메라(GrimPlayerCharacter CameraBoom: 팔 270 cm · SocketOffset 오른쪽 55 · 위 65, 캡슐 반 높이 96)
ARM_CM, CAM_RIGHT_CM, CAM_UP_CM, PAWN_HALF_CM = 270.0, 55.0, 65.0, 96.0


def camera_aim(px, py, pz, tx, ty, tz):
    """카메라 광선이 표적을 지나는 요 · 피치 — 시점이 돌림에 따라 움직이므로 몇 번 되풀이한다.
    폰에서 잰 요는 3.5 m 앞 표적에서 약 9° 비껴(오른쪽 어깨 55 cm) 조준점 우선 9° 밖이 된다(10차 — 꽃 둘을 놓침)"""
    yaw = math.atan2(ty - py, tx - px)
    pit = math.atan2(tz - pz, math.hypot(tx - px, ty - py))
    for _ in range(8):
        f = (math.cos(pit) * math.cos(yaw), math.cos(pit) * math.sin(yaw), math.sin(pit))
        r = (-math.sin(yaw), math.cos(yaw), 0.0)
        u = (-math.sin(pit) * math.cos(yaw), -math.sin(pit) * math.sin(yaw), math.cos(pit))
        c = [p - ARM_CM * fv + CAM_RIGHT_CM * rv + CAM_UP_CM * uv for p, fv, rv, uv in zip((px, py, pz), f, r, u)]
        v = (tx - c[0], ty - c[1], tz - c[2])
        yaw = math.atan2(v[1], v[0])
        pit = math.atan2(v[2], math.hypot(v[0], v[1]))
    return math.degrees(yaw), math.degrees(pit)


def face(label, pitch=-12, cam=False, aim_z=20.0):
    """cam: 피치는 무시하고 카메라 광선이 표적(액터 + aim_z cm)을 지나게 겨눈다 — 마법을 쏘는 겨눔"""
    x, y, z = at(label)
    global heading
    if cam:
        yaw, pitch = camera_aim(pos[0], pos[1], z + PAWN_HALF_CM, x, y, z + aim_z)
        if heading is None or abs((yaw - heading + 180.0) % 360.0 - 180.0) > 45.0:
            lines.append(f"look {yaw:.1f} {pitch:.1f}")   # 크게 돌면 look 이 4 초 안에 다 못 돈다(영상 판 — 12차: 162° 돌기가 10° 모자람) → 한 번 더
        lines.append(f"look {yaw:.1f} {pitch:.1f}")
    else:
        yaw = math.degrees(math.atan2(y - pos[1], x - pos[0]))
        lines.append(f"look {yaw:.0f} {pitch}")
    heading = yaw


def stand_near(label, dist_cm, from_label=None, reach=100):
    """대상에서 dist_cm 떨어진 자리 — 지금 자리 쪽(또는 from_label 쪽)"""
    x, y, _ = at(label)
    fx, fy = (at(from_label)[:2] if from_label else pos)
    d = math.hypot(fx - x, fy - y) or 1.0
    walk_to(x + (fx - x) / d * dist_cm, y + (fy - y) / d * dist_cm, reach=reach)   # 60 이면 소품 · 돌 둘레를 맴돌다 막힘(12-09 2차 지도 쪽)


def cast(label, key="One", pitch=-12):
    face(label, pitch, cam=True)
    lines.append("wait 0.4")
    lines.append(f"key {key} 0.15")
    lines.append("wait 1.6")


def shot(name, pitch=-8):
    lines.append(f"shot {SHOT.format(name)}")
    lines.append("wait 0.5")


# 탑 앞에서 큰길 북쪽으로 — 탑 쪽에서 첫 흥미지점이 보이는가
lines.append("# ── 출발: 탑 앞마당(Grim.Quest.Run Teleport Tut_Yard) ──")
pos = None
walk_to(*w(1002, 430), reach=150)
lines.append("look 45 -3"); heading = 45
shot("00_yard_look_ne")
walk_map([(1004, 470)])
lines.append("say 1 꺼진 화로 제단")
B = "Poi_Yard_Brazier_"
face(B + "Brazier", -4)
shot("10_brazier_from_path")
# 큰길 동쪽 담(Wall_TowerRoad_E, 길 거리 46 ~ 98 m)이 길과 제단 사이를 막는다 — 담 끝(길 거리 약 108 m)을 돌아 들어간다
walk_map([(1020, 503)])
face(B + "Brazier", -4)
shot("10b_brazier_from_wall_end")
# 담 끝에서 제단 쪽 곧은 줄(남동 126°)은 (10662, 4391) 에서 막혔다 — 같은 자리에서 141° 줄은 지나갔다(12-09 2차). 그 줄을 따라 들어간다
walk_to(10778, 4196, reach=120)
# 선돌 여섯(원 지름 약 18 m, 가운데 = 받침 · 상자)이 제단을 두른다 — 곧장 대상 쪽으로 서면 선돌에 막히거나
# 선돌이 불길을 가린다(12-09 4차: 제단 쪽 자리가 Stone_5 뒤, 숨은 등잔 자리가 Stone_0 뒤). 선돌 틈으로 드나든다.
walk_to(10300, 5650, reach=120)        # 동쪽 바깥
walk_to(9752, 5798, reach=100)         # Stone_4 · Stone_5 틈 — 제단까지 3.2 m
cast(B + "Brazier")
shot("11_brazier_lit")
walk_to(9450, 5600, reach=100)         # 제단 남쪽으로 돌아
walk_to(9150, 6350, reach=100)         # 원 안 북동 — 보이는 등잔까지 4.2 m
cast(B + "LampSeen")
shot("12_lamp_seen_lit")
# 숨은 등잔 — Stone_0 바깥. Stone_0 · Stone_5 틈으로 나가 남쪽에서 본다(불길이 선돌에서 1.5 m 비킴)
walk_to(9450, 5600, reach=100)
walk_to(9201, 5247, reach=100)         # 틈
walk_to(9150, 4750, reach=100)
cast(B + "LampHidden")
face(B + "Chest", -8)                  # 셋째 불 뒤 곧장 받침 쪽 — 3 초 솟고 다 솟으면 빛이 터진다(문 열림 알림)
lines.append("wait 4")
walk_to(9201, 5247, reach=100)         # 틈으로 다시 들어가
face(B + "Chest", -15)
shot("13_pillar_risen")
stand_near(B + "Chest", 120, reach=40)   # 받침이 땅 위 90 cm 로 높아진 뒤 2.5 m(닿음 100)에서는 F 안내가 없었다(12-10)
face(B + "Chest", -12)
lines.append("key F 0.15")
lines.append("wait 2")
shot("14_chest_open")
walk_to(9752, 5798, reach=120)         # 동쪽 틈으로 나간다(곧장 돌무더기로 가면 Stone_4 에 막힘 — 12-09 4차)

lines.append("say 2 길손의 돌무더기")
walk_map([(1040, 545)])
C = "Poi_Yard_Cairn_"
face(C + "Cairn", -4)
shot("20_cairn_from_path")
stand_near(C + "Campfire", 450)
cast(C + "Campfire")
shot("21_campfire_lit")
stand_near(C + "MapScrap", 200)
face(C + "MapScrap", -35)
lines.append("key F 0.15")
lines.append("wait 2")
shot("22_map_page")
stand_near(C + "Pot", 250)
lines.append("say 항아리 — 기본 공격")
face(C + "Pot", -20)
lines.append("key LeftMouseButton 0.15")
lines.append("wait 1.5")
shot("23_pot")

lines.append("say 3 빛가루 약초 밭")
walk_map([(1015, 625)])
if "Poi_Yard_Cairn_SignHerbs" in placed:      # 16차 — 갈림길 길잡이(작은 돌탑 · 빛 꽃)와 그 너머 서쪽 둘레길
    face("Poi_Yard_Cairn_SignHerbs", -6)
    shot("24_sign_to_herbs")
walk_map([(975, 640), (935, 655)])
H = "Poi_PondEast_Herbs_"
face(H + "HarvestCell", -6)
shot("30_herbs_from_loop")
stand_near(H + "HarvestCell", 150, reach=45)   # 3 m 에서는 F 안내가 안 떴다(12-09 2차). 닿음 45 — 뒤의 겨눔이 이 자리를 믿는다(11차)
face(H + "HarvestCell", -30)
lines.append("key F 0.15")
lines.append("wait 2")
lines.append("key F 0.15")
lines.append("wait 2")
shot("31_herbs_gather")
# 10차: 덤불 셋이 한자리(지름 1.6 m)에 모였다 — 가운데 덤불에서 3.5 m 한 자리에 서서 셋을 차례로 겨눈다.
# 아래로 20° — 4 m · -12° 에서는 꽃이 조준점 9° 밖이라 곁의 볼퍼팅어가 물을 받았다(8차)
# 덤불 무더기 가운데에서 캔 자리 쪽으로 4.5 m 에 선다 — 캔 자리에서 1.5 m 넘게 떨어져야 돌아서는 방향이 맞다
# (10차: 닿음 100 이라 캔 자리에 그대로 서서 겨눔이 비낌, 11차: 3.5 m 자리가 캔 자리 0.9 m 옆이라 거꾸로 돌아서서 11 m 헤맴)
cxs = [at(H + f"Thirsty_{k}") for k in range(3)]
mx, my = sum(c[0] for c in cxs) / 3, sum(c[1] for c in cxs) / 3
# 덤불 셋은 옆으로 한 줄(14차) — 줄에 수직으로, 캔 자리 쪽에 서서 셋이 좌우로 벌어져 보이게(앞뒤로 겹치면 앞 덤불이 시야 선을 막는다)
vx, vy = -(cxs[2][1] - cxs[0][1]), cxs[2][0] - cxs[0][0]
if vx * (pos[0] - mx) + vy * (pos[1] - my) < 0:
    vx, vy = -vx, -vy
vn = math.hypot(vx, vy) or 1.0
walk_to(mx + vx / vn * 450, my + vy / vn * 450, reach=40)
# 사람처럼 바로 2(물)를 누른다 — 시전하는 순간 시전할 마법 기준으로 대상을 다시 고르므로(12-11) 불이 골라진 채여도 덤불이 우선.
# (12 · 13차는 허공에 한 번 쏴 고른 마법을 바꾸려 했으나, 숫자 키 시전은 고른 마법을 바꾸지 않아 소용없었다)
for k in range(3):
    if k == 0:                            # 피는 순간(빛 터짐 · 덤불째 핌)을 바로 찍는다
        face(H + f"Thirsty_{k}", cam=True)
        lines += ["wait 0.4", "key Two 0.15", "wait 0.5"]
        shot("32_thirsty_bloom_burst")
        lines.append("wait 1.1")
    else:
        cast(H + f"Thirsty_{k}", key="Two", pitch=-20)
shot("32_thirsty_watered")
lines.append("wait 3")                    # 나비 · 마나초 씨앗(8차 손질)
face(H + "Thirsty_1", -14)
shot("33_thirsty_bloomed")

lines.append("say 4 재칼로프 굴")
R = "Poi_Pond_Burrow_"
walk_map([(890, 560)])
if "Poi_Trail_FloatStone_Trail" in placed:   # 16차 — 약초 밭 → 굴 들판 길(밟힌 자국 · 돌 길잡이 · 쓰러진 나무 · 레이 선돌 · 떠 있는 돌)
    face("Poi_Trail_FloatStone_Trail", -6)
    shot("35_trail_to_burrow")
walk_map([(872, 500)])        # 곧장 가면 (853, 514) 큰 나무에 걸린다(12-09 1차) — 동쪽으로 돌아
face(R + "Mound_0", -5)
shot("40_burrow_approach")
for k in range(3):
    stand_near(R + f"DryGrass_{k}", 450)
    if k == 0:                            # 태우기 전 둔덕 · 구멍을 가까이서(10차 — 9차에 구멍이 검은 호로만 보였다)
        face(R + "Hole_0", -8)
        shot("40b_burrow_mound")
    cast(R + f"DryGrass_{k}")
    if k == 0:
        # 마른 풀은 맞고 게임 시간 8 초 뒤 다 탄다(9차 영상 160 장 — 로그의 15 초는 영상 판 벽시계) → 재칼로프가 플레이어 쪽 90 cm 에 나와
        # 1 초 멈칫, 그 뒤 달아남(ini CreatureSpawn*). cast 가 이미 1.6 초 기다림
        lines.append("wait 6.7")
        shot("42_jackalope_pops")
        lines.append("wait 0.8")
        shot("43_jackalope_flees")
lines.append("wait 3")
face(R + "Mound_0", -10)
shot("41_burrow_burnt")

lines.append("say 돌아가기")
# 굴에서 탑으로 곧장(900, 440)은 연못가 (830, 462) 에서 막혔다(12-09 2차) — 들어온 길을 되짚어 길로 나간다
walk_map([(872, 500), (890, 560), (935, 655), (975, 640), (1015, 625), (1040, 545), (1004, 470), (1000, 420)])
lines.append("look 0 -3"); heading = 0
shot("50_back_tower")

# 정문 계단 오르내리기 — 발이 디딤판 위인지 보이게 카메라를 내려 찍는다(12-11 메인: 앞마당 고침 QA-LVL-233 을 눈으로).
# 계단은 월드 X 3247(아래, z 4506) → 2516(위, z 4950), Y 0 — 숨긴 경사판 YardFix_GateStepsRamp 가 디딤판 가운데를 지난다
def stair_scene():
    global heading
    lines.append("say 정문 계단")
    walk_to(3600.0, 0.0, reach=80)
    lines.append("look 180 -22"); heading = 180
    shot("51_gate_steps_below")
    walk_to(2900.0, 0.0, reach=150)              # 비탈에선 옆으로 밀려 60 cm 창을 비껴 지나쳤다(16b — 원판까지 내달림)
    lines.append("look 160 -28"); heading = 160     # 옆에서 비껴 발과 디딤판 모서리가 같이 보이게
    shot("52_gate_steps_mid_up")
    lines.append("look 180 -10"); heading = 180
    walk_to(2480.0, 0.0, reach=80)
    lines.append("look 0 -30"); heading = 0
    shot("53_gate_steps_top_down")
    walk_to(2950.0, 0.0, reach=150)
    lines.append("look 20 -28"); heading = 20
    shot("54_gate_steps_mid_down")
    walk_to(3600.0, 0.0, reach=100)
    shot("55_gate_steps_back")


stair_scene()
os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print(f"make_tour: {len(lines)} 줄 → {OUT}")

# 앞마당만(짧은 각본 — 원판 · 계단 고침을 둘러보기 전체 없이 확인): 큰길로 50 m 나갔다 돌아와 원판 북쪽 테를 넘고 정문 계단을 오르내린다
lines = ["# 만든 것: Scripts/LevelDesign/make_tour.py(앞마당만) — 손으로 고치지 않는다", "name later", "wait 2", "say 앞마당"]
pos, heading = None, None
walk_to(*w(1002, 430), reach=150)
walk_map([(1004, 470)])
lines.append("look 180 -6"); heading = 180
shot("y0_road_look_tower")
walk_map([(1001, 440)])
# 17차 전후 그림: 큰길에서 원판 북쪽 테를 보는 자리(계단 · 축대가 들어갈 곳) · 서쪽 축대를 비껴 보는 자리
walk_to(6100.0, -700.0, reach=120)            # 큰길 서쪽 떡갈나무(≈ 5725, −530)를 비껴 돈다(17차 첫 판 — 곧장 가다 줄기에 막힘)
walk_to(5500.0, -1000.0, reach=100)
lines.append("look 122 -10"); heading = 122
shot("y06_rim_wall_west")
walk_to(5700.0, 160.0, reach=100)
lines.append("look 185 -9"); heading = 185
shot("y05_road_rim_near")
# 돌계단 오르내리기(발이 디딤 위인지 — 정문 계단 52 · 54 와 같은 방식) · 원판 위에서 큰길 쪽 내려다보기(계단 윗단과 테가 만나는 선)
# 돌계단 = 원판 가운데 (4160, 0) 에서 r 9.42 ~ 11.02, 방위 −3° ~ 33° — 방위 8° 줄로 오른다
walk_to(5170.0, 142.0, reach=60)
lines.append("look 200 -30"); heading = 200
shot("y07_court_steps_up_feet")
lines.append("look 180 -10"); heading = 180
walk_to(4700.0, 90.0, reach=80)
lines.append("look 5 -22"); heading = 5
shot("y08_court_look_road")
walk_to(5150.0, 140.0, reach=60)
lines.append("look 20 -30"); heading = 20
shot("y09_court_steps_down_feet")
lines.append("look 180 -10"); heading = 180
walk_to(4000.0, 120.0, reach=120)            # 큰길 축(방위 약 11°)으로 원판 북쪽 테를 넘는다
lines.append("look 180 -15"); heading = 180
shot("y1_on_court")
stair_scene()
YARD = os.path.join(HERE, "play", "tower_poi_yard.txt")
open(YARD, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print(f"make_tour: 앞마당만 {len(lines)} 줄 → {YARD}")
