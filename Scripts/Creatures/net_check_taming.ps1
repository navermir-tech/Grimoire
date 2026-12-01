# M3 갈래 T 길들이기 · 탑승 2인 복제 확인(헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄우고 디버그 콘솔 명령으로
# 클라이언트가 재칼로프를 마법으로 약하게 만들고 → 파크툼으로 길들이고 → 따라오게 하고, 켈피를 파크툼 아쿠아로 길들여 이름 짓고 → 타고 → 탄 채 시전 → 내리기 → 기다리기.
# 양쪽 Grim.Taming.Dump 의 tame 줄(주인 · 충성도 · 이름 · 명령 · 탄 사람 · State.Mounted · 붙음 · 까닭)이 같은 차례끼리 같아야 한다.
#
#   powershell -File Scripts\Creatures\net_check_taming.ps1        # 결과: Saved\NetCheckTaming\server.log · client.log 의 요약 + 덤프 비교
#
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터 센다 — 예전에는 프로세스 시작부터 세어 「클라이언트 시계 = 서버 − 10초」로 맞췄는데,
# 기계가 바빠 클라이언트 접속이 늦으면 클라이언트 시전이 서버의 「앞에 두기」보다 5 ~ 8초 늦어 재칼로프가 30 m 달아난 뒤 파크툼이 빗나갔다(2026-12-01):
#   12 재칼로프 · 13 서클 3 · 파크툼 배우기 · 15 클라이언트를 재칼로프 4m 앞으로 → 16 플라미스(약하게 — 불붙어 더 약해짐) · 19 파크툼(0.6초 겨눔) · 19.4 다시 5m 앞으로 · 19.5 그 재칼로프를 3초 제자리에(`Grim.Taming.Hold` — 불붙어 달아나는 재칼로프를 클라이언트 시전이 접속 시각 차 0.5 ~ 0.8초 + 겨눔 0.6초 + 비행 사이에 놓쳐 빗나가던 경주를 없앤다) → 23 덤프① → 24 걷기(따라오기) → 31 덤프② →
#   33 클라이언트 7m 뒤(보이는 자리)에 켈피 — 재칼로프를 쫓아 맵 가장자리 쪽을 보고 있으므로 뒤가 안쪽이고, 켈피를 겨눠 탄 채 안쪽으로 달린다(앞으로 달리면 가장자리에서 떨어져 탄 채 시전이 땅 밑 157 m 에서 나가 서버가 조준을 거부했다) → 35 파크툼 아쿠아 → 39 덤프③ → 41 이름 → 43 타기 → 45 타고 1.5초 달리기 · 49 표적 재칼로프(클라이언트 앞) → 51 탄 채 플라미스 → 54 덤프④ →
#   56 내리기 → 59 덤프⑤ · 61 먹이 사건 → 63 기다리기 → 66 덤프⑥.
param(
	[int]$Port = 17783,
	[int]$RunSeconds = 115,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[string]$LogCmds = "",
	# 양쪽 명령줄에 더할 인자 — 예: "-dpcvars=Grim.Taming.CastAimSeconds=0,Grim.Magic.SyncAimView=0"(홱 돌아 바로 쏘기 · 예전 동작)
	[string]$ExtraArgs = ""
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckTaming"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue

$Common = @()
if ($LogCmds) { $Common += "-LogCmds=`"$LogCmds`"" }
$Common += @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
if ($ExtraArgs) { $Common += $ExtraArgs.Split(" ", [StringSplitOptions]::RemoveEmptyEntries) }
# 기계가 바쁘면 클라이언트 접속 · 첫 맵 로드가 기본 접속 시간 제한을 넘는다 — 넉넉히(net_check_storage.ps1 과 같다).
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

# 「t 명령」 → 두 플레이어가 모이고 t 초 뒤(명령 안의 지연 인자는 빼거나 0 으로 둔다)
function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

$ServerCmds = "Grim.Taming.ForceRoll 0,Grim.Creature.Time 0.5 0," + (Join-Schedule @(
	"12 Grim.Creature.Spawn Jackalope 1 0 900",
	"13 Grim.Taming.Grant 3",
	"15 Grim.Taming.Place Jackalope 400",
	"19.4 Grim.Taming.Place Jackalope 500",
	"19.5 Grim.Taming.Hold Jackalope 3",
	"21 Grim.Creature.Dump",
	"23 Grim.Taming.Dump",
	"31 Grim.Taming.Dump",
	"33 Grim.Taming.SpawnNearClient Kelpie -700",
	"39 Grim.Taming.Dump",
	"49 Grim.Taming.SpawnNearClient Jackalope 700",
	"54 Grim.Taming.Dump",
	"59 Grim.Taming.Dump",
	"61 Grim.Taming.Loyalty Fed 1 Kelpie",
	"66 Grim.Taming.Dump"
))
$ClientCmds = Join-Schedule @(
	"16 Grim.Taming.Cast DA_Spell_Ember Jackalope 0",
	"19 Grim.Taming.Cast DA_Spell_Pactum Jackalope 0",
	"21 Grim.Creature.Dump",
	"23 Grim.Taming.Dump",
	"24 Grim.Taming.Move 1 0 3",
	"31 Grim.Taming.Dump",
	"35 Grim.Taming.Cast DA_Spell_Pactum_Aqua Kelpie 0",
	"39 Grim.Taming.Dump",
	"41 Grim.Taming.Act Name Kelpie Mulgyeol",
	"43 Grim.Taming.Act Mount Kelpie *",
	"45 Grim.Taming.Move 1 0.3 1.5",
	"51 Grim.Taming.Cast DA_Spell_Ember Jackalope 0",
	"54 Grim.Taming.Dump",
	"56 Grim.Taming.Act Dismount * *",
	"59 Grim.Taming.Dump",
	"63 Grim.Taming.Act Wait Kelpie *",
	"66 Grim.Taming.Dump"
)

# 다른 세션이 같은 점검을 같은 포트로 돌리면 클라이언트가 그쪽 서버(다른 바이너리)에 붙어 NetChecksumMismatch 로 끊긴다 — 빈 포트로 옮긴다
while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
"[길들이기 2인] 포트 $Port"

# 다른 세션이 같은 점검을 같은 포트로 돌리면 클라이언트가 그쪽 서버(다른 바이너리)에 붙어 NetChecksumMismatch 로 끊긴다 — 빈 포트로 옮긴다
while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
"[길들이기 2인] 포트 $Port"

$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
Start-Sleep -Seconds 12
$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

Start-Sleep -Seconds $RunSeconds
foreach ($P in @($Client, $Server)) { if (-not $P.HasExited) { Stop-Process -Id $P.Id -Force } }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Encoding UTF8 -Pattern "LogGrimTaming: (Display|Warning|Error)|LogGrimCreatures: Display: \[(Server|Client)\] (seed=|약해짐|퀘스트 이벤트)|LogGrimMagic: Display: \[(Server|Client)\] DA_Spell_\w+ 시전|LogNet: Join|Welcomed by server|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

# 덤프 비교: "TamingDump" 줄마다 덩어리를 새로 시작하고, 덩어리 안의 tame seed= 줄(역할 접두 뺌)을 모은다.
function Get-DumpBlocks([string]$Path) {
	$Blocks = New-Object System.Collections.ArrayList
	$Current = $null
	$InBlock = $false
	foreach ($Line in (Get-Content -Encoding UTF8 $Path)) {
		if ($Line -match 'LogGrimTaming: Display: \[(Server|Client)\] TamingDump ') {
			if ($InBlock) { [void]$Blocks.Add($Current) }
			$Current = New-Object System.Collections.ArrayList
			$InBlock = $true
		}
		elseif ($InBlock -and $Line -match 'LogGrimTaming: Display: \[(Server|Client)\] (tame seed=.*)$') {
			[void]$Current.Add($Matches[2])
		}
	}
	if ($InBlock) { [void]$Blocks.Add($Current) }
	return ,$Blocks
}

$ServerBlocks = Get-DumpBlocks $ServerLog
$ClientBlocks = Get-DumpBlocks $ClientLog
"===== 덤프 비교 (서버 $($ServerBlocks.Count) · 클라이언트 $($ClientBlocks.Count))"
$Fail = 0
for ($i = 0; $i -lt [Math]::Min($ServerBlocks.Count, $ClientBlocks.Count); $i++) {
	$S = @($ServerBlocks[$i])
	$C = @($ClientBlocks[$i])
	$Diff = if ($S.Count -eq 0 -or $C.Count -eq 0) { if ($S.Count -ne $C.Count) { @("빈 덤프") } else { $null } } else { Compare-Object -ReferenceObject $S -DifferenceObject $C }
	if ($Diff) {
		$Fail++
		"덤프 $($i + 1): 다름"
		$Diff | ForEach-Object { "  $($_.SideIndicator) $($_.InputObject)" }
	}
	else {
		"덤프 $($i + 1): 같음 ($(@($ServerBlocks[$i]).Count)마리)"
	}
}
if ($ServerBlocks.Count -ne $ClientBlocks.Count) { $Fail++; "덤프 수가 다름" }

# 꼭 있어야 하는 서버 줄
$ServerText = Get-Content -Encoding UTF8 -Raw $ServerLog
if ($ServerText -notmatch "Join succeeded") { $Fail++; "서버 로그에 없음: Join succeeded — 클라이언트가 이 서버에 들어오지 않았다(포트를 다른 실행이 쓰나?)" }
foreach ($Want in @("길들임 Jackalope", "길들임 Kelpie", "퀘스트 이벤트 Creature.Tamed.Small", "탔다 Kelpie", "내렸다 Kelpie")) {
	if ($ServerText -notmatch [regex]::Escape($Want)) { $Fail++; "서버 로그에 없음: $Want" }
}
$ClientText = Get-Content -Encoding UTF8 -Raw $ClientLog
foreach ($Want in @("Taming.Cast DA_Spell_Ember → Jackalope 발동=1 탄채=1", "탑승 붙임 Kelpie", "탑승 뗌 Kelpie")) {
	if ($ClientText -notmatch [regex]::Escape($Want)) { $Fail++; "클라이언트 로그에 없음: $Want" }
}
# 참고(판정에 넣지 않음): 서버가 클라이언트 조준을 거부하고 서버 조준으로 바꾼 횟수 — 「홱 돌아 바로 쏘기」 확인용
"서버 조준 바꿈 $(@(Select-String -Path $ServerLog -Encoding UTF8 -Pattern '클라이언트 조준이 어긋나').Count)"
"NETCHECK_RESULT fail=$Fail"
