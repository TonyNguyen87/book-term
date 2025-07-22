"""
csv_store.py
Handles writing and updating NFL odds data in a CSV file.
"""

import csv
import os
from typing import List, Dict
from datetime import datetime

CSV_FILENAME = "nfl_odds.csv"


def upsert_odds_csv(odds_list: List[Dict], csv_filename: str = CSV_FILENAME):
    """
    Upserts odds data into the CSV file, updating rows by (description, source).
    Only the latest odds per game are kept.
    
    Expected odds_list format:
    [
        {
            "date": "Thursday Sep 04",
            "time": "8:20p ET",
            "description": "Dallas Cowboys vs Philadelphia Eagles",
            "team1": "Dallas Cowboys",
            "team1_spread": "+6½",
            "team1_moneyline": "+252",
            "team1_total": "o47",
            "team2": "Philadelphia Eagles", 
            "team2_spread": "-6½",
            "team2_moneyline": "-285",
            "team2_total": "u47",
            "source": "betevo88",
            "timestamp": "2024-01-15 10:30:00"
        }
    ]
    """
    if not odds_list:
        print("No odds data to save")
        return
    
    # Read existing data
    existing_data = {}
    if os.path.exists(csv_filename):
        with open(csv_filename, 'r', newline='', encoding='utf-8') as file:
            reader = csv.DictReader(file)
            for row in reader:
                # Use team1 + team2 + source as unique key
                key = f"{row.get('team1', '')}_{row.get('team2', '')}_{row.get('source', '')}"
                existing_data[key] = row
    
    # Update with new data
    for odds in odds_list:
        key = f"{odds.get('team1', '')}_{odds.get('team2', '')}_{odds.get('source', '')}"
        existing_data[key] = odds
    
    # Write back to CSV
    if existing_data:
        # Define fieldnames for the new structure
        fieldnames = [
            'date', 'time', 'description', 
            'team1', 'team1_spread', 'team1_moneyline', 'team1_total',
            'team2', 'team2_spread', 'team2_moneyline', 'team2_total',
            'source', 'timestamp'
        ]
        
        with open(csv_filename, 'w', newline='', encoding='utf-8') as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in existing_data.values():
                # Ensure all fields are present
                for field in fieldnames:
                    if field not in row:
                        row[field] = "N/A"
                writer.writerow(row)
        
        print(f"Saved {len(existing_data)} odds records to {csv_filename}")
    else:
        print("No data to save")


def get_current_timestamp():
    """Get current timestamp in the format used by the CSV"""
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S") 