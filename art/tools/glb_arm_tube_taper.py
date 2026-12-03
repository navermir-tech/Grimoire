"""깃 날개의 팔 관(위팔 · 아래팔 · 손 조각) 끝을 관절 쪽으로 가늘게 — 접힌 손목 위의 네모 덩이를 줄인다. 블렌더 없이 GLB 의 정점 자리만 고쳐 쓴다.

    python art/tools/glb_arm_tube_taper.py <in.glb> <out.glb> [--joints wrist] [--len 0.18] [--min 0.25] [--report x.json]

왜: `blender_feather_wing.py` 의 팔 관은 마디마다 단단한 조각이고 끝이 납작한 뚜껑이다(관절에서 날개 길이 3 % 겹침, 단면은 앞 가장자리 쐐기까지 넓다).
    손목을 110° 넘게 접으면 아래팔 조각 끝과 손 조각 밑동이 서로 벌어져 넓적한 단면 · 뚜껑이 손목 위로 드러난다(선 날갯짓 f5 ~ f9 · f30 ~ f41 옆).
무엇: 팔 관 정점(가장 큰 무게가 wing_upper · wing_fore · wing_hand 인 정점 — 깃 카드는 저마다 제 뼈라 안 걸린다) 가운데 고른 관절에서
    --len(m) 안에 있는 것을 그 조각의 뼈 줄 쪽으로 당긴다. 몫 = --min(조각 끝) → 1(--len 밖), 부드럽게(smoothstep).
    정점 수 · 면 · UV · 노멀 · 무게는 그대로(자리만). 노멀을 다시 안 세우므로 끝 둘레 음영이 조금 어긋날 수 있다.
--joints: wrist(아래팔 조각의 손목 끝 + 손 조각 밑동) · elbow(위팔 조각의 팔꿈치 끝 + 아래팔 조각 밑동) — 쉼표로 여럿.
"""
import json
import struct
import sys

import numpy as np

a = sys.argv[1:]
SRC, OUT = a[0], a[1]


def opt(n, d):
    return a[a.index(n) + 1] if n in a else d


JOINTS = opt("--joints", "wrist").split(",")
LEN, KMIN = float(opt("--len", "0.18")), float(opt("--min", "0.25"))
raw = open(SRC, "rb").read()
jl = struct.unpack("<I", raw[12:16])[0]
js = json.loads(raw[20:20 + jl])
b0 = 20 + jl + 8
binb = bytearray(raw[b0:b0 + struct.unpack("<I", raw[20 + jl:24 + jl])[0]])
CT = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def acc(i):
    A = js["accessors"][i]
    bv = js["bufferViews"][A["bufferView"]]
    assert "byteStride" not in bv or bv["byteStride"] in (0, np.dtype(CT[A["componentType"]]).itemsize * NC[A["type"]]), "interleaved 버퍼는 안 다룸"
    off = bv.get("byteOffset", 0) + A.get("byteOffset", 0)
    return np.frombuffer(binb, CT[A["componentType"]], A["count"] * NC[A["type"]], off).reshape(A["count"], NC[A["type"]]), off


skin = js["skins"][0]
jn = [js["nodes"][i]["name"] for i in skin["joints"]]
ibm, _ = acc(skin["inverseBindMatrices"])
head = {n: np.linalg.inv(m.reshape(4, 4).T.astype(np.float64))[:3, 3] for n, m in zip(jn, ibm)}  # 뼈 머리(바인드 자세, 메시 좌표)
ss = lambda x: x * x * (3 - 2 * x)
rep = {}
for mesh in js["meshes"]:
    for pr in mesh["primitives"]:
        at = pr["attributes"]
        if "JOINTS_0" not in at:
            continue
        P, poff = acc(at["POSITION"])
        J, _ = acc(at["JOINTS_0"])
        W, _ = acc(at["WEIGHTS_0"])
        W = W.astype(np.float64) / (1.0 if W.dtype == np.float32 else float(np.iinfo(W.dtype).max))
        dom = np.array([jn[j] for j in J[np.arange(len(J)), W.argmax(1)]])
        P2 = P.astype(np.float64).copy()
        for s in ("L", "R"):
            up, fo, ha = (f"wing_{k}.{s}" for k in ("upper", "fore", "hand"))
            if not all(k in head for k in (up, fo, ha)):
                continue
            todo = []
            if "wrist" in JOINTS:
                todo += [(fo, head[ha], head[ha] - head[fo], "끝"), (ha, head[ha], None, "밑동")]
            if "elbow" in JOINTS:
                todo += [(up, head[fo], head[fo] - head[up], "끝"), (fo, head[fo], head[ha] - head[fo], "밑동")]
            for bone, jp, ax, what in todo:
                idx = np.where(dom == bone)[0]
                if not len(idx):
                    continue
                p = P2[idx]
                if ax is None:  # 손 조각: 꼬리가 GLB 에 없다 — 조각 정점의 가운데 쪽을 줄로
                    ax = p.mean(0) - jp
                ax = ax / np.linalg.norm(ax)
                d = (jp - p) @ ax if what == "끝" else (p - jp) @ ax  # 관절에서 조각 안쪽으로 잰 거리(겹친 끝은 음수)
                d0 = d.min()
                k = KMIN + (1 - KMIN) * ss(np.clip((d - d0) / LEN, 0, 1))
                q = jp - np.outer(d, ax) if what == "끝" else jp + np.outer(d, ax)  # 뼈 줄 위 발
                r0 = np.linalg.norm(p - q, axis=1)
                P2[idx] = q + (p - q) * k[:, None]
                near = d - d0 < LEN
                rep[f"{bone} {what}"] = dict(verts=int(len(idx)), moved=int(near.sum()), radius_before=round(float(r0[near].max()), 3),
                                             radius_after=round(float((r0 * k)[near].max()), 3), overlap=round(float(-d0), 3))
        struct.pack_into(f"<{P2.size}f", binb, poff, *P2.astype(np.float32).ravel())
for k_, v_ in rep.items():
    print(f"[tube_taper] {k_}: 관 정점 {v_['verts']} 중 {v_['moved']} 당김 · 뼈 줄에서 가장 먼 정점 {v_['radius_before']} → {v_['radius_after']} m · 관절 너머 겹침 {v_['overlap']} m")
out = bytearray(raw)
out[b0:b0 + len(binb)] = binb
open(OUT, "wb").write(out)
if "--report" in a:
    json.dump(rep, open(opt("--report", ""), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(f"[tube_taper] {OUT} — 정점 자리만 고침(관절 {JOINTS} · 길이 {LEN} m · 끝 몫 {KMIN})")
