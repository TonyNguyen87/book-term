"""
storage/session_manager.py
Manages browser session persistence for scrapers.
"""

import os
import json
import pickle
from datetime import datetime
from typing import Optional, Dict, Any
from selenium.webdriver.remote.webdriver import WebDriver

from utils.logger import get_logger


class SessionManager:
    """Manages browser session persistence for scrapers."""
    
    def __init__(self, site_name: str, data_dir: str = "data"):
        """
        Initialize session manager.
        
        Args:
            site_name: Name of the site (e.g., 'betevo88')
            data_dir: Directory to store session data
        """
        self.site_name = site_name
        self.data_dir = data_dir
        self.logger = get_logger(f"session.{site_name}")
        
        # Ensure data directory exists
        os.makedirs(data_dir, exist_ok=True)
        
        # Session file paths
        self.session_file = os.path.join(data_dir, f"{site_name}_session.json")
        self.cookies_file = os.path.join(data_dir, f"{site_name}_cookies.pkl")
    
    def save_session(self, driver: WebDriver) -> bool:
        """
        Save current browser session data.
        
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
            
            self.logger.info(f"Saved session data: {len(session_data['cookies'])} cookies, "
                           f"{len(session_data['local_storage'])} local storage items, "
                           f"{len(session_data['session_storage'])} session storage items")
            return True
            
        except Exception as e:
            self.logger.error(f"Error saving session data: {e}")
            return False
    
    def load_session(self, driver: WebDriver) -> bool:
        """
        Load saved session data into browser.
        
        Args:
            driver: Selenium WebDriver instance
            
        Returns:
            True if load successful, False otherwise
        """
        try:
            if not os.path.exists(self.session_file):
                self.logger.debug(f"Session file {self.session_file} not found")
                return False
            
            with open(self.session_file, 'r') as f:
                session_data = json.load(f)
            
            # Navigate to the site first to set cookies
            site_config = self._get_site_config()
            if site_config:
                driver.get(site_config.base_url)
            else:
                # Fallback to a generic URL
                driver.get("https://example.com")
            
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
            
            self.logger.info(f"Loaded session data from {self.session_file}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error loading session data: {e}")
            return False
    
    def clear_session(self) -> bool:
        """
        Clear saved session data.
        
        Returns:
            True if clear successful, False otherwise
        """
        try:
            files_removed = 0
            
            if os.path.exists(self.session_file):
                os.remove(self.session_file)
                files_removed += 1
            
            if os.path.exists(self.cookies_file):
                os.remove(self.cookies_file)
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
    
    def _get_site_config(self) -> Optional[Any]:
        """Get site configuration for base URL."""
        try:
            from config import config
            return config.get_site_config(self.site_name)
        except ImportError:
            return None 