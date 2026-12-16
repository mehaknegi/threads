// All comments live in `items` (by id). `lists` holds, for each parent, the ids
// to show in order plus the cursor for the next page. Key "root" = top level.
export const initialState = { items: {}, lists: {} };

export const keyOf = (parentId) => (parentId == null ? "root" : String(parentId));
const emptyList = () => ({ ids: [], next: null, loaded: false, loading: false });
const sortedUnique = (ids) => [...new Set(ids)].sort((a, b) => a - b); // oldest first

export function reducer(state, a) {
  switch (a.type) {
    case "reset":
      return initialState;

    case "loading": {
      const list = state.lists[a.key] || emptyList();
      return { ...state, lists: { ...state.lists, [a.key]: { ...list, loading: true } } };
    }

    case "page": {
      const items = { ...state.items };
      for (const c of a.items) items[c.id] = c;
      const old = state.lists[a.key] || emptyList();
      const ids = sortedUnique([...old.ids, ...a.items.map((c) => c.id)]);
      return {
        items,
        lists: { ...state.lists, [a.key]: { ids, next: a.next, loaded: true, loading: false } },
      };
    }

    // A new comment: from my own POST (own=true) or from a live event.
    case "add": {
      const c = a.comment;
      const existing = state.items[c.id];
      if (existing) { // seen before (event replay, or approved after "under review")
        return { ...state, items: { ...state.items, [c.id]: { ...existing, ...c, is_own: existing.is_own } } };
      }
      const items = { ...state.items, [c.id]: c };
      if (c.parent_id != null && items[c.parent_id]) {
        items[c.parent_id] = { ...items[c.parent_id], reply_count: items[c.parent_id].reply_count + 1 };
      }
      const key = keyOf(c.parent_id);
      const list = state.lists[key];
      // Don't jump ahead of pages the viewer hasn't loaded yet; "load more" will fetch it.
      const canInsert = list && list.loaded && (a.own || list.next === null);
      const lists = canInsert
        ? { ...state.lists, [key]: { ...list, ids: sortedUnique([...list.ids, c.id]) } }
        : state.lists;
      return { items, lists };
    }

    case "removed": {
      const c = state.items[a.id];
      if (!c) return state;
      return { ...state, items: { ...state.items, [a.id]: { ...c, text: "[deleted]", author_name: "[deleted]", status: "removed" } } };
    }

    case "hidden": {
      const c = state.items[a.id];
      if (!c) return state;
      if (c.is_own) { // the author keeps seeing it, marked "under review"
        return { ...state, items: { ...state.items, [a.id]: { ...c, status: "hidden" } } };
      }
      const items = { ...state.items };
      delete items[a.id];
      const key = keyOf(c.parent_id);
      const list = state.lists[key];
      const lists = list ? { ...state.lists, [key]: { ...list, ids: list.ids.filter((i) => i !== a.id) } } : state.lists;
      if (c.parent_id != null && items[c.parent_id]) {
        items[c.parent_id] = { ...items[c.parent_id], reply_count: Math.max(0, items[c.parent_id].reply_count - 1) };
      }
      return { items, lists };
    }

    default:
      return state;
  }
}
