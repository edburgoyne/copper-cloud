"""Online play for Copper Cloud games. See docs/MULTIPLAYER.md for a guide.

One player hosts: their game runs the match. The others send what they are
pressing, and get the match back to draw. Players meet with a four-letter code.

    room = copper_net.host("pong", "1.1.0", max_players=2)      # or
    room = copper_net.join("KXRT", "pong", "1.1.0")

    if room.is_host:                       # every frame, once room.playing is true
        moves = room.inputs()              # {player id: what they sent last}
        room.send({"ball": [x, y]})        # to every guest
    else:
        room.send({"y": my_paddle_y})      # to the host
        match = room.state()               # what the host sent last, or None

Nothing here waits, so it never freezes a game. Only the newest data is kept.
Treat everything in inputs() and state() as untrusted: check it with number().
"""
import json
import sys
import time

# The address of the deployed relay (services/game-relay). Empty = online play is off.
RELAY_URL = "wss://copper-cloud-relay.copper-cloud.workers.dev"
LOCAL_RELAY_URL = "ws://127.0.0.1:8787"        # tried first while testing the site on your own computer

LETTERS = "BCDFGHJKMNPQRTVWXZ"                 # the letters that room codes use
SENDS_PER_SECOND = 20
PING_SECONDS = 5
LOST_SECONDS = 15
WEB = sys.platform == "emscripten"

MESSAGES = {
    "no_room": "No room has that code. Check it and try again.",
    "full": "That room is full.",
    "started": "That match has already started.",
    "other_game": "That code is for a different game.",
    "other_version": "You have different versions of the game. Both refresh the page and try again.",
    "too_many_tries": "Too many tries. Wait a minute, then try again.",
    "busy": "No rooms are free right now. Try again soon.",
    "host_left": "The host left, so the match is over.",
    "idle": "The room closed because nobody was playing.",
    "too_fast": "This game sent too much data and was disconnected.",
    "too_big": "This game sent too much data and was disconnected.",
    "lost": "The connection was lost.",
    "unreachable": "Online play can't be reached right now.",
    "off": "Online play isn't switched on yet.",
    "no_websockets": "To play online on a computer, run: pip install websockets",
}


