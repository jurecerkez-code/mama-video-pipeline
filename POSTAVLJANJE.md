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

**a) Ubuntu.** Stari laptop: [HANDOVER, dijelovi A i B](server/deploy/HANDOVER.md). Cijeli disk se briše. Mac mini iz 2012: isto, uz ovih šest razlika (još nije isprobano do kraja):

1. Treba ukupno **najmanje 8 GB RAM-a, najbolje 16**. SSD umjesto starog diska jako pomaže.
2. Spoji ekran, **USB tipkovnicu na kabel** i **mrežni kabel** od routera. Wi-Fi ne treba.
3. Drži **Alt (Option)** odmah nakon paljenja i odaberi **EFI Boot**. To je USB stick.
4. Ubuntu obriše cijeli disk. Prije toga pitaj čiji su podaci na njemu.
5. Ako se poslije sam ne upali Ubuntu, opet drži Alt i odaberi **EFI Boot** bez sticka.
6. Da se upali sam nakon nestanka struje, na kraju zalijepi:

   ```bash
   printf '[Unit]\nDescription=Mac mini turns on after a power cut\n[Service]\nType=oneshot\nExecStart=/usr/bin/setpci -s 0:1f.0 0xa4.b=0\n[Install]\nWantedBy=multi-user.target\n' | sudo tee /etc/systemd/system/mac-power-on.service
   sudo systemctl enable --now mac-power-on
   ```

   Zatim izvuci struju i vrati je. Mora se upaliti sam. To vrijedi samo za Mac mini s Intelovim čipom iz tih godina.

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
