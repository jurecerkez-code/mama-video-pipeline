# Jure's laptop only, until Block 5.2 builds MamaUploader.exe and install.ps1:
# start Mama Uploader with Windows, without a console window, so plugging in the camera (or the test stick) opens it.
#   powershell -ExecutionPolicy Bypass -File install-dev.ps1           install and start now
#   powershell -ExecutionPolicy Bypass -File install-dev.ps1 -Stop     stop the running app
#   powershell -ExecutionPolicy Bypass -File install-dev.ps1 -Remove   stop it and no longer start it with Windows
param([switch]$Stop, [switch]$Remove)

$client = Split-Path -Parent $MyInvocation.MyCommand.Path
$pyw = Join-Path $client '.venv\Scripts\pythonw.exe'
$lnk = Join-Path ([Environment]::GetFolderPath('Startup')) 'Mama Uploader (dev).lnk'

function Stop-Uploader {
    Get-CimInstance Win32_Process -Filter "Name = 'pythonw.exe' OR Name = 'python.exe'" |
        Where-Object { $_.CommandLine -match 'mama_uploader' -and $_.CommandLine -notmatch '--demo|--check' } |
        ForEach-Object { Stop-Process -Id $_.ProcessId -Force; Write-Host "Stopped Mama Uploader (process $($_.ProcessId))" }
}

if ($Stop -or $Remove) {
    Stop-Uploader
    if ($Remove -and (Test-Path $lnk)) { Remove-Item $lnk; Write-Host "It no longer starts with Windows." }
    exit
}

if (-not (Test-Path $pyw)) {
    Write-Host "First run in this folder:  py -3.12 -m venv .venv  and  .venv\Scripts\pip install -r requirements.txt"
    exit 1
}

$shell = New-Object -ComObject WScript.Shell
$s = $shell.CreateShortcut($lnk)
$s.TargetPath = $pyw
$s.Arguments = '-m mama_uploader --background'
$s.WorkingDirectory = $client
$s.Description = 'Mama Uploader (dev): opens when the camera is plugged in'
$s.Save()
Write-Host "Starts with Windows: $lnk"

Stop-Uploader
Start-Process -FilePath $pyw -ArgumentList '-m', 'mama_uploader', '--background' -WorkingDirectory $client
Write-Host "Running in the background. Plug in the camera or the test stick. Log: $env:LOCALAPPDATA\MamaUploader\mama_uploader.log"
