"""Fails if a WWT("...")/WWF("...") literal in the game code has no row in WWText.cpp.  Run: python3 Tools/check_text.py"""
import glob, os, re, sys
src = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "Source", "Wildworks")
lit = r'TEXT\("((?:[^"\\]|\\.)*)"\)'
table = set(re.findall(r'\{ ' + lit + ',', open(os.path.join(src, "WWText.cpp"), encoding="utf-8").read()))
missing = set()
for f in glob.glob(os.path.join(src, "*.cpp")):
    if f.endswith("WWText.cpp"): continue
    code = open(f, encoding="utf-8").read()
    for call in re.finditer(r'WW[TF]\(', code):
        # every literal inside the call's first argument (covers  cond ? TEXT("a") : TEXT("b"))
        depth, i = 1, call.end()
        while depth and i < len(code):
            depth += (code[i] == '(') - (code[i] == ')')
            if depth == 1 and code[i] == ',': break
            i += 1
        arg = code[call.end():i]
        if "WWT(" in arg or "WWF(" in arg: continue  # the nested call is checked by itself
        missing |= {t for t in re.findall(lit, arg) if t not in table}
print("\n".join("MISSING: " + m for m in sorted(missing)) or f"text ok ({len(table)} rows)")
sys.exit(1 if missing else 0)
