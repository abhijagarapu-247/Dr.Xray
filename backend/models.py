from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

class TechnicalCheck(BaseModel):
    name: str
    status: str
    points_deducted: int
    detail: str

class UrlAnalysis(BaseModel):
    original_url: str
    redirect_chain: List[str]
    final_domain: str
    domain_age_days: int
    typosquat_match: Optional[str] = None
    tls_valid: bool
    risk_level: str

class PsychologicalFlag(BaseModel):
    quote: str
    tactic: str
    explanation: str
    severity: str

class AnalyzeResponse(BaseModel):
    trust_score: int
    verdict: str
    technical_checks: List[TechnicalCheck]
    url_analyses: List[UrlAnalysis]
    psychological_flags: List[PsychologicalFlag]

class PresetEmail(BaseModel):
    id: str
    subject: str
    raw_email: str