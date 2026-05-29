"""Configuration for LinkedIn job scraper."""

from dataclasses import dataclass
from typing import Tuple


@dataclass
class ScraperConfig:
    """Configuration for LinkedIn job scraper."""
    
    # Browser settings
    headless: bool = False  # MUST be False for safety
    viewport_width: int = 1512
    viewport_height: int = 982
    
    # Human-like delays (in seconds) - increased for better rate limit avoidance
    min_action_delay: float = 3.0
    max_action_delay: float = 7.0
    min_typing_delay: float = 0.15
    max_typing_delay: float = 0.4
    min_scroll_delay: float = 0.8
    max_scroll_delay: float = 2.0
    min_page_load_delay: float = 5.0
    max_page_load_delay: float = 10.0
    
    # Search pacing - increased intervals for better rate limit avoidance
    min_search_interval: int = 300  # 5 minutes minimum
    max_search_interval: int = 600  # 10 minutes maximum
    max_searches_per_day: int = 8  # Reduced from 10
    search_session_duration: int = 5400  # 1.5 hours max per session
    
    # Active hours (24-hour format)
    active_hour_start: int = 9  # 9 AM
    active_hour_end: int = 23  # 8 PM
    
    # Scraping limits
    max_pages_per_search: int = 3
    early_stop_probability: float = 0.2  # 20% chance to stop early
    
    # Retry and failure handling
    max_retries: int = 3
    retry_delay: int = 60  # 1 minute cooldown on retry
    captcha_cooldown: int = 1800  # 30 minutes on CAPTCHA
    rate_limit_cooldown: int = 1800  # 30 minutes on rate limit (increased)
    
    # Session management
    session_check_interval: int = 300  # Check login status every 5 minutes
    auto_save_session: bool = True
    login_wait_timeout: int = 300  # 5 minutes max wait for manual login
    
    # Random behavior
    random_idle_probability: float = 0.1  # 10% chance to idle
    random_idle_duration: int = 30  # 30 seconds max idle
    
    # Logging
    log_level: str = "INFO"
    log_file: str = "linkedin_scraper.log"
