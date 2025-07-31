"""
analyze_betbanks_html.py
Script to analyze BetBanks odds page HTML structure and extract data patterns
"""

import os
import sys
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import json
from datetime import datetime

from config import config
from scrapers.betbanks_scraper import BetBanksScraper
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


def analyze_html_structure(driver, logger):
    """Analyze the HTML structure of the odds page"""
    logger.info("=== ANALYZING HTML STRUCTURE ===")
    
    # Get page source
    page_source = driver.page_source
    soup = BeautifulSoup(page_source, 'html.parser')
    
    # Save HTML for inspection
    with open('betbanks_odds_page.html', 'w', encoding='utf-8') as f:
        f.write(page_source)
    logger.info("Saved HTML to betbanks_odds_page.html")
    
    # Analyze table structure
    tables = soup.find_all('table')
    logger.info(f"Found {len(tables)} tables on the page")
    
    for i, table in enumerate(tables):
        logger.info(f"\n--- Table {i+1} Analysis ---")
        analyze_table(table, i+1, logger)
    
    # Look for specific odds-related elements
    analyze_odds_elements(soup, logger)
    
    # Look for game/event containers
    analyze_game_containers(soup, logger)


def analyze_table(table, table_num, logger):
    """Analyze a specific table structure"""
    rows = table.find_all('tr')
    logger.info(f"Table {table_num}: {len(rows)} rows")
    
    if rows:
        # Analyze header row
        header_row = rows[0]
        headers = header_row.find_all(['th', 'td'])
        logger.info(f"Headers: {[h.get_text(strip=True) for h in headers]}")
        
        # Analyze first few data rows
        for i, row in enumerate(rows[1:4]):  # First 3 data rows
            cells = row.find_all('td')
            cell_texts = [cell.get_text(strip=True) for cell in cells]
            logger.info(f"Row {i+1}: {cell_texts}")
            
            # Look for team names and odds
            for j, cell in enumerate(cells):
                cell_text = cell.get_text(strip=True)
                if any(keyword in cell_text.lower() for keyword in ['cowboys', 'eagles', 'chiefs', 'chargers', 'steelers', 'jets']):
                    logger.info(f"  Found team name in cell {j}: '{cell_text}'")
                if any(char in cell_text for char in ['+', '-', '½', 'o', 'u']):
                    logger.info(f"  Found odds in cell {j}: '{cell_text}'")


def analyze_odds_elements(soup, logger):
    """Analyze odds-related elements"""
    logger.info("\n=== ODDS ELEMENTS ANALYSIS ===")
    
    # Look for spread elements
    spread_elements = soup.find_all(text=lambda text: text and any(char in text for char in ['+', '-', '½']))
    logger.info(f"Found {len(spread_elements)} potential spread elements")
    for elem in spread_elements[:10]:  # First 10
        logger.info(f"  Spread: {elem.strip()}")
    
    # Look for moneyline elements
    ml_elements = soup.find_all(text=lambda text: text and text.strip().replace('+', '').replace('-', '').isdigit())
    logger.info(f"Found {len(ml_elements)} potential moneyline elements")
    for elem in ml_elements[:10]:  # First 10
        logger.info(f"  Moneyline: {elem.strip()}")
    
    # Look for total elements
    total_elements = soup.find_all(text=lambda text: text and any(char in text.lower() for char in ['o', 'u']))
    logger.info(f"Found {len(total_elements)} potential total elements")
    for elem in total_elements[:10]:  # First 10
        logger.info(f"  Total: {elem.strip()}")


def analyze_game_containers(soup, logger):
    """Analyze game/event containers"""
    logger.info("\n=== GAME CONTAINERS ANALYSIS ===")
    
    # Look for common game container patterns
    container_selectors = [
        'tr', '.game-row', '.event-row', '.match-row', '.bet-row',
        'div[class*="game"]', 'div[class*="event"]', 'div[class*="match"]',
        'table tr', '.odds-row', '.line-row'
    ]
    
    for selector in container_selectors:
        elements = soup.select(selector)
        if elements:
            logger.info(f"Selector '{selector}': {len(elements)} elements")
            
            # Analyze first few elements
            for i, elem in enumerate(elements[:3]):
                elem_text = elem.get_text(strip=True)
                if len(elem_text) > 20:  # Only show substantial content
                    logger.info(f"  {selector} {i+1}: {elem_text[:100]}...")


def extract_sample_data(driver, logger):
    """Extract sample data from the current page"""
    logger.info("\n=== EXTRACTING SAMPLE DATA ===")
    
    # Get all table rows
    rows = driver.find_elements(By.TAG_NAME, "tr")
    logger.info(f"Found {len(rows)} table rows")
    
    sample_data = []
    
    for i, row in enumerate(rows[:10]):  # First 10 rows
        try:
            cells = row.find_elements(By.TAG_NAME, "td")
            if len(cells) >= 3:  # At least 3 cells for meaningful data
                row_data = {
                    'row_index': i,
                    'cell_count': len(cells),
                    'cells': []
                }
                
                for j, cell in enumerate(cells):
                    cell_text = cell.text.strip()
                    if cell_text:
                        row_data['cells'].append({
                            'index': j,
                            'text': cell_text,
                            'html': cell.get_attribute('innerHTML')[:200] + '...' if len(cell.get_attribute('innerHTML')) > 200 else cell.get_attribute('innerHTML')
                        })
                
                if row_data['cells']:
                    sample_data.append(row_data)
                    
        except Exception as e:
            logger.debug(f"Error processing row {i}: {e}")
    
    # Save sample data
    with open('betbanks_sample_data.json', 'w') as f:
        json.dump(sample_data, f, indent=2, default=str)
    
    logger.info(f"Saved sample data to betbanks_sample_data.json")
    return sample_data


def main():
    """Main analysis function"""
    logger = get_logger("html_analyzer")
    logger.info("=== BETBANKS HTML STRUCTURE ANALYSIS ===")
    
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
        
        # Analyze HTML structure
        analyze_html_structure(driver, logger)
        
        # Extract sample data
        sample_data = extract_sample_data(driver, logger)
        
        logger.info("=== ANALYSIS COMPLETED ===")
        logger.info("Check the following files for detailed analysis:")
        logger.info("- betbanks_odds_page.html: Full page HTML")
        logger.info("- betbanks_sample_data.json: Sample extracted data")
        
    except Exception as e:
        logger.error(f"Analysis failed: {e}")
    finally:
        if driver:
            driver.quit()


if __name__ == "__main__":
    main() 