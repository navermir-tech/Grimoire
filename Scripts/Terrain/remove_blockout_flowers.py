# Q201 답(2026-12-01, 사용자 「새 30곳만 남겨」): 3차 블록아웃 꽃밭(ld3_dress.fill 의 flower_patch — FT_Dress_Flower1~3)을 빼고
# 초원 꾸밈 D27 색 꽃밭 30 띠만 남긴다. 돌담 밑 꽃(ld4_walls 의 밑동 풀포기 — 같은 폴리지 타입)은 남긴다.
#
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Terrain\remove_blockout_flowers.py" -unattended -nop4 -nosplash -nullrhi
#   GRIM_FLOWER_APPLY=1 이면 실제로 지운다(없으면 세기만). 결과 Saved/Q201/report.json(꽃밭 무리 중심 · 남긴 것 · 지운 것 자리 — 위에서 본 그림용)
#
# 같은 폴리지 타입을 돌담 밑과 함께 써서 타입으로는 못 고른다 → 자리로 고른다:
#   1) 돌담 돌(FT_Dress_Wall1~5) 인스턴스에서 1.5 m 안 꽃은 돌담 밑 꽃 — 남긴다.
#   2) 나머지를 6 m 반경으로 이어 무리를 만든다(flower_patch 는 14~30 포기를 σ 2~4.8 m 로 뿌린다). 10 포기 넘는 무리 = 블록아웃 꽃밭 — 지운다.
#   3) 그보다 작은 것(바위 둘레 · 우물 곁 한두 포기)은 남긴다.
# 다시 돌려도 같다(이미 지운 뒤에는 무리가 없다). 되돌리기는 ld3_dress.py 를 다시 돌린다.
import json
import math
import os

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "Q201", "report.json")
APPLY = os.environ.get("GRIM_FLOWER_APPLY") == "1"
FLOWER_FTS = ["FT_Dress_Flower1", "FT_Dress_Flower2", "FT_Dress_Flower3"]
WALL_FTS = ["FT_Dress_Wall1", "FT_Dress_Wall2", "FT_Dress_Wall3", "FT_Dress_Wall4", "FT_Dress_Wall5"]
WALL_KEEP_CM = 150.0
LINK_CM = 600.0
PATCH_MIN = 10


def log(msg):
    unreal.log(f"q201: {msg}")


unreal.EditorLoadingAndSavingUtils.load_map("/Game/Grimoire/Maps/L_OpenBeta")
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
d = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])
actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem).get_all_level_actors()
registry = unreal.AssetRegistryHelpers.get_asset_registry()


def find_ft(name):
    hits = [a for a in registry.get_assets_by_path("/Game/Grimoire/Terrain", recursive=True) if str(a.asset_name) == name]
    return hits[0].get_asset() if hits else None


def ft_key(ft):
    """폴리지 타입 → (메시 경로, 덮어쓴 재질 경로 목록) — 같은 메시 · 같은 재질인 컴포넌트가 그 타입의 인스턴스"""
    mats = [m.get_path_name() for m in (ft.get_editor_property("override_materials") or []) if m]
    return ft.get_editor_property("mesh").get_path_name(), mats


def instances_of(ft):
    mesh_path, mats = ft_key(ft)
    out = []
    for a in actors:
        if a.get_class().get_name() != "InstancedFoliageActor":
            continue
        for c in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
            mesh = c.get_editor_property("static_mesh")
            if mesh is None or mesh.get_path_name() != mesh_path:
                continue
            cm = [m.get_path_name() for m in (c.get_editor_property("override_materials") or []) if m]
            if cm != mats:
                continue
            for i in range(c.get_instance_count()):
                out.append(c.get_instance_transform(i, True))
    return out


flower_fts = {n: find_ft(n) for n in FLOWER_FTS}
wall_pts = []
for n in WALL_FTS:
    ft = find_ft(n)
    if ft:
        wall_pts += [(t.translation.x, t.translation.y) for t in instances_of(ft)]
