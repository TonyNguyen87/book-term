"""
merge_betbanks_data.py
Script to merge BetBanks NFL odds data with the existing nfl_odds.csv file
"""

import csv
from datetime import datetime
import os

def merge_betbanks_data():
    """Merge BetBanks data with existing nfl_odds.csv"""
    print("=== MERGING BETBANKS DATA ===")
    
    # Read the BetBanks data
    betbanks_file = "betbanks_nfl_odds.csv"
    if not os.path.exists(betbanks_file):
        print(f"Error: {betbanks_file} not found")
        return
    
    betbanks_data = []
    with open(betbanks_file, 'r', newline='', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            betbanks_data.append(row)
    
    print(f"Loaded {len(betbanks_data)} records from BetBanks")
    
    # Read existing nfl_odds.csv
    existing_file = "data/nfl_odds.csv"
    existing_data = []
    if os.path.exists(existing_file):
        with open(existing_file, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                existing_data.append(row)
        print(f"Loaded {len(existing_data)} existing records")
    
    # Combine the data
    combined_data = existing_data + betbanks_data
    print(f"Combined dataset has {len(combined_data)} records")
    
    # Save the combined data
    output_file = "data/nfl_odds.csv"
    if combined_data:
        fieldnames = combined_data[0].keys()
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(combined_data)
    
    print(f"Saved combined data to {output_file}")
    
    # Show summary
    print("\n=== DATA SUMMARY ===")
    print(f"Total records: {len(combined_data)}")
    
    # Count sources
    sources = {}
    for row in combined_data:
        source = row.get('source', 'unknown')
        sources[source] = sources.get(source, 0) + 1
    print(f"Sources: {sources}")
    
    # Show sample of BetBanks data
    betbanks_only = [row for row in combined_data if row.get('source') == 'betbanks']
    if betbanks_only:
        print(f"\nBetBanks data sample:")
        for i, row in enumerate(betbanks_only[:3]):
            print(f"  {i+1}. {row['team1']} vs {row['team2']} - {row['team1_spread']} / {row['team2_spread']}")

if __name__ == "__main__":
    merge_betbanks_data() 