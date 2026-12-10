# 확인(12-10 — docs/dev/tower-poi.md#orphans): 아트 스크립트 하나를 저장 없이(GRIM_DRESS_NOSAVE=1) 돌린 뒤 같은 맵에서
# tower_art_orphans.py 를 읽기만으로 돌려, 탑 문턱 흥미지점이 다시 지은 POI 에 옛 그릇 · 숨은 상자가 다시 생기는지 본다.
#   GRIM_VERIFY_SCRIPT=Tutorial/tower_art_dress.py | Environment/tutorial_props_dress.py
#   UnrealEditor-Cmd.exe Grimoire.uproject -run=pythonscript -script="<경로>\Scripts\LevelDesign\tower_art_orphans_verify.py" -unattended -nop4 -nosplash -nullrhi
import os

import unreal

HERE = os.path.dirname(os.path.abspath(__file__))
target = os.path.join(HERE, "..", *os.environ["GRIM_VERIFY_SCRIPT"].split("/"))
os.environ["GRIM_DRESS_NOSAVE"] = "1"
os.environ.pop("GRIM_ORPHANS_APPLY", None)
unreal.log(f"orphans_verify: {target} 저장 없이")
with open(target, encoding="utf-8") as f:
    exec(compile(f.read(), target, "exec"), {"__file__": os.path.abspath(target), "__name__": "__main__"})
os.environ["GRIM_ORPHANS_NOLOAD"] = "1"
os.environ["GRIM_ORPHANS_EXPECT_NONE"] = "1"
os.environ["GRIM_ORPHANS_OUT"] = "tower_art_orphans_after_" + os.path.basename(target).split(".")[0]
scan = os.path.join(HERE, "tower_art_orphans.py")
with open(scan, encoding="utf-8") as f:
    exec(compile(f.read(), scan, "exec"), {"__file__": scan, "__name__": "__main__"})
