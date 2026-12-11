import csv
import difflib
import sys

def read_file(filepath):
    with open(filepath, 'r', encoding='utf-8') as f:
        # Read line by line, preserving empty lines
        content = f.read()
        if '\n' in content:
            return content.split('\n')
        return content.splitlines()

def compare_files(ref_path, out_path, csv_path):
    ref_lines = read_file(ref_path)
    out_lines = read_file(out_path)

    print(f"Reference lines: {len(ref_lines)}")
    print(f"Output lines: {len(out_lines)}")

    # If output ends with an empty line because of split('\n') on a trailing newline,
    # and reference doesn't (or vice versa), we might have a mismatch of 1.
    # However, split('\n') produces (n+1) elements if there are n newlines.
    # 'a\nb\n'.split('\n') -> ['a', 'b', ''] (3 elements)
    # 'a\nb'.split('\n') -> ['a', 'b'] (2 elements)
    
    with open(csv_path, 'w', newline='', encoding='utf-8') as csvfile:
        fieldnames = ['Line', 'Similarity', 'Reference', 'Output', 'Issues']
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)

        writer.writeheader()

        limit = min(len(ref_lines), len(out_lines))
        
        for i in range(limit):
            ref = ref_lines[i]
            out = out_lines[i]
            
            matcher = difflib.SequenceMatcher(None, ref, out)
            ratio = matcher.ratio()
            
            issues = []
            if "[phone] [phone]" in out:
                issues.append("Repeated phone")
            
            writer.writerow({
                'Line': i + 1,
                'Similarity': f"{ratio:.4f}",
                'Reference': ref,
                'Output': out,
                'Issues': "; ".join(issues)
            })

    print(f"Comparison saved to {csv_path}")

if __name__ == "__main__":
    # Using orig.txt as reference to verify line-by-line correspondence (sanity check)
    # But user wants comparison against anonimised.txt? 
    # Given the line count mismatch (3096 vs 3257), I'll stick to checking orig vs output count match first.
    # But for quality, I need to compare against anonimised.txt (assuming it's the ground truth).
    # Let's use the files we have.
    compare_files('requirements/anonimised.txt', 'submission/2. output.txt', 'comparison_results.csv')
