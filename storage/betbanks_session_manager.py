"""
storage/betbanks_session_manager.py
Specialized session manager for BetBanks that handles both requests and Selenium sessions.
"""

import os
import json
import pickle
import requests
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from selenium.webdriver.remote.webdriver import WebDriver
from bs4 import BeautifulSoup, Tag
import time

from utils.logger import get_logger


class BetBanksSessionManager:
    """Specialized session manager for BetBanks."""
    
    def __init__(self, data_dir: str = "data"):
        """
        Initialize BetBanks session manager.
        
        Args:
            data_dir: Directory to store session data
        """
        self.site_name = "betbanks"
        self.data_dir = data_dir
        self.logger = get_logger(f"session.{self.site_name}")
        
        # Ensure data directory exists
        os.makedirs(data_dir, exist_ok=True)
        
        # Session file paths
        self.session_file = os.path.join(data_dir, f"{self.site_name}_session.json")
        self.cookies_file = os.path.join(data_dir, f"{self.site_name}_cookies.pkl")
        self.requests_session_file = os.path.join(data_dir, f"{self.site_name}_requests_session.pkl")
    
    def login_with_requests(self, username: str, password: str) -> Optional[requests.Session]:
        """
        Login to BetBanks using requests and return the session.
        
        Args:
            username: BetBanks username
            password: BetBanks password
            
        Returns:
            Requests session if login successful, None otherwise
        """
        try:
            self.logger.info("Attempting login to BetBanks using requests")
            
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
                return None
            
            # Get the login page to extract any hidden fields
            login_url = "https://classic.betbanks.com/login.aspx"
            login_page_resp = session.get(login_url, headers=headers, timeout=10)
            if not login_page_resp.ok:
                self.logger.error("Failed to access login page")
                return None
            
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
            if login_resp.ok and ("createsports" in login_resp.url.lower() or ("login" not in login_resp.url.lower() and "err=" not in login_resp.url)):
                self.logger.info("Login successful via requests")
                return session
            else:
                self.logger.error(f"Login failed - URL: {login_resp.url}")
                return None
                
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return None
    
    def login_with_selenium(self, username: str, password: str, driver: WebDriver) -> bool:
        """
        Login to BetBanks directly using Selenium.
        
        Args:
            username: BetBanks username
            password: BetBanks password
            driver: Selenium WebDriver instance
            
        Returns:
            True if login successful, False otherwise
        """
        try:
            self.logger.info("Attempting login to BetBanks using Selenium")
            
            # Navigate to login page
            driver.get("https://www.betbanks.com")
            
            # Wait for page to load
            time.sleep(3)
            
            # Find and fill username field using known selector
            username_field = driver.find_element("css selector", "input[name='account']")
            username_field.clear()
            username_field.send_keys(username)
            
            # Find and fill password field using known selector
            password_field = driver.find_element("css selector", "input[name='password']")
            password_field.clear()
            password_field.send_keys(password)
            
            # Find and fill IdBook field if it exists
            try:
                idbook_field = driver.find_element("css selector", "input[name='IdBook']")
                idbook_field.clear()
                idbook_field.send_keys("173,187")
            except:
                self.logger.debug("IdBook field not found, skipping")
            
            # Find and click the Login button using known selector
            login_button = driver.find_element("css selector", "button.btn.btn-success.d-block")
            login_button.click()
            
            # Wait for redirect
            time.sleep(3)
            
            # Check if login was successful
            current_url = driver.current_url.lower()
            if "login" not in current_url and "err=" not in current_url:
                self.logger.info("Selenium login successful")
                return True
            else:
                self.logger.error(f"Selenium login failed - URL: {driver.current_url}")
                return False
                
        except Exception as e:
            self.logger.error(f"Selenium login error: {e}")
            return False
    
    def save_requests_session(self, session: requests.Session) -> bool:
        """
        Save requests session data.
        
        Args:
            session: Requests session to save
            
        Returns:
            True if save successful, False otherwise
        """
        try:
            session_data = {
                'cookies': [{'name': cookie.name, 'value': cookie.value, 'domain': cookie.domain, 'path': cookie.path} for cookie in session.cookies],
                'headers': dict(session.headers),
                'timestamp': datetime.now().isoformat(),
                'site_name': self.site_name
            }
            
            # Save session data
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
            
            # Save cookies separately for compatibility
            with open(self.cookies_file, 'wb') as f:
                pickle.dump(session_data['cookies'], f)
            
            # Save requests session
            with open(self.requests_session_file, 'wb') as f:
                pickle.dump(session, f)
            
            self.logger.info(f"Saved requests session data: {len(session_data['cookies'])} cookies")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving requests session data: {e}")
            return False
    
    def load_requests_session(self) -> Optional[requests.Session]:
        """
        Load saved requests session data.
        
        Returns:
            Requests session if load successful, None otherwise
        """
        try:
            if not os.path.exists(self.requests_session_file):
                self.logger.debug(f"Requests session file {self.requests_session_file} not found")
                return None
            
            # Check if session is still valid (not too old)
            if not self._is_session_valid():
                self.logger.info("Session is too old, will need fresh login")
                return None
            
            with open(self.requests_session_file, 'rb') as f:
                session = pickle.load(f)
            
            # Test if session is still valid by making a request
            try:
                test_resp = session.get("https://classic.betbanks.com/wager/CreateSports.aspx?WT=0", timeout=10)
                if test_resp.ok and "login" not in test_resp.url.lower():
                    self.logger.info("Loaded valid requests session")
                    return session
                else:
                    self.logger.info("Session is no longer valid (redirected to login)")
                    return None
            except Exception as e:
                self.logger.debug(f"Error testing session validity: {e}")
                return None
            
        except Exception as e:
            self.logger.error(f"Error loading requests session data: {e}")
            return None
    
    def transfer_session_to_selenium(self, session: requests.Session, driver: WebDriver) -> bool:
        """
        Transfer requests session cookies to Selenium driver.
        
        Args:
            session: Requests session with valid cookies
            driver: Selenium WebDriver instance
            
        Returns:
            True if transfer successful, False otherwise
        """
        try:
            # Navigate to the site first to set cookies
            driver.get("https://classic.betbanks.com")
            
            # Transfer cookies
            cookies_transferred = 0
            for cookie in session.cookies:
                try:
                    cookie_dict = {
                        'name': cookie.name,
                        'value': cookie.value,
                        'domain': cookie.domain,
                        'path': cookie.path
                    }
                    
                    # Add optional cookie attributes if they exist
                    if cookie.secure:
                        cookie_dict['secure'] = cookie.secure
                    if cookie.expires:
                        cookie_dict['expiry'] = cookie.expires
                    if cookie.has_nonstandard_attr('HttpOnly'):
                        cookie_dict['httpOnly'] = True
                    
                    driver.add_cookie(cookie_dict)
                    cookies_transferred += 1
                    self.logger.debug(f"Transferred cookie: {cookie.name}")
                except Exception as e:
                    self.logger.debug(f"Could not transfer cookie {cookie.name}: {e}")
            
            self.logger.info(f"Transferred {cookies_transferred}/{len(session.cookies)} cookies to Selenium driver")
            
            # Also try to transfer any session data from the requests session
            if hasattr(session, 'headers'):
                # Set any relevant headers
                user_agent = session.headers.get('User-Agent')
                if user_agent:
                    driver.execute_script(f"navigator.userAgent = '{user_agent}';")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Error transferring session to Selenium: {e}")
            return False
    
    def save_selenium_session(self, driver: WebDriver) -> bool:
        """
        Save Selenium session data.
        
        Args:
            driver: Selenium WebDriver instance
            
        Returns:
            True if save successful, False otherwise
        """
        try:
            session_data = {
                'cookies': driver.get_cookies(),
                'local_storage': driver.execute_script("return Object.assign({}, window.localStorage);"),
                'session_storage': driver.execute_script("return Object.assign({}, window.sessionStorage);"),
                'timestamp': datetime.now().isoformat(),
                'site_name': self.site_name
            }
            
            # Save session data
            with open(self.session_file, 'w') as f:
                json.dump(session_data, f, indent=2)
            
            # Save cookies separately for compatibility
            with open(self.cookies_file, 'wb') as f:
                pickle.dump(session_data['cookies'], f)
            
            self.logger.info(f"Saved Selenium session data: {len(session_data['cookies'])} cookies")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving Selenium session data: {e}")
            return False
    
    def load_selenium_session(self, driver: WebDriver) -> bool:
        """
        Load saved Selenium session data.
        
        Args:
            driver: Selenium WebDriver instance
            
        Returns:
            True if load successful, False otherwise
        """
        try:
            if not os.path.exists(self.session_file):
                self.logger.debug(f"Session file {self.session_file} not found")
                return False
            
            # Check if session is still valid
            if not self._is_session_valid():
                self.logger.info("Session is too old, will need fresh login")
                return False
            
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)
            
            # Navigate to the odds page first to set cookies
            driver.get("https://classic.betbanks.com/wager/CreateSports.aspx?WT=0")
            
            # Restore cookies
            for cookie in session_data.get('cookies', []):
                try:
                    driver.add_cookie(cookie)
                except Exception as e:
                    self.logger.debug(f"Error adding cookie {cookie.get('name', 'unknown')}: {e}")
                    continue
            
            # Restore local storage
            for key, value in session_data.get('local_storage', {}).items():
                try:
                    driver.execute_script(f"window.localStorage.setItem('{key}', '{value}');")
                except Exception as e:
                    self.logger.debug(f"Error setting local storage {key}: {e}")
                    continue
            
            # Restore session storage
            for key, value in session_data.get('session_storage', {}).items():
                try:
                    driver.execute_script(f"window.sessionStorage.setItem('{key}', '{value}');")
                except Exception as e:
                    self.logger.debug(f"Error setting session storage {key}: {e}")
                    continue
            
            self.logger.info(f"Loaded Selenium session data from {self.session_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading Selenium session data: {e}")
            return False
    
    def clear_session(self) -> bool:
        """
        Clear saved session data.
        
        Returns:
            True if clear successful, False otherwise
        """
        try:
            files_removed = 0
            
            for file_path in [self.session_file, self.cookies_file, self.requests_session_file]:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    files_removed += 1
            
            if files_removed > 0:
                self.logger.info(f"Cleared {files_removed} session files")
                return True
            else:
                self.logger.debug("No session files to clear")
                return True
                
        except Exception as e:
            self.logger.error(f"Error clearing session data: {e}")
            return False
    
    def session_exists(self) -> bool:
        """
        Check if session data exists.
        
        Returns:
            True if session file exists, False otherwise
        """
        return os.path.exists(self.session_file)
    
    def get_session_age(self) -> Optional[int]:
        """
        Get the age of the session in minutes.
        
        Returns:
            Age in minutes, or None if session doesn't exist
        """
        try:
            if not os.path.exists(self.session_file):
                return None
            
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)
            
            timestamp_str = session_data.get('timestamp')
            if not timestamp_str:
                return None
            
            session_time = datetime.fromisoformat(timestamp_str)
            age_minutes = (datetime.now() - session_time).total_seconds() / 60
            
            return int(age_minutes)
            
        except Exception as e:
            self.logger.error(f"Error getting session age: {e}")
            return None
    
    def _is_session_valid(self, max_age_hours: int = 24) -> bool:
        """
        Check if session is still valid (not too old).
        
        Args:
            max_age_hours: Maximum age in hours before session is considered invalid
            
        Returns:
            True if session is valid, False otherwise
        """
        age_minutes = self.get_session_age()
        if age_minutes is None:
            return False
        
        max_age_minutes = max_age_hours * 60
        return age_minutes < max_age_minutes 