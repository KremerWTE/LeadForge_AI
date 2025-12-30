# LeadForge v1 Blueprint

## Summary

**LeadForge** is a SQL-backed lead engine + AI site generator that:
1. **Ingests** company leads from permitted sources (user uploads, authorized APIs, CRM exports)
2. **Scores** them on likelihood of needing web/dev services using transparent heuristics
3. **Generates** personalized AI-written landing pages per lead
4. **Tracks** outreach touches and pipeline stages through an admin dashboard

**Tech Stack (v1):**
- **Database:** PostgreSQL 15+
- **Backend:** Python 3.11+ with FastAPI + SQLAlchemy
- **Frontend:** Next.js 14 with TypeScript
- **Background Jobs:** Python RQ (Redis Queue)
- **LLM:** Abstracted interface (OpenAI-compatible, swappable)

---

## A) Architecture Overview

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              LEADFORGE SYSTEM                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐                 │
│  │   INGESTION  │     │  ENRICHMENT  │     │   SCORING    │                 │
│  │              │     │              │     │              │                 │
│  │ • CSV Import │────▶│ • URL Scan   │────▶│ • Heuristic  │                 │
│  │ • API Import │     │   Results    │     │   Engine     │                 │
│  │ • Manual Add │     │ • Tech Stack │     │ • Score 0-100│                 │
│  │ • CRM Sync   │     │ • Job Posts  │     │ • Reason Codes│                │
│  └──────────────┘     └──────────────┘     └──────┬───────┘                 │
│                                                    │                         │
│                                                    ▼                         │
│  ┌──────────────────────────────────────────────────────────────────────┐   │
│  │                         POSTGRESQL DATABASE                           │   │
│  │  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐        │   │
│  │  │ leads   │ │enrichment│ │ scores │ │  pages  │ │outreach │        │   │
│  │  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘        │   │
│  └──────────────────────────────────────────────────────────────────────┘   │
│                                                    │                         │
│                                                    ▼                         │
│  ┌──────────────┐     ┌──────────────┐     ┌──────────────┐                 │
│  │    SITE      │     │    ADMIN     │     │   OUTREACH   │                 │
│  │  GENERATION  │     │  DASHBOARD   │     │   TRACKING   │                 │
│  │              │     │              │     │              │                 │
│  │ • AI Content │     │ • Lead List  │     │ • Touch Logs │                 │
│  │ • Templates  │     │ • Pipeline   │     │ • Page Views │                 │
│  │ • Hosting    │     │ • Analytics  │     │ • CTA Clicks │                 │
│  └──────────────┘     └──────────────┘     └──────────────┘                 │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Data Flow Diagram

