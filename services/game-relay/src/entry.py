"""Copper Cloud's multiplayer relay: a Cloudflare Worker with one Durable Object per room.

It hands out room codes and passes messages between players. One player's game,
the host, runs the match. The relay never looks inside a game's messages.

Every message is text. Its first letter says what it is:

    player to relay    D<data>       game data
                       S             start the match (host only)
                       P             "are you there?"; the relay answers P
    relay to player    D<id><data>   game data from that player (the host is 1)
                       J<json>       news about the room
                       P             the answer to P
"""
import json
import random
import re
import time
from urllib.parse import parse_qs, urlsplit

from js import WebSocketPair, WebSocketRequestResponsePair
from workers import DurableObject, Response, WorkerEntrypoint

LETTERS = "BCDFGHJKMNPQRTVWXZ"     # no vowels, so codes never spell words
NAMES = ["Falcon", "Comet", "Rocket", "Tiger", "Panda", "Dragon", "Wizard", "Ninja", "Robot", "Shark", "Phoenix", "Otter"]
MAX_PLAYERS = 4
MAX_SIZE = {"host": 16000, "guest": 2000}      # characters in one message
MAX_RATE = 60                                  # messages a second, with short bursts of twice that
IDLE_SECONDS = 10 * 60
MAX_ROOM_SECONDS = 3 * 60 * 60

LOCAL_ORIGIN = re.compile(r"http://(localhost|127\.0\.0\.1)(:\d+)?")
GAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
VERSION = re.compile(r"\d{1,4}(\.\d{1,4}){0,3}")


def new_code():
    return "".join(random.SystemRandom().choices(LETTERS, k=4))


def news(kind, **details):
    return "J" + json.dumps({"type": kind, **details}, separators=(",", ":"))


def refuse(reason):
    """Browsers hide the reason for a refused connection, so open it, explain, and close."""
    client, server = WebSocketPair.new().object_values()
    server.accept()
    server.send(news("error", reason=reason))
    server.close(4000, reason)
    return Response(None, status=101, web_socket=client)


class Default(WorkerEntrypoint):
    async def fetch(self, request):
        if (request.headers.get("Upgrade") or "").lower() != "websocket":
            return Response("Copper Cloud game relay. Games connect here with a WebSocket.")
        origin = request.headers.get("Origin") or ""
        if origin not in self.env.ALLOWED_ORIGINS.split() and not LOCAL_ORIGIN.fullmatch(origin):
            return Response("This site may not use the relay.", status=403)

        url = urlsplit(request.url)
        query = {name: values[0] for name, values in parse_qs(url.query).items()}
        game, version = query.get("game", ""), query.get("version", "")
        if len(game) > 60 or not GAME.fullmatch(game) or not VERSION.fullmatch(version):
            return Response("Unknown game or version.", status=400)

        visitor = request.headers.get("CF-Connecting-IP") or "local"
        if not (await self.env.CONNECT_LIMIT.limit(key=visitor)).success:
            return refuse("too_many_tries")

        if url.path == "/create":
            for _ in range(8):     # another room may already have the code
                reply = await self.env.ROOMS.getByName(new_code()).fetch(request)
                if reply.status != 409:
                    return reply
            return refuse("busy")
        if url.path == "/join":
            code = query.get("code", "").upper()
            if len(code) == 4 and all(letter in LETTERS for letter in code):
                return await self.env.ROOMS.getByName(code).fetch(request)
            return refuse("no_room")
        return Response("Not found.", status=404)


