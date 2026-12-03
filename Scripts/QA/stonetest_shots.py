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
ROOM_LIGHT = json.load(open(os.path.join(ROOT, "art", "tools", "tower_kit", "tower_style.json"), encoding="utf-8"))["test_lighting"]["room_light"]   # 밤 뒤 방 빛(겉모습)
R = 25.0                                    # 다 안 기단 Ø50(art/tools/tower_kit/kit_stone_test.py 와 같은 값)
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


# 다 안 조각(반지름 25 · 12 × 21 m · 큰 창 7.5 m 가 s −0.6, 1 ~ 12.6 m · 층 띠 13.6 · 세로 창 s 4.2 · 까치발 s −4.4)
BASE = [
    cam("st_front", P(0, 8.5, 42.0), P(0, 8.5, 0), fov=45),
    cam("st_oblique", P(14.0, 7.0, 20.0), P(-0.5, 8.5, 0), fov=50),          # 동쪽에서(서쪽 −s 는 탑 안으로 들어간다)
    cam("st_far", P(-9.0, 5.0, 65.0), P(0, 8.5, 0), fov=35),
    cam("st_grazing", P(8.0, 4.0, 12.0), P(-1.5, 6.5, 0), fov=55, tod=0.30),
    cam("cu_arch_side", P(-7.5, 5.0, 4.5), P(-4.0, 8.0, 0), fov=55),
    cam("cu_arch_top", P(-0.6, 8.5, 4.0), P(-0.6, 12.4, 0), fov=55),
    cam("cu_seam_string", P(2.0, 13.3, 4.0), P(-0.5, 13.8, 0), fov=55),
    cam("cu_slit", P(7.0, 16.5, 3.5), P(4.2, 16.9, 0), fov=55),
    cam("cu_corbel", P(-3.4, 15.8, 2.4), P(-4.4, 17.7, 0.3), fov=60),
    cam("cu_talus", P(3.5, -0.6, 4.0), P(1.0, -0.9, 0), fov=55),
    cam("cu_rosette", P(-0.6, 10.8, 3.4), P(-0.6, 11.6, -0.7), fov=55),
    cam("cu_pilaster", P(-7.6, 2.2, 3.0), P(-5.6, 3.4, 0), fov=55),
]
BASE += [
    dict(cam("st_body_far", (ORIGIN.x + R * 100 + 6500.0, ORIGIN.y + 4500.0 - 2500.0, GROUND + 900.0), (ORIGIN.x + R * 100, ORIGIN.y + 4500.0, GROUND + 2000.0), fov=40)),
    dict(cam("st_body_grazing", (ORIGIN.x + R * 100 + 2600.0, ORIGIN.y + 4500.0 + 1400.0, GROUND + 300.0), (ORIGIN.x + R * 100, ORIGIN.y + 4500.0, GROUND + 1500.0), fov=55, tod=0.30)),
]
SHOTS = BASE + [dict(c, name=c["name"] + "_chk", checker=True) for c in BASE if c["name"].startswith(("cu_", "st_oblique"))] + [
    dict(cam("night_front", P(0, 8.5, 34.0), P(0, 8.5, 0), fov=50, tod=0.0), night=True),
    dict(cam("night_oblique", P(11.0, 6.0, 15.0), P(0, 8.5, 0), fov=55, tod=0.0), night=True),
    dict(cam("night_leak", P(0, 8.5, 34.0), P(0, 8.5, 0), fov=50, tod=0.0), night=True, light=12000.0),   # 빛 샘 시험(Q345) — 센 빛(12000)으로, 겉모습은 위 둘(방 빛 = tower_style.json)
]
# 탑 뼈대: 등실(70 m)에서 우물을 내려다본 한 장(1 단계 다시 찍기 — 우물 가운데 위 r 2.6 m, 마법진까지)
Z0 = GROUND + 300.0
SHOTS.append(cam("int_S70_down", (230.0, 120.0, Z0 + 7190.0), (0.0, 0.0, Z0), fov=70))
ONLY = [s for s in os.environ.get("GRIM_SHOT_ONLY", "").split(",") if s]
HLOD_TEST = os.environ.get("GRIM_SHOT_HLOD_TEST") == "1"      # 진단(main 12-02 — 뒤 풀밭 새까만 덩어리): 앞 그림을 그대로 한 장 · HLOD 액터를 숨기고 한 장
if HLOD_TEST:
    ONLY = ["st_front"]