```
                    USER-PROVIDED DATA
                          │
    ┌─────────────────────┼─────────────────────┐
    │                     │                     │
    ▼                     ▼                     ▼
┌─────────┐         ┌─────────┐          ┌─────────┐
│  CSV    │         │  CRM    │          │ Manual  │
│ Upload  │         │ Export  │          │  Entry  │
└────┬────┘         └────┬────┘          └────┬────┘
     │                   │                    │
     └───────────────────┼────────────────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │   INGESTION WORKER  │
              │   • Dedupe by domain│
              │   • Normalize names │
              │   • Validate fields │
              └──────────┬──────────┘
                         │
                         ▼
              ┌─────────────────────┐
              │    leads table      │◀────────────────┐
              └──────────┬──────────┘                 │
                         │                            │
                         ▼                            │
              ┌─────────────────────┐                 │
              │  ENRICHMENT WORKER  │                 │
              │  • URL scan results │                 │
              │  • Tech detection   │                 │
              │  • Job board checks │                 │
              └──────────┬──────────┘                 │
                         │                            │
                         ▼                            │
              ┌─────────────────────┐                 │
              │ enrichment_snapshots│                 │
              └──────────┬──────────┘                 │
                         │                            │
                         ▼                            │
              ┌─────────────────────┐                 │
              │   SCORING ENGINE    │                 │
              │   • Calculate score │                 │
              │   • Generate reasons│                 │
              └──────────┬──────────┘                 │
                         │                            │
                         ▼                            │
              ┌─────────────────────┐                 │
              │   scoring_events    │─────────────────┘
              └──────────┬──────────┘   (updates lead.current_score)
                         │
          ┌──────────────┴──────────────┐
          │                             │
          ▼                             ▼
┌─────────────────────┐     ┌─────────────────────┐
│  PAGE GEN WORKER    │     │   ADMIN DASHBOARD   │
│  • AI prompt fill   │     │   • View leads      │
│  • Template render  │     │   • Filter/sort     │
│  • Store content    │     │   • Update stages   │
└──────────┬──────────┘     └──────────┬──────────┘
           │                           │
           ▼                           ▼
┌─────────────────────┐     ┌─────────────────────┐
│   generated_pages   │     │   outreach_touches  │
│   page_renders      │     │   pipeline_history  │
└──────────┬──────────┘     └─────────────────────┘
           │
           ▼
┌─────────────────────┐
│  PUBLIC MICRO-SITE  │
│  /p/{slug}          │
│  • Track views      │
│  • Track CTA clicks │
└─────────────────────┘
```

### Tech Stack Details

| Layer | Technology | Rationale |
|-------|------------|-----------|
| Database | PostgreSQL 15+ | JSONB for flexible enrichment, full-text search, robust |
| Backend API | FastAPI (Python) | Fast development, async support, auto-docs |
| ORM | SQLAlchemy 2.0 | Type hints, async support |
| Background Jobs | RQ (Redis Queue) | Simple, Python-native, easy debugging |
| Frontend | Next.js 14 (App Router) | SSR for micro-sites, React for dashboard |
| Styling | Tailwind CSS | Rapid UI development |
| LLM | OpenAI-compatible API | Abstracted for provider swapping |
| Cache/Queue | Redis | Job queue + optional caching |

---

## B) PostgreSQL Schema

See `db/migrations/001_initial_schema.sql` for the complete migration.

### Key Design Decisions

1. **Lead Uniqueness:** Primary key is `id` (UUID), but unique constraint on `(normalized_domain, normalized_company_name)` prevents duplicates
2. **Enrichment Snapshots:** Immutable records - never update, always insert new snapshot
3. **Scoring History:** Every score calculation creates a new `scoring_event` record
4. **Stage History:** Pipeline changes logged in `pipeline_history` table
5. **Audit Trail:** `audit_logs` captures all significant mutations

### Entity Relationship Summary

```
users (1) ──────────────── (N) leads
  │                              │
  │                              ├── (N) enrichment_snapshots
  │                              │
  │                              ├── (N) scoring_events
  │                              │
  │                              ├── (1) generated_pages ── (N) page_renders
  │                              │
  │                              ├── (N) outreach_touches
  │                              │
  │                              └── (N) pipeline_history
  │
  └──────────────────────── (N) audit_logs

sources (1) ────────────── (N) leads
```

---

## C) Lead Scoring Model

### Scoring Philosophy

The score represents **likelihood of needing services** on a 0-100 scale:
- **0-25:** Low priority - likely has adequate solutions
- **26-50:** Medium priority - some signals of need
- **51-75:** High priority - multiple need indicators
- **76-100:** Critical priority - strong need signals

### Feature Weights (Transparent Heuristics)

| Feature | Max Points | Signal |
|---------|------------|--------|
| No website / domain parked | 25 | No online presence |
| Poor website (Lighthouse < 50) | 20 | Technical issues |
| Outdated tech (old CMS, no HTTPS) | 15 | Technical debt |
| No contact form | 10 | Broken funnel |
| No analytics tags detected | 5 | Not data-driven |
| Active hiring (dev/tech roles) | 15 | Growth + need |
| SMB size (10-200 employees) | 10 | Sweet spot for services |
| Vertical match (user-defined) | Bonus +10 | Strategic fit |

