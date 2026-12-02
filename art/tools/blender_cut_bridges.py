"""Tripo 메시에서 서로 다른 부위를 잇는 긴 면(다리 ↔ 털 치마, 턱 ↔ 앞발)을 잘라 겉면을 나눈다(2026-12-02, 발바닥 큰 셋 — 리깅 품질 세션이 찾음).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_cut_bridges.py -- <SM.glb> <뼈 무게가 든 SK.glb> \
        [--min 0.12] [--head-min 0.03] [--up-min 0.15] [--rip-gap 0.00075] [--lift-test <시험.glb>] [--label-x zmax --lr-min m] [--dry]
        [--lr-only] [--lr-up] [--cap-uv avg|single] [--spread-test <시험.glb> [--scissor]] [--wing-cut <높이 m> [--wing-only] [--wing-tail-all] [--wing-w 0.3] [--wing-box zlo,zhi,xmax] [--tail-gap m] [--tail-leg [--tail-leg-gap m]]]

- 날개 종(번개매 12-02, 리깅 요구서 7 판): `--wing-only --wing-cut <어깨 높이 − 키 7 %> --cap-uv single` — 새 뼈대 무게(wing*)로 날개 ↔ 옆구리 · 허벅지 · 꽁지 모서리를 그 높이 아래에서 자른다(셋째깃이 옆구리를 따라 붙어 날개 접기가 찢어짐).
- 새(번개매 · 천둥새, 12-02): `--lr-only --lr-up --lr-min 0 --cap-uv single` — 새 뼈대(thigh · shin · tarsus · toe) 무게로 왼 · 오 다리(허벅지 포함) 사이 면만 자르고,
  막은 UV 하나(깃 무늬 이음매 평균이 금빛 무늬를 집지 않게). `--spread-test` 는 두 다리를 15° 벌린, `--scissor` 를 더하면 걷기 꼴(왼 앞 · 오른 뒤 20°) 시험 메시.
- 자르기 전 · 뒤 숫자는 같은 규칙(is_bridge)으로 센다.

- --label-x zmax: 뼈 무게 대신 땅에서 zmax(m) 아래를 x 부호로 왼 · 오 발로 가른다(SK 자리는 "-") — 두 발가락이 땅에서 붙은 새(키키모라 늪새, 왼 ↔ 오 발 모서리).
- 부위 가르기: SK(리깅 맞춤 · 무게)의 정점마다 가장 큰 무게 뼈 → 부위(머리 · 몸통 · 다리 위 · 다리 아래 넷 · 꼬리), SM 정점은 가장 가까운 SK 정점의 부위를 받는다
  (SK 는 면을 줄이고 묶은 메시라 정점이 다르다). 뼈 이름은 공용 네발 뼈대(늑대 메타리그) 그대로.
- 다리(bridge) 모서리: 두 끝 부위가 **서로 잇지 않는 짝** — 머리 ↔ 다리는 --head-min(3 cm) 넘으면, 몸통 · 꼬리 ↔ 다리 아래 · 왼 ↔ 오 · 앞 ↔ 뒤 다리는 --min(12 cm) 넘으면,
  같은 쪽 다리 위 ↔ 다리 아래는 --up-min(15 cm) 넘으면(등딱지 · 치마 가장자리가 어깨 · 허벅지 무게를 받기도 함 — 무릎 · 팔꿈치 둘레 보통 모서리는 그보다 짧다).
  그 모서리를 가진 면을 지운다. 이음매(UV)로 갈린 같은 자리 정점을 먼저 묶어(remove_doubles — UV 는 면 모서리에 있어 남음) 모서리가 이어지게 한다.
- 구멍 막기: 지운 뒤 생긴 경계 고리를 **부위 무리(다리 쪽마다 · 머리 · 몸통)로 끊어 무리마다 따로** 가운데 점 부채로 막는다(UV 는 둘레 평균,
  가운데는 겉면 안쪽으로 살짝). 다리 쪽은 다리 겉면이 이어지고, 몸통 쪽은 털 치마 안쪽 겉면이 닫힌다 — 둘이 겹쳐 실루엣은 그대로, 움직일 때 따로 간다.
  (첫 시도처럼 몸통 쪽 고리를 열어 두면 지운 자리로 속이 비친다 — 옆 · 사선에서 구멍.)
- --dry: 세기만(짝마다 모서리 수 · 가장 긴 길이). 결과는 같은 SM 경로에 덮어쓰고 .blend 도 저장한다.
"""
import os
import sys
from collections import Counter, defaultdict

