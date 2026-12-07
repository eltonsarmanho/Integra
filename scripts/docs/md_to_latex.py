#!/usr/bin/env python3
"""Converte um trecho de documento Markdown (fonte de verdade) em LaTeX para o relatório.

Uso: python3 scripts/docs/md_to_latex.py <arquivo.md> [--from-heading N] [--shift K] > saida.tex
  --from-heading N : descarta o conteúdo antes do N-ésimo título '##'/'###' (padrão: 1; 0 = manter tudo)
  --lines INI:FIM  : usa apenas esse intervalo de linhas
  --shift K        : desloca níveis de título (padrão: -1 → '##' vira \\section)
  --wide           : o trecho já está em paisagem no capítulo (larguras calculadas para 24,7 cm)
  --landscape-from N : gira a página para tabelas com N ou mais colunas
  --figure CAMINHO : figura TikZ (sem .tex) que substitui o próximo bloco Mermaid; repetível
Tabelas viram longtable em estilo booktabs; blocos de código viram listings.
"""
import argparse
import hashlib
import re
import subprocess
import sys


CHAR_CM = 0.175                 # largura média de um caractere em \footnotesize
LINE_CM = {False: 16.0, True: 24.7}  # largura útil: retrato / paisagem (A4, margens 2,5 cm)
SEP_CM = 0.21                   # 2\tabcolsep entre colunas


REQ_ID = re.compile(r"\b[A-Z]{1,6}(?:-[A-Z]{1,6})?-[A-Z]?\d+\b")  # SQL-C01, OQ-LGPD-04, RS-15


def token_width(cell: str) -> int:
    """Largura (em caracteres médios) do maior trecho que o LaTeX não consegue quebrar na célula."""
    plain = re.sub(r"`[^`]*`", " ", cell).replace("*", "")
    ids = [f"({x})" for x in REQ_ID.findall(plain)]  # ID nunca é partido no hífen e costuma vir entre parênteses
    tokens = ids + re.split(r"[\s/\-_→]+", REQ_ID.sub(" ", plain))
    for code in re.findall(r"`([^`]*)`", cell):  # código quebra também em "_", "." e parênteses
        tokens += re.split(r"[\s/_.,;:()+\-]+", code)
    # maiúsculas e dígitos são mais largos que a média
    return round(max(sum(1.35 if c.isupper() else 1.1 if c.isdigit() else 1 for c in t) for t in tokens))


def md_tables(md: str) -> list[list[tuple[int, int]]]:
    """Para cada tabela Markdown, (maior trecho inquebrável, comprimento típico) de cada coluna."""
    tables, block = [], []
    for line in md.splitlines() + [""]:
        if line.lstrip().startswith("|"):
            block.append(line)
            continue
        if len(block) >= 2 and re.match(r"^\s*\|?\s*:?-{3,}", block[1]):
            rows = [[c.strip() for c in re.split(r"(?<!\\)\|", r.strip().strip("|"))]
                    for r in block if not re.match(r"^\s*\|?\s*:?-{3,}", r)]
            n = len(rows[0])
            cols = []
            for i in range(n):
                cells = [r[i] if i < len(r) else "" for r in rows]
                token = max(map(token_width, cells))
                token = max(token, round(1.15 * token_width(cells[0])))  # cabeçalho em negrito
                lens = sorted(len(re.sub(r"[`*]", "", c)) for c in cells)
                cols.append((min(token, 17), lens[int(0.85 * (len(lens) - 1))]))  # percentil 85
            tables.append(cols)
        block = []
    return tables


def column_fractions(cols: list[tuple[int, int]], wide: bool) -> list[float]:
    """Cada coluna recebe o mínimo para não partir palavras; a sobra vai para as de mais texto."""
    usable = LINE_CM[wide] - SEP_CM * (len(cols) - 1)
    mins = [token * CHAR_CM + 0.3 for token, _ in cols]
    extra = usable - sum(mins)
    if extra <= 0:
        widths = mins
    else:
        want = [max(typical * CHAR_CM - m, 0) ** 0.75 for (_, typical), m in zip(cols, mins)]
        if not sum(want):
            want = mins
        widths = [m + extra * w / sum(want) for m, w in zip(mins, want)]
    return [w / sum(widths) for w in widths]


