# 옛 마법사 유적 방 배치를 위에서 본 그림(SVG)으로 — ruin_rooms.json 만 읽는다(언리얼 필요 없음).
#   python Scripts/Dungeon/draw_ruin_plan.py      → docs/public/qa/ruin-plan.svg
import json
import math
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
with open(os.path.join(HERE, "ruin_rooms.json"), encoding="utf-8") as f:
    P = json.load(f)

S = 0.08  # cm → px
X0, Y1 = -900, 2000  # 왼쪽 · 위(+Y 가 위)
W = int((14300 - X0) * S) + 20
H = int((Y1 + 2000) * S) + 60


def px(x, y):
    return (x - X0) * S + 10, (Y1 - y) * S + 10


out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" font-family="sans-serif">',
       f'<rect width="{W}" height="{H}" fill="#1d1b22"/>']
for room in P["rooms"]:
    x0, x1, y0, y1 = room["box"]
    ax, ay = px(x0, y1)
    out.append(f'<rect x="{ax:.1f}" y="{ay:.1f}" width="{(x1 - x0) * S:.1f}" height="{(y1 - y0) * S:.1f}" fill="#3b3644" stroke="#8a8195" stroke-width="2"/>')
    pool = room.get("pool")
    if pool:
        a, b, c, d = pool["box"]
        qx, qy = px(a, d)
        out.append(f'<rect x="{qx:.1f}" y="{qy:.1f}" width="{(b - a) * S:.1f}" height="{(d - c) * S:.1f}" fill="#2f5b7a"/>')
        cx, cy = px(a, pool["causeway"][1])
        out.append(f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{(b - a) * S:.1f}" height="{(pool["causeway"][1] - pool["causeway"][0]) * S:.1f}" fill="#3b3644"/>')
        ix, iy, ih = pool["island"]
        sx, sy = px(ix - ih, iy + ih)
        out.append(f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{ih * 2 * S:.1f}" height="{ih * 2 * S:.1f}" fill="#3b3644"/>')
    tx, ty = px((x0 + x1) / 2, y1)
    label = {"R3": "R3 무너진 방", "R3B": "(뒤)", "P56": ""}.get(room["id"], f'{room["id"]} {room["name"]}')
    if label:
        out.append(f'<text x="{tx:.1f}" y="{ty - 4 if room["id"] == "R2" else ty + 16:.1f}" fill="#e8e0f0" font-size="13" text-anchor="middle">{label}</text>')
a = P["arena"]
cx, cy = px(*a["center"])
out.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{a["radius"] * S:.1f}" fill="#3b3644" stroke="#8a8195" stroke-width="2"/>')
for i in range(a["pillars"]["count"]):
    ang = math.radians(30 + i * 60)
    qx, qy = px(a["center"][0] + math.cos(ang) * a["pillars"]["ring"], a["center"][1] + math.sin(ang) * a["pillars"]["ring"])
    out.append(f'<circle cx="{qx:.1f}" cy="{qy:.1f}" r="{a["pillars"]["radius"] * S:.1f}" fill="#8a8195"/>')
out.append(f'<text x="{cx:.1f}" y="{cy - a["radius"] * S + 18:.1f}" fill="#e8e0f0" font-size="13" text-anchor="middle">R6 {a["name"]}</text>')
out.append(f'<text x="{cx:.1f}" y="{cy + 4:.1f}" fill="#f3d27a" font-size="12" text-anchor="middle">유니콘</text>')
qx, qy = px(a["center"][0] + 900, 0)
out.append(f'<rect x="{qx - 5:.1f}" y="{qy - 4:.1f}" width="10" height="8" fill="#c9a25a"/>')
gx, gy = px(a["exit_gate"][0], a["exit_gate"][1])
out.append(f'<text x="{gx:.1f}" y="{gy + 4:.1f}" fill="#9fd3ff" font-size="11" text-anchor="middle">밖</text>')
for door in P["doors"]:
    dx, dy = px(door["at"][0], door["at"][1] + door["width"] / 2)
    color = "#4e8a3c" if door["look"] == "vine" else "#c96a3a"
    out.append(f'<rect x="{dx - 4:.1f}" y="{dy:.1f}" width="8" height="{door["width"] * S:.1f}" fill="{color}"/>')
for lamp in P["lamps"]:
    lx, ly = px(lamp["at"][0], lamp["at"][1])
    fill = "#6fb7ff" if lamp.get("wet") else "#f0c060"
    out.append(f'<circle cx="{lx:.1f}" cy="{ly:.1f}" r="4" fill="{fill}"/>')
for fire in P["fires"]:
    if fire.get("lit"):
        fx, fy = px(fire["at"][0], fire["at"][1])
        out.append(f'<circle cx="{fx:.1f}" cy="{fy:.1f}" r="3" fill="#ff7a30"/>')
for grass in P["grass"]:
    gx2, gy2 = px(grass["at"][0], grass["at"][1])
    out.append(f'<circle cx="{gx2:.1f}" cy="{gy2:.1f}" r="2.5" fill="#b8a050"/>')
for hunter in P["hunters"]:
    hx, hy = px(hunter["at"][0], hunter["at"][1])
    out.append(f'<text x="{hx:.1f}" y="{hy + 4:.1f}" fill="#ff6060" font-size="13" text-anchor="middle">✕</text>')
for hab in P["habitats"]:
    c = hab["center"]
    e = hab["extent"]
    hx, hy = px(c[0] - e[0], c[1] + e[1])
    out.append(f'<rect x="{hx:.1f}" y="{hy:.1f}" width="{e[0] * 2 * S:.1f}" height="{e[1] * 2 * S:.1f}" fill="none" stroke="#ff6060" stroke-dasharray="4 3"/>')
for chest in P["chests"]:
    cx2, cy2 = px(chest["at"][0], chest["at"][1])
    out.append(f'<rect x="{cx2 - 5:.1f}" y="{cy2 - 4:.1f}" width="10" height="8" fill="#c9a25a"/>')
sx, sy = px(0, 0)
out.append(f'<polygon points="{sx - 6:.1f},{sy - 6:.1f} {sx + 8:.1f},{sy:.1f} {sx - 6:.1f},{sy + 6:.1f}" fill="#9fd3ff"/>')
# 범례
ly = H - 40
items = [("#9fd3ff", "들어온 자리"), ("#f0c060", "등잔"), ("#6fb7ff", "젖은 등잔"), ("#ff7a30", "켜진 불"), ("#b8a050", "마른 풀"),
         ("#c96a3a", "등잔 문"), ("#4e8a3c", "덩굴 문"), ("#c9a25a", "상자"), ("#ff6060", "적(✕ 사냥꾼 · 점선 생물)")]
x = 14
for color, label in items:
    out.append(f'<rect x="{x}" y="{ly}" width="12" height="12" fill="{color}"/>')
    out.append(f'<text x="{x + 16}" y="{ly + 11}" fill="#e8e0f0" font-size="12">{label}</text>')
    x += 18 + len(label) * 12
bx = W - 10 - 10 * 100 * S
out.append(f'<line x1="{bx:.1f}" y1="{ly + 22}" x2="{W - 10}" y2="{ly + 22}" stroke="#e8e0f0" stroke-width="2"/>')
out.append(f'<text x="{(bx + W - 10) / 2:.1f}" y="{ly + 18}" fill="#e8e0f0" font-size="12" text-anchor="middle">10 m</text>')
out.append("</svg>")
path = os.path.join(ROOT, "docs", "public", "qa", "ruin-plan.svg")
with open(path, "w", encoding="utf-8") as f:
    f.write("\n".join(out))
print("ruin-plan:", path)
