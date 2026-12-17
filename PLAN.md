# Plan

## What I'm building
A discussion page where people post comments and reply to any comment at any depth.
Moderators review comments that were flagged by an AI check or reported by users and
approve or remove them. Everyone looking at the discussion sees changes live.
A "viewing as" switch replaces login.

## Tools & Approach
- **Backend:** Python (FastAPI, SQLAlchemy, SQLite) — I'm comfortable with Python from previous projects, and FastAPI keeps the routes and services clean.
- **Frontend:** React (Vite) — also familiar from earlier work, split into small components for the thread view, reply box, and moderation queue.
- **Live updates:** Server-Sent Events (SSE). Every change is saved as a numbered event in the database, so a viewer who disconnects and reconnects just asks for "everything after event N" (`Last-Event-ID`).
- **Rate limit:** Up to 5 comments in a rolling 60 seconds per browser ID; over the limit returns HTTP 429 with a "try again in N seconds" message.
- **AI check:** New comments are saved as pending and checked (3s timeout) before being published or hidden. If the AI is slow or down, the comment goes live as unchecked and is re-checked in the background. Uses an OpenAI-compatible API when `AI_API_KEY` is set, with an offline keyword checker as a backup.
- **Moderation:** AI flags and user reports share one queue with Approve and Remove actions. A removed comment becomes a `[deleted]` placeholder so its replies stay in place.
- **Demo starter data:** When the server starts with an empty database, it seeds a few example comments (a normal comment with a reply, a removed comment with a reply, and a flagged comment in the queue) so the site is never blank after a restart.

  
## Day1
Started building the basic model along with taking the intial decisions to a few important question. 
The decisions made are given and explained in decisions.md . 

1. **Comment data model & nested replies:** Store everything in one `comments` table with a `parent_id` so replies can nest to any depth.
2. **Loading replies in pages:** Load oldest first using cursor paging (`id > after`, grabbing `limit + 1` rows to know if there's a next page) instead of offset paging, so new comments don't shift positions.
3. **Removing a comment with replies:** Replace the removed comment with a `[deleted]` placeholder (and blank the author/text) so replies stay in place and the conversation stays readable.
4. **Rate limiting:** Allow up to 5 comments in a rolling 60 seconds per browser ID. Past that, return HTTP 429 with a `Retry-After` header and a "try again in N seconds" message.

## Day 2 — Finishing Up & Leftover Tweaks
1. **Deployed frontend and backend:** Got both live so reviewers can open the app directly instead of only running it locally.
2. **Fixed the AI API key setup:** Verified the live AI check works end to end with the API key (keeping the offline keyword checker as a backup).
3. **Demo starter comments (`seed.py`):** Added automatic example comments on startup when the database is empty (one normal comment with a reply, one `[deleted]` comment with a reply, and one AI-flagged comment waiting in the queue) so the site never opens blank.
4. **Live updates (SSE):** Added the numbered `events` table and `Last-Event-ID` replay so new comments, hides, removals, and queue changes show up for everyone without refreshing—and disconnected viewers catch up automatically when they reconnect.
5. **Demo starter data (`seed.py`):** Added automatic seeding on server startup when the database is empty (one normal comment with a reply, one `[deleted]` comment with a reply, and one AI-flagged comment waiting in the queue) so the demo never looks empty after a restart.

## Deliberately left out
Real login (the role switch is not security), visual polish, running on more than one
server (rate limiter and live updates are in memory), editing comments, notifications,
multiple separate threads (the whole site is one discussion).

## Order of work
Data model and paging, rate limiter, moderation and AI check, live updates, frontend,
tests, written decisions.

- **No real security on the Moderator role:** Because there is no login system, the "Viewing as" switch lets anyone act as a moderator and approve or remove comments (and anyone could also send `X-Role: moderator` directly to the backend). For this demo it's fine because the brief didn't ask for authentication, but in a real app moderator access would need proper login and role checks on the server.
