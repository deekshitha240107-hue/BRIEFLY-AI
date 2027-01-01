# BRIEFLY AI — Team ClarityX

> *From ambiguity to clarity.*  
> An AI-powered requirement clarification and traceable project brief platform.

Briefly AI converts vague, unstructured project requests into reviewable, evidence-linked project briefs. Instead of guessing what a client means, it separates **explicit facts** (with verbatim quote verification), **assumptions requiring approval**, **unclear/ambiguous wording**, and **missing details**—then generates prioritized clarification questions and produces a structured draft brief ready for PDF or Markdown export.

---

## Project Structure

```text
BRIEFLY-AI/
├── backend/
│   ├── main.py              # FastAPI endpoints (/health, /analyze, /refine, /export-pdf)
│   ├── schemas.py           # Pydantic request/response & Gemini structured-output schemas
│   ├── validator.py         # Deterministic quote verification, ambiguity & coverage rules
│   ├── pdf_generator.py     # Server-side paginated PDF export (ReportLab)
│   ├── test_validator.py    # Unit tests covering validation rules & 5 domain scenarios
│   ├── requirements.txt     # Python dependencies
│   ├── Procfile             # Render start command
│   ├── .env.example         # Backend environment variable template
│   └── supabase_schema.sql  # Optional PostgreSQL/Supabase schema
├── frontend/
│   ├── src/
│   │   ├── App.jsx          # Main 7-step guided workspace
│   │   ├── api.js           # Backend API client (uses VITE_API_URL)
│   │   ├── index.css        # Light-mode design system (Vanilla CSS)
│   │   ├── data/scenarios.js        # 5 test scenarios across different domains
│   │   ├── utils/pdfExport.js       # Instant multi-page PDF fallback (jsPDF) & Markdown export
│   │   └── components/
│   │       ├── Navbar.jsx
│   │       ├── AnalysisPanel.jsx    # Tabs, clarity score, quote badges, Confirm/Edit/Reject
│   │       ├── QuestionsPanel.jsx   # Prioritized gap-linked questions & Defer toggles
│   │       ├── BriefPreview.jsx     # Formatted brief, decision history, PDF/MD export
│   │       └── HistoryDrawer.jsx    # Saved projects (localStorage)
│   ├── index.html
│   ├── package.json
│   ├── vercel.json          # Vercel SPA build & rewrite config
│   └── .env.example         # Frontend environment variable template
└── render.yaml              # Render Blueprint for one-click backend deploy
```

---

## Quick Deploy Guide

### 1. Deploy Backend (Render)
1. Push this repository to GitHub (or use **New → Blueprint** on Render—`render.yaml` is already included).
2. If configuring manually as a **Web Service**:
   - **Root Directory**: `backend`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn main:app --host 0.0.0.0 --port $PORT`
   - **Health Check Path**: `/health`
3. Add Environment Variables in Render:
   - `GEMINI_API_KEY` *(required — from Google AI Studio)*
   - `GEMINI_MODEL` *(optional — defaults to `gemini-3.8-flash`)*
   - `ALLOWED_ORIGINS` *(optional — comma-separated frontend URLs, e.g. `https://breifly-ai-five.vercel.app`)*
   - `ALLOW_VERCEL_PREVIEWS` *(optional — `true` allows `*.vercel.app` preview URLs)*

> Note: `gemini-3.8-flash` rejects deprecated `temperature` parameters; the backend automatically omits `temperature` for Gemini 3+ models.

### 2. Deploy Frontend (Vercel)
1. Import the same GitHub repository in Vercel.
2. Configure the project:
   - **Root Directory**: `frontend`
   - **Framework Preset**: `Vite` (`vercel.json` is already included)
   - **Build Command**: `npm run build`
   - **Output Directory**: `dist`
3. Add Environment Variable in Vercel:
   - `VITE_API_URL` = your Render backend URL (no trailing slash, e.g. `https://briefly-ai-backend-id01.onrender.com`)
4. Redeploy once the variable is saved.

---

## Local Development

### Backend
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your GEMINI_API_KEY in backend/.env
uvicorn main:app --reload --port 8000
```

Run deterministic validation unit tests:
```bash
cd backend
python3 -m unittest test_validator.py -v
```

### Frontend
```bash
cd frontend
npm install
cp .env.example .env
# Set VITE_API_URL=http://localhost:8000 for local testing
npm run dev
```

---

## Key Capabilities Aligned with Round 1 Proposal
- **Evidence-linked requirements**: Every `explicit` requirement must match a verbatim quote from the user's input; ungrounded claims are automatically downgraded to `inferred`.
- **Deterministic ambiguity detection**: Flags vague terms (`modern`, `fast`, `easy to use`, `scalable`, `secure`, etc.) and checks 7 core project dimensions.
- **Prioritized clarification questions**: Ranked `high` / `medium` / `low` by impact on scope, cost, architecture, or delivery risk, with a plain-English *Why this matters* note.
- **Human-in-the-loop review**: Confirm, edit, reject, or manually add requirements before generating the brief; defer questions to keep them visibly tracked as unresolved.
- **Traceable brief & PDF export**: Generates structured sections with a *DRAFT — Pending Human Approval* banner, clarity score before/after delta, decision log, server-side ReportLab PDF export (`/export-pdf`) with instant client-side jsPDF fallback, and Markdown export.
- **Optional Supabase schema**: Browser `localStorage` works with zero setup; run `backend/supabase_schema.sql` whenever you want cloud database persistence.


## Team memebers
-**Guntuboina Deekshitha** -Team lead / product and problem analysis ,Coordinate work, finalise scope, review requirements and manage submission.

-**Gudivada Sanjana**-Frontend and UI/UX Build request input, analysis dashboard, question interface and brief preview.

-**Iskella Sai Samyukhtha**-Backend and database,Build FastAPI endpoints, data models, persistence and PDF workflow.
