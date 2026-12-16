# Decisions

> DRAFT written with Claude from the choices Mehak made. Rewrite each section in your own
> voice and only keep what you can explain out loud.

## 1. A removed comment with replies
**Choice:** the comment becomes a "[deleted]" placeholder; its replies stay in place.
**Why:** deleting a whole subtree would throw away other people's replies for one person's
mistake, and orphaning replies would leave them with no context. A placeholder keeps the
conversation readable.
**Cost:** the row stays in the database. The server blanks the text and author name, so the
original text never reaches other viewers.

## 2. Rate limiting
**Choice:** at most 5 comments in any rolling 60 seconds per browser id. Past that: HTTP 429,
a `Retry-After` header and "you're posting too fast, try again in N seconds". No lock-out.
**Why:** a minimum gap between posts (say one per 10s) would slow down real people typing a
few quick replies. A rolling window allows short bursts but stops floods.
**Cost / limits:** there is no login, so "a person" is a random id kept in the browser. Clearing
it gives a fresh allowance, so this stops casual spam but not a determined attacker. The
counters are in memory: they reset on restart and don't work across several servers (that would
need Redis or similar).

## 3. Live updates and reconnecting
**Choice:** Server-Sent Events. Every change (new comment, hidden, removed, queue changed) is
written to an `events` table with an id that only goes up, in the same transaction as the change.
**Why SSE:** the server pushes and the browser rarely needs to send anything back over the same
channel, so WebSockets would be more than needed. The browser reconnects by itself.
**Reconnecting:** the browser sends the last event id it saw (`Last-Event-ID`); the server
replays everything after it, in order. The table is the source of truth; the in-memory
notifier is only a nudge to "go look". On first load the client reads the latest event id
*before* loading the thread and opens the stream from it, so nothing falls into the gap.
If a client's id is newer than anything in the table (for example the database was reset), the
server sends `reset` and the client reloads.
**Cost:** events are never deleted here (a real system would prune old ones and force a reload
for very old clients). One server process only.

## 4. The AI check
**Choice:** new comments are saved as *pending* and checked before anyone sees them. If the
check flags a comment it is **hidden** and goes to the moderation queue.
**Why hidden:** a flagged comment is not shown to the public while it waits. A wrong flag costs
a short delay; a missed abusive comment is visible to everyone. The author still sees their
comment marked "under review", so it doesn't look like a bug.
**User reports do not hide anything.** A single report could otherwise silence any comment.
Reported comments stay visible and wait in the same queue.
**What counts as a flag:** the model is asked for strict JSON (`flag`, `reason`) and told to flag only
when fairly sure, so strong opinions are fine. The comment text is passed as data, not instructions.
**If the check is slow or fails: fail open.** After a 3 second timeout the comment goes live,
marked `unchecked`, and a background job re-checks it (3 attempts, growing delays). If a retry flags
it, it disappears from everyone's screen live and joins the queue. If every retry fails it goes to
the queue as "AI check unavailable" so a person looks at it.
**Why fail open:** one provider outage shouldn't stop the whole site from working.
**Cost:** during an outage an abusive comment can be visible until a moderator or retry catches it.
A moderator's approval always wins over a late AI retry.

## 5. Comment order and paging
**Choice:** oldest first, cursor paging per parent (`id > after`, `limit + 1` rows to detect a
next page).
**Why oldest first:** someone joining a conversation needs the earlier context first.
**Why cursor, not offset:** the thread is live. With offsets, a new comment shifts every later
position, so the next page repeats or skips comments. A cursor is anchored to a comment id and is
also faster on large tables.

## Known limitations
- If a comment goes live unchecked and is later hidden by a retry, its replies are unreachable by
  other viewers until a moderator decides (they hang under a comment others can't see).
- Anyone can send `X-Role: moderator`. The role switch is for demonstrating behaviour, not security.
- The rate limiter counts attempts that later fail with 404/409.
- Everything is one discussion; no separate threads.