import bmesh
import bpy
from mathutils import Vector
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC, SK = os.path.abspath(argv[0]), os.path.abspath(argv[1])


def opt(name, default):
    return argv[argv.index(name) + 1] if name in argv else default


MINLEN = float(opt("--min", "0.12"))
HEADMIN = float(opt("--head-min", "0.03"))   # 머리 ↔ 다리는 짧아도 잇지 않는다(아팡크 턱 ↔ 앞발)
UPMIN = float(opt("--up-min", "0.15"))       # 같은 쪽 다리 위(어깨 · 허벅지 — 등딱지 · 털 치마 가장자리가 여기 묶이기도) ↔ 다리 아래는 긴 것만
DRY = "--dry" in argv


def part_of(bone):
    b = bone
    side = "L" if b.endswith(".L") else "R" if b.endswith(".R") else ""
    if b.startswith(("front_shin", "front_foot", "front_toe")):
        return "legF" + side
    if b.startswith(("shin", "foot", "toe", "tarsus")):   # tarsus: 새 뼈대(발목 아래)
        return "legH" + side
    if b.startswith(("shoulder", "front_thigh")):
        return "upF" + side
    if b.startswith("thigh"):
        return "upH" + side
    if b.startswith("wing"):                              # 새 날개(wing_upper · fore · hand · sec · prim)
        return "wing" + side
    if b.startswith("tail") and WCUT > -1e8:             # 새 꽁지(tail.001 · .002 · tail_fan) — 날개 자르기 때만 따로
        return "btail"
    if b in ("spine.009", "spine.010", "spine.011") or "head" in b or "jaw" in b:
        return "head"
    if b in ("spine", "spine.001", "spine.002", "spine.003"):
        return "tail"
    return "torso"


def bad_pair(a, b):
    if a == b:
        return False
    ka, kb = a[:3], b[:3]
    legs = ("leg",)
    if "head" in (a, b) and (a.startswith("leg") or b.startswith("leg")):
        return True                                      # 턱 ↔ 앞발
    if a.startswith("leg") and b.startswith("leg"):
        return True                                      # 다리 ↔ 다른 다리
    if (a.startswith("leg") and b in ("torso", "tail")) or (b.startswith("leg") and a in ("torso", "tail")):
        return True                                      # 몸통 · 털 치마 ↔ 다리 아래
    if (a.startswith("leg") and b.startswith("up") and a[-1:] != b[-1:]) or (b.startswith("leg") and a.startswith("up") and a[-1:] != b[-1:]):
        return True                                      # 다른 쪽 위다리 ↔ 다리 아래
    return False


