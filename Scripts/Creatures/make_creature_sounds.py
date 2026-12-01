# 생물 소리 세 개를 코드로 합성해 SoundWave 에셋으로 가져온다(docs/spec/creature-behaviors — 말소리 없음, 노래 · 울음 · 비명만).
#   S_Creature_MandrakeScream — 맨드레이크 비명(0.9초, 거칠게 내려가는 높은 소리 + 잡음)
#   S_Creature_SirenSong      — 세이렌 홀림 노래(3초, 가사 없는 낮은 허밍 선율 · 떨림)
#   S_Creature_SirenCry       — 세이렌 울음(0.7초, 고래 · 물새 같은 올라갔다 내려오는 소리)
#   S_Creature_ConfuseHum     — 혼란 웅웅거림(2초 되풀이 — 맞물린 낮은 두 음의 맥놀이, 걸린 사람에게만 · Q302 임시)
# 이미 있는 에셋은 건너뛴다(다시 만들려면 지우고 돌린다) — 합성은 매번 같지만 다시 가져오면 바이너리가 바뀐다.
# 파일 경로는 Config/DefaultGame.ini [/Script/Grimoire.GrimCreatureSettings] Behavior 의 ScreamSound · SongSound · CrySound · ConfuseHumSound.
# 실행(에디터를 닫고, 저장소 루트에서):
#   & "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe" "$PWD\Grimoire.uproject" -run=pythonscript -script="$PWD\Scripts\Creatures\make_creature_sounds.py" -unattended -nop4 -nosplash -nullrhi

import math
import os
import random
import struct
import wave

import unreal

DEST = "/Game/Grimoire/Creatures/Sounds"
RATE = 22050


def write_wav(path, samples):
    peak = max(1e-6, max(abs(s) for s in samples))
    gain = 0.85 / peak
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", int(max(-1.0, min(1.0, s * gain)) * 32767)) for s in samples))


def envelope(t, length, attack, release):
    if t < attack:
        return t / attack
    if t > length - release:
        return max(0.0, (length - t) / release)
    return 1.0


def scream():
    rng = random.Random(210)
    length = 0.9
    out = []
    phase = 0.0
    for i in range(int(RATE * length)):
        t = i / RATE
        # 1400 Hz 에서 600 Hz 로 거칠게 내려간다 + 빠른 떨림
        freq = 1400.0 - 800.0 * (t / length) + 90.0 * math.sin(2 * math.pi * 31 * t)
        phase += 2 * math.pi * freq / RATE
        tone = math.sin(phase) + 0.5 * math.sin(2 * phase) + 0.3 * math.sin(3.1 * phase)
        noise = rng.uniform(-1, 1) * 0.35
        out.append((tone * 0.7 + noise) * envelope(t, length, 0.02, 0.35))
    return out


def song():
    length = 3.0
    # 가사 없는 선율: 낮은 음 다섯(라 · 도 · 미 · 레 · 라) — 끝은 길게
    notes = [(220.0, 0.55), (261.6, 0.55), (329.6, 0.6), (293.7, 0.5), (220.0, 0.8)]
    out = []
    phase = 0.0
    t0 = 0.0
    for freq, dur in notes:
        for i in range(int(RATE * dur)):
            t = t0 + i / RATE
            local = i / RATE
            vibrato = 1.0 + 0.012 * math.sin(2 * math.pi * 5.5 * t)
            phase += 2 * math.pi * freq * vibrato / RATE
            voice = math.sin(phase) + 0.35 * math.sin(2 * phase) + 0.15 * math.sin(3 * phase) + 0.08 * math.sin(0.5 * phase)
            out.append(voice * envelope(local, dur, 0.08, 0.12) * envelope(t, length, 0.15, 0.4))
        t0 += dur
    return out


def cry():
    length = 0.7
    out = []
    phase = 0.0
    for i in range(int(RATE * length)):
        t = i / RATE
        x = t / length
        # 500 → 1100 Hz 로 올라갔다 700 Hz 로 내려온다
        freq = 500.0 + 600.0 * math.sin(math.pi * min(1.0, x * 1.4)) + (200.0 * x)
        phase += 2 * math.pi * freq / RATE
        tone = math.sin(phase) + 0.25 * math.sin(2 * phase)
        out.append(tone * envelope(t, length, 0.03, 0.25))
    return out


def confuse_hum():
    # 되풀이가 이어지게 모든 주파수가 2초에 정수 번 돈다(110 · 113.5 · 220.5 Hz, 떨림 1.5 Hz)
    length = 2.0
    out = []
    for i in range(int(RATE * length)):
        t = i / RATE
        beat = math.sin(2 * math.pi * 110.0 * t) + 0.9 * math.sin(2 * math.pi * 113.5 * t) + 0.25 * math.sin(2 * math.pi * 220.5 * t)
        wobble = 0.65 + 0.35 * math.sin(2 * math.pi * 1.5 * t)
        out.append(beat * wobble)
    return out


LOOPING = {"S_Creature_ConfuseHum"}


def import_wav(path, name):
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", path)
    task.set_editor_property("destination_path", DEST)
    task.set_editor_property("destination_name", name)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("automated", True)
    task.set_editor_property("save", True)
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    asset_path = DEST + "/" + name
    if not unreal.EditorAssetLibrary.does_asset_exist(asset_path):
        raise RuntimeError("가져오기 실패: " + asset_path)
    if name in LOOPING:
        sound = unreal.load_asset(asset_path)
        sound.set_editor_property("looping", True)
        unreal.EditorAssetLibrary.save_asset(asset_path)
    unreal.log("[make_creature_sounds] %s" % asset_path)


def main():
    temp_dir = os.path.join(unreal.Paths.project_saved_dir(), "CreatureSounds")
    os.makedirs(temp_dir, exist_ok=True)
    unreal.EditorAssetLibrary.make_directory(DEST)
    for name, maker in (("S_Creature_MandrakeScream", scream), ("S_Creature_SirenSong", song), ("S_Creature_SirenCry", cry), ("S_Creature_ConfuseHum", confuse_hum)):
        if unreal.EditorAssetLibrary.does_asset_exist(DEST + "/" + name):
            unreal.log("[make_creature_sounds] 있음 — 건너뜀 %s" % name)
            continue
        path = os.path.join(temp_dir, name + ".wav")
        write_wav(path, maker())
        import_wav(path, name)


main()
