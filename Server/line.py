#!/usr/bin/env python3
"""The switchboard of Wildworks: names, friends, codes, and the line between two games whose homes cannot reach each other.

Runs behind the web server (wss://playmint.tr/game/line -> 127.0.0.1:8790), needs nothing but Python 3.8.   python3 line.py [port] [file.db]

One WebSocket for each game. Words are text frames of JSON, {"t": what, ...}; once two are linked their binary frames go to the other one
unread. Kept on the disk: the name, a check of the key that owns it, friends, asked and blocked, and the day last seen. Nothing else: no
address, no voice, no word of what is said.

  game -> here   hi key name        this is me; a name nobody has is mine from now on (empty: no name, codes still work)
                 open / shut        my world can be joined / no longer
                 join code | name   link me to that world: by its code, or to a friend who has opened theirs
                 drop               hang up
                 ask/yes/no/block/end name     friends: ask, accept, refuse, block, end it
                 call name          tell that friend my world is open
                 nay name           I was called and am not coming just now
                 forget             my name and everything with it is deleted
  here -> game   you name ip friends asks      after hi, and whenever any of it changes; friends: [{name, on, open}]
                 taken              somebody else has that name
                 code code reach    of my open world; reach: its own door (port 7787) answers from outside, so its address can be given to a friend too
                 line name          linked; from now on binary goes through
                 gone               the other one hung up
                 no why             nobody (no such world), full, busy (tried too often), who (no such name), name (not a name)
                 asked/called name  somebody asks to be friends / has opened a world and calls
                 nay name           the friend I called is not coming just now
"""
import asyncio, base64, hashlib, json, os, secrets, sqlite3, struct, sys, time

