# 마법탑 리디자인 1 단계 보고 그림 + 걸어서 통과 검사(에디터 창 — 맵 저장 없음).
#   UnrealEditor.exe "<프로젝트>" /Game/Grimoire/Maps/L_OpenBeta -ExecutePythonScript="<이 파일>" -unattended -nop4 -nosplash
#   결과: Saved/Tower3Shots/<이름>.png, Saved/QA/tower3_walk.md, 끝나면 Saved/Tower3Shots/DONE(부른 쪽이 그 PID 를 끈다)
# 찍는 것: 바깥 네 방향 · 원화 외관 A 와 견줄 땅 쪽 3/4 조감 · 층마다 한 장(실내) · 근접(계단 옆 · 밑면 · 층 바닥 모서리 · 창 두께 면 · 난간 · 기단).
# 틱 상태 기계는 Scripts/Environment/tower_mock_35.py 와 같다(데움 → 걷기 검사 → 자리 옮김 → 고해상 스크린숏 → 기다림).
import json
import math
import os
import sys
import time

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower3_plan as P  # noqa: E402

OUT = os.path.join(ROOT, "Saved", "Tower3Shots")
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
W0 = 4800.0          # 탑 기준 0 의 월드 Z — 시작에 Tut_Yard 로 다시 잰다


def log(msg):
    unreal.log(f"tower3_shots: {msg}")


def wv(x_m, y_m, z_m):
    return unreal.Vector(x_m * 100, y_m * 100, W0 + z_m * 100)


def pol(r, b, z):
    a = math.radians(b)
    return (r * math.cos(a), r * math.sin(a), z)


def look(p, t):
    dx, dy, dz = t[0] - p[0], t[1] - p[1], t[2] - p[2]
    return math.degrees(math.atan2(dy, dx)), math.degrees(math.atan2(dz, math.hypot(dx, dy)))


def shot(name, p, t, fov=75.0, tod=0.45):
    yaw, pitch = look(p, t)
    return (name, p, yaw, pitch, fov, tod)


SHOTS = []
D = getattr(P, "DZ", 0.0)                 # 다 안: 기단 위 높이 +4 m
bt, mz = P.BASE_TOP, P.MEZZ_Z
en = getattr(P, "ENTRY", dict(r0=16.5, z=0.0))
# 정문으로 들어선 첫 장면(main 12-02 — 보고의 맨 앞): 문턱 단(+1.5) 위 플레이어 눈높이(1.7 m) · 게임 화각 90 — 마법진 · 빛기둥 · 큰 창 셋 · 올려다보이는 둥근 구멍
# 둘째 홀 배치: 문턱 단 계단 꼭대기(r0 + 0.3)에서 — 앞(마법진 · 빛기둥 · 큰 창 셋) · 올려다봄(55°). 문간(정문 안 1 m) 한 장 더
_st = pol(en["r0"] + 0.3, 0, en["z"] + 1.7)
SHOTS.append(shot("int_entry_eye", _st, pol(en["r0"] - 12.0, 0, en["z"] + 1.7 + 1.2), fov=90))
SHOTS.append(shot("int_entry_eye_up", _st, (_st[0] - 6.0, 0.0, _st[2] + 6.0 * math.tan(math.radians(55))), fov=90))
SHOTS.append(shot("int_entry_door", pol(P.HALL_R - 0.8, 0, en["z"] + 1.7), pol(en["r0"] - 12.0, 0, en["z"] + 1.7 + 1.5), fov=90))
# 바깥 네 방향(방위 = 카메라가 선 쪽) — 탑 가운데를 본다
for nm, b in (("ext_N", 0), ("ext_E", 90), ("ext_S", 180), ("ext_W", 270)):
    SHOTS.append(shot(nm, pol(240, b, 42), (0, 0, 47), fov=44))
