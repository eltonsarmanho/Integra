# Requisições de Titulares (DSR) no INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.2.0 · Status: IN_REVIEW · Data: 2026-12-11 |
| Base | LGPD art. 18 (direitos) e art. 19 (prazos de confirmação e acesso). PRD 2.3 §6.1, etapa 8 (palavras-chave) e §6.4, cláusula 6 (histórico de acessos). TDD-003 §5.9 |
| Responsáveis | Controladora (empresa contratante) e o DPO indicado por ela. A operadora (Morpheus) atende operacionalmente conforme instrução contratual, pelo canal de privacidade contato@morpheus.com.br |

> Fluxos técnicos propostos. Prazos internos, conteúdo das respostas e divisão de tarefas entre controladora e operadora: **a validar** pelo DPO e pelo jurídico.

## 1. Canais

| Canal | Quem usa | Como | Verificação de identidade |
|---|---|---|---|
| WhatsApp (palavras-chave) | Participante | O bot reconhece **MEUS DADOS**, **PAUSAR** e **SAIR** e registra a interação como `keyword_command` (evento `keyword_command_received`). MEUS DADOS → `POST /api/v1/integrations/whatsapp/participants/{participant_ref}/data-requests` com tipo `ACCESS` (scope `wa.dsr.write`). PAUSAR → `pause`. SAIR → `withdraw`. Todas com `Idempotency-Key` | **Posse do número**: a mensagem vem do número autenticado pelo provedor. Nenhum documento adicional |
| Web do participante | Participante com link válido | `POST /api/v1/participant/consent/withdraw` e consulta do comprovante (`GET /participant/consent/receipt`) | Sessão obtida pelo link. Para retomar em outro acesso, confirmação do CPF com limite de tentativas e resposta que não revela se o CPF existe (ADR-0011) |
| Canal de privacidade da operadora | Participante sem acesso ao número, ex-participante | Admin com função DPO registra o pedido | Desafio pelo WhatsApp do número cadastrado (código de uso único, 10 min) ou confirmação do CPF contra o HMAC. Nunca pedir cópia de documento por padrão |
| DPO da controladora | Participante que prefere falar com a empresa | O DPO encaminha à operadora pelo canal contratual | Verificação feita pela operadora, como acima |
| Painel (interno) | Admin com função DPO | Fila `privacy.dsr_request` | — |

Outros comandos (corrigir, exportar, apagar meus dados, com quem vocês compartilham) chegam por texto livre ao bot ou pelo canal de privacidade. A lista final de comandos do bot continua em OQ-WA-03 (parcial).

## 2. Fluxos

