# M3 생물 2인 복제 확인(헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄우고, 디버그 콘솔 명령으로
# 서버에서 생물을 놓고(콘솔 · 서식 구역) · 약하게 · 죽이고 · 밤에 검은 개가 재칼로프를 사냥하게 한 뒤, 양쪽 덤프가 같은지 본다.
#
#   powershell -File Scripts\Creatures\net_check_creatures.ps1        # 결과: Saved\NetCheckCreatures\server.log · client.log 의 요약 + 덤프 비교
#
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터 센다 — 예전에는 프로세스 시작부터 세어 「클라이언트 = 서버 − 12초」로 맞췄는데,
# 클라이언트가 그보다 빨리 들어오면 클라이언트 덤프가 서버 피해보다 먼저 찍혀 덤프②가 달랐다(2026-12-01 조용한 PC, BUG-007 계열):
#   3 정오 → 5 재칼로프 3 · 6 켈피 1 · 7 재칼로프 서식 구역(상한 4) → 15 덤프 ① → 19 재칼로프 피해 22(약해짐) → 22 덤프 ② →
#   25 재칼로프 모두 죽임(전리품 · 퀘스트 이벤트) → 28 덤프 ③ · 29 개체군 → 35 자정 → 37 검은 개 1 · 재칼로프 2(사냥) → 60 덤프 ④ →
#   65 검은 개 죽임 → 68 덤프 ⑤ · 69 개체군. 클라이언트 덤프는 서버보다 0.5초 뒤(복제가 닿을 틈).
# 덤프 줄(seed · 종 · 성별 · 크기 · 색 · 체력 · 죽음 · 숨음 · 죽인 이 · 전리품)이 같은 차례끼리 서버 · 클라이언트에서 같아야 한다. AI 상태 줄은 판단 주기 차이로 다를 수 있어 비교에서 뺀다.
param(
	[int]$Port = 17781,
	[int]$RunSeconds = 110,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[string]$LogCmds = ""
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckCreatures"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @()
if ($LogCmds) { $Common += "-LogCmds=`"$LogCmds`"" }
$Common += @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
# 기계가 바쁘면 클라이언트 접속 · 첫 맵 로드가 기본 접속 시간 제한을 넘는다 — 넉넉히(net_check_storage.ps1 과 같다).
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

# 「t 명령」 → 두 플레이어가 모이고 t 초 뒤(명령 안의 지연 인자는 0 으로 둔다)
function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

$ServerCmds = Join-Schedule @(
	"3 Grim.Creature.Time 0.5 0",
	"5 Grim.Creature.Spawn Jackalope 3 0 2000",
	"6 Grim.Creature.Spawn Kelpie 1 0 1800",
	"7 Grim.Creature.Habitat Jackalope 4 0 3500 600",
	"15 Grim.Creature.Dump",
	"19 Grim.Creature.Damage 22 0 Jackalope",
	"22 Grim.Creature.Dump",
	"25 Grim.Creature.Kill 0 Jackalope",
	"28 Grim.Creature.Dump",
	"29 Grim.Creature.Eco",
	"35 Grim.Creature.Time 0.0 0",
	"37 Grim.Creature.Spawn BlackDog 1 0 1500",
	"37 Grim.Creature.Spawn Jackalope 2 0 1900",
	"60 Grim.Creature.Dump",
	"65 Grim.Creature.Kill 0 BlackDog",
	"68 Grim.Creature.Dump",
	"69 Grim.Creature.Eco"
)
$ClientCmds = Join-Schedule @(
	"15.5 Grim.Creature.Dump",
	"22.5 Grim.Creature.Dump",
	"28.5 Grim.Creature.Dump",
	"60.5 Grim.Creature.Dump",
	"68.5 Grim.Creature.Dump"
)

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 12
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "LogGrimCreatures: (Display|Warning|Error)|LogNet: Join|Welcomed by server|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

# 덤프 비교: "Dump 생물" 줄마다 덩어리를 새로 시작하고, 덩어리 안의 seed= 줄(역할 접두 뺌)을 모은다.
function Get-DumpBlocks([string]$Path) {
	# 빈 배열은 PowerShell 에서 거짓이라 덩어리 시작 여부를 따로 든다.
	$Blocks = New-Object System.Collections.ArrayList
	$Current = $null
	$InBlock = $false
	foreach ($Line in (Get-Content -Encoding UTF8 $Path)) {
		if ($Line -match 'LogGrimCreatures: Display: \[(Server|Client)\] Dump ') {
			if ($InBlock) { [void]$Blocks.Add($Current) }
			$Current = New-Object System.Collections.ArrayList
			$InBlock = $true
		}
		elseif ($InBlock -and $Line -match 'LogGrimCreatures: Display: \[(Server|Client)\] (seed=.*)$') {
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
"NETCHECK_RESULT fail=$Fail"
