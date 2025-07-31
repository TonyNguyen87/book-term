# Project Structure

This document describes the organization of the bet-scraper project following Python best practices.

## Directory Structure

```
bet-scraper/
├── assets/                    # Static assets and debug files
│   ├── debug_output/         # HTML debug files
│   └── screenshots/          # Screenshots and images
├── compliance_reports/        # Compliance analysis reports
├── core/                     # Core abstractions and base classes
│   ├── __init__.py
│   └── base_scraper.py       # Base scraper class
├── data/                     # Data storage (gitignored)
│   ├── *.csv                # CSV data files
│   ├── *.json               # JSON data files
│   └── *.pkl                # Pickle session files
├── docs/                     # Documentation
│   ├── README.md            # Main project README
│   ├── COMPLIANCE_ANALYZER_README.md
│   ├── DATA_FORMATTING_IMPLEMENTATION.md
│   ├── BETBANKS_ANALYSIS_SUMMARY.md
│   └── PROJECT_STRUCTURE.md # This file
├── scrapers/                 # Individual scraper implementations
│   ├── __init__.py
│   ├── betbanks_scraper.py
│   ├── betevo88_scraper.py
│   └── example_scraper.py
├── scripts/                  # Utility scripts and tools
│   ├── __init__.py
│   ├── debug_*.py           # Debug scripts
│   ├── analyze_betbanks_html.py
│   ├── extract_betbanks_data.py
│   └── merge_betbanks_data.py
├── storage/                  # Data storage and session management
│   ├── __init__.py
│   ├── betbanks_session_manager.py
│   ├── data_store.py
│   └── session_manager.py
├── tests/                    # Test suite
│   ├── __init__.py
│   ├── unit/                # Unit tests
│   │   ├── __init__.py
│   │   ├── test_compliance_analyzer.py
│   │   ├── test_extraction.py
│   │   ├── test_cookie_deduplication.py
│   │   ├── test_credentials.py
│   │   └── test_selenium.py
│   ├── integration/         # Integration tests
│   │   ├── __init__.py
│   │   ├── test_betbanks_navigation.py
│   │   ├── test_nfl_functionality.py
│   │   ├── test_login.py
│   │   ├── test_nfl_navigation.py
│   │   ├── test_session_management.py
│   │   └── example_compliance_usage.py
│   └── debug/               # Debug tests
│       └── __init__.py
├── utils/                    # Utility modules
│   ├── __init__.py
│   ├── compliance_analyzer.py
│   ├── compliance_checker.py
│   ├── data_formatter.py
│   ├── logger.py
│   └── scraper_compliance_integration.py
├── config.py                 # Configuration management
├── main.py                   # Main application entry point
├── requirements.txt          # Python dependencies
├── scraper_manager.py        # Main orchestrator
└── .gitignore               # Git ignore rules
```

## Key Principles

### 1. Separation of Concerns
- **Core**: Contains base classes and abstractions
- **Scrapers**: Individual scraper implementations
- **Storage**: Data persistence and session management
- **Utils**: Reusable utility functions
- **Tests**: Organized by test type (unit, integration, debug)

### 2. Data Management
- All data files are stored in the `data/` directory
- Data files are gitignored to prevent accidental commits
- Session files and cookies are properly isolated

### 3. Documentation
- All documentation is centralized in the `docs/` directory
- README files are moved to docs for better organization

### 4. Assets Management
- Screenshots and debug files are organized in `assets/`
- Debug HTML files are separated from screenshots

### 5. Scripts Organization
- Utility scripts are moved to `scripts/` directory
- Debug scripts are clearly identified with `debug_` prefix

### 6. Test Organization
- **Unit tests**: Test individual functions and classes
- **Integration tests**: Test component interactions
- **Debug tests**: Test debugging scenarios

## Benefits of This Structure

1. **Maintainability**: Clear separation makes the codebase easier to maintain
2. **Scalability**: New scrapers can be added without affecting existing code
3. **Testability**: Organized test structure makes testing more systematic
4. **Documentation**: Centralized documentation improves discoverability
5. **Data Safety**: Proper gitignore rules prevent accidental data commits
6. **Debugging**: Debug files are organized and easily accessible

## Migration Notes

- All existing functionality remains unchanged
- Import paths may need updates in some files
- Test runners should be updated to use the new test structure
- Documentation references should be updated to point to the new locations 