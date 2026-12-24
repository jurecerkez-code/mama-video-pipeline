# Installs Mama Uploader on mom's laptop (Block 5.2, HANDOVER, Zagreb day step 3).
# The easy way: `mamactl device add mama-laptop` on the server prints one line to paste into PowerShell here.
# By hand: put MamaUploader.exe next to this file, or leave it out and it is downloaded, then in PowerShell:
#   powershell -ExecutionPolicy Bypass -File install.ps1 -Token <token from: mamactl device add mama-laptop>
# What it does: copies the app to %LOCALAPPDATA%\MamaUploader, writes client.toml, makes it start with Windows
# (hidden, it shows its window when the camera is plugged in), puts "Nutricentar" on the desktop: a click opens the same
# window without the camera. It opens once at the end, so you see that it works.
# Safe to run again.
#   -Server http://video-server:8787   the inbox (default)
#   -Folder "D:\Videi"                 where finished videos are saved (default Videos\Gotovi videi), with -Token
#   -Uninstall                         stop it, remove it from Startup (the folder and its log stay)
param([string]$Token = "", [string]$Server = "http://video-server:8787", [string]$Folder = "", [switch]$Uninstall)

$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$dir = Join-Path $env:LOCALAPPDATA "MamaUploader"
$exe = Join-Path $dir "MamaUploader.exe"
$lnk = Join-Path ([Environment]::GetFolderPath("Startup")) "Mama Uploader.lnk"
$videos = Join-Path ([Environment]::GetFolderPath("Desktop")) "Nutricentar.lnk"   # her icon: opens the window at any time
$old = Join-Path ([Environment]::GetFolderPath("Desktop")) "Moji videi.lnk"         # the name before 22 Dec 2026

function Stop-Uploader {
    Get-Process MamaUploader -ErrorAction SilentlyContinue | Stop-Process -Force
    Start-Sleep -Milliseconds 500
}

if ($Uninstall) {
    Stop-Uploader
    if (Test-Path $lnk) { Remove-Item $lnk }
    foreach ($l in @($videos, $old)) { if (Test-Path $l) { Remove-Item $l } }
    Write-Host "Mama Uploader stopped and no longer starts with Windows. Folder kept: $dir"
    exit
}

$source = Join-Path $here "MamaUploader.exe"
if (-not (Test-Path $source)) {
    # Nothing on a USB stick: the newest release from GitHub, checked against its own SHA 256.
    $release = "https://github.com/jurecerkez-code/mama-video-pipeline/releases/latest/download"
    $ProgressPreference = "SilentlyContinue"      # the progress bar makes Windows PowerShell many times slower
    $source = Join-Path $env:TEMP "MamaUploader-new.exe"
    Write-Host "Downloading the app..."
    try {
        Invoke-WebRequest -UseBasicParsing "$release/MamaUploader.exe" -OutFile $source
        Invoke-WebRequest -UseBasicParsing "$release/MamaUploader.exe.sha256" -OutFile "$source.sha256"
    } catch { Write-Host "The app could not be downloaded: $($_.Exception.Message)"; exit 1 }
    $want = ((Get-Content "$source.sha256" -Raw) -split '\s+')[0]
    if ((Get-FileHash $source -Algorithm SHA256).Hash -ne $want) { Write-Host "The downloaded app is damaged. Run this again."; exit 1 }
}

# WebView2 draws the window (FACTS W1): part of Windows 11, installed on most Windows 10 PCs.
$wv = $null
foreach ($k in @("HKLM:\SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                 "HKLM:\SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
                 "HKCU:\Software\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}")) {
    $v = (Get-ItemProperty -Path $k -Name pv -ErrorAction SilentlyContinue).pv
    if ($v -and $v -ne "0.0.0.0") { $wv = $v; break }
}
$os = (Get-CimInstance Win32_OperatingSystem).Caption

Stop-Uploader
New-Item -ItemType Directory -Force -Path $dir | Out-Null
Copy-Item $source $exe -Force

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

Start-Process -FilePath $exe -WorkingDirectory $dir

Write-Host ""
Write-Host "Mama Uploader is installed and waiting for the camera."
Write-Host "  App:       $exe"
Write-Host "  Starts with Windows: $lnk"
Write-Host "  Her icon on the desktop: $videos"
Write-Host "  Server:    $Server"
Write-Host "  Token:     $(if ($Token) { 'set' } elseif ((Get-Content $toml -Raw) -match 'device_token = \"\"') { 'NOT SET, run again with -Token' } else { 'kept from before' })"
Write-Host "  Windows:   $os"
Write-Host "  WebView2:  $(if ($wv) { $wv } else { 'not found in the registry; fine on Windows 11, else install it from https://developer.microsoft.com/microsoft-edge/webview2' })"
Write-Host "  Log:       $(Join-Path $dir 'mama_uploader.log')"
