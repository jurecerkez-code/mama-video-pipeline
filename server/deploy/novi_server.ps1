# Jure's Windows laptop -> the new server (POSTAVLJANJE.md, part 1). Started by tools/novi_server.cmd.
# 1. looks whether the settings are complete (names only, never a value on the screen)
# 2. asks for the server's address and user, and gives the server this laptop's SSH key: its password is typed once
# 3. sends the settings, the music, the Croatian speech model and what the pipeline learned here
# 4. runs setup.sh there, in a session that survives a closed window: a second double click comes back to it, or starts it again
#    when it has stopped
$ErrorActionPreference = "Continue"     # every step below looks at its own result; with Stop, Windows PowerShell ends at any line ssh prints
$envFile = if ($env:MAMA_ENV) { $env:MAMA_ENV } else { Join-Path $env:LOCALAPPDATA "mama-pipeline\.env" }
$remember = Join-Path $env:LOCALAPPDATA "mama-pipeline\novi_server.txt"

function Stop-Here($text) { Write-Host ""; Write-Host $text -ForegroundColor Yellow; exit 1 }
function Setting($name) {
    $m = Select-String -Path $envFile -Pattern "^\s*$name\s*=\s*([^#]*)" | Select-Object -Last 1
    if ($m) { return $m.Matches[0].Groups[1].Value.Trim().Trim('"') }
    return ""
}
function Sent($what) { if ($LASTEXITCODE -ne 0) { Stop-Here "$what nije uspjelo. Je li server upaljen i na istoj mreži (ili na Tailscaleu)? Pokreni ponovno." } }

if (-not (Test-Path $envFile)) { Stop-Here "Nema postavki: $envFile. Uzmi .env.example iz repozitorija, popuni ga i spremi tamo." }
foreach ($c in @("ssh", "scp")) { if (-not (Get-Command $c -ErrorAction SilentlyContinue)) { Stop-Here "Nedostaje $c. Postavke, Aplikacije, Dodatne značajke, OpenSSH klijent." } }
$need = @("SMTP_USER", "SMTP_APP_PASSWORD", "MAIL_JURE", "MAIL_MOM", "NEBIUS_API_KEY", "LLM_TEXT_MODEL", "LLM_VISION_MODEL", "MAMA_MUSIC")
$missing = @($need | Where-Object { -not (Setting $_) })
if ($missing.Count) {
    Write-Host "U postavkama još nedostaje: $($missing -join ', ')"
    Write-Host "Otvaram datoteku. Upiši vrijednosti iza znaka =, spremi i zatvori."
    Start-Process notepad.exe -ArgumentList "`"$envFile`"" -Wait
    $missing = @($need | Where-Object { -not (Setting $_) })
    if ($missing.Count) { Stop-Here "I dalje nedostaje: $($missing -join ', '). Dopuni pa pokreni ponovno." }
}
$music = Setting "MAMA_MUSIC"
if (-not (Test-Path $music)) { Stop-Here "Nema datoteke s glazbom: $music" }
Write-Host "Postavke su potpune." -ForegroundColor Green

$last = if (Test-Path $remember) { Get-Content $remember -Raw } else { "" }
Write-Host "Adresa piše na ekranu servera. Ako ne piše, prijavi se na njemu i upiši: hostname -I"
$target = (Read-Host "Korisnik i adresa servera, npr. jure@192.168.1.50$(if ($last) { ". Enter za $($last.Trim())" })").Trim()
if (-not $target) { $target = $last.Trim() }
if ($target -notmatch '^[a-z_][\w-]*@[\w.-]+$') { Stop-Here "Treba oblik korisnik@adresa." }
$target | Set-Content $remember

$key = Join-Path $env:USERPROFILE ".ssh\id_ed25519"
if (-not (Test-Path $key)) {
    New-Item -ItemType Directory -Force -Path (Split-Path $key) | Out-Null
    & cmd /c "ssh-keygen -q -t ed25519 -N `"`" -f `"$key`""
}
$o = @("-i", $key, "-o", "StrictHostKeyChecking=accept-new", "-o", "ConnectTimeout=15")      # and -n where ssh needs no input, or it swallows what is typed ahead
$said = & ssh @o -n -o BatchMode=yes $target true 2>&1 | Out-String
if ($said -match "IDENTIFICATION HAS CHANGED") {      # ssh refuses a computer that is not the one it met at this address before
    Write-Host "Na toj adresi je prije bio drugi server. To je u redu samo ako si Ubuntu na njemu upravo ponovno instalirao."
    if ((Read-Host "Je li tako? Upiši DA").Trim() -ne "da") { Stop-Here "Ništa nije poslano." }
    $at = ($target -split "@")[1]
    & ssh-keygen -q -R $at 2>&1 | Out-Null
    & ssh @o -n -o BatchMode=yes $target true 2>$null
}
if ($LASTEXITCODE -ne 0) {
    Write-Host "Upiši lozinku servera (ne vidi se dok tipkaš). Ovaj laptop je poslije toga više ne treba."
    Get-Content "$key.pub" -Raw | & ssh @o $target "umask 077; mkdir -p ~/.ssh; tr -d '\r' >> ~/.ssh/authorized_keys"
    if ($LASTEXITCODE -ne 0) { Stop-Here "Spajanje na $target nije uspjelo. Je li lozinka točna? Je li server upaljen i na istoj mreži (ili na Tailscaleu)? Pokreni ponovno." }
    & ssh-keygen -q -R video-server 2>&1 | Out-Null      # a server that stood under this name before was another computer
}

