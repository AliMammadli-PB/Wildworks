# Chess with the robot in the cellar

Files, all our own work:
- `Source/Wildworks/ChessBrain.h/.cpp`: the rules and the engine. Standard library only.
- `Source/Wildworks/ChessArm.h`: shoulders, elbows, wrists, where each square is. `ChessTable.h/.cpp`: the pieces and what the two hands do.
- `Source/Wildworks/GenesisChess.cpp`: the table in the game: models, sound, camera, pointer, panels, save.
- `Art/blender/robotchess.py`: every model (`Art/genesis/found/GX_Chess*.glb`). `Tools/chess_audio.py`: every sound (`Art/audio/real/chess_*.flac`).
- `Tools/chess`: `chess_test.cpp` (rules counted out, and a UCI front for matches), `arm_test.cpp`, `table_test.cpp`, `match.py`.

## How strong

A level is a number of positions looked at, not a time, so it is equally strong on every computer. Weak and medium also judge wrongly on purpose (fog) and now and
then do not look at the answer to their move (slip). All but weak know a few openings; the matches below were played without them.

| Level | Positions | Fog | Slip | Measured, outside the game | About |
|---|---|---|---|---|---|
| Weak | 300 | 1.3 pawns | 14 % | 33.8 % against Stockfish at 1320 (40 games); 1 % against our medium (100 games) | 1000 |
| Medium | 1500 | 0.6 pawns | 2 % | 57.5 % against Stockfish at 1500 (60 games): +53, -26 to +137 | 1550 |
| Strong | 60000, Caissa's | none | none | 53.3 % against Stockfish at 3190 (120 games: +38 =52 -30): +23, -23 to +71 | 3200 |
| Strong without Caissa | 1000000, our own | none | none | 49.2 % against Stockfish at 2800 (60 games: +16 =27 -17): -6, -72 to +60 | 2800 |

At the strong level the engine beside the game plays (`WWLesson::Master(true)`): one thread, so that it is equally strong everywhere, and it hears the whole game, so that it knows what has stood before. About a tenth of a second a move; the robot waits longer than that.
If it does not start or falls silent our own head plays on, and the screen says 2800 instead of 3200 (`ChessElo`, `HasMaster`). Until b20 strong was 14000 positions of our own: 59.0 % against Stockfish at 2300 (100 games), about 2300.
Other sizes of Caissa at the table, against 3190: 30000 -26 (-98 to +44, 40 games), 40000 -70 (-114 to -29, 120 games), 90000 +117 (+43 to +203, 40 games).
The file of b20 (SHA-256 as in ASSET_LICENSES.md) was started under Wine 9 from a folder with spaces in its name and answered. In b20 on Ali's PC it opened for the analysis on 2026-12-26: "Chess: the engine is open, 6 threads". At the table the diary must say "Chess: the engine is open, 1 threads, it plays for the robot".

Other sizes of our own head against Stockfish at 2300: 12000 positions -14 (-74 to +46, 100 games), 25000 +78 (+20 to +140, 100 games), 120000 +301 (+218 to +430, 80 games).
The size that the analysis uses, 1000000 positions, against Stockfish at 2800: -35 (-118 to +45, 40 games: +9 =18 -13), so about 2750 on the same scale. It is not a 4000 engine.
Caissa 2.0 with 400000 positions, as the analysis asks it now, measured 2026-12-26: against Stockfish 16 at 3190, the highest its `UCI_Elo` goes (150000 positions), +30 =9 -1 in 40 games: +319 (+225 to +478), so about 3500 on the same scale.
Against Stockfish 16 in full with 400000 positions too: +2 =29 -9 in 40 games: -61 (-118 to -8). 4000 was not measured and is not claimed.

The scale is Stockfish 16's own `UCI_Elo` (150000 positions a move, so that a busy computer does not change it). That is a scale among programs: it is an estimate
for people, and no measurement against them was made. Weak is the least certain: its two matches give about 1200 and about 750, and 1000 lies between.
Stockfish was only the measure. Nothing of it is in the game or in the code.

    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/chess_test.cpp Source/Wildworks/ChessBrain.cpp Source/Wildworks/ChessMaster.cpp -o /tmp/chess && /tmp/chess rules
    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/table_test.cpp Source/Wildworks/ChessTable.cpp Source/Wildworks/ChessBrain.cpp -o /tmp/table && /tmp/table
    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/arm_test.cpp -o /tmp/arm && /tmp/arm
    MASTER=<Caissa, built for this system> python Tools/chess/match.py /tmp/chess --me Level=2 --elo 3190 --games 120

## The table's frame

Centimetres. Nought is the table's middle on the floor, the player sits at -X, the robot at +X. In the big house it stands at (-340, 80, -450) with yaw 180.
A move is shown by one hand: what is taken goes first to the felt at the robot's right, then its own piece moves; castling moves both, a pawn that arrives is
changed as it is set down. The left hand strikes the clock. The clock does not end the game: it only counts.

