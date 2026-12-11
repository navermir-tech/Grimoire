# 탑 앞 돌바닥에 발이 묻히는 것 고침(사용자 12-11 「앞마당 돌바닥 뚫고 걷던데」).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\LevelDesign\yard_floor_fix.py" -unattended -nop4 -nosplash -nullrhi
# Scripts/QA/check_yard_floor.py 의 Saved/QA/yard_floor_before.json 에서 「보이는 면이 밟는 면보다 10 cm 넘게 높은」 칸의 메시 액터를 골라
#   그 메시를 우리 폴더에 복사(복잡 충돌을 단순으로 = 보이는 면 그대로 밟힘, 나나이트 끔) → 같은 자리 · 같은 크기의 숨긴 충돌 액터(YardFix_<원래 라벨>)
#   원래 메시가 단순 볼록 하나로 막고 있으면(윗면 최고점이 평평하게 떠 보임) 원래 액터 충돌은 끈다.
# 탑 · 키트 원본 에셋(SM_Tower_Court 등)과 탑 충돌 메시(SM_Tower3_Collision_*)는 건드리지 않는다. 다시 돌리면 YardFix_* 를 지우고 새로 놓는다.
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MAP = "/Game/Grimoire/Maps/L_OpenBeta"
DST = "/Game/Grimoire/LevelDesign/TowerPoi/Collision"
SRC_JSON = os.path.join(ROOT, "Saved", "QA", "yard_floor_before.json")
EXTRA = [s for s in os.environ.get("GRIM_YARD_FIX_EXTRA", "").split(",") if s]
REPORT = os.path.join(ROOT, "Saved", "QA", "yard_floor_fix.json")


def log(msg):
    unreal.log(f"yard_floor_fix: {msg}")


if os.path.exists(os.path.join(ROOT, "Saved", "TowerPoi", "HOLD_FIX")):
    raise RuntimeError("HOLD_FIX")
rows = json.load(open(SRC_JSON, encoding="utf-8"))
cnt = {}
for r in rows:
    if r["diff"] > 10 and r["vis_on"] != "랜드스케이프":
        cnt[r["vis_on"]] = cnt.get(r["vis_on"], 0) + 1
# 고칠 것은 이름으로 정한다(탑 기단 · 비탈 SM_Tower3_Base 등 탑 충돌에 닿는 것은 main 에 먼저 알린 뒤 GRIM_YARD_FIX_EXTRA 로 더한다)
targets = ["TA_Tower_Court_00"] + EXTRA
log(f"고칠 액터 {targets} (묻힌 칸 수 {cnt})")

if not unreal.EditorLoadingAndSavingUtils.load_map(MAP):
    raise RuntimeError("맵을 못 열었다")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
sub = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
eal = unreal.EditorAssetLibrary
actors = sub.get_all_level_actors()
old_files = []          # 명령줄 도구의 destroy_actor + 저장은 외부 액터 파일을 지우지 않는다 — 저장 뒤 직접 지운다(tower_poi_place.py 와 같음)
for a in actors:
    if a.get_actor_label().startswith("YardFix_"):
        package = a.get_package().get_name()
        if package.startswith("/Game/__ExternalActors__/"):
            old_files.append(os.path.join(ROOT, "Content", *package[len("/Game/"):].split("/")) + ".uasset")
        sub.destroy_actor(a)
actors = sub.get_all_level_actors()
by_label = {a.get_actor_label(): a for a in actors if isinstance(a, unreal.StaticMeshActor)}
report = []
for lab in targets:
    a = by_label.get(lab)
    if a is None:
        log(f"없음: {lab}")
        continue
    c = a.static_mesh_component
    mesh = c.get_editor_property("static_mesh")
    dst = f"{DST}/{mesh.get_name()}_WalkCol"
    if not eal.does_asset_exist(dst):
        eal.duplicate_asset(mesh.get_path_name().split(".")[0], dst)
    col = unreal.load_asset(dst)
    body = col.get_editor_property("body_setup")
    body.set_editor_property("collision_trace_flag", unreal.CollisionTraceFlag.CTF_USE_COMPLEX_AS_SIMPLE)
    ns = col.get_editor_property("nanite_settings")
    ns.set_editor_property("enabled", False)
    col.set_editor_property("nanite_settings", ns)
    eal.save_asset(dst, only_if_is_dirty=False)
    p = sub.spawn_actor_from_class(unreal.StaticMeshActor, a.get_actor_location(), a.get_actor_rotation())
    p.set_actor_label(f"YardFix_{lab}")
    p.set_actor_scale3d(a.get_actor_scale3d())
    pc = p.static_mesh_component
    pc.set_editor_property("static_mesh", col)
    pc.set_collision_profile_name("BlockAll")
    pc.set_editor_property("cast_shadow", False)
    p.set_actor_hidden_in_game(True)
    p.set_folder_path("TowerPoi/YardFix")
    flag = str(mesh.get_editor_property("body_setup").get_editor_property("collision_trace_flag"))
    was = str(c.get_collision_enabled())
    if "NO_COLLISION" not in was and "COMPLEX_AS_SIMPLE" not in flag:
        c.set_collision_profile_name("NoCollision")      # 볼록 하나로 떠 막던 것은 끈다 — 숨긴 복잡 충돌이 대신 막는다
    report.append({"label": lab, "mesh": mesh.get_name(), "col": dst, "orig_collision": was, "orig_flag": flag, "orig_now": str(c.get_collision_enabled())})
    log(f"{lab}: {mesh.get_name()} → {dst} 숨긴 충돌 액터, 원래 충돌 {was} → {c.get_collision_enabled()}")
