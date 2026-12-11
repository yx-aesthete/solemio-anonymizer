"""
Hybrid anonymization engine: NER + Regex + LLM verification

Strategy:
1. Use regex to detect obvious PII (PESEL, email, phone)
2. Use simple NER for names and locations
3. Use LLM ONLY for ambiguous cases (context-dependent)
4. Perform string replacement directly - never rewrite full text
"""

import re
import sys
from typing import List, Tuple, Dict
from src.utils.pllum_client import PLLuMClient
from src.anonymizer.prompts import get_anonymization_prompt
from langchain_core.output_parsers import StrOutputParser


class Entity:
    """Represents a detected PII entity"""
    def __init__(self, text: str, start: int, end: int, tag: str, confidence: float = 1.0):
        self.text = text
        self.start = start
        self.end = end
        self.tag = tag
        self.confidence = confidence

    def __repr__(self):
        return f"Entity({self.text!r}, {self.start}-{self.end}, {self.tag}, conf={self.confidence})"


class HybridAnonymizer:
    def __init__(self, use_llm_fallback=False, **client_kwargs):
        """
        Args:
            use_llm_fallback: If True, use LLM for ambiguous cases
        """
        self.use_llm_fallback = use_llm_fallback

        if use_llm_fallback:
            self.client = PLLuMClient(**client_kwargs)
            self.llm = self.client.get_llm()
            self.prompt = get_anonymization_prompt()
            self.chain = self.prompt | self.llm | StrOutputParser()

        # Allowed tags
        self.allowed_tags = {
            'name', 'surname', 'city', 'address', 'phone', 'email', 'pesel',
            'age', 'sex', 'date', 'date-of-birth', 'company', 'document-number',
            'job-title', 'relative', 'health', 'bank-account', 'username',
            'political-view', 'religion', 'secret', 'school-name', 'ethnicity',
            'sexual-orientation', 'credit-card-number'
        }

    def _detect_regex_entities(self, text: str) -> List[Entity]:
        """Detect high-confidence PII using regex"""
        entities = []

        # PESEL (11 digits)
        for match in re.finditer(r'\b\d{11}\b', text):
            entities.append(Entity(match.group(), match.start(), match.end(), 'pesel'))

        # Email
        for match in re.finditer(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text):
            entities.append(Entity(match.group(), match.start(), match.end(), 'email'))

        # Polish phone numbers
        # Exclude matches preceded by "Dz. U." or similar legal citations
        # STRICTER PATTERN: Require word boundaries or separators to avoid matching inside long numbers
        phone_pattern = r'(?<!Dz\. U\. )(?<!Dz\.U\. )(?<!poz\. )(?<!art\. )(?<!\d)(?:\+48\s?)?(?:\d{3}[\s-]\d{3}[\s-]\d{3}|\d{9})(?!\d)'
        
        for match in re.finditer(phone_pattern, text):
            # Extra check for date-like patterns that regex might catch (e.g. 2008 06 23)
            if re.match(r'^\d{4}[\s-]\d{2}[\s-]\d{2}$', match.group()):
                continue
            entities.append(Entity(match.group(), match.start(), match.end(), 'phone'))

        # Dates (various formats)
        date_patterns = [
            r'\b\d{2}[./\-]\d{2}[./\-]\d{4}\b',  # DD.MM.YYYY
            r'\b\d{4}[./\-]\d{2}[./\-]\d{2}\b',  # YYYY-MM-DD
            r'\b\d{1,2}\s+(?:stycznia|lutego|marca|kwietnia|maja|czerwca|lipca|sierpnia|września|października|listopada|grudnia)\s+\d{4}\b'
        ]
        for pattern in date_patterns:
            for match in re.finditer(pattern, text, re.IGNORECASE):
                entities.append(Entity(match.group(), match.start(), match.end(), 'date'))

        # Polish postal codes
        for match in re.finditer(r'\b\d{2}-\d{3}\b', text):
            # Postal code is part of address
            pass  # Will be captured in address detection

        # Bank account numbers (Polish IBAN)
        for match in re.finditer(r'\b(?:PL)?\d{26}\b', text):
            entities.append(Entity(match.group(), match.start(), match.end(), 'bank-account'))

        # Credit card (4 groups of 4 digits)
        for match in re.finditer(r'\b\d{4}[\s-]?\d{4}[\s-]?\d{4}[\s-]?\d{4}\b', text):
            entities.append(Entity(match.group(), match.start(), match.end(), 'credit-card-number'))

        # Document numbers (pattern: ABC123456)
        for match in re.finditer(r'\b[A-Z]{3}\d{6,}\b', text):
            entities.append(Entity(match.group(), match.start(), match.end(), 'document-number'))

        # NIP (10 digits with optional dashes)
        for match in re.finditer(r'\b\d{3}[\s-]?\d{3}[\s-]?\d{2}[\s-]?\d{2}\b', text):
            # Check if preceded by "NIP"
            preceding = text[max(0, match.start()-10):match.start()].lower()
            if 'nip' in preceding:
                entities.append(Entity(match.group(), match.start(), match.end(), 'company'))

        return entities

    def _detect_names_simple(self, text: str) -> List[Entity]:
        """Simple capitalized word heuristic for names"""
        entities = []

        # Common Polish verbs and words that are NOT names (lowercase for comparison)
        common_words = {
            'nie', 'znajdą', 'może', 'będzie', 'chce', 'musi', 'powinien',
            'dziś', 'jutro', 'wczoraj', 'rano', 'wieczorem', 'matka', 'ojciec',
            'talerzem', 'książką', 'domem', 'ulicą', 'miastem'
        }

        # Pattern 1: Name + Surname with space (Jan Kowalski)
        # Require context clues (preceded by name indicators) or strong capitalization
        # Now improved to catch names with common OCR typos (digits/symbols) in "Projected by" contexts
        
        # Contextual Name Pattern (handles typos if context is strong)
        context_keywords = r'(?:PROJEKTOWAŁ|SPRAWDZIŁ|OPRACOWAŁ|Kierownik|Inwestor|Prowadzi|mgr|inż\.?|dr)'
        # Allow surname to start with digit or symbol if context is strong (e.g. 5abak instead of Sabak)
        contextual_pattern = rf'{context_keywords}\s+(?:mgr\s+|inż\.?\s+|dr\s+)*([A-Z0-9|][a-zA-Z0-9|]+)\s+([A-Z0-9|][a-zA-Z0-9|]+)\b'
        
        for match in re.finditer(contextual_pattern, text):
             # We trust this more because of context
             entities.append(Entity(match.group(1), match.start(1), match.end(1), 'name', confidence=0.9))
             entities.append(Entity(match.group(2), match.start(2), match.end(2), 'surname', confidence=0.9))

        pattern_with_context = r'(?:Nazywam się|jestem|to|z)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)\b'

        for match in re.finditer(pattern_with_context, text, re.IGNORECASE):
            full_match = match.group()
            word1 = match.group(1).lower()
            word2 = match.group(2).lower()

            # Skip if these are common words, not names
            if word1 in common_words or word2 in common_words:
                continue

            # Skip if this looks like a company or institution
            if any(word in full_match.upper() for word in ['SP', 'ZO', 'SA', 'SPÓŁKA', 'PRZEDSIĘBIORSTWO']):
                continue

            # Skip if this looks like a city (common Polish cities)
            if any(city in full_match for city in ['Mińsk Mazowiecki', 'Bielsko-Biała', 'Nowy Sącz']):
                continue

            # First word = name
            name_start = match.start(1)
            name_end = match.end(1)
            entities.append(Entity(match.group(1), name_start, name_end, 'name', confidence=0.8))

            # Second word = surname
            surname_start = match.start(2)
            surname_end = match.end(2)
            entities.append(Entity(match.group(2), surname_start, surname_end, 'surname', confidence=0.8))

        # Pattern 2: Single name (after comma, in lists)
        # Example: "Julianna Zapadk4, 17 lat"
        name_after_comma = r',\s*([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż0-9]+)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż0-9]+),'

        for match in re.finditer(name_after_comma, text):
            word1 = match.group(1).lower()
            word2 = match.group(2).lower()

            if word1 not in common_words and word2 not in common_words:
                entities.append(Entity(match.group(1), match.start(1), match.end(1), 'name', confidence=0.7))
                entities.append(Entity(match.group(2), match.start(2), match.end(2), 'surname', confidence=0.7))

        return entities

    def _detect_addresses(self, text: str) -> List[Entity]:
        """Detect Polish addresses (ulica/ul. + street name + number + city)"""
        entities = []

        # Pattern: "przy ul. Nazwa 123" or "w Mieście przy ul. Nazwa 123"
        address_pattern = r'(?:przy\s+)?(?:ul\.?|ulica|ulicy)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?)\s+\d+[a-zA-Z]?(?:/\d+)?(?:\s+\d{2}-\d{3})?(?:\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?'

        for match in re.finditer(address_pattern, text, re.IGNORECASE):
            entities.append(Entity(match.group(), match.start(), match.end(), 'address'))

        return entities

    def _resolve_overlaps(self, entities: List[Entity]) -> List[Entity]:
        """Remove overlapping entities, keeping highest confidence"""
        if not entities:
            return []

        # Sort by start position
        entities = sorted(entities, key=lambda e: e.start)

        result = []
        for entity in entities:
            # Check if overlaps with last added entity
            if result and entity.start < result[-1].end:
                # Keep the one with higher confidence
                if entity.confidence > result[-1].confidence:
                    result[-1] = entity
            else:
                result.append(entity)

        return result

    def _detect_age(self, text: str) -> List[Entity]:
        """Detect age mentions (e.g., '17 lat', 'mam 25 lat')"""
        entities = []

        # Pattern: number + "lat" or "lata" or "rok/lata/latach"
        age_pattern = r'\b(\d{1,2})\s+(?:lat|lata|roku)\b'

        for match in re.finditer(age_pattern, text, re.IGNORECASE):
            age_value = int(match.group(1))
            # Only consider realistic ages (1-120)
            if 1 <= age_value <= 120:
                entities.append(Entity(match.group(1), match.start(1), match.end(1), 'age'))

        return entities

    def _detect_cities(self, text: str) -> List[Entity]:
        """Detect city names in non-address contexts"""
        entities = []

        # Common patterns: "w Mieście", "do Miasta", "z Miasta"
        # But NOT when followed by address markers like "przy ul."
        city_pattern = r'(?:w|do|z|ze)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?)\b(?!\s+przy)'

        for match in re.finditer(city_pattern, text):
            city_name = match.group(1)
            # Skip if this looks like a person name
            if not any(word in city_name for word in ['Jan', 'Anna', 'Piotr', 'Maria']):
                entities.append(Entity(city_name, match.start(1), match.end(1), 'city', confidence=0.6))

        return entities

    def _detect_relatives(self, text: str) -> List[Entity]:
        """Detect identifying relative mentions like 'mój brat Jan'"""
        entities = []

        # Pattern: "mój/moja brat/siostra/syn/córka Name"
        relative_pattern = r'(?:mój|moja|mojego|mojej)\s+(brat|siostra|syn|córka|ojciec|matka)\s+([A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+(?:\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+)?)'

        for match in re.finditer(relative_pattern, text, re.IGNORECASE):
            # Replace entire phrase "mój brat Jan" -> [relative]
            entities.append(Entity(match.group(), match.start(), match.end(), 'relative'))

        return entities

    def anonymize(self, text: str) -> str:
        """
        Anonymize text using hybrid approach.
        Returns text with PII replaced by tags.
        """
        if not text or not text.strip():
            return text

        # Step 1: Detect all entities
        all_entities = []
        all_entities.extend(self._detect_regex_entities(text))
        all_entities.extend(self._detect_names_simple(text))
        all_entities.extend(self._detect_addresses(text))
        all_entities.extend(self._detect_age(text))
        all_entities.extend(self._detect_cities(text))
        all_entities.extend(self._detect_relatives(text))

        # Step 2: Resolve overlaps
        entities = self._resolve_overlaps(all_entities)

        if not entities:
            return text

        # Step 3: Build result by replacing entities
        result = []
        last_end = 0

        for entity in entities:
            # Add text before entity (unchanged)
            result.append(text[last_end:entity.start])

            # Add tag
            result.append(f'[{entity.tag}]')

            last_end = entity.end

        # Add remaining text
        result.append(text[last_end:])

        return ''.join(result)

    async def anonymize_async(self, text: str) -> str:
        """Async version (just calls sync for now)"""
        return self.anonymize(text)
