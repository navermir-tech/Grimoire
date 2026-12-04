# 먼 안개 시안(Q384) — 맵에 저장하지 않는다. 게임을 켠 채 안개 값과 바다 판 크기만 바꿔 전 · 후를 견준다.
#   콘솔: py <경로>/Scripts/Environment/fog_draft.py <안개 짙기> <높이 감쇠> <시작 거리 cm> <대기 원근 배율> <바다 판 한 변 km>
#   지금 맵 값 = 0.032 0.16 3000 3.5 (world_look.py)
import sys

import unreal

density, falloff, start, aerial, sea_km = (float(v) for v in sys.argv[1:6])


def live(cls):
    """지금 게임 월드에 있는 것만(기본 객체 · 틀 빼고)"""
    for o in unreal.ObjectIterator(cls):
        try:
            if o.get_world() is not None and "Default__" not in o.get_path_name():
                yield o
        except Exception:  # noqa: BLE001
            continue


n_fog = n_air = n_sea = 0
for fog in live(unreal.ExponentialHeightFogComponent):
    fog.set_fog_density(density)
    fog.set_fog_height_falloff(falloff)
    fog.set_start_distance(start)
    n_fog += 1
for air in live(unreal.SkyAtmosphereComponent):
    air.set_aerial_pespective_view_distance_scale(aerial)
    n_air += 1
for actor in live(unreal.StaticMeshActor):
    if actor.actor_has_tag("Water.Sea"):
        comp = actor.static_mesh_component
        comp.set_mobility(unreal.ComponentMobility.MOVABLE)
        size = comp.static_mesh.get_bounding_box()
        w = size.max.x - size.min.x
        s = actor.get_actor_scale3d()
        unreal.log(f"fog_draft: 바다 판 한 변 지금 {w * s.x / 100000:.1f} km")
        if sea_km > 0:
            actor.set_actor_scale3d(unreal.Vector(sea_km * 100000 / w, sea_km * 100000 / w, s.z))
        n_sea += 1
unreal.log(f"fog_draft: 안개 {n_fog} · 대기 {n_air} · 바다 {n_sea} — 짙기 {density} 감쇠 {falloff} 시작 {start} 대기 {aerial} 바다 {sea_km} km")
