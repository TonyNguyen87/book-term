#!/usr/bin/env python3
"""
Scraping Compliance Checker - Command Line Interface

A tool to analyze websites for scraping compliance by checking robots.txt,
analyzing Terms of Service, and providing risk assessment scores.

Usage:
    python compliance_checker.py <url>
    python compliance_checker.py --batch urls.txt
    python compliance_checker.py --interactive
"""

import argparse
import sys
import os
from typing import List
from utils.compliance_analyzer import ScrapingComplianceAnalyzer
import json


def main():
    parser = argparse.ArgumentParser(
        description="Analyze websites for scraping compliance",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python compliance_checker.py example.com
  python compliance_checker.py https://example.com
  python compliance_checker.py --batch urls.txt
  python compliance_checker.py --interactive
  python compliance_checker.py --save-report example.com
        """
    )
    
    parser.add_argument(
        'url',
        nargs='?',
        help='URL to analyze (e.g., example.com or https://example.com)'
    )
    
    parser.add_argument(
        '--batch',
        metavar='FILE',
        help='Analyze multiple URLs from a file (one URL per line)'
    )
    
    parser.add_argument(
        '--interactive',
        action='store_true',
        help='Run in interactive mode'
    )
    
    parser.add_argument(
        '--save-report',
        action='store_true',
        help='Save detailed report to JSON file'
    )
    
    parser.add_argument(
        '--output-dir',
        metavar='DIR',
        default='compliance_reports',
        help='Directory to save reports (default: compliance_reports)'
    )
    
    parser.add_argument(
        '--user-agent',
        metavar='AGENT',
        default='ComplianceChecker/1.0',
        help='Custom user agent string'
    )
    
    parser.add_argument(
        '--quiet',
        action='store_true',
        help='Suppress detailed output, show only risk level'
    )
    
    args = parser.parse_args()
    
    # Create output directory if it doesn't exist
    if args.save_report and not os.path.exists(args.output_dir):
        os.makedirs(args.output_dir)
    
    analyzer = ScrapingComplianceAnalyzer(user_agent=args.user_agent)
    
    if args.interactive:
        run_interactive_mode(analyzer, args)
    elif args.batch:
        run_batch_mode(analyzer, args)
    elif args.url:
        run_single_analysis(analyzer, args.url, args)
    else:
        parser.print_help()
        sys.exit(1)


def run_single_analysis(analyzer: ScrapingComplianceAnalyzer, url: str, args):
    """Run analysis for a single URL"""
    try:
        print(f"🔍 Analyzing: {url}")
        report = analyzer.analyze_site(url)
        
        if args.quiet:
            # Minimal output
            risk_emoji = {
                'green': '✅',
                'yellow': '⚠️',
                'red': '🚨'
            }
            print(f"{risk_emoji[report.risk_level.value]} {url}: {report.risk_level.value.upper()} ({report.risk_score}/100)")
        else:
            # Full report
            analyzer.print_report(report)
        
        if args.save_report:
            filename = os.path.join(args.output_dir, f"compliance_report_{url.replace('://', '_').replace('/', '_')}.json")
            analyzer.save_report(report, filename)
            print(f"\n📄 Report saved to: {filename}")
        
        return report
        
    except Exception as e:
        print(f"❌ Error analyzing {url}: {str(e)}")
        return None


def run_batch_mode(analyzer: ScrapingComplianceAnalyzer, args):
    """Run analysis for multiple URLs from a file"""
    try:
        with open(args.batch, 'r') as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith('#')]
    except FileNotFoundError:
        print(f"❌ File not found: {args.batch}")
        sys.exit(1)
    
    print(f"📋 Analyzing {len(urls)} URLs from {args.batch}")
    print("=" * 80)
    
    results = []
    for i, url in enumerate(urls, 1):
        print(f"\n[{i}/{len(urls)}] ", end="")
        report = run_single_analysis(analyzer, url, args)
        if report:
            results.append(report)
    
    # Summary
    print("\n" + "=" * 80)
    print("📊 BATCH ANALYSIS SUMMARY")
    print("=" * 80)
    
    green_count = sum(1 for r in results if r.risk_level.value == 'green')
    yellow_count = sum(1 for r in results if r.risk_level.value == 'yellow')
    red_count = sum(1 for r in results if r.risk_level.value == 'red')
    
    print(f"✅ Green (Low Risk): {green_count}")
    print(f"⚠️ Yellow (Medium Risk): {yellow_count}")
    print(f"🚨 Red (High Risk): {red_count}")
    print(f"📈 Average Risk Score: {sum(r.risk_score for r in results) / len(results):.1f}/100")
    
    if args.save_report:
        summary_file = os.path.join(args.output_dir, f"batch_summary_{os.path.basename(args.batch)}.json")
        with open(summary_file, 'w') as f:
            summary_data = {
                'batch_file': args.batch,
                'total_urls': len(urls),
                'successful_analyses': len(results),
                'summary': {
                    'green': green_count,
                    'yellow': yellow_count,
                    'red': red_count,
                    'average_score': sum(r.risk_score for r in results) / len(results)
                },
                'results': [
                    {
                        'url': r.url,
                        'risk_level': r.risk_level.value,
                        'risk_score': r.risk_score
                    }
                    for r in results
                ]
            }
            json.dump(summary_data, f, indent=2)
        print(f"\n📄 Batch summary saved to: {summary_file}")


def run_interactive_mode(analyzer: ScrapingComplianceAnalyzer, args):
    """Run in interactive mode"""
    print("🔍 Scraping Compliance Checker - Interactive Mode")
    print("Enter URLs to analyze (one per line). Type 'quit' to exit.")
    print("=" * 80)
    
    while True:
        try:
            url = input("\nEnter URL to analyze: ").strip()
            
            if url.lower() in ['quit', 'exit', 'q']:
                print("👋 Goodbye!")
                break
            
            if not url:
                continue
            
            report = run_single_analysis(analyzer, url, args)
            
            if report and args.save_report:
                save = input("Save detailed report? (y/n): ").strip().lower()
                if save in ['y', 'yes']:
                    filename = os.path.join(args.output_dir, f"compliance_report_{url.replace('://', '_').replace('/', '_')}.json")
                    analyzer.save_report(report, filename)
                    print(f"📄 Report saved to: {filename}")
            
        except KeyboardInterrupt:
            print("\n👋 Goodbye!")
            break
        except Exception as e:
            print(f"❌ Error: {str(e)}")


if __name__ == "__main__":
    main() 