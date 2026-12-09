# 각인대 2인 복제 확인(헤드리스, 갈래 E — docs/systems/enchant). 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄우고 디버그 콘솔 명령으로
# 서버가 클라이언트 앞에 각인대를 놓고 각인석 · 재료 · 마나를 준 뒤(Grim.Enchant.Stage) 「불 증폭」이 후보에 나오는 씨앗을 둔다(Grim.Enchant.Want) →
# 클라이언트가 같은 후보를 보고(Check — 복제된 장비 · 씨앗으로 계산) → 화면 단추와 같은 RPC 로 새긴다(Apply → Server_Enchant) →
# 칸이 찼으니 다시 새기면 막힌다 → 저장 → 씨앗을 흩뜨림 → 다시 읽기(Grim.Save.Load)로 인챈트 · 씨앗이 돌아온다.
# 서버가 본 그 클라이언트의 장비(Grim.Enchant.Dump Remote)와 클라이언트가 본 것(Local)이 같은 차례끼리 같아야 하고, 서버 능력치에 불 ×1.08 이 보여야 한다.
#
#   powershell -File Scripts\Enchant\net_check_enchant.ps1       # 결과: Saved\NetCheckEnchant\server.log · client.log 요약 + 비교, NETCHECK_RESULT fail=0
#
# 시간표(초, 두 플레이어가 모인 때부터 — Grim.Taming.AfterJoin 2 …):
#   2 각인대 · 각인석 5 · 재료 · 마나(클라이언트 몫) → 4 불 증폭 씨앗 → 8 덤프①(새기기 전) · 클라이언트 후보 보기 → 11 클라이언트 새기기(RPC) →
#   15 덤프②(새긴 뒤) → 17 클라이언트 다시 새기기(칸 다 참 — 막힘) → 21 저장 → 23 씨앗 흩뜨림(물 증폭 씨앗) → 26 다시 읽기 → 30 덤프③(②와 같아야).
param(
	[int]$Port = 17797,
	[int]$RunSeconds = 40,
	[string]$Slot = "EnchantCheck",
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	# 띄우지 않고 지난 로그(Saved\NetCheckEnchant)만 다시 견준다
	[switch]$ParseOnly
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckEnchant"
$SlotDir = Join-Path $Root "Saved\SaveGames\Grimoire\$Slot"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"

$Common = @("-game", "-GrimStartingSpells", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}

# 참가자의 「모인 때」 시계는 서버보다 1초 남짓 늦다 — 서버가 값을 바꾸는 때와 클라이언트가 보는 때 사이를 3초 넘게 둔다.
$ServerCmds = Join-Schedule @(
	"2 Grim.Enchant.Stage Client 5",
	"4 Grim.Enchant.Want Client Amplify.Fire",
	"8 Grim.Enchant.Dump Remote",
	"15 Grim.Enchant.Dump Remote",
	"21 Grim.Save.Now",
	"23 Grim.Enchant.Want Client Amplify.Water",
	"26 Grim.Save.Load",
	"30 Grim.Enchant.Dump Remote"
)
$ClientCmds = Join-Schedule @(
	"8 Grim.Enchant.Dump Local",
	"9 Grim.Enchant.Check",
	"11 Grim.Enchant.Apply Amplify.Fire",
	"15 Grim.Enchant.Dump Local",
	"17 Grim.Enchant.Apply 0",
	"30 Grim.Enchant.Dump Local"
)

if (-not $ParseOnly) {
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	# 2인 점검은 언리얼 둘 — 사용자 문턱대로 12 GB 를 기다린다(올리기만 하고 낮추지 않는다).
	Enter-UnrealGate -Map $Map -MinFreeGb 12
	try {
		Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
		Remove-Item -Recurse -Force $SlotDir -ErrorAction SilentlyContinue
		$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen`?SaveSlot=$Slot", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
		$Waited = 0
		while ($Waited -lt 240 -and -not ((Test-Path $ServerLog) -and (Select-String -Path $ServerLog -Pattern 'Bringing World' -Quiet))) { Start-Sleep -Seconds 1; $Waited++ }
		Start-Sleep -Seconds 2
		$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
		$Waited = 0
		while ($Waited -lt 240 -and -not ((Test-Path $ClientLog) -and (Select-String -Path $ClientLog -Pattern 'Welcomed by server' -Quiet))) { Start-Sleep -Seconds 1; $Waited++ }
		Start-Sleep -Seconds $RunSeconds
	} finally { Exit-UnrealGate $Client, $Server }
}

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Encoding UTF8 -Pattern "LogGrimEnchant|각인|LogNet: Join|Welcomed by server|Error: " | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

# 덤프 덩어리: "EnchantDump <Remote|Local>" 줄마다 새로 시작하고, 덩어리 안의 enchantgear · enchantbag 줄(역할 접두 뺌)을 모은다. enchantstat 은 서버만이라 따로.
function Get-Blocks([string]$Path, [string]$Which) {
	$Blocks = New-Object System.Collections.ArrayList
	$Current = New-Object System.Collections.ArrayList
	$InBlock = $false
	foreach ($Line in (Get-Content -Encoding UTF8 $Path)) {
		if ($Line -match '\[(Server|Client)\] EnchantDump (Remote|Local)') {
			if ($InBlock) { [void]$Blocks.Add(@($Current | Sort-Object)) }
			$Current = New-Object System.Collections.ArrayList
			$InBlock = ($Matches[2] -eq $Which)
		}
		elseif ($InBlock -and $Line -match '\[(Server|Client)\] (enchant(gear|bag) .*)$') {
			[void]$Current.Add($Matches[2])
		}
	}
	if ($InBlock) { [void]$Blocks.Add(@($Current | Sort-Object)) }
	return ,$Blocks
}

$Fail = 0
$S = Get-Blocks $ServerLog "Remote"
$C = Get-Blocks $ClientLog "Local"
"===== 덤프 비교 — 서버(Remote $($S.Count)) · 클라이언트(Local $($C.Count))"
if ($S.Count -ne 3 -or $C.Count -ne 3) { $Fail++; "덤프 수가 3 이 아님" }
for ($i = 0; $i -lt [Math]::Min($S.Count, $C.Count); $i++) {
	$Diff = Compare-Object -ReferenceObject @($S[$i]) -DifferenceObject @($C[$i])
	if ($Diff -or $S[$i].Count -eq 0) {
		$Fail++
		"덤프 $($i + 1): 다름"
		$Diff | ForEach-Object { "  $($_.SideIndicator) $($_.InputObject)" }
	}
	else { "덤프 $($i + 1): 같음 — $($S[$i] -join ' | ')" }
}

function Test-Block([int]$i, [string]$Pattern, [string]$What) {
	$Text = if ($i -lt $C.Count) { $C[$i] -join "`n" } else { "" }
	if ($Text -notmatch $Pattern) { $script:Fail++; "클라이언트 덤프 $($i + 1): $What 없음" } else { "클라이언트 덤프 $($i + 1): $What 맞음" }
}
Test-Block 0 'enchantgear slot=Wand item=Wand_Basic enchants=-' "새기기 전 빈 완드"
Test-Block 0 'enchantbag seed=-?\d+ stone=5' "각인석 5"
Test-Block 1 'enchantgear slot=Wand item=Wand_Basic enchants=Amplify\.Fire:1' "완드에 불 증폭 Ⅰ"
Test-Block 1 'enchantbag seed=-?\d+ stone=4' "각인석 4(하나 냄)"
Test-Block 2 'enchantgear slot=Wand item=Wand_Basic enchants=Amplify\.Fire:1' "다시 읽은 뒤에도 불 증폭 Ⅰ"
if ($C.Count -ge 3) {
	$Seed2 = @($C[1] | Where-Object { $_ -match '^enchantbag' })[0]
	$Seed3 = @($C[2] | Where-Object { $_ -match '^enchantbag' })[0]
	if ($Seed2 -ne $Seed3) { $Fail++; "다시 읽은 뒤 씨앗 · 각인석이 저장 때와 다름: 「$Seed2」 · 「$Seed3」" } else { "다시 읽은 뒤 씨앗 · 각인석 = 저장 때: $Seed3" }
}

$ClientText = Get-Content -Encoding UTF8 -Raw $ClientLog
$ServerText = Get-Content -Encoding UTF8 -Raw $ServerLog
# 클라이언트가 본 후보 = 서버가 굴린 후보(같은 씨앗 · 같은 장비)
$Want = if ($ServerText -match 'EnchantWant Client Amplify\.Fire: 씨앗 (-?\d+) → ([^\r\n]+)') { "$($Matches[1]) $($Matches[2])" } else { "" }
$Seen = if ($ClientText -match 'enchantcheck slot=Wand item=Wand_Basic seed=(-?\d+) block=[^\r\n]*? candidates=([^\r\n]+)') { "$($Matches[1]) $($Matches[2])" } else { "" }
if (-not $Want -or $Want -ne $Seen) { $Fail++; "후보가 다름: 서버 「$Want」 · 클라이언트 「$Seen」" } else { "후보 같음(씨앗 후보): $Seen" }
if ($Seen -notmatch 'Amplify\.Fire:1') { $Fail++; "클라이언트 후보에 불 증폭 Ⅰ 없음" }
foreach ($Want in @("EnchantApply 요청: 후보", "각인대: 「불 증폭 Ⅰ」을(를) 새겼다 (됨)", "각인대: 인챈트 칸이 다 찼다 (막힘)")) { if ($ClientText -notmatch [regex]::Escape($Want)) { $Fail++; "클라이언트 로그에 없음: $Want" } }
foreach ($Want in @("EnchantStage Client: 각인대", "Amplify.Fire:1(덤 0) — 각인석 1 · 마나 30", "Fire.Power=8", "fireScale=1.080")) { if ($ServerText -notmatch [regex]::Escape($Want)) { $Fail++; "서버 로그에 없음: $Want" } }
"NETCHECK_RESULT fail=$Fail"
