# Prezentacja Projektu AnonimAIzer

## Slajd 1: Tytuł
**AnonimAIzer**
*Automatyczna anonimizacja i synteza danych wrażliwych*
Kategoria: DANE BEZ TWARZY
Zespół: AnonimAIzer

## Slajd 2: Problem i Rozwiązanie
**Wyzwanie:**
Masowe przetwarzanie dokumentów (umowy, zgłoszenia, maile) wymaga usuwania danych osobowych (RODO) przy zachowaniu kontekstu.

**Nasze Rozwiązanie:**
Architektura dwufazowa:
1.  **Faza Anonimizacji (Local/Secure)**: Przetwarzanie danych wrażliwych wyłącznie lokalnie za pomocą wyspecjalizowanego modelu HerBERT i Regex.
2.  **Faza Generacji (Cloud/Creative)**: Wykorzystanie potęgi dużych modeli językowych (PLLuM) do tworzenia wysokiej jakości danych syntetycznych w miejscu usuniętych informacji.

## Slajd 3: Architektura Systemu
**Pipeline Przetwarzania:**
1.  **Input**: Surowy tekst.
2.  **Regex Pre-scan**: Wykrycie PESEL, dowodów, dat, e-maili (100% precyzji dla formatów).
3.  **HerBERT NER (v2)**: Model fine-tunowany na 3000+ przykładach. Wykrywa imiona, miasta i firmy z uwzględnieniem polskiej fleksji.
4.  **Post-processing**: Czyszczenie artefaktów (np. ochrona "Dz. U.", łączenie rozerwanych tokenów).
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
