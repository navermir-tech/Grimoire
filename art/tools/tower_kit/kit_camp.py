"""사냥꾼 야영지 키트(아트 톤 2차 5단계, 2026-12-01 — docs/art/art-tone-pass2.md 「5」): 그레이박스 기본 원뿔 천막 · 육면체 상자를 바꾼다.

    blender -b --factory-startup -P art/tools/blender_tower_kit.py -- art/env/tower2-kit camp

재질 슬롯은 kit_common.MATERIALS(Cloth 는 정점 색 그대로 — 천 색을 조각마다 준다). 단단한 것은 나나이트, 밧줄은 가는 메시(_Thin).
- 천막: 두 기둥 + 용마루 막대에 천 두 장을 걸친 A 자 천막(천은 가운데가 처지고 끝단이 조금 들림), 앞 자락 하나는 젖혀 묶었다, 밧줄 · 말뚝.
- 상자: 널빤지 틈 · 모서리 덧댐 · 쇠 띠. 이불 말이 · 통나무 의자 · 가죽 말리는 틀.
"""
import math

from mathutils import Vector

from kit_common import Kit, T, R, S, box, cylinder, ico, stone_block, torus

CANVAS = [(0.3, 0.25, 0.18), (0.26, 0.22, 0.16), (0.29, 0.24, 0.17)]     # 바랜 범포(정점 색 — 0.74 · 0.64 · 0.47 과 0.5 · 0.42 · 0.3 은 햇빛에 하얗게 날렸다)


def _sheet(kit, p0, p1, p2, p3, nu, nv, sag, color, rng):
    """네 모서리(p0 p1 아래, p3 p2 위)를 잇는 처진 천 한 장 — 가운데가 sag 만큼 안으로, 잔주름(노이즈)"""
    import bmesh
    bm = bmesh.new()
    grid = []
    for j in range(nv + 1):
        row = []
        v = j / nv
        for i in range(nu + 1):
            u = i / nu
            a = p0.lerp(p1, u)
            b = p3.lerp(p2, u)
            p = a.lerp(b, v)
            n = (p1 - p0).cross(p3 - p0).normalized()
            dip = math.sin(math.pi * u) * math.sin(math.pi * v) * sag
            wr = math.sin(u * 9.0 + rng.uniform(0, 6)) * 0.015 * math.sin(math.pi * v)
            row.append(bm.verts.new(p - n * (dip + wr)))
        grid.append(row)
    for j in range(nv):
        for i in range(nu):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    back = bmesh.ops.duplicate(bm, geom=list(bm.faces))["geom"]
    bmesh.ops.reverse_faces(bm, faces=[f for f in back if isinstance(f, bmesh.types.BMFace)])
    kit.add(bm, T(), "Cloth", color=color, smooth=True)


def _pole(kit, a, b, r, mat="Wood"):
    d = b - a
    M = T(*((a + b) / 2)) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
    kit.add(cylinder(r, d.length, 8, center_z=True), M, mat, smooth=True)


