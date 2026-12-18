# Decisions

## 1. Keeping replies when a comment is removed (and keeping the author's name)
When a comment gets removed, I had two options: delete the whole thread under it (which throws away other people's replies and context) or leave a placeholder. I chose to leave a `[deleted]` placeholder so the replies stay in place and the rest of the conversation still makes sense.

At first, the removal logic blanked both the comment text and the author's name. While testing, I realized I wanted to keep the author's name visible so you can still tell who was in the conversation, so I updated backend serialization, frontend live updates, and backend tests to keep `author_name` and only replace `text` with `[deleted]` on the server. That way, the removed text never reaches other viewers even if someone inspects the API response.

## 2. Preventing spam (rate limiting)
I wanted to stop someone from flooding the thread, without making normal conversation annoying. My first thought was a strict gap between posts (like 1 comment every 10 seconds), but that slows down real people sending a few quick replies.

Instead, I used a rolling window: up to **5 comments in 60 seconds** per browser ID. Going over returns HTTP `429` with a `Retry-After` header and tells the user how many seconds to wait—a temporary pause with a warning rather than a permanent block.

**Trade-off:** Because there's no login, a user is just a random ID in the browser (clearing it resets the limit), and the counters live in memory so they reset on server restart and wouldn't work across multiple servers.

## 3. Live updates and reconnecting (SSE)
I needed the page to update live when comments are posted, hidden, or removed without users having to refresh. I chose **Server-Sent Events (SSE)** over WebSockets because the server pushes updates and the browser rarely needs to send anything back over the same channel—plus browsers reconnect automatically.

Every change (new comment, hidden, removed, queue change) is saved to an `events` table with an auto-incrementing ID in the same transaction as the change itself. When a viewer reconnects, the browser sends `Last-Event-ID` and the server replays anything missed in order. If the server sees an ID newer than what's in the database (for example after a reset), it sends a `reset` event so the client reloads.

## 4. AI moderation check and user reports
AI-flagged comments and user-reported comments land in the same moderation queue where a moderator can approve (keep) or remove them.

- **AI flags hide the comment immediately** while it waits for review, so abusive content isn't shown to everyone. The author still sees their own comment marked "under review" so it doesn't look broken.
- **User reports do not hide the comment.** Otherwise, a single report could silence anyone's post; it stays visible while waiting in the same queue.
- **If the AI check is slow or fails (fail open):** After a 3-second timeout, the comment goes live as `unchecked` and a background job retries it (3 attempts). If a retry flags it, it gets hidden live and added to the queue. If every retry fails, it goes to the queue as "AI check unavailable" for a human to review. That way an API outage doesn't freeze the whole site. A moderator's manual decision always wins over a late AI retry.

**Switching AI providers during testing:** When I tested spam phrases like *"free lottery"* and *"wanna win free gift"*, they didn't get flagged at first. I hit a **402 error** because my Hugging Face API key ran out of credits. I switched to **Gemini** (using a lighter model list, though I also saw occasional **503** spikes in demand), and kept an offline keyword checker as a backup when `AI_API_KEY` isn't set.

## 5. Comment order and paging
Comments load **oldest first** so anyone reading has the earlier context before the replies. I used **cursor paging** (`id > after`, grabbing `limit + 1` rows to detect a next page) instead of offset paging because in a live thread, new comments shift offset positions and cause duplicates or skipped replies.

## Known limitations
- **No real security on the Moderator role:** Because the brief didn't ask for login/authentication and because of time limits, anyone can use the "Viewing as" switch to act as a moderator (or send `X-Role: moderator` directly to the backend). A real app would need proper login and server-side role checks.
- **Identity is just a browser name/ID:** There's no account system, so users identify themselves by name per browser.
- **Data resets on Render's free tier:** The deployed backend uses SQLite on Render's free tier, so comments wipe whenever the server sleeps, restarts, or redeploys (starter seed data repopulates the database so it never opens blank).
- If an `unchecked` comment goes live during an AI outage and is later hidden by a retry, replies posted under it become unreachable to other viewers until a moderator decides.
- The rate limiter counts attempts that later fail with `404` or `409`.
- Everything lives in one single discussion—there are no separate threads.
