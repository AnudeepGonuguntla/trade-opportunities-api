# Trade Opportunities API

A robust FastAPI application that analyzes market data and returns trade opportunity insights for specific sectors in India using the Google Gemini AI (1.5 Flash) and DuckDuckGo for live internet search context.

## Requirements
- Python 3.8+
- A Free Google Gemini API Key

## Setup Instructions

1. **Clone or Download the Repository**
2. **Create a Virtual Environment**
   ```bash
   python -m venv .venv
   
   # Windows:
   .venv\Scripts\activate
   
   # Linux/Mac:
   source .venv/bin/activate
   ```
3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```
4. **Set Up Environment Variables**
   - Copy `.env.example` to `.env`
   - Fill in your `GEMINI_API_KEY` and update the `API_KEY` if desired.
   ```bash
   cp .env.example .env
   ```

5. **Run the Server**
   ```bash
   python main.py
   
   # Or using uvicorn directly:
   # uvicorn main:app --reload
   ```
   The API will be available at `http://127.0.0.1:8001`. You can also explore the Swagger documentation at `http://127.0.0.1:8001/docs`.

## How to Get a Free Gemini API Key
1. Go to [Google AI Studio](https://aistudio.google.com/).
2. Sign in with your Google account.
3. Click "Get API key" from the left menu.
4. Click "Create API key in new project" (or select an existing one).
5. Copy the generated key and paste it into your `.env` file as `GEMINI_API_KEY`.

## Usage
Send a GET request to `/analyze/{sector}` with your API key included in the `X-API-Key` header.

### Example using `curl`:
```bash
curl -X 'GET' \
  'http://127.0.0.1:8001/analyze/pharmaceuticals' \
  -H 'accept: application/json' \
  -H 'X-API-Key: trade_api_secure_key_2026'
```

### Response Example:
```json
{
  "sector": "pharmaceuticals",
  "report_markdown": "## Sector Overview\n\nThe pharmaceutical industry in India is...",
  "request_count": 1,
  "status": "success"
}
```

## Features Implemented
- **AI Integration**: Uses `google-genai` connected to the fast and stable `gemini-2.5-flash` model.
- **Live Search**: Uses `duckduckgo-search` to pass live contexts (India + the sector requested) into the AI generation prompt.
- **Security**: 
  - API Key Authentication setup.
  - Rate limiting logic implemented via `slowapi` (5 requests per minute).
  - Pydantic models for request/response validation.
  - Sector input sanitization directly built into the router.
- **Session Tracking**: Track IPs using in-memory Python Dict mappings.
- **Clean Architecture**: Built completely with asynchronous Python patterns for non-blocking I/O tasks.
