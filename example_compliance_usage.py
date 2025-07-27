#!/usr/bin/env python3
"""
Example usage of the Scraping Compliance Analyzer

This script demonstrates how to use the compliance analyzer programmatically
to check multiple websites and integrate the results into your scraping workflow.
"""

from utils.compliance_analyzer import ScrapingComplianceAnalyzer, RiskLevel
import json
import time


def example_single_analysis():
    """Example of analyzing a single website"""
    print("🔍 Example: Single Website Analysis")
    print("=" * 50)
    
    analyzer = ScrapingComplianceAnalyzer(user_agent="MyScraper/1.0")
    
    # Analyze a website
    url = "example.com"
    report = analyzer.analyze_site(url)
    
    # Print the full report
    analyzer.print_report(report)
    
    # Access specific data programmatically
    print(f"\n📊 Programmatic Access:")
    print(f"Risk Score: {report.risk_score}")
    print(f"Risk Level: {report.risk_level.value}")
    print(f"Robots.txt exists: {report.robots_analysis.exists}")
    print(f"User agent allowed: {report.robots_analysis.user_agent_allowed}")
    print(f"ToS sentiment: {report.tos_analysis.overall_sentiment}")
    
    return report


def example_batch_analysis():
    """Example of analyzing multiple websites"""
    print("\n🔍 Example: Batch Website Analysis")
    print("=" * 50)
    
    # List of websites to analyze
    websites = [
        "example.com",
        "github.com",
        "stackoverflow.com",
        "reddit.com"
    ]
    
    analyzer = ScrapingComplianceAnalyzer()
    results = []
    
    for url in websites:
        print(f"\nAnalyzing {url}...")
        try:
            report = analyzer.analyze_site(url)
            results.append(report)
            
            # Quick summary
            emoji = {
                RiskLevel.GREEN: "✅",
                RiskLevel.YELLOW: "⚠️",
                RiskLevel.RED: "🚨"
            }
            print(f"{emoji[report.risk_level]} {url}: {report.risk_level.value.upper()} ({report.risk_score}/100)")
            
            # Be respectful with delays
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ Error analyzing {url}: {str(e)}")
    
    return results


def example_integration_with_scraper():
    """Example of integrating compliance analysis with a scraper"""
    print("\n🔍 Example: Integration with Scraper")
    print("=" * 50)
    
    analyzer = ScrapingComplianceAnalyzer()
    
    def check_before_scraping(url: str) -> bool:
        """Check if scraping is allowed before proceeding"""
        print(f"Checking compliance for: {url}")
        
        try:
            report = analyzer.analyze_site(url)
            
            if report.risk_level == RiskLevel.RED:
                print("🚨 HIGH RISK: Scraping is likely prohibited!")
                print("Recommendations:")
                for rec in report.recommendations[:3]:
                    print(f"  - {rec}")
                return False
                
            elif report.risk_level == RiskLevel.YELLOW:
                print("⚠️ MEDIUM RISK: Proceed with caution")
                print("Key considerations:")
                if report.robots_analysis.crawl_delay:
                    print(f"  - Respect {report.robots_analysis.crawl_delay}s crawl delay")
                if report.robots_analysis.disallowed_paths:
                    print(f"  - Avoid {len(report.robots_analysis.disallowed_paths)} disallowed paths")
                return True
                
            else:  # GREEN
                print("✅ LOW RISK: Scraping appears to be allowed")
                return True
                
        except Exception as e:
            print(f"❌ Error during compliance check: {str(e)}")
            return False
    
    # Example usage
    test_urls = ["example.com", "github.com"]
    
    for url in test_urls:
        print(f"\n--- Checking {url} ---")
        if check_before_scraping(url):
            print("✅ Proceeding with scraping...")
            # Your scraping code would go here
        else:
            print("❌ Skipping scraping due to compliance issues")
        print()


def example_custom_analysis():
    """Example of custom analysis with specific criteria"""
    print("\n🔍 Example: Custom Analysis")
    print("=" * 50)
    
    analyzer = ScrapingComplianceAnalyzer()
    
    def custom_risk_assessment(url: str) -> dict:
        """Custom risk assessment based on specific business needs"""
        report = analyzer.analyze_site(url)
        
        # Custom scoring based on business requirements
        business_score = 0
        
        # Penalize if no robots.txt (uncertainty)
        if not report.robots_analysis.exists:
            business_score += 15
        
        # Heavy penalty for explicit prohibitions
        if report.tos_analysis.risk_indicators:
            business_score += len(report.tos_analysis.risk_indicators) * 10
        
        # Bonus for clear permissions
        if report.tos_analysis.allowed_keywords:
            business_score -= len(report.tos_analysis.allowed_keywords) * 3
        
        # Consider crawl delay impact on business
        if report.robots_analysis.crawl_delay and report.robots_analysis.crawl_delay > 10:
            business_score += 20  # High delay = slower scraping = business impact
        
        final_score = min(100, max(0, report.risk_score + business_score))
        
        return {
            'url': url,
            'original_score': report.risk_score,
            'business_adjustment': business_score,
            'final_score': final_score,
            'recommendation': 'proceed' if final_score < 60 else 'review' if final_score < 80 else 'avoid',
            'key_factors': {
                'robots_txt_missing': not report.robots_analysis.exists,
                'high_risk_indicators': len(report.tos_analysis.risk_indicators),
                'crawl_delay_impact': report.robots_analysis.crawl_delay if report.robots_analysis.crawl_delay else 0
            }
        }
    
    # Test custom analysis
    test_url = "example.com"
    result = custom_risk_assessment(test_url)
    
    print(f"Custom Analysis for {test_url}:")
    print(f"Original Score: {result['original_score']}/100")
    print(f"Business Adjustment: {result['business_adjustment']}")
    print(f"Final Score: {result['final_score']}/100")
    print(f"Recommendation: {result['recommendation'].upper()}")
    print(f"Key Factors: {result['key_factors']}")


def example_save_and_load_reports():
    """Example of saving and loading compliance reports"""
    print("\n🔍 Example: Save and Load Reports")
    print("=" * 50)
    
    analyzer = ScrapingComplianceAnalyzer()
    
    # Analyze and save
    url = "example.com"
    report = analyzer.analyze_site(url)
    
    # Save report
    filename = analyzer.save_report(report, "example_report.json")
    print(f"Report saved to: {filename}")
    
    # Load and use report
    with open(filename, 'r') as f:
        loaded_data = json.load(f)
    
    print(f"Loaded report for: {loaded_data['url']}")
    print(f"Risk Level: {loaded_data['risk_level']}")
    print(f"Risk Score: {loaded_data['risk_score']}")
    
    # You could use this data in your application
    if loaded_data['risk_level'] == 'green':
        print("✅ Safe to proceed with scraping")
    elif loaded_data['risk_level'] == 'yellow':
        print("⚠️ Proceed with caution")
    else:
        print("🚨 High risk - consider alternatives")


if __name__ == "__main__":
    print("🚀 Scraping Compliance Analyzer - Examples")
    print("=" * 60)
    
    # Run examples
    example_single_analysis()
    example_batch_analysis()
    example_integration_with_scraper()
    example_custom_analysis()
    example_save_and_load_reports()
    
    print("\n✅ All examples completed!")
    print("\nTo use the compliance checker from command line:")
    print("  python compliance_checker.py example.com")
    print("  python compliance_checker.py --interactive")
    print("  python compliance_checker.py --batch urls.txt --save-report") 