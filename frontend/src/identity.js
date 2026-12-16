// No real login: a random id per browser, plus the "viewing as" switch.
const read = (k) => { try { return localStorage.getItem(k); } catch { return null; } };
const write = (k, v) => { try { localStorage.setItem(k, v); } catch { /* storage blocked: keep in memory */ } };

let userId = read("dt_user_id");
if (!userId) {
  userId = crypto.randomUUID();
  write("dt_user_id", userId);
}

export const identity = {
  userId,
  role: read("dt_role") === "moderator" ? "moderator" : "user",
  name: read("dt_name") || "",
  setRole(role) { this.role = role; write("dt_role", role); },
  setName(name) { this.name = name; write("dt_name", name); },
};
