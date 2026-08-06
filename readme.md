GEO Insight – AI-Powered Generative Engine Optimization (GEO) Auditor
Overview

GEO Insight is an AI-assisted website auditing platform designed to evaluate how well a website is optimized for Generative Engine Optimization (GEO).

Unlike traditional SEO tools that focus on search engine rankings, GEO Insight evaluates whether a website is structured in a way that allows AI-powered search systems such as ChatGPT, Google AI Overviews, Gemini, Claude, and Perplexity to easily understand, summarize, and cite its content.

The system follows a modular backend architecture where every processing stage has a single responsibility and produces strongly typed outputs.

Features
Backend
Website discovery using robots.txt and sitemap.xml
Homepage fallback discovery
Async page fetching
HTML extraction
Deterministic GEO scoring
LLM-powered report generation (Gemini)
Structured report builder
REST API
Swagger documentation
Environment-based configuration
Structured logging
Graceful degradation
Frontend
Modern Next.js interface
Website URL submission
Backend integration
Audit report display
Responsive UI
Tailwind CSS styling
Architecture
Website URL
        │
        ▼
Discovery Service
        │
        ▼
Fetch Service
        │
        ▼
Extraction Service
        │
        ▼
Scoring Service
        │
        ▼
LLM Analysis Service
        │
        ▼
Report Builder
        │
        ▼
Audit API Response
        │
        ▼
Frontend
Tech Stack
Frontend
Next.js 15
React 19
TypeScript
Tailwind CSS
shadcn/ui
Backend
Python 3.13
FastAPI
Pydantic v2
asyncio
httpx
BeautifulSoup4
lxml
Google Gemini API
Repository Structure
geo-insight/

├── frontend/
│
├── backend/
│
├── README.md
├── architecture.md
└── PROJECT_REPORT.md
How to Run (Under 5 Minutes)
Prerequisites
Python 3.13+
Node.js 20+
npm
Git
Clone Repository
git clone <repository-url>

cd geo-insight
Backend Setup
cd backend

python -m venv .venv

Windows

.venv\Scripts\activate

Linux/macOS

source .venv/bin/activate

Install dependencies

pip install -r requirements.txt

Create a .env file from .env.example

Example:

APP_NAME=GEO Insight API

DEBUG=true

HOST=0.0.0.0

PORT=8000

GEMINI_API_KEY=YOUR_API_KEY

GEMINI_MODEL=gemini-2.0-flash

Run backend

uvicorn app.main:app --reload

Backend

http://127.0.0.1:8000

Swagger

http://127.0.0.1:8000/docs
Frontend Setup

Open another terminal

cd frontend

npm install

cp .env.local.example .env.local

Set

NEXT_PUBLIC_API_BASE_URL=http://localhost:8000/api/v1

Run

npm run dev

Frontend

http://localhost:3000
API

Health

GET /api/v1/health

Audit

POST /api/v1/audit

Example

{
  "url":"https://openai.com"
}
What We Chose to Build

We prioritized building the complete backend processing pipeline rather than focusing on visual features.

Implemented:

Website discovery
Async fetching
HTML extraction
Deterministic GEO scoring
AI analysis layer
Report generation
Audit orchestration
REST API
Configuration management
Logging
Error isolation
Frontend-backend integration
What We Chose to Cut (and Why)

To deliver a robust backend architecture within the assignment timeframe, several features were intentionally deferred.

Not implemented:

User authentication
Database persistence
User accounts
Audit history
Dashboard analytics
Background jobs
PDF export
Playwright-based JavaScript rendering
Schema.org analysis
llms.txt analysis
Deployment
Multi-user support

These features were excluded because they are product enhancements rather than core GEO analysis capabilities.

What's Real vs. Mocked
Real
Website discovery
HTTP crawling
HTML fetching
Metadata extraction
Deterministic scoring
REST API
Swagger documentation
Report assembly
Gemini integration (when API quota is available)
Frontend to backend communication
Partially Implemented
LLM analysis depends on a valid Gemini API key and available API quota.
JavaScript-heavy websites may require browser rendering for complete extraction.
Mocked

None of the core backend pipeline stages are mocked.

The frontend presents the real API response from the backend.

Current Limitations
Dynamic JavaScript rendering is not supported.
Some SPA websites may not expose complete HTML to the fetch layer.
Schema.org structured data is not yet analyzed.
llms.txt is not yet supported.
Gemini analysis depends on API availability and quota.
No persistent storage.
What We'd Build with Another Week

Priority improvements:

Playwright rendering
Schema.org parser
llms.txt support
AI citation analysis
Historical audit storage
PDF report export
Dashboard
Batch audits
Redis caching
Background workers
Docker deployment
CI/CD pipeline
Engineering Principles
Single Responsibility Principle
Modular Service Architecture
Async-first design
Strongly Typed Models
Deterministic scoring before AI analysis
Dependency Injection
Environment-based configuration
Graceful degradation
Structured logging
Per-page error isolation
Project Status
Component	Status
Discovery	✅
Fetch	✅
Extraction	✅ (requires further refinement for some JavaScript-heavy websites)
GEO Scoring	✅
LLM Analysis	✅ (subject to Gemini API availability)
Report Builder	✅
Audit Orchestrator	✅
REST API	✅
Frontend Integration	✅
License

Created as part of the Phaze AI Product Developer Take-Home Assignment.