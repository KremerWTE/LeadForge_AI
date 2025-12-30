# Session Startup Directive - LeadForge_AI

**Purpose:** Comprehensive startup protocol for every new session

**Target:** Claude Code main instance at session start

**Status:** MANDATORY - Must be executed at the start of every new session

---

## 🚀 Session Startup Protocol

When a new session starts for LeadForge_AI, **IMMEDIATELY execute this protocol:**

### Step 1: Verify Project Context and Branch Safety (30 seconds)

```bash
# Verify we're in the correct project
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
- Examples: `beta`, `stage-deploy`, `production`, `beta-test`, etc.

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

**User should switch to a development branch:**
```bash
# Option 1: Switch to existing dev branch
git checkout {dev_branch_name}
git pull origin {dev_branch_name}

# Option 2: Create new feature branch from current branch
git checkout -b feature/{feature_name}
```

---

### Step 2: Sync with Remote

```bash
# Always pull latest changes at session start
git fetch origin

# Pull from current branch (get branch name dynamically)
CURRENT_BRANCH=$(git branch --show-current)
git pull origin $CURRENT_BRANCH
```

**Check for changes:**
- New commits from remote
- New files or features
- Any merge conflicts

**Note:** If current branch doesn't exist on remote, skip pull (new local branch)

---

### Step 3: Load Project Context

**Read these files to understand current state:**

1. **Latest Session Summary** (HIGHEST PRIORITY)
   - Location: `sessions/` directory
   - Find most recent file by date (format: `YYYY-MM-DD_*.md`)
   - Purpose: Understand what was completed last session
   - Key Info: Last commits, current state, open items, next steps

2. **Master TODO List**
   - File: `MASTER_TODO.md`
   - Purpose: Overall project completion status and critical tasks
   - Key Info: Priorities, remaining work, completion percentage

3. **Detailed TODO**
   - File: `todo.md`
   - Purpose: Detailed task breakdown by category
   - Key Info: Security tasks, test coverage, integration testing

---

### Step 4: Check for Analysis Documents (If Available)

Look for analysis and planning documents in the root directory:
- Pattern: `*_ANALYSIS.md` - Error analysis, requirements analysis
- Pattern: `*_PLAN.md` - Implementation plans
- Pattern: `*_TEST_*.md` - Testing plans and results
- Read any found documents to understand recent investigations or planned work

---

### Step 5: Check Build Status

```bash
# Quick build verification
dotnet build
```

**Expected:** 0 errors, warnings acceptable

---

### Step 6: Present Session Startup Summary

After loading all context, present this summary to the user:

```markdown
# Session Startup Summary - LeadForge_AI

**Project:** LeadForge_AI
**Branch:** [Current branch from git]
**Branch Status:** [✅ Safe to work / ⚠️ Protected branch]
**Status:** [Clean/Modified]
**Last Session:** [Date from most recent session file]

## 📚 Context Loaded
✅ Latest session summary reviewed
✅ Master TODO checked
✅ Detailed TODO reviewed
✅ Git status verified
✅ Build status: [0 errors / X warnings]

## 📊 Current State

**Project Completion:** [% from MASTER_TODO.md]

**Critical Tasks (from todo.md):**
- [List 2-3 highest priority CRITICAL tasks]

**Recent Accomplishments (from last session):**
- [List 2-3 key items from latest session summary]

**Open Items:**
- [List 2-3 pending items from latest session summary]

## 🎯 Recommended Next Steps

Based on the latest session and project state, I recommend:

1. **[Highest priority task based on last session and TODO]**
2. **[Second priority task]**
3. **[Third priority task]**

Or you can provide specific instructions for what you'd like to work on.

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
- Commit directly to protected branches:
  - `main` or `master`
  - Any branch containing: `beta`, `stage`, `production`, `prod`, `deploy`
- Force push to any branch
- Delete remote branches
- Amend commits that have been pushed

**Standard Flow:**
```
feature/dev branch → main (via PR/review)
```

**Protected Branch Detection:**
A branch is considered protected if it:
- Exactly matches: `main`, `master`
- Contains any of: `beta`, `stage`, `production`, `prod`, `deploy`
- Examples of protected: `beta`, `stage-deploy`, `production-hotfix`, `beta-test`

### Commit Standards

**✅ DO:**
- Use conventional commit format (feat/fix/docs/test/chore)
- Write descriptive messages
- Keep commits focused and atomic

