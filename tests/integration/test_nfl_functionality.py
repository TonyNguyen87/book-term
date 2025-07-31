#!/usr/bin/env python3
"""
Test script for NFL checkbox and Continue button functionality
Assumes we're already logged in and on the CreateSports page
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import requests
from bs4 import BeautifulSoup, Tag
import os
from dotenv import load_dotenv

def login_with_requests():
    """Login using requests and return session cookies"""
    print("Logging in with requests...")
    
    load_dotenv()
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    session = requests.Session()
    headers = {
        "Content-Type": "application/x-www-form-urlencoded",
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
        "Referer": "https://www.betbanks.com/",
        "Origin": "https://www.betbanks.com"
    }
    
    # Get login page
    login_url = "https://classic.betbanks.com/login.aspx"
    login_page_resp = session.get(login_url, headers=headers, timeout=10)
    soup = BeautifulSoup(login_page_resp.text, "html.parser")
    
    # Prepare login payload
    payload = {
        "account": username,
        "password": password,
        "IdBook": "173,187"
    }
    
    # Add hidden fields
    viewstate = soup.find("input", {"name": "__VIEWSTATE"})
    if isinstance(viewstate, Tag):
        viewstate_value = viewstate.get("value", "")
        if viewstate_value:
            payload["__VIEWSTATE"] = str(viewstate_value)
    
    # Login
    login_resp = session.post(login_url, data=payload, headers=headers, timeout=10, allow_redirects=True)
    
    if login_resp.ok and "createsports" in login_resp.url.lower():
        print("Login successful!")
        return session.cookies
    else:
        print("Login failed!")
        return None

def test_nfl_functionality():
    """Test NFL checkbox and Continue button functionality"""
    print("Testing NFL checkbox and Continue button functionality...")
    
    # First login with requests
    cookies = login_with_requests()
    if not cookies:
        print("Failed to login, cannot proceed")
        return False
    
    # Create Chrome driver
    chrome_options = Options()
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    
    try:
        print("Creating Chrome driver...")
        driver = webdriver.Chrome(options=chrome_options)
        
        # Add cookies to driver
        print("Adding cookies to driver...")
        driver.get("https://classic.betbanks.com")
        for cookie in cookies:
            try:
                driver.add_cookie({
                    'name': cookie.name,
                    'value': cookie.value,
                    'domain': cookie.domain,
                    'path': cookie.path
                })
            except Exception as e:
                print(f"Could not add cookie {cookie.name}: {e}")
        
        # Navigate to CreateSports page
        print("Navigating to CreateSports page...")
        driver.get("https://classic.betbanks.com/wager/CreateSports.aspx?WT=0")
        time.sleep(5)
        
        print(f"Current URL: {driver.current_url}")
        
        # Look for the NFL checkbox
        print("Looking for NFL checkbox...")
        nfl_checkbox = None
        
        # Try different selectors for the NFL checkbox
        selectors = [
            "input[type='checkbox'][id='11'][name='lg_1']",
            "input[type='checkbox'][data-createsport='true']",
            "input[type='checkbox'][value='1']"
        ]
        
        for selector in selectors:
            try:
                nfl_checkbox = driver.find_element(By.CSS_SELECTOR, selector)
                print(f"Found NFL checkbox with selector: {selector}")
                break
            except:
                continue
        
        if nfl_checkbox:
            print("NFL checkbox found!")
            
            # Check if it's already selected
            if not nfl_checkbox.is_selected():
                print("Selecting NFL checkbox...")
                nfl_checkbox.click()
                time.sleep(2)
            else:
                print("NFL checkbox already selected")
            
            # Look for the Continue button
            print("Looking for Continue button...")
            continue_button = None
            
            continue_selectors = [
                "input[type='submit'][name='ctl00$WagerContent$btn_Continue']",
                "input[type='submit'][id='ctl00_WagerContent_btn_Continue']",
                "input[type='submit'][value='Continue']"
            ]
            
            for selector in continue_selectors:
                try:
                    continue_button = driver.find_element(By.CSS_SELECTOR, selector)
                    print(f"Found Continue button with selector: {selector}")
                    break
                except:
                    continue
            
            if continue_button:
                print("Continue button found!")
                
                # Check if button is enabled
                if not continue_button.get_attribute("disabled"):
                    print("Continue button is enabled, clicking it...")
                    continue_button.click()
                    time.sleep(5)
                    print(f"After clicking Continue, URL: {driver.current_url}")
                else:
                    print("Continue button is disabled")
                    
                    # Wait for it to become enabled
                    print("Waiting for Continue button to become enabled...")
                    max_wait = 10
                    wait_count = 0
                    while wait_count < max_wait:
                        if not continue_button.get_attribute("disabled"):
                            print("Continue button is now enabled, clicking it...")
                            continue_button.click()
                            time.sleep(5)
                            print(f"After clicking Continue, URL: {driver.current_url}")
                            break
                        else:
                            print(f"Continue button still disabled, waiting... ({wait_count + 1}/{max_wait})")
                            time.sleep(1)
                            wait_count += 1
                    
                    if wait_count >= max_wait:
                        print("Continue button remained disabled after waiting")
            else:
                print("Could not find Continue button")
        else:
            print("Could not find NFL checkbox")
        
        # Take a screenshot for debugging
        try:
            driver.save_screenshot("nfl_functionality_test.png")
            print("Saved test screenshot")
        except Exception as e:
            print(f"Could not save screenshot: {e}")
        
        print("Test completed!")
        driver.quit()
        return True
        
    except Exception as e:
        print(f"Test failed: {e}")
        return False

if __name__ == "__main__":
    test_nfl_functionality() 