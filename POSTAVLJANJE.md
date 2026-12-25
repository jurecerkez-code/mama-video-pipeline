# Postavljanje: server i mamin laptop

Dva računala, jedan redoslijed: **prvo server, onda mamin laptop.** Radi se jednom. Ako negdje stane, isti korak pokreneš još jednom: nastavi tamo gdje je stao.

| Računalo | Što radi | Što se na njega stavlja |
|---|---|---|
| **Server**: stari laptop ili mini računalo | montira videe, dan i noć | Ubuntu, a sve ostalo se instalira samo |
| **Mamin laptop** (Windows) | šalje snimke, prima gotove videe | Tailscale i jedan program, Nutricentar |
| **Tvoj laptop** (Windows) | serveru pošalje postavke | ništa novo |

Koliko traje: server oko 2 sata (tvog posla je 20 minuta, ostalo je čekanje), mamin laptop oko 45 minuta, prva prava proba još 2 do 3 sata, jer se jedan video radi sat ili više.

## Prije puta

- [ ] **Računalo za server:** 16 GB memorije (RAM), SSD od barem 256 GB, Intel ili AMD procesor iz 2016. ili noviji. Ekran, tipkovnica i baterija ne moraju biti dobri. S 8 GB radi, ali sporije, i duga snimka može zapeti. Windows na njemu se briše, zato s njega prije spremi što ti treba. Ako ima dva diska, server ide na SSD, a drugi se ne dira.
- [ ] **USB stick** od 8 GB ili više (i on se briše) i **mrežni kabel** do routera. Ako taj laptop nema utor za mrežni kabel, treba i USB adapter za mrežu.
- [ ] **Gmail lozinka za aplikacije**, za slanje mailova. Na [myaccount.google.com/apppasswords](https://myaccount.google.com/apppasswords) napravi novu i nazovi je `mama-pipeline`. Radi samo ako je na računu uključena potvrda u dva koraka. Najbolje je napraviti novi Gmail samo za slanje: ta lozinka stoji na serveru i otvara cijeli račun.
- [ ] **Mamina mail adresa.**
- [ ] **Tailscale** na tvom laptopu, a na mobitelu ako ćeš i tamo gledati videe.
- [ ] **Kamera spremna za snimanje.** Jednom ju spoji s mobitelom u aplikaciji **DJI Mimo** i aktiviraj, bez toga ne radi. U njoj mora biti **microSD kartica** (ne dolazi uvijek u kutiji), a uz nju kabel iz kutije.
- [ ] **[Kartica s četiri koraka](docs/MAMA_KARTICA.md)**, isprintana.
- [ ] **Postavke na tvom laptopu.** U File Exploreru gore, u traku s adresom, upiši `%USERPROFILE%\mama-video-pipeline\tools`. Prvo dvoklik na `tools\update_laptop.cmd`, da na laptopu bude zadnja verzija (prvi put skida oko 1,3 GB, nekoliko minuta). Onda dvoklik na `tools\novi_server.cmd`. Program sam pogleda jesu li postavke potpune i otvori datoteku ako nešto nedostaje. Kad pita za adresu servera, zasad ga zatvori.
- [ ] **Mamin laptop**, pitaj je preko telefona: Start, upiši `Smart App Control`. Ako piše **Uključeno**, Windows ne pušta programe koje ne poznaje, pa ni naš: isključi ga. Ako ga nema ili piše Isključeno ili Procjena, sve je u redu. Onda Start, upiši `Aktivacija`: ako kraj izdanja Windowsa piše **S mode**, taj laptop prima samo programe iz Microsoft Storea. Na istoj stranici se iz toga izađe, besplatno i zauvijek.

GitHub račun ti ne treba ni na serveru ni na maminom laptopu, repozitorij je javan.

## 1. Server

**a) USB stick (na tvom laptopu, 20 minuta)**

