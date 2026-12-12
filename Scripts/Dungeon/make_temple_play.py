# 별빛 신전 1인 재미 판 각본을 만든다 — Scripts/Dungeon/play/temple_solo.txt (Grim.Play.Run, 키 · 마우스 입력만)
#   python Scripts/Dungeon/make_temple_play.py
# 던전 안 자리(cm) → 바깥 좌표: 원점 (-1500, 1500, -200000)(shoot_ruin.ps1 과 같다). 바닥 높이 z 는 조준에만 쓴다.
# 주문 키: -GrimStartingSpells 의 순서대로 1 Ember · 2 WaterJet · 3 Breeze(로그의 Grim.Input.Dump 로 확인). 기본 공격은 좌클릭.
# "mark <이름>" 줄은 러너가 모르는 말이라 바로 넘어가며 로그에 [Play +초] 로 남는다 → 구간 시간
import math
import os
import sys

# c3 = 유적 권장 3서클 판(play_temple.ps1 -Circle 3 — 이그니스 Fireball 을 배워 슬롯 4) → temple_solo_c3.txt
C3 = len(sys.argv) > 1 and sys.argv[1] == "c3"
# puzzle: 퍼즐 표적을 적보다 먼저 쏜다(「다 쓰러뜨린 뒤 쏘기」 없음) — 락온이 조준점 9° 안의 Grim.Target.Puzzle 을 먼저 잡는지 보는 판(흥미지점 C++ 합친 뒤)
PUZZLE_FIRST = "puzzle" in sys.argv[1:]
# 싸움(E1 · 수호자)만 표준 자동 플레이어 Low 에 맡긴다(Grim.Bot.Here — 예고를 보고 피하고 거리 규칙을 지킨다). 퍼즐 · 걷기는 각본 그대로.
# 12-11 메인: 각본 옆걸음은 예고 피함 37 ~ 44 % 로 표준 Low(82 ~ 88 %)의 절반이라 「피하지 않는 봇에게 어려운가」를 재게 된다
BOT = "bot" in sys.argv[1:] or "botmid" in sys.argv[1:]
NL = chr(10)
BOT_TIER = "Mid" if "botmid" in sys.argv[1:] else "Low"
# E1 표본(12-11 메인): 길은 치트로 가고 문 앞에서 치트를 꺼(끄면 HP · 마나가 가득 찬다) 싸움만 노치트 봇 — e1 <Low|Mid> <번호>
E1ONLY = None
if "e1" in sys.argv[1:]:
    _i = sys.argv.index("e1")
    E1ONLY = (sys.argv[_i + 1], int(sys.argv[_i + 2]))
    BOT, BOT_TIER = True, E1ONLY[0]

OX, OY = -1500.0, 1500.0
OZ = -200000.0  # 던전 자리(build_ruin.py) — 각본 Z 는 바닥 기준
EYE = 160.0
lines = ["# 별빛 신전 1인 재미 판 — make_temple_play.py 가 만든다(손으로 고치지 않는다)",
         # 신전은 어디나 가장자리가 낭떠러지 — 봇 판은 갈래(사냥꾼 · 생물 · 수호자) 상관없이 가장자리 막기(12-12 메인 ④: 사슬 69 감실 판 · 레인 Q 판이 떨어져 무효)
         "cmd Grim.Bot.LedgeGuard 1"]
# 지금 자리 · 시선 — 길이 30° 넘게 꺾이면 걷기 전에 제자리에서 먼저 돈다.
# 영상 판(-benchmark -fps=20)은 틱마다 25 cm 를 가는데 마우스 돌기는 틱마다 제한되어, 비스듬한 가까운 목표 둘레를 맴돈다(흥미지점 세션 12-10)
state = {"pos": (0.0, 0.0), "yaw": 0.0}


def w(x, y):
    return f"{x + OX:.0f} {y + OY:.0f}"


def walk(*pts, r=None):
    for p in pts:
        x0, y0 = state["pos"]
        if math.hypot(p[0] - x0, p[1] - y0) > 1:
            yaw = math.degrees(math.atan2(p[1] - y0, p[0] - x0))
            turn = (yaw - state["yaw"] + 180) % 360 - 180
            if abs(turn) > 30:
                lines.append(f"look {yaw:.0f} 0")
            state["yaw"] = yaw
        lines.append(f"walk {w(p[0], p[1])}" + (f" {r}" if r else ""))
        state["pos"] = (float(p[0]), float(p[1]))


# 카메라는 폰 눈높이에서 어깨 오른쪽 55 · 위 65 · 뒤 270 cm(CameraBoom). 폰에서 잰 요 · 피치는 4 m 앞 표적에서 4 ~ 5° 비껴
# 조준점이 엉뚱한 표적에 섰다(12-11 흥미지점 세션, 판 15 회랑 C2 · C4) — 카메라 자리에서 다시 재기를 세 번 되풀이한다
CAM = (-270.0, 55.0, 65.0)


