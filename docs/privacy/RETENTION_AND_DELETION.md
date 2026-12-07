# Retenção, Bloqueio, Anonimização e Eliminação no INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Natureza | **PROPOSTA técnica**. Todos os prazos dependem de validação jurídica (OQ-LGPD-04, OQ-LGPD-07) |
| Implementação | TDD-003 §5.10 (`privacy.retention_policy`, job `retention_sweeper`, `privacy.erasure_ledger`) |

## 1. Princípios
1. Prazo por categoria, configurado em tabela versionada (não em código espalhado). Qualquer mudança exige PR e aprovação do DPO.
2. Ação explícita por categoria: **ELIMINAR**, **ANONIMIZAR** (só após teste de reidentificação) ou **BLOQUEAR** (indisponível para uso operacional, com acesso auditado e só para defesa/obrigação legal).
3. Sem `ON DELETE CASCADE` sobre evidências (consentimento, auditoria, DSR), conforme SQL-A07.
4. Eliminação de identidade = apagar linhas do cofre (DEK destruída → crypto-shredding). Dados pseudonimizados restantes perdem o vínculo direto, mas **não** viram anônimos automaticamente.
5. Toda execução do sweeper registra contagens por categoria na auditoria (sem conteúdo). O modo dry-run é obrigatório na primeira execução de cada política.

## 2. Tabela de retenção [PROPOSTA]

Marcos: **FC** = fim do ciclo do participante (T1 ou data de término), **FT** = fim do tratamento (saída, eliminação ou fim do programa) e **FCT** = fim do contrato com a empresa.

| Categoria | Prazo proposto | Ação ao fim | Justificativa técnica | Validar |
|---|---|---|---|---|
| Convites não aceitos (telefone cifrado + HMAC) | 30 dias após fechamento da janela de adesão | ELIMINAR | Sem relação com o titular | Jurídico |
| Identidade do participante (telefone, apelido) | FC + 90 dias (DSR/encerramento) ou imediato em pedido de eliminação | ELIMINAR (crypto-shredding) | Contato não necessário após o ciclo | Jurídico |
| `participant_ref` (mapeamento) | igual à identidade | ELIMINAR | | |
| Lista de supressão (HMAC) | FCT | ELIMINAR | Não reabordar quem recusou | OQ-LGPD-13 |
| Respostas Scan/Epworth, check-ins, experimentos | FC + 12 meses | ANONIMIZAR (agregados por faixa, sem datas exatas) ou ELIMINAR | Comparações T0–T1 e relatório do piloto | Jurídico + Científico |
| Comentários livres | FC + 90 dias | ELIMINAR | Alto risco de reidentificação | Jurídico |
| Insights individuais | 90 dias (recalculáveis) | ELIMINAR | Derivados | — |
| Eventos de safety e encaminhamentos | 5 anos após o evento | BLOQUEAR após FC + 90 dias e ELIMINAR ao fim | Responsabilização por orientação dada | Jurídico + Científico (OQ-LGPD-12) |
| Grants/justificativas assistenciais | 5 anos | ELIMINAR | Responsabilização | Jurídico |
| Eventos de consentimento | FT + 5 anos | BLOQUEAR após FT e ELIMINAR ao fim | Demonstrar consentimento | Jurídico |
| Pedidos de titular (DSR) | 5 anos após conclusão | ELIMINAR | Demonstrar atendimento | Jurídico |
| Indicadores agregados publicados | FCT + 5 anos | ELIMINAR | Contratual | OQ-LGPD-11 |
| Eventos de analytics (pseudônimo) | 12 meses | ANONIMIZAR (agregar) | Métricas de produto | — |
| Registro de interação IA (sem texto) | 12 meses | ELIMINAR | US8.2 | — |
| Empresa (dados cadastrais), aceites contratuais | FCT + 5 anos | ELIMINAR | Contratual | Jurídico |
| Contatos da empresa (pessoas) | FCT + 2 anos | ELIMINAR | | Jurídico |
| Usuários do painel | Desativação + 2 anos (metadados), com credenciais eliminadas na desativação | ELIMINAR | | — |
| Trilha de auditoria | 5 anos | ELIMINAR (por partição) | Responsabilização | Jurídico |
| Log de segurança (inclui IP de admin) | 90 dias | ELIMINAR | Detecção de incidentes | Jurídico (registros de acesso a aplicações, com aplicabilidade a validar) |
| Logs de aplicação (sem PII) | 30 dias | ELIMINAR | Diagnóstico | — |
| Sessões | 30 dias após expiração | ELIMINAR | | — |
| Idempotency keys | 24 h (+7 d purge) | ELIMINAR | ADR-0004 | — |
| Outbox | 30 dias após entrega | ELIMINAR | ADR-0005 | — |
| Rascunhos (servidor) | 7 dias | ELIMINAR | PROT-D-01 substituído | — |
| Backups | 7 diários + 4 semanais + 3 mensais (≈ 90 dias) | Expiração no destino | RPO/RTO (RNF-08) | Jurídico + TI |
| Ledger de eliminação | backup mais antigo + 30 dias | ELIMINAR | Reaplicar eliminações | — |

