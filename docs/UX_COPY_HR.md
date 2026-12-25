# Tekstovi za mamin program (UX copy)

Pravila: kratko, bez tehničkih riječi, obraćanje s "ti", mamu zovemo "mama". Svaki ekran ima najviše jedan gumb koji mora pritisnuti. Izgled: [client/ui/DESIGN.md](../client/ui/DESIGN.md) (odluka D13).

## E1 Kamera je na kabelu, ali samo se puni (nakon 20 s)
Izbornik na kameri je na engleskom i ne zove se uvijek isto ("File Transfer", "Transfer File/OTG Connection", FACTS D1). Zajednička im je riječ Transfer, zato nju mama vidi na ekranu.
Crtež kamere s malim ekranom, na njemu gumb koji lagano diše.
Naslov: **Na kameri dodirni Transfer**
Tekst: Na malom ekranu kamere pojavio se izbor. Dodirni red u kojem piše Transfer, to je prijenos. Snimke su onda ovdje.
Gumb: Samo punim kameru
Jednom po spajanju, i kad je prozor već otvoren ili spušten na traku. Nestane sam kad snimke stignu ili kad izvadi kabel, i vrati je tamo gdje je bila.
Ako upravo gleda ili mijenja video, samo poruka na dnu: Na kameri dodirni Transfer. Snimke onda dođu ovdje.

## E2 Što šalješ?
Gore lijevo njen logo, gore desno: {broj} snimaka · {min} min.
Naslov: **{pozdrav}, mama** ("mama" u zelenom kurzivu)
- 05:00 do 10:59: Dobro jutro
- 11:00 do 17:59: Bok
- 18:00 do 04:59: Dobra večer

Pitanje ispod naslova, jedno na dan, redom (isti dan uvijek isto):
1. Što si danas snimila?
2. Što danas radimo?
3. Kako si? Ajmo novi video.
4. Jesi sve snimila?
5. Što šaljemo?

Tri kartice, svaka s jednim retkom ispod:
- **Jedan video** · Sve snimke postaju jedan video.
- **Serijal** · Više dijelova, svaki svoj video.
- **Recept** · Kuhanje, korak po korak.

Pravilo za mamu (stoji i na kartici): jedno snimanje, jedno spajanje kamere. Serijal ili recept snimi cijeli, pa tek onda spoji kameru.

## Polje za tekst (isto u E2a, E2b, E2c, E2d)
U polje: Zalijepi ili napiši tekst
Ispod, u istom polju: Povuci Word datoteku ovdje ili [Odaberi datoteku]
"Odaberi datoteku" otvara obični Windows prozor za otvaranje datoteka, filter: Word ili tekst (*.docx;*.txt)
Dodana datoteka: ime datoteke i [Ukloni]
Kriva datoteka (nije .docx ni .txt): Ovu datoteku ne mogu pročitati. Dodaj Word datoteku ili zalijepi tekst.

## E2a Jedan video
Naslov: **Jedan video**
Polje: Tekst, ako ga imaš
Gumbi: **Pošalji** / Natrag

## E2b Serijal
Naslov: **Serijal**
Polje: Ime serijala (npr. Probava)
Polje: Dijelova (2 do 8, gumbi minus i plus)
Polje: Tekstovi za sve dijelove, ako ih imaš (u polju: Zalijepi sve tekstove odjednom. Sam ću ih spojiti s pravim dijelom.)
Gumbi: **Pošalji** / Želim sama povezati / Natrag

## E2d Serijal, poveži sama
Naslov: **Koji tekst ide uz koji dio?**
Tekst: Dijelovi su poredani kako si ih snimala.
Za svaki dio: Dio {n} · snimljeno {sat} · {trajanje}, polje (u polju: Zalijepi tekst ili povuci datoteku)
Gumbi: **Pošalji** / Natrag

## E2c Recept
Naslov: **Recept**
Polje: Ime recepta (npr. Leća s povrćem)
Polje: Recept, ako ga imaš
Gumbi: **Pošalji** / Natrag

