# Tekstovi za mamin program (UX copy)

Pravila: kratko, bez tehničkih riječi, obraćanje s "ti", velika slova samo za ono što mora vidjeti s udaljenosti. Svaki ekran ima najviše jedan gumb koji mora pritisnuti.

## E1 Kamera spojena, ali disk se ne pojavljuje (nakon 20 s)
Naslov: **Na kameri odaberi "Prijenos datoteka"**
Tekst: Na malom ekranu kamere pojavio se izbor. Dodirni opciju za prijenos datoteka.
(slika: ekran kamere s označenom opcijom, napraviti na prvom testu)

## E2 Što šalješ?
Naslov: **Novi video je spreman za slanje**
Tekst: Što šalješ?
Tri velika gumba, svaki s jednim retkom ispod:
- **Jedan video** · jedna tema, jedno snimanje
- **Serijal** · više dijelova na istu temu
- **Recept** · kuhanje u više kadrova

Pravilo za mamu (stoji i na kartici): jedno snimanje, jedno spajanje kamere. Serijal ili recept snimi cijeli, pa tek onda spoji kameru.

## E2a Jedan video
Naslov: **Jedan video**
Tekst: Ako imaš skriptu ili upute, zalijepi ih ovdje.
Polje: veliko tekstualno polje
Gumbi: **Pošalji** / Pošalji bez skripte / Natrag

## E2b Serijal
Naslov: **Serijal**
Polje: Ime serijala (npr. Probava)
Polje: Koliko dijelova? (2 do 8)
Za svaki dio: Skripta za dio {n} (ako je imaš)
Gumbi: **Pošalji serijal** / Natrag

## E2c Recept
Naslov: **Recept**
Polje: Ime recepta (npr. Leća s povrćem)
Polje: Recept i upute (ako ih imaš)
Gumbi: **Pošalji recept** / Natrag

## E3 Rad
Naslov (crveno, veliko): **NE VADI KAMERU I NE ZATVARAJ LAPTOP**
Tekst: Spremam i šaljem snimke. Još otprilike {min} min.
Traka napretka

## E4 Gotovo
Naslov (zeleno, veliko): **GOTOVO**
Tekst: Možeš izvaditi kameru i zatvoriti laptop. Video ćeš dobiti na mail kad bude gotov.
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
