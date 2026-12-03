"""막은 면(UV 넓이 0 삼각형) UV · 법선 다시 맞춤 — glb 를 직접 고쳐 정점 수 · 순서 · 위치 · 인덱스는 그대로(2026-12-02, 할시온 목 뒤 흰 조각 · 가슴 이음 선).

    python art/tools/glb_cap_fix.py <in.glb> <out.glb> [--r 0.025] [--patch 0.05] [--white 0.7] [--medoid] [--nocont] [--orient] [--noray] [--nosurfn] [--mirror-x]

- 대상: `blender_hole_fill.py` 가 막은 면 · Tripo 의 막 면처럼 세 꼭짓점 UV 가 한 점인 삼각형(대개 자기 정점만 씀 — glTF 가 UV 가 다른 자리에서 정점을 나눠 둠).
  그 정점들의 TEXCOORD_0 · NORMAL 값만 바꾼다(--orient 면 안을 보는 막은 면의 감김도 — 한 면 재질 엔진용). 진짜 면 정점 UV 는 안 건드린다(검산 출력 `real-vertex uv max change 0.0`).
- 색: 막은 면 가운데에서 --r 안 · 같은 쪽을 보는(면 법선 dot > 0.2) 진짜 면들의 텍스처 색을 넓이 가중으로 무리 짓고(색 거리 < 0.12),
  가장 큰 무리에서 가장 가까운 면의 UV 를 쓴다(--medoid 면 무리 가운데 색). 흰 자리(채도 낮고 밝음)는 둘레 넓이의 --white 비율을 넘지 않으면 빼고 고른다
  — 할시온 목 뒤 세로 막은 면이 뺨 흰 자리를 집던 것.
- UV 모양: 고른 면의 3D → UV 아핀을 막은 면에 적용해 그 면 UV 가운데로 옮기고 --patch 배로 줄임 → UV 넓이가 0 이 아니라 탄젠트가 이웃 면 방향으로 잡힌다
  (넓이 0 이면 노멀 맵 · 반사가 엉뚱하게 잡혀 막은 자리가 밝은 띠로 보였다).
- 방향: 막은 면 묶음마다 앞 · 뒤로 광선을 쏘아 안을 보는 묶음을 찾고, 그 묶음은 색을 바깥쪽 이웃에서 고른다(두 면 재질에서 뒤쪽이 보여 파란 테두리로 남던 것).
- 이어 붙이기(--nocont 로 끔): 세 꼭짓점이 모두 진짜 정점과 3 mm 안이고 그 UV 들이 한 섬 안에서 이어지면 정점마다 그 UV(텍스처가 끊김 없이 이어짐).
- 법선: 묶음마다 둘레 겉면 법선(R 안 바깥쪽 진짜 면 법선 가중 평균, 안을 보는 묶음은 부호 반대). 겉면 법선을 못 찾으면 같은 쪽을 보는 가까운 진짜 정점 3 개 평균,
  그것도 없으면 면 법선. 반대편 · 안쪽 면 법선을 집거나 옆벽이 제 면 법선을 쓰면 막은 자리가 테두리 줄로 보였다.
"""
import sys
import io
import json
import struct

import numpy as np
from PIL import Image

CT = {5126: np.float32, 5125: np.uint32, 5123: np.uint16, 5121: np.uint8}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}


