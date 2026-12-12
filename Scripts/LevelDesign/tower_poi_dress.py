# 탑 문턱 흥미지점 꾸밈(16차~, docs/dev/tower-poi.md「꾸밈」) — tower_poi_place.py 가 놀이 사물을 놓은 뒤 부른다: tower_poi_dress.run(globals()).
# 컨셉 · 놀이 · 자리는 그대로, 둘레 지형만 그 자리답게 다듬는다(중형 — 들르는 곳 1~5분):
#   땅 높낮이 · 비탈(바위 · 둔덕 메시 — 랜드스케이프 올리기 C++ 는 없다), 다가오는 길 · 문턱(밟힌 흙 데칼 · 디딤돌 · 문턱 바위),
#   둘레(나무 · 덤불 · 풀 · 꽃), 재질 섞기(땅 패치 데칼 — tower_poi_assets.py), 쉬는 자리, 곳 사이 작은 발견(D01 · D16 · D29) · 다음 곳 길잡이(자연 단서).
# 되풀이 소품은 폴리지 인스턴스(FT_TowerPoi_* — HISM, 드로 콜은 타입 × 셀 하나)로, 놀이 · 한 번 놓는 덩어리만 액터로.
# 다시 돌리면 tower_poi_place.py 가 FT_TowerPoi_* 인스턴스 · 태그 TowerPoi 액터를 모두 걷고 같은 시드로 다시 놓는다.
import math
import random

import unreal

FOL_DIR = "/Game/Grimoire/LevelDesign/TowerPoi/Foliage"
MAT_DIR = "/Game/Grimoire/Environment/Materials"
K2 = "/Game/Grimoire/Environment/Tower2/{0}/StaticMeshes/{0}"
BIG = {"OakMid", "OakSmall", "Blossom", "RockL", "RockC1", "RockC2", "Boulder", "Trunk", "Ley"}
DECAL_ORDER = {"Dirt": 0, "Path": 1, "Trail": 1, "Gravel": 2, "Moss": 3, "Ash": 4}