# 원화 외관 A(ext-a2) 와 견줌: 바다 쪽(남서 215°)에서 내려다봄 — 큰 아치 창 셋이 보이고 망루(150°)가 오른쪽. 탑 전체, 3:2
SHOTS.append(shot("ext_concept", pol(185, 215, 72), (0, 0, 45), fov=50))
SHOTS.append(shot("ext_concept_eye", pol(320, 215, 24), (0, 0, 46), fov=40))        # 비례 견줌(main 12-02): 원화 A 처럼 낮은 높이 · 가까운 거리, 3:2
# 정문 칸 여덟 시점(사용자 12-03 — 블렌더 tower_gate_check.py 와 같은 카메라) · 기단 돌(2b): 낮 · 해 질 녘 · 밤
SHOTS.append(shot("gt_south", pol(21.5, 180, 1.7), pol(23.5, 0, 6.0), fov=62))
SHOTS.append(shot("gt_landing", pol(17.0, 30.2, mz + 1.7), pol(23.5, 0, 6.5), fov=88))
SHOTS.append(shot("gt_approach", pol(30.6, 0, 0.4), (0, 0, 11.5), fov=80))
SHOTS.append(shot("gt_inside", pol(26.2, 0, 2.45), (0, 0, 6.0), fov=88))
SHOTS.append(shot("gt_bridge", pol(22.4, 347, mz + 1.7), pol(23.5, 4, mz + 2.6), fov=85))
SHOTS.append(shot("gt_near", pol(40.0, 12, P.GROUND_Z + 1.7), pol(24.0, 0, 8.0), fov=70))
for tn, tod in (("", 0.45), ("_sunset", 0.795), ("_night", 0.0)):
    SHOTS.append(shot("gt_front" + tn, pol(66.5, 7, P.GROUND_Z + 1.7), (0, 0, 11.5), fov=58, tod=tod))
    SHOTS.append(shot("st_sea" + tn, pol(72.0, 215, 13.0), (0, 0, 12.0), fov=55, tod=tod))
# 정문 양옆 창(사용자 12-03 「연구안 크기로」 — 블렌더 견줌과 같은 카메라): 바깥 셋 · 안 일곱 자리를 낮 · 해질녘 · 밤으로
SW_CAMS = {"front": ((66.0, 0.0, P.GROUND_Z + 1.7), (0, 0, 11.2), 44), "quarter": (pol(56, 27, P.GROUND_Z + 1.7), pol(20, 9, 6.6), 50),
           "near": (pol(42.0, 0, P.GROUND_Z + 1.7), pol(25.0, 0, 5.6), 62),
           "center": (pol(3.0, -90, 1.7), pol(15.0, 0, 7.0), 90), "win_E": (pol(P.HALL_R - 6.0, 30, 1.7), pol(P.HALL_R, 30, 4.4), 85), "win_W": (pol(P.HALL_R - 6.0, 330, 1.7), pol(P.HALL_R, 330, 4.4), 85),
           "landing": (pol(17.0, 30.2, mz + 1.7), pol(23.5, 335, 5.5), 88), "sill_E": (pol(en["r0"] + 0.5, 0, en["z"] + 1.7), pol(22.0, 30, 3.6), 85), "sill_W": (pol(en["r0"] + 0.5, 0, en["z"] + 1.7), pol(22.0, 330, 3.6), 85),
           "south": (pol(21.5, 180, 1.7), pol(23.5, 0, 6.0), 62)}
for tn, tod in (("", 0.45), ("_sunset", 0.795), ("_night", 0.0)):
    SHOTS += [shot(f"sw_{k}{tn}", *c[:2], fov=c[2], tod=tod) for k, c in SW_CAMS.items()]
