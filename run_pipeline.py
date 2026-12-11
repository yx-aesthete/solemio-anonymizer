import subprocess
import os
import sys

def run_command(command):
    print(f"Running: {command}")
    result = subprocess.run(command, shell=True, text=True, capture_output=True)
    if result.returncode != 0:
        print(f"Error running command: {command}")
        print(result.stderr)
        sys.exit(1)
    print(result.stdout)
    print("Success.\n")

def main():
    print("=== SoleMio Processing Pipeline ===\n")
    
    # Define paths
    input_file = "requirements/orig.txt"
    output_anonymized = "submission/output_SoleMio.txt"
    output_synthetic = "submission/synthetic_data_SoleMio.txt"
    
    # Step 1: Anonymization
    print("--- Step 1: Anonymization (HerBERT + Regex) ---")
    # Using the 'herbert' engine which combines regex pre-processing and NER
    run_command(f'python3 main.py anonymize --input "{input_file}" --output "{output_anonymized}" --engine herbert')
    
    # Step 2: Synthetic Data Generation
    print("--- Step 2: Synthetic Data Generation (PLLuM API) ---")
    # Uses the anonymized output to generate synthetic data
    # Note: This process takes time due to API calls and retries
    run_command(f'python3 main.py generate --input "{output_anonymized}" --output "{output_synthetic}"')
    
    print("=== Pipeline Completed Successfully ===")
    print(f"1. Anonymized file: {output_anonymized}")
    print(f"2. Synthetic data file: {output_synthetic}")

if __name__ == "__main__":
    main()

