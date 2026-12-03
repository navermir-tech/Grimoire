# 나는 종 2 인 확인 — 언리얼 하나 안에서 리슨 서버 + 손님 에디터 플레이. 부르는 쪽은 pie_creature_flight.ps1.
# 콘솔 일정은 -ExecCmds(Grim.Base.AfterJoin)로 들어온다. 여기서는 플레이를 시작하고 손님 화면을 찍고 끝나면 에디터를 끈다.
import time

import unreal

START = time.time()
END_AFTER = 66.0  # 두 사람이 모인 뒤
SHOT_EVERY = 2.0
state = {"asked": False, "joined": None, "next": 0.0}


def client_world():
    for w in unreal.EditorLevelLibrary.get_pie_worlds(False):
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        if pc and not unreal.SystemLibrary.is_server(w):
            return w, pc
    return None, None


def finish(text, error=False):
    (unreal.log_error if error else unreal.log)("pie_creature_flight: " + text)
    unreal.unregister_slate_post_tick_callback(handle)
    unreal.SystemLibrary.quit_editor()


def step():
    now = time.time()
    if not state["asked"]:
        if now - START > 8:
            state["asked"] = True
            unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        return
    world, pc = client_world()
    if state["joined"] is None:
        if world and pc.get_controlled_pawn():
            state["joined"] = now
            state["next"] = now + 8
            unreal.log("pie_creature_flight: 손님 들어옴")
        elif now - START > 240:
            finish("손님이 안 들어옴", error=True)
        return
    if now - state["joined"] > END_AFTER:
        finish("끝")
    elif world and now >= state["next"]:
        state["next"] = now + SHOT_EVERY
        unreal.SystemLibrary.execute_console_command(world, "HighResShot 960x540", pc)  # shot 은 먼저 그리는 방장 화면을 찍는다


def tick(dt):
    try:
        step()
    except Exception as e:  # 끝내지 않으면 에디터가 켜진 채 남는다
        finish(repr(e), error=True)


handle = unreal.register_slate_post_tick_callback(tick)