def aim(fx, fy, fz, tx, ty, tz):
    yaw = math.degrees(math.atan2(ty - fy, tx - fx))
    pitch = 0.0
    for _ in range(3):
        c, s_ = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        cx = fx + CAM[0] * c - CAM[1] * s_
        cy = fy + CAM[0] * s_ + CAM[1] * c
        cz = fz + EYE + CAM[2]
        yaw = math.degrees(math.atan2(ty - cy, tx - cx))
        pitch = math.degrees(math.atan2(tz - cz, math.hypot(tx - cx, ty - cy)))
    # 12-11 영상 판 2: 위 값은 계획한 자리에서 잰 것이라 닿음(30 cm) 안 비껴 서면 3.4 m 앞 촛불을 5.7° 비껴 락온이 마른 풀을 잡았다 —
    # 게임이 지금 카메라 자리에서 점을 다시 재는 lookat 을 쓴다(Z 는 던전 바닥 기준 + OZ). yaw 는 다음 걸음의 꺾임 판단에만 쓴다
    lines.append(f"lookat {tx + OX:.0f} {ty + OY:.0f} {tz + OZ:.0f}")
    # 고른 대상이 바뀐 뒤 쏜다(락온 고르기 주기 0.05 초)
    lines.append("wait 0.2")
    state["yaw"] = yaw


def cast(key, n=1, gap=1.4):
    for _ in range(n):
        lines.append(f"key {key} 0.15")
        lines.append(f"wait {gap}")


def fight(fx, fy, fz, tx, ty, tz, seconds):
    """그쪽을 보고 기본 공격 · 플라미스를 섞어 누른다(소프트 락온이 가까운 적을 잡는다)"""
    aim(fx, fy, fz, tx, ty, tz)
    t = 0.0
    if C3:
        # 사람처럼: 쏘는 사이 옆걸음(A · D 번갈아 — 사냥꾼 볼트는 투사체라 피할 수 있다), 마나는 아껴 쓴다 —
        # 이그니스(21.8)는 두 바퀴에 한 번, 플라미스(8.5) 한 번, 나머지는 기본 공격. 12-10 판 10: 제자리에서 돌림을 쉬지 않고 써
        # 마나를 초당 ~17 쓰고(최대 112) 볼트를 다 맞아 E1 에서 15 초에 쓰러졌다
        lap = 0
        while t < seconds:
            side = "A" if lap % 2 == 0 else "D"
            if lap % 2 == 0:
                lines.extend(["key Four 0.15", "wait 0.35"])
            lines.extend(["key One 0.15", "wait 0.4", f"key {side} 0.6", "key LeftMouseButton 0.1", "wait 0.35", "key LeftMouseButton 0.1", "wait 0.35"])
            t += 2.4 if lap % 2 == 0 else 1.9
            lap += 1
        return
    while t < seconds:
        lines.append("key LeftMouseButton 0.1")
        lines.append("wait 0.45")
        t += 0.55
        if int(t / 0.55) % 5 == 0:
            lines.append("key One 0.15")
            lines.append("wait 0.9")
            t += 1.05


def mark(name):
    lines.append(f"mark {name}")


# 카메라 자기 숨김 전 · 후(QA-CHR-026, 12-11): 영상 판 3 E1 싸움 끝 자리 — E1 남서 구석(벽에서 42 cm)에서 북쪽을 본다. c3 camhide
if "camhide" in sys.argv[1:]:
    mark("시작_도착")
    lines.append("wait 2")
    lines.append(f"cmd BugItGo {7868 + OX:.0f} {2692 + OY:.0f} {-400 + 110 + OZ:.0f}")
    lines.append("cmd Walk")
    lines.append("wait 2")
    lines.append("look 73 0")
    lines.append("wait 1")
    for label, value in (("끔", 0), ("켬", 1)):
        lines.append(f"cmd Grim.Camera.SelfHide {value}")
        lines.append("wait 1.5")
        mark(f"구석_숨김_{label}")
        lines.append(f"shot Saved/QA/play/temple_camhide_{'off' if value == 0 else 'on'}.png")
    state["pos"], state["yaw"] = (7868.0, 2692.0), 73.0
    walk((8200, 3400))
    lines.append("look 73 0")
    lines.append("wait 1.5")
    mark("방_가운데")
    lines.append("shot Saved/QA/play/temple_camhide_center.png")
    # 그림자(12-11 메인): 숨긴 동안 내 화면에서 몸 그림자도 빠지는지 — 밝은 테라스에서 늘 숨김(2) · 끔(0)을 네 방향으로
    lines.append(f"cmd BugItGo {4300 + OX:.0f} {0 + OY:.0f} {110 + OZ:.0f}")
    lines.append("cmd Walk")
    lines.append("wait 2")
    for yaw in (0, 90, 180, 270):
        lines.append(f"look {yaw} -35")
        for value, tag in ((0, "show"), (2, "hide")):
            lines.append(f"cmd Grim.Camera.SelfHide {value}")
            lines.append("wait 1")
            lines.append(f"shot Saved/QA/play/temple_camshadow_{yaw}_{tag}.png")
    lines.append("cmd Grim.Camera.SelfHide -1")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_camhide.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

