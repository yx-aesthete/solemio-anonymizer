#!/usr/bin/env python3
"""
V4 Training Data Generation:
Uses HerBERT tokenizer directly to ensure perfect alignment between
training data tokens and the model's vocabulary.
Handles 'sticky' tokens (e.g. "tel:500123456") correctly by tokenizing first.
"""

import json
import re
from transformers import AutoTokenizer
from typing import List, Tuple, Dict

# Load HerBERT tokenizer
print("Loading tokenizer...")
tokenizer = AutoTokenizer.from_pretrained("allegro/herbert-base-cased")

TAG_MAP = {
    'name': 'NAME', 'surname': 'SURNAME', 'age': 'AGE',
    'date-of-birth': 'DOB', 'date': 'DATE', 'sex': 'SEX',
    'religion': 'RELIGION', 'political-view': 'POLITICS',
    'ethnicity': 'ETHNICITY', 'sexual-orientation': 'ORIENTATION',
    'health': 'HEALTH', 'relative': 'RELATIVE',
    'city': 'CITY', 'address': 'ADDRESS',
    'email': 'EMAIL', 'phone': 'PHONE', 'pesel': 'PESEL',
    'document-number': 'DOC_NUM', 'company': 'COMPANY',
    'school-name': 'SCHOOL', 'job-title': 'JOB',
    'bank-account': 'BANK_ACC', 'credit-card-number': 'CREDIT_CARD',
    'username': 'USERNAME', 'secret': 'SECRET'
}

def find_replacements(original: str, anonymized: str) -> List[Tuple[int, int, str]]:
    """
    Compare original and anonymized strings to find replacements.
    Returns list of (start_char, end_char, tag).
    Using a diff-like approach by splitting by common separators is safer?
    Actually, let's use the [tag] markers in anonymized to find corresponding spans in original.
    """
    
    # 1. Find all [tags] in anonymized text
    tag_matches = list(re.finditer(r'\[([a-zA-Z0-9-]+)\]', anonymized))
    
    if not tag_matches:
        return []
        
    replacements = []
    
    # We need to map the position of [tag] back to the original text
    # Strategy: 
    # 1. Split anonymized by tags
    # 2. Find the text segments between tags in the original string
    # 3. The gaps between those segments in original are the PII values
    
    current_orig_pos = 0
    last_anon_end = 0
    
    for match in tag_matches:
        tag = match.group(1)
        tag_start = match.start()
        tag_end = match.end()
        
        # Text before this tag in anonymized
        prefix = anonymized[last_anon_end:tag_start]
        
        # Find this prefix in original, starting from current position
        # We take a generous slice of prefix if it's long to be unique, 
        # but short enough to avoid skipping repeated words
        
        if not prefix:
            # Tag at start or adjacent to previous tag
            # We can't easily find position without context.
            # Assume it starts immediately at current_orig_pos?
            # This is risky if we have "[name] [surname]" -> "Jan Kowalski"
            # But usually there is a space: "[name] [surname]" -> "Jan Kowalski"
            pass
        else:
            # Find prefix
            found_idx = original.find(prefix, current_orig_pos)
            if found_idx == -1:
                # Mismatch/alignment lost
                return []
            
            current_orig_pos = found_idx + len(prefix)
            
        # Now we are at the start of the PII in original.
        # Where does it end? We look at the text AFTER the tag in anonymized.
        
        # Find next static text anchor
        next_static_text = None
        search_start = tag_end
        
        # Look ahead for a substantial chunk of text to anchor on
        chunk_size = 5 # chars
        if search_start + chunk_size <= len(anonymized):
            next_static_text = anonymized[search_start:search_start+chunk_size]
        
        pii_end = -1
        
        if next_static_text:
            # Find this anchor in original
            anchor_idx = original.find(next_static_text, current_orig_pos)
            if anchor_idx != -1:
                pii_end = anchor_idx
            else:
                # Lost sync
                pass
        else:
            # End of string?
            if tag_end == len(anonymized):
                pii_end = len(original)
        
        if pii_end != -1:
            # Found range
            pii_value = original[current_orig_pos:pii_end]
            
            # Sanity check: PII shouldn't be empty or ridiculously long
            if 0 < len(pii_value) < 100:
                replacements.append((current_orig_pos, pii_end, tag))
                current_orig_pos = pii_end
            else:
                # Something wrong, maybe skipped too much
                pass
        else:
            # Could not determine end
            return []
            
        last_anon_end = tag_end
        
    return replacements

def tokenize_and_tag(text: str, replacements: List[Tuple[int, int, str]]) -> Dict:
    """
    Tokenize text using HerBERT tokenizer and assign BIO tags.
    """
    # Get subword tokens and their char offsets
    encoding = tokenizer(text, return_offsets_mapping=True, add_special_tokens=False)
    tokens = tokenizer.convert_ids_to_tokens(encoding['input_ids'])
    offsets = encoding['offset_mapping']
    
    tags = ['O'] * len(tokens)
    
    for start_char, end_char, tag_name in replacements:
        # Map tag name to BIO format
        norm_tag = TAG_MAP.get(tag_name, 'UNKNOWN')
        if norm_tag == 'UNKNOWN':
            continue
            
        # Find tokens that overlap with this char range
        entity_started = False
        
        for idx, (token_start, token_end) in enumerate(offsets):
            # Check overlap
            # Token is inside PII range if it overlaps significantly
            
            # Case 1: Exact match or inside
            # PII: [10, 20], Token: [10, 15] -> Start
            # PII: [10, 20], Token: [15, 20] -> Inside
            
            if token_end <= start_char or token_start >= end_char:
                continue
                
            # We have an overlap.
            # If it's the first token we found for this entity, B-TAG
            if not entity_started:
                tags[idx] = f'B-{norm_tag}'
                entity_started = True
            else:
                tags[idx] = f'I-{norm_tag}'
                
    return {
        'text': text,
        'tokens': tokens,
        'tags': tags
    }

def main():
    print("Processing files...")
    
    with open('requirements/orig.txt', 'r', encoding='utf-8') as f:
        orig_lines = [line.strip() for line in f if line.strip()]
    
    with open('requirements/anonimised.txt', 'r', encoding='utf-8') as f:
        anon_lines = [line.strip() for line in f if line.strip()]
        
    # Ensure equal length
    limit = min(len(orig_lines), len(anon_lines))
    orig_lines = orig_lines[:limit]
    anon_lines = anon_lines[:limit]
    
    valid_data = []
    
    for i, (orig, anon) in enumerate(zip(orig_lines, anon_lines)):
        if i % 100 == 0:
            print(f"Processed {i}/{limit}...")
            
        replacements = find_replacements(orig, anon)
        if not replacements:
            continue
            
        try:
            example = tokenize_and_tag(orig, replacements)
            # Only keep if we actually tagged something
            if any(t != 'O' for t in example['tags']):
                valid_data.append(example)
        except Exception as e:
            # Tokenizer error?
            continue
            
    print(f"Generated {len(valid_data)} training examples.")
    
    out_file = 'training_data_v2.jsonl'
    with open(out_file, 'w', encoding='utf-8') as f:
        for item in valid_data:
            f.write(json.dumps(item, ensure_ascii=False) + '\n')
            
    print(f"Saved to {out_file}")
    
    # Preview
    print("\nSample:")
    for i in range(min(3, len(valid_data))):
        print(valid_data[i])

if __name__ == "__main__":
    main()

