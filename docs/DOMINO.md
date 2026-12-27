# Domino in the cellar: "101" and "Telefon" (to 365)

Two games of the Azerbaijani tea houses, one against one, 28 tiles. Code: `DominoGame.*` (rules, layout, the robot's head), `DominoTable.*` (tiles and hands in motion), `GenesisDomino.cpp` (engine, screen, save). Models: `Art/blender/dominoset.py`. Sounds: `Tools/domino_audio.py`.

## Both
Seven tiles each, 14 face down in the market. The first hand of a match is opened by a tile, not by a player's choice; every later hand by the winner of the one before (after a tie: by whoever laid last). Whoever cannot lay a tile draws until one fits. A hand ends when one side has no tiles left, or when nobody can go on: "baliq", a fish; then the lower hand wins.

## 101
- Opens: the lowest double from 1-1 to 6-6, then 0-0; if nobody has a double, the lightest tile.
- The last two tiles of the market are never drawn.
- The winner of a hand writes the pips left in the other's hand. 0-0 alone counts 10.
- The first entry of a side must be at least 13, otherwise nothing is written.
- A fish with equal hands: the pips wait for the winner of the next hand. They count towards his first 13; if it is still under 13 nothing is written and they are gone. The sources give them to the next winner, but none says either of these two things; about 7 hands in 1000 tie.
- 101 points win.

## Telefon
- Opens: 2-3; if nobody has it, the lowest double.
- The first double, once both its long sides are covered, is the telephone: from it one plays four ways.
- After each tile the open ends are added up (an open double counts whole). A multiple of 5 is written at once. Exactly 35 wins the match at once.
- The winner of a hand adds the other's pips, rounded up to 5. From 300 points on he does not.
- The hand is played out; then whoever has 365 or more, and more than the other, wins.

## Where the rules come from
https://www.domino101.az/ , https://gamebox.az/en/games/domino-101 , https://github.com/Kmammadov94/domino-az-multiplayer , https://github.com/FaridBairamli/domino-cayxana , https://github.com/morbiyus/WEBSITE-001/pull/8 , https://play.google.com/store/apps/details?id=com.abismash.domino&hl=ru , https://playhub-games.com/blog/ru/domino-365-rules-strategy (read 2026-12-25/26). Only the rules were taken, no code and no pictures.

They do not agree everywhere; tables differ from town to town. Taken was what most of them say: 0-0 alone 10 (one says 25), rounding up (one: down), a fish brings the loser's pips (one: the difference), one tile drawn at a time. All of these are constants or single lines at the head of `DominoGame.h` and in `FMatch::Settle`.

## The robot
Weak: three moves in ten at random, otherwise by rough rules with a lot of chance. Medium: the rules with little chance. Strong: deals the tiles it cannot see anew up to 400 times and plays those hands out. It never looks at the player's tiles or into the market. Measured without the engine (`Tools/domino/domino_test.cpp`): medium beat weak in 745 of 1000 matches of 101 and 807 of 1000 of Telefon, strong beat medium in 85 and 86 of 100.

## Tests
`Tools/domino/domino_test.cpp` (rules, layout, strength) and `Tools/domino/table_test.cpp` (tiles never lost, hands always in reach). How to compile them is said at their heads; neither needs the engine.

## A test that nobody watches

`Tools/walks/domino.txt` has the command line in its head. `-gxshow=domino` puts up a big house in a new game and stands the player in its cellar before the table (nothing is saved from then on). `-gxdominoplays` plays his tiles, by what the screen offers him, and goes on to the next hand; the order `match 1500` of `-gxhandfile` waits until the match is won. In the diary each match has a line at its beginning and one at its end ("DOMINO"): game, robot, points, hands, seconds at the table. The first two switches and the orders are not in the Shipping build, the diary is.
