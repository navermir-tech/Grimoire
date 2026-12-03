# 에디터가 켜질 때 엔진이 저절로 실행한다(PythonScriptPlugin RunStartupScripts).
import unreal

try:
    import grim_maketool
    grim_maketool.start()
except Exception as error:  # 툴이 깨져도 에디터는 떠야 한다
    unreal.log_warning('[MakeTool] 시작하지 못했다: %r' % (error,))
