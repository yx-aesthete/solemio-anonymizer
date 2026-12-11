import asyncio
import json
import re
import time
import pandas as pd
import os
from tqdm import tqdm
from src.anonymizer import Anonymizer
from src.generator import Generator

# Weights
W_F1 = 0.35
W_PERF = 0.20
W_GEN = 0.20
W_CTX = 0.15
W_ING = 0.10

def extract_tags(text):
    return re.findall(r'\[.*?\]', text)

def calculate_f1(golden_tags, pred_tags):
    common = set(golden_tags) & set(pred_tags)
    if not golden_tags and not pred_tags:
        return 1.0
    if not golden_tags or not pred_tags:
        return 0.0
    
    precision = len(common) / len(set(pred_tags))
    recall = len(common) / len(set(golden_tags))
    
    if precision + recall == 0:
        return 0.0
    
    return 2 * (precision * recall) / (precision + recall)

async def eval_context(anonymizer, test_file="test_data/context_test.json"):
    print(f"--- Evaluating Context Distinction ({test_file}) ---")
    with open(test_file, 'r') as f:
        data = json.load(f)
    
    correct = 0
    total = len(data)
    
    for item in data:
        pred = await anonymizer.anonymize_async(item['raw'])
        pred_tags = extract_tags(pred)
        expected = item['expected_tags']
        
        # Strict check: Predicted tags must match expected tags exactly (ignoring order if needed, but here likely 1:1)
        # For context, we care that [city] is NOT [address] and vice versa.
        # We check if the SET of tags matches.
        if set(pred_tags) == set(expected):
            correct += 1
        else:
            # print(f"Context Fail: {item['raw']} -> Got {pred_tags}, Expected {expected}")
            pass
            
    score = correct / total if total > 0 else 0
    print(f"Context Score: {score:.2%}")
    return score

async def eval_morphology(generator, test_file="test_data/morphology_test.json"):
    print(f"--- Evaluating Morphology Generation ({test_file}) ---")
    with open(test_file, 'r') as f:
        data = json.load(f)
        
    correct = 0
    total = len(data)
    
    for item in data:
        pred = await generator.generate_async(item['anonymized'])
        regex = item.get('validation_regex')
        
        if regex:
            if re.search(regex, pred):
                correct += 1
            else:
                # print(f"Morph Fail: {item['anonymized']} -> {pred} (Regex: {regex})")
                pass
        else:
            # Fallback if no regex: check if tags are gone
            if not extract_tags(pred):
                correct += 1
                
    score = correct / total if total > 0 else 0
    print(f"Morphology Score: {score:.2%}")
    return score

async def eval_main(anonymizer, generator, test_file="test_data/golden_dataset.json", limit=50):
    print(f"--- Evaluating Main Dataset (F1 & Performance) limit={limit} ---")
    with open(test_file, 'r') as f:
        data = json.load(f)
        if limit:
            data = data[:limit]
            
    f1_scores = []
    latencies = []
    fill_rates = []
    
    for item in tqdm(data):
        start = time.time()
        pred_anon = await anonymizer.anonymize_async(item['raw'])
        lat = time.time() - start
        latencies.append(lat)
        
        golden_tags = extract_tags(item['anonymized'])
        pred_tags = extract_tags(pred_anon)
        f1 = calculate_f1(golden_tags, pred_tags)
        f1_scores.append(f1)
        
        # Generation (on GOLDEN anon to isolate error)
        pred_gen = await generator.generate_async(item['anonymized'])
        rem_tags = extract_tags(pred_gen)
        fill_rate = 1.0 if len(golden_tags) == 0 else max(0, (len(golden_tags) - len(rem_tags)) / len(golden_tags))
        fill_rates.append(fill_rate)
        
    avg_f1 = sum(f1_scores) / len(f1_scores) if f1_scores else 0
    avg_lat = sum(latencies) / len(latencies) if latencies else 0
    avg_fill = sum(fill_rates) / len(fill_rates) if fill_rates else 0
    
    # Normalize latency score: Target 50ms = 1.0, 500ms = 0.0
    # Linear decay? Or just inverse? Let's say 100ms is acceptable (1.0). 
    # Actually prompt says "terabytes", so speed is key. 
    # Let's set a soft target of 100ms per item (assuming short text).
    perf_score = min(1.0, 0.1 / avg_lat) if avg_lat > 0 else 0 
    
    print(f"Avg F1: {avg_f1:.2%}")
    print(f"Avg Latency: {avg_lat*1000:.1f}ms (Score: {perf_score:.2%})")
    print(f"Avg Fill Rate: {avg_fill:.2%}")
    
    return avg_f1, perf_score, avg_fill

async def run_full_eval():
    anonymizer = Anonymizer()
    generator = Generator()
    
    # 1. Context (15%)
    ctx_score = await eval_context(anonymizer)
    
    # 2. Morphology (Part of 20% Gen)
    morph_score = await eval_morphology(generator)
    
    # 3. Main (F1 35%, Perf 20%, Gen Fill Part of 20%)
    f1_score, perf_score, fill_score = await eval_main(anonymizer, generator)
    
    # Combine Gen Score (50% fill rate, 50% morphology)
    gen_score = (fill_score + morph_score) / 2
    
    # Final Weighted Score
    # Ingenuity (10%) is manual, assume 0 for automated script or max if we want to be optimistic?
    # Let's just output the automated part.
    
    total_score = (
        (f1_score * W_F1) +
        (perf_score * W_PERF) +
        (gen_score * W_GEN) +
        (ctx_score * W_CTX)
        # + (ingenuity * W_ING)
    )
    
    # Scale to 100 (excluding ingenuity which is 10%)
    max_automated = 0.90
    normalized_score = total_score / max_automated
    
    print("\n=== FINAL EVALUATION REPORT ===")
    print(f"1. Anonymization (F1) [35%]: {f1_score:.2%} -> {f1_score * W_F1:.3f}")
    print(f"2. Performance (Speed) [20%]: {perf_score:.2%} -> {perf_score * W_PERF:.3f}")
    print(f"3. Generation (Qual)  [20%]: {gen_score:.2%} -> {gen_score * W_GEN:.3f} (Fill: {fill_score:.2f}, Morph: {morph_score:.2f})")
    print(f"4. Context Distinction [15%]: {ctx_score:.2%} -> {ctx_score * W_CTX:.3f}")
    print(f"5. Ingenuity          [10%]: N/A (Manual)")
    print(f"------------------------------------------------")
    print(f"TOTAL AUTOMATED SCORE: {total_score:.3f} / {max_automated:.3f} ({normalized_score:.1%})")
    
    # Save to CSV
    results = {
        "timestamp": time.strftime("%Y%m%d_%H%M%S"),
        "f1_score": f1_score,
        "perf_score": perf_score,
        "gen_score": gen_score,
        "ctx_score": ctx_score,
        "total_score": total_score
    }
    pd.DataFrame([results]).to_csv(f"artifacts/v1/benchmark_results/comprehensive_{results['timestamp']}.csv", index=False)

if __name__ == "__main__":
    asyncio.run(run_full_eval())

