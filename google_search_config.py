"""Configuration for Google search scraper with Playwright."""

from dataclasses import dataclass
from typing import Tuple


@dataclass
class GoogleSearchConfig:
    """Configuration for Google search scraper with anti-blocking measures."""
    
    # Browser settings
    headless: bool = False  # MUST be False for safety initially
    viewport_width: int = 1512
    viewport_height: int = 982
    
    # Human-like delays (in seconds)
    min_action_delay: float = 2.0
    max_action_delay: float = 5.0
    min_typing_delay: float = 0.1
    max_typing_delay: float = 0.3
    min_scroll_delay: float = 0.5
    max_scroll_delay: float = 1.5
    min_page_load_delay: float = 3.0
    max_page_load_delay: float = 8.0
    
    # Search pacing - conservative to avoid blocking
    min_search_interval: int = 180  # 3 minutes minimum
    max_search_interval: int = 300  # 5 minutes maximum
    max_searches_per_day: int = 20  # Google is more lenient than LinkedIn
    search_session_duration: int = 7200  # 2 hours max per session
    
    # Active hours (24-hour format)
    active_hour_start: int = 8  # 8 AM
    active_hour_end: int = 22  # 10 PM
    
    # Search limits
    max_results_per_search: int = 10  # Google shows 10 results by default
    max_pages_per_search: int = 2  # Scroll to get more results
    early_stop_probability: float = 0.15  # 15% chance to stop early
    
    # Retry and failure handling
    max_retries: int = 3
    retry_delay: int = 30  # 30 seconds cooldown on retry
    captcha_cooldown: int = 900  # 15 minutes on CAPTCHA
    rate_limit_cooldown: int = 600  # 10 minutes on rate limit
    unusual_traffic_cooldown: int = 1800  # 30 minutes on "unusual traffic"
    
    # User agent rotation
    user_agents: Tuple[str, ...] = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
    )
    
    # Session management
    session_check_interval: int = 180  # Check every 3 minutes
    auto_save_session: bool = True
    
    # Random behavior to mimic human patterns
    random_idle_probability: float = 0.08  # 8% chance to idle
    random_idle_duration: int = 20  # 20 seconds max idle
    random_scroll_probability: float = 0.3  # 30% chance to scroll randomly
    
    # CAPTCHA detection
    captcha_selectors: Tuple[str, ...] = (
        "#captcha",
        "[src*='captcha']",
        ".captcha",
        "#recaptcha",
        "[data-sitekey]",
        "iframe[src*='recaptcha']",
        "iframe[src*='captcha']",
        "[class*='captcha']",
        "[id*='captcha']",
        ".g-recaptcha",
        "#rc-imageselect",
        ".rc-imageselect",
        "div[id*='captcha']",
        "div[class*='recaptcha']",
        "iframe[src*='google.com/recaptcha']",
        "iframe[src*='recaptcha.net']",
    )
    
    # Rate limit detection
    rate_limit_indicators: Tuple[str, ...] = (
        "unusual traffic",
        "rate limit",
        "too many requests",
        "blocked",
        "our systems have detected",
    )
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "google_search.log"
