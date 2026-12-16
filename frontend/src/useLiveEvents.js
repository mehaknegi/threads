import { useEffect, useRef, useState } from "react";
import { api } from "./api";

/**
 * Opens the SSE connection and hands each event to `onEvent`.
 *
 * Order matters: (1) ask the server for its latest event id, (2) open the stream
 * from that id, (3) only then load the thread. Anything that happens between 2 and 3
 * is replayed by the stream, so no change can fall into a gap.
 * If the connection drops, the browser reconnects by itself and sends the last
 * event id it saw (Last-Event-ID), so the server replays whatever was missed.
 */
export function useLiveEvents({ onEvent, onReady }) {
  const [status, setStatus] = useState("connecting");
  const handler = useRef(onEvent);
  const ready = useRef(onReady);
  handler.current = onEvent;
  ready.current = onReady;

  useEffect(() => {
    let es;
    let cancelled = false;
    (async () => {
      let startId = 0;
      try { startId = (await api.latestEventId()).id; } catch { /* server down: stream will retry */ }
      if (cancelled) return;
      es = new EventSource(api.streamUrl(startId));
      es.onopen = () => setStatus("live");
      es.onerror = () => setStatus("reconnecting"); // EventSource retries on its own
      for (const type of ["comment_created", "comment_removed", "comment_hidden", "queue_changed", "reset"]) {
        es.addEventListener(type, (e) => handler.current(type, JSON.parse(e.data)));
      }
      ready.current();
    })();
    return () => { cancelled = true; es && es.close(); };
  }, []);

  return status;
}
