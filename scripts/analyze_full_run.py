import pandas as pd
import sys

# Latest results
new_file = "artifacts/v1/benchmark_results/benchmark_results_20251206_145800.csv"

try:
    df = pd.read_csv(new_file)
except FileNotFoundError:
    print(f"Could not find file: {new_file}")
    sys.exit(1)

# Overall Stats
print(f"### Evaluation Summary for v0.2.9 ###")
print(f"Total items: {len(df)}")
print(f"Average Anonymizer Recall: {df['anon_recall'].mean():.2%}")
print(f"Average Generator Fill Rate: {df['gen_fill_rate'].mean():.2%}")

# Category breakdown
print("\n### Category Breakdown ###")
print(df.groupby('category')[['anon_recall', 'gen_fill_rate']].mean().applymap(lambda x: f"{x:.2%}"))

# Failures Analysis (Anonymizer)
print("\n### Top 5 Worst Anonymizer Recall ###")
worst_anon = df.sort_values('anon_recall').head(5)
for _, row in worst_anon.iterrows():
    print(f"ID: {row['id']} | Cat: {row['category']} | Recall: {row['anon_recall']:.2f}")
    print(f"  Missed: {row['missed_tags']}")
    print(f"  Input snippet: {row['raw_input'][:80]}...")

# Failures Analysis (Generator)
print("\n### Top 5 Worst Generator Fill Rate ###")
worst_gen = df.sort_values('gen_fill_rate').head(5)
for _, row in worst_gen.iterrows():
    print(f"ID: {row['id']} | Cat: {row['category']} | Fill Rate: {row['gen_fill_rate']:.2f}")
    print(f"  Input Tags: {row.get('input_tags_count', 'N/A')} -> Remaining: {row.get('remaining_tags_count', 'N/A')}")
    # Note: columns might differ slightly depending on eval_suite implementation, adjusting if needed
    print(f"  Output snippet: {row['pred_synth'][:80]}...")


