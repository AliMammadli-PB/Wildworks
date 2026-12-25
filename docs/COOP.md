# Two in one world

Two players, each with the whole game on their own PC. The host's save is the world; the guest's person and pack are kept in it too. Each side tells the
other what it has done (`FGXNews`), and the host sets the guest right five times a second (`FGXTruth`).

| File | What is there |
|---|---|
| `GenesisCoop.*` | the two worlds, joining, leaving, the test (`Tools/coop.ps1`) |
| `GenesisLobby.cpp` | the page "Play together", from the title screen and from Escape |
| `WWWire.*` | the line itself (TCP 7787) and the search in the home network (UDP 7788) |
| `WWLine.*`, `Server/line.py` | our switchboard: names, friends, codes, and a line for homes that cannot reach each other |
| `WWTalk.*` | the voice: open while T is held |

Something new in `UGenesisSave` that both must see goes into `FGXWorld`, `FGXNews::Between`, `FGXNews::Talk` and `UGenesisSession::Learn`, and the number
`GXSpeech` goes up. Two games with different numbers do not join.

## Known limits

- Two players. The chess board has the game of whoever sits at it.
- A new save format (3): a game from before co-op does not open a save written by this one. The save as it was stays beside it (`_v2`).
- Before a world is opened to a friend for the first time, a copy of its save is put aside (`_alone`).

## Trying it on two PCs

1. Both have the same build. The first: Escape, "Play with a friend / LAN", "Open to friends and LAN". If Windows asks, allow it.
2. The second: title screen, "Play together". At home the open world stands in the list; from afar the code is typed.
3. The first lets them in. Hold T to talk, Enter to write.
