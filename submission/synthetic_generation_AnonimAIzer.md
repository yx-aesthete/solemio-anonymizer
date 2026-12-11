# Generowanie Danych Syntetycznych - Zespół AnonimAIzer

## Mechanizm
Wykorzystujemy **API modelu PLLuM** (Polish Large Language Model) jako silnik generujący. W przeciwieństwie do prostych słowników czy bibliotek typu `faker`, model językowy rozumie głęboką semantykę i gramatykę języka polskiego. Proces polega na inżynierii promptu (prompt engineering), który instruuje model, jak wypełnić luki `[tag]` w zanonimizowanym tekście.

## Walka z fleksją
To kluczowa przewaga naszego podejścia. Model PLLuM analizuje składnię zdania i **automatycznie odmienia wstawiane słowa** przez przypadki, rodzaje i liczby.

*   **Przykład problemu**: `Mieszkam w [city].` (Tradycyjny słownik wstawiłby "Mieszkam w Radom" - błąd).
*   **Nasz Sukces**: `Mieszkam w Radomiu.` (PLLuM rozpoznaje przyimek "w" i stosuje Miejscownik).
*   **Spójność płci**: Model analizuje czasowniki w zdaniu. Jeśli widzi "zrobiła", wstawi imię żeńskie (Anna). Jeśli "zrobił" - męskie (Piotr).

## Dbałość o sens
Rozwiązanie analizuje cały kontekst zdania przed wstawieniem danych.
*   Randomizacja nie jest całkowicie losowa - jest **kontekstowa**.
*   Jeśli w tekście występuje "[name] [surname], lat [age]", model wygeneruje spójną tożsamość (np. "Jan Kowalski, lat 45").
*   **<AVOID> Hints**: Zaimplementowaliśmy mechanizm, który zapobiega generowaniu tych samych danych, co w oryginale (jeśli byłyby dostępne jako hinty), wymuszając kreatywność modelu.
*   **Retry Policy**: System automatycznie weryfikuje, czy w wygenerowanym tekście nie pozostały żadne tagi `[]`. Jeśli tak, ponawia generację z surowszą instrukcją.

## Log z przykładami (Showcase)

### Przykład 1: Fleksja (Miejscownik)
*   **Szablon**: `Spotkałem się z [name] w [city] na kawie.`
*   **Wynik**: `Spotkałem się z Kasią w Gdańsku na kawie.`
*   *(Model poprawnie odmienił "Kasia" -> "Kasią" i "Gdańsk" -> "Gdańsku")*

### Przykład 2: Zgodność płci i wieku
*   **Szablon**: `Pani [name] [surname], lat [age], zgłosiła, że zgubiła [document-number].`
*   **Wynik**: `Pani Grażyna Nowak, lat 68, zgłosiła, że zgubiła dowód osobisty ABC 123456.`
*   *(Model dobrał żeńskie imię do "Pani" i "zgłosiła")*

### Przykład 3: Kontekst biznesowy
*   **Szablon**: `Firma [company] ogłasza upadłość z powodu długów w wysokości [number] zł.`
*   **Wynik**: `Firma "Bud-Max" ogłasza upadłość z powodu długów w wysokości 5 000 000 zł.`
*   *(Wygenerowano realistyczną nazwę firmy i kwotę)*

### Przykład 4: Złożone dane kontaktowe
*   **Szablon**: `Mój numer to [phone], a mail [email]. Dzwońcie śmiało!`
*   **Wynik**: `Mój numer to 600 123 456, a mail kowalski@example.com. Dzwońcie śmiało!`
