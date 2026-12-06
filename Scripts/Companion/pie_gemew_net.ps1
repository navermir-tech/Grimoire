# 젬냥 손님 화면 확인(QA-GEM-010) — 언리얼 하나 안에서 리슨 서버 + 손님(에디터 플레이)을 돌려 손님 화면의 젬냥 몸 방향 · 높이 · 발 밀림을 본다.
# 장면은 net_check_gemew_step.ps1 과 같다. 언리얼 둘을 띄우지 않아도 되므로 고친 뒤 다시 볼 때는 이것을 쓴다.
#
#   powershell -File Scripts\Companion\pie_gemew_net.ps1
# 결과: Saved\PieGemewNet\editor.log · client\*.png → python Scripts\Companion\compare_gemew_net.py Saved\PieGemewNet\editor.log
# 다른 언리얼이나 측정이 돌고 있으면 띄우지 않고 끝난다(exit 3).
param([string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox", [int]$MinFreeGb = 12)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\PieGemewNet"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Others = @(Get-Process -Name UnrealEditor* -ErrorAction SilentlyContinue)
$Measure = @(Get-CimInstance Win32_Process | Where-Object { $_.Name -match 'powershell|pwsh' -and $_.CommandLine -match 'measure\w*\.ps1' -and $_.ProcessId -ne $PID })
$Os = Get-CimInstance Win32_OperatingSystem
if ($Others.Count -or $Measure.Count -or $Os.FreePhysicalMemory / 1MB -lt $MinFreeGb -or $Os.FreeVirtualMemory / 1MB -lt 20) {
	"띄우지 않음 — 다른 언리얼 $($Others.Count) · 측정 $($Measure.Count) · 남은 메모리 $([int]($Os.FreePhysicalMemory / 1MB)) GB"
	exit 3
}
if (Test-Path $OutDir) { Remove-Item $OutDir -Recurse -Force }
New-Item -ItemType Directory -Force "$OutDir\client" | Out-Null

$Items = @("2 Grim.Creature.Time 0.42 0", "3 Grim.Weather.Set All Clear 0", "6 Grim.Gemew.Meet Follow Host", "8 Grim.Gemew.NameWindow Later",
	"14 Grim.Gemew.Cam Side 290 45 40 1", "24 Grim.Gemew.Trace 60",
	"27 Grim.Taming.Move 1 0 0.45", "28 Grim.Taming.Move 1 0 0.45",
	"42 Grim.Taming.Move 0 1 0.45", "43.2 Grim.Taming.Move 0 1 0.45", "44.4 Grim.Taming.Move 0 1 0.45")
$Cmds = ($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Base.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
# 파이썬은 콘솔 명령 py 로 — -ExecutePythonScript 는 스크립트가 끝나면 에디터를 끈다
$P = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList @("`"$Project`"", $Map, "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4",
	"`"-ini:Game:[/Script/Grimoire.GrimCompanionSettings]:Follow=(WalkRemaining=2000)`"", "-ini:EditorPerProjectUserSettings:[/Script/UnrealEd.LevelEditorPlaySettings]:PlayNetMode=PIE_ListenServer,[/Script/UnrealEd.LevelEditorPlaySettings]:PlayNumberOfClients=2,[/Script/UnrealEd.LevelEditorPlaySettings]:RunUnderOneProcess=True",
	"-ini:EditorSettings:[/Script/UnrealEd.EditorPerformanceSettings]:bThrottleCPUWhenNotForeground=False",
	"-abslog=`"$OutDir\editor.log`"", "-ExecCmds=`"py $($PSScriptRoot.Replace([char]92, [char]47))/pie_gemew_net.py,DisableAllScreenMessages,r.MotionBlurQuality 0,t.MaxFPS 30,$Cmds`"")
"PID $($P.Id)"
if (-not $P.WaitForExit(420000)) { Stop-Process -Id $P.Id -Force; "시간 넘김 — 멈춤" }
$Pngs = @(Get-ChildItem (Join-Path $Root "Saved\Screenshots") -Recurse -Filter *.png -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
foreach ($F in $Pngs) { Move-Item $F.FullName (Join-Path "$OutDir\client" ("{0:yyyyMMdd_HHmmss_fff}.png" -f $F.LastWriteTimeUtc)) -Force }
"손님 스크린숏 $($Pngs.Count)"
