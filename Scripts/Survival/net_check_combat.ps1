# 공용 전투 상태 2인 확인(Q338 · Q339, 헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 L_M1_Sandbox 에 띄운다.
# ① 클라이언트가 싸운 셈(grim.Survival.Fight) → 양쪽 덤프 Fight=1(복제 태그) → 잠 거부(「방금 싸웠다」) → 조용히 10초 + 「끝」 두 번 → Fight=0 · 서버 Rest=1.50 → 잠 됨
# ② 한밤중 검은 개(SpawnNearClient — 샌드박스에선 두 사람이 붙어 있어 호스트를 먼저 문다) → 물린 사람 전투 시작(상대 있는 피해) → 그 사람 잠 거부 「가까이에 검은 개(n m)」,
#    다른 사람 화면에도 그 사람 Fight=1. 물리지 않은 사람은 적이 15 m 안이라 예전 규칙(HostileNearby)으로 못 잔다.
#
#   powershell -File Scripts\Survival\net_check_combat.ps1      # 끝 줄 COMBATCHECK_RESULT fail=0
#
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터 — 서버는 클라이언트가 맵을 읽기 전에 둘로 세므로, 판정은 같은 차례 비교가 아니라 로그 벽시계로 한다.
#   서버: 2 자정 · 30 검은 개(클라이언트 앞 3 m) · 8 · 22 · 36 덤프 · 37 호스트 잠 시도
#   클라이언트: 4 싸움 · 6 덤프 · 7 잠 시도(거부) · 22 덤프(끝) · 23 잠(됨) · 25 깨기 · 36 덤프 · 37 잠 시도(거부 — 검은 개)
param(
	[int]$Port = 17797,
	[int]$RunSeconds = 150,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[switch]$SkipRun
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckCombat"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}
$ServerCmds = Join-Schedule @(
	"2 Grim.Creature.Time 0.0",
	"8 grim.Survival.At 0 Dump",
	"22 grim.Survival.At 0 Dump",
	"30 Grim.Taming.SpawnNearClient BlackDog 300",
	"36 grim.Survival.At 0 Dump",
	"37 grim.Survival.Sleep"
)
$ClientCmds = Join-Schedule @(
	"4 grim.Survival.Fight",
	"6 grim.Survival.At 0 Dump",
	"7 grim.Survival.Sleep",
	"22 grim.Survival.At 0 Dump",
	"23 grim.Survival.Sleep",
	"25 grim.Survival.Wake",
	"36 grim.Survival.At 0 Dump",
	"37 grim.Survival.Sleep",
	"40 grim.Survival.At 0 Dump"
)

if (-not $SkipRun) {
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
		while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
		"[전투 상태 2인] 포트 $Port"
		$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
		Start-Sleep -Seconds 12
		$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
		"[전투 상태 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id)"
		$Deadline = (Get-Date).AddSeconds($RunSeconds)
		while ((Get-Date) -lt $Deadline) {
			Start-Sleep -Seconds 5
			$C = @(Select-String -Path $ClientLog -Encoding UTF8 -Pattern "\[SurvivalDump Client\]" -ErrorAction SilentlyContinue).Count
			if ($C -ge 8) { Start-Sleep -Seconds 2; break }
		}
	} finally { Exit-UnrealGate $Client, $Server }
}

$Fail = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail) {
	if ($Ok) { "PASS  $Name  $Detail" } else { "FAIL  $Name  $Detail"; $script:Fail++ }
}
function Get-Stamp([string]$Line) {
	if ($Line -match '^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]') {
		return (Get-Date -Year $Matches[1] -Month $Matches[2] -Day $Matches[3] -Hour $Matches[4] -Minute $Matches[5] -Second $Matches[6] -Millisecond $Matches[7])
	}
	return $null
}
function Lines([string]$Path, [string]$Pattern) { @(Select-String -Path $Path -Encoding UTF8 -Pattern $Pattern | ForEach-Object { $_.Line }) }

"===== 서버"
Lines $ServerLog "전투 (시작|끝)|잠 거부|잠듦|일어남|SpawnNearClient|SurvivalDump Server" | ForEach-Object { "  " + ($_ -replace '^\[[^\]]*\]\[[^\]]*\]', '' -replace 'time=.* Fight=', 'Fight=' -replace ' Move=.*', '') }
"===== 클라이언트"
Lines $ClientLog "잠 요청 결과|SurvivalDump Client" | ForEach-Object { "  " + ($_ -replace '^\[[^\]]*\]\[[^\]]*\]', '' -replace 'time=.* Fight=', 'Fight=' -replace ' Move=.*', '') }

