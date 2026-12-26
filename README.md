<div align="center">

<img src="docs/images/pipeline.svg" alt="Mama snimi video i spoji kameru u svoj laptop. Program se sam otvori, ona pritisne Pošalji. Preko zatvorene mreže snimke odu na server, Hermes montira video i sve se provjeri. Gotov video se vrati na njen laptop uz zvuk. Ako nešto ne valja, iz programa zatraži izmjenu i server napravi novu verziju. Kad pritisne Preuzmi video, spremi se u mapu Gotovi videi, a radne verzije se obrišu." width="100%">

[![Provjere](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/checks.yml)
[![Novi server iz ničega](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/server-install.yml/badge.svg?branch=main)](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/server-install.yml)
[![Cijeli put](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/whole-path.yml/badge.svg?branch=main)](https://github.com/jurecerkez-code/mama-video-pipeline/actions/workflows/whole-path.yml)

**Mama snimi video, spoji kameru i pritisne Pošalji. Video se napravi sam i vrati joj se u program.**

</div>

## Što ti treba?

| Želim | Otvori |
|---|---|
| postaviti server ili mamin laptop | **[POSTAVLJANJE.md](POSTAVLJANJE.md)**, jedna stranica, redom |
| popraviti nešto što ne radi | **[KAD_ZAPNE.md](KAD_ZAPNE.md)**, počinje jednom naredbom: `mamactl check` |
| da to napravi agent (Hermes, Claude, Codex) | reci mu: **"Pročitaj AGENTS.md"** i što želiš. On iz [AGENTS.md](AGENTS.md) sam vidi na kojem je računalu i što smije |

## Kako radi

1. **Program Nutricentar** na maminom laptopu sam primijeti kameru i otvori se. Kopira snimke na laptop, provjeri svaku kopiju, pošalje ih na server, i tek kad server potvrdi svaku datoteku, isprazni kameru.
2. **Server** spoji snimke i prepiše što mama govori.
3. **Hermes** pročita tekst i odluči naslov, rezove, naslovnu sličicu i grafike, po pravilima iz [našeg skilla](skills/mama-video-auto/SKILL.md). On samo odlučuje, video slaže program.
4. **Provjera** pogleda gotov video prije slanja: piše li na ekranu točno ono što kaže, hrvatski pravopis, je li koja rečenica ispala, završava li video kad i ona, zvuk, usne, dužina. Ako nešto ne valja, Hermes dobije jednu priliku za popravak, a onda video čeka Juru.
5. **Video se vrati** u program uz zvuk, i na mail. Mama ga pogleda, i ako nešto ne valja, zaustavi ga i napiše što. Nova verzija stigne sama.
6. **Preuzmi video** ga spremi u mapu, a radne verzije se obrišu.

U načinu `shadow` gotov video prvo vidi Jure i pusti ga mami jednim klikom. Kad ih je pet zaredom dobrih: `mamactl mode auto`.

## Što se samo briše

| Što | Kad |
|---|---|
| snimke na kameri | čim server potvrdi da ih ima, a kopija je na laptopu |
| snimke na maminom laptopu | 30 dana nakon što preuzme video (3 mjeseca ako ga nikad ne preuzme) |
| snimke i radne datoteke na serveru | noć nakon preuzimanja, inače nakon 7 dana |
| starije verzije videa | čim preuzme zadnju |
| ono iz čega se radi izmjena | 30 dana nakon videa, do tada ga još može mijenjati |
| neuspjeli pokušaji | 30 dana, a Jure dobije poruku tjedan dana prije |
| jedna kratka mamina snimka za nedjeljnu probu | ostaje na serveru, najviše 600 MB |
| **gotovi videi** | **nikad** |

Nijedna snimka se ne briše dok ne postoje barem dvije provjerene kopije ili gotov video. Točna pravila su na jednom mjestu, na vrhu datoteke [retention.py](server/pipeline/retention.py).

## Što radi samo od sebe

| Što | Kako |
|---|---|
| pali se nakon nestanka struje ili gašenja | server i program se sami vrate, a video nastavi gdje je stao |
| ažuriranje servera | noću uzme novu verziju s GitHuba, isproba je i vrati staru ako ne radi |
| ažuriranje maminog programa | novi stigne preko servera i zamijeni se kad ga mama ne koristi |
| nedjeljna proba | pravi video prođe kroz cijeli server, Jure dobije rezultat |
| nedjeljni izvještaj | disk, baterija, što čeka, i kopija svega što bi novom serveru trebalo |
| javljanje kad nešto ne valja | Telegram ili mail Juri, s razlogom. Mama dobije samo "Video malo kasni" |

## Stanje, 25. 12. 2026.

Gotovo je sve što se može napraviti bez pravog servera i maminog laptopa.

- ✅ **Mamin program** na pravim Windowsima: instalira se jednim redom, sam se otvori, pošalje, primi video, promijeni ga i spremi. Preživi i kad ga se namjerno zamrzne.
- ✅ **Server** od USB sticka do "Server je spreman": Ubuntu, pa jedan dvoklik, pa sve ostalo sam. Na njemu je prava mamina snimka prošla cijeli put, s pravim slušanjem i pravim Hermesom. Samo je odgovore modela glumio test.
- ✅ **Loši dani**: server ugašen dok ona šalje, nestanak struje usred montaže i usred ažuriranja, ista snimka dvaput, oštećena snimka, četiri mjeseca brisanja.
- ✅ **Hermes s pravim modelom** je na Jurinom laptopu od pravih maminih snimaka napravio jedan video, dio serijala i recept ([zapisi](docs/BUILD_LOG.md)).
- ⬜ **Naći računalo za server** (16 GB memorije) i postaviti ga: [POSTAVLJANJE.md](POSTAVLJANJE.md).
- ⬜ **Prva prava proba** na maminom laptopu, s njenom kamerom.
- ⬜ Prvih pet videa gleda Jure, onda `auto`.

Cijeli put se na GitHubu ponovi pri svakoj promjeni, na Ubuntuu i na Windowsima (`tests/e2e`). Kad nešto od ovoga prestane raditi, značka na vrhu ove stranice pocrveni.

## Gdje je što

| Mapa | Što je unutra |
|---|---|
| [`client/`](client/README.md) | mamin program za Windows |
| `server/inbox`, `server/pipeline` | primanje snimaka, red čekanja, provjera, slanje, brisanje |
| [`server/editor/`](server/editor/README.md) | montaža: rezovi, titlovi, natpisi, glazba |
| `server/graphics/` | animirane grafike (HyperFrames) |
| `server/deploy/` | postavljanje i ažuriranje servera |
| `server/hermes/`, [`skills/`](skills/mama-video-auto/SKILL.md) | Hermesov profil i pravila montaže |
| [`features/`](features/README.md), `tests/`, `contracts/` | što mora raditi, i dokaz da radi |
| `tools/` | dvoklikovi za Jurin laptop: `novi_server.cmd`, `update_laptop.cmd`, `try_hermes.cmd`, `ugasi_probni_server.cmd` |
| `docs/` | za one koji mijenjaju program: [kako je građeno](docs/ARCHITECTURE.md), [odluke](docs/DECISIONS.md), [provjerene činjenice](docs/FACTS.md), [tekstovi koje mama vidi](docs/UX_COPY_HR.md), [dnevnik](docs/BUILD_LOG.md), [kartica za mamu](docs/MAMA_KARTICA.md), [stari planovi](docs/arhiva/README.md) |
