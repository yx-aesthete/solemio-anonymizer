import argparse
import os
import json
import sys
from src.anonymizer import Anonymizer
from src.generator import Generator
from src.utils.data_loader import DataLoader

def main():
    parser = argparse.ArgumentParser(description="PLLuM Anonymization and Synthetic Data Generation Tool")
    parser.add_argument('mode', choices=['anonymize', 'generate', 'demo'], help='Mode of operation')
    parser.add_argument('--input', type=str, help='Input text or file path (optional)')
    parser.add_argument('--original', type=str, help='Original text for AVOID context (optional, generation only)')
    parser.add_argument('--output', type=str, help='Output file path (optional)')
    parser.add_argument('--format', choices=['text', 'json'], default='text', help='Output format (default: text)')
    parser.add_argument('--engine', choices=['llm', 'herbert'], default='llm', help='Anonymization engine (default: llm)')
    
    args = parser.parse_args()

    if args.mode == 'demo':
        run_demo()
    elif args.mode == 'anonymize':
        if not args.input:
            if args.format == 'json':
                print(json.dumps({"error": "--input required for anonymize mode"}))
            else:
                print("Error: --input required for anonymize mode.")
            return
        process_anonymization(args.input, args.output, args.format, args.engine)
    elif args.mode == 'generate':
        if not args.input:
            if args.format == 'json':
                print(json.dumps({"error": "--input required for generate mode"}))
            else:
                print("Error: --input required for generate mode.")
            return
        process_generation(args.input, args.output, args.format)

def run_demo():
    print("\n=== PLLuM System Demo ===\n")
    
    # Demo Anonymization
    print("--- Anonymization Demo (Raw -> Tags) ---")
    raw_text = "Nazywam się Jan Kowalski, mój numer to 500 123 456. Mieszkam w Warszawie."
    print(f"Input: {raw_text}")
    try:
        anonymizer = Anonymizer()
        anon_result = anonymizer.anonymize(raw_text)
        print(f"Output: {anon_result}\n")
    except Exception as e:
        print(f"Anonymization failed (check API key?): {e}\n")

    # Demo Generation
    print("--- Generation Demo (Tags -> Synthetic) ---")
    tagged_text = "Zgłoszenie od [name] [surname] z miasta [city]. Proszę o kontakt na numer [phone]."
    print(f"Input: {tagged_text}")
    try:
        generator = Generator()
        gen_result = generator.generate(tagged_text)
        print(f"Output: {gen_result}\n")
    except Exception as e:
        print(f"Generation failed (check API key?): {e}\n")

def process_anonymization(input_source, output_path, output_format='text', engine='llm'):
    if output_format == 'text':
        print(f"Starting anonymization for: {input_source} (Engine: {engine})")
    
    try:
        if engine == 'herbert':
            # Import lazily or ensure it's available
            from src.anonymizer import HerbertAnonymizer
            anonymizer = HerbertAnonymizer(use_ner=True)
        else:
            anonymizer = Anonymizer()
        
        results = []
        is_file = os.path.isfile(input_source)
        
        if is_file:
            with open(input_source, 'r', encoding='utf-8') as f:
                content = f.read()
            # Preserve empty lines at the end
            # Using splitlines() can lose the last empty line if the file ends with a newline
            # So we iterate over lines manually or handle the last part
            
            if content and content[-1] == '\n':
                lines = content[:-1].split('\n') # Split but respect trailing newline
                # We will add back the final newline when joining if we want exact reproduction
                # Actually, let's just split by '\n'
                # 'a\nb'.split('\n') -> ['a', 'b']
                # 'a\n'.split('\n') -> ['a', '']
                lines = content.split('\n')
                # If the file ends with \n, the last element is empty string
                # We should process it as an empty line (and anonymize it -> likely "")
                # But if we use "\n".join(), we'll get the same structure back.
            else:
                lines = content.split('\n')

            results = []
            for i, line in enumerate(lines):
                # Don't strip() before anonymizing if we want to preserve exact whitespace structure,
                # but usually whitespace at ends is not PII. However, anonymizer handles stripping internally?
                # The requirement says "One to one: Number of lines... identical".
                # If I strip and it becomes empty, I might skip processing?
                # The original code did `if line.strip(): ... else: ...`
                # This logic is fine as long as we append SOMETHING for every line.
                
                if line.strip():
                    results.append(anonymizer.anonymize(line))
                else:
                    # Preserve empty lines exactly as they were (or just empty string)
                    results.append(line) # Keep original whitespace if it was just whitespace
            
            final_output = "\n".join(results)
        else:
            # Treat as direct string input
            final_output = anonymizer.anonymize(input_source)

        if output_format == 'json':
            output_obj = {
                "input": input_source if not is_file else "file",
                "output": final_output,
                "status": "success"
            }
            print(json.dumps(output_obj))
            return

        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(final_output)
            print(f"Saved to {output_path}")
        else:
            print(final_output)
            
    except Exception as e:
        if output_format == 'json':
            print(json.dumps({"error": str(e), "status": "error"}))
        else:
            print(f"Error: {e}")

def process_generation(input_source, output_path, output_format='text'):
    if output_format == 'text':
        print(f"Starting generation for: {input_source}")
    
    try:
        generator = Generator()
        
        results = []
        is_file = os.path.isfile(input_source)
        
        if is_file:
            with open(input_source, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Use splitlines(keepends=False) or just split('\n') depending on exact requirement
            # Using the same logic as anonymization for consistency
            if content and content[-1] == '\n':
                lines = content[:-1].split('\n')
            else:
                lines = content.split('\n')

            # Open output file for incremental writing if output_path is provided
            out_f = None
            if output_path:
                out_f = open(output_path, 'w', encoding='utf-8')

            results = [] # Keep for stdout fallback if needed
            total = len(lines)
            
            for i, line in enumerate(lines):
                if i % 10 == 0:
                    print(f"Processing line {i+1}/{total}...")
                    
                if line.strip():
                    result = generator.generate(line)
                else:
                    result = line # Preserve empty lines
                
                if out_f:
                    out_f.write(result)
                    # Add newline if this is not the very last line of the file content
                    if i < total - 1:
                        out_f.write('\n')
                    out_f.flush()
                else:
                    results.append(result)

            if out_f:
                out_f.close()
                print(f"Saved to {output_path}")
                return

            final_output = "\n".join(results)
        else:
            final_output = generator.generate(input_source)

        if output_format == 'json':
            output_obj = {
                "input": input_source if not is_file else "file",
                "output": final_output,
                "status": "success"
            }
            print(json.dumps(output_obj))
            return

        if output_path:
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write(final_output)
            print(f"Saved to {output_path}")
        else:
            print(final_output)
            
    except Exception as e:
        if output_format == 'json':
            print(json.dumps({"error": str(e), "status": "error"}))
        else:
            print(f"Error: {e}")

if __name__ == "__main__":
    main()