class Glb:
    def __init__(self, path):
        d = open(path, "rb").read()
        assert d[:4] == b"glTF"
        n = struct.unpack_from("<I", d, 12)[0]
        self.j = json.loads(d[20:20 + n])
        o = 20 + n
        bn = struct.unpack_from("<I", d, o)[0]
        self.bin = bytearray(d[o + 8:o + 8 + bn])

    def acc(self, i):
        a = self.j["accessors"][i]
        bv = self.j["bufferViews"][a["bufferView"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        dt = np.dtype(CT[a["componentType"]])
        nc = NC[a["type"]]
        stride = bv.get("byteStride", 0)
        assert stride in (0, dt.itemsize * nc), "interleaved"
        return np.frombuffer(self.bin, dt, a["count"] * nc, off).reshape(a["count"], nc) if nc > 1 else np.frombuffer(self.bin, dt, a["count"], off)

    def put(self, i, arr):
        a = self.j["accessors"][i]
        bv = self.j["bufferViews"][a["bufferView"]]
        off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
        b = np.ascontiguousarray(arr, CT[a["componentType"]]).tobytes()
        self.bin[off:off + len(b)] = b
        if "min" in a and a["type"] != "SCALAR":
            a["min"] = arr.min(0).tolist()
            a["max"] = arr.max(0).tolist()

    def image(self, idx=0):
        im = self.j["images"][idx]
        bv = self.j["bufferViews"][im["bufferView"]]
        off = bv.get("byteOffset", 0)
        return Image.open(io.BytesIO(bytes(self.bin[off:off + bv["byteLength"]]))).convert("RGB")

    def save(self, path):
        js = json.dumps(self.j, separators=(",", ":")).encode()
        js += b" " * ((4 - len(js) % 4) % 4)
        bn = bytes(self.bin) + b"\0" * ((4 - len(self.bin) % 4) % 4)
        tot = 12 + 8 + len(js) + 8 + len(bn)
        with open(path, "wb") as f:
            f.write(b"glTF" + struct.pack("<II", 2, tot))
            f.write(struct.pack("<I", len(js)) + b"JSON" + js)
            f.write(struct.pack("<I", len(bn)) + b"BIN\0" + bn)



src, out = sys.argv[1], sys.argv[2]
PATCH = float(sys.argv[sys.argv.index("--patch") + 1]) if "--patch" in sys.argv else 0.05
WHITE_MAX = float(sys.argv[sys.argv.index("--white") + 1]) if "--white" in sys.argv else 0.7
NEAREST = "--medoid" not in sys.argv
R = float(sys.argv[sys.argv.index("--r") + 1]) if "--r" in sys.argv else 0.025
g = Glb(src)
pr = g.j["meshes"][0]["primitives"][0]
ai = pr["attributes"]
P = g.acc(ai["POSITION"]).astype(float)
UV0 = g.acc(ai["TEXCOORD_0"]).astype(float)
UV = UV0.copy()
N = g.acc(ai["NORMAL"]).astype(float).copy()
I = g.acc(pr["indices"]).astype(int).reshape(-1, 3)
mat = g.j["materials"][pr["material"]]
img = np.asarray(g.image(g.j["textures"][mat["pbrMetallicRoughness"]["baseColorTexture"]["index"]]["source"])).astype(float) / 255
Hh, Ww = img.shape[:2]


def col(uv):
    x = np.clip((uv[:, 0] % 1) * Ww, 0, Ww - 1).astype(int)
    y = np.clip((uv[:, 1] % 1) * Hh, 0, Hh - 1).astype(int)
    return img[y, x]


u = UV[I]
area = np.abs((u[:, 1, 0] - u[:, 0, 0]) * (u[:, 2, 1] - u[:, 0, 1]) - (u[:, 2, 0] - u[:, 0, 0]) * (u[:, 1, 1] - u[:, 0, 1])) / 2
z = area < 1e-12
real = np.where(~z)[0]
fill = np.where(z)[0]
rcen = P[I[real]].mean(1)
e1 = P[I[real, 1]] - P[I[real, 0]]
e2 = P[I[real, 2]] - P[I[real, 0]]
rn = np.cross(e1, e2)
rarea = np.linalg.norm(rn, axis=1)
rn = rn / np.maximum(rarea[:, None], 1e-12)
ruv = UV[I[real]].mean(1)
rcol = col(ruv)
rv = np.unique(I[real])

# 정점을 함께 쓰는 막은 면 묶음
par = {}
def f(a):
    par.setdefault(a, a)
    while par[a] != a:
        par[a] = par[par[a]]; a = par[a]
    return a
for t in fill:
    for k in (1, 2):
        ra, rb = f(I[t, 0]), f(I[t, k])
        if ra != rb: par[ra] = rb
comp = {}
for t in fill:
    comp.setdefault(f(I[t, 0]), []).append(t)
shared_real = set(np.intersect1d(np.unique(I[fill]), rv).tolist())

# 방향 보기(--noray 로 끔; 감김 뒤집기는 --orient 일 때만 — 언리얼 M_GrimCreature 는 두 면 재질이라 뒤를 보는 막은 면도 그려지므로 기본은 인덱스 그대로, 색만 바깥쪽 이웃에서): 막은 면 묶음마다 면 법선 쪽 원뿔 · 반대쪽 원뿔로 광선 8 개씩 쏘아 메시 밖으로 빠지는 수를 센다.
# 반대쪽이 확실히 더 빠지면(+2 넘게) 안을 보는 면 → 감김(인덱스 두 개)을 뒤집는다. 한 면 재질이라 뒤를 보는 막은 면은
# 지워져 배경이 비쳤다(할시온 가슴 이음 선의 밝은 줄). 정점 수 · 순서 · 위치는 그대로, 인덱스만 바뀐다.
I = I.copy()
T0, T1, T2 = P[I[:, 0]], P[I[:, 1]], P[I[:, 2]]
E1, E2 = T1 - T0, T2 - T0


def escapes(orig, dirs):
    out = []
    for d_ in dirs:
        pv = np.cross(d_, E2)
        det = (E1 * pv).sum(1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1 / np.where(ok, det, 1), 0)
        tv = orig - T0
        uu = (tv * pv).sum(1) * inv
        qv = np.cross(tv, E1)
        vv = (qv @ d_) * inv
        tt = (qv * E2).sum(1) * inv
        hit = ok & (uu >= 0) & (vv >= 0) & (uu + vv <= 1) & (tt > 1e-4)
        out.append(not hit.any())
    return sum(out)


rng_ = np.random.default_rng(3)
JIT = rng_.normal(size=(7, 3))
flipped = 0
inward = set()   # 안을 보는 막은 면 묶음 — 색 고를 때 바깥쪽(반대) 법선으로 이웃을 찾는다(두 면 재질에서 뒤쪽이 보이므로)
if "--noray" not in sys.argv:
    for c, ts in comp.items():
        fn_ = np.zeros(3)
        for t in ts:
            fn_ += np.cross(P[I[t, 1]] - P[I[t, 0]], P[I[t, 2]] - P[I[t, 0]])
        if np.linalg.norm(fn_) < 1e-12:
            continue
        fn_ /= np.linalg.norm(fn_)
        cen_ = P[np.unique(I[ts])].mean(0)
        sc_ = []
        for sgn in (1, -1):
            dirs = [sgn * fn_] + [(sgn * fn_ + 0.5 * j / np.linalg.norm(j)) for j in JIT]
            dirs = [d_ / np.linalg.norm(d_) for d_ in dirs]
            sc_.append(escapes(cen_ + sgn * fn_ * 2e-4, dirs))
        if sc_[1] > sc_[0] + 2:
            inward.add(c)
            if "--orient" in sys.argv:
                for t in ts:
                    I[t] = I[t][[0, 2, 1]]
                flipped += 1
print(f"[capfix] orientation: inward cap groups {len(inward)} of {len(comp)} (winding flipped {flipped})")

changed = skipped = 0
outn = {}
nowhite = [0]
dcs, marks = [], []
for c, ts in comp.items():
    vs = np.unique(I[ts])
    if any(v in shared_real for v in vs):
        skipped += 1
        continue
    cen = P[vs].mean(0)
    fn = np.zeros(3)
    for t in ts:
        a, b, cc = P[I[t]]
        fn += np.cross(b - a, cc - a)
    fn /= max(np.linalg.norm(fn), 1e-12)
    dist = np.linalg.norm(rcen - cen, axis=1)
    if c in inward and "--orient" not in sys.argv:
        fn = -fn
    outn[c] = (fn.copy(), cen.copy(), vs)
    # 색 이웃은 막은 면 제 법선이 아니라 둘레 겉면 법선 쪽을 보는 면에서 — 계단 옆벽(겉면과 직각)이 옆 · 안쪽 파란 면을 집지 않게
    sel_ = np.where((dist < R) & (rn @ fn > -0.1))[0]
    if len(sel_) >= 3 and "--nosurfn" not in sys.argv:
        ns_ = (rn[sel_] * (rarea[sel_] / (dist[sel_] + 0.005))[:, None]).sum(0)
        if np.linalg.norm(ns_) > 1e-9:
            fn = ns_ / np.linalg.norm(ns_)
    cand = np.where((dist < R) & (rn @ fn > 0.2))[0]
    if len(cand) < 6:
        cand = np.argsort(dist + 10 * (rn @ fn <= 0.2))[:12]
    # 흰 자리(뺨 · 목 흰 깃)는 둘레 넓이의 70 % 넘게 희지 않으면 고르지 않는다 — 목 뒤 흰 조각(할시온, 메인 12-02)
    wh = (rcol[cand].min(1) > 0.55) & (rcol[cand].max(1) - rcol[cand].min(1) < 0.2)
    if wh.any() and (~wh).any() and rarea[cand][wh].sum() / rarea[cand].sum() < WHITE_MAX:
        cand = cand[~wh]; nowhite[0] += 1
    cs = rcol[cand]
    w = rarea[cand]
    d = np.linalg.norm(cs[:, None] - cs[None], axis=2)
    score = ((d < 0.12) * w[None]).sum(1)
    grp = np.where(d[np.argmax(score)] < 0.12)[0]
    m = (cs[grp] * w[grp, None]).sum(0) / w[grp].sum()
    pick = cand[grp[np.argmin(dist[cand[grp]])]] if NEAREST else cand[grp[np.argmin(np.linalg.norm(cs[grp] - m, axis=1))]]
    old = col(UV0[vs[:1]])[0]
    UV[vs] = ruv[pick]
    if PATCH > 0:
        # 고른 진짜 면의 3D → UV 아핀을 막은 면 정점에 적용해 그 면 UV 가운데로 옮기고 PATCH 배로 줄임 —
        # UV 넓이가 0 이 아니게 되어 탄젠트(노멀 맵 · 반사)가 이웃 면과 같은 방향으로 잡힌다.
        A, Bv, Cv = P[I[real[pick]]]
        ua, ub, uc = UV0[I[real[pick]]]
        M = np.stack([Bv - A, Cv - A], 1)
        st, *_ = np.linalg.lstsq(M, (P[vs] - A).T, rcond=None)
        uvs = ua + st[0][:, None] * (ub - ua) + st[1][:, None] * (uc - ua)
        UV[vs] = ruv[pick] + PATCH * (uvs - uvs.mean(0))
    dc = float(np.linalg.norm(old - rcol[pick]))
    dcs.append(dc)
    marks.append(np.r_[cen, dc])
    changed += 1
# 이어 붙이기: 막은 면 세 정점이 모두 진짜 정점과 거의 같은 자리(EPS 안)이고, 그 진짜 정점 UV 가 한 섬 안에서 이어지면
# (UV 변 길이 / 3D 변 길이 가 진짜 면 중앙값의 CONT 배 안) 정점마다 그 UV — 텍스처가 둘레와 끊김 없이 이어진다.
EPS = float(sys.argv[sys.argv.index("--eps") + 1]) if "--eps" in sys.argv else 0.003
CONT = 3.0
ruvl = np.linalg.norm(UV[I[real, 1]] - UV[I[real, 0]], axis=1)
r3l = np.linalg.norm(P[I[real, 1]] - P[I[real, 0]], axis=1)
dens = np.median(ruvl[r3l > 1e-6] / r3l[r3l > 1e-6])
Prv = P[rv]
cont = 0
if "--nocont" not in sys.argv:
    for c, ts in comp.items():
        if len(ts) != 1:
            continue
        t = ts[0]
        if any(v in shared_real for v in I[t]):
            continue
        opts = []
        ok = True
        for v in I[t]:
            dd = np.linalg.norm(Prv - P[v], axis=1)
            near = np.where(dd < max(EPS, dd.min() + 1e-6))[0]
            if dd.min() > EPS:
                ok = False; break
            opts.append(np.unique(UV0[rv[near]].round(6), axis=0)[:6])
        if not ok:
            continue
        best, bs = None, 1e9
        for a_ in opts[0]:
            for b_ in opts[1]:
                for c_ in opts[2]:
                    s = np.linalg.norm(a_ - b_) + np.linalg.norm(b_ - c_) + np.linalg.norm(c_ - a_)
                    if s < bs: bs, best = s, (a_, b_, c_)
        tri3 = P[I[t]]
        good = True
        for i, j in ((0, 1), (1, 2), (2, 0)):
            l3 = np.linalg.norm(tri3[i] - tri3[j])
            lu = np.linalg.norm(best[i] - best[j])
            if lu > CONT * dens * max(l3, 1e-4) + 1e-4:
                good = False
        if good:
            cnew = col(np.array(best).mean(0)[None])[0]
            cpick = col(UV[I[t]].mean(0)[None])[0]
            isw = lambda c_: c_.min() > 0.55 and c_.max() - c_.min() < 0.2
            if isw(cnew) and not isw(cpick):   # 흰 자리로 이어 붙이지 않음(목 뒤 흰 조각)
                continue
            UV[I[t]] = np.array(best); cont += 1
print(f"[capfix] continuous (per-vertex neighbour uv) {cont} tris, texel density {dens:.3f}/m")
# 법선
fv = np.unique(I[fill])
fv = np.array([v for v in fv if v not in shared_real])
Prv = P[rv]
# 막은 정점의 면 법선(그 정점을 쓰는 막은 면들 합) — 이 쪽을 보는 진짜 정점만 이웃으로(반대편 · 안쪽 면 법선을 집지 않게)
fnv = np.zeros_like(P)
for t in fill:
    a_, b_, c_ = P[I[t]]
    fnv[I[t]] += np.cross(b_ - a_, c_ - a_)
fnv /= np.maximum(np.linalg.norm(fnv, axis=1, keepdims=True), 1e-12)
NRM_OK = 0
for s in range(0, len(fv), 400):
    ch = fv[s:s + 400]
    D = np.linalg.norm(P[ch, None] - Prv[None], axis=2)
    nn = np.argsort(D, axis=1)[:, :12]
    for k, v in enumerate(ch):
        cand_ = nn[k][(N[rv[nn[k]]] @ fnv[v]) > 0.3][:3]
        if len(cand_) == 0 or D[k, cand_[0]] > 0.01:
            N[v] = fnv[v]
            continue
        w = 1 / (D[k, cand_] + 1e-4)
        n = (N[rv[cand_]] * w[:, None]).sum(0)
        if np.linalg.norm(n) > 1e-6:
            N[v] = n / np.linalg.norm(n); NRM_OK += 1
print(f"[capfix] normals from same-facing neighbours {NRM_OK} / {len(fv)} (rest = face normal)")
# 겉면 법선(--nosurfn 로 끔): 막은 면 묶음마다 R 안 진짜 면 중 바깥쪽(out)과 dot > -0.1 인 면 법선의 가중 평균 = 그 자리 겉면 법선을
# 묶음 정점에 준다. 계단 옆벽처럼 겉면과 직각인 막은 면이 제 면 법선을 쓰면 어둡거나 밝은 테두리 줄로 보였다.
# 안을 보는 묶음(감김이 안쪽)은 두 면 재질이 뒤쪽에서 법선을 뒤집으므로 부호를 반대로 둔다.
SURF = 0
if "--nosurfn" not in sys.argv:
    for c, (fo, cen_, vs_) in outn.items():
        dist_ = np.linalg.norm(rcen - cen_, axis=1)
        sel = np.where((dist_ < R) & (rn @ fo > -0.1))[0]
        if len(sel) < 3:
            continue
        ns = (rn[sel] * (rarea[sel] / (dist_[sel] + 0.005))[:, None]).sum(0)
        if np.linalg.norm(ns) < 1e-9:
            continue
        ns /= np.linalg.norm(ns)
        if c in inward and "--orient" not in sys.argv:
            ns = -ns
        N[vs_] = ns
        SURF += 1
print(f"[capfix] surface normals set for {SURF} cap groups")
# --mirror-x(12-03 볼퍼팅어 4 판): x < 0 쪽 막은 면 정점 UV 를 x > 0 쪽 거울 자리 가장 가까운 막은 면 정점 UV 로 — 한쪽이 고른 털빛이
# 둘레와 안 맞을 때(오른 뒷다리 안쪽 크림 띠) 좌우를 같은 빛으로.
cv_ = np.array([v for v in np.unique(I[fill]) if v not in shared_real], int)
if len(cv_):
    for side_, sel_ in (("x>0", P[cv_, 0] > 0), ("x<0", P[cv_, 0] < 0)):
        if sel_.any():
            print(f"[capfix] {side_} 막은 면 정점 {sel_.sum()} · 평균 색(sRGB) {np.round(col(UV[cv_[sel_]]).mean(0), 3)}")
if "--mirror-x" in sys.argv and len(cv_):
    Lv_, Rv_ = cv_[P[cv_, 0] > 0], cv_[P[cv_, 0] < 0]
    mp_ = P[Rv_] * np.array([-1.0, 1.0, 1.0])
    near_ = np.array([np.argmin(((P[Lv_] - q) ** 2).sum(1)) for q in mp_])
    UV[Rv_] = UV[Lv_[near_]]
    print(f"[capfix] --mirror-x: x<0 막은 면 정점 {len(Rv_)} 의 UV 를 거울 자리 x>0 정점 UV 로 · 평균 색 {np.round(col(UV[Rv_]).mean(0), 3)}")
dcs = np.array(dcs)
print(f"[capfix] white candidates dropped in {nowhite[0]} groups")
print(f"[capfix] verts {len(P)} tris {len(I)} cap-tris {len(fill)} groups {len(comp)} -> uv changed {changed} (color diff > 0.15: {(dcs > 0.15).sum()}) normals {len(fv)} skipped {skipped}")
g.put(ai["TEXCOORD_0"], UV.astype(np.float32))
g.put(ai["NORMAL"], N.astype(np.float32))
g.put(pr["indices"], I.ravel())
g.save(out)
if "--mark" in sys.argv:
    np.save(sys.argv[sys.argv.index("--mark") + 1], np.array(marks))
h, s0 = Glb(out), Glb(src)
assert np.array_equal(h.acc(ai["POSITION"]), s0.acc(ai["POSITION"]))
assert np.array_equal(np.sort(h.acc(pr["indices"]).reshape(-1, 3), 1), np.sort(s0.acc(pr["indices"]).reshape(-1, 3), 1))   # 삼각형마다 같은 정점(감김만 다를 수 있음)
print(f"[capfix] index triangles with flipped winding: {int((h.acc(pr['indices']).reshape(-1, 3) != s0.acc(pr['indices']).reshape(-1, 3)).any(1).sum())}")
ruv_changed = np.abs(h.acc(ai["TEXCOORD_0"])[rv] - s0.acc(ai["TEXCOORD_0"])[rv]).max()
print(f"[capfix] same positions + indices, real-vertex uv max change {ruv_changed}")
