import json
import re
import httpx
import os
from typing import List, Dict, Optional
from pydantic import BaseModel

# Configuration
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "http://localhost:1234/v1")
USE_FALLBACK_ONLY = os.getenv("USE_FALLBACK_ONLY", "false").lower() == "true"

class PsychologicalFlag(BaseModel):
    quote: str
    tactic: str
    explanation: str
    severity: str

class PsychologicalAnalysisResult(BaseModel):
    flags: List[PsychologicalFlag]

def detect_artificial_urgency(text: str) -> List[Dict]:
    """Detect artificial urgency patterns using regex."""
    patterns = [
        r"\b(?:urgent|immediate|asap|act now|limited time|expires|expire|urgent action required)\b",
        r"\b(?:complete|finish|submit|fill out|respond|action needed)\b.*\b(?:within|by|before)\b.*\b(?:hours|minutes|seconds)\b",
        r"\b(?:offer|deal|special|limited|exclusive)\b.*\b(?:time|offer|deal)\b.*\b(?:expires|ending|soon)\b",
        r"\b(?:must|required|mandatory|immediately|now)\b.*\b(?:complete|verify|confirm|update|submit)\b"
    ]
    
    flags = []
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            flags.append({
                "quote": match.group(),
                "tactic": "Artificial Urgency",
                "explanation": "Pressures the reader to act quickly without proper verification",
                "severity": "high"
            })
    
    return flags

def detect_authority_impersonation(text: str) -> List[Dict]:
    """Detect authority impersonation patterns using regex."""
    patterns = [
        r"\b(?:verify|confirm|authenticate|secure|official|government|legal|compliance)\b.*\b(?:account|user|customer|identity)\b",
        r"\b(?:bank|credit|loan|finance|investment|financial)\b.*\b(?:secure|verify|confirm|authentication)\b",
        r"\b(?:you have been selected|special offer|exclusive opportunity|privileged access)\b"
    ]
    
    flags = []
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            flags.append({
                "quote": match.group(),
                "tactic": "Authority Impersonation",
                "explanation": "Uses authority or official status to gain trust",
                "severity": "high"
            })
    
    return flags

def detect_credential_requests(text: str) -> List[Dict]:
    """Detect credential and payment requests using regex."""
    patterns = [
        r"\b(?:password|pin|ssn|social security|credit card|bank account|paypal|payment)\b.*\b(?:enter|provide|share|send)\b",
        r"\b(?:account|login|password|security)\b.*\b(?:verify|confirm|update)\b",
        r"\b(?:provide|send|enter|input)\b.*\b(?:credentials|password|code|token)\b",
        r"\b(?:secure|verified|authenticate)\b.*\b(?:account|login|password)\b"
    ]
    
    flags = []
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            flags.append({
                "quote": match.group(),
                "tactic": "Credential Request",
                "explanation": "Requests sensitive personal or financial information",
                "severity": "high"
            })
    
    return flags

def detect_off_platform_pivots(text: str) -> List[Dict]:
    """Detect off-platform pivot attempts using regex."""
    patterns = [
        r"\b(?:whatsapp|telegram|sms|message)\b.*\b(?:click|link|visit|go to)\b",
        r"\b(?:text|message|chat)\b.*\b(?:link|visit)\b",
        r"\b(?:join|message|send)\b.*\b(?:whatsapp|telegram)\b"
    ]
    
    flags = []
    for pattern in patterns:
        matches = re.finditer(pattern, text, re.IGNORECASE)
        for match in matches:
            flags.append({
                "quote": match.group(),
                "tactic": "Off-Platform Pivot",
                "explanation": "Attempts to move the conversation off the email platform",
                "severity": "medium"
            })
    
    return flags

def detect_psychological_flags(text: str) -> List[Dict]:
    """Detect psychological flags using both LLM and deterministic rules."""
    if USE_FALLBACK_ONLY:
        # Only use deterministic rules
        flags = []
        flags.extend(detect_artificial_urgency(text))
        flags.extend(detect_authority_impersonation(text))
        flags.extend(detect_credential_requests(text))
        flags.extend(detect_off_platform_pivots(text))
        return flags
    
    # Try LLM first, then fallback to deterministic rules
    try:
        # First attempt using LLM
        response = httpx.post(
            f"{LLM_BASE_URL}/chat/completions",
            json={
                "model": "local-model",
                "messages": [
                    {
                        "role": "system",
                        "content": "You are a cybersecurity expert analyzing psychological manipulation tactics in emails. Return only valid JSON with an array of flags, each with 'quote', 'tactic', 'explanation', and 'severity' fields. Keep quotes as they appear in the original text. Use 'high' or 'medium' for severity. Only return JSON."
                    },
                    {
                        "role": "user",
                        "content": f"Analyze this email for psychological manipulation tactics:\n\n{text}\n\nReturn JSON with the flags found."
                    }
                ],
                "temperature": 0.1,
                "timeout": 10
            },
            timeout=10
        )
        
        if response.status_code == 200:
            try:
                result = response.json()
                if "flags" in result:
                    # Validate that each quote appears verbatim in the text
                    valid_flags = []
                    for flag in result["flags"]:
                        if "quote" in flag and isinstance(flag["quote"], str):
                            # Case insensitive check
                            if flag["quote"].lower() in text.lower():
                                valid_flags.append(flag)
                    return valid_flags
            except Exception:
                pass
    except Exception:
        pass
    
    # Fallback to deterministic rules if LLM fails
    flags = []
    flags.extend(detect_artificial_urgency(text))
    flags.extend(detect_authority_impersonation(text))
    flags.extend(detect_credential_requests(text))
    flags.extend(detect_off_platform_pivots(text))
    return flags

async def analyze_psychology(text: str) -> List[Dict]:
    """Analyze psychological manipulation tactics in email text."""
    flags = detect_psychological_flags(text)
    return flags