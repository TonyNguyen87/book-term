"""
main.py
Entry point for running the NFL odds scraper.
"""

import os
import json
import pickle
from dotenv import load_dotenv
from scraper import login_betevo88, login_betbanks
from csv_store import upsert_odds_csv
from datetime import datetime


def save_cookies(driver, filename="cookies.pkl"):
    """
    Save cookies from the current browser session to a file.
    """
    try:
        cookies = driver.get_cookies()
        with open(filename, 'wb') as f:
            pickle.dump(cookies, f)
        print(f"[betevo88] Saved {len(cookies)} cookies to {filename}")
        return True
    except Exception as e:
        print(f"[betevo88] Error saving cookies: {e}")
        return False


def load_cookies(driver, filename="cookies.pkl"):
    """
    Load cookies from file and add them to the current browser session.
    """
    try:
        if not os.path.exists(filename):
            print(f"[betevo88] Cookie file {filename} not found")
            return False
        
        with open(filename, 'rb') as f:
            cookies = pickle.load(f)
        
        # First navigate to the domain to set cookies
        driver.get("https://betevo88.com")
        
        # Add cookies to the session
        for cookie in cookies:
            try:
                driver.add_cookie(cookie)
            except Exception as e:
                print(f"[betevo88] Error adding cookie {cookie.get('name', 'unknown')}: {e}")
                continue
        
        print(f"[betevo88] Loaded {len(cookies)} cookies from {filename}")
        return True
    except Exception as e:
        print(f"[betevo88] Error loading cookies: {e}")
        return False


def save_session_data(driver, filename="session_data.json"):
    """
    Save session data including cookies, local storage, and session storage.
    """
    try:
        session_data = {
            'cookies': driver.get_cookies(),
            'local_storage': driver.execute_script("return Object.assign({}, window.localStorage);"),
            'session_storage': driver.execute_script("return Object.assign({}, window.sessionStorage);"),
            'timestamp': datetime.now().isoformat()
        }
        
        with open(filename, 'w') as f:
            json.dump(session_data, f, indent=2)
        
        print(f"[betevo88] Saved session data to {filename}")
        print(f"[betevo88] Cookies: {len(session_data['cookies'])}")
        print(f"[betevo88] Local storage items: {len(session_data['local_storage'])}")
        print(f"[betevo88] Session storage items: {len(session_data['session_storage'])}")
        return True
    except Exception as e:
        print(f"[betevo88] Error saving session data: {e}")
        return False


def load_session_data(driver, filename="session_data.json"):
    """
    Load session data and restore it to the browser.
    """
    try:
        if not os.path.exists(filename):
            print(f"[betevo88] Session data file {filename} not found")
            return False
        
        with open(filename, 'r') as f:
            session_data = json.load(f)
        
        # First navigate to the domain to set cookies
        driver.get("https://betevo88.com")
        
        # Restore cookies
        for cookie in session_data.get('cookies', []):
            try:
                driver.add_cookie(cookie)
            except Exception as e:
                print(f"[betevo88] Error adding cookie {cookie.get('name', 'unknown')}: {e}")
                continue
        
        # Restore local storage
        for key, value in session_data.get('local_storage', {}).items():
            try:
                driver.execute_script(f"window.localStorage.setItem('{key}', '{value}');")
            except Exception as e:
                print(f"[betevo88] Error setting local storage {key}: {e}")
                continue
        
        # Restore session storage
        for key, value in session_data.get('session_storage', {}).items():
            try:
                driver.execute_script(f"window.sessionStorage.setItem('{key}', '{value}');")
            except Exception as e:
                print(f"[betevo88] Error setting session storage {key}: {e}")
                continue
        
        print(f"[betevo88] Loaded session data from {filename}")
        return True
    except Exception as e:
        print(f"[betevo88] Error loading session data: {e}")
        return False


def check_authentication(driver):
    """
    Check if the current session is still authenticated.
    """
    try:
        # Navigate to a page that requires authentication
        driver.get("https://betevo88.com/v2/#/sports")
        
        # Wait a moment for the page to load
        import time
        time.sleep(3)
        
        # Check if we're still logged in by looking for account info or logout button
        try:
            # Look for account ID or balance info that indicates we're logged in
            from selenium.webdriver.common.by import By
            account_elements = driver.find_elements(By.XPATH, "//div[contains(text(), 'WC777') or contains(text(), 'ACCOUNT ID') or contains(text(), 'BALANCE')]")
            if account_elements:
                print("[betevo88] Authentication check passed - found account info")
                return True
        except:
            pass
        
        # Check for logout button
        try:
            logout_elements = driver.find_elements(By.XPATH, "//button[contains(@class, 'logout') or contains(@class, 'sign-out')]")
            if logout_elements:
                print("[betevo88] Authentication check passed - found logout button")
                return True
        except:
            pass
        
        # Check if we're redirected to login page
        if "login" in driver.current_url.lower():
            print("[betevo88] Authentication check failed - redirected to login page")
            return False
        
        # Check if we can access the sports page (should be accessible when logged in)
        if "sports" in driver.current_url.lower():
            print("[betevo88] Authentication check passed - accessed sports page")
            return True
        
        print("[betevo88] Authentication status unclear, proceeding with login")
        return False
        
    except Exception as e:
        print(f"[betevo88] Error checking authentication: {e}")
        return False


