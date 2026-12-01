"""젬냥 Tripo 결과(GLB) → 게임용 정리 — 블렌더를 화면 없이 돌린다(docs/art/mascot-3d.md 「3단계」).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/mascot/blender_gemew.py -- \
        art/mascot/gemew/tripo/gemew-r1_raw.glb art/mascot/gemew <A|B|C>   (부드러운 털 판: gemew-soft-r1_raw.glb … S — 얼굴 고침 없음)
        [--body 150000] [--membrane 60000] [--tex 4096] [--ao 2048] [--fursmooth 300] [--furclamp 0.003] [--shells 2]

한 일(순서대로):
1. 얇은 막 나누기 — 메시를 4 mm 복셀로 채워 안쪽을 3 칸(1.2 cm) 깎으면 몸(두께 있는 것)만 남는다. 그 몸에서 2 cm 넘게 떨어진
   꼭짓점 = 날개 여섯 · 귀 막 · 꼬리 지느러미. 막 덩어리마다 판의 방향(PCA)을 구해 **한쪽 면만** 남긴다 → 두께 없는 판(양면 재질).
2. 비례(메인 검수 2026-12-01 「다리가 조금 길고 몸이 가늘어 여우 · 페넥 쪽」): 배 높이 아래를 LEG_SHORTEN 만큼 눌러 다리를 줄이고,
   가슴 · 엉덩이 털을 FUR_PUSH 만큼 바깥으로 부풀린다.
3. 얼굴(B 만): 눈을 EYE_SCALE 만큼(눈 면 안에서만) 키우고 볼 · 주둥이를 조금 부풀리고 입꼬리를 살짝 올린다. A 는 그대로.
4. 실제 크기(SCALE — 귀 끝 약 0.75 m, 크기 비교 그림과 같음) · 바닥 가운데 기준점.
5. 면 줄이기(Decimate 접기 — UV 유지, 색 · 거칠기 지도는 Tripo 것 그대로) → 줄이기 전 메시에서 **노멀만 다시 굽는다**(Cycles, --tex).
6. 재질 둘: M_Gemew_Body(불투명) · M_Gemew_Membrane(막 — 언리얼에서 양면 · 반투명). 결과 SM_Gemew_<A|B>.glb · .blend · T_Gemew_<A|B>_N.png.

수치(LEG_SHORTEN 등)는 이 파일 위쪽 상수 — 메인 검수 수치(다리 10 ~ 15 %)에 맞춘 것이다. 랜드마크(배 높이 · 눈 · 코)는 Tripo 1판(dd0faeaf) 좌표.
"""
import math
import os
import sys
import time

import bpy
import numpy as np

argv = sys.argv[sys.argv.index("--") + 1:]
if len(argv) < 3:
    sys.exit(__doc__)
SRC, OUT, VARIANT = os.path.abspath(argv[0]), os.path.abspath(argv[1]), argv[2].upper()
BODY_TRIS = int(argv[argv.index("--body") + 1]) if "--body" in argv else 150000
MEMB_TRIS = int(argv[argv.index("--membrane") + 1]) if "--membrane" in argv else 60000
TEX = int(argv[argv.index("--tex") + 1]) if "--tex" in argv else 4096
FUR_SMOOTH = int(argv[argv.index("--fursmooth") + 1]) if "--fursmooth" in argv else 300
FUR_CLAMP = float(argv[argv.index("--furclamp") + 1]) if "--furclamp" in argv else 0.003
SHELLS = int(argv[argv.index("--shells") + 1]) if "--shells" in argv else 0  # 기본 끔 — 언리얼에서 껍질 점이 그늘져 털끝이 「꼬질꼬질」해 보였다(2026-12-01)
AO_RES = int(argv[argv.index("--ao") + 1]) if "--ao" in argv else 2048
os.makedirs(OUT, exist_ok=True)

# ── 수치 ──────────────────────────────────────────────
VOX, ERODE, REACH = 0.004, 3, 0.02          # 막 나누기: 복셀 4 mm, 안쪽 1.2 cm 깎음, 몸에서 2 cm 밖 = 막
MIN_PIECE = 20000                           # 이보다 작은 판(볼 털 끝 — 약 7천 면)은 몸에 남김
BELLY_Z = 0.19                              # 배 높이(Tripo 좌표) — 그 아래가 다리
LEG_SHORTEN = 0.12                          # 다리 12 % 줄임(메인 10 ~ 15 %)
FUR = [((0.0, -0.28, 0.30), 0.13, 0.008),   # 가슴 털: 가운데 · 반경 · 부풀림(m)
       ((0.0, -0.02, 0.27), 0.12, 0.008)]   # 엉덩이 털
EYES = [(-0.0355, -0.4293, 0.5733), (0.0367, -0.4289, 0.5739)]
EYE_R, EYE_SCALE = 0.030, 1.10              # B: 눈 둘레 반경 · 가운데 키움 10 %(눈 가장자리에서 약 8 % — 메인 5 ~ 10 %)
HEAD_C = (0.0, -0.385, 0.565)               # 볼 · 주둥이 부풀림의 바깥 방향 기준
CHEEKS = [((-0.040, -0.445, 0.543), 0.022, 0.0035), ((0.040, -0.445, 0.543), 0.022, 0.0035),
          ((0.0, -0.470, 0.540), 0.018, 0.0020)]          # 볼 둘 · 주둥이
