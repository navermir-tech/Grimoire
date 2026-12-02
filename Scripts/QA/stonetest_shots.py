# 마법탑 2a 곡면 시험 조각 촬영(에디터 창 — 맵 저장 없음): 조각을 탑 동쪽 평지에 잠깐 놓고 낮 · 비낀 빛 · 밤(빛 샘) · 근접 · 체커를 찍는다.
#   UnrealEditor.exe "<프로젝트>" /Game/Grimoire/Maps/L_OpenBeta -ExecutePythonScript="<이 파일>" -unattended -nop4 -nosplash
#   결과 Saved/StoneTestShots/<이름>.png · DONE(부른 쪽이 PID 를 끈다). 메시는 Tower3/StoneTest(art/tools/tower_kit/kit_stone_test.py).
# 조각 좌표: 반지름 R = 19 m 곡면, 둘레 s(동쪽 +) · 높이 z(대홀 바닥 기준) · 겉면에서 d. 액터 원점 = 곡면 가운데, Yaw 0 → 벽 겉면이 +X(북)를 본다.
import json
import math
import os
import time

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Saved", "StoneTestShots")
K = "/Game/Grimoire/Environment/Tower3/StoneTest/{0}/StaticMeshes/{0}"
CHECKER = "/Game/Grimoire/Environment/Materials/Dev/M_Grim_UVChecker"
R = 19.0
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
STATE = {"step": "warm", "t": time.time(), "i": 0, "task": None, "log": [], "actors": [], "chk": [], "light": None}


def log(msg):
    unreal.log(f"stonetest_shots: {msg}")


yard = next((a for a in subsys.get_all_level_actors() if a and a.get_actor_label() == "Tut_Yard"), None)
GROUND = yard.get_actor_location().z if yard else 4500.0
ORIGIN = unreal.Vector(-R * 100, 3300.0, GROUND + 150.0)       # 벽이 x = 0, y = 33 m(탑 동쪽 평지), 비탈 밑이 땅


def P(s, z, d):
    """조각 좌표 → 월드(cm)"""
    b = s / R
    return (ORIGIN.x + (R + d) * math.cos(b) * 100, ORIGIN.y + (R + d) * math.sin(b) * 100, ORIGIN.z + z * 100)


def cam(name, p, t, fov=60.0, tod=0.45, checker=False, night=False):
    dx, dy, dz = t[0] - p[0], t[1] - p[1], t[2] - p[2]
    return dict(name=name, p=p, yaw=math.degrees(math.atan2(dy, dx)), pitch=math.degrees(math.atan2(dz, math.hypot(dx, dy))), fov=fov, tod=tod, checker=checker, night=night)


