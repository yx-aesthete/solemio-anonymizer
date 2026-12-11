import difflib
import re

def align_and_merge_texts(raw_text, anonymized_text):
    """
    Aligns raw_text (with PII) and anonymized_text (with tags) to create
    a merged string where tags are enriched with <AVOID>original_value</AVOID>.
    """
    tokenizer_pattern = r'\[.*?\]|\{.*?\}|\w+|[^\w\s]|\s+'
    
    raw_tokens = re.findall(tokenizer_pattern, raw_text)
    anon_tokens = re.findall(tokenizer_pattern, anonymized_text)
    
    s = difflib.SequenceMatcher(None, raw_tokens, anon_tokens)
    result_parts = []
    
    # We need to buffer the last operation to see if we need to merge a delete into it
    last_op = None # {'type': '...', 'text': '...', 'is_tag_replace': bool}
    
    for tag, i1, i2, j1, j2 in s.get_opcodes():
        raw_segment_str = "".join(raw_tokens[i1:i2])
        anon_segment_str = "".join(anon_tokens[j1:j2])
        
        if tag == 'equal':
            # Flush last op
            if last_op:
                result_parts.append(last_op['text'])
                last_op = None
            result_parts.append(anon_segment_str)
            
        elif tag == 'replace':
            if last_op:
                result_parts.append(last_op['text'])
            
            is_tag = bool(re.search(r'\[.*?\]|\{.*?\}', anon_segment_str))
            if is_tag:
                # Start a tag replacement block
                # text = "[tag] <AVOID>raw_val" (we don't close </AVOID> yet in case of delete)
                # Actually, let's store structured data
                last_op = {
                    'type': 'replace',
                    'anon': anon_segment_str,
                    'raw': raw_segment_str,
                    'is_tag_replace': True,
                    'text': f"{anon_segment_str} <AVOID>{raw_segment_str}</AVOID>" # Default text if no merge
                }
            else:
                last_op = {
                    'type': 'replace',
                    'text': anon_segment_str,
                    'is_tag_replace': False
                }
                
        elif tag == 'delete':
            # If the previous op was a tag replace, merge this deleted raw content into its AVOID block
            if last_op and last_op.get('is_tag_replace'):
                # Update the text of last_op
                # Current: ... <AVOID>val</AVOID>
                # New: ... <AVOID>val deleted_val</AVOID>
                
                # We need to carefully strip the closing tag, append, and re-close
                current_raw = last_op['raw']
                new_raw = current_raw + raw_segment_str
                last_op['raw'] = new_raw
                last_op['text'] = f"{last_op['anon']} <AVOID>{new_raw}</AVOID>"
            else:
                # Just a delete, ignore it (it's gone in anon)
                pass
                
        elif tag == 'insert':
            if last_op:
                result_parts.append(last_op['text'])
                last_op = None
            result_parts.append(anon_segment_str)
            
    # Flush remaining
    if last_op:
        result_parts.append(last_op['text'])
            
    return "".join(result_parts)

def test_alignment():
    pairs = [
        ("Cześć Jan, co tam?", "Cześć [name], co tam?"),
        ("Mieszkam w Warszawie na ul. Złotej.", "Mieszkam w [city] na [address]."),
        ("Jan Kowalski (50 lat)", "[name] [surname] ([age] lat)"),
        ("tel: 500-100-200.", "tel: [phone]."),
        ("Mieszkam w Gdyni, ul. Morska 5", "Mieszkam w [city], [address]")
    ]
    
    print("Running improved alignment test v3 (merge deletes):")
    for r, a in pairs:
        print(f"Raw:  {r}")
        print(f"Anon: {a}")
        print(f"Mer:  {align_and_merge_texts(r, a)}")
        print("-" * 20)

if __name__ == "__main__":
    test_alignment()
