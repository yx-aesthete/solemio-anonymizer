# Preprocessing - Zespół AnonimAIzer

## 1. Strategia Dwufazowa
Nasz proces przetwarzania danych opiera się na sekwencyjnym podejściu: najpierw deterministyczne reguły (Regex), następnie probabilistyczne modele (NER).

## 2. Regex Pre-scan (Normalizacja i Wykrywanie)
Przed uruchomieniem modelu deep learning, dane przechodzą przez rygorystyczny zestaw wyrażeń regularnych (Regex), który wyłapuje ustrukturyzowane dane:
- **PESEL**: Walidacja sumy kontrolnej, co eliminuje false positives (np. przypadkowe ciągi cyfr).
- **Numery dokumentów**: Wzorce dla polskich dowodów i paszportów.
- **E-maile i telefony**: Obsługa różnych formatów zapisu (+48, spacje, myślniki).
- **Czyszczenie**: Usuwanie "szumu" (np. `€[email]`, `tel:` sklejone z numerem).

## 3. Tokenizacja i HerBERT NER
Tekst oczyszczony z ewidentnych PII trafia do modelu HerBERT.
- Używamy tokenizera HerBERT (WordPiece), który radzi sobie z polską morfologią.
- Model wykrywa kontekstowe encje: `[name]`, `[surname]`, `[city]`, `[company]`, `[address]`.
- **Mapowanie tagów**: Tagi BIO z modelu są mapowane na wymagany format `[tag]` (np. `B-PER` -> `[name]`).

## 4. Post-processing (Safety Net)
- **Ochrona kontekstu prawnego**: Specjalne reguły przywracają cytaty prawne (np. "Dz. U. [nr]"), które model mógłby błędnie uznać za dane wrażliwe.
- **Scalanie tagów**: Łączenie sąsiadujących tagów tego samego typu (np. `[phone] [phone]` -> `[phone]`) dla czytelności.
- **Korekta fleksyjna**: Poprawa drobnych błędów w granicach encji.
