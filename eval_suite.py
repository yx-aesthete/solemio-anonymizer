import asyncio
import argparse
import json
import os
import time
import pandas as pd
import re
from tqdm import tqdm
from src.anonymizer import Anonymizer
from src.generator import Generator
from src import __version__ as SOLUTION_VERSION

# Versioning
ARTIFACT_VERSION = "v1"
OUTPUT_DIR = f"artifacts/{ARTIFACT_VERSION}/benchmark_results"
HISTORY_FILE = f"artifacts/{ARTIFACT_VERSION}/history.csv"

def extract_tags(text):
    return re.findall(r'\[.*?\]', text)

from src.utils.text_alignment import align_and_merge_texts

async def process_item(item, anonymizer, generator):
    item_id = item["id"]
    raw_text = item["raw"]
    golden_anon = item["anonymized"]
    description = item.get("description", "")
    category = item.get("category", "general")
    
    # --- 1. Evaluate Anonymizer (Raw -> Predicted Tags) ---
    start_time = time.time()
    try:
        pred_anon = await anonymizer.anonymize_async(raw_text)
        anon_time = time.time() - start_time
    except Exception as e:
        pred_anon = f"ERROR: {e}"
        anon_time = 0

    # Metrics for Anonymization
    golden_tags = extract_tags(golden_anon)
    pred_tags = extract_tags(pred_anon)
    
    common_tags = set(golden_tags) & set(pred_tags)
    missed_tags = list(set(golden_tags) - set(pred_tags))
    hallucinated_tags = list(set(pred_tags) - set(golden_tags))
    
    anon_recall = len(common_tags) / len(set(golden_tags)) if golden_tags else 1.0
    anon_precision = len(common_tags) / len(set(pred_tags)) if pred_tags else 1.0 if not golden_tags else 0.0
    
    anon_exact_match = (pred_anon.strip() == golden_anon.strip())

    # --- 2. Evaluate Generator (Predicted Tags -> Synthetic) ---
    # Prepare enriched text with <AVOID> tags
    enriched_input = align_and_merge_texts(raw_text, golden_anon)
    
    start_time = time.time()
    try:
        # Pass enriched text as input. No need for original_context param if prompt handles enriched input.
        pred_synth = await generator.generate_async(enriched_input)
        gen_time = time.time() - start_time
    except Exception as e:
        pred_synth = f"ERROR: {e}"
        gen_time = 0
        
    # Metrics for Generation
    remaining_tags = extract_tags(pred_synth)
    initial_tags_count = len(golden_tags)
    tags_filled_count = max(0, initial_tags_count - len(remaining_tags))
    gen_fill_rate = tags_filled_count / initial_tags_count if initial_tags_count > 0 else 1.0
    
    return {
        "solution_version": SOLUTION_VERSION,
        "id": item_id,
        "category": category,
        "description": description,
        "raw_input": raw_text,
        "golden_anon": golden_anon,
        "pred_anon": pred_anon,
        "anon_recall": round(anon_recall, 2),
        "anon_precision": round(anon_precision, 2),
        "anon_exact_match": anon_exact_match,
        "missed_tags": ", ".join(missed_tags),
        "hallucinated_tags": ", ".join(hallucinated_tags),
        "anon_latency_ms": round(anon_time * 1000, 0),
        "pred_synth": pred_synth,
        "gen_fill_rate": round(gen_fill_rate, 2),
        "gen_latency_ms": round(gen_time * 1000, 0)
    }

async def evaluate_suite_async(input_file, batch_size=10):
    print(f"Starting Async Evaluation Suite using {input_file}...")
    
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    anonymizer = Anonymizer()
    generator = Generator()
    
    results = []
    
    # Process in batches
    for i in tqdm(range(0, len(data), batch_size), desc="Benchmarking (Async)"):
        batch = data[i:i + batch_size]
        tasks = [process_item(item, anonymizer, generator) for item in batch]
        batch_results = await asyncio.gather(*tasks)
        results.extend(batch_results)

    return results, len(data)

def run_evaluation(input_file="test_data/golden_dataset.json"):
    results, total_cases = asyncio.run(evaluate_suite_async(input_file))
    
    # Save results
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_csv = f"{OUTPUT_DIR}/benchmark_results_{timestamp}.csv"
    
    df = pd.DataFrame(results)
    df.to_csv(output_csv, index=False)
    
    # Append to history
    avg_recall = df['anon_recall'].mean()
    avg_fill_rate = df['gen_fill_rate'].mean()
    
    history_entry = {
        "timestamp": timestamp,
        "solution_version": SOLUTION_VERSION,
        "dataset": os.path.basename(input_file),
        "avg_anon_recall": round(avg_recall, 4),
        "avg_gen_fill_rate": round(avg_fill_rate, 4),
        "total_cases": total_cases
    }
    
    hist_df = pd.DataFrame([history_entry])
    
    if os.path.exists(HISTORY_FILE):
        hist_df.to_csv(HISTORY_FILE, mode='a', header=False, index=False)
    else:
        hist_df.to_csv(HISTORY_FILE, mode='w', header=True, index=False)
        
    # Summary
    print("\n=== Benchmark Summary ===")
    print(f"Total Test Cases: {total_cases}")
    
    print(f"\nOverall Performance (v{SOLUTION_VERSION}):")
    print(f"Avg Anonymizer Recall: {df['anon_recall'].mean():.2%}")
    print(f"Avg Generator Fill Rate: {df['gen_fill_rate'].mean():.2%}")
    
    print(f"\nHistory saved to: {HISTORY_FILE}")
    
    print(f"\nCategory Breakdown:")
    category_stats = df.groupby('category')[['anon_recall', 'gen_fill_rate']].mean()
    print(category_stats.apply(lambda x: x.map('{:.2%}'.format)))
    
    print(f"\nDetailed results saved to: {output_csv}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default="test_data/golden_dataset.json")
    args = parser.parse_args()
    run_evaluation(args.input)
