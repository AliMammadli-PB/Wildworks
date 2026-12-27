#!/usr/bin/env python3
"""Plays some games against line.py, the older ones among them.   python3 test_line.py"""
import asyncio, base64, json, os, struct, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 18790


class Client:
    async def up(self, ip="10.0.0.1"):
        self.r, self.w = await asyncio.open_connection("127.0.0.1", PORT, limit=1 << 20)
        self.w.write(f"GET /game/line HTTP/1.1\r\nHost: x\r\nX-Real-IP: {ip}\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Key: {base64.b64encode(os.urandom(16)).decode()}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
        self.head = await self.r.readuntil(b"\r\n\r\n")
        return self

    def put(self, kind, data, last=True):
        n, mask = len(data), os.urandom(4)
        head = bytes([(128 if last else 0) | kind]) + (bytes([128 | n]) if n < 126 else struct.pack(">BH", 254, n) if n < 65536 else struct.pack(">BQ", 255, n))
        self.w.write(head + mask + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))

    def say(self, t, **m): self.put(1, json.dumps({"t": t, **m}).encode())

    async def get(self, wait=2):
        a, b = await asyncio.wait_for(self.r.readexactly(2), wait)
        n = b & 127
        if n == 126: n = struct.unpack(">H", await self.r.readexactly(2))[0]
        elif n == 127: n = struct.unpack(">Q", await self.r.readexactly(8))[0]
        data = await self.r.readexactly(n)
        return data if a & 15 == 2 else json.loads(data) if a & 15 == 1 else await self.get(wait)

    async def until(self, t):
        while (m := await self.get())["t"] != t: pass
        return m

    async def friend(self, name, **how):
        """Until that friend is seen like this."""
        while not any(f["name"] == name and all(f[k] == v for k, v in how.items()) for f in (await self.until("you"))["friends"]): pass

    async def quiet(self):
        try: return await self.get(.3)
        except asyncio.TimeoutError: return None


def ok(good, what):
    print("ok  " if good else "FAIL", what)
    ok.bad += not good
ok.bad = 0


async def play():
    a, b, c = [await Client().up(f"10.0.0.{i}") for i in (1, 2, 3)]
    a.say("open"); ok(await a.quiet() is None, "nobody is heard who has not said who they are")
    a.say("hi", key="a" * 32, name="Kənan"); you = await a.until("you")
    ok(you["name"] == "Kənan" and you["ip"] == "10.0.0.1" and you["friends"] == [], "a name nobody had is given, and the address told")
    b.say("hi", key="b" * 32, name="KƏNAN"); await b.until("taken"); ok(True, "the same name in capitals is taken")
    b.say("hi", key="b" * 32, name="x!"); ok((await b.until("no"))["why"] == "name", "not everything is a name")
    b.say("hi", key="b" * 32, name="Leyla"); await b.until("you")
    c.say("hi", key="c" * 32, name=""); ok((await c.until("you"))["name"] == "", "one can stay without a name")
    # by code
    a.say("open"); code = (await a.until("code"))["code"]; ok(len(code) == 7 and code[3] == "-", f"a world has a code ({code})")
    c.say("join", code="222-222"); ok((await c.until("no"))["why"] == "nobody", "a wrong code finds nobody")
    c.say("join", code=code.lower().replace("-", " ")); await c.until("line"); ok((await a.until("line"))["friend"] is False, "the code joins, however it is written")
    b.say("join", code=code); ok((await b.until("no"))["why"] == "full", "a third one does not come in")
    long = os.urandom(3_000_000); t = time.time()
    async def pour():
        for i in range(0, len(long), 65000): a.put(2, long[i:i + 65000]); await a.w.drain()
    task = asyncio.ensure_future(pour()); got = b""
    while len(got) < len(long): got += await c.get(20)
    await task; ok(got == long, f"three million bytes go through whole ({time.time() - t:.1f} s with this slow client)")
    c.put(2, b"one ", False); c.put(0, b"word"); ok(await a.get() == b"one word", "and back, also in pieces")
    c.w.close(); await a.until("gone"); ok(True, "it is told when the other one falls out")
    c = await Client().up("10.0.0.3"); c.say("hi", key="c" * 32); await c.until("you"); c.say("join", code=code); await c.until("line"); await a.until("line"); ok(True, "the same code lets them in again")
    c.say("drop"); await a.until("gone")
    # friends
    b.say("ask", name="kənan"); await a.until("asked"); ok(await a.quiet() is None, "one hears who asks")
    b.say("join", name="Kənan"); ok((await b.until("no"))["why"] == "nobody", "asking alone does not open the door")
    a.say("yes", name="Leyla"); m = await b.until("you")
    while not m["friends"]: m = await b.until("you")
    ok([{k: f[k] for k in ("name", "on", "open")} for f in m["friends"]] == [{"name": "Kənan", "on": True, "open": True}], "a friend is seen, and that the world is open")
    a.say("call", name="Leyla"); ok((await b.until("called"))["name"] == "Kənan", "a friend can be called")
    b.say("nay", name="Kənan"); ok((await a.until("nay"))["name"] == "Leyla", "and can say that they are not coming")
    b.say("join", name="Kənan"); await b.until("line"); ok((await a.until("line"))["friend"] is True, "and comes in by name")
    b.say("drop"); await a.until("gone")
    a.say("shut"); m = await b.until("you"); ok(m["friends"][0]["open"] is False, "the friend sees when it is closed")
    a.w.close(); m = await b.until("you"); ok(m["friends"][0]["on"] is False, "and who has left the game")
    a = await Client().up("10.0.0.1"); a.say("hi", key="a" * 32); ok((await a.until("you"))["name"] == "Kənan", "the key brings the name back")
    a.say("block", name="Leyla"); m = await b.until("you")
    while m["friends"]: m = await b.until("you")
    b.say("ask", name="Kənan"); ok(not [x for x in [await a.quiet(), await a.quiet()] if x and x["t"] == "asked"], "who is blocked is not heard, and not told")
    b.say("forget"); ok((await b.until("you"))["name"] == "", "a name can be deleted")
    d = await Client().up("10.0.0.4"); d.say("hi", key="d" * 32, name="Leyla"); ok((await d.until("you"))["name"] == "Leyla", "and is free again")
    for i in range(14): d.say("join", code="333333")
    whys = [(await d.until("no"))["why"] for i in range(14)]; ok(whys[0] == "nobody" and whys[-1] == "busy", "guessing codes is soon over")
    door = await asyncio.start_server(lambda r, w: w.close(), "127.0.0.1", 7787)
    e = await Client().up("127.0.0.1"); e.say("hi", key="e" * 32); await e.until("you"); e.say("open")
    ok([(await e.until("code"))["reach"] for i in range(2)] == [False, True], "it is told when its own door answers from outside"); door.close()
    many = [await Client().up("10.0.0.9") for _ in range(13)]; ok(b"429" in many[-1].head, "one address has only so many games")
    d.put(2, b"x" * 200000); ok(await d.quiet_end(), "a frame that is too long ends the talk")