MOUTH = [((-0.011, -0.468, 0.528), 0.007, 0.0015), ((0.011, -0.468, 0.528), 0.007, 0.0015)]  # 입꼬리 올림(z)
SCALE = 0.95                                # 귀 끝 약 0.75 m
# 털 끝 둥글게(메인 검수 2026-12-01 「털이 딱딱하게 깎은 가시 · 점토처럼」):
#   S = 라플라시안으로 FUR_SMOOTH 번 매끄럽게 한 「몸 표면」, d = 원래 - S. d 를 한 번 더 같은 만큼 매끄럽게 한 D(몸이 줄어든 몫)를 빼면
#   hi = d - D 가 털 다발 · 가시만 남는다(2 ~ 3 cm 아래 크기). hi 를 FUR_CLAMP 로 부드럽게 눌러(tanh) 긴 가시는 둥글게, 작은 결은 그대로.
#   (Taubin 은 cm 크기 가시를 「낮은 주파수」로 보고 그대로 통과시켜 60 번에도 4 mm 밖에 못 움직였다)
# 색이 진한 곳(결정 · 눈 · 코 — 채도 ≥ KEEP_SAT) · 어두운 곳(귀 · 발 — 밝기 < KEEP_DARK) · 막은 그대로 둔다. --fursmooth 0 이면 끔.
TAUBIN = (0.5, -0.53)
KEEP_SAT = 0.24
KEEP_DARK = 0.40
AO_DIST = 0.03                              # 털 다발 크기만큼 — 다발 사이 그늘 · 끝 밝음
# 솜털 껍질(메인 후보 (b)): 몸을 SHELL_TRIS 로 줄인 복사본을 노멀 쪽으로 SHELL_STEP 씩 띄운 SHELLS 겹. 재질 M_Gemew_Fuzz 가
# 점 잡음(T_Gemew_FurNoise) × 가장자리(프레넬)로만 보이게 해 실루엣이 보송하게 — 정면 면에는 거의 안 보인다. 굽기 뒤에 만들어 AO · 노멀에 안 섞임.
SHELL_TRIS, SHELL_STEP = 50000, 0.003
# 얼굴 둘레(머리 가운데 HEAD_C 에서 FACE_R 안)는 더 세게 누른다(FACE_CLAMP) — 얼굴 털 가시 · Tripo 형상 수염(가는 가닥)이 몸 표면으로 들어간다.
# 수염은 아래 WHISKERS 곡선으로 따로 만든다(사용자 2026-12-01 「수염 같은건 그냥 블랜더에서 뽑을 수는 없는거야? 지금 수염이랑 털 떡진 느낌이랑 구분이 잘 안가서」).
FACE_R, FACE_CLAMP = 0.090, 0.0008
# 얇은 털 지느러미(두께 FIN_T 아래 — 안쪽으로 쏜 광선이 곧 반대 면에 닿음)는 거의 다 누른다(FIN_CLAMP). 매끄러운 노멀로 그늘은 고쳐도
# 언리얼 그림자는 실제 면으로 재서, 해 반대쪽을 향한 지느러미 면이 제 그림자에 덮여 검은 줄이 됐다(부드러운 털 판 근접, 2026-12-01).
FIN_T, FIN_CLAMP = 0.002, 0.0003
# 털끝이 검게 그을린 듯 보인 까닭: 가는 털 가시 · 가닥이 빛 반대쪽을 향해 어둡게 그늘지고(색 텍스처는 깨끗 — 진단 2026-12-01),
# 새로 구운 노멀이 그 위에 잔 얼룩을 더했다. → 몸의 노멀을 크게 매끄럽게 한 대리 메시에서 옮겨(SMOOTH_NORMALS) 털 덩어리가
# 한 덩어리처럼 부드럽게 그늘지게 한다. 언리얼은 몸 재질에서 노멀 지도 세기를 낮춘다(NormalStrength).
SMOOTH_NORMALS = 0.85                       # 옮긴 노멀 섞는 비율(1 = 대리 메시 노멀만)
SMOOTH_PROXY_ITERS = 25
# 얼굴 C(B 보다 더 귀엽게 — 사용자 2026-12-01 「얼굴 B안보다 좀 더 귀엽게」): 눈 +18 %(가장자리 약 +15 %) · 눈을 조금 내리고 미간을 넓힘(아기 고양이 비율),
# 주둥이를 짧고 둥글게(앞을 머리 쪽으로 당김) · 볼 더 부풀림 · 입꼬리 더 올림. 만화 눈 · 선은 넣지 않는다.
FACE_C = dict(eye_r=0.032, eye_scale=1.18, eye_drop=0.0025, eye_apart=0.0022,
              muzzle=((0.0, -0.470, 0.537), 0.026, 0.0045),   # 가운데 · 반경 · 머리 쪽으로 당김(m)
              cheek=0.0048, snout=0.0028, mouth=0.0022)
# 수염(곡선 → 메시, 끝으로 갈수록 가늘게). 뿌리는 Tripo 좌표 → 몸 표면에 붙임. (이름, 뿌리, 방향(바깥 x 부호는 좌우로 뒤집음), 길이 m, 처짐)
WHISKER_R = (0.00055, 0.00008)             # 뿌리 · 끝 반지름(m, 크기 맞춘 뒤)
WHISKERS = []
for _i, (_dz, _ang, _len) in enumerate([(0.004, 18, 0.070), (0.002, 8, 0.075), (0.0, -2, 0.078), (-0.002, -12, 0.072),
                                         (-0.004, -22, 0.064), (0.003, 28, 0.058), (-0.003, -30, 0.055)]):
    WHISKERS.append(("muzzle", (0.022 + 0.003 * (_i % 3), -0.458 + 0.002 * (_i % 2), 0.531 + _dz), _ang, _len, 0.012))
for _i, (_ang, _len) in enumerate([(55, 0.036), (42, 0.040), (68, 0.030)]):
    WHISKERS.append(("brow", (0.028 + 0.006 * _i, -0.437, 0.590 + 0.002 * _i), _ang, _len, 0.004))

