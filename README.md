# Discussion Threads & Moderation Console

Nested comments, live updates, an AI spam/abuse check and a moderation queue.
Backend: Python (FastAPI, SQLAlchemy, SQLite). Frontend: React (Vite).

## Run it
**Backend** (Python 3.11+)
```bash
cd backend
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000 --timeout-graceful-shutdown 2
```
**Frontend** (Node 18+), in a second terminal
```bash
cd frontend
npm install
npm run dev          # http://localhost:5173  (proxies /api to port 8000)
```
Open the page in two or three windows. Set one to "Moderator" with the *Viewing as* switch.

**Tests:** `cd backend && python -m pytest`

## The AI check
- With `AI_API_KEY` set (see `backend/.env.example`) it calls any OpenAI-compatible chat API
  (default: Hugging Face router, Kimi-K2).
- Without a key it uses an **offline keyword checker** so the project runs anywhere.
  Spammy words ("free money", "click here", two links) and insults get flagged.
  Magic words to demo failure paths: put `[slow]` in a comment (times out after 3s, goes live
  unchecked) or `[fail]` (provider error).

## Assumptions
- One discussion for the whole site. No login: a random id per browser plus the role switch.
- You can only reply to visible comments (not hidden or removed ones).
- Moderators see hidden comments in the thread, marked; authors see their own as "under review".
- Page size is 10; replies load per comment on demand.

See `PLAN.md` for the plan and `DECISIONS.md` for the design choices and their trade-offs.
