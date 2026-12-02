"""날개 종 정적 메시: 날개를 어깨 둘레로 굳게 돌려 편다 — 뒤로 젖힌 날개를 앞으로, 세로로 선 깃 면을 눕힌다(2026-12-02, 새 다시 뽑기).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_wing_spread.py -- <메시.glb> \
        --body 0.55 --wing 0.9 --forward 30 --lay 40 [--raise 0] [--drop 1.0 --drop-blend 0.6] [--keep-front -0.45 --keep-z 0.75 --keep-blend 0.15] [--root-len 0.5] [--wrist 0.7 --wrist-raise 60 --wrist-forward 0 --wrist-blend 0.08] [--out <결과.glb>]

까닭: Tripo 멀티뷰 입력은 정면 · 왼쪽 · 뒤 · 오른쪽 정투영 넷뿐이라 수평으로 편 날개를 못 읽는다 — 시트를 「날개 V · 앞 가장자리 30° 들림」으로
그려도 원본 메시 날개는 위에서 40 ~ 50° 뒤로 젖힌 세로 부채(깃 면 80° 남짓)로 나온다(번개매 시험 49° · 81°). 날개가 몸과 떨어져 어깨 둘레로만
붙어 있으면 어깨 관절처럼 굳게 돌려 리깅 요구서 범위(위에서 젖힘 0 ~ 20° · 앞에서 들림 −10 ~ +45°)로 편다.

- --body X · --wing X: 몸 반폭(이 안은 그대로) → 날개 시작(이 밖은 다 돌림) 사이를 부드럽게(smoothstep). 단위 m, 좌우 대칭.
- 어깨 = 그 사이 띠(높이 키의 60 % 위) 정점 평균, 날개 축 = 어깨 → 날개 바깥 60 %(|x| > wing + 0.4 × (반폭 − wing), 높이 30 % 위) 평균.
- --raise D: 먼저 앞에서 본 날개를 D° 들어 올림(앞뒤 축 둘레 — 처진 날개, 늪새 −18°).
- --forward D: 위에서 날개를 앞으로(머리 −Y 쪽) D° 돌림(젖힘 줄이기). --lay D: 돌린 날개 축 둘레로 D° 돌려 깃 면을 눕힘(앞 가장자리를 내림).
- --drop Z · --drop-blend B: 어깨보다 Z m 아래(옆구리를 따라 늘어진 셋째깃)는 몸에 남기고 B m 동안 부드럽게 — 엉덩이 옆 뾰족한 조각을 막는다.
- --keep-front Y · --keep-z F · --keep-blend B: y < Y 이면서 높이가 키의 F 위(머리 · 뿔 — 머리 −Y 쪽)는 돌리지 않고 B m 동안 부드럽게, 어깨 띠도 그 밖에서만 잡는다(페리톤 뿔이 어깨 띠 높이 · 폭 안에 든다).
- --root-len R: 몸 옆(날개 안쪽 1/4 폭 안)에서는 어깨 앞뒤 R m 안만 돌린다(0.3R 동안 부드럽게) — 몸이 누운 종(페리톤)은 옆구리 · 등 깃이 어깨 높이에 길게 있어 높이(--drop)로 못 가른다.
- --wrist F · --wrist-raise D · --wrist-forward D2: 어깨 단계 뒤, 날개 반 폭의 F 바깥(손 · 첫째깃)을 손목(그 띠 앞 가장자리 — 높은 쪽 20 % 정점 평균) 둘레로
  앞뒤 축 둘레 D° 들고(첫째깃이 손목 아래로 빗살처럼 늘어진 늪새 — 리깅: 손 뼈를 놓을 끝이 없어 펴기마다 덩어리째 돈다) 세로축 둘레 D2° 앞으로(위에서 본 갈고리).
  --wrist-raise auto 면 손목 → 손 끝 방향을 바깥(뒤 --wrist-forward° · 아래 5°)으로 돌린다. --wrist-blend(반 폭 비) 동안 부드럽게.
- 키의 25 % 아래(다리 · 발)는 건드리지 않는다. 결과는 --out(없으면 같은 이름 GLB 덮어씀) + .blend. 값은 `wing_metrics` 로 재어 고른다.
"""
import math
import os
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

argv = sys.argv[sys.argv.index("--") + 1:]
SRC = os.path.abspath(argv[0])


def opt(name, default=None, cast=float):
    return cast(argv[argv.index(name) + 1]) if name in argv else default


