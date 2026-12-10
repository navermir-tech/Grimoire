# 마법탑 리디자인 3.5판 제안 목업 촬영(2026-12-01 — 사용자 「3.5판 제안대로 한 상태로 보면 어떻게 보여? 스샷 찍어서 보여줘」).
# 사양(원화 세션): 공유 노트 tower-mock-spec.md — 곶 바다 쪽 평지 깎기 · 바다 기둥 셋 · 해안 폭포 · 서쪽 비탈 나무 12, 대홀 · 중이층 · 테라스 창 방위 전후.
# **맵은 저장하지 않는다**: 에디터 한 번 안에서 ① 지금 그대로 찍고(_before) ② 메모리에서만 고치고 ③ 같은 카메라로 찍은(_after) 뒤 그 에디터를 끈다.
#   랜드스케이프 깎기: 높이 맵을 렌더 타깃(RGBA32f, R = 16 비트 높이 값)으로 내보내 → 임시 재질이 깎는 식을 그려 → 다시 들인다(편집 층 0).
#   촬영: 에디터 고해상 스크린숏(카메라 액터, FOV 75 · 바깥 전경 60, 1600 × 900, r.HighResScreenshotDelay 로 루멘 · TSR 수렴).
# 모드(GRIM_MOCK_MODE):
#   test  — 명령줄(-run=pythonscript -AllowCommandletRendering)에서 깎기만 해 보고 높이를 검사한다(저장 없음)
#   shoot — UnrealEditor.exe "<프로젝트>" -ExecutePythonScript="<이 파일>" 로 띄운다. 끝나면 Saved/MockShots/DONE 을 쓰고, 부른 쪽이 그 PID 를 끈다
import json
import math
import os
import random

import unreal

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
MODE = os.environ.get("GRIM_MOCK_MODE", "test")
OUT = os.environ.get("GRIM_MOCK_OUT", os.path.join(ROOT, "Saved", "MockShots"))
MAP_PATH = "/Game/Grimoire/Maps/L_OpenBeta"

# ─── 깎기(사양 ①-1) ───
# 사양 식 min(지금, 45 − 0.45·(r − 28)) m 는 지금 곶 비탈(0.1 ~ 0.2 기울기)과 만나지 않아 r 128 m 밖을 바다 밑까지 판다 →
# 깎는 깊이를 r 70 m 까지 15 m, 160 m 에서 0 으로 줄여 지금 비탈과 잇는다(가까운 앞마당 아래가 바로 떨어지는 것은 사양 그대로).
CARVE = dict(a0=150.0, a1=265.0, blend=15.0, r0=28.0, h0=45.0, slope=0.45, cut_full=15.0, cut_full_r=70.0, cut_zero_r=160.0)

# ─── 놓을 것(사양 ①-2 ~ 4) ───
STONE = "/Game/StyleHex_Studio/Free_Packs/FREE_Stylized_Rocks_and_Stones/Meshes/SM_Stone_Large_1"
STACKS = [("Mock_SeaStack_A", -44829, 3922, 32.0, 18.0, 15.0), ("Mock_SeaStack_B", -59291, -18127, 42.0, 26.0, 70.0), ("Mock_SeaStack_C", -76029, 30718, 20.0, 15.0, 130.0)]
FALLS_BEARING = 248.0
FALLS_SPEC = ((-14984, -37087), (-15659, -38756))
WATERFALL = "/Game/WaterMaterials/Meshes/SM_Waterfall_Arc"
FOAM = "/Game/WaterMaterials/Particles/P_Waterfall_Foam"
OAKS = [f"/Game/Grimoire/Environment/Trees/SM_GrimOak_{n}/StaticMeshes/SM_GrimOak_{n}" for n in ("Mid1", "Mid2", "Mid3", "Big1", "Big2", "Big3", "Small1", "Small2")]  # 첫 표본 A/B/C 는 Q458 로 지움(12-10) — 같은 크기의 지금 나무로
TREES = [(-3534, -16629), (-2195, -20885), (0, -16000), (2509, -23869), (3950, -18585), (-4537, -28643), (-1152, -32980), (2615, -29886), (8098, -35077), (-9193, -36871), (1379, -39476), (6729, -25114)]