mark("시작_도착")
lines.append("wait 2")
walk((950, 0), (1750, -100))
mark("회랑")
# C2 는 옆에서 — (1750, -100) 에서 겨누면 C2 와 먼 C4 가 거의 한 줄이라, 조준점 우선 락온(흥미지점 합침 a79cd14f1)이 C4 를 잡아
# 회랑 문이 안 열렸다(12-10 판 12 · 퍼즐 판 막힘 95)
# 12-11 겉보기 반지름 락온(26286f899): 원래 자리 (1750, -100) 에서 먼저 C2 를 겨눠 본다(로그 Grim.Targeting.LogChoice 로 무엇을 잡았나 본다).
# 놓쳐도 회랑 문이 열리게 옆 자리에서 한 번 더(이미 켜진 등잔을 또 맞혀도 그대로다)
aim(1750, -100, 0, 2150, -175, 120)
cast("One")
walk((1850, 150))
aim(1850, 150, 0, 2150, -175, 120)
cast("One")
walk((2500, 40))
aim(2500, 40, 0, 2850, 175, 110)
cast("One")
walk((2500, -40))
aim(2500, -40, 0, 2850, -175, 110)
cast("One")
lines.append("wait 4")
walk((2850, 0), (3650, 0), (4300, 0))
mark("테라스")
lines.append("look 0 2")
state["yaw"] = 0.0
lines.append("wait 3")
lines.append("shot Saved/QA/play/temple_terrace.png")

# 1서클 혼자 옛 서고(QA-DGN-057, 12-12 메인): 들머리 → 회랑 → 테라스 → 불 섬 남쪽 문 → 서고 상자 OldRuin_Library 를 F 로 연다.
# 싸우지 않고 걷기만 한다(추적자 둘이 서고 안 서쪽 둑에 있다 — 덤비는지 · 상자까지 닿는지를 본다). play_temple -Circle 1 -NoCheat 로 돈다. c1library
# 회랑 → 테라스 흰 막 가리기(12-12 메인): c1library 와 같은 길을 테라스까지만 걷고 5 초 서 있다 끝. 판마다 -ExtraCmds 로 견준다:
# 그대로 + Grim.Camera.LogClip 2 / ShowFlag.EyeAdaptation 0 / ShowFlag.Fog 0 · ShowFlag.VolumetricFog 0. corridorexit
if "corridorexit" in sys.argv[1:]:
    walk((4700, 0))
    mark("테라스_안")
    lines.append("wait 5")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_corridorexit.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

if "c1library" in sys.argv[1:]:
    walk((4700, 0), (4700, 1050), (4700, 2550))
    mark("서고_문")
    walk((4700, 3000), (4320, 3600))
    lines.append(f"lookat {4150 + OX:.0f} {3600 + OY:.0f} {-400 + 40 + OZ:.0f}")
    lines.append("wait 0.5")
    mark("서고_상자")
    lines.append("key F 0.15")
    lines.append("wait 1.5")
    lines.append("shot Saved/QA/play/temple_c1library_chest.png")
    lines.append("wait 10")
    mark("서고_10초_뒤")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_c1library.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# 웅덩이 떨어짐 확인(QA-DGN-066, 12-11): 물이 빠지기 전(수문 닫힘) 물 섬 웅덩이에 들어가면 섬 입구로 되돌아오는지. poolcheck
# 난간(115 ~ 160 cm)은 걸어서도 뛰어서도 못 넘게 지었으므로, 「넘어 들어간」 경우는 BugItGo 로 만든다 —
# ① 웅덩이 위 공중(바닥 면 + 200)에서 떨어뜨리기(뛰어넘기 · 다른 각도) ② 웅덩이 바닥에 바로 놓기(굴 어귀 쪽)
if "poolcheck" in sys.argv[1:]:
    walk((4700, 0), (4700, -1050), (4700, -2450), (4700, -2600))
    mark("물섬_도착")
    lines.append("wait 2")
    for label, shot, (px, py, pz) in (("웅덩이_위에서", "air", (5700, -3500, -400)), ("웅덩이_바닥", "bed", (5300, -3200, -1000))):
        lines.append(f"cmd BugItGo {px + OX:.0f} {py + OY:.0f} {pz + OZ:.0f}")
        # BugItGo 는 유령(충돌 끔 · 날기)으로 남긴다 — 걷기로 되돌려야 떨어지고 상자에 닿는다(12-11 첫 웅덩이 판: 되돌림 0)
        lines.append("cmd Walk")
        lines.append("wait 6")
        mark(f"{label}_뒤")
        lines.append(f"shot Saved/QA/play/temple_pool_{shot}.png")
    state["pos"] = (4700.0, -2450.0)
    walk((4700, -2600))
    mark("섬입구_걸음")
    lines.append("wait 1")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_poolcheck.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# 낮은 난간 뛰어넘기(12-11 메인): F3 앞 동쪽 난간(70 cm)을 넘어 웅덩이로 뛰어들면 수문이 닫힌 동안 섬 입구로 되돌아오는지. lowrail
