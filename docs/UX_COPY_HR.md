# Tekstovi za mamin program (UX copy)

Pravila: kratko, bez tehničkih riječi, obraćanje s "ti", mamu zovemo "mama". Svaki ekran ima najviše jedan gumb koji mora pritisnuti. Izgled: [client/ui/DESIGN.md](../client/ui/DESIGN.md) (odluka D13).

## E1 Kamera spojena, ali disk se ne pojavljuje (nakon 20 s)
Naslov: **Na kameri odaberi "Prijenos datoteka"**
Tekst: Na malom ekranu kamere pojavio se izbor. Dodirni opciju za prijenos datoteka.
(slika: ekran kamere s označenom opcijom, napraviti na prvom testu)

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
Ako veza pukne usred slanja: Veza je prekinuta. Čekam i nastavljam sama.
Ako server uopće ne odgovara kad slanje počne: odmah E5 (snimke su na laptopu i na kameri).
Traka napretka koja se uvijek lagano miče

## E4 Gotovo
Gore: {broj} snimaka sa zelenom kvačicom. Tihi zvuk, dva tona.
Naslov: **Hvala ti, mama! <3** ("mama" u zelenom kurzivu, "<3" kao srce s tipkovnice, namjerno)
Tekst: Možeš izvaditi kameru i zatvoriti laptop. Video ćeš dobiti na mail.
Gumb: U redu

## E5 Nema interneta ili server ne odgovara
Naslov: **Snimke su sigurno spremljene na laptopu**
Tekst: Slanje trenutno ne ide. Možeš izvaditi kameru. Poslat ću sve sam kad sljedeći put upališ laptop. Snimke ostaju i na kameri dok ne stignu.
Gumb: U redu

## E6 Malo mjesta na disku
Naslov: **Laptop ima malo slobodnog mjesta**
Tekst: Javi Juri. Snimke su i dalje na kameri.

## Mailovi mami

Gotov video (jedan video ili recept)
Naslov maila: Tvoj video je gotov: {naslov videa}
Tekst: Bok mama, u privitku je gotov video "{naslov videa}". Samo ga objavi. Prvi kadar je već naslovnica, ne moraš ništa birati.

Gotov dio serijala (jedan mail po dijelu)
Naslov maila: Serijal {ime serijala}: dio {n} od {N} je gotov
Tekst: Bok mama, u privitku je dio {n} od {N} serijala "{ime serijala}". Objavljuj ih redom.

Video kasni
Naslov maila: Video malo kasni
Tekst: Bok mama, snimke su stigle, ali video treba još malo. Jure je dobio obavijest i javit će ti se.

## Mail Juri (shadow mode i greške)
Na engleskom ili hrvatskom, svejedno; sadrži job id, fazu, razlog i naredbu za ponovno pokretanje (`mamactl retry <id>`).
