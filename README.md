# Dr.Xray — Phishing & Social-Engineering Inspector

Local-first email forensics dashboard and Gmail Chrome extension for detecting phishing infrastructure and social-engineering tactics.

## Features
- **Technical Forensics:** Evaluates `From` vs. `Reply-To` mismatches, SPF/DKIM/DMARC headers, redirect chains, domain age, typosquatting/Punycode lookalikes, and TLS validity.
- **Split-Screen X-Ray View:** Highlights risky URLs (red) and psychological manipulation phrases (amber) inline with hover tooltips and a 0–100 trust score.
- **Gmail Chrome Extension (MV3):** Auto-scans open Gmail threads via the local FastAPI engine, renders a Shadow DOM verdict card, and provides one-click **Deep Scan** handoff to the full dashboard.

## Quick Start
```bash
pip install -r requirements.txt
USE_FALLBACK_ONLY=true uvicorn backend.main:app --reload --port 8000
```
Open `http://127.0.0.1:8000` in your browser. Remove `USE_FALLBACK_ONLY=true` to run social-engineering analysis against your local LLM server.

## Load the Chrome Extension
1. Navigate to `chrome://extensions` and toggle **Developer mode** on.
2. Click **Load unpacked** and select the `extension/` folder.
3. Open Gmail (`https://mail.google.com`) while the local backend is running.
