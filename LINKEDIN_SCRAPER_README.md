# LinkedIn Job Scraper - Low-Risk Implementation

A low-risk LinkedIn job scraper using Playwright that prioritizes account safety over performance.

## Safety First Philosophy

This scraper is designed to avoid LinkedIn detection and account bans at all costs. Speed is NOT important. Human-like behavior is the top priority.

## Features

### Stealth & Safety
- **Cookie-based session**: Reuses cookies for session persistence
- **Headful mode**: Runs with visible browser (not headless)
- **Human-like delays**: Random delays between all actions
- **Slow typing**: Simulates human typing speed
- **Random mouse movement**: Simulates human behavior
- **Slow scrolling**: Natural scroll behavior
- **Random idle times**: Occasional pauses
- **Rate limiting**: 1 search every 2-5 minutes
- **Daily limits**: Maximum 100 searches/day
- **Active hours only**: 9 AM - 6 PM only
- **Session limits**: 2 hours max per session
- **Manual login**: Never automates login
- **CAPTCHA detection**: Stops on CAPTCHA
- **Rate limit detection**: Stops on rate limiting
- **Graceful shutdown**: Handles errors safely

### Scraping Strategy
- Only scrapes job search result pages
- Maximum 2-3 pages per search
- Random early stops (20% probability)
- Extracts: job title, company, location, posted time, job URL, job ID
- Duplicate prevention by job ID

## Installation

```bash
# Install Python dependencies
pip install -r requirements.txt
```

**Note**: Uses your system Chrome installation. No additional browser installation needed.

## First-Time Setup

1. **Install dependencies**
```bash
pip install -r requirements.txt
```

2. **Manual Login** (Required)
```bash
python linkedin_scraper.py
```

The scraper will:
- Open a Chrome browser
- Navigate to LinkedIn
- Wait for you to log in manually
- Save your cookies to `linkedin_cookies.json`
- Close the browser

**Important**: Log in manually once. The scraper will reuse your cookies.

## Configuration

Edit `linkedin_scraper_config.py` to adjust settings:

```python
@dataclass
class ScraperConfig:
    # Browser settings
    headless: bool = False  # MUST be False for safety
    
    # Human-like delays (in seconds)
    min_action_delay: float = 2.0
    max_action_delay: float = 5.0
    
    # Search pacing
    min_search_interval: int = 120  # 2 minutes
    max_search_interval: int = 300  # 5 minutes
    max_searches_per_day: int = 100
    
    # Active hours (24-hour format)
    active_hour_start: int = 9  # 9 AM
    active_hour_end: int = 18  # 6 PM
    
    # Scraping limits
    max_pages_per_search: int = 3
    early_stop_probability: float = 0.2
```

## Usage

### Basic Usage

```python
import asyncio
from linkedin_scraper import LinkedInScraper
from linkedin_scraper_config import ScraperConfig

async def main():
    config = ScraperConfig()
    scraper = LinkedInScraper(config)
    
    queries = [
        ("Applied AI Engineer", "India"),
        ("Backend Engineer", "India"),
    ]
    
    jobs = await scraper.run_search_session(queries)
    scraper.export_jobs('linkedin_jobs.json')
    
    print(f"Scraped {len(jobs)} jobs")

asyncio.run(main())
```

### Running Directly

```bash
python linkedin_scraper.py
```

### Custom Queries

Edit the `queries` list in `linkedin_scraper.py`:

```python
queries = [
    ("Applied AI Engineer", "India"),
    ("Backend Engineer", "India"),
    ("ML Infrastructure", "Bengaluru"),
    ("Platform Engineer", "India"),
]
```

## Output Format

Jobs are exported to `linkedin_jobs.json`:

```json
[
  {
    "job_title": "Applied AI Engineer",
    "company": "OpenAI",
    "location": "Bengaluru, India",
    "posted_time": "2 weeks ago",
    "job_url": "https://www.linkedin.com/jobs/view/...",
    "job_id": "1234567890",
    "scrape_timestamp": "2024-01-15T10:30:00"
  }
]
```

## Important Safety Rules

### DO NOT:
- Use headless browser mode
- Rotate accounts or proxies
- Scrape rapidly
- Automate login
- Bypass CAPTCHAs
- Use concurrency aggressively
- Intercept LinkedIn APIs directly

### DO:
- Run in headful mode (visible browser)
- Use slow, human-like behavior
- Respect rate limits
- Stop on CAPTCHA
- Use cookie-based session
- Log in manually once
- Operate during daytime hours only

## Troubleshooting

### "User not logged in"
- Run the scraper once to log in manually
- Check that `linkedin_cookies.json` exists
- Delete `linkedin_cookies.json` and re-login if session is invalid

### "Outside active hours"
- The scraper only runs 9 AM - 6 PM by default
- Adjust `active_hour_start` and `active_hour_end` in config

### "Daily search limit reached"
- The scraper limits to 100 searches/day by default
- Adjust `max_searches_per_day` in config
- Wait until next day

### CAPTCHA detected
- The scraper will stop automatically
- Wait 30 minutes before retrying
- Consider reducing search frequency
- Check your IP reputation

### Rate limit detected
- The scraper will stop automatically
- Wait 15 minutes before retrying
- Reduce search frequency in config

## Performance Expectations

This scraper is **slow by design**:
- 1 search every 2-5 minutes
- 100 searches per day maximum
- 2 hours per session maximum
- Random delays between all actions

**Expected throughput**: ~20-40 jobs per hour (with 3-page scraping)

This is intentional. Speed is not the priority - account safety is.

## Session Management

The scraper automatically:
- Saves cookies to `linkedin_cookies.json`
- Loads cookies on startup
- Checks login status before scraping
- Stops if logged out

Session data includes:
- Cookies only (lighter than full browser profile)

## Logs

All activity is logged to `linkedin_scraper.log`:
- Search operations
- Job extractions
- Errors and warnings
- CAPTCHA/rate limit detections
- Session saves

## Best Practices

1. **First login**: Log in manually once, let the scraper save the session
2. **Regular use**: Run the scraper daily during active hours
3. **Monitor logs**: Check `linkedin_scraper.log` for issues
4. **Respect limits**: Don't modify safety settings unless necessary
5. **IP stability**: Run from a stable residential IP
6. **Browser visibility**: Keep the browser visible while running
7. **Manual intervention**: Stop the scraper if you see unusual behavior

## Integration with Discovery Engine

To integrate with the company discovery engine:

```python
from linkedin_scraper import LinkedInScraper
from linkedin_discovery import extract_company_from_linkedin_job

# Scrape jobs
jobs = await scraper.run_search_session(queries)

# Convert to company discovery format
companies = []
for job in jobs:
    linkedin_job = LinkedInJob(
        company_name=job.company,
        job_title=job.job_title,
        job_url=job.job_url,
        company_linkedin_url=None
    )
    company = extract_company_from_linkedin_job(linkedin_job)
    if company:
        companies.append(company)
```

## License

MIT