# ─── 카메라(사양 ②) — 이름, X, Y, Z 전, Z 뒤, Yaw, Pitch, 시각, FOV ───
SHOTS = []
for kind, z0, z1, pitch, r in (("hall", 4670, 4970, 0, 20.0), ("mezz", 5370, 5370, -5, 20.0), ("terr", 6070, 6070, -10, 18.6)):
    for a in (175, 215, 255, 330, 30):
        SHOTS.append((f"mock_{kind}_{a:03d}", r * 100 * math.cos(math.radians(a)), r * 100 * math.sin(math.radians(a)), z0, z1, a, pitch, 0.45, 75.0))
SHOTS.append(("mock_hall_255_sunset", 2000 * math.cos(math.radians(255)), 2000 * math.sin(math.radians(255)), 4670, 4970, 255, 0, 0.795, 75.0))
EXTERIOR = ("mock_exterior", -57341, -40150, 12000, 12000, 35, -8, 0.45, 60.0)
HIDE_R = 2600.0          # 창 촬영 때 숨길 지금 탑(탑 축에서 26 m 안의 탑 액터 — 바깥 전경에는 보인다)


def log(msg):
    unreal.log(f"tower_mock: {msg}")


eal = unreal.EditorAssetLibrary
mel = unreal.MaterialEditingLibrary
subsys = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def editor_world():
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def load_all():
    unreal.EditorLoadingAndSavingUtils.load_map(MAP_PATH)
    wpbl = unreal.WorldPartitionBlueprintLibrary
    d = wpbl.get_actor_descs()
    wpbl.load_actors([x.guid for x in (d[1] if isinstance(d, tuple) else d)])


def ground(world, x, y):
    hits = unreal.SystemLibrary.line_trace_multi(world, unreal.Vector(x, y, 60000), unreal.Vector(x, y, -60000), unreal.TraceTypeQuery.ECC_VISIBILITY, True, [], unreal.DrawDebugTrace.NONE, True)
    for h in hits or []:
        t = h.to_tuple()
        if t[9] and "Landscape" in t[9].get_class().get_name():
            return t[4].z
    return None


def bearing(x, y):
    return math.degrees(math.atan2(y, x)) % 360.0


def carve_weight(a):
    c = CARVE
    return max(0.0, min(1.0, (a - c["a0"]) / c["blend"])) * max(0.0, min(1.0, (c["a1"] - a) / c["blend"]))


def max_cut_m(r):
    c = CARVE
    if r <= c["cut_full_r"]:
        return c["cut_full"]
    return c["cut_full"] * max(0.0, (c["cut_zero_r"] - r) / (c["cut_zero_r"] - c["cut_full_r"]))


def carved_z(x, y, z):
    """그 자리 지금 높이 z(cm) → 깎은 높이(cm) — 재질 식과 같다"""
    r = math.hypot(x, y) / 100.0
    w = carve_weight(bearing(x, y))
    if w <= 0 or r <= CARVE["r0"]:
        return z
    target = (CARVE["h0"] - CARVE["slope"] * (r - CARVE["r0"])) * 100.0
    floor = z - max_cut_m(r) * 100.0
    new = min(z, max(target, floor))
    return z + (new - z) * w


# ─── 렌더 타깃 깎기 ───
def _e(m, cls, x=0, y=0):
    return mel.create_material_expression(m, cls, x, y)


def _c(m, v):
    n = _e(m, unreal.MaterialExpressionConstant)
    n.set_editor_property("r", float(v))
    return n


def _op(m, cls, a, b, a_out="", b_out=""):
    n = _e(m, cls)
    mel.connect_material_expressions(a, a_out, n, "A")
    mel.connect_material_expressions(b, b_out, n, "B")
    return n


def _one(m, cls, a, pin=""):
    n = _e(m, cls)
    mel.connect_material_expressions(a, "", n, pin)
    return n


def _sat(m, a):
    return _one(m, unreal.MaterialExpressionSaturate, a)


