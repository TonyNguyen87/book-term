"""
scrapers/betevo88_scraper.py
BetEvo88 site-specific scraper implementation.
"""

from typing import List, Dict, Any, Optional
from datetime import datetime
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time

from core.base_scraper import BaseScraper
from utils.logger import get_logger


class BetEvo88Scraper(BaseScraper):
    """Scraper implementation for betevo88.com"""
    
    def __init__(self, site_config, driver):
        super().__init__(site_config, driver)
        self.logger = get_logger(f"scraper.{site_config.name}")
    
    def login(self, username: str, password: str) -> bool:
        """Log in to betevo88.com"""
        try:
            self.logger.info("Attempting login to betevo88.com")
            
            # Navigate to login page
            self.driver.get(self.config.login_url)
            time.sleep(3)
            
            # Find and fill username field
            username_field = None
            for field_name in ["customerid", "username", "email"]:
                try:
                    username_field = self._find_element_safe(f"input[name='{field_name}']")
                    if username_field:
                        self.logger.debug(f"Found username field: {field_name}")
                        break
                except:
                    continue
            
            if not username_field:
                # Try alternative selectors
                for selector in ["#username", "#customerid", "#email", "input[type='text']"]:
                    username_field = self._find_element_safe(selector)
                    if username_field:
                        self.logger.debug(f"Found username field by selector: {selector}")
                        break
            
            if not username_field:
                self.logger.error("Could not find username field")
                return False
            
            # Fill username
            username_field.clear()
            username_field.send_keys(username)
            self.logger.debug("Entered username")
            
            # Find and fill password field
            password_field = self._find_element_safe("input[name='password']")
            if not password_field:
                self.logger.error("Could not find password field")
                return False
            
            password_field.clear()
            password_field.send_keys(password)
            self.logger.debug("Entered password")
            
            # Find and click login button
            login_button = None
            for button_text in ["Login", "Sign In", "Submit"]:
                try:
                    login_button = self.driver.find_element(By.XPATH, f"//button[contains(text(), '{button_text}')]")
                    break
                except:
                    continue
            
            if not login_button:
                login_button = self._find_element_safe("input[type='submit'], button[type='submit']")
            
            if not login_button:
                self.logger.error("Could not find login button")
                return False
            
            # Click login button
            if not self._click_safe(login_button, "login button"):
                return False
            
            # Wait for redirect
            time.sleep(3)
            
            # Check if login was successful
            if "login" not in self.driver.current_url.lower() and "err=" not in self.driver.current_url:
                self.logger.info("Login successful")
                return True
            else:
                self.logger.error("Login failed - still on login page or error page")
                return False
                
        except Exception as e:
            self.logger.error(f"Login error: {e}")
            return False
    
    def navigate_to_odds(self) -> bool:
        """Navigate to the NFL odds page"""
        try:
            self.logger.info("Navigating to NFL odds page")
            
            # Navigate to sports page
            self.driver.get(self.config.odds_url)
            time.sleep(5)
            
            # Flag to track if NFL checkbox was clicked successfully
            nfl_checkbox_clicked = False
            
            # Check for iframes first
            iframes = self.driver.find_elements(By.TAG_NAME, "iframe")
            if iframes:
                self.logger.debug(f"Found {len(iframes)} iframes, checking for checkbox...")
                for i, iframe in enumerate(iframes):
                    try:
                        self.driver.switch_to.frame(iframe)
                        self.logger.debug(f"Switched to iframe {i}")
                        
                        # Look for checkbox in this iframe
                        try:
                            nfl_week1_checkbox = self.driver.find_element(By.ID, "SUB_Football_NFL - Week 1_0")
                            nfl_week1_checkbox.click()
                            self.logger.info("Clicked on NFL - Week 1 checkbox in iframe")
                            self.driver.switch_to.default_content()
                            time.sleep(3)
                            nfl_checkbox_clicked = True
                            break
                        except:
                            self.driver.switch_to.default_content()
                            continue
                    except:
                        self.driver.switch_to.default_content()
                        continue
            
            # Try in main page if not found in iframes
            if not nfl_checkbox_clicked:
                try:
                    # First try to find the checkbox by ID
                    nfl_week1_checkbox = self.driver.find_element(By.ID, "SUB_Football_NFL - Week 1_0")
                    nfl_week1_checkbox.click()
                    self.logger.info("Clicked on NFL - Week 1 checkbox")
                    time.sleep(3)  # Wait for page to load
                    nfl_checkbox_clicked = True
                except Exception as e:
                    self.logger.debug(f"Could not find NFL - Week 1 checkbox by ID: {e}")
                    
                    # Debug: Print page source to see what's available
                    self.logger.debug(f"Current page title: {self.driver.title}")
                    self.logger.debug(f"Current URL: {self.driver.current_url}")
                    
                    # Debug: Look for any checkbox elements
                    try:
                        checkboxes = self.driver.find_elements(By.XPATH, "//input[@type='checkbox']")
                        self.logger.debug(f"Found {len(checkboxes)} checkbox elements")
                        
                        # Look for NFL checkboxes specifically
                        nfl_checkboxes = []
                        for i, checkbox in enumerate(checkboxes):
                            checkbox_id = checkbox.get_attribute("id")
                            checkbox_class = checkbox.get_attribute("class")
                            if checkbox_id and ("NFL" in checkbox_id or "Football" in checkbox_id):
                                nfl_checkboxes.append((i+1, checkbox_id, checkbox_class))
                                self.logger.debug(f"NFL Checkbox {i+1}: id='{checkbox_id}', class='{checkbox_class}'")
                        
                        if nfl_checkboxes:
                            # Click the first NFL checkbox found (NFL - Week 1)
                            try:
                                first_nfl_checkbox = checkboxes[nfl_checkboxes[0][0] - 1]
                                
                                # Scroll to the element to make it visible
                                self.driver.execute_script("arguments[0].scrollIntoView(true);", first_nfl_checkbox)
                                time.sleep(2)
                                
                                # Click using JavaScript to avoid interactability issues
                                self.driver.execute_script("arguments[0].click();", first_nfl_checkbox)
                                self.logger.info(f"Clicked on NFL checkbox: {nfl_checkboxes[0][1]}")
                                time.sleep(3)
                                
                                # Set flag to continue to next step
                                nfl_checkbox_clicked = True
                                
                            except Exception as click_error:
                                self.logger.error(f"Error clicking NFL checkbox: {click_error}")
                                nfl_checkbox_clicked = False
                        else:
                            # Show first 10 checkboxes to see the pattern
                            for i, checkbox in enumerate(checkboxes[:10]):
                                checkbox_id = checkbox.get_attribute("id")
                                checkbox_class = checkbox.get_attribute("class")
                                self.logger.debug(f"Checkbox {i+1}: id='{checkbox_id}', class='{checkbox_class}'")
                            nfl_checkbox_clicked = False
                                
                    except Exception as e:
                        self.logger.error(f"Error finding checkboxes: {e}")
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
                                nfl_element = self.driver.find_element(By.XPATH, selector)
                                nfl_element.click()
                                self.logger.info(f"Found NFL - Week 1 checkbox with selector: {selector}")
                                nfl_found = True
                                nfl_checkbox_clicked = True
                                time.sleep(3)
                                break
                            except:
                                continue
                        
                        if not nfl_found:
                            self.logger.error("Could not find NFL - Week 1 checkbox")
                            return False
            
            # Only continue if NFL checkbox was clicked successfully
            if not nfl_checkbox_clicked:
                self.logger.error("NFL checkbox was not clicked successfully, stopping")
                return False
            
            # Step 2: Click Continue button (id="btn-continue")
            self.logger.info("Looking for Continue button...")
            
            # Wait a bit more for the page to update after checkbox click
            time.sleep(3)
            
            # Debug: Look for any buttons on the page
            try:
                buttons = self.driver.find_elements(By.TAG_NAME, "button")
                self.logger.debug(f"Found {len(buttons)} buttons on the page")
                for i, button in enumerate(buttons[:10]):  # Show first 10
                    button_text = button.text.strip()
                    button_id = button.get_attribute("id")
                    button_class = button.get_attribute("class")
                    self.logger.debug(f"Button {i+1}: text='{button_text}', id='{button_id}', class='{button_class}'")
            except Exception as e:
                self.logger.error(f"Error finding buttons: {e}")
            
            try:
                # First try to find the Continue button by text content
                continue_button = self.driver.find_element(By.XPATH, "//button[text()='CONTINUE']")
                continue_button.click()
                self.logger.info("Clicked Continue button")
                time.sleep(5)  # Wait for schedule page to load
            except Exception as e:
                self.logger.debug(f"Could not find Continue button by text: {e}")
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
                        continue_element = self.driver.find_element(By.XPATH, selector)
                        continue_element.click()
                        self.logger.info(f"Found Continue button with selector: {selector}")
                        continue_found = True
                        time.sleep(5)
                        break
                    except:
                        continue
                
                if not continue_found:
                    self.logger.debug("Could not find Continue button, trying to scrape current page...")
            
            return True
            
        except Exception as e:
            self.logger.error(f"Navigation error: {e}")
            return False
    
    def extract_odds(self) -> List[Dict[str, Any]]:
        """Extract odds data from the current page"""
        try:
            self.logger.info("Extracting odds data")
            
            odds_data = []
            
            # Find all game rows
            game_rows = self._find_elements_safe(self.config.selectors["game_row"])
            self.logger.info(f"Found {len(game_rows)} game rows")
            
            if not game_rows:
                return []
            
            # Process each game row
            current_date = "N/A"
            for i, game_row in enumerate(game_rows):
                try:
                    # Check if this game row contains a date folder
                    date_folder = game_row.find_elements(By.CSS_SELECTOR, self.config.selectors["date_folder"])
                    if date_folder:
                        date_text = date_folder[0].text.strip()
                        date_text = ' '.join(date_text.split())
                        current_date = date_text
                        self.logger.debug(f"Found date: {current_date}")
                        continue
                    
                    # Check if this game row contains a game-time element
                    game_time_elements = game_row.find_elements(By.CSS_SELECTOR, self.config.selectors["game_time"])
                    if game_time_elements:
                        game_data = self._extract_game_data(game_time_elements[0], current_date)
                        if game_data:
                            odds_data.append(game_data)
                            self.logger.debug(f"Extracted game: {game_data['description']}")
                        continue
                    
                except Exception as e:
                    self.logger.error(f"Error processing game row {i+1}: {e}")
                    continue
            
            self.logger.info(f"Successfully extracted {len(odds_data)} games")
            return odds_data
            
        except Exception as e:
            self.logger.error(f"Error extracting odds: {e}")
            return []
    
    def is_authenticated(self) -> bool:
        """Check if the current session is authenticated"""
        try:
            # Navigate to a page that requires authentication
            self.driver.get(self.config.odds_url)
            time.sleep(3)
            
            # Check if we're still logged in by looking for account info
            account_elements = self.driver.find_elements(By.XPATH, "//div[contains(text(), 'WC777') or contains(text(), 'ACCOUNT ID') or contains(text(), 'BALANCE')]")
            if account_elements:
                self.logger.debug("Authentication check passed - found account info")
                return True
            
            # Check for logout button
            logout_elements = self.driver.find_elements(By.XPATH, "//button[contains(@class, 'logout') or contains(@class, 'sign-out')]")
            if logout_elements:
                self.logger.debug("Authentication check passed - found logout button")
                return True
            
            # Check if we're redirected to login page
            if "login" in self.driver.current_url.lower():
                self.logger.debug("Authentication check failed - redirected to login page")
                return False
            
            # Check if we can access the sports page
            if "sports" in self.driver.current_url.lower():
                self.logger.debug("Authentication check passed - accessed sports page")
                return True
            
            self.logger.debug("Authentication status unclear")
            return False
            
        except Exception as e:
            self.logger.error(f"Error checking authentication: {e}")
            return False
    
    def _extract_game_data(self, game_time_element, date_text: str) -> Optional[Dict[str, Any]]:
        """Extract game data from a single game time element"""
        try:
            # Extract time
            time_text = "N/A"
            try:
                time_element = game_time_element.find_element(By.CSS_SELECTOR, ".event-time-mobile")
                time_text = time_element.text.strip()
            except:
                pass
            
            # Extract description
            description_text = "N/A"
            try:
                description_spans = game_time_element.find_elements(By.TAG_NAME, "span")
                for span in description_spans:
                    if " vs " in span.text:
                        description_text = span.text.strip()
                        break
                
                if description_text == "N/A":
                    full_text = game_time_element.text.strip()
                    if " vs " in full_text:
                        parts = full_text.split(" vs ")
                        if len(parts) >= 2:
                            team_part = parts[1].strip()
                            first_team = parts[0].split()[-1] if parts[0] else ""
                            description_text = f"{first_team} vs {team_part}"
                
                # Clean up description
                if description_text != "N/A" and time_text != "N/A":
                    if description_text.startswith(time_text):
                        description_text = description_text[len(time_text):].strip()
            except:
                pass
            
            # Find team rows
            team_rows = self._find_team_rows_for_game(game_time_element)
            if len(team_rows) < 2:
                self.logger.debug(f"Not enough team rows found for this game: {len(team_rows)}")
                return None
            
            # Extract team data
            team1_data = self._extract_team_data(team_rows[0])
            team2_data = self._extract_team_data(team_rows[1])
            
            # Create game entry
            game_entry = {
                'date': date_text,
                'time': time_text,
                'description': description_text,
                'team1': team1_data['name'],
                'team1_spread': team1_data['spread'],
                'team1_moneyline': team1_data['moneyline'],
                'team1_total': team1_data['total'],
                'team2': team2_data['name'],
                'team2_spread': team2_data['spread'],
                'team2_moneyline': team2_data['moneyline'],
                'team2_total': team2_data['total'],
                'source': self.config.name,
                'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
            
            return game_entry
            
        except Exception as e:
            self.logger.error(f"Error extracting game data: {e}")
            return None
    
    def _find_team_rows_for_game(self, game_time_element) -> List:
        """Find the team rows that belong to a specific game"""
        team_rows = []
        
        # Find the parent game-row element
        game_row_parent = game_time_element
        for _ in range(5):
            try:
                game_row_parent = game_row_parent.find_element(By.XPATH, "..")
                if "game-row" in game_row_parent.get_attribute("class"):
                    break
            except:
                continue
        
        # Find the next two game-row elements that contain team-row elements
        try:
            all_game_rows = self.driver.find_elements(By.CSS_SELECTOR, self.config.selectors["game_row"])
            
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
                    team_row_elements = next_row.find_elements(By.CSS_SELECTOR, self.config.selectors["team_row"])
                    if team_row_elements:
                        team_rows.append(team_row_elements[0])
                        if len(team_rows) >= 2:
                            break
        except Exception as e:
            self.logger.error(f"Error finding team rows: {e}")
        
        return team_rows
    
    def _extract_team_data(self, team_row) -> Dict[str, str]:
        """Extract data for a single team"""
        team_data = {
            'name': 'N/A',
            'spread': 'N/A',
            'moneyline': 'N/A',
            'total': 'N/A'
        }
        
        try:
            # Extract team name
            team_name_element = team_row.find_element(By.CSS_SELECTOR, self.config.selectors["team_name"])
            team_data['name'] = team_name_element.text.strip()
        except:
            pass
        
        try:
            # Extract spread
            spread_element = team_row.find_element(By.CSS_SELECTOR, self.config.selectors["spread_cell"])
            spread_points = spread_element.find_element(By.CSS_SELECTOR, ".points")
            spread_odds = spread_element.find_element(By.CSS_SELECTOR, ".line-small-info")
            team_data['spread'] = f"{spread_points.text.strip()} {spread_odds.text.strip()}"
        except:
            pass
        
        try:
            # Extract moneyline using sophisticated fallback logic
            team_data['moneyline'] = self._extract_moneyline_sophisticated(team_row, team_data['name'])
        except Exception as e:
            self.logger.debug(f"Error extracting moneyline for {team_data['name']}: {e}")
            team_data['moneyline'] = "N/A"
        
        try:
            # Extract total
            total_element = team_row.find_element(By.CSS_SELECTOR, self.config.selectors["total_cell"])
            total_points = total_element.find_element(By.CSS_SELECTOR, ".points")
            total_odds = total_element.find_element(By.CSS_SELECTOR, ".line-small-info")
            team_data['total'] = f"{total_points.text.strip()} {total_odds.text.strip()}"
        except:
            pass
        
        return team_data
    
    def _extract_moneyline_sophisticated(self, team_row, team_name: str) -> str:
        """
        Extract moneyline data using sophisticated fallback logic from the original code.
        """
        try:
            # First try the exact selector that should work based on the HTML structure
            moneyline_element = team_row.find_element(By.CSS_SELECTOR, ".moneyline-cell[hidden] .button-mobile span")
            moneyline_text = moneyline_element.text.strip()
            if moneyline_text:
                self.logger.debug(f"Found {team_name} moneyline (hidden): {moneyline_text}")
                return moneyline_text
            else:
                # If empty, try JavaScript extraction
                return self._extract_moneyline_with_javascript(team_row, team_name)
        except:
            # If selector fails, try JavaScript extraction
            return self._extract_moneyline_with_javascript(team_row, team_name)
    
    def _extract_moneyline_with_javascript(self, team_row, team_name: str) -> str:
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
            
            result = self.driver.execute_script(js_script, team_row)
            if result:
                self.logger.debug(f"Found {team_name} moneyline (JavaScript): {result}")
                return result
            return "N/A"
        except Exception as e:
            self.logger.debug(f"JavaScript moneyline extraction failed for {team_name}: {e}")
            return "N/A" 