## E3 Rad
Gore: {broj} snimaka (blijedo dok se šalje)
Naslov: **Ne vadi kameru i ne zatvaraj laptop.**
Tekst: Javit ću ti kad bude gotovo. 🙏
Iznad trake lijevo, redom: Kopiram snimke na laptop / Šaljem {n}. od {broj} snimaka / Provjeravam da je sve stiglo; uz prva dva · još oko {min} min. Desno {posto} %
Ako jedan paket još čeka od prije: Prvo šaljem prethodne snimke
Ako veza pukne usred slanja: Veza je prekinuta. Čekam i nastavljam.
Ako stisne Pošalji dok se prethodne snimke još šalju (poruka na dnu): Još šaljem prethodne snimke. Pričekaj da završim pa pošalji ove.
Ako server uopće ne odgovara kad slanje počne: odmah E5 (snimke su na laptopu i na kameri).
Traka napretka koja se uvijek lagano miče

## E4 Gotovo
Gore: {broj} snimaka sa zelenom kvačicom. Tihi zvuk, dva tona.
Naslov: **Hvala ti, mama! <3** ("mama" u zelenom kurzivu, "<3" kao srce s tipkovnice, namjerno)
Tekst: Možeš izvaditi kameru. Video stiže ovdje, čut ćeš zvuk kad bude gotov.
Manje, ispod: Obično traje oko sat vremena. Ako zatvoriš laptop, video te čeka kad ga opet otvoriš.
Gumb: U redu
Iste snimke drugi put, umjesto druge rečenice:
- na kameri su samo one koje je server već potvrdio (obrišu se same, ništa se ne šalje): Možeš izvaditi kameru. Ove snimke su već poslane, novih nema.
- video je već gotov: Možeš izvaditi kameru. Od ovih snimaka je video već napravljen, čeka te u Mojim videima.
- na videu se radi: Možeš izvaditi kameru. Ove snimke su već stigle prije, na tom videu se već radi.

## E5 Nema interneta ili server ne odgovara
Naslov: **Snimke su sigurno spremljene na laptopu**
Tekst: Slanje trenutno ne ide. Možeš izvaditi kameru. Čim se veza vrati, šaljem ih, ne moraš ništa raditi.
Ako server ne poznaje ovaj laptop: Možeš izvaditi kameru. Ovaj laptop nije spojen na server, zato javi Juri.
Gumb: U redu

## E5a Kabel je izvađen dok su se snimke kopirale
Naslov: **Snimke nisu kopirane do kraja**
Tekst: Sve su i dalje na kameri, ništa se nije izgubilo. Izvadi kabel, spoji kameru ponovno i pošalji još jednom.
Gumb: U redu

## E6 Malo mjesta na disku
Naslov: **Laptop ima malo slobodnog mjesta**
Tekst: Javi Juri. Snimke su i dalje na kameri.
Gumb: U redu

## E9 Video je gotov
Prozor se sam otvori uz tri tona koji rastu (drugačije od dva tona za kameru). Nikad preko slanja ni preko snimki s kamere: tada čeka dok ne završi.
Naslov: **Video je gotov!** / za promjene: Nova verzija je gotova! / za više njih: Videi su gotovi!
Slika: prvi kadar, za više njih jedan pokraj drugoga. Tekst: {naslov videa} / za više njih: Broj gotovih videa: {n}
Dok ona nije tu, a dijelovi serijala stižu jedan po jedan, isti prozor ih samo pribraja.
Gumbi: **Pogledaj** / Kasnije
Ako upravo gleda ili mijenja drugi video, samo poruka na dnu: Gotov je video: {naslov}. Čeka te u Mojim videima.