def _mask(m, src, ch):
    n = _e(m, unreal.MaterialExpressionComponentMask)
    for c in "rgba":
        n.set_editor_property(c, c == ch)
    mel.connect_material_expressions(src, "", n, "")
    return n


def make_carve_material(rt_src, size, lt):
    """그린 픽셀 = 깎은 16 비트 높이 값. lt = (원점 X, 원점 Y, 원점 Z, 배율 X, 배율 Y, 배율 Z)"""
    path = "/Game/__MockTemp/M_MockCarve"     # 메모리에만(저장하지 않는다)
    m = unreal.find_object(None, f"{path}.M_MockCarve")
    if m is None:
        m = unreal.AssetToolsHelpers.get_asset_tools().create_asset("M_MockCarve", "/Game/__MockTemp", unreal.Material, unreal.MaterialFactoryNew())
    else:
        mel.delete_all_material_expressions(m)
    if m is None:
        m = unreal.load_asset(path)
        mel.delete_all_material_expressions(m)
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    M = unreal.MaterialExpressionMultiply
    A = unreal.MaterialExpressionAdd
    S = unreal.MaterialExpressionSubtract
    D = unreal.MaterialExpressionDivide
    uv = _e(m, unreal.MaterialExpressionTextureCoordinate)
    tex = _e(m, unreal.MaterialExpressionTextureSampleParameter2D)
    tex.set_editor_property("parameter_name", "Src")
    tex.set_editor_property("texture", rt_src)
    tex.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_COLOR)   # 렌더 타깃은 「Color」(Linear Color 는 컴파일 실패 → 기본 재질 → 0)
    mel.connect_material_expressions(uv, "", tex, "UVs")
    # RG 인코딩(엔진 내보내기 · 들이기와 같은 규칙): 값 = R·255·256 + G·255 — 모두 0 ~ 1 이라 파이썬으로 읽어 검사할 수 있다
    F = unreal.MaterialExpressionFloor
    hi = _one(m, F, _op(m, A, _op(m, M, _mask(m, tex, "r"), _c(m, 255.0)), _c(m, 0.5)))
    lo = _one(m, F, _op(m, A, _op(m, M, _mask(m, tex, "g"), _c(m, 255.0)), _c(m, 0.5)))
    cur = _op(m, A, _op(m, M, hi, _c(m, 256.0)), lo)
    ox, oy, oz, sx, sy, sz = lt
    px = _op(m, S, _op(m, M, _mask(m, uv, "r"), _c(m, size[0])), _c(m, 0.5))
    py = _op(m, S, _op(m, M, _mask(m, uv, "g"), _c(m, size[1])), _c(m, 0.5))
    wx = _op(m, A, _c(m, ox), _op(m, M, px, _c(m, sx)))
    wy = _op(m, A, _c(m, oy), _op(m, M, py, _c(m, sy)))
    r = _op(m, D, _one(m, unreal.MaterialExpressionSquareRoot, _op(m, A, _op(m, M, wx, wx), _op(m, M, wy, wy))), _c(m, 100.0))
    at = _e(m, unreal.MaterialExpressionArctangent2)
    mel.connect_material_expressions(wy, "", at, "Y")
    mel.connect_material_expressions(wx, "", at, "X")
    deg = _op(m, unreal.MaterialExpressionFmod, _op(m, A, _op(m, M, at, _c(m, 57.29577951)), _c(m, 360.0)), _c(m, 360.0))
    c = CARVE
    w = _op(m, M, _sat(m, _op(m, D, _op(m, S, deg, _c(m, c["a0"])), _c(m, c["blend"]))), _sat(m, _op(m, D, _op(m, S, _c(m, c["a1"]), deg), _c(m, c["blend"]))))
    rmask = _sat(m, _op(m, M, _op(m, S, r, _c(m, c["r0"])), _c(m, 1000.0)))   # r0 안은 0
    w = _op(m, M, w, rmask)
    # 높이(cm) ↔ 값: z = oz + (v − 32768) · sz / 128
    cur_cm = _op(m, A, _c(m, oz), _op(m, M, _op(m, S, cur, _c(m, 32768.0)), _c(m, sz / 128.0)))
    target_cm = _op(m, M, _op(m, S, _c(m, c["h0"]), _op(m, M, _c(m, c["slope"]), _op(m, S, r, _c(m, c["r0"])))), _c(m, 100.0))
    cut_frac = _sat(m, _op(m, D, _op(m, S, _c(m, c["cut_zero_r"]), r), _c(m, c["cut_zero_r"] - c["cut_full_r"])))
    floor_cm = _op(m, S, cur_cm, _op(m, M, cut_frac, _c(m, c["cut_full"] * 100.0)))
    new_cm = _op(m, unreal.MaterialExpressionMin, cur_cm, _op(m, unreal.MaterialExpressionMax, target_cm, floor_cm))
    lerp = _e(m, unreal.MaterialExpressionLinearInterpolate)
    mel.connect_material_expressions(cur_cm, "", lerp, "A")
    mel.connect_material_expressions(new_cm, "", lerp, "B")
    mel.connect_material_expressions(w, "", lerp, "Alpha")
    out_v = _one(m, F, _op(m, A, _op(m, A, _op(m, M, _op(m, S, lerp, _c(m, oz)), _c(m, 128.0 / sz)), _c(m, 32768.0)), _c(m, 0.5)))
    out_hi = _one(m, F, _op(m, D, out_v, _c(m, 256.0)))
    out_lo = _op(m, S, out_v, _op(m, M, out_hi, _c(m, 256.0)))
    rg = _e(m, unreal.MaterialExpressionAppendVector)
    mel.connect_material_expressions(_op(m, D, out_hi, _c(m, 255.0)), "", rg, "A")
    mel.connect_material_expressions(_op(m, D, out_lo, _c(m, 255.0)), "", rg, "B")
    rgb = _e(m, unreal.MaterialExpressionAppendVector)
    mel.connect_material_expressions(rg, "", rgb, "A")
    mel.connect_material_expressions(_c(m, 0.0), "", rgb, "B")
    mel.connect_material_property(rgb, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    mel.recompile_material(m)
    return m


def landscape_actor():
    ls = [a for a in subsys.get_all_level_actors() if a and isinstance(a, unreal.Landscape)]
    return ls[0] if ls else None


def make_rt(world, w, h):
    # 필터를 바꾸지 않는다: 바꾸면 「126 MB 렌더 타깃 — 계속할까요?」 창이 뜨고 무인 모드는 「아니오」 → 빈 타깃(첫 시도에 높이가 모두 0).
    # 재질은 픽셀 가운데를 읽으므로 이중 선형이어도 값이 그대로다.
    return unreal.RenderingLibrary.create_render_target2d(world, w, h, unreal.TextureRenderTargetFormat.RTF_RGBA32F, unreal.LinearColor(0, 0, 0, 1), False)


CS = {}   # 깎기 단계 상태(틱 사이에 나눠 한다 — 내보내기 재질 · 깎기 재질 셰이더가 비동기로 컴파일된다)
W_RT, H_RT = 2033, 4065


def _read(world, rt, x, y):
    lt = CS["lt"]
    px, py = round((x - lt[0]) / lt[3]), round((y - lt[1]) / lt[4])
    c = unreal.RenderingLibrary.read_render_target_raw_pixel(world, rt, px, py)
    v = round(c.r * 255) * 256 + round(c.g * 255)
    return lt[2] + (v - 32768.0) * lt[5] / 128.0


def carve_export(world):
    """한 번 내보내고 탑 앞 높이를 돌려준다(셰이더가 아직이면 0 → -25600)"""
    if not CS:
        land = landscape_actor()
        t = land.get_actor_transform()
        CS.update(land=land, lt=(t.translation.x, t.translation.y, t.translation.z, t.scale3d.x, t.scale3d.y, t.scale3d.z),
                  src=make_rt(world, W_RT, H_RT), dst=make_rt(world, W_RT, H_RT))
    CS["land"].landscape_export_heightmap_to_render_target(CS["src"], True, True)
    z = _read(world, CS["src"], -2500, 0)
    log(f"내보낸 탑 앞 높이 {z:.0f} cm(선 추적 {ground(world, -2500, 0)})")
    return z


def carve_material(world):
    CS["mat"] = make_carve_material(CS["src"], (W_RT, H_RT), CS["lt"])


def carve_draw(world):
    unreal.RenderingLibrary.draw_material_to_render_target(world, CS["dst"], CS["mat"])
    return _read(world, CS["dst"], 40000, 20000), _read(world, CS["src"], 40000, 20000)


def carve_import(world, check_points):
    for x, y in check_points:
        before, after = _read(world, CS["src"], x, y), _read(world, CS["dst"], x, y)
        log(f"검사 방위 {bearing(x, y):.0f} r {math.hypot(x, y) / 100:.0f} m: 지금 {before:.0f} · 깎은 {after:.0f} · 식 {carved_z(x, y, before):.0f}")
    if not CS["land"].landscape_import_heightmap_from_render_target(CS["dst"], True, 0):
        raise RuntimeError("높이 맵 들이기 실패")
    log("깎기 들임")


def lower_floaters(world):
    """깎은 곳 위에 뜬 폴리지 · 소품을 같은 식으로 내린다(탑 26 m 안 · 탑 액터는 그대로)"""
    moved_i = moved_a = 0
    for a in subsys.get_all_level_actors():
        if not a:
            continue
        if a.get_class().get_name() == "InstancedFoliageActor":
            for comp in a.get_components_by_class(unreal.InstancedStaticMeshComponent):
                o, e, _ = unreal.SystemLibrary.get_component_bounds(comp)
                if math.hypot(o.x, o.y) - math.hypot(e.x, e.y) > CARVE["cut_zero_r"] * 100:
                    continue
                n = comp.get_instance_count()
                for i in range(n):
                    tr = comp.get_instance_transform(i, True)
                    p = tr.translation
                    nz = carved_z(p.x, p.y, p.z)
                    if nz < p.z - 5:
                        tr.translation = unreal.Vector(p.x, p.y, nz)
                        comp.update_instance_transform(i, tr, True, False, True)
                        moved_i += 1
            continue
        if isinstance(a, (unreal.Landscape, unreal.LandscapeProxy)) or a.get_class().get_name().startswith(("Grim", "WorldSettings", "Sky", "Directional", "Exponential", "PostProcess")):
            continue
        p = a.get_actor_location()
        if math.hypot(p.x, p.y) < HIDE_R or math.hypot(p.x, p.y) > CARVE["cut_zero_r"] * 100:
            continue
        _, ext = a.get_actor_bounds(False)
        if max(ext.x, ext.y) > 1500:
            continue
        nz = carved_z(p.x, p.y, p.z)
        if nz < p.z - 5:
            a.set_actor_location(unreal.Vector(p.x, p.y, nz), False, True)
            moved_a += 1
    log(f"내림 폴리지 {moved_i} · 액터 {moved_a}")


def falls_spot(world):
    """사양 자리(248°, 400 → 418 m)에 절벽이 없으면 240 ~ 256° · 200 ~ 420 m 에서 바다 쪽으로 가장 가파른 곳"""
    best = None
    for b in [FALLS_BEARING + d for d in (-8, -4, 0, 4, 8)]:
        prof = []
        for r in range(200, 425, 5):
            x, y = r * 100 * math.cos(math.radians(b)), r * 100 * math.sin(math.radians(b))
            prof.append((r, x, y, ground(world, x, y)))
        for (r1, x1, y1, z1), (r2, x2, y2, z2) in zip(prof, prof[3:]):
            if z1 is None or z2 is None or z2 > 200 or z1 < 400:
                continue
            drop = z1 - z2
            if best is None or drop > best[0]:
                best = (drop, (x1, y1, z1), (x2, y2, max(z2, 0.0)), b, r1)
    return best


def place_mock(world):
    placed = []
    stone = unreal.load_asset(STONE)
    bb = stone.get_bounding_box()
    for name, x, y, h, dia, yaw in STACKS:
        sxy = dia * 100 / max(bb.max.x - bb.min.x, bb.max.y - bb.min.y)
        sz = (h + 3) * 100 / (bb.max.z - bb.min.z)
        a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, -300 - bb.min.z * sz), unreal.Rotator(0, 0, yaw))
        a.static_mesh_component.set_static_mesh(stone)
        a.set_actor_scale3d(unreal.Vector(sxy, sxy * 0.9, sz))
        a.set_actor_label(name)
        placed.append(name)
    spot = falls_spot(world)
    if spot:
        drop, top, bottom, b, r1 = spot
        wf = unreal.load_asset(WATERFALL)
        wb = wf.get_bounding_box()
        h = max(top[2] - bottom[2], 300.0)
        s = h / (wb.max.z - wb.min.z)
        # 메시: +Z 위, 아래쪽이 −Y 로 나간다 → −Y 가 바다(방위 b) 쪽이 되게 돌린다
        yaw = b + 90.0
        a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(top[0], top[1], bottom[2] - wb.min.z * s), unreal.Rotator(0, 0, yaw))
        a.static_mesh_component.set_static_mesh(wf)
        a.set_actor_scale3d(unreal.Vector(7.0 * 100 / (wb.max.x - wb.min.x), s, s))
        a.set_actor_label("Mock_Falls")
        placed.append(f"Mock_Falls(방위 {b:.0f}° r {r1} m, 높이 {h / 100:.1f} m)")
        foam = unreal.load_asset(FOAM)
        if foam:
            e = subsys.spawn_actor_from_class(unreal.Emitter, unreal.Vector(bottom[0], bottom[1], bottom[2] + 50), unreal.Rotator(0, 0, yaw))
            e.get_editor_property("particle_system_component").set_template(foam)
            e.set_actor_label("Mock_Falls_Foam")
        log(f"폭포: 사양 자리(248° 400 m) 땅 높이가 바다 높이라 가장 가파른 곳 — {placed[-1]}, 위 {top[2]:.0f} · 아래 {bottom[2]:.0f}")
    else:
        log("폭포: 가파른 곳 못 찾음 — 빼고 찍는다")
    rng = random.Random(20261201)
    for k, (x, y) in enumerate(TREES):
        z = ground(world, x, y)
        if z is None:
            continue
        mesh = unreal.load_asset(rng.choice(OAKS))
        a = subsys.spawn_actor_from_class(unreal.StaticMeshActor, unreal.Vector(x, y, z - 15), unreal.Rotator(0, 0, rng.uniform(0, 360)))
        a.static_mesh_component.set_static_mesh(mesh)
        s = rng.uniform(0.85, 1.2)
        a.set_actor_scale3d(unreal.Vector(s, s, s))
        a.set_actor_label(f"Mock_Tree_{k + 1:02d}")
    placed.append(f"Mock_Tree × {len(TREES)}")
    log("놓음: " + ", ".join(placed))
    return placed


