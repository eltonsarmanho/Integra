# ADR-0009 — Agregados com proteção contra reidentificação

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07 · Revisado em 2026-12-11 (PRD 2.3 US7.1, ADR-0012)

## Decisão
O papel Empresa só lê **indicadores pré-computados** por job, nunca consulta livre. Regras: limiar **fixo n ≥ 10** (PRD US7.1, que encerra a OQ-PRIV-01). Recortes que resultariam em grupo menor são bloqueados e auditados (`aggregate_scope_blocked`), não apenas exibidos vazios. O acesso ao painel exige Termo de Compromisso vigente (ADR-0012); supressão primária de células < k e **supressão complementar** para impedir dedução por subtração (totais × subgrupos); recortes por setor somente se todos os setores do recorte ≥ k; sem filtros arbitrários combináveis; períodos fixos (semana/ciclo) para impedir diferenças entre janelas sobrepostas; contagens arredondadas (base 5) para alcance/adesão; comparações T0–T1 apenas para coortes ≥ k nos dois tempos. Todo acesso auditado.
