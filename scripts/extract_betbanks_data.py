"""
extract_betbanks_data.py
Enhanced BetBanks NFL odds data extraction with date/time parsing
"""

import os
import csv
import json
from datetime import datetime
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from bs4 import BeautifulSoup
import time
import re

from scrapers.betbanks_scraper import BetBanksScraper
from config import SiteConfig, ScraperConfig
from utils.logger import get_logger


def setup_driver():
    """Set up Chrome driver with appropriate options"""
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
    """Enhanced BetBanks data extractor with date/time parsing"""
    
    def __init__(self):
        self.logger = get_logger("betbanks_extractor")
        self.driver = None
        self.scraper = None
        
    def setup(self):
        """Set up the scraper and driver"""
        self.driver = setup_driver()
        
        # Configure BetBanks site
        site_config = SiteConfig(
            name="betbanks",
            base_url="https://www.betbanks.com",
            login_url="https://www.betbanks.com",
            odds_url="https://classic.betbanks.com/wager/CreateSports.aspx?WT=0",
            username_env="BETBANKS_USER",
            password_env="BETBANKS_PASS",
            selectors={
                "game_container": "tr[data-idgame]",
                "team_name": "span[data-search='true']",
                "odds": "td[data-play] span.ml",
                "date": "span.date",
                "time": "span.date"
            }
        )
        
        self.scraper = BetBanksScraper(site_config, self.driver)
        
    def login(self):
        """Log in to BetBanks"""
        username = os.getenv("BETBANKS_USER")
        password = os.getenv("BETBANKS_PASS")
        
        if not username or not password:
            self.logger.error("BETBANKS_USER and BETBANKS_PASS environment variables not set")
            return False
            
        return self.scraper.login(username, password)
    
    def navigate_to_odds(self):
        """Navigate to the NFL odds page"""
        return self.scraper.navigate_to_odds()
    
    def extract_odds_data(self) -> list:
        """Extract NFL odds data with enhanced date/time parsing"""
        self.logger.info("=== EXTRACTING ODDS DATA WITH DATE/TIME ===")

        # Get page source and parse with BeautifulSoup
        page_source = self.driver.page_source
        soup = BeautifulSoup(page_source, 'html.parser')

        # Find all table rows
        rows = soup.find_all('tr')
        self.logger.info(f"Found {len(rows)} table rows")

        extracted_games = []
        current_game = {}
        current_date = None
        current_time = None

        for i, row in enumerate(rows):
            try:
                # Check for date headers (e.g., "NFL - Sep 04")
                date_header = row.find('h3', {'data-leaguename': 'true'})
                if date_header:
                    header_text = date_header.get_text(strip=True)
                    # Extract date from header like "NFL - Sep 04"
                    date_match = re.search(r'(\w{3}\s+\d{2})', header_text)
                    if date_match:
                        current_date = date_match.group(1)
                        self.logger.info(f"Found date header: {current_date}")
                    continue

                # Check for mobile time rows (e.g., "Sep 04 - 8:23 PM")
                mobile_time_row = row.find('td', {'colspan': '5'})
                if mobile_time_row and 'mobile' in row.get('class', []):
                    time_text = mobile_time_row.get_text(strip=True)
                    # Extract time from mobile row like "Sep 04 - 8:23 PM"
                    time_match = re.search(r'(\d{1,2}:\d{2}\s*[AP]M)', time_text)
                    if time_match:
                        current_time = time_match.group(1)
                        self.logger.info(f"Found time: {current_time}")
                    continue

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

                    # Extract time from desktop view if not found in mobile
                    if not current_time:
                        time_elements = row.select("span.date")
                        for element in time_elements:
                            time_text = element.get_text(strip=True)
                            if time_text and re.search(r'\d{1,2}:\d{2}\s*[AP]M', time_text):
                                current_time = time_text.strip()
                                break

                    if len(teams) == 1:
                        # First team of the game
                        if not current_game:
                            current_game = {
                                "site": "betbanks",
                                "date": current_date,
                                "time": current_time,
                                "team1": teams[0],
                                "team1_odds": odds_data,
                                "scraped_at": datetime.now().isoformat(),
                                "row_index": i
                            }
                            self.logger.info(f"  Started game with {teams[0]} at {current_time}")
                        else:
                            # Second team of the game
                            current_game["team2"] = teams[0]
                            current_game["team2_odds"] = odds_data

                            # Complete the game
                            extracted_games.append(current_game)
                            self.logger.info(f"  Completed game: {current_game['team1']} vs {current_game['team2']} on {current_game['date']} at {current_game['time']}")
                            current_game = {}

            except Exception as e:
                self.logger.debug(f"Error processing row {i}: {e}")
                continue

        self.logger.info(f"Successfully extracted {len(extracted_games)} games with date/time")
        return extracted_games

    def save_data_to_csv(self, data: list, filename: str = "betbanks_nfl_odds.csv"):
        """Save extracted data to CSV file with enhanced date/time columns"""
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
                    'date': game.get('date', ''),  # Now properly extracted
                    'time': game.get('time', ''),  # Now properly extracted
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

    def save_data_to_json(self, data: list, filename: str = "betbanks_nfl_odds.json"):
        """Save extracted data to JSON file"""
        if not data:
            self.logger.warning("No data to save")
            return

        with open(filename, 'w', encoding='utf-8') as jsonfile:
            json.dump(data, jsonfile, indent=2, ensure_ascii=False)

        self.logger.info(f"Saved {len(data)} records to {filename}")

    def cleanup(self):
        """Clean up resources"""
        if self.driver:
            self.driver.quit()


def main():
    """Main extraction function"""
    extractor = BetBanksDataExtractor()
    
    try:
        # Setup
        extractor.setup()
        
        # Login
        if not extractor.login():
            print("Login failed")
            return
        
        # Navigate to odds
        if not extractor.navigate_to_odds():
            print("Navigation to odds failed")
            return
        
        # Extract data
        data = extractor.extract_odds_data()
        
        if data:
            # Save to CSV and JSON
            extractor.save_data_to_csv(data)
            extractor.save_data_to_json(data)
            
            # Print summary
            print(f"\n=== EXTRACTION SUMMARY ===")
            print(f"Successfully extracted {len(data)} games")
            
            for i, game in enumerate(data[:3], 1):
                print(f"\nGame {i}:")
                print(f"  {game['team1']} vs {game['team2']}")
                print(f"  Date: {game.get('date', 'N/A')}")
                print(f"  Time: {game.get('time', 'N/A')}")
                print(f"  Team1 odds: {game['team1_odds']}")
                print(f"  Team2 odds: {game['team2_odds']}")
        else:
            print("No data extracted")
            
    except Exception as e:
        print(f"Error: {e}")
    finally:
        extractor.cleanup()


if __name__ == "__main__":
    main() 