def build_tent(seed):
    kit = Kit(f"SM_Camp_Tent_{seed}", seed=f"tent{seed}")
    rng = kit.rng
    L, W, H = rng.uniform(3.2, 3.8), rng.uniform(2.6, 3.0), rng.uniform(2.1, 2.4)
    col = rng.choice(CANVAS)
    fx, bx = L / 2, -L / 2
    ridge_f, ridge_b = Vector((fx, 0, H)), Vector((bx, 0, H - 0.05))
    for x, top in ((fx + 0.05, ridge_f), (bx - 0.05, ridge_b)):           # 기둥 둘
        _pole(kit, Vector((x, 0, -0.1)), top + Vector((0, 0, 0.25)), 0.045)
    _pole(kit, ridge_b + Vector((-0.2, 0, 0.05)), ridge_f + Vector((0.2, 0, 0.05)), 0.04)   # 용마루
    for side in (-1, 1):                                                 # 양쪽 천(처짐)
        foot = W / 2 * side
        _sheet(kit, Vector((bx, foot, 0.08)), Vector((fx, foot, 0.08)), ridge_f + Vector((0, 0, 0.02)), ridge_b + Vector((0, 0, 0.02)), 10, 6, 0.09, col, rng)
    # 뒤 막이(삼각) · 앞 자락(하나는 젖혀 묶음)
    import bmesh
    for x, open_flap in ((bx, False), (fx, True)):
        for side in ((-1, 1) if not open_flap else (1,)):
            bm = bmesh.new()
            vs = [bm.verts.new(p) for p in (Vector((x, 0, H - 0.02)), Vector((x, W / 2 * side * 0.98, 0.08)), Vector((x + (0.02 if x > 0 else -0.02), 0, 0.08)))]
            bm.faces.new(vs if side > 0 else list(reversed(vs)))
            back = bmesh.ops.duplicate(bm, geom=list(bm.faces))["geom"]
            bmesh.ops.reverse_faces(bm, faces=[f for f in back if isinstance(f, bmesh.types.BMFace)])
            kit.add(bm, T(), "Cloth", color=tuple(c * 0.92 for c in col))
    # 젖힌 자락: 앞 왼쪽 천을 말아 묶은 뭉치
    kit.add(cylinder(0.11, 1.5, 10, center_z=True), T(fx + 0.08, -W / 4, H / 2) @ R(0, 0, 32), "Cloth", color=tuple(c * 0.9 for c in col), smooth=True)
    # 밧줄 · 말뚝(가는 메시)
    kit.thin = True
    for x, top in ((fx, ridge_f), (bx, ridge_b)):
        for side in (-1, 1):
            peg = Vector((x + (1.1 if x > 0 else -1.1), side * (W / 2 + 0.6), 0.0))
            _pole(kit, top + Vector((0, 0, 0.2)), peg + Vector((0, 0, 0.12)), 0.008, "Cloth")
            _pole(kit, peg + Vector((0, 0, -0.15)), peg + Vector((0, 0, 0.18)), 0.025)
    kit.thin = False
    return kit.build_split()


def build_crate(seed):
    kit = Kit(f"SM_Camp_Crate_{seed}", seed=f"crate{seed}")
    rng = kit.rng
    s = rng.uniform(0.7, 0.85)
    n = 4
    for face in range(4):                                       # 옆 널빤지(틈 2 cm)
        for k in range(n):
            z = 0.04 + (s - 0.06) * (k + 0.5) / n
            M = R(90 * face) @ T(s / 2 - 0.012, 0, z) @ R(rng.uniform(-1, 1), 0, 0)
            kit.add(box(0.025, s - 0.03, (s - 0.06) / n - 0.02, bevel=0.006), M, "Wood")
    for k in range(n):                                          # 뚜껑
        y = -s / 2 + s * (k + 0.5) / n
        kit.add(box(s, s / n - 0.02, 0.03, bevel=0.006), T(0, y, s), "Wood")
    for cx in (-1, 1):                                          # 모서리 덧댐
        for cy in (-1, 1):
            kit.add(box(0.06, 0.06, s, bevel=0.01, center_z=False), T(cx * (s / 2 - 0.02), cy * (s / 2 - 0.02), 0.0), "WoodInk")
    for z in (0.15, s - 0.12):                                  # 쇠 띠
        for face in range(4):
            kit.add(box(0.006, s + 0.01, 0.04), R(90 * face) @ T(s / 2 + 0.004, 0, z), "Iron")
    return kit.build()


def build_bedroll():
    kit = Kit("SM_Camp_Bedroll")
    kit.add(cylinder(0.17, 0.85, 14, center_z=True), T(0, 0, 0.16) @ R(0, 90), "Cloth", color=(0.42, 0.3, 0.22), smooth=True)
    kit.add(cylinder(0.12, 0.86, 14, center_z=True), T(0, 0, 0.16) @ R(0, 90), "Cloth", color=(0.62, 0.52, 0.38), smooth=True)
    for x in (-0.25, 0.25):
        kit.add(cylinder(0.178, 0.04, 14, center_z=True), T(x, 0, 0.16) @ R(0, 90), "Rug", smooth=True)
    return kit.build()


def build_log_seat(seed):
    kit = Kit(f"SM_Camp_LogSeat_{seed}", seed=f"log{seed}")
    rng = kit.rng
    L = rng.uniform(1.4, 1.9)
    kit.add(cylinder(0.2, L, 14, center_z=True), T(0, 0, 0.19) @ R(0, 90) @ R(rng.uniform(0, 360)), "Wood", smooth=True)
    for x in (-L / 2, L / 2):
        kit.add(cylinder(0.17, 0.02, 14, center_z=True), T(x, 0, 0.19) @ R(0, 90), "WoodInk", smooth=True)
    return kit.build()


