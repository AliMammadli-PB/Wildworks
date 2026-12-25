# Chess with the robot in the cellar

Files, all our own work:
- `Source/Wildworks/ChessBrain.h/.cpp`: the rules and the engine. Standard library only.
- `Source/Wildworks/ChessArm.h`: shoulders, elbows, wrists, where each square is. `ChessTable.h/.cpp`: the pieces and what the two hands do.
- `Source/Wildworks/GenesisChess.cpp`: the table in the game: models, sound, camera, pointer, panels, save.
- `Art/blender/robotchess.py`: every model (`Art/genesis/found/GX_Chess*.glb`). `Tools/chess_audio.py`: every sound (`Art/audio/real/chess_*.flac`).
- `Tools/chess`: `chess_test.cpp` (rules counted out, and a UCI front for matches), `arm_test.cpp`, `table_test.cpp`, `match.py`.

## How strong

A level is a number of positions looked at, not a time, so it is equally strong on every computer. Weak and medium also judge wrongly on purpose (fog) and now and
then do not look at the answer to their move (slip). Medium and strong know a few openings; the matches below were played without them.

| Level | Positions | Fog | Slip | Measured, outside the game | About |
|---|---|---|---|---|---|
| Weak | 300 | 1.3 pawns | 14 % | 33.8 % against Stockfish at 1320 (40 games); 1 % against our medium (100 games) | 1000 |
| Medium | 1500 | 0.6 pawns | 2 % | 57.5 % against Stockfish at 1500 (60 games): +53, -26 to +137 | 1550 |
| Strong | 14000 | none | none | 14000 lies between the two below; its own match is still being played | 2300 |

Other sizes against Stockfish at 2300: 12000 positions -14 (-74 to +46, 100 games), 25000 +78 (+20 to +140, 100 games), 120000 +301 (+218 to +430, 80 games).

The scale is Stockfish 16's own `UCI_Elo` (150000 positions a move, so that a busy computer does not change it). That is a scale among programs: it is an estimate
for people, and no measurement against them was made. Weak is the least certain: its two matches give about 1200 and about 750, and 1000 lies between.
Stockfish was only the measure. Nothing of it is in the game or in the code.

    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/chess_test.cpp Source/Wildworks/ChessBrain.cpp -o /tmp/chess && /tmp/chess rules
    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/table_test.cpp Source/Wildworks/ChessTable.cpp Source/Wildworks/ChessBrain.cpp -o /tmp/table && /tmp/table
    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/arm_test.cpp -o /tmp/arm && /tmp/arm
    python Tools/chess/match.py /tmp/chess --me Level=2 --elo 2300 --games 100

## The table's frame

Centimetres. Nought is the table's middle on the floor, the player sits at -X, the robot at +X. In the big house it stands at (-340, 80, -450) with yaw 180.
A move is shown by one hand: what is taken goes first to the felt at the robot's right, then its own piece moves; castling moves both, a pawn that arrives is
changed as it is set down. The left hand strikes the clock. The clock does not end the game: it only counts.

## Saved

`UGenesisSave::Chess`: `2|on level black helped|seconds seconds|nine numbers|e2e4 e7e5 ...`. The nine are won, lost, drawn for each level. A game with a move taken back is not counted.
