GEO Insight Backend Architecture
Project Goal

Build a production-quality backend for auditing websites for Generative Engine Optimization (GEO).

The backend is modular, asynchronous, and service-oriented.

## Tech Stack
Python 3.13
FastAPI
Pydantic v2
httpx
asyncio

## Folder Structure
app/

models/
routes/
services/
    discovery/
    fetch/
    extract/
    scoring/
utils/

## Service Pipeline
Website URL

↓

DiscoveryService

↓

PageCandidate

↓

FetchService

↓

FetchedPage

↓

ExtractionService

↓

ExtractedPage

↓

ScoringService

↓

PageScore

↓

AuditResult

↓

Future LLM Analysis

↓

Final GEO Report

## Coding Rules

Every service has exactly one responsibility.

Models contain data only.

No business logic inside models.

One input always produces one output.

No global mutable state.

Prefer async throughout the pipeline.

No AI logic outside ScoringService.

No parsing inside FetchService.

No networking inside ExtractionService.

## Current Sprints

✅ Sprint 1

Application scaffold

Health route

Audit route

✅ Sprint 2

DiscoveryService

robots.txt

sitemap.xml

homepage fallback

PageCandidate

✅ Sprint 3

FetchService

FetchedPage

async HTTP

concurrency

error isolation

✅ Sprint 4

ExtractionService

ExtractedPage

BeautifulSoup parsing

Metadata extraction

Batch extraction

Error isolation

✅ Sprint 5

PageScore model

Deterministic ScoringService

Weighted scoring engine

Component-level findings

Rule-based GEO evaluation

Async batch scoring

Error isolation

⬜ Sprint 6

LLM analysis

Naming Conventions

DiscoveryService

FetchService

ExtractionService

ScoringService

Models always end in

Page

Candidate

Result

## Design Decisions

Discovery never downloads HTML.

Fetch never parses HTML.

Extraction never performs scoring.

Scoring never performs networking.

Each stage produces typed Pydantic models.

One failed page must never fail the entire batch.

## Dependencies

FastAPI

Pydantic

httpx

BeautifulSoup4

lxml

asyncio

## Things Never To Change Without Discussion

Folder structure

Pipeline order

Service boundaries

One responsibility per service

Async public API

Typed Pydantic models

Per-page error isolation

Order preservation

One input → one output

No networking outside Discovery/Fetch

No HTML parsing outside Extraction

No AI outside future LLM layer


## Data Models

PageCandidate
↓
FetchedPage
↓
ExtractedPage
↓
PageScore
↓
AuditResult

## Async Rules

- Public service methods are async.
-CPU-bound work may use asyncio.to_thread() when beneficial.

Services that perform lightweight computation may remain synchronous internally while exposing async public APIs.
- Network I/O uses httpx.AsyncClient.
- Services must not block the event loop.

## Error Handling

- One failed page must never stop the batch.
- Every input page produces exactly one output model.
- Errors are stored inside models instead of raising exceptions.
- Unexpected exceptions are logged.

## Logging

Each service logs:

- Start
- Completion
- Warnings
- Errors
- Page count
- Success count
- Failure count

## Current Models

HealthResponse

AuditRequest

AuditResult

PageCandidate

FetchedPage

ExtractedPage

PageScore

## Current Services

DiscoveryService
FetchService
ExtractionService
ScoringService
AuditService (placeholder)

## Planned Pipeline

Discovery
↓
Fetch
↓
Extract
↓
Score
↓
LLM Analysis
↓
Recommendations
↓
Audit Report

## Git Workflow

After each completed sprint:

git status

git add .

git commit -m "Sprint X: description"

Never begin the next sprint without a clean commit.

## AI Collaboration Rules

- Never rewrite existing modules unless requested.
- Preserve service boundaries.
- Preserve public APIs unless discussed.
- Keep one responsibility per service.
- Add comments for non-obvious logic.
- Prefer extending the pipeline over modifying earlier stages.


## Scoring Philosophy

The scoring layer is deterministic.

No AI is used.

Each page is evaluated independently.

Each scoring component returns:

- normalized score (0–100)
- findings

Overall score is computed as a weighted average of component scores.

Scoring never performs networking.

Scoring never parses HTML.

Scoring operates exclusively on ExtractedPage.


## Pipeline Guarantees

Discovery always returns PageCandidate.

Fetch always returns FetchedPage.

Extraction always returns ExtractedPage.

Scoring always returns PageScore.

One input page always produces one output model.

Failures are isolated per page.

Batch processing never aborts because of a single failure.

Input ordering is preserved across every pipeline stage.

## Service Responsibilities

DiscoveryService

- Discover crawlable pages
- Read robots.txt
- Read sitemap.xml
- Never download HTML

FetchService

- Download HTML
- Capture response metadata
- Never parse HTML

ExtractionService

- Parse HTML
- Extract metadata
- Never perform scoring

ScoringService

- Evaluate ExtractedPage
- Produce deterministic GEO scores
- Produce findings
- Never perform networking
- Never parse HTML

Future LLMService

- AI recommendations
- GEO optimization advice
- Content quality analysis

## Scoring Components

Title

Meta Description

Heading Structure

Canonical URL

Robots Directives

Open Graph Title

Open Graph Description

Content Depth

## Scoring Design Principles

Each scoring category is isolated.

Each category has its own helper function.

No shared mutable scoring state.

Overall score is computed only after every component finishes.

Weights are centralized in a single constant.

Thresholds are centralized constants.

No magic numbers.

All scores use a normalized 0–100 scale.

## Coding Standards

Constants live at module level.

Avoid magic numbers.

One helper function per responsibility.

Public methods orchestrate only.

Business logic lives inside services.

Models contain no logic.

Prefer composition over large methods.

Type hints everywhere.

Comprehensive docstrings.

Structured logging.

No hidden side effects.

## Sprint 5 Deliverables

PageScore model

ScoringService

Weighted scoring

Component scoring

Finding generation

Overall score calculation

Rule-based evaluation

Batch scoring

Per-page error isolation

Structured logging

## Current Pipeline

Website

↓

DiscoveryService ✅

↓

FetchService ✅

↓

ExtractionService ✅

↓

ScoringService ✅

↓

LLM Analysis ⬜

↓

Recommendations ⬜

↓

Audit Report ⬜