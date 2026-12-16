import { useCallback, useEffect, useReducer, useRef, useState } from "react";
import { api } from "./api";
import { identity } from "./identity";
import { initialState, keyOf, reducer } from "./store";
import { ThreadContext } from "./ThreadContext";
import { useLiveEvents } from "./useLiveEvents";
import ModerationView from "./components/ModerationView";
import Thread from "./components/Thread";

export default function App() {
  const [state, dispatch] = useReducer(reducer, initialState);
  const stateRef = useRef(state);
  stateRef.current = state;

  const [role, setRole] = useState(identity.role);
  const [name, setName] = useState(identity.name);
  const [tab, setTab] = useState("thread");
  const [queue, setQueue] = useState(null);
  const [queueTick, setQueueTick] = useState(0);
  const [busyId, setBusyId] = useState(null);
  const [error, setError] = useState("");
  const [theme, setTheme] = useState(document.documentElement.dataset.theme || "light");

  useEffect(() => {
    document.documentElement.dataset.theme = theme; // CSS reads this attribute
    try { localStorage.setItem("dt_theme", theme); } catch { /* storage blocked: still works */ }
  }, [theme]);

  // Events that arrive while the first page is still loading are held, then replayed.
  const ready = useRef(false);
  const buffered = useRef([]);

  const loadList = useCallback(async (parentId, { fromStart = false } = {}) => {
    const key = keyOf(parentId);
    const cur = stateRef.current.lists[key];
    if (cur?.loading) return;
    if (!fromStart && cur?.loaded && cur.next === null) return; // nothing more to load
    dispatch({ type: "loading", key });
    try {
      const page = await api.getComments({ parentId, after: fromStart ? undefined : cur?.next ?? undefined });
      dispatch({ type: "page", key, items: page.items, next: page.next_cursor });
    } catch (e) {
      dispatch({ type: "page", key, items: [], next: cur?.next ?? null });
      setError(e.message);
    }
  }, []);

  const applyEvent = useCallback((type, data) => {
    if (type === "comment_created") dispatch({ type: "add", comment: data, own: false });
    else if (type === "comment_removed") dispatch({ type: "removed", id: data.id });
    else if (type === "comment_hidden") dispatch({ type: "hidden", id: data.id });
    else if (type === "queue_changed") setQueueTick((t) => t + 1);
    else if (type === "reset") reloadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const reloadAll = useCallback(async () => {
    ready.current = false;
    dispatch({ type: "reset" });
    await loadList(null, { fromStart: true });
    ready.current = true;
    buffered.current.splice(0).forEach(([type, data]) => applyEvent(type, data));
  }, [loadList, applyEvent]);

  const connection = useLiveEvents({
    onEvent: (type, data) => (ready.current ? applyEvent(type, data) : buffered.current.push([type, data])),
    onReady: reloadAll,
  });

  // Moderators: refresh the queue now, and whenever the server says it changed.
  useEffect(() => {
    if (role !== "moderator") { setQueue(null); return; }
    api.queue().then(setQueue).catch((e) => setError(e.message));
  }, [role, queueTick]);

  const actions = {
    loadList,
    async post(text, parentId) {
      const comment = await api.postComment(text, parentId); // throws -> Composer shows it
      dispatch({ type: "add", comment, own: true });
      return comment;
    },
    async report(id) {
      try { await api.report(id); return true; }
      catch (e) { setError(e.message); return false; }
    },
  };

  async function moderate(fn, id) {
    setBusyId(id);
    try { await fn(id); setQueueTick((t) => t + 1); }
    catch (e) { setError(e.message); }
    finally { setBusyId(null); }
  }

  function switchRole(next) {
    identity.setRole(next);
    setRole(next);
    if (next === "user") setTab("thread");
    reloadAll(); // what you may see depends on your role
  }

  return (
    <ThreadContext.Provider value={{ state, role, actions }}>
      <div className="page">
        <header>
          <h1>Discussion</h1>
          <div className="header-right">
            <span className={`pill ${connection}`}>
              {connection === "live" ? "Live" : connection === "reconnecting" ? "Reconnecting…" : "Connecting…"}
            </span>
            <button className="theme-toggle" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}
              aria-label="Toggle dark mode">
              {theme === "dark" ? "☀ Light" : "☾ Dark"}
            </button>
          </div>
        </header>

        <div className="controls">
          <label>Your name
            <input value={name} maxLength={50} placeholder="Anonymous"
              onChange={(e) => { setName(e.target.value); identity.setName(e.target.value); }} />
          </label>
          <label>Viewing as
            <select value={role} onChange={(e) => switchRole(e.target.value)}>
              <option value="user">Regular user</option>
              <option value="moderator">Moderator</option>
            </select>
          </label>
        </div>

        {role === "moderator" && (
          <nav>
            <button className={tab === "thread" ? "tab on" : "tab"} onClick={() => setTab("thread")}>Thread</button>
            <button className={tab === "moderation" ? "tab on" : "tab"} onClick={() => setTab("moderation")}>
              Moderation{queue ? ` (${queue.items.length})` : ""}
            </button>
          </nav>
        )}

        {error && <div className="banner">{error} <button className="link" onClick={() => setError("")}>Dismiss</button></div>}

        {tab === "thread" || role !== "moderator" ? (
          <Thread />
        ) : (
          <ModerationView queue={queue} busyId={busyId}
            onApprove={(id) => moderate(api.approve, id)} onRemove={(id) => moderate(api.remove, id)} />
        )}
      </div>
    </ThreadContext.Provider>
  );
}
