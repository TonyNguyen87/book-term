"""
config.py
Configuration settings for the betting odds scraper.
"""

import os
from typing import Dict, Any
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class SiteConfig:
    """Configuration for a single betting site."""
    name: str
    base_url: str
    login_url: str
    odds_url: str
    username_env: str
    password_env: str
    selectors: Dict[str, str]
    wait_time: int = 10
    retry_attempts: int = 3
    enabled: bool = True


class ScraperConfig:
    """Main configuration class for the scraper."""
    
    def __init__(self):
        self.sites = self._load_site_configs()
        self.output_dir = os.getenv("OUTPUT_DIR", "data")
        self.log_level = os.getenv("LOG_LEVEL", "INFO")
        self.headless = os.getenv("HEADLESS", "false").lower() == "true"
        self.user_agent = os.getenv("USER_AGENT", "Mozilla/5.0 (compatible; bet-scraper/1.0)")
        
    def _load_site_configs(self) -> Dict[str, SiteConfig]:
        """Load configuration for all supported sites."""
        return {
            "betevo88": SiteConfig(
                name="betevo88",
                base_url="https://betevo88.com",
                login_url="https://betevo88.com",
                odds_url="https://betevo88.com/v2/#/sports",
                username_env="BETEVO88_USER",
                password_env="BETEVO88_PASS",
                selectors={
                    "username_field": "input[name='customerid'], input[name='username'], input[name='email']",
                    "password_field": "input[name='password']",
                    "login_button": "button[type='submit'], input[type='submit']",
                    "nfl_checkbox": "#SUB_Football_NFL - Week 1_0",
                    "continue_button": "#btn-continue, button:contains('CONTINUE')",
                    "game_row": ".game-row",
                    "game_time": ".game-row",  # Updated: game-time info is now in game-row elements
                    "team_row": ".team-row",
                    "team_name": ".team-info div",
                    "spread_cell": ".spread-cell .button-mobile",
                    "moneyline_cell": ".moneyline-cell",
                    "total_cell": ".total-cell .button-mobile",
                    "date_folder": ".folder-label"
                },
                wait_time=10,
                retry_attempts=3,
                enabled=bool(os.getenv("BETEVO88_USER") and os.getenv("BETEVO88_PASS"))
            ),
            
            "betbanks": SiteConfig(
                name="betbanks",
                base_url="https://www.betbanks.com",
                login_url="https://classic.betbanks.com/login.aspx",
                odds_url="https://classic.betbanks.com/wager/CreateSports.aspx?WT=0",
                username_env="BETBANKS_USER",
                password_env="BETBANKS_PASS",
                selectors={
                    "username_field": "input[name='account']",
                    "password_field": "input[name='password']",
                    "idbook_field": "input[name='IdBook']",
                    "login_button": "input[type='submit'], button[type='submit']",
                    "nfl_checkbox": "input[type='checkbox'][id='11'][name='lg_1']",
                    "continue_button": "input[type='submit'][name='ctl00$WagerContent$btn_Continue']",
                    "nfl_link": "a:contains('NFL'), a:contains('Football')",
                    "game_container": "tr, .game-row, .event-row"
                },
                wait_time=10,
                retry_attempts=3,
                enabled=bool(os.getenv("BETBANKS_USER") and os.getenv("BETBANKS_PASS"))
            )
        }
    
    def get_site_config(self, site_name: str) -> SiteConfig | None:
        """Get configuration for a specific site."""
        return self.sites.get(site_name)
    
    def get_enabled_sites(self) -> Dict[str, SiteConfig]:
        """Get all enabled site configurations."""
        return {name: config for name, config in self.sites.items() if config.enabled}
    
    def get_credentials(self, site_name: str) -> tuple:
        """Get credentials for a specific site."""
        config = self.get_site_config(site_name)
        if not config:
            return None, None
        
        username = os.getenv(config.username_env)
        password = os.getenv(config.password_env)
        return username, password


# Global configuration instance
config = ScraperConfig() 