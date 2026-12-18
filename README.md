# Discussion Threads & Moderation Console

A small discussion site: nested comments, live updates, an AI spam/abuse check and a moderation queue.
Backend: Python (FastAPI, SQLAlchemy, SQLite). Frontend: React (Vite).

## Live demo
 
| | Link |
|---|---|
| **Frontend (open this)** | https://threads-seven-rust.vercel.app |
| **Backend API** | https://threads-vaxz.onrender.com |
| API docs (auto-generated) | https://threads-vaxz.onrender.com/docs |

> The backend runs on a free Render plan. After a quiet period it goes to sleep, so the
> first load can take up to a minute. Please wait and refresh once. The database is also
> reset whenever the server restarts; the starter comments below are re-created automatically.

## Try it in two minutes

<mark>Each browser is one person, because the id is stored in the browser. To act as two people, use two browser profiles, or a normal window plus a private window, or two different browsers. Two tabs in the same browser are the same person.</mark>

The site opens with starter comments, so you don't need to type anything first:

 
- **A normal comment and a reply** (Aarav and Priya). Replies nest at any depth, and long
  reply lists load a page at a time.
- **A removed comment** (Rohan). The text becomes "[deleted]", the author's name stays,
  and its reply (Meera) stays in place.
- **A comment waiting for review.** It was flagged as spam, so regular users cannot see it.
  Use the **Viewing as** menu to switch to **Moderator**: it appears in the thread marked
  "hidden, waiting in the queue", and in the **Moderation** tab with the reason, where you can
  **Approve** or **Remove** it.
Things to try:
 
1. **Live updates:** open the site in two browsers, post in one and watch it appear in the other
   without refreshing. Approving or removing a comment in the Moderator browser updates the
   other browser too.
2. **Report button tip:** the site has no login, so each browser gets a random id, and you
   cannot report your own comments. **Open a second browser** to see the
   **Report** button on comments written from your first browser. A reported comment stays
   visible and appears in the Moderation tab.
3. **AI check:** post an abusive or spammy comment (for example a threat or an insult). It is
   hidden from other people and shows up in the Moderation tab. You will see it marked
   "under review" in your own window, since authors can see their own comments.
4. **Rate limit:** post more than 5 comments in a minute. You get a "try again in N seconds"
   message.
5. **Dark mode:** use the toggle at the top right.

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
- **With an API key, the real AI check is on.** Set the variables as environment variables
  before starting the server (the app does not read `.env` files). It works with any
  OpenAI-compatible chat API; the deployed demo uses a Google Gemini model.
  ```bash
  export AI_API_KEY=your_key
  export AI_API_BASE=https://generativelanguage.googleapis.com/v1beta/openai
  export AI_MODEL=gemini-3.5-flash-lite
  ```
- **Without a key** it falls back to an **offline keyword checker** so the project runs anywhere.
  It only knows a short list of spammy phrases (like "free money", "click here", two links) and
  insults, so it misses a lot. Treat it as a backup only.
  Magic words to demo failure paths with the offline checker: `[slow]` (times out after 3s,
  goes live unchecked) or `[fail]` (provider error).

## Configuration
 
Backend environment variables (all optional for local use):
 
| Variable | What it does |
|---|---|
| `AI_API_KEY` | Turns on the real AI check. Leave it unset to use the offline backup checker. |
| `AI_API_BASE` | Base URL of an OpenAI-compatible API. Example for Gemini: `https://generativelanguage.googleapis.com/v1beta/openai` |
| `AI_MODEL` | Model name to use, for example a Gemini Flash-Lite model. |
| `CORS_ORIGINS` | Allowed frontend address(es), comma-separated with no spaces. Needed when deployed. |
| `SEED_DEMO` | Set to `false` to turn off the starter comments. They are only added when the database is empty. |
 
Frontend: `VITE_API_URL` is the backend address (leave empty locally). It is read when the
site is built, so changing it needs a redeploy.

## Assumptions

-Identity is per browser, and that the Moderator setting is also saved per browser.
- One discussion for the whole site. No login: a random id per browser plus the role switch.
- You can only reply to visible comments (not hidden or removed ones).
- Moderators see hidden comments in the thread, marked; authors see their own as "under review".
- Page size is 10; replies load per comment on demand.
- The rate limit is 5 comments per minute per browser.
- The rate limiter and live updates run in one server process, so they are built for a single
  server.

See `PLAN.md` for the plan and `DECISIONS.md` for the design choices and their trade-offs.
