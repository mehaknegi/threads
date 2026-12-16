# Plan

> DRAFT written with Claude. Rewrite in your own words before submitting.

## What I'm building
A discussion page where people post comments and reply to any comment at any depth.
Moderators review comments that were flagged by an AI check or reported by users and
approve or remove them. Everyone looking at the discussion sees changes live.
A "viewing as" switch replaces login.

## Approach
- **Backend:** FastAPI + SQLite. One `comments` table with a `parent_id` (any depth).
  Replies are loaded per parent with cursor paging, oldest first.
- **Frontend:** React (Vite). A thread view and a moderation view.
- **Live updates:** SSE. Every change is stored as a numbered event, so a viewer who
  reconnects asks for "everything after event N".
- **Rate limit:** 5 comments per minute per browser id; over the limit gets a
  "try again in N seconds" answer.
- **AI check:** new comments are saved as pending, checked (3s timeout), then published or
  hidden. If the check is slow or down the comment goes live and is re-checked in the
  background.
- **Moderation:** AI flags and user reports share one queue. Approve or remove.
  A removed comment becomes "[deleted]" and its replies stay.

## Deliberately left out
Real login (the role switch is not security), visual polish, running on more than one
server (rate limiter and live updates are in memory), editing comments, notifications,
multiple separate threads (the whole site is one discussion).

## Order of work
Data model and paging, rate limiter, moderation and AI check, live updates, frontend,
tests, written decisions.
