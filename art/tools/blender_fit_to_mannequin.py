# 사람 모델(Tripo GLB)을 UE 마네킹에 맞추고, 마네킹 가중치를 옮겨, 옷 조각으로 나눠 FBX 로 내보낸다.
# (산정 A3 — docs/systems/customization.md 「아트 파이프라인」)
#
#   blender -b --factory-startup -P art/tools/blender_fit_to_mannequin.py -- art/characters/outfit-a
#
# 읽는 것: <폴더>/fit.json(관절 자리 · 조각 나누기 규칙 · 재질), <폴더>/tripo/<이름>_raw.glb,
#          마네킹 FBX(저장소 밖 $GRIM_MANNEQUIN_DIR, 기본 C:/Dev/Grimoire-local/mannequin — Scripts/Character/export_mannequin.py 가 만든다)
# 쓰는 것: <폴더>/parts/<조각>.fbx · <폴더>/textures/*.png · <폴더>/render/*.png(확인 자세)
#
# 방법
#  1. 모델의 관절 자리(fit.json 의 joints)로 작은 뼈대를 세우고 자동 가중치(뼈 열)로 「어느 살이 어느 뼈 몫인가」를 얻는다.
#  2. 뼈마다 모델 관절 → 마네킹 관절로 옮기는 변환(회전 · 길이 늘이기 · 굵기 배율)을 섞어 메시를 마네킹 기준 자세로 옮긴다.
#  3. 마네킹 몸의 가중치를 가까운 면에서 옮긴다. 부위(몸통 · 팔 · 다리)마다 따로 찾고 1의 가중치로 섞어,
#     넓은 자락 · 주머니가 엉뚱한 팔다리를 따라가지 않게 한다.
#  4. 면을 조각으로 나눈다(자리 + 텍스처 색). 나누기 전에 가중치를 정하므로 이음매 점이 똑같이 움직인다.
import json
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import character_fit as cf  # noqa: E402
import character_textures as ct  # noqa: E402

DIR = os.path.abspath(sys.argv[sys.argv.index("--") + 1])
FLAGS = sys.argv[sys.argv.index("--") + 2:]
NAME = os.path.basename(DIR)
MANNEQUIN = os.environ.get("GRIM_MANNEQUIN_DIR", "C:/Dev/Grimoire-local/mannequin")
CFG = json.load(open(os.path.join(DIR, "fit.json"), encoding="utf-8"))

bpy.ops.wm.read_factory_settings(use_empty=True)
rig, body = cf.load_mannequin(os.path.join(MANNEQUIN, CFG.get("mannequin", "SKM_Manny") + ".fbx"))
figure = cf.load_figure(os.path.join(DIR, "tripo", f"{NAME}_raw.glb"), CFG.get("triangles"))
image = cf.base_color_image(figure)
forced = cf.flatten(figure, image, CFG["flatten"]) if "flatten" in CFG else None
if "iron" in CFG:
    cf.iron(figure, CFG["iron"])
original = cf.coords(figure)
if "place" in CFG:  # 머리 · 머리 모양 · 모자: 크기 · 자리만 맞추고 목 · 머리 뼈만 따른다
    cf.place(figure, CFG, os.path.dirname(DIR))
    cf.head_weights(figure, body, CFG)
else:  # 사람 몸 · 입은 옷
    src = cf.full_joints(CFG["joints"])
    region = cf.region_weights(figure, src, CFG)
    cf.warp(figure, src, cf.mannequin_joints(rig), region, CFG)
    skirt = (*cf.skirt_share(original, CFG["skirt"]), original[:, 2]) if "skirt" in CFG else None
    cf.transfer_weights(figure, body, region, CFG, skirt, cf.hang_share(original, CFG["hang"]) if "hang" in CFG else None)
if "--whole" in FLAGS:  # 조각으로 나누기 전의 자세 확인
    parts = [figure]
else:
    parts, label, names, uv = cf.split_parts(figure, original, image, CFG, forced)
    fine = None
    if "strands" in CFG:  # 머리카락 결은 줄이지 않은 메시의 굽음에서 잰다
        raw = cf.load_figure(os.path.join(DIR, "tripo", f"{NAME}_raw.glb"))
        points = cf.coords(raw)
        fine = (points, *cf.face_table(raw, points, image)[1:])
        bpy.data.objects.remove(raw)
    ct.write(figure, image, label, names, uv, CFG, os.path.join(DIR, "textures"), CFG["asset"], cf.node_image, original, forced, fine)
    bpy.data.objects.remove(figure)
cf.bind(parts, rig)
if "--no-export" not in FLAGS and "--whole" not in FLAGS:
    cf.export_parts(parts, rig, os.path.join(DIR, "parts"))
if "--labels" in FLAGS:
    cf.render_labels(parts, os.path.join(DIR, "render"), hide=[body])
elif "--no-render" not in FLAGS:
    cf.render_checks(rig, MANNEQUIN, os.path.join(DIR, "render"), hide=[body])
print("FIT_DONE", NAME, {p.name: len(p.data.polygons) for p in parts})
