# 침대 없는 부활 2인 확인(Q242, 헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 L_OpenBeta(마법탑 기숙사 침대 곁 PlayerStart TowerDorm1 ~ 8 —
# DefaultGame.ini TowerRoomTagPrefix)에 띄우고 두 사람이 번갈아 다섯 번씩 죽는다(grim.Survival.Die — 침대에서 잔 적 없음).
# 서버가 매번 처음 깬 기숙사(침대 1 ~ 4 · 5 ~ 8, RespawnGroupSize) 안에서 무작위로 고르고, 양쪽 생존 덤프의 위치가 그 자리이며 서로 같아야 한다.
# 2026-12-03 마법탑 3 단계: 로그 꼴이 「처음 깬 방 · 무리」를 더한 뒤(d833bee4)로 맞추고 「처음 깬 기숙사 안에서」 판정을 더했다.
#
#   powershell -File Scripts\Survival\net_check_respawn.ps1        # 끝 줄 RESPAWNCHECK_RESULT fail=0
#
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터: 서버(호스트) 사망 6 · 16 · 26 · 36 · 46, 클라이언트 사망 11 · 21 · 31 · 41 · 51,
# 양쪽 덤프 9 · 14 · … · 74(5초마다 — 클라이언트 시계가 맵 로드만큼 늦어 서버 덤프도 클라이언트 마지막 사망 뒤까지).
param(
	[int]$Port = 17795,
	[int]$RunSeconds = 200,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta",
	# 게임을 띄우지 않고 지난 로그만 다시 본다
	[switch]$SkipRun
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckRespawn"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
# 기계가 바쁘면 클라이언트 접속 · 첫 맵 로드가 기본 접속 시간 제한을 넘는다 — 넉넉히(net_check_taming.ps1 과 같다)
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}
$DumpTimes = 9, 14, 19, 24, 29, 34, 39, 44, 49, 54, 59, 64, 69, 74
$ServerCmds = Join-Schedule (@("6 grim.Survival.Die", "16 grim.Survival.Die", "26 grim.Survival.Die", "36 grim.Survival.Die", "46 grim.Survival.Die") + ($DumpTimes | ForEach-Object { "$_ grim.Survival.At 0 Dump" }))
$ClientCmds = Join-Schedule (@("11 grim.Survival.Die", "21 grim.Survival.Die", "31 grim.Survival.Die", "41 grim.Survival.Die", "51 grim.Survival.Die") + ($DumpTimes | ForEach-Object { "$_ grim.Survival.At 0 Dump" }))

if (-not $SkipRun) {
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
		# 다른 세션이 같은 포트로 점검을 돌리면 클라이언트가 그쪽 서버에 붙는다 — 빈 포트로 옮긴다
		while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
		"[부활 2인] 포트 $Port · 맵 $Map"
		$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
		Start-Sleep -Seconds 12
		$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
		"[부활 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id)"
		# 두 사람이 모이고 마지막 덤프(74초)가 양쪽에 남으면 일찍 끝낸다
		$Deadline = (Get-Date).AddSeconds($RunSeconds)
		while ((Get-Date) -lt $Deadline) {
			Start-Sleep -Seconds 5
			$S = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "\[SurvivalDump Server\]" -ErrorAction SilentlyContinue).Count
			$C = @(Select-String -Path $ClientLog -Encoding UTF8 -Pattern "\[SurvivalDump Client\]" -ErrorAction SilentlyContinue).Count
			if ($S -ge 28 -and $C -ge 28) { Start-Sleep -Seconds 2; break }
		}
	} finally { Exit-UnrealGate $Client, $Server }
}

$Fail = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail) {
	if ($Ok) { "PASS  $Name  $Detail" } else { "FAIL  $Name  $Detail"; $script:Fail++ }
}
function Parse-Vec([string]$Text) {
	if ($Text -match "X=([-\d.]+),? Y=([-\d.]+),? Z=([-\d.]+)") { return [double[]]@([double]$Matches[1], [double]$Matches[2], [double]$Matches[3]) }
	if ($Text -match "X=([-\d.]+),? Y=([-\d.]+)") { return [double[]]@([double]$Matches[1], [double]$Matches[2], 0) }
	return $null
}
function Dist2D($A, $B) { [Math]::Sqrt([Math]::Pow($A[0] - $B[0], 2) + [Math]::Pow($A[1] - $B[1], 2)) }

