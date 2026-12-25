"""The names of the openings in Azerbaijani. The book itself is lichess-org/chess-openings (Art/chess/*.tsv, CC0). SPOKEN: these families are recorded too."""
import re
SPOKEN = '''
Sicilian Defense|Siciliya müdafiəsi
Ruy Lopez|İspan partiyası
French Defense|Fransız müdafiəsi
Queen's Gambit Declined|İmtina edilmiş vəzir qambiti
Queen's Gambit Accepted|Qəbul edilmiş vəzir qambiti
Queen's Gambit|Vəzir qambiti
Italian Game|İtalyan partiyası
English Opening|İngilis başlanğıcı
King's Gambit Accepted|Qəbul edilmiş şah qambiti
King's Gambit Declined|İmtina edilmiş şah qambiti
King's Gambit|Şah qambiti
King's Indian Defense|Qədim hind müdafiəsi
Caro-Kann Defense|Karo-Kann müdafiəsi
Nimzo-Indian Defense|Nimtsoviç-hind müdafiəsi
Queen's Pawn Game|Vəzir piyadası başlanğıcı
Queen's Indian Defense|Yeni hind müdafiəsi
Semi-Slav Defense|Yarımslavyan müdafiəsi
Slav Defense|Slavyan müdafiəsi
Dutch Defense|Holland müdafiəsi
Benoni Defense|Benoni müdafiəsi
Grünfeld Defense|Qrünfeld müdafiəsi
Alekhine Defense|Alyoxin müdafiəsi
Indian Defense|Hind müdafiəsi
Scotch Game|Şotland partiyası
Petrov's Defense|Petrov müdafiəsi
Four Knights Game|Dörd at partiyası
Three Knights Opening|Üç at başlanğıcı
Zukertort Opening|Tsukertort başlanğıcı
Scandinavian Defense|Skandinaviya müdafiəsi
Philidor Defense|Filidor müdafiəsi
Réti Opening|Reti başlanğıcı
Nimzowitsch Defense|Nimtsoviç müdafiəsi
Bishop's Opening|Fil başlanğıcı
Vienna Game|Vyana partiyası
Vienna Gambit|Vyana qambiti
Modern Defense|Müasir müdafiə
King's Pawn Game|Şah piyadası başlanğıcı
Catalan Opening|Katalan başlanğıcı
Bird Opening|Berd başlanğıcı
Pirc Defense|Pirts müdafiəsi
Polish Opening|Polyak başlanğıcı
King's Indian Attack|Qədim hind hücumu
Tarrasch Defense|Tarraş müdafiəsi
Blackmar-Diemer Gambit|Blekmar-Dimer qambiti
Bogo-Indian Defense|Boqolyubov müdafiəsi
Grob Opening|Qrob başlanğıcı
Hungarian Opening|Macar başlanğıcı
Nimzo-Larsen Attack|Nimtsoviç-Larsen hücumu
Center Game|Mərkəz partiyası
Latvian Gambit|Latış qambiti
Ponziani Opening|Ponziani başlanğıcı
Old Indian Defense|Köhnə hind müdafiəsi
Trompowsky Attack|Trompovski hücumu
Benko Gambit|Volqa qambiti
Englund Gambit|Enqlund qambiti
London System|London sistemi
Owen Defense|Ouen müdafiəsi
Richter-Veresov Attack|Rixter-Veresov hücumu
Torre Attack|Torre hücumu
Danish Gambit|Danimarka qambiti
Colle System|Kolle sistemi
Elephant Gambit|Fil qambiti
Van Geet Opening|Van Git başlanğıcı
'''
FAMILY = dict(l.split('|') for l in SPOKEN.strip().split('\n'))
SOUND = list(FAMILY)
KINDS = {'Variation': 'variantı', 'Defense': 'müdafiəsi', 'Defence': 'müdafiəsi', 'Gambit': 'qambiti', 'Countergambit': 'əks-qambiti', 'Attack': 'hücumu', 'Opening': 'başlanğıcı', 'Game': 'partiyası', 'System': 'sistemi', 'Line': 'xətti', 'Formation': 'düzülüşü', 'Trap': 'tələsi', 'Sacrifice': 'qurbanı', 'Counterattack': 'əks-hücumu', 'Counter-Attack': 'əks-hücumu'}
FREE = {'variantı': 'variant', 'müdafiəsi': 'müdafiə', 'qambiti': 'qambit', 'əks-qambiti': 'əks-qambit', 'hücumu': 'hücum', 'başlanğıcı': 'başlanğıc', 'partiyası': 'partiya', 'sistemi': 'sistem', 'xətti': 'xətt', 'düzülüşü': 'düzülüş', 'tələsi': 'tələ', 'qurbanı': 'qurban', 'əks-hücumu': 'əks-hücum'}
LIKE = {'Classical': 'Klassik', 'Modern': 'Müasir', 'Closed': 'Qapalı', 'Open': 'Açıq', 'Normal': 'Adi', 'Symmetrical': 'Simmetrik', 'Main': 'Əsas', 'Old': 'Köhnə', 'New': 'Yeni', 'Traditional': 'Ənənəvi', 'Orthodox': 'Ortodoksal', 'Quiet': 'Sakit', 'Accelerated': 'Sürətli', 'Delayed': 'Gecikmiş', 'Hyperaccelerated': 'Çox sürətli', 'Semi-Classical': 'Yarımklassik', 'Reversed': 'Tərsinə'}
OF = {'Exchange': 'Dəyişmə', 'Advance': 'İrəliləmə', 'Fianchetto': 'Fianketto', 'Dragon': 'Əjdaha', 'Najdorf': 'Naydorf', 'Scheveningen': 'Sxeveningen', 'Sveshnikov': 'Sveşnikov', 'Steinitz': 'Steynits', 'Chigorin': 'Çiqorin', 'Marshall': 'Marşall', 'Berlin': 'Berlin', 'English': 'İngilis', 'Russian': 'Rus', 'Dutch': 'Holland', 'Hungarian': 'Macar', 'Italian': 'İtalyan', 'Spanish': 'İspan', 'French': 'Fransız', 'Scotch': 'Şotland', 'Sicilian': 'Siciliya', 'Indian': 'Hind', 'Rubinstein': 'Rubinşteyn', 'Tarrasch': 'Tarraş', 'Nimzowitsch': 'Nimtsoviç', 'Alekhine': 'Alyoxin', 'Capablanca': 'Kapablanka', 'Lasker': 'Lasker', 'Smyslov': 'Smıslov', 'Petrosian': 'Petrosyan', 'Botvinnik': 'Botvinnik', 'Bronstein': 'Bronşteyn', 'Keres': 'Keres', 'Tartakower': 'Tartakover', 'Two Knights': 'İki at', 'Four Knights': 'Dörd at', 'Three Knights': 'Üç at', "Four Pawns": 'Dörd piyada', "King's": 'Şah', "Queen's": 'Vəzir', "Bishop's": 'Fil', 'Knight': 'At', 'Moscow': 'Moskva', 'Vienna': 'Vyana', 'Winawer': 'Vinaver', 'Yugoslav': 'Yuqoslaviya', 'Mieses': 'Mizes', 'Reti': 'Reti', 'Réti': 'Reti', 'Philidor': 'Filidor', 'Morphy': 'Morfi', 'Evans': 'Evans', 'Anderssen': 'Andersen', 'Zukertort': 'Tsukertort', 'Milner-Barry': 'Milner-Barri', 'Flohr': 'Flor', 'Spassky': 'Spasski', 'Fischer': 'Fişer', 'Karpov': 'Karpov', 'Taimanov': 'Taymanov', 'Kan': 'Kan', 'Polish': 'Polyak', 'Benoni': 'Benoni', 'London': 'London'}
OF |= {'Knights': 'Atlar', 'Knight': 'At', 'Pawns': 'Piyadalar', 'Pawn': 'Piyada', 'Bishops': 'Fillər', 'Bishop': 'Fil', 'Queen': 'Vəzir', 'Rook': 'Top', 'King': 'Şah', 'Anglo-Indian': 'İngilis-hind', 'Anglo': 'İngilis', 'Semi-Slav': 'Yarımslavyan',
    'Wing': 'Cinah', 'Pterodactyl': 'Pterodaktil', 'Bogoljubow': 'Boqolyubov', 'Falkbeer': 'Falkber', 'Double': 'İkiqat', 'Deferred': 'Gecikmiş', 'Delayed': 'Gecikmiş', 'Czech': 'Çex', 'Lion': 'Şir', 'Central': 'Mərkəzi', 'Center': 'Mərkəz', 'Retreat': 'Geri çəkilmə',
    'Austrian': 'Avstriya', 'Rat': 'Siçovul', 'Portuguese': 'Portuqal', 'Poisoned': 'Zəhərli', 'Budapest': 'Budapeşt', 'Grob': 'Qrob', 'Grünfeld': 'Qrünfeld', 'Caro-Kann': 'Karo-Kann', 'Slav': 'Slavyan', 'Catalan': 'Katalan', 'Scandinavian': 'Skandinaviya',
    'Stonewall': 'Daş divar', 'Positional': 'Mövqe', 'Swiss': 'İsveçrə', 'Danish': 'Danimarka', 'Swedish': 'İsveç', 'American': 'Amerika', 'Norwegian': 'Norveç', 'Romanian': 'Rumıniya', 'Belgrade': 'Belqrad', 'Argentine': 'Argentina', 'Arctic': 'Arktika', 'Gambit': 'Qambit'}
