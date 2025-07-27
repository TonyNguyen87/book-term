"""
Scraper Compliance Integration

This module provides integration utilities to use the compliance analyzer
with the existing scraper framework to ensure ethical scraping practices.
"""

import time
from typing import Optional, Dict, Any
from utils.compliance_analyzer import ScrapingComplianceAnalyzer, RiskLevel, ComplianceReport
from utils.logger import get_logger

logger = get_logger(__name__)


class ComplianceAwareScraper:
    """
    A wrapper class that adds compliance checking to scrapers
    """
    
    def __init__(self, user_agent: str = "ComplianceAwareScraper/1.0"):
        self.compliance_analyzer = ScrapingComplianceAnalyzer(user_agent=user_agent)
        self.compliance_cache: Dict[str, ComplianceReport] = {}
        self.logger = get_logger(__name__)
    
    def check_compliance(self, url: str, force_refresh: bool = False) -> Optional[ComplianceReport]:
        """
        Check compliance for a URL, with caching support
        
        Args:
            url: The URL to check
            force_refresh: Whether to ignore cache and re-check
            
        Returns:
            ComplianceReport or None if check failed
        """
        if not force_refresh and url in self.compliance_cache:
            self.logger.info(f"Using cached compliance report for {url}")
            return self.compliance_cache[url]
        
        try:
            self.logger.info(f"Checking compliance for {url}")
            report = self.compliance_analyzer.analyze_site(url)
            self.compliance_cache[url] = report
            return report
        except Exception as e:
            self.logger.error(f"Failed to check compliance for {url}: {str(e)}")
            return None
    
    def can_scrape(self, url: str, risk_threshold: RiskLevel = RiskLevel.YELLOW) -> bool:
        """
        Check if scraping is allowed based on compliance analysis
        
        Args:
            url: The URL to check
            risk_threshold: Maximum acceptable risk level
            
        Returns:
            True if scraping is allowed, False otherwise
        """
        report = self.check_compliance(url)
        if not report:
            self.logger.warning(f"Could not determine compliance for {url}, assuming high risk")
            return False
        
        # Convert risk levels to numeric values for comparison
        risk_values = {
            RiskLevel.GREEN: 1,
            RiskLevel.YELLOW: 2,
            RiskLevel.RED: 3
        }
        
        current_risk = risk_values[report.risk_level]
        threshold_risk = risk_values[risk_threshold]
        
        can_scrape = current_risk <= threshold_risk
        
        if can_scrape:
            self.logger.info(f"✅ Scraping allowed for {url} (risk: {report.risk_level.value})")
        else:
            self.logger.warning(f"🚨 Scraping not recommended for {url} (risk: {report.risk_level.value})")
        
        return can_scrape
    
    def get_scraping_delay(self, url: str) -> float:
        """
        Get recommended delay between requests based on robots.txt
        
        Args:
            url: The URL to check
            
        Returns:
            Recommended delay in seconds
        """
        report = self.check_compliance(url)
        if not report or not report.robots_analysis.crawl_delay:
            return 1.0  # Default delay
        
        return report.robots_analysis.crawl_delay
    
    def get_disallowed_paths(self, url: str) -> list:
        """
        Get list of disallowed paths from robots.txt
        
        Args:
            url: The URL to check
            
        Returns:
            List of disallowed paths
        """
        report = self.check_compliance(url)
        if not report:
            return []
        
        return report.robots_analysis.disallowed_paths
    
    def print_compliance_summary(self, url: str) -> None:
        """
        Print a compliance summary for a URL
        
        Args:
            url: The URL to summarize
        """
        report = self.check_compliance(url)
        if not report:
            print(f"❌ Could not analyze compliance for {url}")
            return
        
        self.compliance_analyzer.print_report(report)


