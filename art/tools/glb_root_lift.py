"""GLB 동작의 뿌리 뼈 높이(올림)를 보거나 지운다 — 블렌더 없이 파일의 그 숫자만 바꾼다(다른 바이트는 그대로).

    python art/tools/glb_root_lift.py <세트.glb>                                   # 동작마다 뿌리 뼈 높이(쉼 자세와의 차, cm)를 찍는다
    python art/tools/glb_root_lift.py <세트.glb> <결과.glb> --zero spread,glide,fold  # 그 동작들의 뿌리 뼈 높이를 쉼 자세 값으로

왜: 게임은 리깅 몸의 가장 낮은 점을 땅에 붙이는데(AGrimCreature::RefreshPose — 상태가 바뀔 때만 다시 잰다), 그 경계 상자는
뿌리 뼈(뼈 0)가 움직인 만큼 따라 움직인다(엔진: 고정 경계 + RootBoneTranslation). 그래서 뿌리 뼈를 들어 올린 동작(볼퍼팅어 활공 +13.5 cm)이
도는 중에 상태가 바뀌면 몸을 그만큼 내려 붙이고, 동작이 끝나 뿌리가 내려오면 몸이 땅에 묻힌다(12-04 — 착지 뒤 8 ~ 13 cm).
게임에서는 캡슐이 떠 있으므로 동작 안의 올림은 필요 없다. 다시 구울 때는 blender_patagium_actions.py 에 --glide-lift 0 을 준다(같은 뜻).
glTF 는 Y 가 위다. 뿌리 뼈 = 스킨의 첫 관절.
"""
import json
import struct
import sys


def load(path):
    with open(path, "rb") as f:
        data = bytearray(f.read())
    magic, version, total = struct.unpack_from("<4sII", data, 0)
    assert magic == b"glTF" and version == 2, "GLB 2 가 아니다"
    jlen, jtype = struct.unpack_from("<I4s", data, 12)
    assert jtype == b"JSON"
    doc = json.loads(bytes(data[20:20 + jlen]).decode("utf-8"))
    bin_at = 20 + jlen
    blen, btype = struct.unpack_from("<I4s", data, bin_at)
    assert btype == b"BIN\x00"
    return data, doc, bin_at + 8


def vec3_at(doc, bin0, acc_idx):
    acc = doc["accessors"][acc_idx]
    assert acc["type"] == "VEC3" and acc["componentType"] == 5126, "뿌리 이동 값이 float VEC3 가 아니다"
    view = doc["bufferViews"][acc["bufferView"]]
    assert view.get("buffer", 0) == 0
    stride = view.get("byteStride", 12)
    return bin0 + view.get("byteOffset", 0) + acc.get("byteOffset", 0), stride, acc["count"]


def root_channels(doc):
    root = doc["skins"][0]["joints"][0]
    out = {}
    for anim in doc.get("animations", []):
        for ch in anim["channels"]:
            if ch["target"].get("node") == root and ch["target"]["path"] == "translation":
                out[anim.get("name", "?")] = anim["samplers"][ch["sampler"]]["output"]
    return root, out


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    zero = sys.argv[sys.argv.index("--zero") + 1].split(",") if "--zero" in sys.argv else []
    data, doc, bin0 = load(args[0])
    root, chans = root_channels(doc)
    rest_y = doc["nodes"][root].get("translation", [0.0, 0.0, 0.0])[1]
    print("뿌리 뼈 = %s · 쉼 높이 %.4f m" % (doc["nodes"][root].get("name"), rest_y))
    used = {}
    for anim in doc.get("animations", []):
        for s in anim["samplers"]:
            used[s["output"]] = used.get(s["output"], 0) + 1
    for name in sorted(chans):
        at, stride, count = vec3_at(doc, bin0, chans[name])
        ys = [struct.unpack_from("<f", data, at + i * stride + 4)[0] for i in range(count)]
        print("%-14s 키 %3d · 뿌리 높이 차 %+6.2f ~ %+6.2f cm" % (name, count, (min(ys) - rest_y) * 100, (max(ys) - rest_y) * 100))
        if name in zero:
            assert used[chans[name]] == 1, "이 값 줄을 다른 채널도 쓴다 — 그대로 못 바꾼다"
            for i in range(count):
                struct.pack_into("<f", data, at + i * stride + 4, rest_y)
            acc = doc["accessors"][chans[name]]
            assert "min" not in acc and "max" not in acc, "값 줄에 min/max 가 있다 — JSON 도 고쳐야 한다"
            print("    → 쉼 높이로 바꿈")
    missing = [n for n in zero if n not in chans]
    assert not missing, "뿌리 이동 채널이 없는 동작: %s" % missing
    if zero:
        with open(args[1], "wb") as f:
            f.write(data)
        print("저장", args[1])


if __name__ == "__main__":
    main()
