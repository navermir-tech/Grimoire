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
# 그림 그대로 굽는다 — --factory-startup 의 기본 보기 변환(AgX)이 먹으면 하늘이 회색, 대비 · 채도가 낮아진다
# (12-12 갈래 Q: 원본 평균 RGB 보다 10 · 21 · 6 낮음). 그 전에 구운 영상은 색이 바래 있다
strip.colorspace_settings.name = "sRGB"
scene.view_settings.view_transform = "Standard"
scene.view_settings.look = "None"
scene.view_settings.exposure = 0.0
scene.view_settings.gamma = 1.0
scene.sequencer_colorspace_settings.name = "sRGB"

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


def render_once():
    if os.path.exists(out):
        os.remove(out)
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
    return os.path.getsize(out) / (1024 * 1024) if os.path.exists(out) else 0.0


# 사용자 원격 화면으로 보내는 한도(30 MiB) 아래로 — 넘으면 화질 · 크기를 낮춰 다시 굽는다(12-07 Mix4 32.5 MiB 가 안 갔다)
max_mb = float(args[3]) if len(args) > 3 else 24.0
tries = [(100, "MEDIUM"), (100, "LOW"), (75, "LOW"), (50, "LOW"), (50, "VERYLOW")]
size_75 = 0.0
for percent, crf in tries:
    scene.render.resolution_percentage = percent
    scene.render.ffmpeg.constant_rate_factor = crf
    size_mb = render_once()
    if percent == 75:
        size_75 = size_mb
    if size_mb <= max_mb:
        break
    print("[frames_to_mp4] %.1f MiB > %.0f MiB — 더 작게 다시(%d %% · %s)" % (size_mb, max_mb, percent, crf))

# 75 % 로도 넘친 긴 싸움(수호자 높은 실력 7분 — 640 × 360 은 너무 작다)은 75 % 로 나눈 조각도 함께 굽는다(…_part1.mp4 …). 한 파일은 위의 작은 것
if size_75 > max_mb:
    parts = int(size_75 // (max_mb * 0.9)) + 1
    whole = scene.frame_end
    base, ext = os.path.splitext(out)
    scene.render.resolution_percentage = 75
    scene.render.ffmpeg.constant_rate_factor = "LOW"
    for index in range(parts):
        scene.frame_start = 1 + whole * index // parts
        scene.frame_end = whole * (index + 1) // parts
        part = "%s_part%d%s" % (base, index + 1, ext)
        scene.render.filepath = part
        if os.path.exists(part):
            os.remove(part)
        bpy.ops.render.render(animation=True)
        folder = os.path.dirname(os.path.abspath(part))
        if not os.path.exists(part):
            pbase = os.path.splitext(part)[0]
            for name in os.listdir(folder):
                full = os.path.join(folder, name)
                if full.startswith(pbase) and name.endswith(ext) and full != part:
                    os.replace(full, part)
                    break
        part_mb = os.path.getsize(part) / (1024 * 1024) if os.path.exists(part) else 0.0
        print("[frames_to_mp4] 조각 %d/%d → %s (%d ~ %d 장, %.1f MiB)" % (index + 1, parts, part, scene.frame_start, scene.frame_end, part_mb))
    scene.frame_start, scene.frame_end = 1, whole
    scene.render.filepath = out
print("[frames_to_mp4] %d 장 → %s (%d x %d, %d fps, %.1f MiB)" % (len(files), out, scene.render.resolution_x * percent // 100,
      scene.render.resolution_y * percent // 100, fps, size_mb))
