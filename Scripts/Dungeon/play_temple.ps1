# 별빛 신전 1인 재미 판 — 사람처럼 키 · 마우스로 한 바퀴(Grim.Play.Run, 각본 Scripts/Dungeon/play/temple_solo.txt ← make_temple_play.py).
#   powershell -File Scripts\Dungeon\play_temple.ps1                 # 화면 그림 · 구간 시간 · 막힌 곳
#   powershell -File Scripts\Dungeon\play_temple.ps1 -Video          # + 영상(-dumpmovie 로 프레임마다 그림 → Blender 로 MP4 조각)
# 샌드박스 L_M1_Sandbox 에서 Grim.Dungeon.Enter 로 들어간 뒤 각본을 돈다. 체력은 GrimSuperCheat 로 고정(길 · 퍼즐 · 지루한 곳을 보는 판 — 싸움 수치는 playtest.ps1).
# 결과: 로그의 [Play +초] 줄 → mark 사이 구간 시간 표, "막힘(12 초)" 줄. 영상은 저장소 밖 C:\Dev\Grimoire-local\playtest\<날짜>\temple_solo_partN.mp4 (≤ 24 MiB)
param(
	[string]$Script = "",
	# 3 = 유적 권장(QA-DGN-056 기준 판): 서클 3 으로 올리고 이그니스를 배워(슬롯 4) 숙련도 B — 플레이테스트 표준 캐릭터와 같은 주문 · 숙련도. 1 = 시작 주문만(QA-DGN-057)
	[int]$Circle = 1,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[double]$Start = 40,
	[switch]$Video,
	[int]$Fps = 20,
	[int]$ResX = 1280,
	[int]$ResY = 720,
	[int]$PartSeconds = 120,
	[string]$Name = "temple_solo",
	# 슈퍼 치트 없이(싸움이 위험한지 · 마나가 바닥나는지 · 죽는지 보는 판 — QA-DGN-050 ~ 058). 기본은 치트 켬(길 · 퍼즐 판)
	[switch]$NoCheat,
	# 구조: 각본 시작 뒤 이 초에 남은 사냥꾼을 다 쓰러뜨린다(Grim.Hunters.Damage). 잠긴 방 소프트 락(벽 밖에 부른 부하)을 넘어 나머지 길을 재려고 —
	# 쓰면 판 기록에 「구조」로 적는다. 0 = 안 씀
	[double]$RescueAt = 0,
	# 늘 같은 사람(씨앗 3 = 물결 머리 — 흥미지점 둘러보기와 같음). 사용자가 보는 그림 · 영상의 캐릭터가 판마다 바뀌지 않게
	[int]$AppearanceSeed = 3,
	# 시작 때 더 줄 콘솔 명령(쉼표로 여럿) — 예: 대조 판 "Grim.Bot.EngagedFirst 0"
	[string]$ExtraCmds = ""
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"
$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
$OutDir = Join-Path $Root "Saved\QA\play"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "$Name.log"
Remove-Item $Log -ErrorAction SilentlyContinue
$ShotRoot = Join-Path $Root "Saved\Screenshots"
$Inv = [Globalization.CultureInfo]::InvariantCulture

if (-not $Script) { $Script = if ($Circle -ge 3) { "Scripts/Dungeon/play/temple_solo_c3.txt" } else { "Scripts/Dungeon/play/temple_solo.txt" } }
# 기본 공격(마나 없는 완드 탄)은 튜토리얼의 「기본 공격 스킬북」으로 배운다(시작 지급 없음 — GrimPlayerCharacter 주먹질). 튜토리얼을 마친 사람과 같게 모든 서클에서 읽힌다.
# 12-12: 이것이 없어 사슬 63(개) · 64(수호자) 봇이 왼쪽 단추로 주먹질만 했다(docs/dev/playtest 「함정」)
$Prep = @("Grim.At $($Start + 0.5) Grim.Magic.SpawnSkillbook BasicAttack 120", "Grim.At $($Start + 2) Grim.Magic.ReadSkillbook")
$T = $Start + 3
if ($Circle -ge 3) {
	# 승급 둘(강제) → 스킬북을 앞에 놓고 읽어 이그니스를 배움 → 숙련도 B(이그니스 480 · 플라미스 300, docs/dev/playtest#standard)
	$Prep += @("Grim.At $($Start + 3) Grim.Magic.CircleUp 1", "Grim.At $($Start + 4) Grim.Magic.CircleUp 1", "Grim.At $($Start + 5) Grim.Magic.SpawnSkillbook Fireball 120",
		"Grim.At $($Start + 7) Grim.Magic.ReadSkillbook", "Grim.At $($Start + 9) Grim.Magic.AddXP Fireball 480", "Grim.At $($Start + 9) Grim.Magic.AddXP Ember 300")
	$T = $Start + 11
}
$Cheat = if ($NoCheat) { @() } else { @("Grim.At $($Start) GrimSuperCheat 1") }
$Cmds = @("DisableAllScreenMessages", "r.MotionBlurQuality 0", "Grim.At $($Start - 1.5) Grim.Appearance.Randomize $AppearanceSeed") + $Cheat + $Prep + @("Grim.At $T Grim.Dungeon.Enter",
	"Grim.At $($T + 9) Grim.Input.Dump", "Grim.At $($T + 9) Grim.Targeting.LogChoice 1", "Grim.At $($T + 11) Grim.Play.Run $Script") + $(if ($RescueAt -gt 0) { @("Grim.At $($T + 11 + $RescueAt) Grim.Hunters.Damage 9999 All") } else { @() }) -join ","
if ($ExtraCmds) { $Cmds = "$Cmds,$ExtraCmds" }
$GameArgs = @("`"$Root\Grimoire.uproject`"", $Map, "-game", "-GrimStartingSpells", "-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen",
	"-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
if ($Video) { $GameArgs += @("-benchmark", "-fps=$Fps", "-dumpmovie") }   # 고정 걸음 — 그림 한 장 = 게임 1/Fps 초

$Game = Start-GrimUnreal -FilePath $Exe -PassThru -BeforeLaunch { $script:Before = Get-Date } -ArgumentList $GameArgs
$PlayStart = $null
# 각본이 끝나면(「[Play …] 끝」) 게임을 닫는다 — 끝 줄이 없으면 그대로 기다린다(바깥 시간 제한 없음)
while (-not $Game.HasExited) {
	Start-Sleep -Seconds 3
	if (-not $PlayStart -and (Select-String -Path $Log -Encoding UTF8 -Pattern "\[Play \+" -Quiet -ErrorAction SilentlyContinue)) { $PlayStart = Get-Date }
	if (Select-String -Path $Log -Encoding UTF8 -Pattern "\[Play .*\] 끝" -Quiet -ErrorAction SilentlyContinue) { Start-Sleep -Seconds 4; break }
}
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }   # 이 스크립트가 띄운 게임만
Write-Output "[play_temple] 게임 닫힘 — $([int]((Get-Date) - $Before).TotalSeconds) 초"

# 주문 슬롯 확인 · 구간 시간 · 막힌 곳
Select-String -Encoding UTF8 -Path $Log -Pattern "\] Input |CircleUp|서클|스킬북|Skillbook" | Select-Object -First 10 | ForEach-Object { ($_.Line -split "Display: ")[-1] }
$Plays = @(Select-String -Encoding UTF8 -Path $Log -Pattern "\[Play \+\s*([\d.]+)\] (.*)" | ForEach-Object { , @([double]::Parse($_.Matches[0].Groups[1].Value, $Inv), $_.Matches[0].Groups[2].Value) })
$Marks = @($Plays | Where-Object { $_[1] -like "mark *" })
Write-Output "| 구간 | 시작(게임 초) | 걸린 초 |"
Write-Output "|---|---:|---:|"
for ($i = 0; $i -lt $Marks.Count; $i++) {
	$Name_ = ($Marks[$i][1] -split "\|")[0].Substring(5).Trim()
	$End = if ($i + 1 -lt $Marks.Count) { $Marks[$i + 1][0] } elseif ($Plays.Count) { $Plays[-1][0] } else { $Marks[$i][0] }
	Write-Output ("| {0} | {1:0.0} | {2:0.0} |" -f $Name_, $Marks[$i][0], ($End - $Marks[$i][0]))
}
$Stuck = @($Plays | Where-Object { $_[1] -match "막힘" })
Write-Output "[play_temple] 막힘 $($Stuck.Count)"
# 싸움 기록 — 나를 맞힌 것(적 볼트 · 생물 공격) · 내가 쓰러짐 · 쓰러뜨린 적 · 보스 체력 줄
$Hits = @(Select-String -Encoding UTF8 -Path $Log -Pattern "사냥꾼 볼트 \S+ 맞음 GrimPlayerCharacter|생물 공격 .*→ GrimPlayerCharacter")
$Dmg = 0.0
foreach ($h in (Select-String -Encoding UTF8 -Path $Log -Pattern "생물 공격 .*→ GrimPlayerCharacter.* 피해 ([0-9.]+)")) { $Dmg += [double]::Parse($h.Matches[0].Groups[1].Value, $Inv) }
Write-Output "[play_temple] 나를 맞힘 $($Hits.Count) (생물 피해 합 $([math]::Round($Dmg, 1)) · 사냥꾼 볼트는 발사 줄의 피해 × 맞음 수)"
Select-String -Encoding UTF8 -Path $Log -Pattern "GrimPlayerCharacter_0 .*(쓰러|Downed|죽)|DownedBy|부활|되살" | Where-Object { $_.Line -notmatch "사냥꾼" } | Select-Object -First 8 | ForEach-Object { "  " + ($_.Line -split "Display: ")[-1] }
Select-String -Encoding UTF8 -Path $Log -Pattern "보스 .*(성남|쓰러|체력|단계)|싸움 방 .*(잠김|끝)" | Select-Object -First 12 | ForEach-Object { "  " + ($_.Line -split "Display: ")[-1] }
$Stuck | ForEach-Object { Write-Output ("  +{0:0.0} {1}" -f $_[0], $_[1]) }
$Still = @(Select-String -Encoding UTF8 -Path $Log -Pattern "\] 제자리 ").Count
Write-Output "[play_temple] 제자리 진단 줄 $Still"

if ($Video) {
	# -dumpmovie 그림 — 각본이 돈 뒤 것만(들어가기 · 불러오기는 뺀다), PartSeconds 씩 나눠 굽는다
	$Frames = @(Get-ChildItem -Path $ShotRoot -Recurse -Include *.png, *.bmp -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before } | Sort-Object LastWriteTime)
	if ($PlayStart) { $Frames = @($Frames | Where-Object { $_.LastWriteTime -ge $PlayStart.AddSeconds(-6) }) }
	# 앞의 빈 화면(맵 · 방 불러오기를 기다리는 동안 — 12-12 메인: 수호자 영상 첫 토막 앞 40 ~ 50 초가 빈 화면) 자르기:
	# 한 가지 색 화면은 PNG 가 아주 작다 — 앞에서부터 중앙값의 20 % 보다 작은 그림은 버린다(가운데 · 뒤는 건드리지 않음)
	if ($Frames.Count -gt 20) {
		$Sizes = @($Frames | ForEach-Object { $_.Length } | Sort-Object)
		$Cut = $Sizes[[int]($Sizes.Count / 2)] * 0.2
		$Lead = 0
		while ($Lead -lt $Frames.Count -and $Frames[$Lead].Length -lt $Cut) { $Lead++ }
		if ($Lead -gt 0 -and $Lead -lt $Frames.Count) {
			$Frames[0..($Lead - 1)] | Remove-Item -ErrorAction SilentlyContinue
			$Frames = @($Frames[$Lead..($Frames.Count - 1)])
			Write-Output "[play_temple] 앞 빈 화면 $Lead 장($([Math]::Round($Lead / [double]$Fps, 1)) 초) 자름"
		}
	}
	Write-Output "[play_temple] 영상 그림 $($Frames.Count) 장"
	$VideoDir = "C:\Dev\Grimoire-local\playtest\$(Get-Date -Format 'yyyy-MM-dd')"
	New-Item -ItemType Directory -Force $VideoDir | Out-Null
	$Per = $Fps * $PartSeconds
	$Parts = [Math]::Ceiling($Frames.Count / [double]$Per)
	for ($p = 0; $p -lt $Parts; $p++) {
		$Dir = Join-Path $OutDir "frames_$Name`_$($p + 1)"
		Remove-Item $Dir -Recurse -Force -ErrorAction SilentlyContinue
		New-Item -ItemType Directory -Force $Dir | Out-Null
		$k = 0
		foreach ($F in $Frames[($p * $Per)..([Math]::Min($Frames.Count, ($p + 1) * $Per) - 1)]) {
			Move-Item $F.FullName (Join-Path $Dir ("{0:00000}.png" -f $k++))
		}
		$Mp4 = Join-Path $VideoDir "$Name`_part$($p + 1).mp4"
		& $Blender -b --factory-startup --python (Join-Path $Root "Scripts\QA\frames_to_mp4.py") -- $Dir $Mp4 $Fps 2>&1 | Select-String "frames_to_mp4|Error" | ForEach-Object { $_.Line }
		if (Test-Path $Mp4) { Write-Output "[play_temple] 영상 $Mp4 ($([Math]::Round((Get-Item $Mp4).Length / 1MB, 1)) MB, $k 장)" }
		Remove-Item $Dir -Recurse -Force -ErrorAction SilentlyContinue
	}
	# 남은 -dumpmovie 그림(각본 앞 · 불러오기)은 지운다 — 이 실행이 만든 것만
	Get-ChildItem -Path $ShotRoot -Recurse -Include *.png, *.bmp -ErrorAction SilentlyContinue | Where-Object { $_.LastWriteTime -gt $Before -and $_.Name -like "*MovieFrame*" } | Remove-Item -ErrorAction SilentlyContinue
}
