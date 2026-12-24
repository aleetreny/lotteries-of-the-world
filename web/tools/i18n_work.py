"""Traducción de los textos del archivo al español, por lotes.

  collect_texts.py            reúne los originales en i18n/src.json
  i18n_work.py split          deja en i18n/work/in/NN.json los que faltan: {huella: inglés}
  (un traductor escribe i18n/work/out/NN.json: {huella: español})
  i18n_work.py merge          revisa y une todo en i18n/es.json
Las correcciones a mano van en i18n/es_fixes.json, que manda sobre es.json.
"""
import json, re, sys
from pathlib import Path
D = Path(__file__).parent / "i18n"; I, O = D / "work/in", D / "work/out"
rd = lambda p: json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
wr = lambda p, o: p.write_text(json.dumps(o, ensure_ascii=False, indent=0), encoding="utf-8")
def digits(s): return sorted(re.sub(r"\D", "", x).lstrip("0") for x in re.findall(r"\d[\d.,\u202f ]*\d|\d", s))
def check(en, es):
    if not es or not es.strip(): return "vacío"
    if len(es) < len(en) * .55 or len(es) > len(en) * 2.2 + 30: return "longitud"
    a = set(re.findall(r"\d+", en)); b = set(re.findall(r"\d+", es)); lost = [x for x in a if x not in b and len(x) == 4 and x[0] in "12"]
    if lost: return f"faltan años {lost}"
    if re.search(r"\b(the|and|with|which|draws?|was|were)\b", es) and not re.search(r"\b(the|and|with)\b", re.sub(r"['\"«“‘(].*?['\"»”’)]", "", en)) is None and len(re.findall(r"\b(the|and|with|which|was|were|of|from)\b", es)) > 3: return "sigue en inglés"
if sys.argv[1] == "split":
    src, done = rd(D / "src.json"), {**rd(D / "es.json"), **rd(D / "es_fixes.json")}; order = json.loads((D / "order.json").read_text()) if (D / "order.json").exists() else list(src)
    I.mkdir(parents=True, exist_ok=True); O.mkdir(parents=True, exist_ok=True); [p.unlink() for p in I.glob("*.json")]
    part, size, n = {}, 0, 0
    for k in order:
        if k in done or k not in src: continue
        part[k] = src[k]; size += len(src[k])
        if size > 20000: n += 1; wr(I / f"{n:02}.json", part); part, size = {}, 0
    if part: n += 1; wr(I / f"{n:02}.json", part)
    print(n, "lotes")
else:
    src, es, bad = rd(D / "src.json"), rd(D / "es.json"), {}
    for p in sorted(O.glob("*.json")):
        try: got = json.loads(p.read_text(encoding="utf-8"))
        except Exception as e: print(p.name, "no es JSON válido:", e); continue
        for k, v in got.items():
            if k not in src: continue
            e = check(src[k], v)
            if e: bad[k] = (p.name, e, src[k][:90], (v or "")[:90])
            if e not in ("vacío", "sigue en inglés"): es[k] = v.strip()
    wr(D / "es.json", dict(sorted(es.items()))); print(len(es), "de", len(src), "traducidos;", len(bad), "para revisar")
    for k, b in list(bad.items())[:60]: print(k, *b, sep=" | ")
