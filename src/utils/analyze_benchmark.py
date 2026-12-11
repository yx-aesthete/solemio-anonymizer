import pandas as pd
import json
import os
from collections import Counter

def analyze_benchmark(file_path):
    if not os.path.exists(file_path):
        print(f"File not found: {file_path}")
        return

    df = pd.read_csv(file_path)
    
    # Filter for low performance
    low_recall = df[df['anon_recall'] < 0.95]
    
    stats = {
        "total_samples": len(df),
        "low_recall_count": len(low_recall),
        "avg_recall": df['anon_recall'].mean(),
        "avg_precision": df['anon_precision'].mean(),
    }

    # Tag Analysis
    missed_tags_counter = Counter()
    hallucinated_tags_counter = Counter()
    
    category_stats = {}

    for _, row in df.iterrows():
        cat = row['category']
        if cat not in category_stats:
            category_stats[cat] = {"total": 0, "missed": Counter(), "hallucinated": Counter(), "recall_sum": 0}
        
        category_stats[cat]["total"] += 1
        category_stats[cat]["recall_sum"] += row['anon_recall']

        if pd.notna(row['missed_tags']):
            # Split by comma if multiple tags, remove brackets/whitespace
            tags = [t.strip() for t in str(row['missed_tags']).split(',')]
            for t in tags:
                if t:
                    missed_tags_counter[t] += 1
                    category_stats[cat]["missed"][t] += 1

        if pd.notna(row['hallucinated_tags']):
            tags = [t.strip() for t in str(row['hallucinated_tags']).split(',')]
            for t in tags:
                if t:
                    hallucinated_tags_counter[t] += 1
                    category_stats[cat]["hallucinated"][t] += 1

    # Top missed tags overall
    stats["top_missed_tags"] = missed_tags_counter.most_common(10)
    stats["top_hallucinated_tags"] = hallucinated_tags_counter.most_common(10)
    
    # Category breakdown
    stats["categories"] = {}
    for cat, data in category_stats.items():
        stats["categories"][cat] = {
            "avg_recall": data["recall_sum"] / data["total"],
            "top_missed": data["missed"].most_common(5)
        }

    # Detailed failure examples (worst 5)
    worst_cases = df.sort_values('anon_recall').head(5)
    stats["worst_examples"] = []
    for _, row in worst_cases.iterrows():
        stats["worst_examples"].append({
            "id": row['id'],
            "category": row['category'],
            "recall": row['anon_recall'],
            "missed": row['missed_tags'],
            "input_snippet": row['raw_input'][:100] + "...",
            "pred_anon": row['pred_anon'][:100] + "..."
        })

    print(json.dumps(stats, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    # Find the latest benchmark file if path not provided
    # Assuming fixed path from user query for now
    file_path = "artifacts/v1/benchmark_results/benchmark_results_20251206_132242.csv"
    analyze_benchmark(file_path)

