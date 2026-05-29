"""URL normalization utilities for ATS URLs."""

import re
from urllib.parse import urlparse, urlunparse, parse_qs, urlencode
from typing import Optional
from ats_detector import detect_ats, extract_ats_identifier, ATSType


def normalize_ats_url(url: str) -> Optional[str]:
    """Normalize ATS URL to base company board URL.
    
    Removes:
    - Tracking parameters
    - Job-specific paths
    - Duplicate slashes
    
    Args:
        url: The ATS URL to normalize
        
    Returns:
        Normalized base ATS URL, or None if invalid
    """
    try:
        parsed = urlparse(url)
        
        # Detect ATS type
        ats_type = detect_ats(url)
        if not ats_type:
            return None
        
        # Extract company identifier
        identifier = extract_ats_identifier(url, ats_type)
        if not identifier:
            return None
        
        # Build clean base URL
        if ats_type == "greenhouse":
            base_url = f"https://boards.greenhouse.io/{identifier}"
        elif ats_type == "lever":
            base_url = f"https://jobs.lever.co/{identifier}"
        elif ats_type == "ashby":
            base_url = f"https://jobs.ashbyhq.com/{identifier}"
        elif ats_type == "workable":
            base_url = f"https://apply.workable.com/{identifier}"
        else:
            return None
        
        return base_url
        
    except Exception:
        return None


def remove_tracking_params(url: str) -> str:
    """Remove tracking parameters from URL.
    
    Args:
        url: The URL to clean
        
    Returns:
        URL without tracking parameters
    """
    try:
        parsed = urlparse(url)
        
        # Common tracking parameters to remove
        tracking_params = {
            'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
            'fbclid', 'gclid', 'msclkid', 'ref', 'source', 'campaign'
        }
        
        query_params = parse_qs(parsed.query)
        cleaned_params = {
            k: v for k, v in query_params.items() 
            if k not in tracking_params
        }
        
        cleaned_query = urlencode(cleaned_params, doseq=True) if cleaned_params else ''
        
        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            parsed.path,
            parsed.params,
            cleaned_query,
            ''  # Remove fragment
        ))
        
    except Exception:
        return url


def remove_duplicate_slashes(url: str) -> str:
    """Remove duplicate slashes from URL path.
    
    Args:
        url: The URL to clean
        
    Returns:
        URL with normalized slashes
    """
    try:
        parsed = urlparse(url)
        
        # Replace multiple slashes with single slash in path
        cleaned_path = re.sub(r'/+', '/', parsed.path)
        
        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            cleaned_path,
            parsed.params,
            parsed.query,
            parsed.fragment
        ))
        
    except Exception:
        return url


def normalize_url(url: str) -> str:
    """Full URL normalization pipeline.
    
    Args:
        url: The URL to normalize
        
    Returns:
        Fully normalized URL
    """
    # Remove tracking params
    url = remove_tracking_params(url)
    
    # Remove duplicate slashes
    url = remove_duplicate_slashes(url)
    
    # For ATS URLs, normalize to base board URL
    ats_type = detect_ats(url)
    if ats_type:
        normalized = normalize_ats_url(url)
        if normalized:
            return normalized
    
    return url
