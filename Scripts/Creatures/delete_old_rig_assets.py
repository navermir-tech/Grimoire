# Q361(사용자 「지우고 새로 ㄱㄱ」) — 게임이 안 쓰는 옛 리깅 가져오기 · 리타깃 IK 릭을 지운다(docs/art/rigging-guide.md 「Q361」).
#   $env:GRIM_OLD_RIG_MODE = "list"(기본 — 지울 애셋과 밖에서 그것을 가리키는 애셋만 적음) | "delete"
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\delete_old_rig_assets.py" -unattended -nop4 -nosplash -nullrhi
# 밖에서 가리키는 애셋(맵 · 종 데이터)이 있으면 delete 는 멈춘다 — L_CreatureCheck 의 리깅 자리는 생물 3D 가 RIGS 를 새 세트로 바꿔 다시 만든 뒤 지운다.
import os

import unreal

C = "/Game/Grimoire/Creatures"
OLD = [
    f"{C}/BlackDog/Rig/SK_BlackDog_walk",          # Tripo 리깅 + Tripo 걷기 프리셋(Q253 ① — 세트로 바뀜)
    f"{C}/Jackalope/Rig/SK_Jackalope_hop",         # 블렌더 hop 첫 판(세트로 바뀜)
    f"{C}/FoxfireFox/Rig/SK_FoxfireFox_rigify",    # Rigify 맞춤 중간물 + 개 걷기 리타깃(Q253 ③ — 세트로 바뀜)
    f"{C}/BlackDog/Q307High",                      # 면 수 견줌(Q307 — 끝난 견줌)
    f"{C}/BlackDog/Q307Tripo",
    f"{C}/Shared/Retarget",                        # 리타깃 IK 릭 · 리타기터(세 길 견줌 ③)
]
# 위 폴더의 옛 가져오기만 쓰던 재질 인스턴스(폴더 밖 — 애셋 하나씩)
OLD_ASSETS = [f"{C}/BlackDog/MI_BlackDog_Q307High", f"{C}/BlackDog/MI_BlackDog_Q307Tripo", f"{C}/FoxfireFox/MI_FoxfireFox_Rig",
              f"{C}/Jackalope/MI_Jackalope_Rig"]
MODE = os.environ.get("GRIM_OLD_RIG_MODE", "list")
eal = unreal.EditorAssetLibrary
reg = unreal.AssetRegistryHelpers.get_asset_registry()


def log(msg):
    unreal.log(f"delete_old_rig_assets: {msg}")


assets = []
for d in OLD:
    if eal.does_directory_exist(d):
        assets += [a.split(".")[0] for a in eal.list_assets(d, recursive=True, include_folder=False)]
    else:
        log(f"없음 {d}")
assets += [a for a in OLD_ASSETS if eal.does_asset_exist(a)]
inside = set(assets)
outside = {}
opts = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True,
                                             include_searchable_names=False, include_soft_management_references=False,
                                             include_hard_management_references=False)
for a in assets:
    refs = reg.get_referencers(a, opts) or []
    for r in refs:
        r = str(r)
        if r not in inside:
            outside.setdefault(a, []).append(r)
log(f"지울 애셋 {len(assets)} · 밖에서 가리킴 {len(outside)}")
for a, rs in sorted(outside.items()):
    log(f"  {a} ← {', '.join(sorted(set(rs)))}")
if MODE == "delete":
    if outside:
        log("밖에서 가리키는 애셋이 있어 지우지 않음")
    else:
        for d in OLD:
            if eal.does_directory_exist(d):
                ok = eal.delete_directory(d)
                log(f"지움 {d} {ok}")
        for a in OLD_ASSETS:
            if eal.does_asset_exist(a):
                log(f"지움 {a} {eal.delete_asset(a)}")
