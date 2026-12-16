import { useEffect, useState } from "react";

// A text box that posts a comment. Shows the rate-limit countdown when blocked.
export default function Composer({ placeholder, submitLabel = "Post", onSubmit, onDone, autoFocus }) {
  const [text, setText] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [wait, setWait] = useState(0); // seconds left before posting is allowed again

  useEffect(() => {
    if (wait <= 0) return;
    const t = setTimeout(() => setWait((w) => w - 1), 1000);
    return () => clearTimeout(t);
  }, [wait]);

  async function submit(e) {
    e.preventDefault();
    if (!text.trim() || busy || wait > 0) return;
    setBusy(true);
    setError("");
    try {
      await onSubmit(text.trim());
      setText("");
      onDone?.();
    } catch (err) {
      if (err.status === 429) setWait(err.retryAfter || 5);
      else setError(err.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <form className="composer" onSubmit={submit}>
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder={placeholder}
        maxLength={2000}
        rows={3}
        autoFocus={autoFocus}
      />
      <div className="composer-row">
        <button type="submit" disabled={busy || wait > 0 || !text.trim()}>
          {busy ? "Posting…" : submitLabel}
        </button>
        {onDone && <button type="button" className="link" onClick={onDone}>Cancel</button>}
        {wait > 0 && <span className="warn">You're posting too fast. You can post again in {wait}s.</span>}
        {error && <span className="warn">{error}</span>}
      </div>
    </form>
  );
}