### Scoring Function (Pseudocode)

```python
def calculate_score(lead: Lead, enrichment: EnrichmentSnapshot) -> ScoringResult:
    score = 0
    reasons = []

    # Website presence (0-25 points)
    if not enrichment.has_website or enrichment.domain_parked:
        score += 25
        reasons.append(("no_website", 25, "No functional website detected"))

    # Website quality (0-20 points)
    if enrichment.lighthouse_score is not None:
        if enrichment.lighthouse_score < 30:
            score += 20
            reasons.append(("poor_lighthouse", 20, f"Very poor site performance (score: {enrichment.lighthouse_score})"))
        elif enrichment.lighthouse_score < 50:
            score += 15
            reasons.append(("low_lighthouse", 15, f"Below-average site performance (score: {enrichment.lighthouse_score})"))
        elif enrichment.lighthouse_score < 70:
            score += 8
            reasons.append(("med_lighthouse", 8, f"Moderate site performance (score: {enrichment.lighthouse_score})"))

    # Tech signals (0-15 points)
    tech_score = 0
    if not enrichment.has_ssl:
        tech_score += 8
        reasons.append(("no_ssl", 8, "Website lacks SSL certificate"))
    if enrichment.cms_outdated:
        tech_score += 7
        reasons.append(("outdated_cms", 7, f"Outdated CMS detected: {enrichment.cms_version}"))
    score += min(tech_score, 15)

    # Funnel issues (0-10 points)
    if not enrichment.has_contact_form:
        score += 10
        reasons.append(("no_contact_form", 10, "No contact form detected on website"))

    # Analytics (0-5 points)
    if not enrichment.has_analytics:
        score += 5
        reasons.append(("no_analytics", 5, "No analytics tracking detected"))

    # Hiring signals (0-15 points)
    if enrichment.active_tech_jobs and enrichment.active_tech_jobs > 0:
        hiring_points = min(enrichment.active_tech_jobs * 5, 15)
        score += hiring_points
        reasons.append(("hiring_tech", hiring_points, f"{enrichment.active_tech_jobs} active tech job posting(s)"))

    # Company size (0-10 points)
    if enrichment.employee_count:
        if 10 <= enrichment.employee_count <= 50:
            score += 10
            reasons.append(("smb_sweet_spot", 10, f"SMB size ({enrichment.employee_count} employees) - ideal for services"))
        elif 51 <= enrichment.employee_count <= 200:
            score += 7
            reasons.append(("growing_company", 7, f"Growing company ({enrichment.employee_count} employees)"))

    # Vertical bonus
    if lead.vertical in user_target_verticals:
        score += 10
        reasons.append(("vertical_match", 10, f"Matches target vertical: {lead.vertical}"))

    # Cap at 100
    final_score = min(score, 100)

    return ScoringResult(
        score=final_score,
        reasons=reasons,
        calculated_at=datetime.utcnow()
    )
```

### SQL View for Computed Scores

```sql
-- See the migration file for the full view definition
-- This provides a real-time scoring view based on latest enrichment

CREATE VIEW lead_scores_computed AS
SELECT
    l.id as lead_id,
    l.company_name,
    l.domain,
    -- Calculate score components
    CASE WHEN es.has_website = false OR es.domain_parked = true THEN 25 ELSE 0 END +
    CASE
        WHEN es.lighthouse_score < 30 THEN 20
        WHEN es.lighthouse_score < 50 THEN 15
        WHEN es.lighthouse_score < 70 THEN 8
        ELSE 0
    END +
    LEAST(
        (CASE WHEN es.has_ssl = false THEN 8 ELSE 0 END) +
        (CASE WHEN es.cms_outdated = true THEN 7 ELSE 0 END),
        15
    ) +
    CASE WHEN es.has_contact_form = false THEN 10 ELSE 0 END +
    CASE WHEN es.has_analytics = false THEN 5 ELSE 0 END +
    LEAST(COALESCE(es.active_tech_jobs, 0) * 5, 15) +
    CASE
        WHEN es.employee_count BETWEEN 10 AND 50 THEN 10
        WHEN es.employee_count BETWEEN 51 AND 200 THEN 7
        ELSE 0
    END AS computed_score,
    es.id as enrichment_snapshot_id,
    es.captured_at as enrichment_date
FROM leads l
LEFT JOIN LATERAL (
    SELECT * FROM enrichment_snapshots
    WHERE lead_id = l.id
    ORDER BY captured_at DESC
    LIMIT 1
) es ON true;
```

