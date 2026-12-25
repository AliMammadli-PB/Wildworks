"""Names for the numbers in a player's diary (Saved/Logs/Wildworks-<when>.txt), where a crash or a stop is written as "file+0x123".

    python -I Tools\\where.py <diary> <folder with that version's exe and pdb>

Every line with such places is written out with the function, file and line of those that are in our program. Windows only (dbghelp). Changes nothing.
"""
import ctypes as c, os, re, sys

class Symbol(c.Structure):
    _fields_ = [("size", c.c_uint32), ("type", c.c_uint32), ("r1", c.c_uint64), ("r2", c.c_uint64), ("index", c.c_uint32), ("length", c.c_uint32), ("base", c.c_uint64), ("flags", c.c_uint32),
                ("value", c.c_uint64), ("address", c.c_uint64), ("register", c.c_uint32), ("scope", c.c_uint32), ("tag", c.c_uint32), ("name_len", c.c_uint32), ("max", c.c_uint32), ("name", c.c_char * 1024)]

class Line(c.Structure):
    _fields_ = [("size", c.c_uint32), ("key", c.c_void_p), ("number", c.c_uint32), ("file", c.c_char_p), ("address", c.c_uint64)]

def main(diary, folder):
    d, me, base = c.WinDLL("dbghelp"), c.c_void_p(0x5757), 0x10000000
    d.SymLoadModuleEx.restype = c.c_uint64
    d.SymLoadModuleEx.argtypes = [c.c_void_p, c.c_void_p, c.c_char_p, c.c_char_p, c.c_uint64, c.c_uint32, c.c_void_p, c.c_uint32]
    d.SymFromAddr.argtypes = [c.c_void_p, c.c_uint64, c.POINTER(c.c_uint64), c.POINTER(Symbol)]
    d.SymGetLineFromAddr64.argtypes = [c.c_void_p, c.c_uint64, c.POINTER(c.c_uint32), c.POINTER(Line)]
    d.SymSetOptions(0x12)  # names in full, lines too
    if not d.SymInitialize(me, os.fsencode(folder), False): sys.exit("dbghelp does not start")
    loaded = {}

    def name(m):
        file, offset = m.group(1), int(m.group(2), 16)
        path = os.path.join(folder, file)
        if file not in loaded:
            loaded[file] = d.SymLoadModuleEx(me, None, os.fsencode(path), None, base * (len(loaded) + 1), 0, None, 0) if os.path.exists(path) else 0
        if not loaded[file]: return m.group(0)
        at, far, near = loaded[file] + offset, c.c_uint64(), c.c_uint32()
        s = Symbol(size=88, max=1000)
        if not d.SymFromAddr(me, at, c.byref(far), c.byref(s)): return m.group(0)
        l = Line(size=c.sizeof(Line))
        where = f" ({os.path.basename(os.fsdecode(l.file))}:{l.number})" if d.SymGetLineFromAddr64(me, at, c.byref(near), c.byref(l)) else ""
        return f"\n        {s.name.decode(errors='replace')}+{far.value}{where}"

    for one in open(diary, encoding="utf-8", errors="replace"):
        if re.search(r"\+0x[0-9a-f]+", one): print(re.sub(r"([\w.\-]+)\+0x([0-9a-f]+)", name, one.rstrip()))

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])
