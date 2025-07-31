"""
scraper_manager.py
Main orchestrator for managing multiple scrapers.
"""

import time
from typing import List, Dict, Any, Optional
from selenium import webdriver
from selenium.webdriver.chrome.options import Options

from config import config
from core.base_scraper import BaseScraper
from scrapers.betevo88_scraper import BetEvo88Scraper
from scrapers.betbanks_scraper import BetBanksScraper
from storage.session_manager import SessionManager
from storage.data_store import DataStore
from utils.logger import get_logger
from utils.login_manager import LoginManager


class ScraperManager:
    """Manages multiple scrapers and orchestrates the scraping process."""
    
    def __init__(self):
        """Initialize the scraper manager."""
        self.logger = get_logger("scraper_manager")
        self.data_store = DataStore(config.output_dir)
        self.scrapers = {}
        self.session_managers = {}
        self.login_managers = {}
        
        # Initialize scrapers for enabled sites
        self._initialize_scrapers()
    
    def _initialize_scrapers(self):
        """Initialize scrapers for all enabled sites."""
        enabled_sites = config.get_enabled_sites()
        
        for site_name, site_config in enabled_sites.items():
            self.logger.info(f"Initializing scraper for {site_name}")
            self.session_managers[site_name] = SessionManager(site_name, config.output_dir)
            self.login_managers[site_name] = LoginManager(site_name, config.output_dir)
            
            # Note: We don't create the scraper instance here because it needs a driver
            # We'll create it when we actually run the scraper
    
    def _create_driver(self) -> webdriver.Chrome:
        """Create and configure a Chrome WebDriver instance."""
        # Use the first login manager to create driver (they all use the same config)
        if self.login_managers:
            first_manager = next(iter(self.login_managers.values()))
            return first_manager.create_driver()
        else:
            # Fallback to original implementation if no login managers
            chrome_options = Options()
            
            if config.headless:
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
    

    
    def scrape_site(self, site_name: str) -> List[Dict[str, Any]]:
        """
        Scrape a single site.
        
        Args:
            site_name: Name of the site to scrape
            
        Returns:
            List of odds data dictionaries
        """
        try:
            self.logger.info(f"Starting scrape for {site_name}")
            
            # Use the new LoginManager for unified login and session management
            login_manager = self.login_managers.get(site_name)
            if not login_manager:
                self.logger.error(f"No login manager found for site: {site_name}")
                return []
            
            # Get credentials
            username, password = login_manager.get_credentials()
            if not username or not password:
                self.logger.error(f"No credentials found for site: {site_name}")
                return []
            
            # Use LoginManager's scrape_with_login method
            return login_manager.scrape_with_login(username, password)
                
        except Exception as e:
            self.logger.error(f"Error scraping {site_name}: {e}")
            return []
    
    def scrape_all_sites(self) -> Dict[str, List[Dict[str, Any]]]:
        """
        Scrape all enabled sites.
        
        Returns:
            Dictionary mapping site names to their odds data
        """
        self.logger.info("Starting scrape for all enabled sites")
        
        results = {}
        enabled_sites = config.get_enabled_sites()
        
        for site_name in enabled_sites.keys():
            try:
                odds_data = self.scrape_site(site_name)
                results[site_name] = odds_data
                
                if odds_data:
                    self.logger.info(f"Successfully scraped {len(odds_data)} records from {site_name}")
                else:
                    self.logger.warning(f"No data scraped from {site_name}")
                
                # Add delay between sites to be respectful
                time.sleep(2)
                
            except Exception as e:
                self.logger.error(f"Failed to scrape {site_name}: {e}")
                results[site_name] = []
        
        return results
    
    def run_scraping_job(self) -> bool:
        """
        Run a complete scraping job for all sites.
        
        Returns:
            True if job completed successfully, False otherwise
        """
        try:
            self.logger.info("Starting scraping job")
            
            # Scrape all sites
            results = self.scrape_all_sites()
            
            # Combine all results
            all_odds = []
            for site_name, odds_data in results.items():
                all_odds.extend(odds_data)
            
            # Save to storage
            if all_odds:
                success = self.data_store.upsert_odds(all_odds)
                if success:
                    self.logger.info(f"Successfully saved {len(all_odds)} odds records")
                    
                    # Print summary
                    self._print_summary(results)
                    return True
                else:
                    self.logger.error("Failed to save odds data")
                    return False
            else:
                self.logger.warning("No odds data collected from any site")
                return False
                
        except Exception as e:
            self.logger.error(f"Error in scraping job: {e}")
            return False
    
    def _print_summary(self, results: Dict[str, List[Dict[str, Any]]]):
        """Print a summary of scraping results."""
        self.logger.info("=== Scraping Summary ===")
        
        total_records = 0
        for site_name, odds_data in results.items():
            count = len(odds_data)
            total_records += count
            self.logger.info(f"{site_name}: {count} records")
        
        self.logger.info(f"Total: {total_records} records")
        
        # Print some sample data
        if total_records > 0:
            self.logger.info("=== Sample Data ===")
            for site_name, odds_data in results.items():
                if odds_data:
                    sample = odds_data[0]
                    self.logger.info(f"{site_name}: {sample.get('team1', 'N/A')} vs {sample.get('team2', 'N/A')} "
                                   f"({sample.get('date', 'N/A')})")
    
    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about stored data."""
        return self.data_store.get_stats()
    
    def clear_old_data(self, days_old: int = 7) -> int:
        """Clear old odds data."""
        return self.data_store.delete_old_odds(days_old)
    
    def clear_sessions(self, site_name: Optional[str] = None) -> bool:
        """
        Clear saved sessions.
        
        Args:
            site_name: Specific site to clear, or None for all sites
            
        Returns:
            True if successful, False otherwise
        """
        try:
            if site_name:
                if site_name in self.login_managers:
                    return self.login_managers[site_name].clear_session()
                else:
                    self.logger.error(f"No login manager found for {site_name}")
                    return False
            else:
                # Clear all sessions
                success = True
                for name, login_manager in self.login_managers.items():
                    if not login_manager.clear_session():
                        success = False
                return success
                
        except Exception as e:
            self.logger.error(f"Error clearing sessions: {e}")
            return False 