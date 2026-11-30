# 그림 거리 규칙(2026-11-30 최적화 패스, docs/systems/performance.md 규칙 27) — L_OpenBeta 의 나나이트 아닌 작은 메시에
# 최대 그림 거리(LDMaxDrawDistance)를 준다. 가까이서는 그대로이고, 멀리서 몇 픽셀도 안 되는 것만 그리지 않아 드로 콜(규칙 · 예산 2,000)을 줄인다.
# 여러 번 돌려도 같다(이미 더 짧으면 그대로). 탑 방 · 그레이박스를 다시 만드는 스크립트(tower2_apply.py · build_openbeta.py) 뒤에 한 번 더 돌린다.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Perf\apply_draw_distances.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_DRAW_DIST_DRY=1 이면 세기만 하고 저장하지 않는다. 로그 「draw_dist: <규칙> 바꿈 <N> · 그대로 <M>」
import os

import unreal

MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
DRY = os.environ.get("GRIM_DRAW_DIST_DRY") == "1"

# (폴더 앞부분, 최대 크기 cm(바운드 상자 가장 긴 변, 0 = 크기 상관없음), 최대 그림 거리 cm, 이유)
RULES = [
    ("Tower2/Rooms", 0, 8000, "탑 실내 — 밖에서는 창으로만 보인다(탑 반지름 19 m)"),
    ("Tower2/Stations", 0, 8000, "탑 실내 시설 겉모양"),
    ("Construction", 0, 25000, "공사 중 기둥 · 테이프(개발 표시)"),
    ("Poi", 300, 25000, "구간 POI 작은 그레이박스"),
    ("LevelDress/Sections", 300, 25000, "구간 소품 작은 그레이박스"),
]


def log(msg):
    unreal.log(f"draw_dist: {msg}")


if not unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH):
    raise RuntimeError("맵을 열지 못했다")
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
if isinstance(descs, tuple):
    descs = descs[1]
wpbl.load_actors([d.guid for d in descs])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()

nanite_cache = {}


def is_nanite(mesh):
    path = mesh.get_path_name()
    if path not in nanite_cache:
        try:
            nanite_cache[path] = bool(mesh.get_editor_property("nanite_settings").enabled)
        except Exception:  # noqa: BLE001
            nanite_cache[path] = False
    return nanite_cache[path]


stats = {r[0]: [0, 0] for r in RULES}
for actor in actors:
    folder = str(actor.get_folder_path())
    rule = next((r for r in RULES if folder == r[0] or folder.startswith(r[0] + "/")), None)
    if not rule:
        continue
    _, max_size, distance, _ = rule
    touched = False
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        mesh = comp.static_mesh
        if not mesh or is_nanite(mesh) or isinstance(comp, unreal.InstancedStaticMeshComponent):
            continue
        if max_size > 0:
            _, extent, _ = unreal.SystemLibrary.get_component_bounds(comp)
            if max(extent.x, extent.y, extent.z) * 2 > max_size:
                continue
        current = float(comp.get_editor_property("ld_max_draw_distance") or 0)
        if 0 < current <= distance:
            stats[rule[0]][1] += 1
            continue
        if not DRY:
            if not touched:
                actor.modify()
                touched = True
            comp.modify()
            comp.set_editor_property("ld_max_draw_distance", float(distance))
        stats[rule[0]][0] += 1

for name, distance_rule in ((r[0], r) for r in RULES):
    log(f"{name} ({distance_rule[2] / 100:.0f} m) 바꿈 {stats[name][0]} · 그대로 {stats[name][1]}")
if DRY:
    log("세기만 함(GRIM_DRAW_DIST_DRY=1)")
else:
    unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
    log("저장함")