def style_table(table: str, cols: list[tuple[int, int]], wide: bool) -> str:
    """Estilo booktabs: larguras que somam exatamente \\linewidth, cabeçalho em negrito, respiro entre linhas."""
    n = len(cols)
    spec = "".join(
        r">{\RaggedRight\arraybackslash}p{(\linewidth - %d\tabcolsep) * \real{%.4f}}" % (2 * (n - 1), f)
        for f in column_fractions(cols, wide))
    table = re.sub(r"\\begin\{longtable\}\[\]\{@\{\}.*?@\{\}\}",
                   lambda _: r"\begin{longtable}[]{@{}" + spec + "@{}}", table, count=1, flags=re.S)

    def bold_header(m: re.Match) -> str:
        cells = re.split(r"(?<!\\)&", m.group(2))
        return m.group(1) + "&".join(r"\bfseries " + c.lstrip() for c in cells) + m.group(3)

    table = re.sub(r"(\\toprule\\noalign\{\}\n)(.*?)(\\\\\n\\midrule)", bold_header, table, flags=re.S)
    table = re.sub(r"\\_(?!\\allowbreak)", r"\\_\\allowbreak{}", table)
    # "/" em texto corrido também vira ponto de quebra (código e URLs já quebram sozinhos)
    parts = re.split(r"(\\(?:caminho|url|href)\{(?:[^{}]|\{[^{}]*\})*\})", table)
    table = "".join(x if i % 2 else re.sub(r"(/|→)(?!\\allowbreak)", r"\1\\allowbreak{}", x) for i, x in enumerate(parts))
    parts = re.split(r"(\\(?:caminho|url|href|label)\{(?:[^{}]|\{[^{}]*\})*\})", table)
    table = "".join(x if i % 2 else REQ_ID.sub(r"\\mbox{\g<0>}", x) for i, x in enumerate(parts))
    head, sep, body = table.partition("\\endlastfoot\n")
    if sep:
        rows, end, tail = body.rpartition(r"\end{longtable}")
        parts = rows.split("\\\\\n")
        rows = "\\\\\n\\addlinespace[3pt]\n".join(parts[:-1]) + "\\\\\n" + parts[-1] if len(parts) > 1 else rows
        table = head + sep + rows + end + tail
    return table


def style_tables(tex: str, tables: list, wide: bool, landscape_from: int) -> str:
    """Aplica o estilo a cada longtable; tabelas com muitas colunas vão para páginas em paisagem."""
    chunks = re.split(r"(\{\\def\\LTcaptype\{none\}.*?\\end\{longtable\}\n\})", tex, flags=re.S)
    out, it = "", iter(tables)
    for chunk in chunks:
        if not chunk.startswith(r"{\def\LTcaptype"):
            out += chunk
            continue
        cols = next(it)
        rotate = bool(landscape_from) and len(cols) >= landscape_from
        chunk = style_table(chunk, cols, wide or rotate)
        if rotate:  # leva junto o título imediatamente anterior, para não ficar órfão
            heads = list(re.finditer(r"^\\(?:sub)*section\{", out, flags=re.M))
            cut = heads[-1].start() if heads else len(out)
            out = out[:cut] + "\\begin{landscape}\n" + out[cut:] + chunk + "\n\\end{landscape}"
        else:
            out += chunk
    return out


def swap_mermaid(md: str, figures: list[str]) -> str:
    """Troca cada bloco Mermaid por um marcador; a figura TikZ guarda o hash do bloco que ela redesenha."""
    pending = list(figures)

    def swap(m: re.Match) -> str:
        sha = hashlib.sha256(m.group(1).strip().encode()).hexdigest()[:12]
        if not pending:
            sys.exit(f"ERRO: bloco Mermaid sem figura TikZ (--figure); hash {sha}")
        path = pending.pop(0)
        if f"mermaid-sha: {sha}" not in open(path + ".tex", encoding="utf-8").read():
            sys.exit(f"ERRO: {path}.tex está desatualizada; redesenhe e registre 'mermaid-sha: {sha}'")
        return f"MERMAIDFIG{len(figures) - len(pending) - 1}\n"

    return re.sub(r"^```mermaid\n(.*?)^```\n", swap, md, flags=re.M | re.S)


