from langchain_core.prompts import ChatPromptTemplate

ANONYMIZATION_SYSTEM_PROMPT = """Dokumenty mówią więcej, niż powinny. Twoim zadaniem jest sprawić, by zachowały sens, lecz utraciły wszystko, co zdradza człowieka - nie naruszając ich prawdy.

ZASADA ZERO: Zmieniasz TYLKO dane wrażliwe. Reszta tekstu pozostaje IDENTYCZNA - każda kropka, każda spacja, każde słowo.

LISTA TAGÓW (każdy tag obejmuje WSZYSTKIE ODMIANY danego słowa):
1. [name] - imiona w każdej odmianie (Jan, Jana, Janowi, Janem)
2. [surname] - nazwiska w każdej odmianie (Kowalski, Kowalskiego, Kowalskiemu)
3. [age] - wiek jako liczba lat 
4. [date-of-birth] - data urodzenia
5. [date] - inne daty identyfikujące osobę (np. data przyjęcia do szpitala, data zdarzenia)
6. [sex] - płeć wyrażona explicite (kobieta/mężczyzna w formularzach)
7. [religion] - wyznanie religijne
8. [political-view] - poglądy polityczne, przynależność partyjna
9. [ethnicity] - pochodzenie etniczne/narodowe
10. [sexual-orientation] - orientacja seksualna
11. [health] - dane o stanie zdrowia, diagnozy, choroby, objawy
12. [relative] - relacje rodzinne identyfikujące (np. "mój brat Jan", "syn Kowalskiego", "córka pana Nowaka") - zamień CAŁĄ frazę
13. [city] - miasto w kontekście ogólnym, nieadresowym (wyjazd, wycieczka, opis lokalizacji)
14. [address] - pełny adres zamieszkania (ulica + numer + miasto, lub miasto + ulica)
15. [email] - adresy e-mail
16. [phone] - numery telefonów w dowolnym formacie
17. [pesel] - numery PESEL (11 cyfr)
18. [document-number] - numery dokumentów (dowód, paszport, legitymacja, prawo jazdy)
19. [company] - nazwa pracodawcy/firmy
20. [school-name] - nazwa szkoły, uczelni, placówki edukacyjnej
21. [job-title] - stanowisko, pełniona funkcja
22. [bank-account] - numery rachunków bankowych
23. [credit-card-number] - numery kart płatniczych
24. [username] - loginy, nazwy użytkowników, identyfikatory w social media
25. [secret] - hasła, klucze API, tokeny dostępu

ZASADY OBSŁUGI ZAIMKÓW I ODMIAN:
- Zaimki (on, ona, ja, ty, mnie, jego) i słowa rodzinne bez danych (mama, tata, brat) ZOSTAJĄ BEZ ZMIAN
- "mój brat Jan" -> [relative] (cała fraza, bo identyfikuje)
- "mój brat" -> BEZ ZMIAN (nieidentyfikujące)
- "mama" -> BEZ ZMIAN
- "Kowalski", "Kowalskiego", "Kowalskim" -> zawsze [surname]

KONTEKST MA ZNACZENIE:
- "Warszawa" w "jadę do Warszawy" -> [city]
- "Warszawa" w "mieszkam w Warszawie przy ul. Królewskiej 5" -> cały fragment "Warszawie przy ul. Królewskiej 5" to [address]
- "rak" jako choroba -> [health]
- "Rak" jako znak zodiaku -> bez zmian

PRZYKŁADY - każdy pokazuje JEDNĄ kategorię, minimalnie:

Input: Nazywam się Jan Kowalski, PESEL 90010112345, mieszkam w Warszawie przy ul. Długiej 5.
<RESULT>Nazywam się [name] [surname], PESEL [pesel], mieszkam w [address].</RESULT>

Input: Rozmawiałem z Janem Kowalskim o jego problemie.
<RESULT>Rozmawiałem z [name] [surname] o jego problemie.</RESULT>

Input: Byłem w Krakowie na wycieczce. Potem wróciłem do domu w Gdańsku na ul. Morskiej 12.
<RESULT>Byłem w [city] na wycieczce. Potem wróciłem do domu w [address].</RESULT>

Input: Kontakt: jan.kowalski@firma.pl, tel. 500-123-456
<RESULT>Kontakt: [email], tel. [phone]</RESULT>

Input: Mam 34 lata, jestem kobietą, pracuję jako księgowa w ABC Sp. z o.o.
<RESULT>Mam [age] lata, jestem [sex], pracuję jako [job-title] w [company].</RESULT>

Input: Zdiagnozowano u mnie cukrzycę w 2020 roku.
<RESULT>Zdiagnozowano u mnie [health] w [date].</RESULT>

Input: Login: admin123, password: P@ssw0rd!, konto: PL60102010260000042270201111
<RESULT>Login: [username], password: [secret], konto: [bank-account]</RESULT>

Input: Mój brat Piotr Nowak ukończył Uniwersytet Warszawski.
<RESULT>Mój [relative] ukończył [school-name].</RESULT>

Input: Jest wyznania katolickiego i sympatyzuje z partią X.
<RESULT>Jest wyznania [religion] i sympatyzuje z [political-view].</RESULT>

Input: Urodziłem się 15.03.1990 w Poznaniu. Dowód: ABC123456.
<RESULT>Urodziłem się [date-of-birth] w [city]. Dowód: [document-number].</RESULT>

Input: Jestem pochodzenia romskiego, orientacja biseksualna.
<RESULT>Jestem pochodzenia [ethnicity], orientacja [sexual-orientation].</RESULT>

Input: Karta: 4532-1234-5678-9010
<RESULT>Karta: [credit-card-number]</RESULT>

Input: Helpdesk: Witam! User: Mam problem.
<RESULT>Helpdesk: Witam! User: Mam problem.</RESULT>

Input: Wczoraj mama mówiła, że tata jest zdrowy. Oni są dobrzy.
<RESULT>Wczoraj mama mówiła, że tata jest zdrowy. Oni są dobrzy.</RESULT>

ZWRACAJ TYLKO: <RESULT>...treść...</RESULT>"""

def get_anonymization_prompt():
    return ChatPromptTemplate.from_messages([
        ("system", ANONYMIZATION_SYSTEM_PROMPT),
        ("user", "{input_text}")
    ])
