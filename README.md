# ATS Hiring Discovery System

A low-cost ATS hiring discovery system in Python that discovers companies hiring through Ashby, Greenhouse, Lever, and Workable using Google Search with Playwright (no API required).

## Goal

Discover companies with ATS job boards and extract all their open positions. No filtering - just raw data.

## Features

- **Google Search with Playwright**: Uses browser automation for Google search with full `site:` operator support (no API required)
- **Anti-Blocking Measures**: Human-like delays, random behavior, CAPTCHA detection, and rate limit avoidance
- **ATS Detection**: Automatically detect Ashby, Greenhouse, Lever, and Workable
- **Direct JSON Scraping**: Scrapes ATS boards via JSON endpoints (no browser automation for scraping)
- **URL Normalization**: Normalizes and deduplicates ATS URLs
- **Rate Limiting**: Conservative delays and session management to avoid blocking
- **Configuration Support**: JSON-based configuration for easy customization

## Supported ATS Providers

- Ashby (jobs.ashbyhq.com)
- Greenhouse (boards.greenhouse.io)
- Lever (jobs.lever.co)
- Workable (apply.workable.com)

## Installation

```bash
# Install all dependencies
pip install -r requirements.txt

# Install Playwright browsers (required for Google search)
playwright install chromium
```

## Setup

### 1. Configure the System

Copy `config.json.example` to `config.json`:

```bash
cp config.json.example config.json
# Then edit config.json with your preferences
```

Edit `config.json`:

```json
{
  "google_api_key": "NO_LONGER_REQUIRED",
  "search_engine_id": "NO_LONGER_REQUIRED",
  "daily_search_limit": 20,
  "max_results_per_query": 10,
  "min_delay_seconds": 3,
  "max_delay_seconds": 5,
  "search_keywords": [
    "software engineer",
    "backend engineer",
    "frontend engineer",
    "data engineer",
    "machine learning engineer",
    "AI engineer",
    "India software engineer",
    "India AI engineer"
  ]
}
```

**Note**: Google API credentials are no longer required. The system uses Playwright to automate Google searches directly, which supports full `site:` operator functionality.

## Usage

Run the complete discovery pipeline:

```bash
python main.py
```

This will:
1. Discover ATS boards using Google Search with Playwright (browser automation)
2. Deduplicate discovered companies
3. Scrape all job listings from each ATS board
4. Save results to `discovered_companies.json` and `discovered_jobs.json`

### Module Usage

You can also use individual modules:

```python
from config_loader import Config
from google_search_playwright import discover_companies_from_google_playwright, GoogleSearchConfig
from ats_scraper import scrape_ats_jobs

# Load config
config = Config("config.json")

# Configure Playwright scraper
google_config = GoogleSearchConfig(
    headless=False,  # Start with visible browser for safety
    max_searches_per_day=20,
    max_results_per_search=10
)

# Discover companies
companies = discover_companies_from_google_playwright(
    queries=config.get_search_queries(),
    config=google_config,
    max_results_per_query=10
)

# Scrape jobs from a specific company
jobs = scrape_ats_jobs(
    company_identifier="notion",
    ats_type="ashby",
    min_delay=2.0,
    max_delay=5.0
)

# All jobs are returned - no filtering by default
```

## Output Format

### Companies Output (discovered_companies.json)

```json
[
  {
    "company_name": "Example AI",
    "domain": null,
    "ats_type": "ashby",
    "ats_identifier": "exampleai",
    "careers_url": "https://jobs.ashbyhq.com/exampleai",
    "discovered_from": "google",
    "source_query": "site:jobs.ashbyhq.com \"software engineer\"",
    "discovered_at": "2026-05-22T01:46:00.000000"
  }
]
```

### Jobs Output (discovered_jobs.json)

```json
[
  {
    "title": "Senior Software Engineer",
    "location": "San Francisco, CA",
    "department": "Engineering",
    "url": "https://jobs.ashbyhq.com/exampleai/job/12345",
    "employment_type": "Full-time",
    "remote": true,
    "ats_type": "ashby",
    "company_identifier": "exampleai"
  }
]
```

## Important Notes

- **Zero API Cost**: Uses Google Search with Playwright (no API fees or quotas)
- **Anti-Blocking**: Human-like behavior, random delays, CAPTCHA detection, and rate limit avoidance
- **Conservative Rate Limits**: 3-5 minute delays between searches to avoid blocking
- **Session Management**: Automatic browser restart and session duration limits
- **Reliability**: Screenshot capture on blocking, retry logic with cooldowns
- **Simple**: Minimal dependencies, easy to deploy on small VPS

## Architecture

**Core Discovery**:
- `ats_detector.py`: ATS detection and identifier extraction (Ashby, Greenhouse, Lever, Workable)
- `google_search_playwright.py`: Google Search with Playwright (anti-blocking measures, CAPTCHA detection)
- `google_search_config.py`: Configuration for Google search scraper
- `ats_scraper.py`: Provider-specific scrapers using direct JSON endpoints
- `url_normalizer.py`: URL normalization and deduplication
- `deduplicator.py`: Company deduplication logic
- `config_loader.py`: Configuration management

**Main Pipeline**:
- `main.py`: Complete discovery pipeline orchestration

**Configuration**:
- `config.json`: System configuration (search limits, keywords, delays)

## Cost Optimization

- **Zero API Costs**: No Google Custom Search API fees or quotas
- **Playwright Browser**: Uses Chromium (free, open-source)
- **Minimal Dependencies**: Only requests, beautifulsoup4, tldextract, playwright
- **Single VPS**: Can run on smallest VPS instance (~$5/month)
- **Efficient Scraping**: JSON endpoints only for ATS boards, no JS rendering needed

## Rate Limiting

The system implements multiple layers of rate limiting and anti-blocking measures:

1. **Google Search (Playwright)**: 3-5 minute delays between searches to avoid blocking
2. **Human-like Behavior**: Random typing delays, scrolling, and idle periods
3. **Session Management**: 2-hour max session duration, automatic browser restart
4. **CAPTCHA Detection**: Automatic detection and 15-minute cooldown
5. **Rate Limit Detection**: Automatic detection and 10-30 minute cooldowns
6. **ATS Scraping**: 2-5 second random delay between requests
7. **Active Hours**: Only runs during configurable hours (default 8 AM - 10 PM)
8. **Configurable**: All delays and limits adjustable via `google_search_config.py`

## Search Strategy

The system uses broad search queries to maximize discovery. All discovered jobs are returned without filtering. You can manually review the JSON outputs or apply your own filtering logic later.

Search queries are generated by combining ATS domains with your configured keywords:
- `site:jobs.ashbyhq.com "software engineer"`
- `site:boards.greenhouse.io "AI engineer"`
- etc.

## License

MIT
