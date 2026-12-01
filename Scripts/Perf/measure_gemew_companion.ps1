# 젬냥 동행 한 마리 비용(서버 판단 + C++ 애님 인스턴스 + 메시) — docs/systems/companion 「성능」.
# measure_gemew.ps1 과 같은 맵 · 방식(L_GemewPerf 빈 자리, CsvProfile + Grim.Perf.Sample). 리슨 서버 = 혼자인 플레이(서버 판단도 같은 프로세스).
#   base            젬냥 없음(빈 바닥 · 플레이어만)
#   companion-near  만난 뒤 — 주인 곁에 선 젬냥을 3 m 에서(LOD0 · 애님 인스턴스 · 판단 타이머 · 둘레 훑기)
#   companion-play  같은 젬냥을 플레이 카메라 거리(뒤 8.7 m · 1.8 m 위)에서
#   near-hidden · play-hidden  같은 카메라에서 젬냥만 숨김(Grim.Gemew.Hide — 판단 · 복제는 그대로) — 이것과의 차이가 젬냥 렌더 · 애님 몫
#   powershell -File Scripts\Perf\measure_gemew_companion.ps1 -Label gemew-companion
param(
	[string]$Label = "gemew-companion-" + (Get-Date -Format "yyyyMMdd-HHmm"),
	[int]$ResX = 1920,
	[int]$ResY = 1080,
	[int]$Settle = 8,
	[int]$SampleSeconds = 8
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\Perf\$Label"
$CsvDir = Join-Path $Root "Saved\Profiling\CSV"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Map = "/Game/Grimoire/Maps/L_GemewPerf"

$Others = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($Others) { Write-Output "[경고] 다른 언리얼 프로세스 $($Others.Count)개가 돌고 있다 — 숫자가 흔들린다" }

$Log = Join-Path $OutDir "render.log"
Remove-Item $Log, (Join-Path $OutDir "csv-*.csv") -ErrorAction SilentlyContinue
$Cmds = @("t.MaxFPS 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1", "GrimSuperCheat 1", "Grim.At 4 Grim.Cam -300 0 60 -8 0 60")
$Cases = @("base", "companion-near", "near-hidden", "companion-play", "play-hidden")
$T = 25
function Sample([string]$Name) {
	$S = $script:T + $Settle
	$script:Cmds += "Grim.At $S CsvProfile Start"
	$script:Cmds += "Grim.Perf.Sample $Name $SampleSeconds $S"
	$script:Cmds += "Grim.At $($S + $SampleSeconds + 0.5) CsvProfile Stop"
	$script:T = $S + $SampleSeconds + 2
}
Sample "base"
$Cmds += "Grim.At $T Grim.Gemew.Meet Follow"
$T += 6
$Cmds += "Grim.At $T Grim.Gemew.Cam Q34 300 60 60"
Sample "companion-near"
$Cmds += "Grim.At $T Grim.Gemew.Hide 1"
Sample "near-hidden"
$Cmds += "Grim.At $T Grim.Gemew.Hide 0"
$Cmds += "Grim.At $T Grim.Gemew.Cam Back 870 180 70"
Sample "companion-play"
$Cmds += "Grim.At $T Grim.Gemew.Hide 1"
Sample "play-hidden"
$Cmds += "Grim.At $T Grim.Gemew.Hide 0"
$Cmds += "Grim.At $T Grim.Gemew.Dump"
$Cmds += "Grim.At $($T + 0.5) Grim.Perf.Sample done 0.5"
$StartTime = Get-Date
Write-Output "[젬냥 동행 측정] 약 $($T + 30) 초"
$Game = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList @("`"$Project`"", "$Map`?listen", "-game", "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-forcelogflush",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ",")`"")
$Deadline = (Get-Date).AddSeconds($T + 300)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) {
	if ((Test-Path $Log) -and (Select-String -Path $Log -Pattern "name=done" -SimpleMatch -Quiet)) { Start-Sleep -Seconds 3; break }
	Start-Sleep -Seconds 2
}
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }
$Csvs = @(Get-ChildItem $CsvDir -Filter *.csv -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $StartTime } | Sort-Object LastWriteTime)
for ($i = 0; $i -lt $Cases.Count -and $i -lt $Csvs.Count; $i++) { Copy-Item $Csvs[$i].FullName (Join-Path $OutDir "csv-$($Cases[$i]).csv") }
Select-String -Path $Log -Pattern "GrimPerf\|name=" -Encoding UTF8 | ForEach-Object { $_.Line -replace "^.*?(GrimPerf\|)", '$1' }
Select-String -Path $Log -Pattern "\] gemew owner=" -Encoding UTF8 | ForEach-Object { $_.Line -replace "^\[[^\]]*\]\[[^\]]*\]", "" }
Write-Output "결과 $OutDir (CSV $($Csvs.Count)/$($Cases.Count))"
