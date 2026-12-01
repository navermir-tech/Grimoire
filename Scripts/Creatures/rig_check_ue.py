# 리깅 자동 검사 — 언리얼 쪽(docs/art/rigging-guide.md 「자동 검사 기준값」). 블렌더 rig_check.py 가 못 보는 것:
# 언리얼에서 만든 애님(리타깃 결과)과 가져오기를 거친 뒤의 뼈 길이 · 크기.
#  - /Game/Grimoire/Creatures 아래 모든 AnimSequence 의 모든 프레임에서 뼈마다 로컬 자리(부모 → 자식 거리)와 크기를
#    참조 자세와 견준다. 1 % 넘게 달라지면 실패(뿌리 · 몸 이동 뼈와 프로필 예외 — 젬냥 얼굴 · 꼬리 부피 — 는 뺀다).
#  - 결과: Saved/RigCheck/ue_<GRIM_RIGCHECK_LABEL>.json · .md
#   $env:GRIM_RIGCHECK_LABEL="before"
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\rig_check_ue.py" -unattended -nop4 -nosplash -nullrhi
import json
import os

import unreal

LABEL = os.environ.get("GRIM_RIGCHECK_LABEL", "now")
ROOTS = os.environ.get("GRIM_RIGCHECK_ROOTS", "/Game/Grimoire/Creatures").split(";")
TOL = 0.01
FREE = ("root", "tripo__Root", "tripo::Root", "neutral_bone")
# 일부러 옮기거나 키우는 뼈(젬냥 얼굴 자리 옮김 · 꼬리 부피) — 블렌더 rig_check.py 의 예외와 같은 뜻
STRETCH_OK = ("lid_", "eye_", "lips_", "cheek_", "lid.", "eye.", "lips.", "cheek.")
TAIL = {"spine_003", "spine_002", "spine_001", "spine", "spine.003", "spine.002", "spine.001"}
OUT = os.path.join(os.path.abspath(unreal.Paths.project_saved_dir()), "RigCheck")
os.makedirs(OUT, exist_ok=True)

eal = unreal.EditorAssetLibrary
APE = unreal.AnimPoseExtensions
LOCAL = unreal.AnimPoseSpaces.LOCAL


def scale_ok(skel_is_gemew, n):
    return skel_is_gemew and (n in TAIL or n.startswith(("tail_tip", "tail_fin")))


rows = []
for root in ROOTS:
    for path in eal.list_assets(root, recursive=True):
        ad = eal.find_asset_data(path)
        if str(ad.asset_class_path.asset_name) != "AnimSequence":
            continue
        anim = eal.load_asset(path)
        skel = anim.get_editor_property("skeleton")
        ref = APE.get_reference_pose(skel)
        names = [str(n) for n in APE.get_bone_names(ref)]
        gemew = "wing1_L" in names or "wing1.L" in names
        ref_t = {n: APE.get_bone_pose(ref, n, LOCAL) for n in names}
        opts = unreal.AnimPoseEvaluationOptions()
        n_frames = unreal.AnimationLibrary.get_num_frames(anim)
        worst_len, worst_len_at, worst_sc, worst_sc_at, bad_frames = 0.0, "", 0.0, "", 0
        for f in range(n_frames + 1):
            t = unreal.AnimationLibrary.get_time_at_frame(anim, min(f, n_frames))
            pose = APE.get_anim_pose_at_time(anim, t, opts)
            bad = False
            for n in names:
                if n in FREE or n.startswith(STRETCH_OK):
                    continue
                p = APE.get_bone_pose(pose, n, LOCAL)
                r = ref_t[n]
                l0 = r.translation.length()
                if l0 > 0.05 and not scale_ok(gemew, n):  # 0.5 mm 넘는 마디만
                    d = abs(p.translation.length() / l0 - 1)
                    if d > worst_len:
                        worst_len, worst_len_at = d, f"f{f} {n}"
                    bad |= d > TOL
                if not scale_ok(gemew, n):
                    s = p.scale3d
                    d = max(abs(s.x - 1), abs(s.y - 1), abs(s.z - 1))
                    if d > worst_sc:
                        worst_sc, worst_sc_at = d, f"f{f} {n}"
                    bad |= d > TOL
            bad_frames += bad
        rows.append(dict(anim=path.split(".")[0], frames=n_frames + 1, len_max=worst_len, len_at=worst_len_at, scale_max=worst_sc,
                         scale_at=worst_sc_at, bad_frames=bad_frames, ok=bad_frames == 0))
        unreal.log(f"rig_check_ue: {path.split('.')[0]} 뼈 길이 {worst_len * 100:.2f} % ({worst_len_at}) · 크기 {worst_sc * 100:.2f} % → {'통과' if bad_frames == 0 else f'실패 {bad_frames} 프레임'}")

with open(os.path.join(OUT, f"ue_{LABEL}.json"), "w", encoding="utf-8") as fp:
    json.dump(rows, fp, ensure_ascii=False, indent=1)
md = ["| 애님 | 프레임 | 뼈 길이 변화 % (자리) | 뼈 크기 변화 % (자리) | 판정 |", "|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['anim'].replace('/Game/Grimoire/Creatures/', '')} | {r['frames']} | {r['len_max'] * 100:.2f} ({r['len_at']}) | "
              f"{r['scale_max'] * 100:.2f} ({r['scale_at']}) | {'✅' if r['ok'] else '❌ ' + str(r['bad_frames']) + ' 프레임'} |")
with open(os.path.join(OUT, f"ue_{LABEL}.md"), "w", encoding="utf-8") as fp:
    fp.write("\n".join(md) + "\n")
unreal.log(f"rig_check_ue: 애님 {len(rows)} · 실패 {sum(not r['ok'] for r in rows)} → {OUT}")
