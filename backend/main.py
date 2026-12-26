import os
import json
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from typing import List, Dict, Optional
import httpx
from backend.models import PresetEmail, AnalyzeResponse
from backend.tech_analyzer import analyze_email
from backend.scoring import calculate_trust_score
from backend.psych_analyzer import analyze_psychology
import asyncio

# Load brands for typosquatting detection
with open("backend/data/brands.json", "r") as f:
    brands = json.load(f)

# Create FastAPI app
app = FastAPI(title="Phishing & Social-Engineering X-Ray", version="1.0.0")

from fastapi.middleware.cors import CORSMiddleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

import uuid as _uuid
from fastapi import HTTPException as _HTTPException
from pydantic import BaseModel as _BaseModel

_HANDOFF_STORE: dict[str, str] = {}

class _HandoffPayload(_BaseModel):
    raw_email: str

@app.post("/api/handoff")
async def create_handoff(payload: _HandoffPayload):
    scan_id = _uuid.uuid4().hex[:10]
    _HANDOFF_STORE[scan_id] = payload.raw_email
    if len(_HANDOFF_STORE) > 50:
        _HANDOFF_STORE.pop(next(iter(_HANDOFF_STORE)))
    return {"scan_id": scan_id}

@app.get("/api/handoff/{scan_id}")
async def get_handoff(scan_id: str):
    raw_email = _HANDOFF_STORE.get(scan_id)
    if raw_email is None:
        raise _HTTPException(status_code=404, detail="Scan handoff not found or expired")
    return {"raw_email": raw_email}


# Mount static files for frontend
app.mount("/static", StaticFiles(directory="frontend"), name="static")

# Load presets
with open("backend/data/presets.json", "r") as f:
    presets_data = json.load(f)

# Preload presets for caching
presets = [PresetEmail(**preset) for preset in presets_data]

@app.get("/api/presets")
async def get_presets():
    """Return the 3 demo emails."""
    return presets

@app.post("/api/analyze")
async def analyze_email_endpoint(request: dict):
    """Analyze an email for technical and psychological threats."""
    raw_email = request.get("raw_email", "")
    use_demo_cache = request.get("use_demo_cache", False)
    
    if not raw_email:
        raise HTTPException(status_code=400, detail="raw_email is required")
    
    # Perform technical analysis
    technical_analysis = await analyze_email(raw_email, brands, use_demo_cache)
    
    # Perform psychological analysis
    psychological_flags = await analyze_psychology(raw_email)
    
    # Calculate trust score and verdict
    score_calculation = calculate_trust_score(
        technical_analysis.get("headers", []),
        technical_analysis.get("url_analyses", []),
        psychological_flags
    )
    
    # Prepare response
    response = {
        "trust_score": score_calculation["trust_score"],
        "verdict": score_calculation["verdict"],
        "technical_checks": score_calculation.get("technical_checks", []),
        "url_analyses": technical_analysis.get("url_analyses", []),
        "psychological_flags": psychological_flags
    }
    
    return response

# Serve the main index.html file
@app.get("/")
async def read_root():
    return FileResponse("frontend/index.html")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)