"""Low-risk LinkedIn job scraper using Playwright.

Prioritizes stealth and account safety over performance.
"""

import asyncio
import random
import time
import json
import logging
from datetime import datetime, time as dt_time
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass, asdict
from playwright.async_api import async_playwright, Browser, BrowserContext, Page, Locator
from linkedin_scraper_config import ScraperConfig


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('linkedin_scraper.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


@dataclass
class LinkedInJob:
    """Represents a LinkedIn job posting."""
    job_title: str
    company: str
    location: str
    posted_time: str
    job_url: str
    job_id: str
    scrape_timestamp: str


class HumanLikeBehavior:
    """Simulate human-like browser behavior."""
    
    @staticmethod
    async def random_delay(min_seconds: float, max_seconds: float) -> None:
        """Random delay between actions."""
        delay = random.uniform(min_seconds, max_seconds)
        logger.debug(f"Waiting {delay:.2f} seconds")
        await asyncio.sleep(delay)
    
    @staticmethod
    async def slow_type(page: Page, selector: str, text: str, 
                        min_delay: float = 0.1, max_delay: float = 0.3) -> None:
        """Type text with human-like speed."""
        element = page.locator(selector)
        await element.click(timeout=30000)
        
        for char in text:
            await element.type(char)
            await HumanLikeBehavior.random_delay(min_delay, max_delay)
    
    @staticmethod
    async def random_mouse_movement(page: Page) -> None:
        """Move mouse randomly to simulate human behavior."""
        viewport = page.viewport_size
        if viewport:
            x = random.randint(0, viewport['width'])
            y = random.randint(0, viewport['height'])
            await page.mouse.move(x, y)
    
    @staticmethod
    async def slow_scroll(page: Page, amount: int = 300, 
                          min_delay: float = 0.5, max_delay: float = 1.5) -> None:
        """Scroll slowly like a human."""
        await page.evaluate(f'window.scrollBy(0, {amount})')
        await HumanLikeBehavior.random_delay(min_delay, max_delay)
    
    @staticmethod
    async def random_idle(config: ScraperConfig) -> bool:
        """Randomly idle to simulate human pauses."""
        if random.random() < config.random_idle_probability:
            duration = random.randint(5, config.random_idle_duration)
            logger.info(f"Random idle for {duration} seconds")
            await asyncio.sleep(duration)
            return True
        return False


class LinkedInScraper:
    """Low-risk LinkedIn job scraper."""
    
    def __init__(self, config: ScraperConfig = None):
        self.config = config or ScraperConfig()
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        self.searches_today = 0
        self.session_start = None
        self.last_search_time = None
        self.scraped_jobs: List[LinkedInJob] = []
        self.job_ids_seen = set()
        
    async def initialize(self) -> None:
        """Initialize Playwright browser."""
        logger.info("Initializing Playwright browser...")
        
        self.playwright = await async_playwright().start()
        
        # Launch browser (use system Chrome for better macOS compatibility)
        # Remove automation flags to avoid LinkedIn detection
        self.browser = await self.playwright.chromium.launch(
            headless=self.config.headless,
            executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            args=[
                '--no-sandbox',
                '--disable-setuid-sandbox',
            ]
        )
        
        # Create context
        self.context = await self.browser.new_context(
            viewport={
                'width': self.config.viewport_width,
                'height': self.config.viewport_height
            },
            user_agent=(
                'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            )
        )
        
        # Load cookies if they exist
        try:
            with open('linkedin_cookies.json', 'r') as f:
                cookies = json.load(f)
                await self.context.add_cookies(cookies)
                logger.info("Loaded cookies from previous session")
        except FileNotFoundError:
            logger.info("No existing cookies found")
        except Exception as e:
            logger.warning(f"Could not load cookies: {e}")
        
        # Create page
        self.page = await self.context.new_page()
        
        logger.info("Browser initialized successfully")
    
    async def check_login_status(self) -> bool:
        """Check if user is logged in to LinkedIn."""
        try:
            # Use domcontentloaded instead of networkidle to avoid timeout
            await self.page.goto('https://www.linkedin.com/feed/', 
                                wait_until='domcontentloaded',
                                timeout=60000)
            
            # Wait a bit for dynamic content to load
            await asyncio.sleep(2)
            
            # Check for multiple login indicators (more robust detection)
            # 1. Check for feed identity module
            has_feed_identity = await self.page.locator('.feed-identity-module').count() > 0
            # 2. Check for me-control (profile menu)
            has_me_control = await self.page.locator('.global-nav__me').count() > 0
            # 3. Check for search box (present when logged in)
            has_search = await self.page.locator('input[placeholder="Search"]').count() > 0
            # 4. Check if redirected to login page
            current_url = self.page.url
            is_login_page = 'login' in current_url or 'checkpoint' in current_url
            
            is_logged_in = (has_feed_identity or has_me_control or has_search) and not is_login_page
            
            if is_logged_in:
                logger.info("User is logged in")
            else:
                logger.warning(f"User is NOT logged in (feed_identity={has_feed_identity}, me_control={has_me_control}, search={has_search}, login_page={is_login_page})")
            
            return is_logged_in
            
        except Exception as e:
            logger.error(f"Error checking login status: {e}")
            return False
    
    async def is_active_hours(self) -> bool:
        """Check if current time is within active hours."""
        now = datetime.now().time()
        start = dt_time(self.config.active_hour_start, 0)
        end = dt_time(self.config.active_hour_end, 0)
        
        is_active = start <= now <= end
        logger.debug(f"Active hours check: {is_active}")
        return is_active
    
    async def can_perform_search(self) -> Tuple[bool, str]:
        """Check if a search can be performed."""
        # Check active hours
        if not await self.is_active_hours():
            return False, "Outside active hours"
        
        # Check daily limit
        if self.searches_today >= self.config.max_searches_per_day:
            return False, "Daily search limit reached"
        
        # Check session duration
        if self.session_start:
            elapsed = time.time() - self.session_start
            if elapsed > self.config.search_session_duration:
                return False, "Session duration exceeded"
        
        # Check search interval
        if self.last_search_time:
            elapsed = time.time() - self.last_search_time
            if elapsed < self.config.min_search_interval:
                remaining = self.config.min_search_interval - elapsed
                return False, f"Too soon since last search ({remaining:.0f}s remaining)"
        
        return True, "Ready to search"
    
    async def detect_captcha(self) -> bool:
        """Detect if CAPTCHA is present."""
        try:
            # Look for common CAPTCHA indicators
            captcha_selectors = [
                '#captcha-container',
                '.captcha-challenge',
                '[id*="captcha"]',
                '[class*="captcha"]'
            ]
            
            for selector in captcha_selectors:
                if await self.page.locator(selector).count() > 0:
                    logger.warning("CAPTCHA detected!")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting CAPTCHA: {e}")
            return False
    
    async def detect_rate_limit(self) -> bool:
        """Detect if rate limited."""
        try:
            page_text = await self.page.content()
            
            rate_limit_indicators = [
                'rate limit',
                'too many requests',
                'try again later',
                '429'
            ]
            
            for indicator in rate_limit_indicators:
                if indicator.lower() in page_text.lower():
                    logger.warning("Rate limit detected!")
                    return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error detecting rate limit: {e}")
            return False
    
    async def search_jobs(self, query: str, location: str = "", retry_count: int = 0) -> List[LinkedInJob]:
        """Search for jobs on LinkedIn with retry logic for rate limits."""
        can_search, reason = await self.can_perform_search()
        
        if not can_search:
            logger.warning(f"Cannot perform search: {reason}")
            return []
        
        logger.info(f"Searching for jobs: {query} {location}")
        
        try:
            # Navigate to jobs page through UI (more human-like)
            await self.page.goto('https://www.linkedin.com/jobs/', 
                                wait_until='domcontentloaded',
                                timeout=60000)
            await HumanLikeBehavior.random_delay(3, 6)
            
            # Random mouse movement
            await HumanLikeBehavior.random_mouse_movement(self.page)
            await HumanLikeBehavior.random_delay(1, 2)
            
            # Find search box with multiple selector attempts
            search_box_selectors = [
                'input[aria-label="Search"]',
                'input[placeholder*="job"]',
                'input[placeholder*="Job"]',
                'input[placeholder*="search"]',
                'input[placeholder*="Search"]',
            ]
            
            search_box = None
            for selector in search_box_selectors:
                try:
                    await self.page.wait_for_selector(selector, timeout=5000)
                    search_box = selector
                    logger.info(f"Found search box with selector: {selector}")
                    break
                except:
                    continue
            
            if not search_box:
                logger.error("Cannot find search box, aborting search")
                return []
            
            # Random scroll before typing
            await HumanLikeBehavior.slow_scroll(self.page, amount=random.randint(100, 300))
            await HumanLikeBehavior.random_delay(1, 3)
            
            # Click search box
            await self.page.click(search_box)
            await HumanLikeBehavior.random_delay(1, 2)
            
            # Clear the search box first
            await self.page.keyboard.press('Control+A')
            await asyncio.sleep(0.2)
            await self.page.keyboard.press('Backspace')
            await HumanLikeBehavior.random_delay(0.5, 1)
            
            # Type very slowly (human-like)
            search_text = f"{query} {location}"
            for char in search_text:
                await self.page.keyboard.type(char, delay=random.randint(100, 300))
                await asyncio.sleep(random.uniform(0.1, 0.4))
            
            await HumanLikeBehavior.random_delay(2, 4)
            
            # Press Enter to search
            await self.page.keyboard.press('Enter')
            
            # Wait for navigation to complete
            try:
                await self.page.wait_for_load_state('networkidle', timeout=10000)
            except:
                # If networkidle times out, fall back to domcontentloaded
                await self.page.wait_for_load_state('domcontentloaded', timeout=60000)
            
            await HumanLikeBehavior.random_delay(3, 5)
            
            # Log current URL for debugging
            current_url = self.page.url
            logger.info(f"Current URL after search: {current_url}")
            
            # Don't worry if we're on a job detail page - the left column still has all job cards
            # Just scroll to ensure the left column is loaded
            await HumanLikeBehavior.slow_scroll(self.page, amount=random.randint(300, 600))
            await HumanLikeBehavior.random_delay(2, 4)
            
            # Check for issues
            if await self.detect_captcha():
                logger.warning("CAPTCHA detected, aborting search")
                return []
            
            if await self.detect_rate_limit():
                logger.warning("Rate limit detected")
                
                # Implement cooldown with retry logic
                if retry_count < self.config.max_retries:
                    cooldown_time = self.config.rate_limit_cooldown * (2 ** retry_count)  # Exponential backoff
                    logger.warning(f"Rate limit hit. Waiting {cooldown_time}s before retry (attempt {retry_count + 1}/{self.config.max_retries})")
                    await asyncio.sleep(cooldown_time)
                    return await self.search_jobs(query, location, retry_count + 1)
                else:
                    logger.error("Max retries reached for rate limit, aborting search")
                    return []
            
            # Scrape job listings
            jobs = await self.scrape_job_listings()
            
            # Update counters
            self.searches_today += 1
            self.last_search_time = time.time()
            
            if self.session_start is None:
                self.session_start = time.time()
            
            logger.info(f"Search complete. Found {len(jobs)} jobs")
            return jobs
            
        except Exception as e:
            logger.error(f"Error during job search: {e}")
            return []
    
    async def scrape_job_listings(self) -> List[LinkedInJob]:
        """Scrape job listings from current page."""
        jobs = []
        max_pages = min(self.config.max_pages_per_search, 3)
        
        for page_num in range(1, max_pages + 1):
            logger.info(f"Scraping page {page_num}")
            
            # Wait for job cards to load (target left column specifically)
            job_card_selectors = [
                'ul.jobs-search-results__list li',
                '.jobs-search__results-list li',
                'div.scaffold-layout__list-container li',
                '.scaffold-layout__list-item',
                '[data-occludable-job-id]',
                '.job-card-container',
                '.job-search-card'
            ]
            
            job_cards = []
            for selector in job_card_selectors:
                try:
                    await self.page.wait_for_selector(selector, timeout=10000)
                    job_cards = await self.page.locator(selector).all()
                    if job_cards:
                        logger.info(f"Found job cards with selector: {selector}")
                        break
                except:
                    continue
            
            if not job_cards:
                logger.warning("No job card selector matched, trying fallback approach...")
                try:
                    # Fallback: try to find list items within the main content area
                    main_content = self.page.locator('main, .scaffold-layout__main, .jobs-search__results')
                    if await main_content.count() > 0:
                        all_lis = await main_content.locator('li').all()
                        logger.info(f"Found {len(all_lis)} list items in main content")
                        
                        # Filter to only include list items that look like job cards
                        # Job cards typically have links with job-related content
                        filtered_cards = []
                        for li in all_lis:
                            try:
                                # Check if the li has a link with job-related attributes
                                links = await li.locator('a').all()
                                for link in links:
                                    href = await link.get_attribute('href')
                                    if href and ('/jobs/' in href or 'currentJobId' in href):
                                        filtered_cards.append(li)
                                        break
                            except:
                                continue
                        
                        if filtered_cards:
                            job_cards = filtered_cards
                            logger.info(f"Using fallback: {len(filtered_cards)} job-like list items from main content")
                    
                    if not job_cards:
                        # Last resort: save HTML for debugging
                        page_html = await self.page.content()
                        with open('debug_page.html', 'w') as f:
                            f.write(page_html)
                        logger.info("Page HTML saved to debug_page.html")
                except Exception as e:
                    logger.error(f"Error in fallback approach: {e}")
                await asyncio.sleep(3)
            
            await HumanLikeBehavior.random_delay(
                self.config.min_action_delay,
                self.config.max_action_delay
            )
            
            for card in job_cards:
                try:
                    job = await self.extract_job_data(card)
                    if job and job.job_id not in self.job_ids_seen:
                        jobs.append(job)
                        self.job_ids_seen.add(job.job_id)
                        self.scraped_jobs.append(job)
                        # Print job details
                        print(f"\n{'='*60}")
                        print(f"Job Title: {job.job_title}")
                        print(f"Company: {job.company}")
                        print(f"Location: {job.location}")
                        print(f"Posted: {job.posted_time}")
                        print(f"URL: {job.job_url}")
                        print(f"{'='*60}\n")
                except Exception as e:
                    logger.error(f"Error extracting job data: {e}")
                    continue
            
            # Random idle
            await HumanLikeBehavior.random_idle(self.config)
            
            # Check if should stop early
            if random.random() < self.config.early_stop_probability:
                logger.info("Random early stop triggered")
                break
            
            # Navigate to next page
            if page_num < max_pages:
                next_button = self.page.locator('button[aria-label="Next"]')
                if await next_button.count() > 0:
                    await next_button.click()
                    await self.page.wait_for_load_state('domcontentloaded', timeout=60000)
                    await HumanLikeBehavior.random_delay(
                        self.config.min_page_load_delay,
                        self.config.max_page_load_delay
                    )
                    
                    # Random scroll
                    await HumanLikeBehavior.slow_scroll(
                        self.page,
                        amount=random.randint(200, 400),
                        min_delay=self.config.min_scroll_delay,
                        max_delay=self.config.max_scroll_delay
                    )
                else:
                    logger.info("No more pages available")
                    break
        
        return jobs
    
    async def extract_job_data(self, card: Locator) -> Optional[LinkedInJob]:
        """Extract job data from a job card."""
        try:
            # Extract data with multiple selector attempts for robustness
            job_title_selectors = [
                '.job-card-list__title',
                '.job-search-card__title',
                'h3',
                '[data-occludable-job-id] .job-card-list__title'
            ]
            
            company_selectors = [
                '.job-card-container__company-name',
                '.job-search-card__company-name',
                '.artdeco-entity-lockup__subtitle',
                '[data-occludable-job-id] .job-card-container__company-name'
            ]
            
            location_selectors = [
                '.job-card-container__metadata-item',
                '.job-search-card__location',
                '.artdeco-entity-lockup__caption',
                '[data-occludable-job-id] .job-card-container__metadata-item'
            ]
            
            posted_time_selectors = [
                '.job-card-container__listed-time',
                '.job-search-card__listed-time',
                'time',
                '[data-occludable-job-id] .job-card-container__listed-time'
            ]
            
            job_title = ""
            for selector in job_title_selectors:
                elem = card.locator(selector)
                if await elem.count() > 0:
                    job_title = await elem.inner_text()
                    if job_title:
                        break
            
            company = ""
            for selector in company_selectors:
                elem = card.locator(selector)
                if await elem.count() > 0:
                    company = await elem.inner_text()
                    if company:
                        break
            
            location = ""
            for selector in location_selectors:
                elem = card.locator(selector)
                if await elem.count() > 0:
                    location = await elem.inner_text()
                    if location:
                        break
            
            posted_time = ""
            for selector in posted_time_selectors:
                elem = card.locator(selector)
                if await elem.count() > 0:
                    posted_time = await elem.inner_text()
                    if posted_time:
                        break
            
            job_url = ""
            # Try to find the main job link (usually the first one with /jobs/ in href)
            links = await card.locator('a').all()
            for link in links:
                try:
                    href = await link.get_attribute('href')
                    if href and '/jobs/' in href:
                        job_url = href
                        break
                except:
                    continue
            
            # Extract job ID from URL
            job_id = ""
            if job_url:
                # LinkedIn job URLs typically contain the job ID
                parts = job_url.split('/')
                for part in parts:
                    if part.isdigit() and len(part) > 5:
                        job_id = part
                        break
            
            if not job_id:
                # Fallback: generate hash from URL
                import hashlib
                job_id = hashlib.md5(job_url.encode()).hexdigest()[:16]
            
            job = LinkedInJob(
                job_title=job_title.strip(),
                company=company.strip(),
                location=location.strip(),
                posted_time=posted_time.strip(),
                job_url=job_url,
                job_id=job_id,
                scrape_timestamp=datetime.now().isoformat()
            )
            
            return job
            
        except Exception as e:
            logger.error(f"Error extracting job data: {e}")
            return None
    
    async def save_session(self) -> None:
        """Save session state."""
        if self.config.auto_save_session and self.context:
            try:
                # Save cookies
                cookies = await self.context.cookies()
                with open('linkedin_cookies.json', 'w') as f:
                    json.dump(cookies, f)
                logger.info("Session saved")
            except Exception as e:
                logger.error(f"Error saving session: {e}")
    
    async def close(self) -> None:
        """Close browser and save session."""
        logger.info("Closing browser...")
        
        await self.save_session()
        
        if self.context:
            await self.context.close()
        if self.browser:
            await self.browser.close()
        if self.playwright:
            await self.playwright.stop()
        
        logger.info("Browser closed")
    
    async def run_search_session(self, queries: List[Tuple[str, str]]) -> List[LinkedInJob]:
        """Run a complete search session with multiple queries."""
        all_jobs = []
        
        try:
            await self.initialize()
            
            # Check login status
            if not await self.check_login_status():
                logger.info("User not logged in. Navigating to LinkedIn for manual login...")
                await self.page.goto('https://www.linkedin.com/login', wait_until='domcontentloaded', timeout=60000)
                logger.info("Please log in manually in the browser window.")
                
                # Wait for user to log in (poll every 5 seconds)
                max_wait_time = self.config.login_wait_timeout
                waited = 0
                while waited < max_wait_time:
                    await asyncio.sleep(5)
                    waited += 5
                    
                    # Check if logged in now
                    if await self.check_login_status():
                        logger.info("User successfully logged in!")
                        break
                    
                    logger.info(f"Waiting for login... ({waited}/{max_wait_time}s)")
                
                # If still not logged in after timeout, exit
                if not await self.check_login_status():
                    logger.error("Login timeout. Please try again.")
                    return []
            
            # Save session after successful login
            await self.save_session()
            
            # Warm up session by navigating to feed first
            logger.info("Warming up session...")
            await self.page.goto('https://www.linkedin.com/feed/', wait_until='domcontentloaded', timeout=60000)
            await HumanLikeBehavior.random_delay(3, 6)
            
            # Random scroll to look natural
            await HumanLikeBehavior.slow_scroll(self.page, amount=random.randint(200, 500))
            await HumanLikeBehavior.random_delay(2, 4)
            
            # Process queries
            for query, location in queries:
                # Check if can perform search
                can_search, reason = await self.can_perform_search()
                
                if not can_search:
                    logger.warning(f"Skipping search: {reason}")
                    break
                
                # Perform search
                jobs = await self.search_jobs(query, location)
                all_jobs.extend(jobs)
                
                # Random delay between searches
                await HumanLikeBehavior.random_delay(
                    self.config.min_search_interval,
                    self.config.max_search_interval
                )
            
            return all_jobs
            
        except Exception as e:
            logger.error(f"Error during search session: {e}")
            return all_jobs
            
        finally:
            await self.close()
    
    def export_jobs(self, filepath: str) -> None:
        """Export scraped jobs to JSON file."""
        jobs_data = [asdict(job) for job in self.scraped_jobs]
        
        with open(filepath, 'w') as f:
            json.dump(jobs_data, f, indent=2)
        
        logger.info(f"Exported {len(jobs_data)} jobs to {filepath}")


async def main():
    """Main entry point."""
    config = ScraperConfig()
    scraper = LinkedInScraper(config)
    
    # Define search queries
    queries = [
        ("Applied AI Engineer", "India"),
        ("Backend Engineer", "India"),
        ("ML Infrastructure", "Bengaluru"),
    ]
    
    # Run search session
    jobs = await scraper.run_search_session(queries)
    
    # Export results
    scraper.export_jobs('linkedin_jobs.json')
    
    print(f"Scraped {len(jobs)} jobs successfully")


if __name__ == "__main__":
    asyncio.run(main())
