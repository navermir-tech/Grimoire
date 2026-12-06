# 사냥꾼 무게 재기(QA-HUN-005, P3) — 언리얼 둘(헤드리스 리슨 서버 + 참가자 1)로 줄인 판. 문지기를 거친다.
# 4인 판(참가자 셋 = 언리얼 넷)은 이 PC 에서 사용자 허락 없이 돌리지 않는다(언리얼은 둘까지).
#
#   powershell -File Scripts\Factions\perf_hunters.ps1               # 끝에 PERF_HUNTERS 표
#
# L_OpenBeta 에서 생물 40(재칼로프 무리) 옆에 사냥꾼을 6 → 12 → 18 로 늘리며(추적자 · 도살자 · 대장을 고르게) 모두 호스트와 싸우게 하고,
# 구간마다 서버 월드 틱(Grim.Perf.Sample) · 연결별 대역폭과 복제 객체(Grim.Perf.Net)를 잰다. 호스트는 GrimSuperCheat 1(쓰러지지 않게).
# 예산(docs/systems/performance): 리슨 호스트 서버 몫 게임 스레드 4 ms(4인) · 플레이어 1인 서버 → 클라이언트 평균 15 · 전투 최대 40 kB/s · 복제 액터 300.
param(
	[int]$Port = 17821,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta",
	[int]$ClientStart = 15
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$OutDir = Join-Path $Root "Saved\Perf\hunters"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "net-server.log"
$ClientLog = Join-Path $OutDir "net-client.log"
$Exe = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Project = Join-Path $Root "Grimoire.uproject"
$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-forcelogflush", "-windowed", "-ResX=320", "-ResY=240")

# 구간: 이름, 재기 시작(서버 초), 그 10 초 전에 할 일
$Phases = @(
	@("h-creatures40", 70, "Grim.Go Jackalope;Grim.Spawn Jackalope 40 15"),
	@("h-hunters6", 105, "Grim.Hunters.Spawn Tracker 25 2;Grim.Hunters.Spawn Butcher 20 2;Grim.Hunters.Spawn Officer 25 2;Grim.Hunters.Engage"),
	@("h-hunters12", 140, "Grim.Hunters.Spawn Tracker 25 2;Grim.Hunters.Spawn Butcher 20 2;Grim.Hunters.Spawn Officer 25 2;Grim.Hunters.Engage"),
	@("h-hunters18", 175, "Grim.Hunters.Spawn Tracker 25 2;Grim.Hunters.Spawn Butcher 20 2;Grim.Hunters.Spawn Officer 25 2;Grim.Hunters.Engage"))
$ServerCmds = @("t.MaxFPS 60", "GrimSuperCheat 1", "Grim.Creature.Time 0.45 5")
$ClientCmds = @("t.MaxFPS 60")
foreach ($P in $Phases) {
	foreach ($Pre in ($P[2] -split ";")) { $ServerCmds += "Grim.At $($P[1] - 10) $Pre" }
	$ServerCmds += "Grim.At $($P[1] - 1) Grim.Hunters.Dump"
	$ServerCmds += "Grim.Perf.Net $($P[0]) 20 $($P[1])"
	$ServerCmds += "Grim.Perf.Sample server-$($P[0]) 20 $($P[1])"
	$ClientCmds += "Grim.Perf.Net $($P[0]) 20 $($P[1] - $ClientStart)"
}
$End = $Phases[-1][1] + 25
$ServerCmds += "Grim.Perf.Sample done 0.5 $End"

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$($ServerCmds -join ",")`"", "-GrimPlayerId=PerfHost") + $Common)
	Start-Sleep -Seconds $ClientStart
	$Client = Start-Process -FilePath $Exe -PassThru -WindowStyle Hidden -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$($ClientCmds -join ",")`"", "-GrimPlayerId=PerfGuest") + $Common)
	$Until = (Get-Date).AddSeconds($End + 300)
	while (-not $Server.HasExited -and (Get-Date) -lt $Until) {
		if ((Test-Path $ServerLog) -and (Select-String -Path $ServerLog -Pattern "GrimPerf|name=done" -SimpleMatch -Quiet)) { Start-Sleep -Seconds 3; break }
		Start-Sleep -Seconds 2
	}
} finally { Exit-UnrealGate $Client, $Server }

function Get-Field([string]$Line, [string]$Key) { if ($Line -match "\|$Key=([^|]+)") { $Matches[1] } else { "" } }
"PERF_HUNTERS (언리얼 둘 — 리슨 호스트 + 참가자 1)"
"| 구간 | 사냥꾼(서버) | 서버 월드 틱 ms | 서버 프레임 ms | 서버 → 참가자 kB/s | 참가자 → 서버 kB/s | 복제 객체(활성) |"
"|---|---|---|---|---|---|---|"
foreach ($P in $Phases) {
	$Name = $P[0]
	$Sample = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "GrimPerf|name=server-$Name|" -SimpleMatch -ErrorAction SilentlyContinue | Select-Object -Last 1
	$NetS = Select-String -Encoding UTF8 -Path $ServerLog -Pattern "GrimPerfNet|name=$Name|" -SimpleMatch -ErrorAction SilentlyContinue | Select-Object -Last 1
	$NetC = Select-String -Encoding UTF8 -Path $ClientLog -Pattern "GrimPerfNet|name=$Name|" -SimpleMatch -ErrorAction SilentlyContinue | Select-Object -Last 1
	# 그 구간 바로 앞 덤프의 사냥꾼 수
	$Dumps = @(Select-String -Encoding UTF8 -Path $ServerLog -Pattern "\[HunterDump\] Server count=(\d+)" -ErrorAction SilentlyContinue)
	$Index = [array]::IndexOf(@($Phases | ForEach-Object { $_[0] }), $Name)
	$Count = if ($Dumps.Count -gt $Index) { $Dumps[$Index].Matches[0].Groups[1].Value } else { "?" }
	$S = if ($Sample) { $Sample.Line } else { "" }; $N = if ($NetS) { $NetS.Line } else { "" }; $C = if ($NetC) { $NetC.Line } else { "" }
	"| $Name | $Count | $(Get-Field $S 'world_ms') | $(Get-Field $S 'frame_ms') | $(Get-Field $N 'out_kBps') | $(Get-Field $N 'in_kBps') | $(Get-Field $N 'net_objects')($(Get-Field $N 'net_active')) |"
}
"로그: $ServerLog · $ClientLog"
