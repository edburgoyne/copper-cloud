# GAME-006: Dominion, a domination campaign

## Goal and context
A new single-player game in plain Pygame, requested by the owner on 2026-12-23. It started as a desktop game in `dominion/`. On 2026-12-27 the owner asked to put it in the arcade as one file, with online play.

## Expected behavior and acceptance criteria
- [x] Battlefields are split into blocky areas of different shapes. An area is captured by being the only side in it.
- [x] Bonuses depend on how much of the map a side holds and for how long.
- [x] Both sides have limited troops, and troops respawn until none are left.
- [x] The player chooses beforehand which troops to bring, up to a limit, and gains troops after each battle.
- [x] There are different troop types: helicopter, fighter, bomber, tank and flak truck.
- [x] The player controls one troop directly. Losing a battle costs the troops that were destroyed, and the campaign can always continue.
- [x] The campaign is about conquering a continent, and every battlefield is different.

### Second version (requested 2026-12-23 after the owner's first review)
- [x] Slightly bigger maps with 2-3 more areas and one more troop per side. No snow theme.
- [x] Tanks cost 4, with a slow turret and reload. A direct hit by the player takes 75% of a fighter's health and half of a flak truck's.
- [x] Land troops decide battles less: tanks capture more slowly, flak trucks have less health, fighters turn faster, bombs are stronger.
- [x] Computer bombers wait for an escort, avoid flak and go for repairs. Fighters escort them.
- [x] Holding every area for 10 seconds wins.
- [x] Tab looks at another troop, Enter takes it over, and the computer gets the old one.
- [x] Three guns per troop type, and four army upgrades.
- [x] 20% chance of a counterattack after each attack, defended from one shared army or given up. The first territory is safe.

### Third version, step 1: battles (requested 2026-12-26)
- [x] Areas are named Alpha, Bravo and so on, and are worth 1 to 3 by position. Domination points and map bonuses use the share of the value held.
- [x] Repairs and turrets are stronger in areas worth more. Area repairs pause for 3 seconds after a hit.
- [x] Each headquarters has two turrets.
- [x] Troops retreat at different health levels. Healthy troops cover badly hurt ones, aircraft weave, helicopters dodge while repairing, and hurt land troops hide behind rock.
- [x] Bombers finish a run that is nearly done. Planes take a nearby empty area when there are no enemies around.
- [x] Capture speeds are closer together: tanks and flak trucks 0.8, planes 0.75, helicopters 1.0.
- [x] No random free troops.
- [x] Tab and Shift+Tab look at other troops, and Space takes over (Enter still works).

### Third version, changes after the owner played step 1 (requested 2026-12-26)
- [x] P pauses a battle (Esc still works), and the pause menu has Retreat. The planning screen says so.
- [x] Up to two fighters escort each bomber in formation, one on each side, clear of splash damage.
- [x] Computer bombers stay near their headquarters for the first 20 seconds, then prefer targets on their own.
- [x] Bombers cost 5, tanks 4, the rest 2. Tank shells do almost twice as much damage to helicopters.

### Third version, step 2: campaign (requested 2026-12-26)
- [x] Every troop has a name and up to three ranks (at most 10% more damage and health), and is lost for good when destroyed. The report lists who was lost.
- [x] Lower income, so that losses matter.
- [x] Enemy strength depends on the place, not on the player's progress: Border, Midlands, Heartland and Capital, with better guns, aces and areas that start with turrets. Taking the capital stops other garrisons from replacing losses.
- [x] Easy, Normal and Hard: the player's damage, scouting, counterattacks and enemy strength. Hard starts about where Normal is medium.
- [x] Incomplete scouting of troops and of area values on the planning screen, falling from border to capital: map 100-80 / 60-40 / 30-15%, troops 100-80 / 70-50 / 35-20%. Nothing is hidden during a battle. The preview does not change when reopened, and counterattacks show the full map.
- [x] Two permanent scouting upgrades, with three levels of 8 points each.
- [x] Counterattacks aim for exposed territories: 10-20 / 20-30 / 30-45%. No lock on the capital.
- [x] Territories cut off from Port Haven stop adding troops and points.

### Arcade version (requested 2026-12-27)
- [x] The computer players are compared with those of well-known open source games.
- [x] The game is one file in `games/site_games/dominion/`, with a thumbnail and a manifest entry. The `dominion/` folder is gone.
- [x] Versus battles online for 2 to 4 players with `copper_net`, with computer troops on both sides. Campaigns are not affected.
- [x] Campaigns are saved with `copper_save` (ENG-003).

