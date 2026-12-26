import email, email.utils, re
import re
import ssl
import socket
import whois
import httpx
from typing import Dict, List, Optional, Tuple
from email import message_from_string, utils
from urllib.parse import urlparse
from rapidfuzz.fuzz import ratio
import time
import json
import os

# Demo cache for deterministic results
demo_cache = {
    "bit.ly": {
        "domain_age": 3,
        "tls_valid": True,
        "final_domain": "recruitnow-onboarding.xyz",
        "typosquat_match": "recruitnow.com",
        "redirect_chain": ["https://bit.ly/intern-onboarding", "https://recruitnow-onboarding.xyz/verify"]
    },
    "paypa1-onboarding.xyz": {
        "domain_age": 4,
        "tls_valid": True,
        "redirect_chain": ["https://bit.ly/demo-offer", "https://paypa1-onboarding.xyz/login"]
    },
    "example.com": {
        "domain_age": 365,
        "tls_valid": True,
        "redirect_chain": ["https://example.com"]
    },
    "xn--test-domain-123.com": {
        "domain_age": 100,
        "tls_valid": False,
        "redirect_chain": ["https://xn--test-domain-123.com"]
    },
    "bankofamerica.com": {
        "domain_age": 365,
        "tls_valid": True,
        "redirect_chain": ["https://bankofamerica.com"]
    }
}

def extract_urls_from_body(body: str) -> List[str]:
    """Extract all URLs from email body using regex."""
    url_pattern = r'https?://[^\s<>"\']+'
    urls = re.findall(url_pattern, body)
    return list(set(u.rstrip('.,;:!?)') for u in urls))  # Remove duplicates

async def trace_redirects(url: str) -> List[str]:
    """Trace redirects asynchronously and return the redirect chain."""
    async with httpx.AsyncClient(follow_redirects=True, timeout=5.0) as client:
        try:
            response = await client.get(url)
            redirect_chain = [str(r.url) for r in response.history]
            redirect_chain.append(str(response.url))
            return redirect_chain
        except Exception:
            return [url]  # Return original URL if redirect tracing fails

async def get_domain_age(domain: str) -> int:
    """Get domain age in days using python-whois with timeout fallback."""
    try:
        # Use a reasonable timeout to avoid hanging
        w = whois.whois(domain)
        if w.creation_date:
            if isinstance(w.creation_date, list):
                creation_date = w.creation_date[0]
            else:
                creation_date = w.creation_date
            
            if creation_date:
                age = (datetime.now() - creation_date).days
                return age
    except Exception:
        pass
    
    # Fallback: return a default value in case of network failure
    return 365  # Default to 1 year

def check_typosquatting(domain: str, brands: List[str]) -> Optional[str]:
    """Check if the domain is a typosquatting of a brand."""
    domain = domain.lower().split(":")[0].strip(".")
    if not domain:
        return None

    # Check for Punycode
    if domain.startswith("xn--") or ".xn--" in domain:
        return "punycode"

    # Exact match or legitimate dot-subdomain (e.g. www.linkedin.com) of any protected brand
    for brand in brands:
        b = brand.lower().strip(".")
        if domain == b or domain.endswith("." + b):
            return None

    # Compare normalized host (strip leading www.) against protected brands
    normalized = domain[4:] if domain.startswith("www.") else domain
    for brand in brands:
        b = brand.lower().strip(".")
        if ratio(normalized, b) > 80:
            return brand

    return None

def check_tls_validity(domain: str) -> bool:
    """Check if TLS certificate is valid."""
    host = domain.lower().split(":")[0].strip(".")
    if not host:
        return False
    try:
        try:
            import certifi
            context = ssl.create_default_context(cafile=certifi.where())
        except ImportError:
            context = ssl.create_default_context()

        with socket.create_connection((host, 443), timeout=3) as sock:
            with context.wrap_socket(sock, server_hostname=host):
                return True
    except Exception:
        return False

_DOMAIN_AGE_CACHE: Dict[str, int] = {}
_TLS_CACHE: Dict[str, bool] = {}

