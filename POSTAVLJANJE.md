# Postavljanje: server i mamin laptop

Dva računala, jedan redoslijed: **prvo server, onda mamin laptop.** Radi se jednom.

| Računalo | Što radi | Što se stavlja |
|---|---|---|
| **Server** (stari laptop ili Mac mini) | montira videe, radi 24/7 | Ubuntu, Tailscale, Hermes, ovaj repo |
| **Mamin laptop** (Windows) | šalje snimke, prima gotove videe | Tailscale i jedan program, Nutricentar |
| **Tvoj laptop** | na njemu se razvija i proba | ništa novo |

## Prije nego kreneš

- [ ] Na GitHubu postoji barem jedno izdanje aplikacije: [Releases](https://github.com/jurecerkez-code/mama-video-pipeline/releases). Bez njega mamin laptop nema što skinuti.
- [ ] Na tvom laptopu je popunjen `.env`, uključujući Gmail lozinku za aplikacije.
- [ ] Na tvom laptopu radi Tailscale.

## 1. Server

**a) Ubuntu.** Stari laptop: [HANDOVER, dijelovi A i B](server/deploy/HANDOVER.md). Cijeli disk se briše. Mac mini iz 2018. treba posebnu verziju Ubuntua za Mac s T2 čipom (t2linux.org) i isključen Secure Boot; to na našem sustavu još nije isprobano.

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

## 2. Mamin laptop

**a)** Instaliraj Tailscale s tailscale.com i prijavi se svojim računom.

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

Dok je način rada `shadow`, video prvo gledaš ti i puštaš ga mami. Kad pet zaredom bude dobrih: `mamactl mode auto`.
