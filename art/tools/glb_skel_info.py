# glb_skel_info.py — GLB 하나의 뼈대 · 메시 · 동작을 글로 적는다(블렌더 없이, 표준 라이브러리만).
#   python -I art/tools/glb_skel_info.py <in.glb> [--json out.json] [--tree] [--match "wing|feather"] [--anim-bones 동작이름]
# 남의 에셋(내려받은 GLB)을 볼 때는 -I 로 돌리고 경로를 인자로 넘긴다(그 폴더에서 돌리지 않는다).
# 적는 것: 노드 수 · 스킨(관절 수 · 뿌리) · 뼈 나무(쉰 자세 길이 m) · 메시(정점 · 삼각형 · 재질 · 쓰는 관절 수 · 모프)
#          · 동작(이름 · 길이 s · 키 수 · 움직이는 뼈 수 · 처음 = 끝(루프)인지 · 뿌리 이동 거리)
import json
import math
import re
import struct
import sys

argv = sys.argv[1:]
src = argv[0]
OUT = argv[argv.index("--json") + 1] if "--json" in argv else None
TREE = "--tree" in argv
MATCH = re.compile(argv[argv.index("--match") + 1], re.I) if "--match" in argv else None
ANIM_BONES = argv[argv.index("--anim-bones") + 1] if "--anim-bones" in argv else None

with open(src, "rb") as f:
    magic, ver, total = struct.unpack("<III", f.read(12))
    assert magic == 0x46546C67, "GLB 가 아니다"
    js = None
    binc = b""
    while f.tell() < total:
        n, kind = struct.unpack("<II", f.read(8))
        data = f.read(n)
        if kind == 0x4E4F534A:
            js = json.loads(data.decode("utf-8"))
        elif kind == 0x004E4942:
            binc = data

nodes = js.get("nodes", [])
accs = js.get("accessors", [])
bvs = js.get("bufferViews", [])
CT = {5120: "b", 5121: "B", 5122: "h", 5123: "H", 5125: "I", 5126: "f"}
NC = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def read(ai):
    a = accs[ai]
    bv = bvs[a["bufferView"]]
    n = NC[a["type"]]
    fmt = CT[a["componentType"]]
    size = struct.calcsize(fmt) * n
    stride = bv.get("byteStride", size)
    off = bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    out = []
    for i in range(a["count"]):
        v = struct.unpack_from("<" + fmt * n, binc, off + i * stride)
        if a.get("normalized") and fmt != "f":
            m = {"b": 127.0, "B": 255.0, "h": 32767.0, "H": 65535.0}[fmt]
            v = tuple(x / m for x in v)
        out.append(v if n > 1 else v[0])
    return out


parent = {}
for i, nd in enumerate(nodes):
    for c in nd.get("children", []):
        parent[c] = i
name = lambda i: nodes[i].get("name", f"node{i}")


def depth(i):
    d = 0
    while i in parent:
        i = parent[i]
        d += 1
    return d


def tlen(i):
    t = nodes[i].get("translation", (0, 0, 0))
    return math.sqrt(sum(x * x for x in t))


info = {"file": src.replace("\\", "/").split("/")[-1], "nodes": len(nodes), "skins": [], "meshes": [], "animations": []}
print(f"[glb] {info['file']}  노드 {len(nodes)} · 메시 {len(js.get('meshes', []))} · 스킨 {len(js.get('skins', []))} · 동작 {len(js.get('animations', []))} · 재질 {len(js.get('materials', []))} · 그림 {len(js.get('images', []))}")

joint_sets = []
for si, sk in enumerate(js.get("skins", [])):
    J = sk["joints"]
    js_set = set(J)
    joint_sets.append(js_set)
    roots = [j for j in J if parent.get(j) not in js_set]
    leaves = [j for j in J if not any(c in js_set for c in nodes[j].get("children", []))]
    md = max(depth(j) for j in J) - min(depth(j) for j in J)
    print(f"[skin {si}] {sk.get('name', '')} 관절 {len(J)} · 뿌리 {[name(r) for r in roots]} · 끝 뼈 {len(leaves)} · 깊이 {md}")
    info["skins"].append({"name": sk.get("name", ""), "joints": [name(j) for j in J], "roots": [name(r) for r in roots],
                          "parents": {name(j): (name(parent[j]) if parent.get(j) in js_set else None) for j in J},
                          "length": {name(j): round(tlen(j), 5) for j in J}})
    if TREE or MATCH:
        def walk(i, d):
            nm = name(i)
            if i in js_set and (MATCH is None or MATCH.search(nm)):
                kids = [c for c in nodes[i].get("children", []) if c in js_set]
                print(f"    {'  ' * d}{nm}  (부모에서 {tlen(i) * 100:.1f} cm, 자식 {len(kids)})")
            for c in nodes[i].get("children", []):
                walk(c, d + (1 if i in js_set else 0))
        for r in roots:
            walk(r, 0)