class Room(DurableObject):
    """One room. Cloudflare may put it to sleep between messages, so everything it
    must remember is kept in its storage and on its connections."""

    def __init__(self, ctx, env):
        super().__init__(ctx, env)
        self.info = None
        self.last_message = time.time()
        self.allowance = {}        # player id -> (messages left, when that was counted)
        ctx.setWebSocketAutoResponse(WebSocketRequestResponsePair.new("P", "P"))

    # ---- what the room remembers ----
    async def load(self):
        if self.info is None:
            saved = await self.ctx.storage.get("info")
            self.info = json.loads(saved) if saved else {}
        return self.info

    async def save(self):
        await self.ctx.storage.put("info", json.dumps(self.info))

    def sockets(self):
        """The players who are connected now: {player id: socket}."""
        found = {int(ws.deserializeAttachment()): ws for ws in self.ctx.getWebSockets() if ws.readyState == 1}
        return dict(sorted(found.items()))

    # ---- joining ----
    async def fetch(self, request):
        url = urlsplit(str(request.url))
        query = {name: values[0] for name, values in parse_qs(url.query).items()}
        info, players = await self.load(), self.sockets()

        if url.path == "/create":
            if info:
                return Response("This code is taken.", status=409)
            limit = query.get("max", "2")
            limit = min(MAX_PLAYERS, max(2, int(limit))) if limit.isdigit() and len(limit) < 3 else 2
            self.info = info = {
                "code": self.ctx.id.name or query.get("code", ""), "game": query["game"], "version": query["version"],
                "max": limit, "started": False, "opened": time.time(), "names": {},
            }
            number = 1
            await self.ctx.storage.setAlarm(int((time.time() + IDLE_SECONDS) * 1000))
        else:
            if not info or 1 not in players:
                return refuse("no_room")
            if info["game"] != query["game"]:
                return refuse("other_game")
            if info["version"] != query["version"]:
                return refuse("other_version")
            if info["started"]:
                return refuse("started")
            number = next((n for n in range(2, info["max"] + 1) if n not in players), None)
            if number is None:
                return refuse("full")

        taken = {info["names"].get(str(n)) for n in players}
        info["names"][str(number)] = random.choice([name for name in NAMES if name not in taken])
        await self.save()
        client, server = WebSocketPair.new().object_values()
        self.ctx.acceptWebSocket(server)
        server.serializeAttachment(number)
        self.last_message = time.time()
        self.allowance.pop(number, None)
        server.send(news("welcome", you=number, code=info["code"], max=info["max"]))
        self.tell_players()
        return Response(None, status=101, web_socket=client)

    def tell_players(self):
        players = self.sockets()
        message = news("players", players=[{"id": n, "name": self.info["names"].get(str(n), "Player")} for n in players])
        for ws in players.values():
            ws.send(message)

    # ---- messages ----
    def too_fast(self, number):
        now = time.time()
        left, counted = self.allowance.get(number, (2 * MAX_RATE, now))
        left = min(2 * MAX_RATE, left + (now - counted) * MAX_RATE) - 1
        self.allowance[number] = (left, now)
        return left < 0

    async def webSocketMessage(self, ws, message):
        number = int(ws.deserializeAttachment())
        info = await self.load()
        self.last_message = time.time()
        if not isinstance(message, str) or len(message) > MAX_SIZE["host" if number == 1 else "guest"]:
            ws.send(news("error", reason="too_big"))
            ws.close(4000, "too_big")
            return await self.left(number, ws)
        if self.too_fast(number):
            ws.send(news("error", reason="too_fast"))
            ws.close(4000, "too_fast")
            return await self.left(number, ws)

        if message[:1] == "D":
            players = self.sockets()
            targets = [n for n in players if n != 1] if number == 1 else [1]
            for n in targets:
                if n in players:
                    players[n].send(f"D{number}{message[1:]}")
        elif message == "S" and number == 1 and info and not info["started"]:
            info["started"] = True
            await self.save()
            for player in self.sockets().values():
                player.send(news("start"))

    # ---- leaving ----
    async def webSocketClose(self, ws, code, reason, was_clean):
        await self.left(int(ws.deserializeAttachment()), ws)

    async def webSocketError(self, ws, error):
        await self.left(int(ws.deserializeAttachment()), ws)

    async def left(self, number, ws):
        try:
            ws.close(1000, "bye")
        except Exception:
            pass        # it was already closed
        if not await self.load():
            return
        if number == 1:
            await self.shut("host_left")
        elif number not in self.sockets():
            self.tell_players()

    async def shut(self, reason):
        self.info = {}
        for ws in self.sockets().values():
            ws.send(news("closed", reason=reason))
            ws.close(4000, reason)
        await self.ctx.storage.deleteAlarm()
        await self.ctx.storage.deleteAll()

    async def alarm(self, *_):
        info = await self.load()
        if not info:
            return
        now, players = time.time(), self.sockets()
        if 1 not in players or now - self.last_message > IDLE_SECONDS - 5 or now - info["opened"] > MAX_ROOM_SECONDS:
            await self.shut("idle")
        else:
            await self.ctx.storage.setAlarm(int((now + IDLE_SECONDS) * 1000))
