"""Main entry point for ATS hiring discovery system."""

import json
import sys
from typing import List, Dict
from config_loader import Config
from google_search_playwright import discover_companies_from_google_playwright, GoogleSearchConfig
from ats_scraper import scrape_ats_jobs
from deduplicator import deduplicate_companies


def main():
    """Run the ATS discovery pipeline."""
    # Load configuration
    try:
        config = Config("config.json")
        print(f"Loaded configuration: {config}")
    except FileNotFoundError:
        print("Error: config.json not found. Please create it.")
        print("Note: Google API credentials no longer required - using Playwright instead.")
        sys.exit(1)
    except ValueError as e:
        print(f"Configuration error: {e}")
        sys.exit(1)
    
    # Step 1: Discover companies using Google Search with Playwright
    print("\n=== Step 1: Discovering companies via Google Search (Playwright) ===")
    queries = config.get_search_queries()
    print(f"Generated {len(queries)} search queries")
    
    # Limit queries based on daily limit
    max_queries = config.daily_search_limit
    if len(queries) > max_queries:
        queries = queries[:max_queries]
        print(f"Limited to {max_queries} queries based on daily_search_limit")
    
    # Configure Playwright scraper
    google_config = GoogleSearchConfig(
        headless=False,  # Use visible browser like LinkedIn scraper
        max_searches_per_day=config.daily_search_limit,
        max_results_per_search=config.max_results_per_query,
        min_search_interval=int(config.min_delay_seconds * 60),  # Convert to minutes
        max_search_interval=int(config.max_delay_seconds * 60),
        active_hour_start=0,  # Allow any hour for testing
        active_hour_end=23,  # Allow any hour for testing
    )
    
    try:
        companies = discover_companies_from_google_playwright(
            queries=queries,
            config=google_config,
            max_results_per_query=config.max_results_per_query
        )
    except RuntimeError as e:
        print(f"Error: {e}")
        print("Cannot run discovery at this time. Please check active hours configuration.")
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected error during discovery: {e}")
        sys.exit(1)
    
    if not companies:
        print("No companies discovered. Exiting.")
        sys.exit(0)
    
    print(f"\nDiscovered {len(companies)} unique ATS boards")
    
    # Step 2: Deduplicate companies
    print("\n=== Step 2: Deduplicating companies ===")
    companies = deduplicate_companies(companies)
    print(f"After deduplication: {len(companies)} companies")
    
    # Step 3: Scrape jobs from each ATS board
    print("\n=== Step 3: Scraping jobs from ATS boards ===")
    all_jobs = []
    
    for company in companies:
        ats_type = company["ats_type"]
        identifier = company["ats_identifier"]
        company_name = company["company_name"]
        
        print(f"\nScraping {company_name} ({ats_type})...")
        
        jobs = scrape_ats_jobs(
            company_identifier=identifier,
            ats_type=ats_type,
            min_delay=config.min_delay_seconds,
            max_delay=config.max_delay_seconds
        )
        
        if jobs:
            print(f"  Found {len(jobs)} jobs")
            all_jobs.extend(jobs)
        else:
            print(f"  No jobs found or scraping failed")
    
    print(f"\nTotal jobs scraped: {len(all_jobs)}")
    
    # Step 4: Save results
    print("\n=== Step 4: Saving results ===")
    
    # Save companies
    with open("discovered_companies.json", "w") as f:
        json.dump(companies, f, indent=2)
    print(f"Saved {len(companies)} companies to discovered_companies.json")
    
    # Save jobs (no filtering)
    with open("discovered_jobs.json", "w") as f:
        json.dump(all_jobs, f, indent=2)
    print(f"Saved {len(all_jobs)} jobs to discovered_jobs.json")
    
    # Print summary
    print("\n=== Summary ===")
    print(f"Companies discovered: {len(companies)}")
    print(f"Jobs scraped: {len(all_jobs)}")
    
    # Print job breakdown by ATS
    ats_breakdown = {}
    for job in all_jobs:
        ats_type = job.get("ats_type")
        ats_breakdown[ats_type] = ats_breakdown.get(ats_type, 0) + 1
    
    print("\nJobs by ATS:")
    for ats_type, count in ats_breakdown.items():
        print(f"  {ats_type}: {count}")


if __name__ == "__main__":
    main()
