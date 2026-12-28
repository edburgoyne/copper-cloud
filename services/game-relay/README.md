# Game relay

Passes messages between players of online games. It is one Cloudflare Worker, written in Python, with one Durable Object for each room. It gives out room codes and forwards messages. It knows nothing about any game and stores no match data. See [the multiplayer guide](../../docs/MULTIPLAYER.md) for the game side.

It is separate from the website: publishing the site does not update the relay.

## Run it on your computer

You need Node 22.19 or later. No Cloudflare account is needed. In this folder:

```bash
npx wrangler@4.177.0 dev
```

Games opened from `localhost` use this relay automatically while it runs, and the deployed one otherwise. To check it, run this in a second terminal:

```bash
node test_relay.mjs
```

## Put it online

The project owner does this. In this folder:

```bash
npx wrangler@4.177.0 login
```

```bash
npx wrangler@4.177.0 deploy
```

The second command prints an address ending in `workers.dev`. Put it in `RELAY_URL` in `games/shared/copper_net.py`, starting with `wss://` instead of `https://`, then publish the site. The address is not a secret.

## Limits

- Rooms hold 2 to 4 players, and close after 10 minutes without activity or 3 hours in total.
- Guests may send 2,000 characters in a message and hosts 16,000, at 60 messages a second.
- Each visitor may create or join about 20 rooms a minute. Cloudflare counts loosely: in a test, 41 of 100 quick guesses got through in 35 seconds. This slows down code guessing but does not stop it completely.
- Only the sites in `ALLOWED_ORIGINS` (`wrangler.jsonc`) and `localhost` may connect. This stops other websites, not custom programs.
- Cloudflare's free plan allows 100,000 requests a day, and 20 messages count as one request. That is about 14 hours a day of two-player matches, shared by every game. After that, rooms stop working until 00:00 UTC.
