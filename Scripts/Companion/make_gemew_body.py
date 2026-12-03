# 젬냥 몸 DataAsset(DA_Gemew_Body — UGrimGemewBody)을 만든다 / 고친다 — docs/systems/companion 「애님」.
# 리깅 메시 · 동작 34(자리 이름 → AS_Gemew_<자리>) · 소켓 · 메시 자리 · 동작 속도. 코드는 에셋 경로 · 이름을 모르고 이 에셋만 본다 —
# 리깅 · 동작이 다시 들어오면(같은 이름) 이 에셋은 그대로 맞고, 이름 · 폴더가 바뀌면 아래 RIG · ANIMS 만 고쳐 다시 돌린다.
#
# 실행(에디터를 닫고, 저장소 루트에서):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Companion\make_gemew_body.py" -unattended -nop4 -nosplash -nullrhi
import os
import sys

import unreal

sys.path.insert(0, os.path.join(os.path.abspath(unreal.Paths.project_dir()), "art", "mascot"))
import gemew_root_motion as grm  # noqa: E402 — 출발 · 멈춤 · 돌기의 액터 움직임 표(블렌더 · rig_check 와 같은 숫자)

ROOT = "/Game/Grimoire/Creatures/Gemew"
ASSET = "DA_Gemew_Body"
MESH = f"{ROOT}/Rig/SK_Gemew/SkeletalMeshes/SK_Gemew"
ANIMS = f"{ROOT}/Rig/Anims"
PREFIX = "AS_Gemew_"
# 동작 자리(UGrimGemewAnimInstance 의 차례와 같은 이름)
SLOTS = ["Idle", "Walk", "Run", "Sit", "SleepCurl", "SleepBelly", "FetchPick", "FetchCarry", "FetchDrop", "Alert", "Talk", "MouthOpen", "MouthO",
         "MouthSmile", "Sulk", "WingFlap", "Blink", "Greet", "Startle", "Hover", "FlyForward", "Glide", "TakeOff", "Land",
         "Trot", "WalkStart", "WalkStop", "WalkStopR", "TurnL", "TurnR", "TurnL60", "TurnR60", "TurnL30", "TurnR30", "SitUp", "SitDown"]
VALUES = {
    "mesh_offset": unreal.Vector(0.0, 0.0, -2.0),  # 걷는 캡슐은 바닥에서 2.15 cm 떠 있다(언리얼 바닥 틈) — 발바닥을 땅에 붙인다
    "mesh_rotation": unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0),  # 요 -90: 머리(+Y)가 액터 +X
    "mesh_scale": 1.0,
    "mouth_socket": "mouth_socket",
    "neck_bone": "spine_010",
    "head_bone": "spine_011",
    # 속도 사다리(Q360 — 12-03 전체 굽기의 땅 속도, 재생 배율 1): 걷기 22 · 트롯 100 · 갤럽 204 · 나르기 18
    "walk_anim_speed": 22.0,
    "trot_anim_speed": 100.0,
    "run_anim_speed": 204.0,
    "carry_anim_speed": 18.0,
    # 문턱은 빈 속도대 안(걷기 ↔ 트롯 45 / 33 · 트롯 ↔ 갤럽 150 / 138)
    "trot_anim_min_speed": 45.0,
    "run_anim_min_speed": 150.0,
    "gait_hysteresis": 12.0,
    "min_gait_rate": 0.75,
    "max_gait_rate": 1.33,
    # 날갯짓 배율 = 나는 속도 ÷ 기준(12-03 판 FlyForward 는 16 f 에 세 번 = 4.5 Hz, 800 cm/s 기준)
    "fly_anim_speed": 800.0,
    "min_fly_rate": 0.81,
    "max_fly_rate": 1.19,
}

eal = unreal.EditorAssetLibrary
path = f"{ROOT}/{ASSET}"
body = eal.load_asset(path) if eal.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
    ASSET, ROOT, unreal.GrimGemewBody, unreal.DataAssetFactory())