# 각본은 키를 하나씩만 누르므로 W 로 달리다 떼자마자 Space(감속 0.25 초 안 — 앞으로 가는 힘이 남는다), 공중에서 다시 W
if "lowrail" in sys.argv[1:]:
    walk((4700, 0), (4700, -1050), (4700, -2450), (4700, -2600))
    mark("물섬_도착")
    # F3 받침(6650, -3600) 남쪽 1.5 m — 낮은 난간(y -3850 ~ -3350, 둑 벽 윗면 x 6400 ~ 6500) 앞
    walk((6800, -2550), (6800, -3050), (6800, -3750), (6620, -3750))
    lines.append("look 180 -10")
    lines.append("wait 1")
    lines.append("shot Saved/QA/play/temple_lowrail_before.png")
    lines.append("key W 0.25")
    lines.append("key SpaceBar 0.15")
    lines.append("key W 1.2")
    lines.append("wait 6")
    mark("낮은난간_넘은_뒤")
    lines.append("shot Saved/QA/play/temple_lowrail_after.png")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_lowrail.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# F3 푸는 순간(QA-DGN-051, 12-11 메인 「푸는 순간 물낯이 화면에 들어오는 그림」): 판 46 은 개 싸움 중 빗나간 불이 F3 을 먼저 켜
# 그림이 물 빠진 뒤였다 — 섬에 닿자마자 F1 · F2 를 켜고 F3 앞에서 맞힐 때마다 1 · 3 · 6 · 10 초 뒤 그림. f3moment
if "f3moment" in sys.argv[1:]:
    walk((4700, 0), (4700, -1050), (4700, -2450), (4700, -2600))
    mark("물섬_도착")
    walk((4800, -3100), r=30)
    aim(4800, -3100, -600, 4800, -3450, -480)
    cast("One", 3, gap=3)
    walk((4800, -2600), (6800, -2550), (6800, -3050), (6650, -3050))
    aim(6650, -3050, -600, 6650, -2700, -480)
    cast("One", 3, gap=3)
    walk((6800, -3050), (6820, -3600))
    aim(6820, -3600, -600, 6650, -3600, -480)
    lines.append("shot Saved/QA/play/temple_f3m_0_before.png")
    for hit in range(3):
        mark(f"F3_맞힘_{hit + 1}")
        lines.append("key One 0.15")
        at = 0
        for t in (1, 3, 6, 10):
            lines.append(f"wait {t - at}")
            lines.append(f"shot Saved/QA/play/temple_f3m_{hit + 1}_{t:02d}s.png")
            at = t
    mark("F3_끝")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_f3moment.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# 물 섬 개 싸움만(QA-DGN-053, 12-11 메인): 영상 판 3 에서 락온이 개 대신 등잔 F1 을 40 번 잡았다 —
# 「개가 후보인데 짐」인지 「개가 후보가 아님(가림 · 원뿔 밖)」인지 LogChoice 2 의 적 후보 표로 센다. c3 waterfight
if "waterfight" in sys.argv[1:]:
    lines.append("cmd Grim.Targeting.LogChoice 2")
    walk((4700, 0), (4700, -1050), (4700, -2450), (4700, -2600))
    mark("물섬_도착")
    fight(4700, -2600, -600, 5300, -2650, -500, 30)
    mark("물섬_싸움_30초")
    fight(4700, -2600, -600, 5000, -2700, -500, 30)
    mark("물섬_싸움_60초")
    fight(4700, -2600, -600, 5600, -2650, -500, 30)
    mark("물섬_싸움끝")
    lines.append("wait 1")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_waterfight.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# 물 섬 개 싸움 표본(12-11 메인): E1 표본처럼 길은 치트로 가고 섬 앞 둑길에서 치트를 꺼 가득 쉰 뒤, 섬 들머리에서
