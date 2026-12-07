#!/usr/bin/env python3
"""Gera o Apêndice B (catálogo de endpoints) a partir de docs/api/openapi.yaml.

O OpenAPI é a fonte de verdade do contrato (ADR-0008); este script evita cópia manual.
Uso: python3 scripts/docs/openapi_to_latex.py docs/api/openapi.yaml > docs/report/appendices/B-catalogo-endpoints.tex
"""
import sys

import yaml

METHODS = ("get", "post", "put", "patch", "delete")
PREFIX = "/api/v1/integrations/whatsapp"


def tex(s: str) -> str:
    for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("$", r"\$"),
                 ("#", r"\#"), ("_", r"\_"), ("{", r"\{"), ("}", r"\}"), ("~", r"\~{}"), ("^", r"\^{}")):
        s = s.replace(a, b)
    return s


def main(path: str) -> None:
    spec = yaml.safe_load(open(path, encoding="utf-8"))
    info = spec["info"]
    header = r"\toprule " + " & ".join(rf"\textbf{{{h}}}" for h in ("Método", "Caminho", "Scope", "Idem.", "Respostas")) + r" \\ \midrule"
    out = [
        r"\chapter{Catálogo de Endpoints}\label{ap:endpoints}",
        rf"Gerado automaticamente de \caminho{{docs/api/openapi.yaml}} (OpenAPI {spec['openapi']}, versão "
        rf"{tex(str(info['version']))}, status {tex(str(info.get('x-status', 'N/D')))}). "
        rf"Prefixo \texttt{{…/wa}} = \caminho{{{PREFIX}}}. Idem.\ = exige \texttt{{Idempotency-Key}}. "
        r"Detalhes de schemas, exemplos e descrições estão no próprio OpenAPI.",
        "",
        r"{\footnotesize",
        r"\setlength{\tabcolsep}{4pt}",
        r"\begin{xltabular}{\linewidth}{@{}L{1.5cm}YL{3.1cm}L{0.9cm}L{2.9cm}@{}}",
        r"\caption{Operações da Integration API v1}\label{tab:endpoints}\\",
        header + r"\endfirsthead",
        header + r"\endhead",
        r"\bottomrule\endlastfoot",
    ]
    for p, item in spec["paths"].items():
        for m in METHODS:
            op = item.get(m)
            if not op:
                continue
            scopes = [s for req in op.get("security", []) for v in req.values() for s in v] or ["---"]
            params = [x.get("$ref", "") + x.get("name", "") for x in op.get("parameters", []) + item.get("parameters", [])]
            idem = "sim" if any("Idempotency" in x for x in params) else "---"
            short = p.replace(PREFIX, "…/wa")
            codes = ", ".join(op.get("responses", {}).keys())
            out.append(rf"\texttt{{{m.upper()}}} & \caminho{{{short}}}\newline{{\scriptsize {tex(op.get('summary', ''))}}} & "
                       rf"\caminho{{{' '.join(scopes)}}} & {idem} & {codes} \\\addlinespace[2pt]")
    out += [r"\end{xltabular}}", ""]
    print("\n".join(out))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/api/openapi.yaml")
