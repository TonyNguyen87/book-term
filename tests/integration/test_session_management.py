#!/usr/bin/env python3
"""
Test script for session management using the new LoginManager
"""

import os
from dotenv import load_dotenv
from utils.login_manager import LoginManager

def test_session_management():
    """Test the session management functionality using LoginManager"""
    print("Testing session management with LoginManager...")
    
    # Load environment variables
    load_dotenv()
    
    username = os.getenv("BETBANKS_USER")
    password = os.getenv("BETBANKS_PASS")
    
    print(f"Username: {username}")
    print(f"Password: {'***' if password else 'NOT SET'}")
    
    if not username or not password:
        print("Credentials not found!")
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
    
    # Test 3: Perform fresh login
    print("\nTest 3: Performing fresh login...")
    success = login_manager.test_login(username, password, headless=True)
    if success:
        print("Fresh login successful!")
        
        # Test 4: Check if session was created
        print("\nTest 4: Checking if session was created...")
        if login_manager.session_exists():
            print("Session created successfully!")
        else:
            print("No session was created")
            return False
        
        # Test 5: Check session age
        print("\nTest 5: Checking session age...")
        age = login_manager.get_session_age()
        print(f"Session age: {age} minutes")
        
        # Test 6: Test session persistence by creating new manager
        print("\nTest 6: Testing session persistence...")
        new_login_manager = LoginManager("betbanks", "data")
        if new_login_manager.session_exists():
            new_age = new_login_manager.get_session_age()
            print(f"Session persists, age: {new_age} minutes")
        else:
            print("Session does not persist")
            return False
        
        print("\nAll tests passed!")
        return True
    else:
        print("Fresh login failed!")
        return False

def test_betevo88_session_management():
    """Test BetEvo88 session management using LoginManager"""
    print("\n=== Testing BetEvo88 Session Management ===")
    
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
    
    # Test 3: Perform fresh login
    print("\nTest 3: Performing fresh login...")
    success = login_manager.test_login(username, password, headless=True)
    if success:
        print("Fresh login successful!")
        
        # Test 4: Check if session was created
        print("\nTest 4: Checking if session was created...")
        if login_manager.session_exists():
            print("Session created successfully!")
        else:
            print("No session was created")
            return False
        
        # Test 5: Check session age
        print("\nTest 5: Checking session age...")
        age = login_manager.get_session_age()
        print(f"Session age: {age} minutes")
        
        print("\nBetEvo88 session management tests passed!")
        return True
    else:
        print("Fresh login failed!")
        return False

if __name__ == "__main__":
    test_session_management()
    test_betevo88_session_management() 