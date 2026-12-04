# 만든 실행 파일 점검(K 통과 표 — docs/dev/packaging 「확인」). 에디터 없이 패키지만 띄운다.
#
#   powershell -File Scripts\Build\check_package.ps1 -Package C:\Dev\Grimoire-local\builds\<폴더>            # Development
#   powershell -File Scripts\Build\check_package.ps1 -Package <폴더> -Shipping                               # 켜지는지 · 치트 명령이 없는지
#
# Development: 메뉴 → 새 게임(튜토리얼 · 화면 · 프레임) → 끄기 → 이어하기 → 둘이 IP 로 참가(서로 보이는지 · 참가자의 마법으로 양초가 붙는지).
param(
	[Parameter(Mandatory)][string]$Package,
	[switch]$Shipping,
	[switch]$ListOnly, # 파일 목록만 — 게임을 안 띄운다
	[int]$Port = 17811
)

$Root = Split-Path -Parent (Split-Path -Parent $PSScriptRoot)
$Exe = (Get-ChildItem $Package -Recurse -Filter "Grimoire*.exe" | Where-Object { $_.FullName -like "*\Binaries\Win64\*" } | Select-Object -First 1).FullName
if (-not $Exe) { "실행 파일이 없다: $Package"; exit 1 }
$OutDir = Join-Path $Root "Saved\PackageCheck"
New-Item -ItemType Directory -Force $OutDir | Out-Null
$Fail = 0
function Check([string]$Name, [bool]$Ok, [string]$Detail = "") {
	if (-not $Ok) { $script:Fail++ }
	"$(if ($Ok) { 'PASS' } else { 'FAIL' }) $Name$(if ($Detail) { " — $Detail" })"
}

# 들어간 파일 목록 — 컨테이너(.utoc · .pak)마다
$Pak = "C:\Program Files\Epic Games\UE_5.8\Engine\Binaries\Win64\UnrealPak.exe"
$List = @(Get-ChildItem $Package -Recurse -Include *.pak, *.utoc | Where-Object Name -ne "global.utoc" | ForEach-Object { & $Pak $_.FullName -List })
$List | Out-File -Encoding utf8 (Join-Path $OutDir "files.txt")
$Maps = @($List | Select-String -Pattern 'Grimoire/Content/([\w/]+)\.umap' | ForEach-Object { $_.Matches[0].Groups[1].Value } | Where-Object { $_ -notmatch "_Generated_" } | Sort-Object -Unique)
$Bad = @($List | Select-String -Pattern "FabDerived")
Check "파일 목록을 읽음" ($List.Count -gt 1000) "$($List.Count) 줄"
Check "FabDerived 0" ($Bad.Count -eq 0) "$($Bad.Count)"
$Allowed = @(Select-String -Path (Join-Path $Root "Config\DefaultGame.ini") -Pattern '^\+MapsToCook=\(FilePath="/Game/([^"]+)"' | ForEach-Object { $_.Matches[0].Groups[1].Value })
Check "쿡 목록에 없는 맵 0" (@($Maps | Where-Object { $Allowed -notcontains $_ }).Count -eq 0) "맵: $($Maps -join ' · ')"
# 표 · ini · 코드가 경로 글자로만 가리키는 에셋이 들어갔는지 — 빠지면 나눠 준 판에서만 안 보인다(DirectoriesToAlwaysCook)
$Joined = $List -join "`n"
$Refs = Get-ChildItem (Join-Path $Root "Content\Grimoire\Data"), (Join-Path $Root "Config"), (Join-Path $Root "Source") -Recurse -File -Include *.csv, *.json, *.ini, *.cpp, *.h |
	Select-String -Pattern "/Game/([\w/\-]+)" -AllMatches | ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique |
	Where-Object { $_ -notmatch "^FabDerived" -and (Test-Path (Join-Path $Root "Content\$_.uasset")) }
$Gone = @($Refs | Where-Object { -not $Joined.Contains("/$_.uasset") })
Check "글자로만 가리키는 에셋 $(@($Refs).Count) 개가 다 들어감" ($Gone.Count -eq 0) "빠짐 $($Gone.Count)"
$Gone

if ($ListOnly) { "PACKAGECHECK_RESULT fail=$Fail"; exit $Fail }

. "$PSScriptRoot\..\QA\unreal_gate.ps1"

