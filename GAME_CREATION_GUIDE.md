COPPER CLOUD: GETTING A PYGAME GAME READY FOR THE WEB

Copper Cloud runs Pygame games in the browser using Pygbag. A game needs to follow a few rules to work there.

1. Put your game in a file called main.py.
2. Make main() an async function. At the end of each trip around the game loop, call await asyncio.sleep(0). The browser needs that pause to stay responsive.
3. Start the game with asyncio.run(main()).
4. Keep images and sounds in a folder called assets/ next to main.py, and load them with relative paths such as "assets/player.png".
5. Do not use input() or time.sleep(). They freeze the game in a browser.
6. Stick to Pygame and Python's built-in modules unless you know a package works in the browser.
7. Try your game in the browser before you share it. In Game Studio, press Run.

A starting point:

import asyncio
import pygame

pygame.init()
screen = pygame.display.set_mode((640, 360))

async def main():
    while True:
        screen.fill((23, 25, 27))
        pygame.display.flip()
        await asyncio.sleep(0)

asyncio.run(main())

If you use an AI assistant, paste this whole message into it first so it knows the rules.
