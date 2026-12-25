"""How far the coach agrees with Stockfish about which moves were bad:  python3 Tools/chess/coach_match.py /tmp/coach [games] [positions for each move]
Plays games between two Stockfishes of human strength, lets the coach go through them, and asks the full Stockfish about every move. Needs python-chess and stockfish."""
import math, os, random, subprocess, sys, tempfile
import chess, chess.engine, chess.pgn
from concurrent.futures import ThreadPoolExecutor
def win(cp): return 50 + 50 * (2 / (1 + math.exp(-.00368208 * max(-1000, min(1000, cp)))) - 1)
def one(no):
    rnd = random.Random(no); b = chess.Board(); game = chess.pgn.Game(); game.headers['White'] = 'Player'; game.headers['Black'] = 'Robot'; node = game
    with chess.engine.SimpleEngine.popen_uci('stockfish') as e:
        elo = 1320 + 150 * (no % 6); e.configure({'UCI_LimitStrength': True, 'UCI_Elo': elo})
        while not b.is_game_over(claim_draw=True) and b.ply() < 120:
            m = rnd.choice(list(b.legal_moves)) if rnd.random() < .04 else e.play(b, chess.engine.Limit(nodes=20000)).move
            b.push(m); node = node.add_variation(m)
    game.headers['Result'] = b.result(claim_draw=True)
    f = f'{tempfile.gettempdir()}/coach{no}.pgn'; open(f, 'w').write(str(game) + '\n')
    mine = [l.split() for l in subprocess.run([sys.argv[1], f, NODES, '0', '-t'], capture_output=True, text=True).stdout.splitlines()]; assert len(mine) == b.ply()
    out = []; b = chess.Board()
    with chess.engine.SimpleEngine.popen_uci('stockfish') as e:
        ask = lambda: e.analyse(b, chess.engine.Limit(nodes=400000)) if not b.is_game_over() else None
        was = ask()
        for r in mine:
            me = b.turn; before = win(was['score'].pov(me).score(mate_score=10000)); best = was['pv'][0].uci(); b.push_uci(r[1]); now = ask()
            after = win(now['score'].pov(me).score(mate_score=10000)) if now else (100 if b.is_checkmate() else 50)
            out.append((0 if best == r[1] else max(0, before - after), float(r[4]), r[2] == best, r[5], r[6], f'{no}:{r[0]}')); was = now
    return out
NODES = sys.argv[3] if len(sys.argv) > 3 else '250000'
with ThreadPoolExecutor(max(1, (os.cpu_count() or 2) - 1)) as pool: rows = [x for g in pool.map(one, range(int(sys.argv[2]) if len(sys.argv) > 2 else 8)) for x in g]
bad = [r for r in rows if r[0] >= 10]; told = [r for r in rows if r[1] >= 10]
print(len(rows), 'moves; the same best move', round(100 * sum(r[2] for r in rows) / len(rows)), '%; loss differs by', round(sum(abs(r[0] - r[1]) for r in rows) / len(rows), 2), 'points on average')
print('Stockfish finds', len(bad), 'errors, the coach calls', sum(r[1] >= 10 for r in bad), 'of them errors and', sum(5 <= r[1] < 10 for r in bad), 'inexact; of its own', len(told), 'errors Stockfish finds', sum(r[0] < 5 for r in told), 'good')
from collections import Counter
print(Counter(r[3] for r in rows)); print(Counter(r[4] for r in rows if r[4] != '-'))
print([r[5] + f' {r[0]:.0f}/{r[1]:.0f}' for r in rows if abs(r[0] - r[1]) > 15][:30])