---

## D) AI-Generated Micro-Site System

### Page Structure

Each generated page contains:
1. **Headline:** Personalized attention-grabber
2. **Diagnosis:** 2-3 sentence summary of observed issues
3. **Quick Wins:** 3 actionable improvements
4. **Case Study Previews:** 2 anonymized examples (from templates)
5. **CTA:** Book a call
6. **FAQ:** 3-4 common questions

### Prompt Template

```
You are writing a personalized outreach landing page for a potential client.

## CONTEXT (from enrichment data)
Company: {{company_name}}
Industry/Vertical: {{vertical}}
Website: {{domain}} ({{website_status}})
{{#if lighthouse_score}}Performance Score: {{lighthouse_score}}/100{{/if}}
{{#if tech_issues}}Technical Issues Detected: {{tech_issues}}{{/if}}
{{#if user_notes}}Additional Context: {{user_notes}}{{/if}}

## CONSTRAINTS (CRITICAL)
- Only reference facts from the CONTEXT above
- If information is unknown, use phrases like "Based on public-facing signals..." or "Many companies in {{vertical}}..."
- Never invent specific metrics, revenue figures, or details not provided
- Maintain a helpful, professional tone - NOT salesy or pushy
- Focus on genuine value and solutions

## OUTPUT FORMAT (JSON)
{
  "headline": "A compelling but honest headline (max 10 words)",
  "diagnosis": "2-3 sentences summarizing what we observed. Be specific only about provided data.",
  "quick_wins": [
    {
      "title": "Quick win title",
      "description": "1-2 sentences on the improvement and its benefit"
    }
  ],
  "case_study_teaser": {
    "industry": "Similar industry to {{vertical}}",
    "outcome": "Generic but believable outcome statement",
    "note": "Details available on request"
  },
  "cta_text": "Action-oriented button text",
  "faqs": [
    {
      "question": "Common question",
      "answer": "Helpful answer"
    }
  ]
}

Generate the landing page content now.
```

### JSON Schema for AI Output

```json
{
  "$schema": "http://json-schema.org/draft-07/schema#",
  "type": "object",
  "required": ["headline", "diagnosis", "quick_wins", "cta_text", "faqs"],
  "properties": {
    "headline": {
      "type": "string",
      "maxLength": 100
    },
    "diagnosis": {
      "type": "string",
      "maxLength": 500
    },
    "quick_wins": {
      "type": "array",
      "minItems": 2,
      "maxItems": 4,
      "items": {
        "type": "object",
        "required": ["title", "description"],
        "properties": {
          "title": { "type": "string", "maxLength": 50 },
          "description": { "type": "string", "maxLength": 200 }
        }
      }
    },
    "case_study_teaser": {
      "type": "object",
      "properties": {
        "industry": { "type": "string" },
        "outcome": { "type": "string" },
        "note": { "type": "string" }
      }
    },
    "cta_text": {
      "type": "string",
      "maxLength": 30
    },
    "faqs": {
      "type": "array",
      "minItems": 2,
      "maxItems": 5,
      "items": {
        "type": "object",
        "required": ["question", "answer"],
        "properties": {
          "question": { "type": "string", "maxLength": 100 },
          "answer": { "type": "string", "maxLength": 300 }
        }
      }
    }
  }
}
```

