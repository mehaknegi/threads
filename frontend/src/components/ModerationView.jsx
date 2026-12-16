const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });

export default function ModerationView({ queue, busyId, onApprove, onRemove }) {
  if (!queue) return <p className="note">Loading queue…</p>;
  return (
    <section>
      <h2>Moderation queue ({queue.items.length})</h2>
      {queue.unchecked_count > 0 && (
        <p className="note">
          {queue.unchecked_count} live comment(s) could not be checked by the AI (it was slow or down). They are retried automatically.
        </p>
      )}
      {queue.items.length === 0 && <p className="note">Nothing to review.</p>}
      {queue.items.map((item) => (
        <div className="card" key={item.id}>
          <div className="meta">
            <strong>{item.author_name}</strong>
            <span className="tag">#{item.id}{item.parent_id ? `, reply to #${item.parent_id}` : ""}</span>
            <span className="tag">{item.status === "hidden" ? "hidden from others" : "live"}</span>
            <span className="time">{when(item.created_at)}</span>
          </div>
          <p className="body">{item.text}</p>
          <div className="reasons">
            {item.reasons.map((r) => <span key={r} className="tag warn-tag">{r}</span>)}
          </div>
          <div className="actions">
            <button className="approve" disabled={busyId === item.id} onClick={() => onApprove(item.id)}>Approve</button>
            <button className="danger" disabled={busyId === item.id} onClick={() => onRemove(item.id)}>Remove</button>
          </div>
        </div>
      ))}
    </section>
  );
}