LABEL_X = opt("--label-x", "")   # "zmax"(m): 뼈 무게 대신 땅에서 zmax 아래 정점을 x 부호로 왼 · 오 발(legHL · legHR), 나머지 몸통 — 두 발이 붙은 새(키키모라 늪새)
LABEL_Y = opt("--label-y", "")   # "y0,y1"(m): --label-x 다리 라벨을 이 앞뒤 범위로만(사타구니 — 엉덩이 뒤 꽁지는 가르지 않는다)
LRMIN = float(opt("--lr-min", str(MINLEN)))   # 왼 ↔ 오 다리 모서리 최소 길이(발가락끼리는 짧다)
LRONLY = "--lr-only" in argv   # 왼 ↔ 오 짝만 자른다(새 — 다리 ↔ 몸통 · 꼬리 이음은 새 몸의 원래 이음이라 그대로)
LRUP = "--lr-up" in argv   #왼 ↔ 오 에 허벅지(up)도 넣는다 — 두 허벅지 사이 배 가죽이 양쪽 다리 무게인 새(번개매 · 천둥새)
SPREAD = opt("--spread-test", "")   # <결과.glb>: 자른 뒤 두 다리(허벅지 · 다리 아래 — 막 정점 포함)를 허벅지 뿌리 둘레로 15° 씩 밖으로 벌린 시험 메시
CAPUV = opt("--cap-uv", "avg")   # avg: 둘레 정점 UV 평균(아팡크 · 오초 · 늪새) · single: 막 하나에 UV 하나(깃 무늬가 섬마다 다른 새)
SCISSOR = "--scissor" in argv   # 벌림 대신 걷기 꼴(왼 앞 · 오른 뒤 20°)
WCUT = float(opt("--wing-cut", "-1e9"))   # m(월드 높이): 날개 ↔ 몸 · 다리 · 꼬리 모서리를 이 높이 아래에서 자른다 — 셋째깃이 옆구리를 따라 붙은 새(번개매 12-02, 리깅: 어깨 − 키 7 % 아래 0)
WONLY = "--wing-only" in argv   # 날개 자르기만(다른 짝 규칙은 끔)
WTAIL = "--wing-tail-all" in argv
WW = float(opt("--wing-w", "0"))   # 0 < w: 날개 뼈 무게 합이 w 넘으면 날개로(가장 큰 뼈 대신) — 어깨에서 이어진 깃 판 전체(셋째깃 끝이 몸통 무게인 자리, 번개매 엉덩이 위)
WBOX = opt("--wing-box", "")   # "zlo,zhi,xmax"(m): 이 높이 띠 · 몸 가운데 |x| < xmax 에서도 날개 ↔ 몸 · 꽁지를 자른다(엉덩이 위 등 — 리깅 12-02)
TAILLEG = "--tail-leg" in argv   # 꽁지(btail) ↔ 허벅지 · 다리 모서리도 자른다(천둥새 꽁지 밑동 아래 허벅지 뒤 깃 — 리깅 12-02)
TLGAP = float(opt("--tail-leg-gap", "0"))   # m: 자른 뒤 꽁지 정점을 허벅지 · 다리 정점에서 이만큼 떨어뜨린다
LEGGAP = float(opt("--leg-gap", "0"))   # m: 날개 정점 ↔ 허벅지 · 다리 정점도 같은 방식으로(천둥새 날개 안쪽 깃 끝 ↔ 허벅지 깃)
TAILGAP = float(opt("--tail-gap", "0"))   # m: 자른 뒤 날개 정점이 꽁지 정점에 이보다 가까우면 그만큼 떨어뜨린다(날개 끝 ↔ 꽁지 실제 틈 — 키의 1 %)   # 날개 ↔ 꽁지는 높이와 상관없이 자른다(날개 끝이 꽁지 위에 얹힌 새 — 페리톤 「날개 3」)


def is_lr(a, b):
    """다른 다리끼리 짝(--lr-min 길이부터). --lr-up 이면 허벅지도 넣고 왼 ↔ 오 쪽이 다른 것만."""
    if not LRUP:
        return a.startswith("leg") and b.startswith("leg") and a != b
    k = ("leg", "up")
    return a.startswith(k) and b.startswith(k) and a[-1:] in ("L", "R") and b[-1:] in ("L", "R") and a[-1:] != b[-1:]


_WB = [float(t) for t in WBOX.split(",")] if WBOX else None
_XB = [0.0]   # 모서리 가운데 |x| — 고리에서 채움


def _inbox(z):
    return _WB[0] <= z <= _WB[1] and _XB[0] < _WB[2]


