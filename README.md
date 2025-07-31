# Bet Scraper

A comprehensive web scraping system for sports betting odds data.

## Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the main scraper
python main.py
```

## Documentation

- **[Main Documentation](docs/README.md)** - Complete project overview and usage guide
- **[Project Structure](docs/PROJECT_STRUCTURE.md)** - Detailed directory organization
- **[Compliance Analyzer](docs/COMPLIANCE_ANALYZER_README.md)** - Compliance analysis features
- **[Data Formatting](docs/DATA_FORMATTING_IMPLEMENTATION.md)** - Data formatting implementation details
- **[BetBanks Analysis](docs/BETBANKS_ANALYSIS_SUMMARY.md)** - BetBanks scraper analysis

## Project Structure

```
bet-scraper/
├── core/           # Core abstractions and base classes
├── scrapers/       # Individual scraper implementations
├── storage/        # Data storage and session management
├── utils/          # Utility modules
├── tests/          # Test suite (unit, integration, debug)
├── scripts/        # Utility scripts and tools
├── docs/           # Documentation
├── assets/         # Static assets and debug files
└── data/           # Data storage (gitignored)
```

## Key Features

- **Multi-site scraping**: Support for multiple betting sites
- **Session management**: Efficient session handling and persistence
- **Data normalization**: Consistent data formatting across sites
- **Compliance analysis**: Built-in compliance checking
- **Modular architecture**: Easy to extend with new scrapers

## Development

See [docs/README.md](docs/README.md) for detailed development instructions and API documentation. 