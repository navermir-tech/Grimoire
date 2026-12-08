# 자동 플레이테스트 — 자동 플레이어(Grim.Bot.Run)가 실제 입력 · GAS 길로 사냥꾼 · 보스와 싸워 판마다 결과를 잰다. docs/dev/playtest.
#
#   powershell -File Scripts\QA\playtest.ps1 -Scenarios T1,B1 -Tiers Low,Mid,High -Runs 5            # 화면 없이 재기(빠름 — 고정 시간 걸음)
#   powershell -File Scripts\QA\playtest.ps1 -Scenarios Boss -Tiers Mid -Runs 1 -Video -VideoSeconds 120   # 화면을 그려 영상까지
#
# 결과: 저장소 밖 C:\Dev\Grimoire-local\playtest\results\<이름>.csv(판마다 끝나는 즉시 한 줄 — PC 가 꺼져도 남는다), 로그 Saved\Playtest\<이름>.log(끝나면 결과 폴더로 복사).
# 끊긴 측정은 같은 이름에 -Resume 을 붙여 다시 부르면 표에 이미 있는 판을 건너뛰고 이어 돈다. 영상은 저장소 밖 C:\Dev\Grimoire-local\playtest\<날짜>\<판>_<실력>.mp4,
# 문서용 장면 그림은 Saved\Playtest\<이름>\stills\. 표는 Scripts\QA\playtest_report.py 가 만든다.
#
# 언리얼은 하나. 화면 없는 L_M1_Sandbox 는 Enter-UnrealGate(문턱 10 GB — 줄을 서지 않으므로 살펴서 될 때만, 30초마다), 화면을 그리면 Start-GrimUnreal(문턱 12 GB — 차례를 기다림).
# 바깥 타임아웃을 걸지 않는다 — 자동 플레이어가 다 하면 스스로 quit 한다.
param(
	[string[]]$Scenarios = @("T1"),
	[string[]]$Tiers = @("Mid"),
	[int]$Runs = 3,
	[string]$Name = "",
	[switch]$Video,
	[switch]$Resume,
	[string]$ResultDir = "C:\Dev\Grimoire-local\playtest\results",
	[double]$VideoSeconds = 60,
	[string]$Map = "/Game/Grimoire/Maps/L_M1_Sandbox",
	[int]$Fps = 30,
	[int]$ResX = 1280,
	[int]$ResY = 720,
	[double]$Hour = 11,
	[string]$Start = "",  # "X,Y,요" — 시작 자리(cm · 도). 비우면 ini 의 FixedStart*
	[string]$VideoSuffix = ""   # 영상 이름 뒤에 붙임(<판>_<실력><뒤>.mp4) — 같은 날 앞서 보낸 영상을 덮지 않게
)
. "$PSScriptRoot\unreal_gate.ps1"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Blender = "C:\Program Files\Blender Foundation\Blender 5.2\blender.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
if (-not $Name) { $Name = "bot_" + (Get-Date -Format "yyyyMMdd_HHmmss") }
$OutDir = Join-Path $Root "Saved\Playtest"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Log = Join-Path $OutDir "$Name.log"
New-Item -ItemType Directory -Force $ResultDir | Out-Null
$Csv = Join-Path $ResultDir "$Name.csv"
Remove-Item $Log -ErrorAction SilentlyContinue
if (-not $Resume) { Remove-Item $Csv -ErrorAction SilentlyContinue }
# 목록은 + 로 — -ExecCmds 는 쉼표로 명령을 나눈다
# 목록: -File 로는 "T1,B1" 한 덩이, & 로 부르면 배열 — 둘 다 쉼표로 이은 뒤 + 로(-ExecCmds 가 쉼표로 명령을 나눔)
$Scenarios = ($Scenarios -join ",") -replace "\s", "" -replace ",", "+"
$Tiers = ($Tiers -join ",") -replace "\s", "" -replace ",", "+"

