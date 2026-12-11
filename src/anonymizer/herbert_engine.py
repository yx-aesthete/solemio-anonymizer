import json
import re
import torch
from pathlib import Path
from typing import List, Dict
from transformers import AutoTokenizer, AutoModelForTokenClassification
from src.anonymizer.hybrid_engine import HybridAnonymizer, Entity


class HerbertNERDetector:
    """HerBERT NER model for context-dependent PII detection"""

    def __init__(self, model_path: str = "./herbert_pii_ner/final_v2"):
        """Initialize HerBERT NER model"""
        if not Path(model_path).exists():
            # Fallback to v1 model if v2 doesn't exist yet
            model_path = "./herbert_pii_ner/final"
            if not Path(model_path).exists():
                raise FileNotFoundError(
                    f"NER model not found at {model_path}. "
                    "Run finetune_herbert_ner_v2.py first!"
                )

        self.tokenizer = AutoTokenizer.from_pretrained(model_path)
        self.model = AutoModelForTokenClassification.from_pretrained(model_path)
        
        # Use MPS if available (Mac Silicon) or CUDA
        if torch.backends.mps.is_available():
            self.device = torch.device("mps")
            print("Using MPS (Metal) acceleration")
        elif torch.cuda.is_available():
            self.device = torch.device("cuda")
            print("Using CUDA acceleration")
        else:
            self.device = torch.device("cpu")
            print("Using CPU")
            
        self.model.to(self.device)
        self.model.eval()

        # Load tag mapping
        with open(Path(model_path) / "tag_map.json", 'r') as f:
            tag_map = json.load(f)
            # Ensure keys are integers
            self.id2tag = {int(k): v for k, v in tag_map['id2tag'].items()}

        # Map BIO tags back to our tags
        self.bio_to_tag = {
            'NAME': 'name', 'SURNAME': 'surname', 'AGE': 'age',
            'DOB': 'date-of-birth', 'DATE': 'date', 'SEX': 'sex',
            'RELIGION': 'religion', 'POLITICS': 'political-view',
            'ETHNICITY': 'ethnicity', 'ORIENTATION': 'sexual-orientation',
            'HEALTH': 'health', 'RELATIVE': 'relative', 'CITY': 'city',
            'ADDRESS': 'address', 'EMAIL': 'email', 'PHONE': 'phone',
            'PESEL': 'pesel', 'DOC_NUM': 'document-number',
            'COMPANY': 'company', 'SCHOOL': 'school-name',
            'JOB': 'job-title', 'BANK_ACC': 'bank-account',
            'CREDIT_CARD': 'credit-card-number', 'USERNAME': 'username',
            'SECRET': 'secret'
        }

        print(f"HerBERT NER model loaded from {model_path}")

    def detect(self, text: str) -> List[Entity]:
        """Detect PII entities using NER model"""
        # Tokenize
        # HerBERT tokenizer handles subwords. 
        # We need offset mappings to reconstruct entities in original text.
        inputs = self.tokenizer(
            text,
            return_tensors="pt",
            truncation=True,
            max_length=512,
            return_offsets_mapping=True
        )
        
        offset_mapping = inputs.pop("offset_mapping")[0]
        
        # Move inputs to device
        inputs = {k: v.to(self.device) for k, v in inputs.items()}

        # Predict
        with torch.no_grad():
            outputs = self.model(**inputs)
            predictions = torch.argmax(outputs.logits, dim=2)

        # Decode predictions
        entities = []
        
        current_entity = None
        current_tag = None
        current_start = 0
        current_text = []
        
        pred_ids = predictions[0].tolist()
        
        # Iterate through tokens and their offsets
        for idx, (pred_id, offset) in enumerate(zip(pred_ids, offset_mapping)):
            start, end = offset.tolist()
            
            if start == end: # Special token (CLS, SEP, PAD)
                continue
                
            tag = self.id2tag.get(pred_id, 'O')
            
            # Check if this token starts a new entity or continues one
            if tag.startswith('B-'):
                # Close previous entity if exists
                if current_entity:
                    # Validate email strictness before adding
                    if current_entity.tag == 'email' and '@' not in current_entity.text:
                        # Downgrade to username if no @, or discard if just a word?
                        # If it's a single word without @, it's likely a username or nothing.
                        # Let's change tag to 'username' if it looks like one, else discard?
                        # Safest: if no @, it's NOT an email. Maybe username.
                        current_entity.tag = 'username'
                        entities.append(current_entity)
                    else:
                        entities.append(current_entity)
                
                # Start new entity
                bio_tag = tag[2:]
                our_tag = self.bio_to_tag.get(bio_tag, bio_tag.lower())
                
                current_tag = our_tag
                current_start = start
                current_text = [text[start:end]]
                # Store start/end for final entity construction
                current_entity_start = start
                current_entity_end = end
                
                # Create entity object (will be updated if continued)
                current_entity = Entity(
                    text=text[start:end],
                    start=start,
                    end=end,
                    tag=our_tag,
                    confidence=0.9
                )
                
            elif tag.startswith('I-'):
                bio_tag = tag[2:]
                our_tag = self.bio_to_tag.get(bio_tag, bio_tag.lower())
                
                if current_entity and our_tag == current_tag:
                    # Continue entity
                    current_entity.end = end
                    current_entity.text = text[current_entity.start:end]
                else:
                    # Treat mismatched or standalone I- tag as B- tag (start new entity)
                    if current_entity:
                        if current_entity.tag == 'email' and '@' not in current_entity.text:
                            current_entity.tag = 'username'
                            entities.append(current_entity)
                        else:
                            entities.append(current_entity)
                    
                    current_tag = our_tag
                    current_start = start
                    current_text = [text[start:end]]
                    current_entity_start = start
                    current_entity_end = end
                    
                    current_entity = Entity(
                        text=text[start:end],
                        start=start,
                        end=end,
                        tag=our_tag,
                        confidence=0.8  # Slightly lower confidence for I- start
                    )
            
            elif tag == 'O':
                if current_entity:
                    if current_entity.tag == 'email' and '@' not in current_entity.text:
                        current_entity.tag = 'username'
                        entities.append(current_entity)
                    else:
                        entities.append(current_entity)
                    current_entity = None
                    current_tag = None
        
        # Append last entity
        if current_entity:
            if current_entity.tag == 'email' and '@' not in current_entity.text:
                current_entity.tag = 'username'
                entities.append(current_entity)
            else:
                entities.append(current_entity)

        return entities


