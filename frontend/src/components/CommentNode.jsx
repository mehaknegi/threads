import { useContext, useState } from "react";
import { ThreadContext } from "../ThreadContext";
import Composer from "./Composer";

const when = (iso) => new Date(iso).toLocaleString([], { dateStyle: "medium", timeStyle: "short" });

export default function CommentNode({ id, depth = 0 }) {
  const { state, role, actions } = useContext(ThreadContext);
  const [replying, setReplying] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [reported, setReported] = useState(false);

  const c = state.items[id];
  if (!c) return null;
  const list = state.lists[id];
  const removed = c.status === "removed";
  const hidden = c.status === "hidden";
  const canInteract = c.status === "visible";

  async function sendReply(text) {
    await actions.post(text, id);
    if (!list?.loaded) await actions.loadList(id); // make sure the new reply is on screen
    setCollapsed(false);
  }

  return (
    <div className="comment">
      <div className={`card ${removed ? "removed" : ""}`}>
        <div className="meta">
          <strong>{c.author_name}</strong>
          {c.is_own && <span className="tag">you</span>}
          {hidden && c.is_own && role === "user" && <span className="tag warn-tag">under review, only you can see this</span>}
          {hidden && role === "moderator" && <span className="tag warn-tag">hidden, waiting in the queue</span>}
          <span className="time">{when(c.created_at)}</span>
        </div>
        <p className="body">{c.text}</p>
        {removed && <p className="note">This comment was removed by a moderator. Replies are kept.</p>}
        <div className="actions">
          {canInteract && <button className="link" onClick={() => setReplying((v) => !v)}>Reply</button>}
          {canInteract && !c.is_own && (
            reported
              ? <span className="note">Reported, thanks</span>
              : <button className="link" onClick={async () => { if (await actions.report(id)) setReported(true); }}>Report</button>
          )}
        </div>
        {replying && (
          <Composer placeholder="Write a reply…" submitLabel="Reply" autoFocus
            onSubmit={sendReply} onDone={() => setReplying(false)} />
        )}
      </div>

      {list?.loaded ? (
        <div className={depth < 6 ? "replies indent" : "replies"}>
          {list.ids.length > 0 && (
            <button className="link" onClick={() => setCollapsed((v) => !v)}>
              {collapsed ? `Show replies (${list.ids.length})` : "Hide replies"}
            </button>
          )}
          {!collapsed && list.ids.map((rid) => <CommentNode key={rid} id={rid} depth={depth + 1} />)}
          {!collapsed && list.next !== null && (
            <button className="link" disabled={list.loading} onClick={() => actions.loadList(id)}>
              {list.loading ? "Loading…" : "Load more replies"}
            </button>
          )}
        </div>
      ) : (
        c.reply_count > 0 && (
          <div className={depth < 6 ? "replies indent" : "replies"}>
            <button className="link" disabled={list?.loading} onClick={() => actions.loadList(id)}>
              {list?.loading ? "Loading…" : `Show ${c.reply_count} ${c.reply_count === 1 ? "reply" : "replies"}`}
            </button>
          </div>
        )
      )}
    </div>
  );
}
