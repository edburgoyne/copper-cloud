import { supabase } from "./supabase-client.js";

const form = document.querySelector("#role-search-form");
const search = document.querySelector("#role-search");
const message = document.querySelector("#role-message");
const results = document.querySelector("#role-results");
const history = document.querySelector("#role-history");
const LABELS = { player: "Player", admin: "Admin", super_admin: "Super Admin" };
let isSuperAdmin = false;
let request = 0;

function show(text, error = false) {
  message.textContent = text;
  message.classList.toggle("is-error", error);
}

function explain(error) {
  const text = String(error?.message || "");
  if (/could not find the (function|table)|schema cache/i.test(text)) return "User roles are not set up in the database yet.";
  if (/own role|cannot be changed here|account changed|not found|only the player/i.test(text)) return `${text.replace(/\.$/, "")}.`;
  if (/permissions required/i.test(text)) return "Your account does not have permission to manage roles.";
  if (!navigator.onLine || /fetch|network/i.test(text)) return "We couldn’t reach Copper Cloud. Check your connection and try again.";
  return "That didn’t work. Refresh the page and try again.";
}

function accountRow(account) {
  const row = document.createElement("li");
  const name = document.createElement("strong");
  name.textContent = account.username;
  const role = document.createElement("span");
  role.className = "role-label";
  role.textContent = LABELS[account.role] || account.role;
  row.append(name, role);
  if (account.role === "super_admin") return row;
  const nextRole = account.role === "admin" ? "player" : "admin";
  const button = document.createElement("button");
  button.type = "button";
  button.className = "button button-secondary button-small";
  button.textContent = nextRole === "admin" ? "Make Admin" : "Remove Admin role";
  button.setAttribute("aria-label", `${button.textContent}: ${account.username}`);
  button.addEventListener("click", async () => {
    const question = nextRole === "admin"
      ? `Make ${account.username} an Admin? They will be able to read every submitted game and send recommendations.`
      : `Remove the Admin role from ${account.username}? They will become a regular player.`;
    if (!window.confirm(question)) return;
    button.disabled = true;
    const { error } = await supabase.rpc("set_user_role", { p_user_id: account.user_id, p_role: nextRole, p_expected_role: account.role });
    if (error) {
      button.disabled = false;
      show(explain(error), true);
      return;
    }
    await load();
    show(`${account.username} is now ${nextRole === "admin" ? "an Admin" : "a Player"}.`);
  });
  row.append(button);
  return row;
}

async function load() {
  const own = ++request;
  show("Loading accounts…");
  const term = search.value.trim();
  const [accounts, changes] = await Promise.all([
    supabase.rpc("search_user_accounts", { p_search: term }),
    supabase.from("role_changes").select("username,old_role,new_role,changed_by_username,created_at").order("id", { ascending: false }).limit(20),
  ]);
  if (own !== request || !isSuperAdmin) return;
  results.replaceChildren();
  history.replaceChildren();
  if (accounts.error) { show(explain(accounts.error), true); return; }
  results.append(...accounts.data.map(accountRow));
  if (!accounts.data.length) show(term ? "No accounts match that username." : "There are no Admins yet.");
  else if (accounts.data.length === 50) show("Showing the first 50 accounts. Type more of the username to narrow the list.");
  else show(term ? "" : "Showing Admins and Super Admins. Search to find a player.");
  for (const change of changes.data || []) {
    const item = document.createElement("li");
    item.textContent = `${new Date(change.created_at).toLocaleString()}: ${change.changed_by_username} changed ${change.username} from ${LABELS[change.old_role]} to ${LABELS[change.new_role]}`;
    history.append(item);
  }
  if (!changes.data?.length) {
    const item = document.createElement("li");
    item.textContent = "No role changes yet.";
    history.append(item);
  }
}

form.addEventListener("submit", (event) => {
  event.preventDefault();
  if (isSuperAdmin) void load();
});
document.addEventListener("admin-role", (event) => {
  isSuperAdmin = event.detail.role === "super_admin";
  request += 1;
  search.value = "";
  results.replaceChildren();
  history.replaceChildren();
  show("");
});
document.addEventListener("admin-tab", (event) => {
  if (event.detail.panel === "admin-roles" && isSuperAdmin) void load();
});
