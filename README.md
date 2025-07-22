# NFL Odds Scraper

Scrapes NFL spreads and over/under odds from betevo88.com and betbanks.com, and stores the latest odds in a CSV file.

## Setup

1. **Clone the repo**
2. **Install dependencies**

```bash
pip install -r requirements.txt
```

3. **Configure credentials**

Copy `.env.example` to `.env` and fill in your site credentials:

```bash
cp .env.example .env
```

4. **Run the scraper**

```bash
python main.py
```

## Output

- Scraped data is stored in `nfl_odds.csv` in the project root.
- The script also prints the latest odds to the console.

## Notes

- The scraper logs in to both sites and fetches NFL odds from the schedule pages.
- Only the latest odds per game (by teams+source) are kept in the CSV.
- For now, database and email notification features are not implemented.

## Modifying Selectors

If the site structure changes, update the parsing logic in `scraper.py`.

## Requirements

- Python 3.8+
- requests
- beautifulsoup4
- python-dotenv 