SHOTS.append(shot("st_window", pol(42.0, 205, 3.0), pol(25.0, 215, 8.5), fov=60))
SHOTS.append(shot("st_side", pol(36.0, 44, 1.0), pol(25.0, 30, 4.5), fov=55))
# 실내 — 지하 1층 · 대홀 · 중이층
SHOTS.append(shot("int_B1", pol(6.5, 300, P.B1_Z + 1.7), pol(13, 120, P.B1_Z + 1.5)))
SHOTS.append(shot("int_B1_stair_up", pol(7.6, 232, P.B1_Z + 1.7), pol(9.75, 175, -1.6)))                    # 지하 1층에서 대홀로 오르는 계단
SHOTS.append(shot("int_F1_hall", pol(P.HALL_R - 1.2, 0, en["z"] + 1.7), pol(14.0, 195, 7.0), fov=85))        # 원화 int-hall-r3 각도(문턱 단 위)
SHOTS.append(shot("int_hall_center_up", pol(3.0, 20, 1.7), pol(4.0, 200, bt + 30.0), fov=85))               # 홀 가운데에서 올려다봄(원화 견줌 — 둥근 구멍 · 우물 · 회랑)
# 셋째 홀 배치(main 12-03): 사용자가 표시한 각도 — 회랑에서 내려다봄(둘째 판 330° 자리는 이제 위층 계단 칸이라 가장 가까운 정문 위 다리에서 같은 쪽을 본다)
SHOTS.append(shot("int_M1_mezz_mark", pol(sum(P.ENTRY_BRIDGE["r"]) / 2, 352, mz + 1.7), pol(4.0, 190, 0.0), fov=85))
SHOTS.append(shot("int_M1_mezz", pol(21.3, 58, mz + 1.7), pol(8.0, 178, 2.0), fov=85))                     # 원화 int-mezz-r2 각도: 동쪽 회랑 난간 곁에서 큰 창 · 빛기둥 쪽
SHOTS.append(shot("int_M1_bridge", pol(18.3, 40, mz + 1.7), pol(20.6, 5, mz + 1.0), fov=85))               # 큰 계단 9 m 계단참 → 회랑(벽 기둥 20° 아치 통로 · 정문 위 다리 쪽)
for nm, b in (("N", 0), ("E", 90), ("S", 180), ("W", 270)):                                                  # 홀 가운데에서 네 방향(기둥 · 천장 아치가 벽을 따라 도는지)
    SHOTS.append(shot(f"int_center_{nm}", pol(3.0, b - 90, 1.7), pol(15.0, b, 7.0), fov=90))    # 빛기둥(가운데) 옆에서 — 뒤에 서면 빛기둥이 화면 가운데를 덮는다
SHOTS.append(shot("int_well_up", pol(2.6, 200, 1.7), (0, 0, 60 + D), fov=80))                              # 대홀에서 올려다본 우물
SHOTS.append(shot("int_S14_oculus_down", pol(8.7, 120, bt + 1.9), pol(1.5, 300, -1.0), fov=85))             # 거실 발코니에서 대홀로
for lid, z, ko, rooms in P.LEVELS:
    lb, _lh = P.well_landing(z)
    doors = [r[4] for r in rooms if r[4] is not None] or [45.0, 135.0, 225.0, 315.0]
    d = min(doors, key=lambda b: abs(((b - (lb + 180)) + 180) % 360 - 180))
    if lid == "S14":
        d = lb + 180
    SHOTS.append(shot(f"int_{lid}_room", pol(P.r_in(z + 1) - 0.7, d, z + 1.7), (0, 0, z + 1.2), fov=85))
    SHOTS.append(shot(f"int_{lid}_gal", pol(5.3, lb - 45, z + 1.7), pol(4.0, lb + 5, z + 0.6), fov=80))
