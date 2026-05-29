# LinkedIn Scraper Setup Guide

## Quick Start

### 1. Install Dependencies

```bash
# Install Python dependencies
pip install -r requirements.txt
```

**Note**: Uses your system Chrome installation. No additional browser installation needed.

### 2. First-Time Login (Required)

```bash
python linkedin_scraper.py
```

The scraper will:
1. Open a Chrome browser window
2. Navigate to LinkedIn
3. **Wait for you to log in manually**
4. Save your cookies to `linkedin_cookies.json`
5. Close the browser

**Important**: You only need to do this once. The scraper will reuse your cookies.

### 3. Run Scraping

```bash
python linkedin_scraper.py
```

Or integrate with discovery engine:

```bash
python integration_example.py
```

## Configuration

Edit `linkedin_scraper_config.py` to adjust:

```python
# Search pacing (seconds)
min_search_interval: int = 120  # 2 minutes between searches
max_search_interval: int = 300  # 5 minutes between searches
max_searches_per_day: int = 100

# Active hours
active_hour_start: int = 9  # 9 AM
active_hour_end: int = 18  # 6 PM

# Scraping limits
max_pages_per_search: int = 3
early_stop_probability: float = 0.2  # 20% chance to stop early
```

## Safety Features

### Automatic Protections
- ✅ CAPTCHA detection → Stops scraping
- ✅ Rate limit detection → Stops scraping
- ✅ Logout detection → Stops scraping
- ✅ Active hours enforcement → Won't run outside 9 AM - 6 PM
- ✅ Daily limits → Won't exceed 100 searches/day
- ✅ Session limits → Won't exceed 2 hours/session
- ✅ Search intervals → Won't search faster than every 2 minutes

### Human-Like Behavior
- ✅ Random delays between all actions
- ✅ Slow typing (0.1-0.3s per character)
- ✅ Random mouse movement
- ✅ Slow scrolling
- ✅ Random idle times (10% chance, up to 30s)
- ✅ Random early stops (20% chance)

## Expected Performance

**This is slow by design.**

- 1 search every 2-5 minutes
- 100 searches per day maximum
- 2 hours per session maximum
- ~20-40 jobs per hour (with 3-page scraping)

## Troubleshooting

### "User not logged in"
```bash
# Delete old cookies and re-login
rm linkedin_cookies.json
python linkedin_scraper.py  # Log in manually
```

### "Outside active hours"
- Current time is outside 9 AM - 6 PM
- Adjust `active_hour_start` and `active_hour_end` in config
- Or wait until active hours

### "Daily search limit reached"
- You've hit 100 searches today
- Wait until tomorrow
- Or increase `max_searches_per_day` in config (not recommended)

### CAPTCHA detected
- Wait 30 minutes before retrying
- Reduce search frequency in config
- Check your IP reputation

### Browser won't open
- Ensure Chrome is installed in `/Applications/Google Chrome.app`
- Check if another browser instance is running
- Try deleting `linkedin_cookies.json` and starting fresh

## Files Created

- `linkedin_cookies.json` - Session cookies
- `linkedin_jobs.json` - Scraped job data
- `linkedin_scraper.log` - Activity logs
- `companies_from_linkedin.json` - Discovered companies (integration)

## Best Practices

1. **First login**: Log in manually once, let session save
2. **Regular use**: Run daily during active hours
3. **Monitor logs**: Check `linkedin_scraper.log` for issues
4. **Respect limits**: Don't modify safety settings
5. **IP stability**: Run from stable residential IP
6. **Browser visible**: Keep browser visible while running
7. **Manual intervention**: Stop if you see unusual behavior

## Integration with Discovery Engine

See `integration_example.py` for complete example:

```python
# Scrape jobs
jobs = await scraper.run_search_session(queries)

# Convert to company discovery format
for job in jobs:
    linkedin_job = LinkedInJob(...)
    company = extract_company_from_linkedin_job(linkedin_job)
```

## Safety Rules

### DO NOT:
- Use headless mode
- Rotate accounts/proxies
- Scrape rapidly
- Automate login
- Bypass CAPTCHAs
- Use aggressive concurrency

### DO:
- Run in headful mode (visible browser)
- Use slow, human-like behavior
- Respect rate limits
- Stop on CAPTCHA
- Use cookie-based session
- Log in manually once
- Operate during daytime hours only
