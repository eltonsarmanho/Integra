# ADR-0010 — Consentimento append-only e gate de coleta

Status: APPROVED (plano aprovado pelo responsável em 2026-12-11) · 2026-12-07 · Revisado em 2026-12-11 (PRD 2.3 §6.1)

## Decisão
Tabela `consent_event` imutável (GRANTED/DENIED/REVOKED) com versão do aviso (`notice_version_id` → texto e hash), finalidade, canal, origem (`whatsapp_bot`/`web`), timestamp e referência da evidência (id da mensagem do provedor, sem conteúdo). Estado atual derivado (view). Reconsentimento = novo evento. Middleware/caso de uso `require_consent(purpose)` bloqueia qualquer escrita de dados pessoais/saúde sem consentimento válido (403 `consent_required`). Consentimento da empresa (aceite contratual) é entidade distinta e nunca substitui o do titular.

## Revisão 2026-12-11 (PRD 2.3)
- O Termo de Consentimento é apresentado na web em 8 etapas. O registro guarda as etapas visualizadas (`consent_step_viewed`) e cada aceite obrigatório como evento por finalidade: termo, voluntariedade e autorização de contato por WhatsApp. O protótipo traz um quarto aceite, de ciência da vedação de acesso individual (CONF-22).
- O aceite é identificado pelo CPF (cofre, ADR-0006), com data, hora e versão. O **comprovante é emitido e arquivado no servidor** (hash do conteúdo e versão) e exibe o CPF mascarado.
- A origem passa a ser `web` para concessão e `whatsapp_bot` para revogação por SAIR. A revogação é imediata e não notifica o gestor.
- Bases legais (PRD §6.1, etapa 4): avaliação, check-ins, quizzes, experimentos e devolutivas por consentimento específico (art. 11, I). Indicadores agregados e anonimizados para o PGR (NR-1) por art. 12 e art. 11, II, a. Auditoria e segurança por art. 11, II, a e d.
