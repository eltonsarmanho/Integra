# Retenção, Bloqueio, Anonimização e Eliminação no INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW · Data: 2026-12-11 |
| Natureza | **PROPOSTA técnica da operadora**. A decisão sobre prazos cabe à controladora (empresa contratante) com o DPO indicado por ela. Todos os prazos dependem de validação jurídica (OQ-LGPD-04, OQ-LGPD-07, OQ-LGPD-19) |
| Regra do PRD 2.3 | Ciclo do piloto inicialmente de 30 dias, extensível até 12 semanas, com exclusão ou anonimização conforme o RIPD e manutenção apenas de séries agregadas para o PGR (NR-1) (§6.1, etapa 8). A duração por campanha fica limitada a 84 dias até a decisão de CONF-25 |
| Implementação | TDD-003 §5.10 (`privacy.retention_policy`, job `retention_sweeper`, `privacy.erasure_ledger`) |

## 1. Princípios
1. Prazo por categoria, configurado em tabela versionada e não em código espalhado. Qualquer mudança exige PR e aprovação do DPO da controladora.
2. Ação explícita por categoria: **ELIMINAR**, **ANONIMIZAR** (só depois de teste de reidentificação) ou **BLOQUEAR** (indisponível para uso operacional, com acesso auditado e só para defesa ou obrigação legal).
3. Sem `ON DELETE CASCADE` sobre evidências (consentimento, comprovante, Termo de Compromisso, eventos de acesso, auditoria, pedidos de titular), conforme SQL-A07 e SQL2.
4. Eliminação de identidade significa apagar as linhas do cofre (CPF e telefone) e destruir a DEK (crypto-shredding). Os dados pseudonimizados restantes perdem o vínculo direto, mas **não** se tornam anônimos automaticamente.
5. Toda execução do sweeper registra na auditoria as contagens por categoria, sem conteúdo. O modo dry-run é obrigatório na primeira execução de cada política.
6. Depois do ciclo, a controladora recebe apenas séries agregadas (n ≥ 10) para o PGR. Nenhum dado individual é devolvido ou entregue à empresa no encerramento.

## 2. Tabela de retenção [PROPOSTA]

Marcos: **FC** = fim do ciclo do participante (T1 ou data de término, no máximo 12 semanas depois do início), **FT** = fim do tratamento (saída, eliminação ou fim do programa) e **FCT** = fim do contrato com a empresa.

| Categoria | Prazo proposto | Ação ao fim | Justificativa técnica | Validar |
|---|---|---|---|---|
| Convites não aceitos (hash do token, setor) | 30 dias após o fim da janela de adesão | ELIMINAR | Sem relação com o titular | Produto |
| Links de formulário e de cadastro (hash, prazo, estado) | Expiração + 30 dias | ELIMINAR | Investigação de abuso | — |
| Sessões do participante e de cadastro | 30 dias após a expiração | ELIMINAR | — | — |
| Rascunho do T0 ou T1 no servidor | 3 dias (`expires_at`) | ELIMINAR | PRD 2.3 (D14) | — |
| Rascunho do cadastro da empresa | 30 dias | ELIMINAR | CONF-34, OQ-PROD-07 | Produto |
| CPF (cifrado) e `cpf_lookup_hmac` | FC + prazo do RIPD ou imediato em pedido de eliminação. Proposta: FC + 90 dias | ELIMINAR (crypto-shredding) | Necessário para comprovar o aceite e atender pedidos durante o ciclo | **OQ-LGPD-19** (jurídico) |
| Telefone (cifrado) e `phone_lookup_hmac` | FC + 90 dias ou imediato em pedido de eliminação | ELIMINAR (crypto-shredding) | Contato desnecessário depois do ciclo | OQ-LGPD-19 |
| `participant_ref` (mapeamento) | Igual ao telefone | ELIMINAR | — | — |
| Lista de supressão (HMAC) | FCT | ELIMINAR | Não reabordar quem recusou | OQ-LGPD-13, OQ-LGPD-19 |
| Respostas do T0, T1 e Epworth, check-ins, experimentos | FC + 12 meses | ANONIMIZAR (agregados por faixa, sem datas exatas) ou ELIMINAR, conforme o RIPD | Comparação T0–T1 e relatório do piloto | Jurídico + Científico |
| Q22 "Faço uso de medicações" | Igual às respostas | ELIMINAR (não entra em agregados) | CONF-31 | DPO |
| Texto livre de Q22 e comentários livres de experimento | FC + 90 dias | ELIMINAR | Alto risco de reidentificação | Jurídico |
| Insights individuais | 90 dias (recalculáveis) | ELIMINAR | Derivados | — |
| Encaminhamentos e eventos de segurança | 5 anos após o evento | BLOQUEAR depois de FC + 90 dias e ELIMINAR ao fim | Responsabilização pela orientação dada | Jurídico + Científico (OQ-LGPD-12) |
| Eventos de consentimento, etapas visualizadas e comprovantes | FT + 5 anos | BLOQUEAR depois de FT e ELIMINAR ao fim | Demonstrar o consentimento | Jurídico |
| Assinaturas e estados do Termo de Compromisso | Enquanto houver dados sob guarda (cláusula 8) + 5 anos | BLOQUEAR depois de FCT e ELIMINAR ao fim | Prova da obrigação contratual e de eventuais sanções | Jurídico |
| Eventos de acesso (`audit.access_event`) | 5 anos | ELIMINAR (por partição) | Auditoria, relatórios ao DPO e histórico de acessos ao titular | Jurídico |
| Pedidos de titular | 5 anos após a conclusão | ELIMINAR | Demonstrar o atendimento | Jurídico |
| Séries agregadas para o PGR (n ≥ 10) | FCT + 5 anos. Mantidas depois da eliminação dos dados individuais | ELIMINAR ao fim | Obrigação da controladora (NR-1) | OQ-LGPD-11 |
| Eventos de analytics (pseudônimo) | 12 meses | ANONIMIZAR (agregar) | Métricas de produto | — |
| Interação IA (sem texto) | 12 meses | ELIMINAR | US8.2 | — |
| Empresa (cadastro) e aceites contratuais | FCT + 5 anos | ELIMINAR | Contratual | Jurídico |
| Contatos da empresa e DPO (pessoas) | FCT + 2 anos | ELIMINAR | — | Jurídico |
| Usuários do painel | Desativação + 2 anos (metadados). Credenciais eliminadas na desativação | ELIMINAR | — | — |
| Trilha de auditoria | 5 anos | ELIMINAR (por partição) | Responsabilização | Jurídico |
| Log de segurança (inclui IP de admin) | 90 dias | ELIMINAR | Detecção de incidentes | Jurídico (aplicabilidade a validar) |
| Logs de aplicação e do proxy (sem PII nem tokens) | 30 dias | ELIMINAR | Diagnóstico | — |
| Idempotency keys | 24 h (+7 dias para purge) | ELIMINAR | ADR-0004 | — |
| Outbox | 30 dias após a entrega | ELIMINAR | ADR-0005 | — |
| Backups | 7 diários + 4 semanais + 3 mensais (cerca de 90 dias) | Expiração no destino | RPO e RTO (RNF-08) | Jurídico + TI |
| Ledger de eliminação | Backup mais antigo + 30 dias | ELIMINAR | Reaplicar eliminações | — |

