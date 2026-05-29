"""Main discovery engine for company registry."""

import json
from typing import List, Dict
from linkedin_discovery import discover_companies_from_linkedin
from google_discovery import discover_companies_from_google
from google_search_playwright import discover_companies_from_google_playwright, GoogleSearchConfig
from deduplicator import deduplicate_companies


class DiscoveryEngine:
    """Main engine for discovering companies and their ATS pages."""
    
    def __init__(self):
        self.companies: List[Dict] = []
    
    def discover_from_linkedin(self, queries: List[str]) -> List[Dict]:
        """Discover companies from LinkedIn job searches.
        
        Args:
            queries: List of LinkedIn job search queries
            
        Returns:
            List of discovered companies
        """
        companies = discover_companies_from_linkedin(queries)
        self.companies.extend(companies)
        return companies
    
    def discover_from_google(self, queries: List[str]) -> List[Dict]:
        """Discover companies from Google searches using API.
        
        Args:
            queries: List of Google search queries
            
        Returns:
            List of discovered companies
        """
        companies = discover_companies_from_google(queries)
        self.companies.extend(companies)
        return companies
    
    def discover_from_google_playwright(self, queries: List[str], config: GoogleSearchConfig = None) -> List[Dict]:
        """Discover companies from Google searches using Playwright.
        
        Args:
            queries: List of Google search queries
            config: Optional GoogleSearchConfig instance
            
        Returns:
            List of discovered companies
        """
        companies = discover_companies_from_google_playwright(queries, config)
        self.companies.extend(companies)
        return companies
    
    def deduplicate(self) -> List[Dict]:
        """Deduplicate all discovered companies.
        
        Returns:
            Deduplicated list of companies
        """
        self.companies = deduplicate_companies(self.companies)
        return self.companies
    
    def get_companies(self) -> List[Dict]:
        """Get all discovered companies.
        
        Returns:
            List of all companies
        """
        return self.companies
    
    def to_json(self, indent: int = 2) -> str:
        """Export companies to JSON.
        
        Args:
            indent: JSON indentation level
            
        Returns:
            JSON string
        """
        return json.dumps(self.companies, indent=indent)
    
    def save_to_file(self, filepath: str) -> None:
        """Save companies to JSON file.
        
        Args:
            filepath: Path to save JSON file
        """
        with open(filepath, "w") as f:
            f.write(self.to_json())


def run_discovery(
    linkedin_queries: List[str] = None,
    google_queries: List[str] = None,
    google_use_playwright: bool = False,
    google_config: GoogleSearchConfig = None,
    output_file: str = None,
) -> List[Dict]:
    """Run complete discovery pipeline.
    
    Args:
        linkedin_queries: Optional LinkedIn job search queries
        google_queries: Optional Google search queries
        google_use_playwright: Use Playwright instead of API for Google searches
        google_config: Optional GoogleSearchConfig for Playwright mode
        output_file: Optional file path to save results
        
    Returns:
        List of discovered companies
    """
    engine = DiscoveryEngine()
    
    if linkedin_queries:
        engine.discover_from_linkedin(linkedin_queries)
    
    if google_queries:
        if google_use_playwright:
            engine.discover_from_google_playwright(google_queries, google_config)
        else:
            engine.discover_from_google(google_queries)
    
    engine.deduplicate()
    
    if output_file:
        engine.save_to_file(output_file)
    
    return engine.get_companies()


if __name__ == "__main__":
    # Example usage
    linkedin_queries = [
        "Applied AI Engineer India",
        "Backend Engineer India",
        "Platform Engineer Bengaluru",
        "ML Infrastructure Engineer India",
    ]
    
    google_queries = [
        'site:jobs.ashbyhq.com "India"',
        'site:jobs.ashbyhq.com "Backend Engineer"',
        'site:jobs.ashbyhq.com "Applied AI"',
    ]
    
    companies = run_discovery(
        linkedin_queries=linkedin_queries,
        google_queries=google_queries,
        output_file="companies.json",
    )
    
    print(json.dumps(companies, indent=2))