# 원본별 랜드마크 — 부드러운 털 판(2026-12-01 사용자 「젬냥 얼굴 C로하고 털을 부드러운걸로 다시 뽑아줘」, Tripo 6674e734).
# 시트에서부터 얼굴 C 라 얼굴 고침이 없는 판 S 로 정리한다. 털은 이미 둥글어 누름을 약하게, 수염 자리 · 눈 · 배 높이는 새로 잰 값.
SOURCE = "soft" if ("--source" in argv and argv[argv.index("--source") + 1] == "soft") or "soft" in os.path.basename(SRC) else "r1"
if SOURCE == "soft":
    BELLY_Z = 0.15
    EYES = [(-0.0443, -0.4300, 0.5816), (0.0439, -0.4302, 0.5850)]
    HEAD_C = (0.0, -0.39, 0.575)
    FUR_CLAMP, FACE_CLAMP = 0.003, 0.0008  # 0.004 · 0.0015 는 언리얼 근접에서 가는 털 지느러미가 그늘 · 그림자 줄을 냈다
    _w = []
    for k, r, a, l, dr in WHISKERS:  # 코 · 눈이 앞 · 위 · 바깥으로 옮겨진 만큼
        r = (r[0], r[1] - 0.009, r[2] + 0.006) if k == "muzzle" else (r[0] + 0.008, r[1], r[2] + 0.011)
        _w.append((k, r, a, l, dr))
    WHISKERS = _w
# ────────────────────────────────────────────────────


def log(*a):
    print("[gemew]", *a, flush=True)


t0 = time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
obj = [o for o in bpy.context.scene.objects if o.type == "MESH"][0]
me = obj.data
# glTF 는 UV 이음매마다 꼭짓점을 둘로 나눠 메시가 조각조각이다 — 같은 자리를 묶는다(UV 는 루프마다라 이음매는 그대로).
# 안 묶으면 매끄럽게 · 면 줄이기에서 이음매가 벌어져 금(어두운 선)이 생긴다.
bpy.context.view_layer.objects.active = obj; obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.mesh.remove_doubles(threshold=1e-5)
bpy.ops.object.mode_set(mode="OBJECT")
n, nf = len(me.vertices), len(me.polygons)
co = np.empty(n * 3, np.float64); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3)
tri = np.empty(nf * 3, np.int64); me.polygons.foreach_get("vertices", tri); tri = tri.reshape(-1, 3)
log("읽음", n, nf, f"{time.time() - t0:.0f}s")


def nb(g):
    h = g.copy()
    h[1:] |= g[:-1]; h[:-1] |= g[1:]
    h[:, 1:] |= g[:, :-1]; h[:, :-1] |= g[:, 1:]
    h[:, :, 1:] |= g[:, :, :-1]; h[:, :, :-1] |= g[:, :, 1:]
    return h


# 1. 막 나누기 ─────────────────────────────────────────
lo = co.min(0) - 3 * VOX
shape = tuple(((co.max(0) - lo) / VOX).astype(int) + 4)
surf = np.zeros(shape, bool)
for p in (co, co[tri].mean(1), (co[tri[:, 0]] + co[tri[:, 1]]) / 2, (co[tri[:, 1]] + co[tri[:, 2]]) / 2, (co[tri[:, 0]] + co[tri[:, 2]]) / 2):
    surf[tuple(((p - lo) / VOX).astype(int).T)] = True
ext = np.zeros(shape, bool)
ext[0], ext[-1], ext[:, 0], ext[:, -1], ext[:, :, 0], ext[:, :, -1] = True, True, True, True, True, True
ext &= ~surf
while True:
    new = nb(ext) & ~surf
    if new.sum() == ext.sum():
        break
    ext = new
core = ~ext
for _ in range(ERODE):
    core = ~nb(~core)
c0 = np.argwhere(core)
seed = np.zeros(shape, bool)
seed[tuple(c0[np.argmin(((c0 - c0.mean(0)) ** 2).sum(1))])] = True
while True:  # 가장 큰 덩어리(몸)만
    new = nb(seed) & core
    if new.sum() == seed.sum():
        break
    seed = new
near = seed
for _ in range(int(round(REACH / VOX)) + ERODE):
    near = nb(near)
app_v = ~near[tuple(((co - lo) / VOX).astype(int).T)]
app_f = app_v[tri].all(1)

# 막을 판(날개 하나 · 귀 막 하나 · 지느러미) 단위로 묶는다 — 갈비살을 따라 잘게 갈라진 조각마다 PCA 를 하면
# 좁고 휜 조각에서 판의 방향을 잘못 잡아 앞뒤 면을 다 버린다(구멍). 막 꼭짓점의 복셀을 8 mm 넓혀 이어진 덩어리 = 판 하나.
fno = np.empty(nf * 3); me.polygons.foreach_get("normal", fno); fno = fno.reshape(-1, 3)
vidx = ((co - lo) / VOX).astype(int)
ag = np.zeros(shape, bool)
ag[tuple(vidx[app_v].T)] = True
for _ in range(2):
    ag = nb(ag)
BIG = np.iinfo(np.int32).max
glab = np.where(ag, np.arange(ag.size, dtype=np.int32).reshape(shape), BIG)
while True:
    m = glab.copy()
    m[1:] = np.minimum(m[1:], glab[:-1]); m[:-1] = np.minimum(m[:-1], glab[1:])
    m[:, 1:] = np.minimum(m[:, 1:], glab[:, :-1]); m[:, :-1] = np.minimum(m[:, :-1], glab[:, 1:])
    m[:, :, 1:] = np.minimum(m[:, :, 1:], glab[:, :, :-1]); m[:, :, :-1] = np.minimum(m[:, :, :-1], glab[:, :, 1:])
    m = np.where(ag, m, BIG)
    if (m == glab).all():
        break
    glab = m
