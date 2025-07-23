#!/usr/bin/env python3
"""
test_cookie_deduplication.py
Test script to demonstrate cookie deduplication logic for BetBanks.
"""

import sys
import os

# Add project root to Python path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from scrapers.betbanks_scraper import BetBanksScraper
from config import ScraperConfig


def test_cookie_deduplication():
    """Test the cookie deduplication logic."""
    print("Testing Cookie Deduplication Logic")
    print("=" * 50)
    
    # Create a mock scraper instance
    config = ScraperConfig()
    site_config = config.get_site_config("betbanks")
    
    # Create a mock scraper (without driver)
    class MockDriver:
        def __init__(self):
            pass
    
    scraper = BetBanksScraper(site_config, MockDriver())
    
    # Test data with duplicate cookies
    test_cookies = [
        {
            "domain": "classic.betbanks.com",
            "httpOnly": True,
            "name": "ASP.NET_SessionId",
            "path": "/",
            "sameSite": "Lax",
            "secure": True,
            "value": "pxtb1145rvddvc55432xcq45"  # OLD session
        },
        {
            "domain": "classic.betbanks.com",
            "httpOnly": True,
            "name": "ASP.NET_SessionId",
            "path": "/",
            "sameSite": "Lax",
            "secure": True,
            "value": "041a3nrwyvtsg445tms25lfd"  # NEW session
        },
        {
            "domain": "classic.betbanks.com",
            "httpOnly": False,
            "name": "X-Mapping-gfjjhbhf",
            "path": "/",
            "sameSite": "Lax",
            "secure": True,
            "value": "AA06C45773C73FD6EEFF3E0F043EF799"  # OLD
        },
        {
            "domain": "classic.betbanks.com",
            "httpOnly": False,
            "name": "X-Mapping-gfjjhbhf",
            "path": "/",
            "sameSite": "Lax",
            "secure": True,
            "value": "789DBC44793A88899BE62267A8365C5C"  # NEW
        },
        {
            "domain": ".betbanks.com",
            "expiry": 1787796637,
            "httpOnly": False,
            "name": "_ga",
            "path": "/",
            "sameSite": "Lax",
            "secure": True,
            "value": "GA1.1.1084056401.1753235587"
        }
    ]
    
    print(f"Original cookies: {len(test_cookies)}")
    for i, cookie in enumerate(test_cookies):
        print(f"  {i+1}. {cookie['name']}: {cookie['value'][:10]}... (domain: {cookie['domain']})")
    
    print("\n" + "=" * 50)
    
    # Test deduplication
    deduplicated = scraper._deduplicate_cookies(test_cookies)
    print(f"Deduplicated cookies: {len(deduplicated)}")
    for i, cookie in enumerate(deduplicated):
        print(f"  {i+1}. {cookie['name']}: {cookie['value'][:10]}... (domain: {cookie['domain']})")
    
    print("\n" + "=" * 50)
    
    # Debug: Show the selection process
    print("Debug: Cookie selection process")
    for cookie in test_cookies:
        if cookie['name'] == 'ASP.NET_SessionId':
            print(f"  ASP.NET_SessionId: '{cookie['value']}' (length: {len(cookie['value'])})")
        elif cookie['name'] == 'X-Mapping-gfjjhbhf':
            print(f"  X-Mapping: '{cookie['value']}' (length: {len(cookie['value'])})")
    
    print("\n" + "=" * 50)
    
    # Test normalization
    normalized = scraper._normalize_cookie_domains(test_cookies)
    print(f"Normalized cookies: {len(normalized)}")
    for i, cookie in enumerate(normalized):
        print(f"  {i+1}. {cookie['name']}: {cookie['value'][:10]}... (domain: {cookie['domain']}, path: {cookie.get('path', '/')})")
    
    print("\n" + "=" * 50)
    
    # Verify the logic
    asp_session_cookies = [c for c in normalized if c['name'] == 'ASP.NET_SessionId']
    x_mapping_cookies = [c for c in normalized if c['name'] == 'X-Mapping-gfjjhbhf']
    
    print("Verification:")
    print(f"  ASP.NET_SessionId cookies: {len(asp_session_cookies)} (should be 1)")
    if asp_session_cookies:
        print(f"    Selected value: {asp_session_cookies[0]['value'][:10]}...")
        print(f"    Expected: 041a3nrwyvtsg445tms25lfd (NEW session)")
    
    print(f"  X-Mapping cookies: {len(x_mapping_cookies)} (should be 1)")
    if x_mapping_cookies:
        print(f"    Selected value: {x_mapping_cookies[0]['value'][:10]}...")
        print(f"    Expected: 789DBC44793A88899BE62267A8365C5C (NEW mapping)")
    
    print("\n✅ Cookie deduplication test completed!")


if __name__ == "__main__":
    test_cookie_deduplication() 