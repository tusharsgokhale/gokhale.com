"""Devanagari (Marathi) -> readable Latin. Known names come from NAMES; others use a simple rule-based fallback."""
import json, re
from pathlib import Path

NAMES = json.loads((Path(__file__).parent / "names.json").read_text(encoding="utf-8"))

V = {'अ':'a','आ':'a','इ':'i','ई':'i','उ':'u','ऊ':'u','ऋ':'ru','ए':'e','ऐ':'ai','ओ':'o','औ':'au','ऑ':'o','अं':'an'}
M = {'ा':'a','ि':'i','ी':'i','ु':'u','ू':'u','ृ':'ru','े':'e','ै':'ai','ो':'o','ौ':'au','ॉ':'o','ॅ':'e'}
C = {'क':'k','ख':'kh','ग':'g','घ':'gh','ङ':'n','च':'ch','छ':'chh','ज':'j','झ':'jh','ञ':'n','ट':'t','ठ':'th','ड':'d','ढ':'dh','ण':'n',
     'त':'t','थ':'th','द':'d','ध':'dh','न':'n','प':'p','फ':'ph','ब':'b','भ':'bh','म':'m','य':'y','र':'r','ल':'l','ळ':'l','व':'v',
     'श':'sh','ष':'sh','स':'s','ह':'h','क्ष':'ksh','ज्ञ':'dny'}
DIG = str.maketrans('०१२३४५६७८९', '0123456789')


def _word(w):
    if w in NAMES:
        return NAMES[w]
    w = w.replace('क्ष', '\x01').replace('ज्ञ', '\x02')
    out, i, n = [], 0, len(w)
    while i < n:
        ch = w[i]
        cons = {'\x01': 'ksh', '\x02': 'dny'}.get(ch) or C.get(ch)
        if cons:
            nxt = w[i + 1] if i + 1 < n else ''
            if nxt == '्':
                out.append(cons); i += 2; continue
            if nxt in M:
                out.append(cons + M[nxt]); i += 2; continue
            out.append(cons + 'a'); i += 1; continue
        if ch in V:
            out.append(V[ch])
        elif ch in 'ंँ':
            out.append('n')
        elif ch == 'ः':
            out.append('h')
        elif ch == '़':
            pass
        else:
            out.append(ch.translate(DIG))
        i += 1
    s = ''.join(out)
    if len(s) > 2 and s.endswith('a') and not s.endswith('aa') and w[-1] in C or w[-1] in '\x01\x02':
        s = s[:-1]
    return s[:1].upper() + s[1:] if s else s


def tr(text):
    if not text:
        return text
    if text in NAMES:
        return NAMES[text]
    return re.sub(r'[ऀ-ॿ\x01\x02]+', lambda m: _word(m.group(0)), text)