flab = np.where(app_f, glab[tuple(vidx[tri[:, 0]].T)], -1)
role = np.zeros(nf, np.int32)  # 0 몸 · 1 막(남김) · 2 막 뒷면(지움)
pieces = []
for L, cnt in zip(*np.unique(flab[app_f], return_counts=True)):
    fs = np.where(flab == L)[0]
    if cnt < MIN_PIECE:
        continue  # 털 끝 — 몸에 남김
    pts = co[np.unique(tri[fs])]
    c = pts.mean(0)
    w, v = np.linalg.eigh(np.cov((pts - c).T))
    nrm = v[:, 0]
    nrm = nrm if nrm[np.argmax(np.abs(nrm))] > 0 else -nrm  # 판마다 한쪽 면(어느 쪽이든 양면 재질)
    keep = fno[fs] @ nrm > 0.0
    role[fs[keep]] = 1
    role[fs[~keep]] = 2
    pieces.append((int(cnt), c.round(3).tolist(), round(float(w[0] / w[1]), 3)))
log("막 덩어리", len(pieces), sorted(pieces, reverse=True)[:12])

# 2 · 3. 비례 · 얼굴 ────────────────────────────────────
x, y, z = co[:, 0], co[:, 1], co[:, 2]
drop = LEG_SHORTEN * BELLY_Z
co[:, 2] = np.where(z < BELLY_Z, z * (1 - LEG_SHORTEN), z - drop)


def smooth(dist, r):
    t = np.clip(1 - dist / r, 0, 1)
    return t * t * (3 - 2 * t)


body_v = np.zeros(n, bool); body_v[tri[role == 0].ravel()] = True
for (cx, cy, cz), r, amt in FUR:
    cc = np.array([cx, cy, cz - drop])
    d = co - cc; dist = np.linalg.norm(d, axis=1)
    f = smooth(dist, r) * body_v
    co += d / np.maximum(dist, 1e-6)[:, None] * (amt * f)[:, None]
# 털 끝 둥글게 ───────────────────────────────────────
if FUR_SMOOTH:
    img0 = next(nd.image for nd in obj.active_material.node_tree.nodes if nd.type == "TEX_IMAGE" and "basecolor" in nd.image.name)
    W, H = img0.size
    px = np.empty(W * H * 4, np.float32); img0.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    luv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers.active.data.foreach_get("uv", luv); luv = luv.reshape(-1, 2)
    lv = np.empty(len(me.loops), np.int64); me.loops.foreach_get("vertex_index", lv)
    vuv = np.zeros((n, 2), np.float32); vuv[lv] = luv
    col = px[np.clip((vuv[:, 1] * H).astype(int), 0, H - 1), np.clip((vuv[:, 0] * W).astype(int), 0, W - 1), :3]
    del px
    sat = (col.max(1) - col.min(1)) / np.maximum(col.max(1), 1e-3)
    # glTF 는 UV 이음매에서 꼭짓점을 둘로 나눈다 — 같은 자리 꼭짓점을 하나로 묶어(weld) 이음매 양쪽이 같이 움직이게(안 그러면 금이 벌어진다)
    _, wid = np.unique(np.round(co / 1e-6).astype(np.int64), axis=0, return_inverse=True)
    wid = wid.ravel(); nw = wid.max() + 1
    wt = wid[tri]
    e = np.unique(np.sort(np.concatenate([wt[:, [0, 1]], wt[:, [1, 2]], wt[:, [0, 2]]]), axis=1), axis=0)
    e = e[e[:, 0] != e[:, 1]]
    deg = np.bincount(e[:, 0], minlength=nw) + np.bincount(e[:, 1], minlength=nw)
    log("이음매 묶음", n, "→", nw)

    def nmean(xw):
        out = np.empty_like(xw)
        for c in range(xw.shape[1]):
            out[:, c] = np.bincount(e[:, 0], weights=xw[e[:, 1], c], minlength=nw) + np.bincount(e[:, 1], weights=xw[e[:, 0], c], minlength=nw)
        return out / np.maximum(deg, 1)[:, None]

    def to_w(x):  # 꼭짓점 값 → 묶은 자리 값(평균)
        cnt = np.bincount(wid, minlength=nw)
        return np.stack([np.bincount(wid, weights=x[:, c], minlength=nw) for c in range(x.shape[1])], 1) / np.maximum(cnt, 1)[:, None]
    w = (body_v & (sat < KEEP_SAT) & (col.max(1) >= KEEP_DARK)).astype(np.float64)[:, None]
    w = np.minimum.reduceat(w[np.argsort(wid, kind="stable")], np.r_[0, np.cumsum(np.bincount(wid, minlength=nw))[:-1]])  # 묶은 자리마다 가장 작은 값
    for _ in range(6):  # 경계를 부드럽게
        w = np.minimum(w, nmean(w))
    cw = to_w(co)
    surf_s = cw.copy()
    for i in range(FUR_SMOOTH):
        surf_s += 0.5 * (nmean(surf_s) - surf_s)
    d = cw - surf_s
    D = d.copy()
    for i in range(FUR_SMOOTH):
        D += 0.5 * (nmean(D) - D)
    hi = d - D
    L = np.linalg.norm(hi, axis=1)
    # 얼굴 둘레는 더 세게(FACE_CLAMP) — 얼굴 털 가시 · 형상 수염이 몸 표면으로
    fw = smooth(np.linalg.norm(cw - (np.array(HEAD_C) - [0, 0, drop]), axis=1), FACE_R)
    clampv = FUR_CLAMP * (1 - fw) + FACE_CLAMP * fw
    if FIN_T:  # 얇은 지느러미 — 안쪽으로 쏜 광선이 FIN_T 안에서 반대 면에 닿는 꼭짓점
        from mathutils import Vector as _V
        from mathutils.bvhtree import BVHTree as _B
        _bvh = _B.FromPolygons([tuple(map(float, v)) for v in co], tri.tolist())
        _nor = np.zeros_like(co)
        _fn = np.cross(co[tri[:, 1]] - co[tri[:, 0]], co[tri[:, 2]] - co[tri[:, 0]])
        for _k in range(3):
            np.add.at(_nor, tri[:, _k], _fn)
        _nor /= np.maximum(np.linalg.norm(_nor, axis=1), 1e-12)[:, None]
        thin = np.zeros(n, bool)
        for _i in np.where(body_v)[0]:
            _p = co[_i]; _d = _nor[_i]
            _h = _bvh.ray_cast(_V((_p[0] - _d[0] * 1e-5, _p[1] - _d[1] * 1e-5, _p[2] - _d[2] * 1e-5)), _V((-_d[0], -_d[1], -_d[2])), FIN_T)
            if _h[0] is not None:
                thin[_i] = True
        thin_w = np.bincount(wid, weights=thin.astype(float), minlength=nw) > 0
        clampv = np.where(thin_w, FIN_CLAMP, clampv)
        log("얇은 털 지느러미", int(thin_w.sum()), "자리")
    f = np.where(L > 1e-9, clampv * np.tanh(L / clampv) / np.maximum(L, 1e-9), 1.0)
    co = co - (w * (hi * (1 - f)[:, None]))[wid]
    log("털 끝 둥글게", FUR_SMOOTH, "번 · 누름", FUR_CLAMP, "· 움직인 꼭짓점", int((w[:, 0] > 0.01).sum()), "· 가장 긴 가시(mm)", round(float(L[w[:, 0] > 0.5].max() * 1000), 1), "· 95 % 가시(mm)", round(float(np.percentile(L[w[:, 0] > 0.5], 95) * 1000), 1))

