"""정리한 생물 메시(GLB) 손보기 — 리깅 전 정적 메시 단계(2026-12-02, 남은 16종).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_mesh_fix.py -- <메시.glb> [--drop-islands 0.02] [--flatten-below 0.22 --flatten-axis y --flatten-keep 0.12]

- --drop-islands R: 이음매를 붙여(같은 자리 정점 묶음) 본 덩어리와 떨어진 조각 중, 가장 가까운 본체 점이 크기 × R 보다 먼 것을 지운다.
  Tripo 가 가지 끝 꽃 · 버섯을 몸에서 떼어 공중에 띄운 것(드라이아드 사슴 꽃 여섯, 히시 버섯 셋).
- --flatten-below F --flatten-axis y --flatten-keep K: 높이의 아래 F 비율(바닥 쪽)을 축(y = 앞뒤) 방향으로 K 배 납작하게 — 위로 갈수록 부드럽게 원래대로.
  세이렌 꼬리지느러미가 정면 · 옆 모두 넓은 원뿔 치마로 굳은 것을 한 평면(정면에서 부채, 옆에서 얇은 판)으로.
- --grow "bx,by,bz,cx,cy,cz,r,f": 부위 키우기 — 가운데 (cx,cy,cz) 반지름 r(m) 안 정점을 밑동 (bx,by,bz) 에서 바깥으로 f 배(가운데 1 → 가장자리 0 부드럽게).
  카르키노스 오른쪽 큰 집게가 콘셉트보다 작았다(정면 너비 1.6 배 → 콘셉트 2 배 남짓).
- --soften "x0,x1,y0,y1,z0,z1,n,inflate": 상자 안(경계 상자 비율 0~1) 정점을 이웃 평균으로 n 번 부드럽게 + 법선 방향으로 inflate(m) 부풀림 —
  얇은 칼날 · 날카로운 모서리를 두껍고 둥글게(라이쥬 꼬리 끝 금빛 쐐기).
- --grow 는 ; 로 여럿(아팡크 좌우 어깨 · 앞다리).
- --stretch "bx,by,bz,sx,sy,sz,ymin,zmin,blend": y > ymin 이고 z > zmin 인 곳(경계에서 blend m 동안 부드럽게)을 밑동 (bx,by,bz) 에서 축마다 sx · sy · sz 배 —
  라이쥬 꼬리가 Tripo 에서 몸길이의 절반으로 줄었다(시트는 몸길이 이상) → 길이 · 높이를 늘리고 굵기는 조금만.
- --squeeze-x "zmax,blend,xkeep,xblend,k": 높이 zmax 아래(위로 blend m 동안 풀림), |x| > xkeep 인 곳(xblend m 동안 부드럽게)의 옆 퍼짐을 k 배로 —
  천둥새 아래 깃이 다리 둘레 치마처럼 좌우로 퍼졌다 → 몸 뒤 폭풍 구름 꼬리처럼 모이게(다리는 |x| < xkeep 이라 그대로).
- --hump "y0,y1,y2,y3,zlo,zhi,kz,kx": 앞뒤 사다리꼴(y0 → y1 오르고 y2 → y3 내림) × 높이 zlo → zhi 무게로 땅 기준 높이 kz 배 · 옆 kx 배 —
  아팡크가 길고 낮은 도마뱀 실루엣 → 콘셉트의 어깨가 솟은 육중한 짐승(메인 12-02 「어깨 · 가슴 1.4 배 넘게」). 발은 zlo 아래라 그대로, 머리는 y0 앞이라 낮게 남는다.
- --legs "y0,y1,zmax,blend,k": y0 ~ y1 의 높이 zmax 아래 다리를 좌우 다리 가운데 축에서 k 배 굵게(아팡크 앞다리).
- --tail-shorten "ystart,k": y > ystart 를 k 배로 당김(아팡크 꼬리 2.25 m → 1.2 m 남짓).
- --rotate-x "yp,zp,y0,y1,deg,zmax,zbl": 뒤쪽(y0 → y1 동안 0 → deg 도) · 높이 zmax 아래 정점을 (yp, zp) 둘레로 들어 올림 —
  천둥새 꼬리깃이 땅까지 처져 정면에서 다리 둘레 치마로 보였다 → 뒤로 흐르는 폭풍 구름 꼬리처럼. 날개(zmax 위)는 그대로.
- --delete-box "x0,x1,y0,y1,z0,z1[;…]": 상자(절대 m) 안을 지우고 떨어진 조각도 지운 뒤 구멍을 부채로 막는다(UV 는 둘레 평균) —
  페리톤 Tripo 메시가 시트(다리 둘)와 달리 발굽 넷(앞 y −0.72 · 뒤 y −0.2) → 앞다리 한 쌍을 지우고 가슴 아래를 막음(2026-12-02).
- --shift "x0,x1,y0,y1,z0,z1,dx,dy,dz,zfull,zzero[;…]": 상자 안을 옮김(zfull 아래 다 → zzero 위 0) — 남은 다리를 몸 무게 중심 아래로,
  왼다리는 반 걸음 앞으로(시트 4판처럼 옆에서 두 다리가 겹치지 않게).
- 결과는 같은 이름 GLB 에 덮어쓰고(텍스처 그대로), .blend 도 다시 저장한다.
"""
import os
import sys