# 표준 자동 플레이어 Creatures 로 한 판 — dogs <Low|Mid> <번호>. 개는 하나가 북쪽 둑 서편(들머리에서 4 m), 둘이 동편(14 ~ 17 m)이라 둑길(섬 끝에서 9 m)에서 쉰다
# 수호자 표본(12-11 메인, Q451 「Mid 반쯤 이김 · 2.5 분 안팎」): 퍼즐 · 길은 건너뛰고 수호자 섬 앞(11300, 0)에 놓은 뒤 치트를 꺼
# 가득 찰 때까지 쉬고 표준 봇이 E1 표본처럼 싸운다 — guardian <Low|Mid> <번호>. 수호자는 거리로만 깬다(GrimBossAIController WakeRadius)
if "guardian" in sys.argv[1:]:
    _i = sys.argv.index("guardian")
    tier, num = sys.argv[_i + 1], int(sys.argv[_i + 2])
    lines.append("wait 2")
    lines.append(f"cmd BugItGo {11300 + OX:.0f} {0 + OY:.0f} {110 + OZ:.0f}")
    lines.append("cmd Walk")
    lines.append("wait 2")
    lines.append("look 0 0")
    mark("수호자앞_쉼")
    lines.append("cmd GrimSuperCheat 0")
    lines.append("rest 240")
    lines.append(f"walk {w(11800, 0)}")
    mark("수호자_싸움")
    lines.append(f"bot {tier} Boss 20 300 temple_guardian_{tier.lower()}{num}")
    lines.append("wait 2")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", f"temple_guardian_{tier.lower()}{num}.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# 사람 화면 한 장(12-11 메인): 조준점은 개 위에 열려 있는데 완드 끝 주문이 웅덩이 난간에 막히는 장면 — 「사람도 겪는가」의 근거. aimblock
# 섬 서쪽 둑(4700, -3200)에서 웅덩이 건너 북쪽 둑 동편 개 D2(6100, -2600, 들머리에서 15 m · 깨움 8 m 밖이라 제자리)를 본다 —
# 카메라(바닥 위 약 2.3 m)는 120 cm 웅덩이 난간 너머를 보지만 완드 끝(약 1.2 m)은 난간 높이다. 치트는 켠 채(맞아도 안 죽음)
# 12-11 첫 판: 서쪽 둑에서는 락온이 개 대신 등잔 F3 을 잡았다 → 남쪽 둑(5950, -4250)에서 웅덩이 건너 북쪽 둑 D1(5100, -2600, 17 m)을 본다 —
# 등잔 F1 · F3 은 시선에서 28 ° · 74 ° 밖, 주문은 북쪽 웅덩이 난간(120 cm) 높이로 낮아져 막힌다. 들어가는 길은 BugItGo(섬 길 걷기 없이)
if "aimblock" in sys.argv[1:]:
    lines.append("wait 2")
    lines.append(f"cmd BugItGo {5950 + OX:.0f} {-4250 + OY:.0f} {-600 + 110 + OZ:.0f}")
    lines.append("cmd Walk")
    lines.append("wait 3")
    mark("남쪽_둑")
    for n in range(3):
        lines.append(f"lookat {5100 + OX:.0f} {-2600 + OY:.0f} {-600 + 50 + OZ:.0f}")
        lines.append("wait 0.4")
        lines.append(f"shot Saved/QA/play/temple_aimblock_{n}_aim.png")
        lines.append("key One 0.15")
        lines.append("wait 0.25")
        lines.append(f"shot Saved/QA/play/temple_aimblock_{n}_fly.png")
        lines.append("wait 2.5")
    lines.append("wait 1")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_aimblock.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# 숨은 상자(QA-DGN-068, 12-11 메인): 아래 물길 상자 OldRuin_Hidden 곁에 놓고 F 로 연다 → 곧바로 다시(비어 있어야) → 하루를 넘겨 다시(차야).
# 하루 넘기기 = 하루 길이를 0.05 분(3 초)으로 줄이고 5 초 기다림. 로그 「상자 OldRuin_Hidden — … 가 엶(N일째)」이 두 번이어야 한다. hiddenchest
if "hiddenchest" in sys.argv[1:]:
    lines.append("wait 2")
    lines.append(f"cmd BugItGo {4200 + OX:.0f} {-1750 + OY:.0f} {-940 + 110 + OZ:.0f}")
    lines.append("cmd Walk")
    lines.append("wait 2")
    for tag in ("first", "again", "nextday"):
        if tag == "nextday":
            lines.append("cmd grim.Time.DayLength 0.05")
            lines.append("wait 5")
            lines.append("cmd grim.Time.DayLength 48")
            lines.append("wait 1")
        lines.append(f"lookat {4270 + OX:.0f} {-1600 + OY:.0f} {-940 + 40 + OZ:.0f}")
        lines.append("wait 0.5")
        mark(f"숨은상자_{tag}")
        lines.append("key F 0.15")
        lines.append("wait 1.5")
        lines.append(f"shot Saved/QA/play/temple_hiddenchest_{tag}.png")
        lines.append("wait 4")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_hiddenchest.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

if "dogs" in sys.argv[1:]:
    _i = sys.argv.index("dogs")
    tier, num = sys.argv[_i + 1], int(sys.argv[_i + 2])
    walk((4700, 0), (4700, -1050), (4700, -1500))
    mark("물섬_앞_쉼")
    lines.append("cmd GrimSuperCheat 0")
    lines.append("rest 240")
    walk((4700, -2450))
    mark("물섬_싸움")
    lines.append(f"bot {tier} Creatures 22 150 temple_dogs_{tier.lower()}{num}")  # 22 m: 엇갈린 둘(D2 · D3, 들머리에서 14 ~ 17 m)까지 센다
    lines.append("wait 2")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", f"temple_dogs_{tier.lower()}{num}.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# ── 불 섬: 덩굴 문 · 감실(사냥꾼 추적자 둘이 불의 인장을 지킨다) · 감실 화로(불의 인장) ──