UNESC = {r"\_": "_", r"\&": "&", r"\{": "{", r"\}": "}", r"\$": "$", r"\%": "%", r"\#": "#",
         r"\^": "^", r"\textasciicircum{}": "^", r"\textasciitilde{}": "~", r"\~{}": "~", r"\textbackslash{}": "\\"}
TEX_ESC = [("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"), ("#", r"\#"),
           ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\textasciitilde{}"), ("^", r"\textasciicircum{}")]


def tex_escape(raw: str) -> str:
    out = []
    for ch in raw:
        for a, b in TEX_ESC:
            if ch == a:
                ch = b
                break
        out.append(ch)
    return "".join(out)


def inline_code(m: re.Match) -> str:
    """Código inline quebrável (\\caminho, baseado em url) quando seguro; senão \\texttt escapado."""
    raw = m.group(2)
    for a, b in UNESC.items():
        raw = raw.replace(a, b)
    if re.search(r"[\\%#~^$]", raw) or raw.count("{") != raw.count("}"):
        return r"\texttt{" + tex_escape(raw) + "}"
    return r"\caminho{" + raw + "}"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("md")
    ap.add_argument("--from-heading", type=int, default=1)
    ap.add_argument("--shift", type=int, default=-1)
    ap.add_argument("--lines", help="intervalo de linhas INI:FIM (1-based, inclusivo) aplicado antes de --from-heading")
    ap.add_argument("--wide", action="store_true")
    ap.add_argument("--landscape-from", type=int, default=0)
    ap.add_argument("--figure", action="append", default=[])
    a = ap.parse_args()
    text = open(a.md, encoding="utf-8").read()
    if a.lines:
        ini, fim = (int(x) for x in a.lines.split(":"))
        text = "\n".join(text.splitlines()[ini - 1:fim]) + "\n"
    starts = [m.start() for m in re.finditer(r"^#{2,3} ", text, flags=re.M)]
    if starts and a.from_heading >= 1:
        text = text[starts[a.from_heading - 1]:]
    tables = md_tables(text)
    text = swap_mermaid(text, a.figure)
    tex = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "latex", "--listings", f"--shift-heading-level-by={a.shift}"],
        input=text, capture_output=True, text=True, check=True).stdout
    for i, path in enumerate(a.figure):
        tex = tex.replace(f"MERMAIDFIG{i}", rf"\input{{{path}}}")
    # numeração vem do LaTeX: remove "5.9 " de títulos (inclusive dentro de \texorpdfstring)
    tex = re.sub(r"((?:\\(?:sub)*section|\\texorpdfstring)\{|\}\{)\d+(?:\.\d+)*\.?\s+", r"\1", tex)
    # código inline: \passthrough{\lstinline!x!} (pandoc --listings) -> \texttt{x} quebrável
    tex = re.sub(r"\\passthrough\{\\lstinline(.)(.*?)\1\}", inline_code, tex)
    # \texttt quebrável: permite quebra após ".", "_" e "/" (identificadores longos em títulos e células)
    tex = re.sub(r"\\texttt\{((?:[^{}]|\{\})*)\}",
                 lambda m: r"\texttt{" + re.sub(r"(\\_|\.|/)", r"\1\\allowbreak{}", m.group(1)) + "}", tex)
    tex = style_tables(tex, tables, a.wide, a.landscape_from)
    # título não fica sozinho no pé da página quando a tabela seguinte não cabe
    tex = re.sub(r"(?m)^(\\(?:sub)+section\{)", r"\\Needspace{8\\baselineskip}\n\1", tex)
    tex = tex.replace(r"\label{", r"\label{md-")  # evita colisão de rótulos entre documentos
    print(f"% GERADO de {a.md} por scripts/docs/md_to_latex.py — não editar à mão.")
    print(tex)


if __name__ == "__main__":
    main()
