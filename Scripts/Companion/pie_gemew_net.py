# 젬냥 손님 화면 확인 — 언리얼 하나 안에서 두 사람(리슨 서버 + 손님) 에디터 플레이. 부르는 쪽은 pie_gemew_net.ps1.
# 손님 월드의 화면을 여러 번 찍고, 끝나면 에디터를 끈다. 콘솔 명령 일정은 -ExecCmds(Grim.Base.AfterJoin)로 들어온다.
import time

import unreal

# 플레이 설정(리슨 서버 · 두 사람 · 한 프로세스)은 파이썬으로 못 고친다 — 실행 줄의 -ini 로 들어온다.
START = time.time()
END_AFTER = 80.0  # 두 사람이 모인 뒤
SHOT_EVERY = 1.0
state = {"asked": False, "joined": None, "next": 0.0}


def client_world():
    worlds = unreal.EditorLevelLibrary.get_pie_worlds(False)
    for w in worlds:
        pc = unreal.GameplayStatics.get_player_controller(w, 0)
        if pc and not unreal.SystemLibrary.is_server(w):
            return w, pc
    return None, None


def tick(dt):
    try:
        step()
    except Exception as e:  # 끝내지 않으면 에디터가 켜진 채 남는다
        unreal.log_error(f"pie_gemew_net: {e!r}")
        unreal.unregister_slate_post_tick_callback(handle)
        unreal.SystemLibrary.quit_editor()


def step():
    now = time.time()
    if not state["asked"] and now - START > 8:
        state["asked"] = True
        unreal.log("pie_gemew_net: 플레이 시작")
        unreal.get_editor_subsystem(unreal.LevelEditorSubsystem).editor_request_begin_play()
        return
    if not state["asked"]:
        return
    world, pc = client_world()
    if state["joined"] is None:
        if world and pc.get_controlled_pawn():
            state["joined"] = now
            state["next"] = now + 24
            unreal.log("pie_gemew_net: 손님 들어옴")
        elif now - START > 240:
            unreal.log_error("pie_gemew_net: 손님이 안 들어옴")
            unreal.SystemLibrary.quit_editor()
        return
    if now - state["joined"] > END_AFTER:
        unreal.unregister_slate_post_tick_callback(handle)
        unreal.log("pie_gemew_net: 끝")
        unreal.SystemLibrary.quit_editor()
    elif world and now >= state["next"]:
        state["next"] = now + SHOT_EVERY
        unreal.SystemLibrary.execute_console_command(world, "HighResShot 960x540", pc)  # shot 은 먼저 그리는 방장 화면을 찍는다


handle = unreal.register_slate_post_tick_callback(tick)