$Dog = @(Lines $ServerLog "\] Taming.SpawnNearClient BlackDog 앞")
$DogTime = if ($Dog.Count -ge 1) { Get-Stamp $Dog[0] } else { [datetime]::MaxValue }
$Starts = @(Lines $ServerLog "\[Server\] 전투 시작: GrimPlayerState")
$Ends = @(Lines $ServerLog "\[Server\] 전투 끝: GrimPlayerState")
$ClientFightBefore = @(Lines $ClientLog "\[SurvivalDump Client\].* Fight=1" | Where-Object { (Get-Stamp $_) -lt $DogTime })
$ClientDumpsBefore = @(Lines $ClientLog "\[SurvivalDump Client\]" | Where-Object { (Get-Stamp $_) -lt $DogTime })

Check "① 싸움 → 서버 전투 시작(플레이어)" ($Starts.Count -ge 1) "$($Starts.Count)"
Check "① 클라이언트에도 Fight=1(복제 태그)" ($ClientFightBefore.Count -ge 1) "$($ClientFightBefore.Count) 줄"
Check "① 전투 중 잠 거부 — 까닭 「방금 싸웠다」" ((Lines $ServerLog "잠 거부 — 전투 중: 방금 싸웠다").Count -ge 1 -and (Lines $ClientLog "잠 요청 결과: EGrimSleepResult::InCombat").Count -ge 1) ""
Check "① 조용히 10초 뒤 전투 끝" ($Ends.Count -ge 1) "$(if ($Ends.Count) { $Ends[0] -replace '^\[[^\]]*\]\[[^\]]*\]', '' })"
$EndTime = if ($Ends.Count -ge 1) { Get-Stamp $Ends[0] } else { [datetime]::MaxValue }
$RestAfter = @(Lines $ServerLog "\[SurvivalDump Server\].* Fight=0 Rest=1\.50" | Where-Object { (Get-Stamp $_) -gt $EndTime -and (Get-Stamp $_) -lt $DogTime })
Check "① 끝난 뒤 서버 덤프 Rest=1.50(전투 뒤 회복)" ($RestAfter.Count -ge 1) "$($RestAfter.Count) 줄"
$ClientZero = @(Lines $ClientLog "\[SurvivalDump Client\].* Fight=0" | Where-Object { (Get-Stamp $_) -gt $EndTime -and (Get-Stamp $_) -lt $DogTime })
Check "① 끝난 뒤 클라이언트도 Fight=0" ($ClientZero.Count -ge 2) "$($ClientZero.Count) 줄(두 플레이어)"
$Slept = @(Lines $ServerLog "잠듦" | Where-Object { (Get-Stamp $_) -gt $EndTime -and (Get-Stamp $_) -lt $DogTime })
Check "① 전투가 끝나면 잔다" ($Slept.Count -ge 1) ""
$DogStarts = @($Starts | Where-Object { (Get-Stamp $_) -gt $DogTime -and $_ -match "상대 GrimCreature" })
Check "② 검은 개에 물림 → 전투 시작(상대 있는 피해)" ($DogStarts.Count -ge 1) "$(if ($DogStarts.Count) { $DogStarts[0] -replace '^\[[^\]]*\]\[[^\]]*\]', '' })"
$DogRefuse = @(Lines $ServerLog "잠 거부 — 전투 중: 가까이에 검은 개" | Where-Object { (Get-Stamp $_) -gt $DogTime })
Check "② 잠 거부 — 까닭 「가까이에 검은 개(n m)」" ($DogRefuse.Count -ge 1) "$(if ($DogRefuse.Count) { $DogRefuse[0] -replace '^.*전투 중: ', '' })"
$ClientDog = @(Lines $ClientLog "\[SurvivalDump Client\].* Fight=1" | Where-Object { (Get-Stamp $_) -gt $DogTime })
Check "② 클라이언트 화면에도 물린 사람 Fight=1" ($ClientDog.Count -ge 1) "$($ClientDog.Count) 줄"

"COMBATCHECK_RESULT fail=$Fail"
