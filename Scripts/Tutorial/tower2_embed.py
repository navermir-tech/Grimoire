# 마법탑 벽 속 장식 검사 · 바로 놓기(3판, 2026-11-30 — 「깃발 · 배너가 돌벽 속에 파묻혔다 · 곡면 벽에서 배너가 잘린다」).
#
# 탑 벽을 평면 자료(tower2_plan.py)에서 셈으로 만든 고체로 보고, 장식의 점(메시 바운드 꼭짓점 · 면 가운데)이 그 속에 들어갔는지 본다.
#   - 바깥벽(층마다 r_in ~ r_out) · 회랑 고리벽(G ± INNER_T/2, 방 문 · 대홀 창가 아치는 빈다) · 방 사이 칸막이(PART_T)
#   - 곧은 판(깃발 · 그림)을 곡면 벽에 대면 가운데가 닿을 때 양 끝이 벽 속으로 들어간다(시상 = 폭² / 8r) — 꼭짓점으로 잡힌다.
# 언리얼 없이 돈다(파이썬만). tower2_apply.py 가 놓을 때 쓰고(mount · push_out), Scripts/QA/check_tower_embeds.py 가 맵 전체를 다시 본다.
# 단위: m, 탑 기준(z = 1층 바닥 위). 점은 (x, y, z).
import math

import tower2_plan as P

CLEAR = 0.01          # 벽에서 띄우는 틈(m)
TOL = 0.02            # 이보다 깊이 들어가면 「묻힘」


def _floor_at(z):
    ids = [f[0] for f in P.FLOORS]
    cur = ids[0]
    for fid in ids:
        if z >= P.FLOOR_Z[fid] - 1e-6:
            cur = fid
    return cur


def _ang(x, y):
    return math.degrees(math.atan2(y, x)) % 360


def _dang(a, b):
    return abs(((a - b) + 180) % 360 - 180)


def _rooms(fid):
    return [r for r in P.ROOMS if r["floor"] == fid]


def _bay_half_deg(room):
    w = 2 * P.GALLERY_R * math.sin(math.radians((room["a1"] - room["a0"]) / 2)) * 0.85
    return math.degrees((w / 2) / P.GALLERY_R), P.FLOOR_H[room["floor"]] - P.SLAB_T - 0.55


def _outer_open(a, z, fid):
    """바깥벽 구멍 중 사람이 지나는 것(정문 · 발코니 문 · 테라스 문) — 창은 막힌 것으로 본다(장식이 창을 가리면 안 되니)"""
    z0 = P.FLOOR_Z[fid]
    if fid == "F1" and _dang(a, 0) < 8 and z < 6.2:
        return True
    doors = [r["balcony"] for r in _rooms(fid) if r.get("balcony") is not None]
    if fid == "UP1":
        doors += list(P.TERRACE_DOORS)
    return any(_dang(a, d) < 3.0 for d in doors) and z < z0 + 3.4


def _ring_open(a, z, fid):
    z0 = P.FLOOR_Z[fid]
    for r in _rooms(fid):
        if r.get("hall"):
            half, top = _bay_half_deg(r)
            if _dang(a, (r["a0"] + r["a1"]) / 2) < half and z < z0 + top:
                return True
        elif r.get("door"):
            half = math.degrees((r["door"]["w"] / 2) / P.GALLERY_R)
            if _dang(a, r["door"]["at"]) < half and z < z0 + 3.0:
                return True
    return False