for mi, m in enumerate(js.get("meshes", [])):
    users = [i for i, nd in enumerate(nodes) if nd.get("mesh") == mi]
    skin = next((nodes[u].get("skin") for u in users if "skin" in nodes[u]), None)
    for pi, p in enumerate(m["primitives"]):
        at = p["attributes"]
        nv = accs[at["POSITION"]]["count"]
        nt = (accs[p["indices"]]["count"] if "indices" in p else nv) // 3
        mat = js["materials"][p["material"]].get("name", "") if "material" in p else ""
        used = None
        if "JOINTS_0" in at and skin is not None:
            cnt = {}
            sets = [k for k in at if k.startswith("JOINTS_")]
            for k in sets:
                jj = read(at[k])
                ww = read(at["WEIGHTS_" + k.split("_")[1]])
                for a, b in zip(jj, ww):
                    for x, w in zip(a, b):
                        if w > 1e-4:
                            cnt[x] = cnt.get(x, 0) + 1
            used = len(cnt)
            J = js["skins"][skin]["joints"]
            top = sorted(cnt.items(), key=lambda kv: -kv[1])
            info_used = {name(J[k]): v for k, v in top}
        else:
            info_used = {}
        lo, hi = accs[at["POSITION"]].get("min"), accs[at["POSITION"]].get("max")
        ext = [round(h - l, 4) for l, h in zip(lo, hi)] if lo else None
        print(f"[mesh {mi}.{pi}] {m.get('name', '')} 정점 {nv} · 삼각형 {nt} · 재질 '{mat}' · UV {sum(1 for k in at if k.startswith('TEXCOORD'))} · 스킨 {skin} · 쓰는 관절 {used} · 모프 {len(p.get('targets', []))} · 크기(지역) {ext} · 노드 {[name(u) for u in users]}")
        info["meshes"].append({"name": m.get("name", ""), "prim": pi, "verts": nv, "tris": nt, "material": mat, "skin": skin, "used_joints": info_used, "morphs": len(p.get("targets", [])), "extent": ext})

for ai, an in enumerate(js.get("animations", [])):
    t0, t1, nk = 1e9, -1e9, 0
    moved, loop_bad, paths = set(), [], {}
    root_move = 0.0
    for ch in an["channels"]:
        s = an["samplers"][ch["sampler"]]
        tin = accs[s["input"]]
        t0, t1 = min(t0, tin["min"][0]), max(t1, tin["max"][0])
        nk = max(nk, tin["count"])
        tgt = ch["target"]
        if "node" not in tgt:
            continue
        vals = read(s["output"])
        if s.get("interpolation") == "CUBICSPLINE":
            vals = vals[1::3]
        if not vals or not isinstance(vals[0], tuple):
            continue
        rng = max(max(v[k] for v in vals) - min(v[k] for v in vals) for k in range(len(vals[0])))
        d_end = max(abs(a - b) for a, b in zip(vals[0], vals[-1]))
        if tgt["path"] == "rotation":
            d_end = min(d_end, max(abs(a + b) for a, b in zip(vals[0], vals[-1])))  # q 와 −q 는 같다
        if rng > 1e-4:
            moved.add(tgt["node"])
            paths[tgt["path"]] = paths.get(tgt["path"], 0) + 1
            if d_end > 0.02 * max(rng, 1e-6) and d_end > 2e-3:
                loop_bad.append((name(tgt["node"]), tgt["path"], round(d_end, 4)))
        if tgt["path"] == "translation" and tgt["node"] not in parent or (tgt["path"] == "translation" and any(tgt["node"] in s_ and parent.get(tgt["node"]) not in s_ for s_ in joint_sets)):
            root_move = max(root_move, math.sqrt(sum((a - b) ** 2 for a, b in zip(vals[0], vals[-1]))))
    dur = t1 - t0
    loop = "루프(처음 = 끝)" if not loop_bad else f"루프 아님({len(loop_bad)} 채널 — 예: {loop_bad[0]})"
    print(f"[anim {ai}] '{an.get('name', '')}' {dur:.3f} s({t0:.3f} ~ {t1:.3f}) · 키 최대 {nk} · 채널 {len(an['channels'])} · 움직이는 뼈 {len(moved)} {paths} · {loop} · 뿌리 이동 {root_move * 100:.1f} cm")
    info["animations"].append({"name": an.get("name", ""), "duration": round(dur, 4), "keys": nk, "channels": len(an["channels"]), "moving": sorted(name(i) for i in moved), "loop": not loop_bad, "root_move_cm": round(root_move * 100, 2)})
    if ANIM_BONES and an.get("name", "") == ANIM_BONES:
        print("    움직이는 뼈:", ", ".join(sorted(name(i) for i in moved)))

if OUT:
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(info, f, ensure_ascii=False, indent=1)
    print("[glb] →", OUT)