_sb = P.LOUNGE["sea"]["b"] if P.LOUNGE else 200.0          # 바다 쪽 문
SHOTS.append(shot("int_S14_terrace_door", pol(10.2, _sb, P.BASE_TOP + 1.7), pol(20.0, _sb, P.BASE_TOP + 1.2), fov=75))
# 거실층 구조 — 블렌더 견줌(art/tools/tower_lounge_study.py)과 같은 카메라, 낮 · 해질녘 · 밤. fire_eye · fire_sit = 벽난로 앞 선 눈 · 앉은 눈(수평선이 난간 위로 보이는지)
_e, _ro, _ri = bt + 1.7, P.r_out(bt), P.r_in(bt)
LG = {"concept": (pol(8.8, _sb + 62, _e), pol(_ri, _sb + 22, bt + 1.8), 88), "sea": (pol(8.5, _sb + 4, _e), pol(_ro + 1.0, _sb - 1, bt + 1.95), 92), "arrive": (pol(4.1, 3, _e), pol(12, 180, bt + 1.9), 82),
      "down": (pol(8.15, 120, bt + 1.7), pol(2.5, 300, 0.0), 88), "terrace": (pol(23.0, _sb + 12, _e), pol(_ro - 1, _sb - 6, bt + 2.6), 78), "window": (pol(8.9, 300, _e), pol(_ri, 335, bt + 1.9), 85),
      "fire_eye": (pol(10.6, _sb + 28, bt + 1.7), pol(_ro + 3.0, _sb - 2, bt + 1.5), 70), "fire_sit": (pol(10.6, _sb + 28, bt + 1.2), pol(_ro + 3.0, _sb - 2, bt + 1.2), 70)}
for tn, tod in (("", 0.45), ("_sunset", 0.795), ("_night", 0.0)):
    SHOTS += [shot(f"lg_{k}{tn}", *c[:2], fov=c[2], tod=tod) for k, c in LG.items()]
# 먼 바다(sea_far.py) 전 · 후: 테라스 끝 · 대홀 큰 창 · 등실 바깥 회랑에서 바다 쪽. 바닷가(sf_beach)는 맵을 연 뒤 물가를 찾아 넣는다
SF = {"terrace": (pol(22.5, 200, _e), pol(200.0, 195, bt - 4.0), 80), "hall": (pol(17.5, 215, 1.7), pol(60.0, 215, 1.5), 75), "lantern": (pol(11.8, 200, P.GALLERY_FLOOR + 1.7), pol(300.0, 200, P.GALLERY_FLOOR - 25.0), 85)}
for tn, tod in (("", 0.45), ("_sunset", 0.795), ("_night", 0.0)):
    SHOTS += [shot(f"sf_{k}{tn}", *c[:2], fov=c[2], tod=tod) for k, c in SF.items()]
