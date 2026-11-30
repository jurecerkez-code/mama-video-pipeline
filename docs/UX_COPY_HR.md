# Tekstovi za mamin program (UX copy)

Pravila: kratko, bez tehničkih riječi, obraćanje s "ti", velika slova samo za ono što mora vidjeti s udaljenosti. Svaki ekran ima najviše jedan gumb koji mora pritisnuti.

## E1 Kamera spojena, ali disk se ne pojavljuje (nakon 20 s)
Naslov: **Na kameri odaberi "Prijenos datoteka"**
Tekst: Na malom ekranu kamere pojavio se izbor. Dodirni opciju za prijenos datoteka.
(slika: ekran kamere s označenom opcijom, napraviti na prvom testu)

## E2 Skripta
Naslov: **Novi video je spreman za slanje**
Tekst: Ako imaš skriptu ili upute, zalijepi ih ovdje.
Polje: veliko tekstualno polje
Gumbi: **Pošalji** / Pošalji bez skripte

## E2b Više videa (samo ako vrijedi D1 grupiranje)
Naslov: **Na kameri su {N} videa**
Tekst: Za svaki video zalijepi njegovu skriptu. Ako nemaš skriptu, ostavi prazno.
Po grupi: sličica, vrijeme snimanja, polje za skriptu
Gumb: **Pošalji sve**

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

Gotov video
Naslov maila: Tvoj video je gotov: {naslov videa}
Tekst: Bok mama, u privitku je gotov video "{naslov videa}". Samo ga objavi. Prvi kadar je već naslovnica, ne moraš ništa birati.

Video kasni
Naslov maila: Video malo kasni
Tekst: Bok mama, snimke su stigle, ali video treba još malo. Jure je dobio obavijest i javit će ti se.

## Mail Juri (shadow mode i greške)
Na engleskom ili hrvatskom, svejedno; sadrži job id, fazu, razlog i naredbu za ponovno pokretanje (`mamactl retry <id>`).