$VideoArg = if ($Video) { $VideoSeconds } else { 0 }
# 개발 글자(화면 메시지)를 끄고, 시각을 -Hour 로(기본 낮 11시), 자동 플레이어 시작(맵이 뜨고 나서 — Grim.At 은 실제 시간)
$Cmds = @("DisableAllScreenMessages", "r.MotionBlurQuality 0", "Grim.At 6 grim.Time.Set $Hour", "Grim.At 8 Grim.Bot.Run $Scenarios $Tiers $Runs $Name $VideoArg 1") -join ","
$GameArgs = @("`"$Project`"", $Map, "-game", "-nosound", "-unattended", "-nosplash", "-nop4", "-log", "-benchmark", "-fps=$Fps",
	"-abslog=`"$Log`"", "-PlaytestOut=`"$ResultDir`"", "-ExecCmds=`"$Cmds`"",
	# 판마다 되돌리는 시각도 같은 값으로(ini 의 ResetHour 를 이번 실행만 덮음 — 밤 판은 -Hour 23)
	"-ini:Game:[/Script/Grimoire.GrimPlaytestSettings]:ResetHour=$Hour")
if ($Start) {
	$S = ($Start.Trim() -split "[,\s]+") | ForEach-Object { [double]$_ }   # & 로 부르면 배열이 빈칸으로 이어져 옴
	$GameArgs += @("-ini:Game:[/Script/Grimoire.GrimPlaytestSettings]:bFixedStart=True", "-ini:Game:[/Script/Grimoire.GrimPlaytestSettings]:FixedStartX=$($S[0])",
		"-ini:Game:[/Script/Grimoire.GrimPlaytestSettings]:FixedStartY=$($S[1])", "-ini:Game:[/Script/Grimoire.GrimPlaytestSettings]:FixedStartYaw=$($S[2])")
}

$Before = Get-Date
if ($Video) {
	# 화면을 그린다 — 차례를 기다렸다 띄우고(문턱 12 GB), 끝나면 잠금은 도우미가 푼다
	$GameArgs += @("-windowed", "-ResX=$ResX", "-ResY=$ResY", "-RenderOffscreen")
	$Game = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList $GameArgs
	$Game.WaitForExit()
} else {
	# 화면 없이 L_M1_Sandbox(문턱 10 GB). Enter-UnrealGate 는 줄을 서지 않으므로(거절하면 exit 3) 살펴서 될 때만 들어간다 — 30 초마다
	$GameArgs += "-nullrhi"
	$LockPath = "C:\Dev\Grimoire-local\locks\unreal.lock"
	$Min = [double](Get-UnrealMinFreeGb $Map)
	$Last = ""
	while ($true) {
		$Refusal = Get-UnrealGateRefusal $Min $LockPath
		$Lock = Get-Item $LockPath -ErrorAction SilentlyContinue
		if (-not $Refusal -and $Lock -and ((Get-Date) - $Lock.LastWriteTime).TotalMinutes -le 30) { $Refusal = "잠금이 있다 — $(Get-UnrealLockText $LockPath)" }
		if (-not $Refusal) { break }
		$Kind = "$Refusal" -replace "[\d.]+", ""
		if ($Kind -ne $Last) { Write-Output "[playtest] 기다림: $Refusal"; $Last = $Kind }
		Start-Sleep -Seconds 30
	}
	Enter-UnrealGate -Map $Map
	try {
		$Game = Start-Process -FilePath $Exe -ArgumentList $GameArgs -PassThru -WindowStyle Hidden
		$Game.WaitForExit() # 자동 플레이어가 다 하면 스스로 끝낸다 — 바깥에서 끄지 않는다
	} finally { Exit-UnrealGate @($Game) }
}
Write-Output "[playtest] 끝 — 종료 코드 $($Game.ExitCode), $([int]((Get-Date) - $Before).TotalSeconds) 초"

# 결과 줄
Select-String -Encoding UTF8 -Path $Log -Pattern "\[Bot\] (표준|RESULT|DONE|오류|경고|FRAMES)" | ForEach-Object { $_.Line -replace "^.*?\[Bot\]", "[Bot]" }
Copy-Item $Log (Join-Path $ResultDir "$Name.log") -Force -ErrorAction SilentlyContinue
if (Test-Path $Csv) { Write-Output "[playtest] 표: $Csv" } else { Write-Output "[playtest] 표가 없다 — 로그를 본다: $Log" }

# 영상 — 판마다 그림 묶음을 Blender 로 MP4 로 굽고, 문서용 장면 그림을 몇 장 뽑는다(영상은 저장소 밖)
if ($Video) {
	$VideoDir = "C:\Dev\Grimoire-local\playtest\$(Get-Date -Format 'yyyy-MM-dd')"
	New-Item -ItemType Directory -Force $VideoDir | Out-Null
	$StillDir = Join-Path $OutDir "$Name\stills"
	New-Item -ItemType Directory -Force $StillDir | Out-Null
	Add-Type -AssemblyName System.Drawing
	$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
	$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
	$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]85)
	foreach ($Dir in Get-ChildItem -Directory (Join-Path $OutDir "$Name\frames") -ErrorAction SilentlyContinue) {
		$Frames = @(Get-ChildItem $Dir.FullName -Filter *.png | Sort-Object Name)
		if (-not $Frames.Count) { continue }
		$Mp4 = Join-Path $VideoDir "$($Dir.Name)$VideoSuffix.mp4"
		& $Blender -b --factory-startup --python (Join-Path $PSScriptRoot "frames_to_mp4.py") -- $Dir.FullName $Mp4 $Fps 2>&1 | Select-String "frames_to_mp4|Error" | ForEach-Object { $_.Line }
		if (Test-Path $Mp4) { Write-Output "[playtest] 영상 $Mp4 ($([Math]::Round((Get-Item $Mp4).Length / 1MB, 1)) MB, $($Frames.Count) 장)" }
		foreach ($Part in 0.2, 0.45, 0.7, 0.95) {
			$Frame = $Frames[[int][Math]::Floor(($Frames.Count - 1) * $Part)]
			$Image = [System.Drawing.Image]::FromFile($Frame.FullName)
			$Image.Save((Join-Path $StillDir "$($Dir.Name)-$([int]($Part * 100)).jpg"), $Codec, $Params)
			$Image.Dispose()
		}
		# 영상이 구워졌으면 그림 묶음은 지운다(판마다 수 GB — 이 스크립트가 만든 폴더만)
		if (Test-Path $Mp4) { Remove-Item -LiteralPath $Dir.FullName -Recurse -Force }
	}
	Write-Output "[playtest] 장면 그림: $StillDir"
}
