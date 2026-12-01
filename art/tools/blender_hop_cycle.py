"""제자리 「뜀(바운드)」 — 이제 공용 동작 스크립트의 hop 걸음을 부른다(2026-12-02 리깅 기준 — docs/art/rigging-guide.md).

    "C:/Program Files/Blender Foundation/Blender 5.2/blender.exe" -b --factory-startup -P art/tools/blender_hop_cycle.py -- <리깅.glb> <결과.glb> [--hop-speed 85]

예전 판은 엉덩이 · 무릎을 월드 옆축 둘레로 키만 넣어 발이 땅에 고정되지 않았고(10 cm 미끄러짐) 땅 속도도 몸길이로 어림했다.
지금은 art/tools/blender_quadruped_actions.py --actions hop 과 같다: 뒷다리 둘이 함께 밂 → 앞발 먼저 닿음 → 뒷발이 앞발 자리를 지나 닿음,
다리는 늘이지 않는 IK 로 발을 땅에 고정하고 해부 방향으로만 굽힌다. 있던 동작(걷기)은 그대로 두고 hop 을 더한다.
"""
import os
import runpy
import sys

argv = sys.argv[sys.argv.index("--") + 1:]
extra = argv[2:] if len(argv) > 2 and argv[2].startswith("--") else []
sys.argv = [sys.argv[0], "--", argv[0], argv[1], "--actions", "hop"] + extra
runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "blender_quadruped_actions.py"), run_name="__main__")
