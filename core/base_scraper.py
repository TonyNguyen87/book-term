"""
core/base_scraper.py
Base class for all betting site scrapers.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Optional, Any
from selenium.webdriver.remote.webdriver import WebDriver
from config import SiteConfig
from utils.logger import get_logger


class BaseScraper(ABC):
    """
    Abstract base class for all betting site scrapers.
    
    This class defines the interface that all site-specific scrapers must implement.
    """
    
    def __init__(self, site_config: SiteConfig, driver: WebDriver):
        """
        Initialize the scraper with site configuration and web driver.
        
        Args:
            site_config: Configuration for the specific site
            driver: Selenium WebDriver instance
        """
        self.config = site_config
        self.driver = driver
        self.logger = get_logger(f"scraper.{site_config.name}")
        
    @abstractmethod
    def login(self, username: str, password: str) -> bool:
        """
        Log in to the betting site.
        
        Args:
            username: Username/account ID
            password: Password
            
        Returns:
            True if login successful, False otherwise
        """
        pass
    
    @abstractmethod
    def navigate_to_odds(self) -> bool:
        """
        Navigate to the page containing odds data.
        
        Returns:
            True if navigation successful, False otherwise
        """
        pass
    
    @abstractmethod
    def extract_odds(self) -> List[Dict[str, Any]]:
        """
        Extract odds data from the current page.
        
        Returns:
            List of dictionaries containing odds data
        """
        pass
    
    @abstractmethod
    def is_authenticated(self) -> bool:
        """
        Check if the current session is authenticated.
        
        Returns:
            True if authenticated, False otherwise
        """
        pass
    
    def scrape(self, username: str, password: str) -> List[Dict[str, Any]]:
        """
        Main scraping method that orchestrates the entire process.
        
        Args:
            username: Username/account ID
            password: Password
            
        Returns:
            List of dictionaries containing odds data
        """
        try:
            self.logger.info(f"Starting scrape for {self.config.name}")
            
            # Check if already authenticated
            if self.is_authenticated():
                self.logger.info("Already authenticated, proceeding to odds extraction")
            else:
                # Attempt login
                if not self.login(username, password):
                    self.logger.error("Login failed")
                    return []
                
                self.logger.info("Login successful")
            
            # Navigate to odds page
            if not self.navigate_to_odds():
                self.logger.error("Failed to navigate to odds page")
                return []
            
            # Extract odds data
            odds_data = self.extract_odds()
            self.logger.info(f"Extracted {len(odds_data)} odds records")
            
            return odds_data
            
        except Exception as e:
            self.logger.error(f"Error during scraping: {e}")
            return []
    
    def _find_element_safe(self, selector: str, timeout: Optional[int] = None) -> Optional[Any]:
        """
        Safely find an element using the given selector.
        
        Args:
            selector: CSS selector or XPath
            timeout: Timeout in seconds
            
        Returns:
            WebElement if found, None otherwise
        """
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            
            wait_time = timeout or self.config.wait_time
            wait = WebDriverWait(self.driver, wait_time)
            
            # Determine if selector is XPath or CSS
            if selector.startswith('//') or selector.startswith('.//'):
                by = By.XPATH
            else:
                by = By.CSS_SELECTOR
            
            element = wait.until(EC.presence_of_element_located((by, selector)))
            return element
            
        except Exception as e:
            self.logger.debug(f"Element not found with selector '{selector}': {e}")
            return None
    
    def _find_elements_safe(self, selector: str, timeout: Optional[int] = None) -> List[Any]:
        """
        Safely find elements using the given selector.
        
        Args:
            selector: CSS selector or XPath
            timeout: Timeout in seconds
            
        Returns:
            List of WebElements found
        """
        try:
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            
            wait_time = timeout or self.config.wait_time
            wait = WebDriverWait(self.driver, wait_time)
            
            # Determine if selector is XPath or CSS
            if selector.startswith('//') or selector.startswith('.//'):
                by = By.XPATH
            else:
                by = By.CSS_SELECTOR
            
            elements = wait.until(EC.presence_of_all_elements_located((by, selector)))
            return elements
            
        except Exception as e:
            self.logger.debug(f"Elements not found with selector '{selector}': {e}")
            return []
    
    def _click_safe(self, element, description: str = "element") -> bool:
        """
        Safely click an element with retry logic.
        
        Args:
            element: WebElement to click
            description: Description for logging
            
        Returns:
            True if click successful, False otherwise
        """
        try:
            # Scroll element into view
            self.driver.execute_script("arguments[0].scrollIntoView(true);", element)
            
            # Wait a moment for scroll to complete
            import time
            time.sleep(1)
            
            # Try regular click first
            try:
                element.click()
                self.logger.debug(f"Successfully clicked {description}")
                return True
            except:
                # Try JavaScript click as fallback
                self.driver.execute_script("arguments[0].click();", element)
                self.logger.debug(f"Successfully clicked {description} using JavaScript")
                return True
                
        except Exception as e:
            self.logger.error(f"Failed to click {description}: {e}")
            return False 