SHOTS.append(shot("ext_terrace", pol(21.0, 60, P.BASE_TOP + 1.7), pol(13.5, 15, P.BASE_TOP + 3.5)))
SHOTS.append(shot("int_S70_lantern", pol(6.5, 90, P.GALLERY_FLOOR + 1.7), pol(6.5, 270, P.GALLERY_FLOOR + 1.0)))
SHOTS.append(shot("int_S70_down", pol(4.9, 120, P.GALLERY_FLOOR + 1.9), (0, 0, 0), fov=70))              # 등실에서 내려다본 우물# 근접(돌 옆면 · 두께 면 — UV 늘어남을 눈으로)
SHOTS.append(shot("cu_hall_stair_side", pol(15.5, 95, 1.2), pol(18.3, 80, 2.4), fov=60))
SHOTS.append(shot("cu_hall_stair_under", pol(15.0, 62, 2.0), pol(18.3, 50, 7.5), fov=60))
SHOTS.append(shot("cu_well_stair", pol(5.4, 100, 25.2 + D), pol(3.9, 60, 25.6 + D), fov=60))
SHOTS.append(shot("cu_well_under", pol(5.2, 200, 24.5 + D), pol(3.9, 120, 27.2 + D), fov=60))
SHOTS.append(shot("cu_slab_edge", pol(5.4, 60, 20.6 + D), pol(4.4, 20, 19.0 + D), fov=60))
SHOTS.append(shot("cu_window_reveal", pol(P.r_out(26.5 + D) + 3.0, 30, 26.5 + D), pol(P.r_out(26.5 + D), 22, 26.3 + D), fov=50))
SHOTS.append(shot("cu_grand_window", pol(20.5, 200, 4.0), pol(P.HALL_R + 0.7, 215, 7.0), fov=60))
SHOTS.append(shot("cu_front_steps", pol(P.BASE_R + 9.0, 18, -1.0), pol(P.BASE_R + 3.0, 0, -0.6), fov=55))
SHOTS.append(shot("cu_talus", pol(P.TALUS_R0 + 4.0, 120, -2.0), pol(P.BASE_R + 0.5, 110, -1.0), fov=55))
SHOTS.append(shot("cu_railing_gallery", pol(5.6, 300, 30.0 + D), pol(4.6, 260, 29.6 + D), fov=60))
SHOTS.append(shot("cu_pier", pol(17.0, 50, 9.0), pol(20.0, 65, 12.8), fov=60))                               # 벽 기둥 머리 → 갈빗대(한 줄로 이어지나)
SHOTS.append(shot("cu_pier_base", pol(17.5, 225, 1.2), pol(19.8, 235, 0.6), fov=60))                       # 벽 기둥 받침 · 붙임 기둥
SHOTS.append(shot("cu_arcade", pol(16.0, 120, 1.7), pol(20.3, 132.5, 6.5), fov=60))                        # 회랑 밑 아치(테가 계단 꼴이 아닌지)
SHOTS.append(shot("cu_vault", pol(12.0, 215, 1.7), pol(19.0, 215, 14.5), fov=70))                          # 큰 창 위 칸 둥근 천장 · 갈빗대
SHOTS.append(shot("cu_upper_stair", pol(22.3, 336, mz + 1.7), pol(21.85, 305, mz + 5.0), fov=70))          # 위층 계단(서쪽 칸) — 천장 구멍 둘레
SHOTS.append(shot("cu_bridge_under", pol(16.0, 36, 6.0), pol(19.8, 36, 8.8), fov=60))                      # 계단참 → 회랑 짧은 다리 밑 · 옆
SHOTS.append(shot("cu_entry_steps", pol(15.5, 15, 1.7), pol(18.5, 0, 0.8), fov=60))                        # 문턱 단 → 대홀 계단
SHOTS.append(shot("cu_door_reveal", pol(5.25, 25, 25.7 + D), pol(6.2, 45, 25.4 + D), fov=60))
# 체커 재질 한 벌(근접만): 탑 뼈대 메시와 탑 밖 키트(광장 · 앞마당 · 야영지 · 장작 헛간)에 M_Grim_UVChecker 를 잠깐 덮어씌운다 — 칸 25 cm, 늘어나면 동그라미가 타원
CHECKER = [(f"{s[0]}_chk",) + s[1:] for s in SHOTS if s[0].startswith("cu_") and s[0] not in ("cu_front_steps", "cu_talus")]
CHECKER += [("cu_front_steps_chk",) + next(s for s in SHOTS if s[0] == "cu_front_steps")[1:], ("cu_talus_chk",) + next(s for s in SHOTS if s[0] == "cu_talus")[1:]]
# 탑 밖 키트(액터 자리 기준 — 이름, 메시, 카메라 오프셋 m, 볼 곳 오프셋 m, FOV)
KIT_SHOTS = [("kit_plaza_chk", "SM_Tower2_Plaza", (12.6, 3.0, 1.1), (10.3, 0.0, 0.05), 55), ("kit_court_chk", "SM_Tower_Court", (11.2, 2.6, 1.1), (8.8, 0.0, 0.0), 55),
             ("kit_waystone_chk", "SM_Camp_Waystone", (1.7, 1.2, 1.1), (0.0, 0.0, 0.6), 50), ("kit_woodshed_chk", "SM_Tower_WoodShed", (3.6, 3.4, 2.1), (0.0, 0.0, 1.2), 55),
             ("kit_altar_chk", "SM_Tower2_FireAltar", (2.4, 2.0, 1.4), (0.0, 0.0, 0.5), 55), ("kit_well_chk", "SM_Tower2_Well", (2.1, 2.0, 1.5), (0.0, 0.0, 0.6), 55)]
