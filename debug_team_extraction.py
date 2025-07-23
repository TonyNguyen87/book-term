"""
debug_team_extraction.py
Debug script to test team extraction from BetBanks HTML
"""

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from bs4 import BeautifulSoup

def setup_driver():
    """Set up Chrome driver with headless options"""
    chrome_options = Options()
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--headless")
    chrome_options.add_argument("--window-size=1920,1080")
    chrome_options.add_argument("--user-agent=Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36")
    
    driver = webdriver.Chrome(options=chrome_options)
    return driver

def test_team_extraction():
    """Test team extraction from the saved HTML"""
    print("=== TESTING TEAM EXTRACTION ===")
    
    # Read the saved HTML file
    with open('betbanks_odds_page.html', 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Look for team elements
    team_selectors = [
        "span.visit-team", "span.home-team", 
        "span[data-search='true']", ".team-name"
    ]
    
    for selector in team_selectors:
        print(f"\n--- Testing selector: {selector} ---")
        elements = soup.select(selector)
        print(f"Found {len(elements)} elements")
        
        for i, element in enumerate(elements[:5]):  # First 5
            team_text = element.get_text(strip=True)
            print(f"  {i+1}: '{team_text}'")
    
    # Also test with Selenium-style selectors
    print("\n=== TESTING WITH SELENIUM-STYLE SELECTORS ===")
    
    driver = setup_driver()
    try:
        # Load the HTML file
        driver.get("file://" + __import__('os').path.abspath('betbanks_odds_page.html'))
        
        # Test team extraction
        team_selectors = [
            "span.visit-team", "span.home-team", 
            "span[data-search='true']", ".team-name"
        ]
        
        for selector in team_selectors:
            print(f"\n--- Testing selector: {selector} ---")
            elements = driver.find_elements(By.CSS_SELECTOR, selector)
            print(f"Found {len(elements)} elements")
            
            for i, element in enumerate(elements[:5]):  # First 5
                team_text = element.text.strip()
                print(f"  {i+1}: '{team_text}'")
        
        # Test row extraction
        print("\n=== TESTING ROW EXTRACTION ===")
        rows = driver.find_elements(By.TAG_NAME, "tr")
        print(f"Found {len(rows)} table rows")
        
        for i, row in enumerate(rows[:10]):  # First 10 rows
            try:
                teams = []
                team_elements = row.find_elements(By.CSS_SELECTOR, "span[data-search='true']")
                for element in team_elements:
                    team_text = element.text.strip()
                    if team_text:
                        teams.append(team_text)
                
                if teams:
                    print(f"Row {i+1}: Found teams: {teams}")
            except Exception as e:
                print(f"Row {i+1}: Error - {e}")
                
    finally:
        driver.quit()

if __name__ == "__main__":
    test_team_extraction() 