class HerbertAnonymizer:
    """
    HerBERT-powered hybrid anonymizer
    """

    def __init__(self, use_ner: bool = True):
        # Regex detector (instant)
        self.regex_detector = HybridAnonymizer(use_llm_fallback=False)
        
        self.use_ner = use_ner
        if use_ner:
            try:
                self.ner_detector = HerbertNERDetector()
            except FileNotFoundError as e:
                print(f"Warning: {e}")
                print("Falling back to regex-only mode")
                self.use_ner = False

    def _post_process_cleanup(self, text: str) -> str:
        """
        Clean up residual PII that might have been missed or partially anonymized.
        """
        if not text:
            return text

        # 1. Fix partial tags (digits/letters glued to tags)
        # e.g. "0[phone]" -> "[phone]", "L[phone]" -> "[phone]"
        text = re.sub(r'\b[a-zA-Z0-9]+\[(phone|pesel|document-number)\]', r'[\1]', text)
        text = re.sub(r'\[(phone|pesel|document-number)\][a-zA-Z0-9]+\b', r'[\1]', text)
        
        # 2. Catch missed postal codes (DD-DDD)
        # e.g. "72-833" -> "[address]"
        text = re.sub(r'\b\d{2}-\d{3}\b', '[address]', text)
        
        # 3. Catch missed document numbers (2-3 letters + 4-7 digits)
        # e.g. "VS6765", "DE7715"
        # Be careful not to catch normal words, ensure uppercase letters
        text = re.sub(r'\b[A-Z]{2,3}\s?\d{4,7}\b', '[document-number]', text)
        
        # 4. Catch long numeric IDs with dashes (e.g. credit cards or other IDs)
        # e.g. 3144-7763-8099
        text = re.sub(r'\b\d{4}[-\s]\d{4}[-\s]\d{4}(?:[-\s]\d{4})?\b', '[document-number]', text)
        
        # 7. Protect Legal Citations (Dz. U., poz., art.) and Technical Terms
        
        # Fix legal citations being tagged as phone/doc numbers
        # "Dz U [phone]" -> "Dz U [legal]"? No, revert to text if possible, or just strip tag.
        # Since we lost the original text in replacement, we can only heuristically fix.
        # But better: check for common prefixes like "Dz. U.", "poz.", "art."
        
        # If we see "Dz U [phone]" or "Dz. U. [phone]", it's likely a year/number.
        # We can't restore the number without the original, but we can rename the tag to [legal-ref] 
        # or just accept it as is. The user complaint was about "residue" or "bad detection".
        # Let's just try to clean up the spacing.
        
        # Fix technical terms like "DN[document-number]" (from DN110)
        # If the tag is [document-number] and preceded by "DN", "PN", "EN" (norms), remove tag?
        # Actually, the tag replaced the number. So "DN[document-number]" is what we have.
        # We can replace it with "DN[technical-param]" or just "[technical-param]".
        text = re.sub(r'\b(DN|PN|EN|SN)\s*\[(document-number|phone)\]', r'\1 [number]', text)
        
        # Fix "Dz U [phone]" -> "Dz U [number]"
        text = re.sub(r'\b(Dz\.?\s?U\.?)\s*\[(phone|document-number|date)\]', r'\1 [number]', text)
        
        # Fix [city] suffixes like "[city]ski" -> "[city]"
        text = re.sub(r'\[city\]([a-ząćęłńóśźż]+)', r'[city]', text, flags=re.IGNORECASE)
        text = re.sub(r'([a-zA-Ząćęłńóśźż]+)\[city\]', r'[city]', text, flags=re.IGNORECASE)

        # 5. Anonymize Sex/Gender (explicit words)
        # Also handle "wdowa" (widow) -> [sex]
        text = re.sub(r'\b(mężczyzna|kobieta|płeć męska|płeć żeńska|wdowa|wdowiec)\b', '[sex]', text, flags=re.IGNORECASE)
        
        # Fix partial matches like "[sex]dowa" -> "[sex]" (if it happened)
        text = re.sub(r'\[sex\][a-z]+', '[sex]', text, flags=re.IGNORECASE)
        
        # 6. Address Cleanup
        # Fix "[address] w [address]" -> "[address]"
        while re.search(r'\[address\]\s*(?:w|ul\.|przy)?\s*\[address\]', text, flags=re.IGNORECASE):
            text = re.sub(r'\[address\]\s*(?:w|ul\.|przy)?\s*\[address\]', '[address]', text, flags=re.IGNORECASE)

        # Fix "[address] postal-code City" residues
        # e.g. "[address] 2D-334 Posnań"
        text = re.sub(r'\[address\]\s+[0-9]{2}[-\s]?[0-9]{3}\s+[A-ZĄĆĘŁŃÓŚŹŻ][a-ząćęłńóśźż]+', '[address]', text)
        text = re.sub(r'\[address\]\s+[0-9]{2}[-\s]?[0-9]{3}', '[address]', text)

        # 7. Merge identical adjacent tags (general rule)
        # This covers [phone][phone], [age][age], [document-number][document-number] etc.
        for tag in ['phone', 'document-number', 'age', 'email', 'pesel', 'date', 'name', 'surname', 'sex', 'address', 'company']:
            pattern = f'\\[{tag}\\]\\s*\\[{tag}\\]'
            while re.search(pattern, text, flags=re.IGNORECASE):
                text = re.sub(pattern, f'[{tag}]', text, flags=re.IGNORECASE)
                
        # 8. Email cleanup (garbage before tag)
        # Fix "rpi€[email]" -> " [email]"
        text = re.sub(r'[€<>:;,"\'\s]+\[email\]', ' [email]', text)
        # Fix specific "julital<[email]" case (word characters followed by <)
        text = re.sub(r'\b\w+<\[email\]', '[email]', text)

        # 9. Name cleanup
        # Fix "[name]om" -> "[name]" (from Ziom -> [name]om)
        text = re.sub(r'\[name\]om\b', '[name]', text)
        
        # 10. Messy sequences cleanup
        # e.g. "[name][surname][company][surname]" -> "[name] [surname]" logic is hard to generalize safely.
        # But we can try to reduce "[name][surname][name]" -> "[name] [surname]"
        text = re.sub(r'\[name\]\[surname\]\[name\]', '[name] [surname]', text)

        # 11. Email validation and cleanup
        # Fix [email][username] -> [email]
        text = re.sub(r'\[email\]\[username\]', '[email]', text)

        # 12. Name/Surname/Company sequence cleanup
        # Fix "[name][company]" -> "[name] [surname]"
        text = re.sub(r'\[name\]\[company\]', '[name] [surname]', text)
        text = re.sub(r'\[name\]\s+\[company\]', '[name] [surname]', text)

        # 13. Fix Price/Number leaks
        # If > 10 digits followed by zł, anonymize as [number]
        text = re.sub(r'\b\d{10,}\s?zł\b', '[number] zł', text)
        
        # 14. Date cleanup
        # Ensure date regex covers DD.MM.YYYY if missed
        date_pattern = r'\b\d{2}\.\d{2}\.\d{4}\b'
        text = re.sub(date_pattern, '[date]', text)

        return text

    def anonymize(self, text: str) -> str:
        if not text or not text.strip():
            return text

        # Step 1: Regex detection
        all_entities = []
        all_entities.extend(self.regex_detector._detect_regex_entities(text))
        all_entities.extend(self.regex_detector._detect_addresses(text))
        # all_entities.extend(self.regex_detector._detect_age(text)) # Regex age often false positive

        # Step 2: NER
        if self.use_ner:
            ner_entities = self.ner_detector.detect(text)
            all_entities.extend(ner_entities)
        else:
            all_entities.extend(self.regex_detector._detect_names_simple(text))
            all_entities.extend(self.regex_detector._detect_cities(text))
            
        # Step 3: Resolve overlaps
        entities = self.regex_detector._resolve_overlaps(all_entities)

        if not entities:
            return self._post_process_cleanup(text)

        # Step 4: Replacement
        result = []
        last_end = 0

        for entity in sorted(entities, key=lambda e: e.start):
            # Add text before entity
            result.append(text[last_end:entity.start])
            # Add replacement tag
            result.append(f'[{entity.tag}]')
            last_end = entity.end

        result.append(text[last_end:])
        
        # Step 5: Post-processing cleanup
        final_text = ''.join(result)
        return self._post_process_cleanup(final_text)

    async def anonymize_async(self, text: str) -> str:
        return self.anonymize(text)
