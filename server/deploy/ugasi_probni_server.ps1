# Jure's Windows laptop was the server while everything was built. Once the real one runs, this ends that: two servers would both
# answer, and the copies of mom's clips here would stay for ever. Started by tools/ugasi_probni_server.cmd. Safe to run again.
$ErrorActionPreference = "Continue"
$ours = 'mamactl\.py|inbox_dev\.cmd|uploader_dev\.cmd|mama_uploader|run_uploader\.py'

# 1. nothing of it starts with Windows any more
$shell = New-Object -ComObject WScript.Shell
Get-ChildItem ([Environment]::GetFolderPath("Startup")) -ErrorAction SilentlyContinue | ForEach-Object {
    $what = if ($_.Extension -eq ".lnk") { $l = $shell.CreateShortcut($_.FullName); "$($l.TargetPath) $($l.Arguments)" } elseif ($_.Extension -in ".cmd", ".bat", ".vbs") { Get-Content $_.FullName -Raw } else { "" }
    if ("$($_.Name) $what" -match "$ours|MamaUploader\.exe|Mama Uploader") { Remove-Item $_.FullName; Write-Host "Više se ne pali s Windowsima: $($_.Name)" }
}

# 2. what runs now stops; the loops of the .cmd files first, or they would start it again
Get-CimInstance Win32_Process | Where-Object { $_.ProcessId -ne $PID -and $_.CommandLine -match $ours } | Sort-Object { $_.Name -ne "cmd.exe" } | ForEach-Object {
    Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue; Write-Host "Zaustavljeno: $($_.Name) ($($_.ProcessId))"
}
Get-Process MamaUploader -ErrorAction SilentlyContinue | Stop-Process -Force

# 3. the trial videos, only when he says so
$data = Join-Path $env:LOCALAPPDATA "mama-pipeline\data"
if (Test-Path $data) {
    $gb = [math]::Round((Get-ChildItem $data -Recurse -File -ErrorAction SilentlyContinue | Measure-Object Length -Sum).Sum / 1e9, 1)
    Write-Host ""
    Write-Host "U mapi $data su probni videi i kopije maminih snimaka: $gb GB."
    Write-Host "Pravi server ih ne treba. Snimke koje želiš zadržati prvo kopiraj negdje drugdje."
    if ((Read-Host "Obrisati ih zauvijek? Upiši DA").Trim() -ceq "DA") { Remove-Item $data -Recurse -Force; Write-Host "Obrisano." } else { Write-Host "Ostaju." }
}
Write-Host ""
Write-Host "Gotovo. Ovaj laptop više nije server. Postavke su ostale u $(Join-Path $env:LOCALAPPDATA 'mama-pipeline\.env')."
