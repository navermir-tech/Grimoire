# 먼 안개 시안(Q384) — 맵에 저장하지 않는다. 게임을 켠 채 안개 값만 바꿔 전 · 후를 견준다.
#   콘솔: py <경로>/Scripts/Environment/fog_draft.py <안개 짙기> <높이 감쇠> <시작 거리 cm> <대기 원근 배율>
#   지금 맵 값 = 0.032 0.16 3000 3.5 (world_look.py) · 시안 가 = 0.018 0.16 3000 2.5 · 시안 나 = 0.010 0.16 6000 1.8
# 날씨가 바뀌면 게임이 안개를 맵 값 + 날씨 몫으로 되돌려 쓴다(AGrimSkyController::ApplyWeather). 견줄 때는 맑음으로 묶는다:
#   실행 인자 -ini:Game:[/Script/Grimoire.GrimWeatherSettings]:TransitionCheckIntervalSeconds=100000 · 콘솔 Grim.Weather.Set All Clear 0
# 바다 판은 늘리지 않는다 — 반투명 바다의 안개는 판 꼭짓점에서만 계산돼, 늘린 만큼 가까운 바다까지 뿌옇게 된다.
import sys

import unreal

density, falloff, start, aerial = (float(v) for v in sys.argv[1:5])


def live(cls):
    """지금 게임 월드에 있는 것만(기본 객체 · 틀 빼고)"""
    for o in unreal.ObjectIterator(cls):
        try:
            if o.get_world() is not None and "Default__" not in o.get_path_name():
                yield o
        except Exception:  # noqa: BLE001
            continue


n_fog = n_air = 0
for fog in live(unreal.ExponentialHeightFogComponent):
    unreal.log(f"fog_draft: 바꾸기 전 짙기 {fog.fog_density:.4f} 감쇠 {fog.fog_height_falloff:.3f} 시작 {fog.start_distance:.0f}")
    fog.set_fog_density(density)
    fog.set_fog_height_falloff(falloff)
    fog.set_start_distance(start)
    n_fog += 1
for air in live(unreal.SkyAtmosphereComponent):
    unreal.log(f"fog_draft: 바꾸기 전 대기 {air.aerial_pespective_view_distance_scale:.2f}")
    air.set_aerial_pespective_view_distance_scale(aerial)
    n_air += 1
unreal.log(f"fog_draft: 안개 {n_fog} · 대기 {n_air} — 짙기 {density} 감쇠 {falloff} 시작 {start} 대기 {aerial}")
