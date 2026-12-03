# 출혈 · 붕대 · 쿠라 2인 확인(Q295 · Q296, 헤드리스): 리슨 서버 + 클라이언트를 -game -nullrhi 로 L_M1_Sandbox 에 띄운다.
# 상처는 서버가 내고(콘솔 grim.Survival.Bleed — 생물 공격 길은 자동화 Grimoire.Survival.Bleeding.Wounds), 상처 수는 소유 클라이언트만 알고
# 다른 사람은 태그(Status.Bleeding)만 본다. 호스트가 클라이언트에게 쿠라를 걸면 클라이언트의 출혈 · 감기가 낫고 HP 가 15 찬다.
# 붕대는 피가 날 때만 감기고(HP 그대로) 피가 안 나면 아이템이 그대로 남는다.
#
#   powershell -File Scripts\Survival\net_check_bleeding.ps1      # 끝 줄 BLEEDCHECK_RESULT fail=0
#
# 시간표(초)는 두 플레이어가 모인 때(Grim.Taming.AfterJoin 2 …)부터:
#   서버: 1 호스트 상처 2 · 2 서고지기(둘을 모으는 자리) · 3 둘 다 곁으로 · 4 · 4.5 서클 올림(→ 3) · 5 가방 비우고 쿠라 책 · 5.5 읽기
#         6 덤프 · 8 쿠라 → 클라이언트 · 10 덤프 · 12 가방 비우고 붕대 2 · 12.5 감기(상처 2 멎음) · 13 또 감기(피 안 남 — 그대로) · 16 덤프
#   클라이언트: 1 상처 1 · 1.2 감기 걸기 · 1.4 HP 50 · 6 · 10 덤프 · 14 가방 비우고 붕대 1 · 14.5 감기(피 안 남 — 그대로) · 16 덤프
param(
	[int]$Port = 17829,
	[int]$RunSeconds = 150,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[switch]$SkipRun
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckBleeding"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")
$Common += "-ini:Engine:[/Script/OnlineSubsystemUtils.IpNetDriver]:InitialConnectTimeout=240,[/Script/OnlineSubsystemUtils.IpNetDriver]:ConnectionTimeout=240"

function Join-Schedule([string[]]$Items) {
	($Items | ForEach-Object { $Parts = $_ -split ' ', 2; "Grim.Taming.AfterJoin 2 $($Parts[0]) $($Parts[1])" }) -join ","
}
$ServerItems = @(
	"1 grim.Survival.Bleed 2",
	"2 Grim.Quest.Run SpawnNpc Librarian 300",
	"3 Grim.Quest.Run Teleport Librarian 150",
	"4 Grim.Magic.CircleUp 1",
	"4.5 Grim.Magic.CircleUp 1",
	"5 Grim.Items.Clear",
	"5.2 Grim.Items.Give Skillbook_Cure 1",
	"5.5 Grim.Items.Use 0",
	"6 grim.Survival.Dump",
	"8 Grim.Magic.Cast Cure OtherPlayer",
	"10 grim.Survival.Dump",
	"12 Grim.Items.Clear",
	"12.2 Grim.Items.Give Bandage 2",
	"12.5 Grim.Items.Use 0",
	"13 Grim.Items.Use 0",
	"16 grim.Survival.Dump",
	"16.5 Grim.Items.Dump"
)
$ClientItems = @(
	"1 grim.Survival.Bleed 1",
	"1.2 grim.Survival.Sick 1",
	"1.4 grim.Survival.Health 50",
	"6 grim.Survival.Dump",
	"10 grim.Survival.Dump",
	"14 Grim.Items.Clear",
	"14.2 Grim.Items.Give Bandage 1",
	"14.5 Grim.Items.Use 0",
	"16 grim.Survival.Dump",
	"16.5 Grim.Items.Dump",
	"18 grim.Survival.Dump"
)
$ServerCmds = Join-Schedule $ServerItems
$ClientCmds = Join-Schedule $ClientItems

