# 마탑 근처 사과나무 2인 확인(Q282 — docs/qa/meadow.md QA-MDW-074): L_OpenBeta 에 리슨 서버 + 클라이언트(-nullrhi)로 들어가
# 맵에 놓인 D33 사과나무(attach_apple_trees.py 가 바꾼 반응 소품 여덟 — 기본은 N1 이 든 D33_AppleTree, -PropId 로 종류를 바꿈)를 호스트가 10 m 밖에서 바람으로 친다(그 종류 모두).
# 사과가 땅에 떨어지고(공격 채집) · 친 호스트가 10초 먼저(클라이언트는 나무 곁에 있어도 그동안 못 줍는다) · 그 뒤 클라이언트가 저절로 줍고 ·
# 게임 3일 뒤 열매가 다시 달리고 · 안 주운 것은 게임 하루 뒤 양쪽에서 사라지는지 본다. 시간표는 두 플레이어가 모인 때부터(Grim.Taming.AfterJoin).
#
#   powershell -File Scripts\Dressing\net_check_apple.ps1      # 결과: Saved\NetCheckApple\server.log · client.log 요약 + NETCHECK_RESULT fail=0
#
#   3   서버: 호스트를 N1 사과나무 10 m 앞으로, 4 클라이언트를 줄기 1.2 m 앞으로
#   6   서버: 바람 0.6(벤투스 끝 세기)을 D33_AppleTree 에 — 시전자 = 호스트   기대: 서버 「보상 Apple … 먼저」, 클라이언트 덤프 D33 alt=1 · 땅에 사과
#   7~16 클라이언트는 곁에 있어도 못 줍는다(호스트 우선 10초) → 16 넘어 「저절로 줍기: <클라이언트 폰> ← Apple|Wood」 — 18 · 20 줄기 반대쪽 · 옆으로 옮겨 더 줍는다
#   24  서버: 게임 3일 뒤(Grim.Meadow Respawn 3.01) → D33 「다시 났다」, 26 클라이언트 덤프에 빈 나무 없음(처음 모습)
#   27  서버: 호스트 앞 20 m 에 사과 하나(아무도 안 줍는다) → 29 게임 하루 뒤 사라짐 검사 → 31 클라이언트 마지막 덤프에 사과 · 나무 픽업 0
param(
	[int]$Port = 17797,
	# 칠 나무 종류(표 행) — D33_AppleTree(N1 · F2 · SF1) · D33_AppleTree2(S1 · F1 · SF2) · D33_AppleTree3(N2 · F3). 맵 순서로 첫째 나무
	[string]$PropId = "D33_AppleTree",
	[int]$Nth = 0,
	[int]$RunSeconds = 110,
	[string]$Map = "/Game/Grimoire/Maps/L_OpenBeta"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckApple"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

$ServerCmds = (Join-Schedule @(
	"3 Grim.Meadow Go $PropId $Nth 1000 Host",
	"4 Grim.Meadow Go $PropId $Nth 120 Client",
	"5 Grim.Meadow Dump",
	"6 Grim.Meadow Hit Element.Wind 0.6 0 $PropId",
	"8 Grim.Items.Dump",
	"18 Grim.Meadow Go $PropId $Nth -120 Client",
	"20 Grim.Meadow Go $PropId $Nth 250 Client",
	"24 Grim.Meadow Respawn 3.01",
	"25 Grim.Meadow Dump",
	"27 Grim.Items.SpawnOwned Apple 1 Far Host",
	"29 Grim.Items.ExpireNow 1.01"
))
$ClientCmds = Join-Schedule @(
	"9 Grim.Meadow Dump",
	"9.5 Grim.Items.Dump",
	"14 Grim.Items.Dump",
	"23 Grim.Items.Dump",
	"26 Grim.Meadow Dump",
	"28 Grim.Items.Dump",
	"31 Grim.Items.Dump"
)

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-GrimPlayerId=AppleHost", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 12
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-GrimPlayerId=AppleClient", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)

	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "D33_AppleTree|AppleTree|Apple|저절로 줍기|ExpireNow|사라졌다|Grim.Meadow Go|Welcomed by server|Error: " |
		Where-Object { $_.Line -notmatch "Metadata set|Command Line" } | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

function Get-LogTime([string]$Line) {
	if ($Line -match '^\[(\d{4})\.(\d{2})\.(\d{2})-(\d{2})\.(\d{2})\.(\d{2}):(\d{3})\]') {
		return [datetime]::new([int]$Matches[1], [int]$Matches[2], [int]$Matches[3], [int]$Matches[4], [int]$Matches[5], [int]$Matches[6], [int]$Matches[7])
	}
	return $null
}
function Get-Frame([string]$Line) { if ($Line -match '^\[[^\]]*\]\[\s*(\d+)\]') { return $Matches[1] }; return $null }

$Checks = @(
	@($ServerLog, "Grim.Meadow Hit Element.Wind 0.60 → [1-9]", "서버: 맵의 사과나무($PropId)에 바람이 닿았다"),
	@($ServerLog, "\($PropId\): 보상 Apple", "서버: 사과가 땅에 떨어졌다(공격 채집)"),
	@($ServerLog, "\($PropId\): 보상 .*먼저", "서버: 친 호스트가 먼저(우선권 키)"),
	@($ClientLog, "\[Client\] MeadowDump prop .* $PropId .*alt=1", "클라이언트: 열매 빠진 나무(복제)"),
	@($ClientLog, "\[ItemsDump Client\] pickup .* Apple×", "클라이언트: 땅의 사과가 보인다"),
	@($ServerLog, "저절로 줍기: .* ← (Apple|Wood)", "서버: 우선권 뒤 클라이언트가 떨어진 것을 저절로 주웠다"),
	@($ClientLog, "\[ItemsDump Client\].*items=\[.*(Apple|Wood)×", "클라이언트: 가방에 사과 또는 나뭇가지"),
	@($ServerLog, "\($PropId\): 게임 .* 일 — 다시 났다", "서버: 게임 3일 뒤 열매가 다시(Q153)"),
	@($ServerLog, "Apple × \d+\): 게임 .* 일 — 아무도 안 주워 사라졌다", "서버: 안 주운 사과가 게임 하루 뒤 사라졌다(Q284)")
)
$Fail = 0
foreach ($C in $Checks) {
	if ($C.Count -gt 3 -and $C[3] -eq "Last") {
		$Kind = ($C[1] -split '\.\*')[0] + ".*D33_AppleTree "
		$LastLine = Select-String -Path $C[0] -Pattern $Kind | Select-Object -Last 1
		$Hit = $LastLine -and ($LastLine.Line -match $C[1])
	} else {
		$Hit = Select-String -Path $C[0] -Pattern $C[1] -Quiet
	}
	if ($Hit) { "PASS  $($C[2])" } else { "FAIL  $($C[2])   ($($C[1]))"; $Fail++ }
}

# 우선권 10초: 떨어진 때(보상 로그) → 클라이언트가 처음 주운 때
$DropLine = Select-String -Path $ServerLog -Pattern "\($PropId\): 보상 " | Select-Object -First 1
$PickLine = Select-String -Path $ServerLog -Pattern "저절로 줍기: .* ← (Apple|Wood)" | Select-Object -First 1
$Gap = if ($DropLine -and $PickLine) { ((Get-LogTime $PickLine.Line) - (Get-LogTime $DropLine.Line)).TotalSeconds } else { -1 }
if ($Gap -ge 9.5) { "PASS  서버: 곁의 클라이언트도 호스트 우선 10초가 지나서야 주웠다($([math]::Round($Gap, 1))초)" } else { "FAIL  서버: 우선권 10초 전에 주웠거나 못 주웠다($Gap 초)"; $Fail++ }

# 다시 나기 복제: 덤프는 처음 상태가 아닌 소품만 적는다 — 클라이언트 마지막 MeadowDump(같은 프레임 줄들)에 D33_AppleTree 줄이 없으면 열매 달린 처음 모습
$MSum = Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump 합계" | Select-Object -Last 1
$Spent = if ($MSum) { $Frame = Get-Frame $MSum.Line; @(Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump prop .* $PropId " | Where-Object { (Get-Frame $_.Line) -eq $Frame }).Count } else { -1 }
if ($Spent -eq 0 -and (Select-String -Path $ClientLog -Pattern "\[Client\] MeadowDump prop .* $PropId .*alt=1" -Quiet)) { "PASS  클라이언트: 3일 뒤 열매 달린 처음 모습(마지막 덤프에 빈 나무 없음)" } else { "FAIL  클라이언트: 3일 뒤에도 빈 나무($Spent)"; $Fail++ }
# 사라짐 복제: 클라이언트 마지막 덤프(같은 프레임 줄들)에 사과 · 나무 픽업이 없다
$Sum = Select-String -Path $ClientLog -Pattern "\[ItemsDump Client\] 땅의 픽업 합계" | Select-Object -Last 1
$Left = if ($Sum) { $Frame = Get-Frame $Sum.Line; @(Select-String -Path $ClientLog -Pattern "\[ItemsDump Client\] pickup .* (Apple|Wood)×" | Where-Object { (Get-Frame $_.Line) -eq $Frame }).Count } else { -1 }
if ($Left -eq 0) { "PASS  클라이언트: 마지막 덤프에 사과 · 나무 픽업 0(사라짐 복제)" } else { "FAIL  클라이언트: 마지막 덤프의 사과 · 나무 픽업 $Left"; $Fail++ }
"$PropId $Nth 번째 — 맵의 사과나무 수: " + ((Select-String -Path $ServerLog -Pattern "MeadowDump 합계" | Select-Object -First 1).Line -replace ".*(D33_AppleTree[^)]*).*", '$1')
"NETCHECK_RESULT fail=$Fail"
