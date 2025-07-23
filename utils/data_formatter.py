"""
utils/data_formatter.py
Data formatting utilities to standardize odds data across different scrapers.
"""

import re
from datetime import datetime
from typing import Dict, Any, Optional


class DataFormatter:
    """Standardizes odds data formatting across different scrapers."""
    
    @staticmethod
    def format_odds_data(raw_data: Dict[str, Any], source: str) -> Dict[str, Any]:
        """
        Format odds data to standard betevo88 format (except timestamp which follows betbanks).
        
        Args:
            raw_data: Raw odds data from scraper
            source: Source name (betevo88, betbanks, etc.)
            
        Returns:
            Formatted odds data in standard format
        """
        if source == "betevo88":
            return DataFormatter._format_betevo88_data(raw_data)
        elif source == "betbanks":
            return DataFormatter._format_betbanks_data(raw_data)
        else:
            # Default formatting for unknown sources
            return DataFormatter._format_generic_data(raw_data)
    
    @staticmethod
    def _format_betevo88_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Format betevo88 data (already mostly correct, just ensure consistency)."""
        return {
            'date': DataFormatter._format_date_betevo88(data.get('date', '')),
            'time': DataFormatter._format_time_betevo88(data.get('time', '')),
            'description': data.get('description', ''),
            'team1': DataFormatter._format_team_name_betevo88(data.get('team1', '')),
            'team1_spread': DataFormatter._format_spread_betevo88(data.get('team1_spread', '')),
            'team1_moneyline': DataFormatter._format_moneyline_betevo88(data.get('team1_moneyline', '')),
            'team1_total': DataFormatter._format_total_betevo88(data.get('team1_total', '')),
            'team2': DataFormatter._format_team_name_betevo88(data.get('team2', '')),
            'team2_spread': DataFormatter._format_spread_betevo88(data.get('team2_spread', '')),
            'team2_moneyline': DataFormatter._format_moneyline_betevo88(data.get('team2_moneyline', '')),
            'team2_total': DataFormatter._format_total_betevo88(data.get('team2_total', '')),
            'source': data.get('source', 'betevo88'),
            'timestamp': DataFormatter._format_timestamp_betbanks(data.get('timestamp', ''))
        }
    
    @staticmethod
    def _format_betbanks_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Format betbanks data to match betevo88 format."""
        # Handle enhanced betbanks format (with team1_odds/team2_odds)
        if 'team1_odds' in data and 'team2_odds' in data:
            team1_odds = data.get('team1_odds', {})
            team2_odds = data.get('team2_odds', {})
            
            return {
                'date': DataFormatter._format_date_betevo88(data.get('date', '')),
                'time': DataFormatter._format_time_betevo88(data.get('time', '')),
                'description': f"{data.get('team1', '')} vs {data.get('team2', '')}",
                'team1': DataFormatter._format_team_name_betevo88(data.get('team1', '')),
                'team1_spread': DataFormatter._format_spread_betevo88(team1_odds.get('odds_0', '')),
                'team1_moneyline': DataFormatter._format_moneyline_betevo88(team1_odds.get('odds_2', '')),
                'team1_total': DataFormatter._format_total_betevo88(team1_odds.get('odds_1', '')),
                'team2': DataFormatter._format_team_name_betevo88(data.get('team2', '')),
                'team2_spread': DataFormatter._format_spread_betevo88(team2_odds.get('odds_0', '')),
                'team2_moneyline': DataFormatter._format_moneyline_betevo88(team2_odds.get('odds_2', '')),
                'team2_total': DataFormatter._format_total_betevo88(team2_odds.get('odds_1', '')),
                'source': data.get('site', data.get('source', 'betbanks')),
                'timestamp': DataFormatter._format_timestamp_betbanks(data.get('scraped_at', ''))
            }
        else:
            # Handle CSV format betbanks data
            return {
                'date': DataFormatter._format_date_betevo88(data.get('date', '')),
                'time': DataFormatter._format_time_betevo88(data.get('time', '')),
                'description': data.get('description', ''),
                'team1': DataFormatter._format_team_name_betevo88(data.get('team1', '')),
                'team1_spread': DataFormatter._format_spread_betevo88(data.get('team1_spread', '')),
                'team1_moneyline': DataFormatter._format_moneyline_betevo88(data.get('team1_moneyline', '')),
                'team1_total': DataFormatter._format_total_betevo88(data.get('team1_total', '')),
                'team2': DataFormatter._format_team_name_betevo88(data.get('team2', '')),
                'team2_spread': DataFormatter._format_spread_betevo88(data.get('team2_spread', '')),
                'team2_moneyline': DataFormatter._format_moneyline_betevo88(data.get('team2_moneyline', '')),
                'team2_total': DataFormatter._format_total_betevo88(data.get('team2_total', '')),
                'source': data.get('source', 'betbanks'),
                'timestamp': DataFormatter._format_timestamp_betbanks(data.get('timestamp', ''))
            }
    
    @staticmethod
    def _format_generic_data(data: Dict[str, Any]) -> Dict[str, Any]:
        """Format generic data to standard format."""
        return {
            'date': DataFormatter._format_date_betevo88(data.get('date', '')),
            'time': DataFormatter._format_time_betevo88(data.get('time', '')),
            'description': data.get('description', ''),
            'team1': DataFormatter._format_team_name_betevo88(data.get('team1', '')),
            'team1_spread': DataFormatter._format_spread_betevo88(data.get('team1_spread', '')),
            'team1_moneyline': DataFormatter._format_moneyline_betevo88(data.get('team1_moneyline', '')),
            'team1_total': DataFormatter._format_total_betevo88(data.get('team1_total', '')),
            'team2': DataFormatter._format_team_name_betevo88(data.get('team2', '')),
            'team2_spread': DataFormatter._format_spread_betevo88(data.get('team2_spread', '')),
            'team2_moneyline': DataFormatter._format_moneyline_betevo88(data.get('team2_moneyline', '')),
            'team2_total': DataFormatter._format_total_betevo88(data.get('team2_total', '')),
            'source': data.get('source', 'unknown'),
            'timestamp': DataFormatter._format_timestamp_betbanks(data.get('timestamp', ''))
        }
    
    @staticmethod
    def _format_date_betevo88(date_str: str) -> str:
        """Format date to betevo88 format: 'Sunday Sep 07'."""
        if not date_str or date_str == 'N/A':
            return 'N/A'
        
        # If already in correct format, return as is
        if re.match(r'^[A-Za-z]+ \w{3} \d{2}$', date_str):
            return date_str
        
        # Handle betbanks format: "Sep 04"
        match = re.match(r'^(\w{3})\s+(\d{2})$', date_str)
        if match:
            month, day = match.groups()
            # Add day of week (this is a simplified approach)
            # In practice, you might want to calculate the actual day of week
            return f"Sunday {month} {day}"
        
        return date_str
    
    @staticmethod
    def _format_time_betevo88(time_str: str) -> str:
        """Format time to betevo88 format: '8:20p ET'."""
        if not time_str or time_str == 'N/A':
            return 'N/A'
        
        # If already in correct format, return as is
        if re.match(r'^\d{1,2}:\d{2}[ap] ET$', time_str, re.IGNORECASE):
            return time_str
        
        # Handle betbanks format: "8:23 PM"
        match = re.match(r'^(\d{1,2}):(\d{2})\s*([AP]M)$', time_str)
        if match:
            hour, minute, ampm = match.groups()
            # Convert to lowercase and add ET
            return f"{hour}:{minute}{ampm.lower()[0]} ET"
        
        return time_str
    
    @staticmethod
    def _format_team_name_betevo88(team_name: str) -> str:
        """Format team name to betevo88 format: proper case."""
        if not team_name or team_name == 'N/A':
            return 'N/A'
        
        # If already in proper case, return as is
        if team_name != team_name.upper() and team_name != team_name.lower():
            return team_name
        
        # Convert from all caps to proper case
        return team_name.title()
    
    @staticmethod
    def _format_spread_betevo88(spread_str: str) -> str:
        """Format spread to betevo88 format: '+6½ (+100)'."""
        if not spread_str or spread_str == 'N/A':
            return 'N/A'
        
        # If already in correct format, return as is
        if re.match(r'^[+-]\d+[½]?\s*\([+-]\d+\)$', spread_str):
            return spread_str
        
        # Handle betbanks format: "+7-110"
        match = re.match(r'^([+-]\d+[½]?)([+-]\d+)$', spread_str)
        if match:
            spread, juice = match.groups()
            return f"{spread} ({juice})"
        
        return spread_str
    
    @staticmethod
    def _format_moneyline_betevo88(moneyline_str: str) -> str:
        """Format moneyline to betevo88 format: '+252'."""
        if not moneyline_str or moneyline_str == 'N/A':
            return 'N/A'
        
        # If already in correct format, return as is
        if re.match(r'^[+-]\d+$', moneyline_str):
            return moneyline_str
        
        return moneyline_str
    
    @staticmethod
    def _format_total_betevo88(total_str: str) -> str:
        """Format total to betevo88 format: 'o47 (-105)'."""
        if not total_str or total_str == 'N/A':
            return 'N/A'
        
        # If already in correct format, return as is
        if re.match(r'^[ou]\d+[½]?\s*\([+-]\d+\)$', total_str, re.IGNORECASE):
            return total_str
        
        # Handle betbanks format: "o46½-110"
        match = re.match(r'^([ou])(\d+[½]?)([+-]\d+)$', total_str, re.IGNORECASE)
        if match:
            over_under, points, juice = match.groups()
            return f"{over_under.lower()}{points} ({juice})"
        
        return total_str
    
    @staticmethod
    def _format_timestamp_betbanks(timestamp_str: str) -> str:
        """Format timestamp to betbanks format: ISO format with microseconds."""
        if not timestamp_str or timestamp_str == 'N/A':
            return datetime.now().isoformat()
        
        # If already in ISO format, return as is
        if re.match(r'^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d+)?$', timestamp_str):
            return timestamp_str
        
        # Handle betevo88 format: "2025-07-23 10:14:54"
        try:
            dt = datetime.strptime(timestamp_str, '%Y-%m-%d %H:%M:%S')
            return dt.isoformat()
        except ValueError:
            # If parsing fails, return current timestamp in ISO format
            return datetime.now().isoformat() 