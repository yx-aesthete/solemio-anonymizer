import asyncio
import time
import json
import pandas as pd
import argparse
import os
from src.anonymizer import Anonymizer
from src.generator import Generator
from src.utils.text_alignment import align_and_merge_texts
import re

OUTPUT_DIR = "artifacts/benchmark_speed"
os.makedirs(OUTPUT_DIR, exist_ok=True)

def extract_tags(text):
    return re.findall(r'\[.*?\]', text)

async def benchmark_item(item, anonymizer, generator):
    item_id = item["id"]
    raw_text = item["raw"]
    golden_anon = item["anonymized"]
    
    # 1. Anonymization
    start_anon = time.time()
    try:
        pred_anon = await anonymizer.anonymize_async(raw_text)
        anon_time = time.time() - start_anon
        anon_success = True
    except Exception as e:
        error_msg = str(e)
        if "maximum context length" in error_msg:
            print(f"  [Limit Exceeded] {error_msg.split('Example')[0]}...") # Truncate for readability
        else:
            print(f"  [Error] {e}")
        pred_anon = ""
        anon_time = 0
        anon_success = False

    # Anonymization Correctness (Recall)
    if anon_success:
        golden_tags = extract_tags(golden_anon)
        pred_tags = extract_tags(pred_anon)
        common_tags = set(golden_tags) & set(pred_tags)
        anon_recall = len(common_tags) / len(set(golden_tags)) if golden_tags else 1.0
        # Basic check: is output suspiciously short?
        is_valid_anon = len(pred_anon) > len(raw_text) * 0.5 and anon_recall > 0.7
    else:
        is_valid_anon = False

    # 2. Generation
    # We use golden anonymized text for generation input to isolate generator performance
    enriched_input = align_and_merge_texts(raw_text, golden_anon)
    
    start_gen = time.time()
    try:
        pred_synth = await generator.generate_async(enriched_input)
        gen_time = time.time() - start_gen
        gen_success = True
    except Exception as e:
        error_msg = str(e)
        if "maximum context length" in error_msg:
             print(f"  [Limit Exceeded] {error_msg.split('Example')[0]}...")
        else:
            print(f"  [Error] {e}")
        pred_synth = ""
        gen_time = 0
        gen_success = False

    # Generation Correctness (Fill Rate)
    if gen_success:
        remaining_tags = extract_tags(pred_synth)
        initial_tags_count = len(extract_tags(golden_anon))
        tags_filled_count = max(0, initial_tags_count - len(remaining_tags))
        gen_fill_rate = tags_filled_count / initial_tags_count if initial_tags_count > 0 else 1.0
        
        # Check if output got truncated (simple heuristic: checks if it ends with punctuation or seems complete)
        # This is hard to perfect, but let's assume if it's significantly shorter than input it might be cut off.
        # Better: check if we hit max tokens? We don't have the finish reason here easily without diving into response metadata.
        # We'll rely on fill rate and length comparison.
        is_valid_gen = len(pred_synth) > len(golden_anon) * 0.8 and gen_fill_rate > 0.8
    else:
        is_valid_gen = False

    return {
        "anon_time": anon_time,
        "gen_time": gen_time,
        "anon_valid": is_valid_anon,
        "gen_valid": is_valid_gen,
        "pred_anon_len": len(pred_anon),
        "pred_synth_len": len(pred_synth)
    }

async def run_benchmark(input_file, max_tokens_list):
    with open(input_file, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # Limit to first 5 items for speed if dataset is large
    subset = data[:5]
    
    results = []

    print(f"Running benchmark on {len(subset)} items with max_tokens: {max_tokens_list}")

    for mt in max_tokens_list:
        print(f"\nTesting max_tokens = {mt}...")
        
        # Re-initialize with new max_tokens
        # We assume we want to test both, but typically max_tokens is more critical for Generation (which produces long output)
        # Anonymizer usually outputs text similar in length to input.
        # We'll apply the limit to both for consistency, or maybe just Generator? 
        # The user asked generally "parameters of model".
        
        anonymizer = Anonymizer(max_tokens=mt)
        generator = Generator(max_tokens=mt)
        
        for item in subset:
            res = await benchmark_item(item, anonymizer, generator)
            res["max_tokens"] = mt
            res["item_id"] = item["id"]
            results.append(res)
            print(f"  Item {item['id']}: Anon {res['anon_time']:.2f}s (Valid: {res['anon_valid']}), Gen {res['gen_time']:.2f}s (Valid: {res['gen_valid']})")

    return results

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=str, default="test_data/mini_eval_set.json")
    args = parser.parse_args()
    
    # If mini_eval_set doesn't exist, use golden_dataset
    if not os.path.exists(args.input):
        args.input = "test_data/golden_dataset.json"
        
    # Define the range of max_tokens to test
    # Starting small to see failure point, going up to see latency impact
    tokens_to_test = [256, 512, 1024, 2048, 4096]
    
    results = asyncio.run(run_benchmark(args.input, tokens_to_test))
    
    df = pd.DataFrame(results)
    
    # Calculate summary stats
    summary = df.groupby("max_tokens").agg({
        "anon_time": "mean",
        "gen_time": "mean",
        "anon_valid": "mean", # % valid
        "gen_valid": "mean"   # % valid
    }).reset_index()
    
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_file = f"{OUTPUT_DIR}/speed_benchmark_{timestamp}.csv"
    summary.to_csv(output_file, index=False)
    
    print("\n=== Benchmark Results ===")
    print(summary.to_string())
    print(f"\nDetailed results saved to {output_file}")