# 얼굴 B · C (털을 둥글게 한 뒤에 — 먼저 하면 볼 부풀림이 「털 가시」로 보여 눌린다) ───────────
if VARIANT in ("B", "C"):
    C = VARIANT == "C"
    hc = np.array(HEAD_C) - [0, 0, drop]
    er, es = (FACE_C["eye_r"], FACE_C["eye_scale"]) if C else (EYE_R, EYE_SCALE)
    for ex, ey, ez in EYES:
        ec = np.array([ex, ey, ez - drop])
        if C:  # 눈을 조금 내리고 미간을 넓힘 — 눈 둘레를 통째로 옮긴다
            f = smooth(np.linalg.norm(co - ec, axis=1), er * 1.3)
            co += np.array([np.sign(ex) * FACE_C["eye_apart"], 0, -FACE_C["eye_drop"]]) * f[:, None]
            ec = ec + [np.sign(ex) * FACE_C["eye_apart"], 0, -FACE_C["eye_drop"]]
        en = ec - hc; en /= np.linalg.norm(en)
        d = co - ec
        dn = (d @ en)[:, None] * en
        f = smooth(np.linalg.norm(d, axis=1), er)
        co = ec + dn + (d - dn) * (1 + (es - 1) * f)[:, None]
    if C:  # 주둥이 짧게: 앞을 머리 쪽(+y)으로
        (mx, my, mz), mr, mamt = FACE_C["muzzle"]
        f = smooth(np.linalg.norm(co - [mx, my, mz - drop], axis=1), mr)
        co[:, 1] += mamt * f
    amts = [FACE_C["cheek"], FACE_C["cheek"], FACE_C["snout"]] if C else [a for _, _, a in CHEEKS]
    for ((cx, cy, cz), r, _), amt in zip(CHEEKS, amts):
        cc = np.array([cx, cy, cz - drop])
        out = cc - hc; out /= np.linalg.norm(out)
        f = smooth(np.linalg.norm(co - cc, axis=1), r)
        co += out * (amt * f)[:, None]
    for (cx, cy, cz), r, amt in MOUTH:
        cc = np.array([cx, cy, cz - drop])
        f = smooth(np.linalg.norm(co - cc, axis=1), r)
        co[:, 2] += (FACE_C["mouth"] if C else amt) * f

