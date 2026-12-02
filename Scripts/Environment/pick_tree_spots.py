# 나무 검수 촬영 자리 고르기(2026-12-01 — 나무 검수 2판). tree_spots.py 가 뽑은 인스턴스에서 종마다 한 그루씩,
# 플레이어가 다니는 앞마당 · 큰길 쪽에 가까운 것을 골라 그 쪽에서 사람 눈높이로 본다.
#   python Scripts/Environment/pick_tree_spots.py   → Saved/TreeCheck/spots.json (shoot_trees.ps1)
import json
import math
import os

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
rows = json.load(open(os.path.join(ROOT, "Saved", "TreeCheck", "tree_instances.json")))
# 플레이어가 지나는 자리(tower_trees.py VIEWS 의 앞마당 · 큰길 · 300 m, 사과나무 앞마당)
PATHS = [(9000, 600), (21000, 3000), (29000, -7500), (4500, 0)]
KINDS = ["Big1", "Big2", "Big3", "Mid1", "Mid2", "Mid3", "Small1", "Small2", "Bush3", "Apple1", "Apple2"]
spots = []
for k in KINDS:
    cand = [r for r in rows if r["kind"] == k and math.hypot(r["x"], r["y"]) > 2500]
    if not cand:
        print("없음", k)
        continue
    best = min(cand, key=lambda r: min(math.hypot(r["x"] - px, r["y"] - py) for px, py in PATHS))
    px, py = min(PATHS, key=lambda p: math.hypot(best["x"] - p[0], best["y"] - p[1]))
    info_p = os.path.join(ROOT, "art", "trees", (f"SM_Grim{k}" if k.startswith("Apple") else f"SM_GrimOak_{k}") + ".json")
    h = json.load(open(info_p))["height"] * 100 * best["s"]
    dist = max(900.0, h * 1.25)
    dx, dy = px - best["x"], py - best["y"]
    L = math.hypot(dx, dy) or 1.0
    cx, cy = best["x"] + dx / L * dist, best["y"] + dy / L * dist
    yaw = math.degrees(math.atan2(best["y"] - cy, best["x"] - cx))
    pitch = math.degrees(math.atan2(h * 0.45 - 170, dist))
    spots.append(dict(name=k, tx=best["x"], ty=best["y"], cx=round(cx), cy=round(cy), cz=170, yaw=round(yaw, 1), pitch=round(pitch, 1), h=round(h)))
    print(k, spots[-1])
# 두 그루 이상 한 화면 — 앞마당에서 탑 쪽 숲 가장자리(넓게)
yard = [r for r in rows if r["kind"].startswith(("Big", "Mid")) and 3000 < math.hypot(r["x"], r["y"]) < 20000]
if yard:
    t = min(yard, key=lambda r: math.hypot(r["x"] - 9000, r["y"] - 600))
    spots.append(dict(name="grove", tx=t["x"], ty=t["y"], cx=t["x"] + 3500, cy=t["y"] - 1500, cz=170, yaw=round(math.degrees(math.atan2(1500, -3500)), 1), pitch=4.0, h=0))
json.dump(spots, open(os.path.join(ROOT, "Saved", "TreeCheck", "spots.json"), "w"), indent=1)
print(len(spots), "자리")