def is_wing_cut(a, b, z):
    """날개 ↔ 날개 아닌 부위(머리 빼고) 모서리, 가운데 높이가 --wing-cut 아래. --tail-leg 면 꽁지 ↔ 허벅지 · 다리도."""
    if TAILLEG and "btail" in (a, b) and (a.startswith(("up", "leg")) or b.startswith(("up", "leg"))):
        return True
    wa, wb = a.startswith("wing"), b.startswith("wing")
    if wa != wb and WTAIL and "btail" in (a, b):
        return True
    if wa != wb and WBOX and "head" not in (a, b) and _inbox(z):
        return True
    return wa != wb and "head" not in (a, b) and z < WCUT


def is_bridge(a, b, L, z=1e9):
    """자를 모서리 — 자르기 전 · 뒤 같은 규칙으로 센다."""
    if is_wing_cut(a, b, z):
        return True
    if WONLY:
        return False
    same_side_up = ((a.startswith("up") and b.startswith("leg") and a[2:] == b[3:]) or (b.startswith("up") and a.startswith("leg") and b[2:] == a[3:]))
    head_leg = "head" in (a, b) and (a.startswith("leg") or b.startswith("leg"))
    lr = is_lr(a, b)
    if LRONLY:
        return lr and L >= LRMIN
    return (head_leg and L >= HEADMIN) or (lr and L >= LRMIN) or (L >= MINLEN and bad_pair(a, b) and not head_leg and not lr) or (same_side_up and L >= UPMIN)


# SK 부위
bpy.ops.wm.read_factory_settings(use_empty=True)
if not LABEL_X:
    bpy.ops.import_scene.gltf(filepath=SK)
if not LABEL_X:
    skm = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.vertex_groups][0]
    gname = {g.index: g.name for g in skm.vertex_groups}
    kd = KDTree(len(skm.data.vertices))
    skpart = []
    for v in skm.data.vertices:
        kd.insert(skm.matrix_world @ v.co, v.index)
        best = max(v.groups, key=lambda g: g.weight, default=None)
        pp = part_of(gname[best.group]) if best else "torso"
        if WW > 0 and not pp.startswith("wing"):
            wl = sum(g.weight for g in v.groups if gname[g.group].startswith("wing") and gname[g.group].endswith(".L"))
            wr = sum(g.weight for g in v.groups if gname[g.group].startswith("wing") and gname[g.group].endswith(".R"))
            if max(wl, wr) >= WW:
                pp = "wingL" if wl >= wr else "wingR"
        skpart.append(pp)
    kd.balance()
_arm = next((o for o in bpy.context.scene.objects if o.type == "ARMATURE"), None)
PIVOT = (_arm.matrix_world @ _arm.data.bones["front_thigh.L"].head_local) if _arm and "front_thigh.L" in _arm.data.bones else None
THIGH = {s: _arm.matrix_world @ _arm.data.bones[f"thigh.{s}"].head_local for s in ("L", "R") if _arm and f"thigh.{s}" in _arm.data.bones}   # 벌림 시험 축(SK 는 곧 지운다)
LIFT = opt("--lift-test", "")   # <결과.glb>: 자른 뒤 앞왼다리(이 스크립트가 정한 부위 — 막 정점 포함)를 어깨 둘레로 30° 든 시험 메시

# SM
for o in list(bpy.context.scene.objects):
    bpy.data.objects.remove(o, do_unlink=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
mw = ob.matrix_world
bm = bmesh.new()
bm.from_mesh(ob.data)
size = max(ob.dimensions)
bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * 0.0002)
bm.verts.ensure_lookup_table()
if LABEL_X:
    zmax = float(LABEL_X)
    z0 = min((mw @ v.co).z for v in bm.verts)
    ly = [float(t) for t in LABEL_Y.split(",")] if LABEL_Y else [-1e9, 1e9]
    part = {v: (("legHL" if (mw @ v.co).x > 0 else "legHR") if (mw @ v.co).z < z0 + zmax and ly[0] <= (mw @ v.co).y <= ly[1] else "torso") for v in bm.verts}