# 정문 계단(18 단, 디딤 25 cm) — 탑 충돌(SM_Tower3_Collision_Base)은 디딤판 밑 0~21 cm(평균 7)를 지나는 경사판이라 단 가운데서 발이 묻힌다.
# 숨긴 경사판 한 장을 그보다 10 cm 위(단 코와 디딤 안쪽의 가운데 — 묻힘 · 뜸 모두 ±10 cm 안)에 덧댄다. 기울기 31.3°(걷기 한도 44.8° 안).
# 잰 값(check_yard_floor 12-11 after2): 밟힘 z = 4904 − 0.607 (x − 2575), 계단 폭 y −390 ~ 390. 위 끝 = 문턱 단 4950, 아래 끝 = 앞마당 4506.
RAMP = dict(z0=4914.0, x0=2575.0, slope=0.607, top_z=4950.0, bottom_z=4506.0, half_w=390.0, t=20.0)
if os.environ.get("GRIM_YARD_FIX_RAMP", "1") == "1":
    r = RAMP
    xa = r["x0"] - (r["top_z"] - r["z0"]) / r["slope"]
    xb = r["x0"] + (r["z0"] - r["bottom_z"]) / r["slope"]
    th = math.atan(r["slope"])
    length = math.hypot(xb - xa, r["top_z"] - r["bottom_z"])
    mx, mz = (xa + xb) / 2, (r["top_z"] + r["bottom_z"]) / 2
    nx, nz = math.sin(th), math.cos(th)                      # 윗면 법선(+x 로 내려가는 면)
    cx, cz = mx - nx * r["t"] / 2, mz - nz * r["t"] / 2
    p = sub.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(cx, 0.0, cz), unreal.Rotator(0.0, -math.degrees(th), 0.0))
    p.set_actor_label("YardFix_GateStepsRamp")
    p.set_actor_scale3d(unreal.Vector(length / 100.0, r["half_w"] * 2 / 100.0, r["t"] / 100.0))
    pc = p.static_mesh_component
    pc.set_editor_property("static_mesh", unreal.load_asset("/Engine/BasicShapes/Cube"))
    pc.set_collision_profile_name("BlockAll")
    pc.set_editor_property("cast_shadow", False)
    p.set_actor_hidden_in_game(True)
    p.set_folder_path("TowerPoi/YardFix")
    report.append({"label": "GateStepsRamp", "x": [round(xa), round(xb)], "pitch": round(-math.degrees(th), 2), "length": round(length), "center": [round(cx), 0, round(cz)]})
    log(f"정문 계단 경사판: x {xa:.0f} → {xb:.0f}, 기울기 {math.degrees(th):.1f}°, 길이 {length:.0f} cm")

# 정문 계단 옆 — 계단 볼(옆 난간벽, |y| 400 ~ 450)과 밑동 비탈 돌이 만나는 곳에 좁은 틈이 있어 걸어 들어가면 계단 판 밑 빈 속으로 빠진다
# (16b 둘러보기 — 계단을 내려오다 비껴 옆으로 돌아 들어감, 카메라가 돌 속). 탑 충돌(SM_Tower3_Collision_Base)은 그대로 두고 숨긴 판 둘로 막는다.
SIDES = dict(x0=2380.0, x1=3270.0, y_mid=440.0, half_t=15.0, z0=4470.0, z1=5000.0)
if os.environ.get("GRIM_YARD_FIX_SIDES", "1") == "1":
    r = SIDES
    for sgn, nm in ((1, "R"), (-1, "L")):
        c = unreal.Vector((r["x0"] + r["x1"]) / 2, sgn * r["y_mid"], (r["z0"] + r["z1"]) / 2)
        p = sub.spawn_actor_from_class(unreal.StaticMeshActor, c, unreal.Rotator(0.0, 0.0, 0.0))
        p.set_actor_label(f"YardFix_GateStepsSide_{nm}")
        p.set_actor_scale3d(unreal.Vector((r["x1"] - r["x0"]) / 100.0, r["half_t"] * 2 / 100.0, (r["z1"] - r["z0"]) / 100.0))
        pc = p.static_mesh_component
        pc.set_editor_property("static_mesh", unreal.load_asset("/Engine/BasicShapes/Cube"))
        pc.set_collision_profile_name("BlockAll")
        pc.set_editor_property("cast_shadow", False)
        p.set_actor_hidden_in_game(True)
        p.set_folder_path("TowerPoi/YardFix")
        report.append({"label": f"GateStepsSide_{nm}", "x": [r["x0"], r["x1"]], "y": sgn * r["y_mid"], "z": [r["z0"], r["z1"]]})
    log(f"정문 계단 옆 막음판 둘: x {SIDES['x0']:.0f} ~ {SIDES['x1']:.0f}, |y| {SIDES['y_mid'] - SIDES['half_t']:.0f} ~ {SIDES['y_mid'] + SIDES['half_t']:.0f}")

