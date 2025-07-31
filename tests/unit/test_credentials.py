#!/usr/bin/env python3
"""
Test script to verify environment credentials are loaded correctly
"""

import os
from dotenv import load_dotenv

def test_credentials():
    """Test if credentials are loaded correctly"""
    print("Testing credential loading...")
    
    # Load environment variables
    load_dotenv()
    
    # Check BetBanks credentials
    betbanks_user = os.getenv("BETBANKS_USER")
    betbanks_pass = os.getenv("BETBANKS_PASS")
    
    print(f"BETBANKS_USER: {'***' if betbanks_user else 'NOT SET'}")
    print(f"BETBANKS_PASS: {'***' if betbanks_pass else 'NOT SET'}")
    
    # Check BetEvo88 credentials
    betevo88_user = os.getenv("BETEVO88_USER")
    betevo88_pass = os.getenv("BETEVO88_PASS")
    
    print(f"BETEVO88_USER: {'***' if betevo88_user else 'NOT SET'}")
    print(f"BETEVO88_PASS: {'***' if betevo88_pass else 'NOT SET'}")
    
    # Check other environment variables
    headless = os.getenv("HEADLESS")
    print(f"HEADLESS: {headless}")
    
    # Test the config module
    try:
        from config import config
        
        print("\nTesting config module...")
        
        # Get BetBanks config
        betbanks_config = config.get_site_config("betbanks")
        if betbanks_config:
            print(f"BetBanks config found: {betbanks_config.name}")
            print(f"BetBanks enabled: {betbanks_config.enabled}")
        else:
            print("BetBanks config not found")
        
        # Get credentials through config
        username, password = config.get_credentials("betbanks")
        print(f"BetBanks credentials from config: {'***' if username else 'NOT SET'}, {'***' if password else 'NOT SET'}")
        
        # Get enabled sites
        enabled_sites = config.get_enabled_sites()
        print(f"Enabled sites: {list(enabled_sites.keys())}")
        
    except Exception as e:
        print(f"Error testing config module: {e}")
    
    return True

if __name__ == "__main__":
    test_credentials() 