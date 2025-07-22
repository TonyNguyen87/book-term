"""
scrapers/betbanks_scraper.py
BetBanks scraper implementation for betbanks.com
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import re
import requests
from bs4 import BeautifulSoup, Tag

from core.base_scraper import BaseScraper
from utils.logger import get_logger
from storage.betbanks_session_manager import BetBanksSessionManager


class BetBanksScraper(BaseScraper):
    """
    Scraper implementation for betbanks.com
    """
    
    def __init__(self, site_config, driver):
        super().__init__(site_config, driver)
        self.logger = get_logger(f"scraper.{site_config.name}")
        self.session_manager = BetBanksSessionManager("data")
    
    def login(self, username: str, password: str) -> bool:
        """
        Log in to betbanks.com using session manager
        """
        try:
            self.logger.info("Attempting login to betbanks.com using session manager")
            
            # Try to load existing session first
            session = self.session_manager.load_requests_session()
            if session:
                self.logger.info("Using existing session")
                # Transfer session to Selenium driver
                if self.session_manager.transfer_session_to_selenium(session, self.driver):
                    return True
                else:
                    self.logger.warning("Failed to transfer session to Selenium, will perform fresh login")
            
            # Perform fresh login
            session = self.session_manager.login_with_requests(username, password)
            if session:
                self.logger.info("Fresh login successful")
                
                # Save the session
                self.session_manager.save_requests_session(session)
                
                # Transfer session to Selenium driver
                if self.session_manager.transfer_session_to_selenium(session, self.driver):
                    return True
                else:
                    self.logger.error("Failed to transfer session to Selenium")
                    return False
            else:
                self.logger.error("Fresh login failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return False
    
    def navigate_to_odds(self) -> bool:
        """
        Navigate to the odds page and handle NFL selection
        """
        try:
            self.logger.info("Navigating to odds page")
            
            # Navigate to the odds URL
            self.driver.get(self.config.odds_url)
            time.sleep(5)
            
            # Log current URL for debugging
            current_url = self.driver.current_url
            self.logger.info(f"Current URL after navigation: {current_url}")
            
            # Take a screenshot for debugging if not headless
            try:
                chrome_options = self.driver.capabilities.get('goog:chromeOptions', {})
                args = chrome_options.get('args', [])
                if '--headless' not in args:
                    self.driver.save_screenshot("betbanks_navigation_debug.png")
                    self.logger.info("Saved navigation debug screenshot")
            except Exception as e:
                self.logger.debug(f"Could not save screenshot: {e}")
            
            # Check if we're on the CreateSports page where we need to select NFL
            current_url = self.driver.current_url.lower()
            if "createsports" in current_url:
                self.logger.info("On CreateSports page, selecting NFL")
                
                # Look for the NFL checkbox
                nfl_checkbox = self._find_element_safe("input[type='checkbox'][id='11'][name='lg_1']")
                if not nfl_checkbox:
                    # Try alternative selectors for NFL checkbox
                    nfl_checkbox = self._find_element_safe("input[type='checkbox'][data-createsport='true']")
                
                if nfl_checkbox:
                    # Check if checkbox is not already selected
                    if not nfl_checkbox.is_selected():
                        self.logger.info("Selecting NFL checkbox")
                        nfl_checkbox.click()
                        time.sleep(2)
                    else:
                        self.logger.info("NFL checkbox already selected")
                    
                    # Now look for the Continue button
                    continue_button = self._find_element_safe("input[type='submit'][name='ctl00$WagerContent$btn_Continue']")
                    if not continue_button:
                        # Try alternative selectors for Continue button
                        continue_button = self._find_element_safe("input[type='submit'][id='ctl00_WagerContent_btn_Continue']")
                    
                    if continue_button:
                        # Wait for button to become enabled (it might be disabled initially)
                        max_wait = 10
                        wait_count = 0
                        while wait_count < max_wait:
                            if not continue_button.get_attribute("disabled"):
                                self.logger.info("Continue button is enabled, clicking it")
                                continue_button.click()
                                time.sleep(5)
                                break
                            else:
                                self.logger.debug(f"Continue button still disabled, waiting... ({wait_count + 1}/{max_wait})")
                                time.sleep(1)
                                wait_count += 1
                        
                        if wait_count >= max_wait:
                            self.logger.warning("Continue button remained disabled after waiting")
                    else:
                        self.logger.warning("Could not find Continue button")
                else:
                    self.logger.warning("Could not find NFL checkbox")
            
            # Look for NFL/Football section if we're on a different page
            nfl_selectors = [
                "a:contains('NFL')",
                "a:contains('Football')", 
                "a:contains('American Football')",
                "td:contains('NFL')",
                "td:contains('Football')"
            ]
            
            nfl_found = False
            for selector in nfl_selectors:
                nfl_link = self._find_element_safe(selector)
                if nfl_link:
                    nfl_link.click()
                    self.logger.info(f"Clicked on NFL link using selector: {selector}")
                    nfl_found = True
                    time.sleep(3)
                    break
            
            if not nfl_found:
                self.logger.info("No NFL selection needed, proceeding with current page")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Navigation error: {e}")
            return False
    
    def extract_odds(self) -> List[Dict[str, Any]]:
        """
        Extract odds data from the current page
        """
        try:
            self.logger.info("Extracting odds data")
            
            odds_data = []
            
            # Look for game containers
            game_containers = self._find_elements_safe(self.config.selectors.get("game_container", "tr, .game-row, .event-row"))
            
            if not game_containers:
                self.logger.warning("No game containers found")
                return odds_data
            
            self.logger.info(f"Found {len(game_containers)} potential game containers")
            
            for container in game_containers:
                try:
                    game_data = self._extract_game_data(container)
                    if game_data:
                        odds_data.append(game_data)
                except Exception as e:
                    self.logger.debug(f"Error extracting game data: {e}")
                    continue
            
            self.logger.info(f"Successfully extracted {len(odds_data)} games")
            return odds_data
            
        except Exception as e:
            self.logger.error(f"Odds extraction error: {e}")
            return []
    
    def is_authenticated(self) -> bool:
        """
        Check if the current session is authenticated
        """
        try:
            # Check if driver is still available
            if not hasattr(self, 'driver') or not self.driver:
                self.logger.debug("Driver not available for authentication check")
                return False
            
            # Check if we're on a page that requires authentication
            current_url = self.driver.current_url.lower()
            
            # If we're on the login page, we're not authenticated
            if "login" in current_url:
                return False
            
            # Look for logout links or user account elements
            logout_selectors = [
                "a:contains('Logout')",
                "a:contains('Sign Out')", 
                "a:contains('Log Out')",
                ".user-account",
                ".account-info"
            ]
            
            for selector in logout_selectors:
                element = self._find_element_safe(selector)
                if element:
                    return True
            
            # If we can access the odds page without being redirected to login, we're probably authenticated
            if "createsports" in current_url or "wager" in current_url:
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Authentication check error: {e}")
            return False
    
    def _extract_game_data(self, container) -> Optional[Dict[str, Any]]:
        """
        Extract data from a single game container
        """
        try:
            # Get the container text for debugging
            container_text = container.text.strip()
            if not container_text:
                return None
            
            # Look for team names
            team_selectors = [
                "td:nth-child(1)",
                "td:nth-child(2)", 
                ".team-name",
                ".team",
                "a"
            ]
            
            teams = []
            for selector in team_selectors:
                team_elements = container.find_elements(By.CSS_SELECTOR, selector)
                for element in team_elements:
                    team_text = element.text.strip()
                    if team_text and len(team_text) > 2 and team_text not in teams:
                        teams.append(team_text)
            
            if len(teams) < 2:
                return None
            
            # Extract game time/date
            time_selectors = [
                "td:nth-child(3)",
                ".time",
                ".date",
                ".game-time"
            ]
            
            game_time = None
            for selector in time_selectors:
                time_element = container.find_element(By.CSS_SELECTOR, selector)
                if time_element:
                    time_text = time_element.text.strip()
                    if time_text:
                        game_time = time_text
                        break
            
            # Extract odds (spread, moneyline, total)
            odds_data = {}
            
            # Look for spread odds
            spread_selectors = [
                "td:nth-child(4)",
                "td:nth-child(5)",
                ".spread",
                ".line"
            ]
            
            for selector in spread_selectors:
                spread_element = container.find_element(By.CSS_SELECTOR, selector)
                if spread_element:
                    spread_text = spread_element.text.strip()
                    if spread_text and ("+" in spread_text or "-" in spread_text or spread_text.replace(".", "").isdigit()):
                        odds_data["spread"] = spread_text
                        break
            
            # Look for moneyline odds
            ml_selectors = [
                "td:nth-child(6)",
                "td:nth-child(7)",
                ".moneyline",
                ".ml"
            ]
            
            for selector in ml_selectors:
                ml_element = container.find_element(By.CSS_SELECTOR, selector)
                if ml_element:
                    ml_text = ml_element.text.strip()
                    if ml_text and ("+" in ml_text or "-" in ml_text or ml_text.isdigit()):
                        odds_data["moneyline"] = ml_text
                        break
            
            # Look for total odds
            total_selectors = [
                "td:nth-child(8)",
                "td:nth-child(9)",
                ".total",
                ".over-under"
            ]
            
            for selector in total_selectors:
                total_element = container.find_element(By.CSS_SELECTOR, selector)
                if total_element:
                    total_text = total_element.text.strip()
                    if total_text and ("O" in total_text or "U" in total_text or total_text.replace(".", "").isdigit()):
                        odds_data["total"] = total_text
                        break
            
            # Create the game data structure
            game_data = {
                "site": self.config.name,
                "team1": teams[0],
                "team2": teams[1],
                "game_time": game_time,
                "scraped_at": datetime.now().isoformat(),
                "odds": odds_data
            }
            
            return game_data
            
        except Exception as e:
            self.logger.debug(f"Error extracting game data from container: {e}")
            return None 