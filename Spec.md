# Phishing & Social-Engineering X-Ray — Build Specification

## Goal
Build a local-first web app that analyzes suspicious emails (raw text, headers, or `.eml` files) and URLs. It combines deterministic technical forensics with a local Ollama psychological red-flag analyzer to output a 0–100 Trust Score and an interactive highlighted X-Ray view.

## Local AI Configuration (LM Studio Bionic API)
- Endpoint: OpenAI-compatible chat completions API at `LLM_BASE_URL` (default: `http://localhost:1234/v1`).
- Model: Configurable via `LLM_MODEL` env var (default: `"local-model"` or currently loaded Bionic model).
- Request: Use `httpx.AsyncClient` to POST to `{LLM_BASE_URL}/chat/completions` with `temperature: 0.1` and a strict JSON system prompt.
- Fallback: If `USE_FALLBACK_ONLY=true`, or if the local server is unreachable or times out after 10 seconds, fall back cleanly to the deterministic regex/keyword psychological detector.

## Agent Execution Rules
- Never run `uvicorn` in a blocking foreground command during tests. Use `fastapi.testclient.TestClient` in a short test script that exits cleanly.
- Run automated tests with `USE_FALLBACK_ONLY=true` first so Bionic does not stall or swap models while coding.
- Only edit files scoped to the current task.


## Directory Structure
phishing-xray/
├── SPEC.md
├── requirements.txt
├── backend/
│   ├── main.py              # FastAPI app, routes, static file serving
│   ├── models.py            # Pydantic request/response schemas
│   ├── tech_analyzer.py     # URL extraction, redirect unwrapper, WHOIS, TLS, headers, typosquatting
│   ├── psych_analyzer.py    # Ollama JSON analyzer + regex fallback
│   ├── scoring.py           # Weighted 0-100 Trust Score calculator
│   └── data/
│       ├── brands.json      # 30 commonly spoofed brands/domains
│       └── presets.json     # 3 demo emails with mock headers
└── frontend/
    ├── index.html           # Split-screen X-Ray UI
    └── app.js               # API calls, inline span highlighter, redirect chain renderer

## API Contract
### `GET /api/presets`
Returns the 3 demo emails from `backend/data/presets.json`.

### `POST /api/analyze`
Request JSON:
{
  "raw_email": "string (full email body with optional raw headers)",
  "use_demo_cache": true
}

Response JSON:
{
  "trust_score": 14,
  "verdict": "High Risk",
  "technical_checks": [
    {
      "name": "Domain Age",
      "status": "fail",
      "points_deducted": 35,
      "detail": "Domain registered 4 days ago"
    }
  ],
  "url_analyses": [
    {
      "original_url": "https://bit.ly/demo-offer",
      "redirect_chain": ["https://bit.ly/demo-offer", "https://paypa1-onboarding.xyz/login"],
      "final_domain": "paypa1-onboarding.xyz",
      "domain_age_days": 4,
      "typosquat_match": "paypal.com",
      "tls_valid": true,
      "risk_level": "high"
    }
  ],
  "psychological_flags": [
    {
      "quote": "must complete direct deposit within 2 hours or your offer will be rescinded",
      "tactic": "Artificial Urgency",
      "explanation": "Pressures the reader to act before verifying the sender.",
      "severity": "high"
    }
  ]
}

## Deterministic Scoring Rules (Start at 100, floor at 0)
- Domain age under 14 days: -35 pts (under 30 days: -20 pts)
- From vs. Reply-To domain mismatch or SPF/DMARC fail in headers: -25 pts
- Typosquatting similarity above 80% (without exact match) or Punycode (`xn--`): -30 pts
- Hidden redirect to a different root domain: -15 pts
- Invalid/missing TLS certificate: -15 pts
- Psychological flags: -10 pts per high-severity tactic, -5 pts per medium-severity tactic (capped at -30 pts total)

Verdict bands: 80–100 = "Safe", 50–79 = "Suspicious", 0–49 = "High Risk".
