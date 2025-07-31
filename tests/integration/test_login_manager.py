#!/usr/bin/env python3
"""
Test script for the new LoginManager functionality.
"""

import os
from dotenv import load_dotenv
from utils.login_manager import LoginManager
from utils.logger import get_logger


def test_login_manager_basic():
    """Test basic LoginManager functionality."""
    print("Testing LoginManager basic functionality...")
    
    # Load environment variables
    load_dotenv()
    
    # Test with BetBanks
    test_betbanks_login_manager()
    
    # Test with BetEvo88
    test_betevo88_login_manager()


def test_betbanks_login_manager():
    """Test LoginManager with BetBanks."""
    print("\n=== Testing BetBanks LoginManager ===")
    
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    if not username or not password:
        print("BetBanks credentials not found!")
        return False
    
    # Create login manager
    login_manager = LoginManager("betbanks", "data")
    
    # Test 1: Check if session exists
    print("\nTest 1: Checking if session exists...")
    if login_manager.session_exists():
        age = login_manager.get_session_age()
        print(f"Session exists, age: {age} minutes")
    else:
        print("No existing session found")
    
    # Test 2: Clear any existing session
    print("\nTest 2: Clearing existing session...")
    login_manager.clear_session()
    print("Session cleared")
    
    # Test 3: Test login functionality
    print("\nTest 3: Testing login functionality...")
    success = login_manager.test_login(username, password, headless=True)
    
    if success:
        print("Login test successful!")
        
        # Test 4: Check if session was created
        print("\nTest 4: Checking if session was created...")
        if login_manager.session_exists():
            age = login_manager.get_session_age()
            print(f"Session created, age: {age} minutes")
        else:
            print("No session was created")
        
        # Test 5: Test session age
        print("\nTest 5: Testing session age...")
        age = login_manager.get_session_age()
        print(f"Session age: {age} minutes")
        
        print("\nBetBanks LoginManager tests passed!")
        return True
    else:
        print("Login test failed!")
        return False


def test_betevo88_login_manager():
    """Test LoginManager with BetEvo88."""
    print("\n=== Testing BetEvo88 LoginManager ===")
    
    username = os.getenv("BETEVO88_USER")
    password = os.getenv("BETEVO88_PASS")
    
    if not username or not password:
        print("BetEvo88 credentials not found!")
        return False
    
    # Create login manager
    login_manager = LoginManager("betevo88", "data")
    
    # Test 1: Check if session exists
    print("\nTest 1: Checking if session exists...")
    if login_manager.session_exists():
        age = login_manager.get_session_age()
        print(f"Session exists, age: {age} minutes")
    else:
        print("No existing session found")
    
    # Test 2: Clear any existing session
    print("\nTest 2: Clearing existing session...")
    login_manager.clear_session()
    print("Session cleared")
    
    # Test 3: Test login functionality
    print("\nTest 3: Testing login functionality...")
    success = login_manager.test_login(username, password, headless=True)
    
    if success:
        print("Login test successful!")
        
        # Test 4: Check if session was created
        print("\nTest 4: Checking if session was created...")
        if login_manager.session_exists():
            age = login_manager.get_session_age()
            print(f"Session created, age: {age} minutes")
        else:
            print("No session was created")
        
        # Test 5: Test session age
        print("\nTest 5: Testing session age...")
        age = login_manager.get_session_age()
        print(f"Session age: {age} minutes")
        
        print("\nBetEvo88 LoginManager tests passed!")
        return True
    else:
        print("Login test failed!")
        return False


def test_login_manager_credentials():
    """Test LoginManager credential handling."""
    print("\n=== Testing LoginManager Credentials ===")
    
    # Test BetBanks credentials
    betbanks_manager = LoginManager("betbanks", "data")
    username, password = betbanks_manager.get_credentials()
    print(f"BetBanks credentials: username={'***' if username else 'NOT SET'}, password={'***' if password else 'NOT SET'}")
    
    # Test BetEvo88 credentials
    betevo88_manager = LoginManager("betevo88", "data")
    username, password = betevo88_manager.get_credentials()
    print(f"BetEvo88 credentials: username={'***' if username else 'NOT SET'}, password={'***' if password else 'NOT SET'}")
    
    # Test site config
    betbanks_config = betbanks_manager.get_site_config()
    if betbanks_config:
        print(f"BetBanks config: {betbanks_config.name}, base_url={betbanks_config.base_url}")
    
    betevo88_config = betevo88_manager.get_site_config()
    if betevo88_config:
        print(f"BetEvo88 config: {betevo88_config.name}, base_url={betevo88_config.base_url}")


def test_login_manager_driver_creation():
    """Test LoginManager driver creation."""
    print("\n=== Testing LoginManager Driver Creation ===")
    
    login_manager = LoginManager("betbanks", "data")
    
    try:
        # Test headless driver creation
        print("Creating headless driver...")
        driver = login_manager.create_driver(headless=True)
        print("Headless driver created successfully")
        driver.quit()
        
        # Test non-headless driver creation (if not in CI)
        if not os.getenv("CI"):
            print("Creating non-headless driver...")
            driver = login_manager.create_driver(headless=False)
            print("Non-headless driver created successfully")
            driver.quit()
        
        print("Driver creation tests passed!")
        return True
        
    except Exception as e:
        print(f"Driver creation test failed: {e}")
        return False


def test_login_manager_scraper_creation():
    """Test LoginManager scraper creation."""
    print("\n=== Testing LoginManager Scraper Creation ===")
    
    login_manager = LoginManager("betbanks", "data")
    
    try:
        # Create driver
        driver = login_manager.create_driver(headless=True)
        
        # Test scraper creation
        print("Creating scraper...")
        scraper = login_manager.create_scraper(driver)
        
        if scraper:
            print(f"Scraper created successfully: {type(scraper).__name__}")
            driver.quit()
            return True
        else:
            print("Failed to create scraper")
            driver.quit()
            return False
            
    except Exception as e:
        print(f"Scraper creation test failed: {e}")
        return False


def test_login_manager_complete_workflow():
    """Test complete LoginManager workflow."""
    print("\n=== Testing Complete LoginManager Workflow ===")
    
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    if not username or not password:
        print("BetBanks credentials not found!")
        return False
    
    # Create login manager
    login_manager = LoginManager("betbanks", "data")
    
    try:
        # Test complete scraping workflow
        print("Testing complete scraping workflow...")
        odds_data = login_manager.scrape_with_login(username, password)
        
        if odds_data:
            print(f"Scraping successful! Extracted {len(odds_data)} records")
            
            # Print sample data
            if odds_data:
                sample = odds_data[0]
                print(f"Sample record: {sample.get('team1', 'N/A')} vs {sample.get('team2', 'N/A')}")
            
            return True
        else:
            print("Scraping failed - no data returned")
            return False
            
    except Exception as e:
        print(f"Complete workflow test failed: {e}")
        return False


if __name__ == "__main__":
    print("Starting LoginManager tests...")
    
    # Run all tests
    test_login_manager_credentials()
    test_login_manager_driver_creation()
    test_login_manager_scraper_creation()
    test_login_manager_basic()
    test_login_manager_complete_workflow()
    
    print("\nAll LoginManager tests completed!") 