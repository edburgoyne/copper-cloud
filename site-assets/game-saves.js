// Lets games keep saves in the player's account. games/shared/copper_save.py loads it.
// Games get these four functions and never the login itself.
if (!window.supabase) {
  await new Promise((resolve, reject) => {
    const script = document.createElement("script");
    script.src = new URL("./vendor/supabase-js-2.121.0.js", import.meta.url).href;
    script.onload = resolve;
    script.onerror = reject;
    document.head.append(script);
  });
}
const { supabase } = await import("./supabase-client.js");

async function user() {
  if (!supabase) return null;
  const { data } = await supabase.auth.getSession();
  return data.session?.user.id || null;
}

async function table(owner) {
  // The player may have signed out, or changed accounts, in another tab.
  if (await user() !== owner) throw new Error("Not signed in to this account.");
  return supabase.from("game_saves");
}

export const cloud = {
  user,

  async list(owner, game) {
    const { data, error } = await (await table(owner)).select("slot,data,updated_at").eq("user_id", owner).eq("game_id", game);
    if (error) throw error;
    return data.map((row) => ({ slot: row.slot, text: JSON.stringify(row.data), at: row.updated_at }));
  },

  // Saves text over the version from `base` (null: there is none yet). Empty text deletes it.
  // Returns the new version, or null if the account has a different version than expected.
  async put(owner, game, slot, text, base) {
    const saves = await table(owner);
    const mine = (query) => query.eq("user_id", owner).eq("game_id", game).eq("slot", slot).eq("updated_at", base);
    if (!text) {
      if (!base) return "";
      const { data, error } = await mine(saves.delete()).select("slot").maybeSingle();
      if (error) throw error;
      return data ? "" : null;
    }
    const values = { data: JSON.parse(text) };
    const { data, error } = base
      ? await mine(saves.update(values)).select("updated_at").maybeSingle()
      : await saves.insert({ user_id: owner, game_id: game, slot, ...values }).select("updated_at").single();
    if (error?.code === "23505") return null;
    if (error) throw error;
    return data ? data.updated_at : null;
  },
};
