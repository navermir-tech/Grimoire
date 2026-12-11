# 탑 앞마당 「밖에서 올라서기」 — 원판 · 광장 둘레 8 방위 + 큰길 축에서 걸어 들어와 안쪽 점에 닿는가(12-11 16차가 놓친 꼴: 원판 북쪽 테 90 cm 턱).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\check_yard_approach.py" -unattended -nop4 -nosplash -nullrhi
# 밟는 높이 = 위에서 아래로 Pawn 선 쏘기의 첫 면(랜드스케이프 · 숨긴 걷기 충돌 · 축대 — 보이기만 하는 메시는 충돌이 없어 안 맞는다).
# 줄마다 바깥 점 → 안쪽 점을 10 cm 씩: 오르는 턱 > 45 cm(캐릭터 걸음 한도 MaxStepHeight)면 「턱」, 줄에 수직으로 ±1 m 를 10 cm 씩 재어
# 발 높이 ±45 cm 안으로 이어진 폭 < 80 cm(캡슐 지름 + 여유)면 「끼임」. 문(GRIM_APPROACH_TAG)별 표 Saved/QA/yard_approach_<태그>.md · .json. 맵 저장 없음.
# 판정: 「열린 줄」(큰길 축 · 계단 · 화단 사이 틈 · 정문 쪽)은 턱 · 끼임 0 이어야 PASS. 나머지 방위는 막힌 것이 설계(화단 · 축대 = 돌아가는 턱)면 기록만.
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "QA")
TAG = os.environ.get("GRIM_APPROACH_TAG", "")
STEP_MAX, PINCH_MIN = 45.0, 80.0
COURT = (4160.0, 0.0)
PLAZA = (3595.0, 479.0)


def log(msg):
    unreal.log(f"yard_approach: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def top(x, y):
    h = unreal.SystemLibrary.line_trace_single_by_profile(world, unreal.Vector(x, y, 12000), unreal.Vector(x, y, 2000), "Pawn", False, [], unreal.DrawDebugTrace.NONE, True)
    t = h.to_tuple() if h else None
    if not (t and t[0]):
        return None, ""
    act = t[9] if len(t) > 9 else None
    return t[4].z, (act.get_actor_label() if act is not None and hasattr(act, "get_actor_label") else "")


def ray(name, x0, y0, x1, y1, open_):
    L = math.hypot(x1 - x0, y1 - y0)
    ux, uy = (x1 - x0) / L, (y1 - y0) / L
    px, py = -uy, ux
    n = int(L / 10.0)
    prev, prev_who = None, ""
    worst_up, worst_at, pinch, pinch_at, steps_over, blocked_by = 0.0, None, 1e9, None, 0, ""
    reached = True
    for k in range(n + 1):
        x, y = x0 + ux * 10.0 * k, y0 + uy * 10.0 * k
        z, who = top(x, y)
        if z is None:
            continue
        if prev is not None:
            up = z - prev
            if up > worst_up:
                worst_up, worst_at = up, (round(x), round(y), round(z), who)
            if up > STEP_MAX:
                steps_over += 1
                if reached:
                    reached, blocked_by = False, f"{who or '?'} {up:.0f} cm @ ({x:.0f}, {y:.0f})"
        if k % 5 == 0:                       # 50 cm 마다 옆 폭
            w = 10.0
            for side in (-1, 1):
                for j in range(1, 11):
                    zz, _ = top(x + px * side * 10.0 * j, y + py * side * 10.0 * j)
                    if zz is None or abs(zz - z) > STEP_MAX:
                        break
                    w += 10.0
            if w < pinch:
                pinch, pinch_at = w, (round(x), round(y), round(z), who)
        prev, prev_who = z, who
    ok = (reached and pinch >= PINCH_MIN) if open_ else True
    return {"ray": name, "open": open_, "reached": reached, "blocked_by": blocked_by, "worst_up_cm": round(worst_up), "worst_at": worst_at,
            "min_width_cm": round(pinch), "pinch_at": pinch_at, "over_45": steps_over, "pass": ok}


rows = []
# 원판: 8 방위, 바깥 r 14 m → 안쪽 r 6 m. 열린 방위 = 계단(0 · 15 · 30) · 화단 사이 틈(±90) · 정문 쪽(180 — 탑 정문 계단과 이어짐)
OPEN_COURT = {0, 15, 30, 90, -90, 180}
for b in (0, 15, 30, 45, 90, 135, 180, -135, -90, -45):
    a = math.radians(b)
    cx, cy = COURT
    rows.append(ray(f"원판 {b:+d}°", cx + 1400 * math.cos(a), cy + 1400 * math.sin(a), cx + 600 * math.cos(a), cy + 600 * math.sin(a), b in OPEN_COURT))
# 큰길 축: Path_Main (9000, 400) → 정문 (1800, 0) 을 원판 가운데 앞 2 m 까지
rows.append(ray("큰길 축 → 원판", 7600.0, 322.0, COURT[0] + 200.0, 133.0, True))
# 광장: 8 방위, r 15 m → r 5 m (광장은 둘레가 땅과 붙어 다 열린 것으로 본다 — 꽃밭 · 헛간 쪽은 기록만)
for b in range(0, 360, 45):
    a = math.radians(b)
    cx, cy = PLAZA
    rows.append(ray(f"광장 {b}°", cx + 1500 * math.cos(a), cy + 1500 * math.sin(a), cx + 500 * math.cos(a), cy + 500 * math.sin(a), False))

os.makedirs(OUT, exist_ok=True)
tag = f"_{TAG}" if TAG else ""
json.dump(rows, open(os.path.join(OUT, f"yard_approach{tag}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lines = [f"# 앞마당 밖에서 올라서기{(' — ' + TAG) if TAG else ''}", "", "| 줄 | 열린 줄 | 닿음 | 막은 것 | 가장 큰 턱 cm | 가장 좁은 폭 cm | 판정 |", "|---|---|---|---|---|---|---|"]
for r in rows:
    lines.append(f"| {r['ray']} | {'○' if r['open'] else '—'} | {'○' if r['reached'] else '✕'} | {r['blocked_by']} | {r['worst_up_cm']} | {r['min_width_cm']} | {'PASS' if r['pass'] else 'FAIL'} |")
open(os.path.join(OUT, f"yard_approach{tag}.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
fails = [r["ray"] for r in rows if not r["pass"]]
for r in rows:
    log(f"| {r['ray']} | 닿음 {r['reached']} | 턱 {r['worst_up_cm']} | 폭 {r['min_width_cm']} | {'PASS' if r['pass'] else 'FAIL'} | {r['blocked_by']}")
log(f"끝 — FAIL {len(fails)} {fails}")