def tower_actors():
    out = []
    for a in subsys.get_all_level_actors():
        if not a:
            continue
        tags = {str(t) for t in a.tags}
        folder = str(a.get_folder_path())
        if not (tags & {"Tower2", "TowerArt", "TowerGreybox"} or folder.startswith(("Tower2", "TowerSite", "TowerArt"))):
            continue
        p = a.get_actor_location()
        if math.hypot(p.x, p.y) < HIDE_R:
            out.append(a)
    return out


# ═════ shoot 모드 — 에디터(창)에서 틱마다 한 걸음 ═════
import time  # noqa: E402

STATE = {"step": "warm", "t": time.time(), "i": 0, "phase": "before", "task": None, "log": [], "hidden": [], "labels": [], "cam": None}
ONLY = [s for s in os.environ.get("GRIM_MOCK_ONLY", "").split(",") if s]     # 다시 찍을 이름만(빈 값 = 모두)
WARM_S, MOVE_S, AFTER_EDIT_S, TIMEOUT_S = 60.0, 5.0, 75.0, 90.0


def sky_time(tod):
    for a in subsys.get_all_level_actors():
        if a and a.get_class().get_name().startswith("GrimSky"):
            a.set_editor_property("preview_time_of_day", tod)    # 바꾸면 OnConstruction 이 ApplyTimeOfDay 를 부른다