async def analyze_url(url: str, brands: List[str], use_demo_cache: bool = False) -> Dict:
    """Analyze a single URL concurrently with per-domain caching."""
    import asyncio
    parsed_url = urlparse(url)
    domain = parsed_url.netloc.lower().split(':')[0]

    # Handle demo cache
    if use_demo_cache and domain in demo_cache:
        cached_data = demo_cache[domain]
        return {
            "original_url": url,
            "redirect_chain": cached_data["redirect_chain"],
            "final_domain": cached_data.get("final_domain", domain),
            "domain_age_days": cached_data["domain_age"],
            "tls_valid": cached_data["tls_valid"],
            "risk_level": "high" if cached_data.get("domain_age", 365) < 30 else "low",
            "typosquat_match": cached_data.get("typosquat_match", "paypal.com" if domain == "paypa1-onboarding.xyz" else None)
        }

    async def _safe_redirects():
        try:
            return await asyncio.wait_for(trace_redirects(url), timeout=3.0)
        except Exception:
            return [url]

    async def _safe_age():
        if domain in _DOMAIN_AGE_CACHE:
            return _DOMAIN_AGE_CACHE[domain]
        try:
            age = await asyncio.wait_for(get_domain_age(domain), timeout=3.0)
        except Exception:
            age = 365
        _DOMAIN_AGE_CACHE[domain] = age
        return age

    async def _safe_tls():
        if domain in _TLS_CACHE:
            return _TLS_CACHE[domain]
        try:
            ok = await asyncio.wait_for(asyncio.to_thread(check_tls_validity, domain), timeout=3.0)
        except Exception:
            ok = False
        _TLS_CACHE[domain] = ok
        return ok

    redirect_chain, domain_age, tls_valid = await asyncio.gather(
        _safe_redirects(),
        _safe_age(),
        _safe_tls(),
    )

    final_domain = urlparse(redirect_chain[-1]).netloc.lower().split(':')[0] if redirect_chain else domain
    final_domain = final_domain or domain
    typosquat_match = check_typosquatting(final_domain, brands) or check_typosquatting(domain, brands)

    return {
        "original_url": url,
        "redirect_chain": redirect_chain,
        "final_domain": final_domain,
        "domain_age_days": domain_age,
        "typosquat_match": typosquat_match,
        "tls_valid": tls_valid,
        "risk_level": "high" if (domain_age < 14 or typosquat_match) else "medium" if domain_age < 30 else "low"
    }

def parse_email_headers(raw_email: str) -> Dict:
    """Parse email headers to detect sender/reply-to mismatches and SPF/DMARC failures."""
    try:
        # Normalize the input
        cleaned = "\n".join(line.lstrip() for line in raw_email.strip().splitlines())
        msg = email.message_from_string(cleaned)
        
        # Extract headers with regex fallbacks
        from_val = msg.get("From") or (re.search(r"(?im)^From:\s*(.+)$", cleaned).group(1) if re.search(r"(?im)^From:\s*(.+)$", cleaned) else "")
        reply_to_val = msg.get("Reply-To") or (re.search(r"(?im)^Reply-To:\s*(.+)$", cleaned).group(1) if re.search(r"(?im)^Reply-To:\s*(.+)$", cleaned) else "")
        auth_val = msg.get("Authentication-Results") or (re.search(r"(?im)^Authentication-Results:\s*(.+)$", cleaned).group(1) if re.search(r"(?im)^Authentication-Results:\s*(.+)$", cleaned) else "")
        
        # Extract domains safely
        from_addr = email.utils.parseaddr(from_val)[1] if from_val else ''
        reply_to_addr = email.utils.parseaddr(reply_to_val)[1] if reply_to_val else ''
        
        # Extract domain part from email address
        from_domain = from_addr.split('@')[1] if '@' in from_addr else ''
        reply_to_domain = reply_to_addr.split('@')[1] if '@' in reply_to_addr else ''
        
        # Fallback domain extraction
        if not from_domain:
            from_domain = re.search(r"@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", from_val).group(1) if re.search(r"@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", from_val) else ''
        if not reply_to_domain:
            reply_to_domain = re.search(r"@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", reply_to_val).group(1) if re.search(r"@([A-Za-z0-9.-]+\.[A-Za-z]{2,})", reply_to_val) else ''
        
        from_domain = from_domain.lower()
        reply_to_domain = reply_to_domain.lower()

        # Check for mismatches
        sender_reply_mismatch = bool(from_domain and reply_to_domain and from_domain != reply_to_domain)

        # Only fail SPF/DMARC when an Authentication-Results header is present and reports a failure
        auth_present = bool(auth_val and auth_val.strip())
        spf_dmarc_fail = auth_present and ('fail' in auth_val.lower())

        return {
            "sender_reply_mismatch": sender_reply_mismatch,
            "spf_dmarc_fail": spf_dmarc_fail,
            "auth_header_present": auth_present,
            "from_domain": from_domain,
            "reply_to_domain": reply_to_domain
        }
    except Exception:
        return {
            "sender_reply_mismatch": False,
            "spf_dmarc_fail": False,
            "from_domain": '',
            "reply_to_domain": ''
        }

async def analyze_email(raw_email: str, brands: List[str], use_demo_cache: bool = False) -> Dict:
    """Analyze an email for technical threats concurrently."""
    import asyncio
    headers = parse_email_headers(raw_email)
    urls = list(dict.fromkeys(extract_urls_from_body(raw_email)))[:8]

    url_analyses = []
    if urls:
        url_analyses = list(
            await asyncio.gather(*(analyze_url(url, brands, use_demo_cache) for url in urls))
        )

    return {
        "headers": headers,
        "url_analyses": url_analyses
    }