else:
    part = {v: skpart[kd.find(mw @ v.co)[1]] for v in bm.verts}
pairs = defaultdict(list)
bad_edges = []
for e in bm.edges:
    L = (mw @ e.verts[0].co - mw @ e.verts[1].co).length
    a, b = part[e.verts[0]], part[e.verts[1]]
    _XB[0] = abs(((mw @ e.verts[0].co).x + (mw @ e.verts[1].co).x) / 2)
    if is_bridge(a, b, L, ((mw @ e.verts[0].co).z + (mw @ e.verts[1].co).z) / 2):
        key = " ↔ ".join(sorted((a, b)))
        pairs[key].append(L)
        bad_edges.append(e)
print(f"[bridges] 모서리 {len(bad_edges)}(길이 ≥ {MINLEN * 1000:.0f} mm · 잇지 않는 부위 짝)")
for k, v in sorted(pairs.items(), key=lambda kv: -len(kv[1])):
    print(f"[bridges]   {k}: {len(v)} · 가장 긴 {max(v) * 1000:.0f} mm")
if DRY:
    sys.exit(0)

faces = set(f for e in bad_edges for f in e.link_faces)
bmesh.ops.delete(bm, geom=list(faces), context="FACES")
loose = [v for v in bm.verts if not v.link_faces]
bmesh.ops.delete(bm, geom=loose, context="VERTS")
uvl = bm.loops.layers.uv.active
# 경계 고리 — 모서리 단위로 따라간다(세 갈래 이상 만나는 정점에서도 끊기지 않게)
bnd = [e for e in bm.edges if e.is_boundary]
vedges = defaultdict(list)
for e in bnd:
    vedges[e.verts[0]].append(e)
    vedges[e.verts[1]].append(e)
used = set()
loops = []
OPEN_WALKS = []
for e0 in bnd:
    if e0 in used:
        continue
    used.add(e0)
    start, cur = e0.verts[0], e0.verts[1]
    loop = [start]
    while cur is not start:
        loop.append(cur)
        nxt = [e for e in vedges[cur] if e not in used]
        if not nxt:
            break
        e = nxt[0]
        used.add(e)
        cur = e.other_vert(cur)
    closed = cur is start
    if len(loop) >= 3:
        loops.append(loop)
        if not closed:
            OPEN_WALKS.append(len(loop))
def group_of(v):
    pp = part.get(v, "torso")
    if pp.startswith("wing") and WCUT > -1e8:
        return pp                                         # 날개는 자기 무리(왼 · 오)로 막는다 — 몸과 한 고리로 막으면 막이 다시 잇는다(늪새 · 페리톤 12-02)
    return "leg" + pp[3:] if pp.startswith("leg") else "head" if pp == "head" else "body"


UVSRC = {}   # 복제(rip) 정점 → 원래 정점(UV · 이웃 면 방향을 빌림)