# 로그 줄 앞의 벽시계([2026.12.01-06.05.23:810]) — 서버 · 클라이언트가 같은 기계라 견줄 수 있다.
# 시간표 시계는 견주지 않는다: 서버는 클라이언트 컨트롤러가 생기면(맵 로드 전) 둘로 세어 클라이언트 시계가 맵 로드만큼(L_OpenBeta 10초쯤) 늦다.
function Get-Stamp([string]$Line) {
	if ($Line -match '^\[(\d+)\.(\d+)\.(\d+)-(\d+)\.(\d+)\.(\d+):(\d+)\]') {
		return (Get-Date -Year $Matches[1] -Month $Matches[2] -Day $Matches[3] -Hour $Matches[4] -Minute $Matches[5] -Second $Matches[6] -Millisecond $Matches[7])
	}
	return $null
}

"===== 서버 부활 자리"
$Picks = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "\[Server\] 부활 자리: (\S+) → (\S+)\(탑 방 (\d+) 무작위 — 처음 깬 방 (\d+) · 무리 (-?\d+), 후보 방 (\d+)\) at=(.*)$" | ForEach-Object {
	$G = $_.Matches[0].Groups
	[pscustomobject]@{ Time = (Get-Stamp $_.Line); Controller = $G[1].Value; Start = $G[2].Value; Room = [int]$G[3].Value; First = [int]$G[4].Value; Group = [int]$G[5].Value; Candidates = [int]$G[6].Value; At = (Parse-Vec $G[7].Value) }
})
$Firsts = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "\[Server\] 시작 자리: (\S+) → (\S+)\(탑 방 (\d+), 후보 (\d+)" | ForEach-Object { [pscustomobject]@{ Controller = $_.Matches[0].Groups[1].Value; Room = [int]$_.Matches[0].Groups[3].Value } })
$Firsts | ForEach-Object { "  처음 깬 자리 $($_.Controller) → 방 $($_.Room)" }
$Picks | ForEach-Object { "  $($_.Time.ToString('HH:mm:ss.fff')) $($_.Controller) → 방 $($_.Room) ($($_.Start), 처음 깬 방 $($_.First) · 무리 $($_.Group), 후보 $($_.Candidates))" }
$Respawns = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "부활 — 시작 지점").Count
$BedRespawns = @(Select-String -Path $ServerLog -Encoding UTF8 -Pattern "부활 — 마지막 침대").Count
Check "열 번 부활(시작 지점) · 침대 아님" ($Respawns -ge 10 -and $BedRespawns -eq 0) "시작 지점 $Respawns · 침대 $BedRespawns"
Check "열 번 모두 탑 방에서 무작위로 골랐다" ($Picks.Count -ge 10) "고름 $($Picks.Count)"
Check "후보는 기숙사 침대 여덟" ((@($Picks | Where-Object { $_.Candidates -ne 8 -or $_.Room -lt 1 -or $_.Room -gt 8 })).Count -eq 0) ""
Check "두 사람이 처음 깬 자리가 서로 다른 방" ($Firsts.Count -ge 2 -and (@($Firsts | Select-Object -ExpandProperty Room -Unique)).Count -ge 2) "$(($Firsts | ForEach-Object { $_.Room }) -join ' · ')"
Check "부활은 처음 깬 기숙사 안에서(침대 1 ~ 4 · 5 ~ 8)" ($Picks.Count -ge 10 -and (@($Picks | Where-Object { $_.First -lt 1 -or [Math]::Floor(($_.Room - 1) / 4) -ne [Math]::Floor(($_.First - 1) / 4) })).Count -eq 0) ""
$ByPlayer = $Picks | Group-Object Controller
foreach ($G in $ByPlayer) {
	$Distinct = @($G.Group | Select-Object -ExpandProperty Room -Unique)
	Check "$($G.Name): 다섯 번이 한 방에 몰리지 않는다" ($G.Count -ge 5 -and $Distinct.Count -ge 2) "방 $(($G.Group | ForEach-Object { $_.Room }) -join ' · ')"
}
Check "두 사람 모두 부활" ($ByPlayer.Count -ge 2) "$($ByPlayer.Count) 명"

