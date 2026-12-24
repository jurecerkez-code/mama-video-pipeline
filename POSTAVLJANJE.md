# Postavljanje: server i mamin laptop

Dva računala, jedan redoslijed: **prvo server, onda mamin laptop.** Radi se jednom.

| Računalo | Što radi | Što se stavlja |
|---|---|---|
| **Server** (rabljeni ThinkPad) | montira videe, radi 24/7 | Ubuntu, Tailscale, Hermes, ovaj repo |
| **Mamin laptop** (Windows) | šalje snimke, prima gotove videe | Tailscale i jedan program, Nutricentar |
| **Tvoj laptop** | na njemu se razvija i proba | ništa novo |

## Prije nego kreneš

- [ ] Na GitHubu postoji izdanje aplikacije: [Releases](https://github.com/jurecerkez-code/mama-video-pipeline/releases). Novo nastaje samo, čim se promijeni broj verzije programa.
- [ ] Na tvom laptopu je popunjen `.env`, uključujući Gmail lozinku za aplikacije.
- [ ] Na tvom laptopu radi Tailscale.

## 1. Server

**a) Laptop i Ubuntu.** Kupi rabljeni **ThinkPad** (serije T, L ili X, 2016. ili noviji) s **16 GB RAM-a** (8 GB je najmanje) i **SSD-om od 256 GB** ili većim. Stanje ekrana i tipkovnice nije važno. Zatim [HANDOVER, dijelovi A i B](server/deploy/HANDOVER.md): USB stick, Ubuntu se instalira sam. Cijeli disk se briše.

- Spoji ga **mrežnim kabelom** na router i ostavi na punjaču.
- **Baterija:** punjenje samo stane na 80 %. To namjesti instalacija, ti ne diraš ništa. Vidi se u `mamactl health`: „puni do 80 %". Ako piše „bez ograničenja punjenja", izvadi bateriju ako se može vaditi.
- Poklopac smije biti zatvoren. Laptop ne ide u san.

**b) Na serveru** zalijepi ovo. Tailscale ispiše link, otvori ga na mobitelu:

```bash
sudo apt update && sudo apt install -y git curl
git clone https://github.com/jurecerkez-code/mama-video-pipeline ~/mama-video-pipeline
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale ip -4
```

Zadnji red je adresa servera. Treba ti u sljedećem koraku.

**c) Na svom laptopu**, u PowerShellu, pošalji postavke i glazbu. Zamijeni `KORISNIK` i `ADRESA`:

```powershell
$e = "$env:LOCALAPPDATA\mama-pipeline\.env"
$m = (Select-String $e -Pattern '^MAMA_MUSIC=(.+)$').Matches[0].Groups[1].Value.Trim()
scp $e KORISNIK@ADRESA:mama.env
scp $m KORISNIK@ADRESA:mama-music.mp3
```

**d) Opet na serveru:**

```bash
sudo ~/mama-video-pipeline/server/deploy/secrets.sh --from ~/mama.env
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash -s -- --skip-browser
source ~/.bashrc
hermes model
cd ~/mama-video-pipeline && hermes
```

**e) Hermesu reci samo ovo:**

```
This machine is the new server of my mama video pipeline. Read AGENTS.md and
server/deploy/HANDOVER.md, part D, and do it until every check passes. Never
read, print or copy /etc/mama-pipeline/.env. Report to me in Croatian.
```

Kad završi, mora pisati `Hermes: ready` i `Music: ready`.

**f) U [Tailscale konzoli](https://login.tailscale.com/admin/machines)**, za server:

- [ ] ime `video-server` i oznaka `tag:video-server` (oznake i pravilo pristupa: [SETUP, dio 2](docs/SETUP.md#2-tailscale-15-min))
- [ ] tri točkice, **Disable key expiry**. Bez toga se veza prekine nakon 180 dana.

## 2. Mamin laptop

**a)** Instaliraj Tailscale s tailscale.com i prijavi se svojim računom. U konzoli mu daj oznaku `tag:mama-laptop` i uključi **Disable key expiry**. S pravilom iz SETUP-a taj laptop vidi samo server, i to samo vrata 8787.

**b) Na serveru:**

```bash
mamactl device add mama-laptop
```

Ispiše jedan red za kopiranje.

**c) Na maminom laptopu** otvori PowerShell i zalijepi taj red. Skine program, provjeri ga, stavi ikonu **Nutricentar** na radnu površinu i otvori ga.

## 3. Provjera

- [ ] Klik na ikonu Nutricentar otvara aplikaciju.
- [ ] Jedna kratka snimka se pošalje i vrati gotova, uz zvuk.
- [ ] Jedna promjena naslova se vrati kao verzija 2.
- [ ] Server se ugasi i upali, i sve radi samo.
- [ ] Iz Berlina, s tvog laptopa, `ssh KORISNIK@video-server` otvara server.

Dok je način rada `shadow`, video prvo gledaš ti i puštaš ga mami. Kad pet zaredom bude dobrih: `mamactl mode auto`.

## 4. Poslije, iz Berlina

| Što želiš | Što napraviš |
|---|---|
| Nova verzija servera | Ništa. Spojiš izmjenu na GitHubu, server je noću uzme sam, isproba i vrati staru ako ne radi. |
| Nova verzija maminog programa | Ništa. Čim se promijeni broj verzije, program se složi i isproba na Windowsima, server ga uzme, a mamin laptop ga zamijeni kad ga ne koristi. |
| Videi idu ravno mami | `mamactl mode auto`, natrag: `mamactl mode shadow` |
| Serijal je zadržan | `mamactl show POSAO` ispiše što se čuje u kojoj snimci, pa `mamactl split POSAO "1,2 3 4"` |
| Zadržan video je ipak dobar | `mamactl approve POSAO` |
| Mail nije stigao | `mamactl resend POSAO --to jure` |
| Model ne odgovara | `mamactl test-llm` |