INSIDE = re.compile(r"(?<![\w-])(" + '|'.join(sorted(map(re.escape, OF), key=len, reverse=True)) + r")(?![\w'])")
def part(s): # one name of a chain, without its commas
    if s in FAMILY: return FAMILY[s]
    if s == 'Main Line': return 'Əsas xətt'
    end = ''
    for a, b in ((' Accepted', 'qəbul edilmiş'), (' Declined', 'imtina edilmiş')):
        if s.endswith(a): s, end = s[:-len(a)], b
    if s in FAMILY: out = FAMILY[s]
    else:
        w = s.split(' '); kind = KINDS.get(w[-1]) if len(w) > 1 else None; head = ' '.join(w[:-1] if kind else w)
        head = re.sub(r'^with (.+)$', r'\1 ilə', INSIDE.sub(lambda m: OF[m[0]], head))
        free = False
        for a, b in LIKE.items():
            if head == a: head, free = b, True; break
            if head.startswith(a + ' '): head = b + head[len(a):]; break
        out = f'{head} {FREE[kind] if free else kind}' if kind else head
    return f'{out} ({end})' if end else out
def name(s): return ': '.join(', '.join(part(p.strip()) for p in q.split(',')) for q in s.split(':'))
def family(s): # which recorded name it goes by, or none
    f = s.split(':')[0].split(',')[0].strip()
    for a in (f, f.removesuffix(' Accepted'), f.removesuffix(' Declined')):
        if a in FAMILY: return SOUND.index(a)
    return -1