def build_drying_rack():
    kit = Kit("SM_Camp_DryingRack")
    rng = kit.rng
    for x in (-0.9, 0.9):                                       # A 틀 둘
        for side in (-1, 1):
            _pole(kit, Vector((x, side * 0.5, 0.0)), Vector((x, 0, 1.7)), 0.035)
    _pole(kit, Vector((-1.05, 0, 1.62)), Vector((1.05, 0, 1.62)), 0.035)
    for k, x in enumerate((-0.5, 0.1, 0.6)):                    # 걸어 둔 가죽(늘어진 판)
        w, h = rng.uniform(0.45, 0.6), rng.uniform(0.7, 0.95)
        kit.add(box(w, 0.015, h, bevel=0.01), T(x, 0.02, 1.6 - h / 2) @ R(0, 0, rng.uniform(-6, 6)), "Cloth", color=rng.choice([(0.45, 0.32, 0.2), (0.55, 0.4, 0.26), (0.38, 0.27, 0.18)]))
    return kit.build()


def build_site_marker():
    """거점 터 표시(튜토리얼 「거점 자리」 — 그레이박스 6 × 6 m 연두 판 대신): 네 귀퉁이 말뚝 · 밧줄 · 작은 깃발 · 다져진 흙 자리"""
    kit = Kit("SM_Camp_SiteMarker")
    rng = kit.rng
    h = 2.6
    corners = [Vector((x * h, y * h, 0.0)) for x, y in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for c in corners:
        _pole(kit, c + Vector((0, 0, -0.2)), c + Vector((0, 0, 0.75)), 0.04)
    kit.add(box(0.03, 0.32, 0.22, bevel=0.01), T(*(corners[2] + Vector((0, 0.16, 0.62)))), "Cloth", color=(0.42, 0.12, 0.08))
    kit.thin = True
    for i in range(4):
        _pole(kit, corners[i] + Vector((0, 0, 0.6)), corners[(i + 1) % 4] + Vector((0, 0, 0.6)), 0.008, "Cloth")
    kit.thin = False
    for _ in range(10):                                  # 다져진 흙 얼룩(얇은 판)
        x, y = rng.uniform(-2.0, 2.0), rng.uniform(-2.0, 2.0)
        kit.add(cylinder(rng.uniform(0.5, 1.1), 0.02, 16), T(x, y, -0.005) @ S(1.0, rng.uniform(0.6, 1.0), 1.0), "Soil")
    return kit.build_split()


def build_planter():
    """튜토리얼 작물 자리(AGrimCropPlot 몸 — 60 × 60 × 20 cm): 슬롯 0(「Stone」 이름)은 흙 — 맵에서 엔진 기본 재질로 덮어 게임의 젖음 색(Color)이 산다.
    둘레 나무 틀 · 모서리 말뚝 · 흙 위 작은 돌"""
    kit = Kit("SM_Tut_Planter")
    rng = kit.rng
    kit.add(box(0.54, 0.54, 0.16, bevel=0.02), T(0, 0, 0.08), "Stone")                 # 흙(슬롯 0)
    for k in range(4):
        kit.add(box(0.05, 0.62, 0.22, bevel=0.01), R(90 * k) @ T(0.285, 0, 0.11), "Wood")
    for x in (-1, 1):
        for y in (-1, 1):
            kit.add(box(0.07, 0.07, 0.3, bevel=0.012, center_z=False), T(x * 0.29, y * 0.29, 0.0), "WoodInk")
    return kit.build()


def build_dry_tuft():
    """마른 풀 덤불(AGrimDryGrass 몸 — 1 × 1 m): 슬롯 0(「Stone」 이름)은 풀잎 — 맵에서 엔진 기본 재질로 덮어 게임의 짚 색 · 탄 색(Color)이 산다.
    휜 잎 카드 마흔여 장이 둥근 무더기로"""
    import bmesh
    kit = Kit("SM_Tut_DryTuft")
    rng = kit.rng
    for _ in range(46):
        a = rng.uniform(0, 2 * math.pi)
        r = 0.42 * math.sqrt(rng.random())
        h = rng.uniform(0.3, 0.62) * (1.0 - 0.45 * r / 0.42)
        lean = Vector((math.cos(a), math.sin(a), 0)) * rng.uniform(0.08, 0.28)
        base = Vector((r * math.cos(a), r * math.sin(a), 0.0))
        bm = bmesh.new()
        w = rng.uniform(0.03, 0.05)
        side = Vector((-math.sin(a), math.cos(a), 0)) * w
        pts = [base - side, base + side, base + lean * 0.5 + Vector((0, 0, h * 0.55)) + side * 0.6, base + lean * 0.5 + Vector((0, 0, h * 0.55)) - side * 0.6, base + lean + Vector((0, 0, h))]
        v = [bm.verts.new(p) for p in pts]
        bm.faces.new((v[0], v[1], v[2], v[3]))
        bm.faces.new((v[3], v[2], v[4]))
        back = bmesh.ops.duplicate(bm, geom=list(bm.faces))["geom"]
        bmesh.ops.reverse_faces(bm, faces=[f for f in back if isinstance(f, bmesh.types.BMFace)])
        kit.add(bm, T(), "Stone")
    kit.add(cylinder(0.44, 0.05, 16), T(0, 0, 0.0), "Stone")             # 밑동(같은 색)
    return kit.build()


def build_waystone():
    """길 표지 기둥(2026-12-01 — 메인 지적 「회색 기둥 위 노란 덩이」): 레벨 디자인 그레이박스 Waystone_NN(육면체 기둥 · 갓 · 놋쇠 고리 원기둥 · 공)을 바꾼다.
    원점 = 땅. 높이 약 2.9 m — 그레이박스와 같은 키 · 자리(충돌은 숨긴 그레이박스가 맡는다).
    깎은 돌 세 단(위로 갈수록 좁게) + 갓돌 + 놋쇠 고리에 걸린 푸른 룬 구슬(탑의 마법 — 아트 방향 Fantasy), 기둥 면에 길 표시 홈."""
    kit = Kit("SM_Camp_Waystone")
    rng = kit.rng
    z = -0.3
    for k, (sx, sy, h) in enumerate(((0.72, 0.6, 0.85), (0.62, 0.52, 0.8), (0.54, 0.46, 0.75))):
        kit.add(stone_block(sx, sy, h, rng, bevel=0.05), T(rng.uniform(-0.015, 0.015), rng.uniform(-0.015, 0.015), z + h / 2) @ R(rng.uniform(-3, 3)), "Stone")
        z += h
    kit.add(stone_block(0.86, 0.74, 0.2, rng, bevel=0.05), T(0, 0, z + 0.1), "Stone")                   # 갓돌
    kit.add(stone_block(0.3, 0.3, 0.16, rng, bevel=0.03), T(0, 0, z + 0.28), "StoneDark")              # 목
    top = z + 0.36
    # 놋쇠 고리(세운 원) + 받침 두 갈래
    kit.add(torus(0.26, 0.03, segments=40, sides=8), T(0, 0, top + 0.3) @ R(0, 90), "Brass")
    for side in (-1, 1):
        kit.add(cylinder(0.022, 0.2, segments=8), T(0, side * 0.2, top) @ R(0, -side * 25), "Brass")
    kit.add(ico(0.13, subdiv=2), T(0, 0, top + 0.3), "RuneBlue")                                        # 룬 구슬
    # 길 표시 홈: 앞뒤 면에 화살 · 획(짙은 돌)
    for face in (1, -1):
        y = face * 0.262                                                   # 가운데 단(폭 0.52 m) 면 바로 밖
        kit.add(box(0.05, 0.02, 0.32), T(0, y, 0.95), "StoneDark")
        kit.add(box(0.2, 0.02, 0.05), T(0.06, y, 1.06) @ R(0, 0, 35), "StoneDark")
        kit.add(box(0.2, 0.02, 0.05), T(-0.06, y, 1.06) @ R(0, 0, -35), "StoneDark")
    return kit.build()


def build_all():
    out = [build_waystone()]
    for s in (0, 1, 2):
        out += [o for o in build_tent(s) if o]
    out += [build_crate(0), build_crate(1), build_bedroll(), build_log_seat(0), build_log_seat(1), build_drying_rack(), build_planter(), build_dry_tuft()]
    out += [o for o in build_site_marker() if o]
    return out
