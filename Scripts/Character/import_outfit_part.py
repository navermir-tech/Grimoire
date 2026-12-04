# 옷 조각 · 몸 · 머리(art/tools/blender_fit_to_mannequin.py 가 만든 FBX)를 스켈레탈 메시로 가져온다(산정 A4 — docs/systems/customization.md).
#  - 스켈레톤 = SK_Mannequin. 기준 자세(뼈 자리 · 방향)가 마네킹과 같은지 재서 다르면 FAIL 을 적는다(Leader Pose 조각이 어긋나면 옷이 뒤틀린다).
#  - 재질 = M_GrimCharacter_Master 의 인스턴스 MI_<재질 이름>. FBX 의 재질 이름과 같은 에셋을 같은 폴더에 먼저 만들어 두면 가져오기가 찾아 끼운다.
#  - 체형 B(art/characters/body-b)는 메시만 가져온다 — 재질은 체형 A 조각의 것을 같은 폴더에서 찾아 낀다.
#  - 자동 LOD 3 단. 조각의 가장자리를 고정한다 — 조각마다 따로 줄이면 멀리서 바지와 장화 사이로 뒤가 비친다. GRIM_CHAR_LODS=1 이면 LOD 만 다시 만든다.
#  - 다시 돌리면 덮어쓴다.
#   $env:GRIM_CHAR_FIGURES="outfit-a,body-a"; powershell -File Scripts\Character\run_unreal.ps1 -Script Scripts\Character\import_outfit_part.py -Tag import
import json
import os

import unreal

ART = os.path.join(unreal.Paths.convert_relative_path_to_full(unreal.Paths.project_dir()), "art", "characters")
ROOT = "/Game/Grimoire/Characters"
MASTER = f"{ROOT}/Shared/M_GrimCharacter_Master"
MANNEQUINS = "/Game/Characters/Mannequins/Meshes"
LODS = [(1.0, 1.0), (0.5, 0.35), (0.25, 0.18), (0.125, 0.14)]  # (화면 크기, 남기는 삼각형 몫)
eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
tools = unreal.AssetToolsHelpers.get_asset_tools()
TC = unreal.TextureCompressionSettings
TG = unreal.TextureGroup


def log(msg):
    unreal.log(f"import_outfit_part: {msg}")


def run_task(filename, dest, name, options=None):
    task = unreal.AssetImportTask()
    for k, v in {"filename": filename, "destination_path": dest, "destination_name": name, "automated": True, "replace_existing": True, "save": True}.items():
        task.set_editor_property(k, v)
    if options:
        task.set_editor_property("options", options)
        task.set_editor_property("factory", unreal.FbxFactory())
    tools.import_asset_tasks([task])
    return eal.load_asset(f"{dest}/{name}")


def texture(folder, asset, kind):
    path = os.path.join(folder, f"T_{asset}_{kind}.png")
    if not os.path.exists(path):
        return None
    tex = run_task(path, f"{ROOT}/Textures", f"T_{asset}_{kind}")
    tex.set_editor_property("srgb", kind == "D")
    tex.set_editor_property("compression_settings", {"D": TC.TC_DEFAULT, "N": TC.TC_NORMALMAP}.get(kind, TC.TC_MASKS))
    tex.set_editor_property("lod_group", {"N": TG.TEXTUREGROUP_CHARACTER_NORMAL_MAP, "D": TG.TEXTUREGROUP_CHARACTER}.get(kind, TG.TEXTUREGROUP_CHARACTER_SPECULAR))
    if kind == "N":
        tex.set_editor_property("flip_green_channel", True)  # glTF(OpenGL) → 언리얼(DirectX)
    eal.save_loaded_asset(tex, False)
    return tex


