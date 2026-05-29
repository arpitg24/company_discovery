"""Google search module using Playwright with anti-blocking measures."""

import random
import time
import logging
import sys
import threading
import select
from typing import List, Dict, Optional
from datetime import datetime, time as dt_time
from dataclasses import dataclass
from playwright.sync_api import sync_playwright, Browser, Page, Error as PlaywrightError
from google_search_config import GoogleSearchConfig
from ats_detector import detect_ats, extract_ats_identifier, build_careers_url, ATSType
from url_normalizer import normalize_url


# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class EnterKeyListener:
    """Non-blocking ENTER key listener."""
    
    def __init__(self):
        self.enter_pressed = False
        self._stop_event = threading.Event()
        self._thread = None
    
    def start(self):
        """Start listening for ENTER key."""
        self._stop_event.clear()
        self.enter_pressed = False
        self._thread = threading.Thread(target=self._listen, daemon=True)
        self._thread.start()
    
    def _listen(self):
        """Listen for ENTER key in background thread."""
        while not self._stop_event.is_set():
            # Use select to check for input without blocking
            if sys.stdin in select.select([sys.stdin], [], [], 0)[0]:
                line = sys.stdin.readline()
                if line and line.strip() == '':
                    self.enter_pressed = True
                    break
            time.sleep(0.1)
    
    def stop(self):
        """Stop listening."""
        self._stop_event.set()
        if self._thread:
            self._thread.join(timeout=1)
    
    def check(self):
        """Check if ENTER was pressed."""
        return self.enter_pressed


@dataclass
class SearchResult:
    """Represents a Google search result."""
    title: str
    url: str
    snippet: str


