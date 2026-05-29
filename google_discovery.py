"""Google discovery module for finding companies from ATS-specific searches."""

from typing import List, Dict, Optional
import requests
import time
import random
from ats_detector import detect_ats, extract_ats_identifier, build_careers_url, ATSType
from url_normalizer import normalize_url


class GoogleSearchAPI:
    """Google Programmable Search Engine API client."""
    
    def __init__(self, api_key: str, search_engine_id: str):
        """Initialize Google Search API client.
        
        Args:
            api_key: Google API key
            search_engine_id: Custom Search Engine ID
        """
        self.api_key = api_key
        self.search_engine_id = search_engine_id
        self.base_url = "https://www.googleapis.com/customsearch/v1"
        self.daily_quota_used = 0
        self.daily_limit = 100  # Free tier limit
    
    def search(
        self,
        query: str,
        num_results: int = 10,
        start_index: int = 1,
        retry_count: int = 3,
        delay_range: tuple = (5, 10)
    ) -> List[Dict]:
        """Search Google Custom Search API.
        
        Args:
            query: Search query
            num_results: Number of results per request (max 10)
            start_index: Start index for pagination
            retry_count: Number of retries on failure
            delay_range: Random delay range between requests (min, max) seconds
            
        Returns:
            List of search result dicts with 'link' and 'title'
        """
        if self.daily_quota_used >= self.daily_limit:
            print(f"Daily quota exhausted: {self.daily_quota_used}/{self.daily_limit}")
            return []
        
        params = {
            "key": self.api_key,
            "cx": self.search_engine_id,
            "q": query,
            "num": min(num_results, 10),
            "start": start_index,
        }
        
        for attempt in range(retry_count):
            try:
                # Rate limiting delay
                if attempt > 0 or self.daily_quota_used > 0:
                    delay = random.uniform(*delay_range)
                    time.sleep(delay)
                
                response = requests.get(self.base_url, params=params, timeout=30)
                response.raise_for_status()
                
                data = response.json()
                
                # Update quota tracking
                self.daily_quota_used += 1
                
                # Extract results
                results = []
                for item in data.get("items", []):
                    results.append({
                        "link": item.get("link"),
                        "title": item.get("title"),
                        "snippet": item.get("snippet"),
                    })
                
                return results
                
            except requests.exceptions.RequestException as e:
                if attempt == retry_count - 1:
                    print(f"Search failed after {retry_count} attempts: {e}")
                    return []
                
                # Exponential backoff
                backoff_delay = (2 ** attempt) + random.uniform(0, 1)
                print(f"Search attempt {attempt + 1} failed, retrying in {backoff_delay:.1f}s...")
                time.sleep(backoff_delay)
        
        return []
    
    def search_paginated(
        self,
        query: str,
        max_results: int = 50,
        delay_range: tuple = (5, 10)
    ) -> List[Dict]:
        """Search with pagination support.
        
        Args:
            query: Search query
            max_results: Maximum total results to fetch
            delay_range: Random delay range between requests
            
        Returns:
            List of all search results
        """
        all_results = []
        results_per_page = 10
        
        for start_index in range(1, max_results + 1, results_per_page):
            if self.daily_quota_used >= self.daily_limit:
                print(f"Daily quota exhausted at {self.daily_quota_used}/{self.daily_limit}")
                break
            
            results = self.search(
                query=query,
                num_results=results_per_page,
                start_index=start_index,
                delay_range=delay_range
            )
            
            if not results:
                break
            
            all_results.extend(results)
            
            # Stop if we got fewer results than requested (end of results)
            if len(results) < results_per_page:
                break
        
        return all_results


def extract_company_from_ats_url(url: str, source_query: str) -> Optional[Dict]:
    """Extract company information from an ATS URL.
    
    Args:
        url: ATS URL
        source_query: The search query that found this URL
        
    Returns:
        Company dict if valid ATS, None otherwise
    """
    # Normalize URL first
    normalized_url = normalize_url(url)
    
    ats_type = detect_ats(normalized_url)
    
    if not ats_type:
        return None
    
    identifier = extract_ats_identifier(normalized_url, ats_type)
    
    if not identifier:
        return None
    
    # Extract company name from identifier (simple heuristic)
    company_name = identifier.replace("-", " ").title()
    
    return {
        "company_name": company_name,
        "domain": None,  # Would need domain resolution
        "ats_type": ats_type,
        "ats_identifier": identifier,
        "careers_url": build_careers_url(ats_type, identifier),
        "discovered_from": "google",
        "source_query": source_query,
        "discovered_at": None,  # Will be set by caller
    }


def discover_companies_from_google(
    queries: List[str],
    api_key: str,
    search_engine_id: str,
    max_results_per_query: int = 20,
    delay_range: tuple = (5, 10)
) -> List[Dict]:
    """Discover companies from Google Custom Search API queries.
    
    Args:
        queries: List of search queries
        api_key: Google API key
        search_engine_id: Custom Search Engine ID
        max_results_per_query: Max results per query
        delay_range: Random delay range between requests
        
    Returns:
        List of company dicts
    """
    import datetime
    
    api = GoogleSearchAPI(api_key, search_engine_id)
    companies = []
    seen_urls = set()
    
    for query in queries:
        print(f"Searching for: {query}")
        
        results = api.search_paginated(
            query=query,
            max_results=max_results_per_query,
            delay_range=delay_range
        )
        
        print(f"Found {len(results)} results for query: {query}")
        
        for result in results:
            url = result["link"]
            
            # Normalize and deduplicate
            normalized_url = normalize_url(url)
            
            if normalized_url in seen_urls:
                continue
            
            seen_urls.add(normalized_url)
            
            company = extract_company_from_ats_url(normalized_url, query)
            if company:
                company["discovered_at"] = datetime.datetime.now().isoformat()
                companies.append(company)
    
    print(f"Discovered {len(companies)} unique companies from {len(queries)} queries")
    print(f"API quota used: {api.daily_quota_used}/{api.daily_limit}")
    
    return companies