## 3. Mecanismos

| Mecanismo | Uso | Detalhe |
|---|---|---|
| Eliminação | Padrão | `DELETE` por caso de uso. Cofre: destrói DEK + linha. Partições antigas: `DROP PARTITION` por `integra_owner`, auditado |
| Bloqueio | Evidências após FT | Flag `blocked_at` + RLS que oculta de `integra_app`. Leitura só por papel de DPO com justificativa |
| Anonimização | Pesquisa/relatório | Remover `participant_id`, generalizar datas (semana/mês), faixas em vez de valores, k ≥ 10 por combinação de quase-identificadores (setor, turno, faixa etária). Teste de reidentificação documentado antes de rotular como anônimo |
| Crypto-shredding | Identidade | Possível porque cada participante tem DEK própria |

## 4. Revogação e saída (proposta para OQ-LGPD-07)

| Momento | Efeito proposto |
|---|---|
| Imediato (mesma transação) | Gate bloqueia novas coletas/leituras, lembretes cancelados, evento `participant.withdrawn` |
| Agregados | Participante excluído de períodos **futuros**. Os snapshots já publicados não são recalculados (evita ataque A4), a validar |
| Dados já coletados | Opção A (proposta padrão): eliminar identidade em 30 dias e respostas em 30 dias, salvo pedido de manter para pesquisa (`research.secondary`). Opção B: bloquear até FC + 12 meses. **Decisão do jurídico** |
| Evidências | Consentimento, DSR e auditoria mantidos (BLOQUEADOS) pelos prazos da tabela |
| Lista de supressão | HMAC mantido para não reabordar (OQ-LGPD-13) |

## 5. Backups
- Dados eliminados permanecem em backups até a expiração (≤ ≈ 90 dias), e isso deve constar no aviso ao titular [a validar].
- Backups não são editados. Ao **restaurar**, o procedimento reaplica `privacy.erasure_ledger` antes de liberar o banco ao tráfego (passo obrigatório do runbook).
- Chave de restore separada da chave de cifragem do cofre. Um backup sem KEK não expõe identidade.
- Teste de restore mensal em ambiente isolado com destruição do ambiente ao final.

## 6. Exceções legais (a validar pelo jurídico)
| Exceção | Efeito |
|---|---|
| Cumprimento de obrigação legal/regulatória | Mantém categoria específica, bloqueada |
| Exercício regular de direitos em processo | Retenção suspensa por *legal hold* registrado (quem, motivo, escopo, revisão a cada 6 meses) |
| Uso exclusivo do controlador com dados anonimizados | Permitido após anonimização validada |
| Estudo por órgão de pesquisa | Só com decisão específica (OQ-LGPD-10) |

Hipóteses de conservação após o término do tratamento estão previstas na LGPD (art. 16). O enquadramento de cada categoria cabe ao jurídico.
