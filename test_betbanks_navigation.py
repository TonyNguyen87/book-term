#!/usr/bin/env python3
"""
test_betbanks_navigation.py
Test script for BetBanks navigation to odds page functionality.
"""

import os
import sys
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import ScraperConfig
from scrapers.betbanks_scraper import BetBanksScraper
from utils.logger import get_logger


def setup_driver(headless=False):
    """Set up Chrome driver with appropriate options."""
    chrome_options = Options()
    
    if headless:
        chrome_options.add_argument("--headless")
    
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36")
    
    try:
        driver = webdriver.Chrome(options=chrome_options)
        return driver
    except Exception as e:
        print(f"Error setting up Chrome driver: {e}")
        return None


def test_betbanks_navigation():
    """Test BetBanks navigation to odds page."""
    logger = get_logger("test_navigation")
    
    # Get credentials
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    if not username or not password:
        logger.error("BETBANKS_USER and BETBANKS_PASS environment variables must be set")
        return False
    
    # Setup driver in headless mode
    driver = setup_driver(headless=True)
    if not driver:
        logger.error("Failed to setup Chrome driver")
        return False
    
    try:
        # Setup scraper
        config = ScraperConfig()
        site_config = config.get_site_config("betbanks")
        
        if not site_config:
            logger.error("BetBanks site config not found")
            return False
        
        scraper = BetBanksScraper(site_config, driver)
        
        # Step 1: Login
        logger.info("=== STEP 1: LOGIN ===")
        login_success = scraper.login(username, password)
        
        if not login_success:
            logger.error("Login failed")
            return False
        
        logger.info("Login successful!")
        
        # Step 2: Navigate to odds page
        logger.info("=== STEP 2: NAVIGATE TO ODDS PAGE ===")
        navigation_success = scraper.navigate_to_odds()
        
        if not navigation_success:
            logger.error("Navigation to odds page failed")
            return False
        
        logger.info("Navigation successful!")
        
        # Step 3: Check final URL
        final_url = driver.current_url
        logger.info(f"Final URL: {final_url}")
        
        # Step 4: Take final screenshot (works even in headless mode)
        try:
            driver.save_screenshot("betbanks_final_page.png")
            logger.info("Saved final page screenshot")
        except Exception as e:
            logger.debug(f"Could not save final screenshot: {e}")
        
        # Step 5: Check if we can see odds data
        logger.info("=== STEP 3: CHECK FOR ODDS DATA ===")
        
        # Wait a bit for page to load
        time.sleep(5)
        
        # Look for common odds elements
        odds_indicators = [
            "table",
            ".odds",
            ".game",
            ".match",
            ".event",
            "tr",
            "[data-game]",
            "[data-event]"
        ]
        
        odds_found = False
        for selector in odds_indicators:
            try:
                elements = driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    logger.info(f"Found {len(elements)} elements with selector '{selector}'")
                    odds_found = True
                    break
            except Exception as e:
                continue
        
        if odds_found:
            logger.info("Odds data appears to be available on the page")
        else:
            logger.warning("No obvious odds data found on the page")
        
        # In headless mode, no need to wait for user input
        logger.info("Navigation test completed successfully")
        
        return True
        
    except Exception as e:
        logger.error(f"Test error: {e}")
        return False
    
    finally:
        if driver:
            driver.quit()


def main():
    """Main test function."""
    print("BetBanks Navigation Test")
    print("=" * 50)
    
    success = test_betbanks_navigation()
    
    if success:
        print("\n✅ Navigation test completed successfully!")
    else:
        print("\n❌ Navigation test failed!")
    
    return success


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 