if ($Shipping) {
	# 배포판은 로그도 콘솔도 없다(엔진이 -ExecCmds 도 안 받는다) — 소스에 등록된 콘솔 명령 이름이 실행 파일에 남았는지 찾는다.
	# 같은 찾기를 개발판 실행 파일에도 해서(거의 다 나와야 한다) 찾는 방법이 맞는지 본다
	function Find-Commands([string]$Path, [string[]]$Names) {
		$Text = [Text.Encoding]::Unicode.GetString([IO.File]::ReadAllBytes($Path))
		@($Names | Where-Object { $Text.Contains($_) })
	}
	$Names = @(Get-ChildItem (Join-Path $Root "Source") -Recurse -Filter *.cpp | ForEach-Object {
		[regex]::Matches([IO.File]::ReadAllText($_.FullName), 'FAutoConsoleCommand\w*\s+\w+\s*[({]\s*TEXT\("([^"]+)"') | ForEach-Object { $_.Groups[1].Value } }) + "GrimSuperCheat %s" | Sort-Object -Unique
	$DevExe = Get-ChildItem (Split-Path $Package) -Directory -Filter "*_Development" | Sort-Object Name | Select-Object -Last 1 |
		Get-ChildItem -Recurse -Filter "Grimoire*.exe" | Where-Object { $_.FullName -like "*\Binaries\Win64\*" } | Select-Object -First 1
	$InDev = if ($DevExe) { Find-Commands $DevExe.FullName $Names } else { @() }
	Check "대조: 같은 찾기가 개발판에서는 명령을 찾음" ($InDev.Count -gt 0.9 * $Names.Count) "$($InDev.Count) / $($Names.Count)"
	$Left = Find-Commands $Exe $Names
	$Harmless = "^Grim\.(Online|UI)\.|^Grim\.Save\.(Now|Load|Dump|Delete)$|Reload" # 참가 · 화면 열기(메뉴와 같은 일) · 서버의 세이브 관리 · 표 다시 읽기 — 콘솔이 없어 칠 수도 없다
	$Cheats = @($Left | Where-Object { $_ -notmatch $Harmless })
	Check "치트 · 디버그 명령 0" ($Cheats.Count -eq 0) "남은 이름 $($Left.Count)(참가 · 화면 · 세이브 관리 · 표 다시 읽기 빼고 $($Cheats.Count): $($Cheats -join ' '))"

	Add-Type -AssemblyName System.Drawing
	Add-Type -Namespace Grim -Name Win -MemberDefinition @"
[DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
"@
	$null = [Grim.Win]::SetProcessDPIAware()
	Enter-UnrealGate
	$Game = $null
	try {
		$Game = Start-Process $Exe -PassThru -ArgumentList "-windowed -ResX=1280 -ResY=720 -nosound -unattended"
		$null = $Game.WaitForExit(60000)
		Check "60 초 동안 켜져 있음" (-not $Game.HasExited)
		if (-not $Game.HasExited) {
			$Game.Refresh()
			$Picture = New-Object Drawing.Bitmap 1280, 720
			$Canvas = [Drawing.Graphics]::FromImage($Picture)
			$Dc = $Canvas.GetHdc()
			$Drawn = [Grim.Win]::PrintWindow($Game.MainWindowHandle, $Dc, 3) # 창 안쪽만 · 그래픽 카드가 그린 것까지
			$Canvas.ReleaseHdc($Dc)
			$Picture.Save((Join-Path $OutDir "shipping.png"))
			"창 그림(사람이 본다): $(Join-Path $OutDir 'shipping.png') 찍힘=$Drawn 메모리 $([int]($Game.WorkingSet64 / 1MB)) MB"
		}
	} finally { Exit-UnrealGate $Game }
	"PACKAGECHECK_RESULT fail=$Fail"
	exit $Fail
}

function Start-Game([string]$Name, [string]$Cmds, [string[]]$More) {
	$Log = Join-Path $OutDir "$Name.log"
	Remove-Item $Log -ErrorAction SilentlyContinue
	Start-Process $Exe -PassThru -ArgumentList (@("-abslog=`"$Log`"", "-ExecCmds=`"$Cmds`"", "-nosound", "-unattended", "-log", "-windowed") + $More)
}
function Read-Log([string]$Name) { Get-Content -Raw -Encoding UTF8 (Join-Path $OutDir "$Name.log") -ErrorAction SilentlyContinue }
function Get-Steps([string]$Text) { @([regex]::Matches($Text, "\[QuestDump \w+\]   Tutorial step=(\d+)") | ForEach-Object { $_.Groups[1].Value }) }
$Missing = "missing usage flag|Failed to find object|Can't find file|Failed to load '|LogStreaming: Error|LogLinker: Error|못 찾|찾지 못"

$Saves = Get-ChildItem $Package -Recurse -Directory -Filter "SaveGames" | Select-Object -First 1
if ($Saves) { Remove-Item -Recurse -Force (Join-Path $Saves.FullName "Grimoire\PkgCheck"), (Join-Path $Saves.FullName "Grimoire\PkgNet") -ErrorAction SilentlyContinue }

Enter-UnrealGate
$A = $B = $null
try {
	$Render = @("-RenderOffscreen", "-ResX=1920", "-ResY=1080", "-GrimPlayerId=PkgHost")
	# ① 새 게임 — 첫 대화까지 하고 끈다
	$A = Start-Game "new" (@("Grim.Online.When Menu 6 Grim.Online.Solo PkgCheck",
		"Grim.Save.At 22 Grim.Appearance.Randomize 7", "Grim.Save.At 25 Grim.Quest.Dump", "Grim.Save.At 25 Grim.Appearance.Dump", "Grim.Base.AfterJoin 1 26 shot showui", "Grim.Save.At 28 Grim.Perf.Sample package 10",
		
		# 맵을 돌며 나눠 준 판에서만 깨지는 재질 · 에셋을 잡는다(자리는 Scripts/Perf/measure.ps1 과 같다)
		"Grim.Save.At 40 Grim.Perf.Goto 4000 0 0", "Grim.Save.At 47 Grim.Perf.Goto 23246 2090 -26", "Grim.Save.At 54 Grim.Perf.Goto 56800 -11000 140",
		"Grim.Save.At 61 Grim.Perf.Goto 12500 -30000 -5", "Grim.Save.At 68 Grim.Perf.Goto 232000 6000 57", "Grim.Base.AfterJoin 1 74 shot",
		"Grim.Save.At 76 grim.Time.Set 0.5", "Grim.Base.AfterJoin 1 86 shot", # 밤하늘
		"Grim.Save.At 88 Grim.Quest.Run Teleport Master", "Grim.Save.At 92 Grim.Quest.Run Talk Master", "Grim.Save.At 95 Grim.Quest.Dump", "Grim.Save.At 98 Grim.Save.Quit") -join ",") $Render
	$null = $A.WaitForExit(600000)
	# ② 이어하기
	$A = Start-Game "continue" (@("Grim.Online.When Menu 4 Grim.Online.Solo PkgCheck", "Grim.Save.At 15 Grim.Quest.Dump", "Grim.Save.At 18 Grim.Save.Quit") -join ",") $Render
	$null = $A.WaitForExit(600000)
	# ③ 둘이 IP 로 — 참가자가 양초에 불을 붙이고 양쪽이 본다(시험의 방 — 시전 명령의 GrimCandle 은 원점에 가장 가까운 양초라 그 곁에 선다)
	$Net = @("-nullrhi", "-ResX=320", "-ResY=240", "-GrimStartingSpells")
	$A = Start-Game "host" (@("Grim.Online.When Menu 2 Grim.Online.Host PkgNet 2", "Grim.Save.AtLogins 1 18 Grim.Quest.Run Teleport Trial2_Candle -150",
		"Grim.Save.AtLogins 1 34 Grim.Interaction.Dump", "Grim.Save.AtLogins 1 34 grim.Survival.At 0 Dump") -join ",") ($Net + @("-port=$Port", "-GrimPlayerId=PkgHost"))
	$Until = (Get-Date).AddSeconds(300)
	while ((Get-Date) -lt $Until -and (Read-Log "host") -notmatch "서버 열림") { Start-Sleep -Seconds 2 }
	$B = Start-Game "guest" (@("Grim.Online.When Menu 2 Grim.Online.Join 127.0.0.1:$Port", "Grim.Save.At 24 Grim.Magic.Cast Ember GrimCandle",
		"Grim.Save.At 27 Grim.Interaction.Dump", "Grim.Save.At 27 grim.Survival.At 0 Dump") -join ",") ($Net + @("-GrimPlayerId=PkgGuest"))
	$Until = (Get-Date).AddSeconds(400)
	while ((Get-Date) -lt $Until -and -not $A.HasExited -and ([regex]::Matches("$(Read-Log 'host')", "SurvivalDump").Count -lt 2)) { Start-Sleep -Seconds 2 }
	Start-Sleep -Seconds 5
} finally { Exit-UnrealGate $A, $B }

$New = Read-Log "new"; $Continue = Read-Log "continue"; $HostText = Read-Log "host"; $GuestText = Read-Log "guest"
Check "새 게임 — 튜토리얼 첫 단계" ("$(Get-Steps $New)" -eq "0 1") "단계 $(Get-Steps $New)(처음 · 스승과 대화한 뒤)"
Check "이어하기 — 같은 단계" ("$(Get-Steps $Continue)" -eq "1") "단계 $(Get-Steps $Continue)"
$Lost = @(($New + $Continue + $HostText + $GuestText) -split "`n" | Select-String -Pattern $Missing | Where-Object { $_ -notmatch "\.dll" } | ForEach-Object { $_.Line -replace '^\[[^\]]*\]\[[^\]]*\]' } | Sort-Object -Unique)
Check "로그에 「못 찾음」 0" ($Lost.Count -eq 0) "$($Lost.Count) 가지"
$Lost | Select-Object -First 25
Check "IP 로 참가" ($GuestText -match "Welcomed by server")
Check "서로 보임(양쪽 덤프에 둘씩)" (([regex]::Matches($HostText, "SurvivalDump").Count -ge 2) -and ([regex]::Matches($GuestText, "SurvivalDump").Count -ge 2))
Check "참가자의 마법으로 붙은 불을 양쪽이 봄" (($HostText -match "GrimCandle\S* states=\{[^}]*Burning") -and ($GuestText -match "GrimCandle\S* states=\{[^}]*Burning"))
"프레임: $(([regex]::Matches($New, 'GrimPerf\|.*') | Select-Object -Last 1).Value)"
"PACKAGECHECK_RESULT fail=$Fail"
exit $Fail