def set_tower_hidden(hide):
    for a in STATE["hidden"]:
        a.set_is_temporarily_hidden_in_editor(hide)
    for a in STATE["labels"]:          # 개발 표시 글씨는 늘 숨긴다(첫 판 바깥 전경에 보였다)
        a.set_is_temporarily_hidden_in_editor(True)


def shot_list(phase):
    out = [s for s in [EXTERIOR] + SHOTS if not ONLY or s[0] in ONLY]
    return [(n, x, y, (z0 if phase == "before" else z1), yaw, pitch, tod, fov) for n, x, y, z0, z1, yaw, pitch, tod, fov in out]


def start_shot(world):
    shots = shot_list(STATE["phase"])
    n, x, y, z, yaw, pitch, tod, fov = shots[STATE["i"]]
    set_tower_hidden(n != "mock_exterior")
    sky_time(tod)
    loc, rot = unreal.Vector(x, y, z), unreal.Rotator(0, pitch, yaw)
    unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).set_level_viewport_camera_info(loc, rot)
    cam = STATE["cam"]
    cam.set_actor_location_and_rotation(loc, rot, False, True)
    cam.camera_component.set_editor_property("field_of_view", fov)
    return n


def tick(dt):
    # 다시 들어오지 않게: 재질 만들기 · 높이 맵 들이기가 슬레이트 틱을 돌려 이 콜백이 겹쳐 불렸다(3판 — 재질을 두 번 만들다 None)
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