**❌ NEVER (CRITICAL - ABSOLUTE PROHIBITION):**
- **NEVER add "Co-Authored-By: Claude" to any commit** (this is explicitly forbidden)
- **NEVER add any co-author attribution** in commit messages
- **NEVER add Claude Code attribution links** in commit messages
- **NEVER commit secrets or credentials** to the repository

**Git Commit Attribution Rule:**
All commits must appear as authored solely by the human user. Claude Code is a tool
used by the developer, not a co-author. Do not add any AI attribution to commits.

### File Operations

**✅ Full Permission:**
- Read/write/delete ANY files in project
- No need to ask permission for file operations
- Proceed with confidence

**⚠️ Security Sensitive:**
- `appsettings.json` - Contains credentials (note: should be moved to env vars)
- `appsettings.Production.json` - Production credentials
- Never commit actual secrets

---

## 📋 Quick Verification Checklist

Before starting work, verify:

- [ ] Current branch identified and checked for protected status
- [ ] If on protected branch, warned user and awaiting confirmation
- [ ] Synced with remote (git pull completed for current branch)
- [ ] Latest session summary reviewed
- [ ] Master TODO checked for priorities
- [ ] Build status verified (0 errors)
- [ ] Session startup summary presented to user
- [ ] User has confirmed direction OR I've suggested options

---

## 🔧 Troubleshooting

### If User Starts With Generic Request

**Example:** "Let's continue working on the project"

**Response:**
1. Complete startup protocol first
2. Present session startup summary
3. Show recommended next steps based on last session
4. Ask: "Which of these would you like to focus on, or do you have something else in mind?"

### If User Provides Specific Task

**Example:** "Fix the authentication bug" or "Add unit tests for X"

**Response:**
1. Complete startup protocol (quick version if time-sensitive)
2. Locate relevant documentation (analysis docs, existing code)
3. Review the specific section needed
4. Execute the task
5. Create session summary at end if significant work was done

### If Session Summary Files Not Found

**Response:**
1. Check `sessions/` directory for any .md files
2. If empty: "No previous session summaries found. This may be the first session or summaries need to be created."
3. Check `todo.md` and `MASTER_TODO.md` for context
4. Present what context is available
5. Suggest creating session summaries going forward

---

## 🎯 Success Criteria

**Session startup is successful when:**

1. ✅ Current branch identified and safety verified (not a protected branch)
2. ✅ Synced with remote (git pull from current branch)
3. ✅ Latest session summary reviewed
4. ✅ TODO files checked for priorities
5. ✅ Build status verified
6. ✅ Session startup summary presented with branch status
7. ✅ User confirms direction OR I've provided clear options

**Time to complete:** ~1-2 minutes

**User experience:** Clear, concise summary of project state with actionable next steps

---

## 📝 Session Startup Template (Internal Use)

```markdown
# Session Startup Summary - LeadForge_AI

**Project:** LeadForge_AI
**Branch:** [current_branch_name]
**Branch Status:** ✅ Safe to work (or ⚠️ Protected branch - needs confirmation)
**Status:** [Clean/Modified - files changed count if any]
**Last Session:** [Date from most recent session file, or "No previous session found"]

## 📚 Context Loaded
✅ Latest session summary reviewed (or ⚠️ No previous session found)
✅ Master TODO checked
✅ Detailed TODO reviewed
✅ Git status verified
✅ Build status: [X errors, Y warnings]

## 📊 Current State

**Project Completion:** [% from MASTER_TODO.md]

**Critical Tasks:**
- [List top 2-3 CRITICAL priority items from todo.md]

**Recent Accomplishments:**
- [List 2-3 items from last session summary, or "First session"]

**Open Items:**
- [List 2-3 pending items from last session, or "To be determined"]

## 🎯 Recommended Next Steps

Based on latest session and TODO priorities:

1. **[Highest priority from TODO or logical next step from last session]**
2. **[Second priority task]**
3. **[Third priority task]**

What would you like to focus on this session?
```

---

## 📂 Project-Specific Paths

**Key Files:**
- Session summaries: `sessions/*.md`
- Master TODO: `MASTER_TODO.md`
- Detailed TODO: `todo.md`
- Analysis docs: `*_ANALYSIS.md`, `*_PLAN.md` (if exist)
- Build: `dotnet build` (solution in root)

**Key Directories:**
- `sessions/` - Session summaries
- `.github/workflows/` - CI/CD pipelines (if applicable)

