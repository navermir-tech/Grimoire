# 젬냥 몸 DataAsset(DA_Gemew_Body — UGrimGemewBody)을 만든다 / 고친다 — docs/systems/companion 「애님」.
# 리깅 메시 · 동작 25(자리 이름 → AS_Gemew_<자리>) · 소켓 · 메시 자리 · 동작 속도. 코드는 에셋 경로 · 이름을 모르고 이 에셋만 본다 —
# 리깅 · 동작이 다시 들어오면(같은 이름) 이 에셋은 그대로 맞고, 이름 · 폴더가 바뀌면 아래 RIG · ANIMS 만 고쳐 다시 돌린다.
#
# 실행(에디터를 닫고, 저장소 루트에서):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Companion\make_gemew_body.py" -unattended -nop4 -nosplash -nullrhi
import unreal

ROOT = "/Game/Grimoire/Creatures/Gemew"
ASSET = "DA_Gemew_Body"
MESH = f"{ROOT}/Rig/SK_Gemew/SkeletalMeshes/SK_Gemew"
ANIMS = f"{ROOT}/Rig/Anims"
PREFIX = "AS_Gemew_"
# 동작 자리(UGrimGemewAnimInstance 의 차례와 같은 이름)
SLOTS = ["Idle", "Walk", "Run", "Sit", "SleepCurl", "SleepBelly", "FetchPick", "FetchCarry", "FetchDrop", "Alert", "Talk", "MouthOpen", "MouthO",
         "MouthSmile", "Sulk", "WingFlap", "Blink", "Greet", "Startle", "Hover", "FlyForward", "Glide", "TakeOff", "Land",
         "Trot"]
VALUES = {
    "mesh_offset": unreal.Vector(0.0, 0.0, 0.0),
    "mesh_rotation": unreal.Rotator(roll=0.0, pitch=0.0, yaw=-90.0),  # 요 -90: 머리(+Y)가 액터 +X
    "mesh_scale": 1.0,
    "mouth_socket": "mouth_socket",
    "neck_bone": "spine_010",
    "head_bone": "spine_011",
    # 속도 사다리(Q360 — 리깅 795fe021 이 구운 땅 속도, 재생 배율 1): 걷기 28 · 트롯 100 · 갤럽 180 · 나르기 18
    "walk_anim_speed": 28.0,
    "trot_anim_speed": 100.0,
    "run_anim_speed": 180.0,
    "carry_anim_speed": 18.0,
    # 문턱은 빈 속도대 안(걷기 ↔ 트롯 45 / 33 · 트롯 ↔ 갤럽 150 / 138)
    "trot_anim_min_speed": 45.0,
    "run_anim_min_speed": 150.0,
    "gait_hysteresis": 12.0,
    "min_gait_rate": 0.75,
    "max_gait_rate": 1.33,
    # 날갯짓 배율 = 나는 속도 ÷ 기준(리깅 기준 800 cm/s 에 4.5 Hz). 지금 FlyForward 는 옛 판 4 Hz → 710. 리깅 2 단계 새 FlyForward 가 들어오면 800
    "fly_anim_speed": 710.0,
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
for key, value in VALUES.items():
    body.set_editor_property(key, value)
eal.save_loaded_asset(body, False)
unreal.log(f"make_gemew_body: {path} — 메시 {MESH} · 동작 {len(anims)}/{len(SLOTS)}" + (f" · 빠짐 {missing}" if missing else ""))