mesh = eal.load_asset(MESH)
if not mesh:
    raise RuntimeError(f"메시 없음 {MESH}")
body.set_editor_property("mesh", mesh)
anims = {}
missing = []
for slot in SLOTS:
    seq = eal.load_asset(f"{ANIMS}/{PREFIX}{slot}")
    if seq:
        anims[slot] = seq
    else:
        missing.append(slot)
body.set_editor_property("anims", anims)
motions = {}
for slot in ("WalkStart", "WalkStop", "WalkStopR", "TurnL", "TurnR", "TurnL60", "TurnR60", "TurnL30", "TurnR30"):
    rows = grm.curves(slot)
    m = unreal.GrimGemewRootMotion()
    m.set_editor_property("seconds", (len(rows) - 1) / grm.FPS)
    m.set_editor_property("dist", [float(r[1]) for r in rows])
    m.set_editor_property("yaw", [-float(r[2]) for r in rows])  # 블렌더 + = 왼쪽, 언리얼 + = 오른쪽
    motions[slot] = m
    unreal.log(f"make_gemew_body: 루트 곡선 {slot} {len(rows)} 프레임 · 거리 {rows[-1][1]} cm · 돌기 {-rows[-1][2]}°")
if "SitUp" in anims:  # 일어서기: 제자리, 길이만
    m = unreal.GrimGemewRootMotion()
    m.set_editor_property("seconds", anims["SitUp"].get_play_length())
    motions["SitUp"] = m
body.set_editor_property("root_motion", motions)
body.set_editor_property("walk_cycle_seconds", grm.WALK_F / grm.FPS)
body.set_editor_property("walk_start_end_phase", grm.spec("WalkStart")["walk_to"] / grm.WALK_F)
body.set_editor_property("walk_stop_r_phase", grm.spec("WalkStopR")["walk_from"] / grm.WALK_F)
# 런타임 꼬리(사용자 12-02 「꼬리로 중심을 잡는 거야」) — 몸 움직임에 대한 반응만. 구운 꼬리(걸음 박자 · 날갯짓) 위에 더한다
TAIL = {
    "bones": ["spine_003", "spine_002", "spine_001", "spine", "tail_tip"] + [f"tail_tip_{k:03d}" for k in range(1, 8)],
    "hz": [6.0, 5.0, 3.8, 2.8],  # 밑동이 빠르고 끝이 늦게
    "damping": [0.5, 0.45, 0.35, 0.25],  # 끝은 멈춘 뒤 한두 번 출렁
    "share": [0.25, 0.3, 0.28, 0.17],
    "turn_hold": 0.25, "turn_kick": 0.35, "brake": 0.22, "side": 0.15,
    "max_yaw": 35.0, "max_up": 25.0, "max_down": 8.0,
    "fast_seconds": 0.05, "slow_seconds": 0.2,
    "balance_yaw": 5.0, "balance_seconds": 1.6,
    "clip_weights": {"Idle": 1.0, "Walk": 1.0, "FetchCarry": 1.0, "Trot": 0.8, "Run": 0.6, "FlyForward": 1.0, "Hover": 1.0, "Glide": 1.0, "Alert": 0.5, "Talk": 1.0},
    "weight_seconds": 0.25, "fin_follow": 0.25,
    "bank_per_turn": 0.2, "bank_max": 30.0, "bank_seconds": 0.2, "bank_full_speed": 400.0, "bank_pivot_z": 80.0,
}
tail = unreal.GrimGemewTailTuning()
for key, value in TAIL.items():
    tail.set_editor_property(key, value)
body.set_editor_property("tail_dynamics", tail)
for key, value in VALUES.items():
    body.set_editor_property(key, value)
eal.save_loaded_asset(body, False)
unreal.log(f"make_gemew_body: {path} — 메시 {MESH} · 동작 {len(anims)}/{len(SLOTS)}" + (f" · 빠짐 {missing}" if missing else ""))
