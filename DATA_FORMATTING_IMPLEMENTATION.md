# Data Formatting Implementation

## Overview

This document describes the implementation of standardized data formatting across all scrapers in the bet-scraper project. The goal is to ensure all odds data follows the same format regardless of the source, making it easier to compare and analyze data from different betting sites.

## Approach: During Processing/Extraction

We chose to handle data formatting **during processing/extraction** rather than after storage or during storage for the following reasons:

1. **Consistency**: Each scraper outputs data in the same format from the start
2. **Maintainability**: Easier to maintain one format throughout the pipeline
3. **Performance**: No need for post-processing transformations
4. **Data Integrity**: Ensures all data follows the same schema from extraction

## Standard Format (Based on BetEvo88)

All data is formatted to match the BetEvo88 format, except for timestamps which follow the BetBanks ISO format:

### Date Format
- **Standard**: `"Sunday Sep 07"` (day of week + month + day)
- **Example**: `"Sunday Sep 07"`

### Time Format
- **Standard**: `"8:20p ET"` (12-hour format with timezone)
- **Example**: `"8:20p ET"`

### Team Names
- **Standard**: Proper case (e.g., "Dallas Cowboys")
- **Example**: `"Dallas Cowboys"` (not "DALLAS COWBOYS")

### Spread Format
- **Standard**: `"+6½ (+100)"` (fraction + juice in parentheses)
- **Example**: `"+6½ (+100)"` (not "+7-110")

### Moneyline Format
- **Standard**: `"+252"` (just the number)
- **Example**: `"+252"`

### Total Format
- **Standard**: `"o47 (-105)"` (o/u + number + juice in parentheses)
- **Example**: `"o47 (-105)"` (not "o46½-110")

### Timestamp Format (BetBanks Style)
- **Standard**: ISO format with microseconds
- **Example**: `"2025-07-23T10:15:38.732330"`

## Implementation

### Data Formatter Utility

Created `utils/data_formatter.py` with the `DataFormatter` class that provides:

- `format_odds_data(raw_data, source)`: Main formatting method
- Individual formatting methods for each field type
- Support for both enhanced BetBanks format and CSV format
- Automatic detection and conversion of different input formats

### Scraper Updates

Updated both scrapers to use the data formatter:

1. **BetBanks Scraper** (`scrapers/betbanks_scraper.py`):
   - Added import for `DataFormatter`
   - Modified `extract_odds()` to format data before returning
   - Handles both enhanced format (with `team1_odds`/`team2_odds`) and CSV format

2. **BetEvo88 Scraper** (`scrapers/betevo88_scraper.py`):
   - Added import for `DataFormatter`
   - Modified `extract_odds()` to format data before returning
   - Ensures consistency even for already-correct data

### Data Store Simplification

Updated `storage/data_store.py`:

- Removed `_transform_odds_format()` method (no longer needed)
- Simplified `upsert_odds()` method since data is already formatted
- Reduced complexity and potential for formatting errors

## Format Conversion Examples

### BetBanks → Standard Format

**Input (BetBanks enhanced format):**
```python
{
    'site': 'betbanks',
    'date': 'Sep 04',
    'time': '8:23 PM',
    'team1': 'DALLAS COWBOYS',
    'team1_odds': {
        'odds_0': '+7-110',  # spread
        'odds_1': 'o46½-110',  # total
        'odds_2': '+255'  # moneyline
    },
    'team2': 'PHILADELPHIA EAGLES',
    'team2_odds': {
        'odds_0': '-7-110',
        'odds_1': 'u46½-110',
        'odds_2': '-314'
    },
    'scraped_at': '2025-07-23T10:15:38.732330'
}
```

**Output (Standard format):**
```python
{
    'date': 'Sunday Sep 04',
    'time': '8:23p ET',
    'description': 'DALLAS COWBOYS vs PHILADELPHIA EAGLES',
    'team1': 'Dallas Cowboys',
    'team1_spread': '+7 (-110)',
    'team1_moneyline': '+255',
    'team1_total': 'o46½ (-110)',
    'team2': 'Philadelphia Eagles',
    'team2_spread': '-7 (-110)',
    'team2_moneyline': '-314',
    'team2_total': 'u46½ (-110)',
    'source': 'betbanks',
    'timestamp': '2025-07-23T10:15:38.732330'
}
```

### BetEvo88 → Standard Format

**Input (BetEvo88 format):**
```python
{
    'date': 'Sunday Sep 07',
    'time': '8:20p ET',
    'description': 'Dallas Cowboys vs Philadelphia Eagles',
    'team1': 'Dallas Cowboys',
    'team1_spread': '+6½ (+100)',
    'team1_moneyline': '+252',
    'team1_total': 'o47 (-105)',
    'team2': 'Philadelphia Eagles',
    'team2_spread': '-6½ (-110)',
    'team2_moneyline': '-285',
    'team2_total': 'u47 (-105)',
    'source': 'betevo88',
    'timestamp': '2025-07-23 10:14:54'
}
```

**Output (Standard format):**
```python
{
    'date': 'Sunday Sep 07',
    'time': '8:20p ET',
    'description': 'Dallas Cowboys vs Philadelphia Eagles',
    'team1': 'Dallas Cowboys',
    'team1_spread': '+6½ (+100)',
    'team1_moneyline': '+252',
    'team1_total': 'o47 (-105)',
    'team2': 'Philadelphia Eagles',
    'team2_spread': '-6½ (-110)',
    'team2_moneyline': '-285',
    'team2_total': 'u47 (-105)',
    'source': 'betevo88',
    'timestamp': '2025-07-23T10:14:54'
}
```

## Benefits

1. **Consistent Data**: All scrapers now output data in the same format
2. **Easier Analysis**: No need to handle different formats in analysis scripts
3. **Reduced Complexity**: Simplified data store and processing pipeline
4. **Better Maintainability**: Single source of truth for data formatting
5. **Future-Proof**: Easy to add new scrapers with consistent formatting

## Usage

The data formatter is automatically used by all scrapers. No manual intervention is required. When new scrapers are added, they should:

1. Import `DataFormatter` from `utils.data_formatter`
2. Call `DataFormatter.format_odds_data(raw_data, source_name)` before returning data
3. Ensure their raw data includes all required fields

## Testing

The implementation includes comprehensive formatting logic that handles:
- Different date formats (with/without day of week)
- Different time formats (with/without timezone)
- Different team name formats (all caps vs proper case)
- Different odds formats (with/without parentheses)
- Different timestamp formats (ISO vs datetime string) 