1. Skini **Ubuntu Server 24.04 LTS** s [releases.ubuntu.com/24.04](https://releases.ubuntu.com/24.04/) (datoteka koja završava na `live-server-amd64.iso`, a ako ih je više, ona s najvećim brojem). Stranica ubuntu.com prvo nudi noviji 26.04, njega nemoj.
2. Skini [Rufus](https://rufus.ie) i njime napravi stick od te datoteke. Ako pita ISO ili DD, odaberi **ISO**.
3. Na stick kopiraj jednu datoteku s tvog laptopa: `autoinstall.yaml` iz mape `%USERPROFILE%\mama-video-pipeline\server\deploy`. Mora stajati pokraj mape `casper`. Ništa u njoj ne mijenjaj. U njoj nema lozinke.

**b) Ubuntu (na budućem serveru, 30 minuta)**

1. Punjač, mrežni kabel i stick u računalo. Druge USB diskove izvadi.
2. Upali ga i odmah pritišći tipku za izbor pokretanja (Lenovo i Dell F12, HP F9). Odaberi stick, pa "Try or Install Ubuntu Server".
3. Nakon minute ili dvije otvori se crni ekran s naslovom **"Profile configuration"**. Upiši svoje ime, ime servera **`video-server`**, korisnika `jure`, i dva puta istu, **dugačku** lozinku. Lozinku odmah spremi negdje sa strane. Tipkovnica je hrvatska, sa z i y na našim mjestima. Tipkom Tab dođi do **Done**, pa Enter.
4. Pita **"Confirm destructive action"**. Dotad na disku još ništa nije promijenjeno. Strelicom dolje odaberi **Continue**, pa Enter. Od tog trenutka se cijeli disk briše.
5. Čekaj 10 do 20 minuta, dok gore ne piše **"Installation complete!"**. Strelicom dolje odaberi **Reboot Now**, pa Enter. Kad ti kaže da izvadiš stick ("remove the installation medium"), izvadi ga i pritisni Enter.
6. Na kraju piše "Mamin server. Adresa:" i **adresa servera**, na primjer `192.168.1.50`. Tu se ne moraš prijaviti, sve ostalo ide s tvog laptopa.

> Ako prvo pita za jezik, instalacija nije našla `autoinstall.yaml` na sticku. Možeš i tako: odaberi English, tipkovnica Croatian, Ubuntu Server, mreža preko kabela, cijeli disk **bez kvačice na LVM**, ime servera `video-server`, i stavi kvačicu na **Install OpenSSH server**. Sve ostalo samo potvrdi. Adresa tada ne piše na ekranu: prijavi se i upiši `hostname -I`, prva je ona koju trebaš.

**c) Sve ostalo (s tvog laptopa, 5 minuta posla i oko sat čekanja)**

Tvoj laptop mora biti na istom internetu kao server. Dvoklik na **`tools\novi_server.cmd`** i upiši `jure@ADRESA` s ekrana servera.

