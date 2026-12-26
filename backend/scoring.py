from typing import Any, Dict, List
from urllib.parse import urlparse


def _get(obj: Any, key: str, default: Any = None) -> Any:
    return obj.get(key, default) if isinstance(obj, dict) else getattr(obj, key, default)


def _root_domain(url_or_domain: str) -> str:
    val = (url_or_domain or "").strip().lower()
    host = urlparse(val if "://" in val else f"http://{val}").hostname or val
    parts = host.split(".")
    return ".".join(parts[-2:]) if len(parts) >= 2 else host


def calculate_trust_score(
    headers: Any,
    url_analyses: List[Any],
    psychological_flags: List[Any],
) -> Dict[str, Any]:
    score = 100
    checks: List[Dict[str, Any]] = []

    # 1. Header forensics (From vs Reply-To mismatch or SPF/DMARC fail)
    header_dict = headers if isinstance(headers, dict) else {}
    mismatch = bool(header_dict.get("sender_reply_mismatch"))
    spf_fail = bool(header_dict.get("spf_dmarc_fail"))
    if mismatch or spf_fail:
        reasons = []
        if mismatch:
            reasons.append(f"From ({header_dict.get('from_domain')}) != Reply-To ({header_dict.get('reply_to_domain')})")
        if spf_fail:
            reasons.append("SPF/DMARC failed or missing")
        score -= 25
        checks.append({
            "name": "Email Header Authentication",
            "status": "fail",
            "points_deducted": 25,
            "detail": "; ".join(reasons),
        })
    else:
        auth_present = header_dict.get("auth_header_present", True)
        detail = (
            "Sender headers and authentication passed"
            if auth_present
            else "No sender mismatch (raw SPF/DKIM headers unavailable in webmail DOM)"
        )
        checks.append({
            "name": "Email Header Authentication",
            "status": "pass",
            "points_deducted": 0,
            "detail": detail,
        })

    # 2. URL technical checks
    domain_age_deducted = 0
    typosquat_deducted = 0
    redirect_deducted = 0
    tls_deducted = 0

    for u in url_analyses or []:
        final_domain = _get(u, "final_domain", "") or ""
        age = _get(u, "domain_age_days", None)
        typo = _get(u, "typosquat_match", None)
        chain = _get(u, "redirect_chain", []) or []
        tls_valid = _get(u, "tls_valid", True)

        if isinstance(age, (int, float)):
            if age < 14 and domain_age_deducted < 35:
                domain_age_deducted = 35
                checks.append({
                    "name": "Domain Age",
                    "status": "fail",
                    "points_deducted": 35,
                    "detail": f"{final_domain} registered {int(age)} days ago (<14 days)",
                })
            elif age < 30 and domain_age_deducted < 20:
                domain_age_deducted = 20
                checks.append({
                    "name": "Domain Age",
                    "status": "fail",
                    "points_deducted": 20,
                    "detail": f"{final_domain} registered {int(age)} days ago (<30 days)",
                })

        if (typo or "xn--" in final_domain.lower()) and typosquat_deducted == 0:
            typosquat_deducted = 30
            detail = f"{final_domain} mimics {typo}" if typo else f"Punycode domain detected: {final_domain}"
            checks.append({
                "name": "Typosquatting / Homoglyph",
                "status": "fail",
                "points_deducted": 30,
                "detail": detail,
            })

        if len(chain) > 1 and _root_domain(chain[0]) != _root_domain(chain[-1]) and redirect_deducted == 0:
            redirect_deducted = 15
            checks.append({
                "name": "Hidden Redirect",
                "status": "fail",
                "points_deducted": 15,
                "detail": f"Redirects from {_root_domain(chain[0])} to {_root_domain(chain[-1])}",
            })

        if tls_valid is False and tls_deducted == 0:
            tls_deducted = 15
            checks.append({
                "name": "TLS Certificate",
                "status": "fail",
                "points_deducted": 15,
                "detail": f"Invalid or missing TLS certificate on {final_domain}",
            })

    score -= (domain_age_deducted + typosquat_deducted + redirect_deducted + tls_deducted)

    if url_analyses:
        if domain_age_deducted == 0:
            checks.append({"name": "Domain Age", "status": "pass", "points_deducted": 0, "detail": "Established domain age"})
        if typosquat_deducted == 0:
            checks.append({"name": "Typosquatting / Homoglyph", "status": "pass", "points_deducted": 0, "detail": "No lookalike domains detected"})
        if redirect_deducted == 0:
            checks.append({"name": "Hidden Redirect", "status": "pass", "points_deducted": 0, "detail": "No cross-domain redirects detected"})
        if tls_deducted == 0:
            checks.append({"name": "TLS Certificate", "status": "pass", "points_deducted": 0, "detail": "Valid TLS certificate"})

    # 3. Psychological manipulation penalties (capped at -30)
    psych_penalty = 0
    for flag in psychological_flags or []:
        sev = str(_get(flag, "severity", "medium")).lower()
        psych_penalty += 10 if sev == "high" else 5
    psych_penalty = min(psych_penalty, 30)
    score -= psych_penalty

    score = max(0, min(100, int(score)))
    verdict = "Safe" if score >= 80 else ("Suspicious" if score >= 50 else "High Risk")

    return {
        "trust_score": score,
        "verdict": verdict,
        "technical_checks": checks,
    }
