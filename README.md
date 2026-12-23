# LetsSave

A dark-themed budgeting app for a Kenyan salary: payday plan, spending limits, savings pots, goals, M-Pesa import and charts. Each person has their own login and their own budget.

**Live:** https://khayenzel1.github.io/letssave/

## Features

- **Home**: what's left to spend this month, pace through the month, alerts, savings pots and recent spending.
- **Budget**: category limits with progress bars, fixed costs, and a searchable transaction list.
- **Payday plan**: a monthly checklist (fees, emergency fund, goals fund…). Ticking an item moves the money into its pot. Copy a month forward, and see the whole year at a glance.
- **Goals**: things you're saving for, paid from the goals fund in date order. Mark one bought and undo if needed.
- **M-Pesa import**: paste SMS messages, open a statement PDF (password supported, read on your device), or load a CSV. Duplicates are skipped, and payees are remembered for next time.
- **Insights**: spending pace, category split, month-by-month spending, savings against plan, and top payees.
- **Alerts**: categories near or over their limit, spending ahead of pace, an unfinished payday checklist, debt left, and goals ready to buy.
- **AI (optional)**: a coach that reviews your month, plus "sort with AI" for imported payees. Uses Claude when `ANTHROPIC_API_KEY` is set.
- **Settings**: income, chama, alert level, categories, pots, backup/restore (JSON), CSV export, reset and account deletion.
- **2027 preset**: setup can load the full 2027 plan (103,000 take-home, 25,000 spending budget, fees Jan–Apr, debt cleared in January, 7 goals).

## Stack

| Part | Tech |
|---|---|
| Frontend (`/frontend`) | Vue 3, Vite, Pinia, Vue Router, Tailwind v4, PrimeVue 4, Chart.js, pdf.js |
| Backend (`/backend`) | Flask, SQLAlchemy, Flask-JWT-Extended, Flask-Bcrypt, Flasgger, Anthropic SDK |
| Hosting | GitHub Pages (frontend), Render web service (API), Neon Postgres (database) |

## Run locally

Backend (http://127.0.0.1:5000, API docs at `/apidocs`):

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
copy .env.example .env          # optional: add ANTHROPIC_API_KEY
python run.py
```

Frontend (http://localhost:3000):

```bash
cd frontend
npm install
copy .env.example .env.local    # VITE_API_BASE_URL=http://127.0.0.1:5000/api
npm run dev
```

Locally the API uses SQLite (`backend/instance/letssave.db`) unless `DATABASE_URL` is set.

## Deploy

### 1. Database on Neon

1. In [Neon](https://neon.tech), create a project (this one is in AWS US East 2 (Ohio), and render.yaml puts the API in Render's Ohio region to match).
2. On the project dashboard, click **Connect** and copy the connection string (`postgresql://…neon.tech/neondb?sslmode=require…`).

The API creates its tables on first start, so there's nothing to set up in the database. To look at the data, use Neon's **Tables** view or SQL editor.

### 2. API on Render

1. In Render, choose **New → Blueprint** and pick this repo. `render.yaml` creates the `letssave-api` web service and generates the secret keys.
2. When asked, paste the Neon string into `DATABASE_URL`. Set `ANTHROPIC_API_KEY` too, or leave it empty to keep the AI features off.
3. Once it's live, open `https://<your-service>.onrender.com/api/health`. It should say `OK`.

On the free plan the service sleeps when idle, so the first request after a while takes up to a minute (the app shows a "waking up" message). Download a backup from **Settings → Your data** now and then.

### 3. Frontend on GitHub Pages

1. In the repo, go to **Settings → Pages** and set **Source** to **GitHub Actions**.
2. If the Render URL isn't `https://letssave-api.onrender.com`, go to **Settings → Secrets and variables → Actions → Variables** and add `API_URL` = `https://<your-service>.onrender.com/api`.
3. Push to `main` (or run the **deploy frontend to github pages** workflow by hand).

If you use a different domain for the frontend, update `CORS_ORIGINS` on Render to match.

## Environment variables

| Name | Where | Default |
|---|---|---|
| `DATABASE_URL` | backend | `sqlite:///letssave.db` |
| `SECRET_KEY`, `JWT_SECRET_KEY` | backend | dev values (generated on Render) |
| `CORS_ORIGINS` | backend | `*` (comma-separated list) |
| `ANTHROPIC_API_KEY` | backend | empty, so AI is off |
| `ANTHROPIC_MODEL` | backend | `claude-opus-5-5` |
| `BREVO_API_KEY`, `MAIL_FROM` | backend | empty, so "Forgot password?" and sign-up confirmation emails are off |
| `APP_URL` | backend | the live site on Render, `http://localhost:3000` locally |
| `VITE_API_BASE_URL` | frontend build | `http://127.0.0.1:5000/api` |
| `VITE_BASE` | frontend build | `/` (`/letssave/` on Pages) |