## 3. Mecanismos

| Mecanismo | Uso | Detalhe |
|---|---|---|
| Eliminação | Padrão | `DELETE` por caso de uso. No cofre, destrói a DEK e a linha. Partições antigas: `DROP PARTITION` pelo `integra_owner`, com auditoria |
| Bloqueio | Evidências depois de FT ou FCT | Flag `blocked_at` e RLS que oculta de `integra_app`. Leitura só pela função DPO, com justificativa |
| Anonimização | Relatório do piloto e séries para o PGR | Remover `participant_id`, generalizar datas (semana ou mês), usar faixas em vez de valores, garantir n ≥ 10 por combinação de quase-identificadores (setor, turno, faixa etária). Teste de reidentificação documentado antes de rotular como anônimo |
| Crypto-shredding | Identidade (CPF e telefone) | Possível porque cada participante tem DEK própria |
| Cifragem em repouso | Volume e backups | AES-256 no volume do banco e nos backups (D12). Forma de implantação na VM compartilhada em OQ-INF-07 |

## 4. Revogação, pausa e saída (proposta para OQ-LGPD-07)

| Momento | Efeito proposto |
|---|---|
| Imediato (mesma transação) | SAIR no WhatsApp ou revogação na web: o gate bloqueia novas coletas e leituras, os lembretes são cancelados e o evento `participant.consent_revoked` é publicado. O gestor não é notificado (D6) |
| PAUSAR | Estado pausado. Nenhum envio. Os dados são mantidos pelos prazos normais |
| Agregados | Participante excluído de períodos **futuros**. Snapshots já publicados não são recalculados (evita o ataque A4), a validar |
| Dados já coletados | Opção A (proposta padrão): eliminar identidade e respostas em 30 dias. Opção B: bloquear até FC + 12 meses. **Decisão da controladora com o jurídico** |
| Evidências | Consentimento, comprovante, pedidos de titular e auditoria mantidos (BLOQUEADOS) pelos prazos da tabela |
| Lista de supressão | HMAC mantido para não reabordar (OQ-LGPD-13) |

## 5. Backups
- Dados eliminados permanecem em backups até a expiração (no máximo cerca de 90 dias), e isso deve constar do aviso ao titular [a validar].
- Backups não são editados. Ao **restaurar**, o procedimento reaplica `privacy.erasure_ledger` antes de liberar o banco ao tráfego (passo obrigatório do runbook).
- A chave de restore é separada da chave de cifragem do cofre. Um backup sem a KEK não expõe identidade.
- Teste de restore mensal em ambiente isolado, com destruição do ambiente ao final.

## 6. Exceções legais (a validar pelo jurídico)
| Exceção | Efeito |
|---|---|
| Cumprimento de obrigação legal ou regulatória | Mantém a categoria específica, bloqueada |
| Exercício regular de direitos em processo | Retenção suspensa por *legal hold* registrado (quem, motivo, escopo, revisão a cada 6 meses) |
| Uso exclusivo da controladora com dados anonimizados | Permitido depois da anonimização validada (séries para o PGR) |
| Estudo por órgão de pesquisa | Fora do MVP. Exige finalidade e aceite próprios (ROPA OP-17) |

As hipóteses de conservação depois do término do tratamento estão previstas na LGPD (art. 16). O enquadramento de cada categoria cabe ao jurídico da controladora.
