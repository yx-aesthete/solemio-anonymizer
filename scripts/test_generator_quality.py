import random
import sys
import os
import time
import argparse
from termcolor import colored

# Add project root to sys.path to allow importing src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.generator.engine import Generator

def diff_strings(a, b):
    output = []
    # Use simple comparison for now or just print both
    return output

def test_generator_quality(input_file, num_samples=20):
    # Read the input file
    print(f"Reading {input_file}...")
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = [line.strip() for line in f if line.strip()]

    if not lines:
        print("Input file is empty.")
        return

    # Select random lines
    sample_lines = random.sample(lines, min(num_samples, len(lines)))

    print(f"--- Testing Generator on {len(sample_lines)} random lines from {input_file} ---")
    print("Initializing generator...")
    try:
        generator = Generator() # Use default settings (LLM)
        print("Generator initialized.")
    except Exception as e:
        print(f"Failed to initialize Generator: {e}")
        return

    total_start_time = time.time()
    
    for i, line in enumerate(sample_lines):
        print(f"\n{colored('='*60, 'cyan')}")
        print(f"Example {i+1}/{len(sample_lines)}")
        print(f"{colored('INPUT:', 'yellow')}  {line}")
        
        start_time = time.time()
        try:
            output = generator.generate(line)
            duration = time.time() - start_time
            
            print(f"{colored('OUTPUT:', 'green')} {output}")
            print(f"{colored('Time:', 'blue')}   {duration:.2f}s")
            
            # Check for failures
            if '[' in output or ']' in output:
                print(colored("FAIL: Found square brackets in output!", "red"))
            elif output == line:
                print(colored("FAIL: Output is identical to input (no changes made)!", "red"))
            else:
                print(colored("SUCCESS: Tags replaced.", "green"))
                
        except Exception as e:
            print(colored(f"ERROR: {e}", "red"))

    total_duration = time.time() - total_start_time
    print(f"\n{colored('='*60, 'cyan')}")
    print(f"Total time: {total_duration:.2f}s")
    print(f"Average time per line: {total_duration/len(sample_lines):.2f}s")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Test synthetic data generator quality")
    parser.add_argument('input_file', help='Path to input file with tags')
    parser.add_argument('--samples', type=int, default=5, help='Number of random samples to test')
    args = parser.parse_args()
    
    test_generator_quality(args.input_file, num_samples=args.samples)
