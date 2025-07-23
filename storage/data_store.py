"""
storage/data_store.py
Data storage and retrieval for odds data.
"""

import csv
import os
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from pathlib import Path

from utils.logger import get_logger


class DataStore:
    """Handles data storage and retrieval for odds data."""
    
    def __init__(self, data_dir: str = "data"):
        """
        Initialize data store.
        
        Args:
            data_dir: Directory to store data files
        """
        self.data_dir = data_dir
        self.logger = get_logger("storage.data_store")
        
        # Ensure data directory exists
        os.makedirs(data_dir, exist_ok=True)
        
        # Default CSV filename
        self.csv_filename = os.path.join(data_dir, "nfl_odds.csv") if data_dir != "." else "nfl_odds.csv"
    
    def upsert_odds(self, odds_list: List[Dict[str, Any]], filename: Optional[str] = None) -> bool:
        """
        Upsert odds data into CSV file.
        
        Args:
            odds_list: List of odds dictionaries
            filename: Optional custom filename
            
        Returns:
            True if successful, False otherwise
        """
        if not odds_list:
            self.logger.warning("No odds data to save")
            return True
        
        try:
            csv_file = filename or self.csv_filename
            
            # Read existing data
            existing_data = self._read_existing_data(csv_file)
            
            # Update with new data
            for odds in odds_list:
                # Transform enhanced BetBanks format to CSV format
                transformed_odds = self._transform_odds_format(odds)
                key = self._get_odds_key(transformed_odds)
                existing_data[key] = transformed_odds
            
            # Write back to CSV
            if existing_data:
                fieldnames = [
                    'date', 'time', 'description', 
                    'team1', 'team1_spread', 'team1_moneyline', 'team1_total',
                    'team2', 'team2_spread', 'team2_moneyline', 'team2_total',
                    'source', 'timestamp'
                ]
                
                with open(csv_file, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    for row in existing_data.values():
                        # Ensure all fields are present
                        for field in fieldnames:
                            if field not in row:
                                row[field] = "N/A"
                        writer.writerow(row)
                
                self.logger.info(f"Saved {len(existing_data)} odds records to {csv_file}")
                return True
            else:
                self.logger.warning("No data to save")
                return True
                
        except Exception as e:
            self.logger.error(f"Error upserting odds data: {e}")
            return False
    
    def get_odds(self, filename: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get all odds data from CSV file.
        
        Args:
            filename: Optional custom filename
            
        Returns:
            List of odds dictionaries
        """
        try:
            csv_file = filename or self.csv_filename
            
            if not os.path.exists(csv_file):
                self.logger.debug(f"CSV file {csv_file} not found")
                return []
            
            odds_data = []
            with open(csv_file, 'r', newline='', encoding='utf-8') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    odds_data.append(dict(row))
            
            self.logger.debug(f"Loaded {len(odds_data)} odds records from {csv_file}")
            return odds_data
            
        except Exception as e:
            self.logger.error(f"Error reading odds data: {e}")
            return []
    
    def get_odds_by_source(self, source: str, filename: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get odds data for a specific source.
        
        Args:
            source: Source name (e.g., 'betevo88')
            filename: Optional custom filename
            
        Returns:
            List of odds dictionaries for the source
        """
        all_odds = self.get_odds(filename)
        return [odds for odds in all_odds if odds.get('source') == source]
    
    def get_odds_by_teams(self, team1: str, team2: str, filename: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Get odds data for a specific team matchup.
        
        Args:
            team1: First team name
            team2: Second team name
            filename: Optional custom filename
            
        Returns:
            List of odds dictionaries for the matchup
        """
        all_odds = self.get_odds(filename)
        return [
            odds for odds in all_odds 
            if (odds.get('team1') == team1 and odds.get('team2') == team2) or
               (odds.get('team1') == team2 and odds.get('team2') == team1)
        ]
    
    def delete_old_odds(self, days_old: int = 7, filename: Optional[str] = None) -> int:
        """
        Delete odds data older than specified days.
        
        Args:
            days_old: Delete data older than this many days
            filename: Optional custom filename
            
        Returns:
            Number of records deleted
        """
        try:
            csv_file = filename or self.csv_filename
            
            if not os.path.exists(csv_file):
                return 0
            
            # Read existing data
            existing_data = self._read_existing_data(csv_file)
            
            # Calculate cutoff date
            cutoff_date = datetime.now() - timedelta(days=days_old)
            cutoff_str = cutoff_date.strftime('%Y-%m-%d')
            
            # Filter out old records
            deleted_count = 0
            filtered_data = {}
            
            for key, row in existing_data.items():
                try:
                    timestamp_str = row.get('timestamp', '')
                    if timestamp_str and timestamp_str != 'N/A':
                        # Extract date from timestamp
                        record_date = timestamp_str.split(' ')[0]
                        if record_date >= cutoff_str:
                            filtered_data[key] = row
                        else:
                            deleted_count += 1
                    else:
                        # Keep records without timestamp
                        filtered_data[key] = row
                except:
                    # Keep records with invalid timestamps
                    filtered_data[key] = row
            
            # Write filtered data back
            if filtered_data:
                fieldnames = [
                    'date', 'time', 'description', 
                    'team1', 'team1_spread', 'team1_moneyline', 'team1_total',
                    'team2', 'team2_spread', 'team2_moneyline', 'team2_total',
                    'source', 'timestamp'
                ]
                
                with open(csv_file, 'w', newline='', encoding='utf-8') as file:
                    writer = csv.DictWriter(file, fieldnames=fieldnames)
                    writer.writeheader()
                    for row in filtered_data.values():
                        writer.writerow(row)
            
            if deleted_count > 0:
                self.logger.info(f"Deleted {deleted_count} old odds records")
            
            return deleted_count
            
        except Exception as e:
            self.logger.error(f"Error deleting old odds: {e}")
            return 0
    
    def _read_existing_data(self, csv_file: str) -> Dict[str, Dict[str, Any]]:
        """Read existing data from CSV file."""
        existing_data = {}
        
        if os.path.exists(csv_file):
            try:
                with open(csv_file, 'r', newline='', encoding='utf-8') as file:
                    reader = csv.DictReader(file)
                    for row in reader:
                        key = self._get_odds_key(row)
                        existing_data[key] = row
            except Exception as e:
                self.logger.error(f"Error reading existing data: {e}")
        
        return existing_data
    
    def _get_odds_key(self, odds: Dict[str, Any]) -> str:
        """Generate a unique key for odds data."""
        team1 = odds.get('team1', '')
        team2 = odds.get('team2', '')
        source = odds.get('source', '')
        return f"{team1}_{team2}_{source}"
    
    def _transform_odds_format(self, odds: Dict[str, Any]) -> Dict[str, Any]:
        """
        Transform odds data from enhanced BetBanks format to CSV format.
        
        Args:
            odds: Original odds data dictionary
            
        Returns:
            Transformed odds data in CSV format
        """
        # Check if this is enhanced BetBanks format (has team1_odds/team2_odds)
        if 'team1_odds' in odds and 'team2_odds' in odds:
            team1_odds = odds.get('team1_odds', {})
            team2_odds = odds.get('team2_odds', {})
            
            return {
                'date': odds.get('date', ''),
                'time': odds.get('time', ''),
                'description': f"{odds.get('team1', '')} vs {odds.get('team2', '')}",
                'team1': odds.get('team1', ''),
                'team1_spread': team1_odds.get('odds_0', ''),  # First odds is spread
                'team1_moneyline': team1_odds.get('odds_2', ''),  # Third odds is moneyline
                'team1_total': team1_odds.get('odds_1', ''),  # Second odds is total
                'team2': odds.get('team2', ''),
                'team2_spread': team2_odds.get('odds_0', ''),  # First odds is spread
                'team2_moneyline': team2_odds.get('odds_2', ''),  # Third odds is moneyline
                'team2_total': team2_odds.get('odds_1', ''),  # Second odds is total
                'source': odds.get('site', odds.get('source', '')),
                'timestamp': odds.get('scraped_at', '')
            }
        else:
            # Already in CSV format, return as is
            return odds
    
    def get_stats(self, filename: Optional[str] = None) -> Dict[str, Any]:
        """
        Get statistics about the stored odds data.
        
        Args:
            filename: Optional custom filename
            
        Returns:
            Dictionary with statistics
        """
        try:
            odds_data = self.get_odds(filename)
            
            if not odds_data:
                return {
                    'total_records': 0,
                    'sources': {},
                    'latest_update': None,
                    'oldest_update': None
                }
            
            # Count by source
            sources = {}
            timestamps = []
            
            for odds in odds_data:
                source = odds.get('source', 'unknown')
                sources[source] = sources.get(source, 0) + 1
                
                timestamp = odds.get('timestamp', '')
                if timestamp and timestamp != 'N/A':
                    try:
                        timestamps.append(datetime.strptime(timestamp, '%Y-%m-%d %H:%M:%S'))
                    except:
                        pass
            
            stats = {
                'total_records': len(odds_data),
                'sources': sources,
                'latest_update': max(timestamps).isoformat() if timestamps else None,
                'oldest_update': min(timestamps).isoformat() if timestamps else None
            }
            
            return stats
            
        except Exception as e:
            self.logger.error(f"Error getting stats: {e}")
            return {} 