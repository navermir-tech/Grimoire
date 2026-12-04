# 메시 옆모습 재기 ② — rig_dump_verts.py 의 정점을 옆(y, z) · 앞(x, z)으로 0.25 m 눈금 위에 찍는다. 가운데 줄(|x| < 6 cm) 정점은 붉게.
#   python -X utf8 art/tools/rig_plot_side.py <정점.npy> <그림.png> ["W=-0.35:2.50,N=-0.70:2.70,…"]   (셋째 인자 = 찍어 볼 자리 — blender_rigify_quadruped.py --landmark 와 같은 꼴)
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

V = np.load(sys.argv[1])
marks = {}
if len(sys.argv) > 3:
    for kv in sys.argv[3].split(","):
        k, v = kv.split("=")
        y, z = v.split(":")
        marks[k] = (float(y), float(z))
fig, ax = plt.subplots(1, 2, figsize=(26, 14), gridspec_kw=dict(width_ratios=[3.2, 1]))
c = np.abs(V[:, 0]) < 0.06
ax[0].scatter(V[:, 1], V[:, 2], s=0.6, c="#9aa", alpha=0.6)
ax[0].scatter(V[c, 1], V[c, 2], s=2.5, c="#c22")
for k, (y, z) in marks.items():
    ax[0].plot([y], [z], "o", c="#06c", ms=7)
    ax[0].annotate(k, (y, z), color="#06c", fontsize=11)
ax[1].scatter(V[:, 0], V[:, 2], s=0.6, c="#9aa", alpha=0.6)
for a in ax:
    a.set_aspect("equal")
    a.set_xticks(np.arange(-3, 3.01, 0.25))
    a.set_yticks(np.arange(0, 4.51, 0.25))
    a.grid(True, lw=0.4)
    a.tick_params(labelsize=8)
ax[0].set_xlim(-2.7, 2.5)
ax[1].set_xlim(-0.9, 0.9)
fig.tight_layout()
fig.savefig(sys.argv[2], dpi=70)
print("PLOT", sys.argv[2])
