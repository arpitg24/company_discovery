# Architecture

## Overview

The company discovery engine is a modular system designed to discover companies and their ATS pages without ranking, scoring, or LLM reasoning.

## Core Modules

### 1. ATS Detector (`ats_detector.py`)
- **Purpose**: Detect ATS provider from URLs and extract company identifiers
- **Supported ATS**: Greenhouse, Lever, Ashby
- **Key Functions**:
  - `detect_ats(url)`: Returns ATS type or None
  - `extract_ats_identifier(url, ats_type)`: Extracts company slug from URL
  - `build_careers_url(ats_type, identifier)`: Builds standard careers URL

### 2. Domain Resolver (`domain_resolver.py`)
- **Purpose**: Extract and normalize company domains
- **Key Functions**:
  - `extract_domain_from_url(url)`: Extracts domain from URL
  - `normalize_domain(domain)`: Normalizes to lowercase without www
  - `domain_from_linkedin_url(linkedin_url)`: Placeholder for future implementation

### 3. LinkedIn Discovery (`linkedin_discovery.py`)
- **Purpose**: Discover companies from LinkedIn job searches
- **Data Structures**:
  - `LinkedInJob`: Dataclass for job information
- **Key Functions**:
  - `search_linkedin_jobs(query)`: Search LinkedIn (requires auth in production)
  - `extract_company_from_linkedin_job(job)`: Extract company if ATS detected
  - `discover_companies_from_linkedin(queries)`: Batch discovery

### 4. Google Discovery (`google_discovery.py`)
- **Purpose**: Discover companies from ATS-specific Google searches
- **Key Functions**:
  - `search_google(query)`: Search Google (requires API in production)
  - `extract_company_from_ats_url(url, source_query)`: Extract company from ATS URL
  - `discover_companies_from_google(queries)`: Batch discovery

### 5. Deduplicator (`deduplicator.py`)
- **Purpose**: Remove duplicate companies from registry
- **Key Functions**:
  - `deduplicate_companies(companies)`: Deduplicate by ATS identifier
  - `deduplicate_by_domain(companies)`: Deduplicate by domain

### 6. Discovery Engine (`discovery_engine.py`)
- **Purpose**: Main orchestration engine
- **Key Class**: `DiscoveryEngine`
  - `discover_from_linkedin(queries)`: Run LinkedIn discovery
  - `discover_from_google(queries)`: Run Google discovery
  - `deduplicate()`: Deduplicate all companies
  - `to_json()`: Export to JSON
  - `save_to_file(filepath)`: Save to file

## Data Flow

```
LinkedIn Queries → LinkedIn Discovery → Company Extraction →
Google Queries → Google Discovery → Company Extraction →
Deduplication → JSON Output
```

## Output Schema

```json
{
  "company_name": "string",
  "domain": "string|null",
  "ats_type": "greenhouse|lever|ashby",
  "ats_identifier": "string",
  "careers_url": "string",
  "discovered_from": "linkedin|google",
  "source_query": "string"
}
```

## Production Requirements

### LinkedIn
- Official LinkedIn API access OR
- Proxy service with authentication OR
- Selenium/Puppeteer with headless browser

### Google
- Google Custom Search API OR
- Proxy service with authentication OR
- Selenium/Puppeteer with headless browser

### Domain Resolution
- Additional service to resolve company domains from LinkedIn pages
- Could use: Clearbit, Crunchbase, or custom scraping

## Testing

- `test_ats_detection.py`: Tests ATS detection logic
- `test_discovery.py`: Tests discovery pipeline with mock data
- `example_usage.py`: Demonstrates full workflow

## Design Principles

1. **Discovery Only**: No ranking, scoring, or recommendations
2. **ATS-First**: Only keep companies with supported ATS systems
3. **Structured Output**: Clean JSON format for downstream pipeline
4. **Modular**: Each module can be used independently
5. **Testable**: Mock data for testing without external dependencies

## Future Enhancements

- Add more ATS providers (Workable, Jobvite, etc.)
- Implement domain resolution from LinkedIn
- Add caching for discovered companies
- Add incremental discovery (only new companies)
- Add company metadata (size, location, industry)