& ssh @o -n $target "tmux has-session -t postavljanje 2>/dev/null && ! flock -n .mama-setup.lock true"
if ($LASTEXITCODE -eq 0) {
    Write-Host "Postavljanje još radi. Vraćam te na njega." -ForegroundColor Green
    & ssh @o -t $target "tmux attach -t postavljanje"
    exit 0
}

$copy = Get-ChildItem (Join-Path $env:USERPROFILE "Downloads") -Filter "mama-server-*.zip" -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
if ($copy) {        # from the Sunday mail: the new server then knows mom's laptop and everything the old one learned. Asked while he still sits here
    Write-Host "U Preuzimanjima je kopija starog servera: $($copy.Name)."
    if ((Read-Host "Vratiti je na ovaj server? Upiši DA, ili samo Enter ako ne").Trim() -eq "da") { & scp @o -q $copy.FullName "${target}:mama-server.zip"; Sent "Slanje kopije" }
}
Write-Host "Šaljem glazbu i postavke..."
& scp @o -q $music "${target}:mama-music.mp3"; Sent "Slanje glazbe"
$model = Setting "WHISPER_MODEL"
if ($model -and (Test-Path (Join-Path $model "model.bin"))) {
    & ssh @o -n $target "test -s /opt/mama-pipeline/whisper-hr/model.bin"
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Šaljem hrvatski model za slušanje (do 3 GB, nekoliko minuta)..."
        & ssh @o -n $target "rm -rf mama-whisper"
        & scp @o -r $model "${target}:mama-whisper"; Sent "Slanje modela"
    }
}
$data = Setting "DATA_DIR"; if (-not $data) { $data = Join-Path $env:LOCALAPPDATA "mama-pipeline\data" }
$learned = @("corrections.jsonl", "known_words.txt", "cameras.json" | ForEach-Object { Join-Path $data $_ } | Where-Object { Test-Path $_ })
if ($learned.Count) {
    & ssh @o -n $target "mkdir -p mama-learned"
    & scp @o -q @learned "${target}:mama-learned/"; Sent "Slanje bilježaka"
}
& scp @o -q (Join-Path $PSScriptRoot "setup.sh") "${target}:mama-setup.sh"; Sent "Slanje skripte"
& scp @o -q -p $envFile "${target}:mama.env"; Sent "Slanje postavki"      # last: setup.sh starts with it only when the rest is there. -p: secrets.sh asks which file is newer

& ssh @o -n $target "command -v tmux >/dev/null"
if ($LASTEXITCODE -eq 0) { Write-Host "Pokrećem postavljanje na serveru. Smiješ zatvoriti ovaj prozor, posao ide dalje; dvoklik te vraća na njega." -ForegroundColor Green }
else { Write-Host "Pokrećem postavljanje na serveru. Ne zatvaraj ovaj prozor dok ne piše Gotovo, oko sat vremena. Ako se prekine, dvoklik nastavlja." -ForegroundColor Green }
& ssh @o -t $target "sed -i 's/\r$//' mama-setup.sh; if command -v tmux >/dev/null; then tmux kill-session -t postavljanje 2>/dev/null; tmux new-session -s postavljanje 'bash mama-setup.sh; echo; echo Enter zatvara prozor; read x'; else bash mama-setup.sh; fi"
# over Tailscale it has the name video-server: met once here, so that `ssh jure@video-server` asks nothing later
& ssh @o -n -o BatchMode=yes "$(($target -split '@')[0])@video-server" true 2>&1 | Out-Null
