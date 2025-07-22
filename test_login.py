#!/usr/bin/env python3
"""
Test script to debug BetBanks login process
"""

import requests
from bs4 import BeautifulSoup, Tag
import os
from dotenv import load_dotenv

def test_login():
    """Test the login process step by step"""
    print("Testing BetBanks login process...")
    
    # Load environment variables
    load_dotenv()
    
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    print(f"Username: {username}")
    print(f"Password: {'***' if password else 'NOT SET'}")
    
    if not username or not password:
        print("Credentials not found!")
        return False
    
    try:
        # Create a session for requests
        session = requests.Session()
        
        # Set up headers
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            "Referer": "https://www.betbanks.com/",
            "Origin": "https://www.betbanks.com"
        }
        
        # Initial GET to get cookies and any required tokens
        print("Step 1: Accessing betbanks.com...")
        resp = session.get("https://www.betbanks.com", headers=headers, timeout=10)
        print(f"Status: {resp.status_code}")
        print(f"URL: {resp.url}")
        
        if not resp.ok:
            print("Failed to access betbanks.com")
            return False
        
        # Get the login page to extract any hidden fields
        print("\nStep 2: Accessing login page...")
        login_url = "https://classic.betbanks.com/login.aspx"
        login_page_resp = session.get(login_url, headers=headers, timeout=10)
        print(f"Status: {login_page_resp.status_code}")
        print(f"URL: {login_page_resp.url}")
        
        if not login_page_resp.ok:
            print("Failed to access login page")
            return False
        
        # Parse the login page to extract hidden fields
        print("\nStep 3: Parsing login page...")
        soup = BeautifulSoup(login_page_resp.text, "html.parser")
        
        # Look for form elements
        form = soup.find("form")
        if form:
            print(f"Form action: {form.get('action', 'N/A')}")
            print(f"Form method: {form.get('method', 'N/A')}")
        
        # Prepare login payload
        payload = {
            "account": username,
            "password": password,
            "IdBook": "173,187"
        }
        
        # Look for common ASP.NET hidden fields
        viewstate = soup.find("input", {"name": "__VIEWSTATE"})
        eventvalidation = soup.find("input", {"name": "__EVENTVALIDATION"})
        
        if isinstance(viewstate, Tag):
            viewstate_value = viewstate.get("value", "")
            if viewstate_value:
                payload["__VIEWSTATE"] = str(viewstate_value)
                print("Found __VIEWSTATE field")
        
        if isinstance(eventvalidation, Tag):
            eventvalidation_value = eventvalidation.get("value", "")
            if eventvalidation_value:
                payload["__EVENTVALIDATION"] = str(eventvalidation_value)
                print("Found __EVENTVALIDATION field")
        
        print(f"Login payload keys: {list(payload.keys())}")
        
        # Attempt login
        print("\nStep 4: Attempting login...")
        login_resp = session.post(login_url, data=payload, headers=headers, timeout=10, allow_redirects=True)
        print(f"Status: {login_resp.status_code}")
        print(f"URL: {login_resp.url}")
        print(f"Response headers: {dict(login_resp.headers)}")
        
        # Check if login was successful
        if login_resp.ok and "login" not in login_resp.url.lower() and "err=" not in login_resp.url:
            print("Login successful!")
            return True
        else:
            print("Login failed!")
            print(f"Response content (first 500 chars): {login_resp.text[:500]}...")
            return False
            
    except Exception as e:
        print(f"Error during login: {e}")
        return False

if __name__ == "__main__":
    test_login() 