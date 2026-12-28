# Dominion

A top-down domination campaign, with versus battles online. The whole game is `games/site_games/dominion/main.py`. It is on the website, and also runs with plain Python from the project folder:

```bash
.venv/bin/python games/site_games/dominion/main.py
```

## How it works

- **Campaign:** conquer all 15 territories of the continent. You can attack territories next to yours. Every new campaign has a different continent and different battlefields. Progress is saved in the browser, and in the player's account when they are signed in (see [Saved games](SAVES.md)). On a computer it is saved in a `saves` folder next to the game.
- **Army:** before a battle, choose which troops to bring, up to a limit that grows with your territories. Destroyed troops are gone, and survivors come home. Every battle earns recruit points, even a lost one.
- **Guns and upgrades:** spend recruit points on two extra guns for each troop type, and on army upgrades. Unlocked guns can be swapped for free.
- **Counterattacks:** after each of your attacks a neighbour may attack one of your territories, but never your first one. Surrounded territories, and links that hold your land together, are attacked most. Defend with troops from your whole army, or give it up. You start a defence with the areas nearest your base.
- **Difficulty:** Easy, Normal or Hard, chosen at the start. It changes your damage, what scouts see, counterattacks and enemy strength.
- **The enemy** gets stronger toward its capital: better guns, a named ace, and areas that start with turrets. Taking the capital stops the other garrisons from replacing their losses.
- **Scouts** show only some of the enemy troops and area values before a battle. You see everything once it starts. Two upgrades show more.
- **Veterans:** every troop has a name, and gets up to three ranks by surviving battles (at most 10% more health and damage). Destroyed troops are gone for good.
- **Volunteers:** up to 6 free troops join after a battle while your army is smaller than 14.
- **Cut-off land:** territories that are not connected to Port Haven add no troops and no points.
- **Battle:** you fly or drive one troop, and the computer plays the rest. When yours is destroyed, pick the next one. **Tab** looks at your other troops (Shift+Tab goes back) and **Space** takes over the one you are looking at. **P** pauses, and lets you retreat.
- **Areas:** capture an area by being the only side in it. Every area has a name and a value from 1 to 3: central, well-connected areas are worth more. The longer you hold it, the more points it gives. After 20 seconds it also repairs friends, and after 50 it gets a turret. A higher value means more points, faster repairs and a stronger turret. These repairs pause for 3 seconds after a troop is hit.
- **Headquarters:** they cannot be captured, repair their own troops and have two turrets.
- **Retreating:** computer troops go for repairs when badly hurt, each at a different moment. Healthy troops cover them, aircraft weave, and land troops hide behind rock.
- **Map bonuses:** holding 35%, 50%, 65% and 80% of the map's value gives your whole team more damage, repairs, speed and faster respawns.
- **Winning:** reach 1,200 points, hold every area for 10 seconds, or use up all of the enemy's troops.

| Troop | Good at | Weak against |
|---|---|---|
| Helicopter | Everything, and hovering to capture | Flak |
| Fighter | Shooting down aircraft | Ground troops |
| Bomber | Destroying ground troops | Fighters, flak when alone |
| Tank | One big shell against fighters and flak, surviving | Bombers, slow turret |
| Flak truck | Shooting down aircraft | Tanks, bombers |

## Versus battles online

- 2 to 4 players meet with a four-letter code. The host is blue, the second player red, the third blue and the fourth red. The computer fills both armies.
- Both sides get the same 24 troops with standard guns, 6 on the field at once. Campaigns are not affected.
- The host picks one of six battlefields with the arrow keys, A and D, or the mouse. In tests with computer players, each side won about equally often on them. Every rematch swaps the sides.
- P opens a menu, but the battle goes on. If a player leaves, the computer takes over. If the host leaves, the battle ends.
- Change `VERSION` whenever the messages or the balance change, so that players with different versions cannot meet.

## Changing the game

The file has sections in this order: maps, troops, battle rules and computer players, the campaign, versus battles, drawing, screens. `TYPES` and `GUNS` hold the numbers of the troops, `VERSUS_ARMY` the online armies, and the main battle numbers are at the top of the battle section.