CHECKER_MAT = "/Game/Grimoire/Environment/Materials/Dev/M_Grim_UVChecker"
ONLY = [s for s in os.environ.get("GRIM_SHOT_ONLY", "").split(",") if s]

CHECKER_ALL = CHECKER + [(n, "kit", m, off, tgt, fov) for n, m, off, tgt, fov in KIT_SHOTS]
if ONLY:
    CHECKER_ALL = [s for s in CHECKER_ALL if s[0] in ONLY]
if ONLY:
    SHOTS = [s for s in SHOTS if s[0] in ONLY]
if os.environ.get("GRIM_SHOT_SKIP_CHECKER") == "1":
    CHECKER_ALL = []
RES = {"int_M1_mezz": (1536, 1024), "int_M1_mezz_mark": (1536, 1024), "int_center_N": (1536, 1024), "int_center_E": (1536, 1024), "int_center_S": (1536, 1024), "int_center_W": (1536, 1024),
       "ext_concept": (1536, 1024), **{n: (1536, 1024) for n in ("gt_south", "gt_landing", "gt_approach", "gt_inside", "gt_bridge", "gt_near")},
       **{n + t: (1536, 1024) for n in ("gt_front", "st_sea") for t in ("", "_sunset", "_night")}, "st_window": (1536, 1024), "st_side": (1536, 1024), "ext_concept_eye": (1536, 1024), "int_entry_door": (1920, 1080), "int_entry_eye": (1920, 1080), "int_entry_eye_up": (1920, 1080)}       # 원화와 같은 화면 비(3:2)
RES.update({s[0]: (1536, 1024) for s in SHOTS if s[0].startswith("sw_")})
STATE = {"step": "warm", "t": time.time(), "i": 0, "task": None, "log": [], "cam": None, "phase": "plain", "list": SHOTS, "checker": CHECKER_ALL, "chk": []}
WARM_S, MOVE_S, TIMEOUT_S = 70.0, 4.0, 90.0


def sky_time(tod):
    for a in subsys.get_all_level_actors():
        if a and a.get_class().get_name().startswith("GrimSky"):
            a.set_editor_property("preview_time_of_day", tod)


def kit_actor(mesh_name):
    for a in subsys.get_all_level_actors():
        if a and isinstance(a, unreal.StaticMeshActor) and a.static_mesh_component.static_mesh and a.static_mesh_component.static_mesh.get_name() == mesh_name:
            return a
    return None


def set_checker(on):
    """탑 뼈대(Tower3 태그) · 탑 밖 키트 메시에 체커 재질을 덮거나 되돌린다(맵 저장 없음)"""
    if on:
        chk = unreal.load_asset(CHECKER_MAT)
        names = {k[1] for k in KIT_SHOTS}
        for a in subsys.get_all_level_actors():
            if not (a and isinstance(a, unreal.StaticMeshActor)):
                continue
            sm = a.static_mesh_component.static_mesh
            if not sm or "_Thin" in sm.get_name() or "Collision" in sm.get_name():
                continue
            if not (a.actor_has_tag("Tower3") or sm.get_name() in names):
                continue
            comp = a.static_mesh_component
            STATE["chk"].append((comp, [comp.get_material(i) for i in range(comp.get_num_materials())]))
            for i in range(comp.get_num_materials()):
                comp.set_material(i, chk)
        log(f"체커 덮음 {len(STATE['chk'])}")
    else:
        for comp, mats in STATE["chk"]:
            for i, m in enumerate(mats):
                comp.set_material(i, m)
        STATE["chk"] = []