BASE = [
    cam("st_front", P(0, 5.0, 20.0), P(0, 5.0, 0), fov=45),
    cam("st_oblique", P(-9.0, 4.0, 13.0), P(0.5, 5.2, 0), fov=50),
    cam("st_far", P(-6.0, 3.0, 40.0), P(0, 5.0, 0), fov=35),
    cam("st_grazing", P(5.0, 3.0, 9.0), P(-1.0, 4.0, 0), fov=55, tod=0.30),
    cam("cu_arch_side", P(-4.6, 2.2, 3.2), P(-1.8, 4.2, 0), fov=55),
    cam("cu_arch_top", P(-0.8, 3.8, 3.0), P(-0.8, 6.8, 0), fov=55),
    cam("cu_seam_string", P(1.2, 7.4, 3.6), P(-0.5, 7.7, 0), fov=55),
    cam("cu_slit", P(4.2, 9.3, 2.6), P(2.3, 9.6, 0), fov=55),
    cam("cu_corbel", P(-2.0, 8.6, 2.2), P(-2.6, 10.4, 0.3), fov=60),
    cam("cu_talus", P(2.5, -0.6, 3.2), P(0.5, -0.9, 0), fov=55),
]
BASE += [
    dict(cam("st_body_far", (ORIGIN.x + R * 100 + 6500.0, ORIGIN.y + 4500.0 - 2500.0, GROUND + 900.0), (ORIGIN.x + R * 100, ORIGIN.y + 4500.0, GROUND + 2000.0), fov=40)),
    dict(cam("st_body_grazing", (ORIGIN.x + R * 100 + 2600.0, ORIGIN.y + 4500.0 + 1400.0, GROUND + 300.0), (ORIGIN.x + R * 100, ORIGIN.y + 4500.0, GROUND + 1500.0), fov=55, tod=0.30)),
]
SHOTS = BASE + [dict(c, name=c["name"] + "_chk", checker=True) for c in BASE if c["name"].startswith(("cu_", "st_oblique"))] + [
    dict(cam("night_front", P(0, 5.0, 16.0), P(0, 5.0, 0), fov=50, tod=0.0), night=True),
    dict(cam("night_oblique", P(-7.0, 4.0, 9.0), P(0, 5.0, 0), fov=55, tod=0.0), night=True),
]
# 탑 뼈대: 등실(70 m)에서 우물을 내려다본 한 장(1 단계 다시 찍기 — 우물 가운데 위 r 2.6 m, 마법진까지)
Z0 = GROUND + 300.0
SHOTS.append(cam("int_S70_down", (230.0, 120.0, Z0 + 7190.0), (0.0, 0.0, Z0), fov=70))
ONLY = [s for s in os.environ.get("GRIM_SHOT_ONLY", "").split(",") if s]
if ONLY:
    SHOTS = [s for s in SHOTS if s["name"] in ONLY]


def sky_time(tod):
    for a in subsys.get_all_level_actors():
        if a and a.get_class().get_name().startswith("GrimSky"):
            a.set_editor_property("preview_time_of_day", tod)


def set_checker(on):
    if on and not STATE["chk"]:
        m = unreal.load_asset(CHECKER)
        for a in STATE["actors"]:
            c = a.static_mesh_component
            if "Glass" in c.static_mesh.get_name() or "Room" in c.static_mesh.get_name():
                continue
            STATE["chk"].append((c, [c.get_material(i) for i in range(c.get_num_materials())]))
            for i in range(c.get_num_materials()):
                c.set_material(i, m)
    elif not on and STATE["chk"]:
        for c, mats in STATE["chk"]:
            for i, mm in enumerate(mats):
                c.set_material(i, mm)
        STATE["chk"] = []


def start_shot():
    s = SHOTS[STATE["i"]]
    sky_time(s["tod"])
    set_checker(s["checker"])
    STATE["light"].set_actor_hidden_in_game(not s["night"])
    STATE["light"].set_is_temporarily_hidden_in_editor(not s["night"])
    STATE["room"].set_is_temporarily_hidden_in_editor(not s["night"])      # 빛 샘 시험 방은 밤 그림에서만(낮엔 조각 뒤 큰 상자로 보였다)
    loc, rot = unreal.Vector(*s["p"]), unreal.Rotator(0, s["pitch"], s["yaw"])
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(loc, rot)
    STATE["cam"].set_actor_location_and_rotation(loc, rot, False, True)
    STATE["cam"].camera_component.set_editor_property("field_of_view", s["fov"])
    return s["name"]


def finish(msg):
    STATE["finished"] = True
    unreal.unregister_slate_post_tick_callback(STATE["handle"])
    STATE["log"].append(msg)
    with open(os.path.join(OUT, "DONE"), "w", encoding="utf-8") as f:
        json.dump(STATE["log"], f, ensure_ascii=False, indent=1)
    log(f"끝: {msg}")


