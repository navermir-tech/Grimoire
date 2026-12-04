# 먼 나무를 더 그려 보는 시험(Q392) — 맵에 저장하지 않는다. 게임을 켠 채 나무 로드 거리와 사라지는 거리만 늘려 그림과 성능을 본다.
#   콘솔: py <경로>/Scripts/Environment/far_trees_test.py <로드 거리 m> <나무가 사라지는 거리 m>      되돌리기: 512 480
#   로드 거리를 바꾸고 새 칸이 다 올라온 뒤(20 초쯤) 한 번 더 불러야 새로 올라온 나무에도 사라지는 거리가 걸린다.
import sys

import unreal

load_m, cull_m = (float(v) for v in sys.argv[1:3])


def live(cls):
    """지금 게임 월드에 있는 것만(기본 객체 · 틀 빼고)"""
    for o in unreal.ObjectIterator(cls):
        try:
            if o.get_world() is not None and "Default__" not in o.get_path_name():
                yield o
        except Exception:  # noqa: BLE001
            continue


for pc in live(unreal.PlayerController):
    shapes = []
    if load_m > 512:
        s = unreal.StreamingSourceShape()
        s.set_editor_property("use_grid_loading_range", False)
        s.set_editor_property("radius", load_m * 100)
        shapes = [s]
    pc.set_editor_property("streaming_source_shapes", shapes)

comps = count = 0
names = {}
for c in live(unreal.InstancedStaticMeshComponent):
    mesh = c.static_mesh
    name = mesh.get_name() if mesh else ""
    if not any(k in name for k in ("Tree", "GrimOak", "Apple")) or "Bush" in name:
        continue
    c.set_cull_distances(int(cull_m * 75), int(cull_m * 100))
    comps += 1
    names[name] = names.get(name, 0) + c.get_instance_count()
    count += c.get_instance_count()
hlod = sum(1 for _ in live(unreal.WorldPartitionHLOD)) if hasattr(unreal, "WorldPartitionHLOD") else -1
fog = next(iter(live(unreal.ExponentialHeightFogComponent)), None)
unreal.log(f"far_trees_test: 로드 {load_m:.0f} m · 나무 끝 {cull_m:.0f} m — 나무 묶음 {comps} · 그루 {count} · HLOD 액터 {hlod} · 안개 높이 {fog.get_world_location().z if fog else 0:.0f}")
unreal.log(f"far_trees_test: {names}")