class GoogleSearchScraper:
    """Google search scraper with anti-blocking measures."""
    
    def __init__(self, config: GoogleSearchConfig = None):
        """Initialize Google search scraper.
        
        Args:
            config: GoogleSearchConfig instance
        """
        self.config = config or GoogleSearchConfig()
        self.browser: Optional[Browser] = None
        self.page: Optional[Page] = None
        self.searches_today = 0
        self.session_start = None
        self.last_search_time = None
        self.captcha_detected = False
        self.rate_limit_detected = False
        
    def _is_within_active_hours(self) -> bool:
        """Check if current time is within active hours."""
        now = datetime.now().time()
        start = dt_time(self.config.active_hour_start)
        end = dt_time(self.config.active_hour_end)
        return start <= now <= end
    
    def _random_delay(self, min_delay: float, max_delay: float) -> None:
        """Sleep for a random delay between min and max."""
        delay = random.uniform(min_delay, max_delay)
        logger.debug(f"Delaying for {delay:.2f} seconds")
        time.sleep(delay)
    
    def _detect_captcha(self) -> bool:
        """Detect if CAPTCHA is present on the page."""
        # Check URL for CAPTCHA indicators
        current_url = self.page.url.lower()
        if "captcha" in current_url or "recaptcha" in current_url or "sorry" in current_url:
            logger.warning(f"CAPTCHA detected via URL: {current_url}")
            return True
        
        # Check page title
        try:
            title = self.page.title().lower()
            if "captcha" in title or "verify" in title or "unusual traffic" in title:
                logger.warning(f"CAPTCHA detected via title: {title}")
                return True
        except Exception:
            pass
        
        # Check for CAPTCHA elements
        for selector in self.config.captcha_selectors:
            try:
                element = self.page.query_selector(selector)
                if element:
                    # Additional check: make sure it's visible
                    if element.is_visible():
                        logger.warning(f"CAPTCHA detected with selector: {selector}")
                        return True
            except Exception:
                continue
        
        # Check for CAPTCHA-related text in page content
        page_text = self.page.content().lower()
        captcha_indicators = [
            "captcha",
            "verify you are human",
            "i'm not a robot",
            "recaptcha",
            "are you a human",
            "security check",
            "please verify",
            "our systems have detected unusual traffic",
            "unusual traffic from your computer network",
        ]
        
        for indicator in captcha_indicators:
            if indicator in page_text:
                logger.warning(f"CAPTCHA detected via text: '{indicator}'")
                return True
        
        return False
    
    def _detect_rate_limit(self) -> bool:
        """Detect if rate limited or blocked."""
        page_text = self.page.content().lower()
        for indicator in self.config.rate_limit_indicators:
            if indicator in page_text:
                logger.warning(f"Rate limit detected: '{indicator}' found in page")
                return True
        return False
    
    def _handle_blocking(self, block_type: str) -> None:
        """Handle blocking scenarios."""
        if block_type == "captcha":
            logger.warning("=" * 60)
            logger.warning("CAPTCHA DETECTED - MANUAL RESOLUTION REQUIRED")
            logger.warning("=" * 60)
            logger.warning(f"Browser is visible. Please solve the CAPTCHA manually.")
            logger.warning("After solving, wait a few seconds for the page to reload.")
            logger.warning("The script will automatically continue after CAPTCHA is resolved.")
            logger.warning("OR press ENTER in this terminal to continue manually.")
            logger.warning("=" * 60)
            
            # Take screenshot for reference
            screenshot_path = f"google_search_captcha_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            try:
                self.page.screenshot(path=screenshot_path)
                logger.info(f"CAPTCHA screenshot saved to {screenshot_path}")
            except Exception as e:
                logger.error(f"Failed to save screenshot: {e}")
            
            # Start ENTER key listener
            enter_listener = EnterKeyListener()
            enter_listener.start()
            
            try:
                # Wait for manual CAPTCHA resolution (up to 2 minutes)
                logger.info("Waiting for manual CAPTCHA resolution (max 2 minutes)...")
                logger.info("Press ENTER in this terminal once you've solved the CAPTCHA...")
                
                for i in range(120):  # 2 minutes
                    time.sleep(1)
                    
                    # Check if ENTER was pressed (manual override)
                    if enter_listener.check():
                        logger.info("ENTER pressed - trusting manual resolution. Proceeding...")
                        time.sleep(3)  # Brief wait for any pending navigation
                        # ENTER press is final authority - proceed regardless of detection
                        return
                    
                    # Check if CAPTCHA is still present (automatic detection)
                    if not self._detect_captcha():
                        logger.info("CAPTCHA appears to be resolved automatically. Continuing...")
                        time.sleep(3)  # Give it a moment to fully load
                        return
                    
                    # Status updates every 30 seconds
                    if i % 30 == 0 and i > 0:
                        logger.info(f"Still waiting for CAPTCHA resolution... ({i//60} minutes elapsed)")
                        logger.info("(Press ENTER in terminal if you've solved it)")
                
                logger.error("CAPTCHA resolution timeout. Proceeding may fail.")
            finally:
                # Stop the listener
                enter_listener.stop()
            
        elif block_type == "rate_limit":
            cooldown = self.config.rate_limit_cooldown
            self.rate_limit_detected = True
            logger.error(f"Rate limit detected, waiting {cooldown//60} minutes")
            
            # Take screenshot for debugging
            screenshot_path = f"google_search_rate_limit_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            try:
                self.page.screenshot(path=screenshot_path)
                logger.info(f"Screenshot saved to {screenshot_path}")
            except Exception as e:
                logger.error(f"Failed to save screenshot: {e}")
            
            logger.info(f"Waiting {cooldown} seconds before retry...")
            time.sleep(cooldown)
            
        elif block_type == "unusual_traffic":
            cooldown = self.config.unusual_traffic_cooldown
            logger.error(f"Unusual traffic detected, waiting {cooldown//60} minutes")
            
            # Take screenshot for debugging
            screenshot_path = f"google_search_unusual_traffic_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
            try:
                self.page.screenshot(path=screenshot_path)
                logger.info(f"Screenshot saved to {screenshot_path}")
            except Exception as e:
                logger.error(f"Failed to save screenshot: {e}")
            
            logger.info(f"Waiting {cooldown} seconds before retry...")
            time.sleep(cooldown)
        else:
            cooldown = self.config.retry_delay
            logger.info(f"Waiting {cooldown} seconds before retry...")
            time.sleep(cooldown)
    
    def _human_like_type(self, selector: str, text: str) -> None:
        """Type text in a human-like manner."""
        self._random_delay(self.config.min_action_delay, self.config.max_action_delay)
        element = self.page.query_selector(selector)
        if not element:
            raise ValueError(f"Element not found: {selector}")
        
        element.click()
        self._random_delay(self.config.min_typing_delay, self.config.max_typing_delay)
        
        for char in text:
            element.type(char)
            self._random_delay(self.config.min_typing_delay, self.config.max_typing_delay)
    
    def _random_scroll(self) -> None:
        """Perform random scrolling to mimic human behavior."""
        if random.random() < self.config.random_scroll_probability:
            scroll_amount = random.randint(100, 500)
            self.page.evaluate(f"window.scrollBy(0, {scroll_amount})")
            self._random_delay(self.config.min_scroll_delay, self.config.max_scroll_delay)
            logger.debug(f"Scrolled {scroll_amount} pixels")
    
    def _random_idle(self) -> None:
        """Random idle time to mimic human behavior."""
        if random.random() < self.config.random_idle_probability:
            idle_time = random.randint(5, self.config.random_idle_duration)
            logger.info(f"Random idle for {idle_time} seconds")
            time.sleep(idle_time)
    
    def _extract_search_results(self) -> List[SearchResult]:
        """Extract search results from the page."""
        results = []
        
        # Google search results are in div.g elements
        result_elements = self.page.query_selector_all('div.g')
        
        for element in result_elements:
            try:
                # Extract title and URL
                title_element = element.query_selector('h3')
                link_element = element.query_selector('a')
                snippet_element = element.query_selector('div.VwiC3b')
                
                if not title_element or not link_element:
                    continue
                
                title = title_element.text_content()
                url = link_element.get_attribute('href')
                snippet = snippet_element.text_content() if snippet_element else ""
                
                if title and url:
                    results.append(SearchResult(
                        title=title.strip(),
                        url=url.strip(),
                        snippet=snippet.strip()
                    ))
            except Exception as e:
                logger.debug(f"Failed to extract result: {e}")
                continue
        
        logger.info(f"Extracted {len(results)} search results")
        return results
    
    def start(self) -> None:
        """Start the browser and page."""
        if not self._is_within_active_hours():
            logger.error(f"Current time is outside active hours ({self.config.active_hour_start}:00-{self.config.active_hour_end}:00). Aborting.")
            raise RuntimeError(f"Cannot start scraper outside active hours ({self.config.active_hour_start}:00-{self.config.active_hour_end}:00)")
        
        logger.info("Starting browser...")
        playwright = sync_playwright().start()
        
        # Launch browser (use system Chrome for better macOS compatibility)
        # Same approach as LinkedIn scraper
        try:
            self.browser = playwright.chromium.launch(
                headless=self.config.headless,
                executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                args=[
                    '--no-sandbox',
                    '--disable-setuid-sandbox',
                ]
            )
        except Exception as e:
            logger.error(f"Failed to launch browser: {e}")
            raise RuntimeError(f"Browser launch failed: {e}")
        
        # Create context with random user agent
        user_agent = random.choice(self.config.user_agents)
        context = self.browser.new_context(
            user_agent=user_agent,
            viewport={'width': self.config.viewport_width, 'height': self.config.viewport_height},
            locale='en-US',
            timezone_id='America/New_York',
        )
        
        # Add stealth scripts
        context.add_init_script("""
            Object.defineProperty(navigator, 'webdriver', {
                get: () => undefined
            });
        """)
        
        self.page = context.new_page()
        self.session_start = datetime.now()
        logger.info("Browser started successfully")
    
    def stop(self) -> None:
        """Stop the browser."""
        if self.page:
            self.page.close()
        if self.browser:
            self.browser.close()
        logger.info("Browser stopped")
    
    def search(self, query: str, max_results: int = None) -> List[SearchResult]:
        """Perform a Google search.
        
        Args:
            query: Search query
            max_results: Maximum number of results to return
            
        Returns:
            List of SearchResult objects
        """
        if not self.browser or not self.page:
            raise RuntimeError("Browser not started. Call start() first.")
        
        # Check daily limit
        if self.searches_today >= self.config.max_searches_per_day:
            logger.error(f"Daily search limit reached: {self.searches_today}/{self.config.max_searches_per_day}")
            return []
        
        # Check session duration
        if self.session_start:
            session_duration = (datetime.now() - self.session_start).total_seconds()
            if session_duration > self.config.search_session_duration:
                logger.warning("Session duration exceeded, restarting browser")
                self.stop()
                self.start()
        
        # Check if previously blocked
        if self.captcha_detected:
            logger.error("Previous CAPTCHA not resolved, cannot continue")
            return []
        
        if self.rate_limit_detected:
            logger.error("Previous rate limit not resolved, cannot continue")
            return []
        
        max_results = max_results or self.config.max_results_per_search
        
        # Delay between searches
        if self.last_search_time:
            time_since_last = (datetime.now() - self.last_search_time).total_seconds()
            min_interval = self.config.min_search_interval
            if time_since_last < min_interval:
                wait_time = min_interval - time_since_last
                logger.info(f"Waiting {wait_time:.0f} seconds before next search")
                time.sleep(wait_time)
        
        # Early stop randomly
        if random.random() < self.config.early_stop_probability:
            logger.info("Early stop triggered, skipping this search")
            return []
        
        logger.info(f"Searching for: {query}")
        
        for attempt in range(self.config.max_retries):
            try:
                # Navigate to Google
                self._random_delay(self.config.min_page_load_delay, self.config.max_page_load_delay)
                self.page.goto('https://www.google.com', wait_until='networkidle')
                
                # Check for CAPTCHA or rate limit on homepage
                if self._detect_captcha():
                    self._handle_blocking("captcha")
                    continue
                
                if self._detect_rate_limit():
                    self._handle_blocking("rate_limit")
                    continue
                
                # Type search query
                search_box = 'textarea[name="q"]'
                self._human_like_type(search_box, query)
                
                # Submit search
                self._random_delay(self.config.min_action_delay, self.config.max_action_delay)
                self.page.press(search_box, 'Enter')
                
                # Wait for redirect and check URL immediately
                time.sleep(2)  # Wait for redirect to start
                current_url = self.page.url.lower()
                logger.debug(f"Current URL after search: {current_url}")
                
                # Check for CAPTCHA URL immediately (before waiting for results)
                if "sorry" in current_url or "captcha" in current_url:
                    logger.warning("CAPTCHA detected via URL redirect")
                    self._handle_blocking("captcha")
                    continue
                
                # Wait for either results OR CAPTCHA to appear
                try:
                    # Wait up to 10 seconds for either results or CAPTCHA
                    self.page.wait_for_load_state('networkidle', timeout=10000)
                except Exception:
                    pass
                
                # Check for CAPTCHA again after page load
                if self._detect_captcha():
                    self._handle_blocking("captcha")
                    continue
                
                # Now wait for search results
                try:
                    self.page.wait_for_selector('div.g', timeout=5000)
                except Exception as e:
                    # If no results appear, check for CAPTCHA again
                    logger.warning("No search results found, checking for CAPTCHA...")
                    if self._detect_captcha():
                        self._handle_blocking("captcha")
                        continue
                    else:
                        logger.error("No search results and no CAPTCHA detected - page might be blocked")
                        self._handle_blocking("unusual_traffic")
                        continue
                
                self._random_delay(self.config.min_page_load_delay, self.config.max_page_load_delay)
                
                if self._detect_rate_limit():
                    self._handle_blocking("unusual_traffic")
                    continue
                
                # Random scroll and idle
                self._random_scroll()
                self._random_idle()
                
                # Extract results
                results = self._extract_search_results()
                
                # Limit results
                results = results[:max_results]
                
                self.searches_today += 1
                self.last_search_time = datetime.now()
                logger.info(f"Search completed. Results: {len(results)}, Total searches today: {self.searches_today}")
                
                return results
                
            except PlaywrightError as e:
                logger.error(f"Search attempt {attempt + 1} failed: {e}")
                if attempt < self.config.max_retries - 1:
                    self._handle_blocking("retry")
                else:
                    logger.error("Max retries reached")
                    return []
        
        return []


