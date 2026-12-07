# ADR-0009 — Agregados com proteção contra reidentificação

Status: PROPOSED · 2026-12-07

## Decisão
O papel Empresa só lê **indicadores pré-computados** por job, nunca consulta livre. Regras: limiar `k` configurável por campanha (default proposto 10, mínimo absoluto 5 — OQ-PRIV-01); supressão primária de células < k e **supressão complementar** para impedir dedução por subtração (totais × subgrupos); recortes por setor somente se todos os setores do recorte ≥ k; sem filtros arbitrários combináveis; períodos fixos (semana/ciclo) para impedir diferenças entre janelas sobrepostas; contagens arredondadas (base 5) para alcance/adesão; comparações T0–T1 apenas para coortes ≥ k nos dois tempos. Todo acesso auditado.