def scrape_betevo88_odds(driver):
    """
    Scrape NFL odds from betevo88.com after successful login.
    Returns a list of dictionaries with odds data.
    """
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        import time
        
        odds_data = []
        
        # Navigate to NFL - Week 1 section
        print("[betevo88] Navigating to NFL - Week 1...")
        
        wait = WebDriverWait(driver, 10)
        
        # Step 1: Click on NFL - Week 1 checkbox (input type="checkbox" class="form-check-input checkbox-lg" id="SUB_Football_NFL - Week 1_0")
        print("[betevo88] Looking for NFL - Week 1 checkbox...")
        
        # Wait a bit for page to fully load
        time.sleep(5)
        
        # Flag to track if NFL checkbox was clicked successfully
        nfl_checkbox_clicked = False
        
        # Check for iframes first
        iframes = driver.find_elements(By.TAG_NAME, "iframe")
        if iframes:
            print(f"[betevo88] Found {len(iframes)} iframes, checking for checkbox...")
            for i, iframe in enumerate(iframes):
                try:
                    driver.switch_to.frame(iframe)
                    print(f"[betevo88] Switched to iframe {i}")
                    
                    # Look for checkbox in this iframe
                    try:
                        nfl_week1_checkbox = wait.until(EC.element_to_be_clickable((By.ID, "SUB_Football_NFL - Week 1_0")))
                        nfl_week1_checkbox.click()
                        print("[betevo88] Clicked on NFL - Week 1 checkbox in iframe")
                        driver.switch_to.default_content()
                        time.sleep(3)
                        break
                    except:
                        driver.switch_to.default_content()
                        continue
                except:
                    driver.switch_to.default_content()
                    continue
        else:
            print("[betevo88] No iframes found, looking in main page...")
        
        # Try in main page if not found in iframes
        try:
            # First try to find the checkbox by ID
            nfl_week1_checkbox = wait.until(EC.element_to_be_clickable((By.ID, "SUB_Football_NFL - Week 1_0")))
            nfl_week1_checkbox.click()
            print("[betevo88] Clicked on NFL - Week 1 checkbox")
            time.sleep(3)  # Wait for page to load
        except Exception as e:
            print(f"[betevo88] Could not find NFL - Week 1 checkbox by ID: {e}")
            
            # Debug: Print page source to see what's available
            print(f"[betevo88] Current page title: {driver.title}")
            print(f"[betevo88] Current URL: {driver.current_url}")
            
            # Debug: Look for any checkbox elements
            try:
                checkboxes = driver.find_elements(By.XPATH, "//input[@type='checkbox']")
                print(f"[betevo88] Found {len(checkboxes)} checkbox elements")
                
                # Look for NFL checkboxes specifically
                nfl_checkboxes = []
                for i, checkbox in enumerate(checkboxes):
                    checkbox_id = checkbox.get_attribute("id")
                    checkbox_class = checkbox.get_attribute("class")
                    if "NFL" in checkbox_id or "Football" in checkbox_id:
                        nfl_checkboxes.append((i+1, checkbox_id, checkbox_class))
                        print(f"[betevo88] NFL Checkbox {i+1}: id='{checkbox_id}', class='{checkbox_class}'")
                
                if nfl_checkboxes:
                    # Click the first NFL checkbox found (NFL - Week 1)
                    try:
                        first_nfl_checkbox = checkboxes[nfl_checkboxes[0][0] - 1]
                        
                        # Scroll to the element to make it visible
                        driver.execute_script("arguments[0].scrollIntoView(true);", first_nfl_checkbox)
                        time.sleep(2)
                        
                        # Click using JavaScript to avoid interactability issues
                        driver.execute_script("arguments[0].click();", first_nfl_checkbox)
                        print(f"[betevo88] Clicked on NFL checkbox: {nfl_checkboxes[0][1]}")
                        time.sleep(3)
                        
                        # Set flag to continue to next step
                        nfl_checkbox_clicked = True
                        
                    except Exception as click_error:
                        print(f"[betevo88] Error clicking NFL checkbox: {click_error}")
                        nfl_checkbox_clicked = False
                else:
                    # Show first 10 checkboxes to see the pattern
                    for i, checkbox in enumerate(checkboxes[:10]):
                        checkbox_id = checkbox.get_attribute("id")
                        checkbox_class = checkbox.get_attribute("class")
                        print(f"[betevo88] Checkbox {i+1}: id='{checkbox_id}', class='{checkbox_class}'")
                    nfl_checkbox_clicked = False
                        
            except Exception as e:
                print(f"[betevo88] Error finding checkboxes: {e}")
                nfl_checkbox_clicked = False
            
            # Try alternative selectors (only if checkbox wasn't clicked in the debug section)
            if not nfl_checkbox_clicked:
                nfl_selectors = [
                    "//input[@type='checkbox' and contains(@id, 'NFL')]",
                    "//input[@type='checkbox' and contains(@id, 'Football')]",
                    "//input[@class='form-check-input checkbox-lg']",
                    "//input[contains(@id, 'SUB_Football')]",
                    "//input[@type='checkbox' and contains(@id, 'Week 1')]"
                ]
                
                nfl_found = False
                for selector in nfl_selectors:
                    try:
                        nfl_element = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                        nfl_element.click()
                        print(f"[betevo88] Found NFL - Week 1 checkbox with selector: {selector}")
                        nfl_found = True
                        nfl_checkbox_clicked = True
                        time.sleep(3)
                        break
                    except:
                        continue
                
                if not nfl_found:
                    print("[betevo88] Could not find NFL - Week 1 checkbox")
                    return []
        
        # Only continue if NFL checkbox was clicked successfully
        if not nfl_checkbox_clicked:
            print("[betevo88] NFL checkbox was not clicked successfully, stopping")
            return []
        
        # Step 2: Click Continue button (id="btn-continue")
        print("[betevo88] Looking for Continue button...")
        
        # Wait a bit more for the page to update after checkbox click
        time.sleep(3)
        
        # Debug: Look for any buttons on the page
        try:
            buttons = driver.find_elements(By.TAG_NAME, "button")
            print(f"[betevo88] Found {len(buttons)} buttons on the page")
            for i, button in enumerate(buttons[:10]):  # Show first 10
                button_text = button.text.strip()
                button_id = button.get_attribute("id")
                button_class = button.get_attribute("class")
                print(f"[betevo88] Button {i+1}: text='{button_text}', id='{button_id}', class='{button_class}'")
        except Exception as e:
            print(f"[betevo88] Error finding buttons: {e}")
        
        try:
            # First try to find the Continue button by text content
            continue_button = wait.until(EC.element_to_be_clickable((By.XPATH, "//button[text()='CONTINUE']")))
            continue_button.click()
            print("[betevo88] Clicked Continue button")
            time.sleep(5)  # Wait for schedule page to load
        except Exception as e:
            print(f"[betevo88] Could not find Continue button by text: {e}")
            # Try alternative selectors for continue button
            continue_selectors = [
                "//button[contains(text(), 'Continue')]",
                "//button[contains(text(), 'CONTINUE')]",
                "//button[@class='btn btn-actions']",
                "//a[contains(text(), 'Continue')]",
                "//input[@value='Continue']",
                "//button[contains(@class, 'continue')]",
                "//button[contains(text(), 'Submit')]",
                "//button[contains(text(), 'Next')]",
                "//button[contains(text(), 'Proceed')]"
            ]
            
            continue_found = False
            for selector in continue_selectors:
                try:
                    continue_element = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                    continue_element.click()
                    print(f"[betevo88] Found Continue button with selector: {selector}")
                    continue_found = True
                    time.sleep(5)
                    break
                except:
                    continue
            
            if not continue_found:
                print("[betevo88] Could not find Continue button, trying to scrape current page...")
        
        # Step 3: Scrape the schedule screen
        print("[betevo88] Scraping schedule screen...")
        
        # Debug: Print current page info
        print(f"[betevo88] Current URL: {driver.current_url}")
        print(f"[betevo88] Current page title: {driver.title}")
        
        # Debug: Look for any elements that might contain game data
        try:
            # Look for any divs that might contain game information
            all_divs = driver.find_elements(By.TAG_NAME, "div")
            print(f"[betevo88] Found {len(all_divs)} div elements on the page")
            
            # Look for elements containing team names or game info
            team_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'Cowboys') or contains(text(), 'Eagles') or contains(text(), 'Chiefs') or contains(text(), 'Chargers')]")
            print(f"[betevo88] Found {len(team_elements)} elements containing team names")
            
            # Look for elements with time information
            time_elements = driver.find_elements(By.XPATH, "//*[contains(text(), 'ET') or contains(text(), 'PM') or contains(text(), 'AM')]")
            print(f"[betevo88] Found {len(time_elements)} elements containing time information")
            
            # Look for elements with spread/odds information
            odds_elements = driver.find_elements(By.XPATH, "//*[contains(text(), '+') or contains(text(), '-')]")
            print(f"[betevo88] Found {len(odds_elements)} elements containing odds information")
            
            # Show some examples of what we found
            if team_elements:
                print("[betevo88] Sample team elements:")
                for i, elem in enumerate(team_elements[:5]):
                    print(f"  {i+1}: {elem.text[:100]}...")
            
            if time_elements:
                print("[betevo88] Sample time elements:")
                for i, elem in enumerate(time_elements[:5]):
                    print(f"  {i+1}: {elem.text[:100]}...")
            
            if odds_elements:
                print("[betevo88] Sample odds elements:")
                for i, elem in enumerate(odds_elements[:5]):
                    print(f"  {i+1}: {elem.text[:100]}...")
            
            # Look for any elements with class names that might be relevant
            print("[betevo88] Looking for elements with relevant class names...")
            relevant_classes = ['team', 'game', 'odds', 'spread', 'moneyline', 'total', 'time', 'date']
            for class_name in relevant_classes:
                elements = driver.find_elements(By.CSS_SELECTOR, f"[class*='{class_name}']")
                if elements:
                    print(f"[betevo88] Found {len(elements)} elements with class containing '{class_name}'")
                    for i, elem in enumerate(elements[:3]):
                        print(f"  {i+1}: class='{elem.get_attribute('class')}', text='{elem.text[:50]}...'")
                    
        except Exception as e:
            print(f"[betevo88] Error in debugging: {e}")
        
        # Debug: Save page source to see actual HTML structure
        try:
            page_source = driver.page_source
            with open("betevo_page_source.html", "w", encoding="utf-8") as f:
                f.write(page_source)
            print("[betevo88] Saved page source to betevo_page_source.html")
        except Exception as e:
            print(f"[betevo88] Error saving page source: {e}")
        
        # New approach: Process the page structure in order to correctly associate dates with games
        print("[betevo88] Processing page structure to extract games with correct dates...")
        
        # Find all game-row elements (these contain the actual game data)
        game_rows = driver.find_elements(By.CSS_SELECTOR, ".game-row")
        print(f"[betevo88] Found {len(game_rows)} game-row elements")
        
        if not game_rows:
            print("[betevo88] No game rows found")
            return []
        
        # Process each game row in order
        current_date = "N/A"
        for i, game_row in enumerate(game_rows):
            try:
                # Check if this game row contains a date folder
                date_folder = game_row.find_elements(By.CSS_SELECTOR, ".folder-label")
                if date_folder:
                    # This is a date row, extract the date
                    date_text = date_folder[0].text.strip()
                    # Clean up the date text (remove extra whitespace and newlines)
                    date_text = ' '.join(date_text.split())
                    current_date = date_text
                    print(f"[betevo88] Found date: {current_date}")
                    continue
                
                # Check if this game row contains a game-time element
                game_time_elements = game_row.find_elements(By.CSS_SELECTOR, ".game-time")
                if game_time_elements:
                    # This is a game row, extract the game data
                    game_time_element = game_time_elements[0]
                    game_data = extract_game_data_from_row(game_time_element, driver, current_date)
                    if game_data:
                        odds_data.append(game_data)
                        print(f"[betevo88] Extracted game: {game_data['description']} for {current_date}")
                    continue
                
                # Check if this game row contains team rows (these are processed by the game-time extraction)
                team_rows = game_row.find_elements(By.CSS_SELECTOR, ".team-row")
                if team_rows:
                    # This contains team data, but we process it when we encounter the game-time element
                    continue
                
                # If we get here, it's some other type of row (headers, etc.)
                continue
                
            except Exception as e:
                print(f"[betevo88] Error processing game row {i+1}: {e}")
                continue
        
        print(f"[betevo88] Successfully scraped {len(odds_data)} games")
        return odds_data
        
    except Exception as e:
        print(f"[betevo88] Error scraping odds: {e}")
        return []


