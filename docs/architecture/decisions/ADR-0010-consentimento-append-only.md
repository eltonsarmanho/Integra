# ADR-0010 — Consentimento append-only e gate de coleta

Status: PROPOSED · 2026-12-07

## Decisão
Tabela `consent_event` imutável (GRANTED/DENIED/REVOKED) com versão do aviso (`notice_version_id` → texto e hash), finalidade, canal, origem (`whatsapp_bot`/`web`), timestamp e referência da evidência (id da mensagem do provedor, sem conteúdo). Estado atual derivado (view). Reconsentimento = novo evento. Middleware/caso de uso `require_consent(purpose)` bloqueia qualquer escrita de dados pessoais/saúde sem consentimento válido (403 `consent_required`). Consentimento da empresa (aceite contratual) é entidade distinta e nunca substitui o do titular.
