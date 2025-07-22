"""
scrapers package for site-specific scraper implementations.
"""

from .betevo88_scraper import BetEvo88Scraper
from .betbanks_scraper import BetBanksScraper

__all__ = ['BetEvo88Scraper', 'BetBanksScraper'] 