## Dependencies
- ENG-002
- ENG-003

## Implementation notes
- [The guide](../DOMINION.md) explains the rules, versus battles and the parts of the file.
- `Battle` has a seat for every person, on either side. The campaign uses one blue seat.
- Online, the host runs the battle and sends it out about 18 times a second. Guests check every message completely before using it, and the host checks every control. Only numbers are sent, never text.
- The computer players were compared with OpenRA (squads that decide to attack or flee) and Quake 3 (bots that weigh their own condition). Four ideas were tried in 28 to 48 battles each against the present computer players: finishing off weak targets, retreating when outnumbered, gathering before an attack, and fighters avoiding flak. None won more often (36 to 52%), so nothing was changed. No code was copied.

## Verification notes
- The computer played three whole campaigns by itself and won all of them, in 26 to 42 battles. The balance was changed slightly afterwards.
- In 15 simulated battles with a simple stand-in for the player, battles took 68 to 218 seconds and 13 were won.
- Every screen was clicked through automatically, including pausing, retreating, saving, loading and damaged save files.
- Second version: the computer won three whole campaigns with a simple stand-in for the player, in 19 to 26 battles. It won 54 of 70 battles, including 9 of 12 defences. Tank survival in simulated battles fell from about 80% to 53-70%, and bomber survival rose from 10% to over 60%.
- The new screens, guns, upgrades, switching, winning by holding every area, counterattacks and giving up were exercised automatically. A copy of the owner's save from the first version loaded correctly.
- Third version, step 1: in simulated battles planes did 27% of the capturing (21% before), and an army of only planes won 3 of 12 battles (0 before). Well-aimed shots from 420 pixels hit a repairing helicopter 34% of the time (96% before). A hurt tank got out of an enemy tank's sight in 21 of 35 set-up situations.
- After step 1: escorts closer than 100 pixels to their bomber fell from 45% to 7% of the time, and bombers lost from 53 to 39 of 108.
- Step 2: a simple stand-in for the player started two campaigns on each difficulty, cut off after about a minute of computing. On Easy it won one campaign and held 14 of 15 territories in the other, after 15 battles each. On Normal it held 9 and 11 after 14-15 battles, and on Hard 4 and 3 after 18-22. Heading straight for the capital on Normal worked once and stalled once. No Normal or Hard campaign was played to the end.
- Scouting, aces, promotions, turrets, cut-off land, the capital rule, volunteers, counterattack chances, saving and every screen were exercised automatically.
- Arcade version: played in Chrome with automatic mouse and keyboard input. A late campaign battle ran at 60 frames a second. Saving, continuing after a reload, picking troops, Tab, Space and P worked.
- Two and four Chrome windows played versus battles through a local relay at 96 to 100% speed, with about 18 updates a second. Taking over a troop, leaving, and the host leaving worked. A rematch with swapped sides was checked with three simulated players in one process. About 6,000 broken messages caused no crash.
- Not checked: two people on different networks, the deployed relay, other browsers, slow computers, and how it feels to play with a real mouse and keyboard.

## QA notes
- 2026-12-23: the owner liked the first version and its computer players, and requested the second version above.
- Added for balance, not requested: headquarters repair troops, enemy garrisons recover and grow as the player conquers, and counterattacks have a minimum size.
- 2026-12-26: the owner liked the second version, found it easy, and agreed the two steps of the third version.
- The owner set the counterattack chance to 30% and enemy growth to 1.5.
- 2026-12-26: the owner approved the feel of step 1, reported losing about 0, 5, 0 and 2 troops in normal early battles and many more when blitzing, and asked for step 2.
- Added for balance, not requested: up to 6 free volunteers join after a battle while the army is smaller than 14, because one bad defeat could otherwise ruin a campaign. An ace is worth 6 points.
- Saves from before step 2 load as Normal.
- 2026-12-27: the owner approved step 2 (Hard is tough but beatable, veterans are liked; Easy and Normal were not tested by the owner), and asked for the arcade version. The owner chose versus battles only, no commits, and allowed deleting the old saved campaign.
- 2026-12-27: the owner could not connect from `localhost` because no relay was running there, and saw the error on top of the battlefield name. Fixed: `localhost` falls back to the deployed relay, the texts no longer overlap, and A, D and clicking also change the battlefield. Checked with two Chrome windows through the deployed relay. The game ran at half speed there, because Chrome limited every page to 30 frames a second on a low battery.
_Awaiting owner QA of the arcade version: a campaign battle in the browser, and a versus battle with another person._
