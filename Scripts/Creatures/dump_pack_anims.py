# 마켓 동물 팩 살피기 — 스켈레탈 메시 · 동작 · 블렌드스페이스 · 애님 BP 를 표로 뽑고, 견줌 렌더용 FBX 를 Saved/ 에 내보낸다.
# 팩 파일과 여기서 나온 FBX 는 로컬 전용이다(Q377 ① — 커밋 · 생성 도구 입력 금지). docs/dev/market-assets.md 「동물 갈래별 애니메이션 바탕」.
#   $env:GRIM_PACK="/Game/Animal-Cat-FreeBundle"
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\Creatures\dump_pack_anims.py" -unattended -nop4 -nosplash -AllowCommandletRendering -RenderOffscreen
#   (-nullrhi 는 메시 내보내기에서 멈춘다)
# 결과: Saved/PackAnims/<팩>/pack.json · *.fbx · ABP_*.t3d
import json
import os

import unreal

PACK = os.environ.get("GRIM_PACK", "/Game/Animal-Cat-FreeBundle")
OUT = os.path.join(os.path.abspath(unreal.Paths.project_dir()), "Saved", "PackAnims", PACK.split("/")[-1])
os.makedirs(OUT, exist_ok=True)


def log(m):
    unreal.log(f"dump_pack_anims: {m}")


def prop(o, n):
    try:
        v = o.get_editor_property(n)
        return v if isinstance(v, (int, float, bool, str)) else str(v)
    except Exception:  # 판마다 없는 속성
        return None


def export(asset, exporter, ext):
    t = unreal.AssetExportTask()
    t.object = asset
    t.filename = os.path.join(OUT, asset.get_name() + ext)
    t.automated = True
    t.prompt = False
    t.replace_identical = True
    if exporter:
        t.exporter = exporter
    if ext == ".fbx":
        o = unreal.FbxExportOption()
        o.set_editor_property("level_of_detail", False)
        o.set_editor_property("collision", False)
        t.options = o
    ok = unreal.Exporter.run_asset_export_task(t)
    log(f"내보냄 {t.filename} {ok}")
    return ok


res = {"pack": PACK, "meshes": [], "anims": [], "blendspaces": [], "montages": [], "anim_bps": []}
lib = unreal.AnimationLibrary
for path in unreal.EditorAssetLibrary.list_assets(PACK, recursive=True):
    a = unreal.EditorAssetLibrary.load_asset(path)
    if isinstance(a, unreal.SkeletalMesh):
        b = a.get_bounds()
        res["meshes"].append({"name": a.get_name(), "skeleton": a.skeleton.get_name(), "extent_cm": [b.box_extent.x, b.box_extent.y, b.box_extent.z],
                              "post_process_abp": prop(a, "post_process_anim_blueprint")})
        export(a, unreal.SkeletalMeshExporterFBX(), ".fbx")
    elif isinstance(a, unreal.AnimSequence):
        res["anims"].append({"name": a.get_name(), "length_s": a.get_play_length(), "frames": lib.get_num_frames(a), "loop": prop(a, "loop"),
                             "rate_scale": prop(a, "rate_scale"), "root_motion": prop(a, "enable_root_motion"),
                             "additive": prop(a, "additive_anim_type"), "notifies": [str(n.notify_name) for n in lib.get_animation_notify_events(a)]})
        export(a, unreal.AnimSequenceExporterFBX(), ".fbx")
    elif isinstance(a, unreal.BlendSpace):
        s = a.get_editor_property("sample_data")
        res["blendspaces"].append({"name": a.get_name(), "samples": [[x.get_editor_property("animation").get_name() if x.get_editor_property("animation") else None,
                                                                      str(x.get_editor_property("sample_value")), x.get_editor_property("rate_scale")] for x in s],
                                   "axes": prop(a, "blend_parameters")})
    elif isinstance(a, unreal.AnimMontage):
        res["montages"].append({"name": a.get_name(), "length_s": a.get_play_length()})
    elif isinstance(a, unreal.AnimBlueprint):
        res["anim_bps"].append(a.get_name())
        export(a, None, ".t3d")
with open(os.path.join(OUT, "pack.json"), "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1)
log(f"끝 — 메시 {len(res['meshes'])} · 동작 {len(res['anims'])} · 블렌드스페이스 {len(res['blendspaces'])} · 몽타주 {len(res['montages'])} · 애님 BP {len(res['anim_bps'])}")
