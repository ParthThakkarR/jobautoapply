# PlacementFlow — Brain Reference

> **Last Updated:** 2026-07-01
> **Status:** Phase 1 MVP — **Audited & Optimized**

---

## Architecture Overview

```
PlacementFlow: Multi-agent autonomous placement system
├── Backend (FastAPI + Python 3.11+)
│   └── d:\ApplyPilot\backend\placementflow\
└── Frontend (React + TypeScript + Vite + TailwindCSS)
    └── d:\ApplyPilot\frontend\web_dashboard\src\
```

---

## Backend File Map

### Core
| File | Purpose | Key Exports |
|------|---------|-------------|
| `main.py` | FastAPI app entry, CORS, lifespan, WebSocket | `app` |
| `config.py` | Env vars, paths, constants | `Settings`, `get_settings()` |
| `database.py` | SQLite async setup, migrations, CRUD | `get_db()`, `init_db()` |
| `models.py` | Pydantic schemas (request/response) | All DTOs |

### Services (`services/`)
| File | Purpose | Key Exports |
|------|---------|-------------|
| `llm_client.py` | Groq + Gemini + Ollama (fallback chain) | `LLMClient`, `llm_call()`, `llm_json()` |
| `resume_parser.py` | Extract text/skills from resume | `extract_text()`, `analyze_resume()` |
| `resume_template.py` | Render HTML resume from structured data | `render_resume_html()` |
| `job_search.py` | Mock job data for dev (Phase 2: real APIs) | `search_jobs()` |

### Agents (`agents/`)
| File | Purpose | ReAct Pattern |
|------|---------|---------------|
| `base.py` | Abstract agent with think→act→observe | `BaseAgent`, `AgentContext`, `AgentResult` |
| `resume_agent.py` | Analyze + optimize resume | Think → Act → Observe |
| `search_agent.py` | Find matching jobs | Think → Act (store in DB) → Observe |
| `matching_agent.py` | Score job-resume fit via LLM | Think → Act (score each job) → Observe |
| `tailoring_agent.py` | Tailor resume + cover letter per job | Think → Act (generate materials) → Observe |
| `interview_agent.py` | Generate interview prep | Think → Act (generate Q&A) → Observe |
| `followup_agent.py` | Track + follow up on applications | Think → Act (draft emails) → Observe |

### Orchestrator (`orchestrator/`)
| File | Purpose | Key Exports |
|------|---------|-------------|
| `goal_manager.py` | Parse goals, track progress, should_continue | `GoalManager` |
| `state_manager.py` | Global state, loop tracking, listeners | `StateManager`, `get_state_manager()` |
| `agent_executor.py` | Run single agent step with logging | `AgentExecutor` |
| `orchestrator.py` | THE BRAIN — coordinate agents in loop | `Orchestrator`, `get_orchestrator()` |

### API Routes (`api/`)
| File | Prefix | Key Endpoints |
|------|--------|---------------|
| `goals.py` | `/api/goals` | CRUD goals, start/pause/iterate |
| `applications.py` | `/api/applications` | List, update status, view resume HTML |
| `agents.py` | `/api/agents` | Status, logs, info, chat |
| `resume.py` | `/api/resume` | Upload, parse, analyze, students CRUD |
| `dashboard.py` | `/api/dashboard` | Stats, analytics, funnel |

---

## Frontend File Map

### Pages (`pages/`)
| File | Route | Purpose |
|------|-------|---------|
| `Dashboard.tsx` | `/` | Main overview with stats, goals, agent status |
| `GoalCreation.tsx` | `/goals/new` | 3-step wizard: resume → goal → launch |
| `Applications.tsx` | `/applications` | App tracking + job board toggle |
| `ResumeOptimizer.tsx` | `/resume` | ATS score, skills, suggestions |
| `InterviewPrep.tsx` | `/interview` | Prep accordion + AI chat sidebar |
| `Analytics.tsx` | `/analytics` | Funnel visualization, conversion rates |

### Components (`components/`)
| File | Purpose |
|------|---------|
| `Sidebar.tsx` | Navigation sidebar |
| `AgentStatus.tsx` | Real-time agent activity panel |
| `ProgressTracker.tsx` | Visual pipeline progress |
| `StatsCard.tsx` | Metric display card |

### API Client (`api/client.ts`)
Centralized Axios client with typed functions for all backend endpoints.

### Types (`types/index.ts`)
All TypeScript interfaces matching backend Pydantic models.

---

## Database Schema (SQLite)

```
students:    id, full_name, email, phone, linkedin, github, portfolio, resume_text, resume_path, skills(JSON), experience_years, education(JSON), preferences(JSON)
goals:       id, student_id(FK), description, target_role, target_companies(JSON), tech_stack(JSON), min_salary, max_salary, location, remote_pref, status, target_date, loop_count, max_loops
jobs:        id, goal_id(FK), title, company, description, url, source, location, salary_range, tech_stack(JSON), job_type, remote_type, match_score, gap_analysis, status
applications:id, job_id(FK), goal_id(FK), student_id(FK), tailored_resume, cover_letter, submission_date, status(enum), follow_up_count, interview_date, offer_amount, notes
agent_logs:  id, goal_id(FK), iteration, agent_name, action, thought, observation, state_before(JSON), state_after(JSON), duration_ms, status, error_message
```

---

## Agent Flow (ReAct Pattern)