| Direito ou ação | Disparo | Processamento | Resposta ao titular | Prazo proposto |
|---|---|---|---|---|
| Confirmação de existência (art. 18, I) | MEUS DADOS | Consulta automática | Sim ou não e resumo das categorias | Imediato (formato simplificado, art. 19, I) |
| Acesso (art. 18, II) | MEUS DADOS ou pedido de exportação | Job monta o resumo por categoria (consentimentos e comprovante, preferências, respostas, check-ins, experimentos, encaminhamentos) | Resumo pelo WhatsApp, sem nomes de doença nem escores clínicos. Versão completa por link temporário (§3) | Simplificado: imediato. Completo: até 15 dias (art. 19, II) |
| **Histórico de acessos** (cláusula 6 do Termo de Compromisso) | Pedido pelo bot, pela web ou pelo canal de privacidade | Consulta a `audit.access_event` e à trilha de auditoria filtradas pelo `participant_id`, sem expor conteúdo | Lista de acessos aos dados do titular com data, perfil (não o nome da pessoa), finalidade e resultado. Inclui tentativas bloqueadas que o envolvam | 15 dias [PROPOSTA] |
| Correção (art. 18, III) | Texto livre ou canal de privacidade | Preferências: autosserviço. Respostas: nova resposta com `supersedes` (histórico preservado). Telefone: troca com verificação no novo número. CPF: só pelo canal de privacidade, com novo comprovante | Confirmação | 5 dias úteis [PROPOSTA] |
| Anonimização, bloqueio ou eliminação de desnecessários (art. 18, IV) | Canal de privacidade | Análise do DPO da controladora | Decisão fundamentada | 15 dias [PROPOSTA] |
| Portabilidade (art. 18, V) | Pedido de exportação | JSON estruturado (schema documentado) e CSV. Somente dados fornecidos pelo titular, com derivados a validar (OQ-LGPD-09) | Link temporário | 15 dias [PROPOSTA] |
| Eliminação (art. 18, VI) | Pedido explícito | Confirmação em 2 passos, revogação de todas as finalidades, eliminação conforme RETENTION_AND_DELETION §4, exceto evidências legais (bloqueadas) | Confirmação, com aviso sobre backups (cerca de 90 dias) e registros mantidos | Início imediato. Conclusão em até 15 dias [PROPOSTA] |
| Informação sobre compartilhamento (art. 18, VII) | Pedido | Texto aprovado (ROPA §2) | Mensagem | Imediato |
| Informação sobre não consentir (art. 18, VIII) | Termo, etapa 1 | Texto aprovado | — | — |
| Revogação (art. 18, IX) | SAIR ou revogação na web | Evento `REVOKED`. O gate nega na mesma transação. Lembretes cancelados. **O gestor não é notificado** | Confirmação e o que acontece com os dados | Imediato |
| Pausa (PRD US1.2) | PAUSAR | Estado pausado. Nenhum envio | Confirmação e como retomar | Imediato |
| Oposição (art. 18, §2º) | Canal de privacidade | Aplica-se a tratamentos sem consentimento (convite, analytics). Análise do DPO | Decisão fundamentada | 15 dias [PROPOSTA] |

## 3. Entrega segura de exportações
- Link HTTPS de uso único na superfície do participante (`/api/v1/participant/*`), com token de pelo menos 256 bits (só o hash no servidor), validade de 24 h, `Cache-Control: no-store` e `Content-Disposition: attachment`.
- O download exige sessão do link e confirmação do CPF, ou código de uso único enviado ao WhatsApp do titular.
- O conteúdo nunca é enviado por e-mail em anexo e nunca aparece em logs. O CPF aparece apenas mascarado.
- A rota de exportação ainda não consta do contrato comum (V2_DELTA_REVIEW §7.1). Proposta a incluir pela equipe da API.

## 4. Modelo de dados
`privacy.dsr_request`: `id`, `participant_id`, `tenant_id`, `type` (inclui `ACCESS` e `ACCESS_HISTORY`), `channel` (`whatsapp_keyword`, `web`, `privacy_channel`, `controller_dpo`), `status` (RECEIVED, VERIFYING, IN_PROGRESS, AWAITING_DPO, COMPLETED, REJECTED), `received_at`, `due_at`, `completed_at`, `decision_code`, `handled_by`. **Sem** conteúdo de saúde nem cópia da resposta. Toda transição gera evento de auditoria.

## 5. Regras de segurança
- A empresa contratante **nunca** é informada de pedidos, pausas, saídas ou eliminações individuais. Embora seja a controladora, essa vedação decorre do Termo de Compromisso (cláusulas 1 e 2). O relatório ao DPO da controladora contém apenas contagens agregadas por tipo e prazo cumprido [PROPOSTA, a validar pelo jurídico, RIPD D-14].
- O admin que processa pedidos não vê respostas de saúde: a exportação é gerada por job e entregue diretamente ao titular.
- Rate limit: 3 pedidos de exportação por dia por participante.
- Pedido de terceiro (por exemplo, gestor pedindo dados de colaborador) é recusado e registrado como `individual_access_attempted` (cláusula 4).
- Pedido sobre adolescente não deveria existir (menores inelegíveis, CONF-26). Se ocorrer, escalar ao DPO.

## 6. Pendências
OQ-LGPD-07 (destino pós-revogação), OQ-LGPD-09 (formato de portabilidade), OQ-LGPD-14 (canal e prazos, agora parcialmente definido pelo PRD 2.3), OQ-LGPD-19 (retenção do CPF), OQ-WA-03 (comandos além das três palavras-chave), rota de exportação e tipo `ACCESS_HISTORY` no `openapi.yaml`.
