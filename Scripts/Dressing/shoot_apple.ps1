# 사과나무(D33) 확인 그림(docs/qa/meadow.md QA-MDW-064) — Q151 사용자 예 「멀리서 바람 마법으로 사과나무를 치면 사과 · 나뭇가지가 바닥에 떨어지고,
# 가까이 가면 저절로 주워진다」를 실제 게임(-game -RenderOffscreen)에서 찍는다. 맵 파일은 고치지 않는다 — 나무는 콘솔로 그 자리에 스폰.
#
#   powershell -File Scripts\Dressing\shoot_apple.ps1
#
# 순서: 벤투스 스킬북 읽기 · 완드 · 마나 → 큰길 200 m(path200) 남쪽 10 m 에 서서 북쪽 10 m 에 사과나무 → 전 → 실제 시전(Grim.Magic.Cast Breeze — 10 m 원뿔 끝)
#  → 떨어진 그림(넓게 · 가까이) → 나무 둘레를 걸어 다님(Grim.Meadow GoNear) → 후(HUD 켬 — 「얻음」 알림) → 가방 덤프.
# 실제 시전이 안 되면(완드 · 마법 없음) 같은 자극 경로의 Grim.Meadow Hit Element.Wind 0.6(시전자 = 플레이어)로 한 번 더 친다 — 로그로 어느 쪽이었는지 본다.
param(
	[int]$RunSeconds = 400,
	[int]$ResX = 1600,
	[int]$ResY = 900,
	[double]$X = 23246,
	[double]$Y = 2090
)
. "$PSScriptRoot\..\QA\unreal_gate.ps1"

$UE = "C:\Program Files\Epic Games\UE_5.8"
$Exe = "$UE\Engine\Binaries\Win64\UnrealEditor-Cmd.exe"
$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Project = Join-Path $Root "Grimoire.uproject"
$ShotDir = Join-Path $Root "Saved\TerrainCheck"
$OutDir = Join-Path $Root "docs\public\qa"
New-Item -ItemType Directory -Force $ShotDir, $OutDir, (Join-Path $Root "Saved\MeadowPlace") | Out-Null
$Log = Join-Path $Root "Saved\MeadowPlace\shoot_apple.log"
Remove-Item $Log -ErrorAction SilentlyContinue

# 카메라: 나무(X, Y)를 남서쪽에서 — 넓게(13 m) · 가까이(5 m, 나무 밑동)
$WideX = $X - 1300; $WideY = $Y - 1000
$NearX = $X - 520; $NearY = $Y - 420
$Cmds = @(
	"r.ScreenPercentage 100", "Grim.UI.HUD 0", "GrimSuperCheat 1",
	"Grim.At 4 Grim.Items.Give Skillbook_Breeze 1", "Grim.At 5 Grim.Items.Eat Skillbook_Breeze",
	"Grim.At 6 Grim.Items.Give Wand_Basic 1", "Grim.At 7 Grim.Items.Eat Wand_Basic",
	"Grim.At 18 Grim.Creature.Time 0.45 0",
	"Grim.At 20 Grim.Meadow GoNear $X $Y 1000",
	"Grim.At 23 Grim.Meadow Spawn D33_AppleTree 1000",
	"Grim.Terrain.ViewFrom $WideX $WideY +380 37 -8 21",
	"Grim.Terrain.ViewFrom $WideX $WideY +380 37 -8 46 apple-1-before",
	"Grim.At 52 Grim.Magic.Cast Breeze GrimReactiveProp 0.3",
	"Grim.At 56 Grim.Meadow Dump",
	"Grim.At 57 Grim.Meadow Hit Element.Wind 0.6 1500 D33_AppleTree",
	"Grim.Terrain.ViewFrom $WideX $WideY +380 37 -8 56 apple-2-dropped",
	"Grim.Terrain.ViewFrom $NearX $NearY +190 39 -22 62 apple-3-dropped-near",
	# 가까이 — 나무 둘레를 한 바퀴(흩어진 반경 3 m 를 덮게)
	"Grim.At 70 Grim.Meadow GoNear $X $Y 0",
	"Grim.At 72 Grim.Meadow GoNear $($X + 200) $($Y) 0",
	"Grim.At 74 Grim.Meadow GoNear $($X) $($Y + 200) 0",
	"Grim.At 76 Grim.Meadow GoNear $($X) $($Y - 200) 0",
	"Grim.At 78 Grim.Meadow GoNear $($X + 200) $($Y + 200) 0",
	"Grim.At 80 Grim.Meadow GoNear $($X + 200) $($Y - 200) 0",
	"Grim.At 82 Grim.Meadow GoNear $($X - 200) $($Y - 100) 0",
	"Grim.At 85 Grim.Meadow GoNear $($X - 150) $($Y - 150) 300",
	"Grim.At 87 Grim.UI.HUD 1",
	"Grim.Terrain.ViewFrom $NearX $NearY +190 39 -22 86 apple-4-collected",
	"Grim.At 93 Grim.Items.Dump",
	"Grim.At 94 Grim.Meadow Respawn 3.01",
	"Grim.Terrain.ViewFrom $WideX $WideY +380 37 -8 95 apple-5-respawned"
)
$Names = @("apple-1-before", "apple-2-dropped", "apple-3-dropped-near", "apple-4-collected", "apple-5-respawned")
$Cmds = $Cmds -join ","
foreach ($N in $Names) { Remove-Item (Join-Path $ShotDir "$N.png") -ErrorAction SilentlyContinue }

$GameArgs = @("`"$Project`"", "/Game/Grimoire/Maps/L_OpenBeta", "-game", "-RenderOffscreen", "-nosound", "-unattended", "-nosplash", "-nop4", "-log",
	"-windowed", "-ResX=$ResX", "-ResY=$ResY", "-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"")
$Game = Start-GrimUnreal -FilePath $Exe -PassThru -ArgumentList $GameArgs
Write-Output "PID $($Game.Id)"
$Deadline = (Get-Date).AddSeconds($RunSeconds)
$Last = Join-Path $ShotDir "$($Names[-1]).png"
while (-not $Game.HasExited -and (Get-Date) -lt $Deadline -and -not (Test-Path $Last)) { Start-Sleep -Seconds 2 }
Start-Sleep -Seconds 3
if (-not $Game.HasExited) { Stop-Process -Id $Game.Id -Force }

Add-Type -AssemblyName System.Drawing
$Codec = [System.Drawing.Imaging.ImageCodecInfo]::GetImageEncoders() | Where-Object { $_.MimeType -eq "image/jpeg" }
$Params = New-Object System.Drawing.Imaging.EncoderParameters(1)
$Params.Param[0] = New-Object System.Drawing.Imaging.EncoderParameter([System.Drawing.Imaging.Encoder]::Quality, [long]80)
$Failed = 0
foreach ($N in $Names) {
	$Png = Join-Path $ShotDir "$N.png"
	if (-not (Test-Path $Png)) { Write-Output "[FAIL] $N — 스크린숏 없음"; $Failed++; continue }
	$Image = [System.Drawing.Image]::FromFile($Png)
	$Jpg = Join-Path $OutDir "meadow-$N.jpg"
	$Image.Save($Jpg, $Codec, $Params)
	$Image.Dispose()
	Write-Output "[OK]   $Jpg"
}
Select-String -Path $Log -Pattern "LogGrimDressing|저절로 줍기|Cast Breeze|Grim.Items|가방" | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]', '' }
if ($Failed -eq 0) { Write-Output "PASS"; exit 0 } else { Write-Output "FAIL ($Failed)"; exit 1 }