def fan(chain):
    """닫힌 꺾은선(정점 목록)을 가운데 점 부채로 막는다 — UV 는 둘레 평균, 이웃 면과 같은 쪽, 가운데는 안쪽으로 살짝."""
    cen = sum((v.co for v in chain), Vector()) / len(chain)
    cv = bm.verts.new(cen)
    part[cv] = part.get(chain[0], "torso")
    uvs = {}
    for v in chain:
        src = UVSRC.get(v, v)
        us = [lp[uvl].uv.copy() for lp in src.link_loops if lp.face not in RIPFACES] if uvl else []
        uvs[v] = (sum(us, us[0] * 0) / len(us)) if us else None
    good = [u for u in uvs.values() if u is not None]
    cuv = sum(good, good[0] * 0) / len(good) if good else None
    if CAPUV == "single" and uvl:
        # 막 전체에 진짜 UV 하나(가운데에 가장 가까운 둘레 정점의 첫 UV) — 이음매 정점의 UV 를 평균하면 섬 밖(번개매 금빛 무늬)을 집는다(12-02)
        for v in sorted(chain, key=lambda q: (q.co - cen).length):
            us = [lp[uvl].uv.copy() for lp in UVSRC.get(v, v).link_loops if lp.face not in RIPFACES]
            if us:
                cuv = us[0]
                break
        uvs = {v: cuv for v in chain}
    new = []
    for k in range(len(chain)):
        a, b = chain[k], chain[(k + 1) % len(chain)]
        if a is b:
            continue
        try:
            f = bm.faces.new((b, a, cv))
        except ValueError:
            continue
        if uvl:
            for lp in f.loops:
                u = uvs.get(lp.vert)
                lp[uvl].uv = u if u is not None else cuv
        new.append(f)
    if not new:
        bm.verts.remove(cv)
        return None
    bm.normal_update()
    nb = [f2 for v in chain for f2 in UVSRC.get(v, v).link_faces if f2 not in new and f2 not in RIPFACES]
    avg = sum((f2.normal for f2 in nb), Vector())
    if sum((f.normal for f in new), Vector()).dot(avg) < 0 and avg.length > 1e-6:
        bmesh.ops.reverse_faces(bm, faces=new)
    bm.normal_update()
    fn = sum((f.normal for f in new), Vector())
    if fn.length > 1e-9:
        cv.co -= fn.normalized() * 0.15 * max((v.co - cen).length for v in chain)
    # 뒷면도 한 겹 — 막이 고리 안쪽에서 휘어 한쪽이 안을 보면 한 면 재질에서 구멍처럼 비친다(12-02 둘째 시도). 가운데 점은 따로(같은 정점 묶음이면 면이 겹쳐 거부됨)
    cv2 = bm.verts.new(cv.co.copy())
    part[cv2] = part[cv]
    for f in new:
        vs = [cv2 if v is cv else v for v in f.verts]
        try:
            f2 = bm.faces.new(list(reversed(vs)))
        except ValueError:
            continue
        if uvl:
            src = {lp.vert: lp[uvl].uv.copy() for lp in f.loops}
            for lp in f2.loops:
                lp[uvl].uv = src.get(lp.vert, src.get(cv))
    return cv


# 고리를 부위 무리(다리 쪽마다 · 머리 · 몸통)로 끊어, 무리마다 따로 막는다 — 지운 다리 면 자리에 다리 겉면 · 몸통(치마 안쪽) 겉면이 따로 생긴다.
# 한 고리 = 치마 가장자리 + 다리 둘레가 이어진 것이라, 통째로 막으면 다리를 다시 잇고, 안 막으면 속이 비친다(12-02 첫 시도 — 옆 · 사선에서 구멍).
filled = Counter()
RIPFACES = set()
RIP_EPS = float(opt("--rip-gap", "0.00075"))   # 두 막 사이(m) — 0.5 ~ 1 mm, Z 싸움 없게
for loop in loops:
    groups = [group_of(v) for v in loop]
    gs = sorted(set(groups))
    if len(gs) == 1:
        filled[gs[0]] += 1 if fan(loop) else 0
        continue
    # ②′(메인 12-02): 고리를 무리마다 복제(rip)해 막마다 자기 정점으로 둘레 전체를 닫는다 — 다른 무리 자리에는 그 정점의 복제(위치 같음,
    # 둘레 가운데 쪽으로 RIP_EPS 씩 무리마다 다르게 밀어 겹친 막끼리 Z 싸움 없게). 쉰 자세에서 막 둘이 겹쳐 구멍 0 · 실루엣 그대로,
    # 위상으로는 떨어져 리깅 무게가 다리 ↔ 몸을 다시 잇지 않는다.
    cen = sum((v.co for v in loop), Vector()) / len(loop)
    for gi, g in enumerate(gs):
        rep = next(part[v] for v, gg in zip(loop, groups) if gg == g)
        chain = []
        for v, gg in zip(loop, groups):
            if gg == g:
                chain.append(v)
            else:
                d = (cen - v.co)
                d = d.normalized() * RIP_EPS * (gi + 1) if d.length > 1e-9 else d
                nv = bm.verts.new(v.co + d)
                part[nv] = rep
                UVSRC[nv] = v
                chain.append(nv)
        cv = fan(chain)
        if cv is not None:
            for f in cv.link_faces:
                RIPFACES.add(f)
            filled[g] += 1
