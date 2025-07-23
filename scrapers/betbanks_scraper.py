"""
scrapers/betbanks_scraper_optimized.py
Optimized BetBanks scraper implementation for betbanks.com
"""

from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time
import re
import requests
from bs4 import BeautifulSoup, Tag
import os
import json
import pickle
from functools import wraps
from dataclasses import dataclass

from core.base_scraper import BaseScraper
from utils.logger import get_logger
from utils.data_formatter import DataFormatter
from storage.session_manager import SessionManager


@dataclass
class CookieConfig:
    """Configuration for cookie normalization"""
    name: str
    domain: str
    path: str
    priority: int = 0


class BetBanksSessionManager:
    """Dedicated session manager for BetBanks with optimized cookie handling"""
    
    def __init__(self, logger):
        self.logger = logger
        self.cookie_configs = {
            '_ga': CookieConfig('_ga', '.betbanks.com', '/', 1),
            '_ga_7PFTFBDXRJ': CookieConfig('_ga_7PFTFBDXRJ', '.betbanks.com', '/', 1),
            'ASP.NET_SessionId': CookieConfig('ASP.NET_SessionId', 'classic.betbanks.com', '/wager/CreateSports.aspx', 3),
            'pl': CookieConfig('pl', 'classic.betbanks.com', '/wager/CreateSports.aspx', 2),
            'X-Mapping-gfjjhbhf': CookieConfig('X-Mapping-gfjjhbhf', 'classic.betbanks.com', '/wager/CreateSports.aspx', 3),
        }
    
    def deduplicate_cookies(self, cookies: list) -> list:
        """Remove duplicate cookies, keeping the most recent/valid ones"""
        cookie_groups = {}
        
        for cookie in cookies:
            name = cookie.get('name', '')
            domain = cookie.get('domain', '')
            key = f"{name}:{domain}"
            
            if key not in cookie_groups:
                cookie_groups[key] = []
            cookie_groups[key].append(cookie)
        
        deduplicated_cookies = []
        for key, cookie_list in cookie_groups.items():
            if len(cookie_list) == 1:
                deduplicated_cookies.append(cookie_list[0])
            else:
                best_cookie = self._select_best_cookie(cookie_list)
                deduplicated_cookies.append(best_cookie)
                self.logger.debug(f"Deduplicated {len(cookie_list)} cookies for {key}")
        
        return deduplicated_cookies
    
    def _select_best_cookie(self, cookie_list: list) -> dict:
        """Select the best cookie from duplicates"""
        if not cookie_list:
            return {}
        
        cookie_name = cookie_list[0].get('name')
        
        # For session cookies, prefer the last one (most recent)
        if cookie_name in ['ASP.NET_SessionId', 'X-Mapping-gfjjhbhf']:
            return cookie_list[-1]
        
        # For other cookies, prefer the one with expiry date (more recent)
        sorted_cookies = sorted(cookie_list, key=lambda x: x.get('expiry', 0), reverse=True)
        return sorted_cookies[0]
    
    def normalize_cookies(self, cookies: list) -> list:
        """Normalize cookie domains and paths"""
        deduplicated_cookies = self.deduplicate_cookies(cookies)
        normalized_cookies = []
        
        for cookie in deduplicated_cookies:
            normalized_cookie = cookie.copy()
            cookie_name = cookie.get('name')
            
            # Apply configuration if available
            if cookie_name in self.cookie_configs:
                config = self.cookie_configs[cookie_name]
                normalized_cookie['domain'] = config.domain
                normalized_cookie['path'] = config.path
            else:
                # Default configuration
                normalized_cookie['domain'] = 'classic.betbanks.com'
                normalized_cookie['path'] = '/wager/CreateSports.aspx'
            
            # Ensure security settings
            normalized_cookie['secure'] = True
            if 'sameSite' not in normalized_cookie:
                normalized_cookie['sameSite'] = 'Lax'
            
            normalized_cookies.append(normalized_cookie)
            
            # Log full URL
            full_url = f"https://{normalized_cookie['domain']}{normalized_cookie['path']}"
            self.logger.info(f"Normalized cookie {cookie_name}: domain={normalized_cookie['domain']}, path={normalized_cookie['path']}, full_url={full_url}")
        
        return normalized_cookies


