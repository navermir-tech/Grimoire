"""마법탑 2판 — 들어가 사는 큰 탑(docs/art/tower-interior.md). 평면 자료는 Scripts/Tutorial/tower2_plan.py 하나.

층마다 따로 메시(컬링 · 스트리밍): 바깥벽 띠(창 · 발코니 문 · 정문 구멍, 버팀벽 · 층 띠 · 발코니) · 바닥(회랑 돌 · 방 나무 · 천장 보) ·
안벽(회랑 고리벽 · 칸막이 · 옆문) · 아트리움 난간. 그리고 나선 대계단 · 관측층 · 망루 · 현관 · 혼천의 · 대홀 빛 구.
충돌은 따로 낮은 면 메시(SM_Tower2_Collision_*) — 언리얼에서 숨기고 복잡 충돌을 단순으로 쓴다(BUG-013: 볼록 껍질이 속을 채우지 않게).

좌표: 평면 자료는 +Y = 북. 블렌더 +Y 는 언리얼 −Y 로 가므로(glTF) 여기서 Y 를 뒤집어 짓는다 — 각은 A(도) = −라디안.
"""
import math
import os
import sys

import bmesh
from mathutils import Matrix, Vector

from kit_common import (panel_xz, ico, Kit, Opening, T, R, S, set_stone_detail, circle_outline, arch_half, arch_height, arch_outline, ashlar_ring, ashlar_wall, box, cylinder, frame_xz, lathe,
                        polar, prism, rect_half, resample_star, ring_band, sphere, stone_block, torus)
import kit_exterior as KE

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "Scripts", "Tutorial"))
import tower2_plan as P  # noqa: E402

FLOOR_IDS = [f[0] for f in P.FLOORS]
DOOR_HALF = 2.3            # 정문 구멍 반폭(현관 안 폭과 맞춘다)
DOME_H = 4.2               # 관측층 돔 높이
DOOR_TOP = 6.2


def A(deg):
    return -math.radians(deg)


def pol(r, deg, z=0.0):
    return polar(r, A(deg), z)


def xy(r, deg):
    a = A(deg)
    return (r * math.cos(a), r * math.sin(a))


def ccw(points):
    s = sum(points[i][0] * points[(i + 1) % len(points)][1] - points[(i + 1) % len(points)][0] * points[i][1] for i in range(len(points)))
    return points if s > 0 else list(reversed(points))


def sector(r0, r1, a0, a1, z0, z1, step=4.0):
    """부채꼴 고리 조각 기둥(평면 각 a0 < a1)"""
    n = max(2, int(math.ceil((a1 - a0) / step)))
    outer = [xy(r1, a0 + (a1 - a0) * i / n) for i in range(n + 1)]
    inner = [xy(r0, a1 - (a1 - a0) * i / n) for i in range(n + 1)] if r0 > 1e-3 else [(0.0, 0.0)]
    return prism(ccw(outer + inner), z0, z1)


