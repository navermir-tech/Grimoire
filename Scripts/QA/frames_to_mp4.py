# 그림 묶음(00000.png …)을 MP4(H.264)로 — 이 PC 에 이미 있는 Blender 의 영상 편집기로 굽는다(ffmpeg 를 따로 깔지 않는다). docs/dev/playtest 「영상」.
#
#   & "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe" -b --factory-startup --python Scripts\QA\frames_to_mp4.py -- <그림 폴더> <나갈 mp4> [fps=25]
import os
import sys

import bpy

args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if len(args) < 2:
    print("[frames_to_mp4] 사용: -- <그림 폴더> <나갈 mp4> [fps]")
    sys.exit(1)
src, out = args[0], args[1]
fps = int(args[2]) if len(args) > 2 else 25
files = sorted(f for f in os.listdir(src) if f.lower().endswith(".png"))
if not files:
    print("[frames_to_mp4] 그림이 없다: " + src)
    sys.exit(1)

scene = bpy.context.scene
scene.sequence_editor_create()
editor = scene.sequence_editor
# Blender 4.4+ 는 strips(5.x 는 sequences 가 없다). 빈 모음은 거짓이라 `or` 로 고르면 안 된다
strips = editor.strips if hasattr(editor, "strips") else editor.sequences
strip = strips.new_image(name="frames", filepath=os.path.join(src, files[0]), channel=1, frame_start=1)
for name in files[1:]:
    strip.elements.append(name)

first = bpy.data.images.load(os.path.join(src, files[0]))
width, height = first.size
scene.render.resolution_x = width - (width % 2)
scene.render.resolution_y = height - (height % 2)
scene.render.resolution_percentage = 100
scene.render.fps = fps
scene.frame_start = 1
scene.frame_end = len(files)
# Blender 5.x 는 영상을 media_type 으로 먼저 고른다(그 전에는 file_format 에 FFMPEG 가 바로 있었다)
if hasattr(scene.render.image_settings, "media_type"):
    scene.render.image_settings.media_type = "VIDEO"
scene.render.image_settings.file_format = "FFMPEG"
scene.render.ffmpeg.format = "MPEG4"
scene.render.ffmpeg.codec = "H264"
scene.render.ffmpeg.constant_rate_factor = "MEDIUM"
scene.render.ffmpeg.ffmpeg_preset = "GOOD"
scene.render.ffmpeg.audio_codec = "NONE"
scene.render.use_sequencer = True
scene.render.filepath = out
os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
bpy.ops.render.render(animation=True)
# Blender 가 이름 뒤에 프레임 범위를 붙였으면 바로잡는다
if not os.path.exists(out):
    base, ext = os.path.splitext(out)
    folder = os.path.dirname(os.path.abspath(out))
    for name in os.listdir(folder):
        full = os.path.join(folder, name)
        if full.startswith(base) and name.endswith(ext) and full != out:
            os.replace(full, out)
            break
print("[frames_to_mp4] %d 장 → %s (%d x %d, %d fps)" % (len(files), out, width, height, fps))