def retry_on_failure(max_retries: int = 3, delay: float = 1.0):
    """Decorator for retrying operations on failure"""
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for attempt in range(max_retries):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if attempt == max_retries - 1:
                        raise e
                    time.sleep(delay)
            return None
        return wrapper
    return decorator


class BetBanksScraper(BaseScraper):
    """
    Optimized scraper implementation for betbanks.com
    """
    
    def __init__(self, site_config, driver):
        super().__init__(site_config, driver)
        self.logger = get_logger(f"scraper.{site_config.name}")
        self.session_manager = SessionManager(site_config.name, "data")
        self.betbanks_session = BetBanksSessionManager(self.logger)
        
        # Navigation state tracking
        self.navigation_state = {
            'on_createsports_page': False,
            'football_selected': False,
            'nfl_selected': False,
            'continue_clicked': False
        }
    
    def login(self, username: str, password: str) -> bool:
        """Log in to betbanks.com using optimized session management"""
        try:
            self.logger.info("=== STARTING LOGIN PROCESS ===")
            
            # Try to load existing session
            if self._try_load_existing_session():
                return True
            
            # Perform fresh login
            return self._perform_fresh_login(username, password)
            
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return False
    
    def _try_load_existing_session(self) -> bool:
        """Attempt to load and validate existing session"""
        if not self.session_manager.session_exists():
            return False
        
        self.logger.info("Attempting to load existing session")
        
        # Load session with domain normalization
        if not self._load_session_with_normalization():
            return False
        
        # Validate session
        if self._validate_session():
            self.logger.info("=== LOGIN COMPLETED WITH EXISTING SESSION ===")
            return True
        
        # Session is expired, clear it
        self.logger.warning("Existing session is expired, clearing")
        self.session_manager.clear_session()
        return False
    
    def _load_session_with_normalization(self) -> bool:
        """Load session with cookie normalization"""
        try:
            # Load session data
            session_file = os.path.join("data", f"{self.config.name}_session.json")
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            
            # Navigate to target URL
            target_url = "https://classic.betbanks.com/wager/CreateSports.aspx?WT=0"
            self.logger.info(f"Navigating to target URL: {target_url}")
            self.driver.get(target_url)
            time.sleep(2)
            
            # Normalize and restore cookies
            cookies = session_data.get('cookies', [])
            normalized_cookies = self.betbanks_session.normalize_cookies(cookies)
            
            cookies_added = 0
            for cookie in normalized_cookies:
                try:
                    self.driver.add_cookie(cookie)
                    cookies_added += 1
                    full_url = f"https://{cookie.get('domain')}{cookie.get('path', '/')}"
                    self.logger.info(f"Added cookie: {cookie.get('name')} -> {full_url}")
                except Exception as e:
                    self.logger.debug(f"Error adding cookie {cookie.get('name')}: {e}")
            
            # Restore storage
            self._restore_storage(session_data)
            
            self.logger.info(f"Loaded session with {cookies_added} normalized cookies")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading session: {e}")
            return False
    
    def _restore_storage(self, session_data: dict):
        """Restore local and session storage"""
        # Restore local storage
        for key, value in session_data.get('local_storage', {}).items():
            try:
                self.driver.execute_script(f"window.localStorage.setItem('{key}', '{value}');")
            except Exception as e:
                self.logger.debug(f"Error setting local storage {key}: {e}")
        
        # Restore session storage
        for key, value in session_data.get('session_storage', {}).items():
            try:
                self.driver.execute_script(f"window.sessionStorage.setItem('{key}', '{value}');")
            except Exception as e:
                self.logger.debug(f"Error setting session storage {key}: {e}")
    
    def _validate_session(self) -> bool:
        """Validate if the loaded session is still valid"""
        try:
            self.logger.info("Testing session validity")
            self.driver.get(self.config.odds_url)
            time.sleep(3)
            
            current_url = self.driver.current_url.lower()
            self.logger.info(f"After odds page navigation: {self.driver.current_url}")
            
            # Check for session end or login pages
            if "login" in current_url or "sessionend" in current_url:
                return False
            
            # Check for CreateSports page elements
            sport_elements = self.driver.find_elements("css selector", "[data-toggle='collapse'], div[id*='sport']")
            if sport_elements:
                self.logger.info("Session is valid and on CreateSports page")
                return True
            
            self.logger.warning("On CreateSports URL but no sport elements found")
            return False
            
        except Exception as e:
            self.logger.warning(f"Error validating session: {e}")
            return False
    
    def _perform_fresh_login(self, username: str, password: str) -> bool:
        """Perform fresh Selenium login"""
        self.logger.info("=== PERFORMING FRESH SELENIUM LOGIN ===")
        
        if self._perform_selenium_login(username, password):
            self.logger.info("Fresh Selenium login successful")
            
            # Save the successful session
            if self._save_session_with_normalization():
                self.logger.info("Session saved successfully")
            
            self.logger.info("=== LOGIN COMPLETED SUCCESSFULLY ===")
            return True
        else:
            self.logger.error("Fresh Selenium login failed")
            return False
    
    def _perform_selenium_login(self, username: str, password: str) -> bool:
        """Perform Selenium login to BetBanks"""
        try:
            self.logger.info("Attempting login to BetBanks using Selenium")
            
            # Navigate to login page
            self.driver.get("https://www.betbanks.com")
            time.sleep(3)
            
            # Fill login form
            self._fill_login_form(username, password)
            
            # Submit login
            login_button = self.driver.find_element("css selector", "button.btn.btn-success.d-block")
            login_button.click()
            time.sleep(3)
            
            # Check login success
            current_url = self.driver.current_url.lower()
            if "login" not in current_url and "err=" not in current_url:
                self.logger.info("Selenium login successful")
                return True
            else:
                self.logger.error(f"Selenium login failed - URL: {self.driver.current_url}")
                return False
                
        except Exception as e:
            self.logger.error(f"Selenium login error: {e}")
            return False
    
    def _fill_login_form(self, username: str, password: str):
        """Fill the login form fields"""
        # Username field
        username_field = self.driver.find_element("css selector", "input[name='account']")
        username_field.clear()
        username_field.send_keys(username)
        
        # Password field
        password_field = self.driver.find_element("css selector", "input[name='password']")
        password_field.clear()
        password_field.send_keys(password)
        
        # IdBook field (optional)
        try:
            idbook_field = self.driver.find_element("css selector", "input[name='IdBook']")
            idbook_field.clear()
            idbook_field.send_keys("173,187")
        except:
            self.logger.debug("IdBook field not found, skipping")
    
    def _save_session_with_normalization(self) -> bool:
        """Save session with cookie normalization"""
        try:
            # Get current cookies
            cookies = self.driver.get_cookies()
            
            # Normalize cookies before saving
            normalized_cookies = self.betbanks_session.normalize_cookies(cookies)
            
            # Create session data
            session_data = {
                'cookies': normalized_cookies,
                'local_storage': self.driver.execute_script("return Object.assign({}, window.localStorage);"),
                'session_storage': self.driver.execute_script("return Object.assign({}, window.sessionStorage);"),
                'timestamp': datetime.now().isoformat(),
                'site_name': self.config.name
            }
            
            # Save session data
            session_file = os.path.join("data", f"{self.config.name}_session.json")
            with open(session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
            
            # Save cookies separately for compatibility
            cookies_file = os.path.join("data", f"{self.config.name}_cookies.pkl")
            with open(cookies_file, 'wb') as f:
                pickle.dump(normalized_cookies, f)
            
            self.logger.info(f"Saved session with {len(normalized_cookies)} normalized cookies")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving session: {e}")
            return False
    
    def navigate_to_odds(self) -> bool:
        """Navigate to the odds page and handle NFL selection"""
        try:
            self.logger.info("=== STARTING NAVIGATION TO ODDS PAGE ===")
            
            # Reset navigation state
            self.navigation_state = {key: False for key in self.navigation_state}
            
            # Navigate to CreateSports page if needed
            if not self._navigate_to_createsports():
                return False
            
            # Handle NFL selection
            if not self._handle_nfl_selection():
                return False
            
            self.logger.info("=== SUCCESSFULLY NAVIGATED TO ODDS PAGE ===")
            return True
            
        except Exception as e:
            self.logger.error(f"Navigation error: {e}")
            return False
    
    def _navigate_to_createsports(self) -> bool:
        """Navigate to the CreateSports page"""
        current_url = self.driver.current_url.lower()
        
        if "createsports" in current_url:
            self.logger.info("Already on CreateSports page")
            self.navigation_state['on_createsports_page'] = True
            return True
        
        # Try navigation links first
        if self._try_navigation_links():
            return True
        
        # Fallback to direct URL
        self.logger.info(f"Navigating directly to: {self.config.odds_url}")
        self.driver.get(self.config.odds_url)
        time.sleep(5)
        
        # Verify we're on the right page
        current_url = self.driver.current_url.lower()
        if "createsports" in current_url:
            self.navigation_state['on_createsports_page'] = True
            return True
        
        return False
    
    def _try_navigation_links(self) -> bool:
        """Try to find and click navigation links"""
        self.logger.info("Looking for navigation links to odds/sports")
        
        nav_selectors = [
            "a[href*='sports']", "a[href*='odds']", "a[href*='wager']", "a[href*='bet']",
            "a:contains('Sports')", "a:contains('Odds')", "a:contains('Wager')", "a:contains('Bet')",
            ".nav-link", ".navbar-nav a"
        ]
        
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
                        
                        current_url = self.driver.current_url.lower()
                        if "createsports" in current_url:
                            self.navigation_state['on_createsports_page'] = True
                            return True
            except Exception as e:
                continue
        
        return False
    
    def _handle_nfl_selection(self) -> bool:
        """Handle NFL selection on CreateSports page"""
        if not self.navigation_state['on_createsports_page']:
            return False
        
        # Verify we're on the functional CreateSports page
        try:
            sport_elements = self.driver.find_elements("css selector", "[data-toggle='collapse'], div[id*='sport']")
            if not sport_elements:
                self.logger.warning("On CreateSports URL but no sport elements found")
                return False
        except Exception as e:
            self.logger.warning(f"Error checking CreateSports page elements: {e}")
            return False
        
        # Step 1: Click FOOTBALL dropdown
        if not self._click_football_dropdown():
            return False
        
        # Step 2: Select NFL checkbox
        if not self._select_nfl_checkbox():
            return False
        
        # Step 3: Click Continue button
        if not self._click_continue_button():
            return False
        
        return True
    
    def _click_football_dropdown(self) -> bool:
        """Click the FOOTBALL dropdown menu button"""
        self.logger.info("Step 1: Looking for FOOTBALL dropdown menu button")
        
        # Try known working selector first
        football_dropdown = self._find_element_safe("div[id='sport-1'][data-toggle='collapse']", timeout=5)
        
        if not football_dropdown:
            # Fallback selectors
            dropdown_selectors = ["#sport-1", "div[id='sport-1']", "div[data-toggle='collapse'][data-target='#opt-1']", "div[aria-controls='opt-1']"]
            
            for selector in dropdown_selectors:
                football_dropdown = self._find_element_safe(selector, timeout=5)
                if football_dropdown:
                    break
        
        if not football_dropdown:
            self.logger.warning("Could not find FOOTBALL dropdown button")
            return False
        
        # Click the dropdown
        try:
            self.driver.execute_script("arguments[0].scrollIntoView(true);", football_dropdown)
            time.sleep(1)
            self.driver.execute_script("arguments[0].click();", football_dropdown)
            self.logger.info("Successfully clicked football dropdown")
        except Exception as e:
            self.logger.error(f"Failed to click football dropdown: {e}")
            return False
        
        time.sleep(3)
        self.navigation_state['football_selected'] = True
        return True
    
    def _select_nfl_checkbox(self) -> bool:
        """Select the NFL checkbox"""
        self.logger.info("Step 2: Looking for NFL checkbox")
        
        # Try known working selector first
        nfl_checkbox = self._find_element_safe("input[type='checkbox'][id='11'][name='lg_1']", timeout=5)
        
        if not nfl_checkbox:
            # Fallback selectors
            checkbox_selectors = ["#11", "input[id='11']", "input[type='checkbox'][id='11']", "input[name='lg_1']", "input[data-createsport='true'][data-position='1']"]
            
            for selector in checkbox_selectors:
                nfl_checkbox = self._find_element_safe(selector, timeout=5)
                if nfl_checkbox:
                    break
        
        if not nfl_checkbox:
            self.logger.warning("Could not find NFL checkbox")
            return False
        
        # Select the checkbox if not already selected
        if not nfl_checkbox.is_selected():
            try:
                self.driver.execute_script("arguments[0].scrollIntoView(true);", nfl_checkbox)
                time.sleep(1)
                self.driver.execute_script("arguments[0].click();", nfl_checkbox)
                self.logger.info("Successfully clicked NFL checkbox")
            except Exception as e:
                self.logger.error(f"Failed to click NFL checkbox: {e}")
                return False
            
            time.sleep(2)
            
            # Verify selection
            if not nfl_checkbox.is_selected():
                try:
                    self.driver.execute_script("arguments[0].checked = true;", nfl_checkbox)
                    self.logger.info("Forced NFL checkbox selection")
                except Exception as e:
                    self.logger.error(f"Failed to force checkbox selection: {e}")
                    return False
        else:
            self.logger.info("NFL checkbox already selected")
        
        self.navigation_state['nfl_selected'] = True
        return True
    
    def _click_continue_button(self) -> bool:
        """Click the Continue button"""
        self.logger.info("Step 3: Looking for Continue button")
        
        # Try known working selector first
        continue_button = self._find_element_safe("input[name='ctl00$WagerContent$btn_Continue'][id='ctl00_WagerContent_btn_Continue']", timeout=5)
        
        if not continue_button:
            # Fallback selectors
            continue_selectors = [
                "input[name='ctl00$WagerContent$btn_Continue']", "#ctl00_WagerContent_btn_Continue",
                "input[id='ctl00_WagerContent_btn_Continue']", "input[type='submit'][value='Continue']",
                "input[data-btncontinue='true']", ".btn-continue", ".main_btn_continue"
            ]
            
            for selector in continue_selectors:
                continue_button = self._find_element_safe(selector, timeout=5)
                if continue_button:
                    break
        
        if not continue_button:
            self.logger.warning("Could not find Continue button")
            return False
        
        # Wait for button to be enabled
        max_wait = 15
        for wait_count in range(max_wait):
            disabled = continue_button.get_attribute("disabled")
            if disabled is None or disabled == "false":
                break
            time.sleep(1)
        
        if wait_count >= max_wait - 1:
            self.logger.warning("Continue button remained disabled")
            return False
        
        # Click the button
        try:
            self.driver.execute_script("arguments[0].scrollIntoView(true);", continue_button)
            time.sleep(1)
            self.driver.execute_script("arguments[0].click();", continue_button)
            self.logger.info("Successfully clicked Continue button")
        except Exception as e:
            self.logger.error(f"Failed to click Continue button: {e}")
            return False
        
        time.sleep(5)
        self.navigation_state['continue_clicked'] = True
        return True
    
    def extract_odds(self) -> List[Dict[str, Any]]:
        """Extract odds data with enhanced date/time parsing"""
        try:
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
                                    "site": self.config.name,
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

            # Format all extracted games to standard format
            formatted_games = []
            for game in extracted_games:
                formatted_game = DataFormatter.format_odds_data(game, self.config.name)
                formatted_games.append(formatted_game)
            
            self.logger.info(f"Successfully extracted and formatted {len(formatted_games)} games")
            return formatted_games
            
        except Exception as e:
            self.logger.error(f"Odds extraction error: {e}")
            return []
    
    def is_authenticated(self) -> bool:
        """Check if the current session is authenticated"""
        try:
            if not hasattr(self, 'driver') or not self.driver:
                return False
            
            current_url = self.driver.current_url.lower()
            
            if "login" in current_url:
                return False
            
            # Look for logout links or user account elements
            logout_selectors = ["a:contains('Logout')", "a:contains('Sign Out')", "a:contains('Log Out')", ".user-account", ".account-info"]
            
            for selector in logout_selectors:
                element = self._find_element_safe(selector)
                if element:
                    return True
            
            # Check if we can access odds pages
            if "createsports" in current_url or "wager" in current_url:
                return True
            
            return False
            
        except Exception as e:
            self.logger.error(f"Authentication check error: {e}")
            return False
    
    def _extract_game_data(self, container) -> Optional[Dict[str, Any]]:
        """Extract data from a single game container"""
        try:
            container_text = container.text.strip()
            if not container_text:
                return None
            
            # Extract teams
            teams = self._extract_teams(container)
            if len(teams) < 2:
                return None
            
            # Extract game time
            game_time = self._extract_game_time(container)
            
            # Extract odds
            odds_data = self._extract_odds_data(container)
            
            # Create game data structure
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
    
    def _extract_teams(self, container) -> List[str]:
        """Extract team names from container"""
        team_selectors = ["td:nth-child(1)", "td:nth-child(2)", ".team-name", ".team", "a"]
        teams = []
        
        for selector in team_selectors:
            team_elements = container.find_elements(By.CSS_SELECTOR, selector)
            for element in team_elements:
                team_text = element.text.strip()
                if team_text and len(team_text) > 2 and team_text not in teams:
                    teams.append(team_text)
        
        return teams
    
    def _extract_game_time(self, container) -> Optional[str]:
        """Extract game time from container"""
        time_selectors = ["td:nth-child(3)", ".time", ".date", ".game-time"]
        
        for selector in time_selectors:
            try:
                time_element = container.find_element(By.CSS_SELECTOR, selector)
                time_text = time_element.text.strip()
                if time_text:
                    return time_text
            except:
                continue
        
        return None
    
    def _extract_odds_data(self, container) -> Dict[str, str]:
        """Extract odds data from container"""
        odds_data = {}
        
        # Extract spread odds
        spread_selectors = ["td:nth-child(4)", "td:nth-child(5)", ".spread", ".line"]
        for selector in spread_selectors:
            try:
                spread_element = container.find_element(By.CSS_SELECTOR, selector)
                spread_text = spread_element.text.strip()
                if spread_text and ("+" in spread_text or "-" in spread_text or spread_text.replace(".", "").isdigit()):
                    odds_data["spread"] = spread_text
                    break
            except:
                continue
        
        # Extract moneyline odds
        ml_selectors = ["td:nth-child(6)", "td:nth-child(7)", ".moneyline", ".ml"]
        for selector in ml_selectors:
            try:
                ml_element = container.find_element(By.CSS_SELECTOR, selector)
                ml_text = ml_element.text.strip()
                if ml_text and ("+" in ml_text or "-" in ml_text or ml_text.isdigit()):
                    odds_data["moneyline"] = ml_text
                    break
            except:
                continue
        
        # Extract total odds
        total_selectors = ["td:nth-child(8)", "td:nth-child(9)", ".total", ".over-under"]
        for selector in total_selectors:
            try:
                total_element = container.find_element(By.CSS_SELECTOR, selector)
                total_text = total_element.text.strip()
                if total_text and ("O" in total_text or "U" in total_text or total_text.replace(".", "").isdigit()):
                    odds_data["total"] = total_text
                    break
            except:
                continue
        
        return odds_data 