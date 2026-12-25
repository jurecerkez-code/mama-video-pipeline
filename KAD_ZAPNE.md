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
| "Spajanje na ... nije uspjelo" | je li server upaljen i na istom internetu kao tvoj laptop, i je li adresa ona s njegovog ekrana (na serveru: `hostname -I`) |
| "Na toj adresi je prije bio drugi server" | ako si Ubuntu upravo ponovno instalirao, upiši DA |
| "Premalo mjesta" ili "Premalo memorije" | to računalo je preslabo: 16 GB memorije, najmanje 8, i 30 GB slobodno |
| "Stalo je na koraku ..." | najčešće je pukao internet usred skidanja. Ponovi dvoklik |
| "Google ne prima prijavu za mail" | nova lozinka za aplikacije na [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords), upiši je u postavke (dvoklik ih otvori ako nedostaju, inače `%LOCALAPPDATA%\mama-pipeline\.env`) |
| `[!!]` na popisu na kraju | iza njega piše što napraviti |
| dvaput stane na istom mjestu | na serveru `cd ~/mama-video-pipeline && hermes`, pa mu reci: "Postavljanje je stalo, pogledaj ~/mama-setup.log i objasni mi." |

## Mama javi da nešto ne ide

| Mama kaže | Što je | Što napraviti |
|---|---|---|
| "Spojila sam kameru i ništa" | na kameri nije dodirnula File Transfer | za 20 sekundi se otvori prozor koji joj to kaže. Ako se ne otvori: kabel van, kabel unutra |
| i dalje ništa | Windows ne vidi kameru, ili program ne radi | neka klikne zelenu jabuku **Nutricentar** na radnoj površini. Ako se program otvori, a kamera se ne vidi u File Exploreru: drugi kabel ili USB ulaz, pa čitač microSD kartica. Program karticu prepozna isto kao kameru |
| "Kliknem jabuku i ništa se ne otvori" | program je stao | neka klikne jednom i pričeka dvije minute: sam se ugasi i ponovno upali. Ako ne, neka ponovno pokrene laptop |
| "Snimke su sigurno spremljene na laptopu" | server ili internet trenutno ne odgovara | ništa, program ih pošalje sam čim se veza vrati. Ako traje danima: je li server upaljen (dolje) |
| "Ovaj laptop nije spojen na server" | server više ne poznaje taj laptop | na serveru `mamactl device add mama-laptop`, pa red koji ispiše upiši na njenom laptopu |
| "Jure ga gleda" | video je zadržan ili čeka da ga pustiš | `mamactl jobs`, pa dolje |
| "Snimke nisu kopirane do kraja" | kabel je izvađen usred kopiranja | neka spoji ponovno i pošalje još jednom |
| "Laptop ima malo slobodnog mjesta" | manje mjesta nego što snimke traže | oslobodi mjesto na laptopu. Svoje stare snimke program briše sam |
| nešto što je jučer radilo, danas ne radi | novi program je stigao noću, a ima grešku (`mamactl devices` piše verziju) | reci agentu: "vrati stari mamin program". On vrati staru verziju pod većim brojem, i ona joj sama stigne |

## Video nije stigao

```bash
mamactl jobs                 # zadnji poslovi i u kojem su stanju
mamactl show POSAO           # zašto je jedan od njih stao
```

| Stanje | Što znači | Što napraviti |
|---|---|---|
| posla nema | snimke nisu stigle na server | `mamactl devices`: kad se njen laptop zadnji put javio i što kod njega čeka |
| `received` do `rerender` | radi se | obično 40 do 90 minuta po videu, jedan za drugim |
| `held` | provjera je nešto našla, razlog piše | pogledaj video na linku iz maila. Ako je ipak dobar: `mamactl approve POSAO`. Ako nije: na stranici za pregled označi što ne valja, ili `mamactl retry POSAO` |
| `failed` | jedan korak nije uspio više puta | razlog piše u `mamactl show`. Nakon popravka `mamactl retry POSAO` |
| `checked` | video je gotov, mail nije otišao | server ga dva dana šalje sam. Popravi mail (dolje) ili `mamactl resend POSAO --to jure` |
| `done`, a mama ga ne vidi | način je `shadow` | klikni **Pusti mami** u mailu ili `mamactl release POSAO` |

| Razlog | Što napraviti |
|---|---|
| Nebius ili ključ | `mamactl test-llm`. Novi ključ upiši u postavke (dolje) |
| mail | `mamactl test-mail`. Ako Google odbija lozinku, napravi novu na [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) |
| serijal se ne može podijeliti | `mamactl show POSAO` ispiše što se čuje u kojoj snimci, pa na primjer `mamactl split POSAO "1,2 3 4"` |
| dvije različite teme u jednom slanju | jedan video je jedna tema. Neka mama pošalje svaku posebno |

**Promjena postavki na serveru:** `sudo nano /etc/mama-pipeline/.env`, spremi, pa `sudo systemctl restart mama-inbox mama-worker`. Bez drugog reda ništa se ne promijeni.

## Video je stigao, ali nije dobar

| Što ne valja | Što napraviti |
|---|---|
| jedna riječ, naslov, rez, glazba | mama to sama promijeni u programu, ili ti na linku iz maila. Svaki ispravak se zapiše i Hermes iz njih uči |
| ista greška u više videa | reci Hermesu: "predloži jedno pravilo iz ispravaka". Napravi prijedlog na GitHubu, ti ga spojiš |
| isprane boje | na kameri je uključen D-Log M ili HLG, vrati na normalnu boju |
| crne trake ili ležeći video | na kameri je 16:9, vrati na 9:16 |
| tih glas | mikrofon je bio isključen ili prazan |

## Server se ne javlja

| Provjeri | Što napraviti |
|---|---|
| je li upaljen, na punjaču i na kabelu do routera | neka mama ugasi pa upali. Sve se pokrene samo za par minuta |
| [Tailscale konzola](https://login.tailscale.com/admin/machines): je li `video-server` "Connected" | ako piše da je ključ istekao: tri točkice, Renew, pa Disable key expiry |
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
| `mamactl backup DATOTEKA.zip`, `mamactl restore DATOTEKA.zip` | kopija za novi server |
| `journalctl -u mama-worker -n 100` | zapis rada, kad treba više od ovoga |
