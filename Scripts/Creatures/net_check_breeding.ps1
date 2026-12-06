# 번식장 2인 복제 확인(헤드리스, 갈래 B — docs/systems/creatures 「번식」). 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄우고 디버그 콘솔 명령으로
# 서버가 클라이언트 곁에 거점 · 번식장 · 켈피 암수(충성도 60)를 놓고 → 클라이언트가 조건을 본다(충성도 40 이면 막히는 까닭) → 클라이언트가 「넣기」 길(ServerStart)로 넣고 →
# 시간을 당겨 새끼가 클라이언트 보관함으로 → 풀어놓기. 서버가 본 번식장 · 그 클라이언트 보관함의 새끼(Grim.Breed.Dump Remote)와
# 클라이언트가 본 것(Local)이 같은 차례끼리 같아야 하고, 풀어놓은 새끼의 몸 색(세계 생물)도 두 쪽이 같아야 한다.
#
#   powershell -File Scripts\Creatures\net_check_breeding.ps1       # 결과: Saved\NetCheckBreeding\server.log · client.log 요약 + 비교, NETCHECK_RESULT fail=0
#
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터 센다:
#   2 거점 · 번식장 · 부모(클라이언트 몫) → 5 클라이언트 판정①(넣을 수 있다) → 8 충성도 40 → 11 판정②(충성도 까닭) → 14 충성도 60 → 17 클라이언트 넣기(RPC) →
#   20 600초 당기기 → 23 덤프①(번식 중 · 남은 600초 안팎) → 26 1200초 당기기(새끼 → 클라이언트 보관함) → 30 덤프②(보관함 새끼) →
#   33 풀어놓기(보관함 → 상자 → 세계) → 38 덤프③(세계의 새끼 몸 색).
param(
	[int]$Port = 17796,
	[int]$RunSeconds = 50,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckBreeding"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

# 참가자의 「모인 때」 시계는 서버보다 1초 남짓 늦게 센다(12-07 측정 1.1초) — 서버가 값을 바꾸는 때와 클라이언트가 보는 때 사이를 6초씩 둔다.
$ServerCmds = Join-Schedule @(
	"2 Grim.Breed.Stage Client Kelpie 60 0",
	"8 Grim.Breed.Loyalty 40 Kelpie",
	"14 Grim.Breed.Loyalty 60 Kelpie",
	"20 Grim.Breed.Skip 600",
	"23 Grim.Breed.Dump Remote",
	"26 Grim.Breed.Skip 1200",
	"30 Grim.Breed.Dump Remote",
	"33 Grim.Breed.Release Client",
	"38 Grim.Breed.Dump Remote"
)
$ClientCmds = Join-Schedule @(
	"5 Grim.Breed.Check",
	"11 Grim.Breed.Check",
	"17 Grim.Breed.Start",
	"23 Grim.Breed.Dump Local",
	"30 Grim.Breed.Dump Local",
	"38 Grim.Breed.Dump Local"
)

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
# 2인 점검은 언리얼 둘 — 사용자 문턱대로 12 GB 를 기다린다(올리기만 하고 낮추지 않는다).
Enter-UnrealGate -Map $Map -MinFreeGb 12
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	$Waited = 0
	while ($Waited -lt 240 -and -not ((Test-Path $ServerLog) -and (Select-String -Path $ServerLog -Pattern 'Bringing World' -Quiet))) { Start-Sleep -Seconds 1; $Waited++ }
	Start-Sleep -Seconds 2
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
	$Waited = 0
	while ($Waited -lt 240 -and -not ((Test-Path $ClientLog) -and (Select-String -Path $ClientLog -Pattern 'Welcomed by server' -Quiet))) { Start-Sleep -Seconds 1; $Waited++ }
	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Encoding UTF8 -Pattern "번식|새끼|Breed|breed|LogNet: Join|Welcomed by server|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

# 덤프 덩어리: "BreedDump <Remote|Local>" 줄마다 새로 시작하고, 덩어리 안의 breed* 줄(역할 접두 · remain 뺌)을 모아 정렬한다.
function Get-Blocks([string]$Path, [string]$Which) {
	# 빈 ArrayList 는 거짓이고 「$x -ne $null」 은 모음을 거르는 식이라 — 덩어리 안인지는 따로 든 불로 본다.
	$Blocks = New-Object System.Collections.ArrayList
	$Current = New-Object System.Collections.ArrayList
	$InBlock = $false
	foreach ($Line in (Get-Content -Encoding UTF8 $Path)) {
		if ($Line -match '\[(Server|Client)\] BreedDump (Remote|Local)') {
			if ($InBlock) { [void]$Blocks.Add(@($Current | Sort-Object)) }
			$Current = New-Object System.Collections.ArrayList
			$InBlock = ($Matches[2] -eq $Which)
		}
		elseif ($InBlock -and $Line -match '\[(Server|Client)\] (breed(pen|child|world) .*)$') {
			[void]$Current.Add($Matches[2])
		}
	}
	if ($InBlock) { [void]$Blocks.Add(@($Current | Sort-Object)) }
	return ,$Blocks
}
function Get-Remain([string[]]$Block) { foreach ($L in $Block) { if ($L -match '^breedpen .*remain=(\d+)') { return [int]$Matches[1] } }; return -1 }

$Fail = 0
$S = Get-Blocks $ServerLog "Remote"
$C = Get-Blocks $ClientLog "Local"
"===== 덤프 비교 — 서버(Remote $($S.Count)) · 클라이언트(Local $($C.Count))"
if ($S.Count -ne 3 -or $C.Count -ne 3) { $Fail++; "덤프 수가 3 이 아님" }
for ($i = 0; $i -lt [Math]::Min($S.Count, $C.Count); $i++) {
	# 남은 시간은 복제 지연만큼 다를 수 있어 따로 본다(3초 안).
	$SR = Get-Remain $S[$i]; $CR = Get-Remain $C[$i]
	$SN = @($S[$i] | ForEach-Object { $_ -replace ' remain=\d+', '' })
	$CN = @($C[$i] | ForEach-Object { $_ -replace ' remain=\d+', '' })
	$Diff = Compare-Object -ReferenceObject $SN -DifferenceObject $CN
	if ($Diff -or [Math]::Abs($SR - $CR) -gt 3) {
		$Fail++
		"덤프 $($i + 1): 다름(남은 시간 서버 $SR · 클라이언트 $CR)"
		$Diff | ForEach-Object { "  $($_.SideIndicator) $($_.InputObject)" }
	}
	else { "덤프 $($i + 1): 같음 — $($SN -join ' | ')" }
}

# 단계마다 있어야 할 것(클라이언트 쪽)
function Test-Block([int]$i, [string]$Pattern, [string]$What) {
	$Text = if ($i -lt $C.Count) { $C[$i] -join "`n" } else { "" }
	if ($Text -notmatch $Pattern) { $script:Fail++; "클라이언트 덤프 $($i + 1): $What 없음" } else { "클라이언트 덤프 $($i + 1): $What 맞음" }
}
Test-Block 0 'breedpen state=1 species=Kelpie' "번식 중(state=1)"
if ($C.Count -ge 1) { $R = Get-Remain $C[0]; if ($R -lt 590 -or $R -gt 610) { $Fail++; "덤프 1: 남은 시간 $R (기대 600 안팎)" } }
Test-Block 1 'breedpen state=0 .*children=1' "빈 번식장 · 새끼 1"
Test-Block 1 'breedchild Kelpie .*gen=1 ' "보관함의 1세대 새끼"
Test-Block 2 'breedworld Kelpie ' "풀어놓은 새끼(세계)"
# 세계의 새끼 몸 색 = 보관함에 있던 기록의 색(다시 굴리지 않음)
if ($C.Count -ge 3) {
	$Child = @($C[1] | Where-Object { $_ -match '^breedchild' })[0]
	$World = @($C[2] | Where-Object { $_ -match '^breedworld' })[0]
	# 색은 영역마다 빈칸으로 이어진다 — 줄 끝까지 견준다.
	$ChildColors = if ($Child -match 'seed=(\d+) .* colors=(.+)$') { "$($Matches[1]) $($Matches[2])" } else { "" }
	$WorldColors = if ($World -match 'seed=(\d+) .* colors=(.+)$') { "$($Matches[1]) $($Matches[2])" } else { "" }
	if (-not $ChildColors -or $ChildColors -ne $WorldColors) { $Fail++; "풀어놓은 새끼 색이 기록과 다름: 「$ChildColors」 · 「$WorldColors」" } else { "풀어놓은 새끼 색 = 기록 색: $ChildColors" }
}

$ClientText = Get-Content -Encoding UTF8 -Raw $ClientLog
$ServerText = Get-Content -Encoding UTF8 -Raw $ServerLog
$Checks = @(Select-String -InputObject $ClientText -AllMatches -Pattern '\[Client\] BreedCheck [^\r\n]*').Matches | ForEach-Object { $_.Value }
"판정: $($Checks -join ' / ')"
if ($Checks.Count -lt 2 -or $Checks[0] -notmatch '넣을 수 있다' -or $Checks[1] -notmatch '충성도가 모자란다') { $Fail++; "클라이언트 판정이 기대(넣을 수 있다 → 충성도 까닭)와 다름" }
foreach ($Want in @("BreedStart 요청: 번식장 있음 · 주문 있음 · 후보 2 · 한 쌍 있음")) { if ($ClientText -notmatch [regex]::Escape($Want)) { $Fail++; "클라이언트 로그에 없음: $Want" } }
foreach ($Want in @("번식 시작 Kelpie", "새끼 남 Kelpie", "주인의 생물 보관함", "BreedRelease Client: 결과 0")) { if ($ServerText -notmatch [regex]::Escape($Want)) { $Fail++; "서버 로그에 없음: $Want" } }
"NETCHECK_RESULT fail=$Fail"
