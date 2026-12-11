
import argparse
import time
import platform
import psutil
import os
import re
from datetime import datetime
from src.anonymizer.herbert_engine import HerbertAnonymizer
from src.generator.engine import Generator

def analyze_and_generate_artifacts(orig_path, ref_path, team_name="no_face_data"):
    print(f"Starting analysis for team: {team_name}")
    print(f"Reading {orig_path}...")
    
    with open(orig_path, 'r', encoding='utf-8') as f:
        orig_lines = f.readlines()
        
    print(f"Loaded {len(orig_lines)} lines.")
    
    # Initialize Engine
    print("Initializing Anonymization Engine...")
    start_load = time.time()
    anonymizer = HerbertAnonymizer(use_ner=True)
    load_time = time.time() - start_load
    print(f"Model loaded in {load_time:.2f}s")
    
    # Initialize Generator for synthetic data showcase
    print("Initializing Generator Engine...")
    generator = Generator()
    
    # 1. Anonymization Run
    start_process = time.time()
    output_lines = []
    
    print("Running anonymization...")
    
    batch_size = 50
    total_lines = len(orig_lines)
    
    for i in range(0, total_lines, batch_size):
        batch = orig_lines[i:i+batch_size]
        # Progress bar visual
        progress = (i / total_lines) * 100
        print(f"[{'=' * int(progress // 5)}{' ' * (20 - int(progress // 5))}] {progress:.1f}% ({i}/{total_lines})", end='\r')
        
        for line in batch:
            anon = anonymizer.anonymize(line.strip())
            output_lines.append(anon)
            
    print(f"[{'=' * 20}] 100.0% ({total_lines}/{total_lines})")
        
    total_process_time = time.time() - start_process
    avg_time_per_line = total_process_time / len(orig_lines) if orig_lines else 0
    
    # 2. Generate output file
    output_filename = f"output_{team_name}.txt"
    with open(output_filename, 'w', encoding='utf-8') as f:
        for line in output_lines:
            f.write(line + "\n")
    print(f"Generated {output_filename}")
    
    # 3. Generate performance file
    perf_filename = f"performance_{team_name}.txt"
    hardware_info = f"{platform.machine()} / {platform.processor()}"
    try:
        # Try to get more detailed CPU info if possible
        if platform.system() == "Darwin":
            hardware_info = os.popen("sysctl -n machdep.cpu.brand_string").read().strip()
        elif platform.system() == "Linux":
            hardware_info = os.popen("cat /proc/cpuinfo | grep 'model name' | uniq").read().strip().split(":")[1].strip()
    except:
        pass

    with open(perf_filename, 'w', encoding='utf-8') as f:
        f.write(f"Time: {total_process_time:.2f}\n")
        f.write(f"Hardware: Type: CPU\n")
        f.write(f"Model: {hardware_info}\n")
        f.write(f"API: NIE\n") # Local model
        f.write(f"Model: HerBERT (allegro/herbert-base-cased) fine-tuned for NER + Regex Hybrid Engine\n")
    print(f"Generated {perf_filename}")
    
    # 4. Evaluation against Reference (if provided)
    if ref_path and os.path.exists(ref_path):
        print("Evaluating against reference...")
        with open(ref_path, 'r', encoding='utf-8') as f:
            ref_lines = [l.strip() for l in f.readlines()]
            
        # Simple Tag Count Metric
        ref_tags = sum(line.count('[') for line in ref_lines)
        gen_tags = sum(line.count('[') for line in output_lines)
        
        # Exact Match Metric (very strict)
        exact_matches = sum(1 for o, r in zip(output_lines, ref_lines) if o.strip() == r.strip())
        
        print(f"\n--- EVALUATION RESULTS ---")
        print(f"Reference Tags: {ref_tags}")
        print(f"Generated Tags: {gen_tags}")
        print(f"Tag Ratio: {gen_tags/ref_tags if ref_tags else 0:.2f}")
        print(f"Exact Line Matches: {exact_matches}/{len(orig_lines)} ({exact_matches/len(orig_lines)*100:.1f}%)")
        
    # 5. Synthetic Generation Showcase
    synthetic_filename = f"synthetic_generation_{team_name}.md"
    with open(synthetic_filename, 'w', encoding='utf-8') as f:
        f.write(f"# Generowanie Danych Syntetycznych - Zespół {team_name}\n\n")
        f.write("## Mechanizm\n")
        f.write("Wykorzystujemy model PLLuM (lub inny LLM) do inteligentnej generacji danych, dbając o kontekst i fleksję.\n")
        f.write("Zamiast prostego słownika, model językowy rozumie gramatykę zdania.\n\n")
        
        f.write("## Walka z fleksją\n")
        f.write("Model LLM automatycznie odmienia wstawiane słowa. Na przykład:\n")
        f.write("- 'Mieszkam w [city]' -> 'Mieszkam w Warszawie' (Miejscownik)\n")
        f.write("- 'Jadę do [city]' -> 'Jadę do Krakowa' (Dopełniacz)\n\n")
        
        f.write("## Log z przykładami (Showcase)\n")
        
        # Generate a few live examples
        examples = [
            "Spotkałem się z [name] w [city].",
            "Firma [company] ogłasza upadłość.",
            "Mój numer to [phone], zadzwoń wieczorem.",
            "Pacjent [name] [surname], lat [age], zgłosił się z bólem głowy."
        ]
        
        for ex in examples:
            try:
                syn = generator.generate(ex)
                f.write(f"**Szablon:** `{ex}`\n")
                f.write(f"**Wynik:** `{syn}`\n\n")
            except Exception as e:
                f.write(f"**Szablon:** `{ex}`\n")
                f.write(f"**Wynik:** (Error generating: {e})\n\n")
                
    print(f"Generated {synthetic_filename}")
    
    # 6. Preprocessing MD
    prep_filename = f"preprocessing_{team_name}.md"
    with open(prep_filename, 'w', encoding='utf-8') as f:
        f.write(f"# Preprocessing - Zespół {team_name}\n\n")
        f.write("## 1. Tokenizacja\n")
        f.write("Użyliśmy tokenizera HerBERT, aby zapewnić zgodność subwordów z modelem BERT.\n")
        f.write("To pozwoliło na precyzyjne oznaczanie granic jednostek (np. oddzielenie 'tel:' od numeru).\n\n")
        f.write("## 2. Czyszczenie danych\n")
        f.write("Zastosowaliśmy regexy do normalizacji formatów dat i numerów telefonów przed podaniem ich do modelu.\n")
        f.write("Usunęliśmy również artefakty OCR w danych treningowych.\n")
    print(f"Generated {prep_filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--orig", default="requirements/orig.txt", help="Path to original file")
    parser.add_argument("--ref", default="requirements/anonimised.txt", help="Path to reference file")
    parser.add_argument("--team", default="AnonimAIzer", help="Team name")
    
    args = parser.parse_args()
    
    analyze_and_generate_artifacts(args.orig, args.ref, args.team)

