# Kad zapne

Prvo ovo, s bilo kojeg tvog računala s Tailscaleom:

```bash
ssh jure@video-server
mamactl check
```

Svaki dio servera se stvarno upotrijebi jednom: model, Hermes, mail, grafike, servisi, mamin laptop. `[!!]` je ono što treba popraviti, i piše kako. Ako ti se ne da: `cd ~/mama-video-pipeline && hermes`, pa mu reci što se događa. On zna čitati ove iste stvari i smije sam gledati, a pita prije nego nešto promijeni.

**Snimke su sigurne u svakom od ovih slučajeva.** Ostaju na kameri i na maminom laptopu dok ih server ne potvrdi.

## Postavljanje servera je stalo

Lijek je uvijek isti: popravi ono što piše i ponovi dvoklik na `tools\novi_server.cmd`. Nastavi gdje je stalo, a napravljeno preskoči.

| Piše | Što napraviti |
|---|---|
| Ubuntu ne nađe disk, ili spominje RST ili RAID | u BIOS-u servera (F1 ili F2 pri paljenju), pod Storage ili SATA, prebaci **RAID** ili **Intel RST** na **AHCI**. Onda opet od sticka |
| "Spajanje na ... nije uspjelo" | je li server upaljen i na istom internetu kao tvoj laptop, i je li adresa ona s njegovog ekrana (na serveru: `hostname -I`) |
| "Na toj adresi je prije bio drugi server" | ako si Ubuntu upravo ponovno instalirao, upiši DA. Ako je stari već bio na Tailscaleu, obriši ga u [konzoli](https://login.tailscale.com/admin/machines), da novi dobije njegovo ime |
| "Premalo mjesta" ili "Premalo memorije" | to računalo je preslabo: 16 GB memorije, najmanje 8, i 30 GB slobodno |
| "Stalo je na koraku ..." | najčešće je pukao internet usred skidanja. Ponovi dvoklik |
| "Google ne prima prijavu za mail" | nova lozinka za aplikacije na [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), upiši je u postavke (dvoklik ih otvori ako nedostaju, inače `%LOCALAPPDATA%\mama-pipeline\.env`) |
| `[!!]` na popisu na kraju | iza njega piše što napraviti |
| dvaput stane na istom mjestu | na serveru `cd ~/mama-video-pipeline && hermes`, pa mu reci: "Postavljanje je stalo, pogledaj ~/mama-setup.log i objasni mi." |

## Postavljanje maminog laptopa je stalo

| Piše | Što napraviti |
|---|---|
| "Could not resolve hostname video-server" | Tailscale na njenom laptopu nije spojen. Ikona dolje kraj sata mora pisati **Connected** |
| "Ovaj kod ne vrijedi" | na serveru napravi novi, `mamactl device add mama-laptop`, i zalijepi red koji ispiše |
| "Najčešće ga zaustavi antivirus" | Avast, AVG i slični ne vjeruju novom programu koji nema plaćeni potpis. Otvori taj antivirus, dodaj iznimku za mapu koja piše u prozoru, i ponovi isti red |
| "Windows ga blokira (Smart App Control)" | Start, upiši `Smart App Control`, odaberi **Isključeno**, pa ponovi isti red |
| "Server ... se ne javlja" | server je ugašen, ili Tailscale na jednom od njih nije spojen |

## Mama javi da nešto ne ide

| Mama kaže | Što je | Što napraviti |
|---|---|---|
| "Spojila sam kameru i ništa" | kamera nije upaljena, ili na njoj nije dodirnula Transfer | za 20 sekundi se otvori prozor koji joj kaže što dodirnuti. Ako se ne otvori: neka upali kameru, izvadi kabel i spoji ga ponovno, u samu kameru, ne u dršku s baterijom |
| i dalje ništa | Windows ne vidi kameru, ili program ne radi | neka klikne zelenu jabuku **Nutricentar** na radnoj površini. Ako se program otvori, a kamera se ne vidi u File Exploreru: drugi kabel ili USB ulaz, pa čitač microSD kartica. Program karticu prepozna isto kao kameru |
| "Kliknem jabuku i ništa se ne otvori" | program je stao | neka klikne jednom i pričeka dvije minute: sam se ugasi i ponovno upali. Ako ne, neka ponovno pokrene laptop |
| "Snimke su sigurno spremljene na laptopu" | server ili internet trenutno ne odgovara | ništa, program ih pošalje sam čim se veza vrati. Ako traje danima: je li server upaljen (dolje) |
| "Ovaj laptop nije spojen na server" | server više ne poznaje taj laptop | na serveru `mamactl device add mama-laptop`, pa red koji ispiše upiši na njenom laptopu |
| "Jure ga gleda" | video je zadržan ili čeka da ga pustiš | otvori link iz zadnjeg maila. Ako ga nemaš: `mamactl jobs`, pa dolje |
| "Snimke nisu kopirane do kraja" | kabel je izvađen usred kopiranja | neka spoji ponovno i pošalje još jednom |
| "Laptop ima malo slobodnog mjesta" | manje mjesta nego što snimke traže | oslobodi mjesto na laptopu. Svoje stare snimke program briše sam |
| nešto što je jučer radilo, danas ne radi | novi program je stigao noću, a ima grešku (`mamactl devices` piše verziju) | reci agentu: "vrati stari mamin program". On vrati staru verziju pod većim brojem, i ona joj sama stigne |

## Video nije stigao

```bash
mamactl jobs                 # zadnji videi, svaki u jednom redu: kad, broj posla, što se s njim događa
mamactl show POSAO           # zašto je jedan od njih stao (POSAO je onaj dugi broj, samo ga kopiraj)
```

| Piše | Što znači | Što napraviti |
|---|---|---|
| tog videa nema | snimke nisu stigle na server | `mamactl devices`: kad se njen laptop zadnji put javio i što kod njega čeka |
| čeka na red, slušam što govori, slažem video i slično | radi se | obično 40 do 90 minuta po videu, jedan za drugim |
| **zadržan** | provjera je nešto našla, razlog piše | otvori link iz maila i pogledaj ga. Ako je ipak dobar: **Dobar je, pošalji mami**. Ako nije: označi što ne valja, pa **Napravi novu verziju**. Ako je starija bila bolja, na njenoj kartici **Ostavi v1**. Bez maila: `mamactl approve POSAO` ili `mamactl retry POSAO` |
| **nije uspio** | jedan korak nije prošao više puta | razlog piše u `mamactl show`. Nakon popravka `mamactl retry POSAO` |
| gotov, mail nije otišao | video je u njenom programu, samo mail ne ide | server ga dva dana šalje sam. Popravi mail (dolje) ili `mamactl resend POSAO` |
| gotov, a mama ga ne vidi | način je `shadow` | klikni **Pusti mami** na linku iz maila, ili `mamactl release POSAO` |
| podijeljen na dijelove | serijal: svaki dio ima svoj red, s -1, -2 na kraju | ništa, gledaj dijelove |

| Razlog | Što napraviti |
|---|---|
| Nebius ili ključ | `mamactl test-llm`. Novi ključ upiši u postavke (dolje), Hermes ga onda dobije sam |
| mail | `mamactl test-mail`. Ako Google odbija lozinku, napravi novu na [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) |
| serijal se ne može podijeliti | `mamactl show POSAO` ispiše što se čuje u kojoj snimci, pa na primjer `mamactl split POSAO "1,2 3 4"` |
| dvije različite teme u jednom slanju | jedan video je jedna tema. Neka mama pošalje svaku posebno |

**Promjena postavki na serveru:** `sudo nano /etc/mama-pipeline/.env`, promijeni red, spremi s Ctrl+O i Enter, izađi s Ctrl+X, pa `sudo systemctl restart mama-inbox mama-worker`. Bez druge naredbe se ništa ne promijeni. Isto upiši i na svom laptopu, u `%LOCALAPPDATA%\mama-pipeline\.env`: odande ih uzme novi server ako se ovaj ikad pokvari.

## Video je stigao, ali nije dobar

| Što ne valja | Što napraviti |
|---|---|
| titlovi idu ispred ili iza njenog glasa | server to mjeri i takav video zadrži za tebe: pogledaj ga i odluči. Ako ipak prođe: `mamactl check`, u redu o titlovima mora pisati `[OK]` |
| jedna riječ, naslov, rez, glazba | mama to sama promijeni u programu, ili ti na linku iz maila. Svaki ispravak se zapiše i Hermes iz njih uči |
| ista greška u više videa | reci agentu na svom laptopu: "predloži jedno pravilo iz ispravaka na serveru". Napravi prijedlog na GitHubu, ti ga spojiš |
| isprane boje | na kameri je uključen D-Log M ili HLG, vrati na normalnu boju |
| crne trake ili ležeći video | na kameri je 16:9, vrati na 9:16 |
| tih glas | mikrofon je bio isključen ili prazan |

## Server se ne javlja

| Provjeri | Što napraviti |
|---|---|
| je li upaljen, na punjaču i na kabelu do routera | neka mama ugasi pa upali. Sve se pokrene samo za par minuta |
| [Tailscale konzola](https://login.tailscale.com/admin/machines): je li `video-server` "Connected" | ako kraj njega piše Expired: tri točkice, **Temporarily extend key** (vrijedi pola sata), pa odmah **Disable key expiry** |
| pun disk | `mamactl maintenance --apply` oslobodi odmah. Server ionako prije toga sam prestane primati nove snimke, a program ih čuva |
| pokvaren je | [POSTAVLJANJE, dio 5](POSTAVLJANJE.md#5-ako-se-server-pokvari). Mamin laptop se ne dira |

## Naredbe na serveru

| Naredba | Što radi |
|---|---|
| `mamactl check` | isproba svaki dio i kaže što ne valja |
| `mamactl jobs`, `mamactl show POSAO` | što se radi, i zašto je nešto stalo |
| `mamactl devices` | mamin laptop: verzija, što čeka, slobodno mjesto |
| `mamactl retry POSAO` | ponovno od mjesta gdje je stalo |
| `mamactl approve POSAO`, `mamactl release POSAO` | pošalji zadržan video, pusti ga mami |
| `mamactl delete POSAO --da` | obriši jedan video zauvijek |
| `mamactl mode shadow` ili `auto` | gotov video prvo tebi, ili ravno mami |
| `mamactl health` | cijeli izvještaj koji inače stigne nedjeljom |
| `mamactl test-mail --to mom` | proba maila mami. Bez `--to mom` ide tebi |
| `journalctl -u mama-worker -n 100` | zapis rada, kad treba više od ovoga |