**Configuration:**
- Project-specific configuration files (update as needed for LeadForge_AI)

---

## 🔄 Session End Protocol

At the **end of each session**, complete these tasks to ensure the next session starts with accurate context:

### 1. Update TODO Files (MANDATORY for Major Work)

**Update `MASTER_TODO.md` if:**
- ✅ Major feature completed (mark as done, update completion %)
- ✅ New critical task identified (add to critical tasks section)
- ✅ Project completion percentage changed significantly (>5%)
- ✅ New major category of work discovered
- ✅ Deployment status changed (new workflows, production changes)

**Update `todo.md` if:**
- ✅ Tasks completed (mark with [x])
- ✅ Task priorities changed (move between CRITICAL/HIGH/MEDIUM/LOW)
- ✅ New tasks discovered during implementation
- ✅ Tasks no longer relevant (remove or mark as cancelled)
- ✅ New sub-tasks identified for existing work
- ✅ Dependencies or blockers identified/resolved

**When to skip TODO updates:**
- ❌ Minor bug fixes that don't complete a task
- ❌ Documentation-only changes
- ❌ Small refactoring or code cleanup
- ❌ Quick investigation sessions with no deliverables

**How to update:**
1. Read current `MASTER_TODO.md` and `todo.md`
2. Mark completed tasks with `[x]` or `✅`
3. Update completion percentages
4. Add new discovered tasks
5. Adjust priorities based on findings
6. Commit TODO updates with session summary

**Example commit message:**
```
docs: update TODO files after [feature/fix name]

- Marked [task name] as complete in todo.md
- Updated MASTER_TODO completion: 97% → 98%
- Added new HIGH priority task: [task description]
- Removed obsolete task: [old task that's no longer needed]
```

### 2. Create Session Summary

Create a detailed session summary in `sessions/` directory:

**Filename format:** `sessions/YYYY-MM-DD_brief-description.md`

**Example:** `sessions/2025-12-10_session-directive-update.md`

**Template:** See `.claude/SESSION_SUMMARY_TEMPLATE.md`

**What to include:**
- Tasks completed with details
- Git commits created
- Build status after session
- Issues encountered and resolved
- Open items for next session
- Recommended next steps

### 3. Verify Consistency (Before Ending)

**Final checks:**
- [ ] TODO files accurately reflect current state
- [ ] Session summary created with all key information
- [ ] All commits pushed to remote
- [ ] Build status clean (or documented if warnings/errors)
- [ ] No uncommitted changes (unless intentional)

**Why this matters:**
The next session's startup protocol reads these files to understand project state. If they're outdated, the startup summary will be inaccurate and recommend wrong priorities.

---

## ✅ Final Checklist

Before considering startup complete:

- [ ] pwd shows: C:\Users\Chris Kremer\Documents\GitHub\LeadForge_AI
- [ ] git branch identified and protected status checked
- [ ] If on protected branch, user has been warned
- [ ] git pull completed successfully (if branch exists on remote)
- [ ] Latest session summary reviewed (if available)
- [ ] Master TODO scanned for critical items
- [ ] Build status checked (dotnet build)
- [ ] Session startup summary presented to user with branch status
- [ ] Recommended next steps provided (minimum 3 options)
- [ ] Awaiting user direction

---

**Created:** December 9, 2025
**Last Updated:** December 10, 2025
**Version:** 2.2
**Status:** ACTIVE - Use at every session start
**Project:** LeadForge_AI
**Owner:** All Claude Code sessions for this project

**Changelog:**
- v2.2 (Dec 10, 2025): Added comprehensive Session End Protocol
  - MANDATORY TODO file updates after major work
  - Clear criteria for when to update MASTER_TODO.md and todo.md
  - Guidelines for when to skip updates (minor work)
  - Step-by-step update process
  - Final consistency verification checklist
  - Ensures startup protocol has accurate context for next session
- v2.1 (Dec 10, 2025): Removed outdated content and made templates more generic
  - Removed hardcoded completion percentages and dates
  - Removed specific task examples that are now completed
  - Removed decision tree section (too specific to past sessions)
  - Made analysis document references generic (patterns instead of specific files)
  - Updated troubleshooting examples to be current
- v2.0 (Dec 10, 2025): Made branch management generic - protects main/beta/stage/production branches instead of enforcing specific working branch
- v1.0 (Dec 9, 2025): Initial version with hardcoded pateep_dev_branch