if (-not $SkipRun) {
	. "$PSScriptRoot\..\QA\unreal_gate.ps1"
	Enter-UnrealGate -Map $Map
	try {
		Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
		while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
		"[출혈 2인] 포트 $Port"
		$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
		Start-Sleep -Seconds 12
		$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
		"[출혈 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id)"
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
function Lines([string]$Path, [string]$Pattern) { @(Select-String -Path $Path -Encoding UTF8 -Pattern $Pattern | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }) }
function Short([string]$Line) { $Line -replace 'time=.* HP=', 'HP=' -replace ' Hunger=.* Wounds=', ' Wounds=' -replace ' Walk=.* tags=', ' tags=' }
# 덤프 묶음: 한 번 덤프하면 플레이어마다 한 줄 — 같은 초에 찍힌 줄끼리
function DumpGroups([string]$Path, [string]$Side) {
	$Groups = [ordered]@{}
	Select-String -Path $Path -Encoding UTF8 -Pattern "\[SurvivalDump $Side\]" | ForEach-Object {
		$Key = if ($_.Line -match '^\[([^\]]*)\]') { $Matches[1].Substring(0, [Math]::Min(19, $Matches[1].Length)) } else { "?" }
		if (-not $Groups.Contains($Key)) { $Groups[$Key] = @() }
		$Groups[$Key] += ($_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '')
	}
	@($Groups.Values)
}

"===== 서버"
Lines $ServerLog "출혈|감았다|Cura 아군|Cast Cura|SurvivalDump Server|ReadSkillbook|배웠|서클" | ForEach-Object { "  " + (Short $_) }
"===== 클라이언트"
Lines $ClientLog "SurvivalDump Client|ItemsDump|가방" | ForEach-Object { "  " + (Short $_) }

$SDumps = DumpGroups $ServerLog "Server"
$CDumps = DumpGroups $ClientLog "Client"
$S1 = if ($SDumps.Count -ge 1) { @($SDumps[0]) } else { @() }
$S2 = if ($SDumps.Count -ge 2) { @($SDumps[1]) } else { @() }
$S3 = if ($SDumps.Count -ge 3) { @($SDumps[2]) } else { @() }
$C1 = if ($CDumps.Count -ge 1) { @($CDumps[0]) } else { @() }
$C2 = if ($CDumps.Count -ge 2) { @($CDumps[1]) } else { @() }
$C3 = if ($CDumps.Count -ge 3) { @($CDumps[2]) } else { @() }

Check "서버 덤프 ①: 호스트 상처 2 · 클라이언트 상처 1(서버 권위)" ((@($S1 | Where-Object { $_ -match "Wounds=2 " }).Count -eq 1) -and (@($S1 | Where-Object { $_ -match "Wounds=1 " -and $_ -match "Status\.Sick\.Cold" }).Count -eq 1)) "$($S1.Count) 줄"
Check "클라이언트 덤프 ①: 자기 상처 1(소유 — GE 복제) · 호스트는 태그만(상처 수 0)" ((@($C1 | Where-Object { $_ -match "Wounds=1 " -and $_ -match "Status\.Bleeding" }).Count -eq 1) -and (@($C1 | Where-Object { $_ -match "Wounds=0 " -and $_ -match "Status\.Bleeding" }).Count -eq 1)) "$($C1.Count) 줄"
$Cura = @(Lines $ServerLog "\[Server\] DA_Spell_Cure 아군 → .* HP ([\d.]+) → ([\d.]+)")
$CuraOk = $Cura.Count -ge 1 -and $Cura[0] -match "HP ([\d.]+) → ([\d.]+)" -and [Math]::Abs(([double]$Matches[2] - [double]$Matches[1]) - 15) -lt 0.6
Check "쿠라: 서버가 클라이언트 HP +15" $CuraOk "$(if ($Cura.Count) { $Cura[0] })"
Check "서버 덤프 ②: 클라이언트 상처 0 · 감기 나음, 호스트 상처 2 그대로" ((@($S2 | Where-Object { $_ -match "Wounds=0 " -and $_ -notmatch "Status\.(Bleeding|Sick)" }).Count -eq 1) -and (@($S2 | Where-Object { $_ -match "Wounds=2 " }).Count -eq 1)) "$($S2.Count) 줄"
Check "클라이언트 덤프 ②: 자기 출혈 · 감기 없음, 호스트 출혈 태그는 보임" ((@($C2 | Where-Object { $_ -notmatch "Status\.(Bleeding|Sick)" }).Count -eq 1) -and (@($C2 | Where-Object { $_ -match "Status\.Bleeding" }).Count -eq 1)) "$($C2.Count) 줄"
$Bandaged = @(Lines $ServerLog "\[Server\] .* Bandage 을\(를\) 감았다: 상처 (\d+) 멎음")
Check "붕대: 호스트 상처 2 멎음 — 한 번만(두 번째는 피가 안 나 안 감음)" ($Bandaged.Count -eq 1 -and $Bandaged[0] -match "상처 2 멎음") "$($Bandaged -join ' / ')"
Check "서버 덤프 ③: 둘 다 상처 0 · 출혈 태그 없음" ((@($S3 | Where-Object { $_ -match "Wounds=0 " -and $_ -notmatch "Status\.Bleeding" }).Count -eq 2)) "$($S3.Count) 줄"
Check "클라이언트 덤프 ③: 아무도 출혈 태그 없음(태그 복제)" ($C3.Count -ge 2 -and (@($C3 | Where-Object { $_ -match "Status\.Bleeding" }).Count -eq 0)) "$($C3.Count) 줄"
$Bags = @(Lines $ServerLog "\[ItemsDump Server\] .* items=\[")
$LastBags = @($Bags | Select-Object -Last 2)
Check "가방(서버): 호스트 붕대 2 − 1 = 1, 클라이언트 붕대 1 그대로(피가 안 나 안 감음)" ((@($LastBags | Where-Object { $_ -match "Bandage×1 " }).Count -eq 2)) "$(($LastBags | ForEach-Object { $_ -replace '^.*items=', 'items=' -replace ' Health=.*', '' }) -join ' / ')"

"BLEEDCHECK_RESULT fail=$Fail"
