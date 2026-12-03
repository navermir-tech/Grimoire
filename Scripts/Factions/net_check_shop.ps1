# 서고지기 상점 2인 확인(Q317 · Q318, 헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 L_M1_Sandbox 에 띄운다.
# 서고지기(맵에 없으면 콘솔로 둔다 — 런타임에 둔 NPC 도 NpcId 가 클라이언트로 가야 한다)에게 두 사람이 같은 책을 같은 때 사고,
# 같은 물건(약초)을 같은 때 판다. 서버가 판정하고, 하루 판 수는 사람마다 따로 센다(10개까지 제값, 그 뒤 −10 %씩).
#
#   powershell -File Scripts\Factions\net_check_shop.ps1      # 끝 줄 SHOPCHECK_RESULT fail=0
#
# 약초 팔 값(표 SellSol 1)은 하루 값 내림이 잘 보이게 시험용 콘솔(Grim.Shop.SetSellSol Herb 4)로 두 프로세스에 둔다.
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터 — 판정은 같은 차례 비교가 아니라 서버 판정 줄 · 마지막 덤프로 한다.
#   서버: 2 서고지기 · 3 둘 다 곁으로 · 4 호스트 솔 100 · 약초 14 · 6 상점 창 · 8 파크툼 벤투스(60) 사기 · 9 또 사기(솔 모자람) · 10 ~ 13.3 약초 12번 팔기 · 20 덤프
#   클라이언트: 4 솔 100 · 약초 5 · 6 상점 창 · 8 같은 책 사기 · 10 ~ 11.2 약초 5번 팔기 · 12 그 책 팔기(안 삼) · 20 · 22 덤프
param(
	[int]$Port = 17809,
	[int]$RunSeconds = 150,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[switch]$SkipRun
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckShop"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}
$Book = "Skillbook_Pactum_Ventus"
$ServerItems = @(
	"2 Grim.Quest.Run SpawnNpc Librarian 300",
	"3 Grim.Quest.Run Teleport Librarian 150",
	"4 Grim.Items.Give Solidus 100",
	"4.2 Grim.Items.Give Herb 14",
	"6 Grim.Quest.Run Service Librarian Shop",
	"8 Grim.Quest.Run Service Librarian Buy:$Book",
	"9 Grim.Quest.Run Service Librarian Buy:$Book"
)
for ($i = 0; $i -lt 12; $i++) { $ServerItems += ("{0:0.0} Grim.Quest.Run Service Librarian Sell:Herb" -f (10 + 0.3 * $i)) }
$ServerItems += "20 Grim.Shop.Dump"
$ClientItems = @(
	"4 Grim.Items.Give Solidus 100",
	"4.2 Grim.Items.Give Herb 5",
	"6 Grim.Quest.Run Service Librarian Shop",
	"8 Grim.Quest.Run Service Librarian Buy:$Book"
)
for ($i = 0; $i -lt 5; $i++) { $ClientItems += ("{0:0.0} Grim.Quest.Run Service Librarian Sell:Herb" -f (10 + 0.3 * $i)) }
$ClientItems += @("12 Grim.Quest.Run Service Librarian Sell:$Book", "20 Grim.Shop.Dump", "22 Grim.Shop.Dump")
$ServerCmds = "Grim.Shop.SetSellSol Herb 4," + (Join-Schedule $ServerItems)
$ClientCmds = "Grim.Shop.SetSellSol Herb 4," + (Join-Schedule $ClientItems)

if (-not $SkipRun) {
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
		while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
		"[상점 2인] 포트 $Port"
		$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
		Start-Sleep -Seconds 12
		$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
		"[상점 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id)"
		$Deadline = (Get-Date).AddSeconds($RunSeconds)
		while ((Get-Date) -lt $Deadline) {
			Start-Sleep -Seconds 5
			$C = @(Select-String -Path $ClientLog -Encoding UTF8 -Pattern "\[ShopDump Client\]" -ErrorAction SilentlyContinue).Count
			if ($C -ge 4) { Start-Sleep -Seconds 2; break }
		}
	} finally { Exit-UnrealGate $Client, $Server }
}

$Fail = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail) {
	if ($Ok) { "PASS  $Name  $Detail" } else { "FAIL  $Name  $Detail"; $script:Fail++ }
}
function Lines([string]$Path, [string]$Pattern) { @(Select-String -Path $Path -Encoding UTF8 -Pattern $Pattern | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }) }

"===== 서버"
Lines $ServerLog "SpawnNpc|상점:|서비스 (Shop|Buy|Sell)|ShopDump" | ForEach-Object { "  $_" }
"===== 클라이언트"
Lines $ClientLog "NPC 답|콘솔: Librarian|ShopDump" | ForEach-Object { "  $_" }

$Bought = @(Lines $ServerLog "\[Server\] 상점: .* $Book 을\(를\) 60 Solidus 에 샀다")
Check "두 사람이 같은 책을 같은 때 샀다(각자 60 솔)" ($Bought.Count -eq 2) "$($Bought.Count) 번"
Check "호스트 두 번째 사기 — 솔 모자람" (@(Lines $ServerLog "서비스 Buy:$Book → Buy.NoMoney").Count -eq 1) ""
$Sold = @(Lines $ServerLog "\[Server\] 상점: .* Herb 을\(를\) \d+ Solidus 에 팔았다")
Check "약초 17번 팔림(호스트 12 · 클라이언트 5)" ($Sold.Count -eq 17) "$($Sold.Count) 번"
Check "책은 안 산다(Sell.Refused)" (@(Lines $ServerLog "서비스 Sell:$Book → Sell.Refused").Count -eq 1) ""
$Dumps = @(Lines $ServerLog "\[ShopDump Server\]")
$HostDump = @($Dumps | Where-Object { $_ -match "sold=\{Herb:12" })
$ClientOnServer = @($Dumps | Where-Object { $_ -match "sold=\{Herb:5" })
Check "서버: 호스트 솔 100 − 60 + 47 = 87 · 약초 12 팖 · 다음 값 3" ($HostDump.Count -ge 1 -and $HostDump[-1] -match "sol=87 " -and $HostDump[-1] -match "Herb:12\(다음 3\)") "$(if ($HostDump.Count) { $HostDump[-1] -replace '^.*\] ', '' })"
Check "서버: 클라이언트 솔 100 − 60 + 20 = 60 · 약초 5 팖(따로 센다)" ($ClientOnServer.Count -ge 1 -and $ClientOnServer[-1] -match "sol=60 " -and $ClientOnServer[-1] -match "$Book`:1") "$(if ($ClientOnServer.Count) { $ClientOnServer[-1] -replace '^.*\] ', '' })"
$ClientDumps = @(Lines $ClientLog "\[ShopDump Client\].* sold=\{Herb:5")
Check "클라이언트: 자기 장부(약초 5) · 솔 60 받음(장부 RPC · 가방 복제)" ($ClientDumps.Count -ge 1 -and $ClientDumps[-1] -match "sol=60 ") "$(if ($ClientDumps.Count) { $ClientDumps[-1] -replace '^.*\] ', '' })"
Check "클라이언트가 런타임 서고지기를 찾음(NpcId 복제)" (@(Lines $ClientLog "콘솔: Librarian 에게").Count -ge 7) ""
Check "클라이언트가 상점 창 답을 받음" (@(Lines $ClientLog "NPC 답 Librarian: Shop").Count -ge 1 -and @(Lines $ClientLog "NPC 답 Librarian: Sell$").Count -eq 5) ""

"SHOPCHECK_RESULT fail=$Fail"
