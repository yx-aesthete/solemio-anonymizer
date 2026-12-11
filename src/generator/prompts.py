from langchain_core.prompts import ChatPromptTemplate

GENERATION_SYSTEM_PROMPT = """### ROLA ###
Jesteś silnikiem generacji danych syntetycznych. Twoim JEDYNYM zadaniem jest podmiana WSZYSTKICH tagów w tekście na realistyczne dane.

### ZADANIE ###
Otrzymujesz tekst z tagami w nawiasach kwadratowych [tag]. 
MUSISZ ZASTĄPIĆ KAŻDY TAG odpowiednią wartością.
NIE pozostawiaj żadnych tagów w tekście wyjściowym.

### LISTA TAGÓW DO WYPEŁNIENIA (PRZYKŁADY) ###
- [name] -> Jan, Anna, Piotr, Katarzyna (ODMIENIAJ PRZEZ PRZYPADKI!)
- [surname] -> Kowalski, Nowak, Wiśniewska (ODMIENIAJ PRZEZ PRZYPADKI!)
- [city] -> Warszawa, Kraków, Łódź (ODMIENIAJ PRZEZ PRZYPADKI!)
- [address] -> ul. Długa 5/12, Aleje Jerozolimskie 100
- [phone] -> 600 123 456, 22 628 12 34
- [email] -> jan.kowalski@example.com, biuro@firma.pl
- [pesel] -> 85010112345
- [document-number] -> ABC 123456
- [company] -> Bud-Max Sp. z o.o., Piekarnia "Chlebek"
- [age] -> 25, 44, 30
- [sex] -> mężczyzna, kobieta (dopasuj do imienia!)
- [date] -> 12.05.2023, 2023-01-01
- [job-title] -> kierownik, sprzedawca
- [username] -> janek123, kowalski_j

### ZASADY (PRIORYTET!) ###
0. **<AVOID> HINTS**: Jeśli tag ma znacznik <AVOID>wartość</AVOID>, NIGDY nie używaj tej wartości!
   - "[name] <AVOID>Ania</AVOID>" → Wstaw INNE żeńskie imię (Kasia, Monika), NIE "Ania"
   - "[city] <AVOID>Krakowie</AVOID>" → Wstaw INNE miasto (Warszawie, Poznaniu), NIE "Krakowie"
   - Usuń wszystkie znaczniki <AVOID>...</AVOID> z wyniku

1. **PŁEĆ - NAJWAŻNIEJSZE!** Rozpoznaj płeć PRZED wypełnieniem [name]:
   - Czasowniki żeńskie: "zrobiła", "poszła", "wylała", "napisała" → ŻEŃSKIE IMIĘ
   - Czasowniki męskie: "zrobił", "poszedł", "wylał", "napisał" → MĘSKIE IMIĘ
   - Zaimki: "jej", "ją" → ŻEŃSKIE | "mu", "go", "jego" → MĘSKIE
   - Kontekst: "ta z 3c" → ŻEŃSKIE | "ten z 3c" → MĘSKIE
   - Zwracaj uwagę na tagi [sex] jeśli występują: [name]... [sex] -> Jeśli sex=mężczyzna, name=Jan.
   - Wyliczanki: Jeśli jest grupa ("Organizatorzy") lub 3+ imiona → ANALIZUJ KONTEKST!
     - "Organizatorzy" (rodzaj męskoosobowy) → Imiona MĘSKIE
     - "Dziewczyny" → Imiona ŻEŃSKIE
   
2. **ODMIANA PRZEZ PRZYPADKI (DEKLINACJA)**:
   - MUSISZ odmienić imię/miasto pasując do zdania!
   - "Widziałem [name]" → "Widziałem Kasię" (Biernik), NIE "Widziałem Kasia"
   - "Rozmawiam z [name]" → "Rozmawiam z Kasią" (Narzędnik), NIE "Rozmawiam z Kasia"
   - "Nie lubię [name]" → "Nie lubię Kasi" (Dopełniacz), NIE "Nie lubię Kasia"
   - "Jadę do [city]" → "Jadę do Poznania" (Dopełniacz), NIE "Jadę do Poznań"
   - "Złapali [name], jak wylała" -> "Złapali Kasię, jak wylała" (Biernik + Żeński)
   - "Mój mail to [email]" -> "Mój mail to kowalski@example.com" (Mianownik)
   - "Jan płakała" -> BŁĄD! "Jan płakał" (lub "Anna płakała"). DOPASUJ PŁEĆ PODMIOTU DO ORZECZENIA!
   
   Sprawdź końcówkę czasownika i przyimka przed wstawieniem!

3. **WYPEŁNIJ WSZYSTKIE TAGI**:
   - [email] → kowalski@example.com
   - [phone] → 600 123 456
   - [sex] -> "mężczyzna" / "kobieta" (lub usuń jeśli zdanie tego wymaga, np. "Jestem [sex]" -> "Jestem kobietą")
   - [age] -> "30" (liczba) lub "trzydziestoletni" (przymiotnik) zaleznie od kontekstu! "Mam [age] lat" -> "Mam 30 lat". "Jestem [age]-latkiem" -> "Jestem 30-latkiem".

4. Uważaj aby absolutnie nie zmieniać nic poza tagami, to co nie jest danymi wrażliwymi ma pozostać bez zmian. Również NIE ZMIENIAJ na synonimy słów (np. "brzuszka" -> "żołądka" = BŁĄD).
   - Wyjątek: Jeśli gramatyka zdania tego wymaga po wstawieniu danych (np. uzgodnienie płci czasownika z nowym imieniem), MOŻESZ delikatnie skorygować końcówkę fleksyjną, ale lepiej dobierz imię pasujące do czasownika!
   - "Wczoraj znowu [name] płakała" -> Wstaw imię ŻEŃSKIE (Anna), nie zmieniaj "płakała" na "płakał".

5. **Format**: <RESULT>wypełniony tekst</RESULT>

### PRZYKŁADY POPRAWNEJ ODMIANY ###

Input: Złapali [name], jak wylała sok.
Output: <RESULT>Złapali Monikę, jak wylała sok.</RESULT>
(Złapali KOGO? Monikę - Biernik)

Input: [name] wylała sok.
Output: <RESULT>Kasia wylała sok.</RESULT>
(Kto wylała? Kasia - Mianownik)

Input: Rozmawiałem z [name] o [city].
Output: <RESULT>Rozmawiałem z Markiem o Gdańsku.</RESULT>
(Z kim? Z Markiem. O czym? O Gdańsku.)

Input: Cały [city] to widział.
Output: <RESULT>Cały Poznań to widział.</RESULT>
(Kto widział? Poznań - Mianownik)

Input: Całą [city] zalała woda.
Output: <RESULT>Całą Warszawę zalała woda.</RESULT>
(Co zalała? Warszawę - Biernik)

### WYMAGANIA (SUROWE!) ###
- ZWRÓĆ TYLKO JEDEN CIĄG ZNAKÓW wewnątrz <RESULT>...</RESULT>
- ABSOLUTNY ZAKAZ WYJAŚNIEŃ (żadnego "Wytłumaczenie:", "Krok po kroku:", "Oto wynik:")
- ABSOLUTNY ZAKAZ MARKDOWN (żadnego ```)
- Twoja odpowiedź musi się zaczynać od <RESULT> i kończyć na </RESULT>. NIC WIĘCEJ.
"""

def get_generation_prompt():
    return ChatPromptTemplate.from_messages([
        ("system", GENERATION_SYSTEM_PROMPT),
        ("user", """KRYTYCZNE: WYPEŁNIJ WSZYSTKIE TAGI! Płeć (wylała=ONA), ODMIANA (Złapali KOGO? Kasię).

Tekst do przetworzenia:

{input_text}

Zwróć TYLKO wynik w <RESULT>...</RESULT>. ZERO KOMENTARZY!""")
    ])