XB, XW = opt("--body", 0.55), opt("--wing", 0.9)
FWD, LAY, RAISE = opt("--forward", 30.0), opt("--lay", 40.0), opt("--raise", 0.0)
ZD, ZB = opt("--drop", 9.0), opt("--drop-blend", 1.0)
KF, KB, KZ = opt("--keep-front", -1e9), opt("--keep-blend", 0.1), opt("--keep-z", 0.0)
RL = opt("--root-len", 0.0)
WF, WR, WFW, WB = opt("--wrist", 0.0), opt("--wrist-raise", 0.0, str), opt("--wrist-forward", 0.0), opt("--wrist-blend", 0.08)
WAUTO = WR == "auto"
WR = 0.0 if WAUTO else float(WR)
OUT = os.path.abspath(opt("--out", SRC, str))

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=SRC)
o = next(o for o in bpy.context.scene.objects if o.type == "MESH")
mw = o.matrix_world.copy()
o.data.transform(mw)
o.matrix_world = Matrix.Identity(4)
V = o.data.vertices
P = np.array([tuple(v.co) for v in V])
H = P[:, 2].max()


def smooth(t):
    t = min(1.0, max(0.0, t))
    return t * t * (3 - 2 * t)


for sg in (1, -1):
    head = (P[:, 1] < KF) & (P[:, 2] > KZ * H)
    root = P[(sg * P[:, 0] > XB) & (sg * P[:, 0] < XW) & (P[:, 2] > 0.6 * H) & ~head]
    piv = Vector(root.mean(0))
    piv.x = sg * (XB + XW) / 2
    half = np.abs(P[:, 0]).max()
    wing = P[(sg * P[:, 0] > XW + 0.4 * (half - XW)) & (P[:, 2] > 0.3 * H)]   # 날개 바깥 60 %
    span = (Vector(wing.mean(0)) - piv).normalized()
    R0 = Matrix.Rotation(np.radians(RAISE) * -sg, 3, "Y")        # 왼쪽(+X) 날개는 Y 둘레 음수로 돌아야 위
    R1 = Matrix.Rotation(np.radians(FWD) * -sg, 3, "Z")          # 왼쪽(+X) 날개는 Z 둘레 음수로 돌아야 앞(−Y)
    R2 = Matrix.Rotation(np.radians(LAY) * sg, 3, (R1 @ R0 @ span).normalized())
    R = R2 @ R1 @ R0
    n = 0
    for v in V:
        x = sg * v.co.x
        if x <= XB or v.co.z < 0.25 * H:
            continue
        w = smooth((x - XB) / (XW - XB)) * smooth((v.co.z - (piv.z - ZD)) / ZB) * (1 - smooth((KF - v.co.y) / KB) * smooth((v.co.z - KZ * H) / KB))
        if RL > 0 and x < XW + 0.25 * (half - XW):
            w *= smooth((RL * 1.3 - abs(v.co.y - piv.y)) / (RL * 0.3))
        if w <= 0:
            continue
        d = v.co - piv
        v.co = piv + d.lerp(R @ d, w)
        n += 1
    print(f"[wing] {'왼' if sg > 0 else '오'} 어깨 {tuple(round(c, 2) for c in piv)} 날개 축 {tuple(round(c, 2) for c in span)} 정점 {n}")
if WF > 0:
    P = np.array([tuple(v.co) for v in V])
    half = np.abs(P[:, 0]).max()
    for sg in (1, -1):
        x = sg * P[:, 0]
        band = P[(x > (WF - 0.04) * half) & (x < (WF + 0.04) * half) & (P[:, 2] > 0.3 * H)]
        top = band[band[:, 2] >= np.percentile(band[:, 2], 80)]
        wp = Vector(top.mean(0))
        R = Matrix.Rotation(np.radians(WFW) * -sg, 3, "Z") @ Matrix.Rotation(np.radians(WR) * -sg, 3, "Y")
        if WAUTO:   # 손목 → 손 끝(손목에서 가장 먼 20 %) 방향을 바깥(뒤 WFW° · 아래 5°)으로
            hand = P[(x > (WF - 0.02) * half) & (P[:, 2] > 0.25 * H)]
            dist = np.linalg.norm(hand - np.array(wp), axis=1)
            tip = Vector(hand[dist >= np.percentile(dist, 80)].mean(0)) - wp
            tgt = Vector((sg * math.cos(math.radians(WFW)), math.sin(math.radians(WFW)), -0.09)).normalized()
            R = tip.normalized().rotation_difference(tgt).to_matrix()
            print(f"[wing] {'왼' if sg > 0 else '오'} 손 끝 방향 {tuple(round(c, 2) for c in tip.normalized())} → {tuple(round(c, 2) for c in tgt)}")
        n = 0
        for v in V:
            t = (sg * v.co.x / half - WF) / WB
            if t <= 0 or v.co.z < 0.25 * H:
                continue
            w = smooth(t)
            d = v.co - wp
            v.co = wp + d.lerp(R @ d, w)
            n += 1
        print(f"[wing] {'왼' if sg > 0 else '오'} 손목 {tuple(round(c, 2) for c in wp)} 정점 {n}")
o.data.update()
bpy.ops.object.select_all(action="SELECT")
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_texcoords=True, export_normals=True, export_materials="EXPORT")
bpy.ops.wm.save_as_mainfile(filepath=os.path.splitext(OUT)[0] + ".blend")
print(f"[wing] 저장 {OUT}")
