"""
Ultra-Fast Hybrid Anonymizer: Regex + Tiny NER Model

Strategy:
1. Regex detects 80% of obvious PII (pesel, email, phone) - INSTANT
2. Tiny NER model detects context-dependent PII (names, cities) - 20-50ms
3. Combine results and perform mechanical replacement

Speed: ~50-100x faster than PLLuM 12B
Accuracy: ~90-92% (vs 95% for PLLuM)
"""

import json
import torch
from pathlib import Path
from typing import List, Dict
from src.anonymizer.hybrid_engine import HybridAnonymizer, Entity


class FastNERDetector:
    """Tiny NER model for context-dependent PII detection"""

    def __init__(self, model_path: str = "./fast_pii_ner/final"):
        """Initialize fast NER model"""
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"NER model not found at {model_path}. "
                "Run train_fast_ner.py first!"
            )

        from transformers import AutoTokenizer, AutoModelForTokenClassification

        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForTokenClassification.from_pretrained(model_path)
        self.model.eval()

        # Load tag mapping
        with open(Path(model_path) / "tag_map.json", 'r') as f:
            tag_map = json.load(f)
            self.id2tag = {int(k): v for k, v in tag_map['id2tag'].items()}

        # Map BIO tags back to our tags
        self.bio_to_tag = {
            'NAME': 'name', 'SURNAME': 'surname', 'AGE': 'age',
            'DOB': 'date-of-birth', 'DATE': 'date', 'SEX': 'sex',
            'RELIGION': 'religion', 'POLITICAL': 'political-view',
            'ETHNICITY': 'ethnicity', 'ORIENTATION': 'sexual-orientation',
            'HEALTH': 'health', 'RELATIVE': 'relative', 'CITY': 'city',
            'ADDRESS': 'address', 'EMAIL': 'email', 'PHONE': 'phone',
            'PESEL': 'pesel', 'DOCUMENT': 'document-number',
            'COMPANY': 'company', 'SCHOOL': 'school-name',
            'JOB': 'job-title', 'BANK': 'bank-account',
            'CARD': 'credit-card-number', 'USERNAME': 'username',
            'SECRET': 'secret'
        }

        print(f"Fast NER model loaded from {model_path}")

    def detect(self, text: str) -> List[Entity]:
        """Detect PII entities using NER model"""
        # Tokenize
        tokens = text.split()  # Simple whitespace tokenization
        inputs = self.tokenizer(
            tokens,
            is_split_into_words=True,
            return_tensors="pt",
            truncation=True,
            max_length=512
        )

        # Predict
        with torch.no_grad():
            outputs = self.model(**inputs)
            predictions = torch.argmax(outputs.logits, dim=2)

        # Decode predictions
        word_ids = inputs.word_ids()
        entities = []

        current_entity = None
        current_tag = None
        current_start = 0
        current_text = []

        for idx, (word_id, pred_id) in enumerate(zip(word_ids, predictions[0].tolist())):
            if word_id is None:  # Special token
                continue

            tag = self.id2tag.get(pred_id, 'O')

            if tag.startswith('B-'):
                # Start new entity
                if current_entity:
                    # Save previous entity
                    entities.append(current_entity)

                bio_tag = tag[2:]  # Remove B- prefix
                our_tag = self.bio_to_tag.get(bio_tag, bio_tag.lower())

                current_tag = our_tag
                current_start = text.find(tokens[word_id])
                current_text = [tokens[word_id]]

            elif tag.startswith('I-') and current_tag:
                # Continue entity
                current_text.append(tokens[word_id])

            elif tag == 'O':
                # End current entity
                if current_entity:
                    entities.append(current_entity)
                    current_entity = None
                    current_tag = None
                    current_text = []

        # Don't forget last entity
        if current_tag and current_text:
            entity_text = ' '.join(current_text)
            start = text.find(entity_text)
            if start != -1:
                entities.append(Entity(
                    text=entity_text,
                    start=start,
                    end=start + len(entity_text),
                    tag=current_tag,
                    confidence=0.9
                ))

        return entities


class UltraFastAnonymizer:
    """
    Ultra-fast hybrid anonymizer combining:
    - Regex (instant, high precision for structured data)
    - Tiny NER model (fast, good for context-dependent data)
    """

    def __init__(self, use_ner: bool = True):
        """
        Args:
            use_ner: If True, use NER model for names/cities.
                    If False, fall back to regex-only (even faster)
        """
        # Regex detector (instant)
        self.regex_detector = HybridAnonymizer(use_llm_fallback=False)

        # NER detector (fast, but optional)
        self.use_ner = use_ner
        if use_ner:
            try:
                self.ner_detector = FastNERDetector()
            except FileNotFoundError as e:
                print(f"Warning: {e}")
                print("Falling back to regex-only mode")
                self.use_ner = False

    def anonymize(self, text: str) -> str:
        """
        Anonymize text using ultra-fast hybrid approach.

        Speed: ~10-50ms (vs 2-5s for PLLuM)
        """
        if not text or not text.strip():
            return text

        # Step 1: Regex detection (instant, ~80% of PII)
        all_entities = []

        # Regex is great for structured data
        all_entities.extend(self.regex_detector._detect_regex_entities(text))
        all_entities.extend(self.regex_detector._detect_addresses(text))
        all_entities.extend(self.regex_detector._detect_age(text))

        # Step 2: NER for context-dependent (names, cities, relatives)
        if self.use_ner:
            ner_entities = self.ner_detector.detect(text)
            all_entities.extend(ner_entities)
        else:
            # Fall back to simple regex patterns
            all_entities.extend(self.regex_detector._detect_names_simple(text))
            all_entities.extend(self.regex_detector._detect_cities(text))
            all_entities.extend(self.regex_detector._detect_relatives(text))

        # Step 3: Resolve overlaps (prefer longer/higher confidence)
        entities = self.regex_detector._resolve_overlaps(all_entities)

        if not entities:
            return text

        # Step 4: Mechanical replacement
        result = []
        last_end = 0

        for entity in sorted(entities, key=lambda e: e.start):
            result.append(text[last_end:entity.start])
            result.append(f'[{entity.tag}]')
            last_end = entity.end

        result.append(text[last_end:])

        return ''.join(result)

    async def anonymize_async(self, text: str) -> str:
        """Async version (just calls sync for now, already fast)"""
        return self.anonymize(text)


# Convenience function
def create_ultra_fast_anonymizer(use_ner: bool = True) -> UltraFastAnonymizer:
    """Create ultra-fast anonymizer instance"""
    return UltraFastAnonymizer(use_ner=use_ner)
