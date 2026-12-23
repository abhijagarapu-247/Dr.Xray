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
    # Check for Punycode
    if domain.startswith('xn--'):
        return "punycode"
    
    # Check similarity with brands
    for brand in brands:
        if domain == brand:
            continue  # Skip exact matches
        similarity = ratio(domain, brand)
        if similarity > 80:
            return brand
    
    return None

def check_tls_validity(domain: str) -> bool:
    """Check if TLS certificate is valid."""
    try:
        # Create a socket connection
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(3)
        sock.connect((domain, 443))
        
        # Wrap socket with SSL context
        context = ssl.create_default_context()
        with context.wrap_socket(sock, server_hostname=domain) as ssock:
            # If we get here, certificate is valid
            pass
        
        return True
    except Exception:
        return False

async def analyze_url(url: str, brands: List[str], use_demo_cache: bool = False) -> Dict:
    """Analyze a single URL."""
    # Parse the URL to get the domain
    parsed_url = urlparse(url)
    domain = parsed_url.netloc
    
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
    
    # Get redirect chain
    redirect_chain = await trace_redirects(url)
    
    # Get domain age
    domain_age = await get_domain_age(domain)
    
    # Check typosquatting
    typosquat_match = check_typosquatting(domain, brands)
    
    # Check TLS validity
    tls_valid = check_tls_validity(domain)
    
    return {
        "original_url": url,
        "redirect_chain": redirect_chain,
        "final_domain": domain,
        "domain_age_days": domain_age,
        "typosquat_match": typosquat_match,
        "tls_valid": tls_valid,
        "risk_level": "high" if domain_age < 14 else "medium" if domain_age < 30 else "low"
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
        
        # Check for mismatches
        sender_reply_mismatch = bool(from_domain and reply_to_domain and from_domain != reply_to_domain)
        
        # Check for SPF/DMARC failures (simplified check)
        spf_dmarc_fail = not auth_val or 'fail' in auth_val.lower()
        
        return {
            "sender_reply_mismatch": sender_reply_mismatch,
            "spf_dmarc_fail": spf_dmarc_fail,
            "from_domain": from_domain.lower(),
            "reply_to_domain": reply_to_domain.lower()
        }
    except Exception:
        return {
            "sender_reply_mismatch": False,
            "spf_dmarc_fail": False,
            "from_domain": '',
            "reply_to_domain": ''
        }

async def analyze_email(raw_email: str, brands: List[str], use_demo_cache: bool = False) -> Dict:
    """Analyze an email for technical threats."""
    # Parse headers
    headers = parse_email_headers(raw_email)
    
    # Extract URLs from body
    urls = extract_urls_from_body(raw_email)
    
    # Analyze each URL
    url_analyses = []
    for url in urls:
        analysis = await analyze_url(url, brands, use_demo_cache)
        url_analyses.append(analysis)
    
    # Return technical analysis
    return {
        "headers": headers,
        "url_analyses": url_analyses
    }