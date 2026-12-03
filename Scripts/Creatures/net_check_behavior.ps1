# 종 행동 2인 확인(헤드리스, docs/qa/creatures.md QA-CRE-057): 리슨 서버 + 클라이언트를 -game -nullrhi 로 띄워
# 맨드레이크 비명(플레이어 기절 · 둘레 생물 기절) · 세이렌 노래(두 플레이어 혼란 — 클라이언트 쪽 태그 · 먹먹함 · 같은 비틀거림 씨드 · 흔들려 움직임) · 울음 복제를 본다.
#
#   powershell -File Scripts\Creatures\net_check_behavior.ps1     # 결과: Saved\NetCheckBehavior\server.log · client.log 요약 + 판정
#
# 시간표(서버 시작 기준 초 — 클라이언트는 15~65초 동안 1초마다 덤프):
#   18 정오 → 20 맨드레이크(호스트 앞 1.5 m) · 27.6 재칼로프(2.5 m — 겁 많아 일찍 놓으면 달아난다) → 26 덤프 ① → 28 맨드레이크 깨움(비명) → 29 덤프 ② →
#   35 세이렌(5 m) → 40 덤프 ③ → 42 세이렌 노래(3초) → 45.6 덤프 ④(혼란 중) → 47 덤프 ⑤ → 52 울음 → 55 덤프 ⑥
param(
	[int]$Port = 17791,
	[int]$RunSeconds = 70,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox"
)

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$OutDir = Join-Path $Root "Saved\NetCheckBehavior"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$ServerLog = Join-Path $OutDir "server.log"
$ClientLog = Join-Path $OutDir "client.log"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$Common = @("-game", "-nullrhi", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-windowed", "-ResX=320", "-ResY=240")

$ServerCmds = @(
	"Grim.Creature.Time 0.5 18",
	"Grim.Creature.Spawn Mandrake 1 20 150",
	"Grim.Creature.Spawn Jackalope 1 27.6 250",
	"Grim.Creature.Dump 26",
	"Grim.Creature.Act Wake Mandrake 28",
	"Grim.Creature.Dump 29",
	"Grim.Creature.Kill 33 Mandrake",
	"Grim.Creature.Kill 33 Jackalope",
	"Grim.Creature.Spawn Siren 1 35 500",
	"Grim.Creature.Dump 40",
	"Grim.Creature.Act Sing Siren 42",
	"Grim.Creature.Dump 45.6",
	"Grim.Creature.Dump 47",
	"Grim.Creature.Act Cry Siren 52",
	"Grim.Creature.Dump 55"
) -join ","
# 클라이언트의 Grim.At 시계는 접속 시점에 따라 서버와 몇 초씩 어긋난다 — 1초마다 덤프해 기절 · 이끌림 순간을 놓치지 않는다
$ClientCmds = @(15..65 | ForEach-Object { "Grim.Creature.Dump $_" }) -join ","

# 다른 세션이 같은 포트를 쓰면 클라이언트가 그쪽 서버에 붙는다(NetChecksumMismatch) — 빈 포트로 옮긴다
while (Get-NetUDPEndpoint -LocalPort $Port -ErrorAction SilentlyContinue) { $Port++ }
"[종 행동 2인] 포트 $Port"

. "$PSScriptRoot\..\QA\unreal_gate.ps1"
Enter-UnrealGate -Map $Map
try {
	Remove-Item $ServerLog, $ClientLog -ErrorAction SilentlyContinue
	$Server = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "$Map`?listen", "-port=$Port", "-abslog=`"$ServerLog`"", "-ExecCmds=`"$ServerCmds`"") + $Common)
	Start-Sleep -Seconds 12
	$Client = Start-Process -FilePath $Exe -PassThru -ArgumentList (@("`"$Project`"", "127.0.0.1:$Port", "-abslog=`"$ClientLog`"", "-ExecCmds=`"$ClientCmds`"") + $Common)
	Write-Output "[종 행동 2인] 서버 PID $($Server.Id) · 클라이언트 PID $($Client.Id), 약 $($RunSeconds + 12) 초"
	Start-Sleep -Seconds $RunSeconds
} finally { Exit-UnrealGate $Client, $Server }

foreach ($Log in @($ServerLog, $ClientLog)) {
	"===== $(Split-Path -Leaf $Log)"
	Select-String -Path $Log -Pattern "LogGrimCreatures: (Display|Warning|Error)|Welcomed by server" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
}

# 판정: 서버 · 클라이언트 로그에 있어야 할 줄
$S = Get-Content -Raw -Encoding UTF8 $ServerLog
$C = Get-Content -Raw -Encoding UTF8 $ClientLog
$Fail = 0
$Checks = @(
	@("서버: 비명이 호스트를 기절", $S, "비명 Mandrake .* 플레이어 [1-9]"),
	@("서버: 비명이 둘레 생물을 기절", $S, "비명 Mandrake .* 생물 [1-9]"),
	@("서버: 클라이언트가 이 서버에 들어옴", $S, "Join succeeded"),
	@("서버: 노래 끝에 두 플레이어 혼란", $S, "노래 끝 Siren .* 걸림 2"),
	@("서버: 호스트 기절 태그", $S, "\[Server\] player .* local=1 stunned=1"),
	@("클라이언트: 생물 상태 복제(튀어나옴 · 노래)", $C, "ai seed=\d+ state=(Emerging|Sing)"),
	@("클라이언트: 내 플레이어 혼란 태그 · 먹먹함", $C, "\[Client\] player .* local=1 stunned=\d+ confused=1 confseed=\d+ muffled=1"),
	@("클라이언트: 혼란 시작(비틀거림 씨드)", $C, "혼란 시작 .* 씨드=\d+"),
	@("클라이언트: 울음 받음", $C, "울음 받음 Siren")
)
foreach ($Check in $Checks) {
	if ($Check[1] -match $Check[2]) { "[OK]   $($Check[0])" } else { "[FAIL] $($Check[0])"; $Fail++ }
}
# 비틀거림 씨드: 클라이언트가 계산에 쓴 씨드가 서버가 그 클라이언트에게 건 씨드와 같아야 한다(같은 흔들림)
$ClientSeed = [regex]::Match($C, "혼란 시작 \S+ 씨드=(\d+)")
$ServerSeeds = @([regex]::Matches($S, "소리 GrimCreatureConfuseEffect → \S+ [\d.]+초(?: \(젖음\))? 씨드=(\d+)") | ForEach-Object { $_.Groups[1].Value })
if ($ClientSeed.Success -and ($ServerSeeds -contains $ClientSeed.Groups[1].Value)) { "[OK]   비틀거림 씨드 같음 $($ClientSeed.Groups[1].Value) (서버 $($ServerSeeds -join ' · '))" }
else { "[FAIL] 비틀거림 씨드 — 클라이언트 $($ClientSeed.Groups[1].Value) · 서버 $($ServerSeeds -join ' · ')"; $Fail++ }
# 혼란 동안 클라이언트 플레이어가 비틀거려 움직였나 — 입력 없이 가만히 서 있던 플레이어.
# 비틀거림은 작은 원을 그리며 휘청여(주기 1.2초) 혼란 중 두 순간의 차이는 작을 수 있다 → 노래 전(덤프 ③)과 혼란이 끝난 뒤(덤프 ⑥)를 견주고,
# 서버가 본 끝 자리가 클라이언트가 예측한 끝 자리와 같은지(서버 권위 = 예측, 되돌림 없음) 본다.
$Moves = [regex]::Matches($S, "\[Server\] player (\S+) local=0 stunned=\d+ confused=\d+ confseed=\d+ muffled=\d+ pos=\((-?\d+),(-?\d+)\)")
$Mine = [regex]::Matches($C, "\[Client\] player (\S+) local=1 stunned=\d+ confused=(\d+) confseed=\d+ muffled=\d+ pos=\((-?\d+),(-?\d+)\)")
if ($Moves.Count -ge 6 -and $Mine.Count -ge 1) {
	$First = $Moves[2]; $Last = $Moves[5]
	$Dx = [double]$Last.Groups[2].Value - [double]$First.Groups[2].Value; $Dy = [double]$Last.Groups[3].Value - [double]$First.Groups[3].Value
	$Dist = [math]::Round([math]::Sqrt($Dx * $Dx + $Dy * $Dy))
	"클라이언트 플레이어 위치(서버가 봄): $($First.Groups[2].Value),$($First.Groups[3].Value) → $($Last.Groups[2].Value),$($Last.Groups[3].Value) ($Dist cm)"
	$Path = @($Mine | Where-Object { $_.Groups[2].Value -eq "1" } | ForEach-Object { "$($_.Groups[3].Value),$($_.Groups[4].Value)" })
	"클라이언트가 본 혼란 중 자기 자리(1초마다): $($Path -join ' → ')"
	if ($Dist -lt 30) { "[FAIL] 혼란 중 비틀거림으로 움직이지 않음"; $Fail++ } else { "[OK]   혼란 중 비틀거려 움직임" }
	$End = $Mine[$Mine.Count - 1]
	$Ex = [double]$End.Groups[3].Value - [double]$Last.Groups[2].Value; $Ey = [double]$End.Groups[4].Value - [double]$Last.Groups[3].Value
	$Gap = [math]::Round([math]::Sqrt($Ex * $Ex + $Ey * $Ey))
	if ($Gap -le 10) { "[OK]   서버가 본 끝 자리 = 클라이언트 예측($Gap cm 차이)" } else { "[FAIL] 서버 · 클라이언트 끝 자리가 $Gap cm 다름"; $Fail++ }
}
else { "[FAIL] 덤프의 클라이언트 위치가 모자람(서버 $($Moves.Count) · 클라이언트 $($Mine.Count))"; $Fail++ }
# 서버 이동 보정(클라이언트가 예측한 자리를 서버가 되돌림) 수 — 비틀거림 입력이 소유 기기에서 나오니 거의 없어야 한다
$Corrections = ([regex]::Matches($C, "ClientAdjustPosition|ClientVeryShortAdjustPosition")).Count
"참고: 클라이언트 로그의 이동 보정 줄 $Corrections"
"NETCHECK_RESULT fail=$Fail"
