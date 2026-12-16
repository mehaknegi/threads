import { useContext } from "react";
import { ThreadContext } from "../ThreadContext";
import CommentNode from "./CommentNode";
import Composer from "./Composer";

export default function Thread() {
  const { state, actions } = useContext(ThreadContext);
  const root = state.lists.root;

  return (
    <section>
      <Composer placeholder="Start a new comment…" onSubmit={(text) => actions.post(text, null)} />
      {!root?.loaded && <p className="note">Loading comments…</p>}
      {root?.loaded && root.ids.length === 0 && <p className="note">No comments yet. Be the first.</p>}
      {root?.ids.map((id) => <CommentNode key={id} id={id} />)}
      {root?.loaded && root.next !== null && (
        <button disabled={root.loading} onClick={() => actions.loadList(null)}>
          {root.loading ? "Loading…" : "Load more comments"}
        </button>
      )}
    </section>
  );
}
