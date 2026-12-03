"""젬냥 제자리 동작의 액터 움직임(루트 곡선) — 한 표에서 세 곳이 같은 숫자를 읽는다(메인 12-03 ②).

- `blender_gemew_actions.py`: 디딘 발을 이 곡선대로 세상에 붙여 둔다(몸 기준으로는 반대로 밀림).
- `art/tools/rig_check.py`: 이 곡선을 루트에 걸어 세상 좌표에서 디딘 발 미끄러짐을 잰다(한계는 걷기와 같은 값).
- 굽기 · 언리얼: 같은 표를 애니메이션 곡선(`RootDist` cm · `RootYaw` 도, 프레임마다)으로 내보내 게임이 액터를 그만큼 밀고 돌린다.

블렌더 몸은 -Y 를 보고(앞 = -Y, 왼쪽 = +X), yaw + 는 위에서 봐 시계 반대(왼돌기). 시각 t 는 동작 시간 몫(0 ~ 1).
bpy 없이 읽힌다(순수 파이썬)."""
import math
import os

FPS = 24
# 걷기 땅 속도(m/s) — 걸음 계획(PLAN walk: 디딤 16.5 cm ÷ (β 0.69 × 26 f))의 값. 굽기가 걸음과 같은지 확인한다(rig_check 디딘 발 중앙값은 22.01)
WALK_V = 0.22074


def seg(t, a, b):
    """a ~ b 에서 0 → 1 매끄럽게(blender_gemew_actions.seg 와 같은 식)."""
    if t <= a:
        return 0.0
    if t >= b:
        return 1.0
    u = (t - a) / (b - a)
    return u * u * (3 - 2 * u)


def _turn_s(t):
    return seg(t, 0.0, 0.15) * (1.0 - seg(t, 0.75, 0.9))  # 0.9 에 다 돎 — 남은 0.1 에 마지막 발이 쉰 자리로


WALK_F = 26  # 걷기 한 주기 프레임(blender_gemew_actions PLAN walk — 굽기에서 맞는지 확인)
# 동작 → frames(프레임 수) · s(t)(걸음 세기 0 ~ 1) · speed(m/s, 앞으로 s × speed) · yaw(도, 동작 전체에서 도는 각 — 도는 빠르기는 s 에 비례)
# · pivot(도는 가운데: 이 뼈들의 쉰 자세 머리 y 평균, x = 0) · tw0 ~ tw1(걷기 시각, 주기 — 처음 · 끝)
# 출발: 걸음 시각 −17/26 → 18/26(35 f · 1.46 s), s 는 걸음 시각 0 까지(0.71 s, 80 % 는 0.49 s) 0 → 1 — 끝에 디딘 발 넷이 모두 s = 1 에서 디뎌야 걷기 f18 자세와 이음 0.
# 시작 시각은 첫 프레임에 거의 끝난 휘두름이 없게 고름(−0.5 는 뒷오른발이 남은 0.03 주기에 5 cm 를 옮겨 땅을 끌었다): 뒷오른발 첫 걸음 50 % 남음 · 앞오른발 곧 뗌
# 멈춤: 나오는 걷기 위상 → + 32/26 주기(32 f · 1.33 s), s 는 0.54 s 에 1 → 0 — 남은 시간에 발을 한 번씩 모아 끝에 쉰 자리(마지막 디딤을 남은 거리만큼 앞에).
# 첫 프레임에 휘두르던 앞왼발(디딤 0.18)은 걷던 대로 디뎌야 이음 0 이라 그 뒤 한 번 더 디딜 1.18 주기 넘게 둔다
# 걷기 위상 진입 · 나옴(메인 12-03 결정 「짧게 + 위상 진입」): 출발은 걷기 f18 자세로 끝나 게임이 걷기를 그 위상(18/26)부터 틀고,
# 멈춤은 걷기 f0(뒷왼발 디딤) · f14(뒷오른발 디딤) 두 곳에서 나온다(`WalkStop` · `WalkStopR` — 게임은 다음에 오는 쪽을 고름, 기다림 최대 0.58 s).
# 출발 끝은 앞오른발(디딤 0.68)이 s = 1 로 디딘 뒤라야 네 발이 모두 걷기 자리라 18 보다 짧게는 안 된다(f17 · f19 에 붙이면 4.5 cm 튐).
# 예전 긴 안(v15): 출발 43 f → 걷기 f0(이음 0.39 cm), 멈춤은 f0 에서만(기다림 최대 1.08 s) — GEMEW_START_END_F=26 로 다시 구울 수 있다.
# GEMEW_START_END_F · GEMEW_STOP_FROM_F 는 시험용(위상을 바꿔 재 보기)
START_END_F = int(os.environ.get("GEMEW_START_END_F", "18"))
STOP_FROM_F = int(os.environ.get("GEMEW_STOP_FROM_F", "14"))  # WalkStopR 이 나오는 걷기 프레임
_SF = 17 + START_END_F
STOP_F = 32
TURN30_F = int(os.environ.get("GEMEW_TURN30_F", "16"))
STOP_SLOW_F = float(os.environ.get("GEMEW_STOP_SLOW_F", "10"))  # 걸음이 잦아드는 프레임 — 멈추며 더 가는 거리


