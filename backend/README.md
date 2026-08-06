# GEO Insight – AI-Powered GEO Auditor

A production-oriented backend system for auditing websites for **Generative Engine Optimization (GEO)**.

Unlike traditional SEO auditing tools, GEO Insight evaluates whether a website is structured in a way that makes it easier for AI-powered search engines such as ChatGPT, Google AI Overviews, Claude, Gemini, and Perplexity to understand, summarize, and cite.

The project is built as a modular, asynchronous pipeline where every stage has a single responsibility and communicates using strongly typed Pydantic models.

---

# Project Overview

The audit pipeline performs the following stages:

Website URL
↓
Discovery Service
↓
Fetch Service
↓
Extraction Service
↓
Deterministic GEO Scoring
↓
LLM Analysis (Gemini)
↓
Report Builder
↓
Final Audit Report

Every stage is isolated.

Failure in one page never aborts the entire audit.

---

# Features

## Website Discovery

- robots.txt discovery
- sitemap.xml discovery
- Homepage fallback crawling
- Internal page discovery
- Crawl deduplication

---

## Page Fetching

- Async HTTP requests
- Configurable concurrency
- Redirect support
- Response metadata collection
- Timeout handling
- Error isolation

---

## Content Extraction

Extracts:

- Title
- Meta Description
- Heading hierarchy
- Canonical URL
- Robots directives
- Open Graph metadata
- Main content

Built using BeautifulSoup.

---

## GEO Scoring

Rule-based deterministic scoring.

Current scoring categories:

- Title
- Meta Description
- Heading Structure
- Canonical URL
- Robots
- OpenGraph Title
- OpenGraph Description
- Content Depth

Produces:

- Component scores
- Overall score
- Detailed findings
- Actionable recommendations

---

## AI Analysis

Uses Google's Gemini API to generate:

- Executive Summary
- Strengths
- Weaknesses
- Priority Fixes

If no Gemini API key is configured, the system gracefully degrades and still returns deterministic audit results.

---

## Report Builder

Aggregates:

- Page scores
- Average score
- Pages audited
- Failed pages
- LLM analysis
- Overall audit status

Produces a complete AuditResult returned by the API.

---

# Architecture

```
Audit Request
        │
        ▼
DiscoveryService
        │
        ▼
FetchService
        │
        ▼
ExtractionService
        │
        ▼
ScoringService
        │
        ▼
LLMAnalysisService
        │
        ▼
ReportBuilderService
        │
        ▼
AuditResult
```

---

# Project Structure

```
backend/
│
├── app/
│   ├── config.py
│   ├── main.py
│   │
│   ├── models/
│   │
│   ├── routes/
│   │
│   ├── services/
│   │      discovery/
│   │      fetch/
│   │      extract/
│   │      scoring/
│   │      llm_analysis/
│   │      report/
│   │      audit_service.py
│   │
│   ├── prompts/
│   │
│   └── utils/
│
├── requirements.txt
├── architecture.md
└── .env.example
```

---

# Tech Stack

Backend

- Python 3.13
- FastAPI
- Pydantic v2
- asyncio
- httpx

HTML Processing

- BeautifulSoup4
- lxml
- Trafilatura
- Extruct

AI

- Google Gemini API
- google-genai SDK

Configuration

- python-dotenv
- pydantic-settings

---

# Design Principles

The project follows several architectural principles:

- Single Responsibility Principle
- Service-Oriented Architecture
- Strongly Typed Models
- Dependency Injection
- Async-first Design
- Deterministic Scoring
- Graceful Degradation
- Structured Logging
- Configuration via Environment Variables
- Error Isolation

---

# Error Handling

The pipeline never crashes because of a single page.

Instead:

- Each page carries its own error state.
- Failed pages continue through the pipeline.
- The audit still completes whenever possible.
- Missing Gemini configuration returns a PARTIAL audit instead of failing.
- Unexpected pipeline errors return a valid FAILED AuditResult.

---

# Installation

Clone the repository

```bash
git clone <repository-url>
cd backend
```

Create virtual environment

```bash
python -m venv .venv
```

Activate

Windows

```bash
.venv\Scripts\activate
```

Linux / macOS

```bash
source .venv/bin/activate
```

Install dependencies

```bash
pip install -r requirements.txt
```

Create .env

```bash
cp .env.example .env
```

---

# Environment Variables

Example

```
APP_NAME=GEO Insight API

APP_ENV=local

DEBUG=true

HOST=0.0.0.0

PORT=8000

GEMINI_API_KEY=YOUR_API_KEY

GEMINI_MODEL=gemini-2.0-flash

GEMINI_TIMEOUT_SECONDS=30
```

Gemini is optional.

Without it the API still works.

---

# Running

```bash
uvicorn app.main:app --reload
```

Swagger

```
http://127.0.0.1:8000/docs
```

Health Check

```
GET /api/v1/health
```

Audit Endpoint

```
POST /api/v1/audit
```

---

# Example Request

```json
{
    "url":"https://openai.com"
}
```

---

# Example Response

The API returns

- Audit Status
- Overall Score
- Individual Page Scores
- Findings
- LLM Analysis
- Priority Fixes
- Statistics

---

# What Is Real

Implemented

- Discovery pipeline
- Async Fetching
- HTML Extraction
- Deterministic GEO Scoring
- Gemini Integration
- Report Builder
- Async Orchestration
- REST API
- Swagger Documentation
- Structured Logging

---

# Current Limitations

Currently the project does not support:

- JavaScript rendering (Playwright)
- SPA rendering
- Schema.org analysis
- llms.txt analysis
- AI citation verification
- Historical comparison
- Authentication
- Database
- Background jobs
- Caching

---

# Future Improvements

- Playwright rendering
- Schema.org scoring
- llms.txt support
- AI citation testing
- Multi-model LLM support
- PDF report export
- Dashboard
- Historical audits
- Batch website auditing
- Background processing

---

# Why This Architecture

The backend is intentionally modular.

Each service owns one responsibility.

This makes the system:

- easier to test
- easier to extend
- easier to debug
- easier to replace individual stages
- suitable for future production scaling

---

# License

Created as part of the Phaze AI Product Developer Take-Home Assignment.