## E7 Moji videi
Kartica na prvom ekranu: Moji videi / Pogledaj i promijeni gotove.
Ikona na radnoj površini: Nutricentar (zelena jabuka iz njenog loga, `client/ui/nutricentar.ico`). Klik otvara prozor u svako doba: sa snimkama ako je kamera spojena, inače na ovom ekranu.
Naslov: Moji videi
Učitavanje: Učitavam tvoje videe…
Prazno: Još nema videa. Spoji kameru ili pritisni Novi video i odaberi snimke.
Bez novih snimki: Za novi video spoji kameru ili pritisni Novi video i odaberi snimke. (Novi video odmah otvara prozor za odabir)
Dok se nešto radi: Radim na videu. Čut ćeš zvuk kad bude gotov.
Video koji se tek radi: Novi video, s trakom od četiri koraka: Pripremam snimke / Slušam što govoriš / Biram rezove i naslov / Slažem video · {n} od 4. Dok server radi na drugom videu: Čeka na red
Stanje: Gotov / Radim na videu / Jure ga gleda
Dno: Natrag (kad je kamera spojena) ili Zatvori (kad nije)
Bez servera: Ovaj laptop nije spojen na server. Javi Juri.
Greška: {rečenica sa servera} [Probaj ponovno] / ako se ne zna što je: Nešto nije u redu. Javi Juri.
Datoteka s laptopa koja nije video: Ta datoteka nije video koji mogu otvoriti.

## E8 Jedan video
Iznad videa: {naslov videa} · Verzija {n} (ili: Starija verzija {n} od {zadnja})
Dok gleda: Sviđa ti se? Preuzmi ga. / Ako želiš nešto promijeniti, zaustavi video na tom mjestu. / uz starije verzije još: Kad ga preuzmeš, starije verzije se brišu. / nakon preuzimanja: Želiš još nešto promijeniti? Zaustavi video na tom mjestu.
Općenito o videu: [polje: npr. Sve je super, samo malo brže] [Dodaj]
Zaustavljeno: Što želiš promijeniti na {m:ss}? [polje: npr. Ovdje prikaži sliku povrća] [Dodaj]
Gumbi (samo oni koji su na ekranu u toj sekundi; naslov je na slici cijelo vrijeme, na kraju pita samo za kraj): Naslov / Grafika / Slika proizvoda / Kraj videa / Titlovi / Izreži ovu rečenicu / Zvuk
Naslov: Novi naslov [polje, najviše 40 slova] / ispod: Još {n} slova / greške: Upiši novi naslov. / Naslov je isti kao prije.
Titlovi: Napiši rečenicu točno kako treba pisati. / greške: Upiši kako rečenica treba pisati. / Rečenica je ista kao prije.
Izreži: {rečenica} / Ova rečenica izlazi iz videa. [polje: Zašto, ako želiš]
Zvuk: Glazba je preglasna / Glazba je pretiha / Čuje se šum [polje: Još nešto o zvuku, ako želiš] / greška, kad nema ničega: Odaberi što ne valja.
Grafika: Makni grafiku / Promijeni tekst [polje: Što treba pisati]
Slika proizvoda: Makni sliku / Nešto drugo
Kraj videa: [polje: Što treba promijeniti na kraju]
Gumbi obrasca: Odustani / Spremi (nastavlja gledati gumbom na videu)
Popis: Tvoje promjene; uz svaku × (Ukloni promjenu)
Upisano se računa i kad ne pritisne Dodaj ili Spremi: čim nešto napiše, glavni gumb je Pošalji promjene, a kad krene dalje, to stoji na popisu.
Dno: Natrag / Starije verzije / jedan glavni gumb: Preuzmi video dok nema promjena, Pošalji promjene kad ih ima
Preuzimanje: Preuzimam… {posto} % / Video je spremljen. Mapa: {datum naslov} · Starije verzije su obrisane. (samo ako ih je bilo) [Pokaži u mapi] / ako ga je u međuvremenu maknula: Video više nije u toj mapi. Preuzmi ga ponovno.
Ne može se mijenjati: Ovo je starija verzija. Promjene se šalju na zadnju verziju. / Upravo radim novu verziju. Promjene možeš poslati kad bude gotova. / Danas su poslane već tri runde promjena. Sutra možeš poslati nove. / nakon 30 dana: Stariji je od mjesec dana, pa ga više ne mogu mijenjati. Ako ti treba promjena, javi Juri.
Potvrda: Ovo šaljem / Ostalo u videu ostaje kako je. [Natrag] [Pošalji]
Poslano: Poslano / Nova verzija stiže ovdje za nekoliko minuta. Čut ćeš zvuk kad bude gotova. (samo naslov, titlovi, zvuk, micanje) ili Nova verzija stiže ovdje. Obično traje oko sat vremena, čut ćeš zvuk kad bude gotova. [U redu]
Starije verzije: Možeš ih pogledati ili vratiti. Brišu se kad preuzmeš zadnju. / Verzija {n} (zadnja) / {datum} · {tvoje promjene ili bilješka} [Pogledaj] [Vrati ovu → Sigurno vrati?]
Vraćeno (naslov ekrana): Vraćeno / Verzija {n} je opet zadnja. Možeš je pogledati i preuzeti.
Tamni način (gumb s mjesecom ili suncem): Tamni način / Svijetli način

