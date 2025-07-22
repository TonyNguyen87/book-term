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


class BetBanksScraper(BaseScraper):
    """
    Scraper implementation for betbanks.com
    """
    
    def __init__(self, site_config, driver):
        super().__init__(site_config, driver)
        self.logger = get_logger(f"scraper.{site_config.name}")
    
    def login(self, username: str, password: str) -> bool:
        """
        Log in to betbanks.com using requests (like the original working implementation)
        """
        try:
            self.logger.info("Attempting login to betbanks.com using requests")
            
            # Create a session for requests
            session = requests.Session()
            
            # Set up headers
            headers = {
                "Content-Type": "application/x-www-form-urlencoded",
                "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
                "Referer": "https://www.betbanks.com/",
                "Origin": "https://www.betbanks.com"
            }
            
            # Initial GET to get cookies and any required tokens
            resp = session.get("https://www.betbanks.com", headers=headers, timeout=10)
            if not resp.ok:
                self.logger.error("Failed to access betbanks.com")
                return False
            
            # Get the login page to extract any hidden fields
            login_url = "https://classic.betbanks.com/login.aspx"
            login_page_resp = session.get(login_url, headers=headers, timeout=10)
            if not login_page_resp.ok:
                self.logger.error("Failed to access login page")
                return False
            
            # Parse the login page to extract hidden fields
            soup = BeautifulSoup(login_page_resp.text, "html.parser")
            
            # Prepare login payload
            payload = {
                "account": username,
                "password": password,
                "IdBook": "173,187"
            }
            
            # Look for common ASP.NET hidden fields
            viewstate = soup.find("input", {"name": "__VIEWSTATE"})
            eventvalidation = soup.find("input", {"name": "__EVENTVALIDATION"})
            
            if isinstance(viewstate, Tag):
                viewstate_value = viewstate.get("value", "")
                if viewstate_value:
                    payload["__VIEWSTATE"] = str(viewstate_value)
                    self.logger.debug("Found __VIEWSTATE field")
            
            if isinstance(eventvalidation, Tag):
                eventvalidation_value = eventvalidation.get("value", "")
                if eventvalidation_value:
                    payload["__EVENTVALIDATION"] = str(eventvalidation_value)
                    self.logger.debug("Found __EVENTVALIDATION field")
            
            # Attempt login
            login_resp = session.post(login_url, data=payload, headers=headers, timeout=10, allow_redirects=True)
            
            # Check if login was successful
            if login_resp.ok and "login" not in login_resp.url.lower() and "err=" not in login_resp.url:
                self.logger.info("Login successful via requests")
                
                # Transfer cookies to Selenium driver
                for cookie in session.cookies:
                    try:
                        self.driver.add_cookie({
                            'name': cookie.name,
                            'value': cookie.value,
                            'domain': cookie.domain,
                            'path': cookie.path
                        })
                    except Exception as e:
                        self.logger.debug(f"Could not transfer cookie {cookie.name}: {e}")
                
                return True
            else:
                self.logger.error(f"Login failed - URL: {login_resp.url}")
                return False
                
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return False
    
    def navigate_to_odds(self) -> bool:
        """
        Navigate to the odds page
        """
        try:
            self.logger.info("Navigating to odds page")
            
            # Navigate to the odds URL
            self.driver.get(self.config.odds_url)
            time.sleep(5)
            
            # Look for NFL/Football section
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
                self.logger.warning("Could not find NFL/Football section, proceeding with current page")
            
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