1. Traži lozinku servera dva puta: prvi put da se spoji, drugi put da smije instalirati. Dok tipkaš, ništa se ne vidi. To je normalno.
2. Ispiše link za Tailscale. Otvori ga i prijavi se svojim računom.
3. Dalje radi sam: postavke, glazba, Hermes, programi, model za slušanje. Smiješ zatvoriti prozor, posao ide dalje, a novi dvoklik te vrati na njega. Ako stane, isti dvoklik nastavi gdje je stalo ([popis najčešćih razloga](KAD_ZAPNE.md#postavljanje-servera-je-stalo)).
4. Na kraju sam provjeri svaki dio i ispiše popis. `[OK]` je u redu, `[!!]` treba popraviti, `[--]` radi i bez toga, ali dobro je znati. Na mail ti stigne proba.

Od sada na svom laptopu možeš u Terminal upisati `ssh jure@video-server` i pisati naredbe serveru, od bilo kuda. Kraj je `exit`.

**d) Još tri stvari rukom**

- [ ] [Tailscale konzola](https://login.tailscale.com/admin/machines), kraj `video-server` tri točkice, **Disable key expiry**. Bez toga se veza prekine nakon 180 dana.
- [ ] U BIOS-u servera uključi opciju da se računalo samo upali kad se vrati struja ("After Power Loss", "AC Recovery" ili slično). Laptop s dobrom baterijom to ne treba, njega kratki nestanak struje ni ne ugasi.
- [ ] Na [healthchecks.io](https://healthchecks.io) napravi besplatnu provjeru s razmakom od 1 sata. Tako dobiješ mail i kad se cijeli server ugasi. Adresu koju ti da upiši na serveru: `sudo nano /etc/mama-pipeline/.env`, iza `HEALTHCHECK_URL=`, spremi s Ctrl+O i Enter, izađi s Ctrl+X, pa `sudo systemctl restart mama-worker`.

Poklopac smije biti zatvoren i server ne ide u san. Baterija se sama puni samo do 80 %. Ako na popisu piše "bez ograničenja punjenja", izvadi je ako se može vaditi.

### A Hermes?

Njega instalira isti dvoklik, u petom od sedam koraka, i od tada zna sve o ovom serveru. Otvori drugi prozor, upiši `ssh jure@ADRESA`, pa `cd ~/mama-video-pipeline && hermes`, i pitaj ga što se događa.

Ako želiš krenuti od njega, prije dvoklika, na novom računalu upiši redom:

```bash
curl -fsSL https://hermes-agent.nousresearch.com/install.sh | bash
git clone https://github.com/jurecerkez-code/mama-video-pipeline.git ~/mama-video-pipeline
cd ~/mama-video-pipeline && ~/.local/bin/hermes
```

Prvi red traži lozinku tog računala, pa pita odakle mu model: odaberi *Use my own API key*, zatim *Nebius Token Factory*, i zalijepi isti ključ koji je u postavkama (`NEBIUS_API_KEY`). Na ostala pitanja samo Enter. Onda mu reci:

```
Ti si novi laptop i trebaš postati mamin server. Pročitaj AGENTS.md i postavi se.
```

On pogleda što nedostaje, vodi te kroz ona dva dvoklika na tvom laptopu, prati zapis i objasni ako nešto stane. Lozinku i prijavu na Tailscale upisuješ ti, nikad u razgovor s njim.

## 2. Mamin laptop

**a) Tailscale.** Skini ga s [tailscale.com/download](https://tailscale.com/download), prijavi se **svojim** računom. U konzoli i njemu uključi **Disable key expiry**.

**b) Program.** Sve na njenom laptopu, u jednom prozoru: desni klik na Start, pa **Terminal** (ili Windows PowerShell). Prvo se prijavi na server:

```
ssh jure@video-server
```

Prvi put pita smije li, upiši `yes`, pa lozinku servera. Onda:

```
mamactl device add mama-laptop
exit
```

Prva naredba ispiše jedan red, od `irm` do `iex`. Označi ga mišem, desni klik ga kopira, još jedan desni klik ga zalijepi, pa Enter. Skine program, provjeri ga, stavi ikonu **Nutricentar** (zelena jabuka) na radnu površinu i otvori ga. Program se otvori preko crnog prozora, a u njemu (Alt+Tab) moraju pisati tri puta `[OK]`.

**c) Neka njen laptop vidi samo server.** U Tailscale konzoli otvori [Access controls](https://login.tailscale.com/admin/acls), pa karticu **JSON editor**. Sve što tamo piše kopiraj u Blok za pisanje i spremi, za svaki slučaj. Onda to obriši, zalijepi ovo i spremi:

```jsonc
{
  "tagOwners": {
    "tag:video-server": ["autogroup:admin"],
    "tag:mama-laptop":  ["autogroup:admin"]
  },
  "grants": [
    // ti, na svim svojim uređajima: sve kao i dosad
    { "src": ["autogroup:member"], "dst": ["*"], "ip": ["*"] },
    // mamin laptop: samo vrata za slanje snimaka
    { "src": ["tag:mama-laptop"], "dst": ["tag:video-server"], "ip": ["tcp:8787"] }
  ],
  "ssh": [
    { "action": "check", "src": ["autogroup:member"], "dst": ["autogroup:self"], "users": ["autogroup:nonroot", "root"] }
  ]
}
```

Zatim u popisu uređaja, tri točkice pa **Edit tags**: serveru daj oznaku `tag:video-server`, a maminom laptopu `tag:mama-laptop`. Provjeri da kod oba i dalje piše da im ključ ne istječe. Na kraju na njenom laptopu zatvori Nutricentar i klikni jabuku: mora se otvoriti bez poruke o serveru.

**d) Kamera i laptop**

- [ ] Kamera: **1080p, 9:16, 30 sličica**. Uspravno snima kad u izborniku (povuci prstom odozgo) staviš orijentaciju na **Portrait**. Boja mora biti **Normal**, ne HLG i ne D-Log M (povuci s desnog ruba). Karticu formatiraj u kameri (izbornik, Settings, Format), ne u Windowsima.
- [ ] Kabel ide u samu kameru. Ako je na njoj drška s baterijom, skini je: njen ulaz je samo za punjenje.
- [ ] Mamin laptop: barem 50 GB slobodno. Na punjaču smije zaspati nakon 30 minuta. Dok šalje, program ga sam drži budnim. Ako spava kad video stigne, prozor se otvori najkasnije minutu nakon što ga probudi.
- [ ] Mail: na serveru upiši `mamactl test-mail --to mom`. S mamom ga nađi u njenom sandučiću, i ako je u neželjenoj pošti, označi da nije.
- [ ] Kraj laptopa stavi karticu s četiri koraka.

## 3. Prva prava proba

Dok server radi u načinu **shadow**, gotov video prvo dođe tebi, a mama ga vidi tek kad ga ti pustiš.

1. Mama snimi nešto od pola minute, upali kameru i spoji je. Na ekranu kamere dodirne red u kojem piše **Transfer**. Prozor se sam otvori.
2. **Jedan video**, zalijepi tekst ako ga ima, **Pošalji**. Kad piše "Hvala ti, mama!", kamera je prazna i smije je izvaditi.
3. Nakon 40 do 90 minuta tebi stigne mail s videom. Otvori link u mailu i klikni **Pusti mami**. Ako je provjera nešto našla, u mailu piše da je video **zadržan** i zašto: pogledaj ga na istom linku, pa klikni **Dobar je, pošalji mami**, ili napiši što ne valja i **Napravi novu verziju**.
4. Kod mame se prozor otvori sam, uz zvuk. Pogleda video, zaustavi ga, promijeni naslov i pošalje. Nova verzija stigne za nekoliko minuta.
5. **Preuzmi video.** Svaki video dobije svoju mapu, s datumom i naslovom, u `Videos\Gotovi videi`. Gumb **Pokaži u mapi** je otvori. Starije verzije su obrisane.
6. Probaj nestanak struje: izvuci serveru struju i vrati je. Laptop s baterijom ugasi tako da pet sekundi držiš tipku za paljenje, pa ga upali. Nakon nekoliko minuta sve mora opet raditi samo: `mamactl check`.
7. Iz Berlina: `ssh jure@video-server`.

Link iz maila radi samo na uređaju na kojem je tvoj Tailscale (laptop ili mobitel). Preglednik zna napisati da stranica nije sigurna, jer ne vidi da vezu već štiti Tailscale. Nastavi.

Kad pet videa zaredom bude dobro: `mamactl mode auto`. Od tada idu ravno mami.

Na svom laptopu onda dvoklik na `tools\ugasi_probni_server.cmd`. On je bio server dok se sve gradilo: to se ugasi, više se ne pali s Windowsima, a probni videi se obrišu ako to potvrdiš.

Ovo je sve provjereno na virtualnom računalu, od praznog Ubuntua do preuzetog videa (`tests/e2e`). Samo prava proba može pokazati ovo:

| Što | Zašto se to ne može provjeriti unaprijed |
|---|---|
| Kamera na kabelu | nijedno drugo računalo nema njen Pocket 3 |
| Gmail i Tailscale | traže tvoju prijavu |
| Kako Hermes odabere rez i naslov na novoj snimci | ovisi o modelu, zato prvih pet gledaš ti |
| Koliko dugo traje jedan video | ovisi o procesoru servera |

## 4. Poslije, iz Berlina

Sve ide preko `ssh jure@video-server`.

| Što želiš | Što napraviš |
|---|---|
| Nova verzija servera | Ništa. Spojiš izmjenu na GitHubu, server ju noću sam uzme, isproba i vrati staru ako nova ne radi. |
| Nova verzija maminog programa | Ništa. Program se sam složi, isproba na Windowsima i stigne na njen laptop kad ga ne koristi. |
| Je li sve u redu? | `mamactl check`. Nedjeljom ti ionako stigne izvještaj i kopija svega važnog. |
| Što se radi | `mamactl jobs` i `mamactl devices` |
| Videi ravno mami, ili opet prvo tebi | `mamactl mode auto`, `mamactl mode shadow` |
| Nešto ne radi | [KAD_ZAPNE.md](KAD_ZAPNE.md) |

## 5. Ako se server pokvari

Mamine snimke su sigurne: ostaju na njenom laptopu dok ih server ne potvrdi.

1. U Tailscale konzoli obriši stari `video-server`. Tako novi dobije isto ime, i mamin laptop ga nađe sam.
2. Svake nedjelje ti stigne mail s kopijom servera. Zadnju (`mama-server-DATUM.zip`) spremi na svom laptopu u Preuzimanja.
3. Novo računalo postavi kao u dijelu 1. Dvoklik sam nađe tu kopiju i pita želiš li je vratiti: upiši DA. S njom se vrate prepoznavanje maminog laptopa i sve što je server naučio.
4. U konzoli novom serveru opet **Disable key expiry** i oznaka `tag:video-server`.

Na maminom laptopu ne treba ništa. Popis "Moji videi" kreće prazan, a videi koje je preuzela su i dalje u njenim mapama. Ako je stari server upravo radio neki video, neka te snimke pošalje ponovno: **Novi video**, mapa `Videos\Nutricentar`.
