# 나무 메시만 다시 가져오기(2026-12-01 — 나무 검수 2판: 가지 꺾임 · 뜬 잎 · 갈래 끊김을 생성기에서 고친 뒤).
#   (먼저) blender -b --factory-startup -P art/tools/blender_oak.py -- Big1 Big2 Big3 Mid1 Mid2 Mid3 Small1 Small2 Bush1 Bush2 Bush3 Apple1 Apple2 Apple3
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Environment\reimport_trees.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_TREES_ONLY=Big1,Apple2 처럼 일부만.
# 같은 이름(SM_GrimOak_<종> · SM_GrimApple<n>(_Fruit))으로 덮어쓰므로 폴리지 타입 · 사과나무 액터 · 반응 소품은 그대로 새 메시를 쓴다.
# tower_trees.py · apple_trees.py 는 배치까지 다시 하므로 메시만 바꿀 땐 이것을 쓴다. 재질은 새로 만들지 않는다(있는 M_GrimBark · M_GrimLeafCard · M_GrimApple).
import os
import sys

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from oak_assets import DIR, eal, finish_tree, import_tree, log  # noqa: E402

NAMES = ["Big1", "Big2", "Big3", "Mid1", "Mid2", "Mid3", "Small1", "Small2", "Bush1", "Bush2", "Bush3", "Apple1", "Apple2", "Apple3"]
only = os.environ.get("GRIM_TREES_ONLY")
if only:
    NAMES = [n for n in NAMES if n in only.split(",")]
bark = eal.load_asset(f"{DIR}/M_GrimBark")
leaf = eal.load_asset(f"{DIR}/M_GrimLeafCard")
apple = eal.load_asset(f"{DIR}/M_GrimApple")
assert bark and leaf and apple, "재질이 없다 — tower_trees.py · apple_trees.py 를 먼저"
for n in NAMES:
    stems = [f"SM_Grim{n}", f"SM_Grim{n}_Fruit"] if n.startswith("Apple") else [f"SM_GrimOak_{n}"]
    for stem in stems:
        mesh = import_tree(stem, bark, leaf, apple)
        finish_tree(mesh, stem)
        lods = mesh.get_num_lods()
        tris = [unreal.EditorStaticMeshLibrary.get_number_verts(mesh, i) for i in range(lods)]
        log(f"다시 가져옴 {stem}: LOD {lods}, 꼭짓점 {tris}")
unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True)
log("끝")
