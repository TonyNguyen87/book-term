#!/usr/bin/env python3
"""
Example script demonstrating how to use the new LoginManager.
"""

import os
from dotenv import load_dotenv
from utils.login_manager import LoginManager
from utils.logger import get_logger


def example_basic_usage():
    """Example of basic LoginManager usage."""
    print("=== Basic LoginManager Usage Example ===")
    
    # Load environment variables
    load_dotenv()
    
    # Create a login manager for a specific site
    login_manager = LoginManager("betbanks", "data")
    
    # Get credentials
    username, password = login_manager.get_credentials()
    if not username or not password:
        print("Credentials not found!")
        return
    
    print(f"Using credentials for: {username}")
    
    # Test login
    success = login_manager.test_login(username, password, headless=True)
    if success:
        print("Login successful!")
    else:
        print("Login failed!")


def example_session_management():
    """Example of session management usage."""
    print("\n=== Session Management Example ===")
    
    login_manager = LoginManager("betbanks", "data")
    
    # Check if session exists
    if login_manager.session_exists():
        age = login_manager.get_session_age()
        print(f"Existing session found, age: {age} minutes")
        
        # Clear session
        login_manager.clear_session()
        print("Session cleared")
    else:
        print("No existing session found")
    
    # Perform login to create new session
    username, password = login_manager.get_credentials()
    if username and password:
        success = login_manager.test_login(username, password, headless=True)
        if success:
            print("New session created!")
            
            # Check session age
            age = login_manager.get_session_age()
            print(f"New session age: {age} minutes")


def example_complete_scraping():
    """Example of complete scraping workflow."""
    print("\n=== Complete Scraping Workflow Example ===")
    
    login_manager = LoginManager("betbanks", "data")
    
    username, password = login_manager.get_credentials()
    if not username or not password:
        print("Credentials not found!")
        return
    
    # Perform complete scraping with login and session management
    print("Starting complete scraping workflow...")
    odds_data = login_manager.scrape_with_login(username, password)
    
    if odds_data:
        print(f"Scraping successful! Extracted {len(odds_data)} records")
        
        # Print first few records
        for i, record in enumerate(odds_data[:3]):
            print(f"Record {i+1}: {record.get('team1', 'N/A')} vs {record.get('team2', 'N/A')}")
    else:
        print("Scraping failed - no data returned")


def example_custom_driver_creation():
    """Example of custom driver creation."""
    print("\n=== Custom Driver Creation Example ===")
    
    login_manager = LoginManager("betbanks", "data")
    
    # Create driver with custom settings
    driver = login_manager.create_driver(headless=False)  # Non-headless for debugging
    
    try:
        # Use the driver for custom operations
        driver.get("https://www.google.com")
        print("Driver created and navigated successfully")
        
        # Create scraper with the driver
        scraper = login_manager.create_scraper(driver)
        if scraper:
            print(f"Scraper created: {type(scraper).__name__}")
        
    finally:
        driver.quit()
        print("Driver closed")


def example_multiple_sites():
    """Example of managing multiple sites."""
    print("\n=== Multiple Sites Example ===")
    
    sites = ["betbanks", "betevo88"]
    
    for site in sites:
        print(f"\n--- Testing {site} ---")
        
        login_manager = LoginManager(site, "data")
        
        # Get site configuration
        config = login_manager.get_site_config()
        if config:
            print(f"Site: {config.name}")
            print(f"Base URL: {config.base_url}")
        
        # Check if session exists
        if login_manager.session_exists():
            age = login_manager.get_session_age()
            print(f"Session exists, age: {age} minutes")
        else:
            print("No session exists")
        
        # Test login if credentials are available
        username, password = login_manager.get_credentials()
        if username and password:
            success = login_manager.test_login(username, password, headless=True)
            print(f"Login test: {'Success' if success else 'Failed'}")
        else:
            print("No credentials available")


def example_error_handling():
    """Example of error handling with LoginManager."""
    print("\n=== Error Handling Example ===")
    
    try:
        # Try to create login manager for non-existent site
        login_manager = LoginManager("nonexistent_site", "data")
        
        # This should fail gracefully
        config = login_manager.get_site_config()
        if not config:
            print("Correctly handled non-existent site configuration")
        
        # Try to get credentials for non-existent site
        username, password = login_manager.get_credentials()
        if not username and not password:
            print("Correctly handled missing credentials")
        
    except Exception as e:
        print(f"Error handled: {e}")


if __name__ == "__main__":
    print("LoginManager Usage Examples")
    print("=" * 50)
    
    # Run examples
    example_basic_usage()
    example_session_management()
    example_complete_scraping()
    example_custom_driver_creation()
    example_multiple_sites()
    example_error_handling()
    
    print("\n" + "=" * 50)
    print("All examples completed!") 