def instance(folder, name, textures, spec, extra, two_sided=False):
    path = f"{folder}/{name}"
    mi = eal.load_asset(path) if eal.does_asset_exist(path) else tools.create_asset(name, folder, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    mel.set_material_instance_parent(mi, eal.load_asset(MASTER))
    mel.clear_all_material_instance_parameters(mi)
    for param, kind in (("BaseColorMap", "D"), ("NormalMap", "N"), ("RMMap", "RM"), ("MaskMap", "Mask")):
        if textures.get(kind):
            mel.set_material_instance_texture_parameter_value(mi, param, textures[kind])
    for k in "RGB":
        if f"Channel{k}" in spec:
            mel.set_material_instance_scalar_parameter_value(mi, f"Channel{k}", float(spec[f"Channel{k}"]))
            mel.set_material_instance_vector_parameter_value(mi, f"Ref{k}", unreal.LinearColor(*spec[f"Ref{k}"], 1.0))
    for k, v in extra.items():
        mel.set_material_instance_scalar_parameter_value(mi, k, float(v))
    over = mi.get_editor_property("base_property_overrides")  # 깃 안쪽처럼 속이 들여다보이는 조각은 양면
    over.set_editor_property("override_two_sided", two_sided)
    over.set_editor_property("two_sided", two_sided)
    mi.set_editor_property("base_property_overrides", over)
    mel.update_material_instance(mi)
    eal.save_loaded_asset(mi, False)


def fbx_options(skeleton):
    ui = unreal.FbxImportUI()
    for k, v in {"import_mesh": True, "import_as_skeletal": True, "mesh_type_to_import": unreal.FBXImportType.FBXIT_SKELETAL_MESH, "original_import_type": unreal.FBXImportType.FBXIT_SKELETAL_MESH,
                 "automated_import_should_detect_type": False, "import_materials": False, "import_textures": False, "import_animations": False, "create_physics_asset": False, "skeleton": skeleton}.items():
        ui.set_editor_property(k, v)
    data = ui.get_editor_property("skeletal_mesh_import_data")
    for k, v in {"convert_scene": True, "convert_scene_unit": False, "force_front_x_axis": False, "import_morph_targets": True, "update_skeleton_reference_pose": False, "use_t0_as_ref_pose": False,
                 "preserve_smoothing_groups": True, "normal_import_method": unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS}.items():
        data.set_editor_property(k, v)
    ui.get_editor_property("texture_import_data").set_editor_property("material_search_location", unreal.MaterialSearchLocation.LOCAL)
    return ui


def make_lods(mesh):
    rules = unreal.new_object(unreal.SkeletalMeshLODSettings)
    groups = rules.get_editor_property("lod_groups")
    groups.resize(len(LODS))
    for i, (screen, triangles) in enumerate(LODS):
        g = groups[i]
        g.import_text(f"(ScreenSize=(Default={screen}),ReductionSettings=(TerminationCriterion=SMTC_NumOfTriangles,NumOfTrianglesPercentage={triangles},bLockEdges=True))")
        groups[i] = g
    rules.set_editor_property("lod_groups", groups)
    sub.regenerate_lod(mesh, len(LODS), True, False)  # 단을 먼저 만들어야 설정이 들어갈 자리가 있다
    mesh.call_method("SetLODSettings", (rules,))
    sub.regenerate_lod(mesh, len(LODS), True, False)
    mesh.set_editor_property("lod_settings", None)  # 값은 메시에 남는다


def bind_pose(mesh):
    mod = unreal.SkeletonModifier()
    mod.set_skeletal_mesh(mesh)
    return {str(n): mod.get_bone_transform(n, True) for n in mod.get_all_bone_names()}


def check_pose(mesh, reference):
    own = bind_pose(mesh)
    missing = [n for n in reference if n not in own]
    worst_p, worst_r, where = 0.0, 0.0, ""
    for n, t in own.items():
        if n not in reference:
            continue
        r = reference[n]
        d = t.translation.distance(r.translation)
        a = unreal.MathLibrary.quat_angular_distance(t.rotation, r.rotation) * 57.2958
        if d > worst_p:
            worst_p, where = d, n
        worst_r = max(worst_r, a)
    ok = not missing and worst_p < 0.05 and worst_r < 0.5
    log(f"{'OK' if ok else 'FAIL'} 기준 자세 {mesh.get_name()} — 뼈 {len(own)} · 빠진 뼈 {missing[:5]} · 자리 차 {worst_p:.3f} cm({where}) · 방향 차 {worst_r:.2f}°")


unreal.SystemLibrary.execute_console_command(None, "Interchange.FeatureFlags.Import.FBX 0")  # 옛 FBX 가져오기 — 스켈레톤 · 재질을 그 자리에서 정한다
sub = unreal.get_editor_subsystem(unreal.SkeletalMeshEditorSubsystem)
for figure in os.environ["GRIM_CHAR_FIGURES"].split(","):
    folder = os.path.join(ART, figure.strip())
    cfg = json.load(open(os.path.join(folder, "fit.json"), encoding="utf-8"))
    manny = eal.load_asset(f"{MANNEQUINS}/{cfg.get('mannequin', 'SKM_Manny')}_Simple")  # 기준 자세
    reference = bind_pose(manny)
    if "from" in cfg:  # 체형 B: 다른 폴더의 조각을 변형한 메시
        meshes = [(cfg["rename"].get(n, n + cfg["suffix"]), []) for names in cfg["from"].values() for n in names]
    else:
        info = json.load(open(os.path.join(folder, "textures", "parts.json"), encoding="utf-8"))
        textures = {} if os.environ.get("GRIM_CHAR_LODS") else {k: texture(os.path.join(folder, "textures"), info["textures"], k) for k in ("D", "N", "RM", "Mask")}
        meshes = [(cfg["join"], cfg["parts"])] if cfg.get("join") else [(p["name"], [p]) for p in cfg["parts"] if "repainted" not in p]  # 다시 그린 조각은 그 폴더에서 가져온다
    for name, parts in meshes:
        dest = f"{ROOT}/{cfg['folder']}" if cfg.get("folder") else f"{ROOT}/Body" if name.startswith("Body_") else f"{ROOT}/Parts/{name.split('_')[0]}"
        if os.environ.get("GRIM_CHAR_LODS"):
            mesh = eal.load_asset(f"{dest}/SKM_{name}")
            make_lods(mesh)
            eal.save_loaded_asset(mesh, False)
            log(f"LOD {name} 정점 {[sub.get_num_verts(mesh, i) for i in range(sub.get_lod_count(mesh))]}")
            continue
        for p in parts:
            mi = f"MI_{name}_{p['name']}" if cfg.get("join") else f"MI_{name}"
            instance(dest, mi, textures, info["parts"][p["name"]], {**cfg.get("material", {}), **p.get("material", {})}, p.get("two_sided", False))
        mesh = run_task(os.path.join(folder, "parts", name + ".fbx"), dest, f"SKM_{name}", fbx_options(manny.get_editor_property("skeleton")))
        if not isinstance(mesh, unreal.SkeletalMesh):
            log(f"FAIL {name} 가져오지 못함")
            continue
        mesh.set_editor_property("physics_asset", manny.get_editor_property("physics_asset"))
        make_lods(mesh)
        eal.save_loaded_asset(mesh, False)
        check_pose(mesh, reference)
        mats = [(str(m.get_editor_property("material_slot_name")), m.get_editor_property("material_interface")) for m in mesh.get_editor_property("materials")]
        b = mesh.get_bounds()
        log(f"{'OK' if all(m for _, m in mats) else 'FAIL'} {dest}/SKM_{name} 재질 {[(s, m.get_name() if m else None) for s, m in mats]} · "
            f"정점 {[sub.get_num_verts(mesh, i) for i in range(sub.get_lod_count(mesh))]} · 상자 {b.box_extent.x:.0f} {b.box_extent.y:.0f} {b.box_extent.z:.0f} 가운데 z {b.origin.z:.0f}")
if os.environ.get("GRIM_CHAR_PROPS"):  # 소품(스태틱) — art/characters/props/SM_*.fbx, 놋쇠 재질 하나 + props/textures 의 그림마다 재질 하나
    dest = f"{ROOT}/Props"
    instance(dest, "MI_GrimBrass", {"Mask": eal.load_asset("/Engine/EngineResources/WhiteSquareTexture")}, {"ChannelR": 4, "RefR": [1.0, 1.0, 1.0]}, {"RoughnessScale": 0.38})
    pictures = os.path.join(ART, "props", "textures")
    for f in os.listdir(pictures) if os.path.isdir(pictures) else []:
        if f.endswith("_D.png"):
            asset = f[2:-6]
            instance(dest, f"MI_{asset}", {k: texture(pictures, asset, k) for k in ("D", "N", "RM")}, {}, {})
    for f in os.listdir(os.path.join(ART, "props")):
        if f.endswith(".fbx"):
            ui = unreal.FbxImportUI()
            for k, v in {"import_mesh": True, "import_as_skeletal": False, "mesh_type_to_import": unreal.FBXImportType.FBXIT_STATIC_MESH, "automated_import_should_detect_type": False, "import_materials": False, "import_textures": False}.items():
                ui.set_editor_property(k, v)
            ui.get_editor_property("texture_import_data").set_editor_property("material_search_location", unreal.MaterialSearchLocation.LOCAL)
            sm = run_task(os.path.join(ART, "props", f), dest, f[:-4], ui)
            b = sm.get_bounds()
            log(f"{'OK' if sm.get_material(0) else 'FAIL'} {f} 재질 {sm.get_material(0)} 상자 {b.box_extent}")
log("끝")
