"""Matches the robot's engine against Stockfish held to a known strength, or against itself, and works out how strong it is.

  python Tools/chess/match.py /tmp/chess --me Level=2 --elo 2300 --games 200
  python Tools/chess/match.py /tmp/chess --me Level=0 --other Level=1 --games 200

Needs python-chess, and Stockfish on the computer for the first form. Stockfish only measures: it is not part of the game and nothing of it is in the game's code.
Every opening is played twice, once with each colour. Openings are a few moves at random that leave the position level.
"""
import argparse, math, random
from concurrent.futures import ThreadPoolExecutor
import chess, chess.engine

def openings(n, sf, seed):
    out, luck = [], random.Random(seed)
    with chess.engine.SimpleEngine.popen_uci(sf) as judge:
        while len(out) < n:
            b = chess.Board()
            for _ in range(8):
                b.push(luck.choice(list(b.legal_moves)))
                if b.is_game_over(): break
            if b.is_game_over(): continue
            v = judge.analyse(b, chess.engine.Limit(depth=10))["score"].white().score(mate_score=9999)
            if abs(v) <= 60: out.append([m.uci() for m in b.move_stack])
    return out

def options(words): return {k: (v == "true" if v in ("true", "false") else int(v)) for k, v in (w.split("=") for w in words)}

def play(job):
    me, other, limit, moves, white, mine1 = job
    a, b = (chess.engine.SimpleEngine.popen_uci(e[0], timeout=60) for e in (me, other))
    try:
        for e, o in ((a, me[1]), (b, other[1])): e.configure(o)
        board = chess.Board()
        for m in moves: board.push_uci(m)
        while not board.is_game_over(claim_draw=True) and len(board.move_stack) < 400:
            mine = (board.turn == chess.WHITE) == white
            r = (a if mine else b).play(board, chess.engine.Limit(nodes=mine1) if mine else chess.engine.Limit(nodes=1) if limit is None else chess.engine.Limit(nodes=limit))
            board.push(r.move)
        res = board.result(claim_draw=True)
        return .5 if res in ("1/2-1/2", "*") else float((res == "1-0") == white)
    finally:
        a.quit(); b.quit()

def main():
    p = argparse.ArgumentParser()
    p.add_argument("engine"); p.add_argument("--me", nargs="*", default=[]); p.add_argument("--other", nargs="*"); p.add_argument("--engine2")
    p.add_argument("--nodes", type=int, help="the engine is another program (Caissa): positions it may look at"); p.add_argument("--elo", type=int, default=2300, help="0: Stockfish in full"); p.add_argument("--games", type=int, default=100); p.add_argument("--look", type=int, default=150000, help="positions Stockfish may look at, so that a busy computer does not change its strength")
    p.add_argument("--stockfish", default="/usr/games/stockfish"); p.add_argument("--workers", type=int, default=4); p.add_argument("--seed", type=int, default=1)
    a = p.parse_args()
    me = (a.engine, options(a.me) | ({} if a.nodes else {"Book": False}))
    if a.other is None: other, limit = (a.stockfish, ({"UCI_LimitStrength": True, "UCI_Elo": a.elo} if a.elo else {}) | {"Hash": 16, "Threads": 1}), a.look
    else: other, limit = (a.engine2 or a.engine, options(a.other) | {"Book": False}), None
    jobs = [(me, other, limit, o, w, a.nodes or 1) for o in openings(a.games // 2, a.stockfish, a.seed) for w in (True, False)]
    with ThreadPoolExecutor(a.workers) as pool: got = list(pool.map(play, jobs))
    n, s = len(got), sum(got)
    share = min(max(s / n, .5 / n), 1 - .5 / n)
    err = 1.96 * math.sqrt(sum((g - s / n) ** 2 for g in got) / n / n)
    elo = lambda x: -400 * math.log10(1 / min(max(x, .001), .999) - 1)
    print(f"{' '.join(a.me)}{a.nodes or ''} against {'Stockfish ' + str(a.elo or 'in full') if a.other is None else ' '.join(a.other)}: +{got.count(1.)} ={got.count(.5)} -{got.count(0.)}, {100 * s / n:.1f}%, "
          f"difference {elo(share):+.0f} ({elo(share - err):+.0f} to {elo(share + err):+.0f})", flush=True)

if __name__ == "__main__": main()
