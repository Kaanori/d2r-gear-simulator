# D2R Gear Simulator

**English** · [Deutsch](README.de.md) · [Download ZIP](https://github.com/Kaanori/d2r-gear-simulator/archive/refs/heads/main.zip) · [Screenshot guide](#screenshot-guide)

Compare gear for **Diablo II: Resurrected** with your character, skills and combat stats in one window. Preview an item swap or search for a full loadout based on your priorities. Choose Vanilla or a locally installed mod such as [ReimaginedKaan5x](https://github.com/Kaanori/reimagined-kaan5x).

![Character screen with arrows pointing to Open save, build and target selection, equipment slots, skill levels and combat stats](docs/en/start.png)

The simulator reads tables and artwork from your installation. It runs offline after setup, leaves saves untouched and never launches the game. The download includes no game files or character saves.

## Quick start

1. [Download the latest ZIP](https://github.com/Kaanori/d2r-gear-simulator/archive/refs/heads/main.zip) and extract it.
2. Install Python 3.10 or later with virtual environment support. For optional save import, install Node.js with npm as well.
3. On Windows, run **start.bat** with the Python launcher `py` installed. On Linux, open a terminal in the extracted folder and run `sh start.sh`. The first run downloads dependencies.
4. Choose the Diablo II Resurrected folder containing `data`. Select **Vanilla** or a detected mod. For a custom location, select **Other mod folder …** and choose the folder containing `data/global/excel`.

English is the default. For German, run `start.bat --lang de` in Windows Command Prompt or `sh start.sh --lang de` on Linux. You can also set `D2R_LANG=de`.

## Choose a class and skill

Use the dropdown above the equipment slots to select **Amazon, Sorceress, Necromancer, Paladin, Barbarian, Druid, Assassin or Warlock**. For a Sorceress, select **Choose skill** in the build menu to leave the Nova presets. Pick a skill beside the class name, adjust **Weights** and click **Find best gear**.

![Select a class and skill, set weights, search for gear and compare skill levels](docs/en/classes.png)

Level 90 theory characters in this mode start with a primary skill and its prerequisites. Changing the skill reallocates those points. Importing a save uses its class, attributes and learned skills instead. **Theory mode** leaves the save comparison. Class changes reset weights and proposed gear.

### Damage, minions and dual wielding

In free skill mode, **Damage details and target** shows the equipped and preview estimates over ten seconds. Adjust enemy resistance, weapon and minion hit chance, and the number of active summons per type. Defaults are 50% resistance, 100% hit chance and the table maximum. Those defaults can overstate real damage. The search uses the same settings.

- **Summons** start in range. The model uses the local pet limits, skill levels, supported mastery and synergy formulas, attack animations and AI delays. It estimates basic attacks for skeletons, mages, clay, blood and fire golems, wolves, bears, ravens, Valkyrie and three Warlock demons. Enable **Include other learned summons** to count additional groups. The selected type has priority, then one learned type per remaining pet group. Mage damage averages direct projectiles. Poison over time, movement, pet deaths, special AI attacks, inherited equipment and aura stacking are outside the model.
- **Dual wielding** uses the weapon slot and **Shield / Off-hand**. Barbarians can combine eligible weapons, including versatile swords. Assassins can pair claws. Try Frenzy, Double Swing, Double Throw, Whirlwind or Dragon Claw. Check the damage ranges and DPS per hand. A search result using the same catalog item twice assumes two copies. Imported items cannot be duplicated. A Warlock may retain a grimoire alongside a two-handed weapon.
- **Timing** uses class cast breakpoints, weapon animation data when available, mana costs, cooldowns and specific attack sequences. Frenzy assumes full charges. Whirlwind uses sustained contact. Trap placement and shots, multi-hit attacks, collision counts and form changes are approximations. The group model assumes reachable targets. **Partial** marks known approximations or missing data. Skills labeled **Level** use skill levels and survival without a DPS estimate.
- **Search** checks class, level and base attributes, tries slot changes in two passes and can miss improvements that require several simultaneous changes. It assumes ammunition is available. The separate Nova presets and command-line planner retain their previous models.

![Dragon Claw with two claws and the damage details button](docs/en/dual.png)

Timing references include the [cast breakpoint tables](https://d2r.guide/) and [attack speed formulas](https://d2r-tools.com/ias/calculations). The [Raise Skeleton reference](https://theamazonbasin.com/wiki/index.php/Raise_Skeleton) describes the classic rules. Local Kaan5x tables change the skeleton damage, count and delay.

## Screenshot guide

The examples use a level 90 NovaOrb theory build with ReimaginedKaan5x. Click any screenshot to enlarge it.

### 1. Choose a character and target

In the [character overview](docs/en/start.png), choose **NovaOrb** or **NovaES**, then **Single target** or **Group (6)**. To use your own character, first select the matching game or mod. Click **Open save** and select a trusted local copy of a version 105 `.d2s` file. A local Node.js process reads base stats, skill points and equipment from the first weapon set.

### 2. Preview a new helm

Select the helm slot, type **Griffon's** in the search box and select **Griffon's Eye**. Each skill bar shows allocated points in color and gear bonuses in a lighter shade. The numbers show the current level followed by the preview.

![Search for a helm, select it, compare skill levels and DPS, then equip it in the simulator](docs/en/vergleich.png)

**Why does damage fall with a faster cast rate?** Removing Tal Rasha’s helm breaks the full set bonus. Nova drops from level 31 to 29. Cast rate rises from 105% to 130%, but each cast still takes eight frames. The model predicts a loss of 3,979.71 DPS.

Click **Equip in simulator** to accept the change for this session. To follow the next example, leave the helm in preview.

### 3. Give skills and stats a weight

Open **Weights → Stats and skills**. Set **Damage / s** to 1 and **Nova** to 500. The search now values one extra Nova level as highly as 500 extra DPS. With **Prioritize survival** enabled, the search favors builds that survive the ten-second fight.

![Set the Nova and DPS weights, prioritize survival and apply weights](docs/en/gewichtung.png)

### 4. Weigh weapon and gear bonuses

Open **Weapon and gear bonuses** and search for **lightning**. In the first row, enemy lightning resistance reduction drops from 30% equipped to 20% in the preview. At 40 points per percentage point, that costs 400 score points. Negative weights penalize a property. Click **Apply weights**.

![Filter lightning bonuses, compare Equipped and Preview, and set points per unit](docs/en/boni.png)

### 5. Find gear and compare the result

Click **Find best gear**. The search considers theoretical items even when you load a save. It uses a heuristic, so it can miss the best possible combination. The bottom line compares your starting gear with the suggestion.

![Find best gear, inspect the suggested loadout, compare results and reset](docs/en/ergebnis.png)

Here, DPS rises from **9,986 to 26,208.78** while **Life left** falls from **978.5 to 41.5**. To keep a larger safety margin, increase the weight for **Life left** and run the search again. **Reset** restores your starting gear in the simulator.

### 6. Drop locations and odds

Select an item, then click **Drop locations and odds** above **Equip in simulator** on the right. The top two lines show Magic Find (MF) from each item and active set bonuses. Enter MF from charms or other sources in **Extra MF**. It applies to both loadouts until you load another character. The **0 MF** column stays unchanged.

![Drop locations for Griffon's Eye with arrows marking the enemy, zero MF, equipped gear and preview odds](docs/en/drops.png)

In ReimaginedKaan5x the example armor adds 100% MF, the belt adds 40% and set bonuses add 125%. For **Griffon’s Eye** from Hell Baal, the estimated chance per kill rises from **0.0004195% to 0.00095643%**, a relative gain of about 128%. This helm swap leaves MF unchanged. Preview Harlequin Crest instead to see MF rise to 315%. One in 104,555 describes average odds over many attempts. No kill guarantees the drop.

For runewords, select a rune or the base in the dropdown. Base odds include all qualities and socket counts. Imported rare and magic items show base odds only. Search weights have no effect on drops.

Estimates cover repeat solo kills of 13 selected enemies on Normal, Nightmare and Hell. The model uses local treasure classes, a six-item cap, quality rolls and the relative rarity of eligible items. The [item generation guide](https://diablo2.diablowiki.net/Item_Generation_Tutorial) explains diminishing returns on MF. Estimates assume the unique is still available. Terror Zones, special quest or season conditions, extra players, custom mod scripts and changed enemy locations are outside the model. Other sources may exist.

## Compatibility and limits

| Area | Coverage |
| --- | --- |
| Vanilla | Catalog, interface and search tested with a local Steam installation on Linux. Uses Vanilla rules for masteries, synergies, Energy Shield, attributes and Warmth. |
| ReimaginedKaan5x | Also tested with a saved Sorceress, equipped items and socket contents. |
| Other mods | Loose tables in the usual folder structure can override base tables. Custom formulas, classes, recipes or file formats may be incompatible. |
| Game data | Supports static archives with `data/.build.config` and matching `.data` files, or loose tables in `data/global/excel`. Missing artwork uses a simplified display. Other archive formats and packed mods are unsupported. |
| Platforms | Tested on Linux. Windows launcher included. Windows and Battle.net installations remain unverified. |
| Builds | Gear and skill comparisons for all eight classes. NovaOrb and NovaES use their own combat model. |

The model simulates ten seconds at 25 frames per second against one or six enemies with 50% resistance. It assumes 80 incoming lightning damage per second and starting character resistances of −70. Frozen Orb hit counts are estimates.

Mercenaries, charms, weapon swaps, random skill bonuses, special affixes and triggered effects have limited coverage. You can weight auras and triggers for ranking. Theoretical items use the first listed table value. Automatic recipe chains in the command-line planner cover selected Kaan5x recipes only.

## Manual setup and tests

In your own Python environment, run the following commands. Skip the npm step if you do not need save import.

```sh
python -m pip install -r requirements.txt
npm ci --ignore-scripts
python figur.py
```

To skip the folder picker, substitute your own paths below. The command-line planner uses German diagnostics.

```sh
python figur.py --game "/path/Diablo II Resurrected"
python figur.py --game "/path/Diablo II Resurrected" --mod "/path/Mods/ReimaginedKaan5x"
python planner.py --game "/path/Diablo II Resurrected" --report
```

Run `python -m unittest -v`. Set `D2R_GAME` to your game folder for integration tests. Optionally set `D2R_MOD` to the mod folder and `D2R_COPY` to a matching save copy. Tests without the required local inputs are skipped.

This independent fan project uses PyQt6 and an optional [@d2runewizard/d2s](https://www.npmjs.com/package/@d2runewizard/d2s) reader with a local adjustment for item origin data.
