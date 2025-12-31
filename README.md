# LeadForge

AI-powered lead discovery, management, and personalized landing page generation system.

## Overview

LeadForge is a SQL-backed lead engine that:
1. **Discovers** companies using AI search (Churches, Sprinter Vans, Tech companies, etc.)
2. **Scores** them using transparent heuristics (0-100 scale)
3. **Generates** personalized AI-written landing pages
4. **Tracks** outreach with smart cadence management
5. **Manages** tasks and follow-up reminders

## Key Features

- **AI-Powered Discovery** - Find companies in your target industries using LLM search
- **Leadership Search** - Automatically find CTOs, Pastors, Fleet Managers, etc.
- **Communication Tracking** - Log emails, calls, meetings with full timeline
- **Smart Cadence** - Prevents over-contacting with cooling periods
- **Task Management** - Follow-up reminders that don't let leads slip through

## Tech Stack

- **Database:** PostgreSQL 15+
- **Backend:** Python 3.11+ with FastAPI
- **Frontend:** Next.js 14 with TypeScript
- **Background Jobs:** Python RQ (Redis Queue)
- **LLM:** OpenAI-compatible API (swappable)

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Node.js 18+ (for frontend development)
- Python 3.11+ (for backend development)

### 1. Start Infrastructure

```bash
# Start PostgreSQL and Redis
docker-compose up -d postgres redis
```

### 2. Setup Backend

```bash
cd server

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Copy environment file
cp ../.env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run migrations
psql -U leadforge -d leadforge -f ../db/migrations/001_initial_schema.sql

# Start API server
uvicorn server.main:app --reload --port 8000
```

### 3. Setup Frontend

```bash
cd web

# Install dependencies
npm install

# Start development server
npm run dev
```

### 4. Import Sample Data

```bash
cd server
python -m server.scripts.import_csv ../sample_leads.csv --source "Initial Import"
```

## Project Structure

```
leadforge/
├── db/migrations/          # SQL migrations
├── server/                 # Python FastAPI backend
│   ├── server/
│   │   ├── api/           # API route handlers
│   │   ├── models/        # SQLAlchemy models
│   │   ├── schemas/       # Pydantic schemas
│   │   ├── services/      # Business logic
│   │   ├── workers/       # Background jobs
│   │   └── scripts/       # CLI tools
│   └── tests/
└── web/                    # Next.js frontend
    └── src/
        ├── app/           # Next.js app router
        ├── components/    # React components
        └── lib/           # Utilities and API client
```

## API Endpoints

### Leads
- `GET /api/v1/leads` - List leads with filters
- `POST /api/v1/leads` - Create a new lead
- `GET /api/v1/leads/{id}` - Get lead details
- `PATCH /api/v1/leads/{id}` - Update lead
- `PATCH /api/v1/leads/{id}/stage` - Update pipeline stage
- `POST /api/v1/leads/{id}/score` - Trigger score calculation

### Discovery
- `POST /api/v1/discovery/searches` - Create and run AI search
- `GET /api/v1/discovery/searches/{id}/companies` - List found companies
- `PATCH /api/v1/discovery/companies/{id}/rating` - Rate as good/potential/bad
- `POST /api/v1/discovery/companies/{id}/convert` - Convert to lead
- `POST /api/v1/discovery/companies/{id}/enrich` - Find leadership

### Communication
- `POST /api/v1/communication/contacts` - Add contact to lead
- `POST /api/v1/communication/log` - Log email/call/meeting
- `GET /api/v1/communication/leads/{id}/timeline` - Get activity timeline
- `GET /api/v1/communication/leads/{id}/cadence-check` - Check if OK to contact
- `POST /api/v1/communication/tasks` - Create follow-up task
- `GET /api/v1/communication/tasks/due-today` - Get today's tasks
- `GET /api/v1/communication/tasks/overdue` - Get overdue tasks

### Enrichment
- `GET /api/v1/leads/{id}/enrichment` - List enrichment snapshots
- `POST /api/v1/leads/{id}/enrichment` - Create enrichment snapshot

### Pages
- `GET /api/v1/leads/{id}/page` - Get generated page
- `POST /api/v1/leads/{id}/page` - Generate page
- `POST /api/v1/leads/{id}/page/publish` - Publish page

### Import
- `POST /api/v1/import/csv` - Import leads from CSV

## Scoring Model

Leads are scored 0-100 based on signals indicating need for services:

| Signal | Points | Description |
|--------|--------|-------------|
| No website | 25 | No online presence detected |
| Poor Lighthouse | 20 | Performance score < 30 |
| No SSL | 8 | Missing security certificate |
| Outdated CMS | 7 | Old CMS version detected |
| No contact form | 10 | Missing lead capture |
| No analytics | 5 | Not measuring traffic |
| Hiring tech roles | 15 | Growth signal |
| SMB size (10-50) | 10 | Ideal company size |
| Vertical match | 10 | Target industry |

## Compliance

LeadForge is designed for compliance:

1. **No automated scraping** - All data from user uploads or authorized APIs
2. **Source tracking** - Every lead has a source_id for audit
3. **User responsibility** - Users attest to data ownership
4. **Pluggable connectors** - Enrichment via user-provided API keys

## Environment Variables

```bash
# Database
DATABASE_URL=postgresql+asyncpg://leadforge:leadforge@localhost:5432/leadforge

# Redis
REDIS_URL=redis://localhost:6379/0

# LLM
LLM_PROVIDER=openai  # or anthropic, local
OPENAI_API_KEY=sk-...

# URLs
FRONTEND_URL=http://localhost:3000
PUBLIC_SITE_URL=http://localhost:3000
```

## License

Proprietary - All rights reserved