### Safeguards

1. **Input Validation:** Page generation requires minimum fields (company_name, domain, at least one enrichment snapshot)
2. **Output Validation:** AI response validated against JSON schema before storage
3. **Fact-Checking Prompt:** Explicit instructions to only use provided context
4. **Human Review Flag:** Pages can be marked for review before going live
5. **Regeneration:** Easy to regenerate with updated context

---

## E) Admin Dashboard + API Spec

### UI Routes

| Route | Description |
|-------|-------------|
| `/dashboard` | Overview metrics (lead count by stage, score distribution) |
| `/leads` | Lead list with filters, sorting, bulk actions |
| `/leads/[id]` | Lead detail view with all tabs |
| `/pipeline` | Kanban board for pipeline stages |
| `/settings` | User settings, API keys, import config |

### Lead List Features
- **Filters:** Score range, stage, vertical, source, date range
- **Sort:** Score (desc), last touch, created date
- **Bulk Actions:** Change stage, assign owner, trigger enrichment

### Lead Detail Tabs
1. **Overview:** Score breakdown, stage, key metrics
2. **Enrichment:** All snapshots with diff view
3. **Generated Page:** Preview + regenerate button
4. **Outreach:** Touch log timeline
5. **History:** All changes (stage, score, edits)

### REST API Specification

```yaml
openapi: 3.0.3
info:
  title: LeadForge API
  version: 1.0.0

paths:
  # ===== LEADS =====
  /api/leads:
    get:
      summary: List leads with filters
      parameters:
        - name: score_min
          in: query
          schema: { type: integer }
        - name: score_max
          in: query
          schema: { type: integer }
        - name: stage
          in: query
          schema: { type: string, enum: [new, contacted, qualified, proposal, won, lost] }
        - name: vertical
          in: query
          schema: { type: string }
        - name: source_id
          in: query
          schema: { type: string, format: uuid }
        - name: page
          in: query
          schema: { type: integer, default: 1 }
        - name: limit
          in: query
          schema: { type: integer, default: 50 }
        - name: sort
          in: query
          schema: { type: string, enum: [score_desc, score_asc, created_desc, touched_desc] }
      responses:
        200:
          description: Paginated lead list
          content:
            application/json:
              schema:
                type: object
                properties:
                  data: { type: array, items: { $ref: '#/components/schemas/LeadSummary' } }
                  total: { type: integer }
                  page: { type: integer }
                  pages: { type: integer }

    post:
      summary: Create a new lead
      requestBody:
        content:
          application/json:
            schema: { $ref: '#/components/schemas/LeadCreate' }
      responses:
        201:
          description: Lead created

  /api/leads/{id}:
    get:
      summary: Get lead detail
      responses:
        200:
          description: Full lead with enrichment and score breakdown
          content:
            application/json:
              schema: { $ref: '#/components/schemas/LeadDetail' }

    patch:
      summary: Update lead fields
      requestBody:
        content:
          application/json:
            schema: { $ref: '#/components/schemas/LeadUpdate' }

  /api/leads/{id}/stage:
    patch:
      summary: Update lead stage (logged to pipeline_history)
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                stage: { type: string }
                notes: { type: string }

  /api/leads/{id}/score:
    post:
      summary: Trigger score recalculation
      responses:
        200:
          description: New scoring event created

  /api/leads/{id}/enrich:
    post:
      summary: Trigger enrichment job
      responses:
        202:
          description: Enrichment job queued

  # ===== GENERATED PAGES =====
  /api/leads/{id}/page:
    get:
      summary: Get generated page content
    post:
      summary: Generate/regenerate page
      requestBody:
        content:
          application/json:
            schema:
              type: object
              properties:
                force_regenerate: { type: boolean }

  /api/leads/{id}/page/publish:
    post:
      summary: Publish page (make accessible)

  # ===== OUTREACH =====
  /api/leads/{id}/touches:
    get:
      summary: List outreach touches
    post:
      summary: Log a touch
      requestBody:
        content:
          application/json:
            schema: { $ref: '#/components/schemas/TouchCreate' }

  # ===== ANALYTICS =====
  /api/leads/{id}/analytics:
    get:
      summary: Get page view and CTA click stats

  # ===== IMPORT =====
  /api/import/csv:
    post:
      summary: Import leads from CSV
      requestBody:
        content:
          multipart/form-data:
            schema:
              type: object
              properties:
                file: { type: string, format: binary }
                source_name: { type: string }

  # ===== PIPELINE =====
  /api/pipeline/summary:
    get:
      summary: Get counts by stage for kanban

components:
  schemas:
    LeadSummary:
      type: object
      properties:
        id: { type: string, format: uuid }
        company_name: { type: string }
        domain: { type: string }
        current_score: { type: integer }
        stage: { type: string }
        vertical: { type: string }
        last_touch_at: { type: string, format: date-time }

    LeadDetail:
      allOf:
        - $ref: '#/components/schemas/LeadSummary'
        - type: object
          properties:
            score_breakdown: { type: array, items: { $ref: '#/components/schemas/ScoreReason' } }
            enrichment_snapshots: { type: array }
            generated_page: { $ref: '#/components/schemas/GeneratedPage' }
            pipeline_history: { type: array }

    ScoreReason:
      type: object
      properties:
        code: { type: string }
        points: { type: integer }
        explanation: { type: string }

    LeadCreate:
      type: object
      required: [company_name, domain]
      properties:
        company_name: { type: string }
        domain: { type: string }
        vertical: { type: string }
        source_id: { type: string, format: uuid }
        notes: { type: string }

    TouchCreate:
      type: object
      required: [touch_type]
      properties:
        touch_type: { type: string, enum: [email, call, linkedin, meeting, other] }
        subject: { type: string }
        notes: { type: string }
        occurred_at: { type: string, format: date-time }
```