def add_beach():
    """남쪽 물가를 찾아(땅이 바다보다 0.6 m 위까지 내려온 곳) 사람 눈높이에서 바다를 본다"""
    if ONLY and not any(n.startswith("sf_beach") for n in ONLY):
        return
    world_ = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    best = None
    for b in range(100, 300, 4):
        for r in range(60, 900, 4):
            x, y, _ = pol(r, b, 0)
            hit = unreal.SystemLibrary.line_trace_single(world_, unreal.Vector(x * 100, y * 100, 30000), unreal.Vector(x * 100, y * 100, -3000), unreal.TraceTypeQuery.TRACE_TYPE_QUERY1, False, [], unreal.DrawDebugTrace.NONE, True)
            z = hit.to_tuple()[4].z if hit else -9999.0
            if z < 60.0:
                slope = abs(zp - z) if r > 60 else 9999.0
                if best is None or slope < best[0]:
                    best = (slope, b, r, zp if r > 60 else z)      # 가장 완만한 물가
                break
            zp = z
    if not best:
        log("물가를 못 찾음")
        return
    _s, b, r, z = best
    ez = (z - W0) / 100 + 1.7
    log(f"물가: 방위 {b}° · {r} m · 땅 {z:.0f} cm")
    for tn, tod in (("", 0.45), ("_sunset", 0.795), ("_night", 0.0)):
        if not ONLY or f"sf_beach{tn}" in ONLY:
            STATE["list"].append(shot(f"sf_beach{tn}", pol(r - 6, b, ez), pol(r + 60, b, ez - 4.0), fov=80, tod=tod))


def current():
    return STATE["list"][STATE["i"]]


def swap_glass(path):
    """색유리를 다른 재질로 덮어 찍는다(맑은 유리 견줌 — 맵 저장 없음)"""
    m, n = unreal.load_asset(path), 0
    for a in subsys.get_all_level_actors():
        if not (a and isinstance(a, unreal.StaticMeshActor)):
            continue
        c = a.static_mesh_component
        for i, slot in enumerate(c.get_material_slot_names()):
            if str(slot).startswith("StainedGlass"):
                c.set_material(i, m)
                n += 1
    log(f"유리 바꿔 덮음 {n}: {path}")


def start_shot():
    s = current()
    if os.environ.get("GRIM_SHOT_GLASS") and not STATE.get("glass"):
        STATE["glass"] = True
        swap_glass(os.environ["GRIM_SHOT_GLASS"])
    for a in STATE.get("pillar", []):          # 빛기둥(덧셈 빛)은 실내 그림에서 하얗게 날려 숨긴다 — 바깥 · 대홀 그림만 보인다
        a.set_is_temporarily_hidden_in_editor(s[0].startswith(("int_S", "int_B1", "int_well", "cu_")))
    if s[1] == "kit":
        _, _, mesh_name, off, tgt, fov = s
        a = kit_actor(mesh_name)
        base = a.get_actor_location() if a else unreal.Vector(0, 0, 0)
        tod = 0.45
        p = ((base.x / 100 + off[0]), (base.y / 100 + off[1]), (base.z - W0) / 100 + off[2])
        t = ((base.x / 100 + tgt[0]), (base.y / 100 + tgt[1]), (base.z - W0) / 100 + tgt[2])
        yaw, pitch = look(p, t)
        n = s[0]
    else:
        n, p, yaw, pitch, fov, tod = s
    sky_time(tod)
    loc, rot = wv(*p), unreal.Rotator(0, pitch, yaw)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(loc, rot)
    cam = STATE["cam"]
    cam.set_actor_location_and_rotation(loc, rot, False, True)
    cam.camera_component.set_editor_property("field_of_view", fov)
    return n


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
        _tick()
    except Exception as ex:   # noqa: BLE001
        log(f"오류: {ex}")
        finish(f"오류 {ex}")
    finally:
        STATE["busy"] = False


