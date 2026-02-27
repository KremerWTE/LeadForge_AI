# Session Startup Directive - LeadForge_AI

**Purpose:** Comprehensive startup protocol for every new session

**Target:** Claude Code main instance at session start

**Status:** MANDATORY - Must be executed at the start of every new session

---

## 🚀 Session Startup Protocol

When a new session starts for LeadForge_AI, **IMMEDIATELY execute this protocol:**

### Step 1: Verify Project Context and Branch Safety (30 seconds)

```bash
pwd
git branch --show-current
git status
```

**Expected:**
- Working directory: `C:\Users\Chris Kremer\Documents\GitHub\LeadForge_AI`
- Current branch: `Chris` (primary development branch)
- Status: Clean or with expected changes

**Protected Branches (NO DIRECT COMMITS):**
- `main` or `master`
- Any branch containing: `beta`, `stage`, `production`, `prod`, `deploy`

**Branch Safety Check:**
If you're on a protected branch, **STOP and warn the user**:
```
⚠️ WARNING: Currently on protected branch [{branch_name}]

Protected branches should not receive direct commits.
Please confirm:
1. Create a new feature/dev branch, OR
2. Switch to existing development branch, OR
3. Proceed anyway (requires explicit user confirmation)
```

**Switch to a development branch:**
```bash
# Option 1: Switch to existing dev branch
git checkout {dev_branch_name}
git pull origin {dev_branch_name}

# Option 2: Create new feature branch
git checkout -b feature/{feature_name}
```

---

### Step 2: Sync with Remote

```bash
git fetch origin
CURRENT_BRANCH=$(git branch --show-current)
git pull origin $CURRENT_BRANCH
```

**Note:** If current branch doesn't exist on remote, skip pull (new local branch).

---

### Step 3: Load Project Context

**Read these files to understand current state:**

1. **Latest Session Summary** (HIGHEST PRIORITY)
   - Location: `sessions/` directory
   - Find most recent file by date (format: `YYYY-MM-DD_*.md`)
   - Purpose: Understand what was completed last session

2. **Master TODO List**
   - File: `MASTER_TODO.md`
   - Purpose: Overall project completion status and critical tasks

3. **Analysis / Plan Documents** (if available)
   - Pattern: `*_ANALYSIS.md`, `*_PLAN.md`, `*_TEST_*.md`
   - Read any found documents to understand recent investigations

---

### Step 4: Check Build Status

```bash
# Backend — verify Python dependencies are installed
cd server
./venv/Scripts/python.exe -c "import fastapi, sqlalchemy, psycopg2; print('Backend OK')" 2>/dev/null \
  || echo "⚠️ Backend dependencies may need reinstalling: pip install -r requirements.txt"
cd ..

# Frontend — verify Node dependencies and types compile
cd web
node -e "require('./node_modules/next')" 2>/dev/null \
  || echo "⚠️ Frontend dependencies may need reinstalling: npm install"
cd ..
```

**Expected:** Both backend and frontend dependencies resolve without errors.

**If dependencies are missing:**
```bash
# Backend
cd server && ./venv/Scripts/pip.exe install -r requirements.txt && cd ..

# Frontend
cd web && npm install && cd ..
```

---

### Step 5: Present Session Startup Summary

After loading all context, present this summary:

```markdown
# Session Startup Summary - LeadForge_AI

**Project:** LeadForge_AI
**Branch:** [Current branch from git]
**Branch Status:** [✅ Safe to work / ⚠️ Protected branch]
**Status:** [Clean/Modified]
**Last Session:** [Date from most recent session file, or "No previous session found"]

## 📚 Context Loaded
✅ Latest session summary reviewed (or ⚠️ No previous session found)
✅ Master TODO checked
✅ Git status verified
✅ Build status: [Backend OK / Frontend OK]

## 📊 Current State

**Project Completion:** [% from MASTER_TODO.md]

**Critical Tasks (from MASTER_TODO.md):**
- [List 2-3 highest priority CRITICAL tasks]

**Recent Accomplishments (from last session):**
- [List 2-3 key items from latest session summary]

**Open Items:**
- [List 2-3 pending items from latest session summary]

## 🎯 Recommended Next Steps

1. **[Highest priority task based on last session and TODO]**
2. **[Second priority task]**
3. **[Third priority task]**

What would you like to focus on this session?
```

---

## ⚠️ Critical Rules (Always Active)

### Git Workflow Rules

**✅ ALLOWED:**
- Commit to development/feature branches
- Create PRs to main from feature branches
- Push to non-protected branches

**❌ FORBIDDEN (without explicit user confirmation):**
- Commit directly to `main`, `master`, or any `beta`/`stage`/`production`/`prod`/`deploy` branch
- Force push to any branch
- Delete remote branches
- Amend commits that have been pushed

**Standard Flow:**
```
Chris (dev) → main (via PR/review)
```

### Commit Standards

**✅ DO:**
- Use conventional commit format: `feat/fix/docs/test/chore`
- Write descriptive, focused messages
- Keep commits atomic

**❌ NEVER (ABSOLUTE PROHIBITION):**
- **NEVER add "Co-Authored-By: Claude" or any AI attribution** to commits
- **NEVER add Claude Code attribution links** in commit messages
- **NEVER commit secrets, `.env` files, or credentials**

### File Operations

**✅ Full Permission:**
- Read/write/delete any files in project — no need to ask for file operation permission

**⚠️ Security Sensitive (never commit):**
- `.env` — local secrets
- `web/.env.local` — frontend secrets
- Any file with `SECRET_KEY`, `DATABASE_URL`, or API keys

---

## 📋 Quick Verification Checklist

Before starting work:

- [ ] Current branch identified and checked for protected status
- [ ] If on protected branch, warned user and awaiting confirmation
- [ ] Synced with remote (`git pull` completed)
- [ ] Latest session summary reviewed (if available)
- [ ] `MASTER_TODO.md` checked for critical priorities
- [ ] Build status verified (backend + frontend)
- [ ] Session startup summary presented to user
- [ ] User has confirmed direction OR I've suggested options

---

## 🔧 Troubleshooting

### If User Starts With Generic Request

**Example:** "Let's continue working on the project"

1. Complete startup protocol first
2. Present session startup summary
3. Show recommended next steps based on last session
4. Ask: "Which of these would you like to focus on, or do you have something else in mind?"

### If User Provides Specific Task

**Example:** "Fix the lead scoring bug" or "Add a new API endpoint"

1. Complete startup protocol (quick version)
2. Locate relevant code and documentation
3. Execute the task
4. Create session summary at end if significant work was done

### If Session Summary Files Not Found

1. Check `sessions/` directory for any `.md` files
2. If empty: "No previous session summaries found. Starting fresh."
3. Check `MASTER_TODO.md` for context
4. Present what context is available
5. Suggest creating session summaries going forward

### If Dependencies Are Broken

```bash
# Recreate Python venv
cd server
rm -rf venv
/c/Users/Chris\ Kremer/AppData/Local/Programs/Python/Python311/python.exe -m venv venv
./venv/Scripts/pip.exe install -r requirements.txt
cd ..

# Reinstall Node modules
cd web && rm -rf node_modules && npm install && cd ..
```

---

## 📂 Project Structure

```
LeadForge_AI/
├── .claude/                   # Claude Code settings + session templates
├── .github/                   # GitHub Actions workflows + PR template
├── data/                      # Sample data, seed files, exports
├── docs/                      # Project documentation
├── scripts/                   # Utility scripts (setup, migrations, deploy)
├── sessions/                  # Session summaries (YYYY-MM-DD_desc.md)
├── src/                       # Shared utilities / future packages
├── server/                    # Python FastAPI backend
│   ├── server/api/            # Route handlers (leads, pages, pipeline, etc.)
│   ├── server/models/         # SQLAlchemy ORM models
│   ├── server/services/       # Business logic (scoring, LLM, enrichment)
│   ├── tests/                 # Backend pytest tests
│   ├── requirements.txt
│   └── Dockerfile
├── web/                       # Next.js 14 + TypeScript frontend
│   ├── src/                   # Pages, components, hooks, lib
│   ├── package.json
│   └── next.config.js
├── db/migrations/             # Alembic DB migrations
├── docker-compose.yml
├── .env.example               # Environment variable template
├── MASTER_TODO.md             # Overall project task tracker
├── LEADFORGE_BLUEPRINT.md     # Architecture and design reference
└── SESSION_STARTUP_DIRECTIVE.md  # This file
```

**Key Commands:**
```bash
# Start backend (from server/)
./venv/Scripts/python.exe -m uvicorn server.main:app --reload --port 8000

# Start frontend (from web/)
npm run dev

# Run backend tests (from server/)
./venv/Scripts/python.exe -m pytest

# DB migration (from server/)
./venv/Scripts/python.exe -m alembic upgrade head
```

---

## 🔄 Session End Protocol

At the **end of each session**, complete these tasks:

### 1. Update MASTER_TODO.md (if significant work done)

Update when:
- ✅ Major feature completed (mark done, update completion %)
- ✅ New critical task identified
- ✅ Project completion percentage changed significantly (>5%)

Skip when:
- ❌ Minor bug fixes
- ❌ Documentation-only changes
- ❌ Quick investigation with no deliverables

### 2. Create Session Summary

**Filename:** `sessions/YYYY-MM-DD_brief-description.md`

**Template:** `.claude/SESSION_SUMMARY_TEMPLATE.md`

**Include:**
- Tasks completed with details
- Git commits created
- Build status after session
- Issues encountered and resolved
- Open items and recommended next steps

### 3. Final Consistency Check

- [ ] `MASTER_TODO.md` accurately reflects current state
- [ ] Session summary created with key information
- [ ] All commits pushed to remote
- [ ] No uncommitted changes (unless intentional)
- [ ] No secrets accidentally staged

---

## ✅ Final Checklist

- [ ] `pwd` shows: `C:\Users\Chris Kremer\Documents\GitHub\LeadForge_AI`
- [ ] Git branch identified and protected status checked
- [ ] If on protected branch, user has been warned
- [ ] `git pull` completed successfully
- [ ] Latest session summary reviewed (if available)
- [ ] `MASTER_TODO.md` scanned for critical items
- [ ] Build status checked (backend + frontend)
- [ ] Session startup summary presented to user
- [ ] Recommended next steps provided (minimum 3 options)
- [ ] Awaiting user direction

---

**Created:** December 9, 2025
**Last Updated:** February 2026
**Version:** 3.0
**Status:** ACTIVE - Use at every session start
**Project:** LeadForge_AI (Python FastAPI + Next.js 14 + PostgreSQL)
**Owner:** All Claude Code sessions for this project

**Changelog:**
- v3.0 (Feb 2026): Full rewrite for LeadForge_AI tech stack
  - Replaced `dotnet build` with Python venv + npm dependency checks
  - Updated project structure to reflect actual layout (server/, web/, db/)
  - Added correct startup commands for FastAPI and Next.js
  - Fixed all paths and references for LeadForge stack
  - Added dependency recovery instructions
  - Added `sessions/` and `src/` to project structure
- v2.2 (Dec 10, 2025): Added comprehensive Session End Protocol
- v2.1 (Dec 10, 2025): Removed outdated content, made templates more generic
- v2.0 (Dec 10, 2025): Made branch management generic
- v1.0 (Dec 9, 2025): Initial version
