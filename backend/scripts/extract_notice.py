"""Extrai os textos das 8 etapas do Termo do protótipo V2 para seeds/notice_v1.json.

Uso: python scripts/extract_notice.py ../Doc/Rascunho/V2/0_termo_consentimento.html seeds/notice_v1.json
Texto simples, sem HTML. A versão aprovada (CONF-22) substitui este rascunho antes da publicação.
"""
import json
import re
import sys
from html.parser import HTMLParser


class P(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.steps, self.cur, self.mode, self.buf = {}, None, None, []
        self.depth_details = 0

    def _flush(self):
        text = re.sub(r"[ \t]+", " ", "".join(self.buf)).strip()
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        if self.cur and self.mode:
            self.steps[self.cur][self.mode] = (self.steps[self.cur].get(self.mode, "") + text).strip()
        self.buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "section" and "step-card" in (a.get("class") or "") and a.get("data-step"):
            self._flush()
            self.cur = int(a["data-step"])
            self.steps[self.cur] = {}
            self.mode = None
        elif self.cur and tag == "h2" and "step-title" in (a.get("class") or ""):
            self._flush(); self.mode = "title"
        elif self.cur and tag == "details":
            self._flush(); self.mode = "body"; self.depth_details += 1
        elif self.cur and tag == "summary":
            self.mode = "_skip"
        elif tag in ("p", "li", "br", "div", "h3") and self.cur:
            self.buf.append("\n")

    def handle_endtag(self, tag):
        if self.cur and tag == "h2":
            self._flush(); self.mode = "summary"
        elif tag == "summary":
            self.buf = []; self.mode = "body"
        elif tag == "details":
            self._flush(); self.mode = None
        elif tag == "section":
            self._flush(); self.cur = None; self.mode = None

    def handle_data(self, d):
        if self.cur and self.mode and self.mode != "_skip":
            self.buf.append(d)


html = open(sys.argv[1], encoding="utf-8").read()
p = P(); p.feed(html)
def clean(t):
    return re.sub(r"(^|\n)MIA(?=[A-ZÀ-Ú])", r"\1", t)


steps = [{"step": n, "title": s.get("title", ""), "summary": clean(s.get("summary", "")), "body": s.get("body", "")}
         for n, s in sorted(p.steps.items())]
assert len(steps) == 8, len(steps)
json.dump({"source": "Doc/Rascunho/V2/0_termo_consentimento.html", "steps": steps},
          open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print([(s["step"], len(s["summary"]), len(s["body"])) for s in steps])