def _tick():
    now = time.time()
    st = STATE["step"]
    if st == "warm":
        if now - STATE["t"] > WARM_S:
            if os.environ.get("GRIM_SHOT_SKIP_WALK") != "1":
                os.environ["GRIM_WALK_INPLACE"] = "1"
                try:
                    with open(os.path.join(HERE, "check_tower3_walk.py"), encoding="utf-8") as f:
                        exec(compile(f.read(), "check_tower3_walk.py", "exec"), {"__file__": os.path.join(HERE, "check_tower3_walk.py"), "__name__": "walk"})
                    STATE["log"].append("걷기 검사 끝 — Saved/QA/tower3_walk.md")
                except Exception as ex:   # noqa: BLE001
                    STATE["log"].append(f"걷기 검사 오류 {ex}")
                    log(f"걷기 검사 오류 {ex}")
            add_beach()
            if not STATE["list"]:
                finish("찍을 것 없음")
                return
            STATE["step"], STATE["t"] = "move", now
            STATE["name"] = start_shot()
    elif st == "move":
        if now - STATE["t"] > (12.0 if STATE["name"].endswith(("_night", "_sunset")) else MOVE_S):          # 때를 바꾼 뒤 노출 · 하늘이 자리 잡을 때까지
            path = os.path.join(OUT, f"{STATE['name']}.png")
            STATE["task"] = unreal.AutomationLibrary.take_high_res_screenshot(*RES.get(STATE["name"], (1600, 900)), path, STATE["cam"], False, False, unreal.ComparisonTolerance.LOW, "", 0.0, True)
            STATE["step"], STATE["t"] = "wait", now
    elif st == "wait":
        task = STATE["task"]
        done = task is None or not task.is_valid_task() or task.is_task_done()
        if done or now - STATE["t"] > TIMEOUT_S:
            STATE["log"].append(f"{STATE['name']}: {'찍음' if done else '시간 넘김'}")
            STATE["i"] += 1
            if STATE["i"] < len(STATE["list"]):
                STATE["step"], STATE["t"] = "move", now
                STATE["name"] = start_shot()
            elif STATE["phase"] == "plain" and STATE["checker"]:
                STATE["phase"], STATE["list"], STATE["i"] = "checker", STATE["checker"], 0
                set_checker(True)
                STATE["step"], STATE["t"] = "settle", now
            else:
                set_checker(False)
                finish("다 찍음")
    elif st == "settle":
        if now - STATE["t"] > 20.0:
            STATE["step"], STATE["t"] = "move", now
            STATE["name"] = start_shot()


unreal.EditorPythonScripting.set_keep_python_script_alive(True)
os.makedirs(OUT, exist_ok=True)
for f_ in os.listdir(OUT):
    os.remove(os.path.join(OUT, f_))
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
wpbl = unreal.WorldPartitionBlueprintLibrary
d_ = wpbl.get_actor_descs()
wpbl.load_actors([x.guid for x in (d_[1] if isinstance(d_, tuple) else d_)])
yard = next((a for a in subsys.get_all_level_actors() if a and a.get_actor_label() == "Tut_Yard"), None)
if yard:
    W0 = yard.get_actor_location().z - P.GROUND_Z * 100
for cmd in ("r.HighResScreenshotDelay 40", "Grim.DevLabels 0", "r.ScreenPercentage 100", "r.ViewDistanceScale 4", "foliage.LODDistanceScale 4"):
    unreal.SystemLibrary.execute_console_command(world, cmd)
for a in subsys.get_all_level_actors():
    if a and (a.get_class().get_name() == "GrimDevLabel" or a.get_editor_property("hidden")):
        a.set_is_temporarily_hidden_in_editor(True)
cam = subsys.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 20000), unreal.Rotator(0, 0, 0))
cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
cam.camera_component.set_editor_property("aspect_ratio", 16.0 / 9.0)
STATE["cam"] = cam
STATE["pillar"] = [a for a in subsys.get_all_level_actors() if a and "LightPillar" in a.get_actor_label()]
log(f"탑 기준 0 = {W0:.0f}, 찍을 것 {len(SHOTS)}")
STATE["handle"] = unreal.register_slate_post_tick_callback(tick)