WARM_S = float(os.environ.get("GRIM_SHOT_WARM", "180"))   # 방금 다시 가져온 텍스처 · 재질이 컴파일되기 전엔 자리 텍스처(흰 · 투명)로 그려진다 — 둘째 판에서 데칼이 검은 상자, 색유리가 사라졌다
if ONLY:
    SHOTS = [s for s in SHOTS if s["name"] in ONLY]
if HLOD_TEST:     # 진단 둘째(HLOD 0 개였다): 해를 카메라 뒤로(역광 폴리지 앞뒤 면) · 몸 크기 기둥 숨김(검은 타원 그림자)
    SHOTS = SHOTS + [dict(SHOTS[0], name="st_front_sunbehind", tod=0.80), dict(SHOTS[0], name="st_front_nocolumn", hide_column=True)]


def sky_time(tod):
    for a in subsys.get_all_level_actors():
        if a and a.get_class().get_name().startswith("GrimSky"):
            a.set_editor_property("preview_time_of_day", tod)


def set_checker(on):
    if on and not STATE["chk"]:
        m = unreal.load_asset(CHECKER)
        for a in STATE["actors"]:
            c = a.static_mesh_component
            if any(k in c.static_mesh.get_name() for k in ("Glass", "Room", "Ivy")):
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
    for d in STATE.get("decals", []):
        d.set_is_temporarily_hidden_in_editor(s["checker"])                  # 체커 그림엔 데칼을 끈다(UV 만 보게)
    STATE["light"].get_component_by_class(unreal.PointLightComponent).set_intensity(s.get("light", ROOM_LIGHT))
    STATE["light"].set_actor_hidden_in_game(not s["night"])
    STATE["light"].set_is_temporarily_hidden_in_editor(not s["night"])
    STATE["room"].set_is_temporarily_hidden_in_editor(not s["night"])      # 빛 샘 시험 방은 밤 그림에서만(낮엔 조각 뒤 큰 상자로 보였다)
    if s.get("hide_column"):
        for a in STATE["actors"]:
            if a.get_actor_label() == "ST_BodyColumn":
                a.set_is_temporarily_hidden_in_editor(True)
    if s.get("hide_hlod"):
        hl = [a for a in subsys.get_all_level_actors() if a and "HLOD" in a.get_class().get_name()]
        for a in hl:
            a.set_is_temporarily_hidden_in_editor(True)
        STATE["log"].append(f"HLOD 액터 {len(hl)} 숨김: {sorted({a.get_class().get_name() for a in hl})}")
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
        if st == "warm" and now - STATE["t"] > WARM_S:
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
PIECES = ["SM_StoneTest_Ashlar", "SM_StoneTest_Shell", "SM_StoneTest_Glass_Thin", "SM_StoneTest_Room"]
PIECES += [n for n in ("SM_StoneTest_Brass", "SM_StoneTest_Ivy_Thin") if unreal.EditorAssetLibrary.does_asset_exist(K.format(n))]   # 둘째 판(꾸밈)
for name in PIECES:
    a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, ORIGIN, unreal.Rotator(0, 0, 0))
    a.static_mesh_component.set_static_mesh(unreal.load_asset(K.format(name)))
    a.set_actor_label("ST_" + name)
    if "Ivy" in name:
        a.static_mesh_component.set_editor_property("receives_decals", False)
    STATE["actors"].append(a)
# 물때 줄 · 바다 쪽 녹빛 얼룩(데칼): (s, 위 z, 아래 z, 폭, 재질). 데칼은 로컬 X 로 쏜다 — 겉면 바깥 방향, 상자 앞뒤 30 cm
DECAL_ROLL = float(os.environ.get("GRIM_DECAL_ROLL", "0"))
DECALS = [(-0.6, 0.70, -0.8, 7.8, "StreakDecal"), (-4.3, 13.58, 11.2, 3.0, "StreakDecal"), (0.0, 13.58, 11.8, 2.6, "StreakDecal"), (4.4, 13.58, 11.5, 2.8, "StreakDecal"),
          (-4.4, 16.78, 15.0, 1.4, "StreakDecal"), (4.2, 14.98, 13.9, 3.0, "StreakDecal"), (-5.0, 3.2, -1.4, 2.0, "StreakDecalSea"), (5.1, 3.8, -1.4, 1.8, "StreakDecalSea"),
          (-4.9, 8.43, 6.0, 1.8, "StreakDecal"), (3.7, 8.43, 6.3, 1.8, "StreakDecal")]      # 마지막 둘: 홍예 받침돌 밑
