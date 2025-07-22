"""
scraper.py
Handles login and scraping for betevo88.com and betbanks.com.
"""

import requests
from bs4 import BeautifulSoup, Tag
from typing import List, Dict
import time


def login_betevo88(session: requests.Session, username: str, password: str) -> bool:
    """
    Logs into betevo88.com using the provided credentials.
    Returns True if login is successful, False otherwise.
    """
    try:
        login_url = "https://betevo88.com/player-api/identity/CustomerLoginRedir?RedirToHome=1"
        payload = {
            "customerid": username,
            "password": password,
            "submit": "Login"
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Mozilla/5.0 (compatible; bet-scraper/1.0)",
            "Referer": "https://betevo88.com/"
        }
        
        # First get the main page to establish session
        session.get("https://betevo88.com", headers=headers, timeout=10)
        
        # Then attempt login
        resp = session.post(login_url, data=payload, headers=headers, timeout=10, allow_redirects=True)
        
        # Check if login was successful (redirected away from login page)
        return resp.ok and "login" not in resp.url.lower() and "err=" not in resp.url
        
    except Exception as e:
        print(f"[betevo88] Login error: {e}")
        return False


def fetch_betevo88_schedule(session: requests.Session) -> str:
    """
    Fetches the schedule page HTML after login for betevo88.com.
    Returns the HTML content as a string.
    """
    try:
        schedule_url = "https://betevo88.com/v2/#/sports"
        headers = {"User-Agent": "Mozilla/5.0 (compatible; bet-scraper/1.0)"}
        resp = session.get(schedule_url, headers=headers, timeout=10)
        if resp.ok:
            return resp.text
        return ""
    except Exception as e:
        print(f"[betevo88] Schedule fetch error: {e}")
        return ""


def login_betbanks(session: requests.Session, username: str, password: str) -> bool:
    """
    Logs into betbanks.com using the provided credentials.
    Returns True if login is successful, False otherwise.
    """
    try:
        login_url = "https://classic.betbanks.com/login.aspx"
        payload = {
            "account": username,
            "password": password,
            "IdBook": "173,187"
        }
        headers = {
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36",
            "Referer": "https://www.betbanks.com/",
            "Origin": "https://www.betbanks.com"
        }
        
        # Initial GET to get cookies and any required tokens
        resp = session.get("https://www.betbanks.com", headers=headers, timeout=10)
        if not resp.ok:
            return False
            
        # Try to get the login page to extract any hidden fields
        login_page_resp = session.get(login_url, headers=headers, timeout=10)
        if login_page_resp.ok:
            soup = BeautifulSoup(login_page_resp.text, "html.parser")
            
            # Look for common ASP.NET hidden fields
            viewstate = soup.find("input", {"name": "__VIEWSTATE"})
            eventvalidation = soup.find("input", {"name": "__EVENTVALIDATION"})
            
            if isinstance(viewstate, Tag):
                viewstate_value = viewstate.get("value", "")
                if viewstate_value:
                    payload["__VIEWSTATE"] = str(viewstate_value)
            if isinstance(eventvalidation, Tag):
                eventvalidation_value = eventvalidation.get("value", "")
                if eventvalidation_value:
                    payload["__EVENTVALIDATION"] = str(eventvalidation_value)
        
        # Attempt login
        login_resp = session.post(login_url, data=payload, headers=headers, timeout=10, allow_redirects=True)
        
        # Check if login was successful
        return login_resp.ok and "login" not in login_resp.url.lower() and "err=" not in login_resp.url
        
    except Exception as e:
        print(f"[betbanks] Login error: {e}")
        return False


def fetch_betbanks_schedule(session: requests.Session) -> str:
    """
    Fetches the schedule page HTML after login for betbanks.com.
    Returns the HTML content as a string.
    """
    try:
        schedule_url = "https://classic.betbanks.com/wager/CreateSports.aspx?WT=0"
        headers = {"User-Agent": "Mozilla/5.0 (compatible; bet-scraper/1.0)"}
        resp = session.get(schedule_url, headers=headers, timeout=10)
        if resp.ok:
            return resp.text
        return ""
    except Exception as e:
        print(f"[betbanks] Schedule fetch error: {e}")
        return "" 