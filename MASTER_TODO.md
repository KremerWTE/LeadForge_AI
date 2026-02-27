# LeadForge_AI — Master TODO

**Last Updated:** February 2026
**Overall Completion:** ~40%

---

## 📊 Status Legend

| Symbol | Meaning |
|--------|---------|
| ✅ | Completed |
| 🔄 | In Progress |
| ⬜ | Not Started |
| ❌ | Blocked |
| 🔥 | Critical / High Priority |

---

## 🏗️ Core Infrastructure

| Task | Status | Notes |
|------|--------|-------|
| PostgreSQL schema design | ✅ | Migrations in `db/migrations/` |
| FastAPI app scaffolding | ✅ | `server/server/` with routers |
| SQLAlchemy ORM models | ✅ | Leads, pages, pipeline, outreach |
| Docker Compose setup | ✅ | `docker-compose.yml` |
| Python virtual environment | ✅ | `server/venv/` |
| Next.js 14 frontend scaffold | ✅ | `web/` with TailwindCSS + TypeScript |
| Environment variable config | ✅ | `.env.example` provided |
| `.gitignore` with proper exclusions | ✅ | Root-level |
| `.github/` folder + PR template | ✅ | `.github/PULL_REQUEST_TEMPLATE.md` |
| CI/CD GitHub Actions workflow | ⬜ | `.github/workflows/` is empty |
| Production Dockerfile (frontend) | ⬜ | Backend has one, frontend missing |

---

## 📥 Lead Ingestion

| Task | Status | Notes |
|------|--------|-------|
| CSV import endpoint | ✅ | `server/api/import_routes.py` |
| Manual lead creation API | ✅ | `server/api/leads.py` |
| Lead deduplication by domain | 🔥⬜ | Critical — prevent duplicate leads |
| Field normalization (name, phone) | ⬜ | |
| CRM export integration | ⬜ | Post-MVP |
| Bulk import validation + error report | ⬜ | Show per-row errors on CSV upload |

---

## 🔍 Lead Enrichment

| Task | Status | Notes |
|------|--------|-------|
| Enrichment API route | ✅ | `server/api/enrichment.py` |
| URL/domain scan (tech detection) | ⬜ | Core enrichment feature |
| Job board check (hiring signal) | ⬜ | Hiring = buying signal |
| Social profile scraping | ⬜ | Post-MVP |
| Enrichment snapshot storage | ⬜ | `enrichment_snapshots` table |
| Retry failed enrichment jobs | ⬜ | Background worker pattern |

---

## 📈 Lead Scoring

| Task | Status | Notes |
|------|--------|-------|
| Scoring engine (heuristic 0–100) | 🔄 | Service exists, needs calibration |
| Score reason codes / explanations | ⬜ | Show WHY a score was given |
| Auto-rescore on enrichment update | ⬜ | Trigger rescore when new data arrives |
| Score decay (stale leads) | ⬜ | Post-MVP |
| Manual score override | ⬜ | Admin can override AI score |

---

## 🤖 AI Site Generation

| Task | Status | Notes |
|------|--------|-------|
| Pages API route | ✅ | `server/api/pages.py` |
| LLM service abstraction | ✅ | Swappable OpenAI/Anthropic interface |
| AI-generated page content | 🔄 | Basic implementation exists |
| HTML/CSS page templates | ⬜ | Multiple design templates needed |
| Page preview in dashboard | ⬜ | Live preview before publishing |
| Page hosting / serving | ⬜ | Serve generated pages via URL |
| CTA click tracking on pages | ⬜ | Track when prospect clicks CTA |
| Page version history | ⬜ | Post-MVP |

---

## 🗂️ Pipeline Management

| Task | Status | Notes |
|------|--------|-------|
| Pipeline stages API | ✅ | `server/api/pipeline.py` |
| Stage transitions (kanban-style) | 🔄 | |
| Pipeline view in frontend | ⬜ | Drag-and-drop board |
| Stage-based automation triggers | ⬜ | Post-MVP |

---

## 📬 Outreach & Communication

| Task | Status | Notes |
|------|--------|-------|
| Outreach touch log API | ✅ | `server/api/outreach.py` |
| Communication tracking API | ✅ | `server/api/communication.py` |
| Email template system | ⬜ | Personalized outreach templates |
| Cadence management | ⬜ | Automated follow-up scheduling |
| Task/reminder system | ⬜ | Follow-up reminders per lead |
| Email send integration | ⬜ | SendGrid or similar |
| SMS integration | ⬜ | Post-MVP |

