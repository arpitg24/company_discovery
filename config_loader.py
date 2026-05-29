"""Configuration loader for ATS discovery system."""

import json
import os
from typing import Dict, List, Optional


class Config:
    """Configuration class for ATS discovery system."""
    
    def __init__(self, config_path: str = "config.json"):
        """Load configuration from JSON file.
        
        Args:
            config_path: Path to config.json file
        """
        self.config_path = config_path
        self.config = self._load_config()
    
    def _load_config(self) -> Dict:
        """Load configuration from file.
        
        Returns:
            Configuration dict
        """
        if not os.path.exists(self.config_path):
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, "r") as f:
            return json.load(f)
    
    @property
    def google_api_key(self) -> str:
        """Get Google API key."""
        return self.config.get("google_api_key", "")
    
    @property
    def search_engine_id(self) -> str:
        """Get Search Engine ID."""
        return self.config.get("search_engine_id", "")
    
    @property
    def daily_search_limit(self) -> int:
        """Get daily search limit."""
        return self.config.get("daily_search_limit", 50)
    
    @property
    def max_results_per_query(self) -> int:
        """Get max results per query."""
        return self.config.get("max_results_per_query", 20)
    
    @property
    def min_delay_seconds(self) -> float:
        """Get minimum delay between requests."""
        return float(self.config.get("min_delay_seconds", 2))
    
    @property
    def max_delay_seconds(self) -> float:
        """Get maximum delay between requests."""
        return float(self.config.get("max_delay_seconds", 5))
    
    @property
    def search_keywords(self) -> List[str]:
        """Get search keywords for Google queries."""
        return self.config.get("search_keywords", [
            "software engineer",
            "backend engineer",
            "frontend engineer",
            "data engineer",
            "machine learning engineer",
            "AI engineer",
            "India software engineer",
            "India AI engineer"
        ])
    
    def validate(self) -> bool:
        """Validate configuration.
        
        Returns:
            True if valid, raises exception otherwise
        """
        # Google API credentials no longer required (using Playwright)
        # if not self.google_api_key:
        #     raise ValueError("google_api_key is required in config")
        # 
        # if not self.search_engine_id:
        #     raise ValueError("search_engine_id is required in config")
        
        if self.daily_search_limit <= 0:
            raise ValueError("daily_search_limit must be positive")
        
        if self.max_results_per_query <= 0:
            raise ValueError("max_results_per_query must be positive")
        
        if self.min_delay_seconds < 0:
            raise ValueError("min_delay_seconds must be non-negative")
        
        if self.max_delay_seconds < self.min_delay_seconds:
            raise ValueError("max_delay_seconds must be >= min_delay_seconds")
        
        return True
    
    def get_search_queries(self) -> List[str]:
        """Generate search queries from configuration.
        
        Returns:
            List of search queries for Google Custom Search
        """
        queries = []
        
        # Generate queries for each ATS
        ats_domains = [
            "site:jobs.ashbyhq.com",
            "site:boards.greenhouse.io",
            "site:jobs.lever.co",
            "site:apply.workable.com"
        ]
        
        # Combine ATS domains with keywords
        for ats_domain in ats_domains:
            for keyword in self.search_keywords:
                queries.append(f'{ats_domain} "{keyword}"')
        
        return queries
    
    def __repr__(self) -> str:
        """String representation of config (sanitized)."""
        return (
            f"Config(daily_search_limit={self.daily_search_limit}, "
            f"max_results_per_query={self.max_results_per_query}, "
            f"min_delay_seconds={self.min_delay_seconds}, "
            f"max_delay_seconds={self.max_delay_seconds}, "
            f"search_keywords={len(self.search_keywords)})"
        )
