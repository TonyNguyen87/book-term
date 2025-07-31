"""
test_extraction.py
Simple test to debug the extraction process
"""

from bs4 import BeautifulSoup

def test_extraction():
    """Test extraction from saved HTML"""
    print("=== TESTING EXTRACTION FROM SAVED HTML ===")
    
    # Read the saved HTML file
    with open('betbanks_odds_page.html', 'r', encoding='utf-8') as f:
        html_content = f.read()
    
    soup = BeautifulSoup(html_content, 'html.parser')
    
    # Find all table rows
    rows = soup.find_all('tr')
    print(f"Found {len(rows)} table rows")
    
    extracted_games = []
    current_game = {}
    
    for i, row in enumerate(rows):
        # Check if this is a game row (has team data)
        teams = []
        team_elements = row.select("span[data-search='true']")
        for element in team_elements:
            team_text = element.get_text(strip=True)
            if team_text and len(team_text) > 2:
                teams.append(team_text)
        
        if teams:
            print(f"Row {i+1}: Found teams: {teams}")
            
            # Extract odds
            odds_data = {}
            odds_elements = row.select("td[data-play] span.ml")
            for j, element in enumerate(odds_elements):
                odds_text = element.get_text(strip=True)
                if odds_text:
                    odds_data[f"odds_{j}"] = odds_text
            
            # Extract time
            time_elements = row.select("span.date")
            game_time = None
            for element in time_elements:
                time_text = element.get_text(strip=True)
                if time_text and any(char in time_text for char in ['PM', 'AM', 'pm', 'am']):
                    game_time = time_text
                    break
            
            if len(teams) == 1:
                # First team of the game
                if not current_game:
                    current_game = {
                        "team1": teams[0],
                        "team1_odds": odds_data,
                        "game_time": game_time,
                        "row_index": i
                    }
                    print(f"  Started game with {teams[0]}")
                else:
                    # Second team of the game
                    current_game["team2"] = teams[0]
                    current_game["team2_odds"] = odds_data
                    
                    # Complete the game
                    extracted_games.append(current_game)
                    print(f"  Completed game: {current_game['team1']} vs {current_game['team2']}")
                    current_game = {}
    
    print(f"\n=== EXTRACTION SUMMARY ===")
    print(f"Successfully extracted {len(extracted_games)} games")
    
    for i, game in enumerate(extracted_games[:3]):  # First 3 games
        print(f"\nGame {i+1}:")
        print(f"  {game['team1']} vs {game['team2']}")
        print(f"  Time: {game.get('game_time', 'N/A')}")
        print(f"  Team1 odds: {game.get('team1_odds', {})}")
        print(f"  Team2 odds: {game.get('team2_odds', {})}")

if __name__ == "__main__":
    test_extraction() 