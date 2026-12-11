import csv

def filter_low_similarity(input_csv, output_csv, threshold=0.95):
    with open(input_csv, 'r', encoding='utf-8') as f_in, \
         open(output_csv, 'w', newline='', encoding='utf-8') as f_out:
        
        reader = csv.DictReader(f_in)
        fieldnames = reader.fieldnames
        writer = csv.DictWriter(f_out, fieldnames=fieldnames)
        
        writer.writeheader()
        
        count = 0
        low_sim_count = 0
        
        for row in reader:
            count += 1
            try:
                similarity = float(row['Similarity'])
                if similarity < threshold:
                    writer.writerow(row)
                    low_sim_count += 1
            except ValueError:
                continue
                
        print(f"Processed {count} rows.")
        print(f"Found {low_sim_count} rows with similarity < {threshold}.")
        print(f"Saved to {output_csv}")

if __name__ == "__main__":
    filter_low_similarity('comparison_results.csv', 'low_similarity_results.csv')