def number(value, low, high, default=0):
    """Return value kept between low and high, or default if it is not a number."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value != value:
        return default
    return max(low, min(high, value))


def _read(text):
    """Turn received text into data. Anything broken becomes None."""
    def refuse(_name):
        raise ValueError
    try:
        return json.loads(text, parse_constant=refuse)
    except (ValueError, RecursionError):
        return None


# ---------------------------------------------------------------------------
# The connection. Python cannot open a browser WebSocket itself, so a few lines
# of JavaScript keep what arrives until the game asks. Newer data from a player
# replaces older data, so nothing piles up while a tab is in the background.
# ---------------------------------------------------------------------------
_WEB_CODE = """
window.copperNet = window.copperNet || {
    ws: null, inbox: [],
    open(url) {
        this.close();
        const ws = new WebSocket(url);
        const put = (text) => {
            if (this.ws !== ws) return;
            if (text[0] === "D") this.inbox = this.inbox.filter((old) => old.slice(0, 2) !== text.slice(0, 2));
            this.inbox.push(text);
        };
        this.ws = ws;
        ws.onopen = () => put("O");
        ws.onmessage = (event) => { if (typeof event.data === "string" && event.data) put(event.data); };
        ws.onclose = () => put("C");
    },
    send(text) { if (this.ws && this.ws.readyState === 1) this.ws.send(text); },
    next() { return this.inbox.length ? this.inbox.shift() : ""; },
    close() { const ws = this.ws; this.ws = null; this.inbox = []; if (ws) ws.close(); }
};
"""


class _WebLink:
    def __init__(self, url):
        import platform
        platform.window.eval(_WEB_CODE)
        self.js = platform.window.copperNet
        self.js.open(url)

    def next(self):
        return str(self.js.next() or "")

    def send(self, text):
        self.js.send(text)

    def close(self):
        self.js.close()


class _DesktopLink:
    """The same thing outside the browser, on a background thread."""

    def __init__(self, url):
        from websockets.sync.client import connect
        import threading
        self.connect, self.url = connect, url
        self.inbox, self.lock, self.ws, self.closed = [], threading.Lock(), None, False
        threading.Thread(target=self._run, daemon=True).start()

    def _put(self, text):
        with self.lock:
            if text[0] == "D":
                self.inbox = [old for old in self.inbox if old[:2] != text[:2]]
            self.inbox.append(text)

    def _run(self):
        try:
            with self.connect(self.url, origin="http://localhost", open_timeout=10) as ws:
                self.ws = ws
                if self.closed:
                    return
                self._put("O")
                for text in ws:
                    if isinstance(text, str) and text:
                        self._put(text)
        except Exception:
            pass        # reported below as a closed connection
        self._put("C")

    def next(self):
        with self.lock:
            return self.inbox.pop(0) if self.inbox else ""

    def send(self, text):
        try:
            if self.ws is not None:
                self.ws.send(text)
        except Exception:
            pass

    def close(self):
        import threading
        self.closed = True
        if self.ws is not None:
            threading.Thread(target=self.ws.close, daemon=True).start()


def _relay_urls():
    """The addresses to try, in order. On localhost, the deployed relay is used if none runs here."""
    if WEB:
        import platform
        local = str(platform.window.location.hostname) in ("localhost", "127.0.0.1")
    else:
        local = not RELAY_URL
    return [url for url in ([LOCAL_RELAY_URL, RELAY_URL] if local else [RELAY_URL]) if url]


# ---------------------------------------------------------------------------
# A room
# ---------------------------------------------------------------------------
class Room:
    """Make one with host() or join().

    status is "connecting", "waiting" (in the room), "playing" or "closed".
    When it is "closed", message says why in words you can show the player.
    """

    def __init__(self, path, game, version, relay=None):
        self.is_host = path.startswith("/create")
        self.status, self.message, self.reason = "connecting", "", ""
        self.code, self.my_id, self.max_players = "", 0, 0
        self.players = []                      # [{"id": 1, "name": "Falcon"}, ...]; the host is always 1
        self._inputs, self._state = {}, None
        self._outgoing, self._next_send = None, 0
        now = time.monotonic()
        self._heard, self._next_ping, self._last_data = now, now + PING_SECONDS, now
        self._link = None
        self._address = f"{path}&game={game}&version={version}"
        self._relays = [relay] if relay else _relay_urls()
        if not self._relays:
            return self._close("off")
        self._connect()

    def _connect(self):
        """Try the next relay address."""
        url = self._relays.pop(0)
        self._heard = time.monotonic()
        try:
            self._link = (_WebLink if WEB else _DesktopLink)(url + self._address)
        except ImportError:
            self._close("no_websockets")
        except Exception:
            self._close("unreachable")

    # ---- what games use ----
    @property
    def playing(self):
        self.update()
        return self.status == "playing"

    @property
    def closed(self):
        self.update()
        return self.status == "closed"

    @property
    def quiet_seconds(self):
        """How long since the other side last sent game data. Useful for a "Waiting for..." message."""
        self.update()
        return time.monotonic() - self._last_data

    def name(self, player_id):
        return next((p["name"] for p in self.players if p["id"] == player_id), "Player")

    def start(self):
        """Host only: begin the match. Nobody can join after this."""
        if self.is_host and self.status == "waiting":
            self._link.send("S")

    def send(self, data):
        """Send the match (host) or your controls (guest). Call it every frame: only the
        newest data goes out, SENDS_PER_SECOND times a second."""
        self._outgoing = data
        self.update()

    def inputs(self):
        """Host only: the newest data from each guest who is still here, {player id: dict}."""
        self.update()
        return dict(self._inputs)

    def state(self):
        """Guests only: the newest match from the host as a dict, or None before the first one.
        It is the same object until something newer arrives."""
        self.update()
        return self._state

    def leave(self):
        self._close("left")

    # ---- keeping up with the relay ----
    def update(self):
        """Handle everything that arrived. The methods above call this for you."""
        while self._link is not None:
            text = self._link.next()
            if not text:
                break
            self._heard = time.monotonic()
            if text[0] == "D":
                self._data(text)
            elif text[0] == "J":
                self._news(_read(text[1:]))
            elif text[0] == "C" and self.status == "connecting" and self._relays:
                self._link.close()
                self._connect()
            elif text[0] == "C":
                self._close("unreachable" if self.status == "connecting" else "lost")
        if self._link is None:
            return
        now = time.monotonic()
        if now - self._heard > LOST_SECONDS:
            return self._close("unreachable" if self.status == "connecting" else "lost")
        if self.status != "connecting" and now >= self._next_ping:
            self._next_ping = now + PING_SECONDS
            self._link.send("P")
        if self.status == "playing" and self._outgoing is not None and now >= self._next_send:
            self._next_send = now + 1 / SENDS_PER_SECOND
            self._link.send("D" + json.dumps(self._outgoing, separators=(",", ":")))
            self._outgoing = None

    def _data(self, text):
        data = _read(text[2:])
        if not isinstance(data, dict) or not text[1:2].isdigit():
            return
        self._last_data = time.monotonic()
        if self.is_host:
            self._inputs[int(text[1])] = data
        else:
            self._state = data

    def _news(self, news):
        if not isinstance(news, dict):
            return
        kind = news.get("type")
        if kind == "welcome":
            self.my_id, self.code, self.max_players = news["you"], news["code"], news["max"]
            self.status = "waiting"
        elif kind == "players":
            self.players = news["players"]
            here = {p["id"] for p in self.players}
            self._inputs = {n: data for n, data in self._inputs.items() if n in here}
        elif kind == "start":
            self.status, self._last_data = "playing", time.monotonic()
        elif kind in ("error", "closed"):
            self._close(news.get("reason", "lost"))

    def _close(self, reason):
        if self.status != "closed":
            self.status, self.reason, self.message = "closed", reason, MESSAGES.get(reason, "")
        link, self._link = self._link, None
        if link is not None:
            link.close()


def host(game, version, max_players=2, relay=None):
    """Open a new room. room.code is the code to share, once room.status is "waiting"."""
    return Room(f"/create?max={int(max_players)}", game, version, relay)


def join(code, game, version, relay=None):
    """Join a friend's room."""
    code = "".join(letter for letter in str(code).upper() if letter in LETTERS)[:4]
    return Room(f"/join?code={code}", game, version, relay)