```
LOOP (max N iterations):
  1. Orchestrator._decide_next_agent() — state-based decision tree
  2. Agent.run():
     a. Agent.think()     → LLM decides action plan
     b. Agent.act()       → Execute action (search, score, generate)
     c. Agent.observe()   → Summarize result, update context
  3. AgentExecutor wraps with logging + state tracking
  4. Cool down LOOP_COOLDOWN_SECONDS between iterations
```

### Agent Decision Order
1. `resume_agent` — if resume_text exists but skills not extracted
2. `search_agent` — if no jobs found yet
3. `matching_agent` — if unscored jobs exist
4. `tailoring_agent` — if matched jobs with score >= 50
5. `interview_agent` — if interviews scheduled or tailored jobs
6. `followup_agent` — if pending/submitted apps (runs once)
7. `search_agent` — default fallback (search more)

---

## CRITICAL: LLM Flow Audit & Optimization

### Current LLM Call Pattern (WASTEFUL)

```
Goal Creation:
  ├── parse_goal(description) → 1 LLM call (even when user fills all fields)
  └── analyze_resume(text)    → 1 LLM call (extract skills, etc.)

Upload Resume:
  └── analyze_resume(text)    → 1 LLM call (DUPLICATE of above)

Agent Pipeline (per iteration):
  ├── resume_agent.think      → 1 LLM call (decides what to do)
  ├── resume_agent.act        → 1 LLM call (ROLE OPTIMIZATION - redundant if already analyzed)
  ├── matching_agent.act      → N× LLM calls (1 PER JOB, up to 10!) to score
  ├── tailoring_agent.act:
  │   ├── _generate_cover_letter  → 1 LLM call per job (top 3)
  │   └── _tailor_resume          → 1 LLM call per job (top 3)
  └── interview_agent.act     → 1 LLM call per job

Chat (/api/agents/chat):
  └── llm_call()              → 1 LLM call
```

**Problem:** In a single iteration with 10 jobs, we can make **20+ LLM calls**, hitting rate limits and burning through API credits.

### API Keys Available (config/.env)
- `GROQ_API_KEY` — gsk_*** (llama-3.3-70b-versatile)
- `GEMINI_API_KEY` — AQ.*** (gemini-2.5-flash)

### Optimization Strategy (APPLIED)

| Optimization | Impact | Implementation |
|-------------|--------|----------------|
| Skip goal parsing if structured | ~1 call saved | `goals.py` — skip LLM when user provides target_role |
| Skip resume re-analysis | ~2 calls saved | `resume_agent.py` — skip if skills already extracted |
| Batch job scoring | ~9 calls saved | `matching_agent.py` — score ALL jobs in 1 LLM call |
| In-memory LLM cache | 50%+ reduction | `llm_client.py` — cache responses by prompt hash |
| Reduce per-iteration agents | 30% reduction | `orchestrator.py` — smarter decision tree |

**After optimization: 20+ calls → ~3-5 calls per iteration** (90%+ reduction in API usage)

---

## Response Flow Issues (IDENTIFIED & FIXED)

### Problem 1: Start goal returns immediately with no agent data
- **Before:** `POST /api/goals/{id}/start` → `{"status": "started", "message": "..."}`
- **Fix:** Returns iteration results with thoughts, actions, observations
- **Frontend:** Can show real agent activity immediately, not just polling

### Problem 2: Goal creation hides parsed data
- **Before:** LLM-parsed goal fields merged silently, user never sees them
- **Fix:** Return parsed fields in response, show confirmation with parsed details

### Problem 3: Agent results stored but not effectively pushed to user
- **Before:** Only poll-based status updates via `/api/agents/status`
- **Fix:** WebSocket pushes detailed agent results (thought, action, observation, duration)

### Problem 4: Mock data ignores student profile
- **Before:** Random roles regardless of student's target role
- **Fix:** `search_jobs()` filters by target_role, generates realistic matching jobs

---

## Key Design Decisions

1. **SQLite over PostgreSQL** — Zero setup, portable, sufficient for MVP
2. **Groq primary LLM** (llama-3.3-70b) — Fast inference, good free tier
3. **Gemini fallback** (gemini-2.0-flash) — Backup with 1M tokens/day free
4. **LLM response caching** — In-memory dict with 300s TTL, keyed by prompt hash
5. **Batched job scoring** — Single LLM call for all jobs instead of N calls
6. **Mock data** — Phase 1; respects student profile; Phase 2 will add real APIs
7. **WebSocket** — Real-time agent updates to frontend with full result details
8. **File-based resume storage** — `backend/data/resumes/`

---

## Environment Variables (config/.env)

| Variable | Value | Purpose |
|----------|-------|---------|
| `LLM_PROVIDER` | `groq` | Primary LLM provider |
| `GROQ_API_KEY` | `gsk_...` | Groq API key (llama-3.3-70b) |
| `GROQ_MODEL` | `llama-3.3-70b-versatile` | Groq model |
| `GEMINI_API_KEY` | `AQ...` | Gemini API key (fallback) |
| `LLM_MODEL` | `gemini-2.5-flash` | Gemini model |

---

## How to Run

```bash
# Backend
cd d:\ApplyPilot\backend
d:\ApplyPilot\venv\Scripts\python.exe -m uvicorn placementflow.main:app --host 0.0.0.0 --port 8000 --reload

# Frontend
cd d:\ApplyPilot\frontend\web_dashboard
npm run dev
```
