"""ATS detection utilities for identifying job board providers."""

import re
from urllib.parse import urlparse
from typing import Optional, Literal


ATSType = Literal["greenhouse", "lever", "ashby", "workable"]


ATS_PATTERNS = {
    "greenhouse": [
        r"boards\.greenhouse\.io",
        r"greenhouse\.io",
    ],
    "lever": [
        r"jobs\.lever\.co",
        r"lever\.co",
    ],
    "ashby": [
        r"jobs\.ashbyhq\.com",
        r"ashbyhq\.com",
    ],
    "workable": [
        r"apply\.workable\.com",
        r"workable\.com",
    ],
}


def detect_ats(url: str) -> Optional[ATSType]:
    """Detect ATS provider from URL.
    
    Args:
        url: The URL to check
        
    Returns:
        ATS type if detected, None otherwise
    """
    parsed = urlparse(url)
    domain = parsed.netloc.lower()
    
    for ats_type, patterns in ATS_PATTERNS.items():
        for pattern in patterns:
            if re.search(pattern, domain):
                return ats_type
    
    return None


def extract_ats_identifier(url: str, ats_type: ATSType) -> Optional[str]:
    """Extract company identifier from ATS URL.
    
    Args:
        url: The ATS URL
        ats_type: The detected ATS type
        
    Returns:
        Company identifier if found, None otherwise
    """
    parsed = urlparse(url)
    path = parsed.path
    
    if ats_type == "greenhouse":
        # boards.greenhouse.io/companyname
        match = re.search(r"/([^/]+)", path)
        return match.group(1) if match else None
    
    elif ats_type == "lever":
        # jobs.lever.co/companyname
        match = re.search(r"/([^/]+)", path)
        return match.group(1) if match else None
    
    elif ats_type == "ashby":
        # jobs.ashbyhq.com/companyname
        match = re.search(r"/([^/]+)", path)
        return match.group(1) if match else None
    
    elif ats_type == "workable":
        # apply.workable.com/companyname
        match = re.search(r"/([^/]+)", path)
        return match.group(1) if match else None
    
    return None


def build_careers_url(ats_type: ATSType, identifier: str) -> str:
    """Build standard careers URL for ATS.
    
    Args:
        ats_type: The ATS type
        identifier: Company identifier
        
    Returns:
        Full careers URL
    """
    if ats_type == "greenhouse":
        return f"https://boards.greenhouse.io/{identifier}"
    elif ats_type == "lever":
        return f"https://jobs.lever.co/{identifier}"
    elif ats_type == "ashby":
        return f"https://jobs.ashbyhq.com/{identifier}"
    elif ats_type == "workable":
        return f"https://apply.workable.com/{identifier}"
    
    return ""
