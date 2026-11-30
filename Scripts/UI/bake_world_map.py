# 미니맵 · 큰 지도의 바탕 종이 지도를 굽는다(docs/systems/map-minimap.md) — 레이아웃 → 지형 생성기(랜드스케이프와 같은 높이) → 그림.
# 맵 · 에셋은 건드리지 않는다(-nullrhi 로 돌린다). 결과: Content/Grimoire/Data/Map/OpenBeta_Terrain.jpg (2 m/px, 북쪽이 위).
#
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" `
#     -run=pythonscript -script="$PWD\Scripts\UI\bake_world_map.py" -unattended -nop4 -nosplash -nullrhi
#
# 레이아웃(openbeta_layout.json)의 땅 · 물 · 길 · 숲이 바뀌면 다시 굽는다. 표식 · 탑 층은 make_map_data.py(언리얼 없이).
import os
import sys

sys.dont_write_bytecode = True
import unreal  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
LAYOUT_PATH = os.path.join(ROOT, "Scripts", "Terrain", "openbeta_layout.json")
OUT = os.path.join(ROOT, "Content", "Grimoire", "Data", "Map", "OpenBeta_Terrain.jpg")
METERS_PER_PIXEL = float(os.environ.get("GRIM_MAP_MPP", "2.0"))
CONTOUR_STEP = float(os.environ.get("GRIM_MAP_CONTOUR", "10.0"))

lib = unreal.GrimTerrainEditorLibrary


def first_out(result):
    if isinstance(result, tuple):
        if not result[0]:
            raise RuntimeError("C++ 호출 실패(LogGrimTerrain)")
        return result[1]
    if result is None or result is False:
        raise RuntimeError("C++ 호출 실패(LogGrimTerrain)")
    return result


layout = first_out(lib.load_layout_from_json(LAYOUT_PATH))
summary = first_out(lib.generate_terrain(layout))
unreal.log(f"bake_world_map: 지형 높이 {summary.min_height:.1f} ~ {summary.max_height:.1f} m")
if not lib.export_parchment_map(OUT, METERS_PER_PIXEL, CONTOUR_STEP):
    raise RuntimeError("bake_world_map: 그림을 쓰지 못함")
unreal.log(f"bake_world_map: 끝 — {OUT}")
