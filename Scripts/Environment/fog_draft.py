# 먼 안개 시안(Q384) — 맵에 저장하지 않는다. 게임을 켠 채 안개 값을 바꾸고 바다를 바깥으로 이어 붙여 전 · 후를 견준다.
#   콘솔: py <경로>/Scripts/Environment/fog_draft.py <안개 짙기> <높이 감쇠> <시작 거리 cm> <대기 원근 배율> <바다 잇기 0/1>
#   지금 맵 값 = 0.032 0.16 3000 3.5 0 (world_look.py)
# 바다를 잇는 까닭: 안개가 옅어지면 바다 판 끝이 검은 띠로 드러난다. 판을 크게 늘리면 안 된다 — 반투명 바다의 안개는 판 꼭짓점에서만 계산돼, 늘린 만큼 가까운 바다까지 뿌옇게 된다. 같은 크기 판을 남 · 동 · 서로 붙인다.
import sys

import unreal

density, falloff, start, aerial, sea = (float(v) for v in sys.argv[1:6])
TAG = "FogDraftSea"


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
if sea > 0:
    actors = list(live(unreal.StaticMeshActor))
    if not any(a.actor_has_tag(TAG) for a in actors):
        for a in actors:
            if not a.actor_has_tag("Water.Sea"):
                continue
            src = a.static_mesh_component
            box = src.static_mesh.get_bounding_box()
            s, at = a.get_actor_scale3d(), a.get_actor_location()
            wx, wy = (box.max.x - box.min.x) * s.x, (box.max.y - box.min.y) * s.y
            unreal.log(f"fog_draft: 바다 판 {wx / 100000:.1f} × {wy / 100000:.1f} km")
            for i, j in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1)):       # X = 북. 남 · 동 · 서로만
                where = unreal.Transform(unreal.Vector(at.x + i * wx, at.y + j * wy, at.z), a.get_actor_rotation(), s)
                t = unreal.GameplayStatics.begin_deferred_actor_spawn_from_class(a, unreal.StaticMeshActor, where, unreal.SpawnActorCollisionHandlingMethod.ALWAYS_SPAWN, None)
                t.static_mesh_component.set_mobility(unreal.ComponentMobility.MOVABLE)
                t.static_mesh_component.set_static_mesh(src.static_mesh)
                t.static_mesh_component.set_material(0, src.get_material(0))
                t.static_mesh_component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
                t.static_mesh_component.set_cast_shadow(False)
                t.tags = [unreal.Name(TAG)]
                unreal.GameplayStatics.finish_spawning_actor(t, where)
                n_sea += 1
unreal.log(f"fog_draft: 안개 {n_fog} · 대기 {n_air} · 바다 이어 붙임 {n_sea} — 짙기 {density} 감쇠 {falloff} 시작 {start} 대기 {aerial}")
