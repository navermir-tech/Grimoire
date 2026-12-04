# 속성 볼트 틀(Q298 「볼트 전체」)을 처음부터 끝까지 만든다 — 에디터를 닫고, 저장소 루트에서. 커맨드렛 셋을 차례로(자기 PID 만 기다린다).
#   powershell -File Scripts/MagicFX/make_bolt_elements.ps1                       # 여덟 속성 모두
#   powershell -File Scripts/MagicFX/make_bolt_elements.ps1 -Only Fire,Wind       # 몇 속성만(연출 묶음은 만들어진 속성만 바꾼다)
# ① bolt_elements.py → 사양 json  ② make_bolt_element_materials.py(MI_BoltEl_*)  ③ make_spell_fx.py(NS_BoltEl_*)  ④ make_magicfx_assets.py(연출 묶음)
# 결과: Saved/MagicFX/make_bolt_element_materials.txt · make_spell_fx.txt(「설정 실패 합계 0」이어야 한다) · make_magicfx_assets 로그
param([string]$Only = "", [switch]$SkipMaterials)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$ErrorActionPreference = "Stop"
$UE = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Proj = Join-Path $PWD "Grimoire.uproject"
$env:PYTHONIOENCODING = "utf-8"

function Invoke-Commandlet([string]$Script, [string]$Log) {
    $argList = @("`"$Proj`"", "-run=pythonscript", "-script=`"$(Join-Path $PWD $Script)`"", "-unattended", "-nop4", "-nosplash", "-nullrhi", "-abslog=`"$Log`"")
    $p = Start-GrimUnreal -FilePath $UE -ArgumentList $argList -PassThru -WindowStyle Hidden
    if (-not $p.WaitForExit(1200000)) { Stop-Process -Id $p.Id -Force; throw "시간 초과 $Script (PID $($p.Id))" }
    Write-Output ("[make_bolt_elements] {0} exit={1}" -f $Script, $p.ExitCode)
}

$logs = Join-Path $PWD "Saved\MagicFX"
New-Item -ItemType Directory -Force $logs | Out-Null
python Scripts/MagicFX/bolt_elements.py   # 사양은 늘 여덟 모두(-Only 는 조립할 시스템만 고른다)
if (-not $SkipMaterials) { Invoke-Commandlet "Scripts\MagicFX\make_bolt_element_materials.py" (Join-Path $logs "cmd_materials.log") }
$env:GRIM_FX_SPEC = "bolt_elements"
if ($Only) { $env:GRIM_FX_SYSTEMS = (($Only -split ",") | ForEach-Object { "NS_BoltEl_${_}_Trail,NS_BoltEl_${_}_Impact,NS_BoltEl_${_}_Cast" }) -join "," }
Invoke-Commandlet "Scripts\MagicFX\make_spell_fx.py" (Join-Path $logs "cmd_spell_fx.log")
Remove-Item Env:GRIM_FX_SPEC, Env:GRIM_FX_SYSTEMS -ErrorAction SilentlyContinue
$env:GRIM_FX_STEPS = "visual_sets"
Invoke-Commandlet "Scripts\MagicFX\make_magicfx_assets.py" (Join-Path $logs "cmd_visual_sets.log")
Remove-Item Env:GRIM_FX_STEPS -ErrorAction SilentlyContinue
Select-String -Path (Join-Path $logs "make_spell_fx.txt") -Pattern "입자 어림|설정 실패|컴파일=|!!" | ForEach-Object { $_.Line }