# ---------------------------------------------------------------------------
# A ready-made screen for making and joining rooms
# ---------------------------------------------------------------------------
class Lobby:
    """Create / join / waiting-room screens. Use them, or make your own from Room.

        lobby = copper_net.Lobby("pong", "1.1.0", max_players=2, title="PONG ONLINE")
        lobby.handle(event)          # for every Pygame event
        lobby.draw(screen)           # every frame
        lobby.ready                  # True once the match starts: use lobby.room
        lobby.finished               # True if the player pressed Esc to go back

    With auto_start, the match begins as soon as the room is full.
    """

    def __init__(self, game, version, max_players=2, title="PLAY ONLINE", auto_start=False, relay=None):
        self.game, self.version, self.max_players, self.title = game, version, max_players, title
        self.auto_start, self.relay = auto_start, relay
        self.room, self.finished = None, False
        self.page, self.code, self.problem = "choose", "", ""      # page: "choose", "code" or "room"
        self._buttons, self._fonts = [], {}

    @property
    def ready(self):
        return self.room is not None and self.room.playing

    def _create(self):
        self.problem, self.page = "", "room"
        self.room = host(self.game, self.version, self.max_players, self.relay)

    def _type_code(self):
        self.problem, self.page, self.code = "", "code", ""

    def _join(self):
        if len(self.code) == 4:
            self.problem, self.page = "", "room"
            self.room = join(self.code, self.game, self.version, self.relay)

    def _start(self):
        if self.room and self.room.is_host and len(self.room.players) > 1:
            self.room.start()

    def back(self):
        if self.room:
            self.room.leave()
            self.room = None
        if self.page == "choose":
            self.finished = True
        self.page, self.problem = "choose", ""

    def handle(self, event):
        import pygame
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            for rect, action in self._buttons:
                if rect.collidepoint(event.pos):
                    return action()
        if event.type != pygame.KEYDOWN:
            return
        letter = chr(event.key).upper() if pygame.K_a <= event.key <= pygame.K_z else ""
        enter = event.key in (pygame.K_RETURN, pygame.K_KP_ENTER)
        if event.key == pygame.K_ESCAPE:
            self.back()
        elif self.page == "choose":
            if letter == "C":
                self._create()
            elif letter == "J":
                self._type_code()
        elif self.page == "code":
            if event.key == pygame.K_BACKSPACE:
                self.code, self.problem = self.code[:-1], ""
            elif enter:
                self._join()
            elif letter and letter in LETTERS and len(self.code) < 4:
                self.code += letter
        elif enter:
            self._start()

    def _write(self, screen, text, size, y, color):
        import pygame
        size = max(12, int(size * min(screen.get_width() / 800, screen.get_height() / 500)))
        font = self._fonts.get(size) or self._fonts.setdefault(size, pygame.font.SysFont("Arial", size, bold=True))
        image = font.render(text, True, color)
        return screen.blit(image, image.get_rect(center=(screen.get_width() // 2, int(screen.get_height() * y))))

    def _button(self, screen, text, y, action):
        import pygame
        w, h = screen.get_size()
        rect = pygame.Rect(0, 0, int(w * 0.5), int(h * 0.11))
        rect.center = (w // 2, int(h * y))
        pygame.draw.rect(screen, (38, 44, 58), rect, border_radius=10)
        pygame.draw.rect(screen, (120, 132, 160), rect, 2, border_radius=10)
        self._write(screen, text, 24, y, (255, 255, 255))
        self._buttons.append((rect, action))

    def draw(self, screen):
        white, gray, gold = (255, 255, 255), (150, 156, 172), (255, 214, 90)
        room = self.room
        if room is not None and room.closed:
            self.problem, self.room, room = room.message, None, None
            self.page = "code" if self.code and self.page == "room" else "choose"
        self._buttons = []
        screen.fill((14, 16, 22))
        self._write(screen, self.title, 48, 0.15, white)
        if self.page == "choose":
            self._button(screen, "C   Create a room", 0.42, self._create)
            self._button(screen, "J   Join with a code", 0.57, self._type_code)
        elif self.page == "code":
            self._write(screen, "Type your friend's code", 26, 0.33, gray)
            self._write(screen, "  ".join(self.code.ljust(4, "_")), 72, 0.48, gold)
            if len(self.code) == 4:
                self._button(screen, "ENTER   Join", 0.66, self._join)
        elif room.status == "connecting":
            self._write(screen, "Connecting...", 30, 0.45, gray)
        else:
            self._write(screen, "Room code", 24, 0.29, gray)
            self._write(screen, "  ".join(room.code), 72, 0.41, gold)
            names = [p["name"] + (" (you)" if p["id"] == room.my_id else "") for p in room.players]
            self._write(screen, "In the room:  " + ",  ".join(names), 22, 0.55, white)
            full = len(names) >= room.max_players
            if not room.is_host:
                self._write(screen, "Waiting for the host to start...", 24, 0.69, gray)
            elif len(names) < 2:
                self._write(screen, "Give this code to a friend", 24, 0.69, gray)
            elif not (self.auto_start and full):
                self._button(screen, "ENTER   Start", 0.69, self._start)
            if self.auto_start and full:
                self._start()
        if self.problem:
            self._write(screen, self.problem, 20, 0.80, (255, 170, 120))
        self._write(screen, "ESC: back", 18, 0.92, gray)
