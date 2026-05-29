"""ATS-specific scrapers for extracting job listings."""

import requests
import json
import time
import random
from typing import List, Dict, Optional
from bs4 import BeautifulSoup


class ATSScraper:
    """Base class for ATS scrapers with rate limiting."""
    
    def __init__(self, min_delay: float = 2.0, max_delay: float = 5.0):
        """Initialize scraper with rate limiting.
        
        Args:
            min_delay: Minimum delay between requests in seconds
            max_delay: Maximum delay between requests in seconds
        """
        self.min_delay = min_delay
        self.max_delay = max_delay
        self.last_request_time = 0
    
    def _rate_limit(self):
        """Apply rate limiting between requests."""
        current_time = time.time()
        time_since_last = current_time - self.last_request_time
        
        if time_since_last < self.min_delay:
            sleep_time = self.min_delay - time_since_last
            time.sleep(sleep_time)
        
        # Add random jitter
        jitter = random.uniform(0, self.max_delay - self.min_delay)
        time.sleep(jitter)
        
        self.last_request_time = time.time()
    
    def _fetch_url(self, url: str, headers: Optional[Dict] = None) -> Optional[requests.Response]:
        """Fetch URL with rate limiting and error handling.
        
        Args:
            url: URL to fetch
            headers: Optional request headers
            
        Returns:
            Response object or None on failure
        """
        self._rate_limit()
        
        default_headers = {
            "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        }
        
        if headers:
            default_headers.update(headers)
        
        try:
            response = requests.get(url, headers=default_headers, timeout=30)
            response.raise_for_status()
            return response
        except requests.exceptions.RequestException as e:
            print(f"Failed to fetch {url}: {e}")
            return None


class AshbyScraper(ATSScraper):
    """Scraper for Ashby ATS boards."""
    
    def scrape_jobs(self, company_identifier: str) -> List[Dict]:
        """Scrape jobs from Ashby board.
        
        Args:
            company_identifier: Company identifier (e.g., 'notion')
            
        Returns:
            List of job dicts
        """
        # Ashby provides JSON API at /api/jobs
        url = f"https://jobs.ashbyhq.com/{company_identifier}/api/jobs"
        
        response = self._fetch_url(url)
        if not response:
            return []
        
        try:
            data = response.json()
            jobs = []
            
            for job in data.get("jobs", []):
                job_data = {
                    "title": job.get("title"),
                    "location": job.get("location", {}).get("name"),
                    "department": job.get("department", {}).get("name"),
                    "url": f"https://jobs.ashbyhq.com/{company_identifier}/job/{job.get('id')}",
                    "employment_type": job.get("employmentType"),
                    "remote": job.get("location", {}).get("type") == "remote",
                    "ats_type": "ashby",
                    "company_identifier": company_identifier,
                }
                jobs.append(job_data)
            
            return jobs
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Failed to parse Ashby response: {e}")
            return []


class GreenhouseScraper(ATSScraper):
    """Scraper for Greenhouse ATS boards."""
    
    def scrape_jobs(self, company_identifier: str) -> List[Dict]:
        """Scrape jobs from Greenhouse board.
        
        Args:
            company_identifier: Company identifier (e.g., 'stripe')
            
        Returns:
            List of job dicts
        """
        # Greenhouse provides JSON API at /jobs
        url = f"https://boards.greenhouse.io/{company_identifier}/jobs"
        
        response = self._fetch_url(url)
        if not response:
            return []
        
        try:
            data = response.json()
            jobs = []
            
            for job in data.get("jobs", []):
                # Extract location info
                location = job.get("location", {}).get("name") if job.get("location") else job.get("location_name")
                
                # Determine if remote
                remote = False
                if location:
                    remote = "remote" in location.lower()
                
                job_data = {
                    "title": job.get("title"),
                    "location": location,
                    "department": job.get("departments", [{}])[0].get("name") if job.get("departments") else None,
                    "url": job.get("absolute_url"),
                    "employment_type": None,  # Greenhouse doesn't always provide this
                    "remote": remote,
                    "ats_type": "greenhouse",
                    "company_identifier": company_identifier,
                }
                jobs.append(job_data)
            
            return jobs
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Failed to parse Greenhouse response: {e}")
            return []


class LeverScraper(ATSScraper):
    """Scraper for Lever ATS boards."""
    
    def scrape_jobs(self, company_identifier: str) -> List[Dict]:
        """Scrape jobs from Lever board.
        
        Args:
            company_identifier: Company identifier (e.g., 'uber')
            
        Returns:
            List of job dicts
        """
        # Lever provides JSON API at /api/jobs
        url = f"https://jobs.lever.co/{company_identifier}/api/jobs"
        
        response = self._fetch_url(url)
        if not response:
            return []
        
        try:
            data = response.json()
            jobs = []
            
            for job in data:
                # Extract location info
                categories = job.get("categories", {})
                location = categories.get("location") if categories else None
                department = categories.get("department") if categories else None
                
                # Determine if remote
                remote = False
                if location and isinstance(location, str):
                    remote = "remote" in location.lower()
                elif location and isinstance(location, dict):
                    remote = location.get("type") == "remote"
                
                job_data = {
                    "title": job.get("title"),
                    "location": location if isinstance(location, str) else location.get("name") if isinstance(location, dict) else None,
                    "department": department if isinstance(department, str) else department.get("name") if isinstance(department, dict) else None,
                    "url": f"https://jobs.lever.co/{company_identifier}/view/{job.get('id')}",
                    "employment_type": job.get("workType"),
                    "remote": remote,
                    "ats_type": "lever",
                    "company_identifier": company_identifier,
                }
                jobs.append(job_data)
            
            return jobs
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Failed to parse Lever response: {e}")
            return []


class WorkableScraper(ATSScraper):
    """Scraper for Workable ATS boards."""
    
    def scrape_jobs(self, company_identifier: str) -> List[Dict]:
        """Scrape jobs from Workable board.
        
        Args:
            company_identifier: Company identifier (e.g., 'acme-corp')
            
        Returns:
            List of job dicts
        """
        # Workable provides JSON API at /jobs
        url = f"https://apply.workable.com/{company_identifier}/jobs"
        
        response = self._fetch_url(url)
        if not response:
            return []
        
        try:
            data = response.json()
            jobs = []
            
            for job in data.get("jobs", []):
                # Extract location info
                location = job.get("location", {}).get("country") if job.get("location") else None
                
                # Determine if remote
                remote = False
                if job.get("workplace"):
                    remote = job.get("workplace") == "remote"
                
                job_data = {
                    "title": job.get("title"),
                    "location": location,
                    "department": job.get("department"),
                    "url": f"https://apply.workable.com/{company_identifier}/j/{job.get('shortcode')}",
                    "employment_type": job.get("employment_type"),
                    "remote": remote,
                    "ats_type": "workable",
                    "company_identifier": company_identifier,
                }
                jobs.append(job_data)
            
            return jobs
            
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Failed to parse Workable response: {e}")
            return []


def scrape_ats_jobs(
    company_identifier: str,
    ats_type: str,
    min_delay: float = 2.0,
    max_delay: float = 5.0
) -> List[Dict]:
    """Scrape jobs from ATS board based on type.
    
    Args:
        company_identifier: Company identifier
        ats_type: ATS type (ashby, greenhouse, lever, workable)
        min_delay: Minimum delay between requests
        max_delay: Maximum delay between requests
        
    Returns:
        List of job dicts
    """
    scrapers = {
        "ashby": AshbyScraper,
        "greenhouse": GreenhouseScraper,
        "lever": LeverScraper,
        "workable": WorkableScraper,
    }
    
    scraper_class = scrapers.get(ats_type)
    if not scraper_class:
        print(f"Unsupported ATS type: {ats_type}")
        return []
    
    scraper = scraper_class(min_delay=min_delay, max_delay=max_delay)
    return scraper.scrape_jobs(company_identifier)