def tick(dt):
    if STATE.get("busy") or STATE.get("finished"):
        return
    STATE["busy"] = True
    try:
        now = time.time()
        st = STATE["step"]
        if st == "warm" and now - STATE["t"] > 60.0:
            STATE["step"], STATE["t"] = "move", now
            STATE["name"] = start_shot()
        elif st == "move" and now - STATE["t"] > (12.0 if SHOTS[STATE["i"]]["night"] else 4.0):
            STATE["task"] = unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, os.path.join(OUT, STATE["name"] + ".png"), STATE["cam"], False, False, unreal.ComparisonTolerance.LOW, "", 0.0, True)
            STATE["step"], STATE["t"] = "wait", now
        elif st == "wait":
            task = STATE["task"]
            done = task is None or not task.is_valid_task() or task.is_task_done()
            if done or now - STATE["t"] > 90.0:
                STATE["log"].append(f"{STATE['name']}: {'찍음' if done else '시간 넘김'}")
                STATE["i"] += 1
                if STATE["i"] < len(SHOTS):
                    STATE["step"], STATE["t"] = "move", now
                    STATE["name"] = start_shot()
                else:
                    set_checker(False)
                    finish("다 찍음")
    except Exception as ex:   # noqa: BLE001
        log(f"오류: {ex}")
        finish(f"오류 {ex}")
    finally:
        STATE["busy"] = False


unreal.EditorPythonScripting.set_keep_python_script_alive(True)
os.makedirs(OUT, exist_ok=True)
for f_ in os.listdir(OUT):
    os.remove(os.path.join(OUT, f_))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
for cmd in ("r.HighResScreenshotDelay 40", "Grim.DevLabels 0", "r.ScreenPercentage 100"):
    unreal.SystemLibrary.execute_console_command(world, cmd)
for a in subsys.get_all_level_actors():
    if a and (a.get_class().get_name() == "GrimDevLabel" or a.get_editor_property("hidden")):
        a.set_is_temporarily_hidden_in_editor(True)
for name in ("SM_StoneTest_Ashlar", "SM_StoneTest_Shell", "SM_StoneTest_Glass_Thin", "SM_StoneTest_Room"):
    a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, ORIGIN, unreal.Rotator(0, 0, 0))
    a.static_mesh_component.set_static_mesh(unreal.load_asset(K.format(name)))
    a.set_actor_label("ST_" + name)
    STATE["actors"].append(a)
    if name.endswith("Room"):
        STATE["room"] = a
# 몸 크기 기둥(타일 되풀이 · 곧은 줄눈) — 조각 동쪽 45 m
BODY = unreal.Vector(ORIGIN.x + R * 100, ORIGIN.y + 4500.0, GROUND)
col = subsys.spawn_actor_from_class(unreal.StaticMeshActor, BODY, unreal.Rotator(0, 0, 0))
col.static_mesh_component.set_static_mesh(unreal.load_asset(K.format("SM_StoneTest_BodyColumn")))
col.set_actor_label("ST_BodyColumn")
STATE["actors"].append(col)
# 사람 크기(1.8 m 기둥) — 비탈 앞 땅, 아치 창 아래
person = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*P(-2.2, -1.5 + 0.9, 1.6)), unreal.Rotator(0, 0, 0))
person.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cylinder"))
person.set_actor_scale3d(unreal.Vector(0.45, 0.45, 1.8))
person.set_actor_label("ST_Person_1_8m")
# 빛 샘 시험: 뒤 닫힌 방 안 밝은 빛(밤 그림에서만)
light = subsys.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*P(0, 6.0, -4.5)), unreal.Rotator(0, 0, 0))
lc = light.get_component_by_class(unreal.PointLightComponent)
lc.set_intensity(12000.0)
lc.set_attenuation_radius(1100.0)
lc.set_editor_property("volumetric_scattering_intensity", 0.0)    # 첫 판: 안개 산란이 벽을 넘어 화면을 하얗게 덮었다
lc.set_light_color(unreal.LinearColor(1.0, 0.75, 0.45, 1.0))
lc.set_cast_shadows(True)
STATE["light"] = light
cam_a = subsys.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 20000), unreal.Rotator(0, 0, 0))
cam_a.camera_component.set_editor_property("constrain_aspect_ratio", False)
STATE["cam"] = cam_a
log(f"평지 {GROUND:.0f}, 조각 {ORIGIN}, 찍을 것 {len(SHOTS)}")
STATE["handle"] = unreal.register_slate_post_tick_callback(tick)