def extract_company_from_search_result(result: SearchResult, source_query: str) -> Optional[Dict]:
    """Extract company information from a search result.
    
    Args:
        result: SearchResult object
        source_query: The search query that found this result
        
    Returns:
        Company dict if valid ATS, None otherwise
    """
    # Normalize URL first
    normalized_url = normalize_url(result.url)
    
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
        "domain": None,
        "ats_type": ats_type,
        "ats_identifier": identifier,
        "careers_url": build_careers_url(ats_type, identifier),
        "discovered_from": "google_playwright",
        "source_query": source_query,
        "discovered_at": datetime.now().isoformat(),
    }


def discover_companies_from_google_playwright(
    queries: List[str],
    config: GoogleSearchConfig = None,
    max_results_per_query: int = 10
) -> List[Dict]:
    """Discover companies from Google searches using Playwright.
    
    Args:
        queries: List of search queries
        config: GoogleSearchConfig instance
        max_results_per_query: Max results per query
        
    Returns:
        List of company dicts
    """
    config = config or GoogleSearchConfig()
    scraper = GoogleSearchScraper(config)
    companies = []
    seen_urls = set()
    
    try:
        scraper.start()
        
        for query in queries:
            logger.info(f"Processing query: {query}")
            
            results = scraper.search(query, max_results=max_results_per_query)
            
            if not results:
                logger.warning(f"No results for query: {query}")
                continue
            
            logger.info(f"Found {len(results)} results for query: {query}")
            
            for result in results:
                url = result.url
                
                # Normalize and deduplicate
                normalized_url = normalize_url(url)
                
                if normalized_url in seen_urls:
                    continue
                
                seen_urls.add(normalized_url)
                
                company = extract_company_from_search_result(result, query)
                if company:
                    companies.append(company)
                    logger.info(f"Discovered company: {company['company_name']} ({company['ats_type']})")
            
            # Random delay between queries
            if random.random() < 0.3:
                delay = random.uniform(30, 60)
                logger.info(f"Taking {delay:.0f} second break between queries")
                time.sleep(delay)
        
    finally:
        scraper.stop()
    
    logger.info(f"Discovery complete. Total companies: {len(companies)}, Total searches: {scraper.searches_today}")
    
    return companies