def _stop(f_from):
    return dict(frames=STOP_F, s=lambda t: 1.0 - seg(t, 0.0, STOP_SLOW_F / STOP_F), speed=WALK_V, tw0=f_from / WALK_F,
                tw1=(f_from + float(STOP_F)) / WALK_F, walk_from=f_from)


ROOT_BY = {
    "Gemew_WalkStart": dict(frames=_SF, s=lambda t: seg(t, 0.0, 17.0 / _SF), speed=WALK_V, tw0=-17.0 / WALK_F, tw1=START_END_F / WALK_F,
                            walk_to=START_END_F % WALK_F),
    "Gemew_WalkStop": _stop(0),
    "Gemew_WalkStopR": _stop(STOP_FROM_F),
    "Gemew_TurnL": dict(frames=28, s=_turn_s, yaw=90.0, pivot=("thigh.L", "thigh.R", "front_thigh.L", "front_thigh.R")),
    "Gemew_TurnR": dict(frames=28, s=_turn_s, yaw=-90.0, pivot=("thigh.L", "thigh.R", "front_thigh.L", "front_thigh.R")),
    # 45 ~ 75° 돌기 — 90° 판을 줄여 쓰면 디딘 발이 남은 각만큼 쓸렸다(46° 5 cm · 59° 3.5 cm)
    "Gemew_TurnL60": dict(frames=28, s=_turn_s, yaw=60.0, pivot=("thigh.L", "thigh.R", "front_thigh.L", "front_thigh.R")),
    "Gemew_TurnR60": dict(frames=28, s=_turn_s, yaw=-60.0, pivot=("thigh.L", "thigh.R", "front_thigh.L", "front_thigh.R")),
    # 20 ~ 45° — 돌지 않고 바로 걸어 나가면 발이 14 cm 쓸렸다. 작은 돌기라 짧게
    "Gemew_TurnL30": dict(frames=TURN30_F, s=_turn_s, yaw=30.0, pivot=("thigh.L", "thigh.R", "front_thigh.L", "front_thigh.R")),
    "Gemew_TurnR30": dict(frames=TURN30_F, s=_turn_s, yaw=-30.0, pivot=("thigh.L", "thigh.R", "front_thigh.L", "front_thigh.R")),
}
SUB = 16  # 적분 잘게 나눔(프레임마다)


def _integral(fn, t, n):
    """∫0^t fn — 사다리꼴, 프레임당 SUB 칸."""
    k = max(1, int(math.ceil(t * n * SUB)))
    h = t / k
    return sum(0.5 * (fn(i * h) + fn((i + 1) * h)) * h for i in range(k))


def spec(name):
    """'Gemew_TurnL' · 'TurnL' 어느 쪽이든."""
    return ROOT_BY.get(name) or ROOT_BY.get("Gemew_" + name)


def dist(name, t):
    """t 까지 액터가 앞으로 간 거리(m)."""
    sp = spec(name)
    if not sp or not sp.get("speed"):
        return 0.0
    T = sp["frames"] / FPS
    return sp["speed"] * T * _integral(sp["s"], t, sp["frames"])


def yaw(name, t):
    """t 까지 액터가 돈 각(도) — 끝에서 정확히 yaw 가 되게 ∫s 로 나눔."""
    sp = spec(name)
    if not sp or not sp.get("yaw"):
        return 0.0
    return sp["yaw"] * _integral(sp["s"], t, sp["frames"]) / _integral(sp["s"], 1.0, sp["frames"])


def yaw_rate_k(name):
    """도는 빠르기 = yaw / T × k × s(t) 의 k(= 1 / ∫s) — 디딘 발이 몸 기준으로 반대로 도는 빠르기."""
    sp = spec(name)
    return 1.0 / _integral(sp["s"], 1.0, sp["frames"])


def curves(name):
    """프레임마다 (프레임, RootDist cm, RootYaw 도) — 언리얼 곡선으로 내보낼 값."""
    sp = spec(name)
    n = sp["frames"]
    return [(i, round(dist(name, i / n) * 100, 3), round(yaw(name, i / n), 3)) for i in range(n + 1)]


if __name__ == "__main__":
    for nm in ROOT_BY:
        c = curves(nm)
        print(nm, "끝", c[-1], "중간", c[len(c) // 2])
