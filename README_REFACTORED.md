# Betting Odds Scraper - Refactored

A scalable, maintainable betting odds scraper that supports multiple sites with a clean architecture.

## 🏗️ Architecture Overview

The refactored project follows a clean, modular architecture:

```
bet-scraper/
├── config.py                 # Centralized configuration
├── scraper_manager.py        # Main orchestrator
├── main_refactored.py        # Entry point
├── core/
│   ├── __init__.py
│   └── base_scraper.py       # Abstract base class for scrapers
├── scrapers/
│   ├── __init__.py
│   └── betevo88_scraper.py   # Site-specific scraper implementation
├── storage/
│   ├── __init__.py
│   ├── session_manager.py    # Browser session persistence
│   └── data_store.py         # Data storage and retrieval
├── utils/
│   ├── __init__.py
│   └── logger.py             # Logging utilities
├── data/                     # Output directory
└── requirements.txt
```

## 🚀 Key Improvements

### 1. **Modular Architecture**
- **Separation of Concerns**: Each component has a single responsibility
- **Extensible Design**: Easy to add new sites by implementing the `BaseScraper` interface
- **Configuration-Driven**: Site-specific settings centralized in `config.py`

### 2. **Better Error Handling**
- Comprehensive logging with different levels
- Graceful error recovery
- Retry mechanisms for failed operations

### 3. **Session Management**
- Automatic session persistence
- Session validation and renewal
- Cross-run authentication

### 4. **Data Management**
- Structured data storage with CSV
- Data validation and cleaning
- Statistics and reporting

### 5. **Scalability**
- Support for multiple sites
- Configurable timeouts and retries
- Respectful scraping with delays

## 📋 Setup

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure credentials**:
   Create a `.env` file with your site credentials:
   ```env
   BETEVO88_USER=your_username
   BETEVO88_PASS=your_password
   BETBANKS_USER=your_username
   BETBANKS_PASS=your_password
   
   # Optional settings
   OUTPUT_DIR=data
   LOG_LEVEL=INFO
   HEADLESS=true
   USER_AGENT=Mozilla/5.0 (compatible; bet-scraper/1.0)
   ```

3. **Run the scraper**:
   ```bash
   # Scrape all enabled sites
   python main_refactored.py
   
   # Scrape specific site
   python main_refactored.py --site betevo88
   
   # Show statistics
   python main_refactored.py --stats
   
   # Clear old sessions
   python main_refactored.py --clear-sessions
   
   # Clear old data (older than 7 days)
   python main_refactored.py --clear-old-data 7
   ```

## 🔧 Adding New Sites

To add a new betting site:

1. **Create a new scraper class** in `scrapers/`:
   ```python
   from core.base_scraper import BaseScraper
   
   class NewSiteScraper(BaseScraper):
       def login(self, username: str, password: str) -> bool:
           # Implement login logic
           pass
       
       def navigate_to_odds(self) -> bool:
           # Implement navigation logic
           pass
       
       def extract_odds(self) -> List[Dict[str, Any]]:
           # Implement odds extraction logic
           pass
       
       def is_authenticated(self) -> bool:
           # Implement authentication check
           pass
   ```

2. **Add configuration** in `config.py`:
   ```python
   "newsite": SiteConfig(
       name="newsite",
       base_url="https://newsite.com",
       login_url="https://newsite.com/login",
       odds_url="https://newsite.com/odds",
       username_env="NEWSITE_USER",
       password_env="NEWSITE_PASS",
       selectors={
           "username_field": "input[name='username']",
           "password_field": "input[name='password']",
           # ... other selectors
       }
   )
   ```

3. **Register the scraper** in `scraper_manager.py`:
   ```python
   scraper_classes = {
       'betevo88': BetEvo88Scraper,
       'newsite': NewSiteScraper,  # Add this line
   }
   ```

4. **Add credentials** to your `.env` file:
   ```env
   NEWSITE_USER=your_username
   NEWSITE_PASS=your_password
   ```

## 📊 Features

### Command Line Interface
- **`--site`**: Scrape specific site only
- **`--stats`**: Show data statistics
- **`--clear-sessions`**: Clear saved sessions
- **`--clear-old-data`**: Remove old data
- **`--verbose`**: Enable debug logging

### Data Management
- **Automatic deduplication**: Only latest odds per game are kept
- **Data validation**: Ensures data integrity
- **Statistics**: Track scraping performance and data quality
- **Cleanup**: Remove old data automatically

### Session Management
- **Persistent sessions**: Avoid repeated logins
- **Session validation**: Check if sessions are still valid
- **Automatic renewal**: Refresh sessions when needed

### Error Handling
- **Comprehensive logging**: Track all operations
- **Graceful failures**: Continue scraping other sites if one fails
- **Retry logic**: Automatic retries for transient failures

## 🔍 Monitoring and Debugging

### Logging
The scraper uses structured logging with different levels:
- **INFO**: General operations and results
- **DEBUG**: Detailed operation steps (use `--verbose`)
- **WARNING**: Non-critical issues
- **ERROR**: Critical failures

### Statistics
Get detailed statistics about your data:
```bash
python main_refactored.py --stats
```

### Session Management
View and manage browser sessions:
```bash
# Clear all sessions
python main_refactored.py --clear-sessions

# Clear specific site session
python main_refactored.py --clear-sessions --site betevo88
```

## 🛠️ Configuration Options

### Environment Variables
- **`OUTPUT_DIR`**: Directory for data files (default: `data`)
- **`LOG_LEVEL`**: Logging level (default: `INFO`)
- **`HEADLESS`**: Run browser in headless mode (default: `true`)
- **`USER_AGENT`**: Custom user agent string

### Site Configuration
Each site can be configured with:
- **URLs**: Base, login, and odds URLs
- **Selectors**: CSS selectors for page elements
- **Timeouts**: Wait times for operations
- **Retry attempts**: Number of retries for failed operations

## 🚨 Best Practices

1. **Respectful Scraping**: Built-in delays between requests
2. **Session Management**: Reuse sessions when possible
3. **Error Recovery**: Graceful handling of failures
4. **Data Validation**: Ensure data quality
5. **Logging**: Comprehensive operation tracking

## 🔮 Future Enhancements

- **Database Support**: SQLite/PostgreSQL integration
- **API Interface**: REST API for data access
- **Scheduling**: Automated scraping with cron
- **Notifications**: Email/SMS alerts for new odds
- **Analytics**: Advanced data analysis and reporting
- **Web Interface**: Dashboard for monitoring and management

## 📝 Migration from Old Version

The refactored version is a complete rewrite with a new architecture. To migrate:

1. **Backup your data**: Copy your existing CSV files
2. **Update credentials**: Ensure your `.env` file is up to date
3. **Test with new version**: Run the refactored scraper
4. **Compare results**: Verify data consistency

The new version maintains the same data format for compatibility.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Implement your changes
4. Add tests if applicable
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details. 