# 맵에서 액터 찾기(읽기만, 저장 안 함) — 이름(UAID 꼬리) · 라벨에 GRIM_FIND 가 든 것, 또는 GRIM_FIND_NEAR="x,y,r" 둘레의 것.
#   run_find.ps1 -Find 1426085713   /   run_find.ps1 -Near "8900,6000,400"
import os, unreal
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"
find = os.environ.get("GRIM_FIND", "")
near = os.environ.get("GRIM_FIND_NEAR", "")
unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
wpbl = unreal.WorldPartitionBlueprintLibrary
descs = wpbl.get_actor_descs()
descs = descs[1] if isinstance(descs, tuple) else descs
wpbl.load_actors([d.guid for d in descs])
nx = ny = nr = None
if near:
    nx, ny, nr = [float(v) for v in near.split(",")]
for a in unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors():
    loc = a.get_actor_location()
    hit = (find and (find in a.get_name() or find in a.get_actor_label()))
    if nr is not None and ((loc.x - nx) ** 2 + (loc.y - ny) ** 2) ** 0.5 <= nr:
        hit = True
    if not hit:
        continue
    mesh = ""
    smc = a.get_component_by_class(unreal.StaticMeshComponent)
    if smc and smc.static_mesh:
        mesh = smc.static_mesh.get_path_name()
    folder = a.get_folder_path()
    unreal.log(f"find_actor: {a.get_name()} | 라벨 {a.get_actor_label()} | {a.get_class().get_name()} | 자리 {loc.x:.0f} {loc.y:.0f} {loc.z:.0f} | 크기 {a.get_actor_scale3d()} | 숨김 {a.is_hidden_ed()}/{a.get_editor_property('hidden')} | 충돌 {a.get_actor_enable_collision()} | 메시 {mesh} | 폴더 {folder} | 태그 {[str(t) for t in a.tags]}")
unreal.log("find_actor: 끝")
