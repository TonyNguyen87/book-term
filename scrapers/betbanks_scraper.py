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
import os
import json
import pickle

from core.base_scraper import BaseScraper
from utils.logger import get_logger
from storage.session_manager import SessionManager


class BetBanksScraper(BaseScraper):
    """
    Scraper implementation for betbanks.com
    """
    
    def __init__(self, site_config, driver):
        super().__init__(site_config, driver)
        self.logger = get_logger(f"scraper.{site_config.name}")
        self.session_manager = SessionManager(site_config.name, "data")
    
    def login(self, username: str, password: str) -> bool:
        """
        Log in to betbanks.com using simplified session management
        """
        try:
            self.logger.info("=== STARTING LOGIN PROCESS ===")
            self.logger.info(f"Current URL before login: {self.driver.current_url}")
            
            # Try to load existing session first with domain normalization
            if self._load_session_with_domain_normalization():
                self.logger.info("Using existing session with domain normalization")
                self.logger.info(f"Current URL after loading session: {self.driver.current_url}")
                
                # Test if session is still valid by checking if we can access the odds page
                # self.logger.info("Testing session validity")
                # self.driver.get(self.config.odds_url)
                # time.sleep(3)
                # current_url = self.driver.current_url.lower()
                # self.logger.info(f"After odds page navigation, current URL: {self.driver.current_url}")
                
                # Check if we're on a session end page or login page
                if "login" in current_url or "sessionend" in current_url:
                    self.logger.warning("Existing session is expired, performing fresh login")
                    self.session_manager.clear_session()
                else:
                    # Additional check: look for CreateSports page elements to confirm we're on the right page
                    try:
                        # Look for the football dropdown or sport selection elements
                        sport_elements = self.driver.find_elements("css selector", "[data-toggle='collapse'], div[id*='sport']")
                        if sport_elements:
                            self.logger.info("Existing session is valid and on CreateSports page")
                            self.logger.info(f"Current URL after session validation: {self.driver.current_url}")
                            self.logger.info("=== LOGIN COMPLETED WITH EXISTING SESSION ===")
                            return True
                        else:
                            self.logger.warning("On CreateSports URL but no sport elements found - session may be expired")
                            self.session_manager.clear_session()
                    except Exception as e:
                        self.logger.warning(f"Error checking CreateSports page elements: {e}")
                        self.session_manager.clear_session()
            
            # Perform fresh Selenium login
            self.logger.info("=== PERFORMING FRESH SELENIUM LOGIN ===")
            if self._perform_selenium_login(username, password):
                self.logger.info("Fresh Selenium login successful on www.betbanks.com")
                self.logger.info(f"Current URL after fresh login: {self.driver.current_url}")
                
                # Save the successful session with domain normalization
                if self._save_session_with_domain_normalization():
                    self.logger.info("Session saved successfully with domain normalization")
                else:
                    self.logger.warning("Failed to save session")
                
                self.logger.info("=== LOGIN COMPLETED SUCCESSFULLY ===")
                return True
            else:
                self.logger.error("Fresh Selenium login failed")
                return False
                
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return False
    
    def _perform_selenium_login(self, username: str, password: str) -> bool:
        """
        Perform Selenium login to BetBanks
        """
        try:
            self.logger.info("Attempting login to BetBanks using Selenium")
            
            # Navigate to login page
            self.driver.get("https://www.betbanks.com")
            
            # Wait for page to load
            time.sleep(3)
            
            # Find and fill username field using known selector
            username_field = self.driver.find_element("css selector", "input[name='account']")
            username_field.clear()
            username_field.send_keys(username)
            
            # Find and fill password field using known selector
            password_field = self.driver.find_element("css selector", "input[name='password']")
            password_field.clear()
            password_field.send_keys(password)
            
            # Find and fill IdBook field if it exists
            try:
                idbook_field = self.driver.find_element("css selector", "input[name='IdBook']")
                idbook_field.clear()
                idbook_field.send_keys("173,187")
            except:
                self.logger.debug("IdBook field not found, skipping")
            
            # Find and click the Login button using known selector
            login_button = self.driver.find_element("css selector", "button.btn.btn-success.d-block")
            login_button.click()
            
            # Wait for redirect
            time.sleep(3)
            
            # Check if login was successful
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
    
    def _deduplicate_cookies(self, cookies: list) -> list:
        """
        Remove duplicate cookies, keeping the most recent/valid ones.
        
        Args:
            cookies: List of cookie dictionaries
            
        Returns:
            List of deduplicated cookies
        """
        # Group cookies by name and domain
        cookie_groups = {}
        
        for cookie in cookies:
            name = cookie.get('name', '')
            domain = cookie.get('domain', '')
            key = f"{name}:{domain}"
            
            if key not in cookie_groups:
                cookie_groups[key] = []
            cookie_groups[key].append(cookie)
        
        # For each group, select the best cookie
        deduplicated_cookies = []
        
        for key, cookie_list in cookie_groups.items():
            if len(cookie_list) == 1:
                # Only one cookie, use it
                deduplicated_cookies.append(cookie_list[0])
            else:
                # Multiple cookies, select the best one
                best_cookie = self._select_best_cookie(cookie_list)
                deduplicated_cookies.append(best_cookie)
                self.logger.debug(f"Deduplicated {len(cookie_list)} cookies for {key}, selected: {best_cookie.get('value', '')[:10]}...")
        
        return deduplicated_cookies
    
    def _select_best_cookie(self, cookie_list: list) -> dict:
        """
        Select the best cookie from a list of cookies with the same name.
        
        Args:
            cookie_list: List of cookies with the same name
            
        Returns:
            The best cookie to use
        """
        if not cookie_list:
            return {}
        
        # For ASP.NET_SessionId, prefer the last one in the list (most recent)
        if cookie_list[0].get('name') == 'ASP.NET_SessionId':
            # Return the last cookie in the list (most recent)
            return cookie_list[-1]
        
        # For X-Mapping cookies, prefer the last one in the list (most recent)
        elif cookie_list[0].get('name') == 'X-Mapping-gfjjhbhf':
            # Return the last cookie in the list (most recent)
            return cookie_list[-1]
        
        # For other cookies, prefer the one with expiry date (more recent)
        else:
            # Sort by expiry date (higher = more recent)
            sorted_cookies = sorted(cookie_list, key=lambda x: x.get('expiry', 0), reverse=True)
            return sorted_cookies[0]
    
    def _normalize_cookie_domains(self, cookies: list) -> list:
        """
        Normalize cookie domains to ensure they're set for the correct BetBanks domain.
        
        Args:
            cookies: List of cookie dictionaries
            
        Returns:
            List of cookies with normalized domains
        """
        # First, deduplicate cookies
        deduplicated_cookies = self._deduplicate_cookies(cookies)
        
        normalized_cookies = []
        
        for cookie in deduplicated_cookies:
            # Create a copy of the cookie
            normalized_cookie = cookie.copy()
            
            # Define the correct domain for BetBanks
            correct_domain = "classic.betbanks.com"
            
            # Normalize domain based on cookie type
            if cookie.get('name') in ['_ga', '_ga_7PFTFBDXRJ']:
                # Google Analytics cookies should stay on .betbanks.com
                normalized_cookie['domain'] = '.betbanks.com'
                normalized_cookie['path'] = '/'
            elif cookie.get('name') in ['ASP.NET_SessionId', 'pl', 'X-Mapping-gfjjhbhf']:
                # Session and application cookies should be on classic.betbanks.com
                # Set path to the specific odds page for better session targeting
                normalized_cookie['domain'] = correct_domain
                normalized_cookie['path'] = '/wager/CreateSports.aspx'
            else:
                # Default to classic.betbanks.com for unknown cookies
                normalized_cookie['domain'] = correct_domain
                normalized_cookie['path'] = '/wager/CreateSports.aspx'
            
            # Ensure secure flag is set for HTTPS
            normalized_cookie['secure'] = True
            
            # Ensure sameSite is set
            if 'sameSite' not in normalized_cookie:
                normalized_cookie['sameSite'] = 'Lax'
            
            normalized_cookies.append(normalized_cookie)
            
            # Print full URL for the normalized cookie
            protocol = "https://"
            full_url = f"{protocol}{normalized_cookie['domain']}{normalized_cookie['path']}"
            self.logger.info(f"Normalized cookie {cookie.get('name')}: domain={normalized_cookie['domain']}, path={normalized_cookie['path']}, full_url={full_url}, value={cookie.get('value', '')[:10]}...")
        
        return normalized_cookies
    
    def _load_session_with_domain_normalization(self) -> bool:
        """
        Load session with domain normalization for BetBanks cookies.
        
        Returns:
            True if session loaded successfully, False otherwise
        """
        try:
            if not self.session_manager.session_exists():
                self.logger.debug("No session file exists")
                return False
            
            # Load session data
            session_file = os.path.join("data", f"{self.config.name}_session.json")
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            
            # Navigate to the correct domain first
            target_url = "https://classic.betbanks.com/wager/CreateSports.aspx?WT=0"
            self.logger.info(f"Navigating to target URL for session loading: {target_url}")
            self.driver.get(target_url)
            time.sleep(2)
            
            # Normalize cookies
            cookies = session_data.get('cookies', [])
            normalized_cookies = self._normalize_cookie_domains(cookies)
            
            # Restore normalized cookies
            cookies_added = 0
            for cookie in normalized_cookies:
                try:
                    self.driver.add_cookie(cookie)
                    cookies_added += 1
                    full_cookie_url = f"https://{cookie.get('domain')}{cookie.get('path', '/')}"
                    self.logger.info(f"Added cookie: {cookie.get('name')} for domain {cookie.get('domain')}, path {cookie.get('path', '/')}, full_url={full_cookie_url}")
                except Exception as e:
                    self.logger.debug(f"Error adding cookie {cookie.get('name')}: {e}")
                    continue
            
            # Restore local storage
            for key, value in session_data.get('local_storage', {}).items():
                try:
                    self.driver.execute_script(f"window.localStorage.setItem('{key}', '{value}');")
                except Exception as e:
                    self.logger.debug(f"Error setting local storage {key}: {e}")
                    continue
            
            # Restore session storage
            for key, value in session_data.get('session_storage', {}).items():
                try:
                    self.driver.execute_script(f"window.sessionStorage.setItem('{key}', '{value}');")
                except Exception as e:
                    self.logger.debug(f"Error setting session storage {key}: {e}")
                    continue
            
            self.logger.info(f"Loaded session with {cookies_added} normalized cookies")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading session with domain normalization: {e}")
            return False
    
    def _save_session_with_domain_normalization(self) -> bool:
        """
        Save session with domain normalization for BetBanks cookies.
        
        Returns:
            True if session saved successfully, False otherwise
        """
        try:
            # Get current cookies
            cookies = self.driver.get_cookies()
            
            # Normalize cookies before saving
            normalized_cookies = self._normalize_cookie_domains(cookies)
            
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
            self.logger.error(f"Error saving session with domain normalization: {e}")
            return False
    
    def navigate_to_odds(self) -> bool:
        """
        Navigate to the odds page and handle NFL selection
        """
        try:
            self.logger.info("=== STARTING NAVIGATION TO ODDS PAGE ===")
            self.logger.info(f"Current URL before navigation: {self.driver.current_url}")
            
            # Check if we're already on the odds page
            current_url = self.driver.current_url.lower()
            if "createsports" in current_url:
                self.logger.info("Already on CreateSports page, proceeding with NFL selection")
            else:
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
                                self.logger.info(f"Clicking navigation link to: {href}")
                                link.click()
                                time.sleep(3)
                                self.logger.info(f"After clicking navigation link, current URL: {self.driver.current_url}")
                                nav_found = True
                                break
                        if nav_found:
                            break
                    except Exception as e:
                        continue
                
                if not nav_found:
                    self.logger.info("No navigation links found, trying direct URL")
                    self.logger.info(f"Navigating directly to: {self.config.odds_url}")
                    # Navigate to the odds URL
                    self.driver.get(self.config.odds_url)
                    time.sleep(5)
                    self.logger.info(f"After direct navigation, current URL: {self.driver.current_url}")
                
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
                # Additional check: verify we're actually on the functional CreateSports page
                try:
                    sport_elements = self.driver.find_elements("css selector", "[data-toggle='collapse'], div[id*='sport']")
                    if sport_elements:
                        self.logger.info("=== ON CREATESPORTS PAGE - PROCEEDING WITH NFL SELECTION ===")
                    else:
                        self.logger.warning("On CreateSports URL but no sport elements found - may be session end page")
                        return False
                except Exception as e:
                    self.logger.warning(f"Error checking CreateSports page elements: {e}")
                    return False
                
                # Step 1: Click the FOOTBALL dropdown menu button
                self.logger.info("Step 1: Looking for FOOTBALL dropdown menu button")
                self.logger.info("Looking for element: div[id='sport-1'] with data-toggle='collapse'")
                
                # Try the known working selector first, then fallback to broader searches
                football_dropdown = None
                
                # Priority 1: Known working selector
                self.logger.info("Trying known working selector: div[id='sport-1'][data-toggle='collapse']")
                football_dropdown = self._find_element_safe("div[id='sport-1'][data-toggle='collapse']", timeout=5)
                if football_dropdown:
                    self.logger.info("Found football dropdown with known working selector")
                else:
                    # Fallback: Try broader selectors
                    dropdown_selectors = [
                        "#sport-1",
                        "div[id='sport-1']",
                        "div[data-toggle='collapse'][data-target='#opt-1']",
                        "div[aria-controls='opt-1']"
                    ]
                    
                    for selector in dropdown_selectors:
                        self.logger.info(f"Trying fallback selector: {selector}")
                        football_dropdown = self._find_element_safe(selector, timeout=5)
                        if football_dropdown:
                            self.logger.info(f"Found football dropdown with fallback selector: {selector}")
                            break
                
                if football_dropdown:
                    self.logger.info("Found FOOTBALL dropdown button, attempting to click it")
                    self.logger.info(f"Dropdown element attributes: {football_dropdown.get_attribute('outerHTML')}")
                    
                    # Try to click the dropdown
                    try:
                        # Scroll to element first
                        self.driver.execute_script("arguments[0].scrollIntoView(true);", football_dropdown)
                        time.sleep(1)
                        
                        # Try JavaScript click first (more reliable)
                        self.driver.execute_script("arguments[0].click();", football_dropdown)
                        self.logger.info("Successfully clicked football dropdown with JavaScript")
                    except Exception as e:
                        self.logger.warning(f"JavaScript click failed: {e}, trying regular click")
                        try:
                            football_dropdown.click()
                            self.logger.info("Successfully clicked football dropdown with regular click")
                        except Exception as e2:
                            self.logger.error(f"Regular click also failed: {e2}")
                            return False
                    
                    time.sleep(3)  # Wait longer for dropdown to expand
                    
                    # Check if dropdown is expanded
                    aria_expanded = football_dropdown.get_attribute("aria-expanded")
                    self.logger.info(f"Dropdown aria-expanded attribute: {aria_expanded}")
                    
                    # Also check if the dropdown content is visible
                    try:
                        dropdown_content = self.driver.find_element("css selector", "#opt-1")
                        if dropdown_content.is_displayed():
                            self.logger.info("Dropdown content is visible")
                        else:
                            self.logger.warning("Dropdown content is not visible")
                    except:
                        self.logger.warning("Could not find dropdown content #opt-1")
                else:
                    self.logger.warning("Could not find FOOTBALL dropdown button with any selector")
                    return False
                
                # Step 2: Select the NFL checkbox
                self.logger.info("Step 2: Looking for NFL checkbox")
                self.logger.info("Looking for element: input[type='checkbox'][id='11'][name='lg_1']")
                
                # Try the known working selector first, then fallback to broader searches
                nfl_checkbox = None
                
                # Priority 1: Known working selector
                self.logger.info("Trying known working selector: input[type='checkbox'][id='11'][name='lg_1']")
                nfl_checkbox = self._find_element_safe("input[type='checkbox'][id='11'][name='lg_1']", timeout=5)
                if nfl_checkbox:
                    self.logger.info("Found NFL checkbox with known working selector")
                else:
                    # Fallback: Try broader selectors
                    checkbox_selectors = [
                        "#11",
                        "input[id='11']",
                        "input[type='checkbox'][id='11']",
                        "input[name='lg_1']",
                        "input[data-createsport='true'][data-position='1']"
                    ]
                    
                    for selector in checkbox_selectors:
                        self.logger.info(f"Trying fallback selector: {selector}")
                        nfl_checkbox = self._find_element_safe(selector, timeout=5)
                        if nfl_checkbox:
                            self.logger.info(f"Found NFL checkbox with fallback selector: {selector}")
                            break
                
                if nfl_checkbox:
                    self.logger.info(f"NFL checkbox found: {nfl_checkbox.get_attribute('outerHTML')}")
                    
                    # Check if checkbox is not already selected
                    if not nfl_checkbox.is_selected():
                        self.logger.info("NFL checkbox found, attempting to select it")
                        
                        try:
                            # Scroll to element first
                            self.driver.execute_script("arguments[0].scrollIntoView(true);", nfl_checkbox)
                            time.sleep(1)
                            
                            # Try JavaScript click first (more reliable)
                            self.driver.execute_script("arguments[0].click();", nfl_checkbox)
                            self.logger.info("Successfully clicked NFL checkbox with JavaScript")
                        except Exception as e:
                            self.logger.warning(f"JavaScript click failed: {e}, trying regular click")
                            try:
                                nfl_checkbox.click()
                                self.logger.info("Successfully clicked NFL checkbox with regular click")
                            except Exception as e2:
                                self.logger.error(f"Regular click also failed: {e2}")
                                return False
                        
                        time.sleep(2)
                        
                        # Verify it was selected
                        if nfl_checkbox.is_selected():
                            self.logger.info("NFL checkbox successfully selected")
                        else:
                            self.logger.warning("NFL checkbox click did not select it")
                            # Try one more time with JavaScript
                            try:
                                self.driver.execute_script("arguments[0].checked = true;", nfl_checkbox)
                                self.logger.info("Forced NFL checkbox selection with JavaScript")
                            except Exception as e:
                                self.logger.error(f"Failed to force checkbox selection: {e}")
                    else:
                        self.logger.info("NFL checkbox already selected")
                else:
                    self.logger.warning("Could not find NFL checkbox with any selector")
                    return False
                
                # Step 3: Click the Continue button
                self.logger.info("Step 3: Looking for Continue button")
                self.logger.info("Looking for element: input[name='ctl00$WagerContent$btn_Continue'][id='ctl00_WagerContent_btn_Continue']")
                
                # Try the known working selector first, then fallback to broader searches
                continue_button = None
                
                # Priority 1: Known working selector
                self.logger.info("Trying known working selector: input[name='ctl00$WagerContent$btn_Continue'][id='ctl00_WagerContent_btn_Continue']")
                continue_button = self._find_element_safe("input[name='ctl00$WagerContent$btn_Continue'][id='ctl00_WagerContent_btn_Continue']", timeout=5)
                if continue_button:
                    self.logger.info("Found Continue button with known working selector")
                else:
                    # Fallback: Try broader selectors
                    continue_selectors = [
                        "input[name='ctl00$WagerContent$btn_Continue']",
                        "#ctl00_WagerContent_btn_Continue",
                        "input[id='ctl00_WagerContent_btn_Continue']",
                        "input[type='submit'][value='Continue']",
                        "input[data-btncontinue='true']",
                        ".btn-continue",
                        ".main_btn_continue"
                    ]
                    
                    for selector in continue_selectors:
                        self.logger.info(f"Trying fallback selector: {selector}")
                        continue_button = self._find_element_safe(selector, timeout=5)
                        if continue_button:
                            self.logger.info(f"Found Continue button with fallback selector: {selector}")
                            break
                
                if continue_button:
                    self.logger.info(f"Continue button found: {continue_button.get_attribute('outerHTML')}")
                    
                    # Wait for button to become enabled (it might be disabled initially)
                    self.logger.info("Continue button found, checking if it's enabled")
                    max_wait = 15
                    wait_count = 0
                    
                    while wait_count < max_wait:
                        disabled = continue_button.get_attribute("disabled")
                        if disabled is None or disabled == "false":
                            self.logger.info("Continue button is enabled, attempting to click it")
                            self.logger.info(f"Clicking Continue button to proceed to odds page")
                            
                            try:
                                # Scroll to element first
                                self.driver.execute_script("arguments[0].scrollIntoView(true);", continue_button)
                                time.sleep(1)
                                
                                # Try JavaScript click first (more reliable)
                                self.driver.execute_script("arguments[0].click();", continue_button)
                                self.logger.info("Successfully clicked Continue button with JavaScript")
                            except Exception as e:
                                self.logger.warning(f"JavaScript click failed: {e}, trying regular click")
                                try:
                                    continue_button.click()
                                    self.logger.info("Successfully clicked Continue button with regular click")
                                except Exception as e2:
                                    self.logger.error(f"Regular click also failed: {e2}")
                                    return False
                            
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
                            
                            self.logger.info("=== SUCCESSFULLY NAVIGATED TO ODDS PAGE ===")
                            return True
                        else:
                            self.logger.debug(f"Continue button still disabled, waiting... ({wait_count + 1}/{max_wait})")
                            time.sleep(1)
                            wait_count += 1
                    
                    if wait_count >= max_wait:
                        self.logger.warning("Continue button remained disabled after waiting")
                        return False
                else:
                    self.logger.warning("Could not find Continue button with any selector")
                    return False
            else:
                self.logger.info("Not on CreateSports page, checking if already on odds page")
                
                # If we're already on an odds page, that's fine
                if "odds" in current_url or "wager" in current_url:
                    self.logger.info("Already on an odds/wager page")
                    return True
            
            self.logger.info("=== NAVIGATION COMPLETED ===")
            return True
            
        except Exception as e:
            self.logger.error(f"Navigation error: {e}")
            return False
    
    def extract_odds(self) -> List[Dict[str, Any]]:
        """
        Extract odds data from the current page
        """
        try:
            self.logger.info("=== STARTING ODDS EXTRACTION ===")
            self.logger.info(f"Current URL during extraction: {self.driver.current_url}")
            
            odds_data = []
            
            # Look for game containers
            game_containers = self._find_elements_safe(self.config.selectors.get("game_container", "tr, .game-row, .event-row"))
            
            if not game_containers:
                self.logger.warning("No game containers found")
                self.logger.info("=== ODDS EXTRACTION COMPLETED - NO DATA FOUND ===")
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
            self.logger.info("=== ODDS EXTRACTION COMPLETED ===")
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
    
    def _debug_page_structure(self):
        """
        Debug method to inspect the page structure and find the correct elements
        """
        try:
            self.logger.info("=== STARTING PAGE STRUCTURE DEBUG ===")
            
            # Get page title and URL
            page_title = self.driver.title
            current_url = self.driver.current_url
            self.logger.info(f"Page Title: {page_title}")
            self.logger.info(f"Current URL: {current_url}")
            
            # Look for all div elements with 'sport' in their ID or class
            self.logger.info("=== SEARCHING FOR SPORT-RELATED ELEMENTS ===")
            sport_elements = self.driver.find_elements("css selector", "div[id*='sport'], div[class*='sport']")
            self.logger.info(f"Found {len(sport_elements)} sport-related div elements")
            
            for i, element in enumerate(sport_elements[:10]):  # Limit to first 10
                element_id = element.get_attribute("id")
                element_class = element.get_attribute("class")
                element_text = element.text.strip()[:100]  # First 100 chars
                self.logger.info(f"Sport element {i+1}: id='{element_id}', class='{element_class}', text='{element_text}'")
            
            # Look for all elements with 'data-toggle' attribute
            self.logger.info("=== SEARCHING FOR COLLAPSE ELEMENTS ===")
            collapse_elements = self.driver.find_elements("css selector", "[data-toggle='collapse']")
            self.logger.info(f"Found {len(collapse_elements)} collapse elements")
            
            for i, element in enumerate(collapse_elements):
                element_id = element.get_attribute("id")
                element_class = element.get_attribute("class")
                data_target = element.get_attribute("data-target")
                aria_controls = element.get_attribute("aria-controls")
                self.logger.info(f"Collapse element {i+1}: id='{element_id}', class='{element_class}', data-target='{data_target}', aria-controls='{aria_controls}'")
            
            # Look for all checkbox elements
            self.logger.info("=== SEARCHING FOR CHECKBOX ELEMENTS ===")
            checkbox_elements = self.driver.find_elements("css selector", "input[type='checkbox']")
            self.logger.info(f"Found {len(checkbox_elements)} checkbox elements")
            
            for i, element in enumerate(checkbox_elements):
                element_id = element.get_attribute("id")
                element_name = element.get_attribute("name")
                element_value = element.get_attribute("value")
                element_class = element.get_attribute("class")
                data_createsport = element.get_attribute("data-createsport")
                data_position = element.get_attribute("data-position")
                self.logger.info(f"Checkbox {i+1}: id='{element_id}', name='{element_name}', value='{element_value}', class='{element_class}', data-createsport='{data_createsport}', data-position='{data_position}'")
            
            # Look for all submit buttons
            self.logger.info("=== SEARCHING FOR SUBMIT BUTTONS ===")
            submit_buttons = self.driver.find_elements("css selector", "input[type='submit'], button[type='submit']")
            self.logger.info(f"Found {len(submit_buttons)} submit buttons")
            
            for i, element in enumerate(submit_buttons):
                element_id = element.get_attribute("id")
                element_name = element.get_attribute("name")
                element_value = element.get_attribute("value")
                element_class = element.get_attribute("class")
                data_btncontinue = element.get_attribute("data-btncontinue")
                self.logger.info(f"Submit button {i+1}: id='{element_id}', name='{element_name}', value='{element_value}', class='{element_class}', data-btncontinue='{data_btncontinue}'")
            
            # Look for elements containing 'football' or 'nfl' text
            self.logger.info("=== SEARCHING FOR FOOTBALL/NFL TEXT ===")
            football_elements = self.driver.find_elements("xpath", "//*[contains(text(), 'football') or contains(text(), 'Football') or contains(text(), 'NFL') or contains(text(), 'nfl')]")
            self.logger.info(f"Found {len(football_elements)} elements containing football/NFL text")
            
            for i, element in enumerate(football_elements[:10]):  # Limit to first 10
                element_tag = element.tag_name
                element_id = element.get_attribute("id")
                element_class = element.get_attribute("class")
                element_text = element.text.strip()[:100]  # First 100 chars
                self.logger.info(f"Football text element {i+1}: tag='{element_tag}', id='{element_id}', class='{element_class}', text='{element_text}'")
            
            # Look for elements with 'continue' text
            self.logger.info("=== SEARCHING FOR CONTINUE TEXT ===")
            continue_elements = self.driver.find_elements("xpath", "//*[contains(text(), 'Continue') or contains(text(), 'continue')]")
            self.logger.info(f"Found {len(continue_elements)} elements containing continue text")
            
            for i, element in enumerate(continue_elements):
                element_tag = element.tag_name
                element_id = element.get_attribute("id")
                element_class = element.get_attribute("class")
                element_text = element.text.strip()
                self.logger.info(f"Continue text element {i+1}: tag='{element_tag}', id='{element_id}', class='{element_class}', text='{element_text}'")
            
            # Look for form elements
            self.logger.info("=== SEARCHING FOR FORM ELEMENTS ===")
            forms = self.driver.find_elements("css selector", "form")
            self.logger.info(f"Found {len(forms)} form elements")
            
            for i, form in enumerate(forms):
                form_id = form.get_attribute("id")
                form_class = form.get_attribute("class")
                form_action = form.get_attribute("action")
                self.logger.info(f"Form {i+1}: id='{form_id}', class='{form_class}', action='{form_action}'")
            
            self.logger.info("=== PAGE STRUCTURE DEBUG COMPLETED ===")
            
        except Exception as e:
            self.logger.error(f"Error during page structure debug: {e}")
    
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