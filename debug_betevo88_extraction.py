#!/usr/bin/env python3
"""
debug_betevo88_extraction.py
Debug script to troubleshoot betevo88 extraction issues.
"""

import os
import sys
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from dotenv import load_dotenv

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from config import ScraperConfig
from storage.session_manager import SessionManager
from scrapers.betevo88_scraper import BetEvo88Scraper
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
    
    # Add additional options for better compatibility
    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    driver = webdriver.Chrome(options=chrome_options)
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    
    return driver

def debug_page_structure(driver, logger, step_name):
    """Debug helper to log page structure."""
    logger.info(f"=== {step_name} ===")
    logger.info(f"Current URL: {driver.current_url}")
    logger.info(f"Page title: {driver.title}")
    
    # Check for game rows
    try:
        game_rows = driver.find_elements(By.CSS_SELECTOR, ".game-row")
        logger.info(f"Found {len(game_rows)} game-row elements")
        
        # Show first few game rows
        for i, game_row in enumerate(game_rows[:5]):
            game_row_class = game_row.get_attribute("class")
            game_row_text = game_row.text.strip()[:100]  # First 100 chars
            logger.info(f"  Game row {i+1}: class='{game_row_class}', text='{game_row_text}...'")
    except Exception as e:
        logger.error(f"Error finding game rows: {e}")
    
    # Check for game-time elements
    try:
        game_times = driver.find_elements(By.CSS_SELECTOR, ".game-time")
        logger.info(f"Found {len(game_times)} game-time elements")
        
        for i, game_time in enumerate(game_times[:3]):
            game_time_text = game_time.text.strip()
            logger.info(f"  Game time {i+1}: text='{game_time_text}'")
    except Exception as e:
        logger.error(f"Error finding game times: {e}")
    
    # Check for team rows
    try:
        team_rows = driver.find_elements(By.CSS_SELECTOR, ".team-row")
        logger.info(f"Found {len(team_rows)} team-row elements")
        
        for i, team_row in enumerate(team_rows[:3]):
            team_row_text = team_row.text.strip()
            logger.info(f"  Team row {i+1}: text='{team_row_text}'")
    except Exception as e:
        logger.error(f"Error finding team rows: {e}")
    
    # Check for date folders
    try:
        date_folders = driver.find_elements(By.CSS_SELECTOR, ".folder-label")
        logger.info(f"Found {len(date_folders)} folder-label elements")
        
        for i, date_folder in enumerate(date_folders[:3]):
            date_text = date_folder.text.strip()
            logger.info(f"  Date folder {i+1}: text='{date_text}'")
    except Exception as e:
        logger.error(f"Error finding date folders: {e}")

def debug_extraction_step_by_step(driver, logger):
    """Debug extraction step by step."""
    logger.info("=== STEP BY STEP EXTRACTION DEBUG ===")
    
    # Load configuration
    config = ScraperConfig()
    site_config = config.get_site_config("betevo88")
    
    # Find all game rows
    game_rows = driver.find_elements(By.CSS_SELECTOR, site_config.selectors["game_row"])
    logger.info(f"Found {len(game_rows)} game rows")
    
    if not game_rows:
        logger.error("No game rows found!")
        return
    
    # Process first few game rows to see what's happening
    current_date = "N/A"
    for i, game_row in enumerate(game_rows[:10]):  # Only process first 10
        logger.info(f"--- Processing game row {i+1} ---")
        
        try:
            # Check if this game row contains a date folder
            date_folder = game_row.find_elements(By.CSS_SELECTOR, site_config.selectors["date_folder"])
            if date_folder:
                date_text = date_folder[0].text.strip()
                date_text = ' '.join(date_text.split())
                current_date = date_text
                logger.info(f"  Found date: {current_date}")
                continue
            
            # Check if this game row contains a game-time element
            game_time_elements = game_row.find_elements(By.CSS_SELECTOR, site_config.selectors["game_time"])
            if game_time_elements:
                logger.info(f"  Found game-time element")
                game_time_element = game_time_elements[0]
                
                # Extract time
                try:
                    time_element = game_time_element.find_element(By.CSS_SELECTOR, ".event-time-mobile")
                    time_text = time_element.text.strip()
                    logger.info(f"  Time: {time_text}")
                except:
                    logger.info(f"  Time: N/A")
                
                # Extract description
                try:
                    description_spans = game_time_element.find_elements(By.TAG_NAME, "span")
                    description_text = "N/A"
                    for span in description_spans:
                        if " vs " in span.text:
                            description_text = span.text.strip()
                            break
                    logger.info(f"  Description: {description_text}")
                except:
                    logger.info(f"  Description: N/A")
                
                # Try to find team rows
                logger.info(f"  Looking for team rows...")
                team_rows = find_team_rows_debug(driver, game_row, site_config, logger)
                logger.info(f"  Found {len(team_rows)} team rows")
                
                if len(team_rows) >= 2:
                    logger.info(f"  ✓ Successfully found team data for this game")
                else:
                    logger.info(f"  ✗ Not enough team rows found")
                
                continue
            
            logger.info(f"  No date folder or game-time found in this row")
            
        except Exception as e:
            logger.error(f"  Error processing game row {i+1}: {e}")
            continue

