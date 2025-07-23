#!/usr/bin/env python3
"""
debug_page_structure.py
Debug script to understand the exact page structure on betevo88 schedule page.
"""

import os
import sys
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import ScraperConfig
from storage.session_manager import SessionManager
from utils.logger import get_logger

# Load environment variables
load_dotenv()

def setup_driver(headless=True):
    """Setup Chrome driver with appropriate options."""
    chrome_options = Options()
    
    if headless:
        chrome_options.add_argument("--headless")
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def main():
    """Main debug function."""
    logger = get_logger("debug_page_structure")
    logger.info("Starting page structure debug")
    
    # Load configuration
    config = ScraperConfig()
    site_config = config.get_site_config("betevo88")
    
    if not site_config or not site_config.enabled:
        logger.error("betevo88 site configuration not found or disabled")
        return
    
    # Get credentials
    username = os.getenv(site_config.username_env)
    password = os.getenv(site_config.password_env)
    
    if not username or not password:
        logger.error(f"Missing credentials")
        return
    
    # Setup driver
    driver = setup_driver(headless=True)
    
    try:
        # Setup session manager
        session_manager = SessionManager("betevo88")
        
        # Try to load existing session
        if session_manager.session_exists():
            session_manager.load_session(driver)
        
        # Navigate to odds page and click continue
        logger.info("Navigating to odds page...")
        driver.get(site_config.odds_url)
        time.sleep(5)
        
        # Click NFL checkbox
        logger.info("Clicking NFL checkbox...")
        nfl_checkbox = driver.find_element(By.ID, "SUB_Football_NFL - Week 1_0")
        nfl_checkbox.click()
        time.sleep(3)
        
        # Click continue button
        logger.info("Clicking continue button...")
        continue_label = driver.find_element(By.XPATH, "//label[contains(text(), 'CONTINUE')]")
        continue_label.click()
        time.sleep(5)
        
        logger.info(f"Current URL: {driver.current_url}")
        
        # Analyze the page structure
        logger.info("=== PAGE STRUCTURE ANALYSIS ===")
        
        # Get all game-row elements
        game_rows = driver.find_elements(By.CSS_SELECTOR, ".game-row")
        logger.info(f"Found {len(game_rows)} game-row elements")
        
        # Analyze each game row
        for i, game_row in enumerate(game_rows[:15]):  # Analyze first 15
            logger.info(f"\n--- Game Row {i+1} ---")
            
            # Get the class and text
            class_attr = game_row.get_attribute("class")
            text_content = game_row.text.strip()
            
            logger.info(f"Class: {class_attr}")
            logger.info(f"Text: {text_content[:200]}...")  # First 200 chars
            
            # Check if it contains time information
            if any(time_indicator in text_content.lower() for time_indicator in ['et', 'pt', 'ct', 'mt', 'am', 'pm']):
                logger.info("  ✓ Contains time information")
            
            # Check if it contains team names
            if ' vs ' in text_content or 'cowboys' in text_content.lower() or 'eagles' in text_content.lower():
                logger.info("  ✓ Contains team information")
            
            # Check if it contains odds
            if any(odds_indicator in text_content for odds_indicator in ['+', '-', '½', 'o', 'u']):
                logger.info("  ✓ Contains odds information")
            
            # Check if it's a date folder
            if any(day in text_content.lower() for day in ['monday', 'tuesday', 'wednesday', 'thursday', 'friday', 'saturday', 'sunday']):
                logger.info("  ✓ Contains date information")
        
        # Look for specific patterns
        logger.info("\n=== LOOKING FOR SPECIFIC PATTERNS ===")
        
        # Look for elements with time
        time_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'ET') or contains(text(), 'PT') or contains(text(), 'CT') or contains(text(), 'MT')]")
        logger.info(f"Found {len(time_elements)} elements containing time indicators")
        
        # Look for elements with team names
        team_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Cowboys') or contains(text(), 'Eagles') or contains(text(), 'Chiefs')]")
        logger.info(f"Found {len(team_elements)} elements containing team names")
        
        # Look for elements with odds
        odds_elements = driver.find_elements(By.XPATH, "//*[contains(text(), '+') or contains(text(), '-')]")
        logger.info(f"Found {len(odds_elements)} elements containing odds")
        
        # Save page source for manual inspection
        with open("debug_page_source.html", "w", encoding="utf-8") as f:
            f.write(driver.page_source)
        logger.info("Saved page source to debug_page_source.html")
        
    except Exception as e:
        logger.error(f"Debug script error: {e}")
        import traceback
        logger.error(traceback.format_exc())
    
    finally:
        driver.quit()
        logger.info("Debug script completed")

if __name__ == "__main__":
    main() 