### Page Analytics Tracking

Public micro-site endpoints:
- `GET /p/{slug}` - Renders page, logs view
- `POST /p/{slug}/cta` - Logs CTA click, returns calendar link

---

## F) Implementation Plan

### Day 1-2: Foundation

| Task | Time | Details |
|------|------|---------|
| Project setup | 2h | Initialize repos, Docker Compose (Postgres + Redis) |
| Database schema | 3h | Write and run migrations |
| Core models | 2h | SQLAlchemy models with relationships |
| Basic API | 4h | CRUD for leads, health checks |
| CSV import | 3h | Parser with validation and deduplication |

### Day 3-4: Scoring & Enrichment

| Task | Time | Details |
|------|------|---------|
| Scoring engine | 4h | Heuristic calculator + reason codes |
| Enrichment worker | 4h | RQ job, mock enrichment for v1 |
| Scoring SQL view | 2h | Computed score view |
| API endpoints | 2h | Score trigger, enrichment trigger |

### Day 5-6: AI Page Generation

| Task | Time | Details |
|------|------|---------|
| LLM abstraction | 2h | Provider-agnostic interface |
| Prompt builder | 3h | Template with context injection |
| Generation worker | 3h | RQ job for page generation |
| Page storage | 2h | DB model, versioning |
| Public page render | 2h | Next.js dynamic route |

### Day 7-8: Dashboard UI

| Task | Time | Details |
|------|------|---------|
| Next.js setup | 2h | App router, Tailwind, API client |
| Lead list page | 4h | Table with filters, pagination |
| Lead detail page | 4h | Tabs, score breakdown, actions |
| Pipeline kanban | 3h | Drag-drop stage changes |

### Day 9-10: Polish & Deploy

| Task | Time | Details |
|------|------|---------|
| Outreach logging | 2h | Touch CRUD, timeline UI |
| Page analytics | 2h | View/click tracking |
| Error handling | 2h | Global handlers, validation |
| Documentation | 2h | README, env setup |
| Deploy prep | 2h | Docker prod config |

