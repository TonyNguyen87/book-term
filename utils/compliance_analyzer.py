"""
Scraping Compliance Analyzer

This module provides tools to analyze websites for scraping compliance by:
1. Checking robots.txt files
2. Analyzing Terms of Service
3. Providing risk assessment scores
"""

import requests
import re
import urllib.parse
from typing import Dict, List, Tuple, Optional, Any
from dataclasses import dataclass
from enum import Enum
import time
import json
from urllib.robotparser import RobotFileParser
from urllib.parse import urljoin, urlparse
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RiskLevel(Enum):
    """Risk levels for scraping compliance"""
    GREEN = "green"    # Low risk, scraping likely allowed
    YELLOW = "yellow"  # Medium risk, proceed with caution
    RED = "red"        # High risk, scraping likely prohibited


@dataclass
class RobotsAnalysis:
    """Results of robots.txt analysis"""
    exists: bool
    accessible: bool
    user_agent_allowed: bool
    crawl_delay: Optional[float]
    disallowed_paths: List[str]
    sitemap_urls: List[str]
    issues: List[str]


@dataclass
class ToSAnalysis:
    """Results of Terms of Service analysis"""
    found: bool
    scraping_mentions: List[str]
    prohibited_keywords: List[str]
    allowed_keywords: List[str]
    risk_indicators: List[str]
    overall_sentiment: str
    confidence_score: float


@dataclass
class ComplianceReport:
    """Complete compliance analysis report"""
    url: str
    robots_analysis: RobotsAnalysis
    tos_analysis: ToSAnalysis
    risk_score: int  # 0-100
    risk_level: RiskLevel
    recommendations: List[str]
    timestamp: str


