"""Deduplication utilities for company registry."""

from typing import List, Dict


def deduplicate_companies(companies: List[Dict]) -> List[Dict]:
    """Deduplicate companies based on ATS identifier.
    
    Args:
        companies: List of company dicts
        
    Returns:
        Deduplicated list of companies
    """
    seen = {}
    
    for company in companies:
        key = (company["ats_type"], company["ats_identifier"])
        
        if key not in seen:
            seen[key] = company
    
    return list(seen.values())


def deduplicate_by_domain(companies: List[Dict]) -> List[Dict]:
    """Deduplicate companies based on domain.
    
    Args:
        companies: List of company dicts
        
    Returns:
        Deduplicated list of companies
    """
    seen = {}
    
    for company in companies:
        domain = company.get("domain")
        
        if domain and domain not in seen:
            seen[domain] = company
        elif not domain:
            # If no domain, use ATS identifier as fallback
            key = (company["ats_type"], company["ats_identifier"])
            if key not in seen:
                seen[key] = company
    
    return list(seen.values())