bm.normal_update()
for GAP, KEYS, MOVE in ((TAILGAP, ("btail",), "wing"), (LEGGAP, ("up", "leg"), "wing"), (TLGAP, ("up", "leg"), "btail")):   # 날개 끝 ↔ 꽁지 · 다리 실제 틈: 그 부위 정점 KD 에서 가까운 날개 정점을 바깥으로
    if GAP <= 0:
        continue
    TAILGAP = GAP
    imw = mw.inverted()
    tails = [v for v in bm.verts if part.get(v, "").startswith(KEYS)]
    kdt = KDTree(len(tails))
    for i, v in enumerate(tails):
        kdt.insert(mw @ v.co, i)
    kdt.balance()
    moved_t = 0
    for v in bm.verts:
        if not part.get(v, "").startswith(MOVE):
            continue
        p = mw @ v.co
        q, _, d = kdt.find(p)
        if q is not None and d < TAILGAP:
            dirv = (p - q).normalized() if d > 1e-6 else Vector((0, 0, 1))
            v.co = imw @ (p + dirv * (TAILGAP - d))
            moved_t += 1
    print(f"[bridges] {'날개' if MOVE == 'wing' else '꽁지'} ↔ {'꽁지' if KEYS[0] == 'btail' else '다리'} 틈 {TAILGAP * 100:.1f} cm: 옮긴 정점 {moved_t}")
openb = [e for e in bm.edges if e.is_boundary]
post = defaultdict(list)
for e in bm.edges:
    L = (mw @ e.verts[0].co - mw @ e.verts[1].co).length
    a, b = part.get(e.verts[0], "torso"), part.get(e.verts[1], "torso")
    _XB[0] = abs(((mw @ e.verts[0].co).x + (mw @ e.verts[1].co).x) / 2)
    if is_bridge(a, b, L, ((mw @ e.verts[0].co).z + (mw @ e.verts[1].co).z) / 2):   # 자르기 전과 같은 규칙(12-02 늪새 전까지는 짧은 왼 ↔ 오 · 같은 쪽 위 ↔ 아래를 세지 않았다)
        post[" ↔ ".join(sorted((a, b)))].append(L)
print(f"[bridges] 자른 뒤 남은 잇는 긴 모서리 {sum(len(v) for v in post.values())}(막은 가운데 점은 그 무리 부위로 셈) " +
      " · ".join(f"{k} {len(v)}({max(v) * 1000:.0f} mm)" for k, v in sorted(post.items(), key=lambda kv: -len(kv[1]))))
mix = 0
for f in bm.faces:
    gg = set(group_of(v) for v in f.verts)
    if len(gg) > 1 and any(group_of(v) == "body" for v in f.verts) and any(group_of(v) != "body" for v in f.verts):
        L = max((mw @ e.verts[0].co - mw @ e.verts[1].co).length for e in f.edges)
        if L >= MINLEN:
            mix += 1