### Seed Data Approach

1. Prepare `seed_leads.csv` with columns: `company_name,domain,vertical,notes`
2. Run import script: `python -m server.scripts.import_csv seed_leads.csv --source "Initial Seed"`
3. Trigger bulk enrichment: `python -m server.scripts.enrich_all`
4. Trigger bulk scoring: `python -m server.scripts.score_all`

### Local Dev Instructions

```bash
# 1. Clone and setup
git clone <repo>
cd leadforge

# 2. Start infrastructure
docker-compose up -d postgres redis

# 3. Setup Python environment
cd server
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows
pip install -r requirements.txt

# 4. Run migrations
alembic upgrade head

# 5. Start API server
uvicorn server.main:app --reload --port 8000

# 6. Start worker (new terminal)
rq worker leadforge-queue

# 7. Start frontend (new terminal)
cd ../web
npm install
npm run dev
```

### Environment Variables

```bash
# Database
DATABASE_URL=postgresql://leadforge:leadforge@localhost:5432/leadforge

# Redis
REDIS_URL=redis://localhost:6379/0

# LLM
LLM_PROVIDER=openai  # or anthropic, local
OPENAI_API_KEY=sk-...

# App
SECRET_KEY=<random-string>
FRONTEND_URL=http://localhost:3000
PUBLIC_SITE_URL=http://localhost:3000

# Optional enrichment APIs (add as needed)
# CLEARBIT_API_KEY=...
# HUNTER_API_KEY=...
```

---

## G) Code Scaffolding

See the `/server`, `/web`, and `/db` directories for complete implementation.

### Repository Structure

```
leadforge/
├── docker-compose.yml
├── .env.example
├── README.md
│
├── db/
│   └── migrations/
│       └── 001_initial_schema.sql
│
├── server/
│   ├── requirements.txt
│   ├── alembic.ini
│   ├── server/
│   │   ├── __init__.py
│   │   ├── main.py              # FastAPI app
│   │   ├── config.py            # Settings
│   │   ├── database.py          # DB connection
│   │   ├── models/              # SQLAlchemy models
│   │   ├── schemas/             # Pydantic schemas
│   │   ├── api/                 # Route handlers
│   │   ├── services/            # Business logic
│   │   ├── workers/             # RQ jobs
│   │   └── scripts/             # CLI tools
│   └── tests/
│
└── web/
    ├── package.json
    ├── next.config.js
    ├── tailwind.config.js
    ├── src/
    │   ├── app/
    │   │   ├── layout.tsx
    │   │   ├── page.tsx
    │   │   ├── dashboard/
    │   │   ├── leads/
    │   │   ├── pipeline/
    │   │   └── p/[slug]/        # Public micro-site
    │   ├── components/
    │   └── lib/
    └── public/
```

---

## Compliance Note

### How LeadForge Avoids ToS/Robots Violations

1. **No Automated Scraping:** The system does not crawl or scrape websites. All lead data comes from:
   - User-uploaded CSV files
   - User-provided CRM exports
   - Manual data entry
   - APIs the user is authorized to use (with their own API keys)

2. **Enrichment Design:**
   - Enrichment connectors are **pluggable** - user provides their own API keys
   - URL scan results must be **user-provided** (e.g., user runs Lighthouse locally and uploads results)
   - Job board data comes from **official APIs or RSS feeds** where ToS permits
   - No automated access to LinkedIn - only user-exported data

3. **Data Provenance:**
   - Every lead has a `source_id` linking to how it was obtained
   - `sources` table tracks the origin (CSV upload, manual, API name)
   - Audit log captures all data mutations

4. **User Responsibility:**
   - Users attest to having rights to the data they upload
   - Terms of service (when deployed) require compliance with data sources

5. **No "Delivered Lists":**
   - System does not provide pre-populated lead lists
   - All leads must be imported by the user from their own sources