def extract_game_data_from_row(game_row, driver, date_text=None):
    """
    Extract game data from a single game row element based on actual HTML structure.
    """
    try:
        from selenium.webdriver.common.by import By
        import time
        
        def extract_moneyline_with_javascript(team_row, team_name):
            """
            Use JavaScript to extract moneyline data from hidden elements.
            """
            try:
                # JavaScript to find moneyline data in various hidden states
                js_script = """
                function findMoneylineData(element) {
                    // First, try to find the moneyline cell specifically
                    var moneylineCell = element.querySelector('.moneyline-cell[hidden]');
                    if (moneylineCell) {
                        // Look for the span inside the button-mobile div
                        var span = moneylineCell.querySelector('.button-mobile span');
                        if (span) {
                            var text = span.textContent.trim();
                            if (text && (text.startsWith('+') || text.startsWith('-')) && text.length <= 6) {
                                if (text.substring(1).match(/^\\d+$/)) {
                                    return text;
                                }
                            }
                        }
                    }
                    
                    // If not found, try alternative selectors but ONLY for moneyline cells
                    var moneylineSelectors = [
                        '.moneyline-cell[hidden] .button-mobile span',
                        '.moneyline-cell[hidden] span',
                        '.moneyline-cell .button-mobile span',
                        '.moneyline-cell span'
                    ];
                    
                    for (var i = 0; i < moneylineSelectors.length; i++) {
                        var elements = element.querySelectorAll(moneylineSelectors[i]);
                        for (var j = 0; j < elements.length; j++) {
                            var text = elements[j].textContent.trim();
                            if (text && (text.startsWith('+') || text.startsWith('-')) && text.length <= 6) {
                                if (text.substring(1).match(/^\\d+$/)) {
                                    return text;
                                }
                            }
                        }
                    }
                    
                    // Don't look in other elements to avoid picking up spread values
                    return null;
                }
                return findMoneylineData(arguments[0]);
                """
                
                result = driver.execute_script(js_script, team_row)
                if result:
                    print(f"[betevo88] Found {team_name} moneyline (JavaScript): {result}")
                    return result
                return "N/A"
            except Exception as e:
                print(f"[betevo88] JavaScript moneyline extraction failed for {team_name}: {e}")
                return "N/A"
        
        def extract_moneyline_from_data_attributes(team_row, team_name):
            """
            Extract moneyline data from data attributes and other hidden properties.
            """
            try:
                # Look for data attributes that might contain moneyline data
                data_selectors = [
                    "[data-moneyline]",
                    "[data-odds]",
                    "[data-value]",
                    "[data-ml]",
                    "[data-moneylines]"
                ]
                
                for selector in data_selectors:
                    try:
                        elements = team_row.find_elements(By.CSS_SELECTOR, selector)
                        for elem in elements:
                            # Check various data attributes
                            for attr in ['data-moneyline', 'data-odds', 'data-value', 'data-ml', 'data-moneylines']:
                                value = elem.get_attribute(attr)
                                if value and (value.startswith('+') or value.startswith('-')) and len(value) <= 6:
                                    if value[1:].isdigit() or (value.startswith('-') and value[1:].isdigit()):
                                        print(f"[betevo88] Found {team_name} moneyline (data attribute): {value} from {attr}")
                                        return value
                    except:
                        continue
                
                # Look for any element with moneyline-related class names
                moneyline_classes = ['moneyline', 'ml', 'odds', 'line']
                for class_name in moneyline_classes:
                    try:
                        elements = team_row.find_elements(By.CSS_SELECTOR, f"[class*='{class_name}']")
                        for elem in elements:
                            text = elem.text.strip()
                            if text and (text.startswith('+') or text.startswith('-')) and len(text) <= 6:
                                if text[1:].isdigit() or (text.startswith('-') and text[1:].isdigit()):
                                    print(f"[betevo88] Found {team_name} moneyline (class search): {text} from class {class_name}")
                                    return text
                    except:
                        continue
                
                return "N/A"
            except Exception as e:
                print(f"[betevo88] Data attribute moneyline extraction failed for {team_name}: {e}")
                return "N/A"
        
        def extract_moneyline_from_page_data(driver, team_name):
            """
            Extract moneyline data from page's JavaScript variables, localStorage, or other data sources.
            """
            try:
                # Try to get moneyline data from localStorage
                js_script = """
                var moneylineData = {};
                
                // Check localStorage for moneyline data
                for (var i = 0; i < localStorage.length; i++) {
                    var key = localStorage.key(i);
                    var value = localStorage.getItem(key);
                    if (key && key.toLowerCase().includes('moneyline') || key.toLowerCase().includes('ml') || key.toLowerCase().includes('odds')) {
                        moneylineData[key] = value;
                    }
                }
                
                // Check sessionStorage for moneyline data
                for (var i = 0; i < sessionStorage.length; i++) {
                    var key = sessionStorage.key(i);
                    var value = sessionStorage.getItem(key);
                    if (key && key.toLowerCase().includes('moneyline') || key.toLowerCase().includes('ml') || key.toLowerCase().includes('odds')) {
                        moneylineData[key] = value;
                    }
                }
                
                // Look for any global variables that might contain moneyline data
                if (typeof window.oddsData !== 'undefined') {
                    moneylineData['window.oddsData'] = JSON.stringify(window.oddsData);
                }
                if (typeof window.moneylineData !== 'undefined') {
                    moneylineData['window.moneylineData'] = JSON.stringify(window.moneylineData);
                }
                if (typeof window.gameData !== 'undefined') {
                    moneylineData['window.gameData'] = JSON.stringify(window.gameData);
                }
                
                return moneylineData;
                """
                
                result = driver.execute_script(js_script)
                if result and len(result) > 0:
                    print(f"[betevo88] Found potential moneyline data in page storage: {result}")
                    # Parse the data to look for moneyline values
                    for key, value in result.items():
                        if value and isinstance(value, str):
                            # Look for moneyline patterns in the value
                            import re
                            moneyline_pattern = r'[+-]\d+'
                            matches = re.findall(moneyline_pattern, value)
                            if matches:
                                for match in matches:
                                    if len(match) <= 6:  # Reasonable moneyline length
                                        print(f"[betevo88] Found potential moneyline in {key}: {match}")
                                        return match
                
                return "N/A"
            except Exception as e:
                print(f"[betevo88] Page data moneyline extraction failed: {e}")
                return "N/A"
        
        def trigger_moneyline_reveal(driver, team_row):
            """
            Try to trigger JavaScript events that might reveal hidden moneyline data.
            """
            try:
                # Try clicking on the moneyline cell to reveal hidden data
                try:
                    moneyline_cell = team_row.find_element(By.CSS_SELECTOR, ".moneyline-cell")
                    driver.execute_script("arguments[0].click();", moneyline_cell)
                    time.sleep(1)  # Wait for any reveal animations
                    print("[betevo88] Clicked moneyline cell to trigger reveal")
                except:
                    pass
                
                # Try hovering over the moneyline cell
                try:
                    moneyline_cell = team_row.find_element(By.CSS_SELECTOR, ".moneyline-cell")
                    from selenium.webdriver.common.action_chains import ActionChains
                    actions = ActionChains(driver)
                    actions.move_to_element(moneyline_cell).perform()
                    time.sleep(1)  # Wait for any hover effects
                    print("[betevo88] Hovered over moneyline cell")
                except:
                    pass
                
                # Try triggering focus events
                try:
                    moneyline_cell = team_row.find_element(By.CSS_SELECTOR, ".moneyline-cell")
                    driver.execute_script("arguments[0].focus();", moneyline_cell)
                    time.sleep(1)
                    print("[betevo88] Focused on moneyline cell")
                except:
                    pass
                
                # Try triggering mouseenter and mouseover events
                try:
                    moneyline_cell = team_row.find_element(By.CSS_SELECTOR, ".moneyline-cell")
                    driver.execute_script("""
                        var element = arguments[0];
                        var event = new MouseEvent('mouseenter', {
                            'view': window,
                            'bubbles': true,
                            'cancelable': true
                        });
                        element.dispatchEvent(event);
                        
                        var event2 = new MouseEvent('mouseover', {
                            'view': window,
                            'bubbles': true,
                            'cancelable': true
                        });
                        element.dispatchEvent(event2);
                    """, moneyline_cell)
                    time.sleep(1)
                    print("[betevo88] Triggered mouse events on moneyline cell")
                except:
                    pass
                
            except Exception as e:
                print(f"[betevo88] Error triggering moneyline reveal: {e}")
        
        # The game_row is now a game-time element, we need to find its associated team rows
        game_time_element = game_row
        
        # Extract time from game-time element
        time_text = "N/A"
        try:
            time_element = game_time_element.find_element(By.CSS_SELECTOR, ".event-time-mobile")
            time_text = time_element.text.strip()
        except:
            pass

        # Extract game description from game-time element
        description_text = "N/A"
        try:
            description_spans = game_time_element.find_elements(By.TAG_NAME, "span")
            for span in description_spans:
                if " vs " in span.text:
                    description_text = span.text.strip()
                    break
            # If we didn't find it in spans, try the full text and extract the vs part
            if description_text == "N/A":
                full_text = game_time_element.text.strip()
                if " vs " in full_text:
                    # Extract just the team names part (after the time)
                    parts = full_text.split(" vs ")
                    if len(parts) >= 2:
                        # Find the last part that contains team names
                        team_part = parts[1].strip()
                        # Get the first team name (before vs)
                        first_team = parts[0].split()[-1] if parts[0] else ""
                        description_text = f"{first_team} vs {team_part}"
            
            # Clean up the description to remove the time prefix
            if description_text != "N/A" and time_text != "N/A":
                # Remove the time from the beginning of the description
                if description_text.startswith(time_text):
                    description_text = description_text[len(time_text):].strip()
            

        except:
            pass

        # Find the team rows that belong to this specific game
        # We need to find the team rows that come after this game-time element
        team_rows = []
        
        # Find the parent game-row element that contains this game-time
        game_row_parent = game_time_element
        for _ in range(5):  # Go up to 5 levels to find the game-row parent
            try:
                game_row_parent = game_row_parent.find_element(By.XPATH, "..")
                if "game-row" in game_row_parent.get_attribute("class"):
                    break
            except:
                continue
        
        # Now find the next two game-row elements that contain team-row elements
        try:
            # Get all game-row elements
            all_game_rows = driver.find_elements(By.CSS_SELECTOR, ".game-row")
            
            # Find the index of our current game-row
            current_index = -1
            for i, row in enumerate(all_game_rows):
                if game_row_parent == row:
                    current_index = i
                    break
            
            if current_index >= 0:
                # Look for the next two game-row elements that contain team-row elements
                for i in range(current_index + 1, len(all_game_rows)):
                    next_row = all_game_rows[i]
                    team_row_elements = next_row.find_elements(By.CSS_SELECTOR, ".team-row")
                    if team_row_elements:
                        team_rows.append(team_row_elements[0])  # Take the first team row from this game-row
                        if len(team_rows) >= 2:
                            break
        except Exception as e:
            print(f"[betevo88] Error finding team rows: {e}")
        
        if len(team_rows) < 2:
            print(f"[betevo88] Not enough team rows found for this game: {len(team_rows)}")
            return None
        
        # Extract data for first team
        team1_row = team_rows[0]
        team1_name = "N/A"
        try:
            team1_name_element = team1_row.find_element(By.CSS_SELECTOR, ".team-info div")
            team1_name = team1_name_element.text.strip()
        except:
            pass
        
        # Find spread, moneyline, total for team 1
        team1_spread = "N/A"
        team1_moneyline = "N/A"
        team1_total = "N/A"
        
        try:
            spread_element = team1_row.find_element(By.CSS_SELECTOR, ".spread-cell .button-mobile")
            spread_points = spread_element.find_element(By.CSS_SELECTOR, ".points")
            spread_odds = spread_element.find_element(By.CSS_SELECTOR, ".line-small-info")
            team1_spread = f"{spread_points.text.strip()} {spread_odds.text.strip()}"
        except:
            pass
        
        # Try to find moneyline data directly from the hidden elements
        team1_moneyline = "N/A"
        try:
            # First try the exact selector that should work based on the HTML structure
            moneyline_element = team1_row.find_element(By.CSS_SELECTOR, ".moneyline-cell[hidden] .button-mobile span")
            team1_moneyline = moneyline_element.text.strip()
            if team1_moneyline:
                print(f"[betevo88] Found team1 moneyline (hidden): {team1_moneyline}")
            else:
                # If empty, try JavaScript extraction
                team1_moneyline = extract_moneyline_with_javascript(team1_row, team1_name)
        except:
            # If selector fails, try JavaScript extraction
            team1_moneyline = extract_moneyline_with_javascript(team1_row, team1_name)
            # Try alternative selector for moneyline
            try:
                moneyline_element = team1_row.find_element(By.CSS_SELECTOR, ".moneyline-cell span")
                team1_moneyline = moneyline_element.text.strip()
                print(f"[betevo88] Found team1 moneyline (alternative): {team1_moneyline}")
            except:
                # Try visible moneyline as last resort
                try:
                    moneyline_element = team1_row.find_element(By.CSS_SELECTOR, ".moneyline-cell .button-mobile")
                    team1_moneyline = moneyline_element.text.strip()
                    print(f"[betevo88] Found team1 moneyline (visible): {team1_moneyline}")
                except:
                    # Try more comprehensive selectors for hidden elements
                    try:
                        # Look for any element with moneyline data that might be hidden
                        moneyline_selectors = [
                            ".moneyline-cell[style*='display: none'] span",
                            ".moneyline-cell[style*='visibility: hidden'] span",
                            ".moneyline-cell .hidden span",
                            ".moneyline-cell .d-none span",
                            ".moneyline-cell[aria-hidden='true'] span",
                            ".moneyline-cell input[type='hidden']",
                            ".moneyline-cell[data-hidden='true'] span",
                            ".moneyline-cell .sr-only span",
                            ".moneyline-cell[hidden] span",
                            ".moneyline-cell[hidden] input",
                            ".moneyline-cell[hidden] div",
                            ".moneyline-cell .button-mobile[hidden]",
                            ".moneyline-cell .button-mobile[style*='display: none']",
                            ".moneyline-cell .button-mobile[style*='visibility: hidden']"
                        ]
                        
                        for selector in moneyline_selectors:
                            try:
                                moneyline_elements = team1_row.find_elements(By.CSS_SELECTOR, selector)
                                for elem in moneyline_elements:
                                    text = elem.text.strip()
                                    if text and (text.startswith('+') or text.startswith('-') or text.isdigit()):
                                        team1_moneyline = text
                                        print(f"[betevo88] Found team1 moneyline (comprehensive): {team1_moneyline} with selector: {selector}")
                                        break
                                if team1_moneyline != "N/A":
                                    break
                            except:
                                continue
                        
                        # If still not found, try looking for any element with moneyline-like data
                        if team1_moneyline == "N/A":
                            all_spans = team1_row.find_elements(By.TAG_NAME, "span")
                            for span in all_spans:
                                text = span.text.strip()
                                if text and (text.startswith('+') or text.startswith('-')) and len(text) <= 6:
                                    # Check if this looks like a moneyline value
                                    if text[1:].isdigit() or (text.startswith('-') and text[1:].isdigit()):
                                        team1_moneyline = text
                                        print(f"[betevo88] Found team1 moneyline (span search): {team1_moneyline}")
                                        break
                        
                        # Try looking for input elements with moneyline data
                        if team1_moneyline == "N/A":
                            all_inputs = team1_row.find_elements(By.TAG_NAME, "input")
                            for input_elem in all_inputs:
                                value = input_elem.get_attribute("value")
                                if value and (value.startswith('+') or value.startswith('-')) and len(value) <= 6:
                                    if value[1:].isdigit() or (value.startswith('-') and value[1:].isdigit()):
                                        team1_moneyline = value
                                        print(f"[betevo88] Found team1 moneyline (input search): {team1_moneyline}")
                                        break
                        
                    except Exception as e:
                        print(f"[betevo88] Error in comprehensive moneyline search: {e}")
                    
                    if team1_moneyline == "N/A":
                        # Try data attribute extraction
                        team1_moneyline = extract_moneyline_from_data_attributes(team1_row, team1_name)
                        
                        if team1_moneyline == "N/A":
                            # Try JavaScript extraction as final fallback
                            team1_moneyline = extract_moneyline_with_javascript(team1_row, team1_name)
                            
                            if team1_moneyline == "N/A":
                                # Try page data extraction as final fallback
                                team1_moneyline = extract_moneyline_from_page_data(driver, team1_name)
                                
                                if team1_moneyline == "N/A":
                                    print(f"[betevo88] Could not find team1 moneyline for {team1_name}")
                                    # Debug: Print the HTML structure of the moneyline cell
                                    try:
                                        moneyline_cell = team1_row.find_element(By.CSS_SELECTOR, ".moneyline-cell")
                                        print(f"[betevo88] Moneyline cell HTML: {moneyline_cell.get_attribute('outerHTML')}")
                                    except:
                                        print(f"[betevo88] Could not find moneyline cell for {team1_name}")
        
        try:
            total_element = team1_row.find_element(By.CSS_SELECTOR, ".total-cell .button-mobile")
            total_points = total_element.find_element(By.CSS_SELECTOR, ".points")
            total_odds = total_element.find_element(By.CSS_SELECTOR, ".line-small-info")
            team1_total = f"{total_points.text.strip()} {total_odds.text.strip()}"
        except:
            pass
        
        # Extract data for second team
        team2_row = team_rows[1]
        team2_name = "N/A"
        try:
            team2_name_element = team2_row.find_element(By.CSS_SELECTOR, ".team-info div")
            team2_name = team2_name_element.text.strip()
        except:
            pass
        
        # Find spread, moneyline, total for team 2
        team2_spread = "N/A"
        team2_moneyline = "N/A"
        team2_total = "N/A"
        
        try:
            spread_element = team2_row.find_element(By.CSS_SELECTOR, ".spread-cell .button-mobile")
            spread_points = spread_element.find_element(By.CSS_SELECTOR, ".points")
            spread_odds = spread_element.find_element(By.CSS_SELECTOR, ".line-small-info")
            team2_spread = f"{spread_points.text.strip()} {spread_odds.text.strip()}"
        except:
            pass
        
        # Try to find moneyline data directly from the hidden elements
        team2_moneyline = "N/A"
        try:
            # First try the exact selector that should work based on the HTML structure
            moneyline_element = team2_row.find_element(By.CSS_SELECTOR, ".moneyline-cell[hidden] .button-mobile span")
            team2_moneyline = moneyline_element.text.strip()
            if team2_moneyline:
                print(f"[betevo88] Found team2 moneyline (hidden): {team2_moneyline}")
            else:
                # If empty, try JavaScript extraction
                team2_moneyline = extract_moneyline_with_javascript(team2_row, team2_name)
        except:
            # If selector fails, try JavaScript extraction
            team2_moneyline = extract_moneyline_with_javascript(team2_row, team2_name)
            # Try alternative selector for moneyline
            try:
                moneyline_element = team2_row.find_element(By.CSS_SELECTOR, ".moneyline-cell span")
                team2_moneyline = moneyline_element.text.strip()
                print(f"[betevo88] Found team2 moneyline (alternative): {team2_moneyline}")
            except:
                # Try visible moneyline as last resort
                try:
                    moneyline_element = team2_row.find_element(By.CSS_SELECTOR, ".moneyline-cell .button-mobile")
                    team2_moneyline = moneyline_element.text.strip()
                    print(f"[betevo88] Found team2 moneyline (visible): {team2_moneyline}")
                except:
                    # Try more comprehensive selectors for hidden elements
                    try:
                        # Look for any element with moneyline data that might be hidden
                        moneyline_selectors = [
                            ".moneyline-cell[style*='display: none'] span",
                            ".moneyline-cell[style*='visibility: hidden'] span",
                            ".moneyline-cell .hidden span",
                            ".moneyline-cell .d-none span",
                            ".moneyline-cell[aria-hidden='true'] span",
                            ".moneyline-cell input[type='hidden']",
                            ".moneyline-cell[data-hidden='true'] span",
                            ".moneyline-cell .sr-only span",
                            ".moneyline-cell[hidden] span",
                            ".moneyline-cell[hidden] input",
                            ".moneyline-cell[hidden] div",
                            ".moneyline-cell .button-mobile[hidden]",
                            ".moneyline-cell .button-mobile[style*='display: none']",
                            ".moneyline-cell .button-mobile[style*='visibility: hidden']"
                        ]
                        
                        for selector in moneyline_selectors:
                            try:
                                moneyline_elements = team2_row.find_elements(By.CSS_SELECTOR, selector)
                                for elem in moneyline_elements:
                                    text = elem.text.strip()
                                    if text and (text.startswith('+') or text.startswith('-') or text.isdigit()):
                                        team2_moneyline = text
                                        print(f"[betevo88] Found team2 moneyline (comprehensive): {team2_moneyline} with selector: {selector}")
                                        break
                                if team2_moneyline != "N/A":
                                    break
                            except:
                                continue
                        
                        # If still not found, try looking for any element with moneyline-like data
                        if team2_moneyline == "N/A":
                            all_spans = team2_row.find_elements(By.TAG_NAME, "span")
                            for span in all_spans:
                                text = span.text.strip()
                                if text and (text.startswith('+') or text.startswith('-')) and len(text) <= 6:
                                    # Check if this looks like a moneyline value
                                    if text[1:].isdigit() or (text.startswith('-') and text[1:].isdigit()):
                                        team2_moneyline = text
                                        print(f"[betevo88] Found team2 moneyline (span search): {team2_moneyline}")
                                        break
                        
                        # Try looking for input elements with moneyline data
                        if team2_moneyline == "N/A":
                            all_inputs = team2_row.find_elements(By.TAG_NAME, "input")
                            for input_elem in all_inputs:
                                value = input_elem.get_attribute("value")
                                if value and (value.startswith('+') or value.startswith('-')) and len(value) <= 6:
                                    if value[1:].isdigit() or (value.startswith('-') and value[1:].isdigit()):
                                        team2_moneyline = value
                                        print(f"[betevo88] Found team2 moneyline (input search): {team2_moneyline}")
                                        break
                        
                    except Exception as e:
                        print(f"[betevo88] Error in comprehensive moneyline search: {e}")
                    
                    if team2_moneyline == "N/A":
                        # Try data attribute extraction
                        team2_moneyline = extract_moneyline_from_data_attributes(team2_row, team2_name)
                        
                        if team2_moneyline == "N/A":
                            # Try JavaScript extraction as final fallback
                            team2_moneyline = extract_moneyline_with_javascript(team2_row, team2_name)
                            
                            if team2_moneyline == "N/A":
                                # Try page data extraction as final fallback
                                team2_moneyline = extract_moneyline_from_page_data(driver, team2_name)
                                
                                if team2_moneyline == "N/A":
                                    print(f"[betevo88] Could not find team2 moneyline for {team2_name}")
                                    # Debug: Print the HTML structure of the moneyline cell
                                    try:
                                        moneyline_cell = team2_row.find_element(By.CSS_SELECTOR, ".moneyline-cell")
                                        print(f"[betevo88] Moneyline cell HTML: {moneyline_cell.get_attribute('outerHTML')}")
                                    except:
                                        print(f"[betevo88] Could not find moneyline cell for {team2_name}")
        
        try:
            total_element = team2_row.find_element(By.CSS_SELECTOR, ".total-cell .button-mobile")
            total_points = total_element.find_element(By.CSS_SELECTOR, ".points")
            total_odds = total_element.find_element(By.CSS_SELECTOR, ".line-small-info")
            team2_total = f"{total_points.text.strip()} {total_odds.text.strip()}"
        except:
            pass
        
        # Create game entry
        game_entry = {
            'date': date_text or "N/A",
            'time': time_text,
            'description': description_text,
            'team1': team1_name,
            'team1_spread': team1_spread,
            'team1_moneyline': team1_moneyline,
            'team1_total': team1_total,
            'team2': team2_name,
            'team2_spread': team2_spread,
            'team2_moneyline': team2_moneyline,
            'team2_total': team2_total,
            'source': 'betevo88',
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        return game_entry
        
    except Exception as e:
        print(f"[betevo88] Error extracting team data: {e}")
        return None


def scrape_betbanks_odds(driver):
    """
    Scrape NFL odds from betbanks.com after successful login.
    Returns a list of dictionaries with odds data.
    """
    try:
        from selenium.webdriver.common.by import By
        from selenium.webdriver.support.ui import WebDriverWait
        from selenium.webdriver.support import expected_conditions as EC
        import time
        
        odds_data = []
        
        # Navigate to NFL section
        print("[betbanks] Navigating to NFL section...")
        
        # Try to find and click on NFL/Football section
        wait = WebDriverWait(driver, 10)
        
        # Look for NFL or Football links
        nfl_selectors = [
            "//a[contains(text(), 'NFL')]",
            "//a[contains(text(), 'Football')]", 
            "//span[contains(text(), 'NFL')]",
            "//div[contains(text(), 'NFL')]",
            "//button[contains(text(), 'NFL')]"
        ]
        
        nfl_found = False
        for selector in nfl_selectors:
            try:
                nfl_element = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                nfl_element.click()
                print(f"[betbanks] Found NFL section with selector: {selector}")
                nfl_found = True
                time.sleep(3)  # Wait for page to load
                break
            except:
                continue
        
        if not nfl_found:
            print("[betbanks] Could not find NFL section, trying to scrape current page...")
        
        # Wait for odds to load
        time.sleep(5)
        
        # Look for game containers
        game_selectors = [
            "//div[contains(@class, 'game')]",
            "//div[contains(@class, 'match')]",
            "//div[contains(@class, 'event')]",
            "//div[contains(@class, 'bet')]",
            "//tr[contains(@class, 'game')]",
            "//li[contains(@class, 'game')]"
        ]
        
        games = []
        for selector in game_selectors:
            try:
                games = driver.find_elements(By.XPATH, selector)
                if games:
                    print(f"[betbanks] Found {len(games)} games with selector: {selector}")
                    break
            except:
                continue
        
        if not games:
            # Try a more generic approach
            try:
                games = driver.find_elements(By.XPATH, "//div[contains(text(), 'vs') or contains(text(), '@')]")
                print(f"[betbanks] Found {len(games)} potential games with generic selector")
            except:
                print("[betbanks] No games found")
                return []
        
        # Extract odds from each game
        for i, game in enumerate(games[:10]):  # Limit to first 10 games
            try:
                game_text = game.text.strip()
                if not game_text or len(game_text) < 10:
                    continue
                
                print(f"[betbanks] Processing game {i+1}: {game_text[:100]}...")
                
                # Try to extract team names and odds
                odds_entry = {
                    "date": datetime.now().strftime("%Y-%m-%d"),
                    "teams": game_text.split('\n')[0] if '\n' in game_text else game_text[:50],
                    "source": "betbanks",
                    "spread": "N/A",
                    "over_under": "N/A", 
                    "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                }
                
                # Try to find spread and over/under in the text
                lines = game_text.split('\n')
                for line in lines:
                    line = line.strip()
                    if any(char in line for char in ['+', '-']) and any(char.isdigit() for char in line):
                        odds_entry["spread"] = line
                    elif 'O/U' in line or 'Total' in line:
                        odds_entry["over_under"] = line
                
                odds_data.append(odds_entry)
                
            except Exception as e:
                print(f"[betbanks] Error processing game {i+1}: {e}")
                continue
        
        return odds_data
        
    except Exception as e:
        print(f"[betbanks] Error scraping odds: {e}")
        return []


def main():
    load_dotenv()
    # Load credentials from environment variables
    betevo88_user = os.getenv("BETEVO88_USER")
    betevo88_pass = os.getenv("BETEVO88_PASS")
    betbanks_user = os.getenv("BETBANKS_USER")
    betbanks_pass = os.getenv("BETBANKS_PASS")

    import requests
    from scraper import login_betevo88, login_betbanks

    # Test login for betevo88.com using Selenium
    try:
        # Check if credentials are available
        if not betevo88_user or not betevo88_pass:
            print("[betevo88] Missing credentials. Please check your .env file.")
            return
            
        # Try to import Selenium components
        try:
            from selenium import webdriver
            from selenium.webdriver.common.by import By
            from selenium.webdriver.support.ui import WebDriverWait
            from selenium.webdriver.support import expected_conditions as EC
            from selenium.webdriver.chrome.options import Options
        except ImportError as e:
            print(f"[betevo88] Selenium not installed: {e}")
            print("[betevo88] Install with: python3 -m pip install selenium")
            return
        
        # Set up Chrome options
        chrome_options = Options()
        chrome_options.add_argument("--headless")  # Run in background
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (compatible; bet-scraper/1.0)")
        
        with webdriver.Chrome(options=chrome_options) as driver:
            print("[betevo88] Starting Selenium browser...")
            
            # Try to load saved session data first
            session_loaded = load_session_data(driver)
            
            # Check if we're still authenticated
            if session_loaded and check_authentication(driver):
                print("[betevo88] Successfully authenticated using saved session data!")
                
                # Scrape NFL odds
                print("[betevo88] Starting NFL odds scraping...")
                odds_data = scrape_betevo88_odds(driver)
                if odds_data:
                    print(f"[betevo88] Scraped {len(odds_data)} NFL games")
                    # Save to CSV
                    from csv_store import upsert_odds_csv
                    upsert_odds_csv(odds_data)
                else:
                    print("[betevo88] No NFL odds found")
                return
            
            # If session data didn't work or authentication failed, proceed with login
            print("[betevo88] Session authentication failed, proceeding with login...")
            
            # Navigate to the login page
            driver.get("https://betevo88.com")
            print(f"[betevo88] Current URL: {driver.current_url}")
            
            # Wait for login form to be present and fill it
            wait = WebDriverWait(driver, 10)
            
            # Try to find username field (might be customerid, username, or email)
            username_field = None
            for field_name in ["customerid", "username", "email", "user"]:
                try:
                    username_field = wait.until(EC.presence_of_element_located((By.NAME, field_name)))
                    print(f"[betevo88] Found username field: {field_name}")
                    break
                except:
                    continue
            
            if not username_field:
                # Try by ID or other selectors
                for selector in ["#username", "#customerid", "#email", "input[type='text']"]:
                    try:
                        username_field = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
                        print(f"[betevo88] Found username field by selector: {selector}")
                        break
                    except:
                        continue
            
            if username_field:
                username_field.clear()
                username_field.send_keys(betevo88_user)
                print("[betevo88] Entered username")
                
                # Find and fill password field
                password_field = wait.until(EC.presence_of_element_located((By.NAME, "password")))
                password_field.clear()
                password_field.send_keys(betevo88_pass)
                print("[betevo88] Entered password")
                
                # Find and click login button
                login_button = None
                for button_text in ["Login", "Sign In", "Submit"]:
                    try:
                        login_button = driver.find_element(By.XPATH, f"//button[contains(text(), '{button_text}')]")
                        break
                    except:
                        continue
                
                if not login_button:
                    # Try by type or other selectors
                    try:
                        login_button = driver.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']")
                    except:
                        login_button = driver.find_element(By.CSS_SELECTOR, "button")
                
                login_button.click()
                print("[betevo88] Clicked login button")
                
                # Wait for redirect and check if login was successful
                import time
                time.sleep(3)  # Wait for redirect
                
                print(f"[betevo88] Final URL after login: {driver.current_url}")
                
                # Check if login was successful
                if "login" not in driver.current_url.lower() and "err=" not in driver.current_url:
                    print("[betevo88] Login successful!")
                    print(f"[betevo88] Current page title: {driver.title}")
                    
                    # Wait a bit more for authentication to fully complete
                    time.sleep(5)
                    
                    # Navigate to the authenticated area to ensure cookies are set
                    driver.get("https://betevo88.com/v2/#/sports")
                    time.sleep(3)
                    
                    # Save session data for future use
                    save_session_data(driver)
                    
                    # Scrape NFL odds
                    print("[betevo88] Starting NFL odds scraping...")
                    odds_data = scrape_betevo88_odds(driver)
                    if odds_data:
                        print(f"[betevo88] Scraped {len(odds_data)} NFL games")
                        # Save to CSV
                        from csv_store import upsert_odds_csv
                        upsert_odds_csv(odds_data)
                    else:
                        print("[betevo88] No NFL odds found")
                else:
                    print("[betevo88] Login failed - still on login page or error page")
                    print(f"[betevo88] Current URL: {driver.current_url}")
                    
            else:
                print("[betevo88] Could not find login form fields")
                print(f"[betevo88] Page source preview: {driver.page_source[:500]}...")
                
    except Exception as e:
        print(f"[betevo88] Selenium error: {e}")

    # # Test login for betbanks.com using Selenium
    # try:
    #     # Check if credentials are available
    #     if not betbanks_user or not betbanks_pass:
    #         print("[betbanks] Missing credentials. Please check your .env file.")
    #     else:
    #         # Try to import Selenium components
    #         try:
    #             from selenium import webdriver
    #             from selenium.webdriver.common.by import By
    #             from selenium.webdriver.support.ui import WebDriverWait
    #             from selenium.webdriver.support import expected_conditions as EC
    #             from selenium.webdriver.chrome.options import Options
    #             import time
    #         except ImportError as e:
    #             print(f"[betbanks] Selenium not installed: {e}")
    #             print("[betbanks] Install with: python3 -m pip install selenium")
    #             return
            
    #         # Set up Chrome options
    #         chrome_options = Options()
    #         chrome_options.add_argument("--headless")  # Run in background
    #         chrome_options.add_argument("--no-sandbox")
    #         chrome_options.add_argument("--disable-dev-shm-usage")
    #         chrome_options.add_argument("--user-agent=Mozilla/5.0 (compatible; bet-scraper/1.0)")
            
    #         with webdriver.Chrome(options=chrome_options) as driver:
    #             print("[betbanks] Starting Selenium browser...")
                
    #             # Navigate to the login page
    #             driver.get("https://www.betbanks.com")
    #             print(f"[betbanks] Current URL: {driver.current_url}")
                
    #             # Wait for page to load
    #             time.sleep(3)
                
    #             # Check if we need to navigate to login page
    #             if "login" not in driver.current_url.lower():
    #                 # Try to find and click login link
    #                 try:
    #                     login_links = driver.find_elements(By.XPATH, "//a[contains(text(), 'Login') or contains(text(), 'Sign In')]")
    #                     if login_links:
    #                         login_links[0].click()
    #                         time.sleep(3)
    #                         print("[betbanks] Clicked login link")
    #                 except:
    #                     print("[betbanks] Could not find login link, trying direct navigation...")
    #                     driver.get("https://classic.betbanks.com/login.aspx")
    #                     time.sleep(3)
                
    #             # Check for iframes
    #             iframes = driver.find_elements(By.TAG_NAME, "iframe")
    #             if iframes:
    #                 print(f"[betbanks] Found {len(iframes)} iframes, checking for login form...")
    #                 for i, iframe in enumerate(iframes):
    #                     try:
    #                         driver.switch_to.frame(iframe)
    #                         print(f"[betbanks] Switched to iframe {i}")
                            
    #                         # Look for login form in this iframe
    #                         username_field = None
    #                         for field_name in ["account", "txtUserName", "username", "user", "email"]:
    #                             try:
    #                                 username_field = driver.find_element(By.NAME, field_name)
    #                                 print(f"[betbanks] Found username field '{field_name}' in iframe {i}")
    #                                 break
    #                             except:
    #                                 continue
                            
    #                         if username_field:
    #                             break
    #                         else:
    #                             driver.switch_to.default_content()
    #                     except:
    #                         driver.switch_to.default_content()
    #                         continue
    #             else:
    #                 print("[betbanks] No iframes found, looking for login form in main page...")
                
    #             # Wait for login form to be present and fill it
    #             wait = WebDriverWait(driver, 10)
                
    #             # Try to find username field
    #             username_field = None
    #             for field_name in ["account", "txtUserName", "username", "user", "email"]:
    #                 try:
    #                     username_field = wait.until(EC.presence_of_element_located((By.NAME, field_name)))
    #                     print(f"[betbanks] Found username field: {field_name}")
    #                     break
    #                 except:
    #                     continue
                
    #             if not username_field:
    #                 # Try by ID or other selectors
    #                 for selector in ["#account", "#txtUserName", "#username", "#user", "input[type='text']"]:
    #                     try:
    #                         username_field = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, selector)))
    #                         print(f"[betbanks] Found username field by selector: {selector}")
    #                         break
    #                     except:
    #                         continue
                
    #             if username_field:
    #                 # Wait for element to be interactable and scroll to it
    #                 try:
    #                     wait.until(EC.element_to_be_clickable((By.NAME, "account")))
    #                     driver.execute_script("arguments[0].scrollIntoView(true);", username_field)
    #                     time.sleep(2)  # Longer pause after scrolling
    #                 except:
    #                     print("[betbanks] Element not clickable, trying alternative approach...")
                    
    #                 # Try to clear and fill the field using JavaScript only
    #                 try:
    #                     driver.execute_script("arguments[0].value = '';", username_field)
    #                     driver.execute_script("arguments[0].value = arguments[1];", username_field, betbanks_user)
    #                     print("[betbanks] Entered username using JavaScript")
    #                 except Exception as js_error:
    #                     print(f"[betbanks] JavaScript approach failed: {js_error}")
    #                     return
                    
    #                 # Find and fill password field using JavaScript
    #                 try:
    #                     password_field = wait.until(EC.presence_of_element_located((By.NAME, "password")))
    #                     driver.execute_script("arguments[0].scrollIntoView(true);", password_field)
    #                     time.sleep(2)
    #                     driver.execute_script("arguments[0].value = '';", password_field)
    #                     driver.execute_script("arguments[0].value = arguments[1];", password_field, betbanks_pass)
    #                     print("[betbanks] Entered password using JavaScript")
    #                 except Exception as e:
    #                     print(f"[betbanks] Error entering password: {e}")
    #                     return
                    
    #                 # Find and fill IdBook field if it exists
    #                 try:
    #                     idbook_field = driver.find_element(By.NAME, "IdBook")
    #                     driver.execute_script("arguments[0].scrollIntoView(true);", idbook_field)
    #                     time.sleep(2)
    #                     driver.execute_script("arguments[0].value = '';", idbook_field)
    #                     driver.execute_script("arguments[0].value = arguments[1];", idbook_field, "173,187")
    #                     print("[betbanks] Entered IdBook using JavaScript")
    #                 except:
    #                     print("[betbanks] IdBook field not found, continuing...")
                    
    #                 # Find and click login button using JavaScript
    #                 login_button = None
    #                 for button_text in ["Login", "Sign In", "Submit"]:
    #                     try:
    #                         login_button = driver.find_element(By.XPATH, f"//button[contains(text(), '{button_text}')]")
    #                         break
    #                     except:
    #                         continue
                    
    #                 if not login_button:
    #                     # Try by type or other selectors
    #                     try:
    #                         login_button = driver.find_element(By.CSS_SELECTOR, "input[type='submit'], button[type='submit']")
    #                     except:
    #                         try:
    #                             login_button = driver.find_element(By.CSS_SELECTOR, "button")
    #                         except:
    #                             print("[betbanks] Could not find login button")
    #                             return
                    
    #                 # Click the login button using JavaScript
    #                 try:
    #                     driver.execute_script("arguments[0].scrollIntoView(true);", login_button)
    #                     time.sleep(2)
    #                     driver.execute_script("arguments[0].click();", login_button)
    #                     print("[betbanks] Clicked login button using JavaScript")
    #                 except Exception as js_error:
    #                     print(f"[betbanks] JavaScript click failed: {js_error}")
    #                     return
                    
    #                 # Wait for redirect and check if login was successful
    #                 import time
    #                 time.sleep(3)  # Wait for redirect
                    
    #                 print(f"[betbanks] Final URL after login: {driver.current_url}")
                    
    #                 # Check if login was successful
    #                 if "login" not in driver.current_url.lower() and "err=" not in driver.current_url:
    #                     print("[betbanks] Login successful!")
    #                     print(f"[betbanks] Current page title: {driver.title}")
                        
    #                     # Scrape NFL odds
    #                     print("[betbanks] Starting NFL odds scraping...")
    #                     odds_data = scrape_betbanks_odds(driver)
    #                     if odds_data:
    #                         print(f"[betbanks] Scraped {len(odds_data)} NFL games")
    #                         # Save to CSV
    #                         from csv_store import upsert_odds_csv
    #                         upsert_odds_csv(odds_data)
    #                     else:
    #                         print("[betbanks] No NFL odds found")
    #                 else:
    #                     print("[betbanks] Login failed - still on login page or error page")
    #                     print(f"[betbanks] Current URL: {driver.current_url}")
                        
    #             else:
    #                 print("[betbanks] Could not find login form fields")
    #                 print(f"[betbanks] Page source preview: {driver.page_source[:500]}...")
                    
    # except Exception as e:
    #     print(f"[betbanks] Selenium error: {e}")

    # TODO: Implement scraping and storage logic
    # 1. Login to both sites
    # 2. Scrape odds
    # 3. Upsert to CSV
    # 4. Print results
    pass


if __name__ == "__main__":
    main() 