## The flat board

When he sits down a flat board opens (`ChessFlat`), as on the sites where people play: drag or click, dots where a piece may go, the last move, letters in the corners, what was taken, the moves in a list.
The robot is seen beside it and does with its hands what is played there, 1.9 times as fast. A move made while its hand is still over the table waits in `Next1` until the hand is away.
The key of "Page" (or the button) shows the table itself, and one plays on that. The pieces are drawn by `Art/blender/chessmen2d.py`: `Icon_Chess*.png`.

## Saved

`UGenesisSave::Chess`: `2|on level black helped solid|seconds seconds|nine numbers|e2e4 e7e5 ...`. The nine are won, lost, drawn for each level. A game with a move taken back is not counted. The moves are in it only while the game goes on.

Each game that ends, by mate, draw or resigning, is also written as a file of its own, `Saved/Chess/robot-<day>-<time>.pgn` (`FGXChess::Record`, `FGame::Pgn`); so is one that a new game is begun over, with the result `*`. Lichess and other sites open it as it is.

A sixth number after `solid`: 1 if the robot's voice is muted in the analysis.

## The analysis

"Analiz et" after a game, or "Köhnə oyunları analiz et" before one (every `.pgn` in `Saved/Chess`, the newest first). `ChessCoach.*` thinks (no Unreal in it), `GenesisCoach.cpp` shows and speaks.
The Caissa engine thinks (`GenesisMaster.cpp` starts `Content/Genesis/Chess/caissa.exe`, `ChessMaster.*` talks to it): 400000 positions each, about fifteen seconds with four threads for a game of 47 moves.
It is a program of its own with no window, below the game's priority, 64 MB of memory for what it has seen, two cores left to the game and at most 6 threads (3 below 8 cores). It is asked on a thread of its own, is started when an analysis begins,
is ended when that is closed, and Windows ends it when the game is gone. If the file is missing, the processor has no AVX2, it does not start within ten seconds or says nothing for three, our own head thinks on: 1000000 positions (`Review`).
The diary says that it opened or did not, with the error's number, and how many positions a second it saw. It has no code for networks. `Tools/chess/caissa.sh` builds it. The robot at the table asks it too, at the strong level.
Its file is not signed: a virus scanner may block it. The score becomes a chance of winning as on Lichess; what a move loses of it makes its grade: from 5 points inexact, from 10 a mistake, from 20 a blunder.
Beside the board stands the bar, on it the badge of the move, a green arrow for the right move and a red one for the answer that punishes the bad one. The panel has the accuracy, the opening (3865 names), the course of the game, the moves.
"Robot izah etsin": the robot goes through the game by itself. "Özüm tapım": the board goes back and he looks for the better move. Any piece can be moved to try something out: that move is judged like one of the game (`Try`), and the robot says what it thinks of it and what the answer is.
Keys: left and right or the wheel, Home, End, Space for the round, Esc closes.

It speaks at every step: forward, back, a click on a move, a move of his own. For a mistake it says why, plays the punishment on the board, then plays the better line until it comes to rest and nothing it wins or loses is still open,
says what it brings and what the plan is (`Plan`: attack, passed pawn, open file, weak pawn, two bishops, trade when ahead, king in the ending and so on), and puts the board back. In the list of what is said a piece that begins with `#` is not spoken but shown:
`#b3` is the board after three moves of the better line, `#a3` after three moves of what follows the move that was played, `#b0` before the move, `#.` where he is (`Scene`). An opening is named with its idea.

The robot speaks only here. Its sentences are put together from 316 recorded pieces (`/Game/Genesis/Coach`), by `Tools/chess/words.py` through `Tools/coach_lines.py`, which writes `ChessWords.inl` and `ChessBook.inl`.
During the game Ali talks to himself instead (`ChessMood`, the `chess.` lines in `Tools/ali.json`): the same head judges his moves, and that has nothing to do with the robot's strength.

With Caissa, against Stockfish 16 at 400000 nodes, 9 games, 678 moves: the loss differs by 0.9 points on average, the best move is the same in 70 %. Of 43 mistakes it calls 38 mistakes and 4 inexact; of its own 43 Stockfish finds none good.
Our own head by itself, 9 games of players of 1320 to 2070, 764 moves: the loss differs by 1.8 points on average, the best move is the same in 59 %. Of 64 mistakes it calls 42 mistakes and 13 inexact; of its own 66 mistakes Stockfish finds 9 good.

    g++ -std=c++20 -O2 -ISource/Wildworks Tools/chess/coach_test.cpp Source/Wildworks/ChessCoach.cpp Source/Wildworks/ChessBrain.cpp Source/Wildworks/ChessMaster.cpp -o /tmp/coach && /tmp/coach game.pgn
    python Tools/chess/coach_match.py /tmp/coach 9 1000000
