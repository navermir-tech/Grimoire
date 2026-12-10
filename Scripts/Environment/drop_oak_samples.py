# 첫 표본 나무 SM_GrimOak_A/B/C 지우기(2026-12-10 — Q458 판정 「지움」: 같은 텍스처 · 재질이지만 12-01 검수 2판 전 생성기 그대로라
# 잎 덩이가 가지 없이 떠 있고(A 잎 면 43 % 가 껍질에서 1 m 넘게) B 는 말뚝 뿌리 · 줄기 혹, 셋 다 캡슐 없이 볼록 덩이 충돌(BUG-015 꼴)).
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\drop_oak_samples.py" -unattended -nop4 -nosplash -nullrhi
#   12-10 실제 지우기는 git rm 으로 했다(레지스트리 참조 0 확인 뒤 — 메모리 모자라 언리얼 차례가 안 옴). 이 스크립트는 언리얼로 다시 열어 레지스트리에 남았는지 · 참조가 있는지 본다.
#   GRIM_DROP_OAK=1 이면 남은 것을 지운다(없으면 읽기만). 지우기 전 · 뒤에 에셋 레지스트리 참조를 다시 본다. 결과 Saved/TreeCollision/drop_oak_samples.txt
# 쓰는 곳이 하나라도 있으면 아무것도 지우지 않고 멈춘다.
import os

import unreal

NAMES = ("A", "B", "C")
DROP = os.environ.get("GRIM_DROP_OAK") == "1"
ROOT = unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir())
OUT = os.path.join(ROOT, "Saved", "TreeCollision")
os.makedirs(OUT, exist_ok=True)
lines = []


def log(msg):
    unreal.log(f"drop_oak_samples: {msg}")
    lines.append(msg)


REG = unreal.AssetRegistryHelpers.get_asset_registry()
REG.search_all_assets(True)
DEP = unreal.AssetRegistryDependencyOptions(include_soft_package_references=True, include_hard_package_references=True,
                                            include_searchable_names=False, include_soft_management_references=True,
                                            include_hard_management_references=True)


def referencers(pkg):
    return sorted({str(r) for r in (REG.get_referencers(pkg, DEP) or []) if str(r) != pkg})


eal = unreal.EditorAssetLibrary
targets = []
for n in NAMES:
    folder = f"/Game/Grimoire/Environment/Trees/SM_GrimOak_{n}"
    pkg = f"{folder}/StaticMeshes/SM_GrimOak_{n}"
    exists = eal.does_asset_exist(pkg)
    refs = referencers(pkg) if exists else []
    others = [p for p in eal.list_assets(folder, recursive=True, include_folder=False) if not p.startswith(pkg + ".") and p != pkg] if exists else []
    log(f"SM_GrimOak_{n}: 있음 {exists} · 참조하는 패키지 {len(refs)}: {', '.join(refs) or '없음'} · 폴더 안 다른 에셋 {len(others)}: {', '.join(others) or '없음'}")
    targets.append((n, folder, pkg, exists, refs, others))

blocked = [t for t in targets if t[3] and (t[4] or t[5])]
if blocked:
    log("멈춤 — 쓰는 곳이나 같은 폴더의 다른 에셋이 있다. 아무것도 지우지 않음")
elif DROP:
    for n, folder, pkg, exists, _, _ in targets:
        if not exists:
            continue
        ok = eal.delete_asset(pkg)
        if ok and eal.does_directory_exist(folder):
            eal.delete_directory(folder)
        log(f"SM_GrimOak_{n}: 지움 {ok}")
    REG.search_all_assets(True)
    for n, folder, pkg, *_ in targets:
        on_disk = os.path.exists(os.path.join(ROOT, "Content", *folder[len("/Game/"):].split("/"), "StaticMeshes", f"SM_GrimOak_{n}.uasset"))
        log(f"뒤 — SM_GrimOak_{n}: 레지스트리에 있음 {eal.does_asset_exist(pkg)} · 디스크에 있음 {on_disk} · 참조 {len(referencers(pkg))}")
log(f"끝 ({'지우기' if DROP else '읽기만'})")
with open(os.path.join(OUT, "drop_oak_samples.txt"), "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