LETTERS = "23456789ABCDEFGHJKMNPQRTUVWXYZ"  # none that is taken for another one
DOOR = 7787                                 # where a game listens for one that calls its address
MOST, HOME = 1 << 17, 12                    # bytes in one frame; games from one address
day = lambda: int(time.time() // 86400)
check = lambda key: hashlib.sha256(("wildworks:" + key).encode()).hexdigest()
# Capitals do not make another name; the dotted and dotless i of Azerbaijani and Turkish count as one letter.
fold = lambda name: name.replace("İ", "i").replace("I", "i").replace("ı", "i").casefold()


def proper(name):
    return isinstance(name, str) and 3 <= len(name) <= 16 and name == name.strip() and all(c.isalnum() or c in "-_ " for c in name)


class Book:
    def __init__(self, path):
        self.db = sqlite3.connect(path, isolation_level=None)
        self.db.executescript("""pragma journal_mode=wal;
            create table if not exists people(who text primary key, name text not null, fold text not null unique, seen int not null);
            create table if not exists ties(a text not null, b text not null, how text not null, day int not null, primary key(a, b));""")  # how: asked, friend, block

    def one(self, sql, *a):
        return self.db.execute(sql, a).fetchone()

    def name(self, who):
        r = self.one("select name from people where who=?", who)
        return r and r[0]

    def find(self, name):
        r = self.one("select who from people where fold=?", fold(name)) if isinstance(name, str) else None
        return r and r[0]

    def claim(self, who, name):
        owner = self.find(name)
        if owner and owner != who:
            return False
        self.db.execute("insert into people values(?,?,?,?) on conflict(who) do update set name=excluded.name, fold=excluded.fold, seen=excluded.seen", (who, name, fold(name), day()))
        return True

    def how(self, a, b):
        r = self.one("select how from ties where a=? and b=?", a, b)
        return r and r[0]

    def tie(self, a, b, how):
        self.db.execute("insert or replace into ties values(?,?,?,?)", (a, b, how, day()))

    def untie(self, a, b):
        self.db.execute("delete from ties where a=? and b=?", (a, b))

    def friends(self, who):
        return [r[0] for r in self.db.execute("select b from ties where a=? and how='friend'", (who,))]

    def asks(self, who):
        return [r[0] for r in self.db.execute("select name from ties join people on who=a where b=? and how='asked'", (who,))]

    def forget(self, who):
        self.db.execute("delete from ties where a=? or b=?", (who, who))
        self.db.execute("delete from people where who=?", (who,))


class Game:
    """One game on the line."""
    def __init__(self, hall, reader, writer, ip):
        self.hall, self.r, self.w, self.ip = hall, reader, writer, ip
        self.who = self.code = self.other = None
        self.named = False
        self.waits = asyncio.Lock()

    # ---- frames
    async def send(self, kind, data):
        n = len(data)
        head = bytes([128 | kind]) + (bytes([n]) if n < 126 else struct.pack(">BH", 126, n) if n < 65536 else struct.pack(">BQ", 127, n))
        async with self.waits:
            self.w.write(head + data)
            await asyncio.wait_for(self.w.drain(), 30)

    async def say(self, t, **more):
        try:
            await self.send(1, json.dumps({"t": t, **more}, ensure_ascii=False).encode())
        except (OSError, asyncio.TimeoutError):
            self.w.close()

    async def frame(self):
        """The next whole message: (kind, bytes), or None when the game has hung up."""
        whole, kind = b"", None
        while True:
            a, b = await asyncio.wait_for(self.r.readexactly(2), 75)  # a living game answers the ping of every 25 s
            n = b & 127
            if n == 126: n = struct.unpack(">H", await self.r.readexactly(2))[0]
            elif n == 127: n = struct.unpack(">Q", await self.r.readexactly(8))[0]
            if not b & 128 or n + len(whole) > MOST: return None
            mask = await self.r.readexactly(4)
            data = await self.r.readexactly(n)
            if n: data = (int.from_bytes(data, "little") ^ int.from_bytes((mask * (n // 4 + 1))[:n], "little")).to_bytes(n, "little")
            op = a & 15
            if op == 8: return None
            if op == 9: await self.send(10, data); continue
            if op == 10: continue
            if op: kind = op
            whole += data
            if a & 128: return kind, whole

    # ---- the talk
    async def run(self):
        while (got := await self.frame()):
            kind, data = got
            if kind == 2:
                if self.other: await self.other.send(2, data)  # and is not read on before that one has taken it
                continue
            try: m = json.loads(data)
            except ValueError: return
            if not isinstance(m, dict): return
            do = getattr(self, "do_" + str(m.get("t")), None)
            if do and (self.who or m.get("t") == "hi"): await do(m)

    async def do_hi(self, m):
        key, name = m.get("key"), m.get("name") or ""
        if not isinstance(key, str) or not 16 <= len(key) <= 128: return
        who = check(key)
        if self.who and self.who != who: return
        self.who = who
        self.hall.up[who] = self
        if name:
            if not proper(name): return await self.say("no", why="name")
            if name != self.hall.book.name(who) and not self.hall.book.claim(who, name): return await self.say("taken")
        elif (old := self.hall.book.name(who)): self.hall.book.claim(who, old)
        await self.tell(); await self.others()

    async def tell(self):
        """Everything the menu shows."""
        up, book = self.hall.up, self.hall.book
        near = [{"name": book.name(f), "on": f in up, "open": f in up and bool(up[f].code)} for f in book.friends(self.who)]
        await self.say("you", name=book.name(self.who) or "", ip=self.ip, friends=sorted(near, key=lambda f: (not f["open"], not f["on"], f["name"])), asks=book.asks(self.who))

    async def others(self):
        for f in self.hall.book.friends(self.who):
            if f in self.hall.up: await self.hall.up[f].tell()

    async def do_open(self, m):
        if not self.code:
            while not self.code or self.code in self.hall.open: self.code = "".join(secrets.choice(LETTERS) for _ in range(6))
            self.hall.open[self.code] = self
            await self.others()
        code = self.code[:3] + "-" + self.code[3:]
        await self.say("code", code=code, reach=False)
        if not self.hall.often(self.ip, "knock", 6, 60): self.knocks = asyncio.ensure_future(self.knock(code))

    async def knock(self, code):
        """At the caller's own address and nowhere else."""
        try:
            _, w = await asyncio.wait_for(asyncio.open_connection(self.ip, DOOR), 4)
            w.close()
        except (OSError, asyncio.TimeoutError): return
        if self.code: await self.say("code", code=code, reach=True)

    async def do_shut(self, m):
        if self.hall.open.pop(self.code, None): self.code = None; await self.others()

    async def do_join(self, m):
        if self.other: return
        if self.hall.often(self.ip, "join", 12, 60): return await self.say("no", why="busy")
        host = None
        if isinstance(m.get("code"), str): host = self.hall.open.get("".join(c for c in m["code"].upper() if c in LETTERS))
        elif (f := self.hall.book.find(m.get("name"))) and self.hall.book.how(f, self.who) == "friend":
            host = self.hall.up.get(f)
            if host and not host.code: host = None
        if not host or host is self or (host.who and self.hall.book.how(host.who, self.who) == "block"): return await self.say("no", why="nobody")
        if host.other: return await self.say("no", why="full")
        host.other, self.other = self, host
        book = self.hall.book
        await host.say("line", name=book.name(self.who) or "", friend=book.how(host.who, self.who) == "friend")
        await self.say("line", name=book.name(host.who) or "")

    async def do_drop(self, m):
        other, self.other = self.other, None
        if other and other.other is self: other.other = None; await other.say("gone")

    async def named_one(self, m):
        """The one a word about friends is meant for."""
        book = self.hall.book
        if not book.name(self.who): await self.say("no", why="name"); return None
        f = book.find(m.get("name"))
        if not f or f == self.who: await self.say("no", why="who"); return None
        return f

    async def both(self, f):
        await self.tell()
        if f in self.hall.up: await self.hall.up[f].tell()

    async def do_ask(self, m):
        if self.hall.often(self.who, "ask", 20, 86400): return await self.say("no", why="busy")
        f, book = await self.named_one(m), self.hall.book
        if not f or book.how(self.who, f) == "friend": return
        if book.how(self.who, f) == "block": book.untie(self.who, f)
        if book.how(f, self.who) == "asked": return await self.do_yes(m)
        if book.how(f, self.who) == "block": return  # they are not told
        book.tie(self.who, f, "asked")
        await self.both(f)
        if f in self.hall.up: await self.hall.up[f].say("asked", name=book.name(self.who))

    async def do_yes(self, m):
        f, book = await self.named_one(m), self.hall.book
        if f and book.how(f, self.who) == "asked": book.tie(f, self.who, "friend"); book.tie(self.who, f, "friend"); await self.both(f)

    async def do_no(self, m):
        f, book = await self.named_one(m), self.hall.book
        if f and book.how(f, self.who) == "asked": book.untie(f, self.who); await self.tell()

    async def do_end(self, m):
        f, book = await self.named_one(m), self.hall.book
        if f and book.how(self.who, f) in ("friend", "asked"):
            book.untie(self.who, f)
            if book.how(f, self.who) == "friend": book.untie(f, self.who)
            await self.both(f)

    async def do_block(self, m):
        f, book = await self.named_one(m), self.hall.book
        if f:
            if book.how(f, self.who) != "block": book.untie(f, self.who)
            book.tie(self.who, f, "block"); await self.both(f)

    async def do_call(self, m):
        f, book = await self.named_one(m), self.hall.book
        if f and self.code and book.how(self.who, f) == "friend" and f in self.hall.up and not self.hall.often(self.who, "call", 10, 60):
            await self.hall.up[f].say("called", name=book.name(self.who))

    async def do_nay(self, m):
        f, book = await self.named_one(m), self.hall.book
        if f and book.how(self.who, f) == "friend" and f in self.hall.up and self.hall.up[f].code and not self.hall.often(self.who, "nay", 10, 60):
            await self.hall.up[f].say("nay", name=book.name(self.who))

    async def do_forget(self, m):
        near = self.hall.book.friends(self.who)
        self.hall.book.forget(self.who)
        await self.tell()
        for f in near:
            if f in self.hall.up: await self.hall.up[f].tell()


class Hall:
    def __init__(self, path):
        self.book, self.up, self.open, self.from_, self.tries = Book(path), {}, {}, {}, {}

    def often(self, who, what, most, seconds):
        now, key = time.time(), (who, what)
        if len(self.tries) > 20000: self.tries.clear()
        late = [t for t in self.tries.get(key, []) if now - t < seconds]
        self.tries[key] = late if len(late) >= most else late + [now]
        return len(late) >= most

    async def door(self, reader, writer):
        game = ping = None
        try:
            head = (await asyncio.wait_for(reader.readuntil(b"\r\n\r\n"), 10)).decode("latin-1").split("\r\n")
            h = {k.strip().lower(): v.strip() for k, _, v in (x.partition(":") for x in head[1:])}
            if "sec-websocket-key" not in h:
                body = b"ok" if head[0].startswith("GET ") else b""
                writer.write(b"HTTP/1.1 200 OK\r\nContent-Length: %d\r\nConnection: close\r\n\r\n" % len(body) + body); return
            ip = h.get("x-real-ip") or (writer.get_extra_info("peername") or ["?"])[0]
            if self.from_.get(ip, 0) >= HOME: writer.write(b"HTTP/1.1 429 Too Many Requests\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"); return
            seal = base64.b64encode(hashlib.sha1((h["sec-websocket-key"] + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode()).digest()).decode()
            way = "Sec-WebSocket-Protocol: %s\r\n" % h["sec-websocket-protocol"].split(",")[0].strip() if h.get("sec-websocket-protocol") else ""
            writer.write(f"HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: {seal}\r\n{way}\r\n".encode())
            game = Game(self, reader, writer, ip); self.from_[ip] = self.from_.get(ip, 0) + 1

            async def beat():
                while True: await asyncio.sleep(25); await game.send(9, b"")
            ping = asyncio.ensure_future(beat())
            await game.run()
        except (OSError, asyncio.IncompleteReadError, asyncio.LimitOverrunError, asyncio.TimeoutError, KeyError): pass
        finally:
            if ping: ping.cancel()
            if game:
                self.from_[game.ip] -= 1
                if not self.from_[game.ip]: del self.from_[game.ip]
                await game.do_drop({})
                self.open.pop(game.code, None)
                if game.who and self.up.get(game.who) is game: del self.up[game.who]; await game.others()
            writer.close()


async def main(port, path):
    hall = Hall(path)
    server = await asyncio.start_server(hall.door, "127.0.0.1", port, limit=1 << 18)
    async with server: await server.serve_forever()

if __name__ == "__main__":
    asyncio.run(main(int(sys.argv[1]) if len(sys.argv) > 1 else 8790, sys.argv[2] if len(sys.argv) > 2 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "line.db")))
