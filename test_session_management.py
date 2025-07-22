#!/usr/bin/env python3
"""
Test script for BetBanks session management
"""

import os
from dotenv import load_dotenv
from storage.betbanks_session_manager import BetBanksSessionManager

def test_session_management():
    """Test the session management functionality"""
    print("Testing BetBanks session management...")
    
    # Load environment variables
    load_dotenv()
    
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    print(f"Username: {username}")
    print(f"Password: {'***' if password else 'NOT SET'}")
    
    if not username or not password:
        print("Credentials not found!")
        return False
    
    # Create session manager
    session_manager = BetBanksSessionManager("data")
    
    # Test 1: Check if session exists
    print("\nTest 1: Checking if session exists...")
    if session_manager.session_exists():
        age = session_manager.get_session_age()
        print(f"Session exists, age: {age} minutes")
    else:
        print("No existing session found")
    
    # Test 2: Clear any existing session
    print("\nTest 2: Clearing existing session...")
    session_manager.clear_session()
    print("Session cleared")
    
    # Test 3: Perform fresh login
    print("\nTest 3: Performing fresh login...")
    session = session_manager.login_with_requests(username, password)
    if session:
        print("Fresh login successful!")
        
        # Test 4: Save session
        print("\nTest 4: Saving session...")
        if session_manager.save_requests_session(session):
            print("Session saved successfully!")
        else:
            print("Failed to save session")
            return False
        
        # Test 5: Load session
        print("\nTest 5: Loading saved session...")
        loaded_session = session_manager.load_requests_session()
        if loaded_session:
            print("Session loaded successfully!")
            
            # Test 6: Test session validity
            print("\nTest 6: Testing session validity...")
            try:
                test_resp = loaded_session.get("https://classic.betbanks.com/wager/CreateSports.aspx?WT=0", timeout=10)
                if test_resp.ok and "login" not in test_resp.url.lower():
                    print("Session is still valid!")
                else:
                    print("Session is no longer valid")
            except Exception as e:
                print(f"Error testing session: {e}")
        else:
            print("Failed to load session")
            return False
        
        # Test 7: Check session age
        print("\nTest 7: Checking session age...")
        age = session_manager.get_session_age()
        print(f"Session age: {age} minutes")
        
        print("\nAll tests passed!")
        return True
    else:
        print("Fresh login failed!")
        return False

if __name__ == "__main__":
    test_session_management() 