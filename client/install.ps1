# Installs Nutricentar (Mama Uploader) on mom's laptop. The easy way: `mamactl device add mama-laptop` on the server prints one
# short line to type into PowerShell here; that line brings this file with a token of its own (server/pipeline/clients.py).
# What it does: takes the program from the newest GitHub release and checks its SHA 256, installs WebView2 when Windows does not
# have it, copies the program to %LOCALAPPDATA%\MamaUploader, writes client.toml, makes it start with Windows (hidden, its
# window opens when the camera is plugged in), puts "Nutricentar" on the desktop, asks the server whether it knows this
# laptop, and opens the window once. Safe to run again.
#   -Token <token>                     from the server; without it an existing client.toml stays as it is
#   -Server http://video-server:8787   the inbox
#   -Folder "D:\Videi"                 where finished videos are saved (default Videos\Gotovi videi), with -Token
#   -Uninstall                         stop it and take it out of Startup and off the desktop (the folder and its log stay)
# A MamaUploader.exe next to this file is used instead of the download (tests, a laptop without internet).
param([string]$Token = "", [string]$Server = "http://video-server:8787", [string]$Folder = "", [switch]$Uninstall)

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"      # the progress bar makes Windows PowerShell many times slower
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dir = Join-Path $env:LOCALAPPDATA "MamaUploader"
$exe = Join-Path $dir "MamaUploader.exe"
$lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "Mama Uploader.lnk"
$videos = Join-Path ([Environment]::GetFolderPath("Desktop")) "Nutricentar.lnk"   # her icon: opens the window at any time
$old = Join-Path ([Environment]::GetFolderPath("Desktop")) "Moji videi.lnk"         # the name before 22 Dec 2026
$report = New-Object System.Collections.ArrayList

function Say($ok, $text) { [void]$report.Add("  " + $(if ($ok) { "[OK] " } else { "[!!] " }) + $text) }
function Stop-Uploader {
    Get-Process MamaUploader -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 500
}
function WebView2-Version {
    foreach ($k in @("HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                     "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                     "HKCU:\Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}")) {
        $v = (Get-ItemProperty -Path $k -Name pv -ErrorAction SilentlyContinue).pv
        if ($v -and $v -ne "0.0.0.0") { return $v }
    }
    return ""
}

if ($Uninstall) {
    Stop-Uploader
    foreach ($l in @($lnk, $videos, $old)) { if (Test-Path $l) { Remove-Item $l } }
    Write-Host "Nutricentar je zaustavljen i više se ne pali s Windowsima. Mapa ostaje: $dir"
    exit
}

$source, $temporary = (Join-Path $here "MamaUploader.exe"), ""
if (-not (Test-Path $source)) {
    $release = "https://github.com/jurecerkez-code/mama-video-pipeline/releases/latest/download"
    $source = $temporary = Join-Path $env:TEMP "MamaUploader-new.exe"
    Write-Host "Skidam program..."
    try {
        Invoke-WebRequest -UseBasicParsing "$release/MamaUploader.exe" -OutFile $source
        Invoke-WebRequest -UseBasicParsing "$release/MamaUploader.exe.sha256" -OutFile "$source.sha256"
    } catch { Write-Host "Program se ne može skinuti: $($_.Exception.Message)"; exit 1 }
    $want = ((Get-Content "$source.sha256" -Raw) -split '\s+')[0]
    if ((Get-FileHash $source -Algorithm SHA256).Hash -ne $want) { Write-Host "Skinuti program je oštećen. Pokreni isti red još jednom."; exit 1 }
}

# WebView2 draws the window (FACTS W1): part of Windows 11, on most Windows 10 PCs. Where it is missing Microsoft's own small
# installer puts it in for this user, without an administrator; only a file signed by Microsoft is started.
if (-not (WebView2-Version)) {
    Write-Host "Skidam WebView2 od Microsofta..."
    $setup = Join-Path $env:TEMP "MicrosoftEdgeWebview2Setup.exe"
    try {
        Invoke-WebRequest -UseBasicParsing "https://go.microsoft.com/fwlink/p/?LinkId=2124703" -OutFile $setup
        $sig = Get-AuthenticodeSignature $setup
        if ($sig.Status -ne "Valid" -or $sig.SignerCertificate.Subject -notmatch "O=Microsoft Corporation") { throw "potpis nije Microsoftov" }
        Start-Process $setup -ArgumentList "/silent /install" -Wait
    } catch { Write-Host "WebView2 nije instaliran: $($_.Exception.Message)" }
    Remove-Item $setup -ErrorAction SilentlyContinue
}
$wv = WebView2-Version
Say ([bool]$wv) $(if ($wv) { "WebView2 $wv" } else { "WebView2 nedostaje, prozor se neće otvoriti: developer.microsoft.com/microsoft-edge/webview2" })

