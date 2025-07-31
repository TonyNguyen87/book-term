#!/usr/bin/env python3
"""
Test script to debug BetBanks login process using the new LoginManager
"""

import os
from dotenv import load_dotenv
from utils.login_manager import LoginManager

def test_login():
    """Test the login process using LoginManager"""
    print("Testing BetBanks login process with LoginManager...")
    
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
        # Create login manager
        login_manager = LoginManager("betbanks", "data")
        
        # Test login functionality
        print("Testing login with LoginManager...")
        success = login_manager.test_login(username, password, headless=True)
        
        if success:
            print("Login successful!")
            
            # Check if session was created
            if login_manager.session_exists():
                age = login_manager.get_session_age()
                print(f"Session created, age: {age} minutes")
            else:
                print("No session was created")
            
            return True
        else:
            print("Login failed!")
            return False
            
    except Exception as e:
        print(f"Error during login: {e}")
        return False

def test_betevo88_login():
    """Test BetEvo88 login process using LoginManager"""
    print("\nTesting BetEvo88 login process with LoginManager...")
    
    username = os.getenv("BETEVO88_USER")
    password = os.getenv("BETEVO88_PASS")
    
    if not username or not password:
        print("BetEvo88 credentials not found!")
        return False
    
    try:
        # Create login manager
        login_manager = LoginManager("betevo88", "data")
        
        # Test login functionality
        print("Testing BetEvo88 login with LoginManager...")
        success = login_manager.test_login(username, password, headless=True)
        
        if success:
            print("BetEvo88 login successful!")
            return True
        else:
            print("BetEvo88 login failed!")
            return False
            
    except Exception as e:
        print(f"Error during BetEvo88 login: {e}")
        return False

if __name__ == "__main__":
    test_login()
    test_betevo88_login() 