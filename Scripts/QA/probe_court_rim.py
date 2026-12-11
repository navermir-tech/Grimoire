# 원판 · 화단 둘레의 맨땅 높이(숨긴 걷기 충돌 YardFix_* · CourtRim_* 를 이 실행 안에서만 끄고 Pawn 선 쏘기) — 축대 · 계단 범위 정하기용. 맵 저장 없음.
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\QA\probe_court_rim.py" -unattended -nop4 -nosplash -nullrhi
# 결과 Saved/QA/court_rim_probe.json · .md — 방위(원판 가운데 기준, 월드 +X = 0°, +Y 쪽 +) × 반지름 별 땅 z(원판 액터 바닥 4500 기준 m)
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "QA")
CX, CY, BASE = 4160.0, 0.0, 4500.0


def log(msg):
    unreal.log(f"court_rim_probe: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
off = 0
for a in sub.get_all_level_actors():
    if not a:
        continue
    lab = a.get_actor_label()
    if lab.startswith("YardFix_") or lab.startswith("CourtRim_") or lab.startswith("TA_Tower_FlowerBed") or lab.startswith("TA_Tower_Court"):
        a.set_actor_enable_collision(False)
        off += 1
log(f"충돌 끔 {off}")


def ground(x, y):
    hit = unreal.SystemLibrary.line_trace_single_by_profile(world, unreal.Vector(x, y, BASE + 3000), unreal.Vector(x, y, BASE - 3000), "Pawn", False, [],
                                                            unreal.DrawDebugTrace.NONE, True)
    if hit is None:
        return None, ""
    t = hit.to_tuple()
    if not t[0]:
        return None, ""
    loc = t[4]
    act = t[9] if len(t) > 9 else None                     # BreakHitResult 순서 — 9 = HitActor
    who = act.get_actor_label() if act is not None and hasattr(act, "get_actor_label") else ""
    return (loc.z - BASE) / 100.0, who


rows = []
radii = [8.0, 9.6, 10.0, 10.4, 10.85, 11.2, 11.6]
for b in range(-180, 180, int(os.environ.get("GRIM_PROBE_STEP", "3"))):
    row = {"b": b}
    for r in radii:
        a = math.radians(b)
        z, who = ground(CX + 100 * r * math.cos(a), CY + 100 * r * math.sin(a))
        row[str(r)] = None if z is None else round(z, 3)
        if who and not who.startswith("LandscapeStreamingProxy"):
            row[f"{r}_hit"] = who
    rows.append(row)
os.makedirs(OUT, exist_ok=True)
json.dump(rows, open(os.path.join(OUT, "court_rim_probe.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
lines = ["# 원판 둘레 맨땅(m, 원판 바닥 4500 기준)", "", "| 방위 | " + " | ".join(f"r {r}" for r in radii) + " | 맞은 것 |", "|" + "---|" * (len(radii) + 2)]
for row in rows:
    hits = ", ".join(sorted({v for k, v in row.items() if k.endswith('_hit')}))
    lines.append(f"| {row['b']} | " + " | ".join("—" if row[str(r)] is None else f"{row[str(r)]:+.2f}" for r in radii) + f" | {hits} |")
open(os.path.join(OUT, "court_rim_probe.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
log(f"끝 — 원판 가운데(r 8) 땅 {next((r['8.0'] for r in rows if r['b'] == 0), None)} (0 근처면 원판 충돌이 아직 맞는 것)")