def penetrations(points, center):
    """점들이 벽 속에 든 깊이 · 밀어낼 방향 — [(벽 이름, 깊이 m, (dx, dy))]. center = 장식 가운데(어느 쪽으로 밀지)"""
    cx, cy, cz = center
    c_r = math.hypot(cx, cy)
    out = []
    for x, y, z in points:
        if z < 0.02:
            continue
        fid = _floor_at(z)
        r = math.hypot(x, y)
        a = _ang(x, y)
        ux, uy = (x / r, y / r) if r > 1e-6 else (1.0, 0.0)
        z_rel = z - P.FLOOR_Z[fid]
        top = P.FLOOR_H[fid] - P.SLAB_T
        # 바깥벽
        ri, ro = P.r_in(z), P.r_out(z)
        if ri < r < ro and not _outer_open(a, z, fid):
            if c_r < ri + 0.01:
                out.append(("바깥벽 안면", r - ri, (-ux, -uy)))
            else:
                out.append(("바깥벽 바깥면", ro - r, (ux, uy)))
        if not _rooms(fid) or z_rel > top:
            continue
        # 회랑 고리벽
        g0, g1 = P.GALLERY_R - P.INNER_T / 2, P.GALLERY_R + P.INNER_T / 2
        if g0 < r < g1 and not _ring_open(a, z, fid):
            if c_r < P.GALLERY_R:
                out.append(("회랑 고리벽(대홀 쪽)", r - g0, (-ux, -uy)))
            else:
                out.append(("회랑 고리벽(방 쪽)", g1 - r, (ux, uy)))
        # 칸막이(방 경계 각) — 옆문은 비운다
        links = {round(l % 360, 3) for rm in _rooms(fid) for l in rm.get("links", [])}
        for rm in _rooms(fid):
            b = rm["a0"] % 360
            if r < g1 or r > ri:
                continue
            bx, by = math.cos(math.radians(b)), math.sin(math.radians(b))
            along = x * bx + y * by
            d = -x * by + y * bx                           # 칸막이 평면에서 떨어진 거리(왼쪽 +)
            if along <= 0 or abs(d) >= P.PART_T / 2:
                continue
            if round(b, 3) in links and z_rel < 2.6 and abs(along - (g1 + (ri - g1) * 0.45)) < 0.7:
                continue                                   # 옆문(칸막이 길이 45 % 자리, 폭 1.4 m)
            side = 1.0 if (-cx * by + cy * bx) >= 0 else -1.0
            nx, ny = -by * side, bx * side
            out.append((f"칸막이 {b:.0f}°", P.PART_T / 2 - d * side, (nx, ny)))
    return out


def push_out(points, center, rounds=4):
    """벽 속에서 빼낼 이동(dx, dy, m). 가장 깊은 것부터 여러 번"""
    tx, ty = 0.0, 0.0
    pts = list(points)
    for _ in range(rounds):
        hits = [h for h in penetrations(pts, (center[0] + tx, center[1] + ty, center[2])) if h[1] > 0.001]
        if not hits:
            break
        name, depth, (nx, ny) = max(hits, key=lambda h: h[1])
        mx, my = nx * (depth + CLEAR), ny * (depth + CLEAR)
        tx, ty = tx + mx, ty + my
        pts = [(x + mx, y + my, z) for x, y, z in pts]
    return tx, ty


def surface_gap(points, surface):
    """벽면까지 가장 가까운 점의 거리(m, 음수 = 벽 속). surface: outer_in · outer_out · ring_hall · ring_room"""
    best = None
    for x, y, z in points:
        r = math.hypot(x, y)
        if surface == "outer_in":
            g = P.r_in(z) - r
        elif surface == "outer_out":
            g = r - P.r_out(z)
        elif surface == "ring_hall":
            g = (P.GALLERY_R - P.INNER_T / 2) - r
        else:
            g = r - (P.GALLERY_R + P.INNER_T / 2)
        best = g if best is None else min(best, g)
    return best


def mount(points, center, surface):
    """벽 장식을 벽면에 붙이는 반지름 방향 이동(dx, dy, m) — 묻혔으면 빼고, 떠 있으면 붙인다(틈 CLEAR)"""
    gap = surface_gap(points, surface)
    r = math.hypot(center[0], center[1])
    ux, uy = center[0] / r, center[1] / r
    toward = {"outer_in": 1.0, "outer_out": -1.0, "ring_hall": 1.0, "ring_room": -1.0}[surface]   # 벽 쪽(반지름 + 이면 1)
    move = (gap - CLEAR) * toward
    return ux * move, uy * move
