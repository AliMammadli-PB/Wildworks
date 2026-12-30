#!/usr/bin/env python3
"""Two, three and four games meet over the real Server/line.py, each a program of its own made of the game's own co-op code (build.py).
   python3 Tools/two/build.py /tmp/two && python3 Tools/two/two.py /tmp/two [part of a test's name]
Every test has a network, a server and a book of its own (Linux, as root: unshare)."""
import concurrent.futures, ctypes, fcntl, json, os, queue, signal, socket, struct, subprocess, sys, tempfile, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 18790
IDLE, CALLING, ASKING, LOADING, IN = range(5)


class Bad(Exception): pass


class Game:
    def __init__(self, folder, key, *more, line=True):
        self.key, self.said, self.states, self.log = key, [], queue.Queue(), []
        self.args = [os.path.join(folder, "two"), "-key=" + key * 32, f"-gxline=ws://127.0.0.1:{PORT}/game/line" if line else "-gxline=ws://127.0.0.1:1/x", *more]
        self.p = subprocess.Popen(self.args, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        threading.Thread(target=self.read, daemon=True).start()

    def read(self):
        for raw in self.p.stdout:
            kind, _, rest = raw.decode("utf-8", "replace").rstrip("\n").partition(" ")
            if kind == "state": self.states.put(json.loads(rest.partition(" ")[2])); continue
            self.said.append((kind, rest.partition(" ")[2])); self.log.append(raw.decode("utf-8", "replace").rstrip("\n"))

    def do(self, *words):
        for w in words: self.p.stdin.write((w + "\n").encode())
        self.p.stdin.flush()
        return self

    @property
    def now(self):
        while not self.states.empty(): self.states.get()
        self.do("state")
        try: return self.states.get(timeout=60)
        except queue.Empty: raise Bad(f"{self.key} does not answer (it ended with {self.p.poll()})")

    def until(self, what, how, wait=8):
        end = time.time() + wait
        while True:
            s = self.now
            if how(s): return s
            if time.time() > end: raise Bad(f"{self.key}: not {what} after {wait} s: " + json.dumps(s, ensure_ascii=False) + "\n      " + "\n      ".join(self.log[-14:]))
            time.sleep(.05)

    def heard(self, kind, text="", wait=6):
        end = time.time() + wait
        while not any(k == kind and text in t for k, t in list(self.said)):
            if time.time() > end: raise Bad(f"{self.key}: never told {kind} '{text}'\n      " + "\n      ".join(self.log[-14:]))
            time.sleep(.03)

    def fresh(self): self.said.clear(); return self
    def kill(self): self.p.kill(); self.p.wait()


class Test:
    def __init__(self, folder):
        self.folder, self.games, self.notes = folder, [], []
        self.book = os.path.join(tempfile.mkdtemp(), "line.db"); self.serve()

    def serve(self):
        self.server = subprocess.Popen([sys.executable, os.path.join(HERE, "..", "..", "Server", "line.py"), str(PORT), self.book], stderr=subprocess.PIPE)
        for _ in range(100):
            try: socket.create_connection(("127.0.0.1", PORT), 1).close(); return
            except OSError: time.sleep(.05)

    def game(self, key, name=None, *more, **kw):
        g = Game(self.folder, key, *more, **kw); self.games.append(g)
        if name: g.do("name " + name); g.until("on the line", lambda s: s["up"] and s["name"] == name)
        return g

    def ok(self, good, what):
        self.notes.append(("ok  " if good else "FAIL") + " " + what)

    def friends(self, a, b, an, bn):
        a.do("ask " + bn); b.until("asked", lambda s: an in s["asked"]); b.do("yes " + an)
        a.until("friends", lambda s: bn in s["friends"]); b.until("friends", lambda s: an in s["friends"])

    def pair(self, *more):
        a, b = self.game("a", "Ali-4821", *more), self.game("b", "Orxan-1177", *more)
        self.friends(a, b, "Ali-4821", "Orxan-1177")
        return a, b

    def lobby(self, a, b, an="Ali-4821", bn="Orxan-1177"):
        a.do("lobby 1", "invite " + bn); b.until("called", lambda s: an in s["calls"]); b.do("enter " + an)
        a.until("in the room", lambda s: s["room"]); b.until("in the room", lambda s: s["room"] and s["lobby"])

    def world(self, a, b, wait=20):
        """From the lobby into a new world."""
        a.do("start 0"); a.until("together", lambda s: s["two"], wait); b.until("together", lambda s: s["two"], wait)


# ---- what is tried
def friendship(t):
    a, b = t.game("a", "Ali-4821"), t.game("b", "Orxan-1177")
    a.do("ask Orxan-1177"); b.heard("toast", "Ali#4821 wants to be friends"); b.until("asked", lambda s: s["asked"] == ["Ali-4821"]); t.ok(True, "a request arrives, with a word on the screen")
    b.do("no Ali-4821"); b.until("answered", lambda s: not s["asked"]); t.ok(not a.now["friends"], "refused: nobody is a friend")
    a.do("ask Orxan-1177"); b.until("asked", lambda s: s["asked"]); b.do("yes Ali-4821"); a.heard("toast", "Orxan#1177 is your friend now"); t.ok(True, "accepted: the one who asked hears of it")
    s = b.until("friends", lambda s: s["friends"].get("Ali-4821", "").startswith("on")); t.ok(True, "both see each other in the game")
    a.do("ask Nobody-0001"); a.until("told", lambda s: s["said"] == "Nobody has that name"); t.ok(True, "a name nobody has is said so")
    c = t.game("c"); c.do("name Ali-4821"); s = c.until("named", lambda s: s["name"]); t.ok(s["name"].startswith("Ali-") and s["name"] != "Ali-4821", f"a taken number gets another one by itself ({s['name']})")
    b.kill(); a.until("gone", lambda s: s["friends"]["Orxan-1177"].startswith("off")); t.ok(True, "whoever leaves the game is shown as away")
    b = t.game("b", "Orxan-1177"); a.until("back", lambda s: s["friends"]["Orxan-1177"].startswith("on")); t.ok(b.now["friends"].get("Ali-4821", "").startswith("on"), "and is still a friend when they come back")
    a.do("end Orxan-1177"); b.until("ended", lambda s: not s["friends"]); t.ok(True, "a friendship ended is ended for both")


def invitation(t):
    a, b = t.pair()
    t.lobby(a, b); s = a.now
    t.ok(s["who"] == ["Ali#4821", "Orxan#1177"] and b.until("told", lambda s: len(s["who"]) == 2)["who"] == s["who"], "the invited one is in the lobby, both see the same two names")
    b.do("leave"); a.until("alone", lambda s: not s["room"] and s["stage"] == IDLE); t.ok(b.now["role"] == 0, "the guest leaves the lobby, the host's stays open")
    a.do("invite Orxan-1177"); b.until("called again", lambda s: s["calls"]); b.fresh(); b.do("nay Ali-4821"); a.heard("toast", "Orxan#1177 cannot come just now"); t.ok(True, "a refused invitation is told to the host")
    t.lobby(a, b); t.ok(True, "and the next one works"); a.do("answer 0"); b.until("sent away", lambda s: s["role"] == 0); t.ok("said no" in b.now["says"], "the host sends the guest away: " + b.now["says"])
    t.lobby(a, b); a.do("leave"); b.until("closed", lambda s: s["role"] == 0); t.ok(True, "the host closes the lobby, the guest hears it: " + b.now["says"])
    b.do("lobby 1", "invite Ali-4821"); a.until("called", lambda s: s["calls"]); a.do("enter Orxan-1177"); b.until("in", lambda s: s["room"]); t.ok(True, "the other way round it works as well")


def crossed(t):
    a, b = t.pair()
    a.do("lobby 1", "invite Orxan-1177"); b.do("lobby 1", "invite Ali-4821")
    a.until("called", lambda s: s["calls"]); b.until("called", lambda s: s["calls"])
    a.do("enter Orxan-1177"); b.until("in", lambda s: s["room"], 10); a.until("in", lambda s: s["room"]); t.ok(True, "both have invited each other: one goes over to the other")
    t.world(b, a); t.ok(True, "and the world begins")


def world(t):
    a, b = t.pair(); a.do("stall 1", "picture 1"); b.do("stall 1.5", "picture 1.5")
    t.lobby(a, b); t.world(a, b)
    t.ok(b.now["guest"] == 1 and "A boat broke up" in " ".join(x for k, x in a.said if k == "toast"), "the host starts, both load, both are in one world")
    a.do("build", "put 0 30"); b.until("the chest", lambda s: s["units"] == 1 and s["things"] == 30); t.ok(True, "what the host builds and puts in stands at the guest's")
    b.do("take 0"); a.until("empty", lambda s: s["things"] == 0); t.ok(b.now["bag"].get("Wood") == 30, "the guest takes it out, the host's chest is empty")
    b.do("build", "fell 3", "mark Fire"); a.until("news", lambda s: s["units"] == 2 and s["cut"] == 1 and s["marks"] == 1); t.ok(True, "what the guest builds, fells and reaches is in the host's world")
    a.do("put 0 5"); b.until("5", lambda s: s["things"] == 5); a.do("take 0"); b.do("take 0"); time.sleep(1); x, y = a.now, b.now
    t.ok(x["bag"].get("Wood", 0) + y["bag"].get("Wood", 0) == 35 and x["things"] == y["things"] == 0, "both take the last of it at the same moment: it is there once, not twice")
    a.do("walk 700"); b.until("seen", lambda s: s["they"] == [700, 1400] and s["theyat"] < .5); t.ok(True, "each sees where the other stands")
    d = abs(a.now["time"] - b.now["time"]); t.ok(d < .6, f"the clocks of the two worlds are {d:.2f} s apart")
    a.fresh(); b.do("line salam, necəsən"); a.heard("toast", "Orxan#1177: salam, necəsən"); t.ok(True, "a line of text arrives with its letters")
    a.fresh(); b.do("talk 1"); a.heard("voice", "whole"); time.sleep(.5); b.do("talk 0"); t.ok(not any(x == "BROKEN" for k, x in a.said if k == "voice"), "a voice arrives whole")
    a.do("agree 1"); time.sleep(.4); t.ok(not any(k == "picked" for k, _ in a.said + b.said), "a choice for good is not made by one alone"); b.do("agree 1"); a.heard("picked"); b.heard("picked"); t.ok(True, "and is made when both picked it")
    b.do("night"); time.sleep(.3); a.do("night"); a.heard("night"); b.until("morning", lambda s: abs(s["time"] - a.now["time"]) < 2); t.ok(True, "both lie down and the night passes for both")


def menus(t):
    a, b = t.pair(); b.do("stall 1.5", "picture 1.5"); t.lobby(a, b)
    a.do("start 0"); a.until("handed over", lambda s: s["stage"] == LOADING, 12); a.do("menu 1"); t.ok(a.now["paused"] == 1, "alone in it for now, the host's menu holds the world")
    b.until("together", lambda s: s["two"], 12); a.until("together", lambda s: s["two"]); time.sleep(.5)
    x, y = a.now, b.now; time.sleep(2); x2, y2 = a.now, b.now
    t.ok(not x2["paused"] and x2["time"] - x["time"] > 1.5 and y2["time"] - y["time"] > 1.5, f"the friend has come while the host's menu was up: the world goes on (host {x2['time'] - x['time']:.1f} s of 2, guest {y2['time'] - y['time']:.1f})")
    a.do("menu 0", "menu 1"); time.sleep(.3); t.ok(not a.now["paused"], "a menu holds nothing while two are in it"); b.do("menu 1"); time.sleep(.2); t.ok(not b.now["paused"], "nor the guest's")
    a.do("break 1"); b.until("held", lambda s: s["paused"]); t.ok(a.now["paused"] == 1, "a break holds both"); b.do("break 0"); a.until("on", lambda s: not s["paused"]); t.ok(not b.now["paused"], "and either of the two ends it")
    b.do("menu 0", "title"); a.until("alone", lambda s: not s["two"]); time.sleep(.3); t.ok(a.now["paused"] == 1, "the friend goes while the host's menu is up: it holds the world again"); a.do("menu 0"); t.ok(not a.now["paused"], "until it is closed")
    b.until("title", lambda s: s["title"] == 1); b.do("enter Ali-4821"); b.until("back", lambda s: s["two"], 15); a.do("break 1"); b.until("held", lambda s: s["paused"]); b.kill(); a.until("free", lambda s: not s["two"] and not s["paused"], 10); t.ok(True, "whoever is thrown out during a break leaves no world standing still")


def comes_back(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b)
    a.do("build", "put 0 12"); b.until("it", lambda s: s["things"] == 12); b.do("take 0", "walk 55"); a.until("taken", lambda s: s["things"] == 0); b.do("title"); a.until("alone", lambda s: not s["two"]); b.until("title", lambda s: s["title"] == 1)
    a.heard("toast", "has left"); t.ok(a.now["role"] == 1 and not b.now["back"], "the guest goes to the title: the host plays on, his door stays open")
    a.do("build"); b.do("enter Ali-4821"); s = b.until("back", lambda s: s["two"], 15); t.ok(s["units"] == 2 and s["bag"] == {"Wood": 12}, "the guest comes straight into the running world, with what they carried"); t.ok(a.now["guests"] == 1, "and is still one person in the save")
    b.kill(); a.until("alone", lambda s: not s["two"], 10); t.ok(True, "the guest's game crashes: the host is told at once")
    b = t.game("b", "Orxan-1177"); b.do("enter Ali-4821"); s = b.until("back", lambda s: s["two"], 15); t.ok(s["bag"] == {"Wood": 12}, "a new start of the game, and back in it with the same things")
    a.kill(); s = b.until("title", lambda s: s["title"] == 1 and s["role"] == 0, 12); t.ok(s["back"] == "Ali-4821" and "The line broke" in s["says"], "the host's game crashes: the guest is on the title with a way back offered: " + s["says"])


def cable(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b)
    b.do("cable 0"); time.sleep(8); b.do("cable 1"); time.sleep(1.5); s = b.now; t.ok(s["two"] and a.now["two"] and s["theyat"] < 1, "eight seconds without a network: they are still together")
    b.do("cable 0"); s = b.until("title", lambda s: s["title"] == 1, 32); a.until("alone", lambda s: not s["two"], 10); t.ok(s["back"] == "Ali-4821", "a longer one: both are told, neither world stands still: " + s["says"])
    b.do("cable 1"); time.sleep(1); b.do("enter Ali-4821"); b.until("back", lambda s: s["two"], 20); t.ok(True, "the network is back: straight into the world again")


def server_dies(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b)
    t.server.kill(); t.server.wait(); b.until("title", lambda s: s["title"] == 1 and s["role"] == 0, 30); s = a.until("alone", lambda s: not s["two"], 10); t.ok(s["placed"] == 1 and s["role"] == 1 and s["time"] > 0, "the switchboard dies: the host plays on, the guest is on the title: " + b.now["says"])
    t.serve(); began = time.time(); a.until("up", lambda s: s["up"] and s["code"], 75); b.until("up", lambda s: s["up"], 75); t.ok(True, f"it is up again: both are on the line by themselves after {time.time() - began:.0f} s, the world open under a new code")
    b.do("enter Ali-4821"); b.until("back", lambda s: s["two"], 20); t.ok(True, "and back in the world")


def refused(t):
    a, b = t.pair(); c = t.game("c", "Leyla-0009"); t.lobby(a, b)
    a.do("leave"); a.do("switch"); code = a.until("open", lambda s: s["code"])["code"]
    c.do("enter " + code); a.until("asked", lambda s: s["asks"]); t.ok("wants to join" in a.now["says"], "whoever comes by the code and is no friend knocks: " + a.now["says"]); a.do("answer 0"); c.until("no", lambda s: s["role"] == 0); t.ok("said no" in c.now["says"], "refused: " + c.now["says"])
    a.until("free", lambda s: s["stage"] == IDLE); c.do("enter " + code); a.until("asked", lambda s: s["asks"]); a.do("answer 1"); c.until("in", lambda s: s["room"]); t.ok(True, "let in by a yes"); c.do("leave"); a.until("free", lambda s: s["stage"] == IDLE)
    b.do("version 0.9.8 b19", "enter Ali-4821"); b.until("no", lambda s: s["role"] == 0 and s["says"] != "-"); t.ok("0.9.8 b20" in b.now["says"] and "0.9.8 b19" in b.now["says"], "two versions do not go together, and it says which: " + b.now["says"])
    b.do("enter ABC-DEF"); b.until("no", lambda s: s["role"] == 0); t.ok("no open world" in b.now["says"], "a wrong code: " + b.now["says"])


def four(t):
    names = ["Ali-4821", "Orxan-1177", "Leyla-0009", "Murad-3003"]; g = [t.game(k, n) for k, n in zip("abcd", names)]; a, b, c, d = g
    for x, n in zip(g[1:], names[1:]): t.friends(a, x, names[0], n)
    t.lobby(a, b); a.do("start 2"); a.until("a table", lambda s: s["laid"]); a.do("rise"); a.do("start 2") if not a.now["laid"] else None
    a.do("invite Leyla-0009", "invite Murad-3003"); c.until("called", lambda s: s["calls"]); d.until("called", lambda s: s["calls"]); a.do("start 3"); c.do("enter Ali-4821"); d.do("enter Ali-4821")
    s = a.until("four", lambda s: len(s["who"]) == 4, 12); [x.until("four", lambda s: len(s["who"]) == 4) for x in g[1:]]; t.ok(True, "four in one lobby: " + ", ".join(s["who"]))
    a.do("start 3"); [x.until("at the table", lambda s: s["seen"] and s["serial"] >= 0) for x in g]; t.ok(True, "the table for four is laid, everybody sees it")
    [x.do("plays 1") for x in g]; s = a.until("40 moves", lambda s: s["serial"] >= 40, 90); time.sleep(.5); n = {x.now["serial"] for x in g}; t.ok(max(n) - min(n) <= 2, f"they play it: {s['serial']} moves, all four at the same one")
    a.fresh(); d.fresh(); c.do("talk 1"); a.heard("voice", "whole"); d.heard("voice", "whole"); c.do("talk 0"); t.ok(True, "a voice of the third is heard by the first and the fourth")
    d.kill(); a.until("three", lambda s: len(s["who"]) == 3, 8); was = a.now["serial"]; a.until("it goes on", lambda s: s["serial"] > was + 12, 60); t.ok(True, "one falls out: a robot plays for them and the game goes on")
    d = t.game("d", "Murad-3003"); d.do("enter Ali-4821"); d.until("at the table", lambda s: s["seen"], 10); t.ok(True, "and is back at their seat after a new start")
    [x.do("plays 0") for x in (a, b, c)]; a.do("start 0"); a.until("together", lambda s: s["two"], 20); b.until("together", lambda s: s["two"], 20); t.ok(all(x.until("out", lambda s: s["role"] == 0)["title"] == 1 for x in (c, d)), "a world is for two: the third and fourth are told and go: " + c.now["says"])


def third_first(t):
    names = ["Ali-4821", "Orxan-1177", "Leyla-0009"]; a, b, c = g = [t.game(k, n) for k, n in zip("abc", names)]
    for x, n in zip(g[1:], names[1:]): t.friends(a, x, names[0], n)
    t.lobby(a, b); a.do("start 3"); a.do("invite Leyla-0009"); c.until("called", lambda s: s["calls"]); c.do("enter Ali-4821"); c.until("in", lambda s: len(s["who"]) == 3); b.do("leave"); a.until("two", lambda s: len(s["who"]) == 2)
    a.do("start 0"); a.until("together", lambda s: s["two"], 25); c.until("together", lambda s: s["two"], 25); t.ok(True, "the second has gone: the third goes over to the line of two and the world begins with them")


def dominoes_in_a_world(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b)
    b.do("dare"); a.until("asked", lambda s: s["dared"]); a.do("daresays 1"); a.until("laid", lambda s: s["seen"]); b.until("laid", lambda s: s["seen"] and s["shown"]); t.ok(True, "one asks the other to the table in the world, and it is laid for both")
    x, began = a.now["time"], time.time(); a.do("plays 1"); b.do("plays 1"); a.until("moves", lambda s: s["serial"] > 25, 60); t.ok(a.now["time"] - x > .7 * (time.time() - began), "they play, and the world goes on beside it"); b.do("rise"); a.do("rise"); t.ok(a.now["two"] == 1, "and go back into it")


def chess_in_a_world(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b)
    b.do("chess 1"); a.until("asked", lambda s: s["chess"] == 2); b.do("chess 2"); a.until("taken back", lambda s: s["chess"] == 0)
    b.do("chess 1"); a.until("asked again", lambda s: s["chess"] == 2); a.do("chess 1"); b.until("begun", lambda s: s["chess"] == 3 and not s["black"]); a.until("black", lambda s: s["chess"] == 3 and s["black"]); t.ok(True, "one asks the other to a game of chess, takes it back, asks again, and it begins")
    for n, m in enumerate(("e2e4", "e7e5", "g1f3", "b8c6")):
        x, y = (a, b) if n % 2 else (b, a); x.do(f"moves {n} {m}"); y.until("told", lambda s: s["waits"]); y.do(f"takes {n}"); y.until("the move", lambda s: s["took"] == m)
    t.ok(True, "every move comes over"); a.do("chess 3"); b.until("given up", lambda s: s["yields"]); a.do("chess 4"); b.until("closed", lambda s: s["chess"] == 0); t.ok(b.now["two"] == 1, "one gives up and closes it, and the world goes on")
    b.do("chess 1"); a.until("a second one", lambda s: s["chess"] == 2); a.do("chess 1"); b.until("on", lambda s: s["chess"] == 3); a.do("leave"); b.until("alone", lambda s: not s["two"] and s["chess"] == 0); t.ok(True, "the friend leaves the world in the middle of a game: nothing of it is left")


def same_house(t):
    a, b = t.game("a", line=False), t.game("b", line=False); a.do("name Ali", "switch"); b.do("name Orxan", "near 1")
    s = b.until("seen", lambda s: s["near"], 8); t.ok(True, "without our server: an open world in the same house is seen: " + s["near"][0]); b.do("enter " + s["near"][0].split()[1])
    a.until("asked", lambda s: s["asks"]); a.do("answer 1"); b.until("in", lambda s: s["room"]); t.world(a, b); t.ok(True, "straight from one computer to the other, into one world")
    a.do("many 400"); b.until("all", lambda s: s["units"] == 400 and s["links"] == 399); t.ok(True, "400 machines at once"); b.kill(); a.until("alone", lambda s: not s["two"], 5); t.ok(True, "a crash is noticed at once")


def slow_ones(t):
    a, b = t.pair(); t.lobby(a, b); a.do("stall 34", "picture 3"); b.do("stall 32", "picture 3"); began = time.time()
    a.do("start 0"); a.until("together", lambda s: s["two"], 150); b.until("together", lambda s: s["two"], 60); t.ok(True, f"both computers stand still for half a minute each while they load: they still come together ({time.time() - began:.0f} s)")
    a.do("freeze 12"); time.sleep(13); t.ok(a.now["two"] and b.now["two"], "a stop of 12 s in the game does not part them")
    if os.environ.get("LOG"): print("\n".join(["A"] + a.log[-12:] + ["B"] + b.log[-12:]))
    time.sleep(3); t.ok(b.now["theyat"] < 1 and abs(a.now["time"] - b.now["time"]) < 1, "and the two clocks are one again")


def long_picture(t):
    a, b = t.pair(); t.lobby(a, b); a.do("start 0"); b.do("stall 2", "picture 27"); a.until("handed over", lambda s: s["stage"] == LOADING, 12); began = time.time()
    s = b.until("together", lambda s: s["two"] or s["role"] == 0, 45); time.sleep(1.5); s = b.now
    t.ok(s["two"] and a.now["two"], f"the guest's loading picture stands for half a minute and the host does nothing meanwhile: they come together ({time.time() - began:.0f} s)")
    if os.environ.get("LOG"): print("\n".join(["A"] + a.log[-12:] + ["B"] + b.log[-12:]))


def noise(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b); a.do("many 20"); b.until("all", lambda s: s["units"] == 20)
    for who, x, y in (("the host", b, a), ("the guest", a, b)):
        for _ in range(20): x.do("noise 150"); time.sleep(.1)
        x.heard("noise"); time.sleep(1); s = y.now; t.ok(s["two"] == 1 and y.p.poll() is None, f"3000 broken and forged messages: {who} is still up, and still in the world with the other")
    b.do("title"); a.until("alone", lambda s: not s["two"]); b.until("title", lambda s: s["title"] == 1); b.do("enter Ali-4821"); b.until("back", lambda s: s["two"], 15); t.ok(True, "and the world that was left can be handed over again")


def goes_on(t):
    a, b = t.pair(); t.lobby(a, b); t.world(a, b); a.do("build", "put 0 9"); b.until("it", lambda s: s["things"] == 9); b.do("take 0"); a.until("empty", lambda s: s["things"] == 0); time.sleep(1)
    a.do("title"); b.until("title", lambda s: s["title"] == 1 and s["role"] == 0, 10); a.until("title", lambda s: s["title"] == 1); t.ok("Everything is kept" in b.now["says"], "the host goes to the title: the guest is told, and is there too")
    t.lobby(a, b); a.do("slot 1", "start 1"); s = b.until("together", lambda s: s["two"], 20); t.ok(s["units"] == 1 and s["bag"] == {"Wood": 9}, "the same world is gone on with from the lobby: it stands as it was, the guest has their things")
    b.do("leave"); b.until("title", lambda s: s["title"] == 1); b.do("play 2"); b.until("own", lambda s: s["placed"] and not s["title"]); a.do("invite Orxan-1177"); b.until("called", lambda s: s["calls"]); b.do("enter Ali-4821"); s = b.until("together", lambda s: s["two"] and s["guest"], 20); t.ok(s["units"] == 1, "an invitation out of the running world into another running world works, too")


def big(t):
    a, b = t.pair(); a.do("play 1"); a.until("in", lambda s: s["placed"] and not s["title"]); a.do("many 3000"); a.do("switch"); a.until("open", lambda s: s["code"]); b.do("enter Ali-4821"); began = time.time(); s = b.until("together", lambda s: s["two"], 40)
    t.ok(s["units"] == 3000 and s["links"] == 2999, f"a world of 3000 machines is handed over, {s['wsin'] / 1e6:.1f} MB, in it after {time.time() - began:.1f} s"); a.until("together", lambda s: s["two"]); x, y = a.now, b.now; time.sleep(5); x2, y2 = a.now, b.now
    up, down = (x2["wsout"] - x["wsout"]) / 5e3, (x2["wsin"] - x["wsin"]) / 5e3; t.ok(up < 200 and down < 60, f"then the host sends {up:.0f} KB a second and the guest {down:.0f}"); t.ok(abs(x2["things"] - y2["things"]) == 0, "and both have the same things in them")
    b.do("remove 1500"); a.until("one less", lambda s: s["units"] == 2999 and s["links"] == 2997 or s["units"] == 2999); t.ok(True, "one taken down at the guest's is gone at the host's")


def leaves_while_loading(t):
    a, b = t.pair(); b.do("stall 2", "picture 2"); t.lobby(a, b); a.do("start 0"); a.until("loading", lambda s: s["stage"] == LOADING, 12); time.sleep(1); b.kill(); a.until("alone", lambda s: s["stage"] == IDLE, 8); a.heard("toast", "has left"); t.ok(not a.now["paused"], "the guest's game goes down while it loads: the host plays on")
    b = t.game("b", "Orxan-1177"); b.do("enter Ali-4821"); b.until("in", lambda s: s["two"], 15); t.ok(True, "and comes in at the next try")
    b.do("title"); b.until("title", lambda s: s["title"] == 1 and s["role"] == 0); a.until("alone", lambda s: not s["two"]); b.do("stall 1", "picture 4", "enter Ali-4821"); a.until("loading", lambda s: s["stage"] == LOADING); time.sleep(1.5); a.do("title"); b.until("title", lambda s: s["title"] == 1 and s["role"] == 0, 15); t.ok(True, "the host goes to the title while the guest loads: the guest is taken back there: " + b.now["says"])


TESTS = [friendship, invitation, crossed, world, menus, comes_back, cable, server_dies, refused, four, third_first, dominoes_in_a_world, chess_in_a_world, same_house, slow_ones, long_picture, noise, goes_on, big, leaves_while_loading]


def alone(name, folder):
    """In a network of its own."""
    if ctypes.CDLL(None, use_errno=True).unshare(0x40000000): sys.exit("needs a network of its own: Linux, as root")
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); fcntl.ioctl(s, 0x8914, struct.pack("16sH14s", b"lo", 0x1 | 0x40, b""))
    t = Test(folder); bad = None
    try: next(x for x in TESTS if x.__name__ == name)(t)
    except Bad as e: bad = str(e)
    dead = [f"game {g.key} fell over ({g.p.returncode})" for g in t.games if g.p.poll() not in (None, -signal.SIGKILL)]
    for g in t.games: g.p.poll() is None and g.kill()
    t.server.kill(); err = t.server.stderr.read().decode()
    print("\n".join("  " + n for n in t.notes))
    for x in dead + ([bad] if bad else []) + (["the server: " + err] if err.strip() else []): print("  FAIL", x)
    sys.exit(bool(bad or dead or err.strip() or any(n.startswith("FAIL") for n in t.notes)))


if __name__ == "__main__":
    folder = os.path.abspath(sys.argv[1])
    if sys.argv[2:3] == ["-alone"]: alone(sys.argv[3], folder)
    which = [t.__name__ for t in TESTS if len(sys.argv) < 3 or sys.argv[2] in t.__name__]
    run = lambda n: subprocess.run([sys.executable, __file__, folder, "-alone", n], capture_output=True, text=True)
    bad = 0
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for n, r in zip(which, pool.map(run, which)): bad += r.returncode != 0; print(n + (": FAIL" if r.returncode else ""), r.stdout.rstrip() + r.stderr, sep="\n", flush=True)
    print("TWO GAMES: " + ("PASS" if not bad else f"{bad} of {len(which)} FAIL")); sys.exit(bool(bad))
