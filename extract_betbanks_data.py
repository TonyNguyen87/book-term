"""
extract_betbanks_data.py
Comprehensive BetBanks NFL odds data extraction with HTML analysis
"""

import os
import sys
import time
import json
import csv
from datetime import datetime
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import re

from config import config
from scrapers.betbanks_scraper import BetBanksScraper
from utils.logger import get_logger


def setup_driver():
    """Set up Chrome driver with headless options"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver


class BetBanksDataExtractor:
    """Comprehensive data extractor for BetBanks NFL odds"""
    
    def __init__(self, driver, logger):
        self.driver = driver
        self.logger = logger
        self.extracted_data = []
        
    def analyze_page_structure(self):
        """Analyze the current page structure to understand data layout"""
        self.logger.info("=== ANALYZING PAGE STRUCTURE ===")
        
        # Get page source
        page_source = self.driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Save HTML for inspection
        with open('betbanks_odds_page.html', 'w', encoding='utf-8') as f:
            f.write(page_source)
        self.logger.info("Saved HTML to betbanks_odds_page.html")
        
        # Analyze tables
        tables = soup.find_all('table')
        self.logger.info(f"Found {len(tables)} tables on the page")
        
        # Find the main odds table
        main_table = self._find_main_odds_table(tables)
        if main_table:
            self._analyze_odds_table(main_table)
        
        return soup
    
    def _find_main_odds_table(self, tables):
        """Find the main table containing odds data"""
        for i, table in enumerate(tables):
            table_text = table.get_text().lower()
            # Look for NFL-related content
            if any(keyword in table_text for keyword in ['nfl', 'football', 'cowboys', 'eagles', 'chiefs']):
                self.logger.info(f"Found main odds table at index {i}")
                return table
        return None
    
    def _analyze_odds_table(self, table):
        """Analyze the structure of the main odds table"""
        rows = table.find_all('tr')
        self.logger.info(f"Main table has {len(rows)} rows")
        
        if rows:
            # Analyze header
            header_row = rows[0]
            headers = header_row.find_all(['th', 'td'])
            header_texts = [h.get_text(strip=True) for h in headers]
            self.logger.info(f"Table headers: {header_texts}")
            
            # Analyze first few data rows
            for i, row in enumerate(rows[1:4]):
                cells = row.find_all('td')
                cell_texts = [cell.get_text(strip=True) for cell in cells]
                self.logger.info(f"Row {i+1}: {cell_texts}")
    
    def extract_odds_data(self) -> List[Dict[str, Any]]:
        """Extract NFL odds data from the current page"""
        self.logger.info("=== EXTRACTING ODDS DATA ===")
        
        # Get page source and parse with BeautifulSoup
        page_source = self.driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')
        
        # Find all table rows
        rows = soup.find_all('tr')
        self.logger.info(f"Found {len(rows)} table rows")
        
        extracted_games = []
        current_game = {}
        
        for i, row in enumerate(rows):
            try:
                # Check if this is a game row (has team data)
                teams = []
                team_elements = row.select("span[data-search='true']")
                for element in team_elements:
                    team_text = element.get_text(strip=True)
                    if team_text and len(team_text) > 2:
                        teams.append(team_text)
                
                if teams:
                    self.logger.info(f"Row {i+1}: Found teams: {teams}")
                    
                    # Extract odds
                    odds_data = {}
                    odds_elements = row.select("td[data-play] span.ml")
                    for j, element in enumerate(odds_elements):
                        odds_text = element.get_text(strip=True)
                        if odds_text:
                            odds_data[f"odds_{j}"] = odds_text
                    
                    # Extract time
                    time_elements = row.select("span.date")
                    game_time = None
                    for element in time_elements:
                        time_text = element.get_text(strip=True)
                        if time_text and any(char in time_text for char in ['PM', 'AM', 'pm', 'am']):
                            game_time = time_text
                            break
                    
                    if len(teams) == 1:
                        # First team of the game
                        if not current_game:
                            current_game = {
                                "site": "betbanks",
                                "team1": teams[0],
                                "team1_odds": odds_data,
                                "game_time": game_time,
                                "scraped_at": datetime.now().isoformat(),
                                "row_index": i
                            }
                            self.logger.info(f"  Started game with {teams[0]}")
                        else:
                            # Second team of the game
                            current_game["team2"] = teams[0]
                            current_game["team2_odds"] = odds_data
                            
                            # Complete the game
                            extracted_games.append(current_game)
                            self.logger.info(f"  Completed game: {current_game['team1']} vs {current_game['team2']}")
                            current_game = {}
                
            except Exception as e:
                self.logger.debug(f"Error processing row {i}: {e}")
                continue
        
        self.logger.info(f"Successfully extracted {len(extracted_games)} games")
        return extracted_games
    
    def _extract_game_from_row(self, row, row_index) -> Optional[Dict[str, Any]]:
        """Extract game data from a single table row"""
        cells = row.find_elements(By.TAG_NAME, "td")
        
        if len(cells) < 4:  # Need at least 4 cells for meaningful data
            return None
        
        # Extract cell texts
        cell_texts = [cell.text.strip() for cell in cells]
        
        # Skip empty rows
        if not any(cell_texts):
            return None
        
        # Look for team names and odds patterns
        teams = self._extract_teams_from_cells(cell_texts)
        if len(teams) < 2:
            return None
        
        # Extract odds data
        odds_data = self._extract_odds_from_cells(cell_texts)
        
        # Extract game time
        game_time = self._extract_game_time_from_cells(cell_texts)
        
        # Create game data structure
        game_data = {
            "site": "betbanks",
            "team1": teams[0],
            "team2": teams[1],
            "game_time": game_time,
            "scraped_at": datetime.now().isoformat(),
            "row_index": row_index,
            "odds": odds_data
        }
        
        return game_data
    
    def _extract_teams_from_cells(self, cell_texts: List[str]) -> List[str]:
        """Extract team names from cell texts"""
        teams = []
        
        # Common NFL team keywords
        team_keywords = [
            'cowboys', 'eagles', 'chiefs', 'chargers', 'steelers', 'jets',
            'dolphins', 'colts', 'panthers', 'jaguars', 'giants', 'commanders',
            'bengals', 'browns', 'raiders', 'patriots', 'cardinals', 'saints',
            'buccaneers', 'falcons', 'titans', 'broncos', '49ers', 'seahawks',
            'lions', 'packers', 'texans', 'rams', 'ravens', 'bills'
        ]
        
        for cell_text in cell_texts:
            cell_lower = cell_text.lower()
            for keyword in team_keywords:
                if keyword in cell_lower:
                    # Extract the full team name
                    team_name = self._extract_team_name(cell_text, keyword)
                    if team_name and team_name not in teams:
                        teams.append(team_name)
                        break
        
        return teams
    
    def _extract_teams_from_row_elements(self, row) -> List[str]:
        """Extract team names from row elements using CSS selectors"""
        teams = []
        
        # Look for team elements with specific classes
        team_selectors = [
            "span.visit-team", "span.home-team", 
            "span[data-search='true']", ".team-name"
        ]
        
        for selector in team_selectors:
            team_elements = row.find_elements(By.CSS_SELECTOR, selector)
            for element in team_elements:
                team_text = element.text.strip()
                if team_text and len(team_text) > 2:
                    teams.append(team_text)
        
        return teams
    
    def _extract_teams_from_soup_row(self, row) -> List[str]:
        """Extract team names from BeautifulSoup row"""
        teams = []
        
        # Look for team elements with specific classes
        team_selectors = [
            "span.visit-team", "span.home-team", 
            "span[data-search='true']", ".team-name"
        ]
        
        for selector in team_selectors:
            team_elements = row.select(selector)
            for element in team_elements:
                team_text = element.get_text(strip=True)
                if team_text and len(team_text) > 2:
                    teams.append(team_text)
        
        # If no teams found with specific selectors, try the data-search attribute
        if not teams:
            team_elements = row.select("span[data-search='true']")
            for element in team_elements:
                team_text = element.get_text(strip=True)
                if team_text and len(team_text) > 2:
                    teams.append(team_text)
        
        return teams
    
    def _extract_team_name(self, cell_text: str, keyword: str) -> Optional[str]:
        """Extract full team name from cell text"""
        # Look for common team name patterns
        patterns = [
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:Cowboys|Eagles|Chiefs|Chargers|Steelers|Jets|Dolphins|Colts|Panthers|Jaguars|Giants|Commanders|Bengals|Browns|Raiders|Patriots|Cardinals|Saints|Buccaneers|Falcons|Titans|Broncos|49ers|Seahawks|Lions|Packers|Texans|Rams|Ravens|Bills))',
            r'([A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\s+(?:vs|@)\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, cell_text)
            if match:
                return match.group(1).strip()
        
        # Fallback: return the cell text if it contains the keyword
        if keyword in cell_text.lower():
            return cell_text.strip()
        
        return None
    
    def _extract_odds_from_cells(self, cell_texts: List[str]) -> Dict[str, str]:
        """Extract odds data from cell texts"""
        odds_data = {}
        
        for cell_text in cell_texts:
            # Extract spread
            if any(char in cell_text for char in ['+', '-', '½']):
                spread_match = re.search(r'([+-]\d+(?:½)?)\s*\(([+-]\d+)\)', cell_text)
                if spread_match:
                    odds_data["spread"] = f"{spread_match.group(1)} ({spread_match.group(2)})"
            
            # Extract moneyline
            ml_match = re.search(r'([+-]\d+)', cell_text)
            if ml_match and 'spread' not in odds_data:
                odds_data["moneyline"] = ml_match.group(1)
            
            # Extract total
            if any(char in cell_text.lower() for char in ['o', 'u']):
                total_match = re.search(r'([ou])(\d+(?:½)?)\s*\(([+-]\d+)\)', cell_text, re.IGNORECASE)
                if total_match:
                    odds_data["total"] = f"{total_match.group(1)}{total_match.group(2)} ({total_match.group(3)})"
        
        return odds_data
    
    def _extract_odds_from_row(self, row) -> Dict[str, str]:
        """Extract odds data from a table row"""
        odds_data = {}
        
        # Look for odds elements with specific data attributes
        odds_selectors = [
            "td[data-play='0'] span.ml",  # Spread for away team
            "td[data-play='1'] span.ml",  # Spread for home team
            "td[data-play='2'] span.ml",  # Total over
            "td[data-play='3'] span.ml",  # Total under
            "td[data-play='4'] span.ml",  # Moneyline for away team
            "td[data-play='5'] span.ml",  # Moneyline for home team
        ]
        
        for i, selector in enumerate(odds_selectors):
            try:
                element = row.find_element(By.CSS_SELECTOR, selector)
                odds_text = element.text.strip()
                
                if odds_text:
                    if i == 0:  # Away team spread
                        odds_data["spread"] = odds_text
                    elif i == 1:  # Home team spread
                        odds_data["spread"] = odds_text
                    elif i == 2:  # Total over
                        odds_data["total_over"] = odds_text
                    elif i == 3:  # Total under
                        odds_data["total_under"] = odds_text
                    elif i == 4:  # Away team moneyline
                        odds_data["moneyline"] = odds_text
                    elif i == 5:  # Home team moneyline
                        odds_data["moneyline"] = odds_text
            except:
                continue
        
        return odds_data
    
    def _extract_odds_from_soup_row(self, row) -> Dict[str, str]:
        """Extract odds data from a BeautifulSoup row"""
        odds_data = {}
        
        # Look for odds elements with specific data attributes
        odds_selectors = [
            "td[data-play='0'] span.ml",  # Spread for away team
            "td[data-play='1'] span.ml",  # Spread for home team
            "td[data-play='2'] span.ml",  # Total over
            "td[data-play='3'] span.ml",  # Total under
            "td[data-play='4'] span.ml",  # Moneyline for away team
            "td[data-play='5'] span.ml",  # Moneyline for home team
        ]
        
        for i, selector in enumerate(odds_selectors):
            try:
                elements = row.select(selector)
                if elements:
                    odds_text = elements[0].get_text(strip=True)
                    
                    if odds_text:
                        if i == 0:  # Away team spread
                            odds_data["spread"] = odds_text
                        elif i == 1:  # Home team spread
                            odds_data["spread"] = odds_text
                        elif i == 2:  # Total over
                            odds_data["total_over"] = odds_text
                        elif i == 3:  # Total under
                            odds_data["total_under"] = odds_text
                        elif i == 4:  # Away team moneyline
                            odds_data["moneyline"] = odds_text
                        elif i == 5:  # Home team moneyline
                            odds_data["moneyline"] = odds_text
            except:
                continue
        
        return odds_data
    
    def _extract_game_time_from_cells(self, cell_texts: List[str]) -> Optional[str]:
        """Extract game time from cell texts"""
        time_patterns = [
            r'(\d{1,2}:\d{2}[ap]m?\s*ET)',
            r'(\d{1,2}:\d{2}[ap]m?\s*PT)',
            r'(\d{1,2}:\d{2}[ap]m?)',
            r'(\w+\s+\w+\s+\d{1,2})',
        ]
        
        for cell_text in cell_texts:
            for pattern in time_patterns:
                match = re.search(pattern, cell_text)
                if match:
                    return match.group(1).strip()
        
        return None
    
    def _extract_game_time_from_row(self, row) -> Optional[str]:
        """Extract game time from a table row"""
        try:
            # Look for time elements
            time_selectors = [
                "span.date", "td span.desktop"
            ]
            
            for selector in time_selectors:
                elements = row.find_elements(By.CSS_SELECTOR, selector)
                for element in elements:
                    time_text = element.text.strip()
                    if time_text and any(char in time_text for char in ['PM', 'AM', 'pm', 'am']):
                        return time_text
        except:
            pass
        
        return None
    
    def _extract_game_time_from_soup_row(self, row) -> Optional[str]:
        """Extract game time from a BeautifulSoup row"""
        try:
            # Look for time elements
            time_selectors = [
                "span.date", "td span.desktop"
            ]
            
            for selector in time_selectors:
                elements = row.select(selector)
                for element in elements:
                    time_text = element.get_text(strip=True)
                    if time_text and any(char in time_text for char in ['PM', 'AM', 'pm', 'am']):
                        return time_text
        except:
            pass
        
        return None
    
    def save_data_to_csv(self, data: List[Dict[str, Any]], filename: str = "betbanks_nfl_odds.csv"):
        """Save extracted data to CSV file"""
        if not data:
            self.logger.warning("No data to save")
            return
        
        # Define CSV columns based on the data structure
        fieldnames = [
            'date', 'time', 'description', 'team1', 'team1_spread', 'team1_moneyline', 
            'team1_total', 'team2', 'team2_spread', 'team2_moneyline', 'team2_total', 
            'source', 'timestamp'
        ]
        
        with open(filename, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
            writer.writeheader()
            
            for game in data:
                # Extract odds from the new structure
                team1_odds = game.get('team1_odds', {})
                team2_odds = game.get('team2_odds', {})
                
                # Format data for CSV
                csv_row = {
                    'date': '',  # Extract from game_time if possible
                    'time': game.get('game_time', ''),
                    'description': f"{game['team1']} vs {game['team2']}",
                    'team1': game['team1'],
                    'team1_spread': team1_odds.get('odds_0', ''),  # First odds is spread
                    'team1_moneyline': team1_odds.get('odds_2', ''),  # Third odds is moneyline
                    'team1_total': team1_odds.get('odds_1', ''),  # Second odds is total
                    'team2': game['team2'],
                    'team2_spread': team2_odds.get('odds_0', ''),  # First odds is spread
                    'team2_moneyline': team2_odds.get('odds_2', ''),  # Third odds is moneyline
                    'team2_total': team2_odds.get('odds_1', ''),  # Second odds is total
                    'source': 'betbanks',
                    'timestamp': game['scraped_at']
                }
                writer.writerow(csv_row)
        
        self.logger.info(f"Saved {len(data)} records to {filename}")
    
    def save_data_to_json(self, data: List[Dict[str, Any]], filename: str = "betbanks_nfl_odds.json"):
        """Save extracted data to JSON file"""
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2, default=str)
        
        self.logger.info(f"Saved {len(data)} records to {filename}")


def main():
    """Main extraction function"""
    logger = get_logger("betbanks_extractor")
    logger.info("=== BETBANKS NFL ODDS EXTRACTION ===")
    
    # Get BetBanks credentials
    username, password = config.get_credentials("betbanks")
    if not username or not password:
        logger.error("BetBanks credentials not found in environment variables")
        logger.info("Please set BETBANKS_USER and BETBANKS_PASS environment variables")
        return
    
    driver = None
    try:
        # Set up driver
        driver = setup_driver()
        
        # Initialize scraper
        site_config = config.get_site_config("betbanks")
        scraper = BetBanksScraper(site_config, driver)
        
        # Login
        logger.info("Logging in to BetBanks...")
        if not scraper.login(username, password):
            logger.error("Login failed")
            return
        
        # Navigate to odds page
        logger.info("Navigating to odds page...")
        if not scraper.navigate_to_odds():
            logger.error("Navigation failed")
            return
        
        # Wait for page to load
        time.sleep(5)
        
        # Initialize data extractor
        extractor = BetBanksDataExtractor(driver, logger)
        
        # Analyze page structure
        soup = extractor.analyze_page_structure()
        
        # Extract odds data
        odds_data = extractor.extract_odds_data()
        
        if odds_data:
            # Save data in multiple formats
            extractor.save_data_to_csv(odds_data)
            extractor.save_data_to_json(odds_data)
            
            # Also save to the main nfl_odds.csv file
            extractor.save_data_to_csv(odds_data, "data/nfl_odds_betbanks.csv")
            
            logger.info("=== EXTRACTION COMPLETED SUCCESSFULLY ===")
            logger.info(f"Extracted {len(odds_data)} NFL games from BetBanks")
        else:
            logger.warning("No odds data found on the page")
        
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
    finally:
        if driver:
            driver.quit()


if __name__ == "__main__":
    main() 