def compliance_decorator(risk_threshold: RiskLevel = RiskLevel.YELLOW):
    """
    Decorator to add compliance checking to scraper methods
    
    Usage:
        @compliance_decorator(RiskLevel.GREEN)
        def scrape_website(self, url):
            # scraping code here
            pass
    """
    def decorator(func):
        def wrapper(self, url, *args, **kwargs):
            # Check if the scraper has compliance checking
            if hasattr(self, 'compliance_checker'):
                if not self.compliance_checker.can_scrape(url, risk_threshold):
                    logger.warning(f"Scraping blocked for {url} due to compliance issues")
                    return None
            
            # Add delay if compliance checker is available
            if hasattr(self, 'compliance_checker'):
                delay = self.compliance_checker.get_scraping_delay(url)
                if delay > 0:
                    logger.info(f"Waiting {delay}s before scraping {url}")
                    time.sleep(delay)
            
            return func(self, url, *args, **kwargs)
        return wrapper
    return decorator


def validate_url_for_scraping(url: str, user_agent: str = "Scraper/1.0") -> Dict[str, Any]:
    """
    Validate a URL for scraping and return detailed results
    
    Args:
        url: The URL to validate
        user_agent: User agent string to use
        
    Returns:
        Dictionary with validation results
    """
    analyzer = ScrapingComplianceAnalyzer(user_agent=user_agent)
    
    try:
        report = analyzer.analyze_site(url)
        
        return {
            'url': url,
            'can_scrape': report.risk_level.value in ['green', 'yellow'],
            'risk_level': report.risk_level.value,
            'risk_score': report.risk_score,
            'recommended_delay': report.robots_analysis.crawl_delay or 1.0,
            'disallowed_paths': report.robots_analysis.disallowed_paths,
            'recommendations': report.recommendations,
            'report': report
        }
    except Exception as e:
        logger.error(f"Failed to validate {url}: {str(e)}")
        return {
            'url': url,
            'can_scrape': False,
            'error': str(e),
            'risk_level': 'unknown',
            'risk_score': 100,
            'recommended_delay': 5.0,
            'disallowed_paths': [],
            'recommendations': ['Error during compliance check - proceed with extreme caution']
        }


# Example integration with existing scraper classes
class ComplianceAwareBaseScraper:
    """
    Base class that adds compliance checking to scrapers
    """
    
    def __init__(self, user_agent: str = None):
        self.compliance_checker = ComplianceAwareScraper(user_agent or "ComplianceAwareScraper/1.0")
        self.logger = get_logger(self.__class__.__name__)
    
    def pre_scrape_check(self, url: str) -> bool:
        """
        Perform compliance check before scraping
        
        Args:
            url: The URL to check
            
        Returns:
            True if scraping is allowed
        """
        return self.compliance_checker.can_scrape(url)
    
    def get_respectful_delay(self, url: str) -> float:
        """
        Get delay that respects robots.txt
        
        Args:
            url: The URL to check
            
        Returns:
            Recommended delay in seconds
        """
        return self.compliance_checker.get_scraping_delay(url)
    
    def is_path_allowed(self, url: str, path: str) -> bool:
        """
        Check if a specific path is allowed by robots.txt
        
        Args:
            url: The base URL
            path: The path to check
            
        Returns:
            True if path is allowed
        """
        disallowed_paths = self.compliance_checker.get_disallowed_paths(url)
        
        for disallowed in disallowed_paths:
            if path.startswith(disallowed) or path.endswith(disallowed):
                return False
        
        return True
    
    def scrape_with_compliance(self, url: str, *args, **kwargs):
        """
        Scrape with compliance checking
        
        Args:
            url: The URL to scrape
            *args, **kwargs: Additional arguments for scraping
            
        Returns:
            Scraping results or None if blocked
        """
        if not self.pre_scrape_check(url):
            self.logger.warning(f"Scraping blocked for {url} due to compliance issues")
            return None
        
        # Add respectful delay
        delay = self.get_respectful_delay(url)
        if delay > 0:
            self.logger.info(f"Waiting {delay}s before scraping {url}")
            time.sleep(delay)
        
        # Perform actual scraping (to be implemented by subclasses)
        return self._perform_scraping(url, *args, **kwargs)
    
    def _perform_scraping(self, url: str, *args, **kwargs):
        """
        Override this method in subclasses to implement actual scraping
        
        Args:
            url: The URL to scrape
            *args, **kwargs: Additional arguments
            
        Returns:
            Scraping results
        """
        raise NotImplementedError("Subclasses must implement _perform_scraping") 