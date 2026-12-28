# Saved games

`copper_save` keeps campaigns, high scores and anything else a game wants to remember. Players who are signed in find their saves on every computer. For everyone else, and when the internet is down, saves stay in the browser. Dominion (`games/site_games/dominion/main.py`) is a complete example.

## Add it to a game

```python
import copper_save

saves = copper_save.Saves("my-game")            # your game's ID from manifest.json, once at the start

# In the game loop, before you offer "Continue":
if saves.ready:                                 # false for a moment, while it looks for older saves
    data = saves.load("campaign")               # what was saved, or None

saves.save("campaign", {"level": 3, "coins": 40})   # lists, dictionaries, numbers and text
best = saves.high_score(1200)                   # keeps the highest score and returns it
saves.delete("campaign")
```

`saves.message` says where the game is being saved, in words you can show the player.

The website adds the helper to every game that imports it. With plain Python, copy `games/shared/copper_save.py` next to the game: it then saves to a `saves` folder there.

## Good to know

- **Save at good moments**, such as after a battle, not every frame. Quick saves in a row are sent together after a second.
- **A slot** is the name of one save: small letters, digits and dashes. One save can have up to 200,000 characters, and an account up to 300 saves.
- **Check what you load.** Saves can come from an older version of your game, and players can edit them. Keep a version number in the data, and do not crash on strange values.
- **High scores can be faked**, because the game runs on the player's computer. They are fine for a personal best. A public leaderboard would need checks on a server.
- **Two computers at once:** the newest save is used, and the other one is kept in that browser under the same name plus `:other`. For high scores, the highest wins.
- **Signing in** copies saves made before into the account, unless it already has one in that slot.
- **Older games** that write `.json` files still use their own browser saves. Those are not moved over by themselves.

## How it works

`copper_save.py` writes to the browser first, then copies the save to the account through `site-assets/game-saves.js`, which uses the player's normal login. The game only gets functions for its saves, not the login. This is a convenience, not a security wall: games run on the same site, so only publish games whose code you have read.

The saves are in the Supabase table `game_saves` (`supabase/migrations/20261227000000_game_saves.sql`). Its rules let players see and change only their own saves. Admins cannot read them through the website either. It was applied to production on 2026-12-27.