# 덤프(한 번에 플레이어마다 한 줄 → 덩어리): 시각 · 이름별 위치
function Get-Dumps([string]$Path, [string]$Role) {
	$Blocks = New-Object System.Collections.ArrayList
	$Current = $null
	foreach ($Line in (Get-Content -Encoding UTF8 $Path)) {
		if ($Line -match "\[SurvivalDump $Role\] (\S+) time=.* pos=(.*) tags=") {
			$Name = $Matches[1]; $Pos = Parse-Vec $Matches[2]
			if ($null -eq $Current -or $Current.Pos.ContainsKey($Name)) { $Current = [pscustomobject]@{ Time = (Get-Stamp $Line); Pos = @{} }; [void]$Blocks.Add($Current) }
			$Current.Pos[$Name] = $Pos
		}
	}
	return ,$Blocks
}
$SDumps = Get-Dumps $ServerLog "Server"
$CDumps = Get-Dumps $ClientLog "Client"
"===== 덤프 (서버 $($SDumps.Count) · 클라이언트 $($CDumps.Count))"
# 부활마다: 그 뒤(0.3초 ~ 같은 사람의 다음 부활 전) 첫 서버 덤프와 첫 클라이언트 덤프에서 누군가 고른 방 PlayerStart 2 m 안(높이 2 m 안)에 서 있다
function Nearest($Block, $At) {
	$Best = 1e9
	foreach ($Name in $Block.Pos.Keys) { $Best = [Math]::Min($Best, (Dist2D $Block.Pos[$Name] $At) + [Math]::Max(0, [Math]::Abs($Block.Pos[$Name][2] - $At[2]) - 200)) }
	return $Best
}
$OkServer = 0; $OkClient = 0; $SrvWin = 0; $CliWin = 0
for ($i = 0; $i -lt $Picks.Count; $i++) {
	$From = $Picks[$i].Time.AddMilliseconds(300)
	$Next = $Picks | Select-Object -Skip ($i + 1) | Where-Object { $_.Controller -eq $Picks[$i].Controller } | Select-Object -First 1
	$Until = if ($Next) { $Next.Time } else { $From.AddSeconds(30) }
	$S = $SDumps | Where-Object { $_.Time -ge $From -and $_.Time -lt $Until } | Select-Object -First 1
	$C = $CDumps | Where-Object { $_.Time -ge $From -and $_.Time -lt $Until } | Select-Object -First 1
	if (-not $S -and -not $C) { continue }
	if ($S) { $SrvWin++ }
	if ($C) { $CliWin++ }
	$DS = if ($S) { Nearest $S $Picks[$i].At } else { -1 }
	$DC = if ($C) { Nearest $C $Picks[$i].At } else { -1 }
	if ($S -and $DS -le 200) { $OkServer++ }
	if ($C -and $DC -le 200) { $OkClient++ }
	"  부활 $($i + 1) 방 $($Picks[$i].Room): 서버 덤프 $(if ($S) { "$([Math]::Round($DS)) cm" } else { '없음' }) · 클라이언트 덤프 $(if ($C) { "$([Math]::Round($DC)) cm" } else { '없음' })"
}
Check "부활 뒤 서버 덤프 — 고른 방에 섰다" ($OkServer -ge 8 -and $OkServer -eq $SrvWin) "$OkServer / $SrvWin"
Check "부활 뒤 클라이언트 덤프 — 같은 방에 보인다(복제)" ($OkClient -ge 8 -and $OkClient -eq $CliWin) "$OkClient / $CliWin"
# 마지막: 양쪽 마지막 덤프에서 두 사람 위치가 같다(60 cm 안)
$LastS = $SDumps[$SDumps.Count - 1]; $LastC = $CDumps[$CDumps.Count - 1]
$Same = 0
foreach ($Name in $LastS.Pos.Keys) { if ($LastC.Pos.ContainsKey($Name) -and (Dist2D $LastS.Pos[$Name] $LastC.Pos[$Name]) -le 60) { $Same++ } }
Check "마지막 덤프 — 두 사람 위치가 양쪽에서 같다" ($Same -ge 2) "$Same 명"

"RESPAWNCHECK_RESULT fail=$Fail"