# 12-12 메인(QA-DGN-057 안 D + C): 추적자 둘은 서고 북쪽이 아니라 덩굴 문 뒤 감실 C2 안 (6550, 3250) · (6650, 3550) 의 DgnTracker
walk((4700, 0), (4700, 1050), (4700, 2550), (4700, 3400))
mark("불섬_도착")
if E1ONLY:
    # E1 만 재는 판: 감실 추적자는 치트 피해로 쓰러뜨려 둔다(E1 숫자에 섞이지 않게 — 따라오면 잠긴 방 적이 늘어난다). 종류 피해는 가장 가까운 하나씩
    lines.append("cmd Grim.Hunters.Damage 9999 DgnTracker")
    lines.append("wait 0.5")
    lines.append("cmd Grim.Hunters.Damage 9999 DgnTracker")
    lines.append("wait 0.5")
# 덩굴 앞(덩굴은 x 6220 — 지나치면 문에 붙어 문 몸만 맞는다)에서 세 번
walk((5900, 3400))
mark("덩굴_앞")
aim(5900, 3400, -400, 6220, 3400, -360)
cast("One", 3, gap=3)
lines.append("wait 3")
mark("덩굴_탄_뒤")
# 3서클 감실 추적자 구간(12-12 메인 사슬 69 ④): 덩굴이 타는 순간 둘이 어떻게 반응하는지 · 문틈에 끼는지 · 싸움이 어디서 벌어지는지를
# 영상으로 — 싸움은 봇(Here Hunters Mid, 반경 20 m)이 한다. 감실을 열고 열주 쪽으로 끌어내는 것은 봇 거리 띠에 맡긴다. c3tracker
if "c3tracker" in sys.argv[1:]:
    lines.append("wait 4")
    mark("덩굴_탄_4초_뒤")
    lines.append("cmd GrimSuperCheat 0")
    lines.append("bot Mid Hunters 20 150 temple_c3tracker")
    lines.append("wait 2")
    mark("감실_싸움끝")
    walk((6350, 3400), (6450, 3400))
    aim(6450, 3400, -400, 6650, 3400, -330)
    cast("One", 2, gap=3)
    lines.append("wait 6")
    mark("불인장_다리")
    lines.append("wait 2")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_c3tracker.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)
if not E1ONLY:
    # 감실 추적자 둘 — 덩굴이 타 열린 감실 쪽을 보고(한 바퀴 각본 판)
    fight(5900, 3400, -400, 6550, 3250, -300, 30)
    mark("불섬_둘째")
    fight(5900, 3400, -400, 6650, 3550, -300, 30)
    mark("불섬_싸움끝")
walk((6350, 3400), (6450, 3400))
aim(6450, 3400, -400, 6650, 3400, -330)
cast("One", 2, gap=3)
lines.append("wait 6")
mark("불인장_다리")

# 떨어짐 확인(QA-DGN-065, 12-11): 솟은 불 다리(폭 360, y 3220 ~ 3580) 옆으로 일부러 걸어 떨어진다 → 구름 바다에서 섬 입구 C 로 되돌림 →
# 그 자리에서 다시 걸어지는지(바닥 속에 끼지 않는지). fallcheck
if "fallcheck" in sys.argv[1:]:
    walk((6900, 3400), (7300, 3400))
    # 북쪽(+Y)을 보고 W 를 1.5 초 — walk 는 되돌린 뒤에도 같은 목표로 걸어 다시 떨어지므로 키로만
    lines.append("look 90 0")
    lines.append("key W 1.5")
    state["yaw"] = 90.0
    lines.append("wait 8")
    mark("떨어짐_뒤")
    lines.append("shot Saved/QA/play/temple_fall_respawn.png")
    walk((4700, 3300))
    mark("섬입구_걸음")
    lines.append("wait 1")
    lines.append("quit")
    out = os.path.join(os.path.dirname(__file__), "play", "temple_fallcheck.txt")
    open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
    print(f"{out}: {len(lines)} 줄")
    sys.exit(0)

# ── 탑 밑 방(잠기는 싸움 방 — 사냥꾼 대장) → 바람 탑 ──
# 문 바로 안의 가림 벽(x 7950)을 남쪽으로 돌아 든다
# 문 앞에서 숨 고르기 — 사람은 마나가 바닥인 채 잠기는 방에 들지 않는다. 12-11 판 13: 각본이 불섬에서 적이 다 쓰러진 뒤에도
# 정해진 시간만큼 마법을 눌러 마나 ~40 으로 들어가 잠긴 지 8 초에 「마나가 모자라다」. 마나 112 · 회복 2/s(싸움 뒤 ×1.5)라 40 초면 가득
walk((6900, 3400))
mark("E1_문앞_쉼")
if E1ONLY:
    lines.append("cmd GrimSuperCheat 0")
