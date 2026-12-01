# 젬냥(동행 한 마리) 리깅 몸 렌더 비용 — docs/art/mascot-3d.md 「리깅」 성능.
# 성능 맵 L_GemewPerf(gemew_rig_check.py 「perf」 — 젬냥 확인 맵과 같은 빛, 서로 80 m 떨어진 세 자리)에서 자리마다 고정 카메라(Grim.Cam)를 세우고
# 안정 대기 → CsvProfile + Grim.Perf.Sample(measure_rig.ps1 과 같은 방식). 생물은 안 그려지면 뼈 계산을 안 한다(OnlyTickPoseWhenRendered).
#   base       빈 바닥(기준)
#   gemew-near 걷는 젬냥 하나를 3 m 앞에서(동행 거리 — LOD0, 19.9만 정점)
#   gemew-play 같은 젬냥을 8.7 m 뒤 · 1.8 m 높이에서(플레이 카메라 거리 — LOD 가 내려감)
#   dog-near   걷는 검은 개(생물 리깅 몸 A — Tripo 2만 면) 하나를 3 m 앞에서(견줌)
# (Grim.Perf.Crowd 는 12-01 에 생겨 main 체크아웃의 에디터 바이너리(11-30)에 없다 — 맵에 미리 세운다)
# 결과: Saved\Perf\<Label>\render.log · csv-<경우>.csv → powershell -File Scripts\Perf\summarize.ps1 -Dir Saved\Perf\<Label>
#   powershell -File Scripts\Perf\measure_gemew.ps1 -Label gemew-rig
param(
	[string]$Label = "gemew-rig-" + (Get-Date -Format "yyyyMMdd-HHmm"),
	[int]$ResX = 1920,
	[int]$ResY = 1080,
	[int]$Settle = 8,
	[int]$SampleSeconds = 8,
	[int]$StartDelay = 30
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\Perf\$Label"
$CsvDir = Join-Path $Root "Saved\Profiling\CSV"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Map = "/Game/Grimoire/Maps/L_GemewPerf"
# 이름, 카메라
$Cases = @(
	@("base", "Grim.Cam -300 0 50 -6 0 60"),
	@("gemew-near", "Grim.Cam -300 8000 50 -6 0 60"),
	@("gemew-play", "Grim.Cam -870 8000 180 -8 0 70"),
	@("dog-near", "Grim.Cam -330 -8000 60 -6 0 60")
)

$Others = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($Others) { Write-Output "[경고] 다른 언리얼 프로세스 $($Others.Count)개가 돌고 있다 — 숫자가 흔들린다" }

$Log = Join-Path $OutDir "render.log"
Remove-Item $Log, (Join-Path $OutDir "csv-*.csv") -ErrorAction SilentlyContinue
$Cmds = @("t.MaxFPS 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1", "GrimSuperCheat 1")
# 예열: 자리마다 한 번 비춰 셰이더 · 스트리밍을 거친다
$T = 4
foreach ($Case in $Cases) { $Cmds += "Grim.At $T $($Case[1])"; $T += 4 }
$T = [Math]::Max($T, $StartDelay)
foreach ($Case in $Cases) {
	$Cmds += "Grim.At $T $($Case[1])"
	$S = $T + $Settle
	$Cmds += "Grim.At $S CsvProfile Start"
	$Cmds += "Grim.Perf.Sample $($Case[0]) $SampleSeconds $S"
	$Cmds += "Grim.At $($S + $SampleSeconds + 0.5) CsvProfile Stop"
	$T = $S + $SampleSeconds + 2
}
$Cmds += "Grim.At $T Grim.Perf.Sample done 0.5"
$StartTime = Get-Date
Write-Output "[젬냥 측정] $($Cases.Count) 경우, 약 $($T + 30) 초 + 시작"
$Game = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList @("`"$Project`"", $Map, "-game", "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-forcelogflush",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$($Cmds -join ",")`"")
$Deadline = (Get-Date).AddSeconds($T + 480)
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline) {
	if ((Test-Path $Log) -and (Select-String -Path $Log -Pattern "GrimPerf|name=done" -SimpleMatch -Quiet)) { Start-Sleep -Seconds 3; break }
	Start-Sleep -Seconds 2
}
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }
$Csvs = @(Get-ChildItem $CsvDir -Filter *.csv -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $StartTime } | Sort-Object LastWriteTime)
for ($i = 0; $i -lt $Cases.Count -and $i -lt $Csvs.Count; $i++) { Copy-Item $Csvs[$i].FullName (Join-Path $OutDir "csv-$($Cases[$i][0]).csv") }
Select-String -Path $Log -Pattern "GrimPerf\|name=" -Encoding UTF8 | ForEach-Object { $_.Line -replace "^.*?(GrimPerf\|)", '$1' }
Write-Output "결과 $OutDir (CSV $($Csvs.Count)/$($Cases.Count))"
