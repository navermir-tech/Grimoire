# 생물 스켈레탈 몸 면 수 견줌(Q307) 렌더 측정 — docs/art/creature-3d.md 「Q307 견줌」.
# 확인 맵 L_CreatureCheck(평평한 바닥 · 고정 해)에서 플레이어 앞에 걷는 검은 개 무리(Grim.Perf.Crowd)를 1 · 10 · 30 마리씩 세우고
# 자리마다 measure.ps1 과 같은 방식(안정 대기 → CsvProfile + Grim.Perf.Sample)으로 잰다.
#   A  게임 몸 SK_BlackDog_set(리깅 품질 세트 · LOD) — 예전 견줌 몸 A · B · B0 · C 는 Q361 로 지웠다(git 기록)
# 결과: Saved\Perf\<Label>\render.log · csv-<경우>.csv → powershell -File Scripts\Perf\summarize.ps1 -Dir Saved\Perf\<Label>
#   powershell -File Scripts\Perf\measure_rig.ps1 -Label q307
# 다른 몸(번개매 깃 날개 전 · 후 — rigging-guide 「번개매 언리얼」): -Name new -Mesh <스켈레탈 메시 경로> -Anim <애님 경로> -CountList "1,3,6" [-Map L_CreatureCheck]   (powershell -File 에 -Counts 1,3,6 을 주면 136 한 수로 읽힌다)
param(
	[string]$Label = "q307-" + (Get-Date -Format "yyyyMMdd-HHmm"),
	[int]$ResX = 1920,
	[int]$ResY = 1080,
	[int]$Settle = 8,
	[int]$SampleSeconds = 8,
	[int]$StartDelay = 30,
	[int[]]$Counts = @(1, 10, 30),
	[string]$Name = "",
	[string]$Mesh = "",
	[string]$Anim = "",
	[string]$Map = "L_CreatureCheck",
	[string]$CountList = ""   # "1,3,6" — powershell -File 로 부르면 -Counts 1,3,6 이 136 하나로 읽힌다. 경우마다 「수@강제LOD@URO@시작m@게임몸」 도 된다: "6@0,6@1,136@-1@1@6@1"
)
$CaseList = @($Counts | ForEach-Object { "$_" })  # [int[]] 변수에 「30@0」 을 넣으면 형 변환 오류 — 새 변수
if ($CountList) { $CaseList = @($CountList.Split(",")) }

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\Perf\$Label"
$CsvDir = Join-Path $Root "Saved\Profiling\CSV"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Map = "/Game/Grimoire/Maps/$Map"
$C = "/Game/Grimoire/Creatures/BlackDog"
# 이름, 메시, 애님, 나나이트 허용
# Q361(2026-12-02): 견줌 몸 셋(A 옛 SK_BlackDog_walk · B · B0 Q307High · C Q307Tripo)은 지웠다 — 이제 게임 몸 하나(리깅 품질 세트, 게임 걷기 트롯 150).
#   예전 q307 측정값과는 몸 · 애님이 달라 견줄 수 없다(docs/dev/perf-measure.md)
$Variants = @(
	@("A", "$C/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_set.SK_BlackDog_set", "$C/Rig/SK_BlackDog_set/SkeletalMeshes/SK_BlackDog_settrot.SK_BlackDog_settrot", 1)
)
if ($Mesh) { $Variants = @(,@($(if ($Name) { $Name } else { "X" }), $Mesh, $Anim, 1)) }

$Others = Get-Process UnrealEditor, UnrealEditor-Cmd -ErrorAction SilentlyContinue
if ($Others) { Write-Output "[경고] 다른 언리얼 프로세스 $($Others.Count)개가 돌고 있다 — 숫자가 흔들린다" }

$Log = Join-Path $OutDir "render.log"
Remove-Item $Log, (Join-Path $OutDir "csv-*.csv") -ErrorAction SilentlyContinue
$Cmds = @("t.MaxFPS 0", "r.VSync 0", "r.GPUCsvStatsEnabled 1", "GrimSuperCheat 1", "Grim.Perf.Goto -15000 -6000 0 -8 4")
# 예열: 경우마다 한 마리씩 세워 셰이더 · 나나이트 스트리밍을 한 번 거친다
$T = 8
foreach ($V in $Variants) { $Cmds += "Grim.Perf.Crowd $($V[1]) $($V[2]) 3 $T $($V[3])"; $T += 4 }
$T = [Math]::Max($T, $StartDelay)
$Cases = @(,@("base-0", $Variants[0], 0))
foreach ($V in $Variants) { foreach ($N in $CaseList) { $Cases += ,@("$($V[0])-$($N -replace '@', '-')", $V, $N) } }
foreach ($Case in $Cases) {
	$V = $Case[1]
	$P = "$($Case[2])".Split("@")   # 수 · 강제 LOD(-1 자동) · URO(0/1) · 시작 m — Grim.Perf.Crowd 뒤 인자
	$Lod = if ($P.Count -gt 1) { $P[1] } else { "-1" }
	$Uro = if ($P.Count -gt 2) { $P[2] } else { "0" }
	$StartM = if ($P.Count -gt 3) { $P[3] } else { "6" }
	$Body = if ($P.Count -gt 4) { $P[4] } else { "0" }   # 1 = 생물 RigBody 와 같게 충돌 끔 · 고정 경계
	$Cmds += "Grim.Perf.Crowd $($V[1]) $($V[2]) $($P[0]) $T $($V[3]) $Uro $StartM $Lod $Body"
	$S = $T + $Settle
	$Cmds += "Grim.At $S CsvProfile Start"
	$Cmds += "Grim.Perf.Sample $($Case[0]) $SampleSeconds $S"
	$Cmds += "Grim.At $($S + $SampleSeconds + 0.5) CsvProfile Stop"
	$T = $S + $SampleSeconds + 2
}
$Cmds += "Grim.At $T Grim.Perf.Sample done 0.5"
$StartTime = Get-Date
Write-Output "[Q307 측정] $($Cases.Count) 경우, 약 $($T + 30) 초 + 시작"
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
Select-String -Path $Log -Pattern "\[Crowd\]|GrimPerf\|name=" -Encoding UTF8 | ForEach-Object { $_.Line -replace "^.*?(\[Crowd\]|GrimPerf\|)", '$1' }
Write-Output "결과 $OutDir (CSV $($Csvs.Count)/$($Cases.Count))"
