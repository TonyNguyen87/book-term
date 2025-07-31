"""
utils/login_manager.py
Unified login and session management for scrapers and tests.
"""

import time
from typing import List, Dict, Any, Optional, Tuple
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.remote.webdriver import WebDriver

from config import config
from core.base_scraper import BaseScraper
from storage.session_manager import SessionManager
from storage.betbanks_session_manager import BetBanksSessionManager
from utils.logger import get_logger


class LoginManager:
    """
    Unified login and session management for scrapers and tests.
    
    This class consolidates all login and session management functionality,
    providing a consistent interface for both scrapers and test scenarios.
    """
    
    def __init__(self, site_name: str, output_dir: str = "data"):
        """
        Initialize the login manager.
        
        Args:
            site_name: Name of the site (e.g., 'betevo88', 'betbanks')
            output_dir: Directory to store session data
        """
        self.site_name = site_name
        self.output_dir = output_dir
        self.logger = get_logger(f"login_manager.{site_name}")
        
        # Initialize session managers
        self.session_manager = SessionManager(site_name, output_dir)
        self.betbanks_session = None
        
        # Initialize site-specific session manager if needed
        if site_name == "betbanks":
            self.betbanks_session = BetBanksSessionManager(output_dir)
    
    def create_driver(self, headless: Optional[bool] = None) -> WebDriver:
        """
        Create and configure a Chrome WebDriver instance.
        
        Args:
            headless: Whether to run in headless mode (defaults to config setting)
            
        Returns:
            Configured Chrome WebDriver instance
        """
        chrome_options = Options()
        
        # Use provided headless setting or fall back to config
        if headless is None:
            headless = config.headless
        
        if headless:
            chrome_options.add_argument("--headless")
        
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        chrome_options.add_argument("--start-maximized")
        chrome_options.add_argument(f"--user-agent={config.user_agent}")
        chrome_options.add_argument("--disable-blink-features=AutomationControlled")
        chrome_options.add_argument("--disable-web-security")
        chrome_options.add_argument("--allow-running-insecure-content")
        chrome_options.add_argument("--disable-features=VizDisplayCompositor")
        chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        chrome_options.add_experimental_option('useAutomationExtension', False)
        chrome_options.add_experimental_option("prefs", {
            "profile.default_content_setting_values.notifications": 2,
            "profile.default_content_settings.popups": 0,
            "profile.managed_default_content_settings.images": 2
        })
        
        try:
            driver = webdriver.Chrome(options=chrome_options)
            
            # Set page load timeout
            driver.set_page_load_timeout(30)
            driver.implicitly_wait(10)
            
            # Execute script to remove webdriver property
            driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
            driver.execute_script("Object.defineProperty(navigator, 'plugins', {get: () => [1, 2, 3, 4, 5]})")
            driver.execute_script("Object.defineProperty(navigator, 'languages', {get: () => ['en-US', 'en']})")
            
            return driver
        except Exception as e:
            self.logger.error(f"Failed to create Chrome driver: {e}")
            raise
    
    def get_credentials(self) -> Tuple[Optional[str], Optional[str]]:
        """
        Get credentials for the site.
        
        Returns:
            Tuple of (username, password) or (None, None) if not found
        """
        return config.get_credentials(self.site_name)
    
    def get_site_config(self):
        """
        Get site configuration.
        
        Returns:
            SiteConfig object or None if not found
        """
        return config.get_site_config(self.site_name)
    
    def create_scraper(self, driver: WebDriver) -> Optional[BaseScraper]:
        """
        Create a scraper instance for the site.
        
        Args:
            driver: Selenium WebDriver instance
            
        Returns:
            Scraper instance or None if not supported
        """
        site_config = self.get_site_config()
        if not site_config:
            self.logger.error(f"No configuration found for site: {self.site_name}")
            return None
        
        # Import scrapers dynamically to avoid circular imports
        if self.site_name == "betevo88":
            from scrapers.betevo88_scraper import BetEvo88Scraper
            return BetEvo88Scraper(site_config, driver)
        elif self.site_name == "betbanks":
            from scrapers.betbanks_scraper import BetBanksScraper
            return BetBanksScraper(site_config, driver)
        else:
            self.logger.error(f"No scraper implementation found for site: {self.site_name}")
            return None
    
    def login_with_session_management(self, driver: WebDriver, scraper: BaseScraper, 
                                    username: str, password: str) -> bool:
        """
        Perform login with session management.
        
        Args:
            driver: Selenium WebDriver instance
            scraper: Scraper instance
            username: Username/account ID
            password: Password
            
        Returns:
            True if login successful, False otherwise
        """
        try:
            self.logger.info(f"Starting login process for {self.site_name}")
            
            # Use site-specific session management if available
            if self.site_name == "betbanks" and self.betbanks_session:
                return self._login_betbanks_with_session(driver, scraper, username, password)
            else:
                return self._login_generic_with_session(driver, scraper, username, password)
                
        except Exception as e:
            self.logger.error(f"Error during login: {e}")
            return False
    
    def _login_betbanks_with_session(self, driver: WebDriver, scraper: BaseScraper,
                                   username: str, password: str) -> bool:
        """Handle BetBanks login with optimized session management."""
        try:
            # BetBanks handles its own session management internally
            self.logger.info("Using BetBanks optimized session management")
            
            # The scraper's login method handles session management
            return scraper.login(username, password)
            
        except Exception as e:
            self.logger.error(f"Error during BetBanks login: {e}")
            return False
    
    def _login_generic_with_session(self, driver: WebDriver, scraper: BaseScraper,
                                  username: str, password: str) -> bool:
        """Handle generic login with session management."""
        try:
            # Try to load existing session
            session_loaded = self.session_manager.load_session(driver)
            
            # Check if session is still valid
            if session_loaded and scraper.is_authenticated():
                self.logger.info(f"Using existing session for {self.site_name}")
                return True
            else:
                self.logger.info(f"Performing fresh login for {self.site_name}")
                
                # Perform fresh login
                if scraper.login(username, password):
                    # Save session if login was successful
                    if scraper.is_authenticated():
                        self.session_manager.save_session(driver)
                        self.logger.info("Login successful, session saved")
                        return True
                    else:
                        self.logger.warning("Login appeared successful but authentication check failed")
                        return False
                else:
                    self.logger.error("Login failed")
                    return False
                    
        except Exception as e:
            self.logger.error(f"Error during generic login: {e}")
            return False
    
    def scrape_with_login(self, username: str, password: str) -> List[Dict[str, Any]]:
        """
        Perform complete scraping with login and session management.
        
        Args:
            username: Username/account ID
            password: Password
            
        Returns:
            List of odds data dictionaries
        """
        driver = None
        try:
            # Create driver
            driver = self.create_driver()
            
            # Create scraper
            scraper = self.create_scraper(driver)
            if not scraper:
                return []
            
            # Perform login with session management
            if not self.login_with_session_management(driver, scraper, username, password):
                return []
            
            # Navigate to odds page
            if not scraper.navigate_to_odds():
                self.logger.error("Failed to navigate to odds page")
                return []
            
            # Extract odds data
            odds_data = scraper.extract_odds()
            self.logger.info(f"Extracted {len(odds_data)} odds records")
            
            return odds_data
            
        except Exception as e:
            self.logger.error(f"Error during scraping: {e}")
            return []
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception as e:
                    self.logger.debug(f"Error closing driver: {e}")
    
    def test_login(self, username: str, password: str, headless: bool = True) -> bool:
        """
        Test login functionality for testing purposes.
        
        Args:
            username: Username/account ID
            password: Password
            headless: Whether to run in headless mode
            
        Returns:
            True if login successful, False otherwise
        """
        driver = None
        try:
            self.logger.info(f"Testing login for {self.site_name}")
            
            # Create driver
            driver = self.create_driver(headless=headless)
            
            # Create scraper
            scraper = self.create_scraper(driver)
            if not scraper:
                return False
            
            # Test login
            success = self.login_with_session_management(driver, scraper, username, password)
            
            if success:
                self.logger.info("Login test successful")
            else:
                self.logger.error("Login test failed")
            
            return success
            
        except Exception as e:
            self.logger.error(f"Error during login test: {e}")
            return False
        finally:
            if driver:
                try:
                    driver.quit()
                except Exception as e:
                    self.logger.debug(f"Error closing driver: {e}")
    
    def clear_session(self) -> bool:
        """
        Clear saved session data.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            # Clear generic session
            generic_cleared = self.session_manager.clear_session()
            
            # Clear site-specific session if applicable
            site_specific_cleared = True
            if self.site_name == "betbanks" and self.betbanks_session:
                site_specific_cleared = self.betbanks_session.clear_session()
            
            return generic_cleared and site_specific_cleared
            
        except Exception as e:
            self.logger.error(f"Error clearing session: {e}")
            return False
    
    def session_exists(self) -> bool:
        """
        Check if session data exists.
        
        Returns:
            True if session exists, False otherwise
        """
        try:
            # Check generic session
            generic_exists = self.session_manager.session_exists()
            
            # Check site-specific session if applicable
            site_specific_exists = False
            if self.site_name == "betbanks" and self.betbanks_session:
                site_specific_exists = self.betbanks_session.session_exists()
            
            return generic_exists or site_specific_exists
            
        except Exception as e:
            self.logger.error(f"Error checking session existence: {e}")
            return False
    
    def get_session_age(self) -> Optional[int]:
        """
        Get the age of the session in minutes.
        
        Returns:
            Age in minutes, or None if session doesn't exist
        """
        try:
            # Try generic session first
            age = self.session_manager.get_session_age()
            if age is not None:
                return age
            
            # Try site-specific session if applicable
            if self.site_name == "betbanks" and self.betbanks_session:
                return self.betbanks_session.get_session_age()
            
            return None
            
        except Exception as e:
            self.logger.error(f"Error getting session age: {e}")
            return None 