# Adding online play to a game

`copper_net` lets 2 to 4 players on different computers play a 2D arcade game together. Pong (`games/site_games/pong/main.py`) is a complete example.

## How it works

One player is the **host**. Their game runs the whole match. The other players are **guests**:

1. A guest's game sends what the player is doing, such as where their paddle is.
2. The host's game uses that, applies the rules, and sends the match back.
3. The guest's game draws what it was sent.

If the host leaves, the match ends.

## Before you start

- **Keep the rules apart from the drawing.** Guests draw the match but do not run the rules, so these must be separate functions.
- **Turn the match into a dictionary.** Only numbers, text, lists, dictionaries, `True`, `False` and `None` can be sent, not Rects or your own classes.

## The code

Import the helper. The build adds the file to any game that imports it.

```python
import copper_net
```

**1. Show the ready-made create and join screen.** Give it your game's ID and version.

```python
lobby = copper_net.Lobby("my-game", "1.0.0", max_players=2, title="MY GAME ONLINE")

lobby.handle(event)        # for every Pygame event
lobby.draw(screen)         # every frame
if lobby.finished: ...     # the player pressed Esc: go back to your menu
if lobby.ready: ...        # the match has started: keep lobby.room
```

**2. Play.** Do this every frame:

```python
if room.closed:
    show_menu(room.message)                 # says why, in words you can show
elif room.is_host:
    for player_id, sent in room.inputs().items():
        x = copper_net.number(sent.get("x"), 0, WIDTH, default=0)
        move_player(player_id, x)
    run_the_rules()
    room.send({"players": positions, "score": score})
else:
    room.send({"x": my_x})
    match = room.state()                    # None until the first one arrives
    if match:
        draw_from(match)
```

The host is always player 1. Guests are 2, 3 and 4. `room.players` lists who is here and `room.name(2)` gives a name.

## Things to know

- **Never trust what arrives.** Someone could change their copy of the game. Check every value with `copper_net.number(value, low, high, default)`, and let the host decide what is allowed.
- **Only the newest data is kept**, and it goes out 20 times a second. A single key press could be missed, so send a count of presses instead of "pressed now".
- **Send only what changes the picture.** Guests can send 2,000 characters at a time, and the host 16,000.
- **Make it look smooth.** Between updates, keep things moving at their last speed, as Pong does with the ball.
- **Change the version when you change what is sent.** Players with different versions cannot join each other.
- **Names are chosen for players**, and there is no chat. Do not let players send text to each other.

3D games and Game Studio cannot play online yet, because they run in a sandbox with no network access.

## Testing on your computer

Open the game from `localhost` in two browser windows, create a room in one and join it from the other. Keep both windows visible, because browsers slow down hidden ones. Games on `localhost` use a relay running on your computer (see `services/game-relay/README.md`), or the deployed one if there is none.

To play online with desktop Python, install the `websockets` package in the same environment: `.venv/bin/python -m pip install websockets`.

A game also works with plain Python: copy `games/shared/copper_net.py` next to it and run `pip install websockets`.