# 원판 북쪽 테 —원판이 땅 골 위에 떠서 방위 −40° ~ +40°(큰길 쪽)의 테가 땅보다 60 ~ 92 cm 높다(check_yard_floor 12-11 before).
# 걷기 충돌 사본을 넣자 그 테가 넘을 수 없는 벽이 됐다(16차 둘러보기 막힘 — 큰길에서 원판으로 못 올라옴). 숨긴 경사판 넷(22°)을
# 테 안쪽 r 920 · 원판 윗면 높이에서 바깥으로 내려 땅 밑까지 — 땅이 더 높은 곳은 땅이 먼저 밟힌다. 보이는 뜬 테는 탑 바깥 마감(Q460) 몫.
# 17차: 보이는 돌계단(court_rim_place.py · SM_Tower_CourtSteps, 방위 −3° ~ 33°, 연석 r 9.42 윗면 +0.10 에서 단 0.225 / 0.40 넷)의
# 단 코 선 — z(r) = 0.10 − (r − 9.42)·0.5625 에서 반 단(0.1125) 내려 디딤 위 ±11 cm(정문 계단 경사판과 같은 규칙). 축대(−33° ~ −3°)
# 쪽 16b 경사판(±30 · −10)은 걷어 그쪽은 돌아가는 턱이 된다. GRIM_YARD_FIX_RIM=16b 면 옛 경사판 넷.
STEP_SLOPE = 0.225 / 0.40
if os.environ.get("GRIM_YARD_FIX_RIM", "steps") == "16b":
    RIM = dict(cx=4160.0, cy=0.0, r_top=920.0, top_z=4508.0, deg=22.0, drop=150.0, half_w=210.0, t=20.0, bearings=(-30.0, -10.0, 10.0, 30.0), name="CourtRimRamp")
else:
    RIM = dict(cx=4160.0, cy=0.0, r_top=930.0, top_z=4500.0 + 100.0 * (0.10 - (9.30 - 9.42) * STEP_SLOPE - 0.1125),
               deg=math.degrees(math.atan(STEP_SLOPE)), drop=100.0 * (11.6 - 9.30) * STEP_SLOPE, half_w=110.0, t=20.0,
               bearings=(3.3, 11.1, 18.9, 26.7), name="CourtStepsRamp")
if os.environ.get("GRIM_YARD_FIX_RIM", "steps") != "0":
    r = RIM
    th = math.radians(r["deg"])
    length = r["drop"] / math.sin(th)
    for b in r["bearings"]:
        ux, uy = math.cos(math.radians(b)), math.sin(math.radians(b))
        s = length / 2
        mx = r["cx"] + ux * (r["r_top"] + s * math.cos(th))
        my = r["cy"] + uy * (r["r_top"] + s * math.cos(th))
        mz = r["top_z"] - s * math.sin(th)
        nh, nz = math.sin(th), math.cos(th)                  # 윗면 법선(바깥으로 내려가는 면) — 수평 성분은 바깥(ux, uy)
        c = unreal.Vector(mx - ux * nh * r["t"] / 2, my - uy * nh * r["t"] / 2, mz - nz * r["t"] / 2)
        p = sub.spawn_actor_from_class(unreal.StaticMeshActor, c, unreal.Rotator(0.0, -r["deg"], b))
        lab = f"YardFix_{r['name']}_{b:+.0f}"
        p.set_actor_label(lab)
        p.set_actor_scale3d(unreal.Vector(length / 100.0, r["half_w"] * 2 / 100.0, r["t"] / 100.0))
        pc = p.static_mesh_component
        pc.set_editor_property("static_mesh", unreal.load_asset("/Engine/BasicShapes/Cube"))
        pc.set_collision_profile_name("BlockAll")
        pc.set_editor_property("cast_shadow", False)
        p.set_actor_hidden_in_game(True)
        p.set_folder_path("TowerPoi/YardFix")
        report.append({"label": lab, "bearing": b, "pitch": -r["deg"], "length": round(length), "center": [round(c.x), round(c.y), round(c.z)]})
    log(f"원판 북쪽 테 경사판 {len(r['bearings'])}: r {r['r_top']:.0f} · 높이 {r['top_z']:.0f} 에서 {r['deg']:.0f}° 로 {r['drop']:.0f} cm 내려감, 길이 {length:.0f} cm")
json.dump(report, open(REPORT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
if report:
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("저장 실패")
    for path in old_files:
        if os.path.exists(path):
            os.remove(path)
    log(f"저장함 · 지난 YardFix 파일 {len(old_files)} 지움")
log("끝")