async def dead_partner():
    """One whose line has died takes the healthy one with it no longer."""
    sys.path.insert(0, HERE)
    from line import Game, Hall
    class Pipe:
        shut = False
        def close(self): self.shut = True
    with tempfile.TemporaryDirectory() as d:
        hall = Hall(os.path.join(d, "t.db")); a, b = [Game(hall, None, Pipe(), "10.0.0.9") for _ in range(2)]
        a.other, b.other, said, frames = b, a, [], [(2, b"x"), (2, b"y"), None]
        async def frame(): return frames.pop(0)
        async def stuck(kind, data): raise asyncio.TimeoutError
        async def say(t, **m): said.append(t)
        a.frame, a.say, b.send = frame, say, stuck
        await a.run()
        ok(said == ["gone"] and not a.w.shut and b.w.shut and a.other is None and b.other is None, "a dead line is let go, and the one at the other end stays")
        for i in range(20001): hall.tries[(str(i), "x")] = [float(i)]
        for _ in range(3): hall.often("me", "join", 2, 60)
        ok(hall.often("me", "join", 2, 60) and len(hall.tries) < 20001, "a crowd does not lift the limits of the others")
        hall.book.db.close()


async def lobby():
    """Four at one table: one on the line, two more in the room; beside them a game of the older kind that knows none of it."""
    who = {}
    for i, name in enumerate(("Ali-4821", "Mis-1234", "Leyla-7", "Rauf-0001", "Nigar-5")):
        c = who[name] = await Client().up(f"10.1.0.{i + 1}")
        c.say("hi", key=name * 6, name=name); you = await c.until("you")
        ok.room = you.get("room")
    a, b, c, d, old = who.values()
    ok(ok.room == 4, "the greeting says that a lobby holds four")
    for x, name in ((b, "Mis-1234"), (c, "Leyla-7"), (d, "Rauf-0001"), (old, "Nigar-5")):
        x.say("ask", name="Ali-4821"); await a.until("asked"); a.say("yes", name=name); await x.friend("Ali-4821", on=True)
    a.say("at", at="lobby"); await b.friend("Ali-4821", at="lobby"); a.say("at", at="<b>"); await b.friend("Ali-4821", at=""); ok(True, "friends see what one is at, and nothing that is no such place")
    a.say("room", most=3); a.say("open"); await a.until("code")
    b.say("enter", name="Ali-4821"); ok((await b.until("no"))["why"] == "full", "a room that was asked for before the world was open counts for nothing")
    b.say("join", name="Ali-4821"); await b.until("line"); await a.until("line")
    c.say("join", name="Ali-4821"); ok((await c.until("no"))["why"] == "full", "the line is for two")
    c.say("enter", name="Ali-4821"); ok((await c.until("no"))["why"] == "full", "whose game has not asked for a room is not entered: an older one is never troubled")
    a.say("room", most=3); await asyncio.sleep(.1)
    c.say("enter", name="ali-4821"); m = await a.until("came"); ok((await c.until("in"))["name"] == "Ali-4821" and m["n"] == 1 and m["name"] == "Leyla-7" and m["friend"], "a third one comes into the lobby")
    d.say("enter", name="Ali-4821"); m = await a.until("came"); await d.until("in"); ok(m["n"] == 2, "and a fourth")
    old.say("enter", name="Ali-4821"); ok((await old.until("no"))["why"] == "full", "but not a fifth")
    # what is said goes where it is to go, and nowhere else
    a.say("p", n=1, d="QUJD"); ok(await c.until("p") == {"t": "p", "n": 0, "d": "QUJD"}, "the host speaks to one")
    ok(await d.quiet() is None and await b.quiet() is None, "and only that one hears it")
    a.say("p", n=0, d="QQ=="); ok((await c.until("p"))["d"] == (await d.until("p"))["d"] == "QQ==", "or to all of the room")
    d.say("p", n=1, d="Qg=="); ok(await a.until("p") == {"t": "p", "n": 2, "d": "Qg=="}, "the others speak to the host, who knows from whom it is")
    ok(await c.quiet() is None, "not to each other")
    b.say("p", n=0, d="Qg=="); old.say("p", n=0, d="Qg=="); ok(await a.quiet() is None, "who is in no room is not heard in it")
    for bad in ({"n": 1, "d": "x" * 9000}, {"n": 1, "d": 5}, {"n": 7, "d": "QQ=="}, {"n": "1", "d": "QQ=="}, {"n": 1}, {"n": 1, "d": "ə"}, {"n": True, "d": "QQ=="}): a.say("p", **bad)
    ok(await c.quiet() is None, "pieces that are too long, or are none, go nowhere")
    a.put(2, b"world"); ok(await b.get() == b"world", "the line of two goes on beside it"); b.put(2, b"yes"); ok(await a.get() == b"yes", "both ways")
    t = time.time(); many = 400
    for i in range(many): c.say("p", d=f"{i:04d}" + "A" * 1000)
    got = [(await a.until("p"))["d"][:4] for i in range(many)]; took = time.time() - t
    ok(got == [f"{i:04d}" for i in range(many)] and took > 2.5, f"who says too much is slowed down, and nothing is lost ({many} pieces in {took:.1f} s)")
    # coming and going
    a.say("out", n=2); await d.until("out"); d.say("p", d="QQ=="); ok(await a.quiet() is None, "the host can send one away")
    c.w.close(); ok((await a.until("left"))["n"] == 1, "it is told when one falls out")
    d.say("enter", name="Ali-4821"); ok((await a.until("came"))["n"] == 1, "and the place is free again"); await d.until("in")
    b.say("drop"); await a.until("gone"); d.say("join", name="Ali-4821"); await d.until("line"); ok((await a.until("left"))["n"] == 1 and (await a.until("line"))["name"] == "Rauf-0001", "from the room one comes over to the line")
    b.say("enter", name="Ali-4821"); await b.until("in"); a.say("shut"); await b.until("out"); ok(True, "a world that is closed has no lobby")
    a.say("open"); a.say("room", most=3); await asyncio.sleep(.1); b.say("enter", name="Ali-4821"); await b.until("in"); a.w.close(); await b.until("out"); ok(True, "nor has a game that is gone")
    a = await Client().up("10.1.0.1"); a.say("hi", key="Ali-4821" * 6); await a.until("you"); a.say("room", most=99); a.say("open"); a.say("room", most=99); await a.until("code"); await asyncio.sleep(.1)
    b.say("block", name="Ali-4821"); await b.until("you"); b.say("enter", name="Ali-4821"); ok((await b.until("no"))["why"] == "nobody", "a room is for friends, or for who has the code")


async def quiet_end(self):
    try:
        while True: await self.get(2)
    except asyncio.IncompleteReadError: return True
    except (asyncio.TimeoutError, OSError): return isinstance(sys.exc_info()[1], OSError)
Client.quiet_end = quiet_end

with tempfile.TemporaryDirectory() as d:
    p = subprocess.Popen([sys.executable, os.path.join(HERE, "line.py"), str(PORT), os.path.join(d, "t.db")])
    try:
        time.sleep(.6); asyncio.run(dead_partner()); asyncio.run(asyncio.wait_for(play(), 60)); asyncio.run(asyncio.wait_for(lobby(), 60))
    finally: p.terminate(); p.wait(10)  # Windows does not let go of t.db before
print("LINE TEST", "FAIL" if ok.bad else "PASS")
sys.exit(bool(ok.bad))