# 가득 찰 때까지 쉰다(rest — 각본 기본 최대 240 초). 12-11 판 13: 마나 ~40 으로 들어가 잠긴 지 8 초에 「마나가 모자라다」
lines.append("rest 240")
walk((7750, 3400), (7850, 3400), (7850, 3050), (8100, 3050))
mark("E1_싸움")
if BOT:
    lines.append(f"bot {BOT_TIER} Hunters 12 240 " + (f"temple_e1_{E1ONLY[0].lower()}{E1ONLY[1]}" if E1ONLY else "temple_e1"))
    if E1ONLY:
        lines.append("wait 2")
        lines.append("quit")
        out = os.path.join(os.path.dirname(__file__), "play", f"temple_e1_{E1ONLY[0].lower()}{E1ONLY[1]}.txt")
        open(out, "w", encoding="utf-8").write(NL.join(lines) + NL)
        print(f"{out}: {len(lines)} 줄")
        sys.exit(0)
    lines.append("look 0 -5")
    state["yaw"] = 0.0
    mark("E1_싸움끝")
else:
    # 대장(체력 300)이 추적자 둘을 부른다(12-10 2회차: 40 초에 대장 체력 23 만 깎여 방이 안 열렸다) — 넉넉히, 대장 쪽을 보며
    fight(8100, 3050, -400, 8250, 3400, -300, 50)
    mark("E1_싸움_50초")
    fight(8100, 3050, -400, 8400, 3300, -300, 50)
    mark("E1_싸움_100초")
    fight(8100, 3050, -400, 8300, 3650, -300, 50)
    mark("E1_대장끝")
    # 둘러보며 남은 적(12-10 6회차: 부른 추적자 하나가 가림 벽 남쪽 기둥 뒤에 서서 방이 안 열렸다 — 앞만 쏘던 각본 탓, 사람은 돌아본다)
    for tx, ty in ((7900, 3150), (7900, 3600), (8150, 3800), (8500, 3700), (8550, 3200), (8300, 2950)):
        fight(8100, 3050, -400, tx, ty, -260, 8)
    mark("E1_싸움끝")
# 방 가운데에서 동쪽 문(탑으로 나가는 문) 쪽을 보고 찍는다 — 12-10 메인: 벽 모서리에 붙어 찍혀 방이 안 보였다. HUD 체력 · 마나는 치트 없는 판의 판정 근거
walk((8200, 3400))
lines.append("look 0 -5")
state["yaw"] = 0.0
lines.append("wait 1.5")
lines.append("shot Saved/QA/play/temple_e1_after.png")
# (8450, 3050) 를 거쳐 가면 무너진 모서리 돌(DgnTowerRubble, (8450, 2950) 300 × 240)에 걸린다(12-10 판 8 막힘 1) — 위로 비껴 간다
walk((8450, 3400), (8700, 3400), (8850, 3400), (8850, 3000))
mark("탑_오름")
for lap in range(2):
    walk((9650, 3000), (9650, 3800), (8850, 3800), (8850, 3000))
walk((8800, 2800))
mark("탑_꼭대기")
lines.append("look 180 -5")
state["yaw"] = 180.0
lines.append("wait 3")
lines.append("shot Saved/QA/play/temple_tower_top.png")
for stand, lamp in (((9300, 3150), (9150, 2950)), ((9150, 3250), (9400, 3400)), ((9350, 3200), (9150, 3550))):
    walk(stand, r=30)
    aim(stand[0], stand[1], 1400, lamp[0], lamp[1], 1500)
    cast("Three", 2, gap=2.5)
    cast("One", 2, gap=2.5)
lines.append("wait 8")
mark("바람인장_다리")
walk((8800, 2800), (8620, 2705), (5150, 700), (4900, 600))
mark("테라스_돌아옴")

# ── 물 섬: 검은 개 · 젖은 촛불 셋 → 물 빠짐 → 굴 어귀 화로(물의 인장) → 굴 → 서고 ──
walk((4700, 0), (4700, -1050), (4700, -2450), (4700, -2600))
mark("물섬_도착")
# 검은 개 셋(12-11 북쪽 둑 서편으로 — 들머리에서 동쪽을 보고 싸운다) — 12-10 4회차: 20 초에 하나만 쓰러져, 셋째 촛불을 쏠 때 락온이 남은 개를 잡아 수문이 안 열렸다. 다 쓰러뜨릴 때까지(둘레를 돌며)
if not PUZZLE_FIRST:
    fight(4700, -2600, -600, 5300, -2650, -500, 30)
    mark("물섬_싸움_30초")
    fight(4700, -2600, -600, 5000, -2700, -500, 30)
    mark("물섬_싸움_60초")
    fight(4700, -2600, -600, 5600, -2650, -500, 30)
    mark("물섬_싸움끝")