def hexa(b, t):
    """밑 네 점 · 위 네 점(같은 순서)으로 닫힌 육면체 — 비탈 · 기운 난간"""
    bm = bmesh.new()
    vb = [bm.verts.new(p) for p in b]
    vt = [bm.verts.new(p) for p in t]
    bm.faces.new(vb)
    bm.faces.new(list(reversed(vt)))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((vb[j], vb[i], vt[i], vt[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def floor_z(fid):
    return P.FLOOR_Z[fid]


def band_top(fid):
    """이 층 바깥벽 띠의 꼭대기(다음 층 바닥)"""
    i = FLOOR_IDS.index(fid)
    return P.FLOOR_Z[FLOOR_IDS[i + 1]] if i + 1 < len(FLOOR_IDS) else P.ROOF_Z


def rooms(fid):
    return [r for r in P.ROOMS if r["floor"] == fid]


UP_WINDOWS = {"UP1": [65.0, 245.0, 335.0], **{f"UP{k}": [20.0, 65.0, 110.0, 200.0, 245.0, 290.0, 335.0] for k in (2, 3, 4)}}   # 망루(150°) · 테라스 문을 피해


def windows(fid):
    """[(각, 종류)] — 발코니 문 자리는 뺀다"""
    if fid in UP_WINDOWS:
        return [(a, "arch" if k % 2 == 0 else "round") for k, a in enumerate(UP_WINDOWS[fid])]
    out = []
    for r in rooms(fid):
        for k, a in enumerate(r.get("windows", [])):
            if r.get("balcony") is not None and abs(((a - r["balcony"]) + 180) % 360 - 180) < 1e-3:
                continue
            kind = "grand" if r.get("grand") else ("arch" if fid == "F1" or k % 2 == 0 else "round")
            out.append((a, kind))
    return out


def balconies(fid):
    return [r["balcony"] for r in rooms(fid) if r.get("balcony") is not None]


def terrace_doors(fid):
    """윗탑 1층에서 옥상 테라스로 나가는 문(발코니 문과 같은 구멍, 발코니 판은 없다)"""
    return list(P.TERRACE_DOORS) if fid == "UP1" else []


def holes(fid):
    """바깥벽 구멍 [(각, 반폭 m, 아래 z, 위 z)] — 뒤 막이벽(backing)이 비울 자리"""
    z0 = floor_z(fid)
    out = []
    for a, kind in windows(fid):
        w, spring, sill = win_spec(fid, kind)
        top = w if kind == "round" else arch_height(w, spring)
        out.append((a, w / 2 + 0.05, z0 + sill, z0 + sill + top + 0.05))
    for a in balconies(fid) + terrace_doors(fid):
        out.append((a, BDOOR["w"] / 2 + 0.05, z0, z0 + arch_height(BDOOR["w"], BDOOR["spring"]) + 0.05))
    if fid == "F1":
        out.append((0.0, DOOR_HALF + 0.05, 0.0, DOOR_TOP + 0.05))
    return out


def backing(kit, r0, r1, z0, z1, hole_list, step=3.0, mat="StoneIn"):
    """마름돌 줄 사이 틈으로 빛이 새지 않게 벽 속에 숨긴 막이 띠 — 구멍 자리는 비운다"""
    n = int(360 / step)
    rm = (r0 + r1) / 2
    for k in range(n):
        a0, a1 = step * k, step * (k + 1)
        mid = (a0 + a1) / 2
        cuts = []
        for a, half, zb, zt in hole_list:
            if abs(((mid - a) + 180) % 360 - 180) < math.degrees(half / rm) + step / 2:
                cuts.append((max(zb, z0), min(zt, z1)))
        segs, cur = [], z0
        for zb, zt in sorted(cuts):
            if zb > cur + 0.02:
                segs.append((cur, zb))
            cur = max(cur, zt)
        if cur < z1 - 0.02:
            segs.append((cur, z1))
        for zb, zt in segs:
            kit.add(sector(r0, r1, a0, a1, zb, zt, step), T(), mat)


WIN = {"F1": dict(w=1.6, spring=3.4, sill=1.6), "UP": dict(w=1.2, spring=1.9, sill=1.0),
       "grand": dict(w=2.8, spring=5.0, sill=0.9)}    # 대홀 창가의 큰 아치 창(콘셉트 대홀 — 바닥 가까이에서 2층 바닥 밑까지)
ROUND = dict(w=1.15, sill=1.5)
BDOOR = dict(w=1.4, spring=2.1)


def win_spec(fid, kind):
    if kind == "round":
        return ROUND["w"], None, ROUND["sill"]
    s = WIN["grand"] if kind == "grand" else (WIN["F1"] if fid == "F1" else WIN["UP"])
    return s["w"], s["spring"], s["sill"]


def kit_kind(kind):
    """키트 창 함수가 아는 종류 — 큰 아치 창은 뾰족 아치"""
    return "arch" if kind == "grand" else kind


def window_trim(kit, M, kind, w, spring, depth):
    """콘셉트의 금빛 창 장식(3판 아트 톤): 돌테 바깥 놋쇠 띠 + 아치 머리 트레이서리(둥근 고리, 큰 창은 세잎 + 가운데 기둥 머리).
    M = 창 아래 가운데(벽 바깥면), 로컬 +X 바깥. 놋쇠 띠는 굵은 메시, 트레이서리는 가는 메시"""
    B = KE.BORDER
    if kind == "round":
        c = (0.0, w / 2)
        outer = resample_star(circle_outline(w / 2 + B + 0.09, w / 2, 48), c, 64)
        inner = resample_star(circle_outline(w / 2 + B + 0.01, w / 2, 48), c, 64)
    else:
        c = (0.0, spring * 0.55)
        outer = resample_star(arch_outline(w + 2 * B + 0.18, spring, 32), c, 64)
        inner = resample_star(arch_outline(w + 2 * B + 0.02, spring, 32), c, 64)
    kit.add(frame_xz(outer, inner, 0.0, 0.05), M @ R(-90), "Brass")
    if kind == "round":
        return
    top = arch_height(w, spring)
    head = spring + (top - spring) * 0.42
    x = -depth * 0.55
    kit.thin = True
    rad = w * (0.2 if kind != "grand" else 0.15)
    kit.add(torus(rad, 0.035, 32, 6), M @ T(x, 0, head) @ R(0, 0, 90), "Stone", smooth=True)
    if kind == "grand":
        for dy, dz in ((-rad * 1.7, -rad * 0.9), (rad * 1.7, -rad * 0.9)):
            kit.add(torus(rad * 0.8, 0.03, 28, 6), M @ T(x, dy, head + dz) @ R(0, 0, 90), "Stone", smooth=True)
        for dy in (-w / 4, w / 4):                                   # 두 갈래 창(세로 기둥 둘)
            kit.add(box(0.06, 0.06, spring - 0.1, center_z=False), M @ T(x, dy, 0.05), "Stone")
    kit.thin = False


def door_frame(kit, M, w, spring, depth):
    """벽 바깥면의 문 테(유리 없음) — M = 문 아래 가운데, 로컬 +X 바깥"""
    outer = resample_star(arch_outline(w + 2 * KE.BORDER, spring, 32), (0.0, spring * 0.55), 64)
    inner = resample_star(arch_outline(w, spring, 32), (0.0, spring * 0.55), 64)
    kit.add(frame_xz(outer, inner, -depth, 0.09), M @ R(-90), "Stone")
    kit.add(box(depth + 0.1, w + 0.1, 0.06), M @ T(-depth / 2, 0, 0.0), "StoneDark")     # 문턱


# ─────────────── 바깥벽 ───────────────

def build_shell(fid):
    kit = Kit(f"SM_Tower2_Shell_{fid}")
    z0, z1 = floor_z(fid), band_top(fid)
    depth = P.wall_t(z0 + 0.5)
    ops = []
    for a, kind in windows(fid):
        w, spring, sill = win_spec(fid, kind)
        ops.append(KE.win_opening(A(a), z0 + sill, kit_kind(kind), w, spring if spring else 1.5))
    for a in balconies(fid) + terrace_doors(fid):
        ops.append(Opening(A(a), z0, arch_half(BDOOR["w"], BDOOR["spring"]), arch_half(BDOOR["w"] + 2 * KE.BORDER, BDOOR["spring"]), arch_height(BDOOR["w"] + 2 * KE.BORDER, BDOOR["spring"])))
    ri = P.r_in(z0 + 0.5)
    backing(kit, ri + 0.25, ri + 0.45, z0, z1, holes(fid), mat="StoneDark")
    if fid == "F1":
        door = Opening(0.0, 0.0, rect_half(2 * DOOR_HALF, DOOR_TOP), rect_half(2 * DOOR_HALF, DOOR_TOP), DOOR_TOP)
        ops.append(door)
        ashlar_ring(kit, lambda z: P.r_out(z) + 0.1, 0.0, 0.55, depth + 0.1, openings=[door], mat="StoneDark", block=(1.1, 1.6), course=(0.55, 0.55))
        ashlar_ring(kit, P.r_out, 0.55, z1, depth, openings=ops)
    else:
        ashlar_ring(kit, P.r_out, z0, z1, depth, openings=ops, block=(0.8, 1.3))
    # 단(바깥벽이 안으로 들어가는 높이) — 남색 슬레이트 비탈 갓 + 놋쇠 띠(콘셉트의 층층 줄어듦)
    r_low, r_up = P.r_out(z0 - 0.05), P.r_out(z0 + 0.05)
    step_in = fid != "F1" and r_low > r_up + 0.2 and fid != "UP1"
    if step_in:
        prof = [(r_up - 0.2, z0 + 0.45), (r_up + 0.05, z0 + 0.45), (r_low + 0.2, z0 + 0.02), (r_low + 0.2, z0 - 0.14), (r_up - 0.2, z0 - 0.14)]
        kit.add(lathe(prof, 192), mat="Slate", uv_scale=1.5)
        kit.add(torus(r_low + 0.2, 0.05, 192, 6), T(0, 0, z0 - 0.04), "Brass", smooth=True)
        for k in range(64):                                 # 단 밑 까치발
            a = 360.0 * k / 64
            kit.add(stone_block(0.4, 0.24, 0.32, kit.rng, bevel=0.03), pol(r_low + 0.05, a, z0 - 0.34), "Stone")
    # 층 띠(이 띠의 아래 끝 — 1층은 7 m 띠를 2층이 짓는다)
    if fid != "F1" and not step_in:
        r = P.r_out(z0)
        prof = [(r - 0.3, z0 - 0.16), (r + 0.02, z0 - 0.16), (r + 0.1, z0 - 0.06), (r + 0.16, z0 - 0.06), (r + 0.16, z0 + 0.1), (r + 0.06, z0 + 0.16), (r - 0.3, z0 + 0.16)]
        gaps = [a for a in balconies(fid) + terrace_doors(fid)]
        if gaps:
            # 발코니 문 앞에서 끊는다(문턱과 겹치지 않게)
            pts = sorted(((a - 6) % 360, (a + 6) % 360) for a in gaps)
            edges = []
            for k, (g0, g1) in enumerate(pts):
                n0 = pts[(k + 1) % len(pts)][0]
                span = (n0 - g1) % 360 or 360
                edges.append((g1, g1 + span))
            for e0, e1 in edges:
                kit.add(lathe(prof, max(8, int((e1 - e0) / 2)), arc=math.radians(e1 - e0), start=A(e1)), mat="Stone")
        else:
            kit.add(lathe(prof, 160), mat="Stone")
    # 창 · 발코니 문 테
    for a, kind in windows(fid):
        w, spring, sill = win_spec(fid, kind)
        z = z0 + sill
        r = P.r_out(z + 1.0)
        kit.thin = True     # 창살 · 유리는 가늘다 — 나나이트 없는 「_Thin」 메시로(검수: 칼날처럼 튀어나옴)
        KE.window(kit, pol(r, a, z), kit_kind(kind), w, spring if spring else 1.5, depth=depth + 0.02, glass="GlassClear")   # 테가 벽 두께를 다 덮는다(둘레 돌 어긋남 가림)
        window_trim(kit, pol(r, a, z), kind, w, spring, depth)
        if fid != "F1" and kind == "arch" and int(a) % 2 == 0:
            KE.flower_box(kit, pol(r + 0.02, a, z - 0.12), w + 0.3)      # 창 밑 꽃 상자(콘셉트 — 층마다 꽃)
        kit.thin = False
    for a in balconies(fid) + terrace_doors(fid):
        r = P.r_out(z0 + 1.0)
        door_frame(kit, pol(r, a, z0), BDOOR["w"], BDOOR["spring"], depth)
        if a in balconies(fid):
            balcony(kit, pol(P.r_out(z0), a, z0))
    if fid == "F1":
        buttresses(kit)
    if fid == "F6":
        # 옥상 테라스 밑 처마 받침돌(콘셉트의 층층 까치발)
        zt = band_top(fid)
        for k in range(64):
            a = 360.0 * k / 64
            r = P.r_out(zt - 0.5)
            kit.add(stone_block(0.55, 0.3, 0.32, kit.rng, bevel=0.03), pol(r + 0.15, a, zt - 0.95), "Stone")
            kit.add(stone_block(0.9, 0.34, 0.22, kit.rng, bevel=0.03), pol(r + 0.35, a, zt - 0.65), "Stone")
    return kit.build_split()


BIG_BUTTRESS = [45.0, 140.0, 235.0, 290.0]     # 창 사이 — 콘셉트 밑동의 크게 벌어진 버팀벽 넷


def buttresses(kit):
    """1층 둘레 큰 버팀벽 넷(단마다 좁아지며 2층 위 단까지) + 사이사이 작은 버팀벽"""
    r = P.r_out(0)
    k_ = P.FLOOR_Z["F3"] / 11.5          # 2판에서 정한 단 높이(3층 바닥 11.5 m)를 지금 3층 바닥에 맞춘다
    for a in BIG_BUTTRESS:
        wdt = 1.9
        for step, (dx, h, wdt) in enumerate([(3.8, 2.6, 2.1), (2.9, 5.2, 1.9), (2.0, 7.8, 1.7), (1.1, 10.2, 1.5), (0.55, 11.5, 1.2)]):
            z0 = [0.0, 2.6, 5.2, 7.8, 10.2][step] * k_
            h = h * k_
            kit.add(stone_block(dx + 0.5, wdt, h - z0 - 0.01, kit.rng, bevel=0.05), pol(r + dx / 2 - 0.25, a, (z0 + h) / 2), "Stone")
            kit.add(box(dx + 0.6, wdt + 0.12, 0.16, bevel=0.03), pol(r + dx / 2 - 0.2, a, h + 0.07) @ R(0, 0, -18), "StoneDark")
        kit.add(stone_block(4.4, 2.2, 0.5, kit.rng, bevel=0.05), pol(r + 1.7, a, 0.25), "StoneDark")       # 밑 받침
    avoid = [0.0] + BIG_BUTTRESS + [a for a, _ in windows("F1")] + [a for a, _ in windows("F2")] + balconies("F2")
    for k in range(16):
        a = 360.0 * k / 16 + 11.25
        if abs(((a + 180) % 360) - 180) < 22 or any(abs(((a - b) + 180) % 360 - 180) < 8 for b in avoid):
            continue
        for step, (dx, h, wdt) in enumerate([(1.2, 3.0, 0.9), (0.7, 6.2, 0.8), (0.35, 8.4, 0.7)]):
            z0 = [0.0, 3.0, 6.2][step] * k_
            h = h * k_
            kit.add(stone_block(dx + 0.4, wdt, h - z0 - 0.01, kit.rng, bevel=0.04), pol(r + dx / 2 - 0.2, a, (z0 + h) / 2), "Stone")
            kit.add(box(dx + 0.5, wdt + 0.1, 0.14, bevel=0.03), pol(r + dx / 2 - 0.15, a, h + 0.06) @ R(0, 0, -16), "StoneDark")


def balcony(kit, M, radius=2.0):
    """걸어 나갈 수 있는 반원 돌 발코니(문 앞) — 받침돌 · 철 난간 · 놋쇠 띠 · 꽃 상자. M = 벽 바깥면 문 아래, +X 바깥"""
    n = 20
    pts = [(-0.05, -radius)] + [(radius * math.cos(-math.pi / 2 + math.pi * i / n), radius * math.sin(-math.pi / 2 + math.pi * i / n)) for i in range(1, n)] + [(-0.05, radius)]
    kit.add(prism(pts, -0.25, 0.0), M, "Stone")
    kit.add(prism([(x * 0.96, y * 0.96) for x, y in pts], 0.0, 0.02), M, "Flagstone")
    for k, y in enumerate((-1.2, -0.45, 0.45, 1.2)):
        kit.add(stone_block(0.9, 0.3, 0.6, kit.rng, bevel=0.03), M @ T(0.4, y, -0.55) @ R(0, 0, 22), "Stone")
    kit.thin = True
    for i in range(n + 1):
        a = -math.pi / 2 + math.pi * i / n
        kit.add(box(0.04, 0.04, 1.05, center_z=False), M @ T((radius - 0.1) * math.cos(a), (radius - 0.1) * math.sin(a), 0.0), "Iron")
    kit.add(torus(radius - 0.1, 0.035, 40, 6, arc=math.pi), M @ R(-90) @ T(0, 0, 1.05), "Brass", smooth=True)
    kit.add(torus(radius - 0.1, 0.02, 40, 6, arc=math.pi), M @ R(-90) @ T(0, 0, 0.55), "Iron", smooth=True)
    KE.flower_box(kit, M @ T(radius - 0.04, 0, 0.88), 1.4)
    kit.thin = False


# ─────────────── 바닥 · 천장 ───────────────

def build_floor(fid):
    kit = Kit(f"SM_Tower2_Floor_{fid}")
    z = floor_z(fid)
    ri = max(P.r_in(z + 0.5), P.r_in(z - 0.5)) + 0.12     # 단이 들어가는 층은 아래층 방 끝까지 덮는다
    if fid == "F1":
        kit.add(cylinder(P.r_out(0) - 0.2, 0.3 + P.F1_RAISE, 96), T(0, 0, -0.3), "Flagstone", uv_scale=0.8)
        kit.add(ring_band(P.GALLERY_R + 0.3, P.GALLERY_R + 0.45, P.F1_RAISE, P.F1_RAISE + 0.02, 96), T(), "Brass")        # 대홀 가장자리 놋쇠 띠
        return kit.build_split()
    if fid == "OBS":
        hole = obs_stair_hole()
        for r0, r1, mat in ((3.0, P.STAIR_R0, "Flagstone"), (P.STAIR_R0, P.STAIR_R1 + 0.1, "Flagstone"), (P.STAIR_R1 + 0.1, P.OBS_GLASS_R, "Wood"), (P.OBS_GLASS_R, P.OBS_BALCONY_R + 0.1, "Flagstone")):
            for k in range(72):
                a0, a1 = 5.0 * k, 5.0 * (k + 1)
                if r0 >= P.STAIR_R0 - 1e-3 and r1 <= P.STAIR_R1 + 0.11 and in_arc((a0 + a1) / 2, hole):
                    continue
                kit.add(sector(r0, r1, a0, a1, z - P.SLAB_T, z, 5.0), T(), mat)
        kit.add(cylinder(3.02, 0.06, 64), T(0, 0, z - 0.12), "GlassClear")                     # 아트리움 위 유리 천창
        kit.add(torus(3.05, 0.08, 64, 8), T(0, 0, z - 0.02), "Brass", smooth=True)
        for k in range(8):
            kit.add(box(6.0, 0.08, 0.1), T(0, 0, z - 0.06) @ R(22.5 * k), "Brass")
        corbels(kit, P.OBS_BALCONY_R - 0.3, z - P.SLAB_T, 60)
        return kit.build_split()
    if fid == "UP1":
        # 윗탑 회랑 + 옥상 테라스(6층 지붕) — 테라스 난간 · 아래 6층 천장 보
        kit.add(ring_band(P.ATRIUM_R, P.R_UPPER, z - P.SLAB_T, z, 96), T(), "Flagstone")
        kit.add(ring_band(P.R_UPPER, P.TERRACE_R + 0.35, z - P.SLAB_T, z, 160), T(), "Flagstone", uv_scale=0.8)
        balustrade(kit, P.TERRACE_R, z)
        _beams(kit, "F6", z)
        return kit.build_split()
    if fid.startswith("UP"):
        kit.add(ring_band(P.ATRIUM_R, ri, z - P.SLAB_T, z, 96), T(), "Flagstone")
        return kit.build_split()
    # 회랑(돌) + 방(나무 마루), 아래는 천장 보
    kit.add(ring_band(P.ATRIUM_R, P.GALLERY_R + 0.25, z - P.SLAB_T, z, 96), T(), "Flagstone")
    kit.add(ring_band(P.GALLERY_R + 0.25, ri, z - P.SLAB_T, z, 128), T(), "Wood", uv_scale=1.4)
    prof = [(P.ATRIUM_R + 0.05, z - P.SLAB_T - 0.35), (P.ATRIUM_R - 0.12, z - P.SLAB_T - 0.35), (P.ATRIUM_R - 0.12, z - 0.2), (P.ATRIUM_R - 0.04, z - 0.12), (P.ATRIUM_R - 0.04, z + 0.02), (P.ATRIUM_R + 0.05, z + 0.02)]
    kit.add(lathe(prof, 128), mat="StoneIn")                                                      # 회랑 가장자리 돌림띠
    _beams(kit, FLOOR_IDS[FLOOR_IDS.index(fid) - 1], z)
    return kit.build_split()


def _beams(kit, below, z):
    """아래층 방 천장 보"""
    ri = P.r_in(floor_z(below) + 0.5) + 0.12
    for r in rooms(below):
        n = max(2, int((r["a1"] - r["a0"]) / 9))
        for i in range(1, n):
            a = r["a0"] + (r["a1"] - r["a0"]) * i / n
            L = ri - P.GALLERY_R - 0.4
            kit.add(box(L, 0.24, 0.3, bevel=0.02), pol(P.GALLERY_R + 0.3 + L / 2, a, z - P.SLAB_T - 0.15), "Wood")


def corbels(kit, r, z, count):
    for k in range(count):
        a = 360.0 * k / count
        kit.add(stone_block(0.6, 0.26, 0.3, kit.rng, bevel=0.03), pol(r - 0.4, a, z - 0.18), "Stone")
        kit.add(stone_block(0.35, 0.22, 0.3, kit.rng, bevel=0.03), pol(r - 0.65, a, z - 0.45), "Stone")


# ─────────────── 안벽 · 난간 ───────────────

def in_arc(a, arc):
    a0, a1 = arc
    return (a - a0) % 360 <= (a1 - a0)


def build_walls(fid):
    kit = Kit(f"SM_Tower2_Walls_{fid}")
    z0 = floor_z(fid)
    z1 = band_top(fid) - P.SLAB_T
    spring = 2.9 if fid == "F1" else 2.3
    if not rooms(fid):
        balustrade(kit, P.ATRIUM_R + 0.12, z0, P.landings().get(fid))
        return kit.build_split()
    # 회랑 고리벽(방 안쪽 벽) — 방마다 문, 대홀 창가는 큰 둥근 아치(3판 Q238 — 대홀이 바깥벽 큰 아치 창에 닿게)
    ops = []
    door_holes = []
    frames = []
    for r in rooms(fid):
        if r.get("hall"):
            w, sp, rise = bay_arch(r)
            ops.append(Opening(A((r["a0"] + r["a1"]) / 2), z0, arch_half(w, sp, pointed=False), arch_half(w + 0.9, sp, pointed=False), sp + (w + 0.9) / 2))
            door_holes.append(((r["a0"] + r["a1"]) / 2, w / 2 + 0.05, z0, z0 + rise + 0.05))
            frames.append(((r["a0"] + r["a1"]) / 2, w, sp, 0.9, False))
            continue
        w = r["door"]["w"]
        sp = 3.4 if w > 3 else spring
        ops.append(Opening(A(r["door"]["at"]), z0, arch_half(w, sp), arch_half(w + 0.5, sp), arch_height(w + 0.5, sp)))
        door_holes.append((r["door"]["at"], w / 2 + 0.05, z0, z0 + arch_height(w, sp) + 0.05))
        frames.append((r["door"]["at"], w, sp, 0.5, True))
    ashlar_ring(kit, lambda z: P.GALLERY_R + P.INNER_T / 2, z0, z1, P.INNER_T, openings=ops, mat="StoneIn", block=(0.7, 1.2), course=(0.38, 0.46))
    backing(kit, P.GALLERY_R - 0.1, P.GALLERY_R + 0.1, z0, z1, door_holes)
    for at_, w, sp, border, pointed in frames:
        M = pol(P.GALLERY_R - P.INNER_T / 2, at_, z0) @ R(180)
        outer = resample_star(arch_outline(w + border, sp, 32, pointed=pointed), (0.0, sp * 0.55), 64)
        inner = resample_star(arch_outline(w, sp, 32, pointed=pointed), (0.0, sp * 0.55), 64)
        kit.add(frame_xz(outer, inner, -P.INNER_T - 0.04, 0.08), M @ R(-90), "StoneIn")      # 테가 벽 두께를 다 덮는다
    # 칸막이(방 경계) — 옆문(links)
    bounds = {}
    for r in rooms(fid):
        bounds[round(r["a0"] % 360, 3)] = r
    r_start = P.GALLERY_R + P.INNER_T / 2
    for a, r in bounds.items():
        L = P.r_in(z0 + 0.5) - r_start + 0.1
        links = [l % 360 for l in r.get("links", [])] + [l % 360 for rr in rooms(fid) for l in rr.get("links", [])]
        ops = []
        if any(abs(((a - l) + 180) % 360 - 180) < 0.5 for l in links):
            ops.append(Opening(r_start + L * 0.45, z0, arch_half(1.4, spring), arch_half(1.8, spring), arch_height(1.8, spring)))
        ashlar_wall(kit, L, z0, z1, P.PART_T, x0=r_start, openings=ops, M=pol(0, a, 0), mat="StoneIn", block=(0.6, 1.1), course=(0.38, 0.46))
        M = pol(0, a, 0)
        if ops:                                   # 칸막이 속 막이(옆문 비움)
            mid = ops[0].at
            kit.add(box(mid - 0.8 - r_start, 0.14, z1 - z0, center_z=False), M @ T((r_start + mid - 0.8) / 2, 0, z0), "StoneIn")
            kit.add(box(r_start + L - mid - 0.8, 0.14, z1 - z0, center_z=False), M @ T((mid + 0.8 + r_start + L) / 2, 0, z0), "StoneIn")
            kit.add(box(1.6, 0.14, z1 - z0 - 2.6, center_z=False), M @ T(mid, 0, z0 + 2.6), "StoneIn")
        else:
            kit.add(box(L, 0.14, z1 - z0, center_z=False), M @ T(r_start + L / 2, 0, z0), "StoneIn")
    # 아트리움 난간(2층부터) — 계단 층계참에서 끊는다
    if fid != "F1":
        land = P.landings().get(fid)
        balustrade(kit, P.ATRIUM_R + 0.12, z0, land)
    return kit.build_split()


def bay_arch(room):
    """대홀 창가 아치(폭 m, 기둥 높이, 꼭대기) — 회랑 고리벽에서 방 부채꼴 폭의 85 %, 둥근 아치가 2층 바닥 밑에 닿게"""
    w = 2 * P.GALLERY_R * math.sin(math.radians((room["a1"] - room["a0"]) / 2)) * 0.85
    top = P.FLOOR_H[room["floor"]] - P.SLAB_T - 0.55
    sp = top - w / 2
    return w, sp, top


def balustrade(kit, r, z, gap=None):
    """돌 난간(받침 · 동자기둥 · 손잡이) — gap(각 범위)은 비운다"""
    if gap:
        g0, g1 = gap
        a0, a1 = g1 % 360, (g1 % 360) + (360 - (g1 - g0))
    else:
        a0, a1 = 0.0, 360.0
    span = a1 - a0
    segs = max(8, int(span / 1.5))
    kit.add(ring_band(r - 0.15, r + 0.15, z, z + 0.16, segs, arc=math.radians(span), start=A(a1)), T(), "StoneIn")
    kit.add(ring_band(r - 0.17, r + 0.17, z + 0.95, z + 1.08, segs, arc=math.radians(span), start=A(a1)), T(), "StoneIn")
    # 동자: 곧은 네모 기둥 + 받침 · 머리(검수: 깎은 동자가 나나이트에서 거꾸로 선 세모 가시로 보였다) — 가는 메시로
    kit.thin = True
    count = int(math.radians(span) * r / 0.3)
    for i in range(1, count):
        a = a0 + span * i / max(count, 1)
        M = pol(r, a, z + 0.16)
        kit.add(box(0.13, 0.13, 0.08, center_z=False), M, "StoneIn")
        kit.add(box(0.085, 0.085, 0.63, center_z=False), M @ T(0, 0, 0.08), "StoneIn")
        kit.add(box(0.13, 0.13, 0.08, center_z=False), M @ T(0, 0, 0.71), "StoneIn")
    kit.thin = False
    for e in (a0, a1):
        kit.add(stone_block(0.34, 0.34, 1.18, kit.rng, bevel=0.03), pol(r, e, z + 0.59), "StoneIn")


# ─────────────── 나선 대계단 ───────────────

def build_stair():
    kit = Kit("SM_Tower2_Stair")
    r0, r1 = P.STAIR_R0, P.STAIR_R1
    for lo, hi, a0, a1, z0, z1 in P.stair_flights():
        n = int(round((z1 - z0) / P.STEP_RISE))
        for k in range(n):
            s0 = a0 + (a1 - a0) * k / n
            s1 = a0 + (a1 - a0) * (k + 1) / n
            top = z0 + (z1 - z0) * (k + 1) / n
            kit.add(sector(r0, r1, s0, s1 + 0.3, top - 0.17, top, 2.0), T(), "StoneIn")                     # 디딤(실내 돌 — 이끼 없음)
            kit.add(sector(r0, r1, s0, s1 + 0.3, top - P.STEP_RISE - 0.45, top - 0.17, 2.0), T(), "StoneIn")   # 아래 몸
            if k % 2 == 0:
                kit.thin = True
                for rr in (r0 + 0.06, r1 - 0.06):
                    kit.add(box(0.05, 0.05, 1.0, center_z=False), pol(rr, (s0 + s1) / 2, top), "Iron")
                kit.thin = False
        # 손잡이(놋쇠) — 디딤 코를 잇는 선 위 1 m
        kit.thin = True
        for rr in (r0 + 0.06, r1 - 0.06):
            steps = 48
            for i in range(steps):
                t0, t1 = i / steps, (i + 1) / steps
                p0 = Vector((*xy(rr, a0 + (a1 - a0) * t0), z0 + (z1 - z0) * t0 + 1.0 + P.STEP_RISE / 2))
                p1 = Vector((*xy(rr, a0 + (a1 - a0) * t1), z0 + (z1 - z0) * t1 + 1.0 + P.STEP_RISE / 2))
                d = p1 - p0
                M = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("X", "Z").to_matrix().to_4x4()
                kit.add(box(d.length + 0.02, 0.06, 0.06), M, "Brass")
        kit.thin = False
        # 층계참(위층 바닥 높이)
        kit.add(sector(r0, r1 + 0.1, a1 + 0.3, a1 + P.LANDING_DEG, z1 - 0.62, z1, 3.0), T(), "StoneIn")
        kit.add(sector(r0 + 0.05, r1 + 0.05, a1 + 0.3, a1 + P.LANDING_DEG, z1, z1 + 0.02, 3.0), T(), "Flagstone")
    return kit.build_split()


def obs_stair_hole():
    lo, hi, a0, a1, z0, z1 = P.stair_flights()[-1]
    cut = (z1 - z0 - 2.3) / (z1 - z0)
    return ((a0 + (a1 - a0) * cut) % 360, a1 % 360)


# ─────────────── 관측층 · 지붕 · 망루 · 혼천의 ───────────────

OBS_DOORS = [0.0, 90.0, 180.0, 270.0]


def build_obs():
    kit = Kit("SM_Tower2_Obs")
    z0 = P.FLOOR_Z["OBS"]
    zt = P.ROOF_Z - 0.5
    rg = P.OBS_GLASS_R
    # 유리 띠 + 놋쇠 살(문 넷은 아래 2.6 m 를 비운다)
    n = 72
    kit.thin = True
    for k in range(n):
        a = 360.0 * k / n
        kit.add(box(0.12, 0.12, zt - z0, center_z=False), pol(rg, a, z0), "Brass")
    for k in range(n):
        a0, a1 = 360.0 * k / n, 360.0 * (k + 1) / n
        mid = (a0 + a1) / 2
        door = any(abs(((mid - d) + 180) % 360 - 180) < 3.0 for d in OBS_DOORS)
        zb = z0 + (2.6 if door else 0.4)
        kit.add(sector(rg - 0.03, rg + 0.03, a0, a1, zb, zt, 5.0), T(), "GlassClear")
    for zz in (z0 + 2.6, z0 + 4.0):
        kit.add(torus(rg, 0.06, 144, 6), T(0, 0, zz), "Brass", smooth=True)
    kit.thin = False
    for k in range(n):
        a0, a1 = 360.0 * k / n, 360.0 * (k + 1) / n
        mid = (a0 + a1) / 2
        if not any(abs(((mid - d) + 180) % 360 - 180) < 3.0 for d in OBS_DOORS):
            kit.add(sector(rg - 0.18, rg + 0.18, a0, a1, z0, z0 + 0.4, 5.0), T(), "Stone")
    # 윗탑 바깥벽 꼭대기에서 관측층 고리까지 내민 까치발(콘셉트)
    for k in range(48):
        a = 360.0 * k / 48
        kit.add(stone_block(1.8, 0.3, 0.4, kit.rng, bevel=0.03), pol(P.R_UPPER + 0.8, a, z0 - P.SLAB_T - 0.25) @ R(0, 0, -12), "Stone")
    # 처마 · 낮은 돔(남색 슬레이트) · 놋쇠 갈빗대 — 콘셉트 꼭대기의 둥근 유리 방 지붕
    kit.add(cylinder(rg + 1.4, 0.5, 144), T(0, 0, zt), "Slate")
    kit.add(torus(rg + 1.4, 0.1, 144, 8), T(0, 0, zt + 0.25), "Brass", smooth=True)
    corbels(kit, rg + 1.4, zt, 48)
    prof = [(rg + 0.9, zt + 0.5)] + [((rg + 0.9) * math.cos(math.radians(t)), zt + 0.5 + DOME_H * math.sin(math.radians(t))) for t in range(6, 91, 6)]
    kit.add(lathe(prof, 96), mat="Slate", smooth=True, uv_scale=1.4)
    for k in range(12):
        a = 30.0 * k
        pts = [((rg + 0.95) * math.cos(math.radians(t)), zt + 0.52 + DOME_H * math.sin(math.radians(t))) for t in range(0, 91, 10)]
        for (r0, z0_), (r1, z1_) in zip(pts[:-1], pts[1:]):
            p0, p1 = Vector((*xy(r0, a), z0_)), Vector((*xy(r1, a), z1_))
            d = p1 - p0
            if d.length < 1e-3:
                continue
            M = Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("X", "Z").to_matrix().to_4x4()
            kit.add(box(d.length + 0.04, 0.12, 0.1), M, "Brass")
    # 고리 발코니 난간
    rb = P.OBS_BALCONY_R
    t = P.TURRET
    turret_gap = math.degrees(math.asin(min(1.0, (t["radius"] + 0.4) / t["r"])))
    kit.thin = True
    for k in range(120):
        a = 360.0 * k / 120
        if abs(((a - t["angle"]) + 180) % 360 - 180) < turret_gap:
            continue
        kit.add(box(0.05, 0.05, 1.1, center_z=False), pol(rb, a, z0), "Iron")
    arc = 360 - 2 * turret_gap
    start = t["angle"] + turret_gap
    for zz, rad, mat in ((z0 + 1.1, 0.04, "Brass"), (z0 + 0.6, 0.025, "Iron")):
        kit.add(torus(rb, rad, 160, 6, arc=math.radians(arc)), T(0, 0, zz) @ R(math.degrees(A(start + arc))), mat, smooth=True)
    for k in range(10):
        KE.flower_box(kit, pol(rb + 0.05, 18 + 36 * k, z0 + 0.95), 1.3)
    kit.thin = False
    return kit.build_split()


def build_turret():
    """콘셉트 왼쪽 위 원뿔 지붕 망루(꾸밈 — 들어가지 않는다). 5층 바깥벽에 붙는다"""
    t = P.TURRET
    kit = Kit("SM_Tower2_Turret")
    cx, cy = xy(t["r"], t["angle"])
    C = T(cx, cy, 0)
    rad = t["radius"]
    wins = ((30, t["z0"] + 4.0), (-60, t["z0"] + 8.5), (100, t["z0"] + 12.5), (10, t["z0"] + 17.0), (-80, t["z0"] + 21.5))
    ops = [KE.win_opening(math.radians(a), z, "round", 0.8) for a, z in wins]
    ashlar_ring_at(kit, C, lambda z: rad, t["z0"] + 1.2, t["z1"], 0.5, ops)
    kit.thin = True
    for a, z in wins:
        KE.window(kit, C @ polar(rad, math.radians(a), z), "round", 0.8, depth=0.52)   # 망루는 들어가지 않으니 빛나는 유리
    kit.thin = False
    # 받침(까치발 원뿔)
    kit.add(lathe([(0.0, t["z0"]), (rad * 0.4, t["z0"]), (rad + 0.1, t["z0"] + 1.2), (0.0, t["z0"] + 1.2)], 32), C, "Stone")
    # 원뿔 지붕 · 놋쇠 띠 · 첨탑
    zc = t["z1"]
    kit.add(lathe([(rad + 0.55, zc - 0.05), (rad + 0.6, zc + 0.15), (0.15, zc + t["cone"]), (0.0, zc + t["cone"])], 48), C, "Slate", smooth=True, uv_scale=1.5)
    kit.add(torus(rad + 0.58, 0.07, 64, 8), C @ T(0, 0, zc + 0.1), "Brass", smooth=True)
    kit.add(cylinder(0.08, 2.4, 8), C @ T(0, 0, zc + t["cone"] - 0.2), "Brass")
    kit.add(sphere(0.2, 12, 8), C @ T(0, 0, zc + t["cone"] + 1.0), "Brass", smooth=True)
    return kit.build_split()


def ashlar_ring_at(kit, C, radius_at, z0, z1, depth, ops):
    """ashlar_ring 을 C(이동)에 — 임시 키트에 쌓아 옮긴다"""
    tmp = Kit(kit.name + "_tmp", seed=kit.name)
    ashlar_ring(tmp, radius_at, z0, z1, depth, openings=ops, block=(0.5, 0.9), course=(0.34, 0.42))
    base = len(kit.verts)
    kit.verts.extend([C @ v for v in tmp.verts])
    for (idx, mat, smooth, piece), uvs, cols in zip(tmp.faces, tmp.loop_uv, tmp.loop_col):
        if kit.thin:
            kit.thin_faces.add(len(kit.faces))
        kit.faces.append(([i + base for i in idx], mat, smooth, piece + kit.piece))
        kit.loop_uv.append(uvs)
        kit.loop_col.append(cols)
    kit.piece += tmp.piece


ARMILLARY_R = 5.0          # 옥상 혼천의 고리 반지름(2판 4.2 m → 큰 탑에 맞춰)


def build_armillary():
    """옥상 혼천의(콘셉트 꼭대기) — 고리 넷(반지름 ARMILLARY_R) + 가운데 빛 구"""
    kit = Kit("SM_Tower2_Armillary")
    cz = P.ROOF_Z + DOME_H + 1.0 + ARMILLARY_R + 0.2
    rad = ARMILLARY_R
    for (rx, ry, rz_, minor) in ((0, 0, 0, 0.16), (90, 0, 0, 0.18), (90, 0, 90, 0.14), (23.5, 0, 0, 0.14)):
        kit.add(torus(rad, minor, 128, 10), T(0, 0, cz) @ R(rz_, rx, ry), "Brass", smooth=True)
    kit.add(torus(rad + 0.35, 0.1, 128, 8, arc=math.pi), T(0, 0, cz) @ R(0, 90, 0), "Brass", smooth=True)
    for k in range(12):
        a = 2 * math.pi * k / 12
        kit.add(sphere(0.22, 10, 6), T(rad * math.cos(a), rad * math.sin(a), cz), "Brass", smooth=True)
    kit.add(sphere(0.7, 24, 14), T(0, 0, cz), "Glass", smooth=True)
    zb = P.ROOF_Z + DOME_H - 0.3
    kit.add(cylinder(0.12, cz - zb + 3.0, 12), T(0, 0, zb), "Brass")             # 축 · 위로 솟은 바늘
    kit.add(lathe([(0.0, zb), (1.2, zb), (0.9, zb + 0.7), (0.3, zb + 1.3), (0.0, zb + 1.3)], 32), T(), "Stone")
    return kit.build()


HALL_ORB_Z = 21.0          # 대홀 빛 구 높이(4층 회랑 높이쯤 — 대홀 · 층층 회랑 어디서나 보인다)


def build_hall_orb():
    """대홀 아트리움에 매달린 빛 구 — 탑 안의 첫 랜드마크(어느 층 회랑에서도 보인다)"""
    kit = Kit("SM_Tower2_HallOrb")
    cz = HALL_ORB_Z
    kit.add(sphere(1.3, 32, 18), T(0, 0, cz), "Glass", smooth=True)
    for (rx, rz_) in ((0, 0), (90, 0), (90, 90), (35, 45)):
        kit.add(torus(1.75, 0.06, 64, 8), T(0, 0, cz) @ R(rz_, rx), "Brass", smooth=True)
    for k in range(4):                                         # 관측층 천창 테까지 사슬
        a = 90 * k + 45
        top = Vector((*xy(2.9, a), P.FLOOR_Z["OBS"] - 0.2))
        bot = Vector((*xy(1.2, a), cz + 1.2))
        d = top - bot
        M = Matrix.Translation((top + bot) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
        kit.add(cylinder(0.04, d.length, 6, center_z=True), M, "Iron")
    return kit.build()


PORCH_SCALE = 1.3     # 큰 탑에 맞춰 시범 현관을 키운다(검수: 콘셉트처럼 현관이 탑 밑동에서 읽히게) — 문 4.4 m · 박공 꼭대기 11.3 m


def _scale_about_back(obj):
    x0 = KE.PORCH_X0
    for v in obj.data.vertices:
        v.co.x = x0 + (v.co.x - x0) * PORCH_SCALE
        v.co.y *= PORCH_SCALE
        v.co.z *= PORCH_SCALE
    obj.data.update()


def build_porch():
    KE.PORCH_X0 = P.r_out(0.0) - 0.5
    KE.PORCH_X1 = KE.PORCH_X0 + 4.9
    obj = KE.build_porch()
    obj.name = obj.data.name = "SM_Tower2_Porch"
    _scale_about_back(obj)
    return obj


# ─────────────── 첨탑 · 문장(3판 아트 톤 — 콘셉트의 뾰족 지붕 · 첨탑 · 문장) ───────────────

def pinnacle(kit, M, w=0.6, shaft=2.2, cone=2.4):
    """작은 첨탑: 마름돌 네모 기둥 + 박공 넷 + 남색 슬레이트 뾰족 지붕 + 놋쇠 끝 구슬. M = 밑 가운데"""
    kit.add(stone_block(w + 0.2, w + 0.2, 0.25, kit.rng, bevel=0.04), M @ T(0, 0, 0.125), "Stone")
    kit.add(stone_block(w, w, shaft, kit.rng, bevel=0.04), M @ T(0, 0, 0.25 + shaft / 2), "Stone")
    zt = 0.25 + shaft
    kit.add(box(w + 0.16, w + 0.16, 0.12, bevel=0.02), M @ T(0, 0, zt + 0.06), "StoneDark")
    for k in range(4):                                       # 박공(뾰족 작은 지붕) 넷
        kit.add(prism([(-w / 2, 0.0), (w / 2, 0.0), (0.0, w * 0.6)], -0.05, 0.05), M @ T(0, 0, zt + 0.12) @ R(90 * k) @ T(w / 2 + 0.04, 0, 0) @ R(90) @ R(0, 90), "Slate")
    kit.add(lathe([(w * 0.62, zt + 0.12), (w * 0.08, zt + 0.12 + cone), (0.0, zt + 0.12 + cone)], 8), M, "Slate", uv_scale=1.5)
    kit.add(sphere(0.09, 10, 6), M @ T(0, 0, zt + 0.2 + cone), "Brass", smooth=True)
    kit.add(cylinder(0.025, 0.5, 6), M @ T(0, 0, zt + 0.25 + cone), "Brass")


def crest(kit, M, h=1.9):
    """정문 위 탑의 문장(방패): 남색 바탕 · 놋쇠 테 · 놋쇠 여섯 갈래 별 · 위 관. M = 방패 아래 끝, 로컬 +X 바깥"""
    wdt = h * 0.82
    pts = [(-wdt / 2, h), (wdt / 2, h), (wdt / 2, h * 0.45)] + [(wdt / 2 * math.cos(t), h * 0.45 * (1 - math.sin(t))) for t in [math.pi / 2 * i / 8 for i in range(1, 8)]] + [(0.0, 0.0)] \
        + [(-wdt / 2 * math.cos(t), h * 0.45 * (1 - math.sin(t))) for t in [math.pi / 2 * i / 8 for i in range(7, 0, -1)]] + [(-wdt / 2, h * 0.45)]
    outer = [(x * 1.1, (z - h / 2) * 1.08 + h / 2) for x, z in pts]
    kit.add(panel_xz(pts, 0.02, 0.14), M @ R(-90), "Banner")
    kit.add(frame_xz(resample_star(outer, (0, h / 2), 64), resample_star(pts, (0, h / 2), 64), 0.0, 0.2), M @ R(-90), "Brass")
    for k in range(3):
        kit.add(box(0.06, 0.08, h * 0.5), M @ T(0.17, 0, h * 0.55) @ R(0, 60 * k), "Brass")
    kit.add(sphere(0.12, 12, 8), M @ T(0.19, 0, h * 0.55), "Brass", smooth=True)
    kit.add(torus(0.28, 0.05, 24, 6), M @ T(0.08, 0, h + 0.2) @ R(0, 0, 90), "Brass", smooth=True)
    for y in (-0.22, 0.0, 0.22):
        kit.add(cylinder(0.04, 0.25 if y else 0.35, 6), M @ T(0.08, y, h + 0.3), "Brass")


def build_spires():
    kit = Kit("SM_Tower2_Spires")
    k_ = P.FLOOR_Z["F3"] / 11.5
    for a in BIG_BUTTRESS:                                   # 큰 버팀벽 꼭대기 첨탑
        pinnacle(kit, pol(P.r_out(0) + 0.3, a, 11.5 * k_), w=0.75, shaft=2.6, cone=3.2)
    z_t = P.FLOOR_Z["UP1"]
    for a in (0, 45, 90, 135, 180, 225, 270, 315):            # 옥상 테라스 난간 기둥 위
        pinnacle(kit, pol(P.TERRACE_R, a, z_t + 0.95), w=0.5, shaft=1.4, cone=1.9)
    for k in range(8):                                        # 관측층 처마 둘레 작은 첨탑
        pinnacle(kit, pol(P.OBS_GLASS_R + 1.25, 22.5 + 45 * k, P.ROOF_Z + 0.5), w=0.35, shaft=0.8, cone=1.4)
    crest(kit, pol(P.r_out(11.0) + 0.02, 0.0, 11.0))         # 정문 위(2층 창 사이) 문장
    return kit.build()


# ─────────────── 충돌 전용 메시 ───────────────

def build_collision(fid):
    """걷는 면 · 벽 · 난간 · 계단 비탈만 단순하게(보이지 않음). 언리얼: 복잡 충돌을 단순으로, 숨김"""
    kit = Kit(f"SM_Tower2_Collision_{fid}")
    z0 = floor_z(fid)
    if fid == "OBS":
        return build_collision_obs(kit)
    z1 = band_top(fid)
    zw = z1 - P.SLAB_T
    # 바닥
    if fid == "F1":
        kit.add(prism(ccw([xy(P.r_out(0) - 0.2, 360.0 * i / 64) for i in range(64)]), -0.3, P.F1_RAISE), T(), "Stone")
    else:
        r_floor = P.TERRACE_R + 0.35 if fid == "UP1" else max(P.r_in(z0 + 0.5), P.r_in(z0 - 0.5)) + 0.1
        for k in range(60):
            kit.add(sector(P.ATRIUM_R, r_floor, 6.0 * k, 6.0 * (k + 1), z0 - P.SLAB_T, z0, 6.0), T(), "Stone")
    if fid == "UP1":                       # 옥상 테라스 난간
        for k in range(90):
            kit.add(sector(P.TERRACE_R - 0.15, P.TERRACE_R + 0.2, 4.0 * k, 4.0 * (k + 1), z0, z0 + 1.15, 4.0), T(), "Stone")
    # 바깥벽(정문 · 발코니 · 테라스 문만 비운다 — 창은 막는다)
    doors = [(a, 0.5 * BDOOR["w"] + 0.2) for a in balconies(fid) + terrace_doors(fid)]
    if fid == "F1":
        doors.append((0.0, DOOR_HALF))
    ro, ri = P.r_out(z0 + 1.0), P.r_in(z0 + 1.0)
    for k in range(90):
        a0, a1 = 4.0 * k, 4.0 * (k + 1)
        mid = (a0 + a1) / 2
        blocked = True
        for a, half in doors:
            if abs(((mid - a) + 180) % 360 - 180) < math.degrees(half / ro) + 2.0:
                blocked = False
        zb = z0 if blocked else z0 + (DOOR_TOP if fid == "F1" and abs(((mid + 180) % 360) - 180) < 20 else BDOOR["spring"] + 0.7)
        kit.add(sector(ri, ro, a0, a1, zb, z1, 4.0), T(), "Stone")
    # 회랑 고리벽(문 비움)
    rr0, rr1 = P.GALLERY_R - P.INNER_T / 2, P.GALLERY_R + P.INNER_T / 2
    door_arcs = [(r["door"]["at"], math.degrees((r["door"]["w"] / 2) / P.GALLERY_R)) for r in rooms(fid) if r.get("door")]
    bays = []
    for r in rooms(fid):
        if r.get("hall"):
            w, sp, rise = bay_arch(r)
            bays.append(((r["a0"] + r["a1"]) / 2, math.degrees((w / 2) / P.GALLERY_R), sp))
    for k in range(120 if rooms(fid) else 0):
        a0, a1 = 3.0 * k, 3.0 * (k + 1)
        mid = (a0 + a1) / 2
        open_ = any(abs(((mid - a) + 180) % 360 - 180) < h for a, h in door_arcs)
        bay = [b for b in bays if abs(((mid - b[0]) + 180) % 360 - 180) < b[1]]
        zb = z0 + (bays[0][2] + 1.0 if bay else (2.6 if open_ else 0.0))
        if zb < zw:
            kit.add(sector(rr0, rr1, a0, a1, zb, zw, 3.0), T(), "Stone")
    # 칸막이(옆문 비움)
    links = {l % 360 for r in rooms(fid) for l in r.get("links", [])}
    for r in rooms(fid):
        a = r["a0"] % 360
        L0, L1 = rr1, P.r_in(z0 + 0.5) + 0.1
        M = pol(0, a, 0)
        if a in links:
            mid = L0 + (L1 - L0) * 0.45
            kit.add(box(mid - 0.7 - L0, P.PART_T, zw - z0, center_z=False), M @ T((L0 + mid - 0.7) / 2, 0, z0), "Stone")
            kit.add(box(L1 - mid - 0.7, P.PART_T, zw - z0, center_z=False), M @ T((mid + 0.7 + L1) / 2, 0, z0), "Stone")
            kit.add(box(1.4, P.PART_T, zw - z0 - 2.3, center_z=False), M @ T(mid, 0, z0 + 2.3), "Stone")
        else:
            kit.add(box(L1 - L0, P.PART_T, zw - z0, center_z=False), M @ T((L0 + L1) / 2, 0, z0), "Stone")
    # 아트리움 난간(층계참 비움)
    if fid != "F1":
        land = P.landings().get(fid)
        for k in range(120):
            a0, a1 = 3.0 * k, 3.0 * (k + 1)
            if land and in_arc((a0 + a1) / 2, (land[0] % 360, land[1] % 360)):
                continue
            kit.add(sector(P.ATRIUM_R - 0.05, P.ATRIUM_R + 0.3, a0, a1, z0, z0 + 1.1, 3.0), T(), "Stone")
    # 발코니
    for a in balconies(fid):
        M = pol(P.r_out(z0), a, z0)
        n = 12
        pts = [(-0.3, -2.0)] + [(2.0 * math.cos(-math.pi / 2 + math.pi * i / n), 2.0 * math.sin(-math.pi / 2 + math.pi * i / n)) for i in range(1, n)] + [(-0.3, 2.0)]
        kit.add(prism(pts, -0.25, 0.0), M, "Stone")
        for i in range(n):
            p0, p1 = pts[i], pts[i + 1]
            mx, my = (p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2
            ang = math.degrees(math.atan2(p1[1] - p0[1], p1[0] - p0[0]))
            kit.add(box(math.hypot(p1[0] - p0[0], p1[1] - p0[1]) + 0.05, 0.12, 1.1, center_z=False), M @ T(mx, my, 0) @ R(ang), "Stone")
    # 계단 비탈 · 옆막이(이 층에서 시작하는 단)
    for lo, hi, a0, a1, s0, s1 in P.stair_flights():
        if lo != fid:
            continue
        steps = 36
        for i in range(steps):
            t0, t1 = i / steps, (i + 1) / steps
            b0, b1 = a0 + (a1 - a0) * t0, a0 + (a1 - a0) * t1
            zt0, zt1 = s0 + (s1 - s0) * t0, s0 + (s1 - s0) * t1
            for rA, rB, hgt in ((P.STAIR_R0, P.STAIR_R1, 0.0), (P.STAIR_R0 - 0.08, P.STAIR_R0, 1.1), (P.STAIR_R1, P.STAIR_R1 + 0.08, 1.1)):
                bot = [(*xy(rA, b0), zt0 - 0.3), (*xy(rB, b0), zt0 - 0.3), (*xy(rB, b1), zt1 - 0.3), (*xy(rA, b1), zt1 - 0.3)]
                top = [(*xy(rA, b0), zt0 + hgt), (*xy(rB, b0), zt0 + hgt), (*xy(rB, b1), zt1 + hgt), (*xy(rA, b1), zt1 + hgt)]
                if hgt == 0.0:
                    bot = [(x, y, z - 0.2) for x, y, z in bot]
                kit.add(hexa(bot, top), T(), "Stone")
        # 층계참
        kit.add(sector(P.STAIR_R0, P.ATRIUM_R + 0.1, a1, a1 + P.LANDING_DEG, s1 - 0.4, s1, 5.0), T(), "Stone")
        kit.add(sector(P.STAIR_R0 - 0.08, P.STAIR_R0, a1, a1 + P.LANDING_DEG, s1, s1 + 1.1, 5.0), T(), "Stone")
    return kit.build()


def build_collision_obs(kit):
    z0 = P.FLOOR_Z["OBS"]
    hole = obs_stair_hole()
    for k in range(72):
        a0, a1 = 5.0 * k, 5.0 * (k + 1)
        for r0, r1 in ((0.0, P.STAIR_R0), (P.STAIR_R0, P.STAIR_R1 + 0.1), (P.STAIR_R1 + 0.1, P.OBS_BALCONY_R + 0.1)):
            if r0 == P.STAIR_R0 and in_arc((a0 + a1) / 2, hole):
                continue
            kit.add(sector(r0, r1, a0, a1, z0 - P.SLAB_T, z0, 5.0), T(), "Stone")
    # 계단 구멍 둘레 막이(바깥쪽)
    h0, h1 = hole
    kit.add(sector(P.STAIR_R1 + 0.1, P.STAIR_R1 + 0.2, h0, h0 + ((h1 - h0) % 360), z0, z0 + 1.1, 5.0), T(), "Stone")
    kit.add(sector(P.STAIR_R0 - 0.1, P.STAIR_R0, h0, h0 + ((h1 - h0) % 360), z0, z0 + 1.1, 5.0), T(), "Stone")
    # 유리벽(문 넷) · 발코니 난간(망루 자리는 막는다)
    for k in range(72):
        a0, a1 = 5.0 * k, 5.0 * (k + 1)
        mid = (a0 + a1) / 2
        door = any(abs(((mid - d) + 180) % 360 - 180) < 3.0 for d in OBS_DOORS)
        kit.add(sector(P.OBS_GLASS_R - 0.15, P.OBS_GLASS_R + 0.15, a0, a1, z0 + (2.6 if door else 0.0), P.ROOF_Z, 5.0), T(), "Stone")
        kit.add(sector(P.OBS_BALCONY_R - 0.05, P.OBS_BALCONY_R + 0.15, a0, a1, z0, z0 + 1.2, 5.0), T(), "Stone")
    t = P.TURRET
    cx, cy = xy(t["r"], t["angle"])
    kit.add(cylinder(t["radius"] + 0.1, t["z1"] - t["z0"] + 0.5, 16), T(cx, cy, t["z0"] - 0.2), "Stone")
    return kit.build()


def build_collision_porch():
    """현관: 옆벽 둘 · 앞벽(문 구멍) · 바닥 · 지붕 — 시범 현관 치수 그대로"""
    kit = Kit("SM_Tower2_Collision_Porch")
    x0, x1, hw, t = KE.PORCH_X0, KE.PORCH_X1, KE.PORCH_HW, 0.6
    kit.add(box(x1 - x0 + 1.6, 2 * hw, 0.3, center_z=False), T((x0 + x1) / 2 + 0.5, 0, -0.3), "Stone")
    for side in (-1, 1):
        kit.add(box(x1 - x0, t, 5.4, center_z=False), T((x0 + x1) / 2, side * (hw - t / 2), 0), "Stone")
    pw = KE.PORTAL_W / 2
    for side in (-1, 1):
        w = hw - pw
        kit.add(box(t, w, 5.4, center_z=False), T(x1 - t / 2, side * (pw + w / 2), 0), "Stone")
    kit.add(box(t, 2 * pw, 5.4 - 4.3, center_z=False), T(x1 - t / 2, 0, 4.3), "Stone")
    kit.add(box(x1 - x0, 2 * hw, 0.3, center_z=False), T((x0 + x1) / 2, 0, 5.4), "Stone")
    obj = kit.build()
    _scale_about_back(obj)
    return obj


def build_all():
    objs = []
    for fid in FLOOR_IDS:
        if fid != "OBS":
            set_stone_detail(2)                  # 바깥 돌: 둥근 깎임 · 깨짐 · 울퉁불퉁(3판 아트 톤)
            objs.append(build_shell(fid))
            set_stone_detail(1)                  # 실내 돌: 둥근 깎임 · 귀퉁이 깨짐
            objs.append(build_walls(fid))
        set_stone_detail(1)
        objs += [build_floor(fid)]
        set_stone_detail(0)
        objs += [build_collision(fid)]
    set_stone_detail(2)
    objs += [build_obs(), build_turret(), build_porch(), build_spires()]
    set_stone_detail(0)
    objs += [build_stair(), build_armillary(), build_hall_orb(), build_collision_porch(),
             build_ivy(), build_hanging_vines(), build_chandelier(), build_magic_circle(), build_light_shafts()]
    out = []
    for o in objs:
        out += [x for x in (o if isinstance(o, tuple) else (o,)) if x is not None]
    return out + build_props()


# ─────────────── 실내 가구(키트) — 팩에 없는 것만 ───────────────

BED_COLORS = {"Red": (0.55, 0.12, 0.10), "Blue": (0.12, 0.20, 0.50), "Green": (0.16, 0.36, 0.16), "Gold": (0.62, 0.46, 0.14)}


def build_bed(color_name):
    """견습생 침대(1 × 2.1 m) — 나무 틀 · 매트 · 이불(방 색) · 베개"""
    kit = Kit(f"SM_Tower2_Bed_{color_name}")
    c = BED_COLORS[color_name]
    for x in (-1.0, 1.0):
        for y in (-0.48, 0.48):
            kit.add(box(0.09, 0.09, 0.55 if x < 0 else 0.95, center_z=False), T(x, y, 0), "Wood")
    kit.add(box(2.1, 1.0, 0.12), T(0, 0, 0.32), "Wood")
    kit.add(box(0.05, 1.0, 0.55), T(1.02, 0, 0.68), "Wood")
    kit.add(box(2.0, 0.92, 0.16, bevel=0.04), T(0, 0, 0.46), "Cloth", color=(0.85, 0.82, 0.74))
    kit.add(box(1.4, 0.98, 0.08, bevel=0.03), T(-0.32, 0, 0.56), "Cloth", color=c)
    kit.add(box(0.36, 0.7, 0.14, bevel=0.06), T(0.74, 0, 0.6), "Cloth", color=(0.92, 0.9, 0.84))
    return kit.build()


def build_long_table():
    """식당 긴 식탁(4 × 1 m) + 긴 의자 둘"""
    kit = Kit("SM_Tower2_LongTable")
    kit.add(box(4.0, 1.0, 0.08, bevel=0.015), T(0, 0, 0.78), "Wood")
    for x in (-1.7, 1.7):
        kit.add(box(0.12, 0.8, 0.74, center_z=False), T(x, 0, 0), "Wood")
    kit.add(box(3.4, 0.08, 0.08), T(0, 0, 0.2), "Wood")
    for y in (-0.8, 0.8):
        kit.add(box(3.6, 0.34, 0.06), T(0, y, 0.46), "Wood")
        for x in (-1.5, 1.5):
            kit.add(box(0.08, 0.3, 0.43, center_z=False), T(x, y, 0), "Wood")
    return kit.build()


def build_telescope():
    """관측실 큰 망원경 — 놋쇠 통 · 받침 세발"""
    kit = Kit("SM_Tower2_Telescope")
    for k in range(3):
        a = 120 * k
        kit.add(box(0.07, 0.07, 1.5), T(0, 0, 0.7) @ R(a) @ R(0, 0, 18) @ T(0.25, 0, 0), "Wood")
    kit.add(sphere(0.12, 12, 8), T(0, 0, 1.45), "Brass", smooth=True)
    M = T(0, 0, 1.5) @ R(0, 0, -35)
    kit.add(cylinder(0.16, 2.4, 24, radius_top=0.1, center_z=True), M @ R(0, 90), "Brass", smooth=True)
    for x in (-1.0, 0.0, 0.9):
        kit.add(torus(0.17 - x * 0.03, 0.02, 24, 6), M @ T(x, 0, 0) @ R(0, 90), "Brass", smooth=True)
    kit.add(cylinder(0.05, 0.3, 12, center_z=True), M @ T(-1.3, 0, 0) @ R(0, 90), "Iron")
    return kit.build()


def build_chalkboard():
    kit = Kit("SM_Tower2_Chalkboard")
    kit.add(box(0.06, 2.4, 1.3), T(0, 0, 1.45), "Iron")
    kit.add(box(0.08, 2.55, 0.08), T(0.01, 0, 2.12), "Wood")
    kit.add(box(0.08, 2.55, 0.08), T(0.01, 0, 0.78), "Wood")
    for y in (-1.2, 1.2):
        kit.add(box(0.08, 0.08, 2.2, center_z=False), T(0.01, y, 0), "Wood")
    kit.add(box(0.12, 2.4, 0.04), T(0.08, 0, 0.8), "Wood")
    return kit.build()


def build_sofa():
    kit = Kit("SM_Tower2_Sofa")
    c = (0.42, 0.14, 0.12)
    kit.add(box(0.9, 2.2, 0.42, bevel=0.05), T(0, 0, 0.21), "Cloth", color=c)
    kit.add(box(0.25, 2.2, 0.55, bevel=0.06), T(-0.35, 0, 0.66), "Cloth", color=c)
    for y in (-1.0, 1.0):
        kit.add(box(0.9, 0.2, 0.3, bevel=0.05), T(0, y, 0.55), "Cloth", color=c)
    for x in (-0.38, 0.38):
        for y in (-1.0, 1.0):
            kit.add(box(0.07, 0.07, 0.08, center_z=False), T(x, y, -0.08), "Wood")
    return kit.build()


def build_wardrobe():
    kit = Kit("SM_Tower2_Wardrobe")
    kit.add(box(0.6, 1.2, 2.1, bevel=0.02, center_z=False), T(0, 0, 0.05), "Wood")
    kit.add(box(0.04, 0.02, 1.9, center_z=False), T(0.31, 0, 0.15), "WoodInk")
    for y in (-0.08, 0.08):
        kit.add(sphere(0.035, 8, 6), T(0.33, y, 1.1), "Brass", smooth=True)
    kit.add(box(0.66, 1.26, 0.08), T(0, 0, 2.17), "Wood")
    return kit.build()


def build_chains():
    """봉인실 문 사슬(아트 톤 2차 5단계 — 첫 판은 납작한 고리를 띄엄띄엄 늘어놓아 검은 동그라미로 보였다):
    문틀 네 귀퉁이 쇠 고정판에서 X 자로 걸친 사슬 둘(타원 고리가 90° 씩 엇갈려 서로 꿰인다, 가운데로 조금 처짐) + 가운데 자물쇠 + 빛나는 봉인 구"""
    kit = Kit("SM_Tower2_SealChains")
    L, Wd, rr = 0.11, 0.065, 0.016          # 고리 길이 · 너비 · 굵기(m)
    for sgn in (-1, 1):
        a = Vector((0.0, sgn * -0.85, 2.35))
        b = Vector((0.0, sgn * 0.85, 0.25))
        d = (b - a)
        n = int(d.length / (L * 0.78))
        for i in range(n + 1):
            t = i / n
            p = a.lerp(b, t) + Vector((0.06 * math.sin(math.pi * t), 0, -0.12 * math.sin(math.pi * t)))
            M = T(*p) @ d.normalized().to_track_quat("Z", "X").to_matrix().to_4x4() @ R(90 * (i % 2))
            kit.add(torus(1.0, rr / ((L + Wd) / 4), 14, 6), M @ S(Wd / 2, Wd / 2, L / 2) @ R(0, 90), "Iron", smooth=True)
        for end in (a, b):                      # 고정판 + 고리못
            kit.add(box(0.03, 0.16, 0.16, bevel=0.01), T(*(end + Vector((-0.03, 0, 0)))), "Iron")
            kit.add(sphere(0.03, 10, 6), T(*(end + Vector((0.0, 0, 0)))), "Brass", smooth=True)
    kit.add(box(0.07, 0.16, 0.2, bevel=0.02), T(0.04, 0, 1.18), "Brass")                    # 자물쇠 몸
    kit.add(torus(0.06, 0.014, 16, 6, arc=math.pi), T(0.04, 0, 1.28) @ R(0, 90), "Brass", smooth=True)
    kit.add(sphere(0.12, 16, 10), T(0.05, 0, 1.52), "Rune", smooth=True)
    return kit.build()


def build_props():
    out = [*(build_bed(c) for c in BED_COLORS), build_long_table(), build_telescope(), build_chalkboard(), build_sofa(), build_wardrobe(), build_chains()]
    for k, seed in enumerate(("A", "B", "C")):
        out += [x for x in build_yard_tree(seed, k) if x is not None]
    out += [build_leaf_litter(), build_moss_patch()]
    return out


# ─────────────── 앞마당 나무 · 낙엽 · 이끼(3판 아트 톤 — 「동그란 나무 · 빈 잔디」) ───────────────
# 아트 방향(케나풍): 굵고 휜 줄기 + 몇 덩이로 뭉친 크고 둥근 수관. 수관은 덩이(잎 재질 구, 속 빛을 막는 몸) + 겉에 잎 카드 수천 장.

def _bezier(p0, p1, p2, t):
    return p0 * (1 - t) ** 2 + p1 * 2 * (1 - t) * t + p2 * t * t


def build_yard_tree(seed, k):
    kit = Kit(f"SM_Tower2_YardTree_{seed}", seed=f"tree{seed}")
    rng = kit.rng
    height = (7.5, 9.5, 6.5)[k]
    lean = Vector((rng.uniform(-1.2, 1.2), rng.uniform(-1.2, 1.2), 0))
    base, top = Vector((0, 0, 0)), Vector((lean.x, lean.y, height * 0.62))
    mid = Vector((-lean.x * 0.6 + rng.uniform(-0.5, 0.5), -lean.y * 0.6, height * 0.3))
    # 줄기: 굽은 관(뿌리 쪽 넓게) + 뿌리 넷
    prev = None
    n = 14
    for i in range(n + 1):
        t = i / n
        p = _bezier(base, mid, top, t)
        if prev is not None:
            d = p - prev
            rad0 = 0.55 * (1 - 0.6 * (t - 1 / n)) + (0.35 if i == 1 else 0.0)
            M = Matrix.Translation((p + prev) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
            kit.add(cylinder(rad0, d.length + 0.06, 12, radius_top=rad0 * 0.93, center_z=True), M, "Wood", smooth=True, uv_scale=0.6)
        prev = p
    for r_ in range(4):
        a = 90 * r_ + rng.uniform(-25, 25)
        tip = Vector((*xy(1.6, a), -0.1))
        d = tip - Vector((0, 0, 0.5))
        M = Matrix.Translation((tip + Vector((0, 0, 0.5))) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
        kit.add(cylinder(0.28, d.length, 8, radius_top=0.08, center_z=True), M, "Wood", smooth=True)
    # 가지 셋 → 수관 덩이
    blobs = [(top + Vector((0, 0, 1.0)), 2.6)]
    for b in range(4 + k):
        a = rng.uniform(0, 360)
        tip = top + Vector((*xy(rng.uniform(1.8, 2.8), a), rng.uniform(-0.6, 1.4)))
        d = tip - top
        M = Matrix.Translation((tip + top) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
        kit.add(cylinder(0.2, d.length, 8, radius_top=0.1, center_z=True), M, "Wood", smooth=True)
        blobs.append((tip + Vector((0, 0, 0.4)), rng.uniform(1.6, 2.2)))
    greens = [(0.20, 0.42, 0.14), (0.26, 0.50, 0.17), (0.32, 0.56, 0.20), (0.40, 0.60, 0.22)]
    for c, rad in blobs:                                       # 덩이 몸(어두운 속)
        kit.add(sphere(rad * 0.86, 16, 10), Matrix.Translation(c) @ S(1.0, 1.0, 0.82), "Leaf", color=(0.12, 0.26, 0.09), smooth=True)
    kit.thin = True
    for c, rad in blobs:                                       # 잎 카드(위쪽일수록 밝게 — 해를 받는 쪽)
        for _ in range(int(380 * rad)):
            u, v = rng.uniform(0, 2 * math.pi), math.acos(rng.uniform(-0.55, 1.0))
            nrm = Vector((math.sin(v) * math.cos(u), math.sin(v) * math.sin(u), math.cos(v) * 0.82))
            p = c + nrm * rad * rng.uniform(0.88, 1.02)
            shade = 0 if nrm.z < -0.2 else (1 if nrm.z < 0.3 else (2 if nrm.z < 0.7 else 3))
            col = greens[min(3, max(0, shade + rng.choice((-1, 0, 0, 1))))]
            M = Matrix.Translation(p) @ nrm.to_track_quat("Z", "X").to_matrix().to_4x4() @ R(rng.uniform(0, 360), 0, 0)
            kit.add(leaf_mesh(rng.uniform(0.32, 0.5), fold=0.25, ivy=False), M @ R(0, rng.uniform(60, 100)), "Leaf", color=col)
    kit.thin = False
    return kit.build_split()


def build_leaf_litter():
    """낙엽 한 무더기(지름 1.6 m) — 땅에 눕힌 잎 카드 120, 따뜻한 갈색 · 주황 · 노랑"""
    kit = Kit("SM_Tower2_LeafLitter")
    rng = kit.rng
    cols = [(0.55, 0.32, 0.12), (0.72, 0.45, 0.14), (0.80, 0.62, 0.20), (0.45, 0.30, 0.16), (0.50, 0.46, 0.18)]
    for _ in range(120):
        r = 0.8 * math.sqrt(rng.random())
        a = rng.uniform(0, 360)
        M = Matrix.Translation(Vector((*xy(r, a), 0.015 + rng.uniform(0, 0.03)))) @ R(rng.uniform(0, 360), 0, 0) @ R(0, rng.uniform(78, 100)) @ R(0, 0, rng.uniform(-12, 12))
        kit.add(leaf_mesh(rng.uniform(0.09, 0.15), fold=0.2, ivy=rng.random() < 0.5), M, "Leaf", color=rng.choice(cols))
    return kit.build()


def build_moss_patch():
    """이끼 덩이(지름 약 1.2 m, 높이 8 cm) — 울퉁불퉁한 낮은 덩이 여럿(탑 밑동 · 바위 둘레)"""
    kit = Kit("SM_Tower2_MossPatch")
    rng = kit.rng
    for _ in range(14):
        r = 0.45 * math.sqrt(rng.random())
        a = rng.uniform(0, 360)
        s_ = rng.uniform(0.12, 0.3)
        kit.add(ico(1.0, 2), Matrix.Translation(Vector((*xy(r, a), 0.0))) @ S(s_, s_ * rng.uniform(0.7, 1.2), s_ * 0.3), "Leaf",
                color=rng.choice([(0.22, 0.36, 0.10), (0.30, 0.42, 0.12), (0.18, 0.30, 0.09)]), smooth=True)
    return kit.build()


# ─────────────── 덩굴 · 샹들리에 · 마법진(검수 2: 콘셉트의 생활감) ───────────────

LEAF_GREENS = [(0.18, 0.36, 0.12), (0.24, 0.44, 0.16), (0.14, 0.30, 0.10), (0.30, 0.48, 0.18)]


def leaf_mesh(size, fold=0.18, ivy=True):
    """잎 한 장(로컬 YZ 판, 잎자루가 원점 · 끝이 +Z). 담쟁이 잎은 세 갈래(어깨가 넓은 심장꼴), 아니면 갸름한 잎.
    가운데 잎맥에서 앞(+X)으로 조금 접어 빛을 받는 면이 둘 — 앞뒤 면(나나이트 없는 가는 메시, 양면)."""
    bm = bmesh.new()
    if ivy:
        outline = [(0.0, 0.0), (0.22, 0.05), (0.5, 0.28), (0.36, 0.42), (0.42, 0.62), (0.2, 0.72), (0.0, 1.0)]
    else:
        outline = [(0.0, 0.0), (0.18, 0.12), (0.3, 0.38), (0.26, 0.66), (0.12, 0.88), (0.0, 1.0)]
    vein = [bm.verts.new((0.0, 0.0, y * size)) for _, y in outline]
    left = [bm.verts.new((-fold * x * size, -x * size, y * size)) for x, y in outline[1:-1]]
    right = [bm.verts.new((-fold * x * size, x * size, y * size)) for x, y in outline[1:-1]]
    n = len(outline)
    for side in (left, right):
        for i in range(1, n - 2):
            a, b = side[i - 1], side[i]
            quad = (vein[i], vein[i + 1], b, a) if side is right else (vein[i], a, b, vein[i + 1])
            bm.faces.new(quad)
        bm.faces.new((vein[0], vein[1], side[0]) if side is right else (vein[0], side[0], vein[1]))
        bm.faces.new((vein[n - 2], vein[n - 1], side[-1]) if side is right else (vein[n - 2], side[-1], vein[n - 1]))
    back = bmesh.ops.duplicate(bm, geom=list(bm.faces))["geom"]
    bmesh.ops.reverse_faces(bm, faces=[f for f in back if isinstance(f, bmesh.types.BMFace)])
    bmesh.ops.translate(bm, verts=[v for v in back if isinstance(v, bmesh.types.BMVert)], vec=(0.004, 0.0, 0.0))
    return bm


def _leaf(kit, M, rng, size=0.22, ivy=True):
    c = rng.choice(LEAF_GREENS)
    s_ = size * rng.uniform(0.8, 1.25)
    kit.add(leaf_mesh(s_, ivy=ivy), M @ R(rng.uniform(-40, 40), rng.uniform(-30, 30), rng.uniform(-35, 35)) @ T(0, 0, -s_ * 0.3), "Leaf", color=c)


def build_ivy():
    """바깥벽 담쟁이(콘셉트 tower-exterior — 한쪽 벽을 타고 오르는 덩굴) — 잎 상자 + 줄기, 가는 메시"""
    kit = Kit("SM_Tower2_Ivy_Thin")
    rng = kit.rng
    for base, top, wave in ((70.0, 24.0, 6.0), (205.0, 19.0, 5.0), (318.0, 30.0, 7.0), (112.0, 12.0, 4.0), (250.0, 9.0, 3.0)):
        z = 0.0
        prev = None
        while z < top:
            a = base + wave * math.sin(z * 0.45) + rng.uniform(-0.6, 0.6)
            r = P.r_out(z) + 0.06
            p = Vector((*xy(r, a), z))
            if prev is not None:
                d = p - prev
                M = Matrix.Translation((p + prev) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4()
                kit.add(cylinder(0.035, d.length + 0.02, 5, center_z=True), M, "Leaf", color=(0.22, 0.16, 0.08))
            for _ in range(5):
                aa = a + rng.uniform(-2.2, 2.2)
                zz = z + rng.uniform(-0.2, 0.2)
                _leaf(kit, pol(P.r_out(zz) + 0.08, aa, zz), rng)
            prev = p
            z += 0.32
    return kit.build()


def build_hanging_vines():
    """아트리움 회랑 난간에서 늘어진 덩굴(2 ~ 5층) — 대홀에서 올려다보면 층층이 초록"""
    kit = Kit("SM_Tower2_Vines_Thin")
    rng = kit.rng
    for fid in ("F2", "F3", "F4", "F5"):
        z0 = floor_z(fid)
        land = P.landings().get(fid)
        for k in range(9):
            a = 40.0 * k + rng.uniform(0, 30)
            if land and in_arc(a % 360, (land[0] % 360, land[1] % 360)):
                continue
            L = rng.uniform(1.2, 3.2)
            r = P.ATRIUM_R - 0.05
            z = z0 + 1.0
            while z > z0 + 1.0 - L:
                for _ in range(3):
                    _leaf(kit, pol(r - 0.05, a + rng.uniform(-1.5, 1.5), z + rng.uniform(-0.1, 0.1)) @ R(180) @ R(0, 180), rng, 0.2, ivy=False)
                z -= 0.22
    return kit.build()


def build_chandelier():
    """놋쇠 고리 샹들리에(지름 2.4 m) — 초 12 · 불빛 구, 위로 사슬 2.5 m. 방 천장에 여러 번 쓴다"""
    kit = Kit("SM_Tower2_Chandelier_Thin")
    for rad, z in ((1.2, 0.0), (0.7, 0.45)):
        kit.add(torus(rad, 0.05, 48, 8), T(0, 0, z), "Brass", smooth=True)
        n = 12 if rad > 1 else 8
        for k in range(n):
            a = 2 * math.pi * k / n
            x, y = rad * math.cos(a), rad * math.sin(a)
            kit.add(cylinder(0.05, 0.08, 10), T(x, y, z), "Brass")
            kit.add(cylinder(0.035, 0.22, 10), T(x, y, z + 0.08), "Cloth", color=(0.92, 0.88, 0.78))
            kit.add(sphere(0.045, 8, 6), T(x, y, z + 0.36), "Glass", smooth=True)
    for k in range(4):
        a = math.pi / 2 * k
        p0 = Vector((1.2 * math.cos(a), 1.2 * math.sin(a), 0.0))
        p1 = Vector((0.0, 0.0, 1.2))
        d = p1 - p0
        kit.add(cylinder(0.02, d.length, 6, center_z=True), Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("Z", "X").to_matrix().to_4x4(), "Iron")
    kit.add(cylinder(0.025, 2.5, 6), T(0, 0, 1.2), "Iron")
    kit.add(sphere(0.12, 12, 8), T(0, 0, 1.2), "Brass", smooth=True)
    return kit.build()


def _shaft(kit, P0, P1, w0, h0, grow, slices=8, color=(0.60, 0.68, 0.82), strength=0.05):
    """P0(창 · 천창 가운데)에서 P1 쪽으로 퍼지는 빛줄기 — 단면 w0 × h0 가 끝에서 grow 배. 조각마다 꼭짓점 색이 옅어진다(끝이 사라짐)"""
    d = P1 - P0
    L = d.length
    Mrot = d.to_track_quat("X", "Z").to_matrix().to_4x4()
    for i in range(slices):
        t0, t1 = i / slices, (i + 1) / slices
        s0, s1 = 1 + (grow - 1) * t0, 1 + (grow - 1) * t1
        fade = math.sin(math.pi * (t0 + t1) / 2) * (1.0 - 0.55 * t0)
        c = tuple(min(1.0, x * strength * fade / max(color)) for x in color)
        for shell, w_ in ((1.0, 0.35), (0.62, 0.65)):        # 바깥 옅은 판 + 안쪽 진한 판 — 가장자리가 무르게(판 모서리가 덜 읽힌다)
            bm = bmesh.new()
            ring0 = [bm.verts.new((L * t0, y * w0 * s0 * shell / 2, z * h0 * s0 * shell / 2)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            ring1 = [bm.verts.new((L * t1, y * w0 * s1 * shell / 2, z * h0 * s1 * shell / 2)) for y, z in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
            for k in range(4):
                j = (k + 1) % 4
                bm.faces.new((ring0[k], ring0[j], ring1[j], ring1[k]))
            kit.add(bm, Matrix.Translation(P0) @ Mrot, "LightShaft", color=tuple(x * w_ for x in c))


def build_light_shafts():
    """창 · 천창으로 드는 차가운 빛줄기(볼륨 빛 대신 덧셈 판 — 값싸다). 대홀 큰 아치 창 셋 · 아트리움 천창 · 서고 · 온실 창"""
    kit = Kit("SM_Tower2_LightShafts_Thin")
    sun = Vector((-0.55, 0.0, -0.62))                 # 빛이 드는 방향(창 → 안, 아래로)
    for r in P.ROOMS:
        if not r.get("grand"):          # 서고 · 온실 창 빛줄기는 뺐다(첫 그림에서 유리 쐐기처럼 보였다) — 대홀 큰 창 · 천창만
            continue
        fid = r["floor"]
        for a, kind in [w for w in windows(fid) if any(abs(((w[0] - x) + 180) % 360 - 180) < 1e-3 for x in r["windows"])]:
            w, spring, sill = win_spec(fid, kind)
            top = arch_height(w, spring) if kind != "round" else w
            zc = floor_z(fid) + sill + top * 0.55
            ri = P.r_in(zc)
            P0 = Vector((*xy(ri + 0.1, a), zc))
            inward = Vector((*xy(1.0, a + 180), 0.0))
            dvec = (inward * 1.0 + Vector((0, 0, -0.85))).normalized()
            reach = (zc - floor_z(fid)) / 0.85 * 1.05
            _shaft(kit, P0, P0 + dvec * reach, w * 0.9, top * 0.8, 1.6 if kind == "grand" else 1.4, strength=0.06 if kind == "grand" else 0.04)
    # 관측층 바닥 유리 천창 → 아트리움 아래로 긴 빛기둥
    z_top = P.FLOOR_Z["OBS"] - 0.3
    _shaft(kit, Vector((0, 0, z_top)), Vector((0, 0, 1.0)), 5.2, 5.2, 1.5, slices=12, color=(0.62, 0.70, 0.86), strength=0.035)
    return kit.build()


def build_magic_circle():
    """대홀 바닥 빛나는 마법진(콘셉트 대홀의 색 마법진) — 푸른 고리 · 놋쇠 별 · 여섯 속성 작은 원"""
    kit = Kit("SM_Tower2_MagicCircle")
    z = P.F1_RAISE + 0.012
    for r0, r1, mat in ((5.6, 5.75, "RuneBlue"), (5.0, 5.08, "Rune"), (3.4, 3.5, "RuneBlue"), (1.2, 1.28, "Rune")):
        kit.add(ring_band(r0, r1, z, z + 0.012, 160), T(), mat)
    for k in range(6):                                   # 육각 별(놋쇠 띠)
        a0, a1 = math.radians(60 * k + 90), math.radians(60 * (k + 2) + 90)
        p0, p1 = Vector((5.0 * math.cos(a0), 5.0 * math.sin(a0), z)), Vector((5.0 * math.cos(a1), 5.0 * math.sin(a1), z))
        d = p1 - p0
        kit.add(box(d.length, 0.09, 0.012), Matrix.Translation((p0 + p1) / 2) @ d.to_track_quat("X", "Z").to_matrix().to_4x4(), "Rune")
    for k in range(6):                                   # 속성 작은 원 여섯
        a = 60 * k + 30
        x, y = xy(4.3, a)
        kit.add(ring_band(0.45, 0.55, z, z + 0.014, 48), T(x, y, 0), "RuneBlue")
    for k in range(36):                                  # 바깥 룬 눈금
        a = 10 * k
        kit.add(box(0.28, 0.05, 0.012), pol(5.35, a, z), "RuneBlue")
    return kit.build()
