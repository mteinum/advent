# Liten S-uttrykk-leser og -skriver for KiCad-filer.
import re


class Q(str):
    """En streng som skal skrives med anførselstegn."""


_TOK = re.compile(r'\s*(?:(\()|(\))|"((?:[^"\\]|\\.)*)"|([^\s()"]+))', re.S)


def parse(text):
    stack, cur = [], []
    for m in _TOK.finditer(text):
        lp, rp, qs, atom = m.groups()
        if lp:
            stack.append(cur)
            cur = []
        elif rp:
            done = cur
            cur = stack.pop()
            cur.append(done)
        elif qs is not None:
            cur.append(Q(qs.replace('\\"', '"').replace("\\\\", "\\")))
        elif atom is not None:
            cur.append(atom)
    return cur[0]


def dump(x, ind=0):
    if isinstance(x, list):
        if not any(isinstance(c, list) for c in x):
            return "(" + " ".join(dump(c) for c in x) + ")"
        head = []
        i = 0
        while i < len(x) and not isinstance(x[i], list):
            head.append(dump(x[i]))
            i += 1
        pad = "\t" * (ind + 1)
        body = "".join("\n" + pad + dump(c, ind + 1) for c in x[i:])
        return "(" + " ".join(head) + body + "\n" + "\t" * ind + ")"
    if isinstance(x, Q):
        return '"' + x.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
    if isinstance(x, float):
        s = f"{x:.4f}".rstrip("0").rstrip(".")
        return "0" if s in ("-0", "") else s
    return str(x)


def find(x, key):
    return [c for c in x if isinstance(c, list) and c and c[0] == key]


def first(x, key):
    r = find(x, key)
    return r[0] if r else None