walk((4800, -3100), r=30)
aim(4800, -3100, -600, 4800, -3450, -480)
cast("One", 3, gap=3)
# 12-11 영상 판 2: 첫 촛불 자리에서 둘째로 비스듬히 가다 남쪽 2.6 m 로 휘어 수문 경사로(DgnRamp_5)로 내려가 갇혔다 — 둑 위(도착 줄)로 먼저 올라 동쪽으로
walk((4800, -2600), (6800, -2550), (6800, -3050), (6650, -3050))
aim(6650, -3050, -600, 6650, -2700, -480)
cast("One", 3, gap=3)
# 12-11 F3 을 동쪽 둑 가운데(6650, -3600)로 — 동쪽에서 서쪽을 보고 켜야 등잔 너머로 물 빠짐이 화면에 든다(QA-DGN-051)
walk((6800, -3050), (6820, -3600))
aim(6820, -3600, -600, 6650, -3600, -480)
# 푸는 순간 물낯이 화면에 드는지(QA-DGN-051) — 맞힐 때마다 1.5 · 3 초 뒤 그림. 앞의 70 cm 낮은 난간 너머로 웅덩이가 보여야 한다
for hit in range(3):
    lines.append("key One 0.15")
    lines.append("wait 1.5")
    lines.append(f"shot Saved/QA/play/temple_f3_hit{hit + 1}_a.png")
    lines.append("wait 1.5")
    lines.append(f"shot Saved/QA/play/temple_f3_hit{hit + 1}_b.png")
if PUZZLE_FIRST:
    # 촛불을 먼저 켠 뒤 개 셋과 싸운다(웅덩이 남쪽 둑 쪽)
    fight(6820, -3600, -600, 5600, -2650, -500, 30)
    mark("물섬_싸움_30초")
    fight(6820, -3600, -600, 5000, -2700, -500, 30)
    mark("물섬_싸움끝")
lines.append("wait 10")
mark("물빠짐")
lines.append("shot Saved/QA/play/temple_drained.png")
walk((6800, -3050), (6500, -3050), (5500, -3050), (5400, -3300), (5000, -3200), (4900, -3200))
aim(4900, -3200, -1100, 4650, -3340, -1050)
cast("One", 2, gap=3)
mark("물인장")
walk((4450, -3200), (4200, -3200), (4200, 1100), (4200, 2400), (4200, 2900))
mark("서고_도착")
walk((4700, 2900), (4700, 2550), (4700, 1050), (4700, 0))
mark("테라스_셋째")

# ── 가운데 다리 → 성소 → 수호자 섬 ──
walk((5250, 0), (7750, 0), (8100, 0), (8300, -350), (8900, -350), (9100, 0), (9500, 0))
mark("성소")
lines.append("look 0 5")
state["yaw"] = 0.0
lines.append("wait 3")
lines.append("shot Saved/QA/play/temple_sanctum.png")
walk((10550, 0), (11300, 0))
mark("수호자섬")
lines.append("wait 4")
lines.append("shot Saved/QA/play/temple_guardian.png")
mark("수호자앞")
# 사람도 쉬고 들어간다(12-11 메인) — 수호자 섬 앞에서 HP · 마나가 가득 찰 때까지
lines.append("rest 240")
# 수호자 싸움(둥근 방 R6, 보스 자리 (12300, 0)) — 들어가서 가운데를 보며 쏜다. 치트 없는 판이면 받은 피해 · 남은 HP 를 그림으로 남긴다
walk((11800, 0))
# 돌진이 사람을 입구 밖으로 밀어낸다(12-10 판 8: 밖에서 쏘는 동안 방이 6 초 비어 수호자가 네 번 처음으로) —
# 사람처럼 5 초마다 방 안 자리로 걸어 돌아온다(이미 그 자리면 걷기는 바로 끝난다)
targets = ((12300, 0), (12300, 400), (12300, -400), (12000, 300), (12000, -300), (12500, 0))
# 끝까지(최대 300 초) — 12-11 판 13: 실제로 한 바퀴(걸어 돌아옴 + 5 초 × 4)가 ~38 초라 여덟 바퀴. 쓰러진 시각은 서버 로그로 잰다
if BOT:
    lines.append(f"bot {BOT_TIER} Boss 20 300 temple_guardian")
    mark("수호자_싸움끝")
for i in range(0 if BOT else 8):
    tx, ty = targets[i % len(targets)]
    for _ in range(4):
        lines.append(f"walk {w(11800, 0)}")
        fight(11800, 0, 0, tx, ty, 120, 5)
    mark(f"수호자_싸움_{i + 1}바퀴")
lines.append("shot Saved/QA/play/temple_guardian_after.png")
mark("끝_수호자")

out = os.path.join(os.path.dirname(__file__), "play", ("temple_solo_c3" if C3 else "temple_solo") + ("_puzzle" if PUZZLE_FIRST else "") + (("_botmid" if BOT_TIER == "Mid" else "_bot") if BOT else "") + ".txt")
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(lines) + "\n")
print(f"{out}: {len(lines)} 줄")