## Kad nešto ne ide (E7, E8)
Sve što joj program ili server kaže umjesto da napravi. Ništa drugo ne smije doći na njen ekran, pa ni naziv greške iz koda (`tests/test_docs_consistency.py` to provjerava).
Veza: Server se ne javlja. Provjeri internet pa probaj ponovno. / Server se ne javlja. Promjene nisu poslane, probaj ponovno. / Veza je prekinuta dok sam preuzimao video. Probaj ponovno. / Video se ne može preuzeti sa servera. Probaj ponovno.
Server: Na serveru nešto nije u redu ({broj}). Javi Juri. / Tog videa više nema na serveru. / Ne mogu poslati te promjene.
Spremanje: Taj video je otvoren u drugom programu. Zatvori ga pa probaj ponovno. / Video se ne može spremiti. Možda je disk pun. Javi Juri. / Ne mogu otvoriti mapu {mapa}. Javi Juri.
Promjene, polje je prazno: Upiši novi naslov. / Upiši kako titl treba pisati. / Odaberi što ne valja sa zvukom. / Napiši što treba pisati na grafici. / Napiši što želiš promijeniti. / Nema promjena za poslati.
Promjene, ne može tako: Naslov može imati najviše {n} slova, a ovaj ima {m}. / Ne znam koje riječi misliš. Zaustavi video dok govoriš tu rečenicu. / Ne mogu naći tu rečenicu u snimci. Napiši pod Općenito o videu što da izrežem. / To bi izrezalo gotovo cijeli video. Označi manje rečenica. / Nepoznata vrsta izmjene: {vrsta}.
Promjene, ne može sada: Ovaj video se upravo radi. Promjene možeš poslati kad bude gotov. / Ovo nije zadnja verzija. Otvori zadnju pa pošalji promjene. / Danas su već poslane {n} runde promjena za ovaj video. Pošalji sutra. / Snimka ovog videa više nije na serveru, pa ga ne mogu ponovno složiti. Javi Juri.
Vrati ovu: Ovaj video se upravo radi. Pričekaj da bude gotov. / Verzija {n} ne postoji. / To je već zadnja verzija.

## Mailovi mami

Proba, jednom, na dan postavljanja (`mamactl test-mail --to mom`), da ga s njom označiš kao "nije neželjena pošta"
Naslov maila: Ovdje će ti stizati videi
Tekst: Bok mama, ovo je samo proba. S ove adrese će ti stizati gotovi videi.

Gotov video (jedan video ili recept)
Naslov maila: Tvoj video je gotov: {naslov videa}
Tekst: Bok mama, u privitku je gotov video "{naslov videa}". Samo ga objavi. Prvi kadar je već naslovnica, ne moraš ništa birati.

Gotov dio serijala (jedan mail po dijelu)
Naslov maila: Serijal {ime serijala}: dio {n} od {N} je gotov
Tekst: Bok mama, u privitku je dio {n} od {N} serijala "{ime serijala}". Objavljuj ih redom.

Na kraju svakog: Ako želiš nešto promijeniti, otvori Nutricentar na laptopu, pa Moji videi.
Bez linka: stranica za pregled radi samo unutar Tailscalea, a mail čita na mobitelu.

Video kasni (samo kad videi idu ravno mami, jednom po videu; u programu piše "Jure ga gleda")
Naslov maila: Video malo kasni
Tekst: Bok mama, snimke su stigle, ali video treba još malo. Jure je dobio obavijest i javit će ti se.

## Mail Juri (shadow mode i greške)
Na engleskom ili hrvatskom, svejedno; sadrži job id, fazu, razlog i naredbu za ponovno pokretanje (`mamactl retry <id>`).