def run(g):
    rng = random.Random(20261212)
    local, ground_at, stamp, check, prop, kit, mesh_fit = g["local"], g["ground_at"], g["stamp"], g["check"], g["prop"], g["kit"], g["mesh_fit"]
    POIS, report, actors, DRY, log, m2w = g["POIS"], g["report"], g["actors"], g["DRY"], g["log"], g["m2w"]
    world = g["world"]
    foliage = {}
    bounds = {}
    counts = {}

    def count(poi, kind, n=1):
        c = counts.setdefault(poi["Name"], {})
        c[kind] = c.get(kind, 0) + n

    def ft_mesh_size(name):
        """폴리지 타입 메시 바닥 크기(가로 큰 쪽, 높이 — cm)"""
        if name not in bounds:
            ft = unreal.load_asset(f"{FOL_DIR}/FT_TowerPoi_{name}")
            mesh = ft.get_editor_property("mesh") if ft else None
            if mesh is None:
                bounds[name] = None
            else:
                e = mesh.get_bounds().box_extent
                bounds[name] = (2 * max(e.x, e.y, 1.0), 2 * max(e.z, 1.0))
        return bounds[name]

    def fol(poi, name, lx, ly, size_m=None, height_m=None, scale=None, yaw=None, sink_m=0.03, z_off_m=0.0, pitch=0.0, roll=0.0):
        """폴리지 인스턴스 하나 — size_m(가로) · height_m(높이) · scale(수 또는 (x, y, z)) 중 하나로 크기"""
        x, y = local(poi, lx, ly)
        gz = ground_at(x, y)
        if gz is None:
            return
        if name in BIG:            # 막는 큰 것만 — 튜토리얼 표지 · 가르침 띠 · 길 가장자리 검사(풀 · 돌멩이는 길 위에 있어도 된다)
            check(f"{poi['Name']}/{name}", x, y, 80)
        if scale is None:
            sz = ft_mesh_size(name)
            if sz is None:
                return
            s = (height_m * 100.0 / sz[1]) if height_m else (size_m * 100.0 / sz[0])
            scale = (s, s, s)
        elif not isinstance(scale, tuple):
            scale = (scale, scale, scale)
        foliage.setdefault(name, []).append(unreal.Transform(
            unreal.Vector(x, y, gz + (z_off_m - sink_m) * 100.0),
            unreal.Rotator(roll=roll, pitch=pitch, yaw=rng.uniform(0, 360) if yaw is None else yaw),
            unreal.Vector(*scale)))
        count(poi, "foliage")

    def decal(poi, kind, lx, ly, length_m, width_m, yaw=None, label=None):
        """땅 패치 데칼 — 위에서 아래로 비춘다. 두께 ±40 cm(선돌 · 덤불 아랫단까지만 물든다)"""
        x, y = local(poi, lx, ly)
        gz = ground_at(x, y)
        if gz is None or DRY:
            return None
        variant = rng.choice("ABC")
        mat = unreal.load_asset(f"{MAT_DIR}/MI_GrimEnv_Ground{kind}_{variant}")
        if mat is None:
            log(f"경고: 데칼 재질 없음 {kind}")
            return None
        a = actors.spawn_actor_from_class(unreal.DecalActor, unreal.Vector(x, y, gz), unreal.Rotator(roll=0, pitch=-90, yaw=rng.uniform(0, 360) if yaw is None else yaw))
        c = a.get_editor_property("decal")
        c.set_decal_material(mat)
        c.set_editor_property("decal_size", unreal.Vector(40.0, width_m * 50.0, length_m * 50.0))
        c.set_editor_property("sort_order", DECAL_ORDER[kind])
        count(poi, "decal")
        return stamp(a, poi, label or f"Ground{kind}_{counts[poi['Name']]['decal']}", "/Dress")

    def trail(poi, pts, kind="Path", step=3.6, width=(1.6, 2.2)):
        """밟힌 길 — 점들(흥미지점 지역 m)을 따라 길쭉한 데칼을 잇는다(약간 엇갈리게)"""
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            d = math.hypot(bx - ax, by - ay)
            yaw_w = math.degrees(math.atan2(bx - ax, by - ay))      # 월드 X = 북(ly), Y = 동(lx)
            n = max(1, int(d / step))
            for k in range(n):
                t = (k + 0.5) / n
                jx, jy = rng.uniform(-0.3, 0.3), rng.uniform(-0.3, 0.3)
                decal(poi, kind, ax + (bx - ax) * t + jx, ay + (by - ay) * t + jy, step * 1.45, rng.uniform(*width), yaw=yaw_w + rng.uniform(-12, 12))

    def stepping(poi, a, b, gap=1.25):
        """디딤돌(납작한 돌 판) — a → b 를 지그재그로"""
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        ux, uy = (b[0] - a[0]) / d, (b[1] - a[1]) / d
        for k in range(int(d / gap) + 1):
            side = 0.28 * (1 if k % 2 else -1)
            px, py = a[0] + ux * k * gap - uy * side, a[1] + uy * k * gap + ux * side
            w = rng.uniform(0.62, 0.8)
            fol(poi, "Slab", px, py, scale=_slab_scale(w), yaw=rng.uniform(0, 360), sink_m=0.02)

    def _slab_scale(w):
        sz = ft_mesh_size("Slab")
        if sz is None:
            return (1.0, 1.0, 0.2)
        s = w * 100.0 / sz[0]
        return (s, s * rng.uniform(0.8, 1.0), 0.12 * 100.0 / sz[1])      # 판 두께 12 cm(반은 묻힘)

    def ring_plants(poi, cx, cy, r, n, kinds, size=(0.7, 1.1), skip=None, jitter=0.6):
        for k in range(n):
            t = (k + rng.uniform(-0.35, 0.35)) * math.tau / n
            if skip and skip(t):
                continue
            rr = r + rng.uniform(-jitter, jitter)
            fol(poi, rng.choice(kinds), cx + rr * math.cos(t), cy + rr * math.sin(t), size_m=rng.uniform(*size))

    def scatter(poi, cx, cy, r_in, r_out, n, kinds, size=(0.3, 0.6), skip=None, **kw):
        for _ in range(n):
            t = rng.uniform(0, math.tau)
            if skip and skip(t):
                continue
            rr = math.sqrt(rng.uniform(r_in * r_in, r_out * r_out))
            fol(poi, rng.choice(kinds), cx + rr * math.cos(t), cy + rr * math.sin(t), size_m=rng.uniform(*size), **kw)

    def polar(r, deg, cx=0.0, cy=0.0):
        return cx + r * math.cos(math.radians(deg)), cy + r * math.sin(math.radians(deg))

    def ang_near(t, deg, width):
        return abs((math.degrees(t) - deg + 180) % 360 - 180) < width

    GRASS = ("Grass1", "Grass2", "Grass3")
    FLOWERS = ("Flower1", "Flower3", "Flower4")
    STONES = ("StoneS1", "StoneS3", "StoneS5")

    # ═════ 1. 꺼진 화로 제단 — 선돌 고리(반지름 9 m) 안 살짝 높인 돌테 단, 큰길 쪽 판석 길 · 문턱 바위, 먼 쪽 나무가 틀 ═════
    p = POIS["Poi_Yard_Brazier"]
    path_pt = (1020 - p["Center"]["X"], 503 - p["Center"]["Y"])          # 큰길의 돌담 끝(make_tour 10b) — 지역 (−40, 33)
    gate = polar(9.6, 160)                                                # 서쪽 틈(Stone_0 · Stone_5 사이, 상자가 보는 쪽)
    mid = ((path_pt[0] + gate[0]) / 2 + 2.0, (path_pt[1] + gate[1]) / 2 - 1.5)
    trail(p, [(path_pt[0] + 2.5, path_pt[1] - 2.0), mid, gate])
    stepping(p, polar(15.5, 156), polar(10.2, 160))
    # 문턱: 큰길 쪽 길머리 양옆 바위(다가오는 사람에게 「여기로」) — 길 가장자리에서 2 m 넘게
    for side in (-1, 1):
        dx, dy = gate[0] - path_pt[0], gate[1] - path_pt[1]
        dn = math.hypot(dx, dy)
        bx = path_pt[0] + dx / dn * 5.0 - dy / dn * 2.3 * side
        by = path_pt[1] + dy / dn * 5.0 + dx / dn * 2.3 * side
        fol(p, "RockC1" if side < 0 else "RockC2", bx, by, size_m=rng.uniform(1.3, 1.6), sink_m=0.15)
        ring_plants(p, bx, by, 1.1, 5, GRASS + ("Fern",), size=(0.6, 0.9))
    # 단: 선돌 안 반지름 6.6 m 낮은 돌테(드나드는 틈 셋 — 북 105° · 서 160° · 동 쪽 보이는 등잔 −13°)
    for k in range(30):
        t = k * 12.0 + rng.uniform(-3, 3)
        if any(abs((t - c + 180) % 360 - 180) < 13 for c in (105, 162, -13)):
            continue
        sx, sy = polar(6.6 + rng.uniform(-0.15, 0.15), t)
        fol(p, rng.choice(STONES), sx, sy, size_m=rng.uniform(0.45, 0.7), sink_m=0.12)
    # 단 바닥 — 밟힌 흙. 17b 까지는 고운 자갈(Gravel, 12.5 × 11.5 m)이었는데 데칼이 풀잎에도 찍혀 밝은 자갈 결이 풀을 서리 낀 듯
    # 하얗게 만들었다(그림 11 — 붙인 티 ✗). 돌무더기 야영 마당과 같은 흙(밟힌 풀로 읽힘)으로, 화로 · 돌기둥 둘레만
    decal(p, "Dirt", 0.0, 2.0, 7.5, 7.0, label="GroundPlatform")
    decal(p, "Ash", 0.0, 5.0, 2.0, 1.8, label="GroundBrazierAsh")
    decal(p, "Dirt", 0.0, -1.0, 3.6, 3.0, label="GroundPillar")
    # 선돌 발치: 이끼 · 들꽃 · 풀(틈 쪽은 비운다). 숨은 등잔(195°)을 가리는 선돌 바깥은 건드리지 않는다
    for k in range(6):
        a_deg = 195.0 + k * 60.0
        sx, sy = polar(9.0, a_deg)
        decal(p, "Moss", sx, sy, 2.6, 2.0)
        ring_plants(p, sx, sy, 1.3, 7, GRASS + FLOWERS, size=(0.5, 0.9), skip=lambda t, a=a_deg: ang_near(t, a + 180, 50))
        if not ang_near(math.radians(a_deg), 195, 5):
            fol(p, rng.choice(("Bush2", "Bush3", "Fern")), *polar(10.4, a_deg + rng.uniform(-8, 8)), size_m=rng.uniform(1.0, 1.4))
    # 틀: 다가오는 쪽(140°)의 반대편에 나무 셋 · 떨기나무 둘(등잔 셋 사이로 시선이 흐르게 — 앞은 비움)
    for deg, r, kind, h in ((-40, 17.0, "OakMid", 9.0), (5, 19.5, "OakMid", 10.5), (-75, 15.5, "OakSmall", 6.0)):
        fol(p, kind, *polar(r, deg), height_m=h, sink_m=0.2)
        scatter(p, *polar(r, deg), 1.0, 3.0, 8, GRASS + ("Fern", "Litter"), size=(0.6, 1.0))
    for deg, r in ((40, 13.5), (250, 14.0)):
        fol(p, "OakBush", *polar(r, deg), height_m=2.2, sink_m=0.1)
    # 마법 한 점: 먼 쪽 선돌 위에 떠 있는 룬 돌 둘(아트 방향 Fantasy — 떠 있는 돌)
    for deg, z in ((15, 3.6), (255, 4.2)):
        fol(p, "FloatRune", *polar(9.4, deg), scale=rng.uniform(1.3, 1.7), z_off_m=z, sink_m=0.0, pitch=rng.uniform(-14, 14), roll=rng.uniform(-10, 10))
    # 쉬는 자리: 북쪽 틈 밖 넓적 바위(앉을 높이 45 cm)
    fol(p, "RockL", *polar(13.0, 122), scale=None, size_m=1.5, sink_m=0.35)
    scatter(p, 0.0, 0.0, 10.5, 16.0, 26, GRASS, size=(0.6, 1.0), skip=lambda t: ang_near(t, 155, 20))
    scatter(p, 0.0, 0.0, 10.5, 15.0, 10, FLOWERS, size=(0.5, 0.8), skip=lambda t: ang_near(t, 155, 20))

    # ═════ 2. 길손의 돌무더기 — 야영 터: 밟힌 흙 마당 · 통나무 의자 · 장작더미, 그늘 나무 하나, 갈림길에 약초 밭 쪽 길잡이 ═════
    p = POIS["Poi_Yard_Cairn"]
    road = (1040 - p["Center"]["X"], 545 - p["Center"]["Y"])              # 큰길 점 (−35, −40)
    seg_b = (1015 - p["Center"]["X"], 625 - p["Center"]["Y"])             # (−60, 40)
    # 큰길에서 가장 가까운 점 → 모닥불 쪽
    t = max(0.0, min(1.0, ((0 - road[0]) * (seg_b[0] - road[0]) + (0 - road[1]) * (seg_b[1] - road[1])) / ((seg_b[0] - road[0]) ** 2 + (seg_b[1] - road[1]) ** 2)))
    near = (road[0] + (seg_b[0] - road[0]) * t, road[1] + (seg_b[1] - road[1]) * t)
    dn = math.hypot(near[0], near[1])
    start = (near[0] - near[0] / dn * 3.0, near[1] - near[1] / dn * 3.0)
    trail(p, [start, (start[0] * 0.5 - 1.0, start[1] * 0.5 - 1.5), (-1.5, -3.2)])
    decal(p, "Dirt", 1.5, -1.2, 9.0, 7.5, label="GroundCamp")
    decal(p, "Ash", 3.0, -2.0, 2.6, 2.4, label="GroundFireAsh")
    decal(p, "Gravel", 0.0, 0.0, 4.8, 4.4, label="GroundCairn")         # 12-12: 3.4 × 3.0 · (−0.3, 0.6) → 새 돌무더기(발치 지름 약 4 m) 밑동 가운데로
    log_seats = [("SM_Camp_LogSeat_0", 5.3, -1.1), ("SM_Camp_LogSeat_1", 3.3, -4.5)]
    for mesh, lx, ly in log_seats:
        yaw_w = math.degrees(math.atan2(3.0 - lx, -2.0 - ly)) + 90.0      # 긴 쪽이 모닥불을 비껴 — 앉으면 불을 본다(월드 X = 북)
        if kit(p, mesh, f"Seat_{mesh[-1]}", lx, ly, yaw_w, 1.0, sink=0.05):
            count(p, "actor")
    if kit(p, "SM_Tower2_Woodpile", "Woodpile", -3.9, -2.4, rng.uniform(0, 360), 0.9, sink=0.05):
        count(p, "actor")
    # 12-12 돌무더기 밑동(메인 「밑동이 풀에 묻히는 자리 — 흙 · 자갈 테, 밟힌 풀」): 밟혀 다져진 흙 테 + 발치에서 굴러 나온 돌멩이.
    # 들판 풀(GT_Dress_Meadow)은 데칼을 받아 흙빛 · 자갈빛으로 밟힌 풀처럼 물든다. 뒤 흥미지점 꾸밈이 그대로이게 난수 상태를 되돌린다.
    rng_state = rng.getstate()
    decal(p, "Dirt", 0.0, 0.0, 6.6, 6.2, label="GroundCairnDirt")
    for k in range(14):
        t = (k + rng.uniform(-0.4, 0.4)) * math.tau / 14
        rr = rng.uniform(2.0, 2.9)
        fol(p, rng.choice(STONES + ("Pebble1", "Pebble2")), rr * math.cos(t), rr * math.sin(t), size_m=rng.uniform(0.18, 0.42), sink_m=0.05)
    rng.setstate(rng_state)
    # 둘레: 그늘 나무 · 뒤 바위 · 풀 고리(큰길 쪽은 비움)
    toward_road = math.atan2(start[1], start[0])
    fol(p, "OakSmall", 7.0, 3.5, height_m=6.5, sink_m=0.2)
    fol(p, "OakMid", 10.5, -6.5, height_m=9.5, sink_m=0.2)
    fol(p, "RockC2", 2.4, 4.6, size_m=1.8, sink_m=0.2)
    fol(p, "Boulder", 6.2, 1.2, size_m=1.2, sink_m=0.2)
    ring_plants(p, 0.5, -0.5, 7.0, 34, GRASS + ("Fern",), size=(0.6, 1.1), skip=lambda tt: ang_near(tt, math.degrees(toward_road), 28), jitter=1.0)
    scatter(p, 0.5, -0.5, 6.0, 10.0, 12, FLOWERS, size=(0.5, 0.8), skip=lambda tt: ang_near(tt, math.degrees(toward_road), 28))
    scatter(p, 2.4, 4.6, 1.0, 2.4, 6, STONES + ("Pebble1", "Pebble2"), size=(0.25, 0.5))
    # 갈림길 길잡이(큰길 · 연못 둘레길이 갈리는 곳 → 서쪽 약초 밭): 작은 돌탑 + 보랏빛 마나꽃(약초 밭의 핀 덤불 색)
    sign = (seg_b[0] - 5.0, seg_b[1] - 2.0)      # 길 가장자리 2.1 m(16차 첫 놓기: (+3, −4) 는 길 안 −0.3 m)
    if kit(p, "SM_Tower2_Cairn", "SignHerbs", sign[0], sign[1], rng.uniform(0, 360), 0.55, sink=0.05):
        count(p, "actor")
    for k in range(5):
        fol(p, "Mana", sign[0] - 0.9 + rng.uniform(-0.5, 0.5), sign[1] + rng.uniform(-0.8, 0.8), size_m=rng.uniform(0.6, 0.9))
    ring_plants(p, sign[0], sign[1], 1.0, 5, GRASS, size=(0.5, 0.8))

    # ═════ 3. 빛가루 약초 밭 — 가꾼 밭(검은 흙 · 돌테), 둘레길에서 보이는 분홍 꽃나무 · 빛 꽃 길잡이, 디딤돌, 쓰러진 나무 의자 ═════
    p = POIS["Poi_PondEast_Herbs"]
    loop = (935 - p["Center"]["X"], 655 - p["Center"]["Y"])              # 둘레길 점 (10, 65)
    gap_deg = 3 * 360.0 / 14                                              # 둘레길 쪽 틈(77°)
    gap = polar(6.2, gap_deg)
    trail(p, [(loop[0] - 0.5, loop[1] - 3.5), ((loop[0] + gap[0]) / 2 + 1.5, (loop[1] + gap[1]) / 2), gap], kind="Trail", width=(1.4, 1.9))   # 17d: 비탈 흔적 — 마른 풀빛 · 옅게(풀잎 위 갈색 막 ✗)
    stepping(p, polar(13.5, gap_deg + 3), polar(6.4, gap_deg))
    decal(p, "Dirt", 0.0, 0.0, 9.6, 9.2, label="GroundBed")
    decal(p, "Dirt", 0.6, -0.4, 6.5, 6.0, label="GroundBed2")
    for deg in (20, 140, 215, 300):
        decal(p, "Moss", *polar(5.6, deg), 2.4, 1.8)
    # 길잡이(자연 단서): 밭 뒤(둘레길 반대쪽) 분홍 꽃나무 — 65 m 밖 둘레길에서 들판 노랑 · 흰 꽃 위로 보인다. 틈 곁 빛 꽃 무리
    fol(p, "Blossom", *polar(9.0, gap_deg + 180 + 15), height_m=7.5, sink_m=0.2)
    fol(p, "OakBush", *polar(8.6, gap_deg + 180 - 40), height_m=2.4, sink_m=0.1)
    fol(p, "OakBush", *polar(9.4, gap_deg + 130), height_m=2.0, sink_m=0.1)
    for side in (-1, 1):
        cx, cy = polar(7.3, gap_deg + 14 * side)
        for k in range(6):
            fol(p, "Mana", cx + rng.uniform(-0.7, 0.7), cy + rng.uniform(-0.7, 0.7), size_m=rng.uniform(0.7, 1.05))
    # 디딤돌 길 들머리(둘레길 곁) — 빛 꽃 · 작은 돌
    for k in range(5):
        fol(p, "Mana", loop[0] + rng.uniform(-1.6, 1.6) + 2.2, loop[1] - 5.0 + rng.uniform(-1.2, 1.2), size_m=rng.uniform(0.6, 0.9))
    fol(p, "StoneS3", loop[0] - 1.9, loop[1] - 5.4, size_m=0.7, sink_m=0.1)
    # 쉬는 자리: 밭 서쪽 쓰러진 나무(앉음)
    fol(p, "Trunk", *polar(8.6, gap_deg + 95), size_m=4.2, yaw=gap_deg + 5, sink_m=0.12)
    # 둘레: 돌테 바깥 풀 · 고사리 · 들꽃(틈 둘은 비움)
    ring_plants(p, 0.0, 0.0, 6.4, 30, GRASS + ("Fern",), size=(0.6, 1.0), skip=lambda tt: ang_near(tt, gap_deg, 16) or ang_near(tt, gap_deg + 180, 14))
    scatter(p, 0.0, 0.0, 7.0, 12.0, 22, GRASS + FLOWERS, size=(0.6, 1.0), skip=lambda tt: ang_near(tt, gap_deg, 18))
    if not DRY:
        a = prop(p, "D16_Butterflies", "Butterflies", *polar(3.0, gap_deg - 60))
        if a:
            count(p, "prop")

    # ═════ 4. 재칼로프 굴 — 비탈 둔덕 셋(한 덩이 메시)은 tower_poi_place 가 놓는다. 여기는 둘레: 굴 앞 밟힌 흙, 뒤 비탈 바위 · 마른 풀, 나무 하나 ═════
    p = POIS["Poi_Pond_Burrow"]
    du, dv = g["burrow_dir"]
    pu, pv = -dv, du
    for k, (off_side, off_back, s) in enumerate(g["BURROW_MOUNDS"]):
        lx, ly = pu * off_side - du * off_back, pv * off_side - dv * off_back
        decal(p, "Dirt", lx + du * 2.9 * s, ly + dv * 2.9 * s, 2.8 * s, 2.2 * s, yaw=math.degrees(math.atan2(du, dv)))
        # 둔덕 아랫단을 두르는 풀 · 마른 풀(굴 입 앞 ±35° 는 비움)
        for j in range(16):
            tt = (j + rng.uniform(-0.3, 0.3)) * math.tau / 16
            if math.cos(tt) > 0.82:
                continue
            a_ax, a_side = 2.05 * s * math.cos(tt), 1.5 * s * math.sin(tt)
            fol(p, rng.choice(GRASS + ("DryTuft", "DryTuft")), lx + du * a_ax + pu * a_side, ly + dv * a_ax + pv * a_side, size_m=rng.uniform(0.7, 1.2) * s)
        # 등에 마른 풀 몇(둔덕 겉 높이 — 메시 위에 서게 z_off)
        for j in range(3):
            a_ax, a_side = rng.uniform(-1.2, 0.6) * s, rng.uniform(-0.7, 0.7) * s
            hgt = 1.0 * s * max(0.0, 1.0 - (a_ax / (2.0 * s)) ** 2 - (a_side / (1.45 * s)) ** 2) ** 0.5
            fol(p, "DryTuft", lx + du * a_ax + pu * a_side, ly + dv * a_ax + pv * a_side, size_m=rng.uniform(0.4, 0.6) * s, z_off_m=hgt - 0.12, sink_m=0.0)
    # 뒤 비탈 바위 · 돌(굴이 언덕 비탈에 판 것으로 읽히게)
    for side, back, kind, sz in ((-2.0, 4.6, "RockC1", 2.2), (3.2, 5.2, "RockL", 1.8), (7.5, 3.8, "RockC2", 1.6), (-7.0, 3.6, "StoneS5", 0.9)):
        fol(p, kind, pu * side - du * back, pv * side - dv * back, size_m=sz, sink_m=0.25)
    scatter(p, -du * 4.0, -dv * 4.0, 0.0, 5.0, 10, STONES + ("Pebble1", "Pebble2"), size=(0.25, 0.55))
    scatter(p, 0.0, 0.0, 6.0, 12.0, 30, GRASS + ("DryTuft",), size=(0.6, 1.1), skip=lambda tt: ang_near(tt, math.degrees(math.atan2(dv, du)), 20))
    fol(p, "OakMid", pu * -9.0 - du * 7.0, pv * -9.0 - dv * 7.0, height_m=10.0, sink_m=0.2)
    fol(p, "OakBush", pu * 10.0 - du * 5.0, pv * 10.0 - dv * 5.0, height_m=2.4, sink_m=0.1)

    # ═════ 곳 사이 — 작은 발견 · 길잡이 · 쉬는 자리(D01 · D16 · D29, 흥미지점 놀이 동사와 겹치지 않는 것만) ═════
    T = {"Name": "Poi_Trail", "Center": {"X": 1000, "Y": 380}}         # 지역 = 맵 u, v − 탑
    def tl(u, v):
        return u - 1000.0, v - 380.0
    # 제단 → 돌무더기(큰길 곁): 바람솜꽃(D01 — 바람에 솜이 날림, 솜씨앗)
    for pid, u, v, lab in (("D01_WindCotton", 1047.0, 522.0, "Cotton_Yard"),
                           ("D29_FloatStone", 973.0, 634.5, "FloatStone_Loop"),     # 돌무더기 → 약초 밭(둘레길 남쪽 곁, 약초 밭 쪽)
                           ("D29_FloatStone", 884.0, 529.0, "FloatStone_Trail"),    # 약초 밭 → 굴(길 없는 들판 한가운데 — 마법 없는 30 초를 끊는다)
                           ("D16_Butterflies", 905.0, 575.0, "Butterflies_Trail")):
        if not DRY and prop(T, pid, lab, *tl(u, v)):
            count(T, "prop")
    # 약초 밭 → 굴: 길이 없다 — 옅게 밟힌 흙 자국 · 돌 무더기 길잡이(25 m 마다) · 쓰러진 나무 쉼터 · 레이 선돌(마법 길잡이)
    route = [tl(918.0, 584.0), tl(890.0, 560.0), tl(872.0, 500.0), tl(812.0, 476.0)]
    trail(T, route, kind="Trail", step=5.0, width=(1.1, 1.5))
    for (ax, ay), (bx, by) in zip(route, route[1:]):
        d = math.hypot(bx - ax, by - ay)
        for k in range(1, int(d / 25.0) + 1):
            tt = k * 25.0 / d
            nx, ny = -(by - ay) / d, (bx - ax) / d
            fol(T, "Scatter", ax + (bx - ax) * tt + nx * 1.8, ay + (by - ay) * tt + ny * 1.8, size_m=0.9, sink_m=0.05)
            count(T, "marker")
    fol(T, "Trunk", *tl(887.0, 536.0), size_m=4.0, yaw=30.0, sink_m=0.12)
    scatter(T, *tl(887.0, 536.0), 1.5, 3.0, 8, GRASS + ("Fern",), size=(0.6, 1.0))
    fol(T, "Ley", *tl(883.0, 514.0), height_m=2.2, sink_m=0.1)     # 흔적 줄에서 6.5 m(16차: (880, 515) 는 3.3 m — 배율 11.8 의 충돌이 걷는 줄을 막음)
    scatter(T, *tl(883.0, 514.0), 0.8, 2.0, 6, GRASS + FLOWERS, size=(0.5, 0.8))

    # ═════ 원판 북쪽 테(17차 — court_rim_place.py 의 돌계단 · 축대): 축대 발치를 풀 · 고사리 · 마른 풀 · 돌멩이로 땅에 붙인다(붙인 티 없게) ═════
    # 원판 가운데 = 월드 (4160, 0) → 배치도 (1000, 421.6). 방위 b(월드 +X = 0°, +Y 쪽 +) · 반지름 r(m) → lx = r sin b, ly = r cos b
    rim = {"Name": "CourtRim", "Center": {"X": 1000.0, "Y": 421.6}}

    def rim_at(b_deg, r_m):
        a = math.radians(b_deg)
        return r_m * math.sin(a), r_m * math.cos(a)

    if not DRY:
        for lo, hi, r0, r1, n in ((-33.0, -3.5, 9.75, 10.35, 26), (33.5, 48.0, 10.95, 11.5, 11), (-48.0, -33.5, 10.95, 11.5, 11)):
            for k in range(n):
                b = lo + (hi - lo) * (k + rng.uniform(0.1, 0.9)) / n
                fol(rim, rng.choice(GRASS + GRASS + ("Fern", "DryTuft")), *rim_at(b, rng.uniform(r0, r1)), size_m=rng.uniform(0.6, 1.1), sink_m=0.05)
                if rng.random() < 0.35:
                    fol(rim, rng.choice(STONES + ("Pebble1", "Pebble2")), *rim_at(b + rng.uniform(-1.0, 1.0), rng.uniform(r0, r1 + 0.3)), size_m=rng.uniform(0.2, 0.4), sink_m=0.04)
                count(rim, "foliage")
        # 계단 양 끝 발치(디딤 앞 큰길 쪽 −1° ~ 31° 는 비운다)
        for b in (-3.5, -2.5, 32.5):
            for _ in range(3):
                fol(rim, rng.choice(("Fern",) + FLOWERS), *rim_at(b + rng.uniform(-1.2, 1.2), rng.uniform(10.7, 11.3)), size_m=rng.uniform(0.5, 0.8))
                count(rim, "foliage")

    # ───── 폴리지 넣기 · 보고 ─────
    if not DRY:
        for name, transforms in foliage.items():
            ft = unreal.load_asset(f"{FOL_DIR}/FT_TowerPoi_{name}")
            if ft is None:
                log(f"경고: 폴리지 타입 없음 FT_TowerPoi_{name} — tower_poi_assets.py 먼저")
                continue
            unreal.InstancedFoliageActor.add_instances(world, ft, transforms)
    report["dress"] = {"counts": counts, "foliage_types": {k: len(v) for k, v in foliage.items()}, "foliage_instances": sum(len(v) for v in foliage.values())}
    log(f"꾸밈: 폴리지 {report['dress']['foliage_instances']}(타입 {len(foliage)}) · 곳마다 {counts}")