# 4. 크기 · 기준점
co *= SCALE
OFF = np.array([(co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, co[:, 2].min()])
co -= OFF


def to_final(p):  # Tripo 좌표 → 정리 뒤 좌표(수염 뿌리 등)
    return (np.array(p, float) - [0, 0, drop]) * SCALE - OFF
me.vertices.foreach_set("co", co.astype(np.float32).ravel())
me.update()
log("크기 m", (co.max(0) - co.min(0)).round(3).tolist(), f"{time.time() - t0:.0f}s")

# 5. 나누기 · 재질 · 면 줄이기 · 노멀 굽기 ─────────────────
src_mat = obj.active_material
tex = {nd.image.name: nd.image for nd in src_mat.node_tree.nodes if nd.type == "TEX_IMAGE"}
img_base = next(i for k, i in tex.items() if "basecolor" in k)
img_rm = next(i for k, i in tex.items() if "_rm" in k)
img_n = next(i for k, i in tex.items() if "normal" in k)  # Tripo 노멀(높은 메시용 — 굽기의 원본)


def make_mat(name, normal_img, link_normal=True):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes["Principled BSDF"]
    tb = nt.nodes.new("ShaderNodeTexImage"); tb.image = img_base
    nt.links.new(tb.outputs["Color"], bsdf.inputs["Base Color"])
    trm = nt.nodes.new("ShaderNodeTexImage"); trm.image = img_rm; trm.image.colorspace_settings.name = "Non-Color"
    sep = nt.nodes.new("ShaderNodeSeparateColor")
    nt.links.new(trm.outputs["Color"], sep.inputs["Color"])
    nt.links.new(sep.outputs["Green"], bsdf.inputs["Roughness"])
    nt.links.new(sep.outputs["Blue"], bsdf.inputs["Metallic"])
    tn = nt.nodes.new("ShaderNodeTexImage"); tn.image = normal_img; tn.image.colorspace_settings.name = "Non-Color"
    nm = nt.nodes.new("ShaderNodeNormalMap")
    nt.links.new(tn.outputs["Color"], nm.inputs["Color"])
    if link_normal:  # 구울 그림을 쓰는 재질은 굽는 동안 잇지 않는다(순환)
        nt.links.new(nm.outputs["Normal"], bsdf.inputs["Normal"])
    nt.nodes.active = tn
    return mat


baked = bpy.data.images.new(f"T_Gemew_{VARIANT}_N", TEX, TEX, alpha=False, float_buffer=False)
baked.colorspace_settings.name = "Non-Color"
baked.generated_color = (0.5, 0.5, 1.0, 1.0)
m_body = make_mat("M_Gemew_Body", baked, link_normal=False)
m_memb = make_mat("M_Gemew_Membrane", baked, link_normal=False)
h_body = make_mat("High_Body", img_n)
h_memb = make_mat("High_Membrane", img_n)
me.materials.clear()
for m in (h_body, h_memb, bpy.data.materials.new("Drop")):
    me.materials.append(m)
me.polygons.foreach_set("material_index", role)
me.update()
bpy.context.view_layer.objects.active = obj
obj.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.select_all(action="DESELECT")
obj.active_material_index = 2
bpy.ops.object.material_slot_select()
bpy.ops.mesh.delete(type="FACE")
bpy.ops.object.mode_set(mode="OBJECT")
obj.data.materials.pop(index=2)
obj.name = "high"
log("막 뒷면 지움 → 면", len(obj.data.polygons), f"{time.time() - t0:.0f}s")

low = obj.copy(); low.data = obj.data.copy(); low.name = f"SM_Gemew_{VARIANT}"
bpy.context.scene.collection.objects.link(low)
low.data.materials[0] = m_body
low.data.materials[1] = m_memb
# 몸과 막을 따로 줄인다(막이 몸 비율로 너무 깎이지 않게)
bpy.ops.object.select_all(action="DESELECT")
bpy.context.view_layer.objects.active = low; low.select_set(True)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
low.active_material_index = 1; bpy.ops.object.material_slot_select()
bpy.ops.mesh.separate(type="SELECTED")
bpy.ops.object.mode_set(mode="OBJECT")
memb = [o for o in bpy.context.selected_objects if o != low][0]
for o, target in ((low, BODY_TRIS), (memb, MEMB_TRIS)):
    before = len(o.data.polygons)
    mod = o.modifiers.new("Decimate", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = min(1.0, target / before)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.modifier_apply(modifier=mod.name)
    log("면 줄임", o.name, before, "→", len(o.data.polygons))
bpy.ops.object.select_all(action="DESELECT")
low.select_set(True); memb.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.join()
for p in low.data.polygons:
    p.use_smooth = True
log("낮은 메시 면", len(low.data.polygons), f"{time.time() - t0:.0f}s")

# 몸 노멀을 크게 매끄럽게 한 대리 메시에서 옮긴다 — 가는 털 가시가 빛 반대쪽으로 꺾여 검게 그늘지던 것(털끝 「그을림」)을 없앤다
if SMOOTH_NORMALS:
    proxy = low.copy(); proxy.data = low.data.copy(); bpy.context.scene.collection.objects.link(proxy)
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = proxy; proxy.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
    proxy.active_material_index = 1; bpy.ops.object.material_slot_select(); bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    sm = proxy.modifiers.new("Smooth", "SMOOTH"); sm.factor = 1.0; sm.iterations = SMOOTH_PROXY_ITERS
    bpy.ops.object.modifier_apply(modifier=sm.name)
    vg = low.vertex_groups.new(name="Body")
    mi = np.empty(len(low.data.polygons), np.int32); low.data.polygons.foreach_get("material_index", mi)
    bodyv = sorted({v for pz, m_ in zip(low.data.polygons, mi) if m_ == 0 for v in pz.vertices})
    vg.add(bodyv, 1.0, "REPLACE")
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = low; low.select_set(True)
    dt = low.modifiers.new("SmoothNormals", "DATA_TRANSFER")
    dt.object = proxy; dt.use_loop_data = True; dt.data_types_loops = {"CUSTOM_NORMAL"}; dt.loop_mapping = "POLYINTERP_NEAREST"
    dt.mix_factor = SMOOTH_NORMALS; dt.vertex_group = "Body"
    bpy.ops.object.modifier_apply(modifier=dt.name)
    bpy.data.objects.remove(proxy, do_unlink=True)
    if "Body" in low.vertex_groups:
        low.vertex_groups.remove(low.vertex_groups["Body"])
    log("매끄러운 노멀 옮김", SMOOTH_NORMALS, "· 몸 꼭짓점", len(bodyv))

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.device = "CPU"
scene.cycles.samples = 1
bk = scene.render.bake
bk.use_selected_to_active = True
bk.cage_extrusion = 0.01
bk.max_ray_distance = 0.06  # 줄인 면이 높은 면에서 2 cm 넘게 벗어난 곳(털 가시)에서 광선이 빗나가 검게 구워지던 것
bk.margin = 32  # 조각 경계에서 굽지 않은 파랑(평평한 노멀)이 밉맵에 번지지 않게
bk.margin_type = "EXTEND"
bpy.ops.object.select_all(action="DESELECT")
obj.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
baked.filepath_raw = os.path.join(OUT, f"T_Gemew_{VARIANT}_N.png")
baked.file_format = "PNG"
baked.save()
log("노멀 구움", f"{time.time() - t0:.0f}s")
# AO — 털 다발 사이 그늘 · 끝 밝음(조명 제거로 털이 하얗게 일정해진 것을 되살림). R 에 넣어 ORM(R AO · G 거칠기 · B 금속)
ao = bpy.data.images.new(f"AO_{VARIANT}", AO_RES, AO_RES, alpha=False)
ao.generated_color = (1.0, 1.0, 1.0, 1.0)  # 빗나간 곳은 그늘 없음
for m in (m_body, m_memb):
    nd = m.node_tree.nodes.new("ShaderNodeTexImage"); nd.image = ao
    m.node_tree.nodes.active = nd
scene.world = scene.world or bpy.data.worlds.new("W")
scene.world.light_settings.distance = AO_DIST
scene.cycles.samples = 48
bpy.ops.object.bake(type="AO")
aop = np.empty(AO_RES * AO_RES * 4, np.float32); ao.pixels.foreach_get(aop)
aop = aop.reshape(AO_RES, AO_RES, 4)[..., 0]
rmp = np.empty(img_rm.size[0] * img_rm.size[1] * 4, np.float32); img_rm.pixels.foreach_get(rmp)
R = img_rm.size[0]
rmp = rmp.reshape(R, R, 4)
ao.scale(R, R)  # 겹선형으로 늘림(최근접은 계단)
aop = np.empty(R * R * 4, np.float32); ao.pixels.foreach_get(aop)
rmp[..., 0] = aop.reshape(R, R, 4)[..., 0]
orm = bpy.data.images.new(f"T_Gemew_{VARIANT}_ORM", R, R, alpha=False)
orm.colorspace_settings.name = "Non-Color"
orm.pixels.foreach_set(rmp.ravel())
orm.filepath_raw = os.path.join(OUT, f"T_Gemew_{VARIANT}_ORM.jpg"); orm.file_format = "JPEG"; orm.save(quality=95)  # PNG 는 22 MB — GLB 가 83 MB 가 됐다
for m in (m_body, m_memb):
    for nd in list(m.node_tree.nodes):
        if nd.type == "TEX_IMAGE" and nd.image is img_rm:
            nd.image = orm
        if nd.type == "TEX_IMAGE" and nd.image is ao:
            m.node_tree.nodes.remove(nd)
log("AO 구움 · ORM", f"평균 AO {aop.mean():.2f}", f"{time.time() - t0:.0f}s")
for m in (m_body, m_memb):
    nt = m.node_tree
    nt.links.new(next(nd for nd in nt.nodes if nd.type == "NORMAL_MAP").outputs["Normal"], nt.nodes["Principled BSDF"].inputs["Normal"])

bpy.data.objects.remove(obj, do_unlink=True)

# 수염 · 눈썹 수염 — 곡선(끝으로 갈수록 가늘게) → 메시, 몸 표면에 뿌리를 박는다 ───────────
if WHISKERS:
    from mathutils import Vector
    from mathutils.bvhtree import BVHTree
    bvh = BVHTree.FromObject(low, bpy.context.evaluated_depsgraph_get())
    m_wh = bpy.data.materials.new("M_Gemew_Whisker"); m_wh.use_nodes = True
    wb = m_wh.node_tree.nodes["Principled BSDF"]
    wb.inputs["Base Color"].default_value = (0.95, 0.94, 0.92, 1); wb.inputs["Roughness"].default_value = 0.35; wb.inputs["Alpha"].default_value = 0.9
    cu = bpy.data.curves.new("Whiskers", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = WHISKER_R[0]; cu.bevel_resolution = 1; cu.use_fill_caps = True
    NPT = 8
    for side in (-1, 1):
        for kind, root, ang, length, droop in WHISKERS:
            r = Vector(to_final((root[0] * side, root[1], root[2])))
            loc, nrm, _, _ = bvh.find_nearest(r)
            start = loc - nrm * 0.0012  # 1 mm 묻음
            a = math.radians(ang)
            fwd = -0.35 if kind == "muzzle" else -0.15
            dvec = Vector((side * math.cos(a), fwd, math.sin(a))).normalized()
            sp = cu.splines.new("POLY"); sp.points.add(NPT - 1)
            for k in range(NPT):
                t = k / (NPT - 1)
                pt = start + dvec * (length * t) + Vector((0, 0, -droop * t * t))
                sp.points[k].co = (pt.x, pt.y, pt.z, 1.0)
                sp.points[k].radius = 1.0 - 0.85 * t
    wobj = bpy.data.objects.new("Whiskers", cu); bpy.context.scene.collection.objects.link(wobj)
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = wobj; wobj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    wobj = bpy.context.view_layer.objects.active
    low.data.materials.append(m_wh)
    widx = len(low.data.materials) - 1
    wobj.data.materials.clear(); wobj.data.materials.append(m_wh)
    wobj.data.polygons.foreach_set("material_index", np.zeros(len(wobj.data.polygons), np.int32))
    bpy.ops.object.select_all(action="DESELECT"); wobj.select_set(True); low.select_set(True); bpy.context.view_layer.objects.active = low
    bpy.ops.object.join()
    log("수염", len(WHISKERS) * 2, "가닥")

# 솜털 껍질 ──────────────────────────────────────────
if SHELLS:
    NZ = 512  # 점 잡음: 부드러운 점(털 끝)들 — 이어 붙여도 이음 없게(주기 경계)
    rng = np.random.default_rng(7)
    g = np.zeros((NZ, NZ), np.float32)
    yy, xx = np.mgrid[0:NZ, 0:NZ]
    for _ in range(2600):
        cx, cy, r = rng.uniform(0, NZ), rng.uniform(0, NZ), rng.uniform(1.5, 3.5)
        dx = np.minimum(np.abs(xx - cx), NZ - np.abs(xx - cx)); dy = np.minimum(np.abs(yy - cy), NZ - np.abs(yy - cy))
        g = np.maximum(g, np.clip(1 - np.sqrt(dx * dx + dy * dy) / r, 0, 1) ** 1.5)
    noise = bpy.data.images.new("T_Gemew_FurNoise", NZ, NZ, alpha=False)
    noise.colorspace_settings.name = "Non-Color"
    noise.pixels.foreach_set(np.dstack([g, g, g, np.ones_like(g)]).astype(np.float32).ravel())
    noise.filepath_raw = os.path.join(OUT, "T_Gemew_FurNoise.png"); noise.file_format = "PNG"; noise.save()
    m_fuzz = make_mat("M_Gemew_Fuzz", baked)
    nt = m_fuzz.node_tree; bsdf = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (64, 64, 1)
    nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
    tz = nt.nodes.new("ShaderNodeTexImage"); tz.image = noise; nt.links.new(mp.outputs["Vector"], tz.inputs["Vector"])
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.22
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
    nt.links.new(tz.outputs["Color"], mul.inputs[0]); nt.links.new(lw.outputs["Facing"], mul.inputs[1])
    nt.links.new(mul.outputs[0], bsdf.inputs["Alpha"])
    bsdf.inputs["Sheen Weight"].default_value = 1.0
    m_fuzz.surface_render_method = "DITHERED"
    low.data.materials.append(m_fuzz)
    fuzz_idx = len(low.data.materials) - 1
    body = low.copy(); body.data = low.data.copy(); bpy.context.scene.collection.objects.link(body)
    bpy.ops.object.select_all(action="DESELECT"); bpy.context.view_layer.objects.active = body; body.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
    body.active_material_index = 1; bpy.ops.object.material_slot_select()
    if WHISKERS:  # 수염에는 껍질을 씌우지 않는다
        body.active_material_index = widx; bpy.ops.object.material_slot_select()
    bpy.ops.mesh.delete(type="FACE")
    bpy.ops.object.mode_set(mode="OBJECT")
    mod = body.modifiers.new("Decimate", "DECIMATE"); mod.decimate_type = "COLLAPSE"; mod.ratio = SHELL_TRIS / len(body.data.polygons)
    bpy.ops.object.modifier_apply(modifier=mod.name)
    # 흰 털에만 — 귀 · 발(어두움) · 결정 · 눈 · 코(진한 색)에 껍질이 덮이면 얼룩진 잡음이 된다
    bpx = np.empty(img_base.size[0] * img_base.size[1] * 4, np.float32); img_base.pixels.foreach_get(bpx)
    BW, BH = img_base.size; bpx = bpx.reshape(BH, BW, 4)
    bl = len(body.data.loops)
    buv = np.empty(bl * 2, np.float32); body.data.uv_layers.active.data.foreach_get("uv", buv); buv = buv.reshape(-1, 2)
    ls = np.empty(len(body.data.polygons), np.int64); body.data.polygons.foreach_get("loop_start", ls)
    fu = buv[ls]  # 면의 첫 루프 UV
    fc = bpx[np.clip((fu[:, 1] * BH).astype(int), 0, BH - 1), np.clip((fu[:, 0] * BW).astype(int), 0, BW - 1), :3]
    del bpx
    fsat = (fc.max(1) - fc.min(1)) / np.maximum(fc.max(1), 1e-3)
    drop_f = (fsat >= KEEP_SAT) | (fc.max(1) < KEEP_DARK + 0.15)
    for i, pz in enumerate(body.data.polygons):
        pz.select = bool(drop_f[i])
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.delete(type="FACE"); bpy.ops.object.mode_set(mode="OBJECT")
    shells = []
    for k in range(SHELLS):
        sh = body.copy(); sh.data = body.data.copy(); bpy.context.scene.collection.objects.link(sh)
        nv = len(sh.data.vertices)
        sco = np.empty(nv * 3, np.float32); sh.data.vertices.foreach_get("co", sco)
        sno = np.empty(nv * 3, np.float32); sh.data.vertices.foreach_get("normal", sno)
        sh.data.vertices.foreach_set("co", sco + sno * SHELL_STEP * (k + 1))
        sh.data.polygons.foreach_set("material_index", np.full(len(sh.data.polygons), fuzz_idx, np.int32))
        sh.data.update()
        shells.append(sh)
    bpy.data.objects.remove(body, do_unlink=True)
    bpy.ops.object.select_all(action="DESELECT")
    for sh in shells:
        sh.select_set(True)
    low.select_set(True); bpy.context.view_layer.objects.active = low
    bpy.ops.object.join()
    log("솜털 껍질", SHELLS, "겹 ·", SHELL_TRIS, "면씩")

low.data.name = low.name  # 언리얼 정적 메시 이름 = 메시 이름
img_base.name = "T_Gemew_D"  # 언리얼 텍스처 이름(ORM 은 판마다 T_Gemew_<판>_ORM)
img_base.filepath_raw = os.path.join(OUT, "T_Gemew_D.jpg")
img_base.file_format = "JPEG"
img_base.save()
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(OUT, f"SM_Gemew_{VARIANT}.blend"))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, f"SM_Gemew_{VARIANT}.glb"), export_format="GLB", export_image_format="AUTO")
counts = {m.name: 0 for m in low.data.materials}
for p in low.data.polygons:
    counts[low.data.materials[p.material_index].name] += 1
log("끝", VARIANT, counts, f"{time.time() - t0:.0f}s")