print(f"[bridges] 고리 {len(loops)} · 닫히지 않은 걸음 {len(OPEN_WALKS)} · 다리 · 머리 ↔ 몸통을 함께 쓰는 긴 면 {mix}")
print(f"[bridges] 남은 열린 모서리 {len(openb)}(가장 긴 {max(((mw @ e.verts[0].co - mw @ e.verts[1].co).length for e in openb), default=0) * 1000:.0f} mm)")
bm.to_mesh(ob.data)
if LIFT and PIVOT is not None:
    import math
    from mathutils import Matrix
    R = Matrix.Translation(PIVOT) @ Matrix.Rotation(math.radians(-30), 4, "X") @ Matrix.Translation(-PIVOT)
    inv = mw.inverted()
    tb = bmesh.new()
    tb.from_mesh(ob.data)
    # 부위 표는 bm 정점 기준이라 같은 차례(to_mesh 는 차례를 지킨다)로 옮긴다
    labs = [part.get(v, "torso") for v in bm.verts]
    tb.verts.ensure_lookup_table()
    moved = 0
    for v, lb in zip(tb.verts, labs):
        if lb in ("legFL", "upFL"):
            v.co = inv @ (R @ (mw @ v.co))
            moved += 1
    tme = bpy.data.meshes.new("lift")
    tb.to_mesh(tme)
    tb.free()
    tob = bpy.data.objects.new("lift", tme)
    tob.matrix_world = mw.copy()
    for m in ob.data.materials:
        tme.materials.append(m)
    bpy.context.scene.collection.objects.link(tob)
    bpy.ops.object.select_all(action="DESELECT")
    tob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(LIFT), export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
    bpy.data.objects.remove(tob)
    print(f"[bridges] 시험 자세: 앞왼다리 정점 {moved} 를 30° 듦 → {LIFT}")
if SPREAD:
    import math
    from mathutils import Matrix
    inv = mw.inverted()
    tb = bmesh.new()
    tb.from_mesh(ob.data)
    labs = [part.get(v, "torso") for v in bm.verts]
    tb.verts.ensure_lookup_table()
    moved = Counter()
    for s in ("L", "R"):
        idx = [i for i, lb in enumerate(labs) if lb in ("legH" + s, "upH" + s)]
        if not idx:
            continue
        ws = [mw @ tb.verts[i].co for i in idx]
        if s in THIGH:
            piv = THIGH[s]
        else:
            top = sorted(ws, key=lambda w: -w.z)[:max(1, len(ws) // 10)]
            piv = sum(top, Vector()) / len(top)
        low = min(ws, key=lambda w: w.z)
        best = None
        if SCISSOR:   # 걷기 꼴: 왼다리 앞 · 오른다리 뒤로 20° (앞 = -Y)
            best = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(-20 if s == "L" else 20), 4, "X") @ Matrix.Translation(-piv)
        for sg in (() if SCISSOR else (1, -1)):   # 발끝이 가운데에서 멀어지는 쪽으로 돌린다
            R = Matrix.Translation(piv) @ Matrix.Rotation(math.radians(15 * sg), 4, "Y") @ Matrix.Translation(-piv)
            if best is None or abs((R @ low).x) > abs((best @ low).x):
                best = R
        for i, w in zip(idx, ws):
            tb.verts[i].co = inv @ (best @ w)
        moved[s] = len(idx)
    tme = bpy.data.meshes.new("spread")
    tb.to_mesh(tme)
    tb.free()
    tob = bpy.data.objects.new("spread", tme)
    tob.matrix_world = mw.copy()
    for m in ob.data.materials:
        tme.materials.append(m)
    bpy.context.scene.collection.objects.link(tob)
    bpy.ops.object.select_all(action="DESELECT")
    tob.select_set(True)
    bpy.ops.export_scene.gltf(filepath=os.path.abspath(SPREAD), export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True)
    bpy.data.objects.remove(tob)
    print(f"[bridges] 시험 자세: {'걷기 꼴(왼 앞 · 오른 뒤 20°)' if SCISSOR else '두 다리 15° 씩 벌림'}(정점 {dict(moved)}) → {SPREAD}")
bm.free()
print(f"[bridges] 지운 면 {len(faces)} · 막은 무리 {dict(filled)}(다리 · 머리 · 몸통 — 무리마다 따로)")
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=SRC, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(SRC)[0] + ".blend")
print(f"[bridges] 저장 {SRC} 면 {len(ob.data.polygons)}")
