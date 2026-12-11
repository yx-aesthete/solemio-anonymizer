import argparse
import os
from src.generator import Generator
from src.utils.data_loader import DataLoader
import pandas as pd
from tqdm import tqdm
import re

import time

# Versioning configuration
ARTIFACT_VERSION = "v1"
ARTIFACT_DIR = f"artifacts/{ARTIFACT_VERSION}/eval_results"

def evaluate_generator(sample_size=20):
    print(f"Starting Generator Evaluation (Sample Size: {sample_size})...")
    
    # Ensure output directory exists
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    
    loader = DataLoader()
    orig_lines, _ = loader.load_data()
    
    # Orig text (Tags) is the INPUT for generation
    inputs = orig_lines[:sample_size]
    
    generator = Generator()
    
    results = []
    filled_count = 0
    total_input_tags = 0
    
    for i, inp in enumerate(tqdm(inputs, total=sample_size)):
        try:
            # Count tags in input
            input_tags = re.findall(r'\[.*?\]', inp)
            total_input_tags += len(input_tags)
            
            prediction = generator.generate(inp)
            
            # Count tags remaining in output (should be 0 for perfect generation)
            remaining_tags = re.findall(r'\[.*?\]', prediction)
            
            # Success metric: Tags replaced
            tags_filled = len(input_tags) - len(remaining_tags)
            # Ensure we don't count negative if model hallucinated new tags
            tags_filled = max(0, tags_filled)
            
            filled_count += tags_filled
            
            results.append({
                "input": inp,
                "prediction": prediction,
                "input_tags_count": len(input_tags),
                "remaining_tags_count": len(remaining_tags)
            })
            
        except Exception as e:
            print(f"Error on item {i}: {e}")

    # Summary
    fill_rate = filled_count / total_input_tags if total_input_tags > 0 else 0
    print(f"\nEvaluation Complete.")
    print(f"Tag Fill Rate: {fill_rate:.2%}")
    
    # Save detailed results
    timestamp = time.strftime("%Y%m%d_%H%M%S")
    output_filename = f"{ARTIFACT_DIR}/eval_generator_results_{timestamp}.csv"
    
    df = pd.DataFrame(results)
    df.to_csv(output_filename, index=False)
    print(f"Detailed results saved to {output_filename}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=20, help="Number of samples to evaluate")
    args = parser.parse_args()
    evaluate_generator(args.limit)

