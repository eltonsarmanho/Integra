# Requisições de Titulares (DSR) — INTEGRA Sono

| Campo | Valor |
|---|---|
| Versão | 0.1.0 · Status: IN_REVIEW · Data: 2026-12-07 |
| Base | LGPD art. 18 (direitos), art. 19 (prazos de confirmação/acesso); TDD-003 §5.9 |
| Responsável | Encarregado/DPO (TBD — OQ-GOV-01, OQ-LGPD-14) |

> Fluxos técnicos propostos. Prazos internos e conteúdo das respostas: **a validar** pelo DPO/jurídico.

## 1. Canais

| Canal | Quem usa | Como | Verificação de identidade |
|---|---|---|---|
| WhatsApp (primário) | Participante | Comandos interpretados pelo bot → `POST /api/v1/integrations/whatsapp/participants/{participant_ref}/data-requests` (scope `wa.dsr.write`) com `participant_ref`, tipo, Idempotency-Key | **Posse do número**: a mensagem vem do mesmo número autenticado pelo provedor WhatsApp; nenhum documento adicional |
| E-mail do encarregado | Participante sem acesso ao número, ex-participante, terceiros | Admin com `privacy.dsr.manage` registra o pedido | Desafio pelo WhatsApp do número cadastrado (código de uso único, 10 min). Se o número mudou: verificação mínima acordada com o DPO — **sem** pedir CPF/documento por padrão |
| Painel (interno) | DPO/Admin | Fila `privacy.dsr_request` | — |

Comandos propostos (OQ-WA-03): `meus dados`, `o que vocês têm sobre mim`, `corrigir`, `exportar`, `pausar`, `retomar`, `sair`, `apagar meus dados`, `não quero mais <finalidade>`, `com quem vocês compartilham`.

## 2. Fluxos

| Direito (art. 18) | Disparo | Processamento | Resposta ao titular | Prazo proposto |
|---|---|---|---|---|
| Confirmação de existência (I) | `meus dados` | Consulta automática | Sim/não + resumo das categorias | Imediato (formato simplificado — art. 19, I) |
| Acesso (II) | `meus dados` / `exportar` | Job monta resumo por categoria (consentimentos, preferências, respostas, check-ins, experimentos, encaminhamentos) | Resumo legível pelo WhatsApp; versão completa por link temporário (ver §3) | Simplificado: imediato; completo: até 15 dias (art. 19, II) |
| Correção (III) | `corrigir` | Preferências e apelido: autosserviço. Respostas: nova resposta com `supersedes` (histórico preservado, valor anterior marcado como corrigido); telefone: fluxo de troca com verificação no novo número | Confirmação | 5 dias úteis [PROPOSTA] |
| Anonimização/bloqueio/eliminação de desnecessários (IV) | e-mail/DPO | Análise do DPO | Decisão fundamentada | 15 dias [PROPOSTA] |
| Portabilidade (V) | `exportar` | JSON estruturado (schema documentado) + CSV; somente dados fornecidos pelo titular e derivados a validar (OQ-LGPD-09) | Link temporário | 15 dias [PROPOSTA] |
| Eliminação (VI) | `apagar meus dados` | Confirmação explícita (2 passos) → revogação de todas as finalidades → eliminação conforme RETENTION_AND_DELETION §4, exceto evidências legais (bloqueadas) | Confirmação + aviso sobre backups (≤ ≈ 90 dias) e registros mantidos | Início imediato; conclusão ≤ 15 dias [PROPOSTA] |
| Informação sobre compartilhamento (VII) | `com quem vocês compartilham` | Texto aprovado (ROPA §2) | Mensagem | Imediato |
| Informação sobre não consentir (VIII) | No aviso | Texto aprovado | — | — |
| Revogação (IX) | `sair` ou `não quero mais <finalidade>` | Evento `REVOKED`; gate nega na mesma transação; lembretes cancelados | Confirmação e o que acontece com os dados | Imediato |
| Oposição (art. 18, §2º) | e-mail/DPO ou comando | Aplica-se a tratamentos sem consentimento (ex.: convite, analytics) — análise do DPO | Decisão fundamentada | 15 dias [PROPOSTA] |
| Pausa (PRD US1.2) | `pausar` | Estado PAUSADO; nenhum envio | Confirmação | Imediato |

## 3. Entrega segura de exportações
- Link HTTPS de uso único, token ≥ 256 bits (hash no servidor), validade 24 h, servido com `Cache-Control: no-store`, `Content-Disposition: attachment`.
- Acesso exige código de uso único enviado ao WhatsApp do titular no momento do download.
- Conteúdo nunca enviado por e-mail em anexo; nunca incluído em logs.
- Web do participante está fora do MVP (OQ-PROD-01); esta página de download é o único ponto web para o titular [PROPOSTA — a validar].

## 4. Modelo de dados

`privacy.dsr_request`: `id`, `participant_id`, `tenant_id`, `type`, `channel`, `status` (RECEIVED, VERIFYING, IN_PROGRESS, AWAITING_DPO, COMPLETED, REJECTED), `received_at`, `due_at`, `completed_at`, `decision_code`, `handled_by` — **sem** conteúdo de saúde nem cópia da resposta. Toda transição gera evento de auditoria.

## 5. Regras de segurança
- A empresa contratante **nunca** é informada de pedidos, saídas ou eliminações individuais.
- Admin que processa DSR não vê respostas de saúde: a exportação é gerada por job e entregue diretamente ao titular.
- Rate limit: 3 pedidos de exportação/dia por participante.
- Pedido de terceiro (ex.: gestor pedindo dados de colaborador) → recusar e registrar.
- Pedido sobre adolescente: não deveria existir (< 18 inelegível); se ocorrer, escalar ao DPO.

## 6. Pendências
OQ-LGPD-07 (destino pós-revogação), OQ-LGPD-09 (formato de portabilidade), OQ-LGPD-14 (canal e prazos), OQ-WA-03 (comandos), novo scope `wa.dsr.write` no `openapi.yaml`.
