"""What the robot says in the analysis of a game, and the book of openings, as the game reads them:
  python3 Tools/coach_lines.py     (needs python-chess)
Tools/chess/words.py, Tools/chess/openings.py, Art/chess/*.tsv -> Source/Wildworks/ChessWords.inl, ChessBook.inl. Its voice: Tools/coach_voice.py."""
import csv, sys
from pathlib import Path
import chess
ROOT = Path(__file__).resolve().parents[1]; SRC = ROOT / 'Source/Wildworks'; sys.path.insert(0, str(ROOT / 'Tools/chess'))
import openings, words
def rows():
    """(id, az, en, tr, what is said)"""
    out = [r.split('|') for r in words.ROWS.strip().split('\n')]; assert all(len(r) == 4 for r in out)
    ideas = {r[0]: r[1:] for r in (l.split('|') for l in words.IDEAS.strip().split('\n'))}
    out += [[f'open{i}', openings.FAMILY[f] + '.', f + '.', f + '.'] for i, f in enumerate(openings.SOUND)]
    out += [[f'idea{i}', *ideas[f]] for i, f in enumerate(openings.SOUND) if f in ideas]; assert set(ideas) <= set(openings.SOUND)
    assert len({r[0] for r in out}) == len(out)
    return [(*r, words.SAY.get(r[0], r[1])) for r in out]
def text(s): # every byte that is not plain is written out, so that no compiler can read it otherwise
    out = ''.join(chr(b) if 32 <= b < 127 and chr(b) not in '"\\?' else f'\\{b:03o}' for b in s.encode()); return f'"{out}"'
def main():
    all_ = rows()
    (SRC / 'ChessWords.inl').write_text('// Written by Tools/coach_lines.py. Do not edit. Its name, then Azerbaijani, English, Turkish.\n' + ''.join('{%s},\n' % ','.join(text(x) for x in r[:4]) for r in all_))
    book, seen = [], set()
    for f in 'abcde':
        for r in csv.DictReader(open(ROOT / f'Art/chess/{f}.tsv', encoding='utf-8'), delimiter='\t'):
            b = chess.Board(); m = ''
            for w in r['pgn'].split():
                if w[0].isdigit(): continue
                v = b.push_san(w); m += chr(48 + v.from_square) + chr(48 + v.to_square) # from '0' to 'o'; no pawn becomes a piece in any of them
                assert not v.promotion
            key = b.epd(); assert key not in seen; seen.add(key)
            book.append('{%s,%s,%s,%s,%d},\n' % (text(r['eco']), text(openings.name(r['name'])), text(r['name']), text(m), openings.family(r['name'])))
    (SRC / 'ChessBook.inl').write_text('// Written by Tools/coach_lines.py from lichess-org/chess-openings (CC0). Do not edit. Its number, its name in Azerbaijani and in English, the moves, the recorded name it goes by.\n' + ''.join(book))
    print(len(all_), 'sentences,', len(book), 'openings,', sum(len(r[4]) for r in all_), 'letters to be spoken')
if __name__ == '__main__': main()