if unreal.EditorAssetLibrary.does_asset_exist("/Game/Grimoire/Environment/Materials/MI_GrimEnv_StreakDecal"):
    for s_, z_top, z_bot, wd, mat in DECALS:
        zc = (z_top + z_bot) / 2
        d = subsys.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(*P(s_, zc, 0.0)), unreal.Rotator(roll=DECAL_ROLL, pitch=0.0, yaw=math.degrees(s_ / R) + 180.0))
        dc = d.get_component_by_class(unreal.DecalComponent)
        # DecalActor 는 데칼 컴포넌트를 상대 피치 −90(아래로 쏨)으로 둔다(엔진 DecalActor.cpp) — 컴포넌트 월드 회전을 바로 준다: X = 벽 쪽, Z = 위(데칼 U)
        dc.set_world_rotation(unreal.Rotator(roll=DECAL_ROLL, pitch=0.0, yaw=math.degrees(s_ / R) + 180.0), False, False)
        dc.set_decal_material(unreal.load_asset(f"/Game/Grimoire/Environment/Materials/MI_GrimEnv_{mat}"))
        dc.set_editor_property("decal_size", unreal.Vector(30.0, wd * 50.0, (z_top - z_bot) * 50.0))
        d.set_actor_label(f"ST_Decal_{mat}_{s_:+.1f}")
        STATE.setdefault("decals", []).append(d)
        if os.environ.get("GRIM_DECAL_DEBUG") == "1":          # 진단: 빨강 · 진하게, 컴포넌트 값 기록
            mid = dc.create_dynamic_material_instance()
            mid.set_vector_parameter_value("StreakColor", unreal.LinearColor(1, 0, 0, 1))
            mid.set_scalar_parameter_value("Amount", 4.0)
            log(f"decal {s_:+.1f}: rot={dc.get_world_rotation()} size={dc.get_editor_property('decal_size')} fade={dc.get_editor_property('fade_screen_size')} mat={dc.get_decal_material().get_name()} vis={dc.is_visible()}")
STATE["room"] = next(a for a in STATE["actors"] if a.get_actor_label().endswith("Room"))
# 몸 크기 기둥(타일 되풀이 · 곧은 줄눈) — 조각 동쪽 45 m
BODY = unreal.Vector(ORIGIN.x + R * 100, ORIGIN.y + 4500.0, GROUND)
col = subsys.spawn_actor_from_class(unreal.StaticMeshActor, BODY, unreal.Rotator(0, 0, 0))
col.static_mesh_component.set_static_mesh(unreal.load_asset(K.format("SM_StoneTest_BodyColumn")))
col.set_actor_label("ST_BodyColumn")
STATE["actors"].append(col)
# 사람 크기(1.8 m 기둥) — 비탈 앞 땅, 아치 창 아래
person = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(*P(-2.2, -1.5 + 0.9, 2.6)), unreal.Rotator(0, 0, 0))
person.static_mesh_component.set_static_mesh(unreal.load_asset("/Engine/BasicShapes/Cylinder"))
person.set_actor_scale3d(unreal.Vector(0.45, 0.45, 1.8))
person.set_actor_label("ST_Person_1_8m")
# 빛 샘 시험: 뒤 닫힌 방 안 밝은 빛(밤 그림에서만)
light = subsys.spawn_actor_from_class(unreal.PointLight, unreal.Vector(*P(-0.6, 8.0, -4.5)), unreal.Rotator(0, 0, 0))
lc = light.get_component_by_class(unreal.PointLightComponent)
lc.set_intensity(ROOM_LIGHT)
lc.set_attenuation_radius(1600.0)
lc.set_editor_property("volumetric_scattering_intensity", 0.0)    # 첫 판: 안개 산란이 벽을 넘어 화면을 하얗게 덮었다
lc.set_light_color(unreal.LinearColor(1.0, 0.75, 0.45, 1.0))
lc.set_cast_shadows(True)
STATE["light"] = light
cam_a = subsys.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 20000), unreal.Rotator(0, 0, 0))
cam_a.camera_component.set_editor_property("constrain_aspect_ratio", False)
STATE["cam"] = cam_a
log(f"평지 {GROUND:.0f}, 조각 {ORIGIN}, 찍을 것 {len(SHOTS)}")
STATE["handle"] = unreal.register_slate_post_tick_callback(tick)
