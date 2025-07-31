# Scraping Compliance Analyzer

A comprehensive tool to analyze websites for scraping compliance by checking robots.txt files, analyzing Terms of Service, and providing risk assessment scores with green/yellow/red flag indicators.

## Features

- 🤖 **Robots.txt Analysis**: Checks if robots.txt exists, is accessible, and allows your user agent
- 📜 **Terms of Service Analysis**: Automatically finds and analyzes ToS pages for scraping-related content
- 🎯 **Risk Scoring**: Provides a 0-100 risk score with green/yellow/red risk levels
- 💡 **Smart Recommendations**: Generates specific recommendations based on analysis results
- 📊 **Batch Processing**: Analyze multiple websites at once
- 💾 **Report Export**: Save detailed reports in JSON format
- 🔧 **Programmatic API**: Easy integration into existing scraping workflows

## Installation

1. Ensure you have Python 3.7+ installed
2. Install dependencies:
```bash
pip install -r requirements.txt
```

## Quick Start

### Command Line Usage

#### Single Website Analysis
```bash
# Basic analysis
python compliance_checker.py example.com

# With detailed report saving
python compliance_checker.py example.com --save-report

# Quiet mode (just risk level)
python compliance_checker.py example.com --quiet
```

#### Batch Analysis
```bash
# Create a file with URLs (one per line)
echo "example.com
github.com
stackoverflow.com" > urls.txt

# Analyze all URLs
python compliance_checker.py --batch urls.txt --save-report
```

#### Interactive Mode
```bash
python compliance_checker.py --interactive
```

### Programmatic Usage

```python
from utils.compliance_analyzer import ScrapingComplianceAnalyzer

# Create analyzer
analyzer = ScrapingComplianceAnalyzer(user_agent="MyScraper/1.0")

# Analyze a website
report = analyzer.analyze_site("example.com")

# Check risk level
if report.risk_level.value == 'green':
    print("✅ Safe to scrape")
elif report.risk_level.value == 'yellow':
    print("⚠️ Proceed with caution")
else:
    print("🚨 High risk - avoid scraping")

# Print full report
analyzer.print_report(report)

# Save report
analyzer.save_report(report, "my_report.json")
```

## Risk Levels

### 🟢 Green (0-30 points)
- **Low Risk**: Scraping appears to be allowed
- **Recommendations**: 
  - Still implement respectful scraping practices
  - Monitor robots.txt for changes
  - Use reasonable delays between requests

### 🟡 Yellow (31-70 points)
- **Medium Risk**: Proceed with caution
- **Recommendations**:
  - Implement proper delays between requests
  - Respect crawl delays specified in robots.txt
  - Monitor for changes in Terms of Service
  - Consider reaching out for permission

### 🔴 Red (71-100 points)
- **High Risk**: Scraping is likely prohibited
- **Recommendations**:
  - Consider alternative data sources
  - Review Terms of Service carefully
  - Reach out to website owner for permission
  - Consider using official APIs if available

## Analysis Components

### Robots.txt Analysis
- **Existence**: Whether robots.txt file exists
- **Accessibility**: Whether the file can be fetched
- **User Agent Permissions**: Whether your user agent is allowed
- **Crawl Delays**: Any specified delays between requests
- **Disallowed Paths**: Paths that should not be scraped
- **Sitemap URLs**: Available sitemaps for structured data

### Terms of Service Analysis
- **Discovery**: Automatically finds ToS pages
- **Content Analysis**: Searches for scraping-related keywords
- **Sentiment Analysis**: Determines if ToS is positive/negative/neutral toward scraping
- **Risk Indicators**: Identifies high-risk phrases and prohibitions
- **Confidence Score**: How confident the analysis is

## Command Line Options

```bash
python compliance_checker.py [URL] [OPTIONS]

Options:
  --batch FILE           Analyze multiple URLs from a file
  --interactive          Run in interactive mode
  --save-report          Save detailed report to JSON file
  --output-dir DIR       Directory to save reports (default: compliance_reports)
  --user-agent AGENT     Custom user agent string
  --quiet                Suppress detailed output, show only risk level
  -h, --help            Show help message
```

## Integration Examples

### Pre-Scraping Check
```python
def check_before_scraping(url: str) -> bool:
    analyzer = ScrapingComplianceAnalyzer()
    report = analyzer.analyze_site(url)
    
    if report.risk_level.value == 'red':
        print("🚨 Scraping prohibited!")
        return False
    
    # Set up delays based on robots.txt
    if report.robots_analysis.crawl_delay:
        time.sleep(report.robots_analysis.crawl_delay)
    
    return True
```

### Custom Risk Assessment
```python
def custom_analysis(url: str) -> dict:
    analyzer = ScrapingComplianceAnalyzer()
    report = analyzer.analyze_site(url)
    
    # Add business-specific scoring
    business_score = 0
    if not report.robots_analysis.exists:
        business_score += 15  # Uncertainty penalty
    
    final_score = min(100, report.risk_score + business_score)
    
    return {
        'url': url,
        'risk_score': final_score,
        'recommendation': 'proceed' if final_score < 60 else 'review'
    }
```

## Report Structure

The JSON report contains:

```json
{
  "url": "example.com",
  "timestamp": "2024-01-15 10:30:00",
  "risk_score": 25,
  "risk_level": "green",
  "robots_analysis": {
    "exists": true,
    "accessible": true,
    "user_agent_allowed": true,
    "crawl_delay": 1.0,
    "disallowed_paths": ["/admin", "/private"],
    "sitemap_urls": ["https://example.com/sitemap.xml"],
    "issues": []
  },
  "tos_analysis": {
    "found": true,
    "scraping_mentions": ["scraping", "crawling"],
    "prohibited_keywords": [],
    "allowed_keywords": ["fair use", "personal use"],
    "risk_indicators": [],
    "overall_sentiment": "positive",
    "confidence_score": 0.8
  },
  "recommendations": [
    "✅ LOW RISK: Scraping appears to be allowed.",
    "Still implement respectful scraping practices.",
    "Monitor robots.txt for any changes."
  ]
}
```

## Best Practices

1. **Always Check First**: Run compliance analysis before starting any scraping project
2. **Respect Delays**: Implement the crawl delays specified in robots.txt
3. **Monitor Changes**: Re-run analysis periodically as policies may change
4. **Use Descriptive User Agents**: Set a meaningful user agent string
5. **Save Reports**: Keep records of compliance checks for documentation
6. **Be Respectful**: Even with green light, implement reasonable rate limiting

## Legal Disclaimer

This tool is for educational and compliance checking purposes only. It does not constitute legal advice. Always:

- Consult with legal professionals for specific legal questions
- Respect website terms of service and robots.txt files
- Consider reaching out to website owners for permission
- Use official APIs when available
- Follow applicable laws and regulations in your jurisdiction

## Contributing

Contributions are welcome! Please feel free to submit issues and pull requests to improve the tool.

## License

This project is licensed under the MIT License - see the LICENSE file for details. 