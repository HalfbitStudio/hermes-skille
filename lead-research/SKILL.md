---
name: "lead-research"
description: "Lead research workflow: znaleźć lokalne firmy pod potrzeby użytkownika, a gdy to spółki z o.o. — sprawdzić ostatnie dostępne sprawozdania finansowe i podać krótkie metryki (przychody, koszty, zysk) wraz z linkami do źródeł."
version: "1.0.2"
author: "Hermes Agent"
license: "MIT"
metadata:
  hermes:
    tags: [leads, research, finance, sp-zoo, KRS, sprawozdania]
---

## Cel
Kiedy użytkownik prosi o podsumowanie leadów firm (np. “Nazwa, Branża, Miejscowość, Potencjał na AI, Kontakt”), a wśród nich są spółki z o.o., zawsze dodaj krótkie informacje finansowe z ostatniego dostępnego sprawozdania (przychody, koszty, zysk).

## Wejście (od użytkownika)
- Okolica/ promień (np. “50 km od Ostrowa”)
- Sektor/segment (np. “pomijając sektor publiczny, bez banków, biznes z rodowodem lokalnym”)
- Obszar zastosowania (np. “obsługa klientów / reklamacje / serwis / e-commerce”)
- Format outputu (zwykle: Nazwa, Branża, Miejscowość, Potencjał na AI 0-10, Kontakt)
- Dodatkowe ograniczenia (np. “unikaj korporacji”, “tylko sp. z o.o.”)

## Krok 1: Selekcja firm
1. Użyć web_search, żeby zebrać potencjalnych kandydatów z lokalnymi kontaktami (strony kontaktowe, oddziały, strony o firmie).
2. Odrzucić:
   - sektor publiczny (urząd, gmina, instytucje publiczne)
   - banki i wielkie międzynarodowe korporacje
   - agregatory ofert pracy/kontaktów (oferteo, gowork, targeo, panorama-firm itd.)
3. Upewnić się, że to podmioty prywatne (preferowane: własne domeny firm).

## Krok 2: Ocena “Potencjał na AI” (0–10)
Heurystycznie na podstawie:
- skali obsługi klienta (BOK, reklamacje, serwis, e-commerce)
- potencjału automatyzacji (klasyfikacja spraw, generowanie odpowiedzi, triage)
- prawdopodobieństwa występowania procesów ticketowych/reklamacyjnych

## Krok 3: Kontakt
Dla każdej firmy zebrać:
- e-mail (najlepiej dział/obsługa)
- telefon (centrala lub infolinia)
- link do strony kontaktowej

## Krok 4: Sprawdzenie formy prawnej
- Jeśli firma jest sp. z o.o. (sp. z o.o., “Spółka z ograniczoną odpowiedzialnością”), przejdź do Krok 5.
- Jeśli nie: nie dodawać finansów (albo dodać “brak danych dla sp. z o.o.”).

## Krok 5: Ostatnie sprawozdania finansowe (sp. z o.o.) — po KRS (bez “trzepania” przeglądarki)
Wykorzystujemy RDF-przegladarkę (API) po numerze KRS. To ma zastąpić ręczne klikanie w przeglądarce (brak “przepychania” UI).

0) Wejście
- Masz numer KRS firmy (np. “0000581247”).

1) Pobierz metadane podmiotu (endpoint RDF)
- Wykonaj POST na:
  https://rdf-przegladarka.ms.gov.pl/services/rdf/przegladarka-dokumentow-finansowych/podmioty/wyszukiwanie/dane-podstawowe
  body: {"numerKRS":"0000581247"}
- Z metadanych zapisz m.in. nazwę podmiotu oraz formę prawną.

2) Pobierz listę dokumentów finansowych i wybierz najnowszy okres
- Wykonaj POST na:
  https://rdf-przegladarka.ms.gov.pl/services/rdf/przegladarka-dokumentow-finansowych/dokumenty/wyszukiwanie
  body: `metadaneStronicowania` + `nrKRS`.