Stop-Uploader
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Copy-Item $source $exe -Force
if ($temporary) { Remove-Item $temporary, "$temporary.sha256" -ErrorAction SilentlyContinue }

$toml = Join-Path $dir "client.toml"
if ($Token -or -not (Test-Path $toml)) {
    @(
        "server_url = `"$Server`"",
        "device_token = `"$Token`"",
        "finished_dir = '$Folder'",
        "dev_mode = false",
        "wipe_camera = true"
    ) | Set-Content -Path $toml -Encoding UTF8
}
$kept = Get-Content $toml -Raw
$url = if ($kept -match 'server_url = "([^"]+)"') { $Matches[1] } else { $Server }
$key = if ($kept -match 'device_token = "([^"]+)"') { $Matches[1] } else { "" }

$shell = New-Object -ComObject WScript.Shell
$s = $shell.CreateShortcut($lnk)
$s.TargetPath = $exe
$s.Arguments = "--background"
$s.WorkingDirectory = $dir
$s.Description = "Mama Uploader: opens when the camera is plugged in"
$s.Save()

$v = $shell.CreateShortcut($videos)
$v.TargetPath = $exe
$v.WorkingDirectory = $dir
$v.IconLocation = "$exe,0"
$v.Description = "Nutricentar: novi video i gotovi videi"
$v.Save()
if (Test-Path $old) { Remove-Item $old }

# Windows may refuse a program without a paid signature (Smart App Control, FACTS W9): say so here, not when mom clicks.
$sac = (Get-ItemProperty "HKLM:\SYSTEM\CurrentControlSet\Control\CI\Policy" -Name VerifiedAndReputablePolicyState -ErrorAction SilentlyContinue).VerifiedAndReputablePolicyState
$blocked = ""
try { Start-Process -FilePath $exe -WorkingDirectory $dir } catch { $blocked = $_.Exception.Message }
Start-Sleep -Seconds 8
$running = [bool](Get-Process MamaUploader -ErrorAction SilentlyContinue)
Say $running $(if ($running) { "Program radi i pali se s Windowsima" } else { "Program se nije upalio. $blocked" })
if (-not $running -and $sac -ne 1) {      # an antivirus distrusts a new program without a paid signature, and takes it away quietly (FACTS W14)
    $av = @(Get-CimInstance -Namespace root/SecurityCenter2 -ClassName AntiVirusProduct -ErrorAction SilentlyContinue | ForEach-Object displayName) -join ", "
    Say $false "Najčešće ga zaustavi antivirus$(if ($av) { " (ovdje: $av)" }). U njemu dodaj iznimku za mapu $dir, pa pokreni ovo još jednom"
}
if (-not $running -and $sac -eq 1) {
    Say $false "Windows ga blokira (Smart App Control). Start, upiši Smart App Control, odaberi Isključeno, pa pokreni ovo još jednom"
}

try {
    [void](Invoke-RestMethod "$url/v1/videos" -Headers @{ Authorization = "Bearer $key" } -TimeoutSec 15)
    Say $true "Server $url poznaje ovaj laptop"
} catch {
    $code = 0; if ($_.Exception.Response) { $code = [int]$_.Exception.Response.StatusCode }
    Say $false $(if ($code -eq 401) { "Server ne poznaje ovaj laptop. Na serveru: mamactl device add mama-laptop" }
                 else { "Server $url se ne javlja. Je li Tailscale na ovom laptopu spojen (Connected)?" })
}

Write-Host ""
Write-Host "Nutricentar je instaliran. Ikona je na radnoj površini."
$report | ForEach-Object { Write-Host $_ }
Write-Host "  Program i dnevnik rada: $dir"
