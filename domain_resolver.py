"""Domain resolution utilities for finding company websites."""

import re
import tldextract
from typing import Optional


def extract_domain_from_url(url: str) -> Optional[str]:
    """Extract domain from URL.
    
    Args:
        url: The URL to extract domain from
        
    Returns:
        Domain if found, None otherwise
    """
    try:
        extracted = tldextract.extract(url)
        if extracted.domain and extracted.suffix:
            return f"{extracted.domain}.{extracted.suffix}"
        return None
    except Exception:
        return None


def normalize_domain(domain: str) -> str:
    """Normalize domain to lowercase without www.
    
    Args:
        domain: The domain to normalize
        
    Returns:
        Normalized domain
    """
    domain = domain.lower()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


def domain_from_linkedin_url(linkedin_url: str) -> Optional[str]:
    """Extract domain from LinkedIn company URL.
    
    Args:
        linkedin_url: LinkedIn company URL
        
    Returns:
        Domain if found, None otherwise
    """
    # This is a placeholder - in production you'd need to scrape
    # the LinkedIn company page to find their website
    # For now, return None as we can't reliably extract this
    return None
