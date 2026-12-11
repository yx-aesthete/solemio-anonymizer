import os
import json
import re
import random
from src.utils.data_loader import DataLoader

def categorize_text(text):
    text_lower = text.lower()
    if any(x in text_lower for x in ['art.', 'ustawa', 'decyzja', 'pouczenie', 'regulamin', 'sąd', 'wyrok']):
        return 'legal'
    if any(x in text_lower for x in ['siemka', 'hej', 'cześć', 'witaj', 'lol', 'wtf', 'spoko', 'nara']):
        return 'casual'
    if any(x in text_lower for x in ['faktura', 'nip', 'regon', 'sp. z o.o.', 's.a.', 'zamówienie', 'oferta']):
        return 'business'
    if any(x in text_lower for x in ['pacjent', 'lek.', 'szpital', 'badanie', 'diagnoza']):
        return 'medical'
    return 'general'

def clean_text(text):
    # Remove wrapping quotes if they exist (artifact of some csv/txt exports)
    text = text.strip()
    if text.startswith('"') and text.endswith('"'):
        text = text[1:-1]
    if text.startswith("'") and text.endswith("'"):
        text = text[1:-1]
    return text.strip()

def convert_to_json(sample_size=100, output_path="test_data/golden_dataset.json"):
    print("Loading raw data...")
    loader = DataLoader()
    orig_lines, anon_lines = loader.load_data()
    
    print(f"Initial lines: {len(orig_lines)}")
    
    pairs = []
    for i, (orig, anon) in enumerate(zip(orig_lines, anon_lines)):
        orig = clean_text(orig)
        anon = clean_text(anon)
        
        if not orig.strip():
            continue
            
        # Check for tags in orig
        tags = re.findall(r'\[.*?\]', orig)
        has_tags = bool(tags)
        
        # Heuristic: if line is very short (< 10 chars) it might be noise
        if len(orig) < 10:
            continue
            
        category = categorize_text(anon)
        
        pairs.append({
            "id": f"golden_{i+1}",
            "raw": anon,          # Input for Anonymizer (Synthetic PII)
            "anonymized": orig,   # Target for Anonymizer (Tags) / Input for Generator
            "description": f"Line {i+1} from requirements files. Contains tags: {', '.join(set(tags))}",
            "category": category,
            "has_tags": has_tags,
            "expected_tags": list(set(tags)) # Store unique expected tags for quick reference
        })
    
    # Stratified sampling
    categories = ['legal', 'casual', 'business', 'medical', 'general']
    final_sample = []
    
    print(f"Found {len(pairs)} valid pairs. Sampling {sample_size}...")
    
    target_per_cat = sample_size // len(categories)
    
    for cat in categories:
        cat_items = [p for p in pairs if p['category'] == cat]
        # Prioritize items with tags for better metric utility
        tagged_items = [p for p in cat_items if p['has_tags']]
        
        # Take mostly tagged items
        k = min(len(cat_items), target_per_cat)
        
        if cat_items:
            # Prefer tagged items if available
            if len(tagged_items) >= k:
                sample = random.sample(tagged_items, k)
            else:
                sample = tagged_items + random.sample([x for x in cat_items if x not in tagged_items], k - len(tagged_items))
            final_sample.extend(sample)
            
    # Fill remaining
    remaining_needed = sample_size - len(final_sample)
    if remaining_needed > 0:
        remaining_pool = [p for p in pairs if p not in final_sample]
        if remaining_pool:
            final_sample.extend(random.sample(remaining_pool, min(len(remaining_pool), remaining_needed)))
            
    final_sample.sort(key=lambda x: int(x['id'].split('_')[1]))
    
    with open(output_path, 'w', encoding='utf-8') as f:
        json.dump(final_sample, f, indent=4, ensure_ascii=False)
        
    print(f"Saved {len(final_sample)} items to {output_path}")
    
    from collections import Counter
    stats = Counter(p['category'] for p in final_sample)
    print("Category distribution:", dict(stats))

if __name__ == "__main__":
    convert_to_json()