log(f"돌담 돌 {len(wall_pts)}")
# 돌담 돌 격자(빠른 근처 찾기)
G = 400.0
grid = {}
for x, y in wall_pts:
    grid.setdefault((int(x // G), int(y // G)), []).append((x, y))


def near_wall(x, y):
    gx, gy = int(x // G), int(y // G)
    for i in (gx - 1, gx, gx + 1):
        for j in (gy - 1, gy, gy + 1):
            for wx, wy in grid.get((i, j), ()):
                if (x - wx) ** 2 + (y - wy) ** 2 < WALL_KEEP_CM ** 2:
                    return True
    return False


pts = []      # (ft 이름, transform)
for n, ft in flower_fts.items():
    if ft is None:
        log(f"경고: 폴리지 타입 없음 {n}")
        continue
    pts += [(n, t) for t in instances_of(ft)]
wall_keep = [p for p in pts if near_wall(p[1].translation.x, p[1].translation.y)]
rest = [p for p in pts if not near_wall(p[1].translation.x, p[1].translation.y)]
# 무리 잇기(유니온 파인드, 격자)
parent = list(range(len(rest)))


def find(i):
    while parent[i] != i:
        parent[i] = parent[parent[i]]
        i = parent[i]
    return i


cells = {}
for i, (_, t) in enumerate(rest):
    cells.setdefault((int(t.translation.x // LINK_CM), int(t.translation.y // LINK_CM)), []).append(i)
for (cx, cy), idx in cells.items():
    for i in idx:
        xi, yi = rest[i][1].translation.x, rest[i][1].translation.y
        for nx in (cx - 1, cx, cx + 1):
            for ny in (cy - 1, cy, cy + 1):
                for j in cells.get((nx, ny), ()):
                    if j > i and (xi - rest[j][1].translation.x) ** 2 + (yi - rest[j][1].translation.y) ** 2 < LINK_CM ** 2:
                        parent[find(i)] = find(j)
groups = {}
for i in range(len(rest)):
    groups.setdefault(find(i), []).append(i)
patches = [g for g in groups.values() if len(g) >= PATCH_MIN]
remove = {i for g in patches for i in g}
keep_rest = [p for i, p in enumerate(rest) if i not in remove]
centers = [{"x": round(sum(rest[i][1].translation.x for i in g) / len(g)), "y": round(sum(rest[i][1].translation.y for i in g) / len(g)), "n": len(g)} for g in patches]
log(f"꽃 {len(pts)} = 돌담 밑 {len(wall_keep)} + 그 밖 {len(rest)} → 블록아웃 꽃밭 무리 {len(patches)}(꽃 {len(remove)}) 지움 · 남김 {len(wall_keep) + len(keep_rest)}")

if APPLY and patches:
    for n, ft in flower_fts.items():
        if ft is None:
            continue
        keep = [t for name, t in wall_keep + keep_rest if name == n]
        unreal.InstancedFoliageActor.remove_all_instances(world, ft)
        if keep:
            unreal.InstancedFoliageActor.add_instances(world, ft, keep)
        log(f"{n}: 남김 {len(keep)}")
    if not unreal.EditorLoadingAndSavingUtils.save_dirty_packages(True, True):
        raise RuntimeError("저장 실패")
    log("지움 · 저장함")
os.makedirs(os.path.dirname(OUT), exist_ok=True)
json.dump({"applied": APPLY, "patches": centers, "removed": [[round(rest[i][1].translation.x), round(rest[i][1].translation.y)] for i in sorted(remove)],
           "kept_wall": [[round(t.translation.x), round(t.translation.y)] for _, t in wall_keep],
           "kept_other": [[round(t.translation.x), round(t.translation.y)] for _, t in keep_rest]}, open(OUT, "w", encoding="utf-8"), indent=0)
log("끝")