def find_team_rows_debug(driver, game_row, site_config, logger):
    """Debug version of finding team rows."""
    team_rows = []
    
    try:
        # Find the next two game-row elements that contain team-row elements
        all_game_rows = driver.find_elements(By.CSS_SELECTOR, site_config.selectors["game_row"])
        
        # Find the index of our current game-row
        current_index = -1
        for i, row in enumerate(all_game_rows):
            if game_row == row:
                current_index = i
                break
        
        logger.info(f"    Current game row index: {current_index}")
        
        if current_index >= 0:
            # Look for the next two game-row elements that contain team-row elements
            for i in range(current_index + 1, min(current_index + 5, len(all_game_rows))):  # Look at next 5 rows max
                next_row = all_game_rows[i]
                team_row_elements = next_row.find_elements(By.CSS_SELECTOR, site_config.selectors["team_row"])
                if team_row_elements:
                    team_rows.append(team_row_elements[0])
                    logger.info(f"    Found team row at index {i}")
                    if len(team_rows) >= 2:
                        break
                else:
                    logger.info(f"    No team row at index {i}")
    except Exception as e:
        logger.error(f"    Error finding team rows: {e}")
    
    return team_rows

def main():
    """Main debug function."""
    logger = get_logger("debug_betevo88_extraction")
    logger.info("Starting betevo88 extraction debug")
    
    # Load configuration
    config = ScraperConfig()
    site_config = config.get_site_config("betevo88")
    
    if not site_config:
        logger.error("betevo88 site configuration not found")
        return
    
    if not site_config.enabled:
        logger.error("betevo88 scraper is not enabled (missing credentials)")
        return
    
    # Get credentials
    username = os.getenv(site_config.username_env)
    password = os.getenv(site_config.password_env)
    
    if not username or not password:
        logger.error(f"Missing credentials: {site_config.username_env} or {site_config.password_env}")
        return
    
    logger.info(f"Using credentials for user: {username}")
    
    # Setup driver
    driver = setup_driver(headless=True)
    
    try:
        # Setup session manager
        session_manager = SessionManager("betevo88")
        
        # Create scraper instance
        scraper = BetEvo88Scraper(site_config, driver)
        
        # Try to load existing session
        if session_manager.session_exists():
            logger.info("Found existing session, attempting to load...")
            if session_manager.load_session(driver):
                logger.info("Session loaded successfully")
                
                # Check if still authenticated
                if scraper.is_authenticated():
                    logger.info("Session is still valid, proceeding to navigation")
                else:
                    logger.info("Session expired, need to login again")
                    if not scraper.login(username, password):
                        logger.error("Login failed")
                        return
            else:
                logger.info("Failed to load session, will login fresh")
                if not scraper.login(username, password):
                    logger.error("Login failed")
                    return
        else:
            logger.info("No existing session found, logging in fresh")
            if not scraper.login(username, password):
                logger.error("Login failed")
                return
        
        # Save session after successful login
        session_manager.save_session(driver)
        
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
        
        # Debug the schedule page
        debug_page_structure(driver, logger, "ON SCHEDULE PAGE")
        debug_extraction_step_by_step(driver, logger)
        
        # Save final session
        session_manager.save_session(driver)
        
    except Exception as e:
        logger.error(f"Debug script error: {e}")
        import traceback
        logger.error(traceback.format_exc())
    
    finally:
        driver.quit()
        logger.info("Debug script completed")

if __name__ == "__main__":
    main() 