import bmesh
import bpy
from mathutils.kdtree import KDTree

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = os.path.abspath(argv[0])


def opt(name, default=None, cast=float):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


DROP = opt("--drop-islands")
FLAT = opt("--flatten-below")
AXIS = opt("--flatten-axis", "y", str)
KEEP = opt("--flatten-keep", 0.12)
GROW = opt("--grow", None, str)
SOFT = opt("--soften", None, str)
STRETCH = opt("--stretch", None, str)
SQUEEZE = opt("--squeeze-x", None, str)
HUMP = opt("--hump", None, str)
LEGS = opt("--legs", None, str)
TAILK = opt("--tail-shorten", None, str)
ROTX = opt("--rotate-x", None, str)
DELBOX = opt("--delete-box", None, str)
SHIFT = opt("--shift", None, str)

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
ob = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = ob.data
bm = bmesh.new()
bm.from_mesh(me)
bm.verts.ensure_lookup_table()
size = max(ob.dimensions)

if DROP:
    # 이음매(UV)로 갈린 정점을 위치로 묶어 덩어리를 센다 — 메시 자체는 묶지 않는다(UV 보존)
    key = lambda co: (round(co.x / (size * 0.0005)), round(co.y / (size * 0.0005)), round(co.z / (size * 0.0005)))
    parent = list(range(len(bm.verts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[ra] = rb
    first = {}
    for v in bm.verts:
        k = key(v.co)
        if k in first:
            union(v.index, first[k])
        else:
            first[k] = v.index
    for e in bm.edges:
        union(e.verts[0].index, e.verts[1].index)
    comps = {}
    for v in bm.verts:
        comps.setdefault(find(v.index), []).append(v.index)
    comps = sorted(comps.values(), key=len, reverse=True)
    main = comps[0]
    kd = KDTree(len(main))
    for i, vi in enumerate(main):
        kd.insert(bm.verts[vi].co, i)
    kd.balance()
    drop = []
    for c in comps[1:]:
        d = min(kd.find(bm.verts[vi].co)[2] for vi in c)
        if d > size * DROP:
            drop.extend(c)
            print(f"[fix] 떨어진 조각 지움: 정점 {len(c)} · 본체에서 {d * 100:.1f} cm")
    bmesh.ops.delete(bm, geom=[bm.verts[i] for i in drop], context="VERTS")
    bm.verts.ensure_lookup_table()

if FLAT:
    zs = [v.co.z for v in bm.verts]
    z0, z1 = min(zs), max(zs)
    top = z0 + (z1 - z0) * FLAT
    ax = "xyz".index(AXIS)
    band = [v for v in bm.verts if v.co.z < top]
    c = sum(v.co[ax] for v in band) / max(len(band), 1)
    for v in band:
        t = (top - v.co.z) / max(top - z0, 1e-6)          # 0 = 경계, 1 = 맨 아래
        s = 1.0 - (1.0 - KEEP) * min(1.0, t * 2.5) ** 1.5    # 경계에서 부드럽게 시작해 아래쪽은 KEEP 배
        v.co[ax] = c + (v.co[ax] - c) * s
    print(f"[fix] 아래 {FLAT:.0%} 를 {AXIS} 축으로 {KEEP} 배까지 납작하게(정점 {len(band)})")

def smooth01(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3 - 2 * t)


if GROW:
    from mathutils import Vector
    for one in GROW.split(";"):
        bx, by, bz, cx, cy, cz, r, f = (float(v) for v in one.split(","))
        base, cen = Vector((bx, by, bz)), Vector((cx, cy, cz))
        n = 0
        moved = []
        for v in bm.verts:
            d = (v.co - cen).length
            if d < r:
                w = smooth01(1.0 - d / r)                   # 부드러운 계단
                moved.append((v, v.co + (v.co - base) * (f - 1.0) * w))
                n += 1
        for v, c in moved:
            v.co = c
        print(f"[fix] 키움: 정점 {n} · {f} 배(가운데 {cen[:]} 반지름 {r} m)")

if STRETCH:
    bx, by, bz, sx, sy, sz, ymin, zmin, bl = (float(v) for v in STRETCH.split(","))
    n = 0
    for v in bm.verts:
        w = smooth01((v.co.y - ymin) / bl) * smooth01((v.co.z - zmin) / bl)
        if w > 0:
            d = (v.co.x - bx, v.co.y - by, v.co.z - bz)
            v.co.x = bx + d[0] * (1 + (sx - 1) * w)
            v.co.y = by + d[1] * (1 + (sy - 1) * w)
            v.co.z = bz + d[2] * (1 + (sz - 1) * w)
            n += 1
    print(f"[fix] 늘림: 정점 {n} · 축마다 {sx} · {sy} · {sz} 배")

if SQUEEZE:
    zmax, bl, xkeep, xbl, k = (float(v) for v in SQUEEZE.split(","))
    n = 0
    for v in bm.verts:
        w = smooth01((zmax - v.co.z) / bl) * smooth01((abs(v.co.x) - xkeep) / xbl)
        if w > 0:
            ax = abs(v.co.x)
            v.co.x = (1 if v.co.x > 0 else -1) * (xkeep + (ax - xkeep) * (1 - (1 - k) * w))
            n += 1
    print(f"[fix] 옆 모음: 정점 {n} · 높이 {zmax} m 아래 · |x| > {xkeep} m 를 {k} 배")

if HUMP:
    # 어깨 · 가슴 솟음: 앞뒤(y) 사다리꼴 무게 × 높이(z) 부드러운 무게로, 땅(z = 0) 기준 높이 kz 배 · 옆 kx 배 — 발은 그대로
    y0, y1, y2, y3, zlo, zhi, kz, kx = (float(v) for v in HUMP.split(","))
    n = 0
    for v in bm.verts:
        y = v.co.y
        wy = smooth01((y - y0) / max(y1 - y0, 1e-6)) * (1 - smooth01((y - y2) / max(y3 - y2, 1e-6)))
        w = wy * smooth01((v.co.z - zlo) / max(zhi - zlo, 1e-6))
        if w > 0:
            v.co.z *= 1 + (kz - 1) * w
            v.co.x *= 1 + (kx - 1) * w
            n += 1
    print(f"[fix] 솟음: 정점 {n} · 높이 {kz} 배 · 옆 {kx} 배(y {y1} ~ {y2})")

if LEGS:
    # 다리 굵게: y0 ~ y1(0.2 m 동안 부드럽게) · 높이 zmax 아래(blend 동안 풀림)를 좌우 다리마다 그 다리 가운데 축에서 k 배(앞뒤 · 옆)
    y0, y1, zmax, bl, k = (float(v) for v in LEGS.split(","))
    for sgn in (1, -1):
        foot = [v for v in bm.verts if y0 <= v.co.y <= y1 and v.co.z < zmax * 0.4 and v.co.x * sgn > 0]
        if not foot:
            continue
        cx = sum(v.co.x for v in foot) / len(foot)
        cy = sum(v.co.y for v in foot) / len(foot)
        n = 0
        for v in bm.verts:
            if v.co.x * sgn <= 0:
                continue
            w = smooth01((v.co.y - y0 + 0.2) / 0.2) * smooth01((y1 + 0.2 - v.co.y) / 0.2) * smooth01((zmax - v.co.z) / bl)
            if w > 0:
                v.co.x = cx + (v.co.x - cx) * (1 + (k - 1) * w)
                v.co.y = cy + (v.co.y - cy) * (1 + (k - 1) * w)
                n += 1
        print(f"[fix] 다리 굵게({'왼' if sgn > 0 else '오른'}): 가운데 ({cx:.2f}, {cy:.2f}) · 정점 {n} · {k} 배")

if TAILK:
    # 꼬리 줄이기: y > ystart 를 ystart 쪽으로 k 배(꼬리는 +Y — 블렌더 glTF 에서 머리는 -Y)
    ys, k = (float(v) for v in TAILK.split(","))
    n = 0
    for v in bm.verts:
        if v.co.y > ys:
            v.co.y = ys + (v.co.y - ys) * k
            n += 1
    print(f"[fix] 꼬리 줄임: 정점 {n} · y > {ys} 를 {k} 배")

if ROTX:
    # 뒤쪽 아래 깃을 X 축으로 들어 올림: 중심 (yp, zp), y0 → y1 동안 0 → deg 도, 높이 zmax 위(zbl 동안)는 그대로 — 날개는 안 움직인다
    import math
    yp, zp, y0, y1, deg, zmax, zbl = (float(v) for v in ROTX.split(","))
    n = 0
    for v in bm.verts:
        w = smooth01((v.co.y - y0) / max(y1 - y0, 1e-6)) * smooth01((zmax - v.co.z) / zbl)
        if w > 0:
            th = math.radians(deg) * w
            dy, dz = v.co.y - yp, v.co.z - zp
            v.co.y = yp + dy * math.cos(th) - dz * math.sin(th)
            v.co.z = zp + dy * math.sin(th) + dz * math.cos(th)
            n += 1
    print(f"[fix] 뒤 깃 들어 올림: 정점 {n} · 끝에서 {deg}°")

if DELBOX:
    # 상자(절대 좌표 m) 안 정점을 지우고, 생긴 구멍마다 가운데 점 부채로 막는다(가운데는 조금 아래로 — 둥근 배 밑).
    # UV 는 둘레 모서리의 이웃 면 UV 평균. 페리톤: Tripo 가 시트(다리 둘)와 달리 앞다리 한 쌍을 더 만들었다 → 앞다리 둘을 지우고 가슴 아래를 막음
    from mathutils import Vector
    # 이음매(UV)로 갈린 같은 자리 정점을 먼저 묶는다 — 안 묶으면 이음매 모서리가 모두 「구멍 둘레」로 잡혀 부채가 수천 장 생긴다(12-02 첫 시도 3,876 면)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * 0.0002)
    for box in DELBOX.split(";"):
        x0, x1, y0, y1, z0, z1 = (float(v) for v in box.split(","))
        gone = [v for v in bm.verts if x0 <= v.co.x <= x1 and y0 <= v.co.y <= y1 and z0 <= v.co.z <= z1]
        bmesh.ops.delete(bm, geom=gone, context="VERTS")
        print(f"[fix] 상자 지움: 정점 {len(gone)}")
    # 떨어져 남은 조각 지움(가장 큰 덩어리 하나만 — 이음매 묶어 셈)
    key2 = lambda co: (round(co.x / (size * 0.0005)), round(co.y / (size * 0.0005)), round(co.z / (size * 0.0005)))
    bm.verts.ensure_lookup_table()
    par = list(range(len(bm.verts)))

    def fnd(i):
        while par[i] != i:
            par[i] = par[par[i]]
            i = par[i]
        return i
    first = {}
    for v in bm.verts:
        k = key2(v.co)
        if k in first:
            par[fnd(v.index)] = fnd(first[k])
        else:
            first[k] = v.index
    for e in bm.edges:
        par[fnd(e.verts[0].index)] = fnd(e.verts[1].index)
    groups = {}
    for v in bm.verts:
        groups.setdefault(fnd(v.index), []).append(v)
    keep = set(max(groups.values(), key=len))
    extra = [v for v in bm.verts if v not in keep]
    bmesh.ops.delete(bm, geom=extra, context="VERTS")
    # 구멍 둘레 고리 찾기 — 경계 모서리를 위치 묶음으로 이어 고리마다 부채
    uvl = bm.loops.layers.uv.active
    bnd = [e for e in bm.edges if e.is_boundary]
    lowz = max(z0 for z0 in [float(b.split(",")[5]) for b in DELBOX.split(";")])
    bnd = [e for e in bnd if min(v.co.z for v in e.verts) < lowz + 0.25]
    adj = {}
    for e in bnd:
        a0, a1 = e.verts
        adj.setdefault(a0, []).append((a1, e))
        adj.setdefault(a1, []).append((a0, e))
    used = set()
    nfill = 0
    fans = []
    for start in list(adj):
        if start in used:
            continue
        loop, cur, prev = [], start, None
        while cur not in used:
            used.add(cur)
            loop.append(cur)
            nxt = [n for n, e in adj[cur] if n is not prev and n not in used]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
        if len(loop) < 3:
            continue
        cen = sum((v.co for v in loop), Vector()) / len(loop)
        cen.z -= 0.02
        cv = bm.verts.new(cen)
        uvs = {}
        for v in loop:
            us = [lp[uvl].uv.copy() for lp in v.link_loops] if uvl else []
            uvs[v] = sum(us, us[0] * 0) / len(us) if us else None
        cuv = sum((u for u in uvs.values() if u is not None), list(uvs.values())[0] * 0) / max(1, len([u for u in uvs.values() if u is not None]))
        for i in range(len(loop)):
            a0, a1 = loop[i], loop[(i + 1) % len(loop)]
            try:
                f = bm.faces.new((a1, a0, cv))
            except ValueError:
                continue
            if uvl:
                for lp in f.loops:
                    lp[uvl].uv = uvs.get(lp.vert) if lp.vert in uvs and uvs[lp.vert] is not None else cuv
            fans.append(f)
            nfill += 1
    bm.normal_update()
    # 새 부채 면이 바깥(배 밑 — 아래)을 보게
    flip = [f for f in fans if f.normal.z > 0]
    bmesh.ops.reverse_faces(bm, faces=flip)
    print(f"[fix] 구멍 막음: 부채 면 {nfill}")

if SHIFT:
    # 상자(절대 좌표 m — 경계에서 0.08 m 동안 부드럽게) 안을 (dx, dy, dz) 만큼 옮김, 높이 zfull 아래는 다 · zzero 위는 0(다리 밑동은 그대로).
    # 페리톤: 남은 다리 한 쌍을 시트처럼 몸 무게 중심 아래(꿩처럼)로 — 발이 앞으로, 넓적다리는 엉덩이에 붙은 채
    for one in SHIFT.split(";"):
        x0, x1, y0, y1, z0, z1, dx, dy, dz, zf, zz = (float(v) for v in one.split(","))
        n = 0
        for v in bm.verts:
            c = v.co
            w = smooth01((c.x - x0) / 0.08) * smooth01((x1 - c.x) / 0.08) * smooth01((c.y - y0) / 0.08) * smooth01((y1 - c.y) / 0.08) *                 smooth01((c.z - z0) / 0.08) * smooth01((z1 - c.z) / 0.08) * (1 - smooth01((c.z - zf) / max(zz - zf, 1e-6)))
            if w > 0:
                c.x += dx * w
                c.y += dy * w
                c.z += dz * w
                n += 1
        print(f"[fix] 옮김: 정점 {n} · ({dx}, {dy}, {dz}) m")

if SOFT:
    x0, x1, y0, y1, z0, z1, it, inf = (float(v) for v in SOFT.split(","))
    lo = [min(v.co[i] for v in bm.verts) for i in range(3)]
    hi = [max(v.co[i] for v in bm.verts) for i in range(3)]
    box = [(lo[i] + (hi[i] - lo[i]) * a, lo[i] + (hi[i] - lo[i]) * b) for i, (a, b) in enumerate(((x0, x1), (y0, y1), (z0, z1)))]
    # 이음매(UV)로 갈린 같은 자리 정점을 먼저 하나로 묶는다 — UV 는 면 모서리(loop)에 있어 그대로 남고, 묶지 않으면 따로 움직여 찢어진다(12-02 라이쥬 첫 시도)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * 0.0002)
    bm.verts.ensure_lookup_table()
    sel = [v for v in bm.verts if all(box[i][0] <= v.co[i] <= box[i][1] for i in range(3))]
    for _ in range(int(it)):
        new = {}
        for v in sel:
            nb = [e.other_vert(v).co for e in v.link_edges]
            if nb:
                new[v] = v.co * 0.5 + sum(nb, v.co * 0) / len(nb) * 0.5
        for v, c in new.items():
            v.co = c
    bm.normal_update()
    for v in sel:
        v.co = v.co + v.normal * inf
    print(f"[fix] 부드럽게 · 부풀림: 정점 {len(sel)} · {int(it)} 번 · {inf * 100:.1f} cm")

bm.to_mesh(me)
bm.free()
me.update()
bpy.ops.object.select_all(action="DESELECT")
ob.select_set(True)
bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.gltf(filepath=SRC, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(SRC)[0] + ".blend")
print("[fix] 저장", SRC, "면", len(me.polygons))
