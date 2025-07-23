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
        Log in to betbanks.com using session management
        """
        try:
            self.logger.info("Attempting login to betbanks.com using session manager")
            
            # Try to load existing Selenium session first
            if self.session_manager.load_selenium_session(self.driver):
                self.logger.info("Using existing Selenium session")
                
                # Test if session is still valid by navigating to classic domain
                self.driver.get("https://classic.betbanks.com")
                time.sleep(3)
                current_url = self.driver.current_url.lower()
                
                if "login" in current_url or "sessionend" in current_url:
                    self.logger.warning("Existing session is expired, performing fresh login")
                    self.session_manager.clear_session()
                else:
                    self.logger.info("Existing session is valid")
                    return True
            
            # Perform fresh Selenium login
            if self.session_manager.login_with_selenium(username, password, self.driver):
                self.logger.info("Fresh Selenium login successful on www.betbanks.com")
                
                # Transfer session to classic.betbanks.com
                self.logger.info("Transferring session to classic.betbanks.com")
                self.driver.get("https://classic.betbanks.com")
                time.sleep(3)
                
                # Check if session transferred successfully
                current_url = self.driver.current_url.lower()
                if "login" in current_url or "sessionend" in current_url:
                    self.logger.error("Session transfer to classic domain failed")
                    return False
                else:
                    self.logger.info("Session successfully transferred to classic domain")
                    
                    # Save the successful session
                    if self.session_manager.save_selenium_session(self.driver):
                        self.logger.info("Session saved successfully")
                    else:
                        self.logger.warning("Failed to save session")
                    
                    return True
            else:
                self.logger.error("Fresh Selenium login failed")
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
            
            # First, try to find navigation links on the current page
            self.logger.info("Looking for navigation links to odds/sports")
            
            # Common navigation selectors
            nav_selectors = [
                "a[href*='sports']",
                "a[href*='odds']", 
                "a[href*='wager']",
                "a[href*='bet']",
                "a:contains('Sports')",
                "a:contains('Odds')",
                "a:contains('Wager')",
                "a:contains('Bet')",
                ".nav-link",
                ".navbar-nav a"
            ]
            
            nav_found = False
            for selector in nav_selectors:
                try:
                    nav_links = self.driver.find_elements("css selector", selector)
                    for link in nav_links:
                        href = link.get_attribute("href")
                        text = link.text.strip()
                        if href and ("sports" in href.lower() or "odds" in href.lower() or "wager" in href.lower()):
                            self.logger.info(f"Found navigation link: {text} -> {href}")
                            link.click()
                            time.sleep(3)
                            nav_found = True
                            break
                    if nav_found:
                        break
                except Exception as e:
                    continue
            
            if not nav_found:
                self.logger.info("No navigation links found, trying direct URL")
                # Navigate to the odds URL
                self.driver.get(self.config.odds_url)
                time.sleep(5)
            
            # Log current URL for debugging
            current_url = self.driver.current_url
            self.logger.info(f"Current URL after navigation: {current_url}")
            
            # Take a screenshot for debugging (works in headless mode too)
            try:
                self.driver.save_screenshot("betbanks_navigation_debug.png")
                self.logger.info("Saved navigation debug screenshot")
            except Exception as e:
                self.logger.debug(f"Could not save screenshot: {e}")
            
            # Check if we're on the CreateSports page where we need to select NFL
            current_url = self.driver.current_url.lower()
            if "createsports" in current_url:
                self.logger.info("On CreateSports page, proceeding with NFL selection")
                
                # Step 1: Click the FOOTBALL dropdown menu button
                self.logger.info("Step 1: Looking for FOOTBALL dropdown menu button")
                football_dropdown = self._find_element_safe("#sport-1")
                if not football_dropdown:
                    # Try alternative selectors
                    football_dropdown = self._find_element_safe("div[id='sport-1']")
                
                if football_dropdown:
                    self.logger.info("Found FOOTBALL dropdown button, clicking it")
                    football_dropdown.click()
                    time.sleep(2)
                    
                    # Check if dropdown is expanded
                    aria_expanded = football_dropdown.get_attribute("aria-expanded")
                    self.logger.info(f"Dropdown aria-expanded attribute: {aria_expanded}")
                else:
                    self.logger.warning("Could not find FOOTBALL dropdown button with id='sport-1'")
                    return False
                
                # Step 2: Select the NFL checkbox
                self.logger.info("Step 2: Looking for NFL checkbox")
                nfl_checkbox = self._find_element_safe("#Check-1")
                if not nfl_checkbox:
                    # Try alternative selectors
                    nfl_checkbox = self._find_element_safe("input[id='Check-1']")
                    if not nfl_checkbox:
                        nfl_checkbox = self._find_element_safe("input[type='checkbox'][id='Check-1']")
                
                if nfl_checkbox:
                    # Check if checkbox is not already selected
                    if not nfl_checkbox.is_selected():
                        self.logger.info("NFL checkbox found, clicking to select it")
                        nfl_checkbox.click()
                        time.sleep(2)
                        
                        # Verify it was selected
                        if nfl_checkbox.is_selected():
                            self.logger.info("NFL checkbox successfully selected")
                        else:
                            self.logger.warning("NFL checkbox click did not select it")
                    else:
                        self.logger.info("NFL checkbox already selected")
                else:
                    self.logger.warning("Could not find NFL checkbox with id='Check-1'")
                    return False
                
                # Step 3: Click the Continue button
                self.logger.info("Step 3: Looking for Continue button")
                continue_button = self._find_element_safe("input[name='ctl00$WagerContent$btn_Continue']")
                if not continue_button:
                    # Try alternative selectors
                    continue_button = self._find_element_safe("#ctl00_WagerContent_btn_Continue")
                    if not continue_button:
                        continue_button = self._find_element_safe("input[id='ctl00_WagerContent_btn_Continue']")
                
                if continue_button:
                    # Wait for button to become enabled (it might be disabled initially)
                    self.logger.info("Continue button found, checking if it's enabled")
                    max_wait = 15
                    wait_count = 0
                    
                    while wait_count < max_wait:
                        disabled = continue_button.get_attribute("disabled")
                        if disabled is None or disabled == "false":
                            self.logger.info("Continue button is enabled, clicking it")
                            continue_button.click()
                            time.sleep(5)
                            
                            # Log the new URL after clicking continue
                            new_url = self.driver.current_url
                            self.logger.info(f"After clicking Continue, new URL: {new_url}")
                            
                            # Take another screenshot after navigation
                            try:
                                self.driver.save_screenshot("betbanks_after_continue.png")
                                self.logger.info("Saved post-continue screenshot")
                            except Exception as e:
                                self.logger.debug(f"Could not save post-continue screenshot: {e}")
                            
                            return True
                        else:
                            self.logger.debug(f"Continue button still disabled, waiting... ({wait_count + 1}/{max_wait})")
                            time.sleep(1)
                            wait_count += 1
                    
                    if wait_count >= max_wait:
                        self.logger.warning("Continue button remained disabled after waiting")
                        return False
                else:
                    self.logger.warning("Could not find Continue button with name='ctl00$WagerContent$btn_Continue'")
                    return False
            else:
                self.logger.info("Not on CreateSports page, checking if already on odds page")
                
                # If we're already on an odds page, that's fine
                if "odds" in current_url or "wager" in current_url:
                    self.logger.info("Already on an odds/wager page")
                    return True
            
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