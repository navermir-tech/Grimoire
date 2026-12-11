# 신전 E1 둘레 점검(읽기만 — 맵을 저장하지 않는다). 12-10 메인 검토:
#  ① E1 벽의 둥근 파란 번짐 — E1 상자에서 20 m 안의 모든 빛(이름 · 종류 · 색 · 세기 · 반지름 · 그림자 · 보임 · 붙은 액터)
#  ② E1 안에 허리 높이로 뜬 판 — 윗면이 바닥 + 40 ~ 160 cm 인 메시(바닥 · 벽 · 문 · 사람 크기 소품 말고)
#   powershell -File Scripts\Dungeon\audit_e1.ps1
import json
import os

import unreal

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PLAN = json.load(open(os.path.join(ROOT, "Scripts", "Dungeon", "ruin_rooms.json"), encoding="utf-8"))
OX, OY, OZ = -1500.0, 1500.0, -200000.0
arena = [a for a in PLAN["devices"]["arenas"] if a["name"] == "ArenaE1"][0]
x0, x1, y0, y1 = arena["box"]
z0, z1 = arena["z"]
FLOOR = z0
RANGE = 2000.0


def log(text):
    unreal.log(f"[audit_e1] {text}")


def local(v):
    return (v.x - OX, v.y - OY, v.z - OZ)


def box_dist(p):
    dx = max(x0 - p[0], 0.0, p[0] - x1)
    dy = max(y0 - p[1], 0.0, p[1] - y1)
    dz = max(z0 - p[2], 0.0, p[2] - z1)
    return (dx * dx + dy * dy + dz * dz) ** 0.5


world = unreal.EditorLoadingAndSavingUtils.load_map(PLAN["map"])
actors = unreal.EditorLevelLibrary.get_all_level_actors()
# 맵에 저장된 자리는 던전을 띄울 때 옮기기 전 값일 수 있다 — E1 싸움 방 액터로 기준을 맞춘다
for actor in actors:
    if actor.get_actor_label() == "DgnArenaE1":
        at = actor.get_actor_location()
        OX, OY, OZ = at.x - (x0 + x1) / 2, at.y - (y0 + y1) / 2, at.z - (z0 + z1) / 2
        log(f"기준 DgnArenaE1 {at} → 원점 ({OX:.0f}, {OY:.0f}, {OZ:.0f})")
log(f"맵 {PLAN['map']} · 액터 {len(actors)} · E1 상자 x {x0}~{x1} y {y0}~{y1} z {z0}~{z1}")

lights = []
for actor in actors:
    for comp in actor.get_components_by_class(unreal.LightComponent):
        p = local(comp.get_world_location())
        d = box_dist(p)
        radius = comp.get_editor_property("attenuation_radius") if isinstance(comp, unreal.LocalLightComponent) else 0.0
        if isinstance(comp, unreal.LocalLightComponent) and d - radius > 0 and d > RANGE:
            continue
        if not isinstance(comp, unreal.LocalLightComponent) and d > RANGE:
            continue
        c = comp.get_editor_property("light_color")
        lights.append((d, actor.get_actor_label(), actor.get_class().get_name(), comp.get_class().get_name(), comp.get_name(),
                       (c.r, c.g, c.b), comp.get_editor_property("intensity"), radius,
                       comp.get_editor_property("cast_shadows"), comp.get_editor_property("visible"), p))
for d, label, acls, ccls, cname, col, inten, rad, shadow, vis, p in sorted(lights):
    reach = "닿음" if (rad and d < rad) else ""
    log(f"빛 {label} [{acls}/{ccls}:{cname}] 색 {col} 세기 {inten:.1f} 반지름 {rad:.0f} 그림자 {shadow} 보임 {vis} "
        f"자리 ({p[0]:.0f}, {p[1]:.0f}, {p[2]:.0f}) 상자까지 {d:.0f} {reach}")
log(f"빛 {len(lights)} 개")

# ② 허리 높이로 뜬 판
for actor in actors:
    for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
        if not comp.static_mesh:
            continue
        lo, hi = comp.get_local_bounds()
        t = comp.get_world_transform()
        corners = [t.transform_location(unreal.Vector(x, y, z)) for x in (lo.x, hi.x) for y in (lo.y, hi.y) for z in (lo.z, hi.z)]
        mn = unreal.Vector(min(c.x for c in corners), min(c.y for c in corners), min(c.z for c in corners))
        mx = unreal.Vector(max(c.x for c in corners), max(c.y for c in corners), max(c.z for c in corners))
        origin, ext = (mn + mx) * 0.5, (mx - mn) * 0.5
        o = local(origin)
        top, bottom = o[2] + ext.z, o[2] - ext.z
        if not (x0 - 100 <= o[0] <= x1 + 100 and y0 - 100 <= o[1] <= y1 + 100):
            continue
        if FLOOR + 40 <= top <= FLOOR + 160 and bottom > FLOOR + 5 and max(ext.x, ext.y) > 60:
            log(f"뜬 판? {actor.get_actor_label()} [{comp.static_mesh.get_name()}] 가운데 ({o[0]:.0f}, {o[1]:.0f}, {o[2]:.0f}) "
                f"크기 {2 * ext.x:.0f} × {2 * ext.y:.0f} × {2 * ext.z:.0f} 밑 {bottom - FLOOR:.0f} 위 {top - FLOOR:.0f}(바닥에서)")
log("끝")
