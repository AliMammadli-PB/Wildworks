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

## The way into a game

1. A friend request, sent by name and accepted, only makes two players friends. It starts nothing.
2. The host opens a room, on the title screen or in a world, and invites a friend from the list, or gives the code or the LAN address.
3. Whoever accepts, or joins by code, comes into the room and waits. One from the list of friends does not knock, anybody else is let in by the host.
4. Only the host starts the game: the last one, another saved one or a new one. Their world loads, goes over the line, and then the guest's loads. Each sees how far the other is.

What happens on the way is in the diary (`Saved/Logs/Wildworks-*.txt`, lines "co-op" and "switchboard"), without names and addresses.

## Known limits

- An invitation nobody answers lapses after three minutes, and the host is not told of that.
- A room is closed when the host leaves a world for the title screen.

- Two players. The chess board and the domino table show the game of whoever sat at them last, on both sides; the robot moves only where somebody sits. The two cannot play each other there.
- A new save format (3): a game from before co-op does not open a save written by this one. The save as it was stays beside it (`_v2`).
- Before a world is opened to a friend for the first time, a copy of its save is put aside (`_alone`).

## Trying it on two PCs

1. Both have the same build. The first: title screen, "Play together", "Open a room". If Windows asks, allow it.
2. The second: title screen, "Play together". At home the open world stands in the list; from afar the code is typed.
3. The first lets them in and presses "Start the game". Hold T to talk, Enter to write.