class ScrapingComplianceAnalyzer:
    """
    Analyzes websites for scraping compliance and provides risk assessment
    """
    
    def __init__(self, user_agent: str = "ComplianceAnalyzer/1.0"):
        self.user_agent = user_agent
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': user_agent,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        })
        
        # Keywords that indicate scraping is prohibited
        self.prohibited_keywords = [
            'scraping', 'crawling', 'harvesting', 'extracting', 'automated access',
            'bot', 'robot', 'spider', 'crawler', 'automated', 'programmatic',
            'unauthorized access', 'data mining', 'bulk download', 'mass download',
            'systematic retrieval', 'commercial use', 'redistribution',
            'reverse engineering', 'decompilation', 'disassembly'
        ]
        
        # Keywords that might indicate scraping is allowed
        self.allowed_keywords = [
            'api', 'public data', 'open data', 'free access', 'permitted use',
            'fair use', 'educational use', 'research use', 'personal use',
            'non-commercial use', 'attribution required', 'license'
        ]
        
        # High-risk phrases that strongly indicate prohibition
        self.high_risk_phrases = [
            'strictly prohibited', 'forbidden', 'not allowed', 'prohibited',
            'violation', 'legal action', 'cease and desist', 'copyright',
            'intellectual property', 'terms of service violation'
        ]

    def analyze_site(self, url: str) -> ComplianceReport:
        """
        Perform complete compliance analysis for a given URL
        
        Args:
            url: The URL to analyze
            
        Returns:
            ComplianceReport with complete analysis
        """
        logger.info(f"Starting compliance analysis for: {url}")
        
        # Normalize URL
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        # Analyze robots.txt
        robots_analysis = self._analyze_robots_txt(url)
        
        # Analyze Terms of Service
        tos_analysis = self._analyze_terms_of_service(url)
        
        # Calculate risk score
        risk_score = self._calculate_risk_score(robots_analysis, tos_analysis)
        risk_level = self._determine_risk_level(risk_score)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(robots_analysis, tos_analysis, risk_level)
        
        return ComplianceReport(
            url=url,
            robots_analysis=robots_analysis,
            tos_analysis=tos_analysis,
            risk_score=risk_score,
            risk_level=risk_level,
            recommendations=recommendations,
            timestamp=time.strftime("%Y-%m-%d %H:%M:%S")
        )

    def _analyze_robots_txt(self, url: str) -> RobotsAnalysis:
        """Analyze robots.txt file for the given URL"""
        parsed_url = urlparse(url)
        robots_url = f"{parsed_url.scheme}://{parsed_url.netloc}/robots.txt"
        
        issues = []
        disallowed_paths = []
        sitemap_urls = []
        crawl_delay = None
        
        try:
            logger.info(f"Fetching robots.txt from: {robots_url}")
            response = self.session.get(robots_url, timeout=10)
            
            if response.status_code == 200:
                content = response.text
                
                # Parse with RobotFileParser
                rp = RobotFileParser()
                rp.set_url(robots_url)
                rp.read()
                
                # Check if our user agent is allowed
                user_agent_allowed = rp.can_fetch(self.user_agent, url)
                
                # Extract disallowed paths
                for line in content.split('\n'):
                    line = line.strip()
                    if line.lower().startswith('disallow:'):
                        path = line[9:].strip()
                        if path:
                            disallowed_paths.append(path)
                    
                    # Extract crawl delay
                    elif line.lower().startswith('crawl-delay:'):
                        try:
                            crawl_delay = float(line[12:].strip())
                        except ValueError:
                            issues.append(f"Invalid crawl-delay value: {line}")
                    
                    # Extract sitemap URLs
                    elif line.lower().startswith('sitemap:'):
                        sitemap_url = line[8:].strip()
                        if sitemap_url:
                            sitemap_urls.append(sitemap_url)
                
                return RobotsAnalysis(
                    exists=True,
                    accessible=True,
                    user_agent_allowed=user_agent_allowed,
                    crawl_delay=crawl_delay,
                    disallowed_paths=disallowed_paths,
                    sitemap_urls=sitemap_urls,
                    issues=issues
                )
            else:
                issues.append(f"Robots.txt returned status code: {response.status_code}")
                return RobotsAnalysis(
                    exists=False,
                    accessible=False,
                    user_agent_allowed=True,  # Assume allowed if no robots.txt
                    crawl_delay=None,
                    disallowed_paths=[],
                    sitemap_urls=[],
                    issues=issues
                )
                
        except requests.RequestException as e:
            issues.append(f"Failed to fetch robots.txt: {str(e)}")
            return RobotsAnalysis(
                exists=False,
                accessible=False,
                user_agent_allowed=True,  # Assume allowed if can't access
                crawl_delay=None,
                disallowed_paths=[],
                sitemap_urls=[],
                issues=issues
            )

    def _analyze_terms_of_service(self, url: str) -> ToSAnalysis:
        """Analyze Terms of Service for scraping-related content"""
        tos_urls = self._find_tos_urls(url)
        
        if not tos_urls:
            return ToSAnalysis(
                found=False,
                scraping_mentions=[],
                prohibited_keywords=[],
                allowed_keywords=[],
                risk_indicators=[],
                overall_sentiment="neutral",
                confidence_score=0.0
            )
        
        all_content = ""
        scraping_mentions = []
        prohibited_keywords = []
        allowed_keywords = []
        risk_indicators = []
        
        for tos_url in tos_urls[:3]:  # Limit to first 3 ToS pages
            try:
                logger.info(f"Analyzing ToS at: {tos_url}")
                response = self.session.get(tos_url, timeout=15)
                
                if response.status_code == 200:
                    content = response.text.lower()
                    all_content += content + " "
                    
                    # Find scraping-related mentions
                    scraping_patterns = [
                        r'scrap[ing|e]', r'crawl[ing|]', r'harvest[ing|]',
                        r'extract[ing|]', r'automated access', r'bot[s]?',
                        r'robot[s]?', r'spider[s]?', r'crawler[s]?'
                    ]
                    
                    for pattern in scraping_patterns:
                        matches = re.findall(pattern, content)
                        if matches:
                            scraping_mentions.extend(matches)
                    
                    # Check for prohibited keywords
                    for keyword in self.prohibited_keywords:
                        if keyword.lower() in content:
                            prohibited_keywords.append(keyword)
                    
                    # Check for allowed keywords
                    for keyword in self.allowed_keywords:
                        if keyword.lower() in content:
                            allowed_keywords.append(keyword)
                    
                    # Check for high-risk phrases
                    for phrase in self.high_risk_phrases:
                        if phrase.lower() in content:
                            risk_indicators.append(phrase)
                    
                    time.sleep(1)  # Be respectful
                    
            except requests.RequestException as e:
                logger.warning(f"Failed to fetch ToS at {tos_url}: {str(e)}")
        
        # Calculate sentiment and confidence
        sentiment, confidence = self._calculate_tos_sentiment(
            prohibited_keywords, allowed_keywords, risk_indicators, scraping_mentions
        )
        
        return ToSAnalysis(
            found=len(tos_urls) > 0,
            scraping_mentions=list(set(scraping_mentions)),
            prohibited_keywords=list(set(prohibited_keywords)),
            allowed_keywords=list(set(allowed_keywords)),
            risk_indicators=list(set(risk_indicators)),
            overall_sentiment=sentiment,
            confidence_score=confidence
        )

    def _find_tos_urls(self, url: str) -> List[str]:
        """Find Terms of Service URLs on the website"""
        tos_patterns = [
            r'/terms', r'/tos', r'/terms-of-service', r'/terms-of-use',
            r'/legal', r'/privacy', r'/conditions', r'/agreement',
            r'/user-agreement', r'/service-agreement'
        ]
        
        tos_urls = []
        
        try:
            # First, try to find ToS links on the main page
            response = self.session.get(url, timeout=10)
            
            if response.status_code == 200:
                content = response.text.lower()
                
                # Look for common ToS link patterns
                for pattern in tos_patterns:
                    matches = re.findall(rf'href=["\']([^"\']*{pattern}[^"\']*)["\']', content)
                    for match in matches:
                        full_url = urljoin(url, match)
                        if full_url not in tos_urls:
                            tos_urls.append(full_url)
                
                # Also try common ToS URLs directly
                parsed_url = urlparse(url)
                base_url = f"{parsed_url.scheme}://{parsed_url.netloc}"
                
                common_tos_paths = [
                    '/terms', '/tos', '/terms-of-service', '/terms-of-use',
                    '/legal/terms', '/privacy-policy', '/conditions'
                ]
                
                for path in common_tos_paths:
                    tos_url = base_url + path
                    if tos_url not in tos_urls:
                        tos_urls.append(tos_url)
        
        except requests.RequestException as e:
            logger.warning(f"Failed to fetch main page for ToS discovery: {str(e)}")
        
        return tos_urls

    def _calculate_tos_sentiment(self, prohibited: List[str], allowed: List[str], 
                               risk_indicators: List[str], scraping_mentions: List[str]) -> Tuple[str, float]:
        """Calculate sentiment and confidence score for ToS analysis"""
        
        # Calculate base scores
        prohibited_score = len(prohibited) * 2
        allowed_score = len(allowed) * 1.5
        risk_score = len(risk_indicators) * 3
        mention_score = len(scraping_mentions) * 0.5
        
        total_score = prohibited_score + risk_score - allowed_score + mention_score
        
        # Determine sentiment
        if total_score >= 5:
            sentiment = "negative"
        elif total_score <= -2:
            sentiment = "positive"
        else:
            sentiment = "neutral"
        
        # Calculate confidence based on amount of content analyzed
        total_indicators = len(prohibited) + len(allowed) + len(risk_indicators) + len(scraping_mentions)
        confidence = min(1.0, total_indicators / 10.0)  # Cap at 1.0
        
        return sentiment, confidence

    def _calculate_risk_score(self, robots: RobotsAnalysis, tos: ToSAnalysis) -> int:
        """Calculate overall risk score (0-100)"""
        score = 0
        
        # Robots.txt analysis (40% weight)
        if not robots.user_agent_allowed:
            score += 40
        elif not robots.accessible:
            score += 10  # Minor penalty for inaccessible robots.txt
        
        if robots.disallowed_paths:
            score += min(20, len(robots.disallowed_paths) * 2)
        
        if robots.crawl_delay and robots.crawl_delay > 5:
            score += 10
        
        # ToS analysis (60% weight)
        if tos.found:
            if tos.overall_sentiment == "negative":
                score += 60
            elif tos.overall_sentiment == "neutral":
                score += 30
            else:  # positive
                score += 10
            
            # Additional penalties for high-risk indicators
            score += len(tos.risk_indicators) * 5
            score += len(tos.prohibited_keywords) * 3
            
            # Bonuses for allowed keywords
            score -= len(tos.allowed_keywords) * 2
        
        else:
            # No ToS found - moderate risk
            score += 25
        
        return max(0, min(100, score))

    def _determine_risk_level(self, risk_score: int) -> RiskLevel:
        """Determine risk level based on score"""
        if risk_score <= 30:
            return RiskLevel.GREEN
        elif risk_score <= 70:
            return RiskLevel.YELLOW
        else:
            return RiskLevel.RED

    def _generate_recommendations(self, robots: RobotsAnalysis, tos: ToSAnalysis, 
                                risk_level: RiskLevel) -> List[str]:
        """Generate recommendations based on analysis"""
        recommendations = []
        
        if risk_level == RiskLevel.RED:
            recommendations.append("🚨 HIGH RISK: Scraping is likely prohibited. Consider alternative data sources.")
            recommendations.append("Review the Terms of Service carefully before proceeding.")
            recommendations.append("Consider reaching out to the website owner for permission.")
        
        elif risk_level == RiskLevel.YELLOW:
            recommendations.append("⚠️ MEDIUM RISK: Proceed with caution and respect rate limits.")
            recommendations.append("Implement proper delays between requests.")
            recommendations.append("Monitor for any changes in Terms of Service.")
        
        else:  # GREEN
            recommendations.append("✅ LOW RISK: Scraping appears to be allowed.")
            recommendations.append("Still implement respectful scraping practices.")
            recommendations.append("Monitor robots.txt for any changes.")
        
        # Specific recommendations based on analysis
        if not robots.user_agent_allowed:
            recommendations.append("Your user agent is not allowed by robots.txt.")
        
        if robots.crawl_delay:
            recommendations.append(f"Respect crawl delay of {robots.crawl_delay} seconds.")
        
        if robots.disallowed_paths:
            recommendations.append(f"Avoid scraping {len(robots.disallowed_paths)} disallowed paths.")
        
        if tos.prohibited_keywords:
            recommendations.append(f"ToS contains {len(tos.prohibited_keywords)} prohibited keywords.")
        
        return recommendations

    def print_report(self, report: ComplianceReport) -> None:
        """Print a formatted compliance report"""
        print("\n" + "="*80)
        print(f"SCRAPING COMPLIANCE ANALYSIS REPORT")
        print("="*80)
        print(f"URL: {report.url}")
        print(f"Analysis Date: {report.timestamp}")
        print(f"Risk Level: {report.risk_level.value.upper()}")
        print(f"Risk Score: {report.risk_score}/100")
        print()
        
        # Robots.txt Analysis
        print("🤖 ROBOTS.TXT ANALYSIS")
        print("-" * 40)
        print(f"Exists: {'✅' if report.robots_analysis.exists else '❌'}")
        print(f"Accessible: {'✅' if report.robots_analysis.accessible else '❌'}")
        print(f"User Agent Allowed: {'✅' if report.robots_analysis.user_agent_allowed else '❌'}")
        if report.robots_analysis.crawl_delay:
            print(f"Crawl Delay: {report.robots_analysis.crawl_delay} seconds")
        if report.robots_analysis.disallowed_paths:
            print(f"Disallowed Paths: {len(report.robots_analysis.disallowed_paths)}")
            for path in report.robots_analysis.disallowed_paths[:5]:
                print(f"  - {path}")
        if report.robots_analysis.issues:
            print(f"Issues: {', '.join(report.robots_analysis.issues)}")
        print()
        
        # ToS Analysis
        print("📜 TERMS OF SERVICE ANALYSIS")
        print("-" * 40)
        print(f"Found: {'✅' if report.tos_analysis.found else '❌'}")
        print(f"Sentiment: {report.tos_analysis.overall_sentiment}")
        print(f"Confidence: {report.tos_analysis.confidence_score:.2f}")
        
        if report.tos_analysis.scraping_mentions:
            print(f"Scraping Mentions: {len(report.tos_analysis.scraping_mentions)}")
        
        if report.tos_analysis.prohibited_keywords:
            print(f"Prohibited Keywords: {', '.join(report.tos_analysis.prohibited_keywords[:5])}")
        
        if report.tos_analysis.allowed_keywords:
            print(f"Allowed Keywords: {', '.join(report.tos_analysis.allowed_keywords[:5])}")
        
        if report.tos_analysis.risk_indicators:
            print(f"Risk Indicators: {', '.join(report.tos_analysis.risk_indicators[:5])}")
        print()
        
        # Recommendations
        print("💡 RECOMMENDATIONS")
        print("-" * 40)
        for i, rec in enumerate(report.recommendations, 1):
            print(f"{i}. {rec}")
        print()
        
        print("="*80)

    def save_report(self, report: ComplianceReport, filename: str = None) -> str:
        """Save report to JSON file"""
        if not filename:
            timestamp = time.strftime("%Y%m%d_%H%M%S")
            domain = urlparse(report.url).netloc
            filename = f"compliance_report_{domain}_{timestamp}.json"
        
        # Convert to dict for JSON serialization
        report_dict = {
            'url': report.url,
            'timestamp': report.timestamp,
            'risk_score': report.risk_score,
            'risk_level': report.risk_level.value,
            'robots_analysis': {
                'exists': report.robots_analysis.exists,
                'accessible': report.robots_analysis.accessible,
                'user_agent_allowed': report.robots_analysis.user_agent_allowed,
                'crawl_delay': report.robots_analysis.crawl_delay,
                'disallowed_paths': report.robots_analysis.disallowed_paths,
                'sitemap_urls': report.robots_analysis.sitemap_urls,
                'issues': report.robots_analysis.issues
            },
            'tos_analysis': {
                'found': report.tos_analysis.found,
                'scraping_mentions': report.tos_analysis.scraping_mentions,
                'prohibited_keywords': report.tos_analysis.prohibited_keywords,
                'allowed_keywords': report.tos_analysis.allowed_keywords,
                'risk_indicators': report.tos_analysis.risk_indicators,
                'overall_sentiment': report.tos_analysis.overall_sentiment,
                'confidence_score': report.tos_analysis.confidence_score
            },
            'recommendations': report.recommendations
        }
        
        with open(filename, 'w') as f:
            json.dump(report_dict, f, indent=2)
        
        logger.info(f"Report saved to: {filename}")
        return filename 