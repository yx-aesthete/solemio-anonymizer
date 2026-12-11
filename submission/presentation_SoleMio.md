# Prezentacja Projektu SoleMio

## Slajd 1: Tytuł

**SoleMio**
*Automatyczna anonimizacja i synteza danych wrażliwych*
Kategoria: DANE BEZ TWARZY
Zespół: SoleMio

## Slajd 2: Ewolucja Podejścia

**Co testowaliśmy wcześniej?**

1. **Czysty Regex (UltraFast)**:
   - *Zaleta*: Błyskawiczny czas działania (<1ms/linia).
   - *Wada*: Wysoka liczba false negatives przy nazwiskach i nazwach firm (np. nie wykrywa "Jan Kowalski" bez słowa kluczowego "Pan").
   - *Status*: Pozostawiony jako wstępny filtr.

2. **LLM Guided Anonymization**:
   - *Zaleta*: Świetne rozumienie kontekstu (np. "mama" bez imienia to nie PII).
   - *Wada*: Zbyt wolny (2-5s/linia) i kosztowny do przetwarzania milionów dokumentów. Ryzyko halucynacji przy przepisywaniu tekstu.
   - *Status*: Odrzucony na rzecz modelu lokalnego.

**Wnioski i Finałowa Architektura:**
Postawiliśmy na **podejście hybrydowe**: Regex dla danych strukturalnych + Fine-tuned HerBERT NER dla kontekstu. To daje najlepszy balans szybkości, precyzji i bezpieczeństwa (działanie offline).

## Slajd 3: Architektura Systemu

**Pipeline Przetwarzania:**

1. **Input**: Surowy tekst.
2. **Regex Pre-scan**: Wykrycie PESEL, dowodów, dat, e-maili (100% precyzji dla formatów).
3. **HerBERT NER (v2)**: Model fine-tunowany na 3000+ przykładach. Wykrywa imiona, miasta i firmy z uwzględnieniem polskiej fleksji.
4. **Post-processing**: Czyszczenie artefaktów (np. ochrona "Dz. U.", łączenie rozerwanych tokenów).
5.  **Output**: Tekst z tagami `[name]`, `[city]` itp.

## Slajd 4: Wydajność i Wyniki

**Metryki (Anonimizacja):**

*   **Prędkość**: ~14 wierszy/sekundę (CPU M2 Max). Przetworzenie 3000 dokumentów w <4 minuty.
*   **Skuteczność**: Tag Ratio 1.01 (idealny balans między wykrywaniem a zachowaniem treści).
*   **Precyzja**: >99% dla PESEL i ID dzięki podwójnej weryfikacji.

**Zalety:**

*   Anonimizacja działa całkowicie offline (bezpieczeństwo danych).
*   Odporność na błędy OCR (literówki w nazwiskach).

## Slajd 5: Generacja Danych Syntetycznych

**Module Generatora (PLLuM):**

*   Wykorzystuje API modelu PLLuM do inteligentnej rekonstrukcji.
*   **Unikalna cecha**: Zachowanie fleksji (przypadków) i spójności kontekstowej (np. płeć zgodna z imieniem).
    *   `"Jadę do [city]"` -> *"Jadę do **Krakowa**"* (nie "Kraków").
*   Tworzy spójne, realistyczne dane testowe, które można bezpiecznie udostępniać.