---

## 🖥️ Admin Dashboard (Frontend)

| Task | Status | Notes |
|------|--------|-------|
| Next.js app scaffold | ✅ | `web/src/` |
| Lead list view | 🔄 | |
| Lead detail page | ⬜ | Full lead profile with all data |
| Scoring breakdown view | ⬜ | Show heuristic factors |
| Pipeline kanban board | ⬜ | Drag-and-drop stage management |
| Analytics overview | ⬜ | Conversion rates, funnel metrics |
| CSV upload UI | ⬜ | Drag-and-drop upload with preview |
| AI site generation UI | ⬜ | Trigger + preview generated pages |
| Outreach log view | ⬜ | Timeline of all touches per lead |
| Authentication / login | ⬜ | Admin-only access |

---

## 🔐 Security & Auth

| Task | Status | Notes |
|------|--------|-------|
| API key / JWT authentication | 🔥⬜ | No auth on API currently |
| Role-based access control | ⬜ | Admin vs viewer roles |
| Rate limiting on API | ⬜ | Prevent abuse |
| Input sanitization | ⬜ | SQL injection / XSS prevention |
| Secrets management audit | ⬜ | Ensure no secrets in codebase |

---

## 🧪 Testing

| Task | Status | Notes |
|------|--------|-------|
| Backend test structure | ✅ | `server/tests/` directory exists |
| Unit tests for scoring engine | 🔥⬜ | Most critical logic to test |
| Unit tests for ingestion / dedup | ⬜ | |
| API integration tests | ⬜ | Test all routes end-to-end |
| Frontend component tests | ⬜ | |
| E2E tests (Playwright or Cypress) | ⬜ | Post-MVP |
| Test coverage > 70% | ⬜ | Target for MVP |

---

## 🚀 Deployment & DevOps

| Task | Status | Notes |
|------|--------|-------|
| Docker Compose local dev | ✅ | |
| CI pipeline (GitHub Actions) | 🔥⬜ | Lint + test on every PR |
| Production deployment plan | ⬜ | Fly.io / Railway / Render / VPS |
| Frontend build + deploy | ⬜ | Vercel or self-hosted |
| Database backup strategy | ⬜ | Automated Postgres backups |
| Environment variable management | ⬜ | Use secrets manager in prod |
| Monitoring / alerting | ⬜ | Post-MVP |

---

## 📄 Documentation

| Task | Status | Notes |
|------|--------|-------|
| `LEADFORGE_BLUEPRINT.md` | ✅ | Architecture reference |
| `README.md` | ✅ | Project overview |
| `.env.example` | ✅ | All required env vars listed |
| `SESSION_STARTUP_DIRECTIVE.md` | ✅ | Session protocol |
| `MASTER_TODO.md` (this file) | ✅ | |
| API documentation (Swagger/OpenAPI) | ⬜ | FastAPI auto-generates at `/docs` — verify it's correct |
| Developer setup guide | ⬜ | `docs/DEVELOPMENT.md` |
| Deployment guide | ⬜ | `docs/DEPLOYMENT.md` |

---

## 🎯 MVP Definition

LeadForge v1 MVP requires:

1. ✅ Lead ingestion (CSV + manual)
2. 🔄 Lead scoring (heuristic engine)
3. ⬜ AI site generation (one working template)
4. 🔄 Admin dashboard (lead list + pipeline view)
5. 🔥⬜ API authentication (JWT)
6. ⬜ Basic outreach log (manual touch recording)
7. 🔥⬜ Unit tests for core logic
8. 🔥⬜ CI pipeline

**Estimated MVP Completion:** ~40%

---

## 🔮 Post-MVP Roadmap

- Automated enrichment background jobs (RQ + Redis)
- CRM integrations (HubSpot, Salesforce)
- Email send integration
- AI-powered lead discovery
- Multi-tenant support
- Page hosting and custom domains
- Analytics and reporting dashboard
- Mobile-responsive admin UI

---

**Next Recommended Actions:**
1. Add JWT authentication to FastAPI backend
2. Set up GitHub Actions CI workflow (lint + test)
3. Complete lead scoring unit tests
4. Build lead list + detail pages in frontend dashboard