- Uwaga praktyczna (debug): `nrKRS` w tym kroku bywa tokenem sesyjnym z frontendu RDF, a nie gołym numerem KRS.
- Jeżeli podasz goły numer KRS i dostaniesz 422 (`"Błąd odczytu KRS"`), NIE rób retry-loop.
- W takim przypadku (co obserwujemy w praktyce) najczęściej brakuje wymaganego tokena/session z frontendu.
- Wpisz wtedy: “Brak liczbowych danych (RDF: 422 Błąd odczytu KRS / brak tokena nrKRS)” i przejdź dalej.
- Dla porównania: endpoint „dane-podstawowe” może zwracać dane poprawnie dla gołego KRS, ale endpoint „dokumenty/wyszukiwanie” często wymaga sesji/tokenu.
- Z odpowiedzi odczytaj listę dokumentów (identyfikator, nazwa/rodzaj, okres sprawozdawczy).
- Wybierz pozycję “Rachunek zysków i strat” dla najnowszego okresu.

3) Pobierz treść dokumentu (w szczególności PDF) w formie parsowalnej
- Z metadanych dokumentu weź identyfikator pozycji (np. `id` / `identyfikator`).
- Pobierz treść przez:
  https://rdf-przegladarka.ms.gov.pl/services/rdf/przegladarka-dokumentow-finansowych/dokumenty/tresc
  z body będącym listą identyfikatorów, np. `["<identyfikator>"]`.
- Jeżeli podczas pobierania dostajesz:
  - 401 Unauthorized / brak sesji: wpisz “Brak liczbowych danych (RDF blokuje pobranie treści bez sesji w tym środowisku)” i podaj link do dokumentu.
  - 4xx/5xx: wpisz “Brak liczbowych danych (błąd pobrania z RDF)” i podaj link.
- Format odpowiedzi może być:
  - binarny `application/octet-stream` (często kontener ZIP z PDF),
  - base64 (np. w logach),
  - JSON/XML/CSV/XLSX.
- Jeśli dostajesz ZIP: rozpakuj i wybierz plik PDF/XML/XLSX; nie traktuj ZIP-a jako “uszkodzony PDF”.
- Parsowanie:
  - dla PDF: użyj pdfplumber (lub podobne),
  - dla JSON/XML/CSV/XLSX: odczytaj liczby bezpośrednio,
  - jeśli ekstrakcja się nie powiedzie: “Brak liczbowych danych (parsowanie dokumentu nie powiodło się)”.

4) Wyciągnij liczby (bez zgadywania)
- Z “Rachunku zysków i strat” wyciągnij:
  - Przychód: (najczęściej “Przychody ze sprzedaży” lub “Przychody”)
  - Koszty: (“Koszty”/“Koszty działalności”/“Suma kosztów”)
  - Zysk/strata: (“Zysk netto”, “wynik finansowy netto”, lub “strata netto”)
- Rok: dodaj notkę “Rok sprawozdania: YYYY” (z okresSprawozdawczyPoczatek/Koniec).
- Źródło: link do konkretnego dokumentu w RDF (na bazie identyfikatora/ID dokumentu).

5) Jeśli nie da się odczytać liczb
- Wpisz: “Brak liczbowych danych (nie udało się odczytać/parsowanie dokumentu nie powiodło się)”.
- Dodaj link do dokumentu.

## Krok 6: Output
Dla każdej firmy:
- Nazwa
- Branża
- Miejscowość
- Potencjał na AI (0–10)
- Kontakt (e-mail/telefon + link)
- (jeśli sp. z o.o.) Finansowe — krótkie metryki z ostatniego sprawozdania:
  - Rok: YYYY (notka)
  - Przychód: X
  - Koszty: Y
  - Zysk/strata: Z
  - Źródło: link

## Walidacja i jakość
- Nie zgadywać liczb finansowych — tylko dane z wyciągniętego źródła.
- Dla kontaktu: link do strony źródłowej.

## Ograniczenia
- Jeśli RDF nie zwróci danych sprawozdań liczbowo lub ekstrakcja nie powiedzie się, zwracamy brak liczb (bez zmyślania).
