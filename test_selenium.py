#!/usr/bin/env python3
"""
Simple test script to verify Selenium setup
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time

def test_selenium():
    """Test basic Selenium functionality"""
    print("Testing Selenium setup...")
    
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    
    try:
        print("Creating Chrome driver...")
        driver = webdriver.Chrome(options=chrome_options)
        
        print("Navigating to Google...")
        driver.get("https://www.google.com")
        time.sleep(2)
        
        print(f"Current URL: {driver.current_url}")
        print(f"Page title: {driver.title}")
        
        print("Test successful!")
        driver.quit()
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False

if __name__ == "__main__":
    test_selenium() 