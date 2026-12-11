import os
import pandas as pd

class DataLoader:
    def __init__(self, orig_path="requirements/orig.txt", anon_path="requirements/anonymized.txt"):
        self.orig_path = orig_path
        self.anon_path = anon_path

    def load_data(self):
        """
        Loads the original and anonymized data files.
        Returns a tuple of (orig_lines, anon_lines).
        """
        if not os.path.exists(self.orig_path):
            raise FileNotFoundError(f"File not found: {self.orig_path}")
        if not os.path.exists(self.anon_path):
            raise FileNotFoundError(f"File not found: {self.anon_path}")

        with open(self.orig_path, 'r', encoding='utf-8') as f:
            orig_lines = [line.strip() for line in f.readlines() if line.strip()]

        with open(self.anon_path, 'r', encoding='utf-8') as f:
            anon_lines = [line.strip() for line in f.readlines() if line.strip()]
            
        return orig_lines, anon_lines

    def verify_alignment(self, orig_lines, anon_lines):
        """
        Checks if the number of lines in both files matches.
        """
        if len(orig_lines) != len(anon_lines):
            print(f"Warning: Line count mismatch. Orig: {len(orig_lines)}, Anon: {len(anon_lines)}")
            return False
        print(f"Alignment verified. Both files have {len(orig_lines)} lines.")
        return True

if __name__ == "__main__":
    loader = DataLoader()
    orig, anon = loader.load_data()
    loader.verify_alignment(orig, anon)
    
    # Preview
    print("\n--- Preview ---")
    for i in range(min(3, len(orig))):
        print(f"Orig [{i+1}]: {orig[i]}")
        print(f"Anon [{i+1}]: {anon[i]}")
        print("-" * 20)

