#!/usr/bin/env python3
"""
Test script for the Scraping Compliance Analyzer

This script tests the compliance analyzer with various websites to demonstrate
different risk levels and analysis capabilities.
"""

import time
from utils.compliance_analyzer import ScrapingComplianceAnalyzer, RiskLevel


def test_compliance_analyzer():
    """Test the compliance analyzer with various websites"""
    
    print("🧪 Testing Scraping Compliance Analyzer")
    print("=" * 60)
    
    # Test websites with different expected risk levels
    test_sites = [
        ("example.com", "Basic test site"),
        ("github.com", "High-risk site (known restrictions)"),
        ("stackoverflow.com", "Medium-risk site"),
        ("wikipedia.org", "Low-risk site (open content)")
    ]
    
    analyzer = ScrapingComplianceAnalyzer(user_agent="ComplianceTester/1.0")
    
    results = []
    
    for url, description in test_sites:
        print(f"\n🔍 Testing: {url} ({description})")
        print("-" * 40)
        
        try:
            # Analyze the site
            report = analyzer.analyze_site(url)
            results.append((url, report))
            
            # Display results
            risk_emoji = {
                RiskLevel.GREEN: "✅",
                RiskLevel.YELLOW: "⚠️",
                RiskLevel.RED: "🚨"
            }
            
            print(f"Risk Level: {risk_emoji[report.risk_level]} {report.risk_level.value.upper()}")
            print(f"Risk Score: {report.risk_score}/100")
            print(f"Robots.txt: {'✅' if report.robots_analysis.exists else '❌'}")
            print(f"ToS Found: {'✅' if report.tos_analysis.found else '❌'}")
            
            if report.robots_analysis.crawl_delay:
                print(f"Crawl Delay: {report.robots_analysis.crawl_delay}s")
            
            if report.robots_analysis.disallowed_paths:
                print(f"Disallowed Paths: {len(report.robots_analysis.disallowed_paths)}")
            
            if report.tos_analysis.prohibited_keywords:
                print(f"Prohibited Keywords: {', '.join(report.tos_analysis.prohibited_keywords[:3])}")
            
            # Be respectful with delays
            time.sleep(2)
            
        except Exception as e:
            print(f"❌ Error analyzing {url}: {str(e)}")
            results.append((url, None))
    
    # Summary
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    successful_tests = [r for r in results if r[1] is not None]
    
    if successful_tests:
        green_count = sum(1 for _, r in successful_tests if r.risk_level == RiskLevel.GREEN)
        yellow_count = sum(1 for _, r in successful_tests if r.risk_level == RiskLevel.YELLOW)
        red_count = sum(1 for _, r in successful_tests if r.risk_level == RiskLevel.RED)
        
        print(f"✅ Green (Low Risk): {green_count}")
        print(f"⚠️ Yellow (Medium Risk): {yellow_count}")
        print(f"🚨 Red (High Risk): {red_count}")
        
        avg_score = sum(r.risk_score for _, r in successful_tests) / len(successful_tests)
        print(f"📈 Average Risk Score: {avg_score:.1f}/100")
        
        print("\nDetailed Results:")
        for url, report in successful_tests:
            emoji = {
                RiskLevel.GREEN: "✅",
                RiskLevel.YELLOW: "⚠️",
                RiskLevel.RED: "🚨"
            }
            print(f"  {emoji[report.risk_level]} {url}: {report.risk_score}/100")
    
    print(f"\n✅ Test completed! Analyzed {len(successful_tests)}/{len(test_sites)} sites successfully.")
    
    return results


def test_robots_txt_analysis():
    """Test specific robots.txt analysis features"""
    print("\n🤖 Testing Robots.txt Analysis")
    print("=" * 40)
    
    analyzer = ScrapingComplianceAnalyzer()
    
    # Test a site known to have a robots.txt
    test_url = "github.com"
    
    try:
        report = analyzer.analyze_site(test_url)
        
        print(f"Site: {test_url}")
        print(f"Robots.txt exists: {report.robots_analysis.exists}")
        print(f"Robots.txt accessible: {report.robots_analysis.accessible}")
        print(f"User agent allowed: {report.robots_analysis.user_agent_allowed}")
        
        if report.robots_analysis.crawl_delay:
            print(f"Crawl delay: {report.robots_analysis.crawl_delay} seconds")
        
        if report.robots_analysis.disallowed_paths:
            print(f"Number of disallowed paths: {len(report.robots_analysis.disallowed_paths)}")
            print("Sample disallowed paths:")
            for path in report.robots_analysis.disallowed_paths[:5]:
                print(f"  - {path}")
        
        if report.robots_analysis.sitemap_urls:
            print(f"Sitemap URLs: {len(report.robots_analysis.sitemap_urls)}")
        
        if report.robots_analysis.issues:
            print(f"Issues: {report.robots_analysis.issues}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


def test_tos_analysis():
    """Test specific Terms of Service analysis features"""
    print("\n📜 Testing Terms of Service Analysis")
    print("=" * 40)
    
    analyzer = ScrapingComplianceAnalyzer()
    
    # Test a site with comprehensive ToS
    test_url = "github.com"
    
    try:
        report = analyzer.analyze_site(test_url)
        
        print(f"Site: {test_url}")
        print(f"ToS found: {report.tos_analysis.found}")
        print(f"Sentiment: {report.tos_analysis.overall_sentiment}")
        print(f"Confidence: {report.tos_analysis.confidence_score:.2f}")
        
        if report.tos_analysis.scraping_mentions:
            print(f"Scraping mentions: {len(report.tos_analysis.scraping_mentions)}")
            print(f"Sample mentions: {', '.join(report.tos_analysis.scraping_mentions[:3])}")
        
        if report.tos_analysis.prohibited_keywords:
            print(f"Prohibited keywords: {len(report.tos_analysis.prohibited_keywords)}")
            print(f"Sample prohibited: {', '.join(report.tos_analysis.prohibited_keywords[:3])}")
        
        if report.tos_analysis.allowed_keywords:
            print(f"Allowed keywords: {len(report.tos_analysis.allowed_keywords)}")
            print(f"Sample allowed: {', '.join(report.tos_analysis.allowed_keywords[:3])}")
        
        if report.tos_analysis.risk_indicators:
            print(f"Risk indicators: {len(report.tos_analysis.risk_indicators)}")
            print(f"Sample indicators: {', '.join(report.tos_analysis.risk_indicators[:3])}")
        
    except Exception as e:
        print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    print("🚀 Starting Compliance Analyzer Tests")
    print("=" * 60)
    
    # Run comprehensive test
    test_compliance_analyzer()
    
    # Run specific feature tests
    test_robots_txt_analysis()
    test_tos_analysis()
    
    print("\n🎉 All tests completed!")
    print("\nTo run the compliance checker:")
    print("  python3 compliance_checker.py example.com")
    print("  python3 compliance_checker.py --interactive")
    print("  python3 compliance_checker.py --batch urls.txt --save-report") 