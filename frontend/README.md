# GEO Insight -- Frontend

Landing page for GEO Insight, built with Next.js 15 (App Router), TypeScript,
Tailwind CSS, and shadcn/ui-style components. This is a **scaffold only**:
the URL form calls the real backend endpoint, but the backend itself only
returns a placeholder response -- no actual GEO analysis happens yet.

## Stack

- Next.js 15 (App Router) + React 19 + TypeScript
- Tailwind CSS with a custom design-token system (see `app/globals.css`)
- shadcn/ui-style primitives (`components/ui/`) -- hand-added rather than
  pulled via the CLI, but `components.json` documents the CLI config if you
  want to add more official shadcn components later (`npx shadcn@latest add ...`)
- lucide-react for icons

## Project layout

```
app/
  layout.tsx          # Root layout: fonts, metadata
  page.tsx             # Landing page composition
  globals.css          # Design tokens (CSS variables) + base styles
components/
  ui/                   # Reusable primitives: Button, Input, Card
  landing/               # Page sections
    Navbar.tsx
    Hero.tsx
    ParseViewVisual.tsx  # Signature visual: mocked "AI parse" view
    UrlAnalyzeForm.tsx   # Client component, calls the backend
    HowItWorks.tsx
    FeatureGrid.tsx
    Footer.tsx
lib/
  utils.ts              # `cn()` className helper
  api.ts                # Typed client for the backend audit endpoint
types/
  audit.ts               # Mirrors the backend's Pydantic schemas
```

## Setup

```bash
cd frontend
npm install
cp .env.local.example .env.local
```

Make sure `NEXT_PUBLIC_API_BASE_URL` in `.env.local` points at your running
backend (defaults to `http://localhost:8000/api/v1`).

## Run (development)

```bash
npm run dev
```

Visit http://localhost:3000. Submitting a URL in the hero form sends a real
`POST` request to the backend's `/audit` endpoint and displays whatever it
returns (currently a "not implemented yet" placeholder message).

## Design notes

The visual identity is intentionally *not* a generic SaaS template: the
palette is a deep ink-navy surface with a signal-teal accent (standing in
for "machine-legible content") and a violet accent for anything relating to
how an AI engine would cite the page. The hero's signature element,
`ParseViewVisual`, mocks up what it looks like for an AI engine to parse a
page into entities, answerable claims, and citable facts -- static/
illustrative only, no real parsing happens client-side.

## What's intentionally NOT implemented

- Real GEO scoring, findings, or recommendations (backend returns a
  placeholder)
- Authentication / accounts
- Dashboard or report history views
- Any database-backed persistence
