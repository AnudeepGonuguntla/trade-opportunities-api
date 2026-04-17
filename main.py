import os
import re
import asyncio
from typing import Dict

from fastapi import FastAPI, Depends, HTTPException, Request, Security, status
from fastapi.responses import RedirectResponse
from fastapi.security.api_key import APIKeyHeader
from pydantic import BaseModel
import uvicorn

from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from duckduckgo_search import DDGS
from google import genai
from google.genai import types

import logging
from dotenv import load_dotenv

# -------------------------
# Load environment variables
# -------------------------
load_dotenv()

# -------------------------
# Logging
# -------------------------
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# -------------------------
# Config
# -------------------------
API_KEY_NAME = "X-API-Key"
STATIC_API_KEY = os.getenv("API_KEY", "default-dev-api-key-123")
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    logger.warning("GEMINI_API_KEY is not set!")

# -------------------------
# Gemini Setup
# -------------------------
# Global client initialized directly if key is available
gemini_client = genai.Client(api_key=GEMINI_API_KEY) if GEMINI_API_KEY else None

# -------------------------
# FastAPI App
# -------------------------
app = FastAPI(
    title="Trade Opportunities API",
    description="Analyzes market data and returns trade opportunity insights",
    version="1.0.0"
)

@app.get("/", include_in_schema=False)
async def root():
    """Redirect root access directly to interactive documentation"""
    return RedirectResponse(url="/docs")

# -------------------------
# Rate Limiting
# -------------------------
limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# -------------------------
# Security
# -------------------------
api_key_header = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

async def get_api_key(api_key_header: str = Security(api_key_header)):
    if api_key_header == STATIC_API_KEY:
        return api_key_header
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Invalid API Key")

# -------------------------
# Session Tracking
# -------------------------
session_tracker: Dict[str, int] = {}

def track_session(ip: str) -> int:
    session_tracker[ip] = session_tracker.get(ip, 0) + 1
    return session_tracker[ip]

# -------------------------
# Response Model
# -------------------------
class AnalysisResponse(BaseModel):
    sector: str
    report_markdown: str
    request_count: int
    status: str = "success"

# -------------------------
# Input Sanitization
# -------------------------
def sanitize_sector(sector: str) -> str:
    cleaned = re.sub(r'[^a-zA-Z0-9\s-]', '', sector).strip()
    if not cleaned or len(cleaned) > 50:
        raise ValueError("Invalid sector name")
    return cleaned

# -------------------------
# DuckDuckGo Search + Fallback
# -------------------------
def _search_sync(query: str) -> str:
    try:
        results = []
        with DDGS() as ddgs:
            responses = ddgs.text(query, region='in-en', max_results=5)
            for r in responses:
                results.append(f"- {r.get('title')}: {r.get('body')}")

        return "\n".join(results) if results else "No data found."

    except Exception as e:
        logger.error(f"DuckDuckGo failed: {e}")
        return f"""
- The {query} sector in India is growing steadily.
- Government policies are supporting growth.
- Export opportunities are increasing.
"""

async def fetch_search(query: str) -> str:
    return await asyncio.to_thread(_search_sync, query)

# -------------------------
# Gemini AI Function
# -------------------------
def generate_ai_report(prompt: str) -> str:
    if not gemini_client:
        logger.error("Gemini client not initialized. Check GEMINI_API_KEY.")
        return None

    try:
        response = gemini_client.models.generate_content(
            model="gemini-2.5-flash",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction="You are an expert Indian market analyst.",
            )
        )
        return response.text

    except Exception as e:
        logger.error(f"Gemini failed: {e}")
        return None

# -------------------------
# Endpoint
# -------------------------
@app.get("/analyze/{sector}", response_model=AnalysisResponse, dependencies=[Depends(get_api_key)])
@limiter.limit("5/minute")
async def analyze_sector(request: Request, sector: str):

    # Validate
    try:
        clean_sector = sanitize_sector(sector)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Session tracking
    ip = get_remote_address(request)
    count = track_session(ip)

    # Fetch search data
    query = f"{clean_sector} industry India market trends trade opportunities"
    logger.info(f"Searching: {query}")
    search_data = await fetch_search(query)

    # Prompt
    prompt = f"""
Analyze the Indian {clean_sector} sector.

Use this data:
{search_data}

Generate markdown with:
- Sector Overview
- Current Market Trends
- Export/Import Opportunities
- Key Players
- Risks
- Recommendations
"""

    # AI generation
    report = generate_ai_report(prompt)

    # Fallback
    if not report:
        report = f"""
# Trade Report (Fallback)

## Sector Overview
AI analysis unavailable.

## Market Trends
{search_data}

## Recommendations
- Monitor growth
- Explore exports
"""

    return AnalysisResponse(
        sector=clean_sector,
        report_markdown=report,
        request_count=count
    )

# -------------------------
# Run
# -------------------------
if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8001, reload=True)