def finish(msg):
    STATE["finished"] = True
    unreal.unregister_slate_post_tick_callback(STATE["handle"])
    STATE["log"].append(msg)
    with open(os.path.join(OUT, "DONE"), "w", encoding="utf-8") as f:
        json.dump(STATE["log"], f, ensure_ascii=False, indent=1)
    log(f"끝: {msg}")


def _tick():
    world = editor_world()
    now = time.time()
    st = STATE["step"]
    if st == "warm":
        if now - STATE["t"] > WARM_S:
            STATE["step"], STATE["t"] = "move", now
            STATE["name"] = start_shot(world)
    elif st == "move":
        if now - STATE["t"] > MOVE_S:
            path = os.path.join(OUT, f"{STATE['name']}_{STATE['phase']}.png")
            STATE["task"] = unreal.AutomationLibrary.take_high_res_screenshot(1600, 900, path, STATE["cam"], False, False, unreal.ComparisonTolerance.LOW, "", 0.0, True)
            STATE["step"], STATE["t"] = "wait", now
    elif st == "wait":
        task = STATE["task"]
        done = task is None or not task.is_valid_task() or task.is_task_done()
        if done or now - STATE["t"] > TIMEOUT_S:
            STATE["log"].append(f"{STATE['name']}_{STATE['phase']}: {'찍음' if done else '시간 넘김'}")
            STATE["i"] += 1
            if STATE["i"] < len(shot_list(STATE["phase"])):
                STATE["step"], STATE["t"] = "move", now
                STATE["name"] = start_shot(world)
            elif STATE["phase"] == "before":
                STATE["step"] = "edit"
            else:
                finish("다 찍음")
    elif st == "edit":
        set_tower_hidden(False)
        STATE["tries"] = 0
        STATE["step"], STATE["t"] = "c_export", now - 100
    elif st == "c_export":
        if now - STATE["t"] > 8.0:
            z = carve_export(world)
            STATE["tries"] += 1
            if abs(z - 4500) < 300:
                carve_material(world)
                STATE["step"], STATE["t"] = "c_draw", now
            elif STATE["tries"] >= 6:
                STATE["log"].append(f"깎기 못 함: 내보낸 높이가 {z:.0f} cm(여섯 번)")
                STATE["step"] = "place"
            else:
                STATE["t"] = now
    elif st == "c_draw":
        if now - STATE["t"] > 15.0:
            far_new, far_old = carve_draw(world)
            STATE["tries"] += 1
            if abs(far_new - far_old) < 5:
                carve_import(world, [(r * 100 * math.cos(math.radians(b)), r * 100 * math.sin(math.radians(b))) for b, r in ((200, 40), (200, 60), (200, 100), (200, 150), (255, 70), (140, 60), (300, 80))])
                STATE["log"].append("깎기 됨")
                try:
                    lower_floaters(world)
                    STATE["log"].append("뜬 폴리지 · 소품 내림")
                except Exception as ex:   # noqa: BLE001
                    STATE["log"].append(f"내리기 못 함: {ex}")
                    log(f"내리기 못 함: {ex}")
                STATE["step"] = "place"
            elif STATE["tries"] >= 12:
                STATE["log"].append(f"깎기 못 함: 깎기 재질 결과가 이상(먼 곳 {far_old:.0f} → {far_new:.0f})")
                STATE["step"] = "place"
            else:
                log(f"깎기 재질 아직(먼 곳 {far_old:.0f} → {far_new:.0f}) — 다시")
                STATE["t"] = now
    elif st == "place":
        STATE["log"] += place_mock(world)
        # 랜드스케이프 풀(절차 풀)은 높이를 바꾸면 비동기로 다시 만든다 — 캐시를 비우고 기다린다(6판: 깎은 비탈이 맨땅처럼)
        unreal.SystemLibrary.execute_console_command(world, "grass.FlushCache")
        STATE["phase"], STATE["i"], STATE["step"], STATE["t"] = "after", 0, "settle", now
    elif st == "settle":
        if now - STATE["t"] > AFTER_EDIT_S:
            STATE["step"], STATE["t"] = "move", now
            STATE["name"] = start_shot(world)


if MODE == "shoot":
    # -ExecutePythonScript 는 스크립트가 끝나면 에디터를 닫는다(QUIT_EDITOR) — 틱 콜백이 다 찍을 때까지 살려 둔다. 끝은 부른 쪽이 PID 로 끈다(저장 창 없이)
    unreal.EditorPythonScripting.set_keep_python_script_alive(True)
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        os.remove(os.path.join(OUT, f))
    load_all()
    world = editor_world()
    # 에디터에는 HLOD 가 없어 먼 나무가 컬 거리에서 사라진다 — 바깥 전경용으로 그림 거리를 늘린다
    for cmd in ("r.HighResScreenshotDelay 40", "Grim.DevLabels 0", "r.ScreenPercentage 100", "r.ViewDistanceScale 4", "foliage.LODDistanceScale 4"):
        unreal.SystemLibrary.execute_console_command(world, cmd)
    try:
        unreal.get_default_object(unreal.load_class(None, "/Script/UnrealEd.EditorPerformanceSettings")).set_editor_property("throttle_cpu_when_not_foreground", False)
    except Exception as ex:   # noqa: BLE001
        log(f"배경 느리게 끄기 못 함: {ex}")
    STATE["hidden"] = tower_actors()
    # 늘 숨길 것: 개발 표시 글씨 + 게임에서 숨긴 액터(막는 상자 · 그레이박스 — 에디터에서만 보인다, 2판 대홀 215° 위 상자)
    STATE["labels"] = [a for a in subsys.get_all_level_actors() if a and (a.get_class().get_name() == "GrimDevLabel" or a.get_editor_property("hidden"))]
    cam = subsys.spawn_actor_from_class(unreal.CameraActor, unreal.Vector(0, 0, 10000), unreal.Rotator(0, 0, 0))
    cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
    cam.camera_component.set_editor_property("aspect_ratio", 16.0 / 9.0)
    STATE["cam"] = cam
    log(f"숨길 지금 탑 {len(STATE['hidden'])} · 개발 글씨 {len(STATE['labels'])}, 찍을 것 {len(shot_list('before'))} × 2")
    STATE["handle"] = unreal.register